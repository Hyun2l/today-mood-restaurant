"""말풍선(#say) 2단계 클릭(1차 모션 스킵 → 완료 후 2차 클릭 넘김) 전 장면 검증."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX_HTML = ROOT / "cafe" / "static" / "index.html"


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_index_html_inline_scripts_node_check():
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


def test_dialogue_markup_css_and_wiring():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # #talk/#say 내부 진행 표시기(#more) 마크업 및 접근성 확인
    talk_match = re.search(r'<section[^>]*\bid="talk"[^>]*>([\s\S]*?)</section>', html)
    assert talk_match, "#talk 섹션을 찾을 수 없습니다"
    talk_html = talk_match.group(1)
    assert 'id="say"' in talk_html
    assert 'id="who"' in talk_html
    assert 'id="line"' in talk_html
    assert re.search(r'<span[^>]*\bid="more"[^>]*aria-hidden="true"[^>]*>▾</span>', talk_html), (
        "#say 내부에 aria-hidden='true'인 #more(▾) 진행 표시기가 있어야 합니다"
    )

    # CSS: 완료 표시기, wait(#talk.ask) 숨김, reduced-motion 존중 확인
    assert "#more{" in html
    assert "#say.more #more{" in html
    assert "#talk.ask #more{display:none}" in html
    reduced = re.search(r"@media\(prefers-reduced-motion:reduce\)\{[^\n]+\}", html)
    assert reduced and "#say.more #more" in reduced.group(0)

    # JS: 상태 초기화 및 클릭 핸들러 연결 확인
    assert "function resetDlg()" in html
    assert "function reveal(" in html
    assert "function onSayClick()" in html
    assert "$('#say').onclick=onSayClick;" in html
    go_head = re.search(r"function go\(p\)\{[^\n]+", html)
    assert go_head and "resetDlg()" in go_head.group(0)


@pytest.mark.skipif(shutil.which("node") is None, reason="node가 설치되어 있지 않음")
def test_dialogue_two_stage_click_all_scenes_in_node():
    html = INDEX_HTML.read_text(encoding="utf-8")

    # index.html에서 실제 대화 상태/say/reveal/nextHello/EAT/onSayClick/act 블록을 그대로 추출
    dlg_block = re.search(
        r"const DLG_HOLD=[\s\S]*?const cue=\{[^\n]+\};",
        html,
    )
    next_hello_block = re.search(r"function nextHello\(\)\{[^\n]+\}", html)
    eat_and_click_block = re.search(
        r"const AGAIN=[\s\S]*?\$\('#say'\)\.onclick=onSayClick;",
        html,
    )
    act_top_block = re.search(
        r"function act\(t\)\{\n([\s\S]*?)\n  inK=",
        html,
    )
    act_bot_block = re.search(
        r"  let moving=false;\n([\s\S]*?mouth\.scale\.y=[^\n]+;)\}",
        html,
    )

    assert dlg_block, "dlg/say/reveal 블록을 찾을 수 없습니다"
    assert next_hello_block, "nextHello() 함수를 찾을 수 없습니다"
    assert eat_and_click_block, "EAT()/onSayClick 블록을 찾을 수 없습니다"
    assert act_top_block, "act() 상단 전환 블록을 찾을 수 없습니다"
    assert act_bot_block, "act() 하단 대사/입 애니메이션 블록을 찾을 수 없습니다"

    script = f"""
class FakeClassList {{
  constructor(initial = '') {{
    this.set = new Set(initial.split(/\\s+/).filter(Boolean));
  }}
  add(...names) {{ names.forEach((n) => this.set.add(n)); }}
  remove(...names) {{ names.forEach((n) => this.set.delete(n)); }}
  toggle(name, force) {{
    if (force === undefined) {{
      if (this.set.has(name)) {{ this.set.delete(name); return false; }}
      this.set.add(name); return true;
    }}
    if (force) this.set.add(name); else this.set.delete(name);
    return !!force;
  }}
  contains(name) {{ return this.set.has(name); }}
}}

