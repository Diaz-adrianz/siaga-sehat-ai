import argparse
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data import load_records, split_records
from src.llm import CachedLLM, OpenAICompatClient, cheap_model
from src.triage import CLASSES, evaluate_triage, label_record, make_verify_sheet

RESULTS = Path("results")
WEAK_PATH = RESULTS / "triage_weak.jsonl"
SHEET_PATH = RESULTS / "triage_verify.csv"
EVAL_PATH = RESULTS / "triage_eval.json"


def _read_weak() -> list[dict]:
    if not WEAK_PATH.exists():
        return []
    return [json.loads(line) for line in WEAK_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def label(n: int) -> None:
    records = split_records(load_records())["train"]
    rng = random.Random(42)
    rng.shuffle(records)
    sample = records[:n]
    done = {row["id"] for row in _read_weak() if row.get("kelas") in CLASSES}
    todo = [r for r in sample if r.id not in done]
    print(f"sample={len(sample)} done={len(done)} todo={len(todo)}")
    if not todo:
        return
    llm = CachedLLM(OpenAICompatClient(reasoning={"enabled": False}))
    model = cheap_model()
    RESULTS.mkdir(parents=True, exist_ok=True)
    failed = 0
    with WEAK_PATH.open("a", encoding="utf-8") as f:
        for i, rec in enumerate(todo, 1):
            row = label_record(rec, llm, model)
            if row["kelas"] in CLASSES:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
            else:
                failed += 1
            if i % 25 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} failed={failed}", flush=True)
    print(f"done total={len(_read_weak())} failed={failed}")


def make_sheet() -> None:
    if SHEET_PATH.exists():
        with SHEET_PATH.open(encoding="utf-8", newline="") as f:
            existing = list(csv.DictReader(f))
        if any((r.get("kelas_manusia") or "").strip() for r in existing):
            raise SystemExit(f"{SHEET_PATH} sudah berisi kelas_manusia; tidak ditimpa")
    records = load_records()
    test_ids = {r.id for r in split_records(records)["test"]}
    text = {r.id: r.text for r in records}
    labels = [row for row in _read_weak() if row.get("kelas") in CLASSES]
    picked = make_verify_sheet(labels, test_ids, n_per_class=33)
    RESULTS.mkdir(parents=True, exist_ok=True)
    with SHEET_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "text", "kelas_lemah", "alasan", "kelas_manusia"])
        for row in picked:
            w.writerow([row["id"], text[row["id"]], row["kelas_lemah"], row["alasan"], ""])
    counts = {c: sum(1 for r in picked if r["kelas_lemah"] == c) for c in CLASSES}
    print(f"wrote {len(picked)} rows to {SHEET_PATH} {counts}")


def run_eval() -> None:
    with SHEET_PATH.open(encoding="utf-8", newline="") as f:
        verified = list(csv.DictReader(f))
    bad = [
        v["id"]
        for v in verified
        if (v.get("kelas_manusia") or "").strip() not in CLASSES
    ]
    if bad:
        raise SystemExit(
            f"kelas_manusia belum valid untuk {len(bad)} baris (contoh: {', '.join(bad[:5])}); "
            f"isi dengan salah satu dari {CLASSES} lalu jalankan --eval"
        )
    out = evaluate_triage(verified, _read_weak())
    EVAL_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("n", "kappa", "macro_f1", "accuracy", "recall")}, ensure_ascii=False, indent=2))
    print(f"undertriage={len(out['undertriage'])} -> {EVAL_PATH}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--eval", action="store_true")
    args = ap.parse_args()
    if args.n:
        label(args.n)
    elif args.sheet:
        make_sheet()
    elif args.eval:
        run_eval()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
