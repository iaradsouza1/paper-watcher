import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_watch.py"
SPEC = importlib.util.spec_from_file_location("validate_watch", MODULE_PATH)
validator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(validator)


class WatchValidatorTests(unittest.TestCase):
    def test_new_watch_stays_blocked_until_configured(self):
        errors = validator.validate_project()
        self.assertIn("config/watch.json status must be 'ready'.", errors)
        self.assertIn("At least one journal or preprint lane must be active.", errors)
        self.assertIn("config/screening.md still contains TODO placeholders.", errors)


if __name__ == "__main__":
    unittest.main()

