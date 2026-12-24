import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
_MODEL = None


def embed(texts: list[str]) -> np.ndarray:
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        _MODEL = SentenceTransformer(EMBED_MODEL)
    return np.asarray(_MODEL.encode(list(texts), normalize_embeddings=True), dtype=np.float32)


@dataclass
class Hit:
    record_id: str
    score: float
    answer_text: str
    url: str
    links: list[str]


class Index:
    def __init__(self, ids: list[str], vectors: np.ndarray, meta: dict, embed_fn=embed):
        self.ids = ids
        self.vectors = vectors
        self.meta = meta
        self.embed_fn = embed_fn

    @classmethod
    def build(cls, records, path: Path, embed_fn=embed) -> "Index":
        path = Path(path)
        ids = [r.id for r in records]
        vectors = embed_fn([r.answer_text for r in records])
        meta = {
            r.id: {"answer_text": r.answer_text, "url": r.url, "links": r.answer_links}
            for r in records
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, vectors=vectors, ids=np.array(ids))
        sidecar = path.with_suffix(".json")
        sidecar.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        return cls(ids, vectors, meta, embed_fn)

    @classmethod
    def load(cls, path: Path, embed_fn=embed) -> "Index":
        path = Path(path)
        data = np.load(path)
        ids = [str(x) for x in data["ids"]]
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        return cls(ids, data["vectors"].astype(np.float32), meta, embed_fn)

    def search(self, query: str, k: int = 3) -> list[Hit]:
        q = self.embed_fn([query])[0]
        scores = self.vectors @ q
        top = np.argsort(-scores)[: min(k, len(self.ids))]
        hits = []
        for i in top:
            rid = self.ids[int(i)]
            m = self.meta[rid]
            hits.append(Hit(rid, float(scores[int(i)]), m["answer_text"], m["url"], m["links"]))
        return hits


def evaluate(
    test_records,
    all_records,
    index: Index,
    k: int = 5,
    dup_threshold: float = 0.95,
) -> dict:
    kk = max(k, 5)
    q_vecs = index.embed_fn([r.text for r in all_records])
    pos = {r.id: i for i, r in enumerate(all_records)}
    near: dict[str, set[str]] = {}
    for r in test_records:
        sims = q_vecs @ q_vecs[pos[r.id]]
        near[r.id] = {all_records[j].id for j in np.where(sims >= dup_threshold)[0]} - {r.id}
    test_ids = {r.id for r in test_records}
    leaks = 0
    for r in test_records:
        if any(nid not in test_ids for nid in near[r.id]):
            leaks += 1
    hits_at_1 = hits_at_k = lenient_at_1 = lenient_at_k = 0
    rr = rr_len = 0.0
    failures = []
    for r in test_records:
        ranked = [h.record_id for h in index.search(r.text, k=kk)]
        gold = {r.id}
        gold_len = gold | near[r.id]
        if r.id in ranked[:1]:
            hits_at_1 += 1
        if r.id in ranked[:5]:
            hits_at_k += 1
        else:
            failures.append(r.id)
        if r.id in ranked:
            rr += 1.0 / (ranked.index(r.id) + 1)
        first = next((i for i, rid in enumerate(ranked) if rid in gold_len), None)
        if first is not None:
            if first == 0:
                lenient_at_1 += 1
            if first < 5:
                lenient_at_k += 1
            rr_len += 1.0 / (first + 1)
    n = len(test_records)
    return {
        "n": n,
        "task": "retrieve own doctor answer for held-out test question",
        "recall@1": hits_at_1 / n,
        "recall@5": hits_at_k / n,
        "mrr": rr / n,
        "recall@1_lenient": lenient_at_1 / n,
        "recall@5_lenient": lenient_at_k / n,
        "mrr_lenient": rr_len / n,
        "leaks": leaks,
        "failures": failures,
    }
