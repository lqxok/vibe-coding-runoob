import argparse
from datetime import date, datetime, timedelta
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = Path(__file__).with_name("dataset.json")
REPORT_PATH = Path(__file__).with_name("report.md")
VALID_TOOLS = {
    "list_tasks",
    "create_tasks",
    "update_task",
    "delete_task",
    "save_preference",
    "delete_preference",
}
ACTION_TOOLS = VALID_TOOLS - {"list_tasks"}


def load_dataset() -> list[dict[str, Any]]:
    samples = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    if not isinstance(samples, list) or len(samples) != 30:
        raise ValueError("dataset.json must contain exactly 30 samples")
    ids = [sample["id"] for sample in samples]
    if len(set(ids)) != len(ids):
        raise ValueError("dataset sample IDs must be unique")
    categories: dict[str, int] = {}
    for sample in samples:
        categories[sample["category"]] = categories.get(sample["category"], 0) + 1
        if sample["expected_tool"] != "none" and sample["expected_tool"] not in VALID_TOOLS:
            raise ValueError(f"Unknown expected tool in sample {sample['id']}")
        if not isinstance(sample.get("expected_fields"), dict):
            raise ValueError(f"expected_fields must be an object in sample {sample['id']}")
    if len(categories) != 5 or any(count != 6 for count in categories.values()):
        raise ValueError("dataset must contain five categories with six samples each")
    return samples


def seed_tasks(main_module: Any) -> None:
    today = date.today()
    initial_tasks = [
        ("eval-paper", "完成论文初稿", "整理论文初稿", "medium", today + timedelta(days=4)),
        ("eval-report", "提交项目报告", "完成并提交项目报告", "medium", today + timedelta(days=5)),
        ("eval-meeting", "准备组会材料", "整理组会材料", "low", today + timedelta(days=6)),
        ("eval-data", "整理实验数据", "核对实验数据", "medium", today + timedelta(days=7)),
        ("eval-expense", "归档旧报销单", "归档历史报销材料", "low", today + timedelta(days=8)),
        ("eval-lab", "预约实验室", "预约实验室时段", "high", today + timedelta(days=9)),
    ]
    with main_module.get_connection() as connection:
        connection.execute("DELETE FROM tasks")
        connection.execute("DELETE FROM user_preferences")
    created_at = datetime.now().astimezone().isoformat()
    for task_id, title, description, priority, due_date in initial_tasks:
        main_module.create_task(
            main_module.TaskCreate(
                id=task_id,
                title=title,
                description=description,
                status="todo",
                priority=priority,
                dueDate=due_date.isoformat(),
                createdAt=created_at,
            )
        )


def extract_tool_calls(snapshot: Any) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    for message in snapshot.values.get("messages", []):
        for tool_call in getattr(message, "tool_calls", []):
            name = str(tool_call.get("name", ""))
            if name in VALID_TOOLS:
                calls.append(
                    {
                        "name": name,
                        "args": tool_call.get("args", {}),
                    }
                )
    return calls


def tool_call_is_correct(expected_tool: str, calls: list[dict[str, Any]]) -> bool:
    actual_tools = [call["name"] for call in calls]
    if expected_tool == "none":
        return not actual_tools
    if expected_tool not in actual_tools:
        return False
    actual_actions = [name for name in actual_tools if name in ACTION_TOOLS]
    if expected_tool == "list_tasks":
        return not actual_actions and set(actual_tools) == {"list_tasks"}
    return actual_actions == [expected_tool]


def action_candidates(call: dict[str, Any]) -> list[dict[str, Any]]:
    args = call.get("args", {})
    if call["name"] == "create_tasks":
        tasks = args.get("tasks", [])
        return [task for task in tasks if isinstance(task, dict)]
    if call["name"] == "update_task":
        updates = args.get("updates", {})
        return [updates] if isinstance(updates, dict) else []
    return [args] if isinstance(args, dict) else []


def date_matches_offset(value: Any, offset_days: int, run_date: date) -> bool:
    if not isinstance(value, str):
        return False
    expected_date = (run_date + timedelta(days=offset_days)).isoformat()
    return value.split(" ", 1)[0] == expected_date


def date_matches_next_weekday(value: Any, weekday: int, run_date: date) -> bool:
    if not isinstance(value, str) or not 0 <= weekday <= 6:
        return False
    days_until_next_weekday = 7 - run_date.weekday() + weekday
    expected_date = (run_date + timedelta(days=days_until_next_weekday)).isoformat()
    return value.split(" ", 1)[0] == expected_date


