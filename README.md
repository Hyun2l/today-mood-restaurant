# 오늘의 기분 식당

손님은 한 줄을 친다. 주인장은 요리 하나, 짧은 제안, 질문, 거절 중 하나를 준다.

화면은 아직 없다. 원안은 나무와 크림색의 작은 식당, 말수 적은 동물 주인장이다. 설계는 `오늘의_기분_식당.md`에 있다.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy torch sentence-transformers pymilvus milvus-lite
cd cafe
python server.py
```

`POST /api/visit` 로 한 줄을 보낸다. 처음 실행하면 `dragonkue/BGE-m3-ko`를 받는다.
