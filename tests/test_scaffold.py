import json
import tempfile
import unittest
from pathlib import Path

from paper_watcher.scaffold import ScaffoldError, WatchSpec, create_watch


PAGE_ID = "11111111-2222-3333-4444-555555555555"
PAGE_URL = "https://app.notion.com/p/Test-11111111222233334444555555555555"


class ScaffoldTests(unittest.TestCase):
    def make_spec(self, output: Path, slug: str = "test-watch") -> WatchSpec:
        return WatchSpec(
            slug=slug,
            name="Test Watch",
            topic="a precise research topic",
            notion_page_id=PAGE_ID,
            notion_page_title="Test Parent",
            notion_page_url=PAGE_URL,
            output=output,
        )

    def test_generates_self_contained_watch_without_placeholders(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "generated"
            create_watch(self.make_spec(output))

            self.assertTrue((output / "TASK_PROMPT.md").is_file())
            self.assertTrue((output / "scripts" / "notion_publisher.py").is_file())
            delivery = json.loads((output / "config" / "delivery.json").read_text())
            self.assertEqual(delivery["allowed_page_ids"], [PAGE_ID])

            for path in output.rglob("*"):
                if path.is_file():
                    self.assertNotIn("__WATCH_", path.read_text(encoding="utf-8"))
                    self.assertNotIn("__NOTION_", path.read_text(encoding="utf-8"))

    def test_separate_watches_receive_separate_keychain_services(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = create_watch(self.make_spec(root / "first", "first-watch"))
            second = create_watch(self.make_spec(root / "second", "second-watch"))
            first_script = (first / "scripts" / "setup_notion_token.sh").read_text()
            second_script = (second / "scripts" / "setup_notion_token.sh").read_text()
            first_delivery = json.loads((first / "config" / "delivery.json").read_text())
            second_delivery = json.loads((second / "config" / "delivery.json").read_text())
            self.assertIn("paper-watcher.first-watch.notion", first_script)
            self.assertIn("paper-watcher.second-watch.notion", second_script)
            self.assertNotEqual(first_script, second_script)
            self.assertEqual(
                first_delivery["credential"]["environment_fallback"],
                "PAPER_WATCHER_NOTION_TOKEN_FIRST_WATCH",
            )
            self.assertEqual(
                second_delivery["credential"]["environment_fallback"],
                "PAPER_WATCHER_NOTION_TOKEN_SECOND_WATCH",
            )

    def test_rejects_notion_url_for_different_page(self):
        with tempfile.TemporaryDirectory() as temporary:
            spec = self.make_spec(Path(temporary) / "generated")
            bad = WatchSpec(
                **{
                    **spec.__dict__,
                    "notion_page_url": "https://app.notion.com/p/Other-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                }
            )
            with self.assertRaises(ScaffoldError):
                create_watch(bad)

    def test_refuses_nonempty_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "generated"
            output.mkdir()
            (output / "user-file.txt").write_text("keep me", encoding="utf-8")
            with self.assertRaises(ScaffoldError):
                create_watch(self.make_spec(output))
            self.assertEqual((output / "user-file.txt").read_text(), "keep me")


if __name__ == "__main__":
    unittest.main()
