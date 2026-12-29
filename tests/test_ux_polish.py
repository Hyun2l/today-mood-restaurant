"""손님 화면 3대 체감 업그레이드(기억된 입맛 UI, 주방 뒤편 시각화, 심야 빗소리 앰비언스) 검증."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "cafe" / "static"
SOUND_JS = STATIC / "sound.js"
INDEX_HTML = STATIC / "index.html"


def test_sound_js_exports_ambience_api_without_external_assets():
    src = SOUND_JS.read_text(encoding="utf-8")

    # 외부 오디오 파일이나 네트워크 요청 없음
    assert "https://" not in src and "http://" not in src
    assert ".mp3" not in src and ".wav" not in src and ".ogg" not in src

    # 빗소리 앰비언스 API 및 Web Audio 필터 합성 확인
    for token in ("ambienceStart", "ambienceStop", "isAmbienceActive", "buildRainBuffer", "bandpass", "lowpass"):
        assert re.search(rf"\b{token}\b", src), f"sound.js에 {token}이(가) 없습니다"

    # 탭 숨김·페이지 이탈 연동 확인
    assert "visibilitychange" in src
    assert "pagehide" in src


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_sound_js_ambience_runtime_headless_without_web_audio():
    script = f"""
import {{ sound }} from {json.dumps(SOUND_JS.as_uri())};
sound.ambienceStart();
if (sound.isAmbienceActive() !== false) throw new Error('expected inactive without AudioContext');
sound.toggleMute();
sound.toggleMute();
sound.ambienceStop();
if (sound.isAmbienceActive() !== false) throw new Error('expected inactive after stop');
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_sound_js_ambience_runtime_with_mock_audio_context():
    script = f"""
const store = new Map();
globalThis.localStorage = {{
  getItem: (k) => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
}};

const winListeners = new Map();
const docListeners = new Map();
const addTo = (map, ev, fn) => {{
  if (!map.has(ev)) map.set(ev, new Set());
  map.get(ev).add(fn);
}};
const fire = (map, ev) => {{
  for (const fn of map.get(ev) || []) fn();
}};

let createdNodes = 0;
let stoppedNodes = 0;
const filters = [];
const gainInitialValues = [];

const makeParam = (record) => ({{
  value: 1,
  setValueAtTime(v) {{
    this.value = v;
    if (record) record.push(v);
  }},
  linearRampToValueAtTime(v) {{
    this.value = v;
  }},
  exponentialRampToValueAtTime(v) {{
    this.value = v;
  }},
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
    const data = new Float32Array(len);
    return {{ duration: len / this.sampleRate, getChannelData: () => data }};
  }}
  createGain() {{
    createdNodes++;
    const g = {{ gain: makeParam(gainInitialValues), connect() {{}}, disconnect() {{}} }};
    return g;
  }}
  createBiquadFilter() {{
    createdNodes++;
    const f = {{ type: 'lowpass', frequency: makeParam(), Q: makeParam(), connect() {{}}, disconnect() {{}} }};
    filters.push(f);
    return f;
  }}
  createOscillator() {{
    createdNodes++;
    return {{ type: 'sine', frequency: makeParam(), connect() {{}}, disconnect() {{}}, start() {{}}, stop() {{ stoppedNodes++; }} }};
  }}
  createBufferSource() {{
    createdNodes++;
    return {{ buffer: null, loop: false, connect() {{}}, disconnect() {{}}, start() {{}}, stop() {{ stoppedNodes++; }} }};
  }}
}}

globalThis.window = {{
  AudioContext: MockAudioContext,
  addEventListener(ev, fn) {{ addTo(winListeners, ev, fn); }},
  removeEventListener(ev, fn) {{ winListeners.get(ev)?.delete(fn); }},
}};
globalThis.document = {{
  hidden: false,
  addEventListener(ev, fn) {{ addTo(docListeners, ev, fn); }},
}};

const {{ sound }} = await import({json.dumps(SOUND_JS.as_uri())});

// 1) withSilent 가드: 캡처 중에는 절대 시작되지 않고 노드도 만들지 않음
const beforeSilent = createdNodes;
sound.withSilent(() => {{
  sound.ambienceStart();
  if (sound.isAmbienceActive()) throw new Error('ambience must not start while silent');
}});
if (createdNodes !== beforeSilent) throw new Error('no nodes may be created inside withSilent');
if (sound.isAmbienceActive()) throw new Error('ambience must remain off after withSilent');
// silent 중 호출은 wanted 상태도 남기지 않아야 함
sound.setMuted(true);
sound.setMuted(false);
if (sound.isAmbienceActive()) throw new Error('silent ambienceStart must not auto-start on unmute');

// 2) 정상 시작 및 멱등성 + 부드러운 저·중역 필터(고주파 치찰음 없음) 검증
const beforeStart = createdNodes;
sound.ambienceStart();
if (!sound.isAmbienceActive()) throw new Error('ambience should be active after ambienceStart');
if (createdNodes <= beforeStart) throw new Error('ambienceStart should create Web Audio nodes');

// 빗소리 필터들이 부드러운 중·저역(<= 1500Hz, 마스터 4600Hz 제외)에 있는지 확인
const rainFilters = filters.filter((f) => f.frequency.value <= 1500);
const hasBandpass = rainFilters.some((f) => f.type === 'bandpass');
const hasLowpass = rainFilters.some((f) => f.type === 'lowpass');
if (!hasBandpass || !hasLowpass) throw new Error('rain ambience must use warm bandpass + lowpass filters');

const afterFirstStart = createdNodes;
sound.ambienceStart();
if (createdNodes !== afterFirstStart) throw new Error('duplicate ambienceStart should be idempotent');

// 3) 음소거 시 즉시 정지, 해제 시 식당 안에 있으므로 자동 재개
sound.setMuted(true);
if (sound.isAmbienceActive()) throw new Error('muting must stop active ambience immediately');
const whileMutedNodes = createdNodes;
sound.ambienceStart();
if (createdNodes !== whileMutedNodes) throw new Error('ambienceStart while muted must not create nodes');

sound.setMuted(false);
if (!sound.isAmbienceActive()) throw new Error('unmuting inside diner must resume ambience');

// 4) visibilitychange(숨김 → 정지, 복귀 → 재개) 및 pagehide(정지) 연동
document.hidden = true;
fire(docListeners, 'visibilitychange');
if (sound.isAmbienceActive()) throw new Error('hidden tab must stop ambience');
document.hidden = false;
fire(docListeners, 'visibilitychange');
if (!sound.isAmbienceActive()) throw new Error('visible tab inside diner must resume ambience');

fire(winListeners, 'pagehide');
if (sound.isAmbienceActive()) throw new Error('pagehide must stop ambience');

// 5) 정지 후에는 음소거 해제해도 재개되지 않음 (가게 밖)
sound.ambienceStart();
if (!sound.isAmbienceActive()) throw new Error('expected active before stop');
sound.ambienceStop();
if (sound.isAmbienceActive()) throw new Error('ambienceStop must deactivate ambience');
sound.setMuted(true);
sound.setMuted(false);
if (sound.isAmbienceActive()) throw new Error('unmuting outside diner must NOT restart ambience');

// 6) 음소거 상태로 입장 후 안에서 음소거 해제 시 부드럽게 시작
sound.setMuted(true);
const preMutedEnter = createdNodes;
sound.ambienceStart();
if (createdNodes !== preMutedEnter) throw new Error('muted enter must not create nodes yet');
sound.setMuted(false);
if (!sound.isAmbienceActive()) throw new Error('unmuting after muted enter must start ambience');
sound.ambienceStop();

await new Promise((r) => setTimeout(r, 420));
if (stoppedNodes <= 0) throw new Error('stopped ambience nodes must invoke stop() after fade-out');
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


def test_index_html_tastes_section_and_forget_taste_wiring():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # #book 내부에서 #tastes 영역이 영수증 목록(#list) 위에 배치되어야 함
    book_match = re.search(r'<section[^>]*\bid="book"[^>]*>([\s\S]*?)</section>\s*<dialog', html)
    assert book_match, "#book 섹션을 찾을 수 없습니다"
    book_html = book_match.group(1)
    tastes_pos = book_html.find('id="tastes"')
    list_pos = book_html.find('id="list"')
    assert tastes_pos != -1 and list_pos != -1, "#book에 #tastes와 #list가 모두 있어야 합니다"
    assert tastes_pos < list_pos, "#tastes가 영수증 목록(#list) 위에 있어야 합니다"
    assert 'aria-label="주인장이 기억하는 입맛"' in book_html

    # 문구·칩·접근성·API 연동·빈 상태 및 d.tastes 누락 방어 확인
    assert "주인장이 기억하는 입맛" in html
    assert "기억해 둔 못 먹는 재료가 없어요" in html
    assert "taste-chip" in html and "taste-del" in html
    assert "기억 해제" in html
    assert "api('forget-taste'" in html
    assert "Array.isArray(d&&d.tastes)" in html

    # × 버튼 클릭 시 sound.pick() 호출과 목록 즉시 갱신 확인
    draw_fn = re.search(r"function drawTastes\([\s\S]*?(?=\nfunction pile)", html)
    assert draw_fn, "drawTastes 함수를 찾을 수 없습니다"
    body = draw_fn.group(0)
    assert "sound.pick()" in body
    assert "api('forget-taste',{id:item.id}" in body
    assert "drawTastes()" in body

    # 영수증 삭제(/api/forget) 루프에서도 응답의 tastes를 즉시 반영해 부분 실패 시에도 일관성 유지
    sure_yes = re.search(r"\$\('#sure-yes'\)\.onclick=[\s\S]*?b\.disabled=false\};", html)
    assert sure_yes, "#sure-yes 핸들러를 찾을 수 없습니다"
    assert "if(Array.isArray(d&&d.tastes))tastes=d.tastes" in sure_yes.group(0)


def test_index_html_trail_card_ui_badges_time_bars_and_knobs_preserved():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # 배지 4종(AI / 에이전트 도구 / 코드 / 폴백) 및 색상 구분 CSS 확인
    for badge_cls in ("ai", "tool", "code", "fb"):
        assert f"i.badge.{badge_cls}" in html, f"배지 클래스 i.badge.{badge_cls} CSS가 없습니다"
        assert f".trace-card.{badge_cls}" in html, f"카드 클래스 .trace-card.{badge_cls} CSS가 없습니다"
    for label in ("'AI'", "'에이전트 도구'", "'코드'", "'폴백'"):
        assert label in html, f"배지 라벨 {label}이(가) 없습니다"

    # trail() 요약·번호 카드·시간 막대·검색어/후보 수 요약 확인
    trail_fn = re.search(r"function trail\([\s\S]*?(?=\n/\* handing it over)", html)
    assert trail_fn, "trail() 함수를 찾을 수 없습니다"
    body = trail_fn.group(0)
    assert "trace-summary" in body
    assert "trace-card" in body
    assert "step-num" in body
    assert "step-time" in body
    assert "step-meta" in body
    assert "검색어:" in body
    assert "발견 후보" in body
    assert "fmtMs(" in body

    # 기존 [처음으로], [하루 뒤로] 버튼과 닫기 동작 100% 유지 확인
    knobs_fn = re.search(r"function knobs\([\s\S]*?(?=\nfunction trail)", html)
    assert knobs_fn, "knobs() 함수를 찾을 수 없습니다"
    knobs_body = knobs_fn.group(0)
    assert "'하루 뒤로'" in knobs_body
    assert "'처음으로'" in knobs_body
    assert "api('forget',{all:true})" in knobs_body
    assert "function back(on)" in html
    assert "aria-expanded" in html
    assert "'닫기':'주방 뒤편'" in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_trail_step_classification_and_duration_formatting_in_node():
    html = INDEX_HTML.read_text(encoding="utf-8")
    step_kind_match = re.search(r"function stepKind\(q\)\{[\s\S]*?\n\}", html)
    # stepKind는 단일/다중 줄 중괄호 형태
    if not step_kind_match:
        step_kind_match = re.search(r"function stepKind\(q\)\{[^\n]*(?:\n  [^\n]*)*\}", html)
    fmt_ms_match = re.search(r"const fmtMs=[^\n]+;", html)
    assert step_kind_match, "stepKind() 함수를 찾을 수 없습니다"
    assert fmt_ms_match, "fmtMs() 함수를 찾을 수 없습니다"

    script = f"""
{step_kind_match.group(0)}
{fmt_ms_match.group(0)}

