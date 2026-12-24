from src.data import align_spans, decode_answer, load_records, split_records


def test_decode_answer_strips_html_and_collects_links():
    raw = '"\\n\\n<p>Alo, terima kasih.</p>\\n<p>Baca <a href=\\"https://www.alodokter.com/x\\">artikel</a>.</p>"'
    text, links = decode_answer(raw)
    assert "<" not in text and ">" not in text
    assert "Alo, terima kasih." in text
    assert links == ["https://www.alodokter.com/x"]


def test_align_spans_marks_ambiguous_and_drops_missing():
    anns = [{"token": "nyeri", "label": "GEJALA"}, {"token": "xyz", "label": "OBAT"}]
    spans, stats = align_spans("nyeri dada dan nyeri kepala", anns)
    assert spans[0].start == 0 and spans[0].ambiguous is True
    assert spans[1].start is None
    assert stats == {"exact": 0, "ambiguous": 1, "normalized": 0, "dropped": 1}


def test_align_spans_matches_flexible_whitespace():
    spans, stats = align_spans(
        "ada benjolan  kecil di lengan", [{"token": "benjolan kecil", "label": "GEJALA"}]
    )
    assert spans[0].start == 4 and stats["normalized"] == 1


def test_split_is_disjoint():
    records = load_records()
    parts = split_records(records)
    ids = [set(r.id for r in parts[k]) for k in ("train", "dev", "test")]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert len(ids[0]) + len(ids[1]) + len(ids[2]) == len(records)
