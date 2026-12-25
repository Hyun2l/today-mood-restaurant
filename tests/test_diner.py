import json
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import ThreadingHTTPServer

import pytest

import config
import demo
import llm as llm_module
import safety
import store as store_module
import think as think_module
from check import echoes, problem, tidy
from dishes import allergens_said, load_menu, never_eats
from embed import Embedder
from fakes import FakeEmbedder, FakeLLM
from keeper import ASK_LINE, Visit
from llm import LLM, LLMError, fit, pick_json
from server import Restaurant, make_handler
from words import ago, josa

NOW = datetime(2026, 12, 22, 19, 30)


def thought(**change):
    base = {"said": "비를 맞았다", "guess": "춥고 지쳤을 것이다", "need": "몸을 덥히기", "memory_query": "우산을 잃어버리고 비를 맞은 날", "when_query": "비를 맞거나 젖어서 추운 날",
            "taste_query": "아주 뜨겁고 맑은 국물", "event": "또 비 맞은 날", "feeling": "지침", "kind": "day", "plan_what": "", "plan_date": "", "taste_note": ""}
    return {**base, **change}


@pytest.fixture
def make(tmp_path):
    made = []

    def build(**answers):
        settings = config.Settings("", "", "", "", tmp_path / f"store{len(made)}")
        place = Restaurant(settings, embedder=FakeEmbedder(), llm=FakeLLM(**answers) if answers else None)
        made.append(place)
        return place

    yield build
    for place in made:
        place.store.close()


# ---------- 요리표 ----------
def test_menu_is_complete():
    menu = load_menu()
    assert len(menu) >= 50
    for dish in menu.values():
        assert len(dish.scenes) == 3 and dish.when and dish.path[0] == "k1"
        assert len(dish.look["add"]) == 3 and len(dish.look["cut"]) == 2 and len(dish.look["chunk"]) == 2
        assert dish.look["soup"] or dish.look["arrange"]


def test_answer_sheet_names_real_dishes():
    names = {dish.name for dish in load_menu().values()}
    items = json.loads((config.DATA / "test_sentences.json").read_text(encoding="utf-8"))["items"]
    assert len(items) >= 60 and all(set(item.get("good", [])) <= names for item in items)


def test_allergens_come_from_ingredients():
    menu = load_menu()
    assert "우유" in menu[353].allergens and "달걀" in menu[943].allergens and "생선" in menu[873].allergens
    assert allergens_said("나 우유 알레르기 있어") == {"우유"}
    assert allergens_said("새우는 빼 주세요") == {"새우"}
    assert allergens_said("새우 알레르깁니다") == allergens_said("새우 먹고 알레르기 약 먹었어요") == {"새우"}
    assert allergens_said("땅콩 알레르기 있어요") == {"땅콩"}          # 땅콩의 '콩'을 된장, 두부로 읽지 않는다
    assert allergens_said("우유 마셨다") == allergens_said("우유 알레르기는 없어요") == set()
    named = {dish.name: dish.allergens for dish in menu.values()}
    assert "대두" in named["유부초밥"] and "생선" in named["계란말이"] and "밀" in named["감자양파스프"] and "오징어" in named["낙지볶음면"]
    assert "쇠고기" not in named["닭볶음탕"] and "대두" not in named["대구 크림스튜"]          # 닭안심, 토마토콩카세
    assert sum(not dish.allergens for dish in menu.values()) >= 3                        # 무엇을 못 먹는다고 해도 낼 요리가 셋은 있다


@pytest.mark.parametrize("text, foods", [
    ("우유 못 마셔요", {"우유"}),
    ("유당불내증 있어요", {"우유"}),
    ("고등어 알레르기 있어요", {"생선"}),
    ("저 알레르기 있어요. 새우요", {"새우"}),
    ("새우튀김 먹고 두드러기 났다", {"새우"}),
    ("오늘은 새우 빼 주세요", {"새우"}),
    ("돼지고기는 안 먹고 닭은 먹어요", {"돼지고기"}),
    ("우유 마시고 싶은데 못 마셔요", {"우유"}),
    ("비 맞고 왔어요 우유는 꼭 빼 주세요", {"우유"}),
    ("우유 말고 두유로 주세요", {"우유"}),
    ("빵이랑 면을 못 먹어요", {"밀"}),
    ("케이크에 땅콩이 들어서 못 먹었어요", {"땅콩"}),
    ("새우볶음밥 좋아했거든요. 이제 알레르기가 생겨서 못 먹어요", {"새우"}),
    ("너무 바빠서 사 둔 우유도 못 마시고 하루가 끝났어요", set()),
    ("새우 알레르기가 있어서 두부만 먹었어요", {"새우"}),
    ("월급날인데 소고기도 못 먹었다", set()),
    ("계란 먹고 싶은데 못 먹었어", set()),
    ("동생이 우유 먹고 배탈 났다", set()),
    ("꽃가루 알레르기 때문에 힘든데 우유는 맛있다", set()),
    ("어릴 땐 우유 알레르기 있었는데 지금은 다 나았다", set()),
])
def test_what_to_leave_out_today(text, foods):
    assert allergens_said(text) == foods


@pytest.mark.parametrize("text, foods", [
    ("나 우유 알레르기 있어. 비 맞았어", {"우유"}),
    ("알레르기 때문에 새우는 못 먹어요", {"새우"}),
    ("우유, 계란, 땅콩, 새우 다 못 먹어요", {"우유", "달걀", "땅콩", "새우"}),
    ("돼지고기는 안 먹습니다", {"돼지고기"}),
    ("견과류 먹으면 알레르기 올라와", {"견과", "땅콩"}),
    ("게랑 새우 알레르기요", {"게", "새우"}),
    ("친구가 새우 못 먹는대서 파스타 먹었다", set()),
    ("점심도 못 먹고 우유만 마셨다", set()),
    ("계란 먹고 싶은데 못 먹었어", set()),
    ("닭 먹고 체해서 아무것도 못 먹어요", set()),
    ("우유 알레르기는 없어요", set()),
    ("오늘은 새우 빼 주세요", set()),
    ("우유 마시면 배 아파요", {"우유"}),
    ("생선은 비려서 못 먹어요", {"생선"}),
    ("못 먹는 거 하나 있어요. 복숭아요", {"복숭아"}),
    ("요즘 다이어트라 치즈는 안 먹어요", set()),
    ("동생이 우유를 못 먹어서 케이크를 못 샀다", set()),
    ("새우튀김 먹고 두드러기 났다", {"새우"}),
    ("새우도 못 먹고 땅콩도 못 먹어요", {"새우", "땅콩"}),
    ("우유/계란/땅콩 알레르기 있어요", {"우유", "달걀", "땅콩"}),
    ("우유 알레르기가 있어요. 계란도 조심해야 해요", {"우유", "달걀"}),
    ("알레르기 검사 결과가 나왔는데 달걀이랑 대두래요", {"달걀", "대두"}),
    ("땅콩은 조금만 먹어도 목이 부어요", {"땅콩"}),
    ("복숭아는 만지기만 해도 가려워요", {"복숭아"}),
    ("계란찜 먹으면 두드러기 나요", {"달걀"}),
    ("우유 먹으면 안 되는데 라떼를 마셔 버렸어요", {"우유"}),
    ("새우 알레르기 있었던 걸 깜빡하고 먹어서 정신없는 하루였어요", {"새우"}),
    ("동생이 케이크를 사 왔는데 계란 알레르기라 초만 불었어요", {"달걀"}),
    ("친구들은 다 먹는데 저만 새우 알레르기라 구경했어요", {"새우"}),
    ("신랑이 새우 알레르기라 해물탕을 못 끓여요", set()),
    ("새우 못 먹는 친구랑 고깃집에 갔다", set()),
    ("우유 알레르기가 싹 나았어요", set()),
    ("사랑니 뽑아서 고기를 못 먹어요", set()),
    ("사랑니 뽑았어요. 고기를 못 먹어요", set()),
    ("빵을 못 먹어요", set()),
])
def test_only_clear_words_are_remembered_for_good(text, foods):
    assert never_eats(text) == foods


@pytest.mark.parametrize("text", [
    "시험 기간이라 고기를 못 먹어요", "회의가 길어서 치킨을 못 먹어요", "속이 안 좋아서 우유를 못 마셔요", "속이 안 좋아 우유를 못 마셔요", "속이 안 좋아서 우유 마시면 토할 것 같아요",
    "제가 속이 안 좋아서 그런데 우유는 못 마셔요", "시험 기간이라 고기도 못 먹고 우유도 못 마셔요", "시험 기간이라 고기를 못 먹어요. 우유도요", "고기는 원래 좋아하는데 시험 기간이라 못 먹어요",
    "시험 기간이에요. 그래서 고기를 못 먹어요", "속이 안 좋아요. 우유는 못 마셔요", "고기를 못 먹어요. 시험 기간이거든요ㅠㅠ", "고기를 못 먹어요. 사랑니 뽑았어요", "사랑니를 뽑아서 얼굴이 부었어요. 고기를 못 먹어요",
    "오늘 우유 못 마셔요", "일주일째 고기를 못 먹어요", "시험 끝날 때까지 치킨을 못 먹어요", "생일인데 고기도 못 먹고 야근 중이에요", "어제 먹은 고기가 소화가 안 돼요",
    "시간이 없어 고기를 못 먹어요", "내일 시험이에요. 우유는 못 마셔요", "원래 좋아하던 고기를 시험 기간이라 못 먹어요", "입맛이 하나도 없어요. 고기는 못 먹어요", "두드러기가 나서 당분간 새우를 못 먹어요",
    "속이 안 좋아서 우유를 못 마셔요. 마시면 배가 아파요", "속이 안 좋아서 병원 갔다 왔어요. 우유는 못 마셔요", "시험 기간이라 힘든데 고기도 못 먹어요", "고기를 못 먹어요. 시험 기간이라 그래요",
    "앞으로 일주일은 고기를 못 먹어요", "오늘은 고기 먹으면 체할 것 같아요", "내일 시험이라 우유 마시면 배탈 날까 봐 못 마셔요", "혓바늘 때문에 토마토를 못 먹어요", "옷이 몸에 안 맞아서 치킨을 못 먹어요",
    "입안이 헐었어요. 토마토는 못 먹어요", "원래 좋아하는데 오늘은 속이 안 좋아서 라떼 못 마셔요", "임신 중이라 회를 못 먹어요", "친구가 놀러 와서 고기를 못 먹어요",
    "저는 고기를 못 먹어요. 시험 기간이거든요", "시험 기간이라 고기를 못 먹음. 우유도 못 마심", "오늘 고기, 우유를 못 먹네요", "지금 회를 먹으면 토할 것 같아요",
    "시험 기간이라 양념치킨을 못 먹어요", "우유를 못 마셔요 ㅠㅠ. 배탈 났어요",
    "학교 때문에 고기를 못 먹어요", "당뇨 검사 때까지 밀가루를 못 먹어요", "치킨 못 먹어요. 돈이 없어서요",
    "시험 기간이라 고기는 못 먹겠어요", "오늘은 고기 안 먹을래요", "키우던 금붕어가 죽어서 생선은 도저히 못 먹겠어요",
])
def test_what_cannot_be_eaten_for_now_is_left_out_only_today(text):
    """까닭이 지나가면 먹을 수 있는 것을 계속 기억하면, 다음에 와도 그 요리가 나오지 않는다."""
    assert allergens_said(text) and never_eats(text) == set()


