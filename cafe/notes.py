"""벽의 쪽지. 손님이 이름 없이 남긴 한 줄을 벡터DB에 저장하고, 벽의 게시판에서 다른 손님에게 공개.
비슷한 하루를 보낸 손님에게는 맞는 쪽지를 골라 맨 앞에 배치.

기억(memory.py)은 본인에게만, 쪽지는 남에게도 공개. 그래서 따로 받고, 사람이 읽고 붙인 것(up)만 표시와 검색에 사용.
쪽지마다 두세 줄 저장: 쪽지 글과, 남긴 손님이 그날 한 말의 벡터 ("오늘은 일찍 자요"만으로는 어떤 날이었는지 알 수 없음).
그날 한 말은 벡터로만 저장하고 글자는 제외.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from threading import RLock

import safety
from config import DATA
from embed import Embedder
from memory import SURE, day_number, to_date
from store import Store, quote

NAME = "notes"
FIELDS = [("state", "text", 8), ("guest", "text", 64), ("receipt", "int", 0), ("note", "int", 0), ("day", "int", 0), ("text", "text", 400), ("data", "text", 1000)]
LONGEST = 60
NEAR = 0.40      # 기억(0.55)보다 낮은 값 (짧은 쪽지는 같은 일이어도 점수가 낮고, 엉뚱한 것은 AI가 제외, 실험.md 5번)
CONTACT = re.compile(r"https?:|www\.|\.(?:com|net|kr)\b|[\w.+-]+@|@\w{3,}|\d{2,3}[\s.-]?\d{3,4}[\s.-]?\d{4}", re.I)


def refuse(text: str) -> str:
    """붙일 수 없는 이유. 위기 말은 여기서 확인하지 않음 (거절이 아니라 109나 112 안내 필요)."""
    if len(text) < 2:
        return "쪽지를 적어 주세요."
    if len(text) > LONGEST:
        return f"쪽지는 {LONGEST}자까지 적을 수 있습니다."
    return "연락처나 주소는 빼고 적어 주세요." if CONTACT.search(text) else ""


class Notes:
    def __init__(self, store: Store, embedder: Embedder) -> None:
        self.store, self.embedder = store, embedder
        store.ensure(NAME, FIELDS)
        self._last_id = 0
        self._lock = RLock()
        self._shown: dict[str, set[int]] = {}       # 같은 쪽지를 같은 손님에게 두 번 추천하는 것 방지 (서버를 끄면 초기화)

    def _add(self, state: str, guest: str, receipt: int, day: date, text: str, told: list[str], data: dict) -> None:
        texts = list(dict.fromkeys([text, *(t.strip() for t in told if t.strip())]))
        first = self._last_id = max(self._last_id + 1, int(datetime.now().timestamp() * 1_000_000))
        self._last_id += len(texts)
        shared = {"state": state, "guest": guest, "receipt": receipt, "note": first, "day": day_number(day), "text": text, "data": json.dumps(data, ensure_ascii=False)}
        self.store.insert(NAME, [{"id": first + i, "vector": vector.tolist(), **shared} for i, vector in enumerate(self.embedder.many(texts))])

    def left(self, guest: str, day: date) -> set[str]:
        """이 손님이 그날 쪽지를 남긴 영수증."""
        return {str(row["receipt"]) for row in self.store.query(NAME, f"guest == {quote(guest)} and day == {day_number(day)}", ["receipt"], 100)}

    def leave(self, guest: str, receipt: str, day: date, text: str, said: str, event: str, dish: str) -> bool:
        """손님이 남긴 쪽지 저장. 사람이 읽기 전까지는 비공개. 하루에 한 장만 받고, 넘치면 False. 답이 끊겨 같은 영수증으로 다시 누른 경우는 이미 받은 것으로 처리."""
        with self._lock:
            before = self.left(guest, day)
            if not before and not self.store.query(NAME, f"guest == {quote(guest)} and receipt == {int(receipt)}", ["id"], 1):
                self._add("wait", guest, int(receipt), day, text, [said, event], {"event": event, "dish": dish})
        return not before or str(int(receipt)) in before

    def put_up(self, lines: str, dishes: set[str], day: date) -> list[str]:
        """사람이 이미 읽은 쪽지를 여러 장 바로 붙이기. 한 줄에 한 장, 뒤에 '| 요리 이름' 추가 가능. 붙이지 못한 줄과 이유 반환."""
        left = []
        with self._lock:
            have = {note["text"] for state in ("up", "wait") for note in self.all(state)}
            for line in filter(None, (" ".join(raw.split()) for raw in lines.splitlines())):
                text, _, dish = (part.strip() for part in line.partition("|"))
                wrong = "위기 말로 보입니다" if safety.look(text) else refuse(text) or ("이미 있습니다" if text in have else "") or ("요리표에 없는 요리입니다" if dish and dish not in dishes else "")
                if wrong:
                    left.append(f"{line} → {wrong}")
                    continue
                self._add("up", "", 0, day, text, [], {"event": "", "dish": dish})
                have.add(text)
        return left

    def seed_default(self, dishes: set[str], day: date, path: Path | None = None) -> int:
        """비어 있는 새 저장소에 기본 쪽지를 한 번만 게시. 이미 쪽지가 있거나 한 번 채웠으면 생략."""
        source = path or (DATA / "board_seed.txt")
        stamp = self.store.folder / "board.seeded"
        if not source.is_file() or stamp.is_file():
            return 0
        with self._lock:
            if stamp.is_file() or self.all("up") or self.all("wait"):
                return 0
            added = 0
            have: set[str] = set()
            for raw in source.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [part.strip() for part in line.split("|")]
                text = " ".join(parts[0].split())
                dish = parts[1] if len(parts) > 1 else ""
                context = parts[2] if len(parts) > 2 else ""
                if not text or text in have or safety.look(text) or refuse(text):
                    continue
                if dish and dish not in dishes:
                    continue
                self._add("up", "", 0, day, text, [context] if context else [], {"event": context, "dish": dish})
                have.add(text)
                added += 1
            try:
                stamp.write_text(f"{day.isoformat()} {added}\n", encoding="utf-8")
            except OSError:
                pass
            return added

    def all(self, state: str, but: str | None = None) -> list[dict]:
        """최근에 적거나 붙인 순서의 쪽지. but은 제외할 손님."""
        rows = self.store.query(NAME, f'state == "{state}"' + (f" and guest != {quote(but)}" if but else ""), ["id", "note", "day", "text", "data"], 16000)
        return [{"id": str(row["id"]), "text": row["text"], "day": to_date(row["day"]).isoformat(), "dish": json.loads(row["data"])["dish"]}
                for row in sorted(rows, key=lambda row: row["id"], reverse=True) if row["id"] == row["note"]]

    def approve(self, number: str) -> None:
        """벽에 붙이기. 최근에 붙인 것이 앞에 오도록 번호 새로 부여."""
        with self._lock:
            rows = self.store.query(NAME, f"note == {int(number)}", ["id", "vector", *(name for name, *_ in FIELDS)])
            if not rows:            # 두 번 눌렀거나 그사이 손님이 지운 쪽지
                return
            first = self._last_id = max(self._last_id + 1, int(datetime.now().timestamp() * 1_000_000))
            self._last_id += len(rows)
            rows.sort(key=lambda row: row["id"])
            self.store.insert(NAME, [{**row, "id": first + i, "note": first, "vector": [float(x) for x in row["vector"]], "state": "up"} for i, row in enumerate(rows)])
            self.store.delete(NAME, f"note == {int(number)}")

    def remove(self, number: str) -> None:
        with self._lock:
            self.store.delete(NAME, f"note == {int(number)}")

    def forget(self, guest: str, receipt: str | None = None) -> None:
        """손님이 그날을 잊어 달라고 하면 그날 남긴 쪽지도 벽에서 제거."""
        with self._lock:
            self.store.delete(NAME, f"guest == {quote(guest)}" + (f" and receipt == {int(receipt)}" if receipt else ""))
            if not receipt:
                self._shown.pop(guest, None)

    def near(self, guest: str, queries: list[str], limit: int = 8) -> list[dict]:
        """비슷한 하루의 쪽지 후보. 본인이 남긴 것과 이미 본 것은 제외."""
        best: dict[int, dict] = {}
        for query in dict.fromkeys(q.strip() for q in queries if q and q.strip()):
            for hit in self.store.search(NAME, self.embedder.one(query), f'state == "up" and guest != {quote(guest)}', 50, ["note", "text", "data"]):
                if hit["score"] >= NEAR and hit["note"] not in self._shown.get(guest, ()) and hit["score"] > best.get(hit["note"], {"score": 0})["score"]:
                    best[hit["note"]] = hit
        ranked = sorted(best.values(), key=lambda hit: hit["score"], reverse=True)[:limit]
        return [{"id": str(hit["note"]), "text": hit["text"], **json.loads(hit["data"]), "score": round(hit["score"], 3), "sure": hit["score"] >= SURE} for hit in ranked]

    def mark_shown(self, guest: str, number: str) -> None:
        self._shown.setdefault(guest, set()).add(int(number))
