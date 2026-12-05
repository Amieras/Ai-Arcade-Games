import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DEFAULTS = {
    "LLM_PROVIDER": "fake",
    "LLM_MODEL": "gpt-4.1-mini",
    "LLM_API_KEY": "",
    "LLM_BASE_URL": "",
    "LLM_CHAT_COMPLETIONS_PATH": "/chat/completions",
    "LLM_TEMPERATURE": "0.4",
    "LLM_REASONING_EFFORT": "",
    "DATABASE_URL": "sqlite:///./arcade_dev.db",
    "REDIS_URL": "redis://127.0.0.1:6379/0",
}


def setting(name: str, default=None, required=False):
    value = os.getenv(name, "").strip()

    if value:
        return value

    if required:
        raise RuntimeError(
            f"{name} is required. Add it to .env or configure it in local settings."
        )

    if default is not None:
        return default

    raise RuntimeError(f"{name} is not set.")


def llm_settings():
    return {
        key: setting(key, value)
        for key, value in DEFAULTS.items()
        if key.startswith("LLM_")
    }


def is_fake():
    return setting("LLM_PROVIDER", "fake").lower() == "fake"


def validate_llm_config():
    cfg = llm_settings()
    provider = cfg["LLM_PROVIDER"].lower()

    supported_providers = {
        "fake",
        "openai",
        "openai_compatible",
    }

    if provider not in supported_providers:
        raise RuntimeError(
            "LLM_PROVIDER must be fake, openai, or openai_compatible."
        )

    if not cfg["LLM_MODEL"]:
        raise RuntimeError("LLM_MODEL must not be empty.")

    if provider != "fake" and not cfg["LLM_API_KEY"]:
        raise RuntimeError(
            "LLM_API_KEY is required for live model providers."
        )

    if provider == "openai" and not cfg["LLM_BASE_URL"]:
        cfg["LLM_BASE_URL"] = "https://api.openai.com/v1"

    if provider == "openai_compatible" and not cfg["LLM_BASE_URL"]:
        raise RuntimeError(
            "LLM_BASE_URL is required for openai_compatible providers."
        )

    return cfg