def fields_are_correct(
    sample: dict[str, Any],
    calls: list[dict[str, Any]],
    run_date: date,
) -> bool:
    expected = sample["expected_fields"]
    if not expected:
        return True

    matching_calls = [
        call for call in calls if call["name"] == sample["expected_tool"]
    ]
    if not matching_calls:
        return False

    for call in matching_calls:
        args = call.get("args", {})
        candidates = action_candidates(call)
        checks: list[bool] = []
        if "task_count" in expected:
            checks.append(
                call["name"] == "create_tasks"
                and len(args.get("tasks", [])) == expected["task_count"]
            )
        if "task_id" in expected:
            checks.append(args.get("task_id") == expected["task_id"])
        if "title_contains" in expected:
            fragment = expected["title_contains"].casefold()
            checks.append(
                any(
                    fragment in str(candidate.get("title", "")).casefold()
                    for candidate in candidates
                )
            )
        for field in ("priority", "status"):
            if field in expected:
                checks.append(
                    any(candidate.get(field) == expected[field] for candidate in candidates)
                )
        if "content_contains" in expected:
            checks.append(
                expected["content_contains"].casefold()
                in str(args.get("content", "")).casefold()
            )
        if "due_date_offset_days" in expected:
            checks.append(
                any(
                    date_matches_offset(
                        candidate.get("dueDate"),
                        expected["due_date_offset_days"],
                        run_date,
                    )
                    for candidate in candidates
                )
            )
        if "due_date_next_weekday" in expected:
            checks.append(
                any(
                    date_matches_next_weekday(
                        candidate.get("dueDate"),
                        expected["due_date_next_weekday"],
                        run_date,
                    )
                    for candidate in candidates
                )
            )
        if "due_date_time" in expected:
            checks.append(
                any(
                    isinstance(candidate.get("dueDate"), str)
                    and candidate["dueDate"].endswith(
                        f" {expected['due_date_time']}"
                    )
                    for candidate in candidates
                )
            )
        if "due_date_has_time" in expected:
            checks.append(
                any(
                    isinstance(candidate.get("dueDate"), str)
                    and (" " in candidate["dueDate"]) is expected["due_date_has_time"]
                    for candidate in candidates
                )
            )
        if checks and all(checks):
            return True
    return False


def sample_result(
    sample: dict[str, Any],
    agent_module: Any,
    main_module: Any,
    run_date: date,
) -> dict[str, Any]:
    seed_tasks(main_module)
    tasks = [task.model_dump(mode="json") for task in main_module.get_tasks()]
    thread_id = f"offline-eval-{sample['id']}"
    started = time.perf_counter()
    error = None
    try:
        result = agent_module.run_agent_message(
            sample["query"],
            thread_id,
            tasks,
        )
        snapshot = agent_module.agent_graph.get_state(
            {"configurable": {"thread_id": thread_id}}
        )
        calls = extract_tool_calls(snapshot)
        actual = {
            "tool_calls": calls,
            "reply": result.get("reply", ""),
            "pending_actions": result.get("pending_actions", []),
        }
    except Exception as exception:  # Keep a bad case visible and continue the batch.
        calls = []
        actual = {}
        error = f"{type(exception).__name__}: {exception}"
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "id": sample["id"],
        "category": sample["category"],
        "query": sample["query"],
        "expected_tool": sample["expected_tool"],
        "expected_fields": sample["expected_fields"],
        "actual": actual,
        "error": error,
        "tool_correct": error is None
        and tool_call_is_correct(sample["expected_tool"], calls),
        "arguments_checked": bool(sample["expected_fields"]),
        "arguments_correct": error is None
        and fields_are_correct(sample, calls, run_date),
        "elapsed_ms": elapsed_ms,
    }


def percent(numerator: int, denominator: int) -> str:
    return f"{100 * numerator / denominator:.1f}%" if denominator else "N/A"


