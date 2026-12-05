import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from backend import main
from backend.agent import TaskChanges, TaskProposal


def task_payload(due_date: str | None) -> dict[str, object]:
    return {
        "title": "Due date validation",
        "description": "",
        "status": "todo",
        "priority": "medium",
        "dueDate": due_date,
        "createdAt": "2026-12-05T00:00:00Z",
    }


class DueDateValidationTests(unittest.TestCase):
    def test_api_and_agent_models_accept_date_and_minute_precision(self) -> None:
        for value in ("2026-12-06", "2026-12-06 20:00", None):
            with self.subTest(value=value):
                task = main.TaskCreate.model_validate(task_payload(value))
                proposal = TaskProposal(title="Follow-up", dueDate=value)
                self.assertEqual(task.dueDate, value)
                self.assertEqual(proposal.dueDate, value)

        self.assertEqual(TaskChanges(dueDate="2026-12-06 15:30").dueDate, "2026-12-06 15:30")

    def test_invalid_calendar_dates_and_times_are_rejected(self) -> None:
        for value in (
            "2026-02-29",
            "2026-12-06 24:00",
            "2026-12-06 20:60",
            "2026-12-06T20:00",
            "2026-12-06 20:00:00",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    main.TaskCreate.model_validate(task_payload(value))

    def test_sqlite_round_trip_preserves_legacy_and_timed_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "tasks.db"
            with patch.object(main, "DATABASE_PATH", database_path):
                main.initialize_database()
                legacy_task = main.create_task(
                    main.TaskCreate.model_validate(task_payload("2026-12-06"))
                )
                timed_task = main.create_task(
                    main.TaskCreate.model_validate(task_payload("2026-12-06 20:00"))
                )
                updated_task = main.update_task(
                    timed_task.id,
                    main.TaskUpdate.model_validate(
                        {
                            **task_payload("2026-12-07 15:30"),
                            "title": "Updated deadline",
                        }
                    ),
                )

                self.assertEqual(legacy_task.dueDate, "2026-12-06")
                self.assertEqual(updated_task.dueDate, "2026-12-07 15:30")


if __name__ == "__main__":
    unittest.main()
