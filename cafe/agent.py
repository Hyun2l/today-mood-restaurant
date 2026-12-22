"""같은 임베딩 모델로 가까운 문장과 날의 종류를 읽는다. 질의 경로에서 생성 모델은 부르지 않는다."""

from __future__ import annotations

import json
import re
from pathlib import Path

from keeper import KeeperError, ask_model, clean_event, clean_line, clean_question, model_name
from menu_lines import CARDS, TITLE, WHY, by_rcp, rows, spoken
from safety import care, is_crisis

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = DATA / "cafe.db"
MODEL_NAME = "dragonkue/BGE-m3-ko"
# 이름, 설명, 쪽, 기본 그릇, 손님에게 보이는 이유. 이유가 비면 그릇의 문장을 쓴다.
DAY_READS = (
    ("복잡", "기분이 복잡하다. 복잡한 기분이다. 뭐가 뭔지 모르겠다. 기분이 이상하고 감정이 섞여 정리되지 않는 날이다.", "잃은 일", 329, ""),
    ("잃은", "그냥 힘들다. 오늘 힘들고 지쳤다. 우울하고 슬프다. 시험이나 면접에 떨어졌다. 마음이 가라앉은 날이다.", "잃은 일", 673, ""),
    ("막힌", "화가 난다. 짜증이 나고 속상해서 화도 난다. 열받고 억울하고 일이 꼬인 날이다.", "막힌 일", 250, ""),
    ("집", "외롭다. 집이 그립다. 사람이 서운하고 혼자라서 쓸쓸한 날이다.", "사람과 집", 137, ""),
    ("속", "속이 안 좋다. 체하고 소화가 안 되고 속이 메슥거리는 날이다.", "사람과 집", 281, ""),
    ("해낸", "기분이 좋다. 합격하고 해내서 기쁘고 뿌듯한 날이다.", "해낸 일", 340, ""),
    ("끼니", "배가 고프다. 끼니를 걸렀다. 돈이 없어 한 그릇이 필요한 날이다.", "끼니와 돈", 220, ""),
    ("더위", "덥다. 땀이 나고 후덥지근한 날이다.", "더위", 510, ""),
    ("거절", "계산하거나 설명해 달라는 문제다. 오늘 기분과 상관이 없다.", "", 0, ""),
)

# 손님이 말하는 이름과 재료 글자. 원본의 allergen_words는 버터, 치즈, 파스타 면을 놓쳐서 재료에서 다시 읽는다.
ALLERGENS = {
    "우유": (r"우유|유제품|유당|치즈|버터", r"우유|버터|치즈|크림|요거트|요구르트"),
    "밀": (r"밀가루|글루텐|밀(?=\s|을|은|이|도|만|알|못|$)", r"밀가루|파스타|스파게티|펜네|푸실리|국수|빵|바게트|어묵|고추장|간장"),
    "달걀": (r"달걀|계란", r"달걀|계란|마요네즈"),
    "땅콩": (r"땅콩", r"땅콩"),
    "새우": (r"새우|갑각류", r"새우"),
    "게": (r"꽃게|갑각류|(?<![가-힣])게(?=\s|를|는|도|만|알|못|$)", r"꽃게|게살|대게"),
    "대두": (r"대두|콩", r"두부|된장|간장|고추장|(?<!땅)콩|두유"),
    "견과": (r"견과|호두|아몬드|(?<![가-힣])잣", r"호두|잣|아몬드"),
    "조개": (r"조개|바지락|(?<![가-힣])굴|홍합|전복", r"조개|바지락|굴|홍합|전복"),
    "토마토": (r"토마토", r"토마토|케첩"),
    "복숭아": (r"복숭아", r"복숭아"),
    "돼지고기": (r"돼지", r"돼지|베이컨|햄|삼겹"),
    "쇠고기": (r"소고기|쇠고기", r"소고기|쇠고기|소불고기|안심|등심"),
    "닭고기": (r"닭고기", r"닭"),
}


