import os
from pathlib import Path
from dotenv import load_dotenv, set_key

ENV_FILE = Path(__file__).parent / ".env"


def load_session_key() -> str:
    load_dotenv(ENV_FILE)
    return os.getenv("SESSION_KEY", "")


def save_session_key(key: str) -> None:
    ENV_FILE.touch(exist_ok=True)
    set_key(str(ENV_FILE), "SESSION_KEY", key)


def prompt_for_session_key() -> str:
    print()
    print("To get your sessionKey:")
    print("  1. Log in to claude.ai in your browser")
    print("  2. Open DevTools (F12) -> Application -> Cookies -> claude.ai")
    print("  3. Copy the value of 'sessionKey'")
    print()
    key = input("Paste sessionKey here: ").strip()
    save_session_key(key)
    return key


def get_session_key() -> str:
    key = load_session_key()
    if not key:
        key = prompt_for_session_key()
    return key