class FakeEl {{
  constructor(id, cls = '') {{
    this.id = id;
    this.classList = new FakeClassList(cls);
    this.textContent = '';
    this.onclick = null;
    this.focused = 0;
  }}
  focus() {{ this.focused++; }}
}}

const layers = ['title', 'talk', 'order', 'cook', 'out', 'receipt', 'book', 'board'].map((id) => new FakeEl(id, 'layer'));
const nodes = Object.fromEntries(layers.map((n) => ['#' + n.id, n]));
nodes['#say'] = new FakeEl('say', 'px');
nodes['#who'] = new FakeEl('who', 'tag');
nodes['#line'] = new FakeEl('line');
nodes['#told'] = new FakeEl('told', 'sr');
nodes['#eat'] = new FakeEl('eat', 'big bob');

const $ = (s) => nodes[s];
globalThis.document = {{
  querySelectorAll: (s) => (s === '.layer' ? layers : []),
}};
const layer = (id) => document.querySelectorAll('.layer').forEach((e) => e.classList.toggle('on', e.id === id));

const CARD = 3.1;
const slow = 100;
let spoke = 0, phase = 'title', t0 = 0, clock = 0;
let cur = {{ sight: '따뜻한 김이 모락모락.. 한 숟갈 떠 볼까.', bite: '속이 사르르 풀리는 깊은 국물 맛이다.' }};
let evening = {{ visit: 'v1', hello: '', next: '', helloMemory: null, word: '…뜨겁습니다.', line: '', remembered: null, ready: false, late: false, since: 0 }};
const mouth = {{ scale: {{ y: 1 }} }};
const events = [];
const sound = {{
  serve() {{ events.push('sound.serve'); }},
  bite() {{ events.push('sound.bite'); }},
  pick() {{ events.push('sound.pick'); }},
}};
const recalls = [];
const recall = (m) => {{ recalls.push(m); }};
const dur = () => 0;
const after = () => 'serve';

{dlg_block.group(0)}
{next_hello_block.group(0)}

function go(p) {{
  phase = p;
  t0 = clock;
  resetDlg();
  cue.chop = ''; cue.plate = 0; cue.serve = false; cue.bite1 = cue.bite2 = cue.past = false;
  $('#talk').classList.remove('ready');
  $('#talk').classList.toggle('ask', p === 'wait');
  if (p === 'hello') {{ layer(''); spoke = clock; }}
  else if (p === 'order') {{ layer('order'); }}
  else if (p === 'ok') {{}}
  else if (p === 'walk') {{ layer(''); }}
  else if (p === 'serve') {{ layer(''); }}
  else if (p === 'wait') {{ layer(''); }}
  else if (p === 'eat') {{ layer(''); }}
  else if (p === 'receipt') {{ layer('receipt'); }}
  events.push('go:' + p);
}}

{eat_and_click_block.group(0)}

$('#eat').onclick = () => {{ if (phase === 'wait') {{ sound.pick(); go('eat'); }} }};

function tick(t) {{
  clock = t;
  {act_top_block.group(1)}
  const eat = phase === 'eat', give = phase === 'serve';
  let moving = false;
  {act_bot_block.group(1)}
}}

function assert(cond, msg) {{
  if (!cond) throw new Error(msg);
}}

// =========================================================================
// 1. phase === 'hello' — 대기('……') + 단골 2줄(e < 1.8 1차 클릭 포함)
// =========================================================================
clock = 0;
evening = {{ visit: 'v1', hello: '', next: '', helloMemory: {{ ago: '3일 전' }}, word: '…뜨겁습니다.', line: '', remembered: null, ready: false, late: false, since: 0 }};
go('hello');

// 1-a) 서버 응답 전('……' 대기 중): 클릭해도 넘어가지 않고 진행 화살표(#say.more) 없음
tick(2.0);
assert($('#line').textContent === '……', 'waiting hello should show ……');
assert(!$('#say').classList.contains('more'), 'waiting …… must not show .more indicator');
$('#say').onclick();
assert(phase === 'hello' && $('#line').textContent === '……', 'clicking during …… must not advance');

