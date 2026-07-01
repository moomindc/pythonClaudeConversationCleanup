import sys
from rich.console import Console
from config import get_session_key, prompt_for_session_key, save_session_key
from api import ClaudeAPI, AuthError
from ui import ConversationListUI

console = Console()


def build_api_with_auth() -> tuple:
    session_key = get_session_key()
    api = ClaudeAPI(session_key)
    try:
        console.print("[dim]Connecting to Claude...[/dim]")
        org_id, account_info = api.get_org_id()
    except AuthError:
        console.print("[red]Session key is invalid or expired.[/red]")
        session_key = prompt_for_session_key()
        save_session_key(session_key)
        api = ClaudeAPI(session_key)
        try:
            org_id, account_info = api.get_org_id()
        except AuthError:
            console.print("[red]Authentication failed. Check your session key and try again.[/red]")
            sys.exit(1)
    return api, org_id, account_info


def main():
    api, org_id, account_info = build_api_with_auth()

    console.print("[dim]Loading conversations...[/dim]")
    try:
        conversations = api.list_conversations(org_id)
    except Exception as e:
        console.print(f"[red]Failed to load conversations: {e}[/red]")
        sys.exit(1)

    if not conversations:
        console.print("[yellow]No conversations found.[/yellow]")
        sys.exit(0)

    conversations.sort(key=lambda c: c.get("updated_at", ""), reverse=True)

    ui = ConversationListUI(conversations, api, org_id, account_info)
    ui.run()


if __name__ == "__main__":
    main()
