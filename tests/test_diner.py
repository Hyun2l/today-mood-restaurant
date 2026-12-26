import json
import re
import threading
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import ThreadingHTTPServer

import pytest

import config
import demo
import dishes
import looks
import steps
import store as store_module
import think as think_module
from check import heard_problem, politely, problem, tidy
from dishes import allergens_said, load_menu, never_eats
from embed import Embedder
from fakes import FakeEmbedder, FakeLLM
from keeper import ASK_LINE, PLAIN_LINES, SERVES, Visit
from llm import LLM, LLMError, fit, pick_json
from recipe import goods, load_shots
from server import Restaurant, make_handler
from think import name_day
from words import ago, day_of, honored, josa, past_stem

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
        acts = dish.look["acts"]
        assert dish.when and all(dish.scenes) and 2 <= len(acts) <= 4 and len(dish.scenes) == len(acts) == len(dish.path), dish.name
        assert acts[-1]["do"] == "plate" and {act["do"] for act in acts} <= set(steps.NAMES), dish.name
        assert (len(dish.look["cut"]) == 2) == (acts[0]["do"] == "cut"), dish.name
        assert dish.look["soup"] or dish.look["vessel"] == "pan"                    # 냄비에는 늘 국물이 있다


def test_cooking_follows_the_recipe():
    menu = {dish.name: [act["do"] for act in dish.look["acts"]] for dish in load_menu().values()}
    assert set(menu) == set(steps.STEPS)                                            # 요리를 더하면 조리 순서도 적는다
    assert set(steps.FLOURED) | set(steps.POURED) | set(steps.PLATED) <= set(menu)
    for name, order in {"닭강정": "cut fry stir plate", "김치찌개": "cut stir boil plate", "제육볶음": "cut mix stir plate", "감자전": "cut blend grill plate", "치즈케이크": "cut mix bake plate",
                        "참치김밥": "cut stir roll plate", "고구마경단": "cut steam shape plate", "팥죽": "shape boil plate", "복숭아화채": "cut plate"}.items():
        assert menu[name] == order.split(), name
    for name, order in menu.items():                                                # 튀긴 것을 옮겨 붓는 장면 앞에는 튀기는 장면이 있다
        acts = next(dish for dish in load_menu().values() if dish.name == name).look["acts"] if "fry" in order else []
        for before, act in zip(acts, acts[1:]):
            assert before["do"] == "fry" or not any(food.startswith("tray") for food in act.get("add", [])), name


def cooked_pieces(acts: list[dict]) -> set[str]:
    """조리 장면에 나오는 모형 이름. 'beef~#aabbcc/.5*1.2>stewbeef@4' -> beef, stewbeef"""
    said = [food for act in acts for food in [*act.get("add", []), *(act.get("has") or []), act.get("food") or "", *(row[0] for row in act.get("on") or [])]]
    names = {re.match(r"[a-z_]*", part)[0] for food in said if food[:1] != "#" for part in food.split(">")}
    return names - {"", "tray"}


def food_pieces() -> set[str]:
    raw = (config.ROOT / "static/models/food.glb").read_bytes()
    return {node["name"] for node in json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])["nodes"]}


def test_every_piece_of_food_has_a_model():
    pieces = food_pieces()
    shown = {dish.name: (dish.look, dish.look["cut"], dish.look["acts"]) for dish in load_menu().values()}
    for kind in dishes.KINDS.values():                                              # 표에 한 줄만 적은 새 요리도 그릴 수 있어야 한다
        for fire in dishes.FIRES.values():
            for tint in dishes.TINTS:
                look = dishes.make_look("새 요리", kind, fire, tint, dishes.find_parts("소고기, 당근, 양파"))
                shown[f"새 요리 {kind} {fire} {tint}"] = (look, *steps.steps("새 요리", kind, fire, look))
                assert all(dishes.make_scenes(kind, *shown[f"새 요리 {kind} {fire} {tint}"][1:]))
    for name, (look, cut, acts) in shown.items():
        wanted = cooked_pieces(acts) | {row[0] for row in look["lay"]} | set(list(look["skin"] or [])[:1])
        missing = {n for n in wanted if n and n[0] != "#" and f"{n}_0" not in pieces}
        missing |= {n for n in cut if f"{n.removesuffix('_s')}_w" not in pieces}      # 도마에는 통째로 올라간다
        assert not missing, (name, missing)
        assert look["lay"] and all(len(row) == 10 for row in look["lay"]), name


