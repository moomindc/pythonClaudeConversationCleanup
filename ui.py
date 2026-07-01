import io
import os
import re
import sys
import msvcrt
from datetime import datetime, timezone
from rich.console import Console


def sys_stdout_write(s: str) -> None:
    sys.stdout.write(s)
    sys.stdout.flush()

console = Console()

HEADER_LINES = 4
FOOTER_LINES = 2
LINES_PER_ROW = 2

# ANSI: move cursor to top-left without clearing
_CURSOR_HOME = "\033[H"
# ANSI: erase from cursor to end of line (used to overwrite shorter lines)
_ERASE_EOL = "\033[K"


class ConversationListUI:
    def __init__(self, conversations: list, api, org_id: str, account_info: dict = None):
        self.conversations = conversations
        self.api = api
        self.org_id = org_id
        self.account_info = account_info or {}
        self.selected = 0
        self.scroll_offset = 0
        self.status_msg = ""
        self._first_render = True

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

    def _render_to_string(self) -> str:
        buf = io.StringIO()
        c = Console(file=buf, highlight=False, force_terminal=True)

        visible = self._visible_rows()
        total = len(self.conversations)

        if self.selected < self.scroll_offset:
            self.scroll_offset = self.selected
        elif self.selected >= self.scroll_offset + visible:
            self.scroll_offset = self.selected - visible + 1

        c.print(
            "[bold cyan]Claude Chat Cleanup[/bold cyan]  "
            f"[dim]{total} conversations[/dim]  "
            "[cyan]↑↓ navigate   Del delete   q quit[/cyan]"
        )
        c.print()

        if not self.conversations:
            c.print("[yellow]No conversations found.[/yellow]")
            return buf.getvalue()

        slice_ = self.conversations[self.scroll_offset : self.scroll_offset + visible]

        try:
            width = os.get_terminal_size().columns
        except OSError:
            width = 80

        title_max = max(20, min(40, width // 3))
        date_w = 12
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
                c.print(f"[bold reverse] [dark_green]{t}[/dark_green]  [cyan]{d}[/cyan] - [dim]{s1}[/dim][/bold reverse]")
                c.print(f"[bold reverse][dim]{s2}[/dim][/bold reverse]")
            else:
                c.print(f" [dark_green]{t}[/dark_green]  [cyan]{d}[/cyan] - [dim]{s1}[/dim]")
                c.print(f"[dim]{s2}[/dim]")

        c.print()

        # Build account label
        acct_parts = []
        if self.account_info.get("email"):
            acct_parts.append(self.account_info["email"])
        if self.account_info.get("plan"):
            acct_parts.append(self.account_info["plan"])
        acct_label = "  [dim]|  " + "  ·  ".join(acct_parts) + "[/dim]" if acct_parts else ""

        if total > visible:
            c.print(
                f"[dim]Rows {self.scroll_offset + 1}–"
                f"{min(self.scroll_offset + visible, total)} of {total}[/dim]"
                f"{acct_label}",
                end="  ",
            )
        else:
            if acct_label:
                c.print(acct_label.strip(), end="  ")
        if self.status_msg:
            c.print(f"[red]{self.status_msg}[/red]", end="")
        buf.write("\n")
        return buf.getvalue()

    def render(self):
        if self._first_render:
            os.system("cls")
            self._first_render = False

        frame = self._render_to_string()
        # Move cursor to top-left, then write each line with EOL-erase to
        # overwrite any leftover characters from the previous frame.
        lines = frame.split("\n")
        out_parts = [_CURSOR_HOME]
        for line in lines:
            out_parts.append(line + _ERASE_EOL + "\n")
        sys_stdout_write("".join(out_parts))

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

        sys_stdout_write("\033[2J\033[H")
        console.print("Goodbye!")
