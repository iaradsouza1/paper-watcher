"""Create an isolated, configurable paper-watcher project."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Optional
from urllib.parse import urlparse


TEMPLATE_ROOT = Path(__file__).resolve().parent / "templates"
SLUG_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
PAGE_ID_PATTERN = re.compile(
    r"(?i)([0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12})"
)
ALLOWED_NOTION_HOSTS = {"app.notion.com", "notion.so", "www.notion.so"}


class ScaffoldError(RuntimeError):
    """A safe, user-readable generator failure."""


@dataclass(frozen=True)
class WatchSpec:
    slug: str
    name: str
    topic: str
    notion_page_id: str
    notion_page_title: str
    notion_page_url: str
    output: Path


def normalize_page_id(value: str) -> str:
    normalized = re.sub(r"[^0-9a-f]", "", value.lower())
    if len(normalized) != 32 or not re.fullmatch(r"[0-9a-f]{32}", normalized):
        raise ScaffoldError("The Notion page ID must contain exactly 32 hexadecimal characters.")
    return normalized


def canonical_page_id(value: str) -> str:
    normalized = normalize_page_id(value)
    return (
        f"{normalized[:8]}-{normalized[8:12]}-{normalized[12:16]}-"
        f"{normalized[16:20]}-{normalized[20:]}"
    )


def validate_notion_url(url: str, expected_page_id: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc.lower() not in ALLOWED_NOTION_HOSTS:
        raise ScaffoldError("The Notion page URL must be an https://app.notion.com or notion.so URL.")
    matches = PAGE_ID_PATTERN.findall(parsed.path)
    if not matches:
        raise ScaffoldError("The Notion page URL does not contain a 32-character page ID.")
    if normalize_page_id(matches[-1]) != normalize_page_id(expected_page_id):
        raise ScaffoldError("The Notion page URL and page ID refer to different pages.")
    return url


def validate_spec(spec: WatchSpec) -> WatchSpec:
    if not SLUG_PATTERN.fullmatch(spec.slug):
        raise ScaffoldError(
            "The slug must use lowercase letters, numbers, and single hyphens; it must start with a letter."
        )
    if not spec.name.strip():
        raise ScaffoldError("A watch name is required.")
    if not spec.topic.strip():
        raise ScaffoldError("A research topic is required.")
    if not spec.notion_page_title.strip():
        raise ScaffoldError("A Notion parent-page title is required.")
    page_id = canonical_page_id(spec.notion_page_id)
    notion_url = validate_notion_url(spec.notion_page_url, page_id)
    return WatchSpec(
        slug=spec.slug,
        name=spec.name.strip(),
        topic=spec.topic.strip(),
        notion_page_id=page_id,
        notion_page_title=spec.notion_page_title.strip(),
        notion_page_url=notion_url,
        output=spec.output.expanduser().resolve(),
    )


def replacements_for(spec: WatchSpec) -> Dict[str, str]:
    return {
        "__WATCH_SLUG__": spec.slug,
        "__WATCH_NAME__": spec.name,
        "__WATCH_TOPIC__": spec.topic,
        "__NOTION_PAGE_ID__": spec.notion_page_id,
        "__NOTION_PAGE_TITLE__": spec.notion_page_title,
        "__NOTION_PAGE_URL__": spec.notion_page_url,
        "__KEYCHAIN_SERVICE__": f"org.openai.codex.paper-watcher.{spec.slug}.notion",
        "__ENV_TOKEN_NAME__": f"PAPER_WATCHER_NOTION_TOKEN_{spec.slug.upper().replace('-', '_')}",
        "__CREATED_DATE__": dt.date.today().isoformat(),
    }


def render_text(text: str, replacements: Dict[str, str]) -> str:
    rendered = text
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)
    leftovers = sorted(set(re.findall(r"__[A-Z][A-Z0-9_]+__", rendered)))
    if leftovers:
        raise ScaffoldError(f"Unresolved template placeholders: {', '.join(leftovers)}")
    return rendered


def template_files() -> Iterable[Path]:
    if not TEMPLATE_ROOT.is_dir():
        raise ScaffoldError(f"Watch template is missing: {TEMPLATE_ROOT}")
    yield from sorted(path for path in TEMPLATE_ROOT.rglob("*") if path.is_file())


def ensure_safe_output(output: Path) -> None:
    if output.exists():
        if not output.is_dir():
            raise ScaffoldError(f"Output exists and is not a directory: {output}")
        if any(output.iterdir()):
            raise ScaffoldError(f"Output directory is not empty; no files were changed: {output}")


def create_watch(spec: WatchSpec) -> Path:
    spec = validate_spec(spec)
    ensure_safe_output(spec.output)
    replacements = replacements_for(spec)
    created_output = not spec.output.exists()
    spec.output.mkdir(parents=True, exist_ok=True)
    try:
        for source in template_files():
            relative = source.relative_to(TEMPLATE_ROOT)
            destination = spec.output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            text = source.read_text(encoding="utf-8")
            destination.write_text(render_text(text, replacements), encoding="utf-8")
            shutil.copymode(source, destination)
        manifest = {
            "generator": "paper-watcher",
            "generator_version": "0.1.0",
            "created_on": dt.date.today().isoformat(),
            "watch_slug": spec.slug,
            "watch_name": spec.name,
            "topic": spec.topic,
            "notion_parent_page_id": spec.notion_page_id,
            "notion_keychain_service": replacements["__KEYCHAIN_SERVICE__"],
        }
        (spec.output / ".paper-watcher.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    except Exception:
        if created_output:
            shutil.rmtree(spec.output, ignore_errors=True)
        raise
    return spec.output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate an isolated weekly literature-watch project."
    )
    parser.add_argument("--slug", required=True, help="Lowercase identifier, e.g. brain-spatial-omics")
    parser.add_argument("--name", required=True, help="Human-readable watch name")
    parser.add_argument("--topic", required=True, help="Research theme to screen for")
    parser.add_argument("--notion-page-id", required=True, help="Dedicated Notion parent-page ID")
    parser.add_argument("--notion-page-title", required=True, help="Dedicated Notion parent-page title")
    parser.add_argument("--notion-page-url", required=True, help="URL of the same Notion parent page")
    parser.add_argument("--output", required=True, type=Path, help="New or empty destination directory")
    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        destination = create_watch(
            WatchSpec(
                slug=args.slug,
                name=args.name,
                topic=args.topic,
                notion_page_id=args.notion_page_id,
                notion_page_title=args.notion_page_title,
                notion_page_url=args.notion_page_url,
                output=args.output,
            )
        )
    except ScaffoldError as exc:
        parser.error(str(exc))
    print(f"Created paper watch: {destination}")
    print("Next: edit config/sources.json and config/screening.md, then follow SETUP_CHECKLIST.md.")


if __name__ == "__main__":
    main()
