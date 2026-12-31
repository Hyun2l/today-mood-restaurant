#!/bin/bash
# GitHub Codespaces를 처음 만들 때 한 번 돈다. 식당에 필요한 것을 모두 받아 둔다.
set -euo pipefail
exec 9>/tmp/diner-setup.lock && flock 9          # 이미 받는 중이면 끝날 때까지 기다린다

# GPU가 없으므로 CPU용 torch를 받는다. 그냥 받으면 GPU용 파일 몇 GB가 딸려 온다
pip install --no-cache-dir "$(grep '^torch==' requirements.txt)" --index-url https://download.pytorch.org/whl/cpu
pip install --no-cache-dir -r requirements.txt
python -c 'import sys; sys.path.insert(0, "cafe"); from embed import Embedder; Embedder()._load()'

# 팀에게 보낼 링크를 만드는 프로그램
VERSION=2026.12.2
SHA256=758796d8fdea3c095a6899865e50a7a80b99d12d63a6e0e881ac14dcb1da51c2
curl -fsSL -o /tmp/cloudflared "https://github.com/cloudflare/cloudflared/releases/download/$VERSION/cloudflared-linux-amd64"
echo "$SHA256  /tmp/cloudflared" | sha256sum -c -
sudo install -m 755 /tmp/cloudflared /usr/local/bin/cloudflared

echo "준비를 마쳤습니다. 터미널에 python cafe/server.py --share 를 치면 링크가 나옵니다."
