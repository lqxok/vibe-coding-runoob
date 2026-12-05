from contextlib import asynccontextmanager, contextmanager
from datetime import datetime
import hmac
import os
from pathlib import Path
import sqlite3
from typing import AsyncIterator, Iterator, Literal, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain_core.messages import AIMessage, HumanMessage
from openai import OpenAIError
from pydantic import BaseModel, Field, field_validator

from .agent import (
    AgentChatRequest,
    AgentConfirmRequest,
    CreateTasksAction,
    DeleteTaskAction,
    MissingConfirmationError,
    PendingConfirmationError,
    UpdateTaskAction,
    VisionModelUnsupportedError,
    agent_graph,
    pending_action_adapter,
    resume_agent_confirmation,
    run_agent_message,
)
from .due_date import validate_due_date


DATABASE_PATH = Path(
    os.getenv("TASK_DATABASE_PATH", Path(__file__).with_name("tasks.db"))
)


class TaskFields(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = ""
    status: Literal["todo", "in-progress", "done"] = "todo"
    priority: Literal["low", "medium", "high"] = "medium"
    dueDate: Optional[str]
    createdAt: str

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("title cannot be blank")
        return value.strip()

    @field_validator("dueDate", mode="before")
    @classmethod
    def due_date_must_use_iso_format(cls, value: object) -> object:
        return validate_due_date(value)


class TaskCreate(TaskFields):
    id: Optional[str] = None


class TaskUpdate(TaskFields):
    pass


class TaskResponse(TaskFields):
    id: str


class PreferenceResponse(BaseModel):
    id: int
    content: str
    created_at: str


class AgentConfirmResponse(BaseModel):
    approved: bool
    tasks: list[TaskResponse]


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('todo', 'in-progress', 'done')),
                priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high')),
                due_date TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        due_date_column = next(
            column
            for column in connection.execute("PRAGMA table_info(tasks)")
            if column["name"] == "due_date"
        )
        if due_date_column["notnull"]:
            connection.execute(
                """
                CREATE TABLE tasks_new (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('todo', 'in-progress', 'done')),
                    priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high')),
                    due_date TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO tasks_new (id, title, description, status, priority, due_date, created_at)
                SELECT id, title, description, status, priority, due_date, created_at
                FROM tasks
                """
            )
            connection.execute("DROP TABLE tasks")
            connection.execute("ALTER TABLE tasks_new RENAME TO tasks")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_user_preferences_content_nocase
            ON user_preferences(content COLLATE NOCASE)
            """
        )


def task_from_row(row: sqlite3.Row) -> TaskResponse:
    return TaskResponse(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        priority=row["priority"],
        dueDate=row["due_date"],
        createdAt=row["created_at"],
    )


def get_preferences() -> list[PreferenceResponse]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT id, content, created_at FROM user_preferences ORDER BY id"
        ).fetchall()
    return [PreferenceResponse(**dict(row)) for row in rows]


def save_preference_record(content: str) -> bool:
    normalized_content = content.strip()
    if not normalized_content:
        raise ValueError("Preference content cannot be blank")
    with get_connection() as connection:
        result = connection.execute(
            """
            INSERT OR IGNORE INTO user_preferences (content, created_at)
            VALUES (?, ?)
            """,
            (normalized_content, datetime.now().astimezone().isoformat()),
        )
    return result.rowcount == 1


def delete_preference_records(keyword: str) -> int:
    normalized_keyword = keyword.strip()
    if not normalized_keyword:
        raise ValueError("Preference keyword cannot be blank")
    escaped_keyword = (
        normalized_keyword.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
    with get_connection() as connection:
        result = connection.execute(
            "DELETE FROM user_preferences WHERE content LIKE ? ESCAPE '\\' COLLATE NOCASE",
            (f"%{escaped_keyword}%",),
        )
    return result.rowcount


def update_task_record(
    connection: sqlite3.Connection,
    task_id: str,
    updates: dict[str, object],
) -> Optional[sqlite3.Row]:
    existing = connection.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    if existing is None:
        return None

    allowed_columns = (
        "title",
        "description",
        "status",
        "priority",
        "due_date",
        "created_at",
    )
    assignments: list[str] = []
    values: list[object] = []
    for column in allowed_columns:
        if column not in updates:
            continue
        value = updates[column]
        if value is None and column != "due_date":
            continue
        assignments.append(f"{column} = ?")
        values.append(value)

    if assignments:
        values.append(task_id)
        try:
            connection.execute(
                f"UPDATE tasks SET {', '.join(assignments)} WHERE id = ?",
                values,
            )
        except sqlite3.Error as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(error),
            ) from error

    return connection.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(title="Vibe Coding Runoob API", lifespan=lifespan)

@app.middleware("http")
async def require_access_token(request: Request, call_next):
    expected_token = (os.getenv("APP_ACCESS_TOKEN") or "").strip()
    if (
        not expected_token
        or request.method == "OPTIONS"
        or request.url.path == "/api/health"
        or not request.url.path.startswith("/api/")
    ):
        return await call_next(request)

    provided_token = request.headers.get("X-Access-Token", "")
    if not hmac.compare_digest(
        expected_token.encode("utf-8"),
        provided_token.encode("utf-8"),
    ):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid or missing access token"},
        )
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/verify")
def verify_access_token() -> dict[str, bool]:
    return {"valid": True}


@app.get("/api/tasks", response_model=list[TaskResponse])
def get_tasks() -> list[TaskResponse]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC"
        ).fetchall()
    return [task_from_row(row) for row in rows]


@app.get("/api/preferences", response_model=list[PreferenceResponse])
def list_preferences() -> list[PreferenceResponse]:
    return get_preferences()


@app.delete(
    "/api/preferences/{preference_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_preference(preference_id: int) -> Response:
    with get_connection() as connection:
        result = connection.execute(
            "DELETE FROM user_preferences WHERE id = ?", (preference_id,)
        )
        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Preference not found",
            )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(task: TaskCreate) -> TaskResponse:
    task_id = task.id or str(uuid4())
    with get_connection() as connection:
        try:
            connection.execute(
                """
                INSERT INTO tasks (
                    id, title, description, status, priority, due_date, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    task.title,
                    task.description,
                    task.status,
                    task.priority,
                    task.dueDate,
                    task.createdAt,
                ),
            )
        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A task with this id already exists",
            ) from error

        row = connection.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()

    return task_from_row(row)


