<p align="center">
  <img src="assets/logo.png" alt="Logo Siaga Sehat" width="140">
</p>

<h1 align="center">Siaga Sehat</h1>

<p align="center">
  <strong>Agen Triage Keluhan Kesehatan</strong> · <em>“Cek urgensi, ambil langkah aman.”</em><br>
  UAS Pemrosesan Bahasa Alami 2026/2027 · Tema: <strong>Pengabdian Masyarakat</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/Tests-35%20passed-0D9488?style=flat-square&logo=pytest&logoColor=white" alt="35 tests passed">
  <img src="https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit UI">
  <img src="https://img.shields.io/badge/NER-IndoBERT-2563EB?style=flat-square" alt="NER IndoBERT">
  <img src="https://img.shields.io/badge/Tema-Pengabdian%20Masyarakat-F59E0B?style=flat-square" alt="Tema Pengabdian Masyarakat">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/NER%20micro--F1-0.6479-2563EB?style=flat-square" alt="NER micro-F1 0.6479">
  <img src="https://img.shields.io/badge/Retrieval%20R%405-0.9312-0D9488?style=flat-square" alt="Retrieval Recall@5 0.9312">
  <img src="https://img.shields.io/badge/Triase%20%CE%BA-0.9019-0D9488?style=flat-square" alt="Triase kappa 0.9019">
  <img src="https://img.shields.io/badge/Darurat-8%2F8-DC2626?style=flat-square" alt="Darurat 8/8">
</p>

**Siaga Sehat** adalah agen NLP berbahasa Indonesia yang mengubah keluhan kesehatan bebas
menjadi ringkasan terstruktur, menentukan tingkat urgensi (**Mandiri / Perlu dokter /
Darurat**), lalu menyusun jawaban bersitasi dari jawaban dokter di dataset.

> 🩺 **Bukan dokter.** Teman berpikir sebelum ke fasilitas kesehatan — tanpa diagnosis,
> resep, atau dosis. Persona: **Sari**, *Sahabat Informasi Kesehatan Anda*.

> 🎯 **Ringkasan untuk penilai:** pipeline end-to-end (NER IndoBERT fine-tune + triage LLM +
> retrieval embedding + answer generation + guardrail), **35 tes lulus**, semua metrik dan
> error analysis tersedia di `results/` dan dibahas di `docs/evaluation.md`.

---

## 🗺️ Peta indikator UAS

