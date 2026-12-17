"""점수만 보는 상태 기계. 질의 경로에서 생성 모델은 부르지 않는다."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = DATA / "cafe.db"
MODEL_NAME = "dragonkue/BGE-m3-ko"

AVOID_CUES = ("알레르기", "못 먹", "못먹", "빼 줘", "빼줘", "없이")
STATE_CUES = (
    (("우울", "울적", "슬프", "가라앉", "추워", "춥", "피곤", "지쳤", "힘들"), "warm_soft"),
    (("외로", "혼자", "쓸쓸"), "home_meal"),
    (("배고", "출출", "허기", "속이 비"), "home_meal"),
    (("화", "짜증", "열받", "스트레스", "신경질"), "intense"),
    (("더워", "덥", "기분 좋", "설레", "신나", "뿌듯"), "light"),
    (("심심", "입맛"), "side"),
)


def preferred_class(text: str) -> str:
    for words, kind in STATE_CUES:
        if any(word in text for word in words):
            return kind
    return ""


def _real_steps(doc: dict) -> bool:
    steps = doc.get("steps") or []
    if not steps:
        return False
    return not steps[0]["text"].startswith("재료를 준비해")


def _tier(doc: dict, kind: str, text: str) -> int:
    name = doc["dish_name"]
    category = doc.get("category") or ""
    method = doc.get("method") or ""
    spicy = any(word in name for word in ("매콤", "매운", "고추", "떡볶이", "짬뽕", "불닭", "매운탕", "제육", "김치찌개", "순두부찌개"))
    cold = any(token in name for token in ("냉", "화채", "빙수", "샐러드", "소르베"))
    if kind == "warm_soft":
        return 0 if category == "국&찌개" or "죽" in name else 1
    if kind == "home_meal":
        return 0 if category == "밥" else 1
    if kind == "intense":
        if spicy and method == "튀기기":
            return 0
        if spicy or method == "튀기기":
            return 1
        return 2
    if kind == "light" and any(word in text for word in ("더워", "덥")):
        return 0 if cold else 1
    if kind == "light":
        return 0 if category == "후식" else 1
    return 0


def choose_recipe(text: str, catalog: dict[int, dict], kind: str, recent: set[int], blocked: set[str]) -> dict | None:
    pool = []
    for doc in catalog.values():
        if doc.get("sensory_class") != kind or doc["rcp_seq"] in recent:
            continue
        if blocked and blocked.intersection(doc["allergen_words"]):
            continue
        if not _real_steps(doc):
            continue
        pool.append(doc)
    if not pool:
        return None
    return min(pool, key=lambda doc: (_tier(doc, kind, text), doc.get("step_count", 9), doc["rcp_seq"]))


def load_lines() -> dict[str, str]:
    lines = {}
    for raw in (ROOT / "lines.txt").read_text(encoding="utf-8").splitlines():
        if "\t" not in raw:
            continue
        key, value = raw.split("\t", 1)
        lines[key] = value.strip()
    return lines


class CafeAgent:
    def __init__(self) -> None:
        import torch
        from pymilvus import MilvusClient
        from sentence_transformers import SentenceTransformer

        self.lines = load_lines()
        self.thresholds = json.loads((DATA / "thresholds.json").read_text(encoding="utf-8"))
        self.recipes = {
            item["rcp_seq"]: item for item in json.loads((DATA / "recipes.json").read_text(encoding="utf-8"))
        }
        self.quotes = json.loads((ROOT / "quotes.json").read_text(encoding="utf-8"))
        self.suggestions = json.loads((ROOT / "suggestions.json").read_text(encoding="utf-8"))
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.model = SentenceTransformer(MODEL_NAME, device=device, model_kwargs={"torch_dtype": torch.float16})
        self.model.max_seq_length = 256
        self.client = MilvusClient(uri=str(DB_PATH))
        for name in ("recipes", "quotes", "suggestions"):
            try:
                self.client.load_collection(name)
            except Exception:
                pass

    def embed(self, text: str) -> np.ndarray:
        vector = self.model.encode(
            [text],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )[0]
        return np.asarray(vector, dtype=np.float32)

    def search(self, name: str, vector: np.ndarray, limit: int) -> list[dict]:
        hits = self.client.search(
            collection_name=name,
            data=[vector.tolist()],
            limit=limit,
            output_fields=["label", "rcp_seq"],
            search_params={"metric_type": "COSINE"},
        )[0]
        found = []
        for hit in hits:
            entity = hit.get("entity") or {}
            seq = entity.get("rcp_seq")
            found.append({"id": int(hit["id"]), "rcp_seq": int(seq if seq is not None else hit["id"]), "score": float(hit["distance"])})
        return found

    def blocked_allergens(self, text: str) -> set[str]:
        if not any(cue in text for cue in AVOID_CUES):
            return set()
        words = {"땅콩", "우유", "밀", "달걀", "새우", "게"}
        return {word for word in words if word in text or (word == "달걀" and "계란" in text)}

    def visit(self, text: str, recent: list[int], asked: bool) -> dict:
        text = " ".join(text.split())
        if not text:
            return {"kind": "ask", "line": self.lines["인사"]}
        vector = self.embed(text)
        blocked = self.blocked_allergens(text)
        recent_ids = {int(item) for item in recent}
        best: dict[int, tuple[float, dict]] = {}
        for hit in self.search("recipes", vector, 1156):
            doc = self.recipes.get(hit["rcp_seq"])
            if doc is None or hit["rcp_seq"] in recent_ids:
                continue
            if blocked and blocked.intersection(doc["allergen_words"]):
                continue
            previous = best.get(hit["rcp_seq"])
            if previous is None or hit["score"] > previous[0]:
                best[hit["rcp_seq"]] = (hit["score"], doc)
        recipes = sorted(best.values(), key=lambda item: item[0], reverse=True)
        suggestions = self.search("suggestions", vector, 3)
        quotes = self.search("quotes", vector, 1)
        recipe_score = recipes[0][0] if recipes else -1.0
        second = recipes[1][0] if len(recipes) > 1 else recipe_score - 1
        margin = recipe_score - second
        suggestion_score = suggestions[0]["score"] if suggestions else -1.0
        quote_hit = quotes[0] if quotes else None
        quote_score = quote_hit["score"] if quote_hit else -1.0
        floor = float(self.thresholds["recipe_floor"])
        suggestion_floor = float(self.thresholds["suggestion_floor"])
        ask_margin = float(self.thresholds["ask_margin"])
        win = float(self.thresholds["suggestion_win"])
        quote_floor = float(self.thresholds["quote_floor"])
        base = {
            "input": text,
            "scores": {
                "recipe": round(recipe_score, 4),
                "margin": round(margin, 4),
                "suggestion": round(suggestion_score, 4),
                "quote": round(quote_score, 4),
            },
        }
        by_class: dict[str, float] = {}
        for score, doc in recipes:
            kind_name = doc.get("sensory_class") or ""
            if kind_name not in by_class or score > by_class[kind_name]:
                by_class[kind_name] = score
        by_group: dict[str, float] = {}
        for score, doc in recipes:
            group_name = doc.get("sensory_group") or "comfort"
            if group_name not in by_group or score > by_group[group_name]:
                by_group[group_name] = score
        group_scores = sorted(by_group.values(), reverse=True)
        group_gap = group_scores[0] - group_scores[1] if len(group_scores) > 1 else 1.0
        suggestion = self.suggestions[suggestions[0]["id"]] if suggestions else None
        recipe = recipes[0][1] if recipes else None
        suggestion_ok = suggestion is not None and suggestion_score >= suggestion_floor
        recipe_ok = recipe is not None and recipe_score >= floor
        if suggestion_ok and suggestion_score >= recipe_score + win:
            return {
                **base,
                "kind": "suggestion",
                "line": suggestion["title"],
                "title": suggestion["title"],
                "action": suggestion["action"],
                "receipt_line": suggestion["action"],
                "source": "식당이 적은 짧은 제안",
            }
        if not asked and recipe_ok and group_gap < ask_margin:
            return {**base, "kind": "ask", "line": self.lines["질문"]}
        if not recipe_ok:
            return {**base, "kind": "refuse", "line": self.lines["거절"], "source": ""}
        win_group = recipe["sensory_group"]
        want = preferred_class(text)
        kind = recipe["sensory_class"]
        want_score = by_class.get(want, -1)
        if want and want_score >= 0 and by_group.get(win_group, 0) - want_score <= 0.05:
            want_group = next(
                (doc.get("sensory_group") for _, doc in recipes if doc.get("sensory_class") == want),
                "",
            )
            if want_group == win_group:
                kind = want
        recipe = choose_recipe(text, self.recipes, kind, recent_ids, blocked) or recipe
        shown_quote = None
        if quote_hit and quote_score >= quote_floor:
            shown_quote = self.quotes[quote_hit["id"]]
        return {
            **base,
            "kind": "recipe",
            "line": recipe["dish_name"],
            "rcp_seq": recipe["rcp_seq"],
            "dish_name": recipe["dish_name"],
            "category": recipe["category"],
            "sensory_class": recipe.get("sensory_class") or "",
            "steps": recipe["steps"],
            "ingredients": recipe["ingredients"],
            "receipt_line": recipe["receipt_line"],
            "quote": shown_quote,
            "source": recipe["source"],
            "contrast_id": recipe["contrast_id"],
            "pixel": recipe["steps"][0]["sprite"] if recipe["steps"] else "plate",
        }
