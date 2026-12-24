import json
import re

MIN_SCORE = 0.5

REFERRAL = (
    "Maaf, saya belum bisa menyusun jawaban yang aman untuk keluhan ini. "
    "Silakan konsultasikan keluhan Anda ke dokter atau fasilitas kesehatan terdekat."
)

_DOSAGE_RE = re.compile(r"\d+\s*(mg|ml|mcg|gram|tablet|kapsul|sendok)", re.IGNORECASE)
_CITE_RE = re.compile(r"\[(\d+)\]")


def has_dosage(text: str) -> bool:
    return bool(_DOSAGE_RE.search(text))


def _refuse(alasan: str) -> dict:
    return {"teks": REFERRAL, "sitasi": [], "ditolak": True, "alasan": alasan}


def draft_answer(complaint: str, intake: dict, triage: dict, hits, llm, model: str) -> dict:
    if not hits or hits[0].score < MIN_SCORE:
        return _refuse("sumber tidak cukup relevan")
    sumber = "\n\n".join(f"[{i + 1}] {h.answer_text}\nSumber: {h.url}" for i, h in enumerate(hits))
    prompt = (
        "Kamu asisten literasi kesehatan berbahasa Indonesia.\n"
        "Susun jawaban singkat HANYA dari sumber bernomor di bawah.\n"
        "Aturan wajib:\n"
        "- Jangan mendiagnosis, jangan meresepkan, jangan menyebut dosis obat.\n"
        "- Kutip nomor sumber yang kamu pakai dengan format [1], [2], dst.\n"
        "- Sebutkan tingkat urgensi keluhan dan sarankan konsultasi ke dokter.\n"
        "- Jika sumber tidak cukup, katakan bahwa informasi belum cukup.\n\n"
        f"Keluhan: {complaint}\n"
        f"Data intake: {json.dumps(intake, ensure_ascii=False)}\n"
        f"Triase: {json.dumps(triage, ensure_ascii=False)}\n\n"
        f"Sumber:\n{sumber}\n\n"
        "Jawaban:"
    )
    try:
        draft = llm.complete(prompt, model=model, max_tokens=1500)
    except Exception:
        return _refuse("gagal menyusun jawaban")
    if not draft.strip():
        return _refuse("gagal menyusun jawaban")
    if has_dosage(draft):
        return _refuse("jawaban memuat dosis")
    cited = sorted({int(n) for n in _CITE_RE.findall(draft)})
    sitasi = [{"nomor": n, "url": hits[n - 1].url} for n in cited if 1 <= n <= len(hits)]
    return {"teks": draft, "sitasi": sitasi, "ditolak": False, "alasan": None}
