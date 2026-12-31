"""기억된 입맛·알레르기 조회/개별 해제 API 및 같은 예정 중복 인사 방지 테스트."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import ThreadingHTTPServer

import pytest

import config
import demo
from fakes import FakeEmbedder, FakeLLM
from keeper import Visit
from server import Restaurant, make_handler

NOW = datetime(2026, 12, 22, 19, 30)


def thought(**change):
    base = {
        "said": "비를 맞았다",
        "guess": "춥고 지쳤을 것이다",
        "need": "몸을 덥히기",
        "memory_query": "비를 맞은 날",
        "when_query": "비가 와서 추운 날",
        "day_query": "몸이 젖어 추운 날",
        "taste_query": "뜨거운 국물",
        "event": "비를 맞은 날",
        "feeling": "지침",
        "kind": "day",
        "plan_what": "",
        "plan_date": "",
        "taste_note": "",
    }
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


def eat(place: Restaurant, guest: str, text: str, now: datetime = NOW) -> str:
    visit = Visit(guest)
    menu = place.keeper.order(visit, text, now)
    place.keeper.remark(visit, menu["pick"], now)
    return place.keeper.keep(visit, "", now)["id"]


# ---------- Memory.tastes() ----------
def test_tastes_returns_contract_shape_labels_and_guest_isolation(make):
    place = make()
    mem = place.memory
    d1, d2, d3 = date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 22)

    assert mem.tastes("alice") == []

    id_shrimp = mem.add_note("alice", "taste", d1, "새우 알레르기", {"avoid": ["새우"], "from": "1001"})
    id_spicy = mem.add_note("alice", "taste", d1, "매운 음식 못 먹음", {"avoid": ["매운 것"], "from": "1002"})
    id_multi = mem.add_note("alice", "taste", d2, "우유랑 땅콩 못 먹음", {"avoid": ["우유", "땅콩"], "from": "1003"})
    id_pref = mem.add_note("alice", "taste", d3, "따뜻하고 담백한 국물을 좋아한다", {"avoid": [], "from": "1004"})
    id_long = mem.add_note("alice", "taste", d3, "아주 긴 입맛 메모가 들어왔을 때는 화면 태그가 너무 길어지지 않도록 간결히 줄인다", {"avoid": []})
    mem.add_note("bob", "taste", d3, "복숭아 알레르기", {"avoid": ["복숭아"], "from": "2001"})

    alice_tastes = mem.tastes("alice")
    bob_tastes = mem.tastes("bob")

    expected_keys = {"id", "label", "note", "avoid", "day", "visit"}
    assert len(alice_tastes) == 5
    for item in alice_tastes:
        assert set(item.keys()) == expected_keys
        assert isinstance(item["id"], int)
        assert isinstance(item["label"], str) and item["label"]
        assert isinstance(item["note"], str)
        assert isinstance(item["avoid"], list)
        assert isinstance(item["day"], str) and len(item["day"]) == 10
        assert isinstance(item["visit"], str)

    # 최신순 정렬 확인 (d3의 id_long, id_pref → d2의 id_multi → d1의 id_spicy, id_shrimp)
    assert [item["id"] for item in alice_tastes] == [id_long, id_pref, id_multi, id_spicy, id_shrimp]

    by_id = {item["id"]: item for item in alice_tastes}
    assert by_id[id_shrimp]["label"] == "새우" and by_id[id_shrimp]["visit"] == "1001" and by_id[id_shrimp]["day"] == "2026-12-20"
    assert by_id[id_spicy]["label"] == "매운 것"
    assert by_id[id_multi]["label"] == "우유 · 땅콩" and by_id[id_multi]["avoid"] == ["우유", "땅콩"]
    assert by_id[id_pref]["label"] == "따뜻하고 담백한 국물을 좋아한다" and by_id[id_pref]["avoid"] == []
    assert by_id[id_long]["label"].endswith("…") and len(by_id[id_long]["label"]) <= 28 and by_id[id_long]["visit"] == ""

    # 손님 격리 확인
    assert [item["label"] for item in bob_tastes] == ["복숭아"]
    assert all(item["label"] != "복숭아" for item in alice_tastes)


def test_tastes_deduplicates_same_avoid_and_single_forget_clears_all_copies(make):
    """같은 avoid 조합이 여러 날에 중복 저장돼 있어도 대표 1건으로 보이고, 한 번 삭제하면 모두 지워진다."""
    place = make()
    mem = place.memory

    mem.add_note("alice", "taste", date(2026, 12, 20), "새우 못 먹음", {"avoid": ["새우"], "from": "10"})
    latest_shrimp = mem.add_note("alice", "taste", date(2026, 12, 22), "새우 알레르기", {"avoid": ["새우"], "from": "20"})
    mem.add_note("alice", "taste", date(2026, 12, 20), "우유 땅콩 못 먹음", {"avoid": ["우유", "땅콩"], "from": "11"})
    latest_pair = mem.add_note("alice", "taste", date(2026, 12, 21), "땅콩 우유 알레르기", {"avoid": ["땅콩", "우유"], "from": "21"})
    id_peach = mem.add_note("alice", "taste", date(2026, 12, 21), "복숭아 알레르기", {"avoid": ["복숭아"], "from": "22"})

    tastes = mem.tastes("alice")
    assert [item["id"] for item in tastes] == [latest_shrimp, id_peach, latest_pair]

    # 새우 한 번 삭제 → 이전 날 중복 행까지 깔끔히 제거
    assert mem.forget_taste("alice", latest_shrimp) is True
    assert "새우" not in mem.cannot_eat("alice")
    assert [item["id"] for item in mem.tastes("alice")] == [id_peach, latest_pair]

    # 순서만 다른 ["우유", "땅콩"] / ["땅콩", "우유"]도 한 번에 제거
    assert mem.forget_taste("alice", latest_pair) is True
    assert mem.cannot_eat("alice") == {"복숭아"}
    assert [item["id"] for item in mem.tastes("alice")] == [id_peach]


# ---------- Memory.forget_taste() ----------
def test_forget_taste_removes_from_cannot_eat_and_blocks_other_guest_or_kinds(make):
    place = make()
    mem = place.memory

    visit_id = mem.add_visit("alice", NOW, "비를 맞았다", "비를 맞은 날", "지침", {"id": 2991, "name": "닭곰탕"}, "…따뜻합니다.", "")
    plan_id = mem.add_note("alice", "plan", NOW.date(), "면접 (2026-12-23)", {"what": "면접", "on": "2026-12-23", "from": str(visit_id)})
    made_id = mem.add_note("alice", "made", NOW.date(), "생성 기록", {})
    taste_id = mem.add_note("alice", "taste", NOW.date(), "새우 알레르기", {"avoid": ["새우"], "from": str(visit_id)})
    bob_taste_id = mem.add_note("bob", "taste", NOW.date(), "우유 알레르기", {"avoid": ["우유"]})

    assert mem.cannot_eat("alice") == {"새우"}

    # 다른 손님의 taste 삭제 불가
    assert mem.forget_taste("bob", taste_id) is False
    assert mem.forget_taste("alice", bob_taste_id) is False
    assert mem.cannot_eat("alice") == {"새우"}
    assert mem.cannot_eat("bob") == {"우유"}

    # visit / plan / made 기록 삭제 불가
    assert mem.forget_taste("alice", visit_id) is False
    assert mem.forget_taste("alice", plan_id) is False
    assert mem.forget_taste("alice", made_id) is False
    assert len(mem.visits("alice")) == 1
    assert len(mem.notes("alice", "plan")) == 1
    assert len(mem.notes("alice", "made")) == 1

    # 존재하지 않는 번호·잘못된 타입은 False
    assert mem.forget_taste("alice", 999999999) is False
    assert mem.forget_taste("alice", True) is False  # type: ignore[arg-type]

    # 본인 taste 정상 삭제 → cannot_eat 즉시 반영, 영수증·예정은 보존
    assert mem.forget_taste("alice", taste_id) is True
    assert mem.tastes("alice") == []
    assert mem.cannot_eat("alice") == set()
    assert len(mem.visits("alice")) == 1
    assert len(mem.notes("alice", "plan")) == 1
    assert mem.forget_taste("alice", taste_id) is False


def test_forget_taste_clears_cannot_eat_even_when_visit_said_mentions_allergy(make):
    """영수증 원문(visit.said)에 알레르기가 적혀 있어도 입맛 해제 시 cannot_eat에서 즉시 빠지고, 이후 새 방문에서는 다시 기억된다."""
    place = make(listen=[thought(said="우유를 못 먹는다", taste_note="우유 알레르기"), thought()], choose=[])
    eat(place, "alice", "나 우유 알레르기 있어. 비 맞았어", NOW)

    tastes = place.memory.tastes("alice")
    assert len(tastes) == 1 and tastes[0]["label"] == "우유"
    assert place.memory.cannot_eat("alice") == {"우유"}

    assert place.memory.forget_taste("alice", tastes[0]["id"]) is True
    assert place.memory.tastes("alice") == []
    assert place.memory.cannot_eat("alice") == set()
    assert len(place.memory.visits("alice")) == 1  # 영수증 자체는 유지된다

    # 이후 새 방문에서 taste_note=""로 다시 말해도 cannot_eat과 tastes 모두에 다시 기억된다
    eat(place, "alice", "다시 우유 알레르기 생겼어. 비 맞았어", NOW + timedelta(days=2))
    assert place.memory.cannot_eat("alice") == {"우유"}
    relearned = place.memory.tastes("alice")
    assert [item["label"] for item in relearned] == ["우유"]
    assert place.memory.forget_taste("alice", relearned[0]["id"]) is True
    assert place.memory.tastes("alice") == [] and place.memory.cannot_eat("alice") == set()


# ---------- HTTP API 통합 (/api/receipts, /api/forget-taste, demo) ----------
def test_http_receipts_includes_tastes_and_forget_taste_endpoints(make):
    place = make()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{server.server_port}"

    def get(path: str):
        with urllib.request.urlopen(root + path) as resp:
            return resp.status, json.loads(resp.read())

    def post(path: str, payload: dict, content_type: str = "application/json"):
        req = urllib.request.Request(root + path, json.dumps(payload).encode("utf-8"), {"Content-Type": content_type})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    try:
        v1 = place.memory.add_visit("g1", NOW, "비를 맞았다", "비를 맞은 날", "지침", {"id": 2991, "name": "닭곰탕"}, "…따뜻합니다.", "따뜻했다")
        t1 = place.memory.add_note("g1", "taste", NOW.date(), "새우 알레르기", {"avoid": ["새우"], "from": str(v1)})
        t2 = place.memory.add_note("g1", "taste", NOW.date(), "땅콩 못 먹음", {"avoid": ["땅콩"], "from": str(v1)})
        t_other = place.memory.add_note("g2", "taste", NOW.date(), "우유 알레르기", {"avoid": ["우유"]})

        # GET /api/receipts에 기존 receipts와 함께 tastes 포함
        status, data = get("/api/receipts?guest=g1")
        assert status == 200
        assert len(data["receipts"]) == 1 and data["receipts"][0]["diary"] == "따뜻했다"
        assert [item["id"] for item in data["tastes"]] == [t2, t1]
        assert [item["label"] for item in data["tastes"]] == ["땅콩", "새우"]

        # POST /api/forget-taste 정상 삭제 (HTTP 200)
        status, res = post("/api/forget-taste", {"guest": "g1", "id": t1})
        assert status == 200
        assert res["ok"] is True
        assert [item["id"] for item in res["tastes"]] == [t2]
        assert place.memory.cannot_eat("g1") == {"땅콩"}

        # 남의 taste ID나 없는 ID는 HTTP 200 + ok: False (삭제 안 됨)
        status, res = post("/api/forget-taste", {"guest": "g1", "id": t_other})
        assert status == 200 and res["ok"] is False and [item["id"] for item in res["tastes"]] == [t2]
        assert place.memory.cannot_eat("g2") == {"우유"}

        # visit ID를 넘겨도 삭제 불가
        status, res = post("/api/forget-taste", {"guest": "g1", "id": v1})
        assert status == 200 and res["ok"] is False
        assert len(place.memory.visits("g1")) == 1

        # 누락·비정수·불리언·실수·잘못된 Content-Type·잘못된 guest는 HTTP 400
        for bad_payload in (
            {"guest": "g1"},
            {"guest": "g1", "id": None},
            {"guest": "g1", "id": ""},
            {"guest": "g1", "id": "abc"},
            {"guest": "g1", "id": 12.5},
            {"guest": "g1", "id": True},
            {"guest": "g1", "id": False},
            {"guest": "g1", "id": [t2]},
            {"guest": 'bad"guest', "id": t2},
        ):
            code, err = post("/api/forget-taste", bad_payload)
            assert code == 400 and "error" in err, bad_payload

        code, _ = post("/api/forget-taste", {"guest": "g1", "id": t2}, content_type="text/plain")
        assert code == 400

        # 영수증 삭제(/api/forget)도 연결된 taste를 함께 정리하고 tastes 필드를 반환한다
        status, forgot = post("/api/forget", {"guest": "g1", "id": str(v1)})
        assert status == 200 and forgot["receipts"] == [] and forgot["tastes"] == []
    finally:
        server.shutdown()
        server.server_close()


def test_demo_guest_forgotten_taste_does_not_resurrect_on_receipts(make):
    """?guest=demo에서 taste를 지운 뒤 /api/receipts를 다시 불러 set_demo()가 돌아도 지운 taste가 되살아나지 않는다."""
    place = make()

    first = place.receipts(demo.GUEST)
    assert len(first["receipts"]) == len(demo.VISITS) and first["tastes"] == []

    taste_id = place.memory.add_note(demo.GUEST, "taste", date.today(), "새우 알레르기", {"avoid": ["새우"]})
    with_taste = place.receipts(demo.GUEST)
    assert [item["id"] for item in with_taste["tastes"]] == [taste_id]

    removed = place.forget_taste(demo.GUEST, {"id": taste_id})
    assert removed == {"ok": True, "tastes": []}

    after = place.receipts(demo.GUEST)
    assert after["tastes"] == []
    assert len(after["receipts"]) == len(demo.VISITS)
    assert place.memory.cannot_eat(demo.GUEST) == set()


def test_http_e2e_without_ai_allergy_expose_forget_and_relearn(make):
    """AI 없이(llm=None) 알레르기 방문을 간직해도 GET /api/receipts tastes 노출·POST /api/forget-taste 해제·재방문 재노출이 모두 일치한다."""
    place = make()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{server.server_port}"

    def get(path: str):
        with urllib.request.urlopen(root + path) as resp:
            return resp.status, json.loads(resp.read())

    def post(path: str, payload: dict):
        req = urllib.request.Request(root + path, json.dumps(payload).encode("utf-8"), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())

    try:
        # 1차 방문: llm=None에서 새우 알레르기 주문·간직
        _, entered = post("/api/enter", {"guest": "noai"})
        _, menu = post("/api/order", {"guest": "noai", "visit": entered["visit"], "text": "새우 알레르기 있어요. 비 맞았어요"})
        assert all("새우" not in place.menu[d["id"]].allergens for d in menu["dishes"])
        post("/api/remark", {"guest": "noai", "visit": entered["visit"], "dish": menu["pick"]})
        _, kept = post("/api/keep", {"guest": "noai", "visit": entered["visit"], "diary": ""})
        assert kept["id"]

        # GET /api/receipts에 tastes 노출 및 cannot_eat 일치
        status, rec = get("/api/receipts?guest=noai")
        assert status == 200 and len(rec["receipts"]) == 1
        assert [t["label"] for t in rec["tastes"]] == ["새우"]
        assert rec["tastes"][0]["avoid"] == ["새우"] and rec["tastes"][0]["visit"] == kept["id"]
        assert place.memory.cannot_eat("noai") == {"새우"}

        # POST /api/forget-taste 해제 → tastes와 cannot_eat 모두 즉시 비워지고 영수증은 유지
        status, forgot = post("/api/forget-taste", {"guest": "noai", "id": rec["tastes"][0]["id"]})
        assert status == 200 and forgot == {"ok": True, "tastes": []}
        _, after = get("/api/receipts?guest=noai")
        assert after["tastes"] == [] and len(after["receipts"]) == 1
        assert place.memory.cannot_eat("noai") == set()

        # 2차 재방문에서 다시 말하면 tastes와 cannot_eat 모두 재노출
        _, entered2 = post("/api/enter", {"guest": "noai", "later": 1})
        _, menu2 = post("/api/order", {"guest": "noai", "visit": entered2["visit"], "later": 1, "text": "새우 알레르기 있어요. 또 비 맞았어요"})
        post("/api/remark", {"guest": "noai", "visit": entered2["visit"], "later": 1, "dish": menu2["pick"]})
        post("/api/keep", {"guest": "noai", "visit": entered2["visit"], "later": 1, "diary": ""})
        _, rec2 = get("/api/receipts?guest=noai")
        assert [t["label"] for t in rec2["tastes"]] == ["새우"]
        assert place.memory.cannot_eat("noai") == {"새우"}
    finally:
        server.shutdown()
        server.server_close()


def test_empty_taste_note_ai_and_diary_allergy_expose_and_forget_taste(make):
    """AI가 taste_note를 비워 둔 경우와 식후 한 줄(diary)에만 알레르기를 적은 경우 모두 tastes 노출과 해제가 정상 동작한다."""
    # 1) AI ON + taste_note=""
    place_ai = make(listen=[thought(said="땅콩 알레르기 있어요", taste_note="")], choose=[])
    eat(place_ai, "empty_note", "땅콩 알레르기 있어요. 비 맞았어요", NOW)
    tastes = place_ai.memory.tastes("empty_note")
    assert [t["label"] for t in tastes] == ["땅콩"]
    assert place_ai.memory.cannot_eat("empty_note") == {"땅콩"}
    assert place_ai.memory.forget_taste("empty_note", tastes[0]["id"]) is True
    assert place_ai.memory.tastes("empty_note") == [] and place_ai.memory.cannot_eat("empty_note") == set()

    # 2) AI OFF + 식후 한 줄(diary)에 알레르기 기재
    place_diary = make()
    visit = Visit("diary_guest")
    menu = place_diary.keeper.order(visit, "비 맞았어요", NOW)
    place_diary.keeper.remark(visit, menu["pick"], NOW)
    place_diary.keeper.keep(visit, "나는 새우를 못 먹는다", NOW)
    diary_tastes = place_diary.memory.tastes("diary_guest")
    assert [t["label"] for t in diary_tastes] == ["새우"]
    assert place_diary.memory.cannot_eat("diary_guest") == {"새우"}
    assert place_diary.memory.forget_taste("diary_guest", diary_tastes[0]["id"]) is True
    assert place_diary.memory.tastes("diary_guest") == []
    assert place_diary.memory.cannot_eat("diary_guest") == set()
    assert len(place_diary.memory.visits("diary_guest")) == 1


# ---------- 같은 예정 중복 인사 방지 ----------
@pytest.mark.parametrize("first_what, second_what", [
    ("면접", "회사 면접"),
    ("회사 면접", "면접"),
    ("최종 발표", "발표"),
    ("발표", "최종 발표"),
    ("회사 면접", "면접 일정"),
    ("최종 발표", "팀 발표 준비"),
    ("기말 발표", "발표회"),
])
def test_similar_plans_on_same_day_are_greeted_only_once(make, first_what, second_what):
    """같은 날짜의 유사한 예정('면접' vs '회사 면접', '최종 발표' vs '발표' 등)은 재방문 인사에서 한 번만 꺼낸다."""
    place = make()
    target_day = date(2026, 12, 24)
    day1, day2 = datetime(2026, 12, 22, 20, 0), datetime(2026, 12, 23, 20, 0)

    v1 = str(place.memory.add_visit("alice", day1, f"{first_what} 때문에 떨린다", f"{first_what} 앞둔 날", "긴장", {"id": 1055, "name": "감자양파스프"}, "", ""))
    v2 = str(place.memory.add_visit("alice", day2, f"내일 {second_what}이다", f"{second_what} 앞둔 날", "긴장", {"id": 2991, "name": "닭곰탕"}, "", ""))
    place.memory.add_note("alice", "plan", day1.date(), f"{first_what} ({target_day.isoformat()})", {"what": first_what, "on": target_day.isoformat(), "from": v1})
    place.memory.add_note("alice", "plan", day2.date(), f"{second_what} ({target_day.isoformat()})", {"what": second_what, "on": target_day.isoformat(), "from": v2})

    on_day = datetime.combine(target_day, datetime.min.time().replace(hour=19))
    first_greet = place.keeper.greet(Visit("alice"), on_day)
    assert "오늘이라 하셨지요." in first_greet["line"]

    # 두 번째 방문 인사에서는 같은 예정을 다시 꺼내지 않는다
    assert place.memory.due_plan("alice", target_day) is None
    second_greet = place.keeper.greet(Visit("alice"), on_day)
    assert "오늘이라 하셨지요." not in second_greet["line"]

    # 두 번째 영수증을 지워도 첫 번째 영수증의 유사 예정이 되살아나지 않는다
    place.memory.forget("alice", v2)
    assert place.memory.due_plan("alice", target_day) is None


@pytest.mark.parametrize("first_what, second_what", [
    ("면접", "치과"),
    ("회사 면접", "회사 회식"),
    ("최종 발표", "최종 면접"),
    ("면접 일정", "치과 일정"),
    ("친구 결혼식", "친구 생일"),
    ("병원 예약", "미용실 예약"),
])
def test_distinct_plans_on_same_day_are_both_preserved(make, first_what, second_what):
    """서로 다른 예정('면접' vs '치과' 등)은 같은 날이어도 합치지 않고 각각 유지한다."""
    place = make()
    target_day = date(2026, 12, 24)
    day1, day2 = date(2026, 12, 22), date(2026, 12, 23)

    place.memory.add_note("alice", "plan", day1, f"{first_what} ({target_day.isoformat()})", {"what": first_what, "on": target_day.isoformat(), "from": "101"})
    place.memory.add_note("alice", "plan", day2, f"{second_what} ({target_day.isoformat()})", {"what": second_what, "on": target_day.isoformat(), "from": "102"})

    on_day = datetime.combine(target_day, datetime.min.time().replace(hour=19))
    g1 = place.keeper.greet(Visit("alice"), on_day)["line"]
    g2 = place.keeper.greet(Visit("alice"), on_day)["line"]
    assert {first_what, second_what} == {
        first_what if first_what in g1 else second_what,
        first_what if first_what in g2 else second_what,
    }
    assert place.memory.due_plan("alice", target_day) is None


def test_similar_plans_on_different_dates_are_not_merged(make):
    """날짜가 다르면 비슷한 이름('면접' vs '회사 면접')이어도 각 날짜에 따로 인사한다."""
    place = make()
    d1, d2 = date(2026, 12, 24), date(2026, 12, 27)
    place.memory.add_note("alice", "plan", date(2026, 12, 22), f"면접 ({d1.isoformat()})", {"what": "면접", "on": d1.isoformat(), "from": "1"})
    place.memory.add_note("alice", "plan", date(2026, 12, 23), f"회사 면접 ({d2.isoformat()})", {"what": "회사 면접", "on": d2.isoformat(), "from": "2"})

    first = place.keeper.greet(Visit("alice"), datetime(2026, 12, 24, 19, 0))["line"]
    assert "면접, 오늘이라 하셨지요." in first

    second = place.keeper.greet(Visit("alice"), datetime(2026, 12, 27, 19, 0))["line"]
    assert "회사 면접, 오늘이라 하셨지요." in second


def test_similar_plan_survives_when_earlier_receipt_is_deleted_before_greeting(make):
    """다른 날에 적은 유사 예정('면접', '회사 면접') 중 한 영수증을 인사 전에 지워도 남은 예정으로 정상 인사한다."""
    place = make()
    target_day = date(2026, 12, 24)
    v1 = str(place.memory.add_visit("alice", datetime(2026, 12, 22, 20, 0), "면접 있다", "면접 앞둔 날", "", {"id": 36, "name": "황태해장국"}, "", ""))
    v2 = str(place.memory.add_visit("alice", datetime(2026, 12, 23, 20, 0), "회사 면접 있다", "회사 면접 앞둔 날", "", {"id": 36, "name": "황태해장국"}, "", ""))
    place.memory.add_note("alice", "plan", date(2026, 12, 22), f"면접 ({target_day.isoformat()})", {"what": "면접", "on": target_day.isoformat(), "from": v1})
    place.memory.add_note("alice", "plan", date(2026, 12, 23), f"회사 면접 ({target_day.isoformat()})", {"what": "회사 면접", "on": target_day.isoformat(), "from": v2})

    place.memory.forget("alice", v1)
    greet = place.keeper.greet(Visit("alice"), datetime(2026, 12, 24, 19, 0))["line"]
    assert "회사 면접, 오늘이라 하셨지요." in greet
    assert place.memory.due_plan("alice", target_day) is None
