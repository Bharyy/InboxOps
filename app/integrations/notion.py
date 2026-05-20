from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.base import MCPAdapter

logger = get_logger(__name__)


class NotionAdapter(MCPAdapter):
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.notion_mcp_server_url)
        self.database_id = settings.notion_database_id

    def health_check(self) -> bool:
        try:
            self.client.get("/health")
            return True
        except Exception:
            return False

    def create_task(
        self,
        title: str,
        tag: str = "",
        email_id: str = "",
        priority: str = "medium",
    ) -> dict:
        properties = {
            "Name": {"title": [{"text": {"content": title}}]},
            "Status": {"select": {"name": "To Do"}},
            "Priority": {"select": {"name": priority.capitalize()}},
        }
        if tag:
            properties["Tags"] = {"multi_select": [{"name": tag}]}
        if email_id:
            properties["Email ID"] = {"rich_text": [{"text": {"content": email_id}}]}

        return self._call_tool("notion_create_page", {
            "databaseId": self.database_id,
            "properties": properties,
        })

    def update_task(self, page_id: str, status: str) -> dict:
        return self._call_tool("notion_update_page", {
            "pageId": page_id,
            "properties": {
                "Status": {"select": {"name": status}},
            },
        })