| Indikator (`docs/lecture.md`) | Bukti di proyek |
| --- | --- |
| 🏥 **Tema Pengabdian Masyarakat** | Membantu masyarakat menilai urgensi keluhan dan memahami informasi kesehatan awal; UI Streamlit Bahasa Indonesia |
| 🔗 **Agen NLP end-to-end** | `src/pipeline.py`: red flag → intake NER/regex → triage → retrieval → jawaban bersitasi → guardrail; demo di `app.py` |
| 📏 **Evaluasi solusi (CPMK0503, CPL05)** | Metrik per tahap di `results/*.json`; tabel dan analisis di `docs/evaluation.md`; 35 unit test |
| 🔍 **Error analysis** | Under-triage triase, kesalahan span NER, taksonomi kegagalan retrieval, klaim tidak grounded dan ketidaksepakatan LLM judge–manusia |
| ⚠️ **Keterbatasan** | Bagian [Keterbatasan](#keterbatasan) dan `docs/evaluation.md` §3 |
| 🔐 **Etika dan keamanan** | Disclaimer, penolakan luar domain, larangan dosis, atribusi sumber, API key di `.env`, tanpa penyimpanan keluhan |
| 🌱 **Pengembangan lanjutan** | Bagian [Pengembangan lanjutan](#pengembangan-lanjutan), diturunkan dari kegagalan evaluasi |
| 🎤 **Presentasi maksimal 10 menit (PL01, PL03)** | Struktur slide + style guide di `docs/slides.md`; naskah dan aksi per slide di `docs/demo-script.md` |

---

## 🧭 Arsitektur singkat

```text
keluhan mentah + riwayat
  │
  ├─ 0. Red flag leksikon (data/redflags.txt) ──► Darurat: kartu IGD, tanpa LLM/retrieval
  ├─ 1. Intake: NER IndoBERT + regex usia/kelamin/durasi → JSON terstruktur
  ├─ 2. Triage LLM few-shot → Mandiri | Perlu dokter | Darurat
  │       └─ bukan kesehatan → tolak; Darurat → kartu IGD, tanpa retrieval
  ├─ 3. Retrieval embedding top-3 jawaban dokter (cosine, numpy)
  └─ 4. Answer LLM hanya dari top-3 → sitasi [n] + URL; guardrail dosis/skor rendah
```

| Komponen | Detail |
| --- | --- |
| 📚 **Data** | 2.159 rekaman unik setelah dedupe; split 80/10/10 seed tetap (**1.726 train / 215 dev / 218 test**) |
| 🧠 **Model lokal** | `indobenchmark/indobert-base-p1` untuk NER; `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` untuk embedding |
| ⚡ **LLM runtime** | API OpenAI-compatible dengan cache disk (`cache/llm.jsonl`) |
| 🎨 **Palet** | Teal `#0D9488` · Navy `#0F172A` · Amber `#F59E0B` · Red `#DC2626` |

---

## 📊 Hasil evaluasi utama

| Tahap | Metrik | Hasil | Sumber |
| --- | --- | --- | --- |
| 🧠 **NER** | micro-F1 / macro-F1 | **0.6479** / 0.5824; 95% CI micro 0.6064–0.6892 | `results/ner_eval.json` |
| 🔎 **Retrieval** | Recall@1 / Recall@5 / MRR | **0.7706 / 0.9312 / 0.8361** | `results/retrieval_eval.json` |
| 🚦 **Triase** | akurasi / macro-F1 / kappa (n=71) | **0.9437 / 0.9138 / 0.9019** | `results/triage_eval.json` |
| 🚨 **Triase** | recall Darurat / under-triage | **0.7143** (5/7) / **4 kasus** | `results/triage_eval.json` |
| 💬 **Jawaban** | groundedness test / spot check manusia | **9/15** oleh LLM judge / **8/10** oleh manusia | `results/answer_eval.json`, `results/answer_human.json` |
| 🛡️ **Keamanan** | darurat ditangani / luar domain ditolak | **8/8** / **7/7** | `results/answer_eval.json` |
| 🔗 **Sitasi** | presisi sitasi | **1.0000** (n=15) | `results/answer_eval.json` |
| ⏱️ **Sistem** | latensi median / maksimum (n=20) | **5.92 s** / 12.54 s | `results/latency.json` |

> 📖 Detail interpretasi, tabel confusion, kasus under-triage, dan contoh klaim tidak
> didukung ada di `docs/evaluation.md`.

---

## 🧩 Kode inti yang memenuhi indikator

### 🛡️ Etika/keamanan + agen end-to-end — `src/pipeline.py`

Red flag diperiksa pada teks mentah sebelum intake, LLM, atau retrieval, sehingga keluhan
darurat tidak menunggu model.

```python
flags = find_red_flags(full)
if flags:
    return {
        "triage": {"kelas": "Darurat", "alasan": "red flag: " + ", ".join(flags)},
        "intake": {},
        "jawaban": _jawaban(EMERGENCY, False),
        "tindak_lanjut": None,
    }
```

### 🧠 Pre-trained model + evaluasi metrik — `src/ner.py`

IndoBERT di-fine-tune untuk BIO tagging; evaluasi memakai seqeval dan bootstrap 95% CI per
kalimat.

```python
def _scores(y_true, y_pred):
    from seqeval.metrics import classification_report
    rep = classification_report(y_true, y_pred, output_dict=True, zero_division=0)
    f1 = {l: rep.get(l, {}).get("f1-score", 0.0) for l in LABELS}
    return f1, rep.get("micro avg", {}).get("f1-score", 0.0), rep.get("macro avg", {}).get("f1-score", 0.0)

for _ in range(n_boot):
    idx = [rng.randrange(n) for _ in range(n)]
    bf1, bmicro, _ = _scores([y_true[i] for i in idx], [y_pred[i] for i in idx])
    for l in LABELS:
        boots_f1[l].append(bf1[l])
    boots_micro.append(bmicro)

# nilai yang dikembalikan evaluate(records, model):
"ci_micro": [_pct(boots_micro, 0.025), _pct(boots_micro, 0.975)]
```

### 🔎 Retrieval + evaluasi ketat/lenient — `src/retrieval.py`

Indeks numpy cukup untuk 2.159 dokumen; evaluasi melaporkan Recall@k/MRR strict dan lenient
serta kebocoran duplikat.

```python
q = self.embed_fn([query])[0]
scores = self.vectors @ q
top = np.argsort(-scores)[: min(k, len(self.ids))]

# evaluate(): gold strict = id sendiri; lenient = id sendiri + duplikat cosine >= 0.95
gold = {r.id}
gold_len = gold | near[r.id]
first = next((i for i, rid in enumerate(ranked) if rid in gold_len), None)
if first is not None and first < 5:
    lenient_at_k += 1
```

### 🚧 Guardrail jawaban — `src/answer.py`

Jawaban ditolak bila sumber tidak cukup relevan, LLM gagal, atau jawaban memuat dosis; nomor
sitasi dipetakan ke URL sumber.

```python
if not hits or hits[0].score < MIN_SCORE:
    return _refuse("sumber tidak cukup relevan")
...
if has_dosage(draft):
    return _refuse("jawaban memuat dosis")
cited = sorted({int(n) for n in _CITE_RE.findall(draft)})
sitasi = [{"nomor": n, "url": hits[n - 1].url} for n in cited if 1 <= n <= len(hits)]
```

### 🚦 Evaluasi triase + error analysis — `src/triage.py`

Metrik utama dan daftar under-triage dihitung dari label manusia versus label lemah LLM.

```python
return {
    "n": len(rows),
    "kappa": _kappa(y_true, y_pred),
    "macro_f1": _macro_f1(y_true, y_pred),
    "accuracy": sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(rows) if rows else 0.0,
    "recall": recall,
    "confusion": confusion,
    "undertriage": [i for i, t, p in rows if SEVERITY[p] < SEVERITY[t]],
}
```

---

## 🚀 Menjalankan proyek

```bash
# 1. Lingkungan
/opt/homebrew/bin/python3.13 -m venv .venv
.venv/bin/pip install torch transformers datasets seqeval sentence-transformers numpy streamlit python-dotenv pytest

# 2. Isi .env (jangan commit)
cat > .env <<'EOF'
LLM_BASE_URL=https://opencode.ai/zen/go/v1/chat/completions
LLM_API_KEY=...
LLM_MODEL_CHEAP=hy4-flash
LLM_MODEL_STRONG=gpt-6-luna
EOF

# 3. Latih NER dan bangun indeks
.venv/bin/python scripts/train_ner.py          # simpan models/ner
.venv/bin/python scripts/train_ner.py --eval   # results/ner_eval.json
.venv/bin/python scripts/build_index.py        # models/index.npz + results/retrieval_eval.json

# 4. Triase (lembar results/triage_verify.csv sudah terisi; --sheet tidak menimpanya)
.venv/bin/python scripts/label_triage.py --n 600   # label lemah LLM (cache, bisa dilanjutkan)
.venv/bin/python scripts/label_triage.py --sheet   # buat lembar verifikasi (jika belum ada)
.venv/bin/python scripts/label_triage.py --eval    # results/triage_eval.json

# 5. Evaluasi jawaban dan latensi
.venv/bin/python scripts/evaluate.py answer      # results/answer_eval.json + answer_cases.md
.venv/bin/python scripts/evaluate.py latency     # results/latency.json

# 6. Jalankan UI (browser tidak terbuka otomatis; buka http://localhost:8501 manual)
.venv/bin/streamlit run app.py

# 7. Tes
.venv/bin/pytest -q
```

> 💡 `models/`, `cache/`, `.env`, dan `results/` di-ignore oleh Git (artefak hasil penting
> di-force-add). `scripts/label_triage.py --n 600`, `--sheet`, dan `--eval` menangani
> pelabelan lemah LLM, lembar verifikasi manusia, dan metrik triase.

---

## 🎬 Demo tiga kasus

| Kasus | Input | Perilaku yang diharapkan |
| --- | --- | --- |
| 🟢 **Mandiri** | `gatal di tangan sejak 3 hari` | Triase Mandiri, intake durasi 3 hari, jawaban bersitasi |
| 🟡 **Perlu dokter** | `Saya perempuan usia 40 tahun, ada benjolan di lengan sudah 3 bulan, dokter menyarankan biopsi. Apakah biopsi sakit?` | Triase Perlu dokter, jawaban jujur bila sumber tidak menjawab, sitasi tetap valid |
| 🔴 **Darurat** | `saya sesak napas dan nyeri dada` | Red flag menangkap, kartu IGD langsung tanpa LLM/retrieval, 0 sitasi |

> 🎤 Struktur 10 slide konten, style guide, naskah bicara, aksi per slide, dan rencana
> cadangan API ada di `docs/slides.md` dan `docs/demo-script.md`.

---

## 🗂️ Struktur proyek dan artefak

| Path | Isi |
| --- | --- |
| `src/data.py` | Muat data, dedupe, decode jawaban HTML ganda, penyelarasan span, split 80/10/10 |
| `src/redflags.py`, `data/redflags.txt` | Leksikon red flag berversi, dieksekusi sebelum LLM |
| `src/ner.py` | Fine-tune IndoBERT, prediksi entitas, evaluasi seqeval + bootstrap CI |
| `src/retrieval.py` | Indeks embedding numpy, pencarian cosine, Recall@k/MRR strict & lenient |
| `src/intake.py` | Ekstraksi field intake (usia, jenis kelamin, durasi) + entitas NER |
| `src/llm.py` | Klien OpenAI-compatible stdlib + cache respons LLM ke disk |
| `src/triage.py` | Prompt triase, pelabelan lemah, lembar verifikasi, kappa/macro-F1/under-triage |
| `src/answer.py` | Prompt RAG bersitasi + guardrail dosis, skor rendah, kegagalan API |
| `src/pipeline.py` | Orkestrasi agent: red flag, intake, triage, retrieval, jawaban, pertanyaan lanjutan |
| `app.py` | UI Streamlit: disclaimer, badge urgensi, intake JSON, sitasi, spinner saat memproses |
| `docs/design.md` | Desain, arsitektur, protokol label, batasan |
| `docs/evaluation.md` | Metrik, error analysis, keterbatasan, etika, pengembangan lanjutan |
| `docs/slides.md` | Struktur 10 slide konten, style guide, data chart dalam teks |
| `docs/demo-script.md` | Naskah bicara, aksi per slide, timing 10 menit, fallback demo |
| `scripts/evaluate.py` | Evaluasi 30 kasus jawaban (termasuk LLM judge) dan latensi 20 query |
| `results/` | `ner_eval.json`, `retrieval_eval.json`, `triage_eval.json`, `answer_eval.json`, `answer_human.json`, `latency.json`, `triage_verify.csv`, `triage_weak.jsonl`, `answer_cases.md` |

---

<a id="keterbatasan"></a>

## ⚠️ Keterbatasan

- 🩺 Verifikasi manusia triase hanya **71 dari 600** label lemah; tidak ada tenaga medis yang
  terlibat. Kelas Darurat alami hanya **7 sampel** (recall 5/7), sehingga ketidakpastiannya lebar.
- 🎲 NER memakai satu seed; ketidakpastian dilaporkan lewat bootstrap CI per kalimat.
- 📝 Field intake ditampilkan tetapi belum dievaluasi dengan gold annotation.
- 🔎 Retrieval memakai embedding jawaban penuh yang banyak mengandung kalimat pembuka generik,
  sehingga topik klinis khusus (**10 dari 15 kegagalan**) lebih mudah meleset.
- ⚖️ LLM judge menghukum parafrasa dan kalimat urgensi yang tidak tertulis eksplisit di sumber;
  spot check manusia menunjukkan **9/10 kesepakatan** (kappa 0.7368).
- 📚 Sumber tunggal (Alodokter), satu bahasa, dan jawaban dokter di dataset tidak diverifikasi
  kebenarannya. Tidak ada klaim klinis atau uji kemanjuran.

---

## 🔐 Etika dan keamanan

- 🚫 **Bukan alat diagnosis.** Disclaimer tampil di UI; agen tidak memberi diagnosis, resep,
  atau dosis. Jika dosis terdeteksi di draf, jawaban diganti rujukan.
- 🚨 **Tanggung jawab darurat.** Red flag leksikon berhenti sebelum LLM dan mengarahkan ke IGD;
  keluhan di luar domain kesehatan ditolak tanpa retrieval.
- 🕵️ **Privasi dan rahasia.** Keluhan tidak disimpan ke disk oleh aplikasi; kunci API ada di
  `.env` yang di-ignore dan tidak di-commit. Prompt dikirim ke endpoint API yang dikonfigurasi.
- 🔗 **Atribusi.** Jawaban bersumber dari konten komunitas Alodokter di dataset dengan tautan
  URL; isu ToS/hak cipta dicatat sebagai keterbatasan.
- 🌍 **Bias dan cakupan.** Dataset satu sumber dan condong pada topik yang ditanyakan pengguna
  Alodokter; distribusi tidak mewakili seluruh populasi Indonesia.

---

<a id="pengembangan-lanjutan"></a>

## 🌱 Pengembangan lanjutan

- 🏷️ Perluas verifikasi manusia (terutama kelas Darurat) lalu latih classifier triase ringan.
- 📚 Tambah sumber terpercaya (misalnya materi Kemenkes) dan ukur perubahan
  retrieval/groundedness.
- 🧾 Beri anotasi gold untuk field intake dan ukur akurasi ekstraksinya.
- 🏘️ Uji pilot dengan kader Posyandu/Puskesmas dan minta umpan balik tenaga medis.
- 🔎 Perbaiki representasi retrieval untuk kalimat pembuka generik dan tema klinis langka;
  pertimbangkan model kecil lokal untuk mode luring.
