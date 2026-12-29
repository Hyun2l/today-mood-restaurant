"""주방 뒤편의 단계별 기록을 선택적으로 파일에 남긴다.

[간직하기] 전에는 아무것도 저장하지 않는다는 약속을 지키기 위해 평소에는 꺼져 있다.
DINER_TRACE_LOG=1 또는 --trace-log 로 켰을 때만 store/traces/YYYY-MM-DD.jsonl 에 한 줄씩 덧붙인다.
위기·폭력 말이 나온 자리는 켜져 있어도 절대 기록하지 않는다.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any

import safety

DEMO_GUEST = "demo"


def guest_tag(guest: str) -> str:
    """손님 이름은 그대로 남기지 않는다. 발표용 단골만 'demo'로 적고 나머지는 짧은 해시로 바꾼다."""
    if not guest or guest == DEMO_GUEST:
        return guest
    return hashlib.sha256(guest.encode("utf-8")).hexdigest()[:12]


class TraceLogger:
    """요청 한 번의 주방 뒤편 단계를 JSONL 한 줄로 안전하게 덧붙인다."""

    def __init__(self, store_dir: Path | str, enabled: bool = False) -> None:
        self.folder = Path(store_dir) / "traces"
        self.enabled = bool(enabled)
        self._lock = Lock()

    def path_for(self, when: datetime) -> Path:
        return self.folder / f"{when:%Y-%m-%d}.jsonl"

    def record(self, endpoint: str, visit: Any, answer: dict[str, Any] | None, now: datetime | None = None) -> bool:
        """단계를 파일에 한 줄 덧붙인다. 꺼져 있거나 위기·폭력 자리면 아무것도 쓰지 않는다."""
        if not self.enabled:
            return False
        if getattr(visit, "troubled", False):
            return False
        data = answer if isinstance(answer, dict) else {}
        if data.get("kind") in ("care", "hurt"):
            return False
        said = str(getattr(visit, "said", "") or "")
        if said and safety.look(said):
            return False

        stamp = now or datetime.now().astimezone()
        raw_steps = data.get("trace") if isinstance(data.get("trace"), list) else getattr(visit, "steps", [])
        try:
            entry = {
                "at": stamp.isoformat(timespec="seconds"),
                "endpoint": str(endpoint),
                "guest": guest_tag(str(getattr(visit, "guest", "") or "")),
                "kind": str(data.get("kind") or endpoint),
                "steps": copy.deepcopy(list(raw_steps or [])),
            }
            line = json.dumps(entry, ensure_ascii=False, default=str) + "\n"
            path = self.path_for(stamp)
            with self._lock:
                self.folder.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8") as file:
                    file.write(line)
            return True
        except Exception as error:
            print(f"{stamp:%H:%M:%S} 단계별 기록 저장 실패 ({type(error).__name__}): {error}", file=sys.stderr, flush=True)
            return False
