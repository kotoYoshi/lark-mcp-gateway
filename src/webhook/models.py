from pydantic import BaseModel


class MessageEvent(BaseModel):
    message_id: str = ""
    chat_id: str = ""
    chat_type: str = ""
    sender_id: dict = {}
    message_type: str = ""
    content: str = ""
    event_id: str = ""


class FeishuEvent(BaseModel):
    event_type: str = ""
    event: MessageEvent | None = None
    event_id: str = ""

    @classmethod
    def parse(cls, payload: dict) -> "FeishuEvent":
        header = payload.get("header", {})
        event_type = header.get("event_type", "")
        event_id = header.get("event_id", "")

        event = None
        if event_type == "im.message.receive_v1":
            raw = payload.get("event", {})
            msg = raw.get("message", {})
            event = MessageEvent(
                message_id=msg.get("message_id", ""),
                chat_id=msg.get("chat_id", ""),
                chat_type=msg.get("chat_type", ""),
                sender_id=raw.get("sender", {}).get("sender_id", {}),
                message_type=msg.get("message_type", ""),
                content=msg.get("content", ""),
                event_id=event_id,
            )

        return cls(event_type=event_type, event=event, event_id=event_id)
