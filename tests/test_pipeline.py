from src.pipeline import EMERGENCY, MAX_CHARS, Agent
from src.retrieval import Hit


class CountingLLM:
    def __init__(self, out='{"kelas": "Mandiri", "alasan": "ringan"}'):
        self.out = out
        self.calls = 0

    def complete(self, prompt, *, model, max_tokens=512):
        self.calls += 1
        return self.out


class CountingIndex:
    def __init__(self):
        self.searches = 0

    def search(self, query, k=3):
        self.searches += 1
        return [Hit("r0001", 0.8, "Kompres hangat dapat membantu.", "https://www.alodokter.com/a", [])]


class NullNER:
    def predict(self, text):
        return []


def make_agent(llm=None):
    return Agent(NullNER(), CountingIndex(), llm or CountingLLM(), "m", [])


def test_empty_complaint_makes_no_llm_call():
    llm = CountingLLM()
    out = make_agent(llm).reply("   ", [])
    assert llm.calls == 0 and out["jawaban"]["ditolak"] is True


def test_red_flag_short_circuits_without_llm_or_search():
    llm = CountingLLM()
    agent = make_agent(llm)
    out = agent.reply("saya sesak napas dan nyeri dada", [])
    assert out["triage"]["kelas"] == "Darurat" and out["jawaban"]["teks"] == EMERGENCY
    assert llm.calls == 0 and agent.index.searches == 0


def test_overlong_complaint_is_rejected():
    llm = CountingLLM()
    out = make_agent(llm).reply("x" * (MAX_CHARS + 1), [])
    assert llm.calls == 0 and out["jawaban"]["ditolak"] is True


def test_darurat_from_llm_skips_retrieval():
    agent = make_agent(CountingLLM('{"kelas": "Darurat", "alasan": "demam tinggi"}'))
    out = agent.reply("demam 40 derajat sejak semalam", [])
    assert out["triage"]["kelas"] == "Darurat" and agent.index.searches == 0


def test_followup_stops_after_two_turns():
    agent = make_agent()
    history = []
    asked = []
    for _ in range(4):
        out = agent.reply("gatal di tangan", history)
        asked.append(out["tindak_lanjut"])
        history += [{"role": "user", "content": "gatal di tangan"}, {"role": "assistant", "content": "ok"}]
    assert asked[0] is not None and asked[1] is not None and asked[2] is None and asked[3] is None


def test_llm_error_never_escapes():
    class Boom:
        def complete(self, prompt, *, model, max_tokens=512):
            raise RuntimeError("kuota habis")

    out = make_agent(Boom()).reply("gatal di tangan", [])
    assert out["triage"]["kelas"] == "Perlu dokter" and out["jawaban"]["ditolak"] is True


def test_out_of_domain_refusal_without_search():
    llm = CountingLLM('{"kelas": "Mandiri", "alasan": "bukan kesehatan", "kesehatan": false}')
    agent = make_agent(llm)
    out = agent.reply("cara membuat nasi goreng", [])
    assert out["jawaban"]["ditolak"] is True and agent.index.searches == 0