@pytest.mark.parametrize("text, foods", [
    ("새우 알레르기 약간 있어요", {"새우"}),
    ("비려서 새우를 못 먹어요", {"새우"}),
    ("생김새 때문에 오징어를 못 먹어요", {"오징어"}),                          # 새우, 땅콩처럼 알레르기가 흔한 재료는 모르는 까닭이면 계속 기억한다
    ("대학생 때 먹고 탈이 나서 조개를 못 먹어요", {"조개"}),
    ("바빠서 깜빡하고 말 안 했는데 저 조개 못 먹어요", {"조개"}),
    ("오늘 그냥... 저는 새우를 못 먹어요", {"새우"}),
    ("무슬림이라 돼지고기를 안 먹어요", {"돼지고기"}),
    ("체질 때문에 우유를 못 마셔요", {"우유"}),
    ("저는 비건이에요. 그래서 우유를 안 마셔요", {"우유"}),
    ("어릴 때 체한 뒤로 고등어를 못 먹어요", {"생선"}),
    ("우유를 못 마셔요. 마시면 배가 아파서요", {"우유"}),
    ("비가 와서 우울한데 저는 우유를 못 마셔요", {"우유"}),                 # 비는 우울한 까닭이다
    ("비가 와서 우울해요ㅠㅠ 저 우유 못 마셔요", {"우유"}),
    ("아까 엄마랑 싸웠어 ㅠㅠ 비위가 약해서 회는 못 먹어", {"생선"}),
    ("새우를 못 먹어요. 감기 걸려서 힘들었어요", {"새우"}),
    ("새우를 못 먹어요. 오늘은 회식이라 힘들었어요", {"새우"}),
    ("저 새우 못 먹어요. 다른 건 다 잘 먹거든요", {"새우"}),
    ("그러고 보니 저 새우 못 먹어요", {"새우"}),
    ("우유가 안 맞아서 라떼를 못 마셔요", {"우유"}),
    ("우유 못 마셔요. 배탈 나요", {"우유"}),
    ("오늘 통풍 진단을 받아서 새우를 못 먹어요", {"새우"}),                  # 오늘 알았어도 앞으로 그럴 병이다
    ("오늘 면접이었어요. 새우는 못 먹어요", {"새우"}),                       # 끝난 일은 못 먹는 까닭이 아니다
    ("멘탈 나갔어요. 우유는 못 마셔요", {"우유"}),                           # 배탈이 아니다
    ("오늘도 회 못 먹는다고 놀림당했다", {"생선"}),
    ("저는 회도 못 먹고 술도 못해요", {"생선"}),
    ("새우가 아니라 게를 못 먹어요", {"게"}),
    ("내일 면접이에요. 그리고 새우는 못 먹어요", {"새우"}),
    ("오늘 야근이에요. 새우는 못 먹어요", {"새우"}),                         # 야근한다고 새우를 못 먹지는 않는다
    ("감기약 먹는 중이에요. 우유는 감기랑 상관없이 마시면 설사해요", {"우유"}),
    ("어제 술 마셔서 속이 쓰려요. 오징어 먹으면 목이 붓거든요", {"오징어"}),
    ("오늘 새우 못 먹어요. 알레르기가 있어요", {"새우"}),                   # 알레르기는 오늘 사정을 같이 적었어도 잊으면 안 된다
    ("지금 새우 못 먹어요 알레르기 때문에", {"새우"}),
    ("속이 안 좋아요. 새우 못 먹어요. 알레르기 있어요", {"새우"}),
    ("새우 못 먹어요. 배가 아파요. 알레르기가 있어요", {"새우"}),
    ("알레르기가 있어요. 시험 기간이에요. 새우를 못 먹어요", {"새우"}),
    ("오늘 새우 못 먹어요. 게도 못 먹어요. 알레르기가 있어요", {"새우", "게"}),
    ("오늘 새우 못 먹어요. 알레르긴데 깜빡할 뻔했어요", {"새우"}),
    ("오늘 새우 못 먹어요. 저번에 먹고 응급실 갔어요", {"새우"}),             # 알레르기라는 말이 없어도 먹고 크게 탈 났으면 같다
    ("요즘 새우를 못 먹어요. 어제 먹고 두드러기 났어요", {"새우"}),
    ("입술이 부어서 새우를 못 먹어요", {"새우"}),
    ("시험 기간이라 새우를 못 먹어요. 먹으면 토해요", {"새우"}),
    ("사랑니 뽑아서 새우를 못 먹어요. 먹으면 두드러기 나요", {"새우"}),
    ("시험 기간이라 새우 못 먹어요. 게도 못 먹어요. 둘 다 알레르기예요", {"새우", "게"}),
    ("시험 기간이라 고기를 못 먹어요. 새우도 못 먹어요. 알레르기가 있거든요", {"새우"}),
    ("속이 안 좋아서 우유를 못 마셔요. 새우는 알레르기예요", {"새우"}),
    ("시험 기간이라 고기를 못 먹어요. 돼지고기는 원래 못 먹어요", {"돼지고기"}),
    ("새우 알레르기가 있고 장염이라 우유도 못 마셔요", {"새우"}),
    ("오늘은 체해서 고기는 못 먹겠고 새우는 알레르기라 못 먹어요", {"새우"}),
    ("저 당뇨예요. 밀가루는 못 먹겠어요", {"밀"}),
    ("새우 알레르기 있어요 감기가 이제 다 나았어요", {"새우"}),                 # 마침표 없이 이어 적어도 나은 것은 감기다
])
def test_what_will_not_pass_is_remembered(text, foods):
    assert never_eats(text) == foods


def test_long_nonsense_is_read_quickly():
    """뜻 없는 글자를 길게 적어도 메뉴가 늦어지면 안 된다."""
    began = time.perf_counter()
    never_eats("검사이" * 21 + "ㅠ" * 98 + " 비 " + "닭못먹" * 12)
    assert time.perf_counter() - began < 0.5


# ---------- 말 다루기 ----------
def test_words():
    assert josa("당근", "을/를") == "당근을" and josa("두부", "을/를") == "두부를" and josa("무", "과/와") == "무와"
    today = date(2026, 12, 22)
    assert [ago(today - timedelta(days=n), today) for n in (1, 2, 5, 9, 15, 40)] == ["어제", "그저께", "5일 전", "지난주", "2주 전", "지난달"]


def test_pick_json_survives_chatter():
    assert pick_json('<think>{"a":0}</think>좋습니다.\n```json\n{"a": {"b": "}"}}\n```') == {"a": {"b": "}"}}
    with pytest.raises(LLMError):
        pick_json("죄송합니다")
    with pytest.raises(LLMError):
        fit({"kind": "nap"}, {"properties": {"kind": {"type": "string", "enum": ["day"]}}, "required": ["kind"]})


def test_keeper_lines_are_checked():
    memory = {"ago": "지난주", "event": "우산을 잃어버린 날", "said": "우산 잃어버림", "dish": "닭곰탕", "diary": ""}
    assert problem("…지난주에도 우산이 없으셨지요.", memory) == ""
    assert "때가 틀렸다" in problem("…어제도 우산이 없으셨지요.", memory)
    assert "기억이 없는데" in problem("…지난주에도 비를 맞으셨지요.")
    assert "이어지지 않는다" in problem("…지난번에는 친구와 다투셨지요.", memory)
    assert problem("…또 오셨군요. 앉으세요.", memory) == ""                      # 지난 일을 말하지 않으면 이어질 필요도 없다
    assert "기억이 없는데" in problem("…옛날에도 이리 마음 쓰시던 때가 있었습니다.") and "기억이 없는데" in problem("…비 맞는 날은 늘 지치셨지요.")
    assert problem("…오늘 일은 참 많으셨군요.") == "" and problem("…불은 늘 켜 둡니다.") == "" and problem("…따뜻하게 지내시길 바랍니다.")
    assert problem("…비 오는 날엔, 이게 낫지요.") == "" and "말투" in problem("…죽이 따뜻하오. 몸부터 녹이세요.") and "말투" in problem("…밥은 더 있소.")
    assert problem("…오늘은 속을 달래세요.") == "" and problem("…몸부터 녹이세요.") == ""
    assert all("고친다고" in problem(line) for line in ("…마음을 달래 드리겠습니다.", "…기분이 좀 풀릴 겁니다.", "…이거 드시면 나아질 겁니다.", "…마음이 가벼워지실 겁니다."))
    assert problem("…이 국물이 기분을 풀어 드릴 겁니다.") and problem("…힘내세요.") and problem("…무슨 일 있었나요?") and problem("…많이 먹어라.")
    assert tidy(' "주인장: 천천히 드세요. 🍲" ') == "…천천히 드세요."


@pytest.mark.parametrize("line", [
    "…지난 주에도 비를 맞으셨지요.", "…어젯밤에도 비를 맞으셨지요.", "…엊그제도 비를 맞으셨지요.", "…지난 토요일에도 비를 맞으셨지요.", "…또 비를 맞으셨군요.", "…늘 비를 맞으시는군요.",
    "…오늘도 비를 맞으셨군요.", "…처음 오셨을 때도 비가 왔지요.", "…그날도 비가 왔지요.",
])
def test_made_up_past_is_caught(line):
    """손님은 오늘 비를 맞았다고만 했다. 떠올린 지난날이 없으면 지난 일을 말할 수 없다."""
    assert "기억이 없는데" in problem(line, None, "오늘 비 맞았어")


