"""진짜 모델 없이 흐름을 시험하는 가짜 임베딩과 가짜 언어 모델."""

import re
import zlib

import numpy as np


class FakeEmbedder:
    """두 글자 조각이 겹치는 만큼 가까워지는 임베딩."""

    def load(self):
        pass

    def many(self, texts, keep=False):
        out = []
        for text in texts:
            vector = np.zeros(1024, dtype=np.float32)
            for word in re.findall(r"[가-힣A-Za-z0-9]+", text):
                for i in range(max(1, len(word) - 1)):
                    vector[zlib.crc32(word[i:i + 2].encode()) % 1024] += 1
            norm = np.linalg.norm(vector)
            out.append(vector / norm if norm else np.eye(1, 1024, dtype=np.float32)[0])
        return np.stack(out)

    def one(self, text):
        return self.many([text])[0]


class FakeLLM:
    """부른 순서대로 정해 둔 답을 준다. 함수면 불러서 답을 만든다."""

    def __init__(self, **answers):
        self.answers = {name: list(queue) for name, queue in answers.items()}
        self.calls = []

    def ask(self, system, user, schema, name, temperature=0.4, max_tokens=700):
        self.calls.append((name, user))
        queue = self.answers.get(name) or []
        if not queue:
            from llm import LLMError
            raise LLMError("모델이 꺼져 있다")
        answer = queue.pop(0)
        return answer(user) if callable(answer) else answer
