# __WATCH_NAME__

This is an independent `paper-watcher` project for:

> __WATCH_TOPIC__

It was generated on __CREATED_DATE__. Its only permitted Notion destination is [__NOTION_PAGE_TITLE__](__NOTION_PAGE_URL__) (`__NOTION_PAGE_ID__`).

## Configure this watch

- `config/watch.json`: watch identity, cadence, and coverage-window rules.
- `config/sources.json`: journals, preprint servers, indexes, and contextual sources.
- `config/screening.md`: topic-specific inclusion, exclusion, and ranking rules.
- `config/extraction.json`: structured fields to collect from each included paper.
- `config/report-template.md`: detailed local report layout.
- `config/notion-template.md`: succinct Notion layout.
- `config/delivery.json`: locked Notion destination and delivery status.
- `data/state.json`: prior runs and deduplication identifiers.
- `TASK_PROMPT.md`: the instructions for the weekly Codex task.

Follow `SETUP_CHECKLIST.md` before scheduling the task.

## Page scope

The publisher embeds `__NOTION_PAGE_ID__` and refuses any other parent, even if `config/delivery.json` is edited. It validates the configured title, reads only the parent and its child list, and creates at most one child page from a file under `outputs/notion/`.

The Notion integration itself must have **Content access** to __NOTION_PAGE_TITLE__ only. Local checks cannot reduce a token that was granted broader access in Notion.

## Local commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_watch.py
python3 scripts/notion_publisher.py validate
python3 scripts/notion_publisher.py check
python3 scripts/notion_publisher.py publish outputs/notion/YYYY-MM-DD.md --dry-run
```

Do not put the token in this folder. Store it with `scripts/setup_notion_token.sh`.