const cases = [
  [{{ name: '속뜻 풀기', by: 'AI', thought: {{ need: '따뜻한 국물' }} }}, 'ai', 'AI'],
  [{{ name: '주인장이 요리 찾기', by: 'AI', query: '비 오는 날', hits: [] }}, 'tool', '에이전트 도구'],
  [{{ name: '주인장이 기억을 더 찾기', by: 'AI', query: '면접', hits: [] }}, 'tool', '에이전트 도구'],
  [{{ name: '지난날 떠올리기', by: '벡터DB', query: '야근', hits: [] }}, 'tool', '에이전트 도구'],
  [{{ name: '내주는 말 고르기', by: '코드', out: '천천히 드세요.' }}, 'code', '코드'],
  [{{ name: '점수로 고르기', by: '코드', out: '된장찌개' }}, 'fb', '폴백'],
  [{{ name: '손님 말 그대로 쓰기', by: '코드', out: 'day' }}, 'fb', '폴백'],
  [{{ name: '속뜻 풀기', by: 'AI', out: '실패: timeout' }}, 'fb', '폴백'],
  [{{ name: '보여 줄 쪽지 정하기', by: 'AI', out: '실패해도 괜찮아요, 내일은 더 나을 거예요.' }}, 'ai', 'AI'],
  [{{ name: '주인장이 정하기', by: 'AI', out: '후보에 없는 요리를 골라 점수로 넘긴다' }}, 'fb', '폴백'],
];
for (const [step, expCls, expLabel] of cases) {{
  const got = stepKind(step);
  if (got.cls !== expCls || got.label !== expLabel) {{
    throw new Error(`stepKind mismatch for ${{step.name}}: got ${{JSON.stringify(got)}}, want ${{expCls}}/${{expLabel}}`);
  }}
}}
if (fmtMs(0) !== '0ms') throw new Error('fmtMs(0) mismatch: ' + fmtMs(0));
if (fmtMs(245) !== '245ms') throw new Error('fmtMs(245) mismatch: ' + fmtMs(245));
if (fmtMs(1000) !== '1.0초') throw new Error('fmtMs(1000) mismatch: ' + fmtMs(1000));
if (fmtMs(1460) !== '1.5초') throw new Error('fmtMs(1460) mismatch: ' + fmtMs(1460));
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_draw_tastes_and_trail_dom_runtime_in_node():
    html = INDEX_HTML.read_text(encoding="utf-8")
    el_match = re.search(r"const el=\(t,c,x\)=>[^\n]+;", html)
    trail_block = re.search(
        r"const log=new Map\(\)[\s\S]*?B\.scrollTop=B\.scrollHeight\}",
        html,
    )
    draw_tastes_match = re.search(
        r"function drawTastes\([\s\S]*?box\.replaceChildren\(\.\.\.kids\)\}",
        html,
    )
    assert el_match and trail_block and draw_tastes_match

    script = f"""
class FakeNode {{
  constructor(tag) {{
    this.tagName = tag.toUpperCase();
    this.className = '';
    this.textContent = '';
    this.children = [];
    this.childNodes = this.children;
    this.attrs = {{}};
    this.style = {{}};
    this.disabled = false;
    this.scrollTop = 0;
    this.scrollHeight = 100;
  }}
  append(...items) {{
    for (const item of items) {{
      if (item === '' || item == null) continue;
      this.children.push(typeof item === 'string' ? {{ textContent: item, children: [] }} : item);
    }}
  }}
  replaceChildren(...items) {{
    this.children = [];
    this.childNodes = this.children;
    this.append(...items);
  }}
  setAttribute(k, v) {{ this.attrs[k] = String(v); }}
  getAttribute(k) {{ return this.attrs[k]; }}
  classList = {{ toggle() {{}}, contains() {{ return false; }} }};
  findAll(pred, acc = []) {{
    if (pred(this)) acc.push(this);
    for (const c of this.children || []) {{
      if (typeof c.findAll === 'function') c.findAll(pred, acc);
    }}
    return acc;
  }}
  allText() {{
    return (this.textContent || '') + (this.children || []).map((c) => typeof c.allText === 'function' ? c.allText() : (c.textContent || '')).join(' ');
  }}
}}

const nodes = {{
  '#back': new FakeNode('aside'),
  '#backdoor': new FakeNode('button'),
  '#tastes': new FakeNode('section'),
}};
globalThis.document = {{
  createElement: (t) => new FakeNode(t),
  createTextNode: (t) => ({{ textContent: t, children: [] }}),
}};
const $ = (s) => nodes[s];
const GUEST = 'demo';
let later = 0, evening = {{}}, stay = null;
const NEW = () => ({{}}), save = () => {{}}, go = () => {{}};
let pickCalls = 0, synced = 0;
const apiCalls = [];
const sound = {{ pick() {{ pickCalls++; }} }};
const syncBookBtn = () => {{ synced++; }};
const api = async (name, body) => {{
  apiCalls.push([name, body]);
  if (name === 'forget-taste') {{
    return {{ ok: true, tastes: tastes.filter((x) => x.id !== body.id) }};
  }}
  return {{}};
}};

{el_match.group(0)}
{trail_block.group(0)}

// 1) trail() 검증: 요약 + 번호 카드 + 배지 4종 + 시간 바 + 검색어/후보 요약 + knobs 유지
trail('문을 열었을 때', [
  {{ name: '지난 기록 펴 보기', by: '벡터DB', ms: 40, out: '다녀간 날 2번' }},
  {{ name: '기억한 것으로 인사하기', by: '코드', ms: 10, out: '…또 오셨네요.' }},
]);
trail('한 줄을 들었을 때', [
  {{ name: '속뜻 풀기', by: 'AI', ms: 1200, said: '비가 와서 추워요', thought: {{ need: '따뜻한 국물' }} }},
  {{ name: '주인장이 요리 찾기', by: 'AI', ms: 180, query: '비 오는 날 / 따뜻', hits: [['김치찌개', '비 오는 날', 0.85], ['어묵탕', '추운 날', 0.79]] }},
  {{ name: '점수로 고르기', by: '코드', ms: 5, out: '김치찌개 · 어묵탕 · 수제비' }},
]);

const backEl = nodes['#back'];
const knobsDiv = backEl.findAll((n) => n.className === 'knobs');
if (knobsDiv.length !== 1) throw new Error('knobs must be preserved for demo guest');
if (!knobsDiv[0].allText().includes('하루 뒤로') || !knobsDiv[0].allText().includes('처음으로')) {{
  throw new Error('knobs buttons missing');
}}
const summary = backEl.findAll((n) => n.className === 'trace-summary');
if (summary.length !== 1) throw new Error('expected trace-summary');
if (!summary[0].allText().includes('총 5단계') || !summary[0].allText().includes('1.4초')) {{
  throw new Error('summary should show total steps and time: ' + summary[0].allText());
}}
const cards = backEl.findAll((n) => n.className.startsWith('trace-card '));
if (cards.length !== 5) throw new Error('expected 5 numbered cards, got ' + cards.length);
const nums = cards.map((c) => c.findAll((n) => n.className === 'step-num')[0]?.textContent);
if (nums.join(',') !== '1,2,3,4,5') throw new Error('card numbering wrong: ' + nums.join(','));
const badgeClasses = new Set(cards.map((c) => c.className.split(' ')[1]));
for (const req of ['ai', 'tool', 'code', 'fb']) {{
  if (!badgeClasses.has(req)) throw new Error('missing badge class ' + req);
}}
const bars = backEl.findAll((n) => n.className === 'step-time');
if (bars.length !== 5) throw new Error('each card must have a relative time bar');
const metaText = backEl.findAll((n) => n.className === 'step-meta').map((m) => m.allText()).join(' ');
if (!metaText.includes('검색어: 비 오는 날 / 따뜻') || !metaText.includes('발견 후보 2건')) {{
  throw new Error('missing query/hits summary: ' + metaText);
}}
back(true);
if (nodes['#backdoor'].textContent !== '닫기' || nodes['#backdoor'].getAttribute('aria-expanded') !== 'true') {{
  throw new Error('back(true) must open panel');
}}
back(false);
if (nodes['#backdoor'].textContent !== '주방 뒤편' || nodes['#backdoor'].getAttribute('aria-expanded') !== 'false') {{
  throw new Error('back(false) must close panel');
}}

// 2) drawTastes() 검증: 칩 렌더, × 클릭 시 sound.pick + /api/forget-taste + 즉시 목록 갱신 + 빈 상태
let tastes = [
  {{ id: 11, label: '새우', note: '새우 알레르기', avoid: ['새우'], day: '2026-12-28', visit: 'v1' }},
  {{ id: 12, label: '매운 것', note: '매운 음식 못 먹음', avoid: ['매운 것'], day: '2026-12-29', visit: 'v2' }},
];
{draw_tastes_match.group(0)}

drawTastes();
const tBox = nodes['#tastes'];
let chips = tBox.findAll((n) => n.className === 'taste-chip');
if (chips.length !== 2) throw new Error('expected 2 taste chips');
if (!chips[0].title.includes('새우 알레르기') || !chips[0].title.includes('2026-12-28')) {{
  throw new Error('chip title must include note and day: ' + chips[0].title);
}}
const delBtn = chips[0].findAll((n) => n.className === 'taste-del')[0];
if (!delBtn.getAttribute('aria-label').includes('새우')) {{
  throw new Error('delete button missing accessible aria-label');
}}
await delBtn.onclick();
if (pickCalls !== 1) throw new Error('expected sound.pick() on delete click');
if (apiCalls.length !== 1 || apiCalls[0][0] !== 'forget-taste' || apiCalls[0][1].id !== 11) {{
  throw new Error('expected POST /api/forget-taste with id=11');
}}
if (synced !== 1) throw new Error('expected syncBookBtn() after delete');
chips = tBox.findAll((n) => n.className === 'taste-chip');
if (chips.length !== 1 || !chips[0].allText().includes('매운 것')) {{
  throw new Error('taste list did not refresh immediately after delete');
}}

// 마지막 항목 해제 후 빈 상태 안내 표시
await chips[0].findAll((n) => n.className === 'taste-del')[0].onclick();
if (tBox.findAll((n) => n.className === 'taste-chip').length !== 0) {{
  throw new Error('expected 0 chips after removing all');
}}
if (!tBox.allText().includes('기억해 둔 못 먹는 재료가 없어요')) {{
  throw new Error('expected empty state text: ' + tBox.allText());
}}
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


def test_index_html_ambience_hooks_on_enter_and_title():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # 입장(#enter 클릭) 시 door + ambienceStart 호출
    enter_line = re.search(r"\$\('#enter'\)\.onclick=\(\)=>\{[^}]+\}", html)
    assert enter_line, "#enter 클릭 핸들러를 찾을 수 없습니다"
    assert "sound.door()" in enter_line.group(0)
    assert "sound.ambienceStart()" in enter_line.group(0)

    # 첫 화면(title) 복귀 시 ambienceStop 호출
    title_branch = re.search(r"if\(p==='title'\)\{[^\n]+\}", html)
    assert title_branch, "go('title') 분기를 찾을 수 없습니다"
    assert "sound.ambienceStop()" in title_branch.group(0)


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_js_syntax_check_sound_and_index_inline_scripts():
    res = subprocess.run(["node", "--check", str(SOUND_JS)], capture_output=True, text=True)
    assert res.returncode == 0, f"sound.js 문법 오류:\n{res.stderr}"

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
            r = subprocess.run(["node", "--check", str(tmp_path)], capture_output=True, text=True)
            assert r.returncode == 0, f"index.html 인라인 스크립트({suffix}) 문법 오류:\n{r.stderr}"
            checked += 1
        finally:
            tmp_path.unlink(missing_ok=True)
    assert checked >= 2


def test_index_html_mobile_book_header_and_compact_empty_tastes():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "#tastes.empty{" in html
    assert "#tastes.empty .taste-sub{display:none}" in html
    assert "box.classList.toggle('empty',!tastes.length&&!errMsg)" in html
    assert "#bookname{white-space:nowrap}" in html


def test_server_send_ignores_broken_pipe_without_error():
    from server import make_handler

    class _DummyPlace:
        def __getattr__(self, _name):
            return lambda *_a, **_kw: {}

    handler_cls = make_handler(_DummyPlace(), "")
    handler = handler_cls.__new__(handler_cls)
    handler.close_connection = False
    handler.send_response = lambda status: None
    handler.send_header = lambda k, v: None
    handler.end_headers = lambda: None

    class _ClosedSocket:
        def write(self, _data):
            raise BrokenPipeError(32, "Broken pipe")

    handler.wfile = _ClosedSocket()
    handler.send(200, b"ok", "text/plain")
    assert handler.close_connection is True

