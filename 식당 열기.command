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

fail() {          # 전에 준비한 적이 있으면 인터넷이 없어도 문은 연다
  [ -f .venv/ready ] || stop "준비에 실패했습니다. 위에 나온 글을 팀 채팅방에 올려 주세요."
  echo "새로 필요한 것을 받지 못했습니다. 전에 받은 것으로 열어 봅니다."
}

if [ ! .venv/ready -nt requirements.txt ]; then
  echo "필요한 것을 받습니다. 처음에는 몇 분 걸립니다."
  GOT=1
  if command -v uv >/dev/null; then
    { [ -x .venv/bin/python ] || uv venv -q --python 3.12 .venv; } && uv pip install -q --python .venv/bin/python -r requirements.txt || { GOT=; fail; }
  else
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || stop "파이썬 3.11 이상이 필요합니다. https://www.python.org/downloads/ 에서 받아 주세요."
    python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || { GOT=; fail; }
  fi
  [ -n "$GOT" ] && touch .venv/ready
fi

read -r -p "팀에게도 열까요? 열려면 y, 혼자 쓰려면 그냥 엔터: " TEAM
SHARE=()
case "$TEAM" in
  y|Y|ㅛ)
    if ! command -v cloudflared >/dev/null; then
      command -v brew >/dev/null || stop "cloudflared가 필요합니다. https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/ 에서 받아 주세요."
      echo "링크를 만드는 cloudflared를 받습니다."
      brew install -q cloudflared || stop "cloudflared를 받지 못했습니다."
    fi
    SHARE=(--share)
    echo "잠시 뒤 팀에게 보낼 링크가 나옵니다. 여는 사람도 그 링크로 들어갑니다." ;;
  *) (until curl -s -o /dev/null "$URL"; do sleep 1; done; open "$URL") & ;;
esac
echo "창을 닫으면 식당도 닫힙니다. 코드나 데이터를 저장하면 저절로 다시 켜집니다."
.venv/bin/python cafe/server.py --port "$PORT" --watch ${SHARE[@]+"${SHARE[@]}"} || stop "문을 열지 못했습니다."
