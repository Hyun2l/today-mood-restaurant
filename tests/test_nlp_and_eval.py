"""손님 말·주인장 말 정확도 보강 및 에이전트 vs 단발 AI 비교 벤치마크 검사."""

from __future__ import annotations

import json
import time
from datetime import datetime

import pytest

import config
import demo
import dishes
import evaluate
from check import heard_problem, kin_roles, kinship_swapped, problem
from dishes import allergens_noted, cannot_eat, ingredients_refused, never_eats
from fakes import FakeEmbedder, FakeLLM
from keeper import Keeper, Visit
from kitchen import Kitchen
from memory import Memory
from store import Store

NOW = datetime(2026, 12, 22, 19, 30)


def thought(**change):
    base = {
        "said": "비를 맞았다",
        "guess": "춥고 지쳤을 것이다",
        "need": "몸을 덥히기",
        "memory_query": "우산을 잃어버리고 비를 맞은 날",
        "when_query": "비를 맞거나 젖어서 추운 날",
        "day_query": "몸이 젖어 추운 날",
        "taste_query": "아주 뜨겁고 맑은 국물",
        "event": "또 비 맞은 날",
        "feeling": "지침",
        "kind": "day",
        "plan_what": "",
        "plan_date": "",
        "taste_note": "",
    }
    return {**base, **change}


@pytest.fixture
def make_keeper(tmp_path):
    stores = []

    def build(**answers):
        store = Store(tmp_path / f"store{len(stores)}")
        stores.append(store)
        embedder = FakeEmbedder()
        menu = dishes.load_menu()
        kitchen = Kitchen(store, embedder, menu)
        memory = Memory(store, embedder)
        llm = FakeLLM(**answers) if answers else None
        return Keeper(llm, kitchen, memory), kitchen, memory, menu

    yield build
    for store in stores:
        store.close()


# ---------- 1. dishes.py: 돌려 말한 그날 거부 ----------
@pytest.mark.parametrize("text, expected_today", [
    ("소고기는 쳐다보기도 싫네요", {"쇠고기"}),
    ("소고기 쳐다보기도 싫네요", {"쇠고기"}),
    ("토마토는 이틀 동안 금지래요", {"토마토"}),
    ("당분간 밀가루 금지예요", {"밀"}),
    ("밀가루는 당분간 금지예요", {"밀"}),
    ("토마토는 3일간 금지예요", {"토마토"}),
    ("우유는 금요일까지 금지래요", {"우유"}),
    ("돼지고기는 일주일 동안 자제해야 해요", {"돼지고기"}),
    ("고기는 며칠 삼가래요", {"돼지고기", "쇠고기", "닭고기"}),
    ("치킨은 이제 꼴도 보기 싫어요", {"닭고기"}),
    ("우유는 생각만 해도 싫네요", {"우유"}),
    ("소고기는 좀 질렸어요", {"쇠고기"}),
    ("당분간 빵 금지예요", {"밀"}),
    ("라면은 쳐다보기도 싫어요", {"밀"}),
    ("의사가 토마토는 이틀 동안 금지래요", {"토마토"}),
])
def test_roundabout_refusal_is_today_only(text, expected_today):
    """돌려 말한 거부·임시 금지는 그날만 빼고 영구 알레르기로 과잉 저장하지 않는다."""
    today, always, _passed = cannot_eat(text)
    assert today == expected_today
    assert always == set()


def test_roundabout_refusal_is_not_over_saved_by_ai_note():
    """AI 입맛 요약이 단순화해 적어도 임시 금지 문장은 영구 알레르기로 굳히지 않는다."""
    today, always = allergens_noted("토마토를 못 먹는다", "토마토는 이틀 동안 금지래요")
    assert today == {"토마토"} and always == set()
    today2, always2 = allergens_noted("소고기 거부", "소고기는 쳐다보기도 싫네요")
    assert today2 == {"쇠고기"} and always2 == set()


