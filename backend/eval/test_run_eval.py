import unittest
from datetime import date, timedelta
import tempfile
from pathlib import Path
from unittest.mock import patch

from backend.eval.run_eval import (
    fields_are_correct,
    load_dataset,
    tool_call_is_correct,
    write_report,
)


class OfflineEvaluationTests(unittest.TestCase):
    def test_dataset_has_thirty_balanced_samples(self) -> None:
        samples = load_dataset()
        self.assertEqual(len(samples), 30)
        categories = {sample["category"] for sample in samples}
        self.assertEqual(len(categories), 5)
        for category in categories:
            self.assertEqual(
                sum(sample["category"] == category for sample in samples),
                6,
            )

    def test_none_tool_expectation_rejects_unexpected_calls(self) -> None:
        self.assertTrue(tool_call_is_correct("none", []))
        self.assertFalse(
            tool_call_is_correct(
                "none",
                [{"name": "create_tasks", "args": {"tasks": []}}],
            )
        )

    def test_relative_datetime_fields_are_checked(self) -> None:
        today = date(2026, 12, 5)
        sample = {
            "expected_tool": "create_tasks",
            "expected_fields": {
                "due_date_offset_days": 1,
                "due_date_time": "20:00",
            },
        }
        due_date = (today + timedelta(days=1)).isoformat() + " 20:00"
        calls = [
            {
                "name": "create_tasks",
                "args": {
                    "tasks": [
                        {
                            "title": "组会",
                            "dueDate": due_date,
                        }
                    ]
                },
            }
        ]
        self.assertTrue(fields_are_correct(sample, calls, today))

    def test_report_contains_metrics_and_per_sample_arguments(self) -> None:
        result = {
            "id": "sample-1",
            "category": "single_create",
            "query": "明天晚上8点开组会",
            "expected_tool": "create_tasks",
            "expected_fields": {"due_date_time": "20:00"},
            "actual": {
                "tool_calls": [
                    {
                        "name": "create_tasks",
                        "args": {"tasks": [{"dueDate": "2026-12-06 20:00"}]},
                    }
                ]
            },
            "error": None,
            "tool_correct": True,
            "arguments_checked": True,
            "arguments_correct": True,
            "elapsed_ms": 125,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.md"
            with patch("backend.eval.run_eval.REPORT_PATH", report_path):
                write_report([result], "test-model", 30)
            report = report_path.read_text(encoding="utf-8")

        self.assertIn("Tool Call Accuracy", report)
        self.assertIn("明天晚上8点开组会", report)
        self.assertIn("2026-12-06 20:00", report)
        self.assertIn("Bad Cases（0）", report)


if __name__ == "__main__":
    unittest.main()