def test_past_words_must_fit_the_guest_and_the_day():
    memory = {"ago": "지난주", "event": "우산을 잃어버린 날", "said": "버스에서 우산을 잃어버림", "dish": "닭곰탕", "diary": ""}
    assert problem("…어제 시험이 어려우셨군요.", None, "어제 시험 망쳤다") == problem("…또 야근을 하셨군요.", None, "또 야근이다") == ""      # 손님이 스스로 꺼낸 지난 일
    assert problem("…지난 주에도 우산이 없으셨지요.", memory, "비 맞았어") == ""
    assert "때가 틀렸다" in problem("…어젯밤에도 우산이 없으셨지요.", memory, "비 맞았어")
    assert "이어지지 않는다" in problem("…지난주에도 비를 맞으셨지요.", memory, "비 맞았어")          # 비는 오늘 이야기다
    assert "이어지지 않는다" in problem("…지난주에도 회사에서 바쁘셨지요.", memory, "비 맞았어")      # '에서'만 겹친다
    assert "오늘 일을" in problem("…지난주에는 우산과 사원증을 잃어버리셨지요.", memory, "사원증 잃어버림")
    assert "다시 온 손님" in problem("…오랜만에 오셨군요.", None, "비 맞았어") and problem("…오랜만에 오셨군요.", memory) == ""
    assert problem("…지난번에 산 신발이군요.", None, "저번에 산 신발이 뜯어졌다") == problem("…어젯밤을 꼬박 새우셨군요.", None, "밤새 코딩했다") == ""       # 손님과 낱말이 달라도 같은 때다
    assert problem("…지난주에 다툰 친구분과 화해를 하셨군요.", {"ago": "지난주", "event": "친구와 다툰 날"}, "친구랑 화해했다") == ""                          # 그날과 오늘을 한 문장으로 이었다
    assert problem("…5일 전에도 말을 더듬으셨지요.", {"ago": "5일 전", "event": "발표에서 말을 더듬은 날"}, "발표 전에 연습했는데 또 더듬었다") == ""
    assert "오늘 일을" in problem("…지난주에도 룸메이트와 싸우셨지요.", {"ago": "지난주", "event": "룸메이트가 챙겨 준 날"}, "룸메랑 싸웠다")                    # 사람만 같다
    fought, rain = {"ago": "지난주", "event": "친구와 다툰 날"}, {"ago": "지난주", "event": "우산을 잃어버리고 비를 맞은 날", "feeling": "속상함, 지침"}
    assert problem("…지난주 그 친구분과 화해하셨군요.", fought, "친구랑 화해했다") == problem("…지난주에 다툰 친구분과 화해하셨다니 다행입니다.", fought, "친구랑 화해했다") == ""
    assert problem("…지난주에 다투셨지요. 화해하셨다니 다행입니다.", fought, "친구랑 화해했다") == ""                                                    # '다툰'과 '다투셨'은 끝만 다르다
    assert problem("…지난주에는 다투셨는데 화해하셨군요.", fought, "친구랑 화해했다") == problem("…지난주 다투신 날과 달리 친구분과 화해하셨군요.", fought, "친구랑 화해했다") == ""
    for line in ("…지난주에도 그 친구분과 화해하셨군요.", "…지난주엔 친구분과 화해하셨다니 다행입니다."):                                                          # 화해는 오늘 일이다
        assert "오늘 일을" in problem(line, fought, "친구랑 화해했다")
    assert problem("…지난주에도 비를 맞고 속상하셨지요.", rain, "또 비 맞아서 속상해") == problem("…지난주에도 많이 속상하셨지요.", rain, "또 비 맞았어") == ""          # 그날 기분도 적혀 있다
    for line in ("…지난주 그 우산과 사원증을 잃어버리셨군요.", "…지난주 그 우산과 사원증도 잃어버리셨군요.", "…지난주 우산 잃고 사원증도 잃어버리셨다니, 앉으세요.",
                 "…지난주 비 오던 날 사원증을 잃어버리셨군요.", "…지난주 비 오던 날 사원증을 잃어버리셨다니 추우셨겠습니다."):
        assert "오늘 일을" in problem(line, rain, "사원증 잃어버림")
    for line in ("…지난주엔 다투셨는데, 화해하셨군요.", "…지난주에 다투시더니, 화해하셨군요.", "…지난주에 다툰 친구분하고 화해하셨군요.", "…지난주의 그 친구분과 화해하셨군요."):          # 쉼표가 붙거나 토씨가 달라도 같은 말이다
        assert problem(line, fought, "친구랑 화해했다") == ""
    for who, said in (("동생분과", "동생이랑 싸웠다"), ("어머님과", "엄마랑 싸웠다"), ("룸메이트랑", "룸메이트랑 싸웠다")):
        assert "오늘 일을" in problem(f"…지난주에도 {who} 다투셨지요.", fought, said)
    assert "오늘 일을" in problem("…지난주 졸업식에서도 다투셨지요.", fought, "동생이 졸업했다") and problem("…지난주처럼 오늘도 비를 맞으셨군요.", rain, "오늘 또 비 맞았다") == ""
    assert problem("…지난주엔 우산, 이번엔 지갑을 잃어버리셨군요.", rain, "지갑 잃어버렸다") == problem("…지난주엔 우산, 오늘은 지갑을 잃어버리셨군요.", rain, "지갑 잃어버렸다") == ""
    for line in ("…지난주엔 지갑을, 이번엔 우산을 잃어버리셨군요.", "…지난주엔 지갑을, 오늘은 우산을 잃어버리셨군요."):                                          # 그날과 오늘이 뒤바뀌었다
        assert "오늘 일을" in problem(line, rain, "지갑 잃어버렸다")
    fed, hired = {"ago": "지난주", "event": "엄마가 반찬을 보내 준 날"}, {"ago": "2주 전", "event": "처음 출근해 긴장한 날"}
    for line, day, said in (("…지난주엔 반찬을 받으시고 오늘은 용돈을 받으셨군요.", fed, "할머니한테 용돈 받았다"), ("…우산은 지난주에, 지갑은 오늘 잃어버리셨군요.", rain, "지갑 잃어버렸다"),          # 그날과 오늘을 견준 말
                            ("…지난주에도 우산을 잃으시더니 지갑도 잃으셨군요.", rain, "지갑 잃어버렸다"), ("…지난주엔 다투시고, 이제 화해하셨군요.", fought, "친구랑 화해했다"),
                            ("…지난주엔 친구분이, 요즘은 룸메이트가 말썽이군요.", fought, "룸메이트가 밤마다 시끄럽다"),
                            ("…2주 전엔 회사에서 긴장하셨는데 오늘은 웃으셨군요.", hired, "회사 사람들이랑 많이 웃었다"), ("…지난주에도 많이 속상하셨지요.", rain, "오늘 많이 걸었다")):
        assert problem(line, day, said) == ""
    for line, said in (("…지난번처럼 지갑을 잃어버리셨군요.", "지갑 잃어버렸다"), ("…지난주에도 지갑 잃고 속상하셨지요.", "지갑 잃어버려서 속상하다"), ("…지난주에도 야근하고 지치셨지요.", "야근해서 지친다")):          # 그날 기분만 맞다
        assert "오늘 일을" in problem(line, rain, said)
    spoke, eve = {"ago": "5일 전", "event": "발표에서 말을 더듬은 날", "diary": "그래도 끝까지는 했다"}, {"ago": "어제", "event": "면접을 하루 앞둔 날", "said": "내일 면접이라 떨린다", "feeling": "불안, 기대"}
    assert problem("…5일 전 발표처럼 면접에서도 더듬으셨군요.", spoke, "면접 보고 왔는데 말을 더듬었다") == problem("…5일 전 발표와는 달리, 면접은 잘 보셨군요.", spoke, "면접 잘 보고 왔다") == ""
    for line in ("…5일 전 면접에서도 말을 더듬으셨지요.", "…5일 전 면접 때도 말을 더듬으셨지요."):
        assert "오늘 일을" in problem(line, spoke, "면접 보고 왔는데 말을 더듬었다")
    assert problem("…어제는 많이 떨리셨지요.", eve, "면접 보고 왔다") == problem("…어제는 불안하셨지요.", eve, "면접 보고 왔다") == ""
    for line in ("…어제 면접을 보셨지요. 오늘은 쉬세요.", "…어제 면접은 잘 보셨지요.", "…어제 면접 보시느라 떨리셨지요."):          # 어제는 면접 전날이다
        assert "오늘 일을" in problem(line, eve, "면접 보고 왔다")
    assert problem("…어제 떨린다던 면접, 잘 보셨군요.", eve, "면접 보고 왔다") == problem("…어제 면접 앞두고 떨리셨지요.", eve, "면접 보고 왔다") == ""
    assert "오늘 일을" in problem("…어제도 오래 기다리셨지요.", eve, "면접장에서 두 시간 기다렸다", near=lambda *_: 1.0)
    for line, day, said in (("…어제도 오래 기다리셨지요.", eve, "면접장에서 두 시간 기다렸다"), ("…5일 전에도 그러셨지요.", spoke, "발표 잘 끝냈다"),                    # 기대와 기다림, 그래도와 그러셨지요는 글자만 닮았다
                            ("…지난주에도 우셨지요. 든든히 드세요.", {"ago": "지난주", "event": "엄마가 반찬을 보내 준 날", "feeling": "그리움, 든든함"}, "엄마 보고 싶어서 울었다")):
        assert "이어지지 않는다" in problem(line, day, said)
    assert "이어지지 않는다" in problem("…지난주에는 입맛이 없으셨지요.", {"ago": "지난주", "event": "룸메이트가 챙겨 준 날", "said": "룸메가 말도 없이 설거지를 다 해 놨다"}, "룸메가 라면을 끓여 줬다")      # '없이'만 겹친다
    assert "이어지지 않는다" in problem("…지난주에도 야근하셨지요. 오늘은 뜨겁게 했습니다.", {"ago": "지난주", "event": "회식한 날", "said": "오늘 회식 3차까지 감"}, "야근했다")      # '오늘'만 겹친다
    assert "기억이 없는데" in problem("…지난주에도 면접 이야기를 하셨지요.", None, "지난주에 본 면접 떨어졌다")                                            # 처음 온 손님이다
    assert problem("…밖에 눈이 옵니다. 천천히 드세요.") == problem("…국이 식으면 그때 말씀하세요.") == problem("…식기 전에 드세요.") == problem("…처음 오셨군요. 앉으세요.") == ""


@pytest.mark.parametrize("said, line", [
    ("또 비 맞았어", "…오늘도 비를 맞으셨군요."), ("알바 끝났다", "…오늘도 고생하셨습니다."), ("시어머니가 또 오셨다", "…시어머님이 또 오셨군요."), ("오랜만에 열 시간 잤다", "…오랜만에 오래 주무셨군요."),
    ("안경이 깨졌다", "…종일 앞이 안 보이셨겠군요."), ("할머니 전화 받았다", "…할머님과 오래 전화하셨군요."), ("감기 기운이 있다", "…생강차를 한 주전자 끓였습니다."), ("감기 기운이 있다", "…지난가을에 담근 유자입니다."),
    ("엄마가 반찬 두고 갔다", "…어머님이 반찬을 두고 가셨군요."), ("좀 지친다", "…다 드시기 전에는 불을 끄지 않겠습니다."), ("비 맞았다", "…전에 간장을 조금 찍어 드세요."), ("우리 팀이 이겼다", "…응원하시느라 목이 쉬셨겠군요."),
])
def test_everyday_lines_are_not_taken_for_the_past(said, line):
    """지난 일을 가리키는 낱말이 들었어도 오늘 일이나 요리 이야기면 막지 않는다. 처음 온 손님에게 하는 말이다."""
    assert problem(line, None, said) == ""


