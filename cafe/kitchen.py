"""요리 찾기. 벡터DB의 menu 칸에서 '손님이 할 법한 말', '결국 어떤 날', '어떤 맛'을 따로 검색해 합산."""

from __future__ import annotations

import hashlib
import json

from dishes import Dish
from embed import Embedder
from store import Store

NAME = "menu"
FIELDS = [("dish", "int", 0), ("kind", "text", 8), ("text", "text", 300)]
MEANING_WEIGHT = 0.7      # 손님 말과 닮은 말보다 뜻이 닮은 날에 더 큰 비중 (처음 보는 일은 낱말로 검색 불가, 실험.md 8번)
TASTE_WEIGHT = 0.1        # 맛은 작은 비중만 반영 (0.4에서는 맛이 그날 일보다 우선되는 문제, 실험.md 1번)
SECOND_WEIGHT = 0.15      # 한 문장만 우연히 겹친 요리를 누르기 위해 둘째로 가까운 문장 점수도 조금 반영


def rows_of(menu: dict[int, Dish]) -> list[dict]:
    """요리마다 맛 한 줄, 손님이 할 법한 말 여러 줄(when), 결국 어떤 날인지 여러 줄(mean). 날은 한 줄씩 나눠 저장 (손님 말과의 유사도 확보)."""
    rows = []
    for dish in menu.values():
        rows.append({"dish": dish.id, "kind": "taste", "text": f"{dish.name}. {dish.taste}"})
        for text in dict.fromkeys(dish.when + dish.days):
            rows.append({"dish": dish.id, "kind": "when", "text": text})
        for text in dict.fromkeys(dish.when + dish.means):
            rows.append({"dish": dish.id, "kind": "mean", "text": text})
    return [{"id": number, **row} for number, row in enumerate(rows, 1)]


class Kitchen:
    def __init__(self, store: Store, embedder: Embedder, menu: dict[int, Dish]) -> None:
        self.store, self.embedder, self.menu = store, embedder, menu
        self.refresh()

    def refresh(self) -> bool:
        """요리표가 바뀌었으면 벡터DB 재생성. 바뀐 문장만 새로 계산."""
        rows = rows_of(self.menu)
        mark = hashlib.sha1(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
        stamp = self.store.folder / "menu.stamp"
        if stamp.is_file() and stamp.read_text() == mark and self.store.count(NAME) == len(rows):
            self.store.ensure(NAME, FIELDS)
            self.rows = len(rows)
            return False
        vectors = self.embedder.many([row["text"] for row in rows], keep=True)
        self.store.drop(NAME)
        self.store.ensure(NAME, FIELDS)
        self.store.insert(NAME, [{**row, "vector": vector.tolist()} for row, vector in zip(rows, vectors)])
        stamp.write_text(mark)
        self.rows = len(rows)
        return True

    def _best(self, texts: list[str], kind: str) -> dict[int, dict]:
        """요리마다 가장 가까운 줄 검색. 찾는 말이 여럿이면 말마다 찾은 점수의 평균 사용. 같은 요리의 둘째로 가까운 문장도 조금 섞어 단일 낱말 우연 일치 완화."""
        found: dict[int, list[dict]] = {}
        for vector in self.embedder.many(texts):
            closest: dict[int, list[dict]] = {}
            for hit in self.store.search(NAME, vector, f'kind == "{kind}"', self.rows, ["dish", "text"]):
                hits = closest.setdefault(int(hit["dish"]), [])
                if len(hits) < 2:
                    hits.append(hit)
            for dish, hits in closest.items():
                score = hits[0]["score"] if len(hits) < 2 else (1 - SECOND_WEIGHT) * hits[0]["score"] + SECOND_WEIGHT * hits[1]["score"]
                found.setdefault(dish, []).append({"text": hits[0]["text"], "score": score})
        return {dish: {"text": max(hits, key=lambda h: h["score"])["text"], "score": sum(h["score"] for h in hits) / len(texts)} for dish, hits in found.items()}

    def find(self, when: str | list[str], taste: str = "", avoid: set[str] | None = None, recent: set[int] | None = None, limit: int = 16, day: str | list[str] | None = None) -> list[dict]:
        """day는 "결국 어떤 날"인지 넓게 풀어 쓴 말. AI가 없어 풀어 쓰지 못했으면 비워 두고 손님 말끼리만 비교 (풀어 쓰지 않은 말을 뜻 줄과 비교하면 오히려 결과 악화, 실험.md 8번). 못 먹는 재료가 든 요리는 완전히 제외. 요즘 먹은 요리는 순위를 조금 낮춤."""
        whens = [text for text in dict.fromkeys([when] if isinstance(when, str) else when) if text.strip()] or [taste]
        by_when = self._best(whens, "when")
        if isinstance(day, str):
            day = [day] if day else []
        days = [text for text in dict.fromkeys(day or []) if text.strip()]
        by_mean, weight = (self._best(days, "mean"), MEANING_WEIGHT) if days else ({}, 0)
        by_taste = self._best([taste] if taste.strip() else whens, "taste")
        found = []
        for dish in self.menu.values():
            if avoid and avoid & set(dish.allergens):
                continue
            a, b, c = by_when.get(dish.id), by_taste.get(dish.id), by_mean.get(dish.id)
            told = (1 - weight) * (a["score"] if a else 0) + weight * (c["score"] if c else 0)
            score = (1 - TASTE_WEIGHT) * told + TASTE_WEIGHT * (b["score"] if b else 0)
            if recent and dish.id in recent:
                score -= 0.06
            found.append({"id": dish.id, "name": dish.name, "taste": dish.taste, "near": a["text"] if a else "", "mean": c["text"] if c else "", "score": round(score, 3)})
        found.sort(key=lambda item: item["score"], reverse=True)
        return found[:limit]
