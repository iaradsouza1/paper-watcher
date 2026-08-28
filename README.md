# paper-watcher

`paper-watcher` generates independent weekly literature-watch projects for Codex. Each generated project has its own:

- research topic and screening rules;
- journal, preprint, and index source list;
- extraction fields and report templates;
- local deduplication state;
- dedicated Notion parent page and Keychain token name;
- page-scoped publisher with safety tests;
- recurring-task prompt.

The generator uses only the Python standard library. The generated watch performs live literature discovery when Codex runs its recurring task; the generator itself does not search papers or contact Notion.

You can run it directly from this folder or optionally install the local utility with `python3 -m pip install .` and use the `paper-watcher` command.

## Why one folder per watch

Keep every research theme in a separate folder. A watch's publisher contains its expected Notion page ID in code and also verifies the same ID in `config/delivery.json`. Each watch receives a unique macOS Keychain service name. This limits accidental cross-talk between topics and Notion pages.

The Notion integration must also be restricted in Notion's **Content access** settings to that parent page. The local checks are defense in depth; Notion's own page grant is the authoritative access boundary.

## Create a watch

From this folder:

```bash
python3 scripts/create_watch.py \
  --slug neuroimmune-aging \
  --name "Neuroimmune Aging Watch" \
  --topic "neuroimmune mechanisms of human brain aging" \
  --notion-page-id 11111111-2222-3333-4444-555555555555 \
  --notion-page-title "Neuroimmune Aging" \
  --notion-page-url "https://app.notion.com/p/Neuroimmune-Aging-11111111222233334444555555555555" \
  --output ../neuroimmune-aging-watch
```

The destination must be new or empty. The generator refuses to overwrite an existing project.

## Configure the generated watch

Open its `SETUP_CHECKLIST.md`, then:

1. Fill `config/sources.json` with the journals, preprint servers, and fallback indexes for the theme.
2. Define the inclusion and exclusion rules in `config/screening.md`.
3. Adjust `config/extraction.json` and the two report templates.
4. Create a dedicated internal Notion integration, grant it access only to the chosen parent page, and store its token using `scripts/setup_notion_token.sh`.
5. Set `config/watch.json` to `"status": "ready"`, then run the local configuration validator, tests, and connection check.
6. Run one manual watch successfully before enabling automatic publishing.
7. Create the weekly task in Codex with the generated folder as its working directory and `TASK_PROMPT.md` as its instructions.

The folder configures the work; Codex owns the recurring schedule. A local scheduled task needs the computer and Codex app available at run time.

## Verify the generator

```bash
python3 -m unittest discover -s tests -v
```

## Security model

- No Notion token is written to a file, prompt, report, or log.
- Tokens are read from macOS Keychain; each watch also gets its own uniquely named environment-variable fallback for temporary testing.
- The Notion URL and page ID must match when a watch is generated.
- Exactly one parent page ID is allowlisted.
- The parent ID is embedded in the publisher and independently stored in delivery configuration.
- Browser delivery is prohibited.
- Only Markdown files under `outputs/notion/` may be published.
- The publisher can read the configured parent and its children only for connection validation and duplicate prevention; it never searches the workspace.
- The destination page title must match the configured title before publishing.
- Duplicate weekly page titles are treated as already delivered.

These controls prevent accidental redirection by configuration edits. They cannot grant less access than the underlying Notion integration token has, so always keep the integration's Notion **Content access** restricted to the intended page.
