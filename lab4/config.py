import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BotConfig:
    token: str
    proxy_url: str | None = None
    api_base_url: str = ""
    settings_file: str = "user_settings.json"


def load_config() -> BotConfig:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Не задана переменная окружения BOT_TOKEN.")
    proxy = os.getenv("BOT_PROXY", "").strip() or None
    return BotConfig(token=token, proxy_url=proxy)

