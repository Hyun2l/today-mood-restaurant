"""벡터DB(Milvus Lite) 여는 곳. 파일 하나에 요리와 기억을 따로 담는다."""

from __future__ import annotations

from pathlib import Path
from threading import RLock

import numpy as np

from embed import DIM


TIDY = 200          # 새로 넣은 줄이 이만큼 쌓이면 정리한다


class Store:
    """Milvus Lite는 파일 하나를 한 프로세스만 연다. 서버를 켠 채 시험을 돌릴 때는 다른 폴더를 쓴다."""

    def __init__(self, folder: Path) -> None:
        from pymilvus import MilvusClient

        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.lock = RLock()
        self._loose: dict[str, int] = {}
        # 기본값은 10초마다 확인 신호를 보내는데, Milvus Lite가 그걸 너무 잦다고 보고 연결을 끊는다. 5분으로 늘린다.
        calm = {"grpc.keepalive_time_ms": 300_000, "grpc.keepalive_permit_without_calls": False}
        self.client = MilvusClient(uri=str(folder / "diner.db"), grpc_options=calm)

    def ensure(self, name: str, fields: list[tuple[str, str, int]]) -> None:
        """fields는 (이름, 'text'|'int', 최대 글자 수). 벡터 칸과 번호 칸은 늘 있다."""
        from pymilvus import DataType

        with self.lock:
            if self.client.has_collection(name):
                self.client.flush(name)
                self.client.load_collection(name)
                return
            schema = self.client.create_schema(auto_id=False, enable_dynamic_field=False)
            schema.add_field("id", DataType.INT64, is_primary=True)
            schema.add_field("vector", DataType.FLOAT_VECTOR, dim=DIM)
            for field, kind, length in fields:
                if kind == "int":
                    schema.add_field(field, DataType.INT64)
                else:
                    schema.add_field(field, DataType.VARCHAR, max_length=length)
            index = self.client.prepare_index_params()
            index.add_index(field_name="vector", index_type="FLAT", metric_type="COSINE")
            self.client.create_collection(name, schema=schema, index_params=index)
            self.client.load_collection(name)

    def drop(self, name: str) -> None:
        with self.lock:
            if self.client.has_collection(name):
                self.client.drop_collection(name)

    def insert(self, name: str, rows: list[dict]) -> None:
        with self.lock:
            for start in range(0, len(rows), 200):
                self.client.insert(name, rows[start:start + 200])
            # 새로 넣은 줄은 정리하기 전까지 하나씩 훑어서 느리다. 10,000줄에서 찾기가 886ms, 정리한 뒤에는 9ms였다(실험.md 6번)
            self._loose[name] = self._loose.get(name, 0) + len(rows)
            if self._loose[name] >= TIDY:
                self.client.flush(name)
                self._loose[name] = 0

    def search(self, name: str, vector: np.ndarray, where: str, limit: int, output: list[str]) -> list[dict]:
        with self.lock:
            hits = self.client.search(collection_name=name, data=[np.asarray(vector, dtype=np.float32).tolist()], filter=where,
                                      limit=limit, output_fields=output, search_params={"metric_type": "COSINE"})[0]
        return [{**(hit.get("entity") or {}), "id": int(hit["id"]), "score": float(hit["distance"])} for hit in hits]

    def query(self, name: str, where: str, output: list[str], limit: int = 5000) -> list[dict]:
        with self.lock:
            return self.client.query(collection_name=name, filter=where, output_fields=output, limit=limit)

    def delete(self, name: str, where: str) -> None:
        with self.lock:
            self.client.delete(collection_name=name, filter=where)

    def count(self, name: str) -> int:
        with self.lock:
            if not self.client.has_collection(name):
                return 0
            self.client.load_collection(name)      # 껐다 켜면 내려가 있어서 먼저 올린다
            return len(self.client.query(collection_name=name, filter="id >= 0", output_fields=["id"], limit=16000))

    def close(self) -> None:
        with self.lock:
            self.client.close()


def quote(text: str) -> str:
    """검색 조건에 넣을 글자. 따옴표로 조건을 깨지 못하게 한다."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
