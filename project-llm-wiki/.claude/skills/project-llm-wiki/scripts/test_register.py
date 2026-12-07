import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("register", Path(__file__).with_name("openwiki-local-register.py"))
register = importlib.util.module_from_spec(spec)
spec.loader.exec_module(register)


class RegistrationTests(unittest.TestCase):
    def test_refuses_unrelated_or_unlabelled_runner(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            settings = {"gitHubUrl": "https://github.com/account/repo", "agentId": 10, "agentName": "local"}
            (path / ".runner").write_text(json.dumps(settings), encoding="utf-8-sig")
            reply = {"name": "local", "labels": [{"name": "openwiki-local"}], "os": register.platform.system(),
                     "status": "online"}
            with patch.object(register, "github", return_value=reply):
                self.assertEqual(register.runner_id(path, "account/repo"), (10, "online"))
                with self.assertRaisesRegex(ValueError, "different repository"):
                    register.runner_id(path, "account/other")
                reply["labels"] = [{"name": "self-hosted"}]
                with self.assertRaisesRegex(ValueError, "required label"):
                    register.runner_id(path, "account/repo")

    def test_replaces_local_config_as_utf8(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "project" / "project.json"
            register.save(path, {"checkout": "Код"})
            register.save(path, {"checkout": "Проект"})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"checkout": "Проект"})
