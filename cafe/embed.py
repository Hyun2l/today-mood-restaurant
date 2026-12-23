"""문장을 뜻이 담긴 숫자 1024개로 바꾼다. 요리와 기억이 같은 모델을 쓴다."""

from __future__ import annotations

import hashlib
from pathlib import Path
from threading import Lock

import numpy as np

MODEL_NAME = "dragonkue/BGE-m3-ko"
DIM = 1024


class Embedder:
    """처음 부를 때 모델을 올린다. 한 번 바꾼 문장은 파일에 적어 두고 다시 계산하지 않는다."""

    def __init__(self, cache: Path | None = None) -> None:
        self._model = None
        self._lock = Lock()
        self._cache_file = cache
        self._cache: dict[str, np.ndarray] = {}
        if cache and cache.is_file():
            with np.load(cache, allow_pickle=False) as saved:
                self._cache = {key: saved[key] for key in saved.files}

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha1(f"{MODEL_NAME}\n{text}".encode()).hexdigest()

    def load(self):
        """모델을 올린다. 벡터DB보다 먼저 불러야 한다(store.py의 open_store)."""
        if self._model is None:
            import torch
            from sentence_transformers import SentenceTransformer

            if torch.backends.mps.is_available():
                device, dtype = "mps", torch.float16
            elif torch.cuda.is_available():
                device, dtype = "cuda", torch.float16
            else:
                device, dtype = "cpu", torch.float32
            options = {"device": device, "model_kwargs": {"dtype": dtype}}
            try:
                self._model = SentenceTransformer(MODEL_NAME, local_files_only=True, **options)      # 받아 둔 것이 있으면 인터넷을 쓰지 않는다
            except (OSError, ValueError):
                self._model = SentenceTransformer(MODEL_NAME, **options)
            self._model.max_seq_length = 256
        return self._model

    def many(self, texts: list[str], keep: bool = False) -> np.ndarray:
        """keep이 참이면 파일에 적어 둔다. 요리표처럼 늘 같은 문장에만 쓰고, 손님 말에는 쓰지 않는다."""
        keys = [self._key(text) for text in texts]
        with self._lock:
            missing = [i for i, key in enumerate(keys) if key not in self._cache]
            fresh: dict[str, np.ndarray] = {}
            if missing:
                vectors = self.load().encode([texts[i] for i in missing], batch_size=16, normalize_embeddings=True,
                                              convert_to_numpy=True, show_progress_bar=False)
                fresh = {keys[i]: np.asarray(v, dtype=np.float32) for i, v in zip(missing, vectors)}
            if keep and fresh:
                self._cache.update(fresh)
                if self._cache_file:
                    self._cache_file.parent.mkdir(parents=True, exist_ok=True)
                    np.savez(self._cache_file, **self._cache)
            return np.stack([self._cache.get(key, fresh.get(key)) for key in keys])

    def one(self, text: str) -> np.ndarray:
        return self.many([text])[0]