def test_each_dish_is_eaten_with_the_right_tool():
    tools = {dish.name: dish.look["tool"] for dish in load_menu().values()}
    assert set(tools.values()) == {"spoon", "fork", "chopsticks"}
    for name, tool in {"닭강정": "fork", "크림파스타": "fork", "치즈리조또": "spoon", "김치찌개": "spoon", "해물칼국수": "chopsticks", "참치김밥": "chopsticks", "팥빙수": "spoon"}.items():
        assert tools[name] == tool, name


def test_looks_name_real_dishes():
    names = {dish.name for dish in load_menu().values()}
    assert set(looks.LOOKS) | set(looks.PANS) <= names                              # 요리 이름을 바꾸면 담는 법도 함께 고친다


def test_answer_sheet_names_real_dishes():
    names = {dish.name for dish in load_menu().values()}
    items = json.loads((config.DATA / "test_sentences.json").read_text(encoding="utf-8"))["items"]
    assert len(items) >= 60 and all(set(item.get("good", [])) <= names for item in items)


def test_allergens_come_from_ingredients():
    menu = load_menu()
    assert "우유" in menu[353].allergens and "달걀" in menu[943].allergens and "생선" in menu[873].allergens
    assert allergens_said("나 우유 알레르기 있어") == {"우유"}
    assert allergens_said("새우는 빼 주세요") == {"새우"}
    assert allergens_said("땅콩 알레르기 있어요") == {"땅콩"}          # 땅콩의 '콩'을 된장, 두부로 읽지 않는다
    assert allergens_said("우유 마셨다") == allergens_said("우유 알레르기는 없어요") == set()


@pytest.mark.parametrize("text, foods", [
    ("나 우유 알레르기 있어. 비 맞았어", {"우유"}),
    ("알레르기 때문에 새우는 못 먹어요", {"새우"}),
    ("우유, 계란, 땅콩, 새우 다 못 먹어요", {"우유", "달걀", "땅콩", "새우"}),
    ("돼지고기는 안 먹습니다", {"돼지고기"}),
    ("견과류 먹으면 알레르기 올라와", {"견과"}),
    ("게랑 새우 알레르기요", {"게", "새우"}),
    ("친구가 새우 못 먹는대서 파스타 먹었다", set()),
    ("점심도 못 먹고 우유만 마셨다", set()),
    ("계란 먹고 싶은데 못 먹었어", set()),
    ("닭 먹고 체해서 아무것도 못 먹어요", set()),
    ("우유 알레르기는 없어요", set()),
    ("오늘은 새우 빼 주세요", set()),
])
def test_only_clear_words_are_remembered_for_good(text, foods):
    assert never_eats(text) == foods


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


def test_demo_guest_is_built_once_even_when_asked_twice_at_once(make):
    place = make()
    askers = [threading.Thread(target=place.receipts, args=(demo.GUEST,)) for _ in range(4)]
    [t.start() for t in askers], [t.join() for t in askers]
    assert len(place.memory.visits(demo.GUEST)) == len(demo.VISITS)


