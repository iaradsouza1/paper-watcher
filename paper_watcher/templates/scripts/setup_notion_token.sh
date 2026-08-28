#!/bin/zsh
set -euo pipefail

watch_dir="$(cd "$(dirname "$0")/.." && pwd)"
keychain_service="__KEYCHAIN_SERVICE__"
keychain_account="$(id -un)"

echo "The token will be stored in your macOS login Keychain."
echo "It will not be written to this project or displayed in the terminal."
/usr/bin/security add-generic-password \
  -U \
  -a "$keychain_account" \
  -s "$keychain_service" \
  -l "__WATCH_NAME__ — Notion token" \
  -w

cd "$watch_dir"
/usr/bin/python3 scripts/notion_publisher.py check

