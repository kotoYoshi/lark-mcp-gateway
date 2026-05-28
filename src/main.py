from contextlib import asynccontextmanager

from fastapi import FastAPI

from .bot.orchestrator import BotOrchestrator
from .config import Config
from .webhook.router import router as webhook_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = Config.from_env()
    orchestrator = BotOrchestrator.get_instance(config)
    await orchestrator.start()
    print("[Server] Bot started, MCP connected, ready")
    yield
    await orchestrator.stop()
    print("[Server] Bot shut down")


app = FastAPI(title="Feishu Personal Assistant Bot", lifespan=lifespan)
app.include_router(webhook_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
