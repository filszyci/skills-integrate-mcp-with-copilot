import importlib
import json
import os
import tempfile
import unittest
from pathlib import Path


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage_path = Path(self.temp_dir.name) / "activities.json"
        os.environ["ACTIVITIES_STORAGE_PATH"] = str(self.storage_path)

        from src import app

        self.app_module = importlib.reload(app)

    def tearDown(self):
        os.environ.pop("ACTIVITIES_STORAGE_PATH", None)
        self.temp_dir.cleanup()

    def test_signup_persists_after_reload(self):
        email = "restart-test@mergington.edu"
        response = self.app_module.signup_for_activity("Chess Club", email)

        self.assertIn(email, self.app_module.activities["Chess Club"]["participants"])
        self.assertIn(email, json.loads(self.storage_path.read_text(encoding="utf-8"))["Chess Club"]["participants"])

        reloaded = importlib.reload(self.app_module)
        self.assertIn(email, reloaded.activities["Chess Club"]["participants"])

        unregister_response = reloaded.unregister_from_activity("Chess Club", email)
        reloaded_again = importlib.reload(reloaded)
        self.assertNotIn(email, reloaded_again.activities["Chess Club"]["participants"])
        self.assertIn("Signed up", response["message"])
        self.assertIn("Unregistered", unregister_response["message"])

    def test_corrupt_storage_raises_clear_error(self):
        self.storage_path.write_text("{invalid", encoding="utf-8")

        with self.assertRaisesRegex(RuntimeError, "contains invalid JSON"):
            importlib.reload(self.app_module)

    def test_missing_storage_is_created_from_defaults(self):
        self.assertTrue(self.storage_path.exists())
        data = json.loads(self.storage_path.read_text(encoding="utf-8"))
        self.assertIn("Chess Club", data)


if __name__ == "__main__":
    unittest.main()
