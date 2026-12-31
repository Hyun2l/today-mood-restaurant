"""벡터DB(Milvus Lite) 여는 곳. 파일 하나에 요리와 기억을 분리해 저장."""

from __future__ import annotations

from pathlib import Path
from threading import RLock

import numpy as np

from embed import DIM


TIDY = 200          # 정리를 실행하는 새 줄 수


class Store:
    """Milvus Lite는 파일 하나를 한 프로세스만 열 수 있음. 서버를 켠 채 시험을 실행할 때는 다른 폴더 사용."""

    def __init__(self, folder: Path) -> None:
        from pymilvus import MilvusClient

        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.lock = RLock()
        self._loose: dict[str, int] = {}
        # 확인 신호 간격을 기본값 10초에서 5분으로 변경 (10초는 너무 잦아 Milvus Lite가 연결 차단)
        calm = {"grpc.keepalive_time_ms": 300_000, "grpc.keepalive_permit_without_calls": False}
        self.client = MilvusClient(uri=str(folder / "diner.db"), grpc_options=calm)

    def ensure(self, name: str, fields: list[tuple[str, str, int]]) -> None:
        """fields는 (이름, 'text'|'int', 최대 글자 수). 벡터 칸과 번호 칸은 항상 포함."""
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
            # 새로 넣은 줄은 정리 전까지 하나씩 훑으므로 느린 검색 (10,000줄에서 정리 전 886ms, 정리 후 9ms, 실험.md 6번)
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
            self.client.load_collection(name)      # 재시작하면 내려가 있으므로 먼저 로드
            return len(self.client.query(collection_name=name, filter="id >= 0", output_fields=["id"], limit=16000))

    def close(self) -> None:
        with self.lock:
            self.client.close()


def quote(text: str) -> str:
    """검색 조건에 넣을 글자. 따옴표로 조건이 깨지는 것 방지."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
