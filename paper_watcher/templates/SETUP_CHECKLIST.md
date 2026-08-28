# Setup checklist — __WATCH_NAME__

Keep `automatic_publishing_enabled` set to `false` until every item below is complete.

## 1. Define the scientific watch

- [ ] Confirm `config/watch.json` describes one clear topic.
- [ ] Add the journal watchlist to `config/sources.json`.
- [ ] Add relevant preprint lanes such as bioRxiv or medRxiv when appropriate.
- [ ] Keep PubMed and Europe PMC as discovery fallbacks where relevant.
- [ ] Replace the prompts in `config/screening.md` with explicit inclusion and exclusion rules.
- [ ] Adjust `config/extraction.json` and both output templates.
- [ ] Set `config/watch.json` to `"status": "ready"` after the scientific configuration is complete.

## 2. Restrict the Notion connection

- [ ] Create a dedicated Notion internal integration for this watch.
- [ ] Enable only the capabilities needed to read the parent/child list and insert page content and properties.
- [ ] In Notion's integration settings, grant **Content access** only to `__NOTION_PAGE_TITLE__`.
- [ ] Confirm no workspace root, teamspace root, or other page is listed.
- [ ] Confirm the page shown in Notion is `__NOTION_PAGE_ID__`.
- [ ] Run `scripts/setup_notion_token.sh` and paste the token only into the hidden Terminal prompt.

## 3. Verify before publishing

- [ ] Run `python3 scripts/validate_watch.py`.
- [ ] Run `python3 -m unittest discover -s tests -v`.
- [ ] Run `python3 scripts/notion_publisher.py validate`.
- [ ] Run `python3 scripts/notion_publisher.py check` and confirm the returned page title.
- [ ] Complete one manual literature scan and inspect both local Markdown outputs.
- [ ] Dry-run the payload with `python3 scripts/notion_publisher.py publish outputs/notion/YYYY-MM-DD.md --dry-run`.
- [ ] Publish the test payload and verify that exactly one child page appeared under the intended parent.
- [ ] Change `automatic_publishing_enabled` to `true` only after the manual test succeeds.

## 4. Create the weekly Codex task

- [ ] Use this folder as the task's working directory.
- [ ] Use `TASK_PROMPT.md` as the recurring instructions.
- [ ] Choose the weekday, time, and time zone in Codex.
- [ ] Keep the computer and Codex available when the local scheduled task is due.
