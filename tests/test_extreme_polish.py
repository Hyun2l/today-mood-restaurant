"""서비스 극한 디벨롭(주방 뒤편 fits/간직 기록, 게시판 기본 쪽지, 익명 지표, 보안·접근성, 사운드 믹싱) 검증."""

from __future__ import annotations

import http.client
import json
import re
import shutil
import subprocess
import threading
from datetime import datetime
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import config
import kitchen as kitchen_module
import safety
from dishes import load_menu
from fakes import FakeEmbedder, FakeLLM
from keeper import Visit
from metrics import Metrics
from notes import refuse
from server import Restaurant, make_handler

ROOT = Path(__file__).resolve().parents[1]
INDEX_HTML = ROOT / "cafe" / "static" / "index.html"
SOUND_JS = ROOT / "cafe" / "static" / "sound.js"
BOARD_SEED = ROOT / "cafe" / "data" / "board_seed.txt"
AGENT_SPEC = ROOT / "docs" / "AGENT_SPEC.md"
NOW = datetime(2026, 12, 31, 20, 30)


def _thought(**change):
    base = {
        "said": "우산 없이 비를 맞았다",
        "guess": "젖어서 춥고 지쳤다",
        "need": "뜨거운 국물로 몸 녹이기",
        "memory_query": "비를 맞은 날",
        "when_query": "비를 맞아 추운 날",
        "day_query": "비를 맞고 지쳐 따뜻한 국물이 필요한 날",
        "taste_query": "뜨겁고 맑은 국물",
        "event": "비를 맞은 날",
        "feeling": "지침",
        "mood": "지친 날",
        "kind": "day",
        "plan_what": "",
        "plan_date": "",
        "taste_note": "",
    }
    return {**base, **change}


@pytest.fixture
def make(tmp_path):
    made = []

    def build(llm=None, trace_log=False, seed_board=False):
        store_dir = tmp_path / f"store_{len(made)}"
        settings = config.Settings("", "", "", "", store_dir)
        place = Restaurant(settings, embedder=FakeEmbedder(), llm=llm, trace_log=trace_log, seed_board=seed_board)
        made.append(place)
        return place, store_dir

    yield build
    for place in made:
        place.store.close()


# ---------- 1. 주방 뒤편 fits & 간직하기 트레이스 ----------
def test_keeper_records_fits_in_choose_trace(make):
    fits = [
        "2991 닭곰탕: 비 맞아 젖고 추운 몸을 맑고 뜨거운 국물로 녹이기 좋다",
        "516 해물칼국수: 비 오는 날에 어울리는 따뜻한 면 요리다",
        "708 단호박스프: 부드럽고 따뜻하지만 든든함은 닭곰탕이 낫다",
        "329 김치찌개: 얼큰하지만 젖어 지친 밤엔 순한 국물이 먼저다",
    ]
    llm = FakeLLM(
        listen=[_thought()],
        choose=[
            {"reason": "요리 후보를 먼저 찾는다", "tool": "find_dish", "query": "비 맞아 추운 날", "taste": "뜨거운 국물"},
            {"reason": "비 맞아 젖은 몸엔 맑고 뜨거운 닭곰탕이 가장 꼭 맞는다", "tool": "menu", "fits": fits, "dishes": [2991, 516, 708], "pick": 2991, "related": []},
        ],
    )
    place, _ = make(llm=llm)
    menu = place.keeper.order(Visit("g1"), "소나기에 홀딱 젖었다", NOW)
    final_step = menu["trace"][-1]
    assert final_step["name"] == "주인장이 정하기"
    assert final_step["fits"] == fits


def test_keep_step_recorded_in_trace_log_and_blocked_on_crisis(make):
    place, store_dir = make(trace_log=True)
    visit_id = place.enter("guest1", {})["visit"]
    menu = place.order("guest1", {"visit": visit_id, "text": "야근하고 늦게 퇴근했다"})
    place.remark("guest1", {"visit": visit_id, "dish": menu["pick"]})
    kept = place.keep("guest1", {"visit": visit_id, "dish": menu["pick"], "diary": "내일은 좀 일찍 끝나길"})
    assert kept["id"]

    rows = [json.loads(line) for path in sorted((store_dir / "traces").glob("*.jsonl")) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["endpoint"] for r in rows] == ["order", "remark", "keep"]
    assert rows[-1]["steps"][0]["name"] == "벡터DB에 간직하기"

    # 식후 한 줄에 위기 말이 들어오면 keep 로그도 기록하지 않음
    visit_id2 = place.enter("guest2", {})["visit"]
    menu2 = place.order("guest2", {"visit": visit_id2, "text": "오늘 너무 피곤하다"})
    place.remark("guest2", {"visit": visit_id2, "dish": menu2["pick"]})
    care = place.keep("guest2", {"visit": visit_id2, "dish": menu2["pick"], "diary": "그냥 다 끝내고 싶다"})
    assert care["kind"] == "care"
    raw = "".join(p.read_text(encoding="utf-8") for p in (store_dir / "traces").glob("*.jsonl"))
    assert "끝내고" not in raw