@pytest.mark.parametrize("text", [
    "밀가루 금지 풀렸어요",
    "토마토는 금지 해제됐어요",
    "우유 금지였는데 이제 마셔도 돼요",
    "우유 쏟아서 싫은 날이에요",
    "어제 치킨을 못 먹어서 오늘 치킨 먹고 싶어요",
    "한강에서 치킨 먹었는데 모기 물려서 가려워요",
    "빵 말고 면 먹고 싶어요",
])
def test_roundabout_has_no_false_positives(text):
    """금지 해제, 먹고 싶은 말, 모기·감기·우연한 '싫은 날'에는 오탐이 없어야 한다."""
    assert cannot_eat(text)[:2] == (set(), set())


# ---------- 2. dishes.py: 사람 이름 3인칭 남의 이야기 ----------
@pytest.mark.parametrize("text", [
    "민수가 새우 알레르기가 있어서",
    "지연이가 우유를 못 마셔서",
    "민수는 새우를 못 먹어요",
    "지연이는 우유 알레르기 있어요",
    "김민수가 땅콩 알레르기가 있어요",
    "박지연은 생선을 못 먹어요",
    "수진이가 복숭아 알레르기가 심해서 못 먹어요",
    "철수가 계란 먹고 두드러기 났어요",
    "민수가 어제 새우 먹고 두드러기가 났어요",
    "지연이가 우유를 못 마셔서 라떼를 못 샀어요",
    "민수가 새우 먹고 입원했어요",
    "민수가 토마토는 이틀 동안 금지래요",
    "민수랑 지연이가 우유를 못 마셔서",
])
def test_third_person_korean_names_are_not_saved_as_guest_allergy(text):
    """한글 이름(2~3음절) + 조사(가/이/는/은)의 3인칭 알레르기·거부는 손님 본인으로 저장하지 않는다."""
    assert cannot_eat(text)[:2] == (set(), set())


def test_third_person_name_ask_does_not_save_permanently():
    """동행 이름의 빼 달라는 요청은 그날만 빼고 손님 영구 알레르기로 저장하지 않는다."""
    today, always, _ = cannot_eat("민수가 새우 빼 달래요. 알레르기 있어요")
    assert today == {"새우"} and always == set()


