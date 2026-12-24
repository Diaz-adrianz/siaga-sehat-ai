# Agen Triage Keluhan Kesehatan — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Streamlit NLP agent that turns an Indonesian health complaint into a structured intake summary, a triage level, and a source-cited answer, with evaluated metrics at every stage.

**Architecture:** Five local/API stages behind one `Agent.reply()` state machine: red-flag rules on the raw complaint, fine-tuned IndoBERT NER plus regex for intake fields, LLM triage, numpy cosine retrieval over ~2,159 doctor answers, LLM answer drafting with citations and output guardrails.

**Tech Stack:** Python 3.13, PyTorch (MPS), HuggingFace `transformers` + `datasets`, `seqeval`, `sentence-transformers`, `numpy`, `streamlit`, `python-dotenv`, `pytest`.

**Spec:** `docs/design.md`

## Global Constraints

- Venv from Python 3.13 only: `/opt/homebrew/bin/python3.13 -m venv .venv`. System default is 3.14; torch wheels are not reliable there.
- Dependencies limited to the Tech Stack list. No LangChain, no vector database, no FAISS.
- All user-facing text in Indonesian.
- API keys read from `.env`; `.env` is never committed.
- LLM models from env: `LLM_MODEL_CHEAP` for bulk labeling, `LLM_MODEL_STRONG` for runtime and demo.
- Every LLM response cached in `cache/llm.jsonl`; a cached key never triggers a second API call.
- Dedupe first, then split 80/10/10 with seed 42. One split reused everywhere.
- `data/medical-qna-raw.json` is read-only.
- Retrieval index is a numpy matrix over all deduped records.
- Commit after every task.

## Review Focus

1. Negated red-flag cue ("tidak ada sesak napas") still returns Darurat. Over-triage is deliberate; under-triage is the dangerous error. Test in Task 2.
2. Empty or whitespace-only complaint returns a refusal and makes zero LLM calls. Test in Task 9.
3. Dosage text in a drafted answer (`500 mg`, `2 tablet`) is replaced by the referral message, with no dosage left in the output. Test in Task 8.
4. LLM error or malformed JSON never escapes as an exception: triage falls back to `Perlu dokter`, drafting falls back to the referral message. Tests in Tasks 4, 8, 9.
5. Retrieval top score below `0.5` returns a refusal and makes zero drafting calls. Test in Task 8.

---

### Task 1: Repo setup and data preparation

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `.env.example`, `src/__init__.py`, `src/data.py`, `tests/test_data.py`

**Interfaces:**
- Produces: `Record` (dataclass: `id: str`, `text: str`, `answer_text: str`, `answer_links: list[str]`, `url: str`, `annotations: list[Annotation]`), `Annotation` (dataclass: `token: str`, `label: str`, `start: int | None`, `end: int | None`, `ambiguous: bool`), `load_records(path: Path = Path("data/medical-qna-raw.json")) -> list[Record]`, `decode_answer(raw: str) -> tuple[str, list[str]]`, `align_spans(text: str, annotations: list[dict]) -> tuple[list[Annotation], dict]`, `split_records(records: list[Record], seed: int = 42, ratios: tuple[float, float, float] = (0.8, 0.1, 0.1)) -> dict[str, list[Record]]` with keys `train`, `dev`, `test`.

- [ ] **Step 1: Create venv, install dependencies, init git**

```bash
/opt/homebrew/bin/python3.13 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install torch transformers datasets seqeval sentence-transformers numpy streamlit python-dotenv pytest
git init
```

`pyproject.toml` holds `[project]` with those names plus `[tool.pytest.ini_options] pythonpath = ["."]`. `.gitignore` covers `.venv/`, `.env`, `cache/`, `models/`, `results/`, `__pycache__/`. `.env.example` holds `LLM_MODEL_CHEAP=`, `LLM_MODEL_STRONG=`, `LLM_API_KEY=`.

- [ ] **Step 2: Write the failing tests**

```python
# tests/test_data.py
from src.data import decode_answer, align_spans, load_records, split_records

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
    spans, stats = align_spans("ada benjolan  kecil di lengan", [{"token": "benjolan kecil", "label": "GEJALA"}])
    assert spans[0].start == 4 and stats["normalized"] == 1

def test_split_is_disjoint():
    records = load_records()
    parts = split_records(records)
    ids = [set(r.id for r in parts[k]) for k in ("train", "dev", "test")]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert len(ids[0]) + len(ids[1]) + len(ids[2]) == len(records)
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_data.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.data'`

