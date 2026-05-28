import json
import time
from collections import OrderedDict

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from ..config import Config
from .crypto import decrypt_event, verify_signature
from .models import FeishuEvent

router = APIRouter()

_dedup: dict[str, float] = OrderedDict()
MAX_DEDUP = 10000


def _is_duplicate(event_id: str) -> bool:
    now = time.time()
    expired = [k for k, v in _dedup.items() if v < now]
    for k in expired:
        del _dedup[k]
    if event_id and event_id in _dedup:
        return True
    if event_id:
        _dedup[event_id] = now + 300
        while len(_dedup) > MAX_DEDUP:
            _dedup.popitem(last=False)
    return False


async def process_event_async(event: FeishuEvent):
    from ..bot.orchestrator import BotOrchestrator

    orchestrator = BotOrchestrator.get_instance()
    await orchestrator.handle_event(event)


@router.post("/feishu/webhook")
async def feishu_webhook(request: Request, background_tasks: BackgroundTasks):
    config = Config.from_env()

    timestamp = request.headers.get("X-Lark-Request-Timestamp", "")
    nonce = request.headers.get("X-Lark-Request-Nonce", "")
    signature = request.headers.get("X-Lark-Signature", "")

    body_bytes = await request.body()
    body_json = json.loads(body_bytes.decode())

    encrypted = body_json.get("encrypt")
    if encrypted:
        # Decrypt first to check if it's URL verification
        payload = decrypt_event(config.feishu_encrypt_key, encrypted)
        if payload.get("type") == "url_verification":
            return {"challenge": payload.get("challenge", "")}
        # For events, verify signature
        if not timestamp or not verify_signature(
            timestamp, nonce, body_bytes, config.feishu_encrypt_key, signature
        ):
            raise HTTPException(status_code=401, detail="Signature verification failed")
    else:
        payload = body_json
        if payload.get("type") == "url_verification":
            return {"challenge": payload.get("challenge", "")}

    # Timestamp anti-replay (skip if headers missing)
    if timestamp:
        try:
            if abs(int(time.time()) - int(timestamp)) > 300:
                raise HTTPException(status_code=400, detail="Timestamp out of range")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid timestamp")

    event_id = payload.get("header", {}).get("event_id", "")
    if _is_duplicate(event_id):
        return {"code": 0, "msg": "duplicate"}

    event = FeishuEvent.parse(payload)
    background_tasks.add_task(process_event_async, event)

    return {"code": 0, "msg": "success"}
