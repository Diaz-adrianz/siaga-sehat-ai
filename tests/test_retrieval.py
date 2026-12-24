import numpy as np

from src.data import Record
from src.retrieval import Index, evaluate


def rec(i, text, answer):
    return Record(id=f"r{i:04d}", text=text, answer_text=answer, answer_links=[], url=f"u{i}", annotations=[])


def fake_embed(texts):
    v = np.array([[sum(map(ord, t)) % 97 / 97.0 + 0.01, 1.0, 1.0] for t in texts], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def test_search_returns_own_record_for_identical_text(tmp_path):
    records = [rec(0, "gatal di tangan", "jawaban A"), rec(1, "nyeri dada", "jawaban B")]
    index = Index.build(records, tmp_path / "idx.npz", embed_fn=fake_embed)
    hits = index.search("gatal di tangan", k=1)
    assert hits[0].record_id == "r0000" and hits[0].answer_text == "jawaban A"


def test_evaluate_reports_strict_lenient_and_leaks(tmp_path):
    records = [rec(0, "gatal di tangan", "A"), rec(1, "gatal di tangan sekali", "B"), rec(2, "nyeri dada", "C")]
    index = Index.build(records, tmp_path / "idx.npz", embed_fn=fake_embed)
    out = evaluate([records[2]], records, index, k=3)
    assert set(out) >= {"recall@1", "recall@5", "mrr", "recall@1_lenient", "leaks"}