- [ ] **Step 4: Implement `src/data.py`**

Rules the tests and spec pin:
- `decode_answer`: one `json.loads(raw)`, then strip tags, collapse whitespace, collect `href` values in order.
- Dedupe on `text.lower()` with whitespace collapsed; keep first occurrence; ids `r0000`, `r0001`, ... after dedupe.
- `align_spans`: build a pattern from the token with each whitespace run replaced by `\s+`, search case-insensitively. One match → `exact`; more than one → first match with `ambiguous=True` and counted as `ambiguous`; zero matches after the flexible-whitespace pattern → `start=None` and counted as `dropped`.
- `split_records`: group by the sorted tuple of labels present, shuffle each group with `random.Random(seed)`, then fill train/dev/test by ratio.

- [ ] **Step 5: Run tests and print dataset stats**

Run: `.venv/bin/pytest tests/test_data.py -v`
Expected: PASS, 4 tests
Then: `.venv/bin/python -c "from src.data import load_records, split_records; r=load_records(); p=split_records(r); print(len(r), {k:len(v) for k,v in p.items()})"`
Expected: 2159 records, splits near 1727/216/216. Record the real numbers for `docs/evaluation.md`.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore .env.example src tests
git commit -m "feat: data loading, dedupe, span alignment, split"
```

---

### Task 2: Red-flag rules

**Files:**
- Create: `data/redflags.txt`, `src/redflags.py`, `tests/test_rules.py`

**Interfaces:**
- Produces: `find_red_flags(text: str) -> list[str]` returning matched cues lowercased, empty list when none.

- [ ] **Step 1: Write the lexicon file**

`data/redflags.txt`, one cue per line, `#` for comments. Must contain at least: `sesak napas`, `nyeri dada`, `kejang`, `tidak sadar`, `penurunan kesadaran`, `pendarahan hebat`, `stroke`, `bunuh diri`, `pendarahan kehamilan`, `demam pada bayi`.

- [ ] **Step 2: Write the failing tests**

```python
# tests/test_rules.py
from src.redflags import find_red_flags

def test_cue_matches():
    assert find_red_flags("saya sesak napas sejak malam") == ["sesak napas"]

def test_negated_cue_still_fires():
    assert find_red_flags("tidak ada sesak napas") != []

def test_no_cue_returns_empty():
    assert find_red_flags("gatal di tangan sejak 3 hari") == []
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_rules.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.redflags'`

- [ ] **Step 4: Implement `src/redflags.py`**

Load cues at import, compile each to a case-insensitive pattern, match on the raw text. No negation handling: a match always fires.

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_rules.py -v`
Expected: PASS, 3 tests

- [ ] **Step 6: Commit**

```bash
git add data/redflags.txt src/redflags.py tests/test_rules.py
git commit -m "feat: red-flag lexicon and matcher"
```

---

### Task 3: LLM client with disk cache

**Files:**
- Create: `src/llm.py`, `tests/test_llm.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `LLMClient` (Protocol with `complete(prompt: str, *, model: str, max_tokens: int = 512) -> str`), `CachedLLM(client, cache_path: Path = Path("cache/llm.jsonl"))` with the same `complete` signature, `parse_json(text: str) -> dict`, `LLMOutputError(Exception)`, `cheap_model() -> str` and `strong_model() -> str` reading `LLM_MODEL_CHEAP` and `LLM_MODEL_STRONG`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_llm.py
import pytest
from src.llm import CachedLLM, LLMOutputError, parse_json

class FakeClient:
    def __init__(self): self.calls = []
    def complete(self, prompt, *, model, max_tokens=512):
        self.calls.append((prompt, model))
        return '{"kelas": "Mandiri"}'

def test_cache_avoids_second_call(tmp_path):
    fake = FakeClient()
    llm = CachedLLM(fake, tmp_path / "c.jsonl")
    llm.complete("p", model="m"); llm.complete("p", model="m")
    assert len(fake.calls) == 1
    assert len((tmp_path / "c.jsonl").read_text().strip().splitlines()) == 1

def test_cache_key_includes_model(tmp_path):
    fake = FakeClient()
    llm = CachedLLM(fake, tmp_path / "c.jsonl")
    llm.complete("p", model="a"); llm.complete("p", model="b")
    assert len(fake.calls) == 2

