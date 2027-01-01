"""익명 사용 지표 집계 (PRD §5.1 · §10.1 · §12).

손님이 적은 말·이름·일기 내용은 한 글자도 저장하지 않고,
입장·주문·간직·레시피 열람·영수증 모음 열람·게시판 열람·AI 폴백 횟수와
간직까지 걸린 시간(초)만 로컬 store/metrics.json에 집계.
"""

from __future__ import annotations

import json
import statistics
from datetime import datetime
from pathlib import Path
from threading import Lock

MAX_SAMPLES = 500
EVENTS = frozenset({"book_open", "board_open"})


class Metrics:
    """개인정보 없는 로컬 카운터. 저장에 실패해도 식당 동작은 계속 진행."""

    def __init__(self, store_dir: Path | str) -> None:
        self.path = Path(store_dir) / "metrics.json"
        self._lock = Lock()
        self._data = self._load()

    @staticmethod
    def _empty() -> dict:
        return {
            "since": datetime.now().astimezone().isoformat(timespec="seconds"),
            "visits": 0,
            "orders": 0,
            "kept": 0,
            "recipe_views": 0,
            "book_opens": 0,
            "board_opens": 0,
            "ai_fallbacks": 0,
            "crisis_blocks": 0,
            "keep_seconds": [],
        }

    def _load(self) -> dict:
        base = self._empty()
        if not self.path.is_file():
            return base
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                for key, default in base.items():
                    if key in saved and type(saved[key]) is type(default):
                        base[key] = saved[key]
                base["keep_seconds"] = [float(x) for x in base["keep_seconds"] if isinstance(x, (int, float)) and 0 <= x <= 3600][-MAX_SAMPLES:]
        except Exception:
            pass
        return base

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        except Exception:
            pass

    def inc(self, key: str, amount: int = 1) -> None:
        with self._lock:
            if key in self._data and isinstance(self._data[key], int):
                self._data[key] += amount
                self._save()

    def record_keep(self, elapsed_seconds: float | None = None) -> None:
        with self._lock:
            self._data["kept"] += 1
            if elapsed_seconds is not None and 0 <= elapsed_seconds <= 3600:
                self._data["keep_seconds"].append(round(float(elapsed_seconds), 1))
                if len(self._data["keep_seconds"]) > MAX_SAMPLES:
                    self._data["keep_seconds"] = self._data["keep_seconds"][-MAX_SAMPLES:]
            self._save()

    def record_event(self, name: str) -> bool:
        if name not in EVENTS:
            return False
        self.inc("book_opens" if name == "book_open" else "board_opens")
        return True

    def summary(self) -> dict:
        with self._lock:
            d = dict(self._data)
            samples = list(self._data["keep_seconds"])
        visits, orders, kept = d["visits"], d["orders"], d["kept"]
        return {
            "since": d["since"],
            "visits": visits,
            "orders": orders,
            "kept": kept,
            "keep_rate": round(kept / visits, 3) if visits else None,
            "recipe_views": d["recipe_views"],
            "recipe_rate": round(d["recipe_views"] / kept, 3) if kept else None,
            "book_opens": d["book_opens"],
            "board_opens": d["board_opens"],
            "ai_fallbacks": d["ai_fallbacks"],
            "ai_fallback_rate": round(d["ai_fallbacks"] / orders, 3) if orders else None,
            "crisis_blocks": d["crisis_blocks"],
            "median_keep_seconds": round(statistics.median(samples), 1) if samples else None,
            "keep_duration_samples": len(samples),
        }
