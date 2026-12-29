"""손님 화면 체감 효과음(sound.js) 모듈·UI 훅·정적 서빙 검증."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import config
from fakes import FakeEmbedder
from server import Restaurant, make_handler

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "cafe" / "static"
SOUND_JS = STATIC / "sound.js"
COOKING_JS = STATIC / "cooking.js"
INDEX_HTML = STATIC / "index.html"


def test_sound_js_exists_and_exposes_required_api():
    assert SOUND_JS.is_file(), "cafe/static/sound.js 파일이 있어야 합니다"
    src = SOUND_JS.read_text(encoding="utf-8")

    # 순수 Web Audio API 기반, 외부 오디오 파일/네트워크 요청 없음
    assert "AudioContext" in src
    assert "webkitAudioContext" in src
    assert "https://" not in src and "http://" not in src
    assert ".mp3" not in src and ".wav" not in src and ".ogg" not in src

    # 음소거 영속화 및 무음 가드
    assert "localStorage" in src
    assert "diner_muted" in src
    assert "withSilent" in src
    assert "get silent" in src and "set silent" in src
    assert "export const sound" in src

    # 필수 효과음 및 제어 API
    for method in (
        "door",
        "send",
        "pick",
        "chop",
        "cook",
        "stopCook",
        "ding",
        "plate",
        "serve",
        "bite",
        "receipt",
        "keep",
        "note",
        "setMuted",
        "isMuted",
        "toggleMute",
    ):
        assert re.search(rf"\b{method}\b", src), f"sound.js에 {method}가 없습니다"


def test_index_html_wires_sound_module_mute_button_and_cookshots_guard():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # ES module import
    assert "import {sound} from './sound.js'" in html

    # 음소거 버튼과 접근성 속성
    mute_match = re.search(r'<button[^>]*\bid="mute"[^>]*>', html)
    assert mute_match, "index.html에 #mute 음소거 토글 버튼이 있어야 합니다"
    mute_tag = mute_match.group(0)
    assert 'aria-label=' in mute_tag and 'title=' in mute_tag and 'aria-pressed=' in mute_tag
    assert "sound.toggleMute()" in html and "sound.isMuted()" in html

    # cookShots() 무음 가드 (영수증 뒷면 스틸 캡처 중 무음 보장)
    cook_shots = re.search(r"function cookShots\([\s\S]*?(?=\nfunction )", html)
    assert cook_shots, "cookShots 함수를 찾을 수 없습니다"
    assert "sound.withSilent(" in cook_shots.group(0), "cookShots()가 sound.withSilent로 감싸져 있어야 합니다"

    # pick 단계 정지 프레임(kitchen(t, 0))도 무음 가드
    assert "sound.withSilent(()=>kitchen(t,0))" in html

    # 각 장면별 사운드 훅 연결 확인
    for call in (
        "sound.door()",
        "sound.send()",
        "sound.pick()",
        "sound.chop()",
        "sound.stopCook()",
        "sound.plate()",
        "sound.serve()",
        "sound.bite()",
        "sound.receipt()",
        "sound.keep()",
        "sound.note()",
    ):
        assert call in html, f"index.html에 {call} 훅이 누락되었습니다"

    # cooking.js로 sound 전달 확인
    assert re.search(r"cooking\(\{[^}]*\bsound\b[^}]*\}\)", html)


def test_index_html_watch_recognizes_agent_recall_step_names():
    html = INDEX_HTML.read_text(encoding="utf-8")
    watch_fn = re.search(r"async function watch\([\s\S]*?(?=\nasync function tell)", html)
    assert watch_fn, "watch() 함수를 찾을 수 없습니다"
    body = watch_fn.group(0)
    patterns = [re.compile(found) for found in re.findall(r"/([^/]+)/\.test\(q\.name\)", body)]
    step_re = next((found for found in patterns if found.search("지난날 떠올리기")), None)
    assert step_re, "watch()가 정규식으로 기억 검색 단계명을 검사해야 합니다"
    dish_re = next((found for found in patterns if found.search("요리 찾기")), None)          # 처음 온 손님은 지난날이 없어서 요리를 찾은 때에 말을 바꾼다
    assert dish_re and dish_re.search("주인장이 요리 찾기") and not dish_re.search("한 줄 읽기") and not dish_re.search("지난날 떠올리기")
    for name in ("지난날 떠올리기", "주인장이 기억 찾기", "주인장이 기억을 더 찾기"):
        assert step_re.search(name), f"watch()가 '{name}' 단계명을 인식하지 못합니다"
    for other in ("한 줄 읽기", "주인장이 요리 찾기", "주인장이 요리를 더 찾기"):
        assert not step_re.search(other), f"watch()가 무관한 단계명 '{other}'을 기억 검색으로 오인합니다"


def test_index_html_board_header_clears_mute_button_across_breakpoints():
    html = INDEX_HTML.read_text(encoding="utf-8")
    # 761~1120px(중간 창·태블릿 가로)과 <=760px(모바일) 모두 #board header 우측 여백이 #mute(right:16px, width:40px)와 겹치지 않아야 한다
    mid = re.search(r"@media\(max-width:(\d+)px\)\{#board header\{padding-right:(\d+)px\}\}", html)
    assert mid, "중간 해상도(761~1100px+)용 #board header padding-right 보정이 필요합니다"
    mid_bp, mid_pad = int(mid.group(1)), int(mid.group(2))
    assert mid_bp >= 1100, f"중간 브레이크포인트({mid_bp}px)가 1100px 이상이어야 합니다"
    assert 16 + 14 + mid_pad > 56, "#board 패딩(16) + 테두리(14) + header 우측 여백이 #mute(56px)를 넘어야 합니다"

    mobile = re.search(r"@media\(max-width:760px\)\{[^\n]*#board header\{padding-right:(\d+)px\}", html)
    assert mobile, "모바일(<=760px)용 #board header padding-right 보정이 필요합니다"
    assert 10 + 10 + int(mobile.group(1)) > 56
    assert mid.start() < mobile.start(), "모바일 규칙이 중간 해상도 규칙보다 뒤에 있어야 합니다"


def test_cooking_js_hooks_appliances_with_silent_guard():
    src = COOKING_JS.read_text(encoding="utf-8")
    assert "kit.sound" in src
    assert "sfx.silent" in src
    assert "sfx.stopCook()" in src
    assert "sfx.ding()" in src
    assert "sfx.chop()" in src
    for kind in ("'boil'", "'stove'", "'grill'", "'fry'", "'steam'", "'mix'", "'dough'", "'blend'", "'oven'"):
        assert f"sfx.cook({kind})" in src, f"cooking.js에 {kind} 조리음 훅이 없습니다"


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_js_syntax_with_node_check():
    for path in (SOUND_JS, COOKING_JS):
        res = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        assert res.returncode == 0, f"{path.name} 문법 오류:\n{res.stderr}"

    html = INDEX_HTML.read_text(encoding="utf-8")
    scripts = re.findall(r"<script([^>]*)>([\s\S]*?)</script>", html)
    checked = 0
    for attrs, body in scripts:
        if "importmap" in attrs:
            continue
        suffix = ".mjs" if "module" in attrs else ".js"
        with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
            tmp.write(body)
            tmp_path = Path(tmp.name)
        try:
            res = subprocess.run(["node", "--check", str(tmp_path)], capture_output=True, text=True)
            assert res.returncode == 0, f"index.html 인라인 스크립트({suffix}) 문법 오류:\n{res.stderr}"
            checked += 1
        finally:
            tmp_path.unlink(missing_ok=True)
    assert checked >= 2


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_sound_js_runtime_behavior_in_node():
    # 1) Web Audio가 없는 환경에서도 에러 없이 무동작하는지 확인
    headless_script = f"""