def test_parse_json_accepts_fenced_json():
    assert parse_json('```json\n{"kelas": "Darurat"}\n```') == {"kelas": "Darurat"}

def test_parse_json_raises_on_garbage():
    with pytest.raises(LLMOutputError):
        parse_json("maaf, saya tidak bisa")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_llm.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.llm'`

- [ ] **Step 3: Implement `src/llm.py`**

Cache key is `sha256(f"{model}|{max_tokens}|{prompt}")`. On a miss, call the client and append one JSON line `{"key":..., "model":..., "prompt":..., "response":...}`. On load, read existing lines into a dict. `parse_json` strips ``` fences, then `json.loads`; any failure raises `LLMOutputError`. The concrete provider SDK is the builder's choice; keep it behind `LLMClient`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_llm.py -v`
Expected: PASS, 4 tests

- [ ] **Step 5: Commit**

```bash
git add src/llm.py tests/test_llm.py
git commit -m "feat: cached LLM client and JSON parsing"
```

---

### Task 4: Triage labeling, verification sheet, triage metrics

**Files:**
- Create: `src/triage.py`, `scripts/label_triage.py`, `tests/test_triage.py`

**Interfaces:**
- Consumes: `Record` from Task 1, `CachedLLM`, `parse_json`, `LLMOutputError` from Task 3.
- Produces: `CLASSES = ["Mandiri", "Perlu dokter", "Darurat"]`, `label_record(record: Record, llm, model: str) -> dict` returning `{"id", "kelas", "alasan"}`, `select_fewshot(labels: list[dict], excluded_ids: set[str], n_per_class: int = 2, seed: int = 42) -> list[dict]`, `make_verify_sheet(labels: list[dict], excluded_ids: set[str], n_per_class: int = 33, seed: int = 42) -> list[dict]`, `triage(complaint: str, llm, model: str, examples: list[dict]) -> dict`, `evaluate_triage(verified: list[dict], weak: list[dict]) -> dict`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_triage.py
from src.triage import CLASSES, evaluate_triage, make_verify_sheet, select_fewshot, triage

class FakeLLM:
    def __init__(self, out): self.out = out; self.calls = 0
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
    verified = [{"id": "r0000", "kelas_manusia": "Darurat"}, {"id": "r0001", "kelas_manusia": "Perlu dokter"}]
    out = evaluate_triage(verified, weak)
    assert out["undertriage"] == ["r0001"]
    assert "kappa" in out and "macro_f1" in out and out["recall"]["Darurat"] == 1.0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_triage.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.triage'`

- [ ] **Step 3: Implement `src/triage.py`**

