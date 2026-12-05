import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import main


class AccessTokenTests(unittest.TestCase):
    def test_api_is_open_when_token_is_not_configured(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(main, "DATABASE_PATH", Path(temp_dir) / "tasks.db"):
                with patch.dict(os.environ):
                    os.environ.pop("APP_ACCESS_TOKEN", None)
                    with TestClient(main.app) as client:
                        self.assertEqual(client.get("/api/tasks").status_code, 200)
                        self.assertEqual(client.get("/api/health").status_code, 200)

    def test_configured_token_protects_api_and_verify_endpoint(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(main, "DATABASE_PATH", Path(temp_dir) / "tasks.db"):
                with patch.dict(os.environ, {"APP_ACCESS_TOKEN": "test-secret"}):
                    with TestClient(main.app) as client:
                        self.assertEqual(client.get("/api/tasks").status_code, 401)
                        self.assertEqual(
                            client.get(
                                "/api/tasks",
                                headers={"X-Access-Token": "incorrect"},
                            ).status_code,
                            401,
                        )
                        self.assertEqual(
                            client.get(
                                "/api/tasks",
                                headers={"X-Access-Token": "test-secret"},
                            ).status_code,
                            200,
                        )
                        self.assertEqual(
                            client.post(
                                "/api/auth/verify",
                                headers={"X-Access-Token": "test-secret"},
                            ).json(),
                            {"valid": True},
                        )
                        self.assertEqual(client.get("/api/health").status_code, 200)
                        preflight = client.options(
                            "/api/tasks",
                            headers={
                                "Origin": "http://localhost:5173",
                                "Access-Control-Request-Method": "GET",
                            },
                        )
                        self.assertEqual(preflight.status_code, 200)


if __name__ == "__main__":
    unittest.main()
