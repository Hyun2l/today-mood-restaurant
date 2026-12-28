"""언어 모델 부르기. OpenAI 형식의 주소면 무엇이든 된다(Gemini, LM Studio, 학교 GPU 서버).

모델에게는 늘 정해진 칸(JSON)으로 답하게 한다. 칸을 강제하는 기능이 없는 서버면 말로 부탁하고 코드가 골라 읽는다.
"""

from __future__ import annotations

import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import Future

MODES = ("schema", "object", "plain")
RETRY_SECONDS = 2           # 붐빈다고 하면(429, 503) 이만큼 쉬고 한 번만 더 부른다
SILENT_SECONDS = 20         # 답이 없으면 이만큼은 다시 부르지 않는다
FIRST_SHARE = 0.55          # 예비 모델이 남아 있으면 앞 모델은 남은 시간의 이만큼만 기다린다
REST = {"하루": 3600, "붐빔": 60, "없음": 24 * 3600}          # 막힌 모델을 이만큼(초) 건너뛴다. 하루 한도는 언제 풀리는지 몰라 한 시간마다 다시 본다


class LLMError(RuntimeError):
    """rest는 이 모델을 건너뛸 시간(초). 0이면 모델 탓이 아니거나 모르는 것이고, None이면 다른 모델을 불러도 소용없다."""

    def __init__(self, text: str, rest: float | None = 0) -> None:
        super().__init__(text)
        self.rest = rest


