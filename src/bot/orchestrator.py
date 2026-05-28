import json

from ..claude.client import ClaudeClient
from ..claude.prompts import SYSTEM_PROMPT
from ..config import Config
from ..mcp.client import FeishuMCPClient
from ..webhook.models import FeishuEvent
from .conversation import ConversationStore


class BotOrchestrator:
    _instance: "BotOrchestrator | None" = None

    def __init__(self, config: Config):
        self.config = config
        self.mcp: FeishuMCPClient | None = None
        self.claude: ClaudeClient | None = None
        self.conversations = ConversationStore(
            max_history=config.max_conversation_history,
            ttl_seconds=config.conversation_ttl_seconds,
        )

    @classmethod
    def get_instance(cls, config: Config | None = None) -> "BotOrchestrator":
        if cls._instance is None and config is not None:
            cls._instance = cls(config)
        if cls._instance is None:
            raise RuntimeError("BotOrchestrator not initialized")
        return cls._instance

    async def start(self):
        self.mcp = FeishuMCPClient.get_instance(self.config)
        await self.mcp.start()
        self.claude = ClaudeClient(self.config, self.mcp)

    async def stop(self):
        if self.mcp:
            await self.mcp.stop()

    async def handle_event(self, event: FeishuEvent):
        if event.event_type != "im.message.receive_v1" or event.event is None:
            return

        msg = event.event
        if msg.chat_type != "p2p":
            return

        text = self._extract_text(msg.content)
        if not text:
            return

        user_id = (
            msg.sender_id.get("open_id", "")
            if isinstance(msg.sender_id, dict)
            else str(msg.sender_id)
        )
        chat_id = msg.chat_id

        print(f"[Bot] {user_id}: {text[:100]}")

        context = (
            SYSTEM_PROMPT
            + f"\n\nCurrent chat_id: {chat_id}\nCurrent user open_id: {user_id}"
        )
        history = self.conversations.get(chat_id)

        try:
            response = await self.claude.chat(text, context, history)
            print(f"[Bot] claude response: len={len(response)}, text={response[:100]}")

            self.conversations.add(chat_id, "user", text)
            self.conversations.add(chat_id, "assistant", response)

            if response.strip():
                await self._send_reply(chat_id, response)
            else:
                print("[Bot] empty response, not sending")

        except Exception as e:
            print(f"[Bot] Error: {e}")
            await self._send_reply(chat_id, f"抱歉，处理消息时出错了：{e}")

    def _extract_text(self, content: str) -> str:
        try:
            data = json.loads(content)
            if "text" in data:
                return data["text"]
            if "elements" in data:
                return "".join(
                    e.get("text", "")
                    for e in data["elements"]
                    if isinstance(e, dict) and e.get("tag") == "text"
                )
        except (json.JSONDecodeError, TypeError):
            pass
        return ""

    async def _send_reply(self, chat_id: str, text: str):
        try:
            content = json.dumps({"text": text})
            print(f"[Bot] sending to chat_id={chat_id}: {text[:80]}")
            result = await self.mcp.call_tool(
                "im_v1_message_create",
                {
                    "params": {
                        "receive_id_type": "chat_id",
                    },
                    "data": {
                        "receive_id": chat_id,
                        "msg_type": "text",
                        "content": content,
                    },
                },
            )
            print(f"[Bot] send result: {result[:200]}")
        except Exception as e:
            print(f"[Bot] Failed to send reply: {e}")