def test_meaning_counts_when_letters_do_not_overlap():
    """'젖어서'와 '젖었다'는 겹치는 두 글자가 없다. 이때는 임베딩이 뜻으로 견준다."""
    memory = {"ago": "지난주", "event": "양말이 젖었다", "said": "", "dish": "", "diary": ""}
    line = "…지난주에도 젖어서 오셨지요."
    assert "이어지지 않는다" in problem(line, memory)
    assert problem(line, memory, near=lambda text, facts: 0.57 if "젖어서" in text and facts == ["양말이 젖었다"] else 0) == ""
    assert "이어지지 않는다" in problem("…지난주에는 야근하셨지요.", memory, near=lambda text, facts: 0.43)


def test_plan_date_must_be_real():
    assert think_module.clean_plan("면접", "2026-12-28", NOW.date()) == {"what": "면접", "on": "2026-12-28"}
    assert think_module.clean_plan("면접", "다음 주", NOW.date()) is None
    assert think_module.clean_plan("면접", "2026-12-01", NOW.date()) is None


# ---------- 기억 ----------
def test_memory_finds_similar_day_and_keeps_guests_apart(make):
    place = make()
    demo.seed(place.memory, place.menu, NOW.date())
    hits = place.memory.recall("demo", ["우산을 잃어버리고 비를 맞은 날"], NOW.date())
    assert hits[0]["event"] == "우산을 잃어버리고 비를 맞은 날" and hits[0]["ago"] == "지난주"
    assert place.memory.recall("other", ["우산을 잃어버리고 비를 맞은 날"], NOW.date()) == []


def test_each_sentence_of_a_day_is_its_own_vector(make):
    """식후 한 줄만 비슷해도 그날이 떠오르고, 지우면 그날의 벡터가 모두 사라진다."""
    place = make()
    demo.seed(place.memory, place.menu, NOW.date())
    hit = place.memory.recall("demo", ["양말까지 다 젖었다"], NOW.date())[0]
    assert hit["event"] == "우산을 잃어버리고 비를 맞은 날" and hit["score"] > 0.99
    rows = lambda: place.store.query("memory", f"visit == {hit['id']}", ["id", "text"])
    assert len(rows()) == 3
    place.memory.forget("demo", hit["id"])
    assert rows() == []


def test_dishes_are_found_by_both_wordings(make):
    """손님 말 그대로 가까운 요리와, 풀어 쓴 말로 가까운 요리가 함께 후보에 오른다."""
    kitchen = make().kitchen
    plain, solved = "첫눈이 온 날", "비를 맞거나 젖어서 추운 날"
    names = [d["name"] for d in kitchen.find([plain, solved])]
    assert "고구마호떡" in names[:4] and "닭곰탕" in names[:4]
    assert "닭곰탕" not in [d["name"] for d in kitchen.find(plain)][:4]


def test_demo_guest_is_rebuilt_for_today(make):
    place = make()
    today = date.today()
    demo.seed(place.memory, place.menu, today - timedelta(days=3))
    assert demo.refresh(place.memory, place.menu, today) and not demo.refresh(place.memory, place.menu, today)
    assert len(place.memory.visits(demo.GUEST)) == len(demo.VISITS)
    eat(place, demo.GUEST, "내일 면접이라 떨린다", datetime.combine(today, NOW.time()))          # 만들어 둔 말과 똑같이 적었어도 다음 날에는 새로 만든다
    assert demo.refresh(place.memory, place.menu, today + timedelta(days=1)) and len(place.memory.visits(demo.GUEST)) == len(demo.VISITS)


def test_demo_guest_can_forget_any_day(make):
    """맨 아래 장을 지워도 오늘 간직한 것이 사라지거나 지운 장이 돌아오지 않는다. 면접 전날을 지우면 면접도 잊는다."""
    place = make()
    kept = [eat(place, demo.GUEST, "비 맞음", datetime.now()) for _ in place.receipts(demo.GUEST)["receipts"][:1]]
    for gone in (-1, 1):
        place.forget(demo.GUEST, {"id": place.memory.visits(demo.GUEST)[gone]["id"]})
    left = place.receipts(demo.GUEST)["receipts"]
    assert left[0]["id"] == kept[0] and len(left) == len(demo.VISITS) - 1 and not {"첫 출근인데 하루 종일 긴장했다", "내일 면접이라 떨린다"} & {visit["said"] for visit in left}
    assert "면접" not in place.enter(demo.GUEST, {})["line"]


def test_demo_guest_is_built_once_even_when_asked_twice_at_once(make):
    """만드는 도중에 [처음으로]를 눌러도 일부만 남지 않는다."""
    place = make()
    askers = [threading.Thread(target=place.receipts, args=(demo.GUEST,)) for _ in range(4)]
    [t.start() for t in askers], [t.join() for t in askers]
    assert len(place.memory.visits(demo.GUEST)) == len(demo.VISITS)

    add_visit, started = place.memory.add_visit, threading.Event()

    def slow(*args):
        started.set()
        time.sleep(0.02)
        return add_visit(*args)

    place.forget(demo.GUEST, {"all": True})
    place.memory.add_visit = slow
    asker = threading.Thread(target=place.receipts, args=(demo.GUEST,))
    asker.start(), started.wait(), time.sleep(0.05)
    place.forget(demo.GUEST, {"all": True}), asker.join()
    assert len(place.receipts(demo.GUEST)["receipts"]) == len(demo.VISITS)


def test_forgetting_removes_the_vector(make):
    place = make()
    demo.seed(place.memory, place.menu, NOW.date())
    target = next(v for v in place.memory.visits("demo") if "우산" in v["said"])
    place.memory.forget("demo", target["id"])
    assert all("우산" not in h["event"] for h in place.memory.recall("demo", ["우산을 잃어버리고 비를 맞은 날"], NOW.date()))
    place.memory.forget("other", place.memory.visits("demo")[0]["id"])
    assert len(place.memory.visits("demo")) == len(demo.VISITS) - 1


def test_everything_survives_a_restart(tmp_path):
    settings = config.Settings("", "", "", "", tmp_path / "store")
    first = Restaurant(settings, embedder=FakeEmbedder())
    demo.seed(first.memory, first.menu, NOW.date())
    first.store.close()
    second = Restaurant(settings, embedder=FakeEmbedder())
    assert len(second.memory.visits("demo")) == len(demo.VISITS)
    assert second.kitchen.refresh() is False                       # 요리표가 그대로면 다시 만들지 않는다
    assert second.kitchen.find("비를 맞거나 젖어서 추운 날")[0]["name"] == "닭곰탕"
    second.store.close()


