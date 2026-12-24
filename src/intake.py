import re

from src.ner import LABELS

_AGE_RE = re.compile(r"usia\s+(\d+)\s*(tahun|bulan|minggu|hari)", re.IGNORECASE)
_SEX_RE = re.compile(r"\b(laki-laki|pria|perempuan|wanita)\b", re.IGNORECASE)
_SEX_MAP = {"laki-laki": "laki-laki", "pria": "laki-laki", "perempuan": "perempuan", "wanita": "perempuan"}
_DUR_RE = re.compile(
    r"(?:sejak|selama|sudah)\s+(\d+\s*(?:hari|minggu|bulan|tahun|jam))", re.IGNORECASE
)
MISSING_KEYS = ["usia", "jenis_kelamin", "durasi"]


def extract_fields(text: str) -> dict:
    out = {"usia": None, "usia_satuan": None, "jenis_kelamin": None, "durasi": None}
    m = _AGE_RE.search(text)
    if m:
        out["usia"] = int(m.group(1))
        out["usia_satuan"] = m.group(2).lower()
    m = _SEX_RE.search(text)
    if m:
        out["jenis_kelamin"] = _SEX_MAP[m.group(1).lower()]
    m = _DUR_RE.search(text)
    if m:
        out["durasi"] = re.sub(r"\s+", " ", m.group(1).lower())
    return out


def build_intake(text: str, ner_model) -> dict:
    out = extract_fields(text)
    entitas = {label: [] for label in LABELS}
    for ent in ner_model.predict(text):
        entitas.setdefault(ent["label"], []).append(ent["token"])
    out["entitas"] = entitas
    return out


def missing_fields(intake: dict) -> list[str]:
    return [k for k in MISSING_KEYS if intake.get(k) is None]
