from contextlib import AsyncExitStack

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from ..config import Config


class FeishuMCPClient:
    _instance: "FeishuMCPClient | None" = None

    def __init__(self, config: Config):
        self.config = config
        self.exit_stack = AsyncExitStack()
        self.session: ClientSession | None = None
        self._tool_cache: list[dict] = []

    @classmethod
    def get_instance(cls, config: Config | None = None) -> "FeishuMCPClient":
        if cls._instance is None and config is not None:
            cls._instance = cls(config)
        if cls._instance is None:
            raise RuntimeError("FeishuMCPClient not initialized")
        return cls._instance

    async def start(self):
        server_params = StdioServerParameters(
            command="npx",
            args=[
                "-y",
                "@larksuiteoapi/lark-mcp",
                "mcp",
                "-a",
                self.config.feishu_app_id,
                "-s",
                self.config.feishu_app_secret,
                "-d",
                self.config.feishu_mcp_domain,
                "-c",
                "snake",
            ],
        )

        transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        read, write = transport
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read, write)
        )
        await self.session.initialize()
        print("[MCP] Connected to Feishu MCP server")

    async def stop(self):
        await self.exit_stack.aclose()
        print("[MCP] Connection closed")

    async def list_tools(self) -> list[dict]:
        if not self._tool_cache:
            response = await self.session.list_tools()
            self._tool_cache = [
                {
                    "name": t.name,
                    "description": t.description or "",
                    "input_schema": t.inputSchema,
                }
                for t in response.tools
            ]
            print(f"[MCP] Loaded {len(self._tool_cache)} tools")
        return self._tool_cache

    async def call_tool(self, name: str, arguments: dict) -> str:
        result = await self.session.call_tool(name, arguments=arguments)
        parts = []
        for block in result.content:
            if hasattr(block, "text"):
                parts.append(block.text)
            else:
                parts.append(str(block))
        return "\n".join(parts) if parts else "(no output)"
