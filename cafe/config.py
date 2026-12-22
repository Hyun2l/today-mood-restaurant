"""설정. 저장소 맨 위의 .env를 읽는다. 키는 여기서만 읽고 화면이나 기록에 남기지 않는다."""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ENV_FILE = ROOT.parent / ".env"

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_MODEL = "gemini-3.5-flash-lite"
LM_STUDIO = "http://127.0.0.1:1234"


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str
    api_key: str
    effort: str
    store: Path

    @property
    def has_llm(self) -> bool:
        return bool(self.base_url and self.model)

    @property
    def timeout(self) -> float:
        """이 컴퓨터에서 도는 모델은 느리므로 더 기다린다."""
        return 180 if "127.0.0.1" in self.base_url or "localhost" in self.base_url else 40


def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                values[name.strip()] = value.strip().strip("\"'")
    values.update(os.environ)
    return values


def running_lm_studio() -> str:
    """LM Studio가 켜져 있으면 올라가 있는 모델 이름을 돌려준다."""
    try:
        with urllib.request.urlopen(f"{LM_STUDIO}/api/v0/models", timeout=0.5) as response:
            models = json.loads(response.read())["data"]
        return next((m["id"] for m in models if m.get("type") in ("llm", "vlm") and m.get("state") == "loaded"), "")
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def load(path: Path = ENV_FILE) -> Settings:
    """AI를 고르는 순서: LLM_BASE_URL -> GEMINI_API_KEY -> 켜져 있는 LM Studio. 셋 다 없으면 AI 없이 돈다."""
    env = read_env(path)
    store = Path(env.get("DINER_STORE") or DATA / "store").expanduser()
    effort = env.get("LLM_EFFORT", "")
    if env.get("LLM_OFF"):
        return Settings("", "", "", "", store)
    if env.get("LLM_BASE_URL"):
        return Settings(env["LLM_BASE_URL"].rstrip("/"), env.get("LLM_MODEL", "local"), env.get("LLM_API_KEY", ""), effort, store)
    key = env.get("GEMINI_API_KEY", "")
    if not key and env.get("GEMINI_API_KEY_FILE"):
        file = Path(env["GEMINI_API_KEY_FILE"]).expanduser()
        key = file.read_text(encoding="utf-8").strip() if file.is_file() else ""
    if key:
        return Settings(GEMINI_URL, env.get("GEMINI_MODEL", GEMINI_MODEL), key, effort, store)
    model = running_lm_studio()
    return Settings(f"{LM_STUDIO}/v1" if model else "", model, "", effort, store)