// 1-b) 단골 2줄: e < 1.8 상태에서 evening.hello 도착 후 1차 클릭 → 즉시 100% 표시, nextHello() 금지
clock = 10.0;
const line1 = '…또 오셨네요. 밖이 꽤 춥지요.';
const line2 = '사흘 전에 드신 김치찌개가 생각나네요.';
evening = {{ visit: 'v2', hello: line1, next: line2, helloMemory: {{ ago: '3일 전' }}, word: '…뜨겁습니다.', line: '', remembered: null, ready: false, late: false, since: 0 }};
go('hello');
tick(10.6); // e = 0.6 < 1.8
assert(!$('#talk').classList.contains('on'), 'before 1.8s talk layer is hidden');
$('#say').onclick(); // 1차 클릭 (카메라 대기 중 스킵)
assert(phase === 'hello', 'hello 1st click must stay in hello');
assert(evening.hello === line1 && evening.next === line2, 'hello 1st click must NOT call nextHello()');
assert($('#line').textContent === line1, 'hello 1st click must immediately show 100% of line 1');
assert($('#say').classList.contains('more'), 'completed line 1 must show .more indicator');
assert(mouth.scale.y === 1, 'mouth animation must stop after skip');

// 다음 프레임들에서도 바로 자동 넘김되지 않아야 함
for (const dt of [0.1, 0.5, 1.0, 1.5]) {{
  tick(10.6 + dt);
  assert(phase === 'hello' && evening.hello === line1, `line 1 must not auto-advance after +${{dt}}s`);
  assert($('#line').textContent === line1, `line 1 must stay 100% visible after +${{dt}}s`);
  assert(mouth.scale.y === 1, 'mouth must stay closed while skipped');
}}

// 2차 클릭 → 2번째 인사 줄로 전환 + 스킵 상태 초기화
$('#say').onclick();
assert(phase === 'hello', '2nd click on line 1 must stay in hello for line 2');
assert(evening.hello === line2 && evening.next === '', '2nd click must advance to line 2');
assert(!$('#say').classList.contains('more'), 'line 2 must start with .more off');

// 2번째 줄 타이핑 도중 확인 (홀수 틱에서 입 움직임 확인)
tick(12.625); // clock - spoke = 0.525s (~5 chars), floor(12.625*8)=101(odd)
assert($('#line').textContent.length < line2.length, 'line 2 should be partially typed');
assert(mouth.scale.y === 3, 'mouth should animate while keeper is typing line 2');
assert(!$('#say').classList.contains('more'), 'typing line 2 must not show .more');

// 2번째 줄 1차 클릭 → 100% 즉시 표시, order로 넘어가지 않음
$('#say').onclick();
assert(phase === 'hello', 'line 2 1st click must stay in hello');
assert($('#line').textContent === line2, 'line 2 1st click must show 100% text');
assert($('#say').classList.contains('more'), 'line 2 after skip must show .more');
assert(mouth.scale.y === 1, 'mouth must stop immediately on skip');

// 다음 프레임에서도 바로 order로 튀지 않음
for (const dt of [0.1, 0.6, 1.4]) {{
  tick(12.625 + dt);
  assert(phase === 'hello' && $('#line').textContent === line2, `line 2 must not auto-advance after +${{dt}}s`);
  assert(mouth.scale.y === 1, 'mouth must remain still');
}}

// 2번째 줄 2차 클릭 → order로 이동
$('#say').onclick();
assert(phase === 'order', '2nd click on final hello line must transition to order');

