"""mood_text, 구절, 제안을 세 컬렉션에 정확히 넣는다.

모델은 dragonkue/BGE-m3-ko. 정규화, 코사인, 질의 접두사 없음.
근사 색인은 쓰지 않는다. 기준 숫자는 같은 문장으로 재 잠정값이다.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np

from build_docs import main as build_docs

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = DATA / "cafe.db"
MODEL_NAME = "dragonkue/BGE-m3-ko"

PROBES = [
    "비 오는 저녁이라 밖에 나가기 싫고 따뜻한 국물이 당긴다",
    "그냥 배고파",
    "맛있는 거",
    "이 배의 속력을 계산해 줘",
    "밥은 싫고 골목만 잠깐 걷고 싶다",
    "잎새에 이는 바람에도 나는 괴로워했다",
    "우울해",
    "외로워",
    "피곤해",
    "화가 난다",
    "덥고 시원한 게 먹고 싶다",
    "새우 두부 계란찜이 먹고 싶다",
]


def device_name() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def embed(texts: list[str]) -> np.ndarray:
    import torch
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL_NAME, device=device_name(), model_kwargs={"torch_dtype": torch.float16})
    model.max_seq_length = 256
    parts = []
    batch = 8
    for start in range(0, len(texts), batch):
        part = model.encode(
            texts[start : start + batch],
            batch_size=batch,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        parts.append(np.asarray(part, dtype=np.float32))
        if start % 160 == 0:
            print(f"임베딩 {start}/{len(texts)}", flush=True)
            if torch.backends.mps.is_available():
                torch.mps.empty_cache()
    vectors = np.vstack(parts)
    del model
    return vectors


def collection(client, name: str, ids: list[int], vectors: np.ndarray, labels: list[str], seqs: list[int] | None = None) -> None:
    from pymilvus import DataType

    if seqs is None:
        seqs = ids
    if client.has_collection(name):
        client.drop_collection(name)
    schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
    schema.add_field("id", DataType.INT64, is_primary=True)
    schema.add_field("vector", DataType.FLOAT_VECTOR, dim=int(vectors.shape[1]))
    schema.add_field("label", DataType.VARCHAR, max_length=512)
    schema.add_field("rcp_seq", DataType.INT64)
    index = client.prepare_index_params()
    index.add_index(field_name="vector", metric_type="COSINE", index_type="FLAT")
    client.create_collection(collection_name=name, schema=schema, index_params=index)
    rows = []
    for doc_id, vector, label, seq in zip(ids, vectors, labels, seqs):
        rows.append({"id": int(doc_id), "vector": vector.tolist(), "label": label[:500], "rcp_seq": int(seq)})
    for start in range(0, len(rows), 200):
        client.insert(collection_name=name, data=rows[start : start + 200])
    client.flush(name)


def top_two(client, name: str, vector: np.ndarray) -> list[tuple[float, str]]:
    hits = client.search(
        collection_name=name,
        data=[vector.tolist()],
        limit=8,
        output_fields=["label"],
        search_params={"metric_type": "COSINE"},
    )[0]
    found = []
    seen = set()
    for hit in hits:
        entity = hit.get("entity") or {}
        label = entity.get("label") or ""
        if label in seen:
            continue
        seen.add(label)
        found.append((float(hit["distance"]), label))
        if len(found) == 2:
            break
    while len(found) < 2:
        found.append((-1.0, ""))
    return found


def calibrate(client, query_vectors: np.ndarray) -> dict:
    report = []
    for text, vector in zip(PROBES, query_vectors):
        recipes = top_two(client, "recipes", vector)
        suggestions = top_two(client, "suggestions", vector)
        quotes = top_two(client, "quotes", vector)
        report.append(
            {
                "text": text,
                "recipe": recipes[0][0],
                "recipe_margin": recipes[0][0] - recipes[1][0],
                "recipe_label": recipes[0][1],
                "suggestion": suggestions[0][0],
                "suggestion_label": suggestions[0][1],
                "quote": quotes[0][0],
                "quote_label": quotes[0][1],
            }
        )
    food, vague, _tasty, physics, walk, poem = report[:6]
    recipe_floor = (food["recipe"] + physics["recipe"]) / 2
    if not (physics["recipe"] < recipe_floor < food["recipe"]):
        recipe_floor = physics["recipe"] + 0.01
    suggestion_floor = (walk["suggestion"] + physics["suggestion"]) / 2
    ask_margin = (food["recipe_margin"] + vague["recipe_margin"]) / 2
    if ask_margin <= 0:
        ask_margin = 0.01
    win_gap = walk["suggestion"] - walk["recipe"]
    suggestion_win = max(win_gap / 2, 0.02) if win_gap > 0 else 0.05
    quote_floor = (poem["quote"] + food["quote"]) / 2
    thresholds = {
        "note": "잠정값. 12월 20일 점수 표로 다시 정한다. 시연이 밋밋하다고 내리지 않는다.",
        "recipe_floor": round(recipe_floor, 4),
        "suggestion_floor": round(suggestion_floor, 4),
        "ask_margin": round(ask_margin, 4),
        "suggestion_win": round(suggestion_win, 4),
        "quote_floor": round(quote_floor, 4),
        "probe": report,
    }
    (DATA / "thresholds.json").write_text(json.dumps(thresholds, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(thresholds, ensure_ascii=False, indent=2), flush=True)
    return thresholds


def main() -> None:
    from pymilvus import MilvusClient

    docs = build_docs()
    quotes = json.loads((ROOT / "quotes.json").read_text(encoding="utf-8"))
    suggestions = json.loads((ROOT / "suggestions.json").read_text(encoding="utf-8"))
    extra_rows = []
    for doc in docs:
        for line in doc.get("mood_lines") or []:
            extra_rows.append((doc["rcp_seq"], doc["dish_name"], line))
    texts = [doc["mood_text"] for doc in docs]
    texts += [line for _, _, line in extra_rows]
    texts += [item["quote"] for item in quotes]
    texts += [item["text"] for item in suggestions]
    vectors = embed(texts)
    n_docs = len(docs)
    n_extra = len(extra_rows)
    n_quotes = len(quotes)
    recipe_vectors = vectors[: n_docs + n_extra]
    quote_vectors = vectors[n_docs + n_extra : n_docs + n_extra + n_quotes]
    suggestion_vectors = vectors[n_docs + n_extra + n_quotes :]
    np.save(DATA / "vectors.npy", vectors)
    recipe_ids = [doc["rcp_seq"] for doc in docs] + [10_000_000 + i for i in range(n_extra)]
    recipe_labels = [doc["dish_name"] for doc in docs] + [name for _, name, _ in extra_rows]
    recipe_seqs = [doc["rcp_seq"] for doc in docs] + [seq for seq, _, _ in extra_rows]
    if DB_PATH.exists():
        shutil.rmtree(DB_PATH) if DB_PATH.is_dir() else DB_PATH.unlink()
    client = MilvusClient(uri=str(DB_PATH))
    collection(client, "recipes", recipe_ids, recipe_vectors, recipe_labels, recipe_seqs)
    print(f"요리 벡터 {n_docs} + 기분 문장 {n_extra}", flush=True)
    collection(client, "quotes", list(range(n_quotes)), quote_vectors, [item["quote"][:80] for item in quotes])
    collection(
        client,
        "suggestions",
        list(range(len(suggestions))),
        suggestion_vectors,
        [item["title"] for item in suggestions],
    )
    print("컬렉션 적재 완료", flush=True)
    query_vectors = embed(PROBES)
    calibrate(client, query_vectors)


if __name__ == "__main__":
    main()
