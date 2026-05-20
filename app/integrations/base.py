from abc import ABC, abstractmethod

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.logging import get_logger

logger = get_logger(__name__)


class MCPAdapter(ABC):
    """Base class for MCP server adapters.

    All external MCP calls go through this interface so they can be
    swapped, mocked, or replaced without touching business logic.
    """

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=30.0)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call an MCP tool and return the result."""
        payload = {"name": tool_name, "arguments": arguments}
        logger.info("mcp_call", tool=tool_name, server=self.base_url)

        response = self.client.post("/call-tool", json=payload)
        response.raise_for_status()

        data = response.json()
        if data.get("isError"):
            raise MCPError(f"MCP tool {tool_name} failed: {data}")

        logger.info("mcp_call_ok", tool=tool_name)
        return data

    @abstractmethod
    def health_check(self) -> bool:
        ...


class MCPError(Exception):
    pass