def allergens_of(doc: dict) -> set[str]:
    """재료 글자에서 읽은 것, 원본에 적힌 것, 카드에 사람이 적은 것을 모두 합친다."""
    found = {name for name, (_ask, inside) in ALLERGENS.items() if re.search(inside, doc["ingredients"])}
    return found | set(doc["allergen_words"]) | set(CARDS.get(doc["rcp_seq"], {}).get("allergens", []))


AVOID_CUES = ("알레르기", "못 먹", "못먹", "빼 줘", "빼줘", "없이")
STATE_CUES = (
    (("우울", "울적", "슬프", "가라앉", "추워", "춥", "피곤", "지쳤", "힘들"), "warm_soft"),
    (("외로", "혼자", "쓸쓸"), "home_meal"),
    (("배고", "출출", "허기", "속이 비"), "home_meal"),
    (("화", "짜증", "열받", "스트레스", "신경질"), "intense"),
    (("더워", "덥", "기분 좋", "설레", "신나", "뿌듯"), "light"),
    (("심심", "입맛"), "side"),
)


ASK_WORDS = ("미안", "창피", "부끄", "죄책", "불안", "걱정", "심심", "무료", "재미없", "답답", "아쉽")
DAY_WORDS = (
    "우울", "울적", "슬프", "허무", "침울", "화", "짜증", "열받", "억울", "분하", "외롭", "쓸쓸",
    "집", "시험", "점수", "발표", "과제", "배고", "출출", "덥", "춥", "땀", "합격", "팀플", "조원",
    "스트레스", "뿌듯", "신나", "기쁘", "설레", "돈", "알바", "몸살", "감기", "이별", "헤어", "서운",
    "무시", "취업", "면접", "후련", "피곤", "지쳤", "혼자", "부모", "가족",
)


ASK_EXACT = {
    "미안해", "미안하다", "창피해", "창피하다", "부끄럽다", "부끄러워", "죄책감", "죄책감이든다",
    "불안해", "불안하다", "걱정된다", "걱정이야", "심심해", "심심하다", "무료하다", "재미없다",
    "답답해", "답답하다", "아쉬워", "아쉽다", "그냥그렇다", "그냥그래",
}
ASK_PREFIX = ("오늘", "너무", "진짜", "그냥", "좀", "많이")
# 날의 종류마다 하나씩. 벡터 후보가 엉뚱해도 주인장이 고를 수 있게 늘 같이 보여 준다.
BASIC_DISHES = (673, 329, 250, 137, 281, 340, 220, 510, 935)
OPPOSE = (
    frozenset({"잃은 일", "막힌 일"}),
    frozenset({"해낸 일", "막힌 일"}),
    frozenset({"사람과 집", "막힌 일"}),
)


def ask_only(text: str) -> bool:
    if any(word in text for word in DAY_WORDS):
        return False
    core = text.replace(" ", "")
    if core in ASK_EXACT:
        return True
    changed = True
    while changed:
        changed = False
        for prefix in ASK_PREFIX:
            if core.startswith(prefix) and len(core) > len(prefix):
                core = core[len(prefix):]
                changed = True
                if core in ASK_EXACT:
                    return True
    return core in ASK_EXACT


