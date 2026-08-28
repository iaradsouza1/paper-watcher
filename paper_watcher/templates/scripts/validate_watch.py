#!/usr/bin/env python3
"""Fail fast when a generated paper watch is not ready to run."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path, errors: List[str]) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Cannot read {path.name}: {exc}")
        return {}
    if not isinstance(data, dict):
        errors.append(f"{path.name} must contain a JSON object.")
        return {}
    return data


def validate_project(root: Path = PROJECT_ROOT) -> List[str]:
    errors: List[str] = []
    config_dir = root / "config"
    watch = load_json(config_dir / "watch.json", errors)
    sources = load_json(config_dir / "sources.json", errors)
    extraction = load_json(config_dir / "extraction.json", errors)
    state = load_json(root / "data" / "state.json", errors)

    if watch.get("status") != "ready":
        errors.append("config/watch.json status must be 'ready'.")
    topic = watch.get("topic")
    if not isinstance(topic, str) or not topic.strip():
        errors.append("config/watch.json needs a nonempty topic.")
    if sources.get("topic") != topic:
        errors.append("config/sources.json topic must match config/watch.json.")
    overlap = watch.get("weekly_overlap_days")
    if not isinstance(overlap, int) or overlap < 7 or overlap > 31:
        errors.append("weekly_overlap_days must be an integer from 7 through 31.")

    active_sources = []
    for collection_name in ("journals", "preprint_lanes"):
        collection = sources.get(collection_name)
        if not isinstance(collection, list):
            errors.append(f"config/sources.json {collection_name} must be a list.")
            continue
        for index, source in enumerate(collection):
            label = f"{collection_name}[{index}]"
            if not isinstance(source, dict):
                errors.append(f"{label} must be an object.")
                continue
            if source.get("active") is True:
                active_sources.append(source)
                for field in ("name", "primary_route", "fallback_route"):
                    if not isinstance(source.get(field), str) or not source[field].strip():
                        errors.append(f"Active {label} needs a nonempty {field}.")
    if not active_sources:
        errors.append("At least one journal or preprint lane must be active.")

    indexes = sources.get("discovery_indexes")
    if not isinstance(indexes, list) or not any(
        isinstance(item, dict) and item.get("active") is True for item in indexes
    ):
        errors.append("At least one discovery index must be active.")

    screening_path = config_dir / "screening.md"
    try:
        screening = screening_path.read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(f"Cannot read screening.md: {exc}")
    else:
        if "TODO" in screening:
            errors.append("config/screening.md still contains TODO placeholders.")
        if topic and topic not in screening:
            errors.append("config/screening.md must state the configured topic exactly.")

    fields = extraction.get("fields")
    if not isinstance(fields, list) or not fields or not all(
        isinstance(field, str) and field.strip() for field in fields
    ):
        errors.append("config/extraction.json fields must be a nonempty list of names.")
    custom_fields = extraction.get("custom_fields")
    if not isinstance(custom_fields, list):
        errors.append("config/extraction.json custom_fields must be a list.")

    if state.get("seen_records") is not None and not isinstance(state.get("seen_records"), list):
        errors.append("data/state.json seen_records must be a list.")

    for relative in (
        "config/report-template.md",
        "config/notion-template.md",
        "config/delivery.json",
        "scripts/notion_publisher.py",
    ):
        if not (root / relative).is_file():
            errors.append(f"Required file is missing: {relative}")
    return errors


def main() -> int:
    errors = validate_project()
    if errors:
        print("Paper watch is not ready:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Paper watch configuration is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