- `label_record` prompt uses `record.text` **and** `record.answer_text`, asks for JSON `{"kelas": ..., "alasan": ...}`.
- `select_fewshot` and `make_verify_sheet` both sample per class with `random.Random(seed)`, both skip `excluded_ids`. The labeling script passes verify ids plus test-split ids as `excluded_ids` for few-shot selection.
- `triage` prompt uses the complaint only, plus few-shot examples; on `LLMOutputError` or an unknown class return `{"kelas": "Perlu dokter", "alasan": "gagal membaca keluaran model"}`.
- `evaluate_triage` compares `kelas_manusia` against the weak label for the same id, returns `kappa`, `macro_f1`, per-class `recall`, `confusion`, and `undertriage` (ids where the human class is stricter than the weak class, ordered Darurat > Perlu dokter > Mandiri).

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_triage.py -v`
Expected: PASS, 4 tests

- [ ] **Step 5: Bulk-label 600 train records**

Run: `.venv/bin/python scripts/label_triage.py --n 600`
Expected: writes `results/triage_weak.jsonl` with 600 lines, each with `id`, `kelas`, `alasan`. Cached, so re-running costs nothing.

- [ ] **Step 6: Generate the verification sheet**

Run: `.venv/bin/python scripts/label_triage.py --sheet`
Expected: writes `results/triage_verify.csv` with columns `id,text,kelas_lemah,alasan,kelas_manusia`, 99 rows, `kelas_manusia` empty.

- [ ] **Step 7: Human verification (blocking, do this while later tasks run)**

Fill `kelas_manusia` for all 99 rows in `results/triage_verify.csv` by reading `text`. Do not change `kelas_lemah`.

- [ ] **Step 8: Compute triage metrics**

Run: `.venv/bin/python scripts/label_triage.py --eval`
Expected: writes `results/triage_eval.json` containing `kappa`, `macro_f1`, `recall`, `confusion`, `undertriage`.

- [ ] **Step 9: Commit**

```bash
git add src/triage.py scripts/label_triage.py tests/test_triage.py results/triage_verify.csv
git commit -m "feat: triage labeling, verification sheet, triage metrics"
```

---

### Task 5: NER fine-tune and evaluation

**Files:**
- Create: `src/ner.py`, `scripts/train_ner.py`, `tests/test_ner.py`

**Interfaces:**
- Consumes: `Record`, `Annotation` from Task 1.
- Produces: `LABELS = ["GEJALA", "LOKASI", "PENYAKIT", "TINDAKAN", "OBAT"]`, `MODEL_NAME = "indobenchmark/indobert-base-p1"`, `to_bio(record: Record) -> tuple[list[str], list[str]]`, `NERModel` with `predict(text: str) -> list[dict]` (`token`, `label`, `start`, `end`), `NERModel.load(path: Path) -> NERModel`, `train(train_records, dev_records, out_dir: Path, epochs: int = 3, seed: int = 42, batch_size: int = 16, lr: float = 5e-5) -> None`, `evaluate(records: list[Record], model, n_boot: int = 1000, seed: int = 42) -> dict`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_ner.py
from src.data import Annotation, Record
from src.ner import evaluate, to_bio

def make_record(text, spans):
    return Record(id="r0000", text=text, answer_text="", answer_links=[], url="",
                  annotations=[Annotation(t, l, s, s + len(t), False) for t, l, s in spans])

def test_to_bio_tags_first_subword_span():
    rec = make_record("nyeri dada sejak 3 hari", [("nyeri dada", "GEJALA", 0)])
    tokens, tags = to_bio(rec)
    assert tokens[:2] == ["nyeri", "dada"]
    assert tags[:2] == ["B-GEJALA", "I-GEJALA"]
    assert set(tags[2:]) == {"O"}

def test_evaluate_reports_per_label_f1_and_ci():
    rec = make_record("nyeri dada", [("nyeri dada", "GEJALA", 0)])
    class PerfectModel:
        def predict(self, text): return [{"token": "nyeri dada", "label": "GEJALA", "start": 0, "end": 10}]
    out = evaluate([rec], PerfectModel(), n_boot=50)
    assert out["f1"]["GEJALA"] == 1.0
    assert out["ci"]["GEJALA"][0] <= out["f1"]["GEJALA"] <= out["ci"]["GEJALA"][1]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_ner.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.ner'`

- [ ] **Step 3: Implement `src/ner.py`**

- `to_bio`: tokenize with `re.finditer(r"\w+|[^\w\s]", text)` to keep char offsets, tag tokens whose offsets fall inside an annotation span, `O` otherwise. Skip annotations with `start is None`.
- `train`: `AutoTokenizer` + `AutoModelForTokenClassification` with `num_labels = 2 * len(LABELS) + 1`, `is_split_into_words=True`, label the first subword of each word and `-100` the rest. Device is MPS when available, else CPU. Save model and tokenizer to `out_dir`.
- `predict`: run inference, map subword predictions back to words, merge consecutive `B-`/`I-` of the same label into one entity with char offsets.
- `evaluate`: `seqeval` per-label F1 on the full test set, then bootstrap by resampling records `n_boot` times with `random.Random(seed)` and taking the 2.5 and 97.5 percentiles. Predict once, resample predictions.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_ner.py -v`
Expected: PASS, 2 tests

- [ ] **Step 5: Train on the real split**

Run: `.venv/bin/python scripts/train_ner.py`
Expected: writes `models/ner/`, prints validation F1 per epoch. Target wall time under 30 minutes on MPS. If MPS errors, set `PYTORCH_ENABLE_MPS_FALLBACK=1` and rerun on CPU.

- [ ] **Step 6: Evaluate on test and save numbers**

Run: `.venv/bin/python scripts/train_ner.py --eval`
Expected: writes `results/ner_eval.json` with `f1` per label, `micro_f1`, `macro_f1`, `ci`, plus `errors` listing the 20 worst test records with gold vs predicted entities.

- [ ] **Step 7: Commit**

```bash
git add src/ner.py scripts/train_ner.py tests/test_ner.py
git commit -m "feat: IndoBERT NER fine-tune and bootstrap evaluation"
```

---

### Task 6: Retrieval index and metrics

**Files:**
- Create: `src/retrieval.py`, `scripts/build_index.py`, `tests/test_retrieval.py`

**Interfaces:**
- Consumes: `Record` from Task 1.
- Produces: `EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"`, `embed(texts: list[str]) -> np.ndarray` (L2-normalized, shape `(n, 384)`), `Hit` (dataclass: `record_id: str`, `score: float`, `answer_text: str`, `url: str`, `links: list[str]`), `Index.build(records: list[Record], path: Path, embed_fn=embed) -> "Index"`, `Index.load(path: Path) -> "Index"`, `Index.search(query: str, k: int = 3) -> list[Hit]`, `evaluate(test_records: list[Record], all_records: list[Record], index: "Index", k: int = 5, dup_threshold: float = 0.95) -> dict`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_retrieval.py
import numpy as np
from src.data import Record
from src.retrieval import Index, evaluate