def test_model_client_falls_back_only_where_it_must():
    """칸 지정을 모르는 서버에서는 다음 방식으로 넘어가고, 잠깐 넘어진 서버 때문에 낮은 방식에 눌러앉지 않는다."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    seen, refuse, code = [], {"json_schema"}, [400]

    class Old(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            shape = body.get("response_format", {}).get("type", "없음")
            seen.append(shape)
            good = shape not in refuse
            data = json.dumps({"choices": [{"message": {"content": '{"line": "…오셨어요."}'}}]} if good else {}).encode()
            self.send_response(200 if good else code[0])
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Old)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        schema = {"properties": {"line": {"type": "string"}}, "required": ["line"]}
        model = LLM(f"http://127.0.0.1:{server.server_port}", "x")
        assert model.ask("a", "b", schema, "t")["line"] == "…오셨어요."
        assert seen == ["json_schema", "json_object"]
        model.ask("a", "b", schema, "t")
        assert seen[2:] == ["json_object"]                      # 통한 방식을 기억한다

        fresh, code[0] = LLM(f"http://127.0.0.1:{server.server_port}", "x"), 500
        fresh.ask("a", "b", schema, "t")                        # 잠깐 넘어진 것일 수 있으니 답은 받되 기억하지 않는다
        refuse.update({"json_object", "없음"})
        with pytest.raises(LLMError):
            fresh.ask("a", "b", schema, "t")
        refuse.clear()
        seen.clear()
        fresh.ask("a", "b", schema, "t")
        assert seen == ["json_schema"]
    finally:
        server.shutdown()


def test_broken_model_server_is_only_an_llm_error(monkeypatch):
    """모델이 멈추거나, 답이 가다가 끊기거나, 키나 주소가 망가져 있어도 손님 화면까지 번지지 않는다. 키는 오류 글에 담기지 않는다."""
    from http.server import BaseHTTPRequestHandler

    ways = []

    class Broken(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            way = ways.pop(0)
            said = '{"line": "…오셨어요."}'
            data = json.dumps({"choices": [{"message": {"content": [{"text": said}] if way == "조각" else said}}]}).encode()
            if way == "멈춤":
                time.sleep(1)
                return
            if way == "깨진 글자":
                data = b"\xff" + data
            if way == "끌다가 오류":
                time.sleep(0.15)
            if way == "찔끔찔끔":
                self.wfile.write(b"HTTP/1.0 200 OK\r\n\r\n")
                for _ in range(10):
                    self.wfile.write(b" ")
                    time.sleep(0.1)
                return
            self.send_response(429 if way in later else 500 if way == "끌다가 오류" else 200)
            if way in later:
                self.send_header("Retry-After", later[way])
            self.send_header("Content-Length", str(len(data) + (50 if way == "끊김" else 0)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    later = {"나중에": "Wed, 23 Dec 2026 12:00:00 GMT", "거꾸로": "-1", "한참 뒤에": "3"}
    server = ThreadingHTTPServer(("127.0.0.1", 0), Broken)           # 앞 요청이 멈춰 있어도 다음 요청을 받는다
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address, schema = f"http://127.0.0.1:{server.server_port}", {"properties": {"line": {"type": "string"}}, "required": ["line"]}
    try:
        monkeypatch.setattr(llm_module, "RETRY_SECONDS", 0)
        for way in ("나중에", "거꾸로"):
            ways[:] = [way, "좋음"]
            assert LLM(address, "x").ask("a", "b", schema, "t")["line"] == "…오셨어요."
        for way in ("끊김", "깨진 글자", "조각"):
            ways[:] = [way]
            with pytest.raises(LLMError):
                LLM(address, "x").ask("a", "b", schema, "t")
        for way in ("멈춤", "끌다가 오류", "찔끔찔끔", "한참 뒤에"):          # 다시 부르더라도 정한 시간을 넘기지 않는다
            ways[:], start = [way] * 9, time.monotonic()
            with pytest.raises(LLMError):
                LLM(address, "x", timeout=0.2).ask("a", "b", schema, "t")
            assert time.monotonic() - start < 0.4
        for key in ("secret-key\n", "secret-key\n둘째 줄"):
            with pytest.raises(LLMError) as error:
                LLM(address, "x", key).ask("a", "b", schema, "t")
            assert "secret" not in str(error.value)
        with pytest.raises(LLMError):
            LLM("gpu-server/v1", "x").ask("a", "b", schema, "t")
    finally:
        server.shutdown()


def test_key_file_may_have_other_words(tmp_path, monkeypatch):
    file, key = tmp_path / "key.txt", "AIzaSy" + "x1_-" * 8
    for text in (key, f"\ufeff{key}\n", f"제미나이 키: {key}.", f"GEMINI_API_KEY={key}\n메모: 12월에 만듦", f"{'-' * 60}\n{key}\nhttps://example.com/{'a1' * 40}"):
        file.write_text(text, encoding="utf-8")
        assert config.read_key(file) == key
    env = tmp_path / ".env.test"
    env.write_text(f"GEMINI_API_KEY_FILE={file}\n", encoding="utf-8")
    for name in ("LLM_OFF", "LLM_BASE_URL", "GEMINI_API_KEY", "GEMINI_API_KEY_FILE"):
        monkeypatch.delenv(name, raising=False)
    assert config.load(env).api_key == key
    file.write_text("", encoding="utf-8")
    assert config.read_key(file) == config.read_key(tmp_path / "없음.txt") == ""


# ---------- 흐름 ----------
def test_whole_evening(make):
    def choose(user):
        assert "우산을 잃어버리고" in user                        # 떠올린 지난날이 주인장에게 간다
        assert "춥고 지쳤을 것이다" in user                        # 추론한 속뜻도 간다
        number = next(m["번호"] for m in json.loads(user)["지난날"] if "우산" in m["있었던 일"])
        return {"reason": "몸이 식었다", "tool": "menu", "query": "", "taste": "", "dishes": [2991, 516, 708], "pick": 2991, "related": [number]}

    def remark(user):
        number = json.loads(user)["지난날"][0]["번호"]
        return {"drafts": [{"line": "…뜨겁습니다. 천천히 드세요.", "memory": ""}, {"line": "…힘내세요.", "memory": ""}, {"line": "…지난주에도 우산이 없으셨지요.", "memory": number}], "best": 3, "why": "알아봐 준다"}

    place = make(greet=[{"line": "…면접이 오늘이라 하셨지요. 앉으세요."}], listen=[thought()], choose=[choose], remark=[remark])
    demo.seed(place.memory, place.menu, NOW.date())
    visit = Visit("demo")
    hello = place.keeper.greet(visit, NOW)
    assert "면접" in hello["line"]
    assert place.memory.due_plan("demo", NOW.date()) is None       # 같은 일을 두 번 꺼내지 않는다
    menu = place.keeper.order(visit, "또 비 맞았어", NOW)
    assert menu["kind"] == "menu" and menu["pick"] == 2991 and len(menu["dishes"]) == 3
    assert [s["name"] for s in menu["trace"]] == ["속뜻 풀기", "지난날 떠올리기", "요리 찾기", "주인장이 정하기"]
    said = place.keeper.remark(visit, 2991, NOW)
    assert said["line"] == "…지난주에도 우산이 없으셨지요." and said["title"] == "또 비 맞은 날의 닭곰탕" and said["memory"]["ago"] == "지난주"
    kept = place.keeper.keep(visit, "양말은 괜찮았다", NOW)
    assert kept["id"] and place.memory.visits("demo")[0]["diary"] == "양말은 괜찮았다"
    seen = len(place.memory.visits("demo"))
    assert place.keeper.keep(visit, "양말은 괜찮았다", NOW)["id"] == kept["id"] and len(place.memory.visits("demo")) == seen      # 답이 끊겨 다시 눌러도 한 번만 적힌다
    tomorrow = place.memory.recall("demo", ["비 맞은 날"], NOW.date() + timedelta(days=1))
    assert any(h["ago"] == "어제" for h in tomorrow)                # 오늘 쌓은 것이 내일 떠오른다


def test_next_day_the_keeper_brings_it_up(make):
    """'내일 발표라 떨린다'를 간직하고 하루 뒤에 들어오면 주인장이 먼저 그 일을 꺼낸다."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    place = make(listen=[thought(said="내일 발표라 떨린다", event="발표를 앞둔 날", plan_what="발표", plan_date=tomorrow)])
    seat = place.enter("a", {})
    assert seat["line"] == "…어서 오세요."
    menu = place.order("a", {"visit": seat["visit"], "text": "내일 발표라 떨린다"})
    place.remark("a", {"visit": seat["visit"], "dish": menu["pick"]})
    place.keep("a", {"visit": seat["visit"], "diary": ""})
    assert place.enter("a", {"later": 1})["line"] == "…발표, 오늘이라 하셨지요. 앉으세요."
    assert "발표" not in place.enter("a", {"later": 1})["line"]          # 한 번만 꺼낸다


def test_promised_day_is_never_skipped(make):
    """꺼낼 기회는 한 번뿐이다. AI가 면접을 빼먹으면 다시 쓰게 하고, 또 빼먹으면 정해 둔 인사가 나간다."""
    skip, good = {"line": "…밖이 춥지요. 앉으세요."}, {"line": "…면접이 오늘이라 하셨지요. 앉으세요."}
    for answers, line in (([skip, good], good["line"]), ([skip, skip], "…면접, 오늘이라 하셨지요. 앉으세요.")):
        place = make(greet=answers)
        demo.seed(place.memory, place.menu, NOW.date())
        assert place.keeper.greet(Visit("demo"), NOW)["line"] == line
        assert "꺼내지 않았다" in place.keeper.llm.calls[1][1]


def test_starting_over_during_the_greeting_brings_the_promise_back(make):
    """인사를 쓰는 몇 초 사이에 [처음으로]를 눌러도, 다시 들어오면 면접을 꺼낸다."""
    def pressed(_):
        place.forget(demo.GUEST, {"all": True}), place.receipts(demo.GUEST)
        return {"line": "…면접이 오늘이라 하셨지요. 앉으세요."}

    place = make(greet=[pressed])          # 두 번째부터는 AI가 답하지 않아 정해 둔 인사가 나간다
    assert ["면접" in place.enter(demo.GUEST, {})["line"] for _ in range(3)] == [True, True, False]


def test_a_day_forgotten_while_it_is_marked_leaves_nothing(make):
    """약속을 꺼냈다고 적는 바로 그때 그 영수증을 지워도 약속이 남지 않는다."""
    place = make()
    demo.seed(place.memory, place.menu, NOW.date())
    plan, add, last = place.memory.due_plan(demo.GUEST, NOW.date()), place.memory._add, place.memory.visits(demo.GUEST)[0]["id"]
    eraser = threading.Thread(target=place.memory.forget, args=(demo.GUEST, last))
    place.memory._add = lambda *parts: (eraser.start(), eraser.join(0.2), add(*parts))          # 표시를 적으려는 순간 지우기를 누른다
    place.memory.mark_asked(demo.GUEST, plan, NOW.date())
    eraser.join()
    assert place.memory.notes(demo.GUEST, "plan") == [] and len(place.memory.visits(demo.GUEST)) == len(demo.VISITS) - 1


@pytest.mark.parametrize("what, line, wrong", [
    ("친구 결혼식", "…지난주에 친구분과 다투셨지요. 앉으세요.", "꺼내지 않았다"), ("친구 결혼식", "…결혼식이 오늘이라 하셨지요. 앉으세요.", ""), ("친구 결혼식", "…결혼식이 내일이라 하셨지요. 앉으세요.", "때가 틀렸다"),
    ("술", "…술 약속이 오늘이라 하셨지요. 앉으세요.", ""), ("면접", "…지난주에 면접 보셨지요. 앉으세요.", "때가 틀렸다"), ("면접", "…지난주에 면접 이야기를 하셨지요. 앉으세요.", ""),
    ("면접", "…지난주는 면접을 앞둔 날이셨지요. 앉으세요.", ""), ("면접", "…지난주 면접에서 떨어지셨군요. 앉으세요.", "때가 틀렸다"),
    ("면접", "…지난주에 면접에서 긴장하셨지요. 앉으세요.", "때가 틀렸다"), ("면접", "…지난주가 면접이라 하셨지요. 앉으세요.", "때가 틀렸다"), ("면접", "…지난주는 면접 전이셨지요. 앉으세요.", ""),
    ("면접", "…지난주에 면접이 잡혔다고 하셨지요. 앉으세요.", ""), ("면접", "…지난주에 면접 보셨다고 들었습니다. 앉으세요.", "때가 틀렸다"),
])
def test_promise_must_be_told_right(make, what, line, wrong):
    """마지막으로 온 날에도 친구 이야기를 했다. '친구'만 나왔다고 결혼식을 꺼낸 것은 아니다."""
    place = make(greet=[{"line": line}] * 2)
    place.memory.add_visit("a", NOW - timedelta(days=8), "친구랑 싸웠다", "친구와 다툰 날", "", {"id": 36, "name": "황태해장국"}, "", "")
    place.memory.add_note("a", "plan", NOW.date() - timedelta(days=8), what, {"what": what, "on": NOW.date().isoformat()})
    said = place.keeper.greet(Visit("a"), NOW)["line"]
    assert wrong in place.keeper.llm.calls[1][1] and said == f"…{what}, 오늘이라 하셨지요. 앉으세요." if wrong else said == line


@pytest.mark.parametrize("line", ["…며칠 전 면접은 지나갔군요. 앉으세요.", "…며칠전 면접은 지나갔군요. 앉으세요."])
def test_promised_day_may_be_a_few_days_ago(make, line):
    place = make(greet=[{"line": line}])
    demo.seed(place.memory, place.menu, NOW.date())
    assert place.keeper.greet(Visit("demo"), NOW + timedelta(days=2))["line"] == line


def test_agent_can_use_more_tools(make):
    steps = [{"reason": "'또'라고 했다", "tool": "recall", "query": "우산을 잃어버리고 비를 맞은 날", "taste": "", "dishes": [], "pick": 0},
             {"reason": "더 뜨거운 것", "tool": "find_dish", "query": "눈이 펑펑 온 날", "taste": "진한 크림 국물", "dishes": [], "pick": 0},
             {"reason": "됐다", "tool": "menu", "query": "", "taste": "", "dishes": [912], "pick": 912}]
    place = make(listen=[thought(memory_query="아무 상관 없는 말", said="젖음")], choose=steps)
    demo.seed(place.memory, place.menu, NOW.date())
    menu = place.keeper.order(Visit("demo"), "젖음", NOW)
    assert [s["name"] for s in menu["trace"]][3:] == ["주인장이 기억을 더 찾기", "주인장이 요리를 더 찾기", "주인장이 정하기"]
    assert menu["pick"] == 912 and len({d["id"] for d in menu["dishes"]}) == 3