// =========================================================================
// 2. phase === 'hello' — 첫 방문 1줄 (타이핑 중 스킵 + 자연 완료 1클릭)
// =========================================================================
clock = 30.0;
const firstLine = '…어서 오세요. 오늘 하루는 어떠셨나요.';
evening = {{ visit: 'v3', hello: firstLine, next: '', helloMemory: null, word: '…뜨겁습니다.', line: '', remembered: null, ready: false, late: false, since: 0 }};
go('hello');
tick(31.7); // e = 1.7 < 1.8
tick(32.1); // e = 2.1, spoke was 31.7 -> 0.4s elapsed (~4 chars)
assert($('#line').textContent.length < firstLine.length, 'first-visit greeting should be typing');
$('#say').onclick(); // 1차 클릭 → 스킵
assert(phase === 'hello' && $('#line').textContent === firstLine, '1st click must reveal full first-visit greeting');
tick(32.2);
assert(phase === 'hello' && $('#line').textContent === firstLine, 'must not auto-advance right after skip');
$('#say').onclick(); // 2차 클릭 → order
assert(phase === 'order', '2nd click on first-visit greeting must go to order');

// 자연 완료 후 단일 클릭은 즉시 넘어가야 함
clock = 40.0;
evening.hello = '…어서 오세요.';
evening.next = '';
go('hello');
tick(41.7);
tick(42.6); // 0.9s * 11 = 9 >= 8 -> 자연 완료
assert($('#line').textContent === '…어서 오세요.' && $('#say').classList.contains('more'), 'natural finish should show full text and .more');
$('#say').onclick();
assert(phase === 'order', 'single click after natural completion must advance immediately');

// =========================================================================
// 3. phase === 'ok' ("…잠시만 기다려 주세요.")
// =========================================================================
clock = 50.0;
go('ok');
tick(50.375); // e = 0.375s (~4 chars), floor(50.375*8)=403(odd)
assert($('#line').textContent.length < OK_LINE.length, 'ok should be typing');
assert(mouth.scale.y === 3, 'mouth should move while typing ok');
assert(!$('#say').classList.contains('more'), 'ok typing must hide .more');

// 1차 클릭 → 전체 표시, walk로 넘어가지 않음
$('#say').onclick();
assert(phase === 'ok', 'ok 1st click must stay in ok');
assert($('#line').textContent === OK_LINE, 'ok 1st click must show full OK_LINE');
assert($('#say').classList.contains('more'), 'ok skipped must show .more');
assert(mouth.scale.y === 1, 'mouth must stop in ok');

// 다음 프레임에서도 자동 넘김되지 않음
for (const dt of [0.1, 0.8, 1.6]) {{
  tick(50.375 + dt);
  assert(phase === 'ok' && $('#line').textContent === OK_LINE, `ok must stay visible after +${{dt}}s`);
}}

// 2차 클릭 → walk
$('#say').onclick();
assert(phase === 'walk', 'ok 2nd click must go to walk');

// ok 말미(1.15s) 스킵 시 2.8s 경계에서도 최소 읽기 여유 확보 확인
clock = 60.0;
go('ok');
tick(61.15); // 12/13 chars
assert($('#line').textContent.length < OK_LINE.length, 'ok at 1.15s still has 1 char left');
$('#say').onclick();
assert(phase === 'ok' && $('#line').textContent === OK_LINE);
tick(62.9); // e = 2.9 > 2.8이지만 스킵 후 1.75s < 2.0s이므로 유지
assert(phase === 'ok', 'ok skip near end must hold past 2.8s for reading margin');
$('#say').onclick();
assert(phase === 'walk', '2nd click advances ok to walk');

// =========================================================================
// 4. phase === 'serve' (e > 2 시작)
// =========================================================================
clock = 70.0;
evening.word = '…뜨겁습니다.';
go('serve');
tick(71.5); // e = 1.5 <= 2
$('#say').onclick();
assert(phase === 'serve' && !$('#talk').classList.contains('on'), 'serve click before e=2 must be ignored');

tick(72.125); // e = 2.125 > 2 (~1 char), floor(72.125*8)=577(odd)
assert(events.filter((x) => x === 'sound.serve').length === 1, 'sound.serve should fire once');
assert($('#line').textContent.length < evening.word.length, 'serve should be typing at e=2.125');
assert(mouth.scale.y === 3, 'mouth should animate in serve');

