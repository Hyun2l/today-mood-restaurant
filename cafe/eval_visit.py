"""eval_sentences.json의 문장을 식당에 넣고 맞은 수를 센다.

    python eval_visit.py            주인장 AI (키가 없으면 점수 규칙)
    KEEPER_OFF=1 python eval_visit.py   점수 규칙만

라벨은 초안이다. 숫자는 라벨과 같이 읽는다.
무료 등급은 분당 15회라서, 키가 있으면 문장 사이를 4.5초 띄운다.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

from agent import CafeAgent
from keeper import api_key

ROOT = Path(__file__).resolve().parent
SIDE = {281: "속", 137: "집"}
GROUP = {"잃은 일": "잃은", "막힌 일": "막힌", "사람과 집": "집", "해낸 일": "해낸", "끼니와 돈": "끼니", "더위": "더위"}


def side_of(agent: CafeAgent, rcp: int) -> str:
    return SIDE.get(rcp) or GROUP.get(agent.menu[rcp]["group"], "")


def judge(agent: CafeAgent, item: dict, result: dict) -> bool:
    kind = result["kind"]
    want = item["action"]
    if want in ("ask", "refuse", "care", "suggestion"):
        return kind == want
    if want == "serve_or_ask" and kind == "ask":
        return True
    if kind != "recipe":
        return False
    side = side_of(agent, result["rcp_seq"])
    if item.get("not_groups") and side in item["not_groups"]:
        return False
    return not item.get("groups") or side in item["groups"]


def main() -> None:
    items = json.loads((ROOT / "eval_sentences.json").read_text(encoding="utf-8"))["items"]
    agent = CafeAgent()
    score: Counter = Counter()
    total: Counter = Counter()
    paths: Counter = Counter()
    seconds = []
    gap = 4.5 if api_key() else 0.0
    for item in items:
        time.sleep(gap)
        start = time.time()
        result = agent.visit(item["text"], [], False)
        seconds.append(time.time() - start)
        ok = judge(agent, item, result)
        total[item["set"]] += 1
        score[item["set"]] += ok
        path = (result.get("agent") or {}).get("path", "rule")
        paths[path] += 1
        shown = result.get("title") or result.get("line", "")
        said = result.get("receipt_line", "") if result["kind"] == "recipe" else ""
        print(f"{'O' if ok else 'X'}\t{item['set']}\t{item['text']}\t{result['kind']}\t{shown}\t{said}\t{path}", flush=True)
    seconds.sort()
    print("", file=sys.stderr)
    for name in total:
        print(f"{name}: {score[name]}/{total[name]}", file=sys.stderr)
    print(f"경로: {dict(paths)}  한 문장 중앙값 {seconds[len(seconds) // 2]:.1f}s, 최대 {seconds[-1]:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
