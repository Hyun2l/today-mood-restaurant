"""설정. 저장소 맨 위의 .env를 읽는다. 키는 여기서만 읽고 화면이나 기록에 남기지 않는다."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ENV_FILE = ROOT.parent / ".env"

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_SPARE = "gemini-3.1-flash-lite,gemini-3-flash-preview"          # 앞 모델이 막히면 차례로 부른다. 무료 한도(하루 500번)를 모델마다 따로 센다
LM_STUDIO = "http://127.0.0.1:1234"
TRACE_LOG_ENV = "DINER_TRACE_LOG"
_TRUTHY = frozenset({"1", "true", "yes", "on"})


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str
    api_key: str
    effort: str
    store: Path
    spare: tuple[str, ...] = ()
    trace_log: bool = False

    @property
    def has_llm(self) -> bool:
        return bool(self.base_url and self.model)

    @property
    def where(self) -> str:
        """손님 말이 가는 곳. 첫 화면에서 손님에게 미리 알린다."""
        if not self.has_llm:
            return ""
        return "here" if "127.0.0.1" in self.base_url or "localhost" in self.base_url else "google" if "googleapis.com" in self.base_url else "outside"

    @property
    def timeout(self) -> float:
        """AI 한 번을 기다리는 한도(초). 이 컴퓨터에서 도는 모델은 느리므로 더 기다린다.

        바깥 AI는 메뉴까지 두 번 불러 4~7초 걸렸다(현호 님이 확인). 15초가 넘으면 멈춘 것으로 보고 AI 없이 이어 간다.
        """
        return 180 if "127.0.0.1" in self.base_url or "localhost" in self.base_url else 15


def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                values[name.strip().removeprefix("export ").strip()] = re.sub(r"(?:^|\s+)#.*", "", value.strip()).strip("\"'")
    values.update(os.environ)
    return values


def read_key(path: Path) -> str:
    """키 파일에서 키만 꺼낸다. 이름표나 다른 줄이 같이 적혀 있어도 된다."""
    text = path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""
    words = [word.strip(".") for word in re.findall(r"[A-Za-z0-9._-]{20,}", text)]
    keys = [word for word in words if re.search(r"\d", word) and re.search(r"[A-Za-z]", word)]              # 가로줄(-----)은 키가 아니다
    return max(keys, key=lambda word: (word.startswith(("AIza", "AQ.")), len(word)), default="")          # 구글 키는 이렇게 시작한다


def running_lm_studio() -> str:
    """LM Studio가 켜져 있으면 올라가 있는 모델 이름을 돌려준다."""
    try:
        with urllib.request.urlopen(f"{LM_STUDIO}/api/v0/models", timeout=0.5) as response:
            models = json.loads(response.read())["data"]
        return next((m["id"] for m in models if m.get("type") in ("llm", "vlm") and m.get("state") == "loaded"), "")
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def trace_log_enabled(env: Mapping[str, str] | None = None) -> bool:
    """단계별 기록 파일 저장 여부. 평소에는 꺼져 있고 DINER_TRACE_LOG가 1/true/yes/on일 때만 켠다."""
    source = os.environ if env is None else env
    return str(source.get(TRACE_LOG_ENV, "")).strip().lower() in _TRUTHY


def load(path: Path = ENV_FILE) -> Settings:
    """AI를 고르는 순서: LLM_BASE_URL -> GEMINI_API_KEY -> 켜져 있는 LM Studio. 셋 다 없으면 AI 없이 돈다."""
    env = read_env(path)
    store = Path(env.get("DINER_STORE") or DATA / "store").expanduser()
    effort = env.get("LLM_EFFORT", "")
    trace_log = trace_log_enabled(env)
    if env.get("LLM_OFF", "").strip().lower() in _TRUTHY:
        return Settings("", "", "", "", store, trace_log=trace_log)
    if env.get("LLM_BASE_URL"):
        return Settings(env["LLM_BASE_URL"].rstrip("/"), env.get("LLM_MODEL", "local"), env.get("LLM_API_KEY", ""), effort, store, trace_log=trace_log)
    key = env.get("GEMINI_API_KEY", "")
    if not key and env.get("GEMINI_API_KEY_FILE"):
        key_file = Path(env["GEMINI_API_KEY_FILE"]).expanduser()
        key = read_key(key_file)
        if not key:
            print(f"키를 찾지 못해 AI 없이 켭니다. 키 파일을 확인해 주세요: {key_file}", file=sys.stderr)
    if key:
        spare = tuple(name.strip() for name in env.get("GEMINI_SPARE", GEMINI_SPARE).split(",") if name.strip())
        return Settings(GEMINI_URL, env.get("GEMINI_MODEL") or GEMINI_MODEL, key, effort, store, spare, trace_log=trace_log)
    model = running_lm_studio()
    return Settings(f"{LM_STUDIO}/v1" if model else "", model, "", effort, store, trace_log=trace_log)
