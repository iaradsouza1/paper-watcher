#!/usr/bin/env python3
"""Publish one Markdown report under one compiled-in Notion parent page."""

from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DELIVERY_CONFIG = PROJECT_ROOT / "config" / "delivery.json"
NOTION_OUTPUT_DIR = (PROJECT_ROOT / "outputs" / "notion").resolve()
NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_API_VERSION = "2026-03-11"
EXPECTED_PARENT_PAGE_ID = "__NOTION_PAGE_ID__"
EXPECTED_PARENT_TITLE = "__NOTION_PAGE_TITLE__"
KEYCHAIN_SERVICE = "__KEYCHAIN_SERVICE__"
TOKEN_ENV_NAME = "__ENV_TOKEN_NAME__"
TITLE_PATTERN = re.compile(r"^#\s+(\d{4}-\d{2}-\d{2} — \d+ papers)\s*$")


class PublisherError(RuntimeError):
    """A safe, user-readable publishing failure."""


def normalize_page_id(value: str) -> str:
    normalized = re.sub(r"[^0-9a-f]", "", value.lower())
    if len(normalized) != 32 or not re.fullmatch(r"[0-9a-f]{32}", normalized):
        raise PublisherError("Notion page ID must contain exactly 32 hexadecimal characters.")
    return normalized


def canonical_page_id(value: str) -> str:
    normalized = normalize_page_id(value)
    return (
        f"{normalized[:8]}-{normalized[8:12]}-{normalized[12:16]}-"
        f"{normalized[16:20]}-{normalized[20:]}"
    )


def load_delivery_config(path: Path = DELIVERY_CONFIG) -> Dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublisherError(f"Cannot read delivery configuration: {exc}") from exc

    if config.get("provider") != "notion":
        raise PublisherError("Delivery provider must be 'notion'.")
    if config.get("mode") != "page_scoped_internal_integration":
        raise PublisherError("Delivery mode must remain page_scoped_internal_integration.")
    if config.get("browser_fallback_allowed") is not False:
        raise PublisherError("Browser fallback must remain disabled.")
    if config.get("notion_api_version") != NOTION_API_VERSION:
        raise PublisherError("The configured Notion API version does not match the publisher.")

    parent = config.get("parent_page", {})
    parent_id = parent.get("page_id")
    parent_title = parent.get("title")
    allowlist = config.get("allowed_page_ids")
    credential = config.get("credential", {})
    if not isinstance(parent_id, str):
        raise PublisherError("A Notion parent page ID is required.")
    if not isinstance(allowlist, list) or len(allowlist) != 1:
        raise PublisherError("Exactly one Notion parent page must be allowlisted.")
    if normalize_page_id(parent_id) != normalize_page_id(str(allowlist[0])):
        raise PublisherError("Configured parent page does not exactly match the allowlist.")
    if normalize_page_id(parent_id) != normalize_page_id(EXPECTED_PARENT_PAGE_ID):
        raise PublisherError("Refusing to target a page other than the compiled-in parent.")
    if parent_title != EXPECTED_PARENT_TITLE:
        raise PublisherError("Configured parent title does not match the compiled-in title.")
    if credential.get("service") != KEYCHAIN_SERVICE:
        raise PublisherError("Configured Keychain service does not match this watcher.")
    if credential.get("environment_fallback") != TOKEN_ENV_NAME:
        raise PublisherError("Configured token environment variable does not match this watcher.")
    if credential.get("stored_in_project") is not False:
        raise PublisherError("The Notion credential must not be stored in the project.")
    return config


