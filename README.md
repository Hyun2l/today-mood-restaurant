# 오늘의 기분 식당

하루에 한 끼, 나의 일상을 요리로 기록하는 작은 식당입니다.

눈 오는 밤, 말수 적은 늙은 곰이 혼자 지키는 작은 식당입니다. 오늘 하루를 한 줄로 적으면 주인장이 어울리는 요리를 내놓고, 영수증을 간직하면 다음에 왔을 때 그날을 기억합니다. 벽의 게시판에서는 다른 손님들이 남긴 쪽지를 볼 수 있습니다.

![단골이 들어와 한 끼를 먹고 영수증을 받기까지](docs/demo.gif)

주인장의 대사는 Gemma 4 E4B(LM Studio에서 돌릴 수 있는 크기)가 쓴 그대로입니다. AI를 기다리는 시간은 잘랐습니다. 주방 뒤편에 찍힌 초는 그래픽카드 없는 서버에서 돌린 시간입니다. 찍은 뒤에 요리 찾는 비중을 한 번 더 고쳐서, 지금 켜면 메뉴 셋이 다를 수 있습니다.

## 문 열기

**맥:** `식당 열기.command`를 두 번 누릅니다. 처음 한 번은 필요한 것을 받느라 몇 분 걸립니다. GitHub에서 압축 파일로 받으면 맥이 확인되지 않은 파일이라며 막을 수 있습니다. 그때는 터미널에 `bash`와 띄어쓰기 한 칸을 치고, 이 파일을 터미널 창에 끌어다 놓은 뒤 엔터를 누릅니다.

**윈도우, 리눅스:** Python 3.11 이상에서 아래를 한 줄씩 실행하고 http://127.0.0.1:8765 를 엽니다.

```bash
python -m venv .venv
source .venv/bin/activate        # 윈도우는 .venv\Scripts\activate
pip install -r requirements.txt
python cafe/server.py
```

주인장 AI는 셋 가운데 하나만 있으면 켜집니다. 하나도 없으면 AI 없이 점수로 고릅니다. 이때도 영수증까지 끝까지 가지만 지난날은 거의 떠올리지 못하니, 발표 때는 AI를 켜 둡니다.

| 방법 | 할 일 |
| --- | --- |
| LM Studio | 모델을 올려 둡니다. 서버가 알아서 찾습니다 |
| Gemini | `.env.example`을 `.env`로 복사하고 `GEMINI_API_KEY`를 적습니다 |
| 학교 GPU 서버 등 | `.env`에 `LLM_BASE_URL`과 `LLM_MODEL`을 적습니다 (OpenAI 형식이면 됩니다) |

`.env`와 손님 기록(`cafe/data/store/`)은 저장소에 올라가지 않습니다.

## 발표할 때

- http://127.0.0.1:8765/?guest=demo 로 들어가면 2주 동안 여덟 번 다녀간 단골이 됩니다. 꾸며 낸 기록이며, 그날 날짜에 맞춰 저절로 만들어집니다.
- 왼쪽 위 **주방 뒤편**을 누르면 주인장이 방금 한 일이 단계마다 나옵니다. 손님 말을 어떻게 풀었는지, 벡터DB에서 무엇이 몇 점으로 나왔는지, 버린 말은 왜 버렸는지 보입니다.
- 주방 뒤편의 **하루 뒤로**를 누르면 다음 날로 넘어갑니다. "내일 발표라 떨린다"를 적고 간직한 뒤 하루를 넘기면 주인장이 먼저 그 일을 꺼냅니다.
- http://127.0.0.1:8765/notes 에서 손님들이 남긴 쪽지를 읽고 벽의 게시판에 붙입니다. 미리 받은 쪽지를 한 줄에 한 장씩 한꺼번에 붙일 수도 있습니다. **붙인 쪽지가 없으면 게시판이 비어 있으니** 발표 전에 채워 둡니다. 꾸며 낸 쪽지는 넣어 두지 않았습니다.
- **처음으로**를 누르면 단골의 기록이 처음 상태로 돌아갑니다.

![손님 말을 어떻게 풀었는지 보여 주는 주방 뒤편](docs/주방뒤편.jpg)

## 어떻게 움직이나

손님 말을 듣고 바로 답하지 않습니다. AI가 먼저 속뜻을 풀고, 그 결과로 기억과 요리를 찾습니다.