@app.put("/api/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: str, task: TaskUpdate) -> TaskResponse:
    with get_connection() as connection:
        row = update_task_record(
            connection,
            task_id,
            {
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_date": task.dueDate,
                "created_at": task.createdAt,
            },
        )
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found",
            )

    return task_from_row(row)


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str) -> Response:
    with get_connection() as connection:
        result = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found",
            )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/agent/chat")
def agent_chat(request: AgentChatRequest) -> dict[str, object]:
    try:
        current_tasks = [task.model_dump(mode="json") for task in get_tasks()]
        return run_agent_message(
            request.message,
            request.thread_id,
            current_tasks,
            request.image_base64,
        )
    except PendingConfirmationError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except VisionModelUnsupportedError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except OpenAIError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI 服务请求失败：{type(error).__name__}",
        ) from error


@app.get("/api/agent/history")
def agent_history(
    thread_id: str = Query(min_length=1, max_length=128),
) -> dict[str, object]:
    snapshot = agent_graph.get_state({"configurable": {"thread_id": thread_id}})
    if not snapshot or not snapshot.values:
        return {"messages": [], "pending_actions": []}

    messages: list[dict[str, object]] = []
    for message in snapshot.values.get("messages", []):
        if isinstance(message, HumanMessage):
            is_internal = message.additional_kwargs.get("internal") == "agent_confirmation"
            content = message.content
            has_image = False
            if isinstance(content, list):
                text_parts = []
                for part in content:
                    if not isinstance(part, dict):
                        continue
                    if part.get("type") == "text" and isinstance(part.get("text"), str):
                        text_parts.append(part["text"])
                    elif part.get("type") in {"image", "image_url"}:
                        has_image = True
                content = "\n".join(text_parts)
            is_legacy_internal = isinstance(content, str) and content in {
                "用户确认执行了待确认操作，操作已成功写入数据库。",
                "用户取消了待确认操作，任务数据未更改。",
            }
            if (
                isinstance(content, str)
                and not is_internal
                and not is_legacy_internal
            ):
                messages.append(
                    {
                        "role": "user",
                        "content": content,
                        "has_image": has_image,
                    }
                )
        elif isinstance(message, AIMessage) and not message.tool_calls:
            if isinstance(message.content, str) and message.content:
                messages.append({"role": "assistant", "content": message.content})

    pending_actions: list[dict[str, object]] = []
    pending_reply = ""
    for task in snapshot.tasks:
        for pending_interrupt in task.interrupts:
            value = pending_interrupt.value
            if isinstance(value, dict):
                actions = value.get("pending_actions", [])
                if isinstance(actions, list):
                    pending_actions = actions
                reply = value.get("reply", "")
                if isinstance(reply, str):
                    pending_reply = reply

    if pending_actions:
        assistant_entry = next(
            (entry for entry in reversed(messages) if entry.get("role") == "assistant"),
            None,
        )
        if assistant_entry is None and pending_reply:
            assistant_entry = {"role": "assistant", "content": pending_reply}
            messages.append(assistant_entry)
        if assistant_entry is not None:
            assistant_entry["pendingActions"] = pending_actions
            assistant_entry["actionState"] = "pending"

    return {"messages": messages, "pending_actions": pending_actions}


