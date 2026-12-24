from src.data import Annotation, Record
from src.ner import evaluate, to_bio


def make_record(text, spans):
    return Record(
        id="r0000",
        text=text,
        answer_text="",
        answer_links=[],
        url="",
        annotations=[Annotation(t, l, s, s + len(t), False) for t, l, s in spans],
    )


def test_to_bio_tags_first_subword_span():
    rec = make_record("nyeri dada sejak 3 hari", [("nyeri dada", "GEJALA", 0)])
    tokens, tags = to_bio(rec)
    assert tokens[:2] == ["nyeri", "dada"]
    assert tags[:2] == ["B-GEJALA", "I-GEJALA"]
    assert set(tags[2:]) == {"O"}


def test_evaluate_reports_per_label_f1_and_ci():
    rec = make_record("nyeri dada", [("nyeri dada", "GEJALA", 0)])

    class PerfectModel:
        def predict(self, text):
            return [{"token": "nyeri dada", "label": "GEJALA", "start": 0, "end": 10}]

    out = evaluate([rec], PerfectModel(), n_boot=50)
    assert out["f1"]["GEJALA"] == 1.0
    assert out["ci"]["GEJALA"][0] <= out["f1"]["GEJALA"] <= out["ci"]["GEJALA"][1]
