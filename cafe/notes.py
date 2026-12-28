"""벽의 쪽지. 손님이 이름 없이 남긴 한 줄을 벡터DB에 두고, 비슷한 하루를 보낸 다른 손님에게 보여 준다.

기억(memory.py)은 본인에게만, 쪽지는 남에게 보인다. 그래서 따로 받고, 사람이 읽고 붙인 것(up)만 찾는다.
쪽지마다 두세 줄을 넣는다. 쪽지 글과, 남긴 손님이 그날 한 말의 벡터다. "오늘은 일찍 자요"만으로는 어떤 날이었는지 모르기 때문이다.
그날 한 말은 벡터로만 두고 글자는 적지 않는다.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from threading import RLock

import safety
from embed import Embedder
from memory import SURE, day_number, to_date
from store import Store, quote

NAME = "notes"
FIELDS = [("state", "text", 8), ("guest", "text", 64), ("receipt", "int", 0), ("note", "int", 0), ("day", "int", 0), ("text", "text", 400), ("data", "text", 1000)]
LONGEST = 60
BOARD = 30       # 게시판에 한 번에 보여 주는 장수
NEAR = 0.40      # 기억(0.55)보다 낮게 둔다. 짧은 쪽지는 같은 일이어도 점수가 낮고, 엉뚱한 것은 AI가 거른다(실험.md 5번)
CONTACT = re.compile(r"https?:|www\.|\.(?:com|net|kr)\b|[\w.+-]+@|@\w{3,}|\d{2,3}[\s.-]?\d{3,4}[\s.-]?\d{4}", re.I)


def refuse(text: str) -> str:
    """붙일 수 없는 까닭. 위기 말은 여기서 보지 않는다. 그때는 거절이 아니라 109 안내가 나가야 한다."""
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
        self._shown: dict[str, set[int]] = {}       # 같은 쪽지를 같은 손님에게 두 번 보이지 않는다. 서버를 끄면 잊는다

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
        """손님이 남긴 쪽지. 사람이 읽기 전까지는 아무에게도 보이지 않는다. 하루에 한 장만 받고, 넘치면 False다. 답이 끊겨 같은 영수증으로 다시 누른 것은 이미 받은 것으로 친다."""
        with self._lock:
            before = self.left(guest, day)
            if not before and not self.store.query(NAME, f"guest == {quote(guest)} and receipt == {int(receipt)}", ["id"], 1):
                self._add("wait", guest, int(receipt), day, text, [said, event], {"event": event, "dish": dish})
        return not before or str(int(receipt)) in before

    def put_up(self, lines: str, dishes: set[str], day: date) -> list[str]:
        """사람이 이미 읽은 쪽지를 여러 장 바로 붙인다. 한 줄에 한 장, 뒤에 '| 요리 이름'을 적어도 된다. 붙이지 못한 줄과 까닭을 돌려준다."""
        left = []
        with self._lock:
            have = {note["text"] for state in ("up", "wait") for note in self.all(state)}
            for line in filter(None, (" ".join(raw.split()) for raw in lines.splitlines())):
                text, _, dish = (part.strip() for part in line.partition("|"))
                wrong = "위기 말로 보입니다" if safety.is_crisis(text) else refuse(text) or ("이미 있습니다" if text in have else "") or ("요리표에 없는 요리입니다" if dish and dish not in dishes else "")
                if wrong:
                    left.append(f"{line} → {wrong}")
                    continue
                self._add("up", "", 0, day, text, [], {"event": "", "dish": dish})
                have.add(text)
        return left

    def all(self, state: str) -> list[dict]:
        rows = self.store.query(NAME, f'state == "{state}"', ["id", "note", "day", "text", "data"], 16000)
        return [{"id": str(row["id"]), "text": row["text"], "day": to_date(row["day"]).isoformat(), "dish": json.loads(row["data"])["dish"]}
                for row in sorted(rows, key=lambda row: row["id"], reverse=True) if row["id"] == row["note"]]

    def board(self, guest: str) -> list[dict]:
        """게시판에 걸 쪽지. 최근에 붙인 것이 앞이다. 본인이 남긴 것은 빼고, 쪽지 글과 그날 먹은 요리만 준다."""
        rows = self.store.query(NAME, f'state == "up" and guest != {quote(guest)}', ["id", "note", "text", "data"], 16000)
        return [{"text": row["text"], "dish": json.loads(row["data"])["dish"]}
                for row in sorted(rows, key=lambda row: row["id"], reverse=True) if row["id"] == row["note"]]

    def approve(self, number: str) -> None:
        """벽에 붙인다. 번호를 새로 매겨 최근에 붙인 것이 앞에 오게 한다."""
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
        """손님이 그날을 잊어 달라고 하면 그날 남긴 쪽지도 벽에서 뗀다."""
        with self._lock:
            self.store.delete(NAME, f"guest == {quote(guest)}" + (f" and receipt == {int(receipt)}" if receipt else ""))
            if not receipt:
                self._shown.pop(guest, None)

    def near(self, guest: str, queries: list[str], limit: int = 8) -> list[dict]:
        """비슷한 하루의 쪽지 후보. 본인이 남긴 것과 이미 본 것은 뺀다."""
        best: dict[int, dict] = {}
        for query in dict.fromkeys(q.strip() for q in queries if q and q.strip()):
            for hit in self.store.search(NAME, self.embedder.one(query), f'state == "up" and guest != {quote(guest)}', 50, ["note", "text", "data"]):
                if hit["score"] >= NEAR and hit["note"] not in self._shown.get(guest, ()) and hit["score"] > best.get(hit["note"], {"score": 0})["score"]:
                    best[hit["note"]] = hit
        ranked = sorted(best.values(), key=lambda hit: hit["score"], reverse=True)[:limit]
        return [{"id": str(hit["note"]), "text": hit["text"], **json.loads(hit["data"]), "score": round(hit["score"], 3), "sure": hit["score"] >= SURE} for hit in ranked]

    def mark_shown(self, guest: str, number: str) -> None:
        self._shown.setdefault(guest, set()).add(int(number))