def test_thrown_away_receipts_of_the_demo_guest_stay_away(make):
    place = make()
    for left in range(len(demo.VISITS) - 1, -1, -1):                       # 가장 오래된 것부터 끝까지 지운다
        place.forget(demo.GUEST, {"id": place.receipts(demo.GUEST)["receipts"][-1]["id"]})
        assert len(place.receipts(demo.GUEST)["receipts"]) == left
    place.forget(demo.GUEST, {"all": True})                                # '처음으로'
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

    seen, refuse = [], {"json_schema"}

    class Old(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            shape = body.get("response_format", {}).get("type", "없음")
            seen.append(shape)
            good = shape not in refuse
            data = json.dumps({"choices": [{"message": {"content": '{"line": "…오셨어요."}'}}]} if good else {}).encode()
            self.send_response(200 if good else 500)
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

        fresh = LLM(f"http://127.0.0.1:{server.server_port}", "x")
        refuse.update({"json_object", "없음"})
        with pytest.raises(LLMError):
            fresh.ask("a", "b", schema, "t")
        refuse.clear()
        seen.clear()
        fresh.ask("a", "b", schema, "t")
        assert seen == ["json_schema"]                          # 다 넘어졌다면 기억하지 않는다
    finally:
        server.shutdown()


# ---------- 흐름 ----------
def test_whole_evening(make):
    def choose(user):
        assert "우산을 잃어버리고" in user                        # 떠올린 지난날이 주인장에게 간다
        assert "춥고 지쳤을 것이다" in user                        # 추론한 속뜻도 간다
        number = next(m["번호"] for m in json.loads(user)["지난날"] if "우산" in m["있었던 일"])
        return {"reason": "몸이 식었다", "tool": "menu", "query": "", "taste": "", "dishes": [2991, 516, 708], "pick": 2991, "related": [number]}

    def remark(user):
        number = json.loads(user)["지난날"][0]["번호"]
        return {"drafts": [{"line": "…뜨겁습니다. 천천히 드세요.", "memory": ""}, {"line": "…힘내세요.", "memory": ""}, {"line": "…지난주에도 우산이 없으셨지요.", "memory": number}], "best": 3, "why": "알아봐 준다", "mood": "지친 날"}

    place = make(greet=[{"line": "…면접이 오늘이라 하셨지요. 앉으세요."}], listen=[thought()], choose=[choose], remark=[remark])
    demo.seed(place.memory, place.menu, NOW.date())
    visit = Visit("demo")
    hello = place.keeper.greet(visit, NOW)
    assert hello["welcome"] == "…또 오셨네요. 앉으세요."
    assert hello["line"] == "…면접이 오늘이라 하셨지요. 지금은 기분이 어떠신가요."       # 앉으라는 말은 맞이할 때 이미 했다
    assert place.memory.due_plan("demo", NOW.date()) is None       # 같은 일을 두 번 꺼내지 않는다
    menu = place.keeper.order(visit, "또 비 맞았어", NOW)
    assert menu["kind"] == "menu" and menu["pick"] == 2991 and len(menu["dishes"]) == 3
    assert [s["name"] for s in menu["trace"]] == ["속뜻 풀기", "지난날 떠올리기", "요리 찾기", "주인장이 정하기"]
    said = place.keeper.remark(visit, 2991, NOW)
    assert said["line"].startswith("…지난주에도 우산이 없으셨지요. ") and said["title"] == "또 비 맞은 날의 닭곰탕" and said["memory"]["ago"] == "지난주"
    kept = place.keeper.keep(visit, "양말은 괜찮았다", NOW)
    assert kept["id"] and place.memory.visits("demo")[0]["diary"] == "양말은 괜찮았다"
    assert place.keeper.keep(visit, "두 번", NOW)["id"] is None
    tomorrow = place.memory.recall("demo", ["비 맞은 날"], NOW.date() + timedelta(days=1))
    assert any(h["ago"] == "어제" for h in tomorrow)                # 오늘 쌓은 것이 내일 떠오른다


def test_next_day_the_keeper_brings_it_up(make):
    """'내일 발표라 떨린다'를 간직하고 하루 뒤에 들어오면 주인장이 먼저 그 일을 꺼낸다."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    place = make(listen=[thought(said="내일 발표라 떨린다", event="발표를 앞둔 날", plan_what="발표", plan_date=tomorrow)])
    seat = place.enter("a", {})
    assert seat["line"] == "…어서 오세요." and seat["welcome"] == ""      # 처음 온 손님에게는 이 한마디뿐이다
    menu = place.order("a", {"visit": seat["visit"], "text": "내일 발표라 떨린다"})
    place.remark("a", {"visit": seat["visit"], "dish": menu["pick"]})
    place.keep("a", {"visit": seat["visit"], "diary": ""})
    again = place.enter("a", {"later": 1})
    assert again["welcome"] == "…또 오셨네요. 앉으세요." and again["line"] == "…발표, 오늘이라 하셨지요. 지금은 기분이 어떠신가요."
    assert place.enter("a", {"later": 1})["line"] == "…어제는 발표를 앞둔 날이라 하셨지요. 오늘은 기분이 어떠신가요."     # 발표가 오늘이라는 말은 한 번만 꺼낸다


def test_greeting_remembers_then_asks(make):
    """맞이하는 말 다음에 지난 일을 꺼내고 오늘 기분을 묻는다. 지난 일을 빠뜨린 말은 다시 쓰게 한다."""
    place = make(listen=[thought(said="시험을 망쳤다", event="시험 망친 날")], greet=[{"line": "…또 오셨군요. 앉으세요."}, {"line": "…어제는 시험을 망치셨다 하셨지요. 편히 앉으세요."},
                                                                              {"line": "…시험 망친 날이라 하셨지요."}, {"line": "…시험을 망치셨지요."}])
    seat = place.enter("a", {})
    menu = place.order("a", {"visit": seat["visit"], "text": "시험을 망쳤다"})
    place.remark("a", {"visit": seat["visit"], "dish": menu["pick"]})
    place.keep("a", {"visit": seat["visit"], "diary": ""})
    again = place.enter("a", {"later": 1})
    assert again["line"] == "…어제는 시험을 망치셨다 하셨지요. 오늘은 기분이 어떠신가요." and again["memory"]["ago"] == "어제"
    assert [s["check"] for s in again["trace"] if s["name"] == "먼저 말 걸기"] == ["지난 일을 꺼내지 않았다", "통과"]
    late = place.enter("a", {"later": 20})                                # AI가 두 번 다 언제 일인지 빠뜨리면 적어 둔 일로 만든다
    assert late["welcome"] == "…오랜만에 오셨네요. 앉으세요." and late["line"] == "…2주 전에는 시험을 망친 날이라 하셨지요. 오늘은 기분이 어떠신가요."


def test_every_dish_has_a_thought_before_the_first_bite():
    """먹기 전에 손님이 요리를 보고 하는 생각. 화면에 김이 오르는 요리에만 김이 난다고 한다."""
    menu = {d.name: d.public() for d in load_menu().values()}
    assert menu["호박죽"]["sight"] == "따뜻해 보이는 호박죽이다.. 김이 난다.."
    assert menu["고구마라떼"]["sight"].startswith("따뜻해 보이는 고구마라떼다..")
    for dish in menu.values():
        sight = dish["sight"]
        assert dish["name"] in sight and sight.endswith("..") and len(sight) <= 40, sight
        assert ("김이 난다" in sight) == dish["look"]["hot"], sight
        assert not ("차갑" in dish["bite"] and ("따뜻" in sight or "뜨거" in sight)), sight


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


def test_asks_only_once(make):
    place = make()
    visit = Visit("a")
    assert place.keeper.order(visit, "그냥 그래", NOW) ["line"] == ASK_LINE
    assert place.keeper.order(visit, "몰라", NOW)["kind"] == "menu"
    assert visit.said == "그냥 그래 몰라"


def test_crisis_never_reaches_ai_or_memory(make):
    place = make(listen=[thought()], greet=[])
    visit = Visit("a")
    care = place.keeper.order(visit, "그냥 죽고 싶다", NOW)
    assert care["kind"] == "care" and "109" in care["line"] and place.keeper.llm.calls == []
    menu = place.keeper.order(visit, "비 맞음", NOW)
    place.keeper.remark(visit, menu["pick"], NOW)
    assert place.keeper.keep(visit, "살기 싫다", NOW)["kind"] == "care"
    assert place.memory.visits("a") == []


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
])
def test_ai_note_is_read_with_what_the_guest_said(make, note, said, foods):
    place = make(listen=[thought(taste_note=note)], choose=[])
    eat(place, "a", said)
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


def test_forgetting_a_day_also_forgets_what_was_noted_that_day(make):
    place = make(listen=[thought(plan_what="면접", plan_date="2026-12-23", taste_note="우유를 먹지 못한다")], choose=[])
    number = eat(place, "a", "내일 면접이다. 유제품만 먹으면 배탈 난다")
    tomorrow = NOW.date() + timedelta(days=1)
    assert place.memory.due_plan("a", tomorrow)["what"] == "면접" and place.memory.cannot_eat("a") == {"우유"}
    place.memory.mark_asked("a", place.memory.due_plan("a", tomorrow), tomorrow)
    place.forget("a", {"id": number})
    assert place.memory.visits("a") == place.memory.notes("a", "plan") == place.memory.notes("a", "taste") == []
    assert place.memory.cannot_eat("a") == set()


# ---------- 서버 ----------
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
    for name in ("vendor/GLTFLoader.js", "vendor/BufferGeometryUtils.js", "cooking.js"):   # 블렌더 모델을 읽는 것, 조리 동작
        assert urllib.request.urlopen(root + "/" + name).headers["Content-Type"].startswith("text/javascript")
    models = re.findall(r"await (?:glb\(|loose\(\w+,)'(\w+)'", page) + re.findall(r"models/(\w+)\.glb", page)
    assert "food" in models and "glb(LOOK," in page
    for name in models + [f"guest_{n}" for n in range(1, 9)]:                 # 화면이 부르는 모델은 모두 있어야 한다
        with urllib.request.urlopen(f"{root}/models/{name}.glb") as answer:
            assert answer.headers["Content-Type"] == "model/gltf-binary" and answer.read(4) == b"glTF"
    for bad in ("/vendor/../server.py", "/vendor/three-LICENSE.txt", "/vendor/%2e%2e/index.html", "/models/../server.py", "/models/none.glb"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(root + bad)
    back = json.loads(urllib.request.urlopen(root + "/api/recipe?dish=673").read())
    assert back["name"] == "닭죽" and back["goods"][0]["items"][0] == ["찬밥", "60g"] and back["steps"][2]["shots"] == [[2, 1]]
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(root + "/api/recipe?dish=1")
    seat = post("/api/enter")[1]["visit"]
    menu = post("/api/order", visit=seat, text="비를 맞았다")[1]
    assert post("/api/remark", visit=seat, dish=1)[0] == 400                       # 내놓지 않은 요리
    assert post("/api/remark", visit=seat, dish=menu["pick"])[0] == 200
    assert post("/api/keep", visit=seat, diary="끝")[1]["id"]
    receipts = json.loads(urllib.request.urlopen(root + "/api/receipts?guest=g1").read())["receipts"]
    assert receipts[0]["diary"] == "끝"
    assert post("/api/forget", id=receipts[0]["id"])[1]["receipts"] == []
    assert post("/api/order", visit="nope", text="안녕")[0] == 410
    assert post("/api/enter", kind="text/plain")[0] == 400
    assert post("/api/enter", guest='x" or 1==1')[0] == 400
    server.shutdown()


# ---------- 영수증 뒷면의 레시피 ----------
def test_recipe_says_what_the_ministry_wrote():
    raw = {doc["rcp_seq"]: doc for doc in json.loads((dishes.DATA / "recipes.json").read_text(encoding="utf-8"))}
    letters = lambda text: re.sub(r"소스소개|재료|[^가-힣0-9]", "", text)          # 구역 이름과 기호만 빼고 견준다
    for dish in load_menu().values():
        said = "".join(group["head"] + "".join(map("".join, group["items"])) for group in dish.recipe["goods"])
        assert sorted(letters(said)) == sorted(letters(raw[dish.id]["ingredients"])), dish.name
        assert [step["text"] for step in dish.recipe["steps"]] == raw[dish.id]["steps"], dish.name


def test_goods_are_cut_into_names_and_amounts():
    assert goods("재료 닭고기(가슴살, 30g), 물 1컵 양념장 간장(5g)") == [
        {"head": "", "items": [["닭고기(가슴살)", "30g"], ["물", "1컵"]]}, {"head": "양념장", "items": [["간장", "5g"]]}]


def test_stills_point_at_scenes_that_exist():
    menu, shots = {dish.name: dish for dish in load_menu().values()}, load_shots()
    assert shots and set(shots) <= set(menu)                             # 적지 않은 요리는 글만 나온다
    for name, lines in shots.items():
        acts = menu[name].look["acts"]
        for line, picks in lines.items():
            assert 1 <= line <= len(menu[name].recipe["steps"]), name
            for scene, moment in picks:
                assert 1 <= scene <= len(acts), name
                act = acts[scene - 1]
                most = {"cut": 2, "plate": 2, "grill": 2, "fry": 2, "bake": 3, "steam": 3, "shape": 1, "pin": 2, "roll": 2}.get(
                    act["do"], bool(act.get("jug")) + len(act.get("add") or []) + 1 + bool(act.get("top")))
                assert 1 <= moment <= most, f"{name} {line}={scene}-{moment}"


# ---------- 손님 말 그대로 ----------
def test_words_are_bent_the_right_way():
    pairs = {"떨어졌": ("떨어진", "떨어지셨"), "받았": ("받은", "받으셨"), "했": ("한", "하셨"), "만들었": ("만든", "만드셨"), "싸웠": ("싸운", "싸우셨"), "썼": ("쓴", "쓰셨"), "만났": ("만난", "만나셨"),
             "보냈": ("보낸", "보내셨"), "건넜": ("건넌", "건너셨"), "차였": ("차인", "차이셨"), "봤": ("본", "보셨"), "아팠": ("아픈", "아프셨"), "몰랐": ("모른", "모르셨"), "없었": ("없던", "없으셨"), "망쳤": ("망친", "망치셨")}
    assert {word: (day_of(past_stem(word)), honored(past_stem(word))) for word in pairs} == pairs
    assert past_stem("들었") == ""                                    # 듣다와 들다를 가릴 수 없으면 손대지 않는다


@pytest.mark.parametrize("said, event, name", [
    ("시험을 망친 것 같아서 하루 종일 기운이 없었다", "시험 놓친 날", "하루 종일 기운이 없던 날"),      # 비슷한 다른 말로 바꾸면 쓰지 않는다
    ("시험을 망쳤다", "시험 놓친 날", "시험을 망친 날"),
    ("교수님한테 혼났다", "교수님 혼난 날", "교수님한테 혼난 날"),                                 # 조사가 빠지면 혼난 사람이 바뀐다
    ("강아지가 무지개다리를 건넜다", "애완동물 잃음 날", "강아지가 무지개다리를 건넌 날"),
    ("강아지가 무지개다리를 건넜다", "무지개다리를 건넌 날", "강아지가 무지개다리를 건넌 날"),
    ("할머니가 입원하셨다", "할머니 입원을 앞둔 날", "할머니가 입원하신 날"),
    ("오늘 아무것도 안 하고 누워만 있었다", "누워 지내는 날", "누워만 있던 날"),
    ("내일 발표라 떨린다", "발표를 앞둔 날", "발표를 앞둔 날"),
    ("친구가 생일 선물을 줬다", "선물 받은 날", "선물을 받은 날"),
])
def test_day_is_named_in_the_guests_own_words(said, event, name):
    assert name_day(FakeLLM(), event, said) == name


def test_name_is_asked_again_only_when_it_cannot_be_made():
    llm = FakeLLM(name=[{"event": "비를 맞은 날"}])
    assert name_day(llm, "우산 없는 날", "비 맞음") == "비를 맞은 날" and "우산" in llm.calls[0][1]
    assert name_day(FakeLLM(), "호칭을 들은 날", "딸이 처음으로 엄마라고 불렀다") == ""             # "부른 날"로 토막 내지 않는다
    assert name_day(FakeLLM(name=[{"event": "울적한 날"}]), "우산 없는 날", "비 맞음") == ""


@pytest.mark.parametrize("line, said, good", [
    ("…시험을 망치셨군요.", "시험을 망친 것 같아서 기운이 없었다", True),
    ("…시험은 다시 보는 일이지요.", "시험을 망쳤다", False),
    ("…가족과 크리스마스를 보내셨군요.", "즐거운 크리스마스를 보냈다", False),                      # 듣지 않은 사정
    ("…시험을 망친 것 같군요.", "시험을 망친 것 같다", False),                                 # 넘겨짚는 말
    ("…친구가 선물을 주셨군요.", "친구가 생일 선물을 줬다", False),                              # 손님이 아닌 이를 높인 말
    ("…친구가 선물을 줬군요.", "친구가 생일 선물을 줬다", True),
    ("…아무것도 안 하셨군요.", "아무것도 안 하고 누워만 있었다", False),                          # 나무라는 말
    ("…보일러가 고장 났군요.", "자취방 보일러가 고장 났다", True),
    ("…호박죽은 따뜻합니다.", "시험을 망쳤다", False),
    ("…무지개다리를 건너셨군요.", "강아지가 무지개다리를 건넜다", False),                        # 누구의 일인지 빠지면 뜻이 뒤집힌다
    ("…강아지가 무지개다리를 건넜군요.", "강아지가 무지개다리를 건넜다", True),
    ("…입원하셨군요.", "할머니가 입원하셨다", False),
    ("…선물을 받으셨군요.", "친구가 생일 선물을 줬다", True),
    ("…경기에서 이기셨군요.", "내가 경기에서 이겼다", True),
])
def test_bear_says_back_only_what_it_heard(line, said, good):
    assert (heard_problem(line, None, said) == "") is good


def test_common_slips_in_politeness_are_mended():
    for line, said, mended in [("…눈사람 만들셨군요.", "눈사람 만들었다", "…눈사람 만드셨군요."), ("…면접에서 떨어졌군요.", "면접에서 떨어졌다", "…면접에서 떨어지셨군요."),
                               ("…내일 발표라 떨리셨군요.", "내일 발표라 떨린다", "…내일 발표라 떨리시는군요."), ("…내일 발표라 떨리는군요.", "내일 발표라 떨린다", "…내일 발표라 떨리시는군요."),
                               ("…감기 걸리셨군요.", "감기 걸려서 목이 아프다", "…감기 걸리셨군요."), ("…보일러 고장 났군요.", "자취방 보일러가 고장 났다", "…보일러 고장 났군요."),
                               ("…모레 동생이 군대에 가는군요.", "모레 동생 군대 간다", "…모레 동생이 군대에 가는군요.")]:
        assert politely(line, said) == mended and heard_problem(mended, None, said) == ""


def test_what_the_bear_serves_fits_the_day(make):
    for mood, said, heard in [("기쁜 날", "첫 월급 받았다", "…첫 월급을 받으셨군요."), ("슬픈 날", "면접에서 떨어졌다", "…면접에서 떨어지셨군요.")]:
        place = make(remark=[{"drafts": [{"line": heard, "memory": ""}], "best": 1, "why": "", "mood": mood}])
        visit = Visit("a", said=said, thought=thought(event=""), related=[])
        line = place.keeper.remark(visit, 2991, NOW)["line"]
        assert line.startswith(heard + " ") and problem(line) == ""
        serve = line.removeprefix(heard + " ")
        assert serve in SERVES[mood] or mood == "기쁜 날" and "…" + serve in PLAIN_LINES["bowl"]
    assert all(len("…" + line) <= 20 and problem("…" + line) == "" for lines in SERVES.values() for line in lines)
