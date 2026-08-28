# Recurring task instructions — __WATCH_NAME__

Run the weekly literature watch for **__WATCH_TOPIC__**.

First run `python3 scripts/validate_watch.py`. If validation fails, stop and report the listed configuration problems. Do not search or publish.

## Inputs

Read these files before searching:

1. `config/watch.json`
2. `config/sources.json`
3. `config/screening.md`
4. `config/extraction.json`
5. `config/report-template.md`
6. `config/notion-template.md`
7. `config/delivery.json`
8. `data/state.json`

## Date window

- On a normal weekly run, search from the configured number of calendar overlap days before the run through the run date, inclusive.
- If `last_successful_run` is older than the normal cadence, search from one day before that date through the run date.
- Use the first online publication or preprint-posting date. Do not classify an older online paper as new because it later received an issue date.

## Discovery

1. Check every active journal and preprint lane in `config/sources.json`.
2. Prefer the configured publisher RSS/eTOC or date-based preprint API.
3. If a feed is absent, blocked, stale, or fails, use its configured fallback and an exact source-name/date query in an active discovery index.
4. Use Crossref only to repair or confirm bibliographic metadata, not as evidence that the discovery set is complete.
5. Use any configured context source only after discovery for interpretation. Never use a synthesis service as proof that all new papers were found.
6. Record source health for every active source, including failures and incomplete coverage.

## Deduplication and versioning

- Deduplicate by normalized DOI first, database or preprint identifier second, and normalized title third.
- Compare candidates with `seen_records` in `data/state.json`.
- Link a preprint to its journal publication when identifiers, titles, and authors establish the relationship.
- Report a revised preprint only when methods, cohort, or results changed materially; state what changed.

## Screening and extraction

- Apply `config/screening.md` exactly.
- Screen title and abstract first, then inspect full text and supplements for likely inclusions.
- Do not use a search-result snippet for methods, sample counts, interventions, platforms, or results.
- Extract every field in `config/extraction.json` plus its `custom_fields`.
- Keep biological samples or participants separate from sections, regions, ROIs, fields of view, cells, spots, and technical replicates.
- Write `Not reported` when the paper does not state a field and `Requires full-text verification` when access prevents confirmation.
- Do not invent papers, metadata, methods, sample counts, or results.

## Outputs and delivery

1. Write the complete report to `outputs/reports/YYYY-MM-DD.md` using `config/report-template.md`.
2. Write the succinct table-based Notion payload to `outputs/notion/YYYY-MM-DD.md` using `config/notion-template.md`.
3. Verify with `python3 scripts/notion_publisher.py validate`. If it fails, stop without accessing Notion.
4. Read `config/delivery.json`. If `automatic_publishing_enabled` is `true`, publish with `python3 scripts/notion_publisher.py publish outputs/notion/YYYY-MM-DD.md`. This script is the only permitted Notion delivery mechanism.
5. If automatic publishing is `false`, keep the local payload and report that it is ready for manual review. Do not publish and do not use a browser fallback.
6. If publishing fails, keep the payload, report delivery as pending, and do not attempt another Notion method. A later run can retry; the publisher prevents duplicate titles.
7. If there are no qualifying primary papers, still write both outputs, title the subpage `YYYY-MM-DD — 0 papers`, and say “No qualifying primary papers this week.”
8. Only after both local outputs are complete—and after delivery succeeds when automatic publishing is enabled—update `data/state.json`:
   - set `last_successful_run` to the run date;
   - append newly reported records with identifier, normalized title, first-online date, classification, report date, and linked preprint/publication identifiers;
   - retain the latest source-health status.
9. Do not add excluded records to `seen_records`.

## Notion boundary

- The only permitted parent is **__NOTION_PAGE_TITLE__** (`__NOTION_PAGE_ID__`).
- Do not access, search, enumerate, or modify any other Notion page.
- The publisher may retrieve only the configured parent and its direct child list to validate scope and prevent duplicate titles.
- Never use a broadly signed-in browser session as a fallback.

## Failure behavior

- Never publish after a partial or failed scan.
- If a critical portion of the active source list fails, label the report partial, do not publish, and do not advance `last_successful_run`.
- Do not relax the screening criteria or invent results to meet a paper count.