# ---------- 2. 게시판 기본 쪽지 시드 ----------
def test_board_seed_file_entries_are_valid_and_safe():
    menu_names = {dish.name for dish in load_menu().values()}
    lines = [line.strip() for line in BOARD_SEED.read_text(encoding="utf-8").splitlines() if line.strip() and not line.strip().startswith("#")]
    assert len(lines) >= 15
    seen = set()
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        assert len(parts) == 3, f"형식 오류(쪽지 | 요리 | 상황): {line}"
        text, dish, context = parts
        assert text not in seen, f"중복 쪽지: {text}"
        seen.add(text)
        assert refuse(text) == "", f"쪽지 규칙 위반({refuse(text)}): {text}"
        assert safety.look(text) is None, f"위기 말 오탐: {text}"
        assert dish in menu_names, f"없는 요리 이름: {dish}"
        assert len(context) >= 6, f"상황 설명 누락: {line}"


def test_seed_board_populates_once_and_hides_context(make):
    # 기본(False)에서는 테스트 호환을 위해 빈 게시판 유지
    empty_place, _ = make(seed_board=False)
    assert empty_place.board("g1", {})["notes"] == []

    # seed_board=True이면 첫 실행에 기본 쪽지 게시, 상황 글자는 외부 응답에 미노출
    place, store_dir = make(seed_board=True)
    board = place.board("g1", {})["notes"]
    assert len(board) >= 15
    assert all(set(item) == {"text", "dish"} for item in board)
    assert (store_dir / "board.seeded").is_file()

    # 팀이 쪽지를 모두 떼어 내도 다시 시드하지 않음
    for item in place.notes.all("up"):
        place.notes.remove(item["id"])
    assert place.notes.all("up") == []
    assert place.notes.seed_default({d.name for d in place.menu.values()}, NOW.date()) == 0
    assert place.notes.all("up") == []


# ---------- 3. 익명 사용 지표 (Metrics) ----------
def test_anonymous_metrics_track_counts_and_never_store_guest_text(make):
    place, store_dir = make()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def req(method: str, path: str, body: dict | None = None):
        conn = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=10)
        headers = {"Content-Type": "application/json"} if body is not None else {}
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        conn.request(method, path, payload, headers)
        resp = conn.getresponse()
        return resp.status, dict(resp.getheaders()), resp.read()

    try:
        st, _, raw = req("POST", "/api/enter", {"guest": "secret_user_42"})
        assert st == 200
        visit_id = json.loads(raw)["visit"]

        st, _, raw = req("POST", "/api/order", {"guest": "secret_user_42", "visit": visit_id, "text": "비밀스러운 오늘 하루 이야기"})
        assert st == 200
        menu = json.loads(raw)

        st, _, _ = req("GET", f"/api/recipe?dish={menu['pick']}")
        assert st == 200

        st, _, _ = req("POST", "/api/keep", {"guest": "secret_user_42", "visit": visit_id, "dish": menu["pick"], "diary": "절대 저장되면 안 될 개인 일기"})
        assert st == 200

        st, _, raw = req("POST", "/api/event", {"guest": "secret_user_42", "event": "book_open"})
        assert st == 200 and json.loads(raw)["ok"] is True
        st, _, raw = req("POST", "/api/event", {"guest": "secret_user_42", "event": "board_open"})
        assert st == 200 and json.loads(raw)["ok"] is True
        st, _, raw = req("POST", "/api/event", {"guest": "secret_user_42", "event": "unknown_event"})
        assert st == 200 and json.loads(raw)["ok"] is False

        st, _, raw = req("GET", "/api/metrics")
        assert st == 200
        summary = json.loads(raw)
        assert summary["visits"] == 1
        assert summary["orders"] == 1
        assert summary["kept"] == 1
        assert summary["keep_rate"] == 1.0
        assert summary["recipe_views"] == 1
        assert summary["recipe_rate"] == 1.0
        assert summary["book_opens"] == 1
        assert summary["board_opens"] == 1
        assert summary["ai_fallbacks"] == 1
        assert summary["median_keep_seconds"] is not None

        saved_text = (store_dir / "metrics.json").read_text(encoding="utf-8")
        for private in ("secret_user_42", "비밀스러운", "개인 일기"):
            assert private not in saved_text
    finally:
        httpd.shutdown()