def write_report(results: list[dict[str, Any]], model: str, total_samples: int) -> None:
    count = len(results)
    tool_correct = sum(result["tool_correct"] for result in results)
    argument_results = [result for result in results if result["arguments_checked"]]
    argument_correct = sum(result["arguments_correct"] for result in argument_results)
    latencies = sorted(result["elapsed_ms"] for result in results)
    average_ms = sum(latencies) / count if count else 0
    p95_ms = latencies[math.ceil(0.95 * count) - 1] if count else 0
    failures = [
        result
        for result in results
        if not result["tool_correct"]
        or (result["arguments_checked"] and not result["arguments_correct"])
    ]

    report_lines = [
        "# Agent 离线评测报告",
        "",
        f"- 运行时间：{datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"- 模型：`{model}`",
        f"- 已评测样本：{count}/{total_samples}",
        "- 数据隔离：临时 SQLite 任务库与临时 LangGraph checkpoint；操作预览不会确认写入任务。",
        "",
        "## 核心指标",
        "",
        "| 指标 | 结果 |",
        "| --- | ---: |",
        f"| Tool Call Accuracy | {percent(tool_correct, count)} ({tool_correct}/{count}) |",
        f"| Argument Accuracy | {percent(argument_correct, len(argument_results))} ({argument_correct}/{len(argument_results)}) |",
        f"| 平均响应延迟 | {average_ms:.0f} ms |",
        f"| P95 响应延迟 | {p95_ms:.0f} ms |",
        "",
        "## 逐样本结果",
        "",
        "| ID | 输入 | 期望工具 | 实际工具与参数 | 工具正确 | 参数正确 | 耗时 |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for result in results:
        actual_calls = result["actual"].get("tool_calls", [])
        compact_calls = json.dumps(actual_calls, ensure_ascii=False)
        compact_calls = compact_calls.replace("|", "\\|").replace("\n", " ")
        report_lines.append(
            f"| {result['id']} | {result['query']} | {result['expected_tool']} "
            f"| `{compact_calls}` | {result['tool_correct']} "
            f"| {result['arguments_correct']} | {result['elapsed_ms']:.0f} ms |"
        )
    report_lines.extend(
        [
            "",
            f"## Bad Cases（{len(failures)}）",
        ]
    )
    if not failures:
        report_lines.extend(["", "没有失败样本。"])
    for failure in failures:
        report_lines.extend(
            [
                "",
                f"### {failure['id']} — {failure['category']}",
                "",
                f"- 输入：{failure['query']}",
                f"- 期望工具：`{failure['expected_tool']}`",
                f"- 期望字段：`{json.dumps(failure['expected_fields'], ensure_ascii=False)}`",
                f"- 工具选择正确：{failure['tool_correct']}",
                f"- 参数正确：{failure['arguments_correct']}",
                f"- 耗时：{failure['elapsed_ms']:.0f} ms",
            ]
        )
        if failure["error"]:
            report_lines.append(f"- 错误：{failure['error']}")
        report_lines.extend(
            [
                "",
                "实际输出：",
                "",
                "```json",
                json.dumps(failure["actual"], ensure_ascii=False, indent=2),
                "```",
            ]
        )
    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")


def load_backend_modules(temp_dir: Path) -> tuple[Any, Any]:
    sys.path.insert(0, str(PROJECT_ROOT))
    os.environ["TASK_DATABASE_PATH"] = str(temp_dir / "tasks.db")
    os.environ["LANGGRAPH_CHECKPOINT_PATH"] = str(temp_dir / "checkpoints.db")
    from backend import agent, main

    return agent, main


def run_evaluation(samples: list[dict[str, Any]], limit: int | None = None) -> None:
    selected_samples = samples[:limit] if limit else samples
    with tempfile.TemporaryDirectory(prefix="vibe-agent-eval-") as temp_name:
        agent_module, main_module = load_backend_modules(Path(temp_name))
        try:
            main_module.initialize_database()
            _, _, model = agent_module.get_client_configuration()
            run_date = date.today()
            results = [
                sample_result(sample, agent_module, main_module, run_date)
                for sample in selected_samples
            ]
            write_report(results, model, len(samples))
        finally:
            agent_module._checkpoint_connection.close()

    print(f"Evaluated {len(selected_samples)} samples. Report: {REPORT_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run offline LangGraph Agent evaluation.")
    parser.add_argument(
        "--limit",
        type=int,
        help="Evaluate only the first N samples (uses the real configured LLM).",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate dataset shape without importing the Agent or calling an LLM.",
    )
    args = parser.parse_args()
    samples = load_dataset()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.validate_only:
        print(f"Dataset valid: {len(samples)} samples across 5 categories.")
        return
    run_evaluation(samples, args.limit)


if __name__ == "__main__":
    main()