def rec(i, text, answer):
    return Record(id=f"r{i:04d}", text=text, answer_text=answer, answer_links=[], url=f"u{i}", annotations=[])

def fake_embed(texts):
    v = np.array([[len(t) % 7, len(t.split()) % 5, 1.0] for t in texts], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def test_search_returns_own_record_for_identical_text(tmp_path):
    records = [rec(0, "gatal di tangan", "jawaban A"), rec(1, "nyeri dada", "jawaban B")]
    index = Index.build(records, tmp_path / "idx.npz", embed_fn=fake_embed)
    hits = index.search("gatal di tangan", k=1)
    assert hits[0].record_id == "r0000" and hits[0].answer_text == "jawaban A"

def test_evaluate_reports_strict_lenient_and_leaks(tmp_path):
    records = [rec(0, "gatal di tangan", "A"), rec(1, "gatal di tangan sekali", "B"), rec(2, "nyeri dada", "C")]
    index = Index.build(records, tmp_path / "idx.npz", embed_fn=fake_embed)
    out = evaluate([records[2]], records, index, k=3)
    assert set(out) >= {"recall@1", "recall@5", "mrr", "recall@1_lenient", "leaks"}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_retrieval.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.retrieval'`

- [ ] **Step 3: Implement `src/retrieval.py`**

- Index over `answer_text` of **all** deduped records, saved as `np.savez` with `vectors` and `ids`, plus a JSON sidecar with `answer_text`, `url`, `links` per id.
- `search`: embed the query, cosine against the matrix, take top `k` by score.
- `evaluate`: query text is `record.text`, gold is `record.id`. Strict counts only the record's own id. Lenient also accepts ids whose question embedding has cosine ≥ `dup_threshold` with the query question. `leaks` counts test records that have a train or dev neighbour above that threshold.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_retrieval.py -v`
Expected: PASS, 2 tests

- [ ] **Step 5: Build the real index and evaluate**

Run: `.venv/bin/python scripts/build_index.py`
Expected: writes `models/index.npz`, `models/index.json`, and `results/retrieval_eval.json` with `recall@1`, `recall@5`, `mrr`, `recall@1_lenient`, `recall@5_lenient`, `mrr_lenient`, `leaks`, and a `failures` list of test ids whose own answer missed top 5.

- [ ] **Step 6: Commit**

```bash
git add src/retrieval.py scripts/build_index.py tests/test_retrieval.py
git commit -m "feat: embedding index and retrieval metrics"
```

---

### Task 7: Intake extraction

**Files:**
- Create: `src/intake.py`, `tests/test_intake.py`

**Interfaces:**
- Consumes: `NERModel` from Task 5.
- Produces: `extract_fields(text: str) -> dict` with keys `usia` (`int | None`), `usia_satuan` (`str | None`), `jenis_kelamin` (`str | None`), `durasi` (`str | None`); `build_intake(text: str, ner_model) -> dict` returning those fields plus `entitas` mapping each of the five labels to a list of tokens; `missing_fields(intake: dict) -> list[str]`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_intake.py
from src.intake import extract_fields, missing_fields

def test_extracts_age_sex_and_duration():
    out = extract_fields("Saya perempuan usia 40 tahun, benjolan sudah 3 bulan")
    assert out["usia"] == 40 and out["usia_satuan"] == "tahun"
    assert out["jenis_kelamin"] == "perempuan"
    assert out["durasi"] == "3 bulan"

def test_extracts_male_and_weeks():
    out = extract_fields("laki-laki usia 23 tahun, kuku sakit sejak 2 minggu")
    assert out["jenis_kelamin"] == "laki-laki" and out["durasi"] == "2 minggu"

def test_missing_fields_when_absent():
    out = extract_fields("gatal di tangan")
    assert all(v is None for v in out.values())
    assert missing_fields(out) == ["usia", "jenis_kelamin", "durasi"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_intake.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.intake'`

- [ ] **Step 3: Implement `src/intake.py`**

Regexes, case-insensitive:
- age: `usia\s+(\d+)\s*(tahun|bulan|minggu|hari)`
- sex: first match of `laki-laki|pria` → `laki-laki`; `perempuan|wanita` → `perempuan`
- duration: `(?:sejak|selama|sudah)\s+(\d+\s*(?:hari|minggu|bulan|tahun|jam))`

`build_intake` calls `ner_model.predict(text)` and groups tokens by label. `missing_fields` returns keys whose value is `None`, in the fixed order `usia`, `jenis_kelamin`, `durasi`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_intake.py -v`
Expected: PASS, 3 tests

- [ ] **Step 5: Commit**

```bash
git add src/intake.py tests/test_intake.py
git commit -m "feat: intake field and entity extraction"
```

---

### Task 8: Answer drafting with guardrails

**Files:**
- Create: `src/answer.py`, `tests/test_answer.py`

**Interfaces:**
- Consumes: `Hit` from Task 6, `CachedLLM` and `LLMOutputError` from Task 3.
- Produces: `REFERRAL` (Indonesian referral text, no dosage, no diagnosis), `MIN_SCORE = 0.5`, `has_dosage(text: str) -> bool`, `draft_answer(complaint: str, intake: dict, triage: dict, hits: list[Hit], llm, model: str) -> dict` returning `{"teks": str, "sitasi": list[dict], "ditolak": bool, "alasan": str | None}`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_answer.py
from src.answer import REFERRAL, draft_answer, has_dosage
from src.retrieval import Hit

HITS = [Hit("r0001", 0.8, "Biopsi kulit adalah tindakan pengambilan jaringan.", "https://www.alodokter.com/a", [])]

class FakeLLM:
    def __init__(self, out): self.out = out; self.calls = 0
    def complete(self, prompt, *, model, max_tokens=512):
        self.calls += 1
        if isinstance(self.out, Exception): raise self.out
        return self.out

def test_dosage_in_draft_is_replaced_by_referral():
    llm = FakeLLM("Minum parasetamol 500 mg tiga kali sehari [1].")
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, HITS, llm, "m")
    assert out["ditolak"] is True and out["teks"] == REFERRAL
    assert "500 mg" not in out["teks"]

def test_low_score_hits_refuse_without_calling_llm():
    llm = FakeLLM("apa pun")
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, [Hit("r0002", 0.3, "x", "u", [])], llm, "m")
    assert out["ditolak"] is True and llm.calls == 0

def test_citations_map_to_hit_urls():
    llm = FakeLLM("Prosedur dilakukan dengan anestesi lokal [1].")
    out = draft_answer("biopsi", {}, {"kelas": "Perlu dokter"}, HITS, llm, "m")
    assert out["ditolak"] is False
    assert out["sitasi"] == [{"nomor": 1, "url": "https://www.alodokter.com/a"}]

def test_llm_error_returns_referral():
    out = draft_answer("pusing", {}, {"kelas": "Mandiri"}, HITS, FakeLLM(RuntimeError("kuota habis")), "m")
    assert out["ditolak"] is True and out["teks"] == REFERRAL

def test_has_dosage():
    assert has_dosage("2 tablet") and has_dosage("10 ml") and not has_dosage("kompres hangat")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_answer.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.answer'`

- [ ] **Step 3: Implement `src/answer.py`**

Order of checks in `draft_answer`:
1. No hits, or `hits[0].score < MIN_SCORE` → refusal, no LLM call, `alasan="sumber tidak cukup relevan"`.
2. Call the LLM with the complaint, intake, triage class, and the hit texts numbered `[1]..[n]`. The prompt forbids diagnosis, prescription, and dosage, and requires citing only the provided numbers.
3. Any exception from the LLM → refusal, `alasan="gagal menyusun jawaban"`.
4. `has_dosage(draft)` → refusal, `alasan="jawaban memuat dosis"`.
5. Otherwise return the draft, with `sitasi` built from the `[n]` markers actually present in the draft, mapped to hit urls.

`has_dosage` matches `\d+\s*(mg|ml|mcg|gram|tablet|kapsul|sendok)` case-insensitively. `REFERRAL` says to consult a doctor or nearest health facility, with no dosage and no diagnosis.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_answer.py -v`
Expected: PASS, 5 tests

- [ ] **Step 5: Commit**

```bash
git add src/answer.py tests/test_answer.py
git commit -m "feat: grounded answer drafting with guardrails"
```

---

### Task 9: Pipeline orchestration

**Files:**
- Create: `src/pipeline.py`, `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `find_red_flags` (Task 2), `build_intake`, `missing_fields` (Task 7), `triage` (Task 4), `Index.search` (Task 6), `draft_answer` (Task 8), `NERModel.predict` (Task 5).
- Produces: `MAX_CHARS = 2000`, `MAX_FOLLOWUPS = 2`, `EMERGENCY` (Indonesian emergency card text), `Agent(ner_model, index, llm, strong_model: str, fewshot: list[dict])` with `reply(complaint: str, history: list[dict]) -> dict` returning `{"triage": dict, "intake": dict, "jawaban": dict, "tindak_lanjut": str | None}`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_pipeline.py
from src.pipeline import EMERGENCY, MAX_CHARS, Agent
from src.retrieval import Hit

class CountingLLM:
    def __init__(self, out='{"kelas": "Mandiri", "alasan": "ringan"}'): self.out = out; self.calls = 0
    def complete(self, prompt, *, model, max_tokens=512):
        self.calls += 1
        return self.out

class CountingIndex:
    def __init__(self): self.searches = 0
    def search(self, query, k=3):
        self.searches += 1
        return [Hit("r0001", 0.8, "Kompres hangat dapat membantu.", "https://www.alodokter.com/a", [])]

class NullNER:
    def predict(self, text): return []

def make_agent(llm=None):
    return Agent(NullNER(), CountingIndex(), llm or CountingLLM(), "m", [])

def test_empty_complaint_makes_no_llm_call():
    llm = CountingLLM()
    out = make_agent(llm).reply("   ", [])
    assert llm.calls == 0 and out["jawaban"]["ditolak"] is True

def test_red_flag_short_circuits_without_llm_or_search():
    llm, agent = CountingLLM(), None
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
    for turn in range(4):
        out = agent.reply("gatal di tangan", history)
        asked.append(out["tindak_lanjut"])
        history += [{"role": "user", "content": "gatal di tangan"}, {"role": "assistant", "content": "ok"}]
    assert asked[0] is not None and asked[1] is not None and asked[2] is None and asked[3] is None

def test_llm_error_never_escapes():
    class Boom:
        def complete(self, prompt, *, model, max_tokens=512): raise RuntimeError("kuota habis")
    out = make_agent(Boom()).reply("gatal di tangan", [])
    assert out["triage"]["kelas"] == "Perlu dokter" and out["jawaban"]["ditolak"] is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_pipeline.py -v`
Expected: FAIL, `ModuleNotFoundError: No module named 'src.pipeline'`

- [ ] **Step 3: Implement `src/pipeline.py`**

`Agent.__init__` stores its arguments as `self.ner_model`, `self.index`, `self.llm`, `self.strong_model`, `self.fewshot`. Every returned `jawaban` uses the `draft_answer` shape (`teks`, `sitasi`, `ditolak`, `alasan`), including refusals and the emergency card.

`reply` order, each step returning early when it decides:
1. Strip the complaint. Empty → `triage={"kelas": None, "alasan": "keluhan kosong"}`, `intake={}`, refusal jawaban, `tindak_lanjut=None`, zero calls.
2. `len(complaint) > MAX_CHARS` → same shape with `alasan="keluhan terlalu panjang"`, zero calls.
3. Concatenate the complaint with user turns in `history`, run `find_red_flags`. Any cue → triage `Darurat`, `jawaban.teks = EMERGENCY`, no LLM call, no search.
4. `build_intake` on the same concatenated text.
5. `triage` with the strong model and few-shot examples. `Darurat` → emergency card, no search.
6. `index.search(concatenated text, k=3)`.
7. `draft_answer`.
8. `tindak_lanjut`: if `missing_fields(intake)` is non-empty and the number of user turns in `history` is below `MAX_FOLLOWUPS`, ask about the first missing field; else `None`.

Wrap steps 4–8 so no exception escapes; on any exception return triage `Perlu dokter` and the referral answer.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_pipeline.py -v`
Expected: PASS, 6 tests

- [ ] **Step 5: Commit**

```bash
git add src/pipeline.py tests/test_pipeline.py
git commit -m "feat: agent pipeline with emergency short-circuit"
```

---

### Task 10: Streamlit chat app

**Files:**
- Create: `app.py`

**Interfaces:**
- Consumes: `Agent` from Task 9, `NERModel.load` (Task 5), `Index.load` (Task 6), `CachedLLM` (Task 3), `select_fewshot` and `results/triage_weak.jsonl` (Task 4), `results/triage_verify.csv` (Task 4).

- [ ] **Step 1: Write `app.py`**

Load the NER model, index, cached LLM client, and few-shot examples once with `@st.cache_resource`. Few-shot examples come from `select_fewshot` with verify ids and test-split ids excluded. Sidebar shows the disclaimer ("Bukan pengganti dokter. Tidak memberi diagnosis, resep, atau dosis."), the triage class meanings, and the source note that answers come from Alodokter content. Chat area renders history with `st.chat_message`, and appends each user and assistant message to `st.session_state.history` so `Agent.reply` sees prior user turns. Each assistant turn shows the triage class, the intake JSON in an expander, the answer text, the citation links, and any follow-up question.

- [ ] **Step 2: Verify the app starts**

Run: `.venv/bin/streamlit run app.py --server.headless true --server.port 8501` in the background, then `curl -s -o /dev/null -w "%{http_code}" http://localhost:8501`
Expected: `200`, no traceback in the log.

- [ ] **Step 3: Manual smoke test**

Send three complaints in the browser: one self-care ("gatal di tangan sejak 3 hari"), one doctor-level ("benjolan di lengan sudah beberapa bulan"), one emergency ("sesak napas dan nyeri dada"). Confirm the emergency case shows the emergency card with no citations, and the other two show citations. Stop the server afterwards.

- [ ] **Step 4: Commit**

```bash
git add app.py
git commit -m "feat: Streamlit chat UI"
```

---

### Task 11: Answer evaluation, latency, and documents

**Files:**
- Create: `scripts/evaluate.py`, `docs/evaluation.md`, `docs/slides.md`, `docs/demo-script.md`, `README.md`

**Interfaces:**
- Consumes: `Agent` (Task 9), `results/triage_verify.csv` (Task 4), `results/ner_eval.json` (Task 5), `results/retrieval_eval.json` (Task 6).

- [ ] **Step 1: Write `scripts/evaluate.py` with subcommands `answer` and `latency`**

`answer` builds 30 cases: 15 test complaints, 8 emergency complaints written by hand, 7 out-of-domain queries ("cara membuat nasi goreng", "harga bitcoin"). For each, run `Agent.reply` and record the triage class, refusal flag, citations, and an LLM-judge score for groundedness (`1` when every claim in the answer traces to a hit, `0` otherwise) and citation precision (cited numbers that map to a real hit). Write `results/answer_eval.json` plus `results/answer_cases.md` for human review of 10 cases.

`latency` runs 20 test complaints through `Agent.reply` and writes `results/latency.json` with median and max seconds per stage.

- [ ] **Step 2: Run both subcommands**

Run: `.venv/bin/python scripts/evaluate.py answer && .venv/bin/python scripts/evaluate.py latency`
Expected: both result files exist and contain non-empty case lists.

- [ ] **Step 3: Human spot check**

Read `results/answer_cases.md`, mark the 10 listed cases as supported or unsupported, and record disagreements with the LLM judge in `results/answer_human.json`.

- [ ] **Step 4: Write `docs/evaluation.md`**

Sections, in Indonesian: ringkasan metrik per tahap (table from `results/*.json`), error analysis per tahap (NER confusion and worst tokens, retrieval failure taxonomy, every under-triage case, unsupported answer claims), keterbatasan, etika dan keamanan, pengembangan lanjutan. Every number must come from a results file.

- [ ] **Step 5: Write `docs/slides.md`, `docs/demo-script.md`, and `README.md`**

`docs/slides.md` + `docs/demo-script.md`: slide structure with style guide and chart-able data as text, plus speaking script/actions per slide, three demo complaints, and cached-response fallback note. `README.md`: setup commands, env vars, how to retrain, how to run the app, how to rerun evaluation.

- [ ] **Step 6: Commit**

```bash
git add scripts/evaluate.py docs README.md
git commit -m "docs: evaluation results, slides, script, README"
```
