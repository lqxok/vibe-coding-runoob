# Vibe Coding Runoob

Vue 3 + Vite + Tailwind CSS task manager with a FastAPI and SQLite backend.

## Run the backend

Use Python 3.11 or newer:

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
# Edit backend\.env with your OpenAI-compatible provider credentials and model.
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

The task database and LangGraph conversation checkpoints are created as `backend/tasks.db` and `backend/checkpoints.db`. The AI assistant reads `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` from `backend/.env`. Set optional `VISION_MODEL` to a model that supports image inputs for screenshot extraction. Keep this file private; it is excluded from Git.

Set `APP_ACCESS_TOKEN` in `backend/.env` to a long, random value before exposing the API publicly. When set, the frontend prompts for it after a 401 and stores it in browser local storage. Leave it empty for local development. Use HTTPS and restrict CORS origins when deploying; this shared token is not a replacement for transport security or per-user authentication.

## Run the frontend

In another terminal, from the project root:

```powershell
npm install
npm run dev
```

The frontend defaults to `http://127.0.0.1:8001` for the API. To use a different backend, copy `.env.example` to `.env.local`, set `VITE_API_BASE_URL`, and restart Vite.

For a Capacitor device or a deployed frontend, set `VITE_API_BASE_URL` to a backend address reachable from that device, such as the development machine's LAN address or the deployed API URL.

## API

- `GET /api/tasks`
- `POST /api/tasks`
- `PUT /api/tasks/{task_id}`
- `DELETE /api/tasks/{task_id}`
- `POST /api/agent/chat`
- `GET /api/agent/history?thread_id=...`
- `POST /api/agent/confirm`
- `POST /api/auth/verify`
- `GET /api/health` (public health check)
- `GET /api/preferences`
- `DELETE /api/preferences/{preference_id}`

Agent chat requests use `{ "message": "...", "thread_id": "..." }`. Reuse a thread ID to continue its saved conversation and restore its visible history. The confirm endpoint uses `{ "thread_id": "...", "approved": true }`; sending `approved: false` safely cancels the paused operation.

Task `dueDate` values can be `null`, `YYYY-MM-DD`, or `YYYY-MM-DD HH:mm` (24-hour local time, minute precision). Existing date-only values remain valid and need no database migration.

CORS is configured to allow all origins for development. Restrict origins before exposing the API publicly.

The AI assistant can read tasks and propose task changes. Creation, updates, and deletions are only written after the user confirms the preview in the interface. Chat messages and current task data are sent to the configured LLM provider; do not include sensitive information unless that provider is approved for it.

Explicitly saved task preferences are stored in `backend/tasks.db` and apply across agent conversations. List or remove them with the preferences endpoints. Preference saves and removals requested through the assistant take effect immediately without a task confirmation card.

Run the backend preference-memory integration test from the project root with `python -m unittest backend.test_agent_preferences`.

## Agent offline evaluation

Validate the 30-case evaluation dataset without calling the LLM:

```powershell
python -m backend.eval.run_eval --validate-only
```

Run the full evaluation with the configured provider and write metrics plus bad cases to `backend/eval/report.md`:

```powershell
python -m backend.eval.run_eval
```

The evaluator uses temporary task and checkpoint databases, resets its seed tasks for each sample, and does not approve proposed task mutations. LLM requests are real provider calls and may incur usage charges. Use `--limit N` for a smaller run.
