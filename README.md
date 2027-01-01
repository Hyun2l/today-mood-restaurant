# 오늘의 기분 식당

오늘 하루를 한 줄로 적으면, 곰 주인장이 그날에 어울리는 요리를 내주고 그날을 기억해 두는 작은 식당입니다.

![손님이 한 줄을 적고, 요리를 먹고, 영수증을 받기까지](docs/demo.gif)

손님이 "오늘 또 비 맞았다"고 적자, 주인장이 12일 전에 비를 맞고 왔던 날을 떠올립니다.

일기를 쓰고 싶어도 부담스러워서 며칠 만에 그만두는 사람을 위해 만들었습니다. 여기서는 한 줄만 적으면 됩니다. 그 한 줄이 요리가 되고, 영수증으로 남고, 다음에 비슷한 날이 오면 다시 떠오릅니다.

## 한 끼의 흐름

![한 줄 적기, 요리 보기, 오늘의 요리 알기, 한마디 듣기](docs/한끼.jpg)

1. **한 줄을 적습니다.** 주인장이 오늘은 어떤 날이었는지 묻습니다.
2. **요리하는 모습을 봅니다.** 메뉴는 묻지 않습니다. 주인장이 오늘에 어울리는 요리를 알아서 정하고, 실제 레시피 순서대로 만듭니다.
3. **음식을 받습니다.** 무엇을 만들었는지는 받고 나서 '오늘의 요리' 카드로 처음 알게 됩니다.
4. **먹으며 주인장의 한마디를 듣습니다.** 오늘 기분에 맞춘 짧은 말입니다. 이어지는 지난날이 있으면 알아봐 주고, 그날의 영수증도 떠오릅니다.
5. **영수증을 간직합니다.** 여기서 간직한 하루만 다음에 왔을 때 기억합니다.

영수증 뒷면에서는 레시피를 볼 수 있습니다. 모아 둔 영수증에서는 주인장이 기억하는 못 먹는 재료를 확인하고 지울 수 있습니다. 간직한 뒤에는 벽의 게시판에 다른 손님에게 보일 쪽지도 한 장 남길 수 있습니다.

## 어떻게 돌아가나

주인장은 말을 듣고, 떠올리고, 정합니다. 듣고 정하는 일은 AI가, 떠올리는 일은 벡터DB가 맡습니다.

```mermaid
flowchart TB
  A["손님의 한 줄<br/>'오늘 또 비 맞았다'"] --> B["① 듣기 · AI<br/>젖어서 춥고 지쳤겠구나"]
  B --> C[("② 떠올리기 · 벡터DB<br/>비슷한 지난날과<br/>어울리는 요리 찾기")]
  C --> D["③ 정하기 · AI<br/>내어 줄 요리 정하기"]
  D -.->|모자라면 더 찾기| C
  D --> E["④ 먹기<br/>요리와 한마디"]
  E --> F["⑤ 영수증 간직하기"]
  F -.->|오늘도 기억이 된다| C
```

### 벡터DB: 주인장의 기억

보통의 검색은 같은 낱말이 있어야 찾습니다. 벡터DB는 문장을 뜻에 따라 숫자로 바꿔 두고, **뜻이 가까운 문장**을 찾습니다.

> 오늘 한 말: "소나기에 홀딱 젖음"<br>
> 찾아낸 지난날: "우산 잃어버리고 비 다 맞음"

같은 낱말이 하나도 없는데도 찾습니다. 식당은 벡터DB에 세 가지를 담아 둡니다.

| 담아 둔 것 | 언제 쓰나 |
| --- | --- |
| **요리 84가지**와, 저마다 어울리는 날의 문장들 | 오늘에 맞는 요리를 찾을 때 |
| **손님의 지난날** | 비슷했던 날을 떠올릴 때 |
| **다른 손님들의 쪽지** | 비슷한 하루를 보낸 사람의 말을 보여 줄 때 |

손님이 올 때마다 기억이 쌓이므로, 자주 올수록 주인장이 떠올릴 것이 많아집니다.

### AI Agent: 스스로 정하는 주인장

물으면 답만 하는 챗봇과 달리, 주인장은 상황을 보고 다음에 할 일을 스스로 정합니다.

