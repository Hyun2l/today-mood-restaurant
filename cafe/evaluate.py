"""추론을 넣기 전과 넣은 뒤를 같은 문장으로 견준다.

  python cafe/evaluate.py            손님 말 그대로 찾기 / 속뜻을 풀고 찾기 (문장마다 AI 한 번)
  python cafe/evaluate.py --pick     주인장이 셋을 고르는 것까지 (문장마다 AI 두세 번)
  python cafe/evaluate.py --more     앞서 하다 만 것을 이어서
  python cafe/evaluate.py --again    AI를 부르지 않고, 저장해 둔 속뜻으로 순위만 다시 (찾는 방식을 바꿨을 때)

정답은 data/test_sentences.json에 미리 적어 둔다. 결과는 data/test_result.json에 남는다.
서버와 다른 폴더(store_test)를 쓰므로 서버를 켠 채 돌려도 된다.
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
NOW = datetime(2026, 12, 22, 19, 30)          # 날짜와 시각이 답을 흔들지 않게 묶어 둔다


def place_of(names: list[str], good: list[str]) -> int:
    """알맞은 요리가 처음 나온 차례. 없으면 0."""
    return next((i for i, name in enumerate(names, 1) if name in good), 0)


def share(places: list[int], within: int) -> str:
    hit = sum(1 for place in places if 0 < place <= within)
    return f"{hit}/{len(places)} ({hit / len(places):.0%})" if places else "-"


def rank(kitchen: Kitchen, row: dict) -> None:
    """같은 문장을 세 가지로 찾는다."""
    text, thought = row["text"], row.get("thought")
    row["raw"] = [d["name"] for d in kitchen.find(text)]
    if not thought:          # AI로 풀어 보지 않은 문장은 손님 말 그대로만 찾는다
        return
    row["thought_out"] = [d["name"] for d in kitchen.find(thought["when_query"], thought["taste_query"])]
    row["both"] = [d["name"] for d in kitchen.find([text, thought["when_query"]], thought["taste_query"], day=[thought[k] for k in ("day_query", "when_query") if thought.get("day_query")])]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pick", action="store_true", help="주인장이 고르는 것까지 돌린다")
    parser.add_argument("--more", action="store_true", help="test_result.json에 이미 있는 문장은 건너뛴다")
    parser.add_argument("--again", action="store_true", help="저장해 둔 속뜻으로 순위만 다시 매긴다")
    parser.add_argument("--limit", type=int, default=0, help="앞에서 몇 문장만")
    args = parser.parse_args()

    if args.limit < 0:
        parser.error("--limit은 0보다 커야 합니다")
    settings = config.load()
    result = RESULT.with_name("test_result_part.json") if args.limit else RESULT          # 일부만 돌린 것이 온전한 결과를 덮어쓰지 않게 한다
    if not settings.has_llm and not args.again:
        raise SystemExit("AI가 정해지지 않았습니다. .env를 먼저 적어 주세요.")
    llm = LLM(settings.base_url, settings.model, settings.api_key, settings.effort, timeout=600) if settings.has_llm else None
    embedder = Embedder(settings.store / "menu_vectors.npz")
    embedder._load()        # 맥에서는 벡터DB를 연 뒤에 모델을 올리면 죽는다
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

    known = {line for dish in kitchen.menu.values() for line in dish.days + dish.when}      # 요리표에 똑같이 적힌 문장은 따로 센다
    saved = json.loads(RESULT.read_text(encoding="utf-8")) if args.more and RESULT.is_file() else {"items": []}
    if args.more and saved.get("model", settings.model) != settings.model:
        raise SystemExit(f"저장된 결과는 {saved['model']}로 잰 것이라 {settings.model}과 섞을 수 없습니다. --more 없이 처음부터 돌려 주세요.")
    rows = saved["items"]
    done = {row["text"] for row in rows if "thought" in row}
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
            rows.append(row)
            print(f"{number:>2}/{len(items)} {text}: 실패 {error}", flush=True)
            continue
        row["seconds"] = round(time.monotonic() - start, 1)
        rank(kitchen, row)
        if args.pick and item["kind"] == "day":
            answer = keeper.order(Visit("시험"), text, NOW)
            if answer.get("cut"):          # AI가 끊겨 코드가 고른 것은 주인장이 고른 것이 아니다
                row["cut"] = True
            else:
                row["picked"] = [d["name"] for d in sorted(answer.get("dishes", []), key=lambda d: d["id"] != answer["pick"])]
        rows.append(row)
        good = item.get("good", [])
        print(f"{number:>2}/{len(items)} {text} [{thought['kind']}] 그대로 {row['raw'][0]}({place_of(row['raw'], good)}) -> 풀어서 {row['thought_out'][0]}({place_of(row['thought_out'], good)}) -> 둘 다 {row['both'][0]}({place_of(row['both'], good)})"
              + (f" -> 주인장 {row['picked']}" if "picked" in row else ""), flush=True)
        result.write_text(json.dumps({"model": settings.model, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "items": rows}, ensure_ascii=False, indent=1), encoding="utf-8")

    report(rows, settings.model)
    store.close()


def report(rows: list[dict], model: str) -> None:
    days = [r for r in rows if r["kind"] == "day" and "thought" in r]
    apart = [r for r in rows if r["from"] == "요리마다 하나"]
    days = [r for r in days if r not in apart]
    print(f"\n모델 {model}, 하루 이야기 {len(days)}문장")
    print(f"돌린 문장 {len(rows)}, 답을 받은 것 {sum('thought' in r for r in rows)}, 실패 {sum('error' in r for r in rows)}, 고르다 끊긴 것 {sum('cut' in r for r in rows)}")
    for title, group in [("요리마다 하나씩 따로 쓴 문장", apart), ("모두", days), ("요리표에 똑같이 적힌 문장", [r for r in days if not r["new"]]), ("처음 보는 문장", [r for r in days if r["new"]]), ("그중 돌려 말한 문장", [r for r in days if r["from"] == "돌려 말하기"])]:
        print(f"\n[{title}] {len(group)}개")
        for label, key in (("손님 말 그대로", "raw"), ("풀어 쓴 말만", "thought_out"), ("둘 다(지금 방식)", "both"), ("주인장이 고른 셋", "picked")):
            places = [place_of(r[key], r["good"]) for r in group if key in r]
            if places:
                print(f"  {label:<12} 첫째가 알맞음 {share(places, 1):<12} 셋 안에 있음 {share(places, 3):<12} 여덟 안에 있음 {share(places, 8)}")
    kinds = [r for r in rows if "thought" in r]
    print(f"말의 종류 맞힘: AI {sum(r['thought']['kind'] == r['kind'] for r in kinds)}/{len(kinds)}, 코드만 {sum(r['kind_code'] == r['kind'] for r in kinds)}/{len(kinds)}")
    seconds = [r["seconds"] for r in rows if "seconds" in r]
    if seconds:
        print(f"속뜻 푸는 데 걸린 시간: 가운데값 {statistics.median(seconds):.1f}초, 가장 긴 것 {max(seconds):.1f}초")


if __name__ == "__main__":
    main()
