import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from backend import agent, main


class PreferenceMemoryIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(self.temp_dir.name)
        self.database_patch = patch.object(main, "DATABASE_PATH", temp_path / "tasks.db")
        self.database_patch.start()
        main.initialize_database()

        self.checkpoint_connection = sqlite3.connect(
            temp_path / "checkpoints.db",
            check_same_thread=False,
        )
        self.checkpointer = SqliteSaver(self.checkpoint_connection)
        self.checkpointer.setup()
        self.graph_patch = patch.object(
            agent,
            "agent_graph",
            agent.build_graph(self.checkpointer),
        )
        self.graph_patch.start()
        self.model_patch = patch.object(agent, "get_agent_model", self.get_model)
        self.model_patch.start()

    def tearDown(self) -> None:
        self.model_patch.stop()
        self.graph_patch.stop()
        self.checkpoint_connection.close()
        self.database_patch.stop()
        self.temp_dir.cleanup()

    @staticmethod
    def get_model(use_vision_model: bool = False) -> "PreferenceTestModel":
        _ = use_vision_model
        return PreferenceTestModel()

    def test_preference_applies_to_task_in_another_thread(self) -> None:
        first_reply = agent.run_agent_message(
            "记住：以后论文相关的任务默认设为高优先级",
            "thread-a",
            [],
        )

        self.assertEqual(first_reply["pending_actions"], [])
        self.assertEqual(len(main.get_preferences()), 1)

        second_reply = agent.run_agent_message(
            "帮我新建一个改论文引言的任务",
            "thread-b",
            [],
        )
        self.assertEqual(
            second_reply["pending_actions"][0]["tasks"][0]["priority"],
            "high",
        )

        forget_reply = agent.run_agent_message(
            "请忘记论文偏好",
            "thread-c",
            [],
        )
        self.assertEqual(forget_reply["pending_actions"], [])
        self.assertEqual(main.get_preferences(), [])

        self.assertTrue(main.save_preference_record("论文任务使用高优先级"))
        self.assertFalse(main.save_preference_record("论文任务使用高优先级"))
        preferences = main.list_preferences()
        self.assertEqual(preferences[0].content, "论文任务使用高优先级")
        main.delete_preference(preferences[0].id)
        self.assertEqual(main.list_preferences(), [])


class PreferenceTestModel:
    def invoke(self, messages: list[object]) -> AIMessage:
        system_prompt = str(messages[0].content)
        latest_user_message = next(
            message for message in reversed(messages) if isinstance(message, HumanMessage)
        )
        previous_tool_messages = [
            message for message in messages if isinstance(message, ToolMessage)
        ]

        if latest_user_message.content.startswith("记住："):
            if previous_tool_messages:
                return AIMessage(content="已经记住这个长期偏好。")
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "save_preference",
                        "args": {"content": "论文相关任务默认设为高优先级"},
                        "id": "save-preference-call",
                        "type": "tool_call",
                    }
                ],
            )

        if latest_user_message.content == "帮我新建一个改论文引言的任务":
            if "论文相关任务默认设为高优先级" not in system_prompt:
                raise AssertionError("Long-term preference was missing from the prompt")
            if previous_tool_messages:
                return AIMessage(content="已准备任务，请确认执行。")
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "create_tasks",
                        "args": {
                            "tasks": [
                                {
                                    "title": "修改论文引言",
                                    "description": "",
                                    "priority": "high",
                                    "dueDate": None,
                                }
                            ]
                        },
                        "id": "create-task-call",
                        "type": "tool_call",
                    }
                ],
            )

        if latest_user_message.content == "请忘记论文偏好":
            if previous_tool_messages:
                return AIMessage(content="已经忘记论文偏好。")
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "delete_preference",
                        "args": {"keyword": "论文"},
                        "id": "delete-preference-call",
                        "type": "tool_call",
                    }
                ],
            )

        raise AssertionError("Unexpected test model input")


if __name__ == "__main__":
    unittest.main()
