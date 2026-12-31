"""메뉴를 묻지 않는 식당. 만드는 요리는 음식을 받은 뒤 '오늘의 요리' 카드에서 처음 공개."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cafe"))

from dishes import load_menu  # noqa: E402

HTML = (ROOT / "cafe/static/index.html").read_text(encoding="utf-8")


def block(start: str, end: str) -> str:
    begin = HTML.index(start)
    return HTML[begin:HTML.index(end, begin)]


def test_guest_is_never_asked_to_choose():
    for gone in ('id="menu"', "주인장 추천", "주문한다", "메뉴판"):
        assert gone not in HTML, gone
    assert "make(d.pick)" in block("async function tell()", "async function make(")          # 주인장이 정한 요리 하나로 바로 이동


def test_cooking_captions_never_name_the_dish():
    """자막에 요리 이름 노출 금지 (받기 전에 알게 됨). 요리를 추가할 때도 동일."""
    for dish in load_menu().values():
        shown = dish.public()
        captions = [*shown["scenes"], *(act["name"] for act in shown["look"]["acts"])]
        assert not [line for line in captions if dish.name.replace(" ", "") in line.replace(" ", "")], dish.name


def test_dish_is_named_only_after_it_is_handed_over():
    """차례: 주방으로 → 조리 → 건네기 → 카드 → 먹기 전."""
    act = block("function act(t){", "inK=")
    for step in ("phase==='walk'&&e>7)nx('k1')", "phase==='serve'&&e>5&&clock>=dlg.until)nx('pick')", "if(e>CARD+.5)nx('wait')"):
        assert step in act, step
    assert "after=p=>path()[path().indexOf(p)+1]||'serve'" in HTML
    assert HTML.count("layer('out')") == 1 and "layer('out')" in block("else if(p==='pick'){", "\n")


def test_what_the_menu_board_used_to_warn_about_is_still_told():
    tell = block("async function tell()", "async function make(")
    assert "d.missed?MISSED" in tell and "지금은 AI가 답하지 못해" in tell
    assert "알레르기가 있는 재료를 알아듣지 못했습니다" in HTML
    assert "evening.missed" in block("function paper(", "function rear(")                    # 레시피를 펴기 직전에 한 번 더 표시


def test_past_receipt_drops_when_the_keeper_speaks():
    assert "recall(" not in block("async function tell()", "async function make(")
    assert "recall(evening.remembered||evening.past)" in HTML


def test_send_button_does_not_flash_back_before_the_keeper_answers():
    """생각이 끝나면 [말한다] 재활성화. 주인장이 답하러 갈 때 적는 칸을 바로 치우지 않으면 순간 노출."""
    assert "layer('')" in block("else if(p==='ok'){", "else if(p==='walk')")
