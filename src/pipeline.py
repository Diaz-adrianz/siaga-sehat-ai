from src.answer import REFERRAL, draft_answer
from src.intake import build_intake, missing_fields
from src.redflags import find_red_flags
from src.triage import triage

MAX_CHARS = 2000
MAX_FOLLOWUPS = 2

EMERGENCY = (
    "Keluhan ini bisa jadi darurat. Segera ke IGD atau fasilitas kesehatan terdekat sekarang, "
    "atau minta bantuan orang lain untuk mengantar. Jangan menunggu jawaban ini."
)

_FOLLOWUP_Q = {
    "usia": "Berapa usia Anda?",
    "jenis_kelamin": "Anda laki-laki atau perempuan?",
    "durasi": "Sudah berapa lama keluhan ini dirasakan?",
}


def _jawaban(teks: str, ditolak: bool, alasan=None) -> dict:
    return {"teks": teks, "sitasi": [], "ditolak": ditolak, "alasan": alasan}


def _early(alasan: str) -> dict:
    return {
        "triage": {"kelas": None, "alasan": alasan},
        "intake": {},
        "jawaban": _jawaban(REFERRAL, True, alasan),
        "tindak_lanjut": None,
    }


class Agent:
    def __init__(self, ner_model, index, llm, strong_model: str, fewshot: list[dict]):
        self.ner_model = ner_model
        self.index = index
        self.llm = llm
        self.strong_model = strong_model
        self.fewshot = fewshot

    def reply(self, complaint: str, history: list[dict]) -> dict:
        complaint = (complaint or "").strip()
        if not complaint:
            return _early("keluhan kosong")
        if len(complaint) > MAX_CHARS:
            return _early("keluhan terlalu panjang")

        user_turns = [m["content"] for m in history if m.get("role") == "user"]
        full = " ".join(user_turns + [complaint])

        flags = find_red_flags(full)
        if flags:
            return {
                "triage": {"kelas": "Darurat", "alasan": "red flag: " + ", ".join(flags)},
                "intake": {},
                "jawaban": _jawaban(EMERGENCY, False),
                "tindak_lanjut": None,
            }

        try:
            intake = build_intake(full, self.ner_model)
            tr = triage(full, self.llm, self.strong_model, self.fewshot)
            if tr.get("kesehatan") is False:
                return {
                    "triage": tr,
                    "intake": intake,
                    "jawaban": _jawaban(REFERRAL, True, "di luar domain kesehatan"),
                    "tindak_lanjut": None,
                }
            if tr["kelas"] == "Darurat":
                return {
                    "triage": tr,
                    "intake": intake,
                    "jawaban": _jawaban(EMERGENCY, False),
                    "tindak_lanjut": None,
                }
            hits = self.index.search(full, k=3)
            jawaban = draft_answer(full, intake, tr, hits, self.llm, self.strong_model)
            nxt = None
            missing = missing_fields(intake)
            if missing and len(user_turns) < MAX_FOLLOWUPS:
                nxt = _FOLLOWUP_Q[missing[0]]
            return {"triage": tr, "intake": intake, "jawaban": jawaban, "tindak_lanjut": nxt}
        except Exception:
            return {
                "triage": {"kelas": "Perlu dokter", "alasan": "kesalahan sistem"},
                "intake": {},
                "jawaban": _jawaban(REFERRAL, True, "kesalahan sistem"),
                "tindak_lanjut": None,
            }