```mermaid
flowchart LR
  A["손님 한 줄<br/>'또 비 맞았어'"] --> C{"코드<br/>위기 말인가"}
  C -->|예| X["109 안내<br/>AI·기억에 안 보냄"]
  C -->|아니오| T["AI<br/>속뜻 풀기"]
  T --> M[("벡터DB<br/>손님 기억")]
  T --> D[("벡터DB<br/>요리 84가지")]
  M --> K["AI<br/>주인장이 고르기"]
  D --> K
  K -->|더 찾기| M
  K -->|더 찾기| D
  K --> V{"코드<br/>답 검사"}
  V --> S["화면<br/>메뉴 셋, 추천 하나"]
  S --> R["AI<br/>한마디 셋 쓰고 하나 고르기"]
  R --> W{"코드<br/>말 검사"}
  W --> P["영수증<br/>간직하기"]
  P -->|벡터로 저장| M
  P --> N[("벡터DB<br/>다른 손님의 쪽지")]
  N --> Q["AI<br/>정말 비슷한 하루인가"]
  Q --> Z["벽의 게시판<br/>비슷한 쪽지가 맨 앞"]
```

단계마다 무엇을 하는지, 왜 이렇게 했는지, 팀이 정할 것은 [오늘의_기분_식당.md](오늘의_기분_식당.md)에 있습니다. 잰 숫자는 [실험.md](실험.md)에 있습니다.

## 요리와 손님 말 더하기

코드를 몰라도 됩니다. 메모장으로 고치고 서버를 다시 켜면 벡터DB까지 새로 만들어집니다.

- **요리:** `cafe/data/menu.txt`에 한 줄을 더합니다. 재료, 알레르기, 써는 장면, 완성 그림은 식약처 레시피의 재료 글자에서 저절로 나옵니다.
- **손님 말:** `cafe/data/days.txt`의 `[요리 이름]` 아래에 한 줄씩 더합니다. 공개 자료에서 가져온 말은 `cafe/data/days_public.txt`에 나온 곳과 함께 적습니다.
- **먹을 때 하는 말:** `cafe/data/said.txt`에 손님의 생각과 주인장의 말을 요리마다 한 줄씩 적습니다. 적지 않은 요리는 맛 설명에서 저절로 만듭니다.
- **더 다듬고 싶은 요리:** `cafe/cards/<식약처 번호>.json`에 카드를 씁니다. 카드에 적은 장면, 모양, 이름이 먼저 쓰입니다.

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `cafe/think.py` | 속뜻 풀기. AI에 보내는 첫 지시문이 여기 있습니다 |
| `cafe/keeper.py` | 주인장 에이전트. 인사, 요리 고르기, 한마디, 간직하기 |
| `cafe/memory.py` | 손님 기억을 벡터DB에 넣고 찾고 지우기 |
| `cafe/notes.py`, `cafe/static/notes.html` | 벽의 쪽지를 받고 찾기, 가게에서 읽고 붙이는 화면 |
| `cafe/kitchen.py` | 요리 찾기 |
| `cafe/check.py`, `cafe/safety.py` | 주인장 말 검사, 위기 말 막기 |
| `cafe/dishes.py` | 요리표 읽기, 재료에서 그림과 알레르기 만들기 |
| `cafe/looks.py` | 요리마다 흔히 아는 모습으로 담는 법 |
| `cafe/steps.py` | 요리마다 레시피의 조리 순서 |
| `cafe/recipe.py`, `cafe/data/shots.txt` | 영수증 뒷면의 레시피. 재료 글을 나누고, 조리 순서마다 넣을 조리 장면을 고릅니다 |
| `cafe/llm.py`, `cafe/embed.py`, `cafe/store.py` | 언어 모델, 임베딩, Milvus Lite |
| `cafe/server.py`, `cafe/static/index.html` | 서버와 화면 |
| `cafe/static/cooking.js` | 조리 동작 아홉 가지 |
| `design/blender/` | 화면에 나오는 3D 모형의 블렌더 원본과 만드는 코드. 음식은 `food/build.sh`로 다시 만듭니다 |
| `cafe/evaluate.py`, `cafe/data/test_sentences.json` | 추론 전과 뒤를 같은 문장으로 견주기 |
| `tests/` | 자동 검사 (`python -m pytest tests`) |

## 나온 곳

- 컨셉, 손님이 겪는 흐름, 곰 주인장과 3D 도트 화면: 장연재 (`design/mockup-v5`)
- 요리 서른한 가지와 손님 말 362문장, 요리 카드, 알레르기 표, 위기 말 차단, 시험 문장: 김현호 (PR #1)
- 레시피: 식품의약품안전처 조리식품의 레시피 DB (이용허락범위 제한 없음)
- 공개 자료의 손님 말 370문장: [songys/Chatbot_data](https://github.com/songys/Chatbot_data)(MIT) 289문장, [Tatoeba](https://tatoeba.org)(CC BY 2.0 FR) 81문장
- 임베딩: [dragonkue/BGE-m3-ko](https://huggingface.co/dragonkue/BGE-m3-ko), 벡터DB: [Milvus Lite](https://github.com/milvus-io/milvus-lite), 화면: [three.js](https://threejs.org)(MIT), 글꼴: [갈무리](https://github.com/quiple/galmuri)(OFL). 인터넷이 없어도 화면이 뜨도록 뒤의 둘은 `cafe/static/vendor/`에 넣어 두었습니다