// 1차 클릭 → 전체 표시, wait로 안 넘어감
$('#say').onclick();
assert(phase === 'serve', 'serve 1st click must stay in serve');
assert($('#line').textContent === evening.word, 'serve 1st click must reveal full evening.word');
assert($('#say').classList.contains('more'), 'serve skipped must show .more');
assert(mouth.scale.y === 1, 'mouth must stop after serve skip');

tick(72.3);
tick(73.2);
assert(phase === 'serve' && $('#line').textContent === evening.word, 'serve must not auto-advance after skip');

// 2차 클릭 → 오늘의 요리 카드
$('#say').onclick();
assert(phase === 'pick', 'serve 2nd click must show the dish card');

// 긴 serve 대사가 e=4.95까지 타이핑 중일 때 스킵해도 e>5 즉시 자동 넘김 방지 확인
clock = 80.0;
evening.word = '…갓 끓여 낸 국물이라 아주 뜨거우니 입천장 데이지 않게 천천히 불어 드세요.';
go('serve');
tick(84.95); // e = 4.95, 2.95*11 = 32 chars < 43 chars -> still typing!
assert($('#line').textContent.length < evening.word.length, 'long serve word should still be typing at 4.95s');
$('#say').onclick();
assert(phase === 'serve' && $('#line').textContent === evening.word, '1st click at 4.95s must reveal without jumping');
tick(85.1); // e = 5.1 > 5
tick(86.2); // e = 6.2 > 5, still < 84.95 + 2 = 86.95
assert(phase === 'serve' && $('#line').textContent === evening.word, 'serve must hold past e=5 after late skip');
$('#say').onclick();
assert(phase === 'pick', '2nd click advances serve to the dish card');
tick(clock + CARD - 0.1);
assert(phase === 'pick' && !$('#out').classList.contains('bye'), 'the dish card must stay for CARD seconds');
tick(clock + 0.2);
assert(phase === 'pick' && $('#out').classList.contains('bye'), 'the dish card must start to fade');
tick(clock + 0.5);
assert(phase === 'wait', 'the dish card must lead to wait');

// =========================================================================
// 5. phase === 'wait' (손님 생각 cur.sight + #eat 버튼)
// =========================================================================
clock = 90.0;
cur.sight = '따뜻한 김이 모락모락.. 얼른 한 숟갈 떠 볼까.';
const expectedSight = '따뜻한 김이 모락모락..\\n얼른 한 숟갈 떠 볼까.';
const prevFocus = $('#eat').focused;
go('wait');
tick(90.9); // e = 0.9 -> e - 0.5 = 0.4s (~4 chars)
assert($('#line').textContent.length < expectedSight.length, 'wait should be typing');
assert(!$('#talk').classList.contains('ready'), '#talk.ready must be off while typing in wait');
assert(!$('#say').classList.contains('more'), 'wait must never show .more');

// 1차 클릭 → cur.sight 전체 표시 + #talk.ready 활성화 + #eat 포커스, eat으로 강제 진행 금지
$('#say').onclick();
assert(phase === 'wait', 'wait 1st click must stay in wait');
assert($('#line').textContent === expectedSight, 'wait 1st click must show full cur.sight');
assert($('#talk').classList.contains('ready'), 'wait 1st click must add #talk.ready');
assert($('#eat').focused === prevFocus + 1, 'wait 1st click must focus #eat');
assert(!$('#say').classList.contains('more'), 'wait must keep .more hidden even when full');

// 완료 상태에서 #say 2차 클릭 → 여전히 wait 유지 (실수로 먹기 진행 방지)
tick(91.1);
$('#say').onclick();
assert(phase === 'wait' && $('#line').textContent === expectedSight, '2nd click on #say in wait must NOT force eat');
assert(!$('#say').classList.contains('more'), 'wait .more stays hidden');