- 말이 너무 짧으면 한 번 되묻습니다.
- 찾아 온 기억이나 요리가 모자라면 더 찾아봅니다.
- 찾아 온 지난날이 정말 오늘과 이어지는지 가려 냅니다.
- 요리를 정하고, 오늘에 맞는 한마디를 씁니다.
- "내일 면접"이라는 말을 들으면 기억해 두었다가 다음에 먼저 꺼냅니다.

### 코드가 지키는 것

AI는 틀릴 수 있으므로, 틀리면 안 되는 일은 정해진 규칙이 다시 확인합니다.

- **힘든 말:** 죽고 싶다거나 누구에게 맞았다는 말에는 요리 대신 도움받을 전화를 안내합니다.
- **못 먹는 음식:** 알레르기가 있거나 비건이라고 하면 그런 재료가 든 요리를 뺍니다.
- **지어낸 기억:** 없었던 지난 일을 말하면 그 말을 버립니다.
- **AI가 멈췄을 때:** 다른 모델로 넘어가고, 그것도 안 되면 AI가 답하지 못했다고 알리고 미리 적어 둔 말로 이어 갑니다.

**한계:**

- 요리에 어울리는 날의 문장은 많은 부분을 AI로 썼고, 팀이 다 읽고 고치지는 못했습니다.
- AI 채점자 둘이 모두 알맞다고 한 것만 세었을 때, 주인장이 첫째로 고른 요리가 알맞은 경우는 37문장 중 11개였습니다. 고르기 전의 셋 가운데 하나라도 알맞은 경우는 25개였습니다. 메뉴를 묻지 않는 지금 흐름으로 바꾸기 전의 숫자이고, 실제 손님에게는 아직 물어보지 못했습니다. 채점한 방법은 [실험.md](실험.md)에 있습니다.
- 무료 AI를 쓰므로 여러 명이 한꺼번에 들어오면 AI의 답이 끊길 수 있습니다. 끊기면 미리 적어 둔 규칙으로 요리를 고르는데, 이때는 덜 알맞습니다.
- 힘든 말과 못 먹는 음식을 모두 알아듣지는 못합니다. 상담이나 알레르기 관리를 대신할 수 없습니다.
- 로그인이 없어서 같은 브라우저를 같은 손님으로 봅니다.

## 문 열기

**맥:** `식당 열기.command`를 두 번 누릅니다. 처음 한 번은 필요한 것을 받느라 몇 분 걸립니다.

**윈도우, 리눅스:** Python 3.11 이상에서 아래를 한 줄씩 실행하고 http://127.0.0.1:8765 를 엽니다.

```bash
python -m venv .venv
source .venv/bin/activate        # 윈도우는 .venv\Scripts\activate
pip install -r requirements.txt
python cafe/server.py
```

주인장 AI를 켜려면 `.env.example`을 `.env`로 복사하고 자기 `GEMINI_API_KEY`를 적습니다. 키가 없어도 영수증까지 갈 수 있지만, 지난날은 거의 떠올리지 못합니다.

http://127.0.0.1:8765/?guest=demo 로 들어가면 2주 동안 여덟 번 다녀간 단골이 되어 기억하는 모습을 바로 볼 수 있습니다. 이 단골의 기록은 꾸며 낸 것입니다.

## 함께 만든 방법

셋이 각자 branch에서 만들고, PR로 올려 확인한 뒤 main에 합쳤습니다. 이렇게 합친 PR이 20개가 넘습니다. 아래는 실제로 두 사람의 branch를 하나로 합친 예입니다.

```mermaid
gitGraph
  commit id: "main"
  branch design/no-menu
  commit id: "연재: 메뉴를 묻지 않기"
  checkout main
  branch agent/polish-on-pr21
  commit id: "상욱: 입맛 지우기"
  checkout main
  branch integrate/no-menu-and-tastes
  merge design/no-menu id: "PR 23"
  merge agent/polish-on-pr21 id: "PR 22, 현호: 겹친 곳 고치기"
  checkout main
  merge integrate/no-menu-and-tastes id: "PR 25"
```

