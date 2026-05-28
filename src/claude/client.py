import json

from openai import AsyncOpenAI

from ..config import Config
from ..mcp.client import FeishuMCPClient


def _mcp_tools_to_openai(tools: list[dict]) -> list[dict]:
    """Convert MCP tool definitions to OpenAI function-calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("input_schema", {}),
            },
        }
        for t in tools
    ]


class ClaudeClient:
    def __init__(self, config: Config, mcp: FeishuMCPClient):
        self.config = config
        self.mcp = mcp
        self.client = AsyncOpenAI(
            api_key=config.deepseek_api_key,
            base_url=config.deepseek_base_url,
        )

    async def chat(
        self,
        user_message: str,
        system_prompt: str,
        conversation_history: list[dict],
    ) -> str:
        mcp_tools = await self.mcp.list_tools()
        openai_tools = _mcp_tools_to_openai(mcp_tools)

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})

        while True:
            print(f"[AI] calling DeepSeek: model={self.config.deepseek_model}, msgs={len(messages)}, tools={len(openai_tools)}")
            response = await self.client.chat.completions.create(
                model=self.config.deepseek_model,
                max_tokens=4096,
                messages=messages,
                tools=openai_tools,
            )

            choice = response.choices[0]
            msg = choice.message

            tc_count = len(msg.tool_calls) if msg.tool_calls else 0
            print(f"[AI] response: content_len={len(msg.content or '')}, tool_calls={tc_count}")

            if not msg.tool_calls:
                return msg.content or ""

            # Append assistant message with tool calls
            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )

            # Execute each tool call
            for tc in msg.tool_calls:
                tool_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                print(
                    f"[AI] tool call: {tool_name}("
                    f"{json.dumps(args, ensure_ascii=False)})"
                )
                try:
                    result_text = await self.mcp.call_tool(tool_name, args)
                except Exception as e:
                    result_text = f"Error: {e}"
                    print(f"[AI] tool error: {e}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result_text,
                    }
                )
