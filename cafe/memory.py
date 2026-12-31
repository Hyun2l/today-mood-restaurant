"""손님 기억. 손님이 한 말을 벡터DB에 저장하고, 뜻이 비슷한 지난날 검색.

하루를 한 덩어리로 넣지 않고 오늘 이름, 손님 말, 식후 한 줄을 따로 벡터로 저장 ("신발 다 젖었다"로
"양말까지 다 젖었다"를 바로 찾기 위함). 나눠 저장한 결과, 찾아낸 떠올려도 되는 날이 두 배로 증가(실험.md 2번).

기억은 이 컴퓨터의 파일에만 저장. 손님이 영수증을 지우면 벡터까지 함께 삭제.
위기 말은 저장 대상에서 제외(safety.py에서 먼저 차단).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from threading import RLock

from dishes import never_eats
from embed import Embedder
from store import Store, quote
from words import ago

NAME = "memory"
FIELDS = [("guest", "text", 64), ("kind", "text", 8), ("day", "int", 0), ("visit", "int", 0), ("text", "text", 1200), ("data", "text", 6000)]
NEAR = 0.55      # 이보다 멀면 후보에서 제외. 정말 이어지는 날인지는 주인장 AI가 판단
SURE = 0.70      # AI가 없을 때 떠올리는 데 필요한 최소 가까움(실험.md 2번)
FRESH = 0.04                  # 최근 기억에 주는 작은 가산점

# 같은 날짜 예정의 핵심 단어를 비교할 때 제외할 일반 시간·장소·수식·보조 단어
PLAN_STOP = frozenset({
    "오늘", "내일", "모레", "오전", "오후", "아침", "점심", "저녁", "밤", "주말", "다음", "이번", "당일",
    "회사", "직장", "학교", "대학", "친구", "가족", "엄마", "아빠", "부모님", "동생", "선배", "후배", "동료", "사람",
    "최종", "중간", "기말", "정기", "중요", "중요한", "마지막",
    "일정", "약속", "예약", "준비", "계획", "행사", "보기", "가기", "하기", "오기", "치기", "가는", "보는", "하는", "있는", "앞둔",
})


def day_number(moment: datetime | date) -> int:
    return moment.year * 10000 + moment.month * 100 + moment.day


def to_date(number: int) -> date:
    return date(number // 10000, number // 100 % 100, number % 100)


def _clean_avoid(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return list(dict.fromkeys(str(item).strip() for item in raw if str(item).strip()))


def _taste_label(avoid: list[str], note: str) -> str:
    if avoid:
        return " · ".join(avoid)
    clean = " ".join(note.split())
    return f"{clean[:27].rstrip()}…" if len(clean) > 28 else clean


def _taste_key(avoid: list[str], note: str) -> tuple:
    if avoid:
        return ("avoid", frozenset(avoid))
    return ("note", " ".join(note.split()))


def _plan_name(note: dict) -> str:
    what = str(note.get("what") or "").strip()
    if what:
        return what
    text = str(note.get("text") or "").strip()
    return re.sub(r"\s*\(\d{4}-\d{2}-\d{2}\)\s*$", "", text).strip()


def _plan_tokens(name: str) -> set[str]:
    tokens = set()
    for raw in re.findall(r"[가-힣A-Za-z0-9]+", name.lower()):
        if len(raw) < 2 or raw.isdigit() or re.fullmatch(r"\d+차", raw) or raw in PLAN_STOP:
            continue
        tokens.add(raw)
    return tokens


def _same_plan(a: dict, b: dict) -> bool:
    """같은 날짜의 두 예정이 같은 일을 가리키는지 판별('면접' vs '회사 면접')."""
    if not a.get("on") or a.get("on") != b.get("on"):
        return False
    if a.get("text") and a.get("text") == b.get("text"):
        return True
    name_a, name_b = _plan_name(a), _plan_name(b)
    compact_a = re.sub(r"[^가-힣A-Za-z0-9]", "", name_a).lower()
    compact_b = re.sub(r"[^가-힣A-Za-z0-9]", "", name_b).lower()
    if not compact_a or not compact_b:
        return False
    if compact_a == compact_b:
        return True
    short, long = (compact_a, compact_b) if len(compact_a) <= len(compact_b) else (compact_b, compact_a)
    if len(short) >= 2 and short in long:
        return True
    tokens_a, tokens_b = _plan_tokens(name_a), _plan_tokens(name_b)
    if tokens_a & tokens_b:
        return True
    return any(ta.startswith(tb) or tb.startswith(ta) for ta in tokens_a for tb in tokens_b)


class Memory:
    def __init__(self, store: Store, embedder: Embedder) -> None:
        self.store, self.embedder = store, embedder
        store.ensure(NAME, FIELDS)
        self._last_id = 0
        self._lock = RLock()

    def _new_id(self) -> int:
        self._last_id = max(self._last_id + 1, int(datetime.now().timestamp() * 1_000_000))
        return self._last_id

    def _add(self, guest: str, kind: str, day: date, texts: list[str], data: dict) -> int:
        """문장마다 한 줄씩 저장, 같은 날의 줄은 visit 번호로 묶음. 첫 줄의 id가 그 번호."""
        ids = [self._new_id() for _ in texts]
        shared = {"guest": guest, "kind": kind, "day": day_number(day), "visit": ids[0], "data": json.dumps(data, ensure_ascii=False)}
        self.store.insert(NAME, [{"id": number, "vector": vector.tolist(), "text": text[:380], **shared}
                                 for number, vector, text in zip(ids, self.embedder.many(texts), texts)])
        return ids[0]

    def add_visit(self, guest: str, moment: datetime, said: str, event: str, feeling: str, dish: dict | None, line: str, diary: str, plan: str = "", only: bool = False, mood: str = "") -> int:
        """방문 한 번을 기억 하나로 저장. only는 전에 먹은 요리만 시킨 날 ("비 맞은 날 먹은 거 또 줘"를 저장하면 그날도 비를 맞은 것으로 떠올리는 문제)."""
        texts = list(dict.fromkeys(part.strip() for part in (event, "" if only and (event or diary) else said, diary) if part.strip()))
        data = {"at": moment.isoformat(timespec="minutes"), "said": said, "event": event, "feeling": feeling,
                "dish": dish, "line": line, "diary": diary, "plan": plan, "only": only, "mood": mood}
        return self._add(guest, "visit", moment.date(), texts, data)

    def add_note(self, guest: str, kind: str, day: date, text: str, data: dict) -> int | None:
        """취향이나 못 먹는 것(taste), 앞으로 있을 일(plan) 저장. 한 영수증에서 같은 내용은 중복 제외. 다른 날 또 말했으면 따로 저장 (한 날을 잊어도 유지)."""
        existing = self._rows(guest, kind)
        if any(note["text"] == text and note["data"].get("from") == data.get("from") for note in existing):
            return None
        if kind == "plan" and data.get("from") is not None:
            candidate = {"text": text, **data}
            if any(note["data"].get("from") == data.get("from") and _same_plan({"text": note["text"], **note["data"]}, candidate) for note in existing):
                return None
        return self._add(guest, kind, day, [text], data)

    def _rows(self, guest: str, kind: str) -> list[dict]:
        where = f'guest == {quote(guest)} and kind == "{kind}"'
        rows = self.store.query(NAME, where, ["id", "visit", "day", "text", "data"])
        return sorted(({**row, "data": json.loads(row["data"])} for row in rows if row["id"] == row["visit"]), key=lambda row: (row["day"], row["id"]), reverse=True)

    def visits(self, guest: str, until: date | None = None) -> list[dict]:
        """until 뒤의 날은 제외 ([하루 뒤로]로 미리 적어 둔 날을 "아까는"이라고 꺼내는 것 방지)."""
        return [{"id": str(row["id"]), "day": to_date(row["day"]).isoformat(), **row["data"]} for row in self._rows(guest, "visit") if until is None or row["day"] <= day_number(until)]

    def notes(self, guest: str, kind: str) -> list[dict]:
        return [{"id": str(row["id"]), "text": row["text"], "day": to_date(row["day"]).isoformat(), **row["data"]} for row in self._rows(guest, kind)]

    def tastes(self, guest: str) -> list[dict]:
        """손님에게 기억해 둔 입맛·못 먹는 재료 목록. 최신순이며 같은 항목은 대표 한 건으로 정리."""
        items: list[dict] = []
        seen: set[tuple] = set()
        for row in self._rows(guest, "taste"):
            avoid = _clean_avoid(row["data"].get("avoid"))
            note = row["text"]
            key = _taste_key(avoid, note)
            if key in seen:
                continue
            seen.add(key)
            items.append({
                "id": int(row["id"]),
                "label": _taste_label(avoid, note),
                "note": note,
                "avoid": avoid,
                "day": to_date(row["day"]).isoformat(),
                "visit": str(row["data"].get("from") or ""),
            })
        return items

    def forget_taste(self, guest: str, item_id: int) -> bool:
        """해당 손님의 taste 기록만 안전하게 삭제. 같은 항목이 여러 날에 걸쳐 중복 저장돼 있으면 함께 정리."""
        if isinstance(item_id, bool) or not isinstance(item_id, int):
            return False
        with self._lock:
            rows = self._rows(guest, "taste")
            target = next((row for row in rows if int(row["id"]) == item_id), None)
            if target is None:
                return False
            key = _taste_key(_clean_avoid(target["data"].get("avoid")), target["text"])
            matched = [row for row in rows if _taste_key(_clean_avoid(row["data"].get("avoid")), row["text"]) == key]
            removed_avoid: set[str] = set()
            for row in matched:
                removed_avoid.update(_clean_avoid(row["data"].get("avoid")))
                self.store.delete(NAME, f'guest == {quote(guest)} and kind == "taste" and visit == {int(row["visit"])}')
            if removed_avoid:
                # 같은 재료가 이전 영수증 원문(visit.said/diary)에서 다시 살아나지 않게, 현재까지 저장된 영수증에만 해제 표시 저장
                visits = self._rows(guest, "visit")
                from_visits = {
                    name
                    for visit in visits
                    for text in (visit["data"].get("said", ""), f"{visit['data'].get('said', '')}. {visit['data'].get('diary', '')}")
                    for name in never_eats(text)
                }
                overlap = removed_avoid & from_visits
                if overlap:
                    until = max(int(visit["id"]) for visit in visits)
                    self._add(guest, "off", date.today(), [", ".join(sorted(overlap))], {"avoid": sorted(overlap), "until": until})
            return True

    def recall(self, guest: str, queries: list[str], today: date, limit: int = 3) -> list[dict]:
        """여러 말로 찾은 결과 합치기. 오늘 쌓인 것과 비슷하지 않은 것은 제외."""
        best: dict[int, dict] = {}
        for query in dict.fromkeys(q.strip() for q in queries if q and q.strip()):
            where = f'guest == {quote(guest)} and kind == "visit" and day < {day_number(today)}'
            for hit in self.store.search(NAME, self.embedder.one(query), where, 24, ["visit", "day", "data"]):
                if hit["visit"] not in best or hit["score"] > best[hit["visit"]]["score"]:
                    best[hit["visit"]] = hit
        found = []
        for hit in best.values():
            if hit["score"] < NEAR:
                continue
            then = to_date(int(hit["day"]))
            data = json.loads(hit["data"])
            fresh = FRESH * 0.5 ** ((today - then).days / 14)
            found.append({"id": str(hit["visit"]), "ago": ago(then, today), "day": then.isoformat(), "said": "" if data.get("only") else data["said"], "event": data["event"] or data["said"],
                          "feeling": data.get("feeling", ""), "mood": data.get("mood", ""), "dish": (data.get("dish") or {}).get("name", ""), "dish_id": (data.get("dish") or {}).get("id"), "plan": data.get("plan", ""), "diary": data.get("diary", ""),
                          "score": round(hit["score"], 3), "sure": hit["score"] >= SURE, "rank": hit["score"] + fresh})
        found.sort(key=lambda item: item["rank"], reverse=True)
        return found[:limit]

    def due_plan(self, guest: str, today: date) -> dict | None:
        """손님이 앞으로 있다고 했던 일 가운데, 오늘이거나 지난 사흘 안에 지나간 것. 두 날에 말했어도 한 번만 반환."""
        noted = self.notes(guest, "plan")
        asked = [n for n in noted if n.get("asked")]
        plans = [
            n for n in noted
            if not n.get("asked")
            and not any(_same_plan(n, done) for done in asked)
            and today - timedelta(days=3) <= date.fromisoformat(n["on"]) <= today
        ]
        return min(plans, key=lambda n: n["on"], default=None)

    def mark_asked(self, guest: str, note: dict, today: date) -> None:
        """두 날에 말한 일이면 둘 다 표시 (한쪽에만 표시하면 그 영수증을 지웠을 때 같은 일을 또 꺼내는 문제).
        인사를 쓰는 사이 지워진 일이면 중단 ([처음으로]가 새로 만든 약속에 표시하면 다시 들어왔을 때 꺼내지 않는 문제)."""
        with self._lock:
            noted = self.notes(guest, "plan")
            if all(same["id"] != note["id"] for same in noted):
                return
            for same in noted:
                if same["id"] == note["id"] or _same_plan(same, note):
                    if same.get("asked"):
                        continue
                    self.forget(guest, same["id"])
                    self._add(guest, "plan", date.fromisoformat(same["day"]), [same["text"]], {"what": same.get("what", ""), "on": same["on"], "from": same.get("from"), "asked": today.isoformat()})

    def cannot_eat(self, guest: str) -> set[str]:
        """못 먹는 재료. AI가 적어 둔 것에, 간직한 손님 말을 코드가 다시 읽은 것 추가 (AI가 빼먹은 재료 누락 방지)."""
        noted = {name for note in self.notes(guest, "taste") for name in note.get("avoid", [])}
        dismissed: dict[str, int] = {}
        for off in self._rows(guest, "off"):
            until = int(off["data"].get("until") or 0)
            for name in _clean_avoid(off["data"].get("avoid")):
                if until > dismissed.get(name, 0):
                    dismissed[name] = until
        # 식후 한 줄은 손님 말에 이어서 읽기. 손님 말은 따로도 확인 필요 ("우유를 못 마셔요"가 한 줄에 적은 감기 이야기 때문에 그날 일로 바뀌는 것 방지)
        from_visits = {
            name
            for visit in self.visits(guest)
            for text in (visit["said"], f"{visit['said']}. {visit['diary']}")
            for name in never_eats(text)
            if int(visit["id"]) > dismissed.get(name, 0)
        }
        return noted | from_visits

    def forget(self, guest: str, number: str) -> None:
        """기억 하나 삭제. 영수증을 지우면 그날 적어 둔 입맛과 앞으로 있을 일도 함께 삭제."""
        with self._lock:                # 꺼냈다는 표시 도중 삭제 방지 (그 표시만 남는 문제)
            gone = [note["id"] for kind in ("taste", "plan") for note in self.notes(guest, kind) if note.get("from") == str(number)]
            for each in [*gone, number]:
                self.store.delete(NAME, f"guest == {quote(guest)} and visit == {int(each)}")

    def forget_all(self, guest: str) -> None:
        with self._lock:
            self.store.delete(NAME, f"guest == {quote(guest)}")
