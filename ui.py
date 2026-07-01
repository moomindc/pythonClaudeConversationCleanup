import os
import re
import msvcrt
from datetime import datetime, timezone
from rich.console import Console

console = Console()

HEADER_LINES = 4
FOOTER_LINES = 2
LINES_PER_ROW = 2


class ConversationListUI:
    def __init__(self, conversations: list, api, org_id: str):
        self.conversations = conversations
        self.api = api
        self.org_id = org_id
        self.selected = 0
        self.scroll_offset = 0
        self.status_msg = ""

    def _visible_rows(self) -> int:
        try:
            height = os.get_terminal_size().lines
        except OSError:
            height = 24
        return max(1, (height - HEADER_LINES - FOOTER_LINES) // LINES_PER_ROW)

    def _format_date(self, iso_str: str) -> str:
        if not iso_str:
            return ""
        try:
            dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            delta = now - dt
            if delta.days == 0:
                return "Today"
            if delta.days == 1:
                return "Yesterday"
            if delta.days < 7:
                return f"{delta.days}d ago"
            return dt.strftime("%Y-%m-%d")
        except Exception:
            return iso_str[:10]

    def _truncate(self, text: str, max_len: int) -> str:
        if not text:
            return ""
        text = text.replace("\n", " ")
        if len(text) <= max_len:
            return text
        return text[: max_len - 1] + "…"

    def render(self):
        os.system("cls")

        visible = self._visible_rows()
        total = len(self.conversations)

        # Scroll to keep selection on screen
        if self.selected < self.scroll_offset:
            self.scroll_offset = self.selected
        elif self.selected >= self.scroll_offset + visible:
            self.scroll_offset = self.selected - visible + 1

        console.print(
            "[bold cyan]Claude Chat Cleanup[/bold cyan]  "
            f"[dim]{total} conversations[/dim]  "
            "[dim]↑↓ navigate   Del delete   q quit[/dim]"
        )
        console.print()

        if not self.conversations:
            console.print("[yellow]No conversations found.[/yellow]")
            return

        slice_ = self.conversations[self.scroll_offset : self.scroll_offset + visible]

        try:
            width = os.get_terminal_size().columns
        except OSError:
            width = 80

        title_max = max(20, min(40, width // 3))
        date_w = 12
        # plain prefix: " " + title + "  " + date + " - "
        prefix_len = 1 + title_max + 2 + date_w + 3
        s1_max = max(0, width - prefix_len)
        s2_max = width - 1

        for i, conv in enumerate(slice_):
            idx = self.scroll_offset + i
            t = self._truncate(conv.get("name") or "Untitled", title_max).ljust(title_max)
            d = self._format_date(conv.get("updated_at", "")).ljust(date_w)

            summary_raw = (conv.get("summary") or "").replace("\n", " ")
            summary_raw = re.sub(r'^\*{0,2}conversation overview\*{0,2}[\s:–\-]*', '', summary_raw, flags=re.IGNORECASE).strip()
            total_s = s1_max + s2_max
            if len(summary_raw) > total_s:
                summary_raw = summary_raw[: total_s - 1] + "…"
            s1 = summary_raw[:s1_max].ljust(s1_max)
            s2 = (" " + summary_raw[s1_max:]).ljust(width)

            if idx == self.selected:
                console.print(f"[bold reverse] [green]{t}[/green]  [yellow]{d}[/yellow] - {s1}[/bold reverse]")
                console.print(f"[bold reverse]{s2}[/bold reverse]")
            else:
                console.print(f" [green]{t}[/green]  [yellow]{d}[/yellow] - {s1}")
                console.print(s2)

        console.print()
        if total > visible:
            console.print(
                f"[dim]Rows {self.scroll_offset + 1}–"
                f"{min(self.scroll_offset + visible, total)} of {total}[/dim]",
                end="  ",
            )
        if self.status_msg:
            console.print(f"[red]{self.status_msg}[/red]", end="")
        print()

    def _delete_selected(self):
        if not self.conversations:
            return
        conv = self.conversations[self.selected]
        conv_id = conv.get("uuid")
        if not conv_id:
            self.status_msg = "ERROR: conversation has no ID"
            return
        success = self.api.delete_conversation(self.org_id, conv_id)
        if success:
            self.conversations.pop(self.selected)
            if self.selected >= len(self.conversations) and self.selected > 0:
                self.selected -= 1
        else:
            self.status_msg = f"ERROR: could not delete '{conv.get('name', 'Untitled')}'"

    def run(self):
        self.render()
        while True:
            ch = msvcrt.getch()
            self.status_msg = ""

            if ch == b"\xe0":
                ch2 = msvcrt.getch()
                if ch2 == b"H" and self.selected > 0:
                    self.selected -= 1
                elif ch2 == b"P" and self.selected < len(self.conversations) - 1:
                    self.selected += 1
                elif ch2 == b"S":
                    self._delete_selected()
            elif ch in (b"q", b"Q", b"\x03"):
                break

            self.render()

        os.system("cls")
        console.print("Goodbye!")
