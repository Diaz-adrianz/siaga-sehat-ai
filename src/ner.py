import os
import random
import re
from pathlib import Path

# indobenchmark/indobert-base-p1 ships pytorch_model.bin (pre-zip legacy format);
# torch>=2.6 defaults weights_only=True and refuses it. Official HF repo, trusted.
os.environ.setdefault("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", "1")

LABELS = ["GEJALA", "LOKASI", "PENYAKIT", "TINDAKAN", "OBAT"]
MODEL_NAME = "indobenchmark/indobert-base-p1"

TAG_NAMES = ["O"] + [f"{p}-{l}" for l in LABELS for p in ("B", "I")]
TAG2ID = {t: i for i, t in enumerate(TAG_NAMES)}

_WORD_RE = re.compile(r"\w+|[^\w\s]")


def _token_offsets(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in _WORD_RE.finditer(text)]


def _bio_from_spans(tokens: list[tuple[str, int, int]], spans) -> list[str]:
    ordered = sorted(spans, key=lambda s: (s[0], -(s[1])))
    tags = ["O"] * len(tokens)
    used: set[int] = set()
    for start, end, label in ordered:
        idx = [i for i, (_, s, e) in enumerate(tokens) if s >= start and e <= end]
        if not idx or any(i in used for i in idx):
            continue
        for k, i in enumerate(idx):
            tags[i] = ("B-" if k == 0 else "I-") + label
            used.add(i)
    return tags


def to_bio(record) -> tuple[list[str], list[str]]:
    tokens = _token_offsets(record.text)
    spans = [(a.start, a.end, a.label) for a in record.annotations if a.start is not None]
    return [t for t, _, _ in tokens], _bio_from_spans(tokens, spans)


def _scores(y_true, y_pred):
    from seqeval.metrics import classification_report

    rep = classification_report(y_true, y_pred, output_dict=True, zero_division=0)
    f1 = {l: rep.get(l, {}).get("f1-score", 0.0) for l in LABELS}
    return f1, rep.get("micro avg", {}).get("f1-score", 0.0), rep.get("macro avg", {}).get("f1-score", 0.0)


def _pct(vals: list[float], q: float) -> float:
    vals = sorted(vals)
    if not vals:
        return 0.0
    k = (len(vals) - 1) * q
    f = int(k)
    c = min(f + 1, len(vals) - 1)
    return vals[f] + (vals[c] - vals[f]) * (k - f)


def _predict_bio(text: str, model) -> list[str]:
    tokens = _token_offsets(text)
    preds = model.predict(text)
    return _bio_from_spans(tokens, [(p["start"], p["end"], p["label"]) for p in preds])


def _decode_spans(tags: list[str]) -> list[tuple[str, int, int]]:
    spans = []
    start = end = None
    label = None
    for i, tag in enumerate(tags + ["O"]):
        if tag.startswith("B-") or (tag.startswith("I-") and (label is None or tag[2:] != label)):
            if label is not None:
                spans.append((label, start, end))
            label = tag[2:]
            start = end = i
        elif tag.startswith("I-") and label is not None and tag[2:] == label:
            end = i
        else:
            if label is not None:
                spans.append((label, start, end))
            label = start = end = None
    return spans


