# 오늘의 기분 식당

**하루에 한 끼, 나의 일상을 요리로 기록하는 작은 식당**

손님은 오늘 감정과 상황을 한 줄로 적는다. 메뉴를 고르지 않는다. 주인장은 이름을 말하지 않고 조리를 시작하고, 끝난 뒤에 그릇과 이유를 보여 준다. 먹는 장면은 없다. 식후 한 줄은 이 브라우저의 영수증으로만 모인다.

확정된 설계는 `오늘의_기분_식당.md`다. 확정과 아이디어와 측정된 한계의 구분은 `상태.md`다. 잰 점수는 `실험.md`다. 화면은 시안 5의 곰 주인장이고, 그릇은 스물아홉이다.

## 실행

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy torch sentence-transformers pymilvus milvus-lite
cd cafe
python server.py
```

브라우저에서 http://127.0.0.1:8765 를 연다. 장면은 갈무리 글꼴과 three.js를 받는다. 처음 실행하면 `dragonkue/BGE-m3-ko`를 받는다.
