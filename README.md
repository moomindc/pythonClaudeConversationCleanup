# Claude Chat Cleanup

A Windows CLI tool for browsing and deleting Claude.ai conversations from the command prompt. Navigate with arrow keys, delete with the Delete key.

![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue) ![Windows](https://img.shields.io/badge/platform-Windows-lightgrey)

## Prerequisites

- Python 3.8+
- A Claude.ai account

## Setup

**1. Create a virtual environment (recommended)**

```cmd
python -m venv venv
venv\Scripts\activate
```

**2. Install dependencies**

```cmd
pip install -r requirements.txt
```

**3. Get your session key**

1. Log in to [claude.ai](https://claude.ai) in your browser
2. Open DevTools (`F12`) and navigate to cookies:
   - **Chrome:** **Application** → **Cookies** → `claude.ai`
   - **Firefox:** **Storage** → **Cookies** → `https://claude.ai`
3. Find the cookie named `sessionKey` and copy its value

You'll be prompted to paste it on first run — it's saved to `.env` so you only need to do this once. If your key expires, delete `.env` and run again.

## Usage

```cmd
python main.py
```

| Key | Action |
|-----|--------|
| `↑` / `↓` | Move selection |
| `Del` | Delete selected conversation (immediate, no confirmation) |
| `q` | Quit |

Each conversation shows its **title**, **summary**, and **last updated** date.

## Notes

- **Windows only** — uses `msvcrt` for keyboard input.
- **Unofficial API** — uses the same internal endpoints as the claude.ai website. Anthropic may change these without notice.
- **Session keys expire** — if you get an auth error, delete `.env` and re-run to enter a fresh key.
- Claude Projects are not yet supported (backlog).