def evaluate(records, model, n_boot: int = 1000, seed: int = 42) -> dict:
    y_true, y_pred = [], []
    errors = []
    error_ids = []
    outcomes = {l: {"gold_exact": 0, "gold_boundary": 0, "gold_wrong_type": 0, "gold_missed": 0,
                    "pred_exact": 0, "pred_boundary": 0, "pred_wrong_type": 0, "pred_spurious": 0}
                for l in LABELS}
    missed_tokens: dict[str, dict[str, int]] = {l: {} for l in LABELS}
    for rec in records:
        tokens, gold = to_bio(rec)
        pred = _predict_bio(rec.text, model)
        y_true.append(gold)
        y_pred.append(pred)
        if gold != pred:
            error_ids.append(rec.id)
            errors.append(
                {
                    "id": rec.id,
                    "text": rec.text[:200],
                    "gold": [x for x in dict.fromkeys(gold) if x != "O"],
                    "pred": [x for x in dict.fromkeys(pred) if x != "O"],
                }
            )
        gs = _decode_spans(gold)
        ps = _decode_spans(pred)
        for glabel, ga, gb in gs:
            exact = any(pl == glabel and pa == ga and pb == gb for pl, pa, pb in ps)
            if exact:
                outcomes[glabel]["gold_exact"] += 1
                continue
            same_overlap = any(pl == glabel and max(pa, ga) < min(pb + 1, gb + 1) for pl, pa, pb in ps)
            type_overlap = any(pl != glabel and max(pa, ga) < min(pb + 1, gb + 1) for pl, pa, pb in ps)
            if same_overlap:
                outcomes[glabel]["gold_boundary"] += 1
            elif type_overlap:
                outcomes[glabel]["gold_wrong_type"] += 1
            else:
                outcomes[glabel]["gold_missed"] += 1
                for tok in tokens[ga : gb + 1]:
                    missed_tokens[glabel][tok] = missed_tokens[glabel].get(tok, 0) + 1
        for plabel, pa, pb in ps:
            if any(gl == plabel and ga == pa and gb == pb for gl, ga, gb in gs):
                outcomes[plabel]["pred_exact"] += 1
            elif any(gl == plabel and max(ga, pa) < min(gb + 1, pb + 1) for gl, ga, gb in gs):
                outcomes[plabel]["pred_boundary"] += 1
            elif any(gl != plabel and max(ga, pa) < min(gb + 1, pb + 1) for gl, ga, gb in gs):
                outcomes[plabel]["pred_wrong_type"] += 1
            else:
                outcomes[plabel]["pred_spurious"] += 1
    f1, micro, macro = _scores(y_true, y_pred)
    rng = random.Random(seed)
    n = len(records)
    boots_f1: dict[str, list[float]] = {l: [] for l in LABELS}
    boots_micro: list[float] = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        bf1, bmicro, _ = _scores([y_true[i] for i in idx], [y_pred[i] for i in idx])
        for l in LABELS:
            boots_f1[l].append(bf1[l])
        boots_micro.append(bmicro)
    ci = {l: [_pct(boots_f1[l], 0.025), _pct(boots_f1[l], 0.975)] for l in LABELS}
    return {
        "f1": f1,
        "micro_f1": micro,
        "macro_f1": macro,
        "ci": ci,
        "ci_micro": [_pct(boots_micro, 0.025), _pct(boots_micro, 0.975)],
        "n_records": n,
        "n_wrong": len(error_ids),
        "error_ids": error_ids,
        "error_summary": outcomes,
        "worst_missed_tokens": {
            l: sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
            for l, d in missed_tokens.items()
        },
        "errors": errors[:20],
    }