def test_metrics_resilience_when_path_is_unwritable(tmp_path):
    blocker = tmp_path / "metrics.json"
    blocker.mkdir()
    m = Metrics(tmp_path)
    m.inc("visits")
    m.record_keep(12.5)
    assert m.summary()["visits"] == 1 and m.summary()["kept"] == 1


# ---------- 4. 보안 헤더 · /favicon.ico · 접근성 · 사운드 음량 ----------
def test_security_headers_and_favicon(make):
    place, _ = make()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=10)
        conn.request("GET", "/")
        resp = conn.getresponse()
        resp.read()
        headers = {k.lower(): v for k, v in resp.getheaders()}
        assert resp.status == 200
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["x-frame-options"] == "DENY"
        assert headers["referrer-policy"] == "no-referrer"
        assert "permissions-policy" in headers
        assert "default-src 'self'" in headers["content-security-policy"]

        conn.request("GET", "/favicon.ico")
        fav = conn.getresponse()
        fav.read()
        assert fav.status == 204
    finally:
        httpd.shutdown()


def test_accessibility_meta_and_escape_back_panel():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert '<meta name="description"' in html
    assert '<meta property="og:title"' in html
    assert '<link rel="icon" type="image/svg+xml"' in html
    assert "b.setAttribute('aria-label',label)" in html
    assert "if($('#back').classList.contains('on')){back(false)" in html
    assert "trail('영수증을 간직할 때',d.trace)" in html
    assert "step-fits" in html


def test_sound_js_gain_mix_covers_all_clips_and_loops():
    src = SOUND_JS.read_text(encoding="utf-8")
    clips = re.search(r"const CLIPS = \{([\s\S]*?)\n\};", src)
    loops = re.search(r"const LOOPS = \{([^}]*)\}", src)
    gains = re.search(r"const GAIN = \{([\s\S]*?)\n\};", src)
    assert clips and loops and gains
    clip_keys = set(re.findall(r"(\w+):\s*\[", clips.group(1)))
    loop_keys = set(re.findall(r"(\w+):", loops.group(1)))
    gain_map = {k: float(v) for k, v in re.findall(r"(\w+):\s*([0-9.]+)", gains.group(1))}
    assert (clip_keys | loop_keys) <= set(gain_map)
    assert all(0 < val <= 1.0 for val in gain_map.values())
    assert gain_map["receipt"] < 0.7 and gain_map["chop"] < 0.7


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_trail_renders_fits_list_in_node():
    html = INDEX_HTML.read_text(encoding="utf-8")
    el_match = re.search(r"const el=\(t,c,x\)=>[^\n]+;", html)
    trail_block = re.search(r"const log=new Map\(\)[\s\S]*?B\.scrollTop=B\.scrollHeight\}", html)
    assert el_match and trail_block
    script = f"""
class FakeNode {{
  constructor(tag) {{ this.tagName = tag.toUpperCase(); this.className = ''; this.textContent = ''; this.children = []; this.childNodes = this.children; this.style = {{}}; this.attrs = {{}}; }}
  append(...items) {{ for (const item of items) if (item !== '' && item != null) this.children.push(typeof item === 'string' ? {{ textContent: item, children: [] }} : item); }}
  replaceChildren(...items) {{ this.children = []; this.childNodes = this.children; this.append(...items); }}
  setAttribute(k, v) {{ this.attrs[k] = String(v); }}
  classList = {{ toggle() {{}}, contains() {{ return false; }} }};
  findAll(pred, acc = []) {{ if (pred(this)) acc.push(this); for (const c of this.children || []) if (typeof c.findAll === 'function') c.findAll(pred, acc); return acc; }}
}}
const backEl = new FakeNode('aside');
const $ = (s) => s === '#back' ? backEl : new FakeNode('button');
globalThis.document = {{ createElement: (t) => new FakeNode(t) }};
const GUEST = 'g1';
{el_match.group(0)}
{trail_block.group(0)}
trail('한 줄을 들었을 때', [{{ name: '주인장이 정하기', by: 'AI', ms: 320, reason: '비 맞아 추움', fits: ['2991 닭곰탕: 뜨거운 국물', '516 해물칼국수: 비 오는 날'], out: '★닭곰탕' }}]);
const fitsLists = backEl.findAll((n) => n.className === 'step-fits');
if (fitsLists.length !== 1 || fitsLists[0].children.length !== 2) throw new Error('step-fits not rendered');
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


# ---------- 5. 검색 보정 & 에이전트 정의서 문서 ----------
def test_kitchen_second_weight_and_agent_spec_doc():
    assert 0 < kitchen_module.SECOND_WEIGHT < 0.5
    text = AGENT_SPEC.read_text(encoding="utf-8")
    for heading in ("1. 왜 전체를 AI에 맡기지 않았는가", "2. 주인장 AI Agent 정의서", "실패 예산", "비교 대상", "온톨로지"):
        assert heading in text
