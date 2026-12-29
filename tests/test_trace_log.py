"""주방 뒤편 단계별 기록 파일 저장(trace_log.py) 및 /sound.js 서빙 테스트."""

from __future__ import annotations

import http.client
import json
import os
import threading
from datetime import datetime
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import config
import demo
import server as server_module
from fakes import FakeEmbedder, FakeLLM
from keeper import Visit
from server import Restaurant, make_handler
from trace_log import TraceLogger, guest_tag


def thought(**change):
    base = {
        "said": "둘러 말한 이야기",
        "guess": "힘들어 보인다",
        "need": "도움 안내",
        "memory_query": "힘든 날",
        "when_query": "힘든 날",
        "day_query": "힘든 날",
        "taste_query": "따뜻한 맛",
        "event": "힘든 날",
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

    def build(trace_log=None, llm=None, folder="store"):
        store_dir = tmp_path / f"{folder}{len(made)}"
        settings = config.Settings("", "", "", "", store_dir)
        place = Restaurant(settings, embedder=FakeEmbedder(), llm=llm, trace_log=trace_log)
        made.append(place)
        return place, store_dir

    yield build
    for place in made:
        place.store.close()


def read_traces(store_dir: Path) -> list[dict]:
    folder = store_dir / "traces"
    if not folder.exists():
        return []
    rows = []
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            rows.append(json.loads(line))
    return rows


# ---------- 설정 및 기본 OFF ----------
@pytest.mark.parametrize("raw, expected", [
    ("", False),
    ("0", False),
    ("false", False),
    ("False", False),
    ("no", False),
    ("off", False),
    ("random", False),
    ("1", True),
    ("true", True),
    ("TRUE", True),
    (" True ", True),
    ("yes", True),
    ("YES", True),
    ("on", True),
    ("On", True),
])
def test_trace_log_env_helper(raw, expected):
    assert config.trace_log_enabled({config.TRACE_LOG_ENV: raw}) is expected


def test_config_load_trace_log_default_and_env(tmp_path, monkeypatch):
    for key in ("LLM_OFF", "LLM_BASE_URL", "GEMINI_API_KEY", "GEMINI_API_KEY_FILE", config.TRACE_LOG_ENV):
        monkeypatch.delenv(key, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("LLM_OFF=1\n", encoding="utf-8")
    assert config.trace_log_enabled() is False
    assert config.load(env_file).trace_log is False

    env_file.write_text("LLM_OFF=1\nDINER_TRACE_LOG=true\n", encoding="utf-8")
    assert config.load(env_file).trace_log is True

    monkeypatch.setenv(config.TRACE_LOG_ENV, "0")
    assert config.load(env_file).trace_log is False

    monkeypatch.setenv(config.TRACE_LOG_ENV, "on")
    assert config.load(env_file).trace_log is True


def test_default_off_writes_nothing_to_disk(make, monkeypatch):
    """기본 실행(OFF)에서는 order/remark/wall을 거쳐도 traces 폴더나 파일이 전혀 생기지 않는다."""
    monkeypatch.delenv(config.TRACE_LOG_ENV, raising=False)
    place, store_dir = make()
    visit_id = place.enter("alice", {})["visit"]
    menu = place.order("alice", {"visit": visit_id, "text": "비를 맞아서 춥다"})
    place.remark("alice", {"visit": visit_id, "dish": menu["pick"]})
    place.wall("alice", {"visit": visit_id})

    assert place.tracer.enabled is False
    assert not (store_dir / "traces").exists()


def test_explicit_false_overrides_env(make, monkeypatch):
    monkeypatch.setenv(config.TRACE_LOG_ENV, "1")
    place, store_dir = make(trace_log=False)
    visit_id = place.enter("alice", {})["visit"]
    place.order("alice", {"visit": visit_id, "text": "비를 맞아서 춥다"})

    assert place.tracer.enabled is False
    assert not (store_dir / "traces").exists()


# ---------- 활성화 및 JSONL 기록 ----------
def test_trace_log_enabled_records_order_remark_wall(make, monkeypatch):
    monkeypatch.delenv(config.TRACE_LOG_ENV, raising=False)
    place, store_dir = make(trace_log=True)

    visit_id = place.enter("alice", {})["visit"]
    menu = place.order("alice", {"visit": visit_id, "text": "비를 맞아서 춥다"})
    remark = place.remark("alice", {"visit": visit_id, "dish": menu["pick"]})
    wall = place.wall("alice", {"visit": visit_id})

    assert menu["kind"] == "menu"
    assert remark["line"]
    assert "trace" in wall

    today_file = store_dir / "traces" / f"{datetime.now().astimezone():%Y-%m-%d}.jsonl"
    assert today_file.is_file()
    raw_text = today_file.read_text(encoding="utf-8")
    assert "alice" not in raw_text          # 일반 손님 이름은 익명 해시로만 남는다

    records = [json.loads(line) for line in raw_text.splitlines()]
    assert [r["endpoint"] for r in records] == ["order", "remark", "wall"]
    assert [r["kind"] for r in records] == ["menu", "remark", "wall"]

    expected_guest = guest_tag("alice")
    assert expected_guest != "alice" and len(expected_guest) == 12
    for record in records:
        datetime.fromisoformat(record["at"])
        assert record["guest"] == expected_guest
        assert isinstance(record["steps"], list) and len(record["steps"]) >= 1
        assert all({"name", "by", "ms"} <= set(step) for step in record["steps"])

    # 각 요청의 단계가 섞이거나 중복되지 않아야 한다
    order_names = [s["name"] for s in records[0]["steps"]]
    remark_names = [s["name"] for s in records[1]["steps"]]
    wall_names = [s["name"] for s in records[2]["steps"]]
    assert not (set(order_names) & set(remark_names))
    assert not (set(order_names) & set(wall_names))
    assert not (set(remark_names) & set(wall_names))


def test_env_var_enables_trace_log(make, monkeypatch):
    monkeypatch.setenv(config.TRACE_LOG_ENV, "1")
    place, store_dir = make()
    visit_id = place.enter(demo.GUEST, {})["visit"]
    place.order(demo.GUEST, {"visit": visit_id, "text": "우산을 잃어버리고 비를 맞았다"})

    records = read_traces(store_dir)
    assert len(records) == 1
    assert records[0]["endpoint"] == "order"
    assert records[0]["guest"] == "demo"
    assert records[0]["kind"] == "menu"
    assert records[0]["steps"]


def test_cached_remark_and_wall_do_not_duplicate_entries(make):
    place, store_dir = make(trace_log=True)
    visit_id = place.enter("g1", {})["visit"]
    menu = place.order("g1", {"visit": visit_id, "text": "야근하고 지쳤다"})

    # 같은 요리로 remark를 두 번 불러도 한 번만 기록한다
    first_remark = place.remark("g1", {"visit": visit_id, "dish": menu["pick"]})
    second_remark = place.remark("g1", {"visit": visit_id, "dish": menu["pick"]})
    assert first_remark == second_remark

    # wall을 두 번 불러도 한 번만 기록한다
    first_wall = place.wall("g1", {"visit": visit_id})
    second_wall = place.wall("g1", {"visit": visit_id})
    assert first_wall == second_wall

    records = read_traces(store_dir)
    assert [r["endpoint"] for r in records] == ["order", "remark", "wall"]

    # 같은 자리에서 다시 주문하고 한마디를 받으면 새 기록이 이어서 쌓인다
    menu2 = place.order("g1", {"visit": visit_id, "text": "시험이 끝나서 홀가분하다"})
    place.remark("g1", {"visit": visit_id, "dish": menu2["pick"]})
    records = read_traces(store_dir)
    assert [r["endpoint"] for r in records] == ["order", "remark", "wall", "order", "remark"]


def test_wall_before_order_does_not_leak_greet_steps(make):
    place, store_dir = make(trace_log=True)
    visit_id = place.enter("g1", {})["visit"]
    place.wall("g1", {"visit": visit_id})

    records = read_traces(store_dir)
    assert len(records) == 1
    assert records[0]["endpoint"] == "wall"
    assert records[0]["steps"] == []


def test_forgetting_a_receipt_also_clears_the_log(make):
    """기록에는 손님 말이 그대로 있다. 영수증을 지우면 그 손님의 줄도 지우고 다른 손님의 줄은 둔다."""
    place, folder = make(trace_log=True)
    for guest in ("a", "b"):
        seat = place.enter(guest, {})["visit"]
        place.order(guest, {"visit": seat, "text": 'guest": "b" 비를 맞았다'})
    assert len(read_traces(folder)) == 2
    place.forget("a", {"all": True})
    assert [row["guest"] for row in read_traces(folder)] == [guest_tag("b")]
    place.tracer.enabled = False
    place.forget("b", {"all": True})
    assert read_traces(folder) == []


def test_cli_trace_log_option_and_watch_forwarding(monkeypatch):
    parser = server_module.build_parser()
    assert parser.parse_args([]).trace_log is False
    assert parser.parse_args(["--trace-log"]).trace_log is True

    captured = []
    monkeypatch.setattr(server_module.watch, "run", lambda cmd, env, opened: captured.append(cmd))
    server_module.keep_open(8765, shared=False, trace_log=True)
    assert "--trace-log" in captured[0]

    server_module.keep_open(8765, shared=False, trace_log=False)
    assert "--trace-log" not in captured[1]


# ---------- 위기·폭력 말 절대 미기록 ----------
@pytest.mark.parametrize("text", [
    "죽고 싶다",
    "수면제 한 통 다 먹었어",
    "남편이 때린다",
    "성폭행당했다",
])
def test_crisis_and_hurt_words_are_never_written(make, text):
    place, store_dir = make(trace_log=True)
    visit_id = place.enter("g1", {})["visit"]
    answer = place.order("g1", {"visit": visit_id, "text": text})
    assert answer["kind"] == "care"

    # 위기 말이 나온 자리에서 wall을 불러도 기록하지 않는다
    place.wall("g1", {"visit": visit_id})

    assert not (store_dir / "traces").exists()
    assert read_traces(store_dir) == []


@pytest.mark.parametrize("ai_kind", ["care", "hurt"])
def test_ai_detected_crisis_or_hurt_is_never_written(make, ai_kind):
    llm = FakeLLM(listen=[thought(kind=ai_kind)])
    place, store_dir = make(trace_log=True, llm=llm)
    visit_id = place.enter("g1", {})["visit"]
    answer = place.order("g1", {"visit": visit_id, "text": "둘러 말한 이야기"})
    assert answer["kind"] == "care"

    assert not (store_dir / "traces").exists()
    assert read_traces(store_dir) == []


def test_normal_then_crisis_only_keeps_normal_record(make):
    place, store_dir = make(trace_log=True)
    visit_id = place.enter("g1", {})["visit"]
    place.order("g1", {"visit": visit_id, "text": "오늘 야근해서 피곤하다"})
    answer = place.order("g1", {"visit": visit_id, "text": "죽고 싶다"})
    assert answer["kind"] == "care"

    records = read_traces(store_dir)
    assert len(records) == 1
    assert records[0]["kind"] == "menu"
    raw = "".join(p.read_text(encoding="utf-8") for p in (store_dir / "traces").glob("*.jsonl"))
    assert "죽고" not in raw and "care" not in raw


def test_trace_logger_direct_safety_guards(tmp_path):
    logger = TraceLogger(tmp_path, enabled=True)
    when = datetime(2026, 12, 29, 20, 0, 0)

    troubled = Visit("g1", said="힘든 하루", troubled=True, steps=[{"name": "x", "by": "코드", "ms": 1}])
    assert logger.record("order", troubled, {"kind": "menu"}, now=when) is False

    care_visit = Visit("g1", said="평범한 말", steps=[{"name": "x", "by": "코드", "ms": 1}])
    assert logger.record("order", care_visit, {"kind": "care"}, now=when) is False
    assert logger.record("order", care_visit, {"kind": "hurt"}, now=when) is False

    raw_crisis = Visit("g1", said="죽고 싶다", steps=[{"name": "x", "by": "코드", "ms": 1}])
    assert logger.record("order", raw_crisis, {"kind": "menu"}, now=when) is False

    assert not (tmp_path / "traces").exists()


def test_trace_logger_falls_back_to_visit_steps_snapshot(tmp_path):
    logger = TraceLogger(tmp_path, enabled=True)
    when = datetime(2026, 12, 29, 20, 5, 0)
    visit = Visit("g1", said="산책했다", steps=[{"name": "요리 찾기", "by": "벡터DB", "ms": 7}])
    assert logger.record("order", visit, {"kind": "menu"}, now=when) is True
    visit.steps.append({"name": "나중에 추가됨", "by": "코드", "ms": 99})

    rows = [json.loads(line) for line in logger.path_for(when).read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1
    assert rows[0]["steps"] == [{"name": "요리 찾기", "by": "벡터DB", "ms": 7}]


# ---------- 동시성 및 쓰기 불가 경로 안전성 ----------
def test_concurrent_multithreaded_writes_are_valid_jsonl(tmp_path):
    logger = TraceLogger(tmp_path, enabled=True)
    when = datetime(2026, 12, 29, 21, 30, 0)
    threads_count, per_thread = 10, 20
    errors = []

    def worker(idx: int):
        try:
            for seq in range(per_thread):
                visit = Visit(f"guest_{idx}", said=f"오늘 이야기 {idx}-{seq}", steps=[{"name": "요리 찾기", "by": "벡터DB", "ms": seq}])
                ok = logger.record("order", visit, {"kind": "menu", "trace": visit.steps}, now=when)
                assert ok is True
        except Exception as err:
            errors.append(err)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(threads_count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    lines = logger.path_for(when).read_text(encoding="utf-8").splitlines()
    assert len(lines) == threads_count * per_thread
    parsed = [json.loads(line) for line in lines]
    assert all(row["endpoint"] == "order" and row["kind"] == "menu" for row in parsed)


def test_http_end_to_end_concurrent_trace_logging(make):
    place, store_dir = make(trace_log=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errors = []

    def post(path: str, payload: dict):
        conn = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=15)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        conn.request("POST", path, body, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read())

    def guest_flow(idx: int):
        guest = f"guest_{idx}"
        try:
            status, entered = post("/api/enter", {"guest": guest})
            assert status == 200
            visit_id = entered["visit"]
            status, menu = post("/api/order", {"guest": guest, "visit": visit_id, "text": f"비 맞고 퇴근했다 {idx}"})
            assert status == 200 and menu["kind"] == "menu"
            status, remark = post("/api/remark", {"guest": guest, "visit": visit_id, "dish": menu["pick"]})
            assert status == 200 and remark["line"]
            status, wall = post("/api/wall", {"guest": guest, "visit": visit_id})
            assert status == 200 and "note" in wall
        except Exception as err:
            errors.append(err)

    try:
        threads = [threading.Thread(target=guest_flow, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        httpd.shutdown()

    assert not errors
    records = read_traces(store_dir)
    assert len(records) == 12
    assert sorted(r["endpoint"] for r in records) == ["order"] * 4 + ["remark"] * 4 + ["wall"] * 4


def test_unwriteable_trace_path_does_not_fail_requests(make):
    """traces 경로에 쓸 수 없는 상황이어도 서버 요청은 예외 없이 성공해야 한다."""
    place, store_dir = make(trace_log=True)
    # traces 디렉터리 자리에 일반 파일을 미리 만들어 mkdir 실패를 유도한다
    (store_dir / "traces").write_text("blocking-file", encoding="utf-8")

    visit_id = place.enter("g1", {})["visit"]
    menu = place.order("g1", {"visit": visit_id, "text": "비가 많이 왔다"})
    remark = place.remark("g1", {"visit": visit_id, "dish": menu["pick"]})
    wall = place.wall("g1", {"visit": visit_id})

    assert menu["kind"] == "menu" and len(menu["dishes"]) == 3
    assert remark["line"]
    assert "note" in wall


def test_readonly_traces_dir_does_not_fail_requests(make):
    if os.geteuid() == 0:
        pytest.skip("root 계정은 읽기 전용 권한 검사를 건너뛴다")
    place, store_dir = make(trace_log=True)
    traces_dir = store_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    traces_dir.chmod(0o555)
    try:
        visit_id = place.enter("g1", {})["visit"]
        menu = place.order("g1", {"visit": visit_id, "text": "첫눈을 봤다"})
        assert menu["kind"] == "menu" and len(menu["dishes"]) == 3
    finally:
        traces_dir.chmod(0o755)


# ---------- /sound.js 정적 파일 서빙 ----------
def test_sound_js_static_serving_exists_and_missing(make, tmp_path, monkeypatch):
    place, _ = make()
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "cooking.js").write_text("export const cooking = () => {};\n", encoding="utf-8")
    monkeypatch.setattr(server_module, "STATIC", static_dir)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def get(path: str):
        conn = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=10)
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, resp.getheader("Content-Type"), resp.read()

    try:
        # sound.js가 아직 없으면 안전하게 404 반환
        status, _, _ = get("/sound.js")
        assert status == 404

        # sound.js가 존재하면 200과 application/javascript; charset=utf-8 반환
        sample = b"export const sound = { door() {} };\n"
        (static_dir / "sound.js").write_bytes(sample)
        status, ctype, body = get("/sound.js")
        assert status == 200
        assert ctype == "application/javascript; charset=utf-8"
        assert body == sample

        # 기존 /cooking.js 서빙도 그대로 유지
        status, ctype, _ = get("/cooking.js")
        assert status == 200 and ctype.startswith("text/javascript")
    finally:
        httpd.shutdown()
