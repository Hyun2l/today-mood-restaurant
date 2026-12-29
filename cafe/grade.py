"""주인장의 추천을 채점한다. 요리 84가지 전부에 미리 매겨 둔 점수(data/graded.json)와 견주므로, 고칠 때마다 다시 채점하지 않아도 된다.

  python cafe/grade.py --no-ai          AI 없이 (1분 안쪽)
  python cafe/grade.py --limit 20       AI까지. 문장마다 AI를 두 번쯤 부른다(무료 한도는 하루 500번)

점수는 채점자 둘(A, B)이 따로 매겼다. 2는 알맞다, 1은 무난하다, 0은 엉뚱하다. 둘 다 2를 준 것만 "알맞음"으로 센다.
서버와 다른 임시 폴더를 쓰므로 서버를 켠 채 돌려도 된다.
"""

from __future__ import annotations

import argparse
import json
import tempfile
import time
from datetime import datetime
from pathlib import Path

import config
from dishes import load_menu
from embed import Embedder
from keeper import Keeper, Visit
from kitchen import Kitchen
from llm import LLM
from memory import Memory
from store import Store

NOW = datetime(2026, 12, 28, 19, 30)


def mark(row: dict, dish: str) -> tuple[int, int]:
    return tuple(2 if dish in row[judge]["two"] else 0 if dish in row[judge]["zero"] else 1 for judge in "AB")


def report(done: list[tuple[dict, dict]]) -> str:
    """done은 (채점표 한 줄, 추천한 결과)의 묶음."""
    fits = lambda row, dish: mark(row, dish) == (2, 2)
    share = lambda hits: f"{sum(hits)}/{len(hits)} ({sum(hits) / len(hits):.0%})"
    return "\n".join([
        f"권한 요리가 알맞음        {share([fits(row, got['pick']) for row, got in done])}",
        f"셋 중 하나라도 알맞음      {share([any(fits(row, d) for d in got['dishes']) for row, got in done])}",
        f"권한 요리가 엉뚱함        {share([sum(mark(row, got['pick'])) <= 1 for row, got in done])}",
    ])


def classify(rows: list[dict], order_fn, sleep_seconds: float = 0, verbose: bool = False) -> tuple[list[tuple[dict, dict]], int, dict[str, int]]:
    """문장별 응답을 채점 대상(menu), AI 끊김(cut), 메뉴 외 응답(ask/decline/care 등)으로 나눠 센다."""
    done, cut, other = [], 0, {}
    for row in rows:
        answer = order_fn(row["text"])
        if answer.get("cut"):          # AI가 답하지 못한 문장은 섞지 않고 따로 센다
            cut += 1
        elif answer["kind"] == "menu":
            names = {dish["id"]: dish["name"] for dish in answer["dishes"]}
            done.append((row, {"pick": names[answer["pick"]], "dishes": list(names.values())}))
            if verbose:
                print(f"{row['text']} → {names[answer['pick']]} {mark(row, names[answer['pick']])}", flush=True)
        else:
            kind = answer.get("kind", "unknown")
            other[kind] = other.get(kind, 0) + 1
            if verbose:
                print(f"{row['text']} → [{kind}]", flush=True)
        if sleep_seconds:
            time.sleep(sleep_seconds)          # 무료 한도는 1분에 부르는 횟수도 센다
    return done, cut, other


def summary(done: list[tuple[dict, dict]], cut: int, other: dict[str, int], total: int = 0) -> str:
    skipped = sum(other.values())
    detail = f" ({', '.join(f'{k} {v}' for k, v in sorted(other.items()))})" if other else ""
    lines = [f"채점한 문장 {len(done)}개, AI가 답하지 못한 문장 {cut}개, 메뉴 외 응답 {skipped}개{detail}"]
    ran = len(done) + cut + skipped
    if total > ran:
        lines.insert(0, f"전체 {total}문장 가운데 {ran}문장만 돌렸다")
    if done:
        lines.append(report(done))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-ai", action="store_true", help="AI를 부르지 않는다")
    parser.add_argument("--limit", type=int, default=0, help="앞에서 몇 문장만")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit은 0보다 커야 합니다")
    settings = config.load()
    if not args.no_ai and not settings.has_llm:
        raise SystemExit("AI가 정해지지 않았습니다. .env를 먼저 적거나 --no-ai로 돌려 주세요.")
    llm = None if args.no_ai else LLM(settings.base_url, settings.model, settings.api_key, settings.effort, settings.timeout, settings.spare)
    embedder = Embedder(settings.store / "menu_vectors.npz")
    embedder._load()          # 맥에서는 벡터DB를 연 뒤에 모델을 올리면 죽는다
    rows = json.loads((config.DATA / "graded.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        store = Store(Path(folder))
        keeper = Keeper(llm, Kitchen(store, embedder, load_menu()), Memory(store, embedder))
        done, cut, other = classify(rows[:args.limit or None], lambda text: keeper.order(Visit("채점"), text, NOW), sleep_seconds=5 if llm else 0, verbose=bool(llm))
        store.close()
    print("\n모델 " + (" → ".join([settings.model, *settings.spare]) if llm else "없음(AI 없이)"))
    print(summary(done, cut, other, len(rows)))


if __name__ == "__main__":
    main()