# visit()은 이 함수와 choose_recipe()를 부르지 않는다. 그릇은 문장 검색과 날의 종류로 고른다.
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
        self.menu = by_rcp()
        for seq in self.menu:
            self.recipes[seq]["allergen_words"] = sorted(allergens_of(self.recipes[seq]))
        self.rows = rows()
        self.quotes = json.loads((ROOT / "quotes.json").read_text(encoding="utf-8"))
        self.suggestions = json.loads((ROOT / "suggestions.json").read_text(encoding="utf-8"))
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.model = SentenceTransformer(MODEL_NAME, device=device, model_kwargs={"torch_dtype": torch.float16})
        self.model.max_seq_length = 256
        self.day_vectors = np.stack([self.embed(item[1]) for item in DAY_READS])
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
        found.sort(key=lambda item: item["score"], reverse=True)
        return found

    def blocked_allergens(self, text: str) -> set[str]:
        if not any(cue in text for cue in AVOID_CUES):
            return set()
        return {name for name, (ask, _inside) in ALLERGENS.items() if re.search(ask, text)}

    def captions(self, doc: dict) -> list[str]:
        card = CARDS.get(doc["rcp_seq"])
        if card:
            return list(card["scenes"])
        steps = [step.get("text") or "" for step in doc.get("steps") or []]
        steps = [step for step in steps if step and not step.startswith("재료를 준비")]
        if not steps:
            steps = ["재료를 다듬는다", "불을 쓴다", "그릇에 담는다"]
        while len(steps) < 3:
            steps.append(steps[-1])
        return steps[:3]

    def read_day(self, vector: np.ndarray) -> tuple | None:
        scores = self.day_vectors @ vector
        order = np.argsort(scores)
        best, second = int(order[-1]), int(order[-2])
        top, gap = float(scores[best]), float(scores[best] - scores[second])
        side = DAY_READS[best]
        if side[0] == "거절":
            return None
        if top >= 0.60 or (top >= 0.50 and gap >= 0.04):
            return side
        return None

    def pick_in_side(self, side: tuple, grouped: list[tuple[float, dict, str]], recent: set[int]) -> int:
        _name, _text, group, default, _reason = side
        if _name not in ("복잡", "속", "집"):
            for score, doc, found in grouped:
                if found == group and score >= 0.72 and doc["rcp_seq"] not in recent:
                    return doc["rcp_seq"]
        if default not in recent:
            return default
        for dish in self.menu.values():
            if dish["group"] == group and dish["rcp"] not in recent:
                return dish["rcp"]
        return default

    def serve(self, recipe: dict, group: str, base: dict, quote_hit: dict | None, quote_score: float, quote_floor: float, tangled: bool = False, event: str = "", line: str = "") -> dict:
        face = self.menu[recipe["rcp_seq"]]
        shown = None
        if quote_hit and quote_score >= quote_floor:
            shown = self.quotes[quote_hit["id"]]
        title = f"{event}의 {face['name']}" if event else TITLE[face["name"]]
        return {
            **base,
            "kind": "recipe",
            "line": title,
            "rcp_seq": recipe["rcp_seq"],
            "dish_name": face["name"],
            "title": title,
            "mfds_name": recipe["dish_name"],
            "group": group,
            "category": recipe["category"],
            "steps": [{"text": step} for step in self.captions(recipe)],
            "look": CARDS.get(recipe["rcp_seq"], {}).get("look"),
            "ingredients": recipe["ingredients"],
            "receipt_line": line or spoken(face["name"], base.get("input") or "", tangled),
            "quote": shown,
            "source": recipe["source"],
            "contrast_id": recipe["contrast_id"],
        }

    def visit(self, text: str, recent: list[int], asked: bool) -> dict:
        """안전 검사는 코드가 먼저 한다. 그다음 주인장 AI가 고르고, AI가 실패하면 점수 규칙으로 돌아간다."""
        text = " ".join(text.split())
        if not text:
            return {"kind": "ask", "line": self.lines["인사"]}
        if is_crisis(text):
            return care(text, "code")
        try:
            return self.visit_agent(text, recent, asked)
        except KeeperError as error:
            result = self.visit_rule(text, recent, asked)
            result["agent"] = {"path": "rule", "why": str(error)}
            return result

    def candidates(self, vector: np.ndarray, recent_ids: set[int], blocked: set[str]) -> dict[int, dict]:
        """요리마다 가장 가까운 '어울리는 날' 문장 하나를 남기고, 위 여덟 그릇에 기본 그릇을 더한다."""
        best: dict[int, dict] = {}
        for hit in self.search("recipes", vector, 400):
            seq = hit["rcp_seq"]
            doc = self.recipes.get(seq)
            if seq not in self.menu or doc is None or seq in recent_ids:
                continue
            if blocked and blocked.intersection(doc["allergen_words"]):
                continue
            if seq not in best:
                best[seq] = {"score": hit["score"], "nearest": self.rows[hit["id"] - 1]["text"]}
            if len(best) >= 8:
                break
        for seq in BASIC_DISHES:
            doc = self.recipes.get(seq)
            if seq in best or seq in recent_ids or doc is None:
                continue
            if blocked and blocked.intersection(doc["allergen_words"]):
                continue
            best[seq] = {"score": None, "nearest": ""}
        return best

    def payload(self, text: str, asked: bool, found: dict[int, dict], suggestion: dict | None, recent_ids: set[int], can_search: bool) -> dict:
        listed = []
        for seq, info in found.items():
            name = self.menu[seq]["name"]
            listed.append({
                "dish_id": seq,
                "name": name,
                "suits": WHY[name].split(".")[0],
                "nearest_sentence": info["nearest"],
                "vector_score": None if info["score"] is None else round(info["score"], 3),
            })
        return {
            "guest": text,
            "asked": asked,
            "can_search": can_search,
            "recent": [self.menu[seq]["name"] for seq in recent_ids if seq in self.menu],
            "candidates": listed,
            "suggestion": suggestion,
        }

    def visit_agent(self, text: str, recent: list[int], asked: bool) -> dict:
        recent_ids = {int(item) for item in recent}
        blocked = self.blocked_allergens(text)
        vector = self.embed(text)
        found = self.candidates(vector, recent_ids, blocked)
        hits = self.search("suggestions", vector, 1)
        suggestion = None
        if hits and hits[0]["score"] >= float(self.thresholds["suggestion_floor"]):
            item = self.suggestions[hits[0]["id"]]
            suggestion = {"title": item["title"], "action": item["action"], "vector_score": round(hits[0]["score"], 3)}
        quotes = self.search("quotes", vector, 1)
        quote_hit = quotes[0] if quotes else None
        quote_score = quote_hit["score"] if quote_hit else -1.0
        quote_floor = float(self.thresholds["quote_floor"])
        top = max((info["score"] for info in found.values() if info["score"] is not None), default=-1.0)
        base = {"input": text, "scores": {"recipe": round(top, 4), "quote": round(quote_score, 4)}}
        answer = ask_model(self.payload(text, asked, found, suggestion, recent_ids, True))
        trail = [answer.get("action")]
        if answer.get("action") == "search" and (answer.get("query") or "").strip():
            query = answer["query"].strip()[:60]
            again = self.candidates(self.embed(query), recent_ids, blocked)
            for seq, info in again.items():
                if seq not in found or (info["score"] or -1) > (found[seq]["score"] or -1):
                    found[seq] = info
            answer = ask_model(self.payload(text, asked, found, suggestion, recent_ids, False))
            trail.append(f"search:{query}")
            trail.append(answer.get("action"))
        action = answer.get("action")
        agent = {"path": "ai", "model": model_name(), "trail": trail}
        if action == "care":
            result = care(text, "ai")
            result["agent"] = agent
            return result
        if action == "decline":
            shown = self.quotes[quote_hit["id"]] if quote_hit and quote_score >= quote_floor else None
            return {**base, "kind": "refuse", "line": self.lines["거절"], "source": "", "quote": shown, "agent": agent}
        if action == "ask":
            if asked:
                raise KeeperError("asked twice")
            return {**base, "kind": "ask", "line": clean_question(answer.get("question")) or self.lines["질문"], "agent": agent}
        if action == "suggest":
            if suggestion is None:
                raise KeeperError("no suggestion")
            return {
                **base,
                "kind": "suggestion",
                "line": suggestion["title"],
                "title": suggestion["title"],
                "action": suggestion["action"],
                "receipt_line": suggestion["action"],
                "source": "식당이 적은 짧은 제안",
                "agent": agent,
            }
        if action != "serve":
            raise KeeperError(f"unknown action {action}")
        seq = answer.get("dish_id")
        if seq not in found:
            raise KeeperError("dish not in candidates")
        recipe = self.recipes[seq]
        event = clean_event(answer.get("event"))
        line = clean_line(answer.get("line"))
        agent["event"] = event
        result = self.serve(recipe, self.menu[seq]["group"], base, quote_hit, quote_score, quote_floor, event=event, line=line)
        result["agent"] = agent
        return result

    def visit_rule(self, text: str, recent: list[int], asked: bool) -> dict:
        """주인장 AI를 못 부를 때의 점수 규칙. 2026-12-17에 잰 그대로다."""
        if not asked and ask_only(text):
            return {"kind": "ask", "line": self.lines["질문"], "input": text}
        vector = self.embed(text)
        blocked = self.blocked_allergens(text)
        recent_ids = {int(item) for item in recent}
        best: dict[int, tuple[float, dict]] = {}
        for hit in self.search("recipes", vector, 800):
            seq = hit["rcp_seq"]
            if seq not in self.menu:
                continue
            doc = self.recipes.get(seq)
            if doc is None or seq in recent_ids:
                continue
            if blocked and blocked.intersection(doc["allergen_words"]):
                continue
            previous = best.get(seq)
            if previous is None or hit["score"] > previous[0]:
                best[seq] = (hit["score"], doc)
        if not best:
            for hit in self.search("recipes", vector, 800):
                seq = hit["rcp_seq"]
                doc = self.recipes.get(seq)
                if doc is None or seq not in self.menu:
                    continue
                if blocked and blocked.intersection(doc["allergen_words"]):
                    continue
                best[seq] = (hit["score"], doc)
                break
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
        grouped: list[tuple[float, dict, str]] = []
        for score, doc in recipes:
            face = self.menu.get(doc["rcp_seq"])
            if face is None:
                continue
            grouped.append((score, doc, face["group"]))
        suggestion = self.suggestions[suggestions[0]["id"]] if suggestions else None
        recipe = grouped[0][1] if grouped else None
        recipe_group = grouped[0][2] if grouped else ""
        second_group = grouped[1][2] if len(grouped) > 1 else ""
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
        if recipe_score < 0.86:
            side = self.read_day(vector)
            if side is not None:
                avoid = {seq for seq in self.menu if blocked.intersection(self.recipes[seq]["allergen_words"])}
                rcp = self.pick_in_side(side, grouped, recent_ids | avoid)
                chosen = self.recipes.get(rcp)
                if chosen is not None and rcp not in avoid:
                    return self.serve(chosen, side[2], base, quote_hit, quote_score, quote_floor, side[0] == "복잡")
        oppose = frozenset({recipe_group, second_group}) in OPPOSE
        has_day = any(word in text for word in DAY_WORDS)
        if not asked and recipe_ok and oppose and margin < ask_margin and not has_day:
            return {**base, "kind": "ask", "line": self.lines["질문"]}
        if not recipe_ok:
            shown = None
            if quote_hit and quote_score >= quote_floor:
                shown = self.quotes[quote_hit["id"]]
            return {**base, "kind": "refuse", "line": self.lines["거절"], "source": "", "quote": shown}
        pool = [
            (score, doc, group)
            for score, doc, group in grouped
            if group == recipe_group and recipe_score - score <= 0.05 and doc["rcp_seq"] not in recent_ids
        ]
        if pool:
            recipe = pool[0][1]
            recipe_group = pool[0][2]
        return self.serve(recipe, recipe_group, base, quote_hit, quote_score, quote_floor)

    def menu_public(self) -> list[dict]:
        public = []
        for dish in self.menu.values():
            doc = self.recipes.get(dish["rcp"])
            steps = self.captions(doc) if doc else ["재료를 다듬는다", "불을 쓴다", "그릇에 담는다"]
            public.append({
                "rcp": dish["rcp"],
                "name": TITLE[dish["name"]],
                "group": dish["group"],
                "reason": WHY[dish["name"]],
                "steps": steps,
                "look": CARDS.get(dish["rcp"], {}).get("look"),
            })
        order = ["잃은 일", "막힌 일", "사람과 집", "해낸 일", "끼니와 돈", "더위"]
        public.sort(key=lambda item: (order.index(item["group"]) if item["group"] in order else 9, item["rcp"]))
        return public