// wait 초반(e <= 0.5) 1차 클릭도 즉시 전체 표시 + #talk.ready 활성화 검증
const prevFocus2 = $('#eat').focused;
clock = 95.0;
go('wait');
tick(95.2); // e = 0.2 <= 0.5
assert(!$('#talk').classList.contains('ready'), 'wait before 0.5s must not be ready');
$('#say').onclick();
assert(phase === 'wait' && $('#line').textContent === expectedSight && $('#talk').classList.contains('ready'), 'early wait click must reveal and ready');
assert($('#eat').focused === prevFocus2 + 1, 'early wait click must focus #eat');
tick(95.3);
assert(phase === 'wait' && $('#line').textContent === expectedSight, 'early wait click must stay revealed');

// [먹는다] 버튼 클릭 시에만 eat으로 진행
$('#eat').onclick();
assert(phase === 'eat', 'clicking #eat must transition to eat');

// =========================================================================
// 6. phase === 'eat' — 3구간 + evening.late('……') + 경계/사운드 큐 검증
// =========================================================================
clock = 100.0;
cur.bite = '첫 숟갈에 뜨끈한 국물이 속 끝까지 부드럽게 내려가는 느낌이 든다.';
evening.line = '오늘 하루 애쓰셨습니다. 이 국물 한 그릇에 무거운 마음까지 같이 풀렸으면 좋겠네요.';
evening.ready = false;
evening.late = false;
evening.since = 95.0;
evening.remembered = {{ ago: '일주일 전' }};
const biteBefore = events.filter((x) => x === 'sound.bite').length;
go('eat');

// 6-a) 구간 0 [0, 1.6] (첫 숟갈 무대사)
tick(101.0); // e = 1.0
$('#say').onclick();
assert(clock - t0 === 1.0, 'clicking during silent eat segment 0 must not shift timeline');
tick(101.5); // e = 1.5 >= 1.45 -> bite1 발동
assert(events.filter((x) => x === 'sound.bite').length === biteBefore + 1, 'cue.bite1 must fire once');

// 6-b) 구간 1 [1.6, 5.2, '나', cur.bite] — 말미(e=5.05) 타이핑 중 1차 클릭 → 구간 끝 보류 + 2차 클릭 넘김
tick(105.05); // e = 5.05, 3.55*11 = 39 chars (length 37? wait check!)
// 정확히 타이핑 중이 되도록 cur.bite 길이가 37자 -> 3.55*11=39 >= 37! 더 긴 문장으로 구간 말미 테스트
cur.bite = '첫 숟갈을 입에 넣자마자 뜨끈하고 구수한 국물이 속 끝까지 천천히 부드럽게 내려가는 느낌이 든다.';
clock = 110.0;
go('eat');
tick(111.5); // bite1
const biteCount1 = events.filter((x) => x === 'sound.bite').length;
tick(115.05); // e = 5.05, (5.05-1.6+0.1)*11 = 39 < 54
assert($('#line').textContent.length < cur.bite.length, 'eat seg 1 should still be typing at e=5.05');
assert(!$('#say').classList.contains('more'), 'eat seg 1 typing must hide .more');

$('#say').onclick(); // 1차 클릭 → 100% 표시, 5.2로 안 넘어감
assert(phase === 'eat' && clock - t0 < 5.2, 'eat seg 1 1st click must not jump to 5.2');
assert($('#line').textContent === cur.bite, 'eat seg 1 1st click must show 100% cur.bite');
assert($('#say').classList.contains('more'), 'eat seg 1 skipped must show .more');

// 다음 프레임들(+0.2s, +1.0s)에서 5.2를 넘지 않고 안정적으로 표시 + bite1 재발동 없음
tick(115.25);
assert(clock - t0 < 5.2 && $('#line').textContent === cur.bite, 'eat seg 1 must hold before 5.2 at +0.2s');
assert(!evening.late, 'evening.late must not trigger while seg 1 is held');
tick(116.05);
assert(clock - t0 < 5.2 && $('#line').textContent === cur.bite, 'eat seg 1 must hold before 5.2 at +1.0s');
assert(events.filter((x) => x === 'sound.bite').length === biteCount1, 'bite1 must not re-fire during hold');