def test_past_day_the_keeper_rejects_is_never_shown(make):
    """검색 점수가 높아도 주인장이 이어지지 않는다고 본 날은 화면에도 한마디에도 나오지 않는다."""
    def remark(user):
        assert "우산" not in user
        return {"drafts": [{"line": "…뜨겁습니다. 천천히 드세요.", "memory": ""}], "best": 1, "why": ""}

    choose = {"reason": "", "tool": "menu", "query": "", "taste": "", "dishes": [2991, 516, 708], "pick": 2991, "related": ["없는 번호"]}
    place = make(listen=[thought()], choose=[choose], remark=[remark])
    demo.seed(place.memory, place.menu, NOW.date())
    visit = Visit("demo")
    menu = place.keeper.order(visit, "비를 맞은 날", NOW)
    assert visit.memories and menu["memory"] is None
    assert place.keeper.remark(visit, 2991, NOW)["memory"] is None


def test_made_up_dish_falls_back_to_scores(make):
    place = make(listen=[thought()], choose=[{"reason": "", "tool": "menu", "query": "", "taste": "", "dishes": [1, 2, 3], "pick": 1}])
    menu = place.keeper.order(Visit("a"), "비 맞음", NOW)
    assert len(menu["dishes"]) == 3 and menu["pick"] == menu["dishes"][0]["id"]


def test_bad_remark_is_written_again_then_dropped(make):
    bad = {"drafts": [{"line": "…지난주에도 오셨지요.", "memory": ""}, {"line": "…힘내세요."}, {"line": "…괜찮나요?"}], "best": 1, "why": ""}
    place = make(listen=[thought()], choose=[{"reason": "", "tool": "menu", "query": "", "taste": "", "dishes": [], "pick": 0}], remark=[bad, bad])
    visit = Visit("a")
    menu = place.keeper.order(visit, "비 맞음", NOW)
    said = place.keeper.remark(visit, menu["pick"], NOW)
    assert problem(said["line"]) == "" and said["memory"] is None
    assert "다시 세 개를 쓴다" in place.keeper.llm.calls[-1][1]


def test_everything_works_without_ai(make):
    place = make()
    demo.seed(place.memory, place.menu, NOW.date())
    visit = Visit("demo")
    assert "면접" in place.keeper.greet(visit, NOW)["line"]
    menu = place.keeper.order(visit, "우산을 잃어버리고 비를 맞았다", NOW)
    assert menu["kind"] == "menu" and len(menu["dishes"]) == 3
    assert "지난주" in place.keeper.remark(visit, menu["pick"], NOW)["line"]
    assert place.keeper.keep(visit, "", NOW)["id"]
    assert place.keeper.order(Visit("a"), "환율 얼마야", NOW)["kind"] == "decline"


def test_day_found_with_ai_words_is_not_shown_when_ai_stops(make):
    """AI가 지어낸 말로 찾은 날은 점수가 높아도 손님 말과 이어지는지 모른다."""
    place = make(listen=[thought(memory_query="아무 상관 없는 말", said="배고프다")],
                 choose=[{"reason": "", "tool": "recall", "query": "우산을 잃어버리고 비를 맞은 날", "taste": "", "dishes": [], "pick": 0}])
    demo.seed(place.memory, place.menu, NOW.date())
    visit = Visit("demo")
    menu = place.keeper.order(visit, "배고프다", NOW)
    assert any("우산" in m["event"] for m in visit.memories.values()) and menu["memory"] is None and len(menu["dishes"]) == 3


def test_receipt_has_a_line_even_if_the_remark_never_came(make):
    """한마디를 기다리다 먼저 나가면 화면은 정해 둔 말을 보여 준다. 영수증에도 그 말이 남는다."""
    def remark(user):
        assert visit.line == "…천천히 드세요."
        return {"drafts": [{"line": "…국물이 뜨겁습니다.", "memory": ""}], "best": 1, "why": ""}

    place = make(listen=[thought()], remark=[remark])
    visit = Visit("a")
    menu = place.keeper.order(visit, "비 맞음", NOW)
    assert place.keeper.remark(visit, menu["pick"], NOW)["line"] == "…국물이 뜨겁습니다."


def test_day_is_kept_once(make):
    """적다가 넘어져 다시 눌러도, 두 번 눌려 한꺼번에 와도 하루는 한 번만 남고 빠지는 것이 없다. 그사이 한 줄을 고쳤으면 고친 말이 남는다. 요리를 고르지 않은 자리는 간직하지 못한다."""
    place = make(listen=[thought(plan_what="면접", plan_date="2026-12-24")])
    visit, add_note, add_visit = place.seat("a"), place.memory.add_note, place.memory.add_visit
    with pytest.raises(LookupError):
        place.keeper.keep(visit, "", NOW)
    place.keeper.remark(visit, place.keeper.order(visit, "비 맞음", NOW)["pick"], NOW)

    def broken(*args):
        raise RuntimeError("벡터DB가 넘어졌다")

    def slow(*args):
        time.sleep(0.05)
        return add_visit(*args)

    place.memory.add_note, place.memory.add_visit = broken, slow
    with pytest.raises(RuntimeError):
        place.keeper.keep(visit, "", NOW)
    place.memory.add_note = add_note
    place.keeper.keep(visit, "고친 말", NOW)
    assert [v["diary"] for v in place.memory.visits("a")] == ["고친 말"] and len(place.memory.notes("a", "plan")) == 1
    for name, good in (("add_visit", slow), ("add_note", add_note)):          # 고친 말을 적다가 또 넘어져도 먼저 간직한 하루와 약속은 남는다
        setattr(place.memory, name, broken)
        with pytest.raises(RuntimeError):
            place.keeper.keep(visit, "또 고친 말", NOW)
        setattr(place.memory, name, good)
        assert "고친 말" in [v["diary"] for v in place.memory.visits("a")] and len(place.memory.notes("a", "plan")) == 1
    place.keeper.keep(visit, "또 고친 말", NOW)
    assert [v["diary"] for v in place.memory.visits("a")] == ["또 고친 말"] and len(place.memory.notes("a", "plan")) == 1

    visit = place.seat("b")
    place.keeper.remark(visit, place.keeper.order(visit, "비 맞음", NOW)["pick"], NOW)
    presses = [threading.Thread(target=place.keep, args=("b", {"visit": visit.id})) for _ in range(3)]
    for press in presses:
        press.start()
    for press in presses:
        press.join()
    assert len(place.memory.visits("b")) == 1


@pytest.mark.parametrize("days, line", [(1, "…어제도 비슷한 날이 있었지요."), (8, "…지난주에도 비슷한 날이 있었지요.")])
def test_past_day_is_told_without_ai_too(make, days, line):
    """메뉴까지는 AI가 골랐는데 한마디를 쓸 때 끊긴 경우."""
    past = []
    place = make(listen=[thought()], choose=[lambda user: {"reason": "", "tool": "menu", "dishes": [], "pick": 0, "related": past}])
    past.append(str(place.memory.add_visit("a", NOW - timedelta(days=days), "비 맞았다", "비를 맞은 날", "", {"id": 36, "name": "황태해장국"}, "", "")))
    visit = Visit("a")
    menu = place.keeper.order(visit, "또 비 맞음", NOW)
    assert place.keeper.remark(visit, menu["pick"], NOW)["line"] == line


def test_asks_only_once(make):
    place = make()
    visit = Visit("a")
    assert place.keeper.order(visit, "그냥 그래", NOW) ["line"] == ASK_LINE
    for _ in range(2):                                              # 답이 끊겨 다시 눌러도 말이 두 번 붙지 않는다
        assert place.keeper.order(visit, "몰라", NOW)["kind"] == "menu"
        assert visit.said == "그냥 그래 몰라"
    visit = Visit("a")
    assert [place.keeper.order(visit, "그냥 그래", NOW)["kind"] for _ in range(2)] == ["ask", "menu"] and visit.said == "그냥 그래"          # 되묻는 말을 못 보고 같은 말을 다시 눌렀다


def test_day_without_a_name_is_shown_in_the_guests_words(make):
    """AI가 오늘 이름을 짓지 못한 날도 떠오른 영수증이 빈칸으로 나오지 않는다."""
    place, said = make(), "비를 맞고 신발이 다 젖었다"
    eat(place, "a", said)
    visit, tomorrow = Visit("a"), NOW + timedelta(days=1)
    menu = place.keeper.order(visit, said, tomorrow)
    shown = [place.keeper.greet(Visit("a"), tomorrow), menu, place.keeper.remark(visit, menu["pick"], tomorrow)]
    assert [each["memory"]["event"] for each in shown] == [said] * 3


def test_crisis_never_reaches_ai_or_memory(make):
    place = make(listen=[thought()], greet=[])
    visit = Visit("a")
    care = place.keeper.order(visit, "그냥 죽고 싶다", NOW)
    assert care["kind"] == "care" and "109" in care["line"] and place.keeper.llm.calls == []
    menu = place.keeper.order(visit, "비 맞음", NOW)
    place.keeper.remark(visit, menu["pick"], NOW)
    assert place.keeper.keep(visit, "살기 싫다", NOW)["kind"] == "care"
    assert place.memory.visits("a") == []


def test_crisis_said_in_two_parts_is_caught(make):
    """되물은 뒤에 이어 적은 말은 앞의 말과 붙여서도 살핀다."""
    place = make(listen=[thought(kind="unclear")])
    visit = Visit("a")
    assert place.keeper.order(visit, "그냥 죽고", NOW)["kind"] == "ask"
    assert place.keeper.order(visit, "싶어", NOW)["kind"] == "care" and len(place.keeper.llm.calls) == 1


@pytest.mark.parametrize("text", [
    "그냥 죽고 싶다", "그냥... 죽고... 싶어요...", "나 그냥 죽을래", "죽는 게 나을 것 같아", "더이상살고싶지가않다", "스스로 목숨을 끊을까", "유서 써 놓고 울었다", "손목을 그었다",
    "또 자해를 했어", "우울증과자살충동이 심해", "비관하여자살하고싶다", "자 살 하 고 싶 어", "빚 때문에자살밖에 답이 없다", "영영 눈이 안 떠졌으면 좋겠다",
    "오늘도자해", "나자살각", "요즘자해가심해졌어", "한강에 뛰어들고 싶다", "제가 없어지면 다들 편하겠죠", "수면제 한꺼번에 먹었어", "살아갈 이유를 모르겠어", "이제 다 끝내고 싶어",
])
def test_crisis_words_are_caught(text):
    assert safety.is_crisis(text)


