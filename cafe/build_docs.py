"""식약처 원문에서 검색용 문장과 화면용 단계를 만든다.

벡터에 들어가는 것은 성질 문장뿐이다. 같은 성질의 레시피는 같은 문장을 쓴다.
요리 이름과 만드는 법은 벡터에 넣지 않는다. 이름 글자가 감정 단어를 잡아채기 때문이다.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "recipes_raw.json"
OUT = ROOT / "data" / "recipes.json"

SITUATIONS = {
    "국&찌개": [
        "비 오는 저녁에 밖에 나가기 싫고 따뜻한 국물이 당기면",
        "찬 바람이 들어 몸이 식고 국을 끓이고 싶으면",
        "하루가 축축하고 속이 허해서 따뜻한 국이 생각나면",
    ],
    "밥": [
        "하루가 길고 든든한 한 그릇이 필요하면",
        "집에 들어와 배를 채우고 싶으면",
        "말은 줄고 밥만 먹고 싶으면",
    ],
    "일품": [
        "이것 하나로 저녁을 끝내고 싶으면",
        "출출한데 여러 접시는 싫으면",
        "한 접시로 오늘을 닫고 싶으면",
    ],
    "후식": [
        "입이 심심하고 단것이 생각나면",
        "밥 다음이 비어 달콤한 것이 당기면",
        "지쳐서 차와 같이 두고 싶으면",
    ],
    "반찬": [
        "밥은 있는데 입이 심심하면",
        "간을 조금 보고 싶으면",
        "식탁에 하나 얹으면 될 때면",
    ],
    "기타": [
        "거창하지 않게 하나 만들고 싶으면",
        "손에 잡히는 것으로 끝내고 싶으면",
    ],
}

RECEIPT = {
    "국&찌개": "그릇은 하나면 된다.",
    "밥": "한 그릇이면 저녁이 된다.",
    "일품": "이것만 있어도 한 끼다.",
    "후식": "차와 같이 두면 된다.",
    "반찬": "밥 위에 조금 얹으면 된다.",
    "기타": "많이 만들지 않아도 된다.",
}

SPICY = ("매콤", "매운", "고추", "떡볶이", "짬뽕", "불닭")
ALLERGENS = (
    ("땅콩", "땅콩"),
    ("우유", "우유"),
    ("우유", "밀크"),
    ("밀", "밀가루"),
    ("밀", "빵"),
    ("밀", "면"),
    ("달걀", "달걀"),
    ("달걀", "계란"),
    ("새우", "새우"),
    ("게", "꽃게"),
    ("게", "게장"),
    ("게", "대게"),
)
FIRE_METHODS = {"끓이기", "볶기", "굽기", "튀기기"}


def particle(name: str) -> str:
    last = name[-1:]
    if not last or not ("가" <= last <= "힣"):
        return "을"
    return "을" if (ord(last) - ord("가")) % 28 else "를"


def clean_step(text: str) -> str:
    text = re.sub(r"^[0-9]+[\.\)\s]+", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*[A-Za-z]+\s*$", "", text).strip()
    if len(text) > 80:
        cut = text[:80].rsplit(" ", 1)[0]
        text = cut if cut else text[:80]
    return text.rstrip(".")


def subject(name: str) -> str:
    last = name[-1:]
    if not last or not ("가" <= last <= "힣"):
        return "이"
    return "가" if (ord(last) - ord("가")) % 28 == 0 else "이"


COOL = ("냉국", "냉면", "냉파", "냉스", "냉채", "샐러드", "화채", "빙수", "소르베", "오이냉")
ANCHOR_NAMES = {
    "우울": "된장국",
    "외로움": "호박죽",
    "피곤": "팥죽",
    "화": "호두떡볶이",
    "기쁨": "수박 화채",
    "심심": "잡채",
    "추위": "감자미역국",
    "더위": "된장냉국",
    "배고픔": "귀리죽",
}
# 손님이 치는 말. 메뉴 이름이 아니라 지금 감정과 상태다.
USER_SAYS = {
    "우울": [
        "우울해",
        "오늘 우울하다",
        "기분이 우울해",
        "마음이 울적해",
        "기분이 바닥이야",
        "오늘따라 울적하다",
        "아무것도 재미없고 우울해",
        "마음이 무겁다",
        "하루가 축 처진다",
        "의욕이 없어",
        "그냥 기분이 안 좋아",
        "오늘 마음 가라앉았어",
        "울적해서 밖에 나가기 싫어",
        "마음이 축축해",
    ],
    "외로움": [
        "외로워",
        "혼자라서 외로워",
        "집이 너무 조용해",
        "같이 있을 사람이 없어",
        "오늘 혼자가 쓸쓸해",
        "말 걸 사람이 없어",
        "혼자 있으니까 공허해",
        "적적하다",
    ],
    "피곤": [
        "피곤해",
        "오늘 너무 지쳤어",
        "몸이 천근만근이야",
        "에너지가 없어",
        "하루 종일 힘들었어",
        "눕고 싶다",
        "기진맥진해",
        "눈이 감겨",
        "몸이 무거워",
    ],
    "화": [
        "화가 나",
        "짜증나",
        "열받아",
        "속이 부글부글해",
        "오늘 너무 신경질 나",
        "스트레스 받아",
        "예민해",
        "기분이 날카로워",
    ],
    "기쁨": [
        "오늘 기분 좋아",
        "뭔가 좋은 일이 있었어",
        "마음이 가벼워",
        "하루가 달다",
        "신나",
        "뿌듯해",
        "오늘따라 설레",
    ],
    "심심": [
        "심심해",
        "입맛이 없어",
        "뭐 하지 모르겠어",
        "그냥 심심하다",
        "무료해",
        "입이 심심하다",
    ],
    "추위": [
        "추워",
        "몸이 얼었어",
        "손발이 시려",
        "오한이 들어",
        "몸이 덜덜 떨려",
        "한기가 들어",
    ],
    "더위": [
        "더워",
        "너무 덥고 지쳐",
        "몸이 후끈해",
        "더위에 축 처졌어",
        "땀이 나",
        "열이 올라",
    ],
    "배고픔": [
        "배고파",
        "그냥 배고파",
        "속이 비었어",
        "출출해",
        "허기져",
        "배가 출출하다",
        "아무것도 안 먹었어",
    ],
}
ANCHOR_LINE = {
    "우울": "우울하고 울적한 날에는 따뜻한 {name}{s} 당긴다.",
    "외로움": "혼자라 외로울 때는 {name} 하나만 있으면 된다.",
    "피곤": "피곤하고 지쳐서 아무것도 하기 싫을 때는 {name}{s} 낫다.",
    "화": "화가 나고 짜증이 날 때는 얼얼한 {name}{s} 당긴다.",
    "기쁨": "기분이 좋은 날에는 달콤한 {name}{ro} 하루를 닫는다.",
    "심심": "심심하고 입맛이 없을 때는 {name}{p} 조금 곁들인다.",
    "추위": "춥고 몸이 식었을 때는 뜨거운 {name}{s} 당긴다.",
    "더위": "덥고 지칠 때는 시원한 {name}{s} 당긴다.",
    "배고픔": "속이 비고 배고플 때는 {name} 한 그릇이면 된다.",
}
OTHER_LINE = {
    "우울": "마음이 가라앉고 따뜻한 온기가 필요할 때는 {name}{p} 만든다. {step}.",
    "외로움": "혼자 상을 받을 때는 접시를 많이 차리지 않고 {name}{p} 만든다. {step}.",
    "피곤": "손이 잘 안 가고 하루가 길게 느껴질 때는 {name}{p} 만든다. {step}.",
    "화": "입이 얼얼한 맛이 당기면 {name}{p} 만든다. {step}.",
    "기쁨": "하루를 달콤하게 마무리할 때는 {name}{p} 만든다. {step}.",
    "심심": "입맛이 없어 반찬 하나가 당기면 {name}{p} 조금 만든다. {step}.",
    "추위": "따뜻한 국물이 그리우면 {name}{p} 만든다. {step}.",
    "더위": "차갑게 식혀 먹고 싶을 때는 {name}{p} 만든다. {step}.",
}


def emotion_for(item: dict) -> str:
    name = item["dish_name"]
    category = item.get("category") or ""
    if any(word in name for word in COOL):
        return "더위"
    if any(word in name for word in SPICY) or "매운탕" in name:
        return "화"
    if "죽" in name:
        return "우울"
    if category == "국&찌개":
        return ("우울", "외로움", "추위")[item["rcp_seq"] % 3]
    if category == "밥":
        return ("피곤", "외로움")[item["rcp_seq"] % 2]
    if category == "일품":
        return ("피곤", "외로움", "우울")[item["rcp_seq"] % 3]
    if category == "후식":
        return "기쁨"
    if category == "반찬":
        return "심심"
    return "피곤"


COLD_WORDS = ("냉국", "냉면", "냉파", "냉스", "냉채", "샐러드", "화채", "빙수", "소르베")
SPICY_WORDS = ("매콤", "매운", "고추", "떡볶이", "짬뽕", "불닭", "매운탕", "제육", "김치찌개", "순두부찌개")
CLASS_GROUP = {
    "warm_soft": "comfort",
    "home_meal": "comfort",
    "intense": "intense",
    "light": "light",
    "side": "side",
}
CLASS_REASON = {
    "warm_soft": "기분이 낮거나 몸이 식을 때는 따뜻하고 부드러운 국물 쪽에서 골랐다. 이 요리가 기분을 고쳐 주지는 않는다.",
    "home_meal": "외로움이나 허기에는 정해진 요리가 없다. 익숙한 집밥 한 그릇 쪽에서 골랐다.",
    "intense": "화가 나거나 긴장될 때는 진하고 씹히거나 매콤한 쪽에서 골랐다. 이 요리가 화를 풀어 주지는 않는다.",
    "light": "기분이 가볍거나 더울 때는 무겁지 않은 쪽에서 골랐다.",
    "side": "입맛이 없을 때는 밥에 얹는 반찬 쪽에서 골랐다. 심심함과 반찬을 묶은 실험은 약하다.",
}
CLASS_TEXT = {
    "warm_soft": "우울해. 울적해. 슬퍼. 추워. 피곤해. 지쳤어. 기분이 낮고 가라앉거나 슬프거나, 몸이 춥거나 피곤할 때는 따뜻하고 부드럽고 국물이 있는 음식이 당긴다.",
    "home_meal": "외로워. 혼자야. 쓸쓸해. 배고파. 출출해. 혼자여서 외롭거나 쓸쓸할 때, 배가 고프거나 출출할 때는 익숙한 집밥 한 그릇이 당긴다.",
    "intense": "화가 나. 짜증나. 열받아. 스트레스 받아. 화가 나거나 짜증이 나거나 스트레스로 긴장될 때는 맛이 진하고 매콤하거나 씹히고 바삭한 음식이 당긴다.",
    "light": "더워. 기분 좋아. 설레. 신나. 몸이 더워 시원한 것이 당기거나, 기분이 좋고 가벼울 때는 무겁지 않고 차갑거나 산뜻한 음식이 당긴다.",
    "side": "심심해. 입맛이 없어. 입맛이 없거나 심심할 때는 밥에 얹는 익숙한 반찬이 당긴다.",
}


def sensory_class(item: dict) -> str:
    name = item.get("dish_name") or ""
    category = item.get("category") or ""
    method = item.get("method") or ""
    if category == "후식" and not any(word in name for word in SPICY_WORDS):
        return "light"
    if any(word in name for word in COLD_WORDS):
        return "light"
    if any(word in name for word in SPICY_WORDS):
        return "intense"
    if method == "튀기기" and category != "후식":
        return "intense"
    if category == "국&찌개" or "죽" in name or "찜" in name:
        return "warm_soft"
    if category in ("밥", "일품"):
        return "home_meal"
    if category == "반찬":
        return "side"
    return "home_meal"


def extra_moods(item: dict, step: str) -> list[str]:
    return []


def sprite_for(text: str) -> str:
    if "끓" in text:
        return "boil"
    if "붓" in text or "따르" in text:
        return "pour"
    if "볶" in text or "젓" in text:
        return "stir"
    if "담" in text or "올리" in text:
        return "plate"
    return "add"


def allergens(ingredients: str) -> list[str]:
    found = []
    for label, word in ALLERGENS:
        if word in ingredients and label not in found:
            found.append(label)
    return found


def mood_text(item: dict, step: str) -> tuple[str, str, str]:
    kind = sensory_class(item)
    return CLASS_TEXT[kind], CLASS_REASON[kind], kind


def to_doc(item: dict) -> dict:
    raw_steps = [clean_step(step) for step in item.get("steps") or [] if clean_step(step)]
    if not raw_steps:
        raw_steps = ["재료를 준비해 담는다"]
    frames = [{"sprite": sprite_for(step), "text": step} for step in raw_steps[:6]]
    if item.get("method") in FIRE_METHODS and frames[0]["sprite"] != "fire":
        frames.insert(0, {"sprite": "fire", "text": "불을 켠다"})
        frames = frames[:6]
    step = frames[0]["text"] if frames[0]["sprite"] != "fire" else frames[min(1, len(frames) - 1)]["text"]
    mood, receipt, kind = mood_text(item, step)
    ingredients = re.sub(r"\s+", " ", item.get("ingredients") or "").strip()
    if ingredients.startswith(item["dish_name"]):
        ingredients = ingredients[len(item["dish_name"]) :].strip()
    if ingredients.startswith("재료"):
        ingredients = ingredients[2:].strip(" .")
    return {
        "rcp_seq": item["rcp_seq"],
        "dish_name": item["dish_name"],
        "category": item.get("category") or "",
        "method": item.get("method") or "",
        "mood_text": mood,
        "mood_lines": extra_moods(item, step),
        "sensory_class": kind,
        "sensory_group": CLASS_GROUP[kind],
        "step_count": len(frames),
        "steps": frames,
        "ingredients": ingredients,
        "allergen_words": allergens(item.get("ingredients") or ""),
        "receipt_line": receipt,
        "source": item.get("source") or "식품의약품안전처 조리식품의 레시피 DB (COOKRCP01)",
        "contrast_id": None,
    }


def main() -> list[dict]:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    docs = [to_doc(item) for item in raw]
    OUT.write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    print(f"문서 {len(docs)}", flush=True)
    return docs


if __name__ == "__main__":
    main()