def read_keychain_token() -> Optional[str]:
    if sys.platform != "darwin":
        return None
    try:
        result = subprocess.run(
            [
                "/usr/bin/security",
                "find-generic-password",
                "-a",
                getpass.getuser(),
                "-s",
                KEYCHAIN_SERVICE,
                "-w",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def get_token() -> str:
    token = os.environ.get(TOKEN_ENV_NAME) or read_keychain_token()
    if not token:
        raise PublisherError(
            "No Notion token found. Run scripts/setup_notion_token.sh in Terminal first."
        )
    return token


def notion_request(
    token: str,
    method: str,
    path: str,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if not path.startswith("/"):
        raise PublisherError("Invalid Notion API path.")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{NOTION_API_BASE}{path}",
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Notion-Version": NOTION_API_VERSION,
            "User-Agent": "paper-watcher/__WATCH_SLUG__/0.1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            data = json.loads(exc.read().decode("utf-8"))
            detail = str(data.get("message") or data.get("code") or "")
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
        suffix = f": {detail}" if detail else ""
        raise PublisherError(f"Notion API returned HTTP {exc.code}{suffix}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise PublisherError(f"Cannot reach the Notion API: {exc}") from exc


def extract_page_title(page: Dict[str, Any]) -> str:
    for prop in page.get("properties", {}).values():
        if prop.get("type") == "title":
            return "".join(item.get("plain_text", "") for item in prop.get("title", []))
    return ""


def check_connection(config: Dict[str, Any], token: str) -> Dict[str, Any]:
    parent_id = config["parent_page"]["page_id"]
    page = notion_request(token, "GET", f"/pages/{canonical_page_id(parent_id)}")
    if normalize_page_id(str(page.get("id", ""))) != normalize_page_id(parent_id):
        raise PublisherError("Notion returned a page other than the allowlisted parent.")
    returned_title = extract_page_title(page)
    if returned_title != EXPECTED_PARENT_TITLE:
        raise PublisherError(
            f"Notion parent title mismatch: expected {EXPECTED_PARENT_TITLE!r}, got {returned_title!r}."
        )
    return page


def ensure_source_is_allowlisted(path: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(NOTION_OUTPUT_DIR)
    except ValueError as exc:
        raise PublisherError(
            f"Report must be inside {NOTION_OUTPUT_DIR}; refusing {resolved}."
        ) from exc
    if resolved.suffix.lower() != ".md" or not resolved.is_file():
        raise PublisherError("Notion report must be an existing Markdown file.")
    return resolved


def split_title_and_body(source: Path, markdown: str) -> Tuple[str, str]:
    lines = markdown.splitlines()
    if not lines:
        raise PublisherError("The Notion report is empty.")
    match = TITLE_PATTERN.match(lines[0])
    if not match:
        raise PublisherError("The first line must be '# YYYY-MM-DD — N papers'.")
    title = match.group(1)
    if source.stem != title[:10]:
        raise PublisherError("The report filename date must match its page-title date.")
    body_lines = lines[1:]
    while body_lines and not body_lines[0].strip():
        body_lines.pop(0)
    body = "\n".join(body_lines).rstrip() + "\n"
    if not body.strip():
        raise PublisherError("The Notion report body is empty.")
    return title, body


def iter_parent_children(token: str, parent_id: str) -> Iterable[Dict[str, Any]]:
    cursor: Optional[str] = None
    while True:
        query = {"page_size": "100"}
        if cursor:
            query["start_cursor"] = cursor
        path = (
            f"/blocks/{urllib.parse.quote(canonical_page_id(parent_id))}/children?"
            + urllib.parse.urlencode(query)
        )
        page = notion_request(token, "GET", path)
        yield from page.get("results", [])
        if not page.get("has_more"):
            break
        cursor = page.get("next_cursor")
        if not cursor:
            raise PublisherError("Notion returned an invalid pagination cursor.")


def find_existing_child(token: str, parent_id: str, title: str) -> Optional[Dict[str, Any]]:
    for block in iter_parent_children(token, parent_id):
        if block.get("type") == "child_page" and block.get("child_page", {}).get("title") == title:
            return block
    return None


def write_receipt(
    source: Path,
    parent_id: str,
    title: str,
    page: Dict[str, Any],
    duplicate: bool,
) -> Path:
    receipt_path = source.with_suffix(".receipt.json")
    receipt = {
        "schema_version": 1,
        "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": str(source.relative_to(PROJECT_ROOT)),
        "title": title,
        "parent_page_id": canonical_page_id(parent_id),
        "page_id": canonical_page_id(str(page["id"])),
        "url": page.get("url"),
        "duplicate_prevented": duplicate,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt_path


def publish_report(
    config: Dict[str, Any],
    token: str,
    source: Path,
    dry_run: bool = False,
    manual: bool = False,
) -> Dict[str, Any]:
    source = ensure_source_is_allowlisted(source)
    title, body = split_title_and_body(source, source.read_text(encoding="utf-8"))
    parent_id = config["parent_page"]["page_id"]

    if dry_run:
        return {
            "status": "dry_run",
            "source": str(source),
            "title": title,
            "parent_page_id": canonical_page_id(parent_id),
        }
    if config.get("automatic_publishing_enabled") is not True and not manual:
        raise PublisherError(
            "Automatic publishing is disabled. Use --manual only for an intentional test publish."
        )

    check_connection(config, token)
    existing = find_existing_child(token, parent_id, title)
    if existing:
        page_id = canonical_page_id(str(existing["id"]))
        page = {"id": page_id, "url": f"https://www.notion.so/{normalize_page_id(page_id)}"}
        receipt = write_receipt(source, parent_id, title, page, duplicate=True)
        return {"status": "already_exists", "receipt": str(receipt), **page}

    payload = {
        "parent": {"type": "page_id", "page_id": canonical_page_id(parent_id)},
        "properties": {
            "title": {
                "type": "title",
                "title": [{"type": "text", "text": {"content": title}}],
            }
        },
        "markdown": body,
    }
    page = notion_request(token, "POST", "/pages", payload)
    returned_parent = page.get("parent", {}).get("page_id")
    if normalize_page_id(str(returned_parent or "")) != normalize_page_id(parent_id):
        raise PublisherError("Created page did not report the allowlisted parent ID.")
    receipt = write_receipt(source, parent_id, title, page, duplicate=False)
    return {
        "status": "created",
        "page_id": canonical_page_id(str(page["id"])),
        "url": page.get("url"),
        "receipt": str(receipt),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Publish a report only under __NOTION_PAGE_TITLE__."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate", help="Validate local destination and safety settings.")
    subparsers.add_parser("check", help="Verify API access and the exact parent-page title.")
    publish = subparsers.add_parser("publish", help="Create one Notion child page.")
    publish.add_argument("report", type=Path, help="Markdown file under outputs/notion/.")
    publish.add_argument(
        "--dry-run", action="store_true", help="Validate locally without using the token or network."
    )
    publish.add_argument(
        "--manual",
        action="store_true",
        help="Allow one intentional test publish while automatic publishing is disabled.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_delivery_config()
        if args.command == "validate":
            result: Dict[str, Any] = {
                "status": "valid",
                "parent_page_id": canonical_page_id(config["parent_page"]["page_id"]),
                "parent_title": config["parent_page"]["title"],
                "automatic_publishing_enabled": config["automatic_publishing_enabled"],
            }
        elif args.command == "check":
            page = check_connection(config, get_token())
            result = {
                "status": "connected",
                "parent_page_id": canonical_page_id(str(page["id"])),
                "parent_title": extract_page_title(page),
            }
        else:
            token = "" if args.dry_run else get_token()
            result = publish_report(
                config,
                token,
                args.report,
                dry_run=args.dry_run,
                manual=args.manual,
            )
        print(json.dumps(result, indent=2))
        return 0
    except PublisherError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
