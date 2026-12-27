"""식품안전나라 공개 조리 페이지에서 레시피 전량을 모은다.

샘플 인증키는 5건만 준다. 같은 공공데이터(이용허락범위 제한 없음)의
공개 상세 페이지에서 이름, 재료, 순서를 읽는다. 사진 주소는 저장하지 않는다.
결과는 data/recipes.json이다. 이미 저장소에 있으므로 다시 돌릴 일은 거의 없다.
(돌리려면 pip install beautifulsoup4)
"""

from __future__ import annotations

import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "recipes.json"
LIST_URL = "https://www.foodsafetykorea.go.kr/portal/cookrcp/searchRcpInfoList.do"
DETAIL_URL = "https://www.foodsafetykorea.go.kr/portal/cookrcp/cookrcpInfoDtl.do?rcp_seq={seq}"


def fetch(url: str, data: bytes | None = None, timeout: int = 40) -> bytes:
    headers = {"User-Agent": "Mozilla/5.0 (mood-cafe; course project)"}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["X-Requested-With"] = "XMLHttpRequest"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


def lines(items: list[dict]) -> str:
    """한 요리를 한 줄에 적는다. 바뀐 줄만 git에 보인다."""
    return "[\n" + ",\n".join(json.dumps(item, ensure_ascii=False) for item in items) + "\n]\n"


def recipe_list() -> list[dict]:
    body = fetch(LIST_URL, b"show_cnt=1156&start_idx=1&su_yn=N&na_yn=N")
    payload = json.loads(body.decode("utf-8"))
    rows = payload["rcpInfoList"]
    if len(rows) != int(payload["total_cnt"]):
        raise SystemExit(f"목록 수가 맞지 않습니다. {len(rows)} / {payload['total_cnt']}")
    return rows


def parse_detail(html: bytes, meta: dict) -> dict:
    soup = BeautifulSoup(html.decode("utf-8", "replace"), "html.parser")
    title = soup.select_one(".con_tit")
    name = title.get_text(" ", strip=True) if title else meta["rcp_nm"]
    steps = []
    seen = set()
    for item in soup.select("li.img"):
        text = " ".join((item.get("title") or "").split())
        text = re.sub(r"\s*[a-z]\s*$", "", re.sub(r"^\d+[.)\s]+", "", text)).rstrip(" .")
        if not text or text in seen:
            continue
        seen.add(text)
        steps.append(text)
    material = soup.select_one("#material_info, .material_tit")
    ingredients = ""
    if material:
        ingredients = " ".join(material.get_text(" ", strip=True).split())
        ingredients = ingredients.replace(name, "", 1).strip()
    if not ingredients:
        make = soup.select_one("#make_info")
        if make and make.find_previous("div"):
            ingredients = " ".join(make.find_previous("div").get_text(" ", strip=True).split())
            ingredients = ingredients.replace(name, "", 1).strip()
    ingredients = re.sub(r"^재료[\s.]*", "", ingredients)
    return {
        "rcp_seq": int(meta["rcp_seq"]),
        "dish_name": name or meta["rcp_nm"],
        "category": meta.get("rcp_pat_nm") or "",
        "method": meta.get("rcp_way_nm") or "",
        "ingredients": ingredients,
        "steps": steps[:8],
    }


def one(seq: str) -> dict:
    meta = next(row for row in recipe_list() if row["rcp_seq"] == seq)
    html = fetch(DETAIL_URL.format(seq=seq))
    return parse_detail(html, meta)


def main() -> None:
    rows = recipe_list()
    print(f"목록 {len(rows)}", flush=True)
    done: dict[int, dict] = {}
    if OUT.exists():
        for item in json.loads(OUT.read_text(encoding="utf-8")):
            if item.get("steps"):
                done[item["rcp_seq"]] = item
        print(f"이어서 {len(done)}", flush=True)
    pending = [row for row in rows if int(row["rcp_seq"]) not in done]

    def work(meta: dict) -> dict:
        html = fetch(DETAIL_URL.format(seq=meta["rcp_seq"]))
        return parse_detail(html, meta)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(work, meta): meta for meta in pending}
        finished = 0
        for future in as_completed(futures):
            meta = futures[future]
            try:
                item = future.result()
            except Exception as exc:
                print(f"실패 {meta['rcp_seq']} {exc}", flush=True)
                continue
            done[item["rcp_seq"]] = item
            finished += 1
            if finished % 100 == 0:
                OUT.write_text(
                    lines(list(done.values())),
                    encoding="utf-8",
                )
                print(f"저장 {len(done)}", flush=True)
    ordered = [done[int(row["rcp_seq"])] for row in rows if int(row["rcp_seq"]) in done]
    OUT.write_text(lines(ordered), encoding="utf-8")
    missing_steps = sum(1 for item in ordered if not item["steps"])
    print(f"완료 {len(ordered)} 순서없음 {missing_steps}", flush=True)


if __name__ == "__main__":
    main()