def pick_json(text: str) -> dict:
    """답 속에서 첫 번째 온전한 {…}를 꺼낸다. 생각을 적는 모델의 <think> 부분은 버린다."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start = text.find("{")
    while start >= 0:
        depth, quoted, escaped = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if quoted:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    quoted = False
            elif ch == '"':
                quoted = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        found = json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break
                    if isinstance(found, dict):
                        return found
                    break
        start = text.find("{", start + 1)
    raise LLMError("답에서 JSON을 찾지 못했다")


def fit(data: dict, schema: dict) -> dict:
    """정해 둔 칸만 남기고, 꼭 있어야 할 칸이 없거나 고를 수 없는 값이면 알린다."""
    out = {}
    for name, rule in schema["properties"].items():
        value = data.get(name)
        kind = rule["type"]
        if value is None:
            if name in schema.get("required", []):
                raise LLMError(f"'{name}' 칸이 비었다")
            value = {"string": "", "array": [], "integer": 0, "boolean": False, "object": {}}[kind]
        elif kind == "string":
            value = " ".join(str(value).split())
            if "enum" in rule and value not in rule["enum"]:
                raise LLMError(f"'{name}'은 {rule['enum']} 가운데 하나여야 한다")
        elif kind == "integer":
            try:
                value = int(value)
            except (TypeError, ValueError):
                value = 0
        elif kind == "array":
            value = value if isinstance(value, list) else [value]
        elif kind == "boolean":
            value = value is True or str(value).lower() == "true"
        elif kind == "object" and not isinstance(value, dict):
            value = {}
        out[name] = value
    return out


def fetch(request: urllib.request.Request, seconds: float) -> bytes:
    """정한 시간까지만 기다린다. urlopen의 timeout은 주소마다, 조금씩 읽을 때마다 새로 세어서 전체 시간을 막지 못한다."""
    answer: Future = Future()

    def run() -> None:
        try:
            with urllib.request.urlopen(request, timeout=seconds) as response:
                answer.set_result(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 429:
                try:
                    error.why = error.read(20000).decode("utf-8", "ignore")          # 어느 한도에 걸렸는지 적혀 있다
                except (OSError, http.client.HTTPException):
                    pass
            answer.set_exception(error)
        except Exception as error:
            answer.set_exception(error)

    threading.Thread(target=run, daemon=True).start()
    return answer.result(seconds)


class LLM:
    def __init__(self, base_url: str, model: str, api_key: str = "", effort: str = "", timeout: float = 15, spare: tuple[str, ...] = ()) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.timeout, self.effort = model, timeout, effort
        self._key = api_key
        self._mode = 0          # 이 서버에서 통하는 방식을 한 번 찾으면 기억한다
        self.spare = tuple(name for name in spare if name != model)
        self._resting: dict[str, float] = {}          # 막힌 모델 -> 다시 불러 볼 때
        self._silent = 0.0      # 아무 모델도 답하지 않았으면 이때까지는 부르지 않는다. 와이파이가 멎었을 때 부를 때마다 15초씩 기다리지 않는다

    def ask(self, system: str, user: str, schema: dict, name: str, temperature: float = 0.4, max_tokens: int = 700) -> dict:
        problem, until = "", time.monotonic() + self.timeout         # 다시 부르는 것까지 모두 이때 안에 끝낸다
        for _ in range(2):
            text = self._send(system, user + (f"\n\n앞의 답은 쓸 수 없었다: {problem}. 고쳐서 JSON만 다시 적는다." if problem else ""),
                              schema, name, temperature, max_tokens, until)
            try:
                return fit(pick_json(text), schema)
            except LLMError as error:
                problem = str(error)
        raise LLMError(problem)

    def _send(self, system: str, user: str, schema: dict, name: str, temperature: float, max_tokens: int, until: float) -> str:
        """쓸 수 있는 모델을 차례로 부른다. 무료 한도는 모델마다 따로 세므로, 하나가 막혀도 다음 모델은 답할 수 있다."""
        now, everyone = time.monotonic(), (self.model, *self.spare)
        if now < self._silent:
            raise LLMError("방금 모델에 닿지 못해 잠시 부르지 않는다")
        ready = [model for model in everyone if self._resting.get(model, 0) <= now] or [min(everyone, key=lambda model: self._resting[model])]
        for i, model in enumerate(ready):
            last, now = i == len(ready) - 1, time.monotonic()
            try:
                return self._call(model, last, system, user, schema, name, temperature, max_tokens, until if last else now + (until - now) * FIRST_SHARE)
            except LLMError as error:
                if error.rest and self.spare:
                    self._resting[model] = time.monotonic() + error.rest
                    print(f"  AI {model}: {error}." + ("" if last else f" {ready[i + 1]}에게 맡깁니다."), flush=True)
                if last or error.rest is None or until - time.monotonic() < self.timeout * 0.1:
                    if isinstance(error.__cause__, TimeoutError):
                        self._silent = time.monotonic() + SILENT_SECONDS
                    raise
        raise AssertionError

    def _call(self, model: str, last: bool, system: str, user: str, schema: dict, name: str, temperature: float, max_tokens: int, until: float) -> str:
        waited, stumbled, step = False, False, self._mode
        while True:
            mode = MODES[step]
            body: dict = {"model": model, "temperature": temperature, "max_tokens": max_tokens + (0 if model == self.model else 1000)}          # 예비 모델은 답하기 전에 생각을 적느라 칸이 모자랄 수 있다
            shape = ""
            if mode == "schema":
                body["response_format"] = {"type": "json_schema", "json_schema": {"name": name, "schema": schema}}
            else:
                shape = "\n\n답은 아래 칸을 가진 JSON 하나만 적는다. 다른 말은 적지 않는다.\n" + json.dumps(schema["properties"], ensure_ascii=False)
                if mode == "object":
                    body["response_format"] = {"type": "json_object", "schema": schema}    # llama.cpp 계열은 schema까지 지킨다
            if self.effort:
                body["reasoning_effort"] = self.effort
            body["messages"] = [{"role": "system", "content": system + shape}, {"role": "user", "content": user}]
            headers = {"Content-Type": "application/json"}
            if self._key:
                headers["Authorization"] = f"Bearer {self._key}"
            try:
                request = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers=headers, method="POST")
                text = json.loads(fetch(request, max(0.1, until - time.monotonic())).decode())["choices"][0]["message"]["content"] or ""
                if not isinstance(text, str):
                    raise TypeError
                if not stumbled:
                    self._mode = step       # 통한 방식만 기억한다. 서버가 잠깐 넘어진 것(500) 때문에 낮은 방식에 눌러앉지 않는다
                return text
            except urllib.error.HTTPError as error:
                if error.code in (400, 415, 422, 500) and step < len(MODES) - 1:      # 칸 지정을 모르는 서버. 500으로 답하는 곳도 있다
                    step, stumbled = step + 1, stumbled or error.code == 500
                    continue
                after = error.headers.get("Retry-After") or ""              # 초 대신 날짜로 알려 주는 곳도 있다
                rest = min(4, int(after)) if after.isdigit() else RETRY_SECONDS
                whole_day = error.code == 429 and "PerDay" in getattr(error, "why", "")
                if error.code in (429, 503) and last and not whole_day and not waited and time.monotonic() + rest < until:         # 쉬고 나면 시간이 없을 때는 바로 그만둔다
                    waited = True
                    time.sleep(rest)
                    continue
                blocked = None if error.code in (401, 403) else REST["하루"] if whole_day else REST["없음"] if error.code == 404 else REST["붐빔"]
                raise LLMError("오늘 쓸 수 있는 횟수를 다 썼다" if whole_day else f"모델 서버가 {error.code}로 답했다", blocked) from None
            except (OSError, http.client.HTTPException) as error:
                slow = isinstance(error, TimeoutError)
                raise LLMError(f"모델에 닿지 못했다({type(error).__name__})", REST["붐빔"] if slow else 0) from (TimeoutError() if slow else None)
            except (KeyError, IndexError, TypeError, ValueError) as error:      # 원래 오류 글에는 키가 섞일 수 있어 이름만 옮긴다
                raise LLMError(f"모델과 말이 통하지 않았다({type(error).__name__})") from None