// 2차 클릭 → 5.2 이후로 깔끔히 넘김
$('#say').onclick();
assert(clock - t0 >= 5.2, 'eat seg 1 2nd click must advance past 5.2');
assert(!$('#talk').classList.contains('on'), 'bubble should hide when advancing to silent pause');

// 6-c) evening.late ('……' 대기 중) → 클릭해도 넘기지 않고 대기 유지
tick(116.6); // e >= 5.6, evening.ready=false -> late=true, e pinned at 5.6
assert(evening.late === true, 'evening.late should activate when remark not ready');
assert($('#line').textContent === '……', 'late wait should display ……');
assert(!$('#say').classList.contains('more'), 'late …… must not show .more');
const t0DuringLate = t0;
$('#say').onclick();
assert(t0 === t0DuringLate && evening.late === true && $('#line').textContent === '……', 'clicking during late …… must keep waiting');

// 응답 도착 후 seg 3 진입
evening.ready = true;
tick(116.7); // late 해제 + silent [5.2, 5.8]
assert(evening.late === false, 'evening.late should clear once ready');
const recallsBefore = recalls.length;

// 6-d) 구간 3 [5.8, AGAIN(12.2), '주인장', evening.line] — 타이핑 중 1차 클릭 + AGAIN 경계 보류 + 2차 클릭 넘김
// 현재 e = 5.7 -> +0.5s => e = 6.2 (seg 3 초반 타이핑)
tick(117.225); // e = 6.225, floor(117.225*8)=937(odd)
assert(recalls.length === recallsBefore + 1 && recalls[recalls.length - 1] === evening.remembered, 'the past receipt must drop once, when the keeper speaks');
assert($('#line').textContent.length < evening.line.length, 'eat seg 3 should be typing');
assert(mouth.scale.y === 3, 'keeper mouth should animate during seg 3 typing');

// AGAIN 바로 직전(e = 12.05) 상황도 별도 검증하기 전에, 먼저 e=6.225에서 1차 클릭 → 스킵 검증
$('#say').onclick();
assert(clock - t0 < AGAIN && $('#line').textContent === evening.line, 'eat seg 3 1st click must reveal full remark');
assert($('#say').classList.contains('more'), 'eat seg 3 skipped must show .more');
assert(mouth.scale.y === 1, 'mouth must stop after seg 3 skip');
tick(117.425);
assert(clock - t0 < AGAIN && $('#line').textContent === evening.line, 'eat seg 3 must stay visible after skip');
assert(mouth.scale.y === 1, 'mouth stays closed');

// 긴 대사가 AGAIN 직전(e=12.05)에 스킵되어도 AGAIN(12.2) 넘지 않고 bite2 조기 발동 없음 검증
const longRemark = '가게 문 열고 들어오실 때부터 표정이 무거워 보였는데 이렇게 따뜻한 국물 한 그릇 다 비우고 나시면 조금은 한결 가벼워지실 겁니다.';
evening.line = longRemark;
t0 = clock - 12.05;
resetDlg();
tick(clock); // e = 12.05, (12.05-5.8+0.1)*11 = 69 < 73 -> 아직 타이핑 중!
assert($('#line').textContent.length < longRemark.length, 'long remark should still be typing at e=12.05');
$('#say').onclick(); // 1차 클릭
assert(clock - t0 < AGAIN && $('#line').textContent === longRemark, 'late seg 3 1st click must reveal without jumping to AGAIN');
tick(clock + 0.3);
tick(clock + 0.9);
assert(clock - t0 < AGAIN && $('#line').textContent === longRemark, 'late seg 3 skip must hold before AGAIN');
assert(!cue.bite2 && events.filter((x) => x === 'sound.bite').length === biteCount1, 'cue.bite2 must NOT fire while holding seg 3');

