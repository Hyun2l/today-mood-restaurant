#!/bin/bash
# 맥에서 두 번 누르면 식당 문이 열린다. 처음 한 번은 필요한 것을 받느라 몇 분 걸린다.
cd "$(dirname "$0")" || exit 1
PORT=8765
URL="http://127.0.0.1:$PORT/"

stop() { echo; echo "$1"; echo "이 창은 닫아도 됩니다."; read -r; exit 1; }

if curl -s -o /dev/null "$URL"; then
  echo "이미 열려 있습니다."
  open "$URL"
  exit 0
fi

if [ ! -f .venv/ready ]; then
  echo "처음이라 준비를 합니다. 몇 분 걸립니다."
  if command -v uv >/dev/null; then
    { [ -x .venv/bin/python ] || uv venv -q --python 3.12 .venv; } && uv pip install -q --python .venv/bin/python -r requirements.txt || stop "준비에 실패했습니다. 위에 나온 글을 팀 채팅방에 올려 주세요."
  else
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || stop "파이썬 3.11 이상이 필요합니다. https://www.python.org/downloads/ 에서 받아 주세요."
    python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || stop "준비에 실패했습니다. 위에 나온 글을 팀 채팅방에 올려 주세요."
  fi
  touch .venv/ready
fi

(until curl -s -o /dev/null "$URL"; do sleep 1; done; open "$URL") &
echo "창을 닫으면 식당도 닫힙니다."
.venv/bin/python cafe/server.py --port "$PORT" || stop "문을 열지 못했습니다."
