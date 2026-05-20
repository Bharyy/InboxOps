from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.base import MCPAdapter

logger = get_logger(__name__)


class GmailAdapter(MCPAdapter):
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.gmail_mcp_server_url)
        self.user_email = settings.gmail_user_email

    def health_check(self) -> bool:
        try:
            self.client.get("/health")
            return True
        except Exception:
            return False

    def list_messages(self, query: str = "is:unread", max_results: int = 20) -> list[dict]:
        result = self._call_tool("gmail_list_messages", {
            "query": query,
            "maxResults": max_results,
        })
        return result.get("content", [])

    def get_message(self, message_id: str) -> dict:
        result = self._call_tool("gmail_get_message", {"messageId": message_id})
        content = result.get("content", [])
        if content and isinstance(content, list):
            return content[0] if isinstance(content[0], dict) else {"text": str(content[0])}
        return {}

    def send_reply(self, message_id: str, body: str) -> dict:
        return self._call_tool("gmail_send_email", {
            "to": "",  # Reply uses thread
            "subject": "",
            "body": body,
            "inReplyTo": message_id,
        })