class NERModel:
    def __init__(self, model, tokenizer, device: str):
        self.model = model
        self.tokenizer = tokenizer
        self.device = device

    @classmethod
    def load(cls, path: Path) -> "NERModel":
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        device = "mps" if torch.backends.mps.is_available() else "cpu"
        tokenizer = AutoTokenizer.from_pretrained(path)
        model = AutoModelForTokenClassification.from_pretrained(path, weights_only=False)
        model.to(device).eval()
        return cls(model, tokenizer, device)

    def predict(self, text: str) -> list[dict]:
        # ponytail: 256 subword cap; dataset questions max ~90 words, chunk if corpus grows.
        import torch

        tokens = _token_offsets(text)
        words = [t for t, _, _ in tokens]
        if not words:
            return []
        enc = self.tokenizer(
            words, is_split_into_words=True, truncation=True, max_length=256, return_tensors="pt"
        )
        with torch.no_grad():
            logits = self.model(
                input_ids=enc["input_ids"].to(self.device),
                attention_mask=enc["attention_mask"].to(self.device),
            ).logits[0]
        word_pred: dict[int, str] = {}
        for pid, wid in zip(logits.argmax(-1).cpu().tolist(), enc.word_ids()):
            if wid is not None and wid not in word_pred:
                word_pred[wid] = TAG_NAMES[pid]
        tags = [word_pred.get(i, "O") for i in range(len(words))]
        spans: list[list] = []
        cur = None
        for i, tag in enumerate(tags):
            label = tag.split("-", 1)[1] if "-" in tag else None
            if tag.startswith("B-") or (
                tag.startswith("I-") and (cur is None or cur[2] != label)
            ):
                if cur:
                    spans.append(cur)
                cur = [i, i, label]
            elif tag.startswith("I-") and cur is not None and cur[2] == label:
                cur[1] = i
            else:
                if cur:
                    spans.append(cur)
                cur = None
        if cur:
            spans.append(cur)
        return [
            {
                "token": text[tokens[a][1] : tokens[b][2]],
                "label": label,
                "start": tokens[a][1],
                "end": tokens[b][2],
            }
            for a, b, label in spans
        ]


def train(
    train_records,
    dev_records,
    out_dir: Path,
    epochs: int = 3,
    seed: int = 42,
    batch_size: int = 16,
    lr: float = 5e-5,
) -> None:
    import torch
    from transformers import AutoModelForTokenClassification, AutoTokenizer

    torch.manual_seed(seed)
    random.seed(seed)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    import transformers.modeling_utils as mu

    _orig_load = mu.load_state_dict
    mu.load_state_dict = lambda f, map_location="cpu", weights_only=False, disable_mmap=None: _orig_load(
        f, map_location=map_location, weights_only=False, disable_mmap=disable_mmap
    )
    try:
        model = AutoModelForTokenClassification.from_pretrained(
            MODEL_NAME, num_labels=len(TAG_NAMES), weights_only=False
        )
    finally:
        mu.load_state_dict = _orig_load
    model.to(device)

    def encode(rec):
        tokens, tags = to_bio(rec)
        enc = tokenizer(tokens, is_split_into_words=True, truncation=True, max_length=256)
        labels = []
        prev = None
        for wid in enc.word_ids():
            if wid is None:
                labels.append(-100)
            elif wid != prev:
                labels.append(TAG2ID[tags[wid]])
            else:
                labels.append(-100)
            prev = wid
        return {"input_ids": enc["input_ids"], "attention_mask": enc["attention_mask"], "labels": labels}

    def collate(batch):
        maxlen = max(len(b["input_ids"]) for b in batch)
        pad = tokenizer.pad_token_id
        return {
            "input_ids": torch.tensor([b["input_ids"] + [pad] * (maxlen - len(b["input_ids"])) for b in batch]),
            "attention_mask": torch.tensor([b["attention_mask"] + [0] * (maxlen - len(b["attention_mask"])) for b in batch]),
            "labels": torch.tensor([b["labels"] + [-100] * (maxlen - len(b["labels"])) for b in batch]),
        }

    train_ds = [encode(r) for r in train_records]
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    rng = random.Random(seed)
    for epoch in range(1, epochs + 1):
        model.train()
        order = list(range(len(train_ds)))
        rng.shuffle(order)
        total = 0.0
        steps = 0
        for i in range(0, len(order), batch_size):
            batch = collate([train_ds[j] for j in order[i : i + batch_size]])
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad()
            total += loss.item()
            steps += 1
        dev_eval = evaluate(dev_records, NERModel(model, tokenizer, device), n_boot=0)
        print(
            f"epoch {epoch} loss={total / max(steps, 1):.4f} dev_micro_f1={dev_eval['micro_f1']:.4f} "
            f"per_label={ {k: round(v, 4) for k, v in dev_eval['f1'].items()} }",
            flush=True,
        )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    print(f"saved {out_dir}")