| | 주로 맡은 일 | 대표 PR |
| --- | --- | --- |
| 김현호 | 요리 찾기, 힘든 말 안내, 공개 자료의 손님 말, 추천 채점, 합치기 | [#8](https://github.com/Hyun2l/today-mood-restaurant/pull/8), [#18](https://github.com/Hyun2l/today-mood-restaurant/pull/18), [#25](https://github.com/Hyun2l/today-mood-restaurant/pull/25) |
| 박상욱 | 속뜻 풀기, 지난날을 기억하는 벡터DB, 스스로 도구를 쓰는 주인장, 효과음 | [#2](https://github.com/Hyun2l/today-mood-restaurant/pull/2), [#4](https://github.com/Hyun2l/today-mood-restaurant/pull/4), [#22](https://github.com/Hyun2l/today-mood-restaurant/pull/22) |
| 장연재 | 기획서, 화면 디자인, 3D 식당과 음식, 조리 장면, 게시판 | [#9](https://github.com/Hyun2l/today-mood-restaurant/pull/9), [#14](https://github.com/Hyun2l/today-mood-restaurant/pull/14), [#23](https://github.com/Hyun2l/today-mood-restaurant/pull/23) |

---

## 자세히

더 깊은 설계는 [오늘의_기분_식당.md](오늘의_기분_식당.md), 에이전트 정의서와 과업 Workflow는 [에이전트 정의서](docs/AGENT_SPEC.md), 화면과 규칙은 [기획서](docs/PRD.md), 실험 결과는 [실험.md](실험.md)에 있습니다.

<details>
<summary><b>AI 고르기와 하루 한도</b></summary>

셋 가운데 하나만 있으면 켜집니다.

| 방법 | 할 일 |
| --- | --- |
| Gemini | `.env`에 `GEMINI_API_KEY`를 적습니다 |
| LM Studio | 모델을 올려 둡니다. 서버가 알아서 찾습니다 |
| 학교 GPU 서버 등 | `.env`에 `LLM_BASE_URL`과 `LLM_MODEL`을 적습니다 (OpenAI 형식이면 됩니다) |

- Gemini 무료 키에는 하루 한도가 있습니다. `gemini-3.5-flash-lite`는 하루 500번이었고(2026-12-28 확인), 한 끼에 네다섯 번쯤 부릅니다. 한국 시간 오후 4시(여름)나 5시(겨울)에 풀립니다. 한도는 key가 아니라 Google project마다 세므로, 같은 project에서 key를 더 만들어도 늘지 않습니다.
- 한도에 걸리면 예비 모델로 저절로 넘어가고, 조금 느려질 수 있습니다. 발표 날에는 연습에 쓰지 않은 키로 켭니다.
- 키는 각자 자기 것을 자기 컴퓨터에서 씁니다. 여러 키를 묶어 돌려쓰지 않습니다. [Google API 약관](https://developers.google.com/terms)이 한도를 피해 가지 말라고 합니다.
- `.env`와 손님 기록(`cafe/data/store/`)은 저장소에 올라가지 않습니다.
- 맥에서 압축 파일로 받아 `식당 열기.command`가 막히면, 터미널에 `bash`와 띄어쓰기 한 칸을 치고 이 파일을 끌어다 놓은 뒤 엔터를 누릅니다.

</details>

<details>
<summary><b>발표할 때</b></summary>

- 단골(`?guest=demo`)로 들어가면 기록이 그날 날짜에 맞춰 저절로 만들어집니다.
- 왼쪽 위 **주방 뒤편**을 누르면 주인장이 방금 무엇을 듣고, 찾고, 정했는지 보입니다.
- 주방 뒤편의 **하루 뒤로**는 다음 날로 넘기고, **처음으로**는 단골의 기록을 처음 상태로 돌립니다. 둘 다 단골에게만 보이고, 첫 화면에서도 누를 수 있습니다. AI를 켜 두고 "내일 발표라 떨린다"를 간직한 뒤 하루를 넘기면, 주인장이 먼저 그 일을 꺼냅니다.
- 게시판에 붙일 쪽지는 http://127.0.0.1:8765/notes 에서 읽고 붙입니다. 처음 서버를 켜면 팀이 검수한 기본 쪽지(`cafe/data/board_seed.txt`)가 자동으로 붙습니다.
- 익명 사용 지표(손님 글 제외, 입장·간직률·소요 시간·레시피 열람·AI 폴백 수)는 http://127.0.0.1:8765/api/metrics 에서 확인합니다.
- 오른쪽 위 단추로 효과음을 끌 수 있습니다.
- 주방 뒤편의 기록을 파일로 남기려면 `python cafe/server.py --trace-log`로 켭니다. 손님 말이 `cafe/data/store/traces/`에 그대로 적히므로 평소에는 꺼 둡니다. 영수증을 지우면 그 손님의 기록도 모두 지웁니다.
- 발표 중에는 파일을 저장하지 않습니다. 서버가 다시 켜져서 먹던 끼니를 간직할 수 없습니다.

![손님 말을 어떻게 풀었는지 보여 주는 주방 뒤편](docs/주방뒤편.jpg)

</details>

<details>
<summary><b>팀이 함께 쓰기</b></summary>

한 사람이 식당을 열면, 링크를 받은 사람은 설치 없이 들어와 같은 게시판을 보고 기록을 남깁니다. 여는 곳은 둘 중 하나입니다.

**웹에서 열기 (GitHub Codespaces).** 내 컴퓨터에 아무것도 설치하지 않습니다.

1. 처음 한 번, [GitHub의 Codespaces 설정](https://github.com/settings/codespaces)에서 `GEMINI_API_KEY`라는 이름으로 자기 키를 넣고 이 저장소를 고릅니다.
2. [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Hyun2l/today-mood-restaurant?quickstart=1) 를 누르고, 필요한 것을 다 받을 때까지 기다립니다. 처음에는 몇 분 걸립니다.
3. 아래 터미널에 `python cafe/server.py --share`를 치면 팀에게 보낼 링크가 나옵니다. `No module named`라고 나오면 `bash .devcontainer/setup.sh`를 치고, 끝난 뒤 다시 켭니다.

무료 시간은 연 사람의 GitHub 계정에서 줄어들고, 결제 수단이 없으면 다 쓴 뒤에 멈출 뿐 돈이 나가지 않습니다. 한동안 쓰지 않으면 꺼지고, 이어서 켜 두어도 12시간이면 꺼집니다. 다 쓰면 [목록](https://github.com/codespaces)에서 Stop을 누릅니다.

**내 컴퓨터에서 열기.**

맥에서는 `식당 열기.command`를 두 번 누르고, "팀에게도 열까요?"에 `y`를 적습니다. 링크를 만드는 `cloudflared`가 없으면 Homebrew로 받습니다. 다른 컴퓨터에서는 `cloudflared`를 받고 아래를 실행합니다.

```bash
python cafe/server.py --watch --share
```

- 화면에 나온 링크를 팀에게 보냅니다. 링크에 열쇠가 들어 있으니 팀 밖에 올리지 않습니다.
- 새로 켤 때마다 링크가 바뀝니다. 식당이나 컴퓨터가 꺼지면 링크도 닫힙니다.
- 기록은 연 곳에 따로 쌓이므로 한 번에 한 사람만 엽니다. 새 링크에서도 이어 쓰려면 링크 뒤에 `&guest=정한이름`을 붙입니다.
- 손님이 적은 말은 주인장 AI(Gemini 등)로 나갑니다. 이름이나 민감한 일은 적지 않습니다.

</details>

<details>
<summary><b>고치고 바로 보기</b></summary>

`식당 열기.command`나 `python cafe/server.py --watch`로 켜면 됩니다. 팀에게 열어 두었을 때도 링크는 그대로입니다.

- **화면(`cafe/static/`):** 저장하고 새로고침합니다.
- **코드, 요리표, 손님 말, 대사, `.env`:** 저장하면 서버가 저절로 다시 켜집니다. 그때 식사 중이던 손님은 처음부터 다시 합니다.
- **다른 사람의 브랜치:** 켜 둔 채 브랜치를 바꾸면 그 버전으로 다시 켜집니다. `--watch`가 없던 옛 브랜치는 켜지지 않으니 main을 합친 뒤에 봅니다.

</details>

<details>
<summary><b>요리와 손님 말 더하기</b></summary>

코드를 몰라도 됩니다. 메모장으로 고치고 서버를 다시 켜면 벡터DB까지 새로 만들어집니다.

- **요리:** `cafe/data/menu.txt`에 한 줄을 더합니다. 재료, 알레르기, 써는 장면, 완성 그림은 식약처 레시피의 재료 글자에서 저절로 나옵니다.
- **손님 말:** `cafe/data/days.txt`의 `[요리 이름]` 아래에 한 줄씩 더합니다. 공개 자료에서 가져온 말은 `cafe/data/days_public.txt`에 나온 곳과 함께 적습니다.
- **결국 어떤 날인가:** `cafe/data/meaning.txt`에 요리마다 한 줄씩, "뜻밖에 시간이 비어 신난 날"처럼 넓은 말로 적습니다. 처음 보는 이야기도 뜻으로 찾는 데 씁니다.
- **먹을 때 하는 말:** `cafe/data/said.txt`에 손님의 생각과 주인장의 말을 요리마다 한 줄씩 적습니다. 적지 않은 요리는 맛 설명에서 저절로 만듭니다.
- **더 다듬고 싶은 요리:** `cafe/cards/<식약처 번호>.json`에 카드를 씁니다. 카드에 적은 장면, 모양, 이름이 먼저 쓰입니다.

</details>

<details>
<summary><b>파일</b></summary>

| 파일 | 하는 일 |
| --- | --- |
| `cafe/think.py` | 듣기. 손님 말의 속뜻 풀기 |
| `cafe/keeper.py` | 정하기. 인사, 요리 고르기, 한마디, 간직하기 |
| `cafe/memory.py`, `cafe/kitchen.py`, `cafe/notes.py` | 떠올리기. 지난날, 요리, 쪽지를 벡터DB에서 찾기 |
| `cafe/check.py`, `cafe/safety.py`, `cafe/diet.py` | 지키기. 주인장 말 검사, 힘든 말, 가려 먹는 말 |
| `cafe/dishes.py`, `cafe/looks.py`, `cafe/steps.py`, `cafe/recipe.py` | 요리표, 담는 모습, 조리 순서, 영수증 뒷면의 레시피 |
| `cafe/llm.py`, `cafe/embed.py`, `cafe/store.py` | 언어 모델, 임베딩, Milvus Lite |
| `cafe/server.py`, `cafe/share.py`, `cafe/watch.py`, `cafe/metrics.py` | 서버, 팀 링크, 저장하면 다시 켜기, 익명 사용 지표 |
| `cafe/static/` | 화면과 조리 동작 |
| `cafe/static/sound.js`, `cafe/static/sounds/` | 소리를 내는 코드와 녹음한 소리 |
| `design/blender/` | 3D 모형의 블렌더 원본과 만드는 코드 |
| `cafe/evaluate.py`, `tests/` | 추천 점수 계산, 자동 검사(`python -m pytest tests`) |
| [`tests/guest/`](tests/guest/README.md) | AI를 손님으로 앉혀 식당을 써 보고 감상을 듣는 방법 |
| `cafe/grade.py` | 추천 채점. AI 없이 계산하려면 `python cafe/grade.py --no-ai` |

</details>

<details>
<summary><b>나온 곳</b></summary>

- 레시피: 식품의약품안전처 조리식품의 레시피 DB (이용허락범위 제한 없음)
- 공개 자료의 손님 말 370문장: [songys/Chatbot_data](https://github.com/songys/Chatbot_data)(MIT) 289문장, [Tatoeba](https://tatoeba.org)(CC BY 2.0 FR) 81문장
- 임베딩: [dragonkue/BGE-m3-ko](https://huggingface.co/dragonkue/BGE-m3-ko), 벡터DB: [Milvus Lite](https://github.com/milvus-io/milvus-lite), 화면: [three.js](https://threejs.org)(MIT), 글꼴: [갈무리](https://github.com/quiple/galmuri)(OFL)
- 소리: [Freesound](https://freesound.org)의 CC0 녹음(FSD50K에 실린 것)을 자르고 다듬고 섞음. 하나하나 나온 곳은 [sounds/README.md](cafe/static/sounds/README.md)
- 위의 그림 두 장은 실제 화면이고, 주인장의 말은 개인 컴퓨터에서 돌린 AI가 앞서 한 답을 다시 틀어 찍었습니다. AI를 기다리는 시간과 일부 장면은 잘랐습니다. 주방 뒤편 그림은 Gemini를 켜고 찍었습니다.

</details>
