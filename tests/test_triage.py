from src.triage import CLASSES, evaluate_triage, make_verify_sheet, select_fewshot, triage


class FakeLLM:
    def __init__(self, out):
        self.out = out
        self.calls = 0

    def complete(self, prompt, *, model, max_tokens=512):
        self.calls += 1
        return self.out


def test_triage_parses_valid_output():
    out = triage("gatal di tangan", FakeLLM('{"kelas": "Mandiri", "alasan": "ringan"}'), "m", [])
    assert out["kelas"] == "Mandiri"


def test_triage_falls_back_on_bad_output():
    out = triage("gatal di tangan", FakeLLM("bukan json"), "m", [])
    assert out["kelas"] == "Perlu dokter"


def test_fewshot_and_verify_sheet_are_disjoint():
    labels = [{"id": f"r{i:04d}", "kelas": CLASSES[i % 3], "alasan": "x"} for i in range(300)]
    verify = make_verify_sheet(labels, set(), n_per_class=33)
    fewshot = select_fewshot(labels, {v["id"] for v in verify}, n_per_class=2)
    assert len(verify) == 99
    assert not ({v["id"] for v in verify} & {f["id"] for f in fewshot})
    assert len(fewshot) == 6


def test_evaluate_triage_reports_kappa_and_undertriage():
    weak = [{"id": "r0000", "kelas": "Darurat"}, {"id": "r0001", "kelas": "Mandiri"}]
    verified = [
        {"id": "r0000", "kelas_manusia": "Darurat"},
        {"id": "r0001", "kelas_manusia": "Perlu dokter"},
    ]
    out = evaluate_triage(verified, weak)
    assert out["undertriage"] == ["r0001"]
    assert "kappa" in out and "macro_f1" in out and out["recall"]["Darurat"] == 1.0
