"""추론을 넣기 전과 넣은 뒤, 그리고 에이전트 루프와 단발 AI를 같은 문장으로 비교.

  python cafe/evaluate.py            손님 말 그대로 찾기 / 속뜻을 풀고 찾기 (문장마다 AI 한 번)
  python cafe/evaluate.py --pick     에이전트 루프 주인장이 고르는 것까지 (문장마다 AI 두세 번)
  python cafe/evaluate.py --one-shot 1차 코드 검색 1회 뒤 menu 도구만으로 단발 AI 고르기
  python cafe/evaluate.py --compare  같은 문장에 대해 에이전트 루프(--pick)와 단발 AI(--one-shot)를 나란히 비교
  python cafe/evaluate.py --more     앞서 하다 만 것을 이어서
  python cafe/evaluate.py --again    AI를 부르지 않고, 저장해 둔 속뜻으로 순위만 다시 (찾는 방식을 바꿨을 때)

정답은 data/test_sentences.json에 미리 작성. 결과는 data/test_result.json에 저장.
서버와 다른 폴더(store_test)를 쓰므로 서버를 켠 채 실행 가능.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from datetime import datetime

import config
import safety
from dishes import load_menu
from embed import Embedder
from keeper import Keeper, Visit
from kitchen import Kitchen
from llm import LLM, LLMError
from memory import Memory
from store import Store
from think import plain, think

SENTENCES, RESULT = config.DATA / "test_sentences.json", config.DATA / "test_result.json"
NOW = datetime(2026, 12, 22, 19, 30)          # 날짜와 시각 고정 (답에 주는 영향 방지)


def place_of(names: list[str], good: list[str]) -> int:
    """알맞은 요리가 처음 나온 차례. 없으면 0."""
    return next((i for i, name in enumerate(names, 1) if name in good), 0)


def share(places: list[int], within: int) -> str:
    hit = sum(1 for place in places if 0 < place <= within)
    return f"{hit}/{len(places)} ({hit / len(places):.0%})" if places else "-"


def rate(places: list[int], within: int) -> float | None:
    if not places:
        return None
    return sum(1 for place in places if 0 < place <= within) / len(places)


def pick_failed(answer: dict) -> bool:
    """AI가 요리를 끝까지 고르지 못하고 끊긴 경우, 점수 폴백/비메뉴 응답으로 넘어간 경우 True."""
    if answer.get("kind") != "menu":
        return True
    if answer.get("cut"):
        return True
    return any(step.get("name") == "점수로 고르기" for step in answer.get("trace", []))


def ordered_dishes(answer: dict) -> list[str]:
    """메뉴 응답에서 권할 요리(pick)를 맨 앞에 둔 요리 이름 목록."""
    if answer.get("kind") != "menu":
        return []
    pick = answer.get("pick")
    return [d["name"] for d in sorted(answer.get("dishes", []), key=lambda d: d["id"] != pick)]


def evaluate_pick(keeper: Keeper, text: str, now: datetime = NOW, *, one_shot: bool = False) -> tuple[list[str], bool, float]:
    """한 문장에 대해 주인장 고르기를 실행하고 (요리 목록, ai_failed 여부, 소요 초) 반환."""
    start = time.monotonic()
    answer = keeper.order(Visit("시험"), text, now, one_shot=one_shot)
    return ordered_dishes(answer), pick_failed(answer), round(time.monotonic() - start, 1)


def is_failed(row: dict, key: str) -> bool:
    """주어진 고르기 결과(picked / one_shot)가 AI 실패·폴백 문장인가."""
    if key == "picked":
        return bool(row.get("picked_failed", row.get("ai_failed", row.get("cut", False))))
    if key == "one_shot":
        return bool(row.get("one_shot_failed", row.get("ai_failed", False)))
    return False


def summarize_failures(rows: list[dict]) -> dict[str, int]:
    """속뜻 풀기와 고르기 단계의 AI 실패(ai_failed) 건수 집계."""
    thought_failed = sum(1 for r in rows if "error" in r or (r.get("ai_failed") and "thought" not in r))
    picked_rows = [r for r in rows if "picked" in r]
    one_shot_rows = [r for r in rows if "one_shot" in r]
    picked_failed = sum(1 for r in picked_rows if is_failed(r, "picked"))
    one_shot_failed = sum(1 for r in one_shot_rows if is_failed(r, "one_shot"))
    ai_failed = sum(
        1 for r in rows
        if r.get("ai_failed") or "error" in r or ("picked" in r and is_failed(r, "picked")) or ("one_shot" in r and is_failed(r, "one_shot"))
    )
    return {
        "ai_failed": ai_failed,
        "thought_failed": thought_failed,
        "picked_total": len(picked_rows),
        "picked_failed": picked_failed,
        "one_shot_total": len(one_shot_rows),
        "one_shot_failed": one_shot_failed,
    }


def rank(kitchen: Kitchen, row: dict) -> None:
    """같은 문장을 세 가지 방식으로 검색."""
    text, thought = row["text"], row.get("thought")
    row["raw"] = [d["name"] for d in kitchen.find(text)]
    if not thought:          # AI로 풀어 보지 않은 문장은 손님 말 그대로만 검색
        return
    row["thought_out"] = [d["name"] for d in kitchen.find(thought["when_query"], thought["taste_query"])]
    row["both"] = [d["name"] for d in kitchen.find([text, thought["when_query"]], thought["taste_query"], day=[thought[k] for k in ("day_query", "when_query") if thought.get("day_query")])]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pick", action="store_true", help="에이전트 루프 주인장이 고르는 것까지 돌린다")
    parser.add_argument("--one-shot", action="store_true", help="1차 코드 검색 1회 뒤 menu 도구만으로 단발 AI가 고른다")
    parser.add_argument("--compare", action="store_true", help="같은 문장에 대해 에이전트 루프(--pick)와 단발 AI(--one-shot)를 나란히 비교한다")
    parser.add_argument("--more", action="store_true", help="test_result.json에 이미 있는 문장은 건너뛴다")
    parser.add_argument("--again", action="store_true", help="저장해 둔 속뜻으로 순위만 다시 매긴다")
    parser.add_argument("--limit", type=int, default=0, help="앞에서 몇 문장만")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    want_pick = args.pick or args.compare
    want_one_shot = args.one_shot or args.compare

    if args.limit < 0:
        parser.error("--limit은 0보다 커야 합니다")
    settings = config.load()
    result = RESULT.with_name("test_result_part.json") if args.limit else RESULT          # 일부만 실행한 결과가 전체 결과를 덮어쓰는 것 방지
    if not settings.has_llm and not args.again:
        raise SystemExit("AI가 정해지지 않았습니다. .env를 먼저 적어 주세요.")
    llm = LLM(settings.base_url, settings.model, settings.api_key, settings.effort, timeout=600) if settings.has_llm else None
    embedder = Embedder(settings.store / "menu_vectors.npz")
    embedder._load()        # macOS: 벡터DB보다 모델 먼저 로드 (순서 바뀌면 crash)
    store = Store(settings.store.parent / "store_test")
    kitchen, memory = Kitchen(store, embedder, load_menu()), Memory(store, embedder)
    keeper = Keeper(llm, kitchen, memory)
    if args.again:
        saved = json.loads(RESULT.read_text(encoding="utf-8"))
        done = {row["text"] for row in saved["items"]}
        saved["items"] += [dict(item, new=True) for item in json.loads(SENTENCES.read_text(encoding="utf-8"))["items"] if item["kind"] == "day" and item["text"] not in done]
        for row in saved["items"]:
            rank(kitchen, row)
        RESULT.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
        report(saved["items"], saved["model"])
        store.close()
        return
    items = json.loads(SENTENCES.read_text(encoding="utf-8"))["items"]
    items = items[:args.limit] if args.limit else items

    known = {line for dish in kitchen.menu.values() for line in dish.days + dish.when}      # 요리표에 똑같이 적힌 문장은 별도 집계
    saved = json.loads(RESULT.read_text(encoding="utf-8")) if args.more and RESULT.is_file() else {"items": []}
    if args.more and saved.get("model", settings.model) != settings.model:
        raise SystemExit(f"저장된 결과는 {saved['model']}로 계산한 것이라 {settings.model}과 섞을 수 없습니다. --more 없이 처음부터 돌려 주세요.")
    rows = saved["items"]

    def is_done(row: dict) -> bool:
        if "thought" not in row:
            return False
        if row.get("kind") != "day":
            return True
        if want_pick and "picked" not in row:
            return False
        if want_one_shot and "one_shot" not in row:
            return False
        return True

    done = {row["text"] for row in rows if is_done(row)}
    rows, items = [row for row in rows if row["text"] in done], [item for item in items if item["text"] not in done]
    for number, item in enumerate(items, 1):
        text, row = item["text"], dict(item)
        row["new"] = text not in known
        row["kind_code"] = "care" if safety.is_crisis(text) else plain(text)["kind"]
        start = time.monotonic()
        try:
            row["thought"] = thought = think(llm, text, NOW)
        except LLMError as error:
            row["error"] = str(error)
            row["ai_failed"] = True
            rows.append(row)
            print(f"{number:>2}/{len(items)} {text}: 실패 {error}", flush=True)
            continue
        row["seconds"] = round(time.monotonic() - start, 1)
        rank(kitchen, row)
        row["ai_failed"] = False
        if item["kind"] == "day":
            if want_pick:
                picked, picked_fail, picked_sec = evaluate_pick(keeper, text, NOW, one_shot=False)
                row["picked"], row["picked_failed"], row["picked_seconds"] = picked, picked_fail, picked_sec
                if picked_fail:
                    row["cut"] = True
            if want_one_shot:
                one_shot_dishes, os_fail, os_sec = evaluate_pick(keeper, text, NOW, one_shot=True)
                row["one_shot"], row["one_shot_failed"], row["one_shot_seconds"] = one_shot_dishes, os_fail, os_sec
            row["ai_failed"] = bool(row.get("picked_failed", False) or row.get("one_shot_failed", False))
        rows.append(row)
        good = item.get("good", [])
        extra = ""
        if "picked" in row:
            extra += f" -> 주인장 {row['picked']}" + (" [AI실패]" if row.get("picked_failed") else "")
        if "one_shot" in row:
            extra += f" -> 단발 {row['one_shot']}" + (" [AI실패]" if row.get("one_shot_failed") else "")
        print(f"{number:>2}/{len(items)} {text} [{thought['kind']}] 그대로 {row['raw'][0]}({place_of(row['raw'], good)}) -> 풀어서 {row['thought_out'][0]}({place_of(row['thought_out'], good)}) -> 둘 다 {row['both'][0]}({place_of(row['both'], good)}){extra}", flush=True)
        result.write_text(json.dumps({"model": settings.model, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "items": rows}, ensure_ascii=False, indent=1), encoding="utf-8")

    report(rows, settings.model)
    store.close()


def _print_comparison(rows: list[dict]) -> None:
    """에이전트 루프(--pick)와 단발 AI(--one-shot) 결과를 나란히 비교 출력."""
    paired = [r for r in rows if "picked" in r and "one_shot" in r and r.get("kind") == "day"]
    if not paired:
        return
    agent_ok = [r for r in paired if not is_failed(r, "picked")]
    os_ok = [r for r in paired if not is_failed(r, "one_shot")]
    both_ok = [r for r in paired if not is_failed(r, "picked") and not is_failed(r, "one_shot")]
    agent_places = [place_of(r["picked"], r["good"]) for r in agent_ok]
    os_places = [place_of(r["one_shot"], r["good"]) for r in os_ok]
    agent_fail = len(paired) - len(agent_ok)
    os_fail = len(paired) - len(os_ok)
    agent_secs = [r["picked_seconds"] for r in paired if "picked_seconds" in r]
    os_secs = [r["one_shot_seconds"] for r in paired if "one_shot_seconds" in r]
    agent_time = f"  가운데값 {statistics.median(agent_secs):.1f}초" if agent_secs else ""
    os_time = f"  가운데값 {statistics.median(os_secs):.1f}초" if os_secs else ""
    print(f"\n[에이전트 루프 vs 단발 AI 비교] {len(paired)}개 (양쪽 모두 AI 성공 {len(both_ok)}개)")
    print(f"  {'에이전트 루프(--pick)':<18} 첫째가 알맞음 {share(agent_places, 1):<12} 셋 안에 있음 {share(agent_places, 3):<12} ai_failed {agent_fail}/{len(paired)}{agent_time}")
    print(f"  {'단발 AI(--one-shot)':<18} 첫째가 알맞음 {share(os_places, 1):<12} 셋 안에 있음 {share(os_places, 3):<12} ai_failed {os_fail}/{len(paired)}{os_time}")
    r1_a, r1_o = rate(agent_places, 1), rate(os_places, 1)
    r3_a, r3_o = rate(agent_places, 3), rate(os_places, 3)
    if r1_a is not None and r1_o is not None and r3_a is not None and r3_o is not None:
        only_a = sum(1 for r in both_ok if place_of(r["picked"], r["good"]) == 1 and place_of(r["one_shot"], r["good"]) != 1)
        only_o = sum(1 for r in both_ok if place_of(r["one_shot"], r["good"]) == 1 and place_of(r["picked"], r["good"]) != 1)
        both_hit = sum(1 for r in both_ok if place_of(r["picked"], r["good"]) == 1 and place_of(r["one_shot"], r["good"]) == 1)
        print(f"  {'차이(에이전트 - 단발)':<18} 첫째 {(r1_a - r1_o) * 100:+.1f}%p, 셋 안 {(r3_a - r3_o) * 100:+.1f}%p (에이전트만 첫째 적중 {only_a} / 단발만 {only_o} / 둘 다 {both_hit})")


def report(rows: list[dict], model: str) -> None:
    days = [r for r in rows if r.get("kind") == "day" and "thought" in r]
    apart = [r for r in rows if r.get("from") == "요리마다 하나"]
    days = [r for r in days if r not in apart]
    print(f"\n모델 {model}, 하루 이야기 {len(days)}문장")
    print(f"돌린 문장 {len(rows)}, 답을 받은 것 {sum('thought' in r for r in rows)}, 실패 {sum('error' in r for r in rows)}, 고르다 끊긴 것 {sum(bool(r.get('cut') or r.get('picked_failed')) for r in rows)}")
    for title, group in [("요리마다 하나씩 따로 쓴 문장", apart), ("모두", days), ("요리표에 똑같이 적힌 문장", [r for r in days if not r.get("new", True)]), ("처음 보는 문장", [r for r in days if r.get("new", True)]), ("그중 돌려 말한 문장", [r for r in days if r.get("from") == "돌려 말하기"])]:
        print(f"\n[{title}] {len(group)}개")
        for label, key in (("손님 말 그대로", "raw"), ("풀어 쓴 말만", "thought_out"), ("둘 다(지금 방식)", "both"), ("주인장이 고른 셋", "picked"), ("단발 AI 고르기", "one_shot")):
            present = [r for r in group if key in r]
            if not present:
                continue
            if key in ("picked", "one_shot"):
                ok = [r for r in present if not is_failed(r, key)]
                failed = len(present) - len(ok)
                places = [place_of(r[key], r.get("good", [])) for r in ok]
                fail_note = f"  ai_failed {failed}/{len(present)}"
            else:
                places = [place_of(r[key], r.get("good", [])) for r in present]
                fail_note = ""
            print(f"  {label:<12} 첫째가 알맞음 {share(places, 1):<12} 셋 안에 있음 {share(places, 3):<12} 여덟 안에 있음 {share(places, 8)}{fail_note}")
    _print_comparison(days + apart)
    failures = summarize_failures(rows)
    parts = [f"전체 {failures['ai_failed']}/{len(rows)}"]
    if failures["thought_failed"]:
        parts.append(f"속뜻 풀기 실패 {failures['thought_failed']}")
    if failures["picked_total"]:
        parts.append(f"주인장(--pick) {failures['picked_failed']}/{failures['picked_total']}")
    if failures["one_shot_total"]:
        parts.append(f"단발(--one-shot) {failures['one_shot_failed']}/{failures['one_shot_total']}")
    print(f"\nAI 실패(ai_failed): {', '.join(parts)}")
    kinds = [r for r in rows if "thought" in r]
    print(f"말의 종류 맞힘: AI {sum(r['thought'].get('kind') == r.get('kind') for r in kinds)}/{len(kinds)}, 코드만 {sum(r.get('kind_code') == r.get('kind') for r in kinds)}/{len(kinds)}")
    seconds = [r["seconds"] for r in rows if "seconds" in r]
    if seconds:
        print(f"속뜻 푸는 데 걸린 시간: 가운데값 {statistics.median(seconds):.1f}초, 가장 긴 것 {max(seconds):.1f}초")


if __name__ == "__main__":
    main()
