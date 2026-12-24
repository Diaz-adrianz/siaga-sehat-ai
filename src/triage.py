import random

from src.llm import LLMOutputError, parse_json

CLASSES = ["Mandiri", "Perlu dokter", "Darurat"]
SEVERITY = {"Mandiri": 0, "Perlu dokter": 1, "Darurat": 2}
FALLBACK = {"kelas": "Perlu dokter", "alasan": "gagal membaca keluaran model"}

_DEFS = (
    "Kelas:\n"
    "- Mandiri: bisa dirawat sendiri di rumah dan dipantau.\n"
    "- Perlu dokter: perlu konsultasi ke dokter dalam waktu dekat.\n"
    "- Darurat: perlu ke IGD sekarang.\n"
)


def _parse_triage(resp: str) -> dict:
    try:
        obj = parse_json(resp)
    except LLMOutputError:
        return dict(FALLBACK)
    if obj.get("kelas") not in CLASSES:
        return dict(FALLBACK)
    return {
        "kelas": obj["kelas"],
        "alasan": str(obj.get("alasan", ""))[:200],
        "kesehatan": obj.get("kesehatan") is not False,
    }


def label_prompt(record) -> str:
    return (
        "Kamu asisten triase kesehatan untuk masyarakat Indonesia.\n"
        + _DEFS
        + 'Balas HANYA JSON: {"kelas": "...", "alasan": "..."} dengan alasan maksimal 20 kata.\n\n'
        + f"Pertanyaan pasien: {record.text}\n\n"
        + f"Jawaban dokter: {record.answer_text[:1200]}"
    )


def label_record(record, llm, model: str) -> dict:
    try:
        resp = llm.complete(label_prompt(record), model=model, max_tokens=800)
    except Exception:
        return {"id": record.id, "kelas": None, "alasan": "error"}
    return {"id": record.id, **_parse_triage(resp)}


def _fewshot_block(examples: list[dict]) -> str:
    blocks = []
    for ex in examples:
        blocks.append(
            f"Keluhan: {ex['text']}\n"
            f"Jawaban: {{\"kelas\": \"{ex['kelas']}\", \"alasan\": \"{ex['alasan']}\"}}"
        )
    return "\n\n".join(blocks)


def triage(complaint: str, llm, model: str, examples: list[dict]) -> dict:
    fewshot = _fewshot_block(examples)
    prompt = (
        "Kamu asisten triase kesehatan untuk masyarakat Indonesia.\n"
        + _DEFS
        + ('Contoh:\n' + fewshot + "\n\n" if fewshot else "")
        + "Isi \"kesehatan\": false HANYA jika keluhan jelas bukan tentang kesehatan fisik atau mental.\n\n"
        + f"Keluhan: {complaint}\n\n"
        + 'Balas HANYA JSON: {"kelas": "...", "alasan": "...", "kesehatan": true} dengan alasan maksimal 20 kata.'
    )
    try:
        resp = llm.complete(prompt, model=model, max_tokens=800)
    except Exception:
        return dict(FALLBACK)
    return _parse_triage(resp)


def _sample_by_class(labels: list[dict], excluded_ids: set[str], n_per_class: int, seed: int):
    groups: dict[str, list[dict]] = {c: [] for c in CLASSES}
    for row in sorted(labels, key=lambda r: r["id"]):
        if row["id"] in excluded_ids or row.get("kelas") not in CLASSES:
            continue
        groups[row["kelas"]].append(row)
    rng = random.Random(seed)
    picked = []
    for c in CLASSES:
        group = groups[c]
        rng.shuffle(group)
        picked.extend(group[:n_per_class])
    return picked


def select_fewshot(labels: list[dict], excluded_ids: set[str], n_per_class: int = 2, seed: int = 42) -> list[dict]:
    return _sample_by_class(labels, excluded_ids, n_per_class, seed)


def make_verify_sheet(labels: list[dict], excluded_ids: set[str], n_per_class: int = 33, seed: int = 42) -> list[dict]:
    picked = _sample_by_class(labels, set(excluded_ids), n_per_class, seed)
    return [
        {"id": r["id"], "kelas_lemah": r["kelas"], "alasan": r.get("alasan", "")}
        for r in picked
    ]


def _macro_f1(y_true: list[str], y_pred: list[str]) -> float:
    f1s = []
    for c in CLASSES:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        f1s.append(2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return sum(f1s) / len(f1s)


def _kappa(y_true: list[str], y_pred: list[str]) -> float:
    n = len(y_true)
    if n == 0:
        return 0.0
    po = sum(1 for t, p in zip(y_true, y_pred) if t == p) / n
    pe = sum((y_true.count(c) / n) * (y_pred.count(c) / n) for c in CLASSES)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def evaluate_triage(verified: list[dict], weak: list[dict]) -> dict:
    weak_map = {w["id"]: w["kelas"] for w in weak}
    rows = [
        (v["id"], v["kelas_manusia"], weak_map[v["id"]])
        for v in verified
        if v.get("kelas_manusia") in CLASSES and v["id"] in weak_map
    ]
    y_true = [t for _, t, _ in rows]
    y_pred = [p for _, _, p in rows]
    recall = {}
    for c in CLASSES:
        actual = [t for t in y_true if t == c]
        recall[c] = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c) / len(actual) if actual else None
    confusion = {t: {p: 0 for p in CLASSES} for t in CLASSES}
    for t, p in zip(y_true, y_pred):
        confusion[t][p] += 1
    return {
        "n": len(rows),
        "kappa": _kappa(y_true, y_pred),
        "macro_f1": _macro_f1(y_true, y_pred),
        "accuracy": sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(rows) if rows else 0.0,
        "recall": recall,
        "confusion": confusion,
        "undertriage": [i for i, t, p in rows if SEVERITY[p] < SEVERITY[t]],
        "undertriage_detail": [
            {"id": i, "kelas_manusia": t, "kelas_lemah": p}
            for i, t, p in rows
            if SEVERITY[p] < SEVERITY[t]
        ],
    }
