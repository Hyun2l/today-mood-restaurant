"""코드나 데이터를 저장하면 식당을 다시 켠다. python cafe/server.py --watch

바깥 링크는 이 프로그램이 쥐고 있어서 식당을 다시 켜도 그대로다. 화면(static)은 서버가 그때그때 읽으니 새로고침이면 된다.
"""

from __future__ import annotations

import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WATCHED = ("cafe/*.py", "cafe/data/*.txt", "cafe/data/recipes.json", "cafe/cards/*.json", ".env")


def look(root: Path = ROOT) -> dict[Path, int]:
    found = {}
    for pattern in WATCHED:
        for path in root.glob(pattern):
            try:
                found[path] = path.stat().st_mtime_ns
            except OSError:         # 브랜치를 바꾸는 사이에 사라진 파일
                pass
    return found


def settled(root: Path) -> dict[Path, int]:
    """여러 파일이 한꺼번에 바뀌면 다 바뀔 때까지 기다린다."""
    before = look(root)
    while True:
        time.sleep(0.5)
        now = look(root)
        if now == before:
            return now
        before = now


def stop(child: subprocess.Popen, ask: bool = True) -> None:
    """벡터DB를 닫을 틈을 준다. 그래도 안 꺼지면 끈다."""
    if child.poll() is None and ask:
        child.terminate()
    try:
        child.wait(15)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait()


def run(command: list[str], env: dict[str, str], opened=lambda: True, root: Path = ROOT) -> None:
    """command를 켜 두고 파일이 바뀌면 다시 켠다. 식당이 열리면 opened가 True를 돌려줄 때까지 부른다."""
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))       # 밖에서 꺼도 finally까지 간다
    files, child = look(root), subprocess.Popen(command, env=env)
    told = done = False
    try:
        while True:
            time.sleep(0.5)
            if child.poll() is None:
                done = done or opened()
            elif not told:
                told = True
                print("식당이 꺼졌습니다. 위에 나온 오류를 고쳐 저장하면 다시 켭니다.", flush=True)
            if look(root) != files:
                files = settled(root)
                print("고친 것이 있어 다시 켭니다.", flush=True)
                stop(child)
                child, told, done = subprocess.Popen(command, env=env), False, False
    except KeyboardInterrupt:
        stop(child, ask=False)      # Ctrl-C는 식당에도 함께 갔다
    finally:
        stop(child)