import {{ sound }} from {json.dumps(SOUND_JS.as_uri())};
for (const fn of ['door','send','pick','chop','plate','serve','bite','receipt','keep','note','ding']) {{
  sound[fn]();
}}
sound.cook('stove');
sound.stopCook();
if (sound.isMuted() !== false) throw new Error('default mute should be false');
sound.setMuted(true);
if (sound.isMuted() !== true) throw new Error('mute should become true');
sound.setMuted(false);
"""
    res_headless = subprocess.run(["node", "--input-type=module", "-e", headless_script], capture_output=True, text=True)
    assert res_headless.returncode == 0, res_headless.stderr

    # 2) 모의 AudioContext + localStorage로 실제 동작·무음 가드·음소거·루프 정지 검증
    mock_script = f"""
const store = new Map();
globalThis.localStorage = {{
  getItem: (k) => store.has(k) ? store.get(k) : null,
  setItem: (k, v) => store.set(k, String(v)),
}};

let createdNodes = 0;
let stoppedNodes = 0;
const param = () => ({{
  value: 1,
  setValueAtTime() {{}},
  linearRampToValueAtTime() {{}},
  exponentialRampToValueAtTime() {{}},
  cancelScheduledValues() {{}},
}});
class MockAudioContext {{
  constructor() {{
    this.sampleRate = 44100;
    this.currentTime = 0;
    this.state = 'running';
    this.destination = {{}};
  }}
  resume() {{ return Promise.resolve(); }}
  createBuffer(ch, len) {{
    return {{ duration: len / this.sampleRate, getChannelData: () => new Float32Array(len) }};
  }}
  createGain() {{
    createdNodes++;
    return {{ gain: param(), connect() {{}}, disconnect() {{}} }};
  }}
  createBiquadFilter() {{
    createdNodes++;
    return {{ type: 'lowpass', frequency: param(), Q: param(), connect() {{}}, disconnect() {{}} }};
  }}
  createOscillator() {{
    createdNodes++;
    return {{ type: 'sine', frequency: param(), connect() {{}}, disconnect() {{}}, start() {{}}, stop() {{ stoppedNodes++; }} }};
  }}
  createBufferSource() {{
    createdNodes++;
    return {{ buffer: null, loop: false, connect() {{}}, disconnect() {{}}, start() {{}}, stop() {{ stoppedNodes++; }} }};
  }}
}}

