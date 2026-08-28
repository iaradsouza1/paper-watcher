import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "notion_publisher.py"
SPEC = importlib.util.spec_from_file_location("notion_publisher", MODULE_PATH)
publisher = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(publisher)


class NotionPublisherTests(unittest.TestCase):
    def valid_config(self):
        return json.loads(publisher.DELIVERY_CONFIG.read_text(encoding="utf-8"))

    def write_config(self, config):
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        with handle:
            json.dump(config, handle)
        path = Path(handle.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def make_report(self, root: Path, date: str = "2026-08-21") -> Path:
        report = root / f"{date}.md"
        report.write_text(
            f"# {date} — 2 papers\n\n| Paper | Finding |\n|---|---|\n| A | B |\n",
            encoding="utf-8",
        )
        return report

    def test_valid_configuration_is_locked_to_compiled_parent(self):
        config = publisher.load_delivery_config()
        self.assertEqual(
            publisher.normalize_page_id(config["parent_page"]["page_id"]),
            publisher.normalize_page_id(publisher.EXPECTED_PARENT_PAGE_ID),
        )
        self.assertEqual(config["allowed_page_ids"], [publisher.EXPECTED_PARENT_PAGE_ID])

    def test_rejects_second_allowlisted_page(self):
        config = self.valid_config()
        config["allowed_page_ids"].append("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
        with self.assertRaises(publisher.PublisherError):
            publisher.load_delivery_config(self.write_config(config))

    def test_rejects_redirect_even_when_parent_and_allowlist_agree(self):
        config = self.valid_config()
        other = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
        config["parent_page"]["page_id"] = other
        config["allowed_page_ids"] = [other]
        with self.assertRaises(publisher.PublisherError):
            publisher.load_delivery_config(self.write_config(config))

    def test_rejects_changed_keychain_service(self):
        config = self.valid_config()
        config["credential"]["service"] = "some.other.watch"
        with self.assertRaises(publisher.PublisherError):
            publisher.load_delivery_config(self.write_config(config))

    def test_rejects_changed_token_environment_variable(self):
        config = self.valid_config()
        config["credential"]["environment_fallback"] = "NOTION_TOKEN"
        with self.assertRaises(publisher.PublisherError):
            publisher.load_delivery_config(self.write_config(config))

    def test_extracts_parent_title(self):
        page = {
            "properties": {
                "Name": {
                    "type": "title",
                    "title": [
                        {"plain_text": "__NOTION_PAGE_TITLE__"},
                    ],
                }
            }
        }
        self.assertEqual(publisher.extract_page_title(page), publisher.EXPECTED_PARENT_TITLE)

    def test_dry_run_accepts_only_report_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_dir = root / "notion"
            report_dir.mkdir()
            report = self.make_report(report_dir)
            original = publisher.NOTION_OUTPUT_DIR
            publisher.NOTION_OUTPUT_DIR = report_dir.resolve()
            self.addCleanup(setattr, publisher, "NOTION_OUTPUT_DIR", original)
            result = publisher.publish_report(self.valid_config(), "", report, dry_run=True)
            self.assertEqual(result["status"], "dry_run")
            self.assertEqual(result["title"], "2026-08-21 — 2 papers")

    def test_rejects_report_outside_output_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            allowed = root / "allowed"
            allowed.mkdir()
            outside = root / "outside"
            outside.mkdir()
            report = self.make_report(outside)
            original = publisher.NOTION_OUTPUT_DIR
            publisher.NOTION_OUTPUT_DIR = allowed.resolve()
            self.addCleanup(setattr, publisher, "NOTION_OUTPUT_DIR", original)
            with self.assertRaises(publisher.PublisherError):
                publisher.ensure_source_is_allowlisted(report)

    def test_live_publish_is_disabled_until_explicitly_enabled(self):
        with tempfile.TemporaryDirectory() as temporary:
            report_dir = Path(temporary)
            report = self.make_report(report_dir)
            original = publisher.NOTION_OUTPUT_DIR
            publisher.NOTION_OUTPUT_DIR = report_dir.resolve()
            self.addCleanup(setattr, publisher, "NOTION_OUTPUT_DIR", original)
            with self.assertRaisesRegex(publisher.PublisherError, "Automatic publishing is disabled"):
                publisher.publish_report(self.valid_config(), "unused", report)


if __name__ == "__main__":
    unittest.main()
