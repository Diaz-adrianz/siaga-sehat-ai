# Agen Triage Keluhan Kesehatan

Agen NLP berbahasa Indonesia untuk literasi kesehatan: mengubah keluhan bebas menjadi
ringkasan terstruktur (gejala, lokasi, dugaan kondisi, tindakan, obat, usia, jenis kelamin,
durasi), menentukan tingkat urgensi (Mandiri / Perlu dokter / Darurat), lalu menyusun
jawaban yang bersumber dari jawaban dokter di dataset dengan tautan sitasi.

Bukan pengganti dokter. Tidak memberi diagnosis, resep, atau dosis. Lihat `docs/design.md`
dan `docs/evaluation.md`.

## Setup

```bash
/opt/homebrew/bin/python3.13 -m venv .venv
.venv/bin/pip install torch transformers datasets seqeval sentence-transformers numpy streamlit python-dotenv pytest
```

Buat `.env`:

```
LLM_BASE_URL=https://opencode.ai/zen/go/v1/chat/completions
LLM_API_KEY=...
LLM_MODEL_CHEAP=hy4-flash
LLM_MODEL_STRONG=gpt-6-luna
```

## Jalankan aplikasi

```bash
.venv/bin/streamlit run app.py
```

Butuh `models/ner/` dan `models/index.npz` (lihat di bawah) serta `results/triage_weak.jsonl`
untuk contoh few-shot.

## Latih dan bangun indeks

```bash
.venv/bin/python scripts/train_ner.py          # ~15 menit di MPS, simpan models/ner
.venv/bin/python scripts/train_ner.py --eval   # results/ner_eval.json
.venv/bin/python scripts/build_index.py        # models/index.npz + results/retrieval_eval.json
```

## Triase

```bash
.venv/bin/python scripts/label_triage.py --n 600   # label lemah LLM (cache, bisa dilanjutkan)
.venv/bin/python scripts/label_triage.py --sheet   # results/triage_verify.csv untuk diisi manusia
.venv/bin/python scripts/label_triage.py --eval    # results/triage_eval.json setelah kolom kelas_manusia diisi
```

## Evaluasi jawaban dan latensi

```bash
.venv/bin/python scripts/evaluate.py answer    # results/answer_eval.json + results/answer_cases.md
.venv/bin/python scripts/evaluate.py latency   # results/latency.json
```

## Tes

```bash
.venv/bin/pytest -q
```

## Struktur

- `src/data.py`: muat data, dedupe, dekode jawaban HTML ganda, penyelarasan span, split 80/10/10.
- `src/redflags.py` + `data/redflags.txt`: aturan red flag (berjalan sebelum LLM).
- `src/ner.py`: fine-tune IndoBERT + evaluasi seqeval dan bootstrap CI.
- `src/retrieval.py`: indeks embedding numpy + Recall@k/MRR (strict dan lenient).
- `src/intake.py`: ekstraksi field intake.
- `src/llm.py`: klien OpenAI-compatible dengan cache disk.
- `src/triage.py`: pelabelan lemah, lembar verifikasi, metrik triase.
- `src/answer.py`: penyusunan jawaban bersitasi + guardrail (dosis, skor rendah).
- `src/pipeline.py`: orkestrasi agen, short-circuit darurat, pertanyaan lanjutan.
- `app.py`: UI Streamlit.
- `docs/design.md`, `docs/evaluation.md`, `docs/demo-guide.md`.