globalThis.window = {{
  AudioContext: MockAudioContext,
  addEventListener() {{}},
  removeEventListener() {{}},
}};

const {{ sound }} = await import({json.dumps(SOUND_JS.as_uri())});

// 효과음 재생 시 노드 생성
const before = createdNodes;
sound.door();
sound.send();
sound.pick();
sound.chop();
sound.plate();
sound.serve();
sound.bite();
sound.receipt();
sound.keep();
sound.note();
sound.ding();
if (createdNodes <= before) throw new Error('expected audio nodes to be created');

// withSilent 가드 중에는 어떤 효과음/루프도 울리지 않음 + 예외 시에도 silent 원복
const beforeSilent = createdNodes;
let caught = false;
try {{
  sound.withSilent(() => {{
    if (!sound.silent) throw new Error('silent should be true inside withSilent');
    sound.door();
    sound.chop();
    sound.cook('fry');
    sound.plate();
    throw new Error('boom');
  }});
}} catch (err) {{
  caught = err.message === 'boom';
}}
if (!caught) throw new Error('withSilent should rethrow');
if (sound.silent !== false) throw new Error('silent must reset after exception');
if (createdNodes !== beforeSilent) throw new Error('no audio nodes should be created while silent');
if (sound.activeCookKind() !== null) throw new Error('cook loop must not start while silent');

// 조리 루프 시작·전환·정지 및 음소거 시 즉시 정지
for (const kind of ['boil', 'stove', 'grill', 'fry', 'steam', 'mix', 'dough', 'blend', 'oven']) {{
  sound.cook(kind);
  if (sound.activeCookKind() !== kind) throw new Error('expected active cook kind ' + kind);
}}
sound.setMuted(true);
if (sound.isMuted() !== true) throw new Error('expected muted=true');
if (store.get('diner_muted') !== '1') throw new Error('expected diner_muted=1 in localStorage');
if (sound.activeCookKind() !== null) throw new Error('muting must stop active cook loop immediately');

const beforeMuted = createdNodes;
sound.door();
sound.cook('fry');
if (createdNodes !== beforeMuted) throw new Error('muted state must not create audio nodes');

sound.setMuted(false);
if (store.get('diner_muted') !== '0') throw new Error('expected diner_muted=0 in localStorage');
sound.cook('steam');
if (sound.activeCookKind() !== 'steam') throw new Error('expected cook loop after unmute');
sound.stopCook();
if (sound.activeCookKind() !== null) throw new Error('stopCook must clear active loop');
setTimeout(() => process.exit(0), 220);
"""
    res_mock = subprocess.run(["node", "--input-type=module", "-e", mock_script], capture_output=True, text=True)
    assert res_mock.returncode == 0, res_mock.stderr


def test_server_serves_sound_js_with_javascript_content_type(tmp_path):
    settings = config.Settings("", "", "", "", tmp_path / "store")
    place = Restaurant(settings, embedder=FakeEmbedder(), llm=None)
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(place))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/sound.js"
        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read()
            content_type = response.headers.get("Content-Type", "")
            assert response.status == 200
            assert "application/javascript" in content_type
            assert body == SOUND_JS.read_bytes()
    finally:
        server.shutdown()
        server.server_close()
        place.store.close()