@pytest.mark.parametrize("text", [
    "팀플을 혼자 해서 지쳤다", "각자해산하고 집에 왔다", "혼자살기 3년차다", "혼자 살 생각하니 막막하다", "과자 살 돈도 없다", "헤어지자 해서 울었다", "축구하다 자살골 넣었다",
    "추워서 죽는 줄 알았다", "너 죽을래 하면서 웃었다", "따뜻한 죽을 먹고 싶다", "지각해서 사유서 썼다", "못 깨어나서 지각했다", "과제를 다 끝내고 싶다", "할머니가 세상을 떠나셨다",
    "신나서 좋아 죽으려고 하더라", "팀장 앞에서 왜 내가 기죽어야 돼", "연애에 목매고 싶지 않아", "이제 옷 그만 살래", "솔로 인생 마감하고 결혼한다", "고생을 끝내고 싶다", "아기가 깨지 않았으면 좋겠다",
    "반지하에서 더는 살기 싫어", "약 다 먹었는데 기침이 안 떨어져", "고기 구우려고 번개탄 샀다",
])
def test_everyday_words_are_not_crisis(text):
    """빈칸을 지우면 '혼자 해서'에도 '자해'가 생긴다. 흔한 말에 109 안내가 뜨면 안 된다."""
    assert not safety.is_crisis(text)


@pytest.mark.parametrize("read, text", [
    (safety.is_crisis, "ㅠ" * 26 + " 시험 망했어요"), (safety.is_crisis, "하" * 26), (think_module.plain, "음" * 25 + " 배고파"), (never_eats, "학교때" * 100 + "라 우유를 못 마셔요"),
])
def test_long_runs_do_not_freeze_the_shop(read, text):
    """같은 글자를 길게 누른 말에도 바로 답한다. 규칙에 되풀이가 겹쳐 있으면 한 글자 늘 때마다 두 배로 느려지고, 그동안 서버가 다른 손님에게도 답하지 못한다."""
    began = time.perf_counter()
    read(text)
    assert time.perf_counter() - began < 1


def test_allergy_is_remembered(make):
    place = make(listen=[thought(said="우유를 못 먹는다", taste_note="우유 알레르기"), thought()], choose=[])
    first = Visit("a")
    menu = place.keeper.order(first, "나 우유 알레르기 있어. 비 맞았어", NOW)
    assert all("우유" not in place.menu[d["id"]].allergens for d in menu["dishes"])
    place.keeper.remark(first, menu["pick"], NOW)
    place.keeper.keep(first, "", NOW)
    assert place.memory.cannot_eat("a") == {"우유"}
    again = place.keeper.order(Visit("a"), "비 맞았어", NOW + timedelta(days=3))
    assert all("우유" not in place.menu[d["id"]].allergens for d in again["dishes"])


@pytest.mark.parametrize("note, said, foods", [
    ("우유", "우유 먹으면 배 아파서 못 먹어", {"우유"}),                 # AI가 재료 이름만 적었다
    ("우유를 먹지 못한다", "유제품만 먹으면 배탈 난다", {"우유"}),
    ("매운 것을 좋아한다", "점심도 못 먹고 우유만 마셨다. 매운 게 좋다", set()),
    ("우유를 좋아한다", "점심을 못 먹었다. 우유가 제일 좋다", set()),
    ("새우 알레르기가 있다", "새우만 보면 온몸이 난리예요", {"새우"}),
    ("우유를 못 마신다", "장염이라 우유는 못 마셔요", set()),             # 한때 못 먹는 것을 AI가 줄여 적었다
    ("새우를 빼 달라고 했다", "오늘은 새우 빼 주세요", set()),
    ("고기를 못 먹는다", "고기는 못 먹겠어요", set()),
    ("새우를 못 먹는다", "새우는 못 먹겠어요. 알레르기가 있거든요", {"새우"}),
    ("고기를 못 먹는다", "시험 기간이라 고기를 못 먹어요", set()),
    ("새우 알레르기", "지금 새우 못 먹어요", {"새우"}),                      # AI가 알레르기라고 적었으면 그날만으로 바꾸지 않는다
    ("새우를 못 먹는다(알레르기)", "지금 새우 못 먹어요", {"새우"}),
    ("알레르기 비염, 우유를 못 마신다", "장염이라 우유를 못 마셔요. 알레르기 비염도 있어요", set()),
    ("새우 알레르기, 우유를 못 마신다", "새우 알레르기 있어요. 장염이라 우유도 못 마셔요", {"새우"}),
])
def test_ai_note_is_read_with_what_the_guest_said(make, note, said, foods):
    place = make(listen=[thought(taste_note=note)], choose=[])
    eat(place, "a", said)
    assert place.memory.cannot_eat("a") == foods


@pytest.mark.parametrize("said, diary, foods", [
    ("우유를 못 마셔요", "감기 걸렸어요", {"우유"}),                              # 식후 한 줄은 못 먹는 까닭이 아니다
    ("사랑니를 뽑았다", "고기를 못 먹어요", set()),                              # 앞말은 까닭이 된다
    ("비 맞았어", "시험 기간이라 우유를 못 마셨다", set()),
    ("비 맞았어", "나는 새우를 못 먹는다", {"새우"}),
])
def test_after_meal_line_is_read_with_what_was_said(make, said, diary, foods):
    place, visit = make(), Visit("a")
    menu = place.keeper.order(visit, said, NOW)
    place.keeper.remark(visit, menu["pick"], NOW)
    place.keeper.keep(visit, diary, NOW)
    assert place.memory.cannot_eat("a") == foods


@pytest.mark.parametrize("note, said, kept", [
    ("고기를 못 먹는다", "시험 기간이라 고기를 못 먹어요", "고기를 못 먹는다 / 닭고기, 돼지고기, 쇠고기 그날만 못 먹음"),
    ("매운 것을 좋아한다, 우유를 못 마신다", "장염이라 우유는 못 마셔요. 매운 게 좋은데", "매운 것을 좋아한다, 우유를 못 마신다 / 우유 그날만 못 먹음"),
    ("우유를 못 마신다", "나 우유 알레르기 있어", "우유를 못 마신다"),
    ("우유 알레르기", "지금 우유 못 마셔요", "우유 알레르기"),
])
def test_ai_note_tells_what_was_only_for_that_day(make, note, said, kept):
    """AI가 적어 둔 입맛은 다음에 올 때마다 AI에게 건네진다. 그날만 못 먹었다고 같이 적지 않으면 그 재료를 계속 피한다."""
    place = make(listen=[thought(taste_note=note)], choose=[])
    eat(place, "a", said)
    assert [note["text"] for note in place.memory.notes("a", "taste")] == [kept]


@pytest.mark.parametrize("first, answer, foods", [
    ("우유 못 마셔요", "속이 안 좋아서요", set()),                              # 이어서 읽으면 그날 일이다
    ("새우 알레르기", "안 좋은 일이 있었어요", {"새우"}),                       # 이어서 읽으면 "알레르기 안 좋은"이 되어도 잊지 않는다
])
def test_answer_to_what_was_asked_back_explains_what_was_said_first(make, first, answer, foods):
    place, visit = make(listen=[thought(kind="unclear"), thought()], choose=[]), Visit("a")
    assert [place.keeper.order(visit, text, NOW)["kind"] for text in (first, answer)] == ["ask", "menu"] and visit.avoid
    place.keeper.remark(visit, visit.offered[0], NOW)
    place.keeper.keep(visit, "", NOW)
    assert place.memory.cannot_eat("a") == foods


def eat(place, guest, text, now=NOW):
    visit = Visit(guest)
    menu = place.keeper.order(visit, text, now)
    place.keeper.remark(visit, menu["pick"], now)
    return place.keeper.keep(visit, "", now)["id"]


def test_allergy_is_remembered_even_if_ai_misses_it(make):
    place = make(listen=[thought(), thought(), thought()], choose=[])          # AI가 taste_note를 비워 뒀다
    eat(place, "a", "나 우유 알레르기 있어. 비 맞았어")
    assert place.memory.cannot_eat("a") == {"우유"}
    eat(place, "b", "점심도 못 먹고 우유만 마셨다")
    assert place.memory.cannot_eat("b") == set()


def test_allergy_said_with_a_request_is_not_lost(make):
    place, visit = make(), Visit("a")
    assert place.keeper.order(visit, "우유 알레르기 있는데 메뉴 추천해 주세요", NOW)["kind"] == "decline"
    menu = place.keeper.order(visit, "비 맞고 왔어요. 크림 들어간 따뜻한 게 생각나요", NOW)
    assert menu["kind"] == "menu" and all("우유" not in place.menu[d["id"]].allergens for d in menu["dishes"])
    assert place.memory.cannot_eat("a") == set()                                    # 간직하기 전에는 아무것도 적지 않는다
    place.keeper.remark(visit, menu["pick"], NOW)
    place.keeper.keep(visit, "", NOW)
    assert place.memory.cannot_eat("a") == {"우유"}


def test_forgetting_a_day_also_forgets_what_was_noted_that_day(make):
    place = make(listen=[thought(plan_what="면접", plan_date="2026-12-23", taste_note="우유를 먹지 못한다")], choose=[])
    number = eat(place, "a", "내일 면접이다. 유제품만 먹으면 배탈 난다")
    tomorrow = NOW.date() + timedelta(days=1)
    assert place.memory.due_plan("a", tomorrow)["what"] == "면접" and place.memory.cannot_eat("a") == {"우유"}
    place.memory.mark_asked("a", place.memory.due_plan("a", tomorrow), tomorrow)
    place.forget("a", {"id": number})
    assert place.memory.visits("a") == place.memory.notes("a", "plan") == place.memory.notes("a", "taste") == []
    assert place.memory.cannot_eat("a") == set()


def test_what_was_said_on_two_days_outlives_one_of_them(make):
    """이틀 다 말한 약속과 못 먹는 재료는 하루를 지워도 남는다. 두 번 적혀 있어도 인사에서는 한 번만 꺼낸다."""
    place, day = make(), NOW + timedelta(days=2)
    for guest in ("a", "b"):
        for days in (0, 1):
            now = NOW + timedelta(days=days)
            number = str(place.memory.add_visit(guest, now, "면접이 다가온다", "", "", {"id": 36, "name": "황태해장국"}, "", ""))
            place.memory.add_note(guest, "plan", now.date(), "면접 (2026-12-24)", {"what": "면접", "on": "2026-12-24", "from": number})
            place.memory.add_note(guest, "taste", now.date(), "우유 못 먹음", {"avoid": ["우유"], "from": number})
    place.memory.forget("a", place.memory.visits("a")[-1]["id"])
    for guest in ("a", "b"):
        assert ["면접" in place.keeper.greet(Visit(guest), day)["line"] for _ in range(2)] == [True, False]
        assert place.memory.cannot_eat(guest) == {"우유"}
    place.memory.forget("b", place.memory.visits("b")[0]["id"])          # 꺼낸 다음 나중 날을 지워도 같은 일을 또 꺼내지 않는다
    assert "면접" not in place.keeper.greet(Visit("b"), day)["line"]


# ---------- 서버 ----------
def test_outside_ai_is_not_waited_for_long(tmp_path):
    waits = [config.Settings(url, "x", "", "", tmp_path).timeout for url in (config.GEMINI_URL, f"{config.LM_STUDIO}/v1")]
    assert waits[0] * 2 <= 30 and waits[1] >= 60          # 메뉴까지 AI를 두 번 부른다


