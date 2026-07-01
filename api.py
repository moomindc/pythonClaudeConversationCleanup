import uuid
import requests

BASE_URL = "https://claude.ai/api"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/149.0.0.0 Safari/537.36"
    ),
    "Referer": "https://claude.ai/new",
    "Accept": "*/*",
    "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8",
    "Origin": "https://claude.ai",
    "Content-Type": "application/json",
    "anthropic-client-platform": "web_claude_ai",
    "anthropic-client-sha": "7068c10682168478557d67c7ad728d8362e5af0c",
    "anthropic-client-version": "1.0.0",
    "Sec-Ch-Ua": '"Google Chrome";v="149", "Chromium";v="149", "Not)A;Brand";v="24"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}


class AuthError(Exception):
    pass


class ClaudeAPI:
    def __init__(self, session_key: str):
        self.session = requests.Session()
        device_id = str(uuid.uuid4())
        self.session.headers.update(HEADERS)
        self.session.headers.update({
            "anthropic-device-id": device_id,
            "anthropic-anonymous-id": f"claudeai.v1.{uuid.uuid4()}",
            "x-activity-session-id": str(uuid.uuid4()),
        })
        self.session.cookies.set("sessionKey", session_key, domain="claude.ai")
        self.session.cookies.set("anthropic-device-id", device_id, domain="claude.ai")

    def get_org_id(self) -> tuple:
        resp = self.session.get(f"{BASE_URL}/bootstrap")
        if resp.status_code in (401, 403):
            raise AuthError("Session key is invalid or expired.")
        resp.raise_for_status()
        data = resp.json()
        try:
            account = data["account"]
            memberships = account["memberships"]
        except (KeyError, IndexError) as e:
            raise ValueError(f"Unexpected bootstrap response: {e}")

        account_info = {
            "email": account.get("email_address", ""),
            "name": account.get("full_name") or account.get("display_name", ""),
        }

        # Iterate memberships to find one with conversation access
        for m in memberships:
            org_id = m["organization"]["uuid"]
            # Capture plan from the matching membership
            capabilities = m.get("organization", {}).get("capabilities", [])
            if "claude_pro" in capabilities or m.get("organization", {}).get("plan_type") == "pro":
                account_info["plan"] = "Pro"
            elif "claude_team" in capabilities or m.get("organization", {}).get("plan_type") == "team":
                account_info["plan"] = "Team"
            test = self.session.get(
                f"{BASE_URL}/organizations/{org_id}/chat_conversations_v2",
                params={"limit": 1},
            )
            if test.ok:
                return org_id, account_info

        raise AuthError("No accessible organization found.")

    def list_conversations(self, org_id: str) -> list:
        conversations = []
        offset = 0
        limit = 100
        while True:
            resp = self.session.get(
                f"{BASE_URL}/organizations/{org_id}/chat_conversations_v2",
                params={"limit": limit, "offset": offset, "consistency": "eventual"},
            )
            if resp.status_code in (401, 403):
                raise AuthError("Session key is invalid or expired.")
            resp.raise_for_status()
            payload = resp.json()
            batch = payload["data"] if isinstance(payload, dict) else payload
            if not batch:
                break
            conversations.extend(batch)
            if len(batch) < limit:
                break
            offset += limit
        return conversations

    def delete_conversation(self, org_id: str, conv_id: str) -> bool:
        resp = self.session.delete(
            f"{BASE_URL}/organizations/{org_id}/chat_conversations/{conv_id}"
        )
        return resp.ok
