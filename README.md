# 오늘의 기분 식당

**하루에 한 끼, 나의 일상을 요리로 기록하는 작은 식당**

손님은 오늘 감정과 상황을 한 줄로 적는다. 메뉴를 고르지 않는다. 벡터 검색(Milvus Lite)이 어울리는 그릇 후보를 찾고, 주인장 AI(Gemini)가 그중 하나를 내거나, 한 번 되묻거나, 거절하거나, 다시 찾는다. 코드가 AI의 답을 검사하고, AI가 없으면 점수 규칙으로 돌아간다. 위기 말은 AI보다 먼저 코드가 막고 109를 안내한다. 주인장은 이름을 말하지 않고 조리하고, `첫눈 본 날의 로제파스타`처럼 내어 준 뒤 첫술에 한마디 한다. 식후 한 줄은 이 브라우저의 영수증으로만 모인다.

확정된 설계는 `오늘의_기분_식당.md`다. 확정과 아이디어와 측정된 한계의 구분은 `상태.md`다. 잰 점수는 `실험.md`다. 화면은 시안 5의 곰 주인장이고, 그릇은 스물아홉이다.

## 실행

Python 3.11 이상이 필요하다.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # GEMINI_API_KEY를 적는다. 없으면 점수 규칙만 쓴다
cd cafe
python server.py
```

브라우저에서 http://127.0.0.1:8765 를 연다. 장면은 갈무리 글꼴과 three.js를 CDN에서 받는다. 처음 실행하면 `dragonkue/BGE-m3-ko`를 받는다. `.env`는 커밋하지 않는다.

평가 문장 49개를 돌린다. 서버를 끈 뒤에 돌린다(`cafe.db`는 한 프로세스만 연다).

```bash
cd cafe
python eval_visit.py                 # 주인장 AI
KEEPER_OFF=1 python eval_visit.py    # 점수 규칙만
```