// 2차 클릭 → AGAIN(12.2) 이후 2번째 숟갈 구간으로 깔끔히 넘김
$('#say').onclick();
assert(clock - t0 >= AGAIN && clock - t0 < BYE, 'eat seg 3 2nd click must advance to 2nd bite [AGAIN, BYE)');
assert(!$('#talk').classList.contains('on'), 'bubble must hide during 2nd bite');

// 2번째 숟갈 사운드 큐 정상 발동 확인
tick(clock + 1.5); // e >= AGAIN + 1.45
assert(cue.bite2 === true && events.filter((x) => x === 'sound.bite').length === biteCount1 + 1, 'cue.bite2 must fire once during 2nd bite');

// 6-e) 구간 5 [BYE(15.3), DARK(17.5), '주인장', '…또 오세요.']
tick(clock + 1.8); // e ~= 15.5 (seg 5 타이핑 중: (15.5-15.3+0.1)*11 = 3 < 7)
assert(clock - t0 >= BYE && clock - t0 < DARK, 'should be inside farewell segment [BYE, DARK)');
assert($('#line').textContent.length < '…또 오세요.'.length, 'farewell should be partially typed');
assert(!$('#say').classList.contains('more'), 'farewell typing must hide .more');

// 1차 클릭 → '…또 오세요.' 100% 즉시 표시, DARK로 안 넘어감
$('#say').onclick();
assert(phase === 'eat' && clock - t0 < DARK, 'farewell 1st click must not jump to DARK');
assert($('#line').textContent === '…또 오세요.', 'farewell 1st click must reveal full farewell');
assert($('#say').classList.contains('more'), 'farewell skipped must show .more');
assert(mouth.scale.y === 1, 'mouth must stop after farewell skip');

// 다음 프레임에서도 receipt로 튀지 않고 유지 (DARK 직전까지 지나도 2초 보류 확인)
tick(clock + 0.5);
assert(phase === 'eat' && clock - t0 < DARK && $('#line').textContent === '…또 오세요.', 'farewell must stay visible at +0.5s');
tick(clock + 1.2); // +1.7s < 2.0s -> 원래라면 e > 17.5였으나 DARK 직전에서 안전 보류
assert(phase === 'eat' && clock - t0 < DARK && $('#line').textContent === '…또 오세요.', 'farewell must hold before DARK during reading window');

// 2차 클릭 → DARK(17.5) 이후로 넘김 → 페이드 후 receipt 진입
$('#say').onclick();
assert(clock - t0 >= DARK, 'farewell 2nd click must advance past DARK');
assert(!$('#talk').classList.contains('on'), 'bubble must hide after farewell 2nd click');
tick(clock + 0.6); // e > DARK + 0.55
assert(phase === 'receipt', 'after DARK + 0.55s eat must transition to receipt');

// =========================================================================
// 7. 스킵 후 2차 클릭 없이 기다렸을 때 정상 자동 넘김 + 다음 구간 스킵 상태 초기화 검증
// =========================================================================
clock = 200.0;
cur.bite = '부드럽고 고소한 첫 입이 입안 가득 퍼진다.';
evening.line = '천천히 음미하면서 드셔 보세요.';
evening.ready = true;
evening.late = false;
go('eat');
tick(202.0); // seg 1 typing
$('#say').onclick(); // 1차 클릭 스킵
assert($('#line').textContent === cur.bite && dlg.skip === true);
tick(204.2); // 2초 보류 만료 (still < 5.2)
tick(205.4); // seg 2 silent -> resetDlg()
assert(!$('#talk').classList.contains('on') && dlg.skip === false, 'silent segment must reset skip state');
tick(206.0); // seg 3 (e = 6.0 -> e - 5.8 + 0.1 = 0.3s -> ~3 chars, 새로 타이핑 시작!)
assert($('#line').textContent.length < evening.line.length && dlg.skip === false, 'seg 3 must start fresh typing after seg 1 skip');

console.log('ALL_DIALOGUE_CLICK_TESTS_PASSED');
"""

    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, f"Node.js 대화 클릭 테스트 실패:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    assert "ALL_DIALOGUE_CLICK_TESTS_PASSED" in res.stdout