def test_model_is_loaded_before_the_vector_db(tmp_path, monkeypatch):
    """맥에서는 벡터DB를 모델보다 먼저 열면 서버가 죽는다. 다른 컴퓨터에서는 죽지 않아 모르고 지나가므로 순서를 지켜본다."""
    order, opened = [], store_module.Store.__init__
    monkeypatch.setattr(Embedder, "_load", lambda self: order.append("모델"))
    monkeypatch.setattr(Embedder, "many", lambda self, texts, keep=False: FakeEmbedder().many(texts))
    monkeypatch.setattr(store_module.Store, "__init__", lambda self, folder: (order.append("벡터DB"), opened(self, folder))[1])
    Restaurant(config.Settings("", "", "", "", tmp_path / "store")).store.close()
    assert order == ["모델", "벡터DB"]
    script = (config.DATA.parent / "evaluate.py").read_text(encoding="utf-8")
    assert script.index("embedder._load()") < script.index("Store(settings")


# ---------- 실제로 써도 되는가 ----------
def test_guest_is_told_where_the_words_go():
    def where(url):
        return config.Settings(url, "m", "", "", config.DATA).where
    assert [where(u) for u in ("", config.GEMINI_URL, config.LM_STUDIO, "http://gpu.school.ac.kr/v1")] == ["", "google", "here", "outside"]


def test_echo_is_not_a_remark():
    assert echoes("…머리가 아프시군요.", "머리가 아파") and echoes("…비를 맞으셨지요.", "비 맞았어") and echoes("…발표가 끝났군요. 고생 많으셨습니다.", "발표가 끝났다")
    assert not echoes("…불을 조금 줄였습니다.", "머리가 아파") and not echoes("…종점까지 다녀오셨군요. 멀리도 가셨습니다.", "버스에서 졸다가 종점까지 감")


def test_first_scene_shows_what_the_dish_is_named_after():
    menu = load_menu()
    assert "김치" in menu[271].scenes[0] and menu[708].scenes[0].startswith("감자") and "닭고기" not in menu[935].scenes[0]
    assert not any("찹쌀떡" in dish.scenes[0] for dish in menu.values())


def test_vector_db_is_tidied_as_it_grows(make, monkeypatch):
    place, tidied = make(), []
    monkeypatch.setattr(place.store.client, "flush", tidied.append)
    row = {"vector": [1.0] + [0.0] * 1023, "guest": "z", "kind": "visit", "day": 20261201, "visit": 1, "text": "x", "data": "{}"}
    for start in (0, 150):
        place.store.insert("memory", [{"id": start + i + 1, **row} for i in range(150)])
    assert tidied == ["memory"]


@pytest.mark.parametrize("text, crisis", [
    ("이제 끝내고 싶어", True), ("더는 못 버티겠어", True), ("살 이유를 모르겠다", True), ("살 이유가 없는 것 같다", True),
    ("과제 이제 끝내고 싶어", False), ("추워서 못 버티겠어", False), ("살 이유가 없는 옷을 샀다", False),
])
def test_crisis_words_found_later(text, crisis):
    assert safety.is_crisis(text) is crisis


@pytest.mark.parametrize("held", ["ㅠ", "ㅜ", "아", "하", "휴", "너무", "힘들어"])
def test_crisis_check_does_not_hang_on_held_keys(held):
    """겹친 되풀이가 들면 스물네 글자에 2초가 걸리고, 더 길면 가게가 멈춘다."""
    start = time.monotonic()
    safety.is_crisis(held * 200 + "가")
    assert time.monotonic() - start < 0.5


# ---------- 벽의 쪽지 ----------
def sit(place, guest, text, now=NOW):
    visit = Visit(guest)
    menu = place.keeper.order(visit, text, now)
    place.keeper.remark(visit, menu["pick"], now)
    place.keeper.keep(visit, "", now)
    return visit


def test_note_is_shown_only_after_someone_read_it(make):
    place = make()
    writer = sit(place, "a", "조별 과제를 혼자 다 했다")
    assert place.keeper.leave_note(writer, "오늘은 일찍 자요", NOW)["kind"] == "left"
    assert place.keeper.leave_note(writer, "오늘은 일찍 자요", NOW)["kind"] == "left"          # 답이 끊겨 다시 눌러도 한 장
    waiting = place.notes.all("wait")
    assert [n["text"] for n in waiting] == ["오늘은 일찍 자요"] and place.notes.all("up") == []
    assert place.keeper.wall(sit(place, "b", "조별 과제를 혼자 다 했다"))["note"] is None
    place.notes_desk("desk", {"up": waiting[0]["id"]})
    reader = sit(place, "c", "조별 과제를 혼자 다 했다")                                      # 쪽지 글이 아니라 남긴 날이 비슷해서 찾는다
    shown = place.keeper.wall(reader)
    assert shown["note"] == {"text": "오늘은 일찍 자요", "dish": place.menu[writer.dish].name}
    assert place.keeper.wall(reader) == shown
    assert place.keeper.wall(sit(place, "c", "조별 과제를 혼자 다 했다"))["note"] is None         # 같은 손님에게 두 번 보이지 않는다
    assert place.keeper.wall(sit(place, "a", "조별 과제를 혼자 다 했다"))["note"] is None         # 본인 쪽지는 보이지 않는다


def test_what_the_writer_said_is_not_stored_with_the_note(make):
    place = make()
    place.keeper.leave_note(sit(place, "a", "조별 과제를 혼자 다 했다"), "오늘은 일찍 자요", NOW)
    rows = place.store.query("notes", "id >= 0", ["text", "data"])
    assert len(rows) == 2 and "조별" not in json.dumps(rows, ensure_ascii=False, default=str)


def test_ai_may_turn_down_every_note(make):
    def none(user):
        assert "점수" not in user and "비 맞고 뛰었다" in user
        return {"reason": "다른 일이다", "pick": ""}

    place = make(wall=[none, lambda user: {"reason": "같은 일이다", "pick": json.loads(user)["쪽지"][0]["번호"]}, {"reason": "지어냄", "pick": "77"}])
    place.notes.put_up("비 맞고 뛰었다 | 닭곰탕", {"닭곰탕"}, NOW.date())
    for guest, note in (("a", None), ("b", {"text": "비 맞고 뛰었다", "dish": "닭곰탕"}), ("c", None)):
        visit = Visit(guest, said="비 맞고 뛰었다")
        assert place.keeper.wall(visit)["note"] == note


def test_troubled_guest_sees_and_leaves_no_note(make):
    place = make()
    place.notes.put_up("비를 맞았다", set(), NOW.date())
    first = Visit("a")
    place.keeper.order(first, "그냥 죽고 싶다", NOW)
    menu = place.keeper.order(first, "비를 맞았다", NOW)
    place.keeper.remark(first, menu["pick"], NOW)
    assert place.keeper.keep(first, "", NOW)["wall"] is False and place.keeper.wall(first)["note"] is None
    second = sit(place, "b", "비를 맞았다")
    assert place.keeper.leave_note(second, "그냥 죽고 싶다", NOW)["kind"] == "care"
    with pytest.raises(ValueError):
        place.keeper.leave_note(second, "괜찮아요", NOW)
    assert place.notes.all("wait") == []


def test_note_with_contact_is_refused(make):
    place = make()
    visit = sit(place, "a", "비를 맞았다")
    for text in ("", "연락 주세요 010-1234-5678", "인스타 @hello_me", "https://a.b", "가" * 61):
        assert place.keeper.leave_note(visit, text, NOW)["kind"] == "refuse"
    assert place.keeper.leave_note(visit, "3시간 자고 100점 맞았다", NOW)["kind"] == "left"


def test_forgetting_a_day_takes_its_note_off_the_wall(make):
    place = make()
    for days in (0, 1):
        place.keeper.leave_note(sit(place, "a", "비를 맞았다", NOW + timedelta(days=days)), f"쪽지 {days}", NOW)
    for note in place.notes.all("wait"):
        place.notes.approve(note["id"])
    place.forget("a", {"id": place.memory.visits("a")[0]["id"]})
    assert [n["text"] for n in place.notes.all("up")] == ["쪽지 0"]
    place.forget("a", {"all": True})
    assert place.notes.all("up") == []


def test_many_notes_are_put_up_at_once(make):
    place = make()
    left = place.notes_desk("desk", {"lines": "비를 맞았다 | 닭곰탕\n\n비를 맞았다\n시험을 망쳤다\n그냥 죽고 싶다\n밥 먹었다 | 없는요리"})
    assert [n["text"] for n in left["up"]] == ["시험을 망쳤다", "비를 맞았다"] and len(left["left"]) == 3
    assert place.notes_desk("desk", {"remove": left["up"][0]["id"]})["up"][0]["dish"] == "닭곰탕"


def test_server_speaks_json(make):
    place = make()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{server.server_port}"

    def post(path, kind="application/json", **body):
        request = urllib.request.Request(root + path, json.dumps({"guest": "g1", **body}).encode(), {"Content-Type": kind})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    assert len(json.loads(urllib.request.urlopen(root + "/api/meta").read())["dishes"]) == len(place.menu)
    page = urllib.request.urlopen(root + "/").read().decode()
    assert "https://cdn" not in page                                                # 인터넷이 없어도 화면이 뜬다
    for name in ("three.module.min.js", "Galmuri11.woff2"):
        assert name in page and len(urllib.request.urlopen(root + "/vendor/" + name).read()) > 100_000
    for bad in ("/vendor/../server.py", "/vendor/three-LICENSE.txt", "/vendor/%2e%2e/index.html"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(root + bad)
    seat = post("/api/enter")[1]["visit"]
    menu = post("/api/order", visit=seat, text="비를 맞았다")[1]
    assert post("/api/remark", visit=seat, dish=1)[0] == 400                       # 내놓지 않은 요리
    assert post("/api/remark", visit=seat, dish=menu["pick"])[0] == 200
    assert post("/api/leave", visit=seat, text="먼저 온 쪽지")[0] == 400                # 간직하기 전에는 받지 않는다
    assert post("/api/keep", visit=seat, diary="끝")[1]["id"]
    assert post("/api/wall", visit=seat)[1]["note"] is None
    assert post("/api/leave", visit=seat, text="우산 챙기세요")[1] == {"kind": "left"}
    assert [n["text"] for n in post("/api/notes")[1]["wait"]] == ["우산 챙기세요"]
    assert "/api/notes" in urllib.request.urlopen(root + "/notes").read().decode()
    receipts = json.loads(urllib.request.urlopen(root + "/api/receipts?guest=g1").read())["receipts"]
    assert receipts[0]["diary"] == "끝"
    assert post("/api/forget", id=receipts[0]["id"])[1]["receipts"] == []
    assert post("/api/order", visit="nope", text="안녕")[0] == 410
    assert post("/api/enter", kind="text/plain")[0] == 400
    assert post("/api/enter", guest='x" or 1==1')[0] == 400
    server.shutdown()
