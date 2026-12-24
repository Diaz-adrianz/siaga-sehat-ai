from src.answer import REFERRAL, draft_answer, has_dosage
from src.retrieval import Hit

HITS = [
    Hit(
        "r0001",
        0.8,
        "Biopsi kulit adalah tindakan pengambilan jaringan.",
        "https://www.alodokter.com/a",
        [],
    )
]


class FakeLLM:
    def __init__(self, out):
        self.out = out
        self.calls = 0

    def complete(self, prompt, *, model, max_tokens=512):
        self.calls += 1
        if isinstance(self.out, Exception):
            raise self.out
        return self.out


def test_dosage_in_draft_is_replaced_by_referral():
    llm = FakeLLM("Minum parasetamol 500 mg tiga kali sehari [1].")
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, HITS, llm, "m")
    assert out["ditolak"] is True and out["teks"] == REFERRAL
    assert "500 mg" not in out["teks"]


def test_low_score_hits_refuse_without_calling_llm():
    llm = FakeLLM("apa pun")
    low = [Hit("r0002", 0.3, "x", "u", [])]
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, low, llm, "m")
    assert out["ditolak"] is True and llm.calls == 0


def test_citations_map_to_hit_urls():
    llm = FakeLLM("Prosedur dilakukan dengan anestesi lokal [1].")
    out = draft_answer("biopsi", {}, {"kelas": "Perlu dokter"}, HITS, llm, "m")
    assert out["ditolak"] is False
    assert out["sitasi"] == [{"nomor": 1, "url": "https://www.alodokter.com/a"}]


def test_llm_error_returns_referral():
    llm = FakeLLM(RuntimeError("kuota habis"))
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, HITS, llm, "m")
    assert out["ditolak"] is True and out["teks"] == REFERRAL


def test_has_dosage():
    assert has_dosage("2 tablet") and has_dosage("10 ml") and not has_dosage("kompres hangat")


def test_empty_draft_returns_referral():
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, HITS, FakeLLM("   "), "m")
    assert out["ditolak"] is True and out["teks"] == REFERRAL