@pytest.mark.parametrize("text, expected", [
    ("민수가 새우 알레르기가 있어서 저는 땅콩을 못 먹어요", ({"땅콩"}, {"땅콩"})),
    ("민수가 새우 알레르기가 있어요. 저는 우유를 못 마셔요", ({"우유"}, {"우유"})),
    ("민수가 준 새우 먹고 두드러기 났어요", ({"새우"}, {"새우"})),
    ("엄마가 준 새우인데 저 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("엄마가 보고 싶어요 새우는 못 먹어요", ({"새우"}, {"새우"})),
    ("사장님 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("의사가 새우 먹지 말래요", ({"새우"}, {"새우"})),
    ("울다가 새우 먹고 입술이 부었어요", ({"새우"}, {"새우"})),
    ("감기라 우유 못 마셔요. 먹으면 두드러기 나요", ({"우유"}, {"우유"})),
    # 1인칭 부사·보조사·일반 명사·관형어(-는)가 3인칭 인명으로 오인되지 않아야 한다
    ("참고로는 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("실제로는 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("정확히는 새우 알레르기예요", ({"새우"}, {"새우"})),
    ("일단은 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("우선은 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("결국은 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("기본은 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("원인은 새우 알레르기예요", ({"새우"}, {"새우"})),
    ("저만은 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("임산부는 생선 못 먹어요", ({"생선"}, {"생선"})),
    ("디저트는 우유 못 먹어요", ({"우유"}, {"우유"})),
    ("안주는 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("꺼리는 새우 못 먹어요", ({"새우"}, {"새우"})),
    ("말하는 새우 알레르기 있어요", ({"새우"}, {"새우"})),
])
def test_existing_normal_and_guest_cases_preserved(text, expected):
    """'엄마가 준 새우', '사장님 새우 알레르기 있어요', 1인칭 부사·일반명사·본인 이야기는 100% 유지한다."""
    assert cannot_eat(text)[:2] == expected


# ---------- 3. dishes.py: 회식 + 주인장 호칭 문장 경계 ----------
@pytest.mark.parametrize("text, expected", [
    ("회식 다녀왔어요. 사장님 새우 알레르기 있어요", ({"새우"}, {"새우"})),
    ("회식 다녀왔어요! 사장님 우유 못 마셔요", ({"우유"}, {"우유"})),
    ("회식 끝났어요? 사장님 땅콩 알레르기 있어요", ({"땅콩"}, {"땅콩"})),
    ("오늘 회식하고 왔어요. 사장님 새우 못 먹어요", ({"새우"}, {"새우"})),
    # 같은 문장 내 회식 또는 회식 장소·메뉴 고민은 직장 사장님 이야기 유지
    ("회식 자리에서 사장님 새우 알레르기 있어서 고깃집 갔어요", (set(), set())),
    ("회식 자리에서 사장님 새우 알레르기 있어요", (set(), set())),
    ("회식 장소 고르기 힘들어요. 사장님 새우 알레르기 있어요", (set(), set())),
    ("회식 메뉴 정하기 힘들어요. 사장님 새우 알레르기 있어요", (set(), set())),
    # 새 문장이어도 직장 사장님 높임말은 남의 이야기 유지
    ("회식 다녀왔어요. 사장님 새우 알레르기 있으시대요", (set(), set())),
])
def test_hoesik_sentence_boundary_for_sajangnim(text, expected):
    """앞 문장에만 지나간 회식이 있고 새 문장에서 '사장님 ...'으로 말하면 주인장 호칭으로 듣는다."""
    assert ingredients_refused(text)[:2] == expected


# ---------- 4. 신규 정규식 ReDoS 방어 실측 (200~400자 반복 적대적 입력 < 10ms) ----------
@pytest.mark.parametrize("text", [
    "민수가 새우 " * 55,
    "지연이가 우유 " * 50,
    "민수가 새우 알레르기 " * 30,
    "소고기는 오늘 당분간 이틀 동안 " * 20 + "안",
    "토마토는 3일 동안 " * 30 + "아니에요",
    "이틀 동안 " * 60 + "금지",
    "쳐다보기도 " * 60 + "싫",
    "토마토는 " + " " * 300 + "금지래요",
    "소고기는 " + "~" * 300 + "쳐다보기도 싫네요",
    "회식 다녀왔어요. " * 25 + "사장님 새우 알레르기 있어요",
    "민수가 " * 80 + "새우 " * 20,
    "아버지 어머님 할아버지 할머니 " * 25,
])
def test_new_regexes_are_fast_under_adversarial_input(text):
    """모든 신규 정규식은 200~450자 반복 적대적 입력에서 10ms 이하로 동작한다."""
    assert len(text) >= 200
    for fn in (
        lambda t: dishes.ROUNDABOUT.search(t),
        lambda t: dishes._strip_named_others(t),
        lambda t: dishes._ends_with_named_other(t),
        lambda t: dishes._strip_calling(t, dishes.CALL),
        lambda t: kinship_swapped(t, {"ago": "지난주", "event": "아버지가 수술받은 날"}, t[:80]),
    ):
        start = time.perf_counter()
        fn(text)
        elapsed_ms = (time.perf_counter() - start) * 1000
        assert elapsed_ms < 10.0, f"slow regex: {elapsed_ms:.2f}ms on len={len(text)}"


# ---------- 5. check.py: 가족·사람 호칭 뒤바뀜 차단 ----------
@pytest.mark.parametrize("line, memory, said", [
    # 과거 기억 호칭 뒤바뀜
    ("…2주 전에 어머님이 수술받으셨지요.", {"ago": "2주 전", "event": "아버지가 수술받은 날", "said": "아버지가 수술받았다"}, ""),
    ("…2주 전에 엄마가 수술받으셨지요.", {"ago": "2주 전", "event": "아빠가 수술받은 날"}, "오늘 좀 피곤하다"),
    ("…2주 전에 아버님이 수술받으셨지요.", {"ago": "2주 전", "event": "어머니가 수술받은 날"}, ""),
    ("…지난주에 할머님이 입원하셨지요.", {"ago": "지난주", "event": "할아버지가 입원하신 날"}, ""),
    ("…지난주에 할아버님이 입원하셨지요.", {"ago": "지난주", "event": "할머니가 입원하신 날"}, ""),
    ("…지난주에 누나와 다투셨지요.", {"ago": "지난주", "event": "형과 다툰 날"}, ""),
    ("…지난주에 언니와 다투셨지요.", {"ago": "지난주", "event": "오빠와 다툰 날"}, ""),
    ("…지난주에 형님과 다투셨지요.", {"ago": "지난주", "event": "누나와 다툰 날"}, ""),
    ("…지난주에 오빠와 다투셨지요.", {"ago": "지난주", "event": "언니와 다툰 날"}, ""),
    ("…지난주에 아내분이 챙겨 주셨지요.", {"ago": "지난주", "event": "남편이 챙겨 준 날"}, ""),
    ("…지난주에 남편분이 챙겨 주셨지요.", {"ago": "지난주", "event": "아내가 챙겨 준 날"}, ""),
    # 오늘 말 호칭 뒤바뀜
    ("…어머님이 수술받으셨군요.", None, "아버지가 수술받았다"),
    ("…아버님이 편찮으시군요.", None, "엄마가 편찮으시다"),
    ("…할머님이 입원하셨군요.", None, "할아버지가 입원하셨다"),
    ("…누나와 싸우셨군요.", None, "형이랑 싸웠다"),
    ("…언니와 다투셨군요.", None, "오빠랑 다퉜다"),
    ("…아내분이 챙겨 주셨군요.", None, "남편이 챙겨 줬다"),
    ("…남편분이 챙겨 주셨군요.", None, "와이프가 챙겨 줬다"),
    ("…따님이 졸업했군요.", None, "아들이 졸업했다"),
    ("…아드님이 졸업했군요.", None, "딸이 졸업했다"),
    ("…여자친구와 다투셨군요.", None, "남친이랑 다퉜다"),
    # 기억은 아버지, 오늘 말에 어머니가 나와도 과거 절에 어머니를 섞으면 차단
    ("…2주 전에 어머님이 수술받으셨지요.", {"ago": "2주 전", "event": "아버지가 수술받은 날"}, "엄마랑 통화했다"),
])
def test_kinship_swap_is_blocked_in_problem_and_heard_problem(line, memory, said):
    """손님 말·과거 기억과 다른 가족·사람 호칭으로 바꿔 말하면 problem()과 heard_problem() 모두 막는다."""
    assert "호칭" in problem(line, memory, said)
    assert heard_problem(line, memory, said) != ""


@pytest.mark.parametrize("line, memory, said", [
    ("…2주 전에 아버님이 수술받으셨지요.", {"ago": "2주 전", "event": "아버지가 수술받은 날"}, ""),
    ("…2주 전에 아버님이 수술받으셨지요.", {"ago": "2주 전", "event": "아빠가 수술받은 날"}, ""),
    ("…어머님이 반찬을 두고 가셨군요.", None, "엄마가 반찬 두고 갔다"),
    ("…할머님과 오래 전화하셨군요.", None, "할머니 전화 받았다"),
    ("…시어머님이 또 오셨군요.", None, "시어머니가 또 오셨다"),
    ("…형님과 싸우셨군요.", None, "형이랑 싸웠다"),
    ("…어머님과 저녁을 드셨군요.", None, "엄마 아빠랑 저녁 먹었다"),
    ("…지난주엔 어머님께 반찬을, 오늘은 할머님께 용돈을 받으셨군요.", {"ago": "지난주", "event": "엄마가 반찬을 보내 준 날"}, "할머니한테 용돈 받았다"),
    ("…어머님과 좋은 시간 보내셨군요.", None, ""),
])
def test_valid_kinship_lines_are_not_false_blocked(line, memory, said):
    """같은 인물의 높임말(엄마->어머님, 아빠->아버님, 형->형님 등)과 정상 문장은 막지 않는다."""
    assert problem(line, memory, said) == ""


def test_non_kinship_words_do_not_match_kin_roles():
    """'인형', '형편', 'O형', '이모티콘', '딸꾹질', '장인정신', '장모종' 등은 가족 호칭으로 오인하지 않는다."""
    assert kin_roles("인형이 예뻤다 혈액형 이야기 형편이 어렵다 딸기 케이크") == set()
    assert kin_roles("O형 A형 B형 AB형 이모티콘 이모저모 고모부 이모부 딸꾹질 딸랑 딸려 장모종 장인정신") == set()
    assert problem("…장인정신이 대단하시군요.", None, "장모님이 칭찬하셨다") == ""
    assert kin_roles("할아버지가 오셨다") == {"grandfather"}
    assert kin_roles("시어머니가 오셨다") == {"mother_in_law"}
    assert kin_roles("장인어른이 오셨다") == {"father_in_law"}
    assert kin_roles("장모님이 오셨다") == {"mother_in_law"}
    assert kin_roles("이모님이 오셨다") == {"aunt"}
    assert kin_roles("딸이랑 갔다") == {"daughter"}
    assert kin_roles("딸아이가 아프다") == {"daughter"}


# ---------- 6. keeper.py: one_shot=True vs one_shot=False 비교 ----------
def test_keeper_one_shot_uses_single_code_search_and_menu_only_schema(make_keeper):
    """one_shot=True는 1차 코드 검색 1회 뒤 menu 도구만 스키마에 넘겨 AI 1회 호출로 고른다."""
    seen_tools_os, find_calls_os = [], []
    keeper_os, kitchen_os, _mem_os, _menu_os = make_keeper(
        listen=[thought()],
        choose=[
            lambda user: {
                "reason": "후보 가운데 가장 맞는다",
                "tool": "menu",
                "dishes": [d["번호"] for d in json.loads(user)["요리_후보"][:3]],
                "pick": json.loads(user)["요리_후보"][0]["번호"],
                "related": [],
            }
        ],
    )
    raw_ask_os, raw_find_os = keeper_os.llm.ask, kitchen_os.find

    def spy_ask_os(system, user, schema, name, *args, **kwargs):
        if name == "choose":
            seen_tools_os.append(list(schema["properties"]["tool"]["enum"]))
            payload = json.loads(user)
            assert isinstance(payload["요리_후보"], list) and len(payload["요리_후보"]) >= 3
        return raw_ask_os(system, user, schema, name, *args, **kwargs)

    def spy_find_os(*args, **kwargs):
        find_calls_os.append((args, kwargs))
        return raw_find_os(*args, **kwargs)

    keeper_os.llm.ask, kitchen_os.find = spy_ask_os, spy_find_os
    ans_os = keeper_os.order(Visit("fresh"), "오늘 비 맞아서 떨린다", NOW, one_shot=True)
    assert ans_os["kind"] == "menu" and ans_os["cut"] is False and len(ans_os["dishes"]) == 3
    assert seen_tools_os == [["menu"]]
    assert len(find_calls_os) == 1
    assert evaluate.pick_failed(ans_os) is False

    # 기본 one_shot=False는 도구 루프를 돌아 첫 호출에 find_dish만 열리고 2회 호출한다
    seen_tools_loop = []
    keeper_loop, _kitchen_loop, _mem_loop, _menu_loop = make_keeper(
        listen=[thought()],
        choose=[
            {"reason": "요리를 찾는다", "tool": "find_dish", "query": "비에 젖어 추운 날", "taste": "뜨거운 국물"},
            lambda user: {
                "reason": "고른다",
                "tool": "menu",
                "dishes": [d["번호"] for d in json.loads(user)["요리_후보"][:3]],
                "pick": json.loads(user)["요리_후보"][0]["번호"],
                "related": [],
            },
        ],
    )
    raw_ask_loop = keeper_loop.llm.ask

    def spy_ask_loop(system, user, schema, name, *args, **kwargs):
        if name == "choose":
            seen_tools_loop.append(list(schema["properties"]["tool"]["enum"]))
        return raw_ask_loop(system, user, schema, name, *args, **kwargs)

    keeper_loop.llm.ask = spy_ask_loop
    ans_loop = keeper_loop.order(Visit("fresh"), "오늘 비 맞아서 떨린다", NOW)
    assert ans_loop["kind"] == "menu" and ans_loop["cut"] is False
    assert seen_tools_loop == [["find_dish"], ["find_dish", "menu"]]


def test_keeper_one_shot_regular_and_fallback(make_keeper):
    """단골 손님도 one_shot=True에서는 코드 검색 1회 + menu 1회 호출로 돌고, 실패 시 중복 검색 없이 점수로 넘긴다."""
    seen_tools, find_count, recall_count = [], 0, 0
    keeper, kitchen, memory, menu = make_keeper(
        listen=[thought()],
        choose=[
            lambda user: {
                "reason": "비 오는 날엔 닭곰탕",
                "tool": "menu",
                "dishes": [d["번호"] for d in json.loads(user)["요리_후보"][:3]],
                "pick": json.loads(user)["요리_후보"][0]["번호"],
                "related": [json.loads(user)["지난날"][0]["번호"]] if isinstance(json.loads(user)["지난날"], list) else [],
            }
        ],
    )
    demo.seed(memory, menu, NOW.date())
    raw_ask, raw_find, raw_recall = keeper.llm.ask, kitchen.find, memory.recall

    def spy_ask(system, user, schema, name, *args, **kwargs):
        if name == "choose":
            seen_tools.append(list(schema["properties"]["tool"]["enum"]))
        return raw_ask(system, user, schema, name, *args, **kwargs)

    def spy_find(*args, **kwargs):
        nonlocal find_count
        find_count += 1
        return raw_find(*args, **kwargs)

    def spy_recall(*args, **kwargs):
        nonlocal recall_count
        recall_count += 1
        return raw_recall(*args, **kwargs)

    keeper.llm.ask, kitchen.find, memory.recall = spy_ask, spy_find, spy_recall
    ans = keeper.order(Visit("demo"), "또 비 맞았어", NOW, one_shot=True)
    assert ans["kind"] == "menu" and ans["cut"] is False
    assert seen_tools == [["menu"]] and find_count == 1 and recall_count == 1

    # LLMError 폴백 시에도 코드 검색을 두 번 돌리지 않고 점수로 고르기 + pick_failed=True
    keeper_fail, kitchen_fail, _mem_fail, _menu_fail = make_keeper(listen=[thought()], choose=[])
    fail_finds = 0
    orig_find = kitchen_fail.find

    def spy_fail_find(*args, **kwargs):
        nonlocal fail_finds
        fail_finds += 1
        return orig_find(*args, **kwargs)

    kitchen_fail.find = spy_fail_find
    ans_fail = keeper_fail.order(Visit("fresh"), "비 맞았어", NOW, one_shot=True)
    assert ans_fail["kind"] == "menu" and ans_fail["cut"] is True
    assert fail_finds == 1
    assert evaluate.pick_failed(ans_fail) is True


# ---------- 7. evaluate.py: CLI 파싱 · ai_failed 카운터 · --compare 리포트 ----------
def test_evaluate_cli_parser_options():
    """--pick, --one-shot, --compare, --more, --again, --limit 옵션이 올바르게 파싱된다."""
    parser = evaluate.build_parser()
    a_default = parser.parse_args([])
    assert not a_default.pick and not a_default.one_shot and not a_default.compare

    a_one_shot = parser.parse_args(["--one-shot", "--limit", "3"])
    assert a_one_shot.one_shot is True and a_one_shot.pick is False and a_one_shot.compare is False and a_one_shot.limit == 3

    a_compare = parser.parse_args(["--compare", "--more"])
    assert a_compare.compare is True and a_compare.more is True


def test_evaluate_pick_and_ai_failed_detection(make_keeper):
    """evaluate_pick()은 AI 성공/실패(LLMError, 없는 요리 번호, 비메뉴 응답)를 ai_failed로 정확히 구분한다."""
    # 1) 성공
    keeper_ok, _, _, _ = make_keeper(
        listen=[thought()],
        choose=[
            lambda user: {
                "reason": "맞다",
                "tool": "menu",
                "dishes": [d["번호"] for d in json.loads(user)["요리_후보"][:3]],
                "pick": json.loads(user)["요리_후보"][0]["번호"],
                "related": [],
            }
        ],
    )
    names, failed, sec = evaluate.evaluate_pick(keeper_ok, "오늘 비 맞아서 떨린다", NOW, one_shot=True)
    assert len(names) == 3 and failed is False and sec >= 0.0

    # 2) LLMError 폴백 -> ai_failed=True
    keeper_err, _, _, _ = make_keeper(listen=[thought()], choose=[])
    names_err, failed_err, _ = evaluate.evaluate_pick(keeper_err, "비 맞았어", NOW, one_shot=True)
    assert len(names_err) == 3 and failed_err is True

    # 3) 없는 요리 번호 반환(점수로 고르기 폴백) -> ai_failed=True
    keeper_bad_id, _, _, _ = make_keeper(
        listen=[thought()],
        choose=[{"reason": "지어냄", "tool": "menu", "dishes": [1, 2, 3], "pick": 1, "related": []}],
    )
    names_bad, failed_bad, _ = evaluate.evaluate_pick(keeper_bad_id, "비 맞았어", NOW, one_shot=True)
    assert len(names_bad) == 3 and failed_bad is True

    # 4) 비메뉴 응답(ask/decline) -> KeyError 없이 빈 목록 + ai_failed=True
    keeper_ask, _, _, _ = make_keeper(listen=[thought(kind="unclear")], choose=[])
    names_ask, failed_ask, _ = evaluate.evaluate_pick(keeper_ask, "그냥 그래", NOW, one_shot=False)
    assert names_ask == [] and failed_ask is True


def test_evaluate_report_excludes_ai_failed_and_compares_modes(capsys):
    """report()는 ai_failed 문장을 점수에서 섞지 않고 별도 집계하며, --compare 비교표를 출력한다."""
    rows = [
        {
            "from": "팀",
            "text": "비 와서 신발 다 젖었다",
            "kind": "day",
            "new": True,
            "kind_code": "day",
            "good": ["닭곰탕", "감자전"],
            "thought": {"kind": "day"},
            "seconds": 2.0,
            "raw": ["닭곰탕", "감자전", "닭죽"],
            "thought_out": ["닭곰탕", "감자전", "닭죽"],
            "both": ["닭곰탕", "감자전", "닭죽"],
            "picked": ["닭곰탕", "감자전", "닭죽"],
            "picked_failed": False,
            "picked_seconds": 4.2,
            "one_shot": ["닭죽", "닭곰탕", "감자전"],
            "one_shot_failed": False,
            "one_shot_seconds": 2.1,
            "ai_failed": False,
        },
        {
            "from": "돌려 말하기",
            "text": "또 비 맞았어",
            "kind": "day",
            "new": True,
            "kind_code": "day",
            "good": ["닭곰탕", "감자전"],
            "thought": {"kind": "day"},
            "seconds": 3.0,
            "raw": ["닭곰탕", "감자전", "닭죽"],
            "thought_out": ["닭곰탕", "감자전", "닭죽"],
            "both": ["닭곰탕", "감자전", "닭죽"],
            # 에이전트 루프는 폴백 실패했지만 우연히 첫째가 정답 -> 점수에 섞이면 안 된다!
            "picked": ["닭곰탕", "감자전", "닭죽"],
            "picked_failed": True,
            "picked_seconds": 5.0,
            "one_shot": ["감자전", "닭죽", "호박죽"],
            "one_shot_failed": False,
            "one_shot_seconds": 1.9,
            "ai_failed": True,
        },
        {
            "from": "팀",
            "text": "지하철 놓쳤다",
            "kind": "day",
            "new": True,
            "kind_code": "day",
            "good": ["구운주먹밥"],
            "error": "시간 초과",
            "ai_failed": True,
        },
    ]

    summary = evaluate.summarize_failures(rows)
    assert summary == {
        "ai_failed": 2,
        "thought_failed": 1,
        "picked_total": 2,
        "picked_failed": 1,
        "one_shot_total": 2,
        "one_shot_failed": 0,
    }

    evaluate.report(rows, "fake-model")
    out = capsys.readouterr().out
    assert "주인장이 고른 셋" in out
    assert "단발 AI 고르기" in out
    assert "[에이전트 루프 vs 단발 AI 비교]" in out
    assert "에이전트 루프(--pick)" in out
    assert "단발 AI(--one-shot)" in out
    assert "차이(에이전트 - 단발)" in out
    # 폴백 실패한 1건은 주인장 점수(1/1)에서 제외되고 ai_failed 1/2로 표시되어야 한다
    assert "ai_failed 1/2" in out
    assert "ai_failed 0/2" in out
    assert "AI 실패(ai_failed): 전체 2/3, 속뜻 풀기 실패 1, 주인장(--pick) 1/2, 단발(--one-shot) 0/2" in out


def test_keep_records_taste_note_without_ai_or_taste_note_and_from_diary(make_keeper):
    """AI 없이(llm=None) 또는 taste_note='', 식후 diary 알레르기도 taste 행을 남겨 cannot_eat와 tastes가 일치한다."""
    # 1) llm=None 경로
    keeper_no_ai, _k, memory_no_ai, _m = make_keeper()
    v1 = Visit("noai")
    m1 = keeper_no_ai.order(v1, "새우 알레르기 있어요. 오늘 비 맞았어요", NOW)
    keeper_no_ai.remark(v1, m1["pick"], NOW)
    keeper_no_ai.keep(v1, "", NOW)
    assert memory_no_ai.cannot_eat("noai") == {"새우"}
    tastes1 = memory_no_ai.tastes("noai")
    assert len(tastes1) == 1 and tastes1[0]["avoid"] == ["새우"] and tastes1[0]["label"] == "새우"
    assert memory_no_ai.forget_taste("noai", tastes1[0]["id"]) is True
    assert memory_no_ai.tastes("noai") == [] and memory_no_ai.cannot_eat("noai") == set()

    # 2) AI가 taste_note를 비워 둔 채 식후 diary에 알레르기를 적은 경우
    keeper_blank, _k2, memory_blank, _m2 = make_keeper(listen=[thought(taste_note="")], choose=[])
    v2 = Visit("blank")
    m2 = keeper_blank.order(v2, "오늘 비 맞았어요", NOW)
    keeper_blank.remark(v2, m2["pick"], NOW)
    keeper_blank.keep(v2, "나는 땅콩을 못 먹는다", NOW)
    assert memory_blank.cannot_eat("blank") == {"땅콩"}
    tastes2 = memory_blank.tastes("blank")
    assert len(tastes2) == 1 and tastes2[0]["avoid"] == ["땅콩"] and tastes2[0]["label"] == "땅콩"
    assert memory_blank.forget_taste("blank", tastes2[0]["id"]) is True
    assert memory_blank.tastes("blank") == [] and memory_blank.cannot_eat("blank") == set()


def test_evaluate_still_loads_embedding_model_before_store():
    """evaluate.py는 맥 libomp 충돌 방지를 위해 Store보다 embedder._load()를 먼저 호출해야 한다."""
    script = (config.DATA.parent / "evaluate.py").read_text(encoding="utf-8")
    assert script.index("embedder._load()") < script.index("Store(settings")