@app.post("/api/agent/confirm", response_model=AgentConfirmResponse)
def confirm_agent_actions(
    request: AgentConfirmRequest,
) -> AgentConfirmResponse:
    try:
        result = resume_agent_confirmation(
            request.thread_id,
            request.approved,
        )
    except MissingConfirmationError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    return AgentConfirmResponse(
        approved=bool(result["approved"]),
        tasks=[TaskResponse.model_validate(task) for task in result["tasks"]],
    )


def execute_agent_actions(actions: list[dict[str, object]]) -> list[dict[str, object]]:
    validated_actions = [
        pending_action_adapter.validate_python(action) for action in actions
    ]
    with get_connection() as connection:
        try:
            for action in validated_actions:
                if isinstance(action, CreateTasksAction):
                    for task in action.tasks:
                        connection.execute(
                            """
                            INSERT INTO tasks (
                                id, title, description, status, priority, due_date, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                str(uuid4()),
                                task.title,
                                task.description,
                                "todo",
                                task.priority,
                                task.dueDate,
                                datetime.now().astimezone().isoformat(),
                            ),
                        )
                elif isinstance(action, UpdateTaskAction):
                    column_names = {
                        "title": "title",
                        "status": "status",
                        "priority": "priority",
                        "dueDate": "due_date",
                    }
                    fields = action.updates.model_fields_set
                    updates: dict[str, object] = {}
                    for field_name, column_name in column_names.items():
                        if field_name in fields:
                            value = getattr(action.updates, field_name)
                            if value is None and field_name != "dueDate":
                                continue
                            updates[column_name] = value
                    row = update_task_record(
                        connection,
                        action.task_id,
                        updates,
                    )
                    if row is None:
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Task not found: {action.task_id}",
                        )
                elif isinstance(action, DeleteTaskAction):
                    result = connection.execute(
                        "DELETE FROM tasks WHERE id = ?", (action.task_id,)
                    )
                    if result.rowcount == 0:
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Task not found: {action.task_id}",
                        )
        except sqlite3.Error as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(error),
            ) from error

    return [task.model_dump(mode="json") for task in get_tasks()]
