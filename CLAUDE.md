# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Windows CLI tool for browsing and deleting Claude.ai conversations from the command line. It uses the unofficial claude.ai internal API (same endpoints the website uses), authenticated via a `sessionKey` cookie the user copies from their browser.

## Setup & running

```cmd
pip install -r requirements.txt
python main.py
```

On first run the app prompts for a `sessionKey` cookie and saves it to `.env`. On subsequent runs it loads from `.env` automatically.

## Architecture

Five files, each with a single responsibility:

| File | Role |
|------|------|
| `main.py` | Entry point — wires config → API → UI |
| `config.py` | Load/save `sessionKey` from `.env` |
| `api.py` | `ClaudeAPI` class: bootstrap, list, delete |
| `ui.py` | `ConversationListUI` — render loop + keyboard handling |
| `requirements.txt` | `requests`, `rich`, `python-dotenv` |

### API layer (`api.py`)

`ClaudeAPI` wraps three unofficial claude.ai endpoints:

- `GET /api/bootstrap` → extract `org_id` from `account.memberships[0].organization.uuid`
- `GET /api/organizations/{org_id}/chat_conversations?limit=100&offset=N` → paginated list
- `DELETE /api/organizations/{org_id}/chat_conversations/{conv_id}` → delete

All requests include a browser-like `User-Agent` and `Referer` header. `AuthError` is raised on 401/403.

### UI layer (`ui.py`)

Uses `rich` for rendering and `msvcrt` (Windows stdlib) for keyboard input. The render loop:
1. `os.system("cls")` to clear screen
2. Draw header + visible slice of conversation list with the selected row highlighted via `[bold reverse]`
3. Block on `msvcrt.getch()` waiting for next keypress

Windows special-key byte sequences handled:
- `b'\xe0'` prefix + `b'H'` → Up, `b'P'` → Down, `b'S'` → Delete
- `b'q'` / `b'Q'` / `b'\x03'` (Ctrl+C) → quit

Scrolling: `scroll_offset` is adjusted each render so the selected row is always visible.

## Known constraints

- **Windows only** — uses `msvcrt` for keyboard input; won't run on Linux/macOS without a replacement.
- **Unofficial API** — Anthropic may change internal endpoints without notice; `sessionKey` cookies also expire periodically.
- **Projects not supported** — only top-level conversations are shown (Projects are on the backlog).
