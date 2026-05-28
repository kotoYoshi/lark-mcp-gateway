import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    feishu_app_id: str = field(default_factory=lambda: os.environ["FEISHU_APP_ID"])
    feishu_app_secret: str = field(
        default_factory=lambda: os.environ["FEISHU_APP_SECRET"]
    )
    feishu_encrypt_key: str = field(
        default_factory=lambda: os.environ.get("FEISHU_ENCRYPT_KEY", "")
    )
    feishu_verification_token: str = field(
        default_factory=lambda: os.environ.get("FEISHU_VERIFICATION_TOKEN", "")
    )

    deepseek_api_key: str = field(
        default_factory=lambda: os.environ["DEEPSEEK_API_KEY"]
    )
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"

    host: str = "127.0.0.1"
    port: int = 8000

    feishu_mcp_domain: str = "https://open.feishu.cn"

    max_conversation_history: int = 50
    conversation_ttl_seconds: int = 3600

    @classmethod
    def from_env(cls) -> "Config":
        return cls()
