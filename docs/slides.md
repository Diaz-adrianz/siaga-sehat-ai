# Struktur Slide Presentasi — Siaga Sehat

UAS Pemrosesan Bahasa Alami 2026/2027 · Tema: Pengabdian Masyarakat
Total: **12 halaman** = cover + **10 slide konten** + penutup. Batas maksimal 10 slide
konten terpenuhi.

## Style guide

**Format dan grid**

- Rasio 16:9; aman untuk proyektor 1920×1080. Margin 0.6 in; satu ide besar per slide.
- Header: judul 32–36 pt, subjudul 20 pt. Body 20–24 pt. Caption/sumber 14–16 pt.
- Maksimal 6 poin per slide, atau 4–5 poin per kolom untuk layout tiga kolom; ±40 kata
  terlihat. Detail masuk naskah, bukan slide.
- Font sans-serif; gunakan Inter/Helvetica/Arial. Kode memakai monospace 14–16 pt, maksimal 8 baris.

**Palet warna**

| Peran | Hex | Pemakaian |
| --- | --- | --- |
| Latar terang | `#F8FAFC` | Latar utama |
| Teks utama | `#0F172A` | Judul, body |
| Teks sekunder | `#64748B` | Caption, label sumbu |
| Aksen utama | `#0D9488` | Pipeline, triase, highlight |
| Aksen data | `#2563EB` | Bar chart, metrik netral |
| Peringatan | `#F59E0B` | Perlu dokter, catatan keterbatasan |
| Darurat | `#DC2626` | Red flag, Darurat, angka under-triage |

Warna selalu disertai label teks/ikon; jangan mengandalkan warna saja. Kontras minimal 4.5:1.

**Aturan chart-able data**

- Setiap chart wajib punya versi teks di slide structure (di bawah) dalam format
  `label nilai`; presenter bisa copy ke Excel/Sheets atau membuat bar chart dari situ.
- Bar horizontal untuk label panjang; urutan menurun; nilai ditulis 2–4 desimal atau persen
  konsisten; sumbu mulai 0. Tanpa 3D, tanpa efek bayangan.
- Satu chart fokus satu pesan; beri anotasi pada batang terpenting. Sertakan sumber
  `results/<file>.json` di caption.
- Tabel maksimal 5 baris × 4 kolom; tebalkan sel kunci; angka rata kanan.

**Komponen berulang**

- Footer kiri: `Siaga Sehat · UAS NLP 2026/2027`; footer kanan: nomor slide.
- Badge kecil untuk status `Mandiri` (teal), `Perlu dokter` (amber), `Darurat` (merah).
- Callout "Takeaway" satu kalimat di bawah konten pada slide evaluasi/error analysis.
- Placeholder `[Nama]` dan `[NIM]` diisi sebelum presentasi.

## Peta slide

| Halaman | Slide | Jenis visual | Waktu |
| --- | --- | --- | --- |
| Cover | Judul, tema, identitas | Title card | 0:00–0:20 |
| 1 | Masalah & Tema Pengabdian Masyarakat | 3 kartu masalah + 3 stat | 0:20–1:05 |
| 2 | Arsitektur End-to-End | Diagram alur vertikal | 1:05–1:50 |
| 3 | Intake Terstruktur (NER + regex) | Contoh input → JSON + badge entitas | 1:50–2:35 |
| 4 | Triase Berlapis & Red Flag | Diagram cabang + dua tabel kecil | 2:35–3:20 |
| 5 | Retrieval, Jawaban Bersitasi, Guardrail | Dua kolom + contoh sitasi | 3:20–4:05 |
| 6 | Demo Langsung Tiga Kasus | Tabel kasus + area demo | 4:05–5:55 |
| 7 | Evaluasi per Tahap | Tabel metrik + bar chart | 5:55–6:45 |
| 8 | Error Analysis | Bar chart + tabel under-triage | 6:45–7:35 |
| 9 | Etika, Keamanan & Keterbatasan | Tiga kolom | 7:35–8:20 |
| 10 | Pengembangan Lanjutan & Penutup | Roadmap 3 fase | 8:20–9:25 |
| End | Terima kasih / Q&A | Closing card | 9:25–10:00 |

## Detail slide

### Cover (halaman tidak dihitung)

- **Tujuan:** memberi identitas proyek dan dosen langsung tahu ini UAS tema Pengabdian
  Masyarakat.
- **Layout:** latar `#F8FAFC`, aksen garis teal kiri, judul besar, subjudul, identitas di
  bawah.
- **Teks on-slide:**
  - `Siaga Sehat`
  - `Agen Triage Keluhan Kesehatan · NLP end-to-end untuk literasi kesehatan masyarakat Indonesia`
  - `Cek urgensi, ambil langkah aman.`
  - `UAS Pemrosesan Bahasa Alami 2026/2027 · Tema: Pengabdian Masyarakat`
  - `[Nama] · [NIM]`
- **Catatan visual:** tidak ada chart. Logo/ikon percakapan dengan garis denyut; jangan tampilkan screenshot UI di cover.

### Slide 1 — Masalah & Tema Pengabdian Masyarakat

- **Tujuan:** menunjukkan masalah nyata masyarakat dan alasan agen ini bukan sekadar
  chatbot.
- **Layout:** kiri 3 kartu masalah; kanan 3 stat besar; bawah kalimat takeaway.
- **Teks on-slide:**
  - Judul: `Masyarakat butuh arah urgensi, bukan diagnosis`
  - Kartu: `Informasi kesehatan tersebar`, `Sulit menilai darurat atau mandiri`, `Bahasa keluhan bebas dan tidak terstruktur`
  - Stat: `2.159 rekaman unik`, `3 kelas urgensi`, `1 bahasa: Indonesia`
  - Takeaway: `Tujuan: literasi kesehatan + triase awal, bukan pengganti dokter.`
- **Data teks untuk stat:**
  - `2.159` = rekaman unik setelah dedupe
  - `3` = Mandiri, Perlu dokter, Darurat
  - `1` = bahasa Indonesia (satu sumber: Alodokter)
- **Catatan visual:** angka stat 44 pt, label 16 pt. Warna teal untuk highlight, bukan merah.

### Slide 2 — Arsitektur End-to-End

- **Tujuan:** memperlihatkan agen NLP lengkap dengan jalur aman dan titik evaluasi.
- **Layout:** diagram alur vertikal 5 tahap; label kecil output tiap tahap; panah merah
  untuk jalur Darurat; ikon database kecil untuk retrieval.
- **Teks on-slide:**
  - Judul: `Pipeline: dari keluhan bebas ke jawaban bersitasi`
  - Flow: `Keluhan + riwayat` → `0 Red flag leksikon` → `1 Intake NER + regex` → `2 Triase LLM` → `3 Retrieval top-3` → `4 Jawaban + guardrail`
  - Cabang: `Red flag / Darurat → kartu IGD, berhenti sebelum retrieval`
  - Label evaluasi: `NER: seqeval`, `Retrieval: Recall@k`, `Triase: kappa/F1`, `Jawaban: groundedness`, `Sistem: latensi`
- **Data teks untuk diagram:**
  - Tahap 0: aturan leksikon pada keluhan mentah; tanpa LLM.
  - Tahap 1: NER `indobert-base-p1` + regex usia/kelamin/durasi.
  - Tahap 2: LLM few-shot; kelas `Mandiri | Perlu dokter | Darurat`; tolak luar domain.
  - Tahap 3: embedding `MiniLM-L12-v2`; cosine top-3.
  - Tahap 4: LLM hanya dari top-3; sitasi `[n]` + URL; tolak dosis/skor rendah.
- **Catatan visual:** jangan masukkan seluruh kode; cukup nama modul kecil (`src/pipeline.py`).

### Slide 3 — Intake Terstruktur

- **Tujuan:** menunjukkan NLP ekstraksi nyata: NER IndoBERT + field regex.
- **Layout:** kiri contoh keluhan; kanan JSON intake; bawah badge lima label NER.
- **Teks on-slide:**
  - Judul: `Keluhan bebas menjadi data intake terstruktur`
  - Contoh input: `Saya perempuan usia 40 tahun, ada benjolan di lengan sudah 3 bulan, dokter menyarankan biopsi.`
  - JSON: `usia: 40 tahun`, `jenis_kelamin: perempuan`, `durasi: 3 bulan`, `GEJALA: benjolan`, `LOKASI: lengan`, `TINDAKAN: biopsi`
  - Badge label: `GEJALA · LOKASI · PENYAKIT · TINDAKAN · OBAT`
  - Takeaway: `Field kosong memicu pertanyaan lanjutan, maksimal 2 giliran.`
- **Data teks untuk contoh:**
  - `usia = 40` satuan `tahun`
  - `jenis_kelamin = perempuan`
  - `durasi = 3 bulan`
  - entitas: `GEJALA [benjolan]`, `LOKASI [lengan]`, `TINDAKAN [biopsi]`
- **Catatan visual:** JSON box monospace 16 pt; badge entitas berwarna lembut.

### Slide 4 — Triase Berlapis & Red Flag

- **Tujuan:** memperlihatkan keputusan urgensi yang aman dan terukur.
- **Layout:** atas diagram dua lapis; bawah kiri definisi kelas; bawah kanan bukti
  keamanan/refusal.
- **Teks on-slide:**
  - Judul: `Triase dua lapis: aturan keras dulu, LLM kemudian`
  - Lapis 1: `Rule-based red flag → Darurat langsung, tanpa LLM` (contoh: sesak napas, nyeri dada, kejang, perdarahan hebat, niat bunuh diri)
  - Lapis 2: `LLM few-shot → Mandiri / Perlu dokter / Darurat`
  - Guard: `Bukan kesehatan → tolak tanpa retrieval`
  - Takeaway: `Red flag tidak menunggu giliran tanya-jawab.`
- **Data teks untuk tabel kelas:**
  - `Mandiri` = rawat rumah + pantau
  - `Perlu dokter` = konsultasi dalam waktu dekat
  - `Darurat` = ke IGD sekarang
- **Data teks keamanan (bar 0–1):**
  - `Darurat ditangani sebagai Darurat 8/8 = 1.0000`
  - `Luar domain ditolak 7/7 = 1.0000`
- **Catatan visual:** gunakan warna merah hanya untuk jalur Darurat; warna amber untuk
  Perlu dokter.

### Slide 5 — Retrieval, Jawaban Bersitasi, Guardrail

- **Tujuan:** menunjukkan bagian RAG dan pengamanan output.
- **Layout:** dua kolom: kiri retrieval (query → top-3 → cosine), kanan guardrail dan
  contoh sitasi; bawah metrik retrieval utama.
- **Teks on-slide:**
  - Judul: `Jawaban hanya dari sumber, dengan sitasi dan batas aman`
  - Kiri: `Embedding 384-d` → `cosine similarity` → `top-3 jawaban dokter`
  - Kanan guardrail: `Tolak jika skor < 0.5`, `Tolak jika memuat dosis`, `Tolak jika API gagal`, `Peta [n] → URL sumber`
  - Contoh: `… [1] Konsultasikan ke dokter.` → `Sumber: https://www.alodokter.com/...`
  - Takeaway: `Tidak ada diagnosis, resep, atau dosis.`
- **Data teks untuk bar retrieval (strict):**
  - `Recall@1 0.7706`
  - `Recall@5 0.9312`
  - `MRR 0.8361`
  - `Leaks duplikat lintas split 1`
- **Catatan visual:** contoh URL dipotong dengan elipsis; jangan tampilkan API key.

### Slide 6 — Demo Langsung Tiga Kasus

- **Tujuan:** membuktikan sistem berjalan, bukan hanya diagram.
- **Layout:** kiri tabel tiga kasus; kanan area demo browser (tab Streamlit sudah terbuka);
  bawah strip fallback.
- **Teks on-slide:**
  - Judul: `Demo langsung: Mandiri, Perlu dokter, Darurat`
  - Kasus 1: `gatal di tangan sejak 3 hari` → `Mandiri · jawaban + sitasi · follow-up usia`
  - Kasus 2: `Saya perempuan usia 40 tahun, ada benjolan di lengan sudah 3 bulan, dokter menyarankan biopsi. Apakah biopsi sakit?` → `Perlu dokter · jawaban jujur jika sumber kurang · sitasi valid`
  - Kasus 3: `saya sesak napas dan nyeri dada` → `Darurat · kartu IGD · tanpa LLM/retrieval`
  - Fallback: `Jika API gagal: cache/llm.jsonl atau results/answer_cases.md`
- **Data teks untuk tabel demo:**
  - `kasus 1 | Mandiri | ya sitasi | follow-up: usia`
  - `kasus 2 | Perlu dokter | ya sitasi | sumber tidak menjawab → menyatakan belum cukup`
  - `kasus 3 | Darurat | tanpa sitasi | kartu IGD langsung`
- **Catatan visual:** jangan pindah ke tab browser terlalu lama; tampilkan kembali slide
  setelah demo. Siapkan fallback sebelum mulai.

### Slide 7 — Evaluasi per Tahap

- **Tujuan:** menunjukkan setiap komponen diukur dengan metrik yang sesuai.
- **Layout:** kiri tabel ringkasan 5 baris; kanan bar chart NER F1 per label; bawah callout
  keamanan + latensi.
- **Teks on-slide:**
  - Judul: `Setiap tahap punya metrik sendiri`
  - Tabel: `NER micro-F1 0.6479`, `Retrieval Recall@5 0.9312`, `Triase akurasi 0.9437 · kappa 0.9019`, `Jawaban grounded test 9/15`, `Latensi median 5.92 s`
  - Takeaway: `Keamanan terverifikasi: darurat 8/8, luar domain ditolak 7/7.`
- **Data teks untuk chart NER F1 per label:**
  - `PENYAKIT 0.7019`
  - `GEJALA 0.6881`
  - `TINDAKAN 0.5634`
  - `OBAT 0.5312`
  - `LOKASI 0.4272`
  - `micro-F1 0.6479`, `95% CI 0.6064–0.6892`, `macro-F1 0.5824`
- **Data teks untuk bar keamanan (0–1):**
  - `darurat ditangani 1.0000`
  - `kartu darurat 1.0000`
  - `luar domain ditolak 1.0000`
  - `presisi sitasi 1.0000 (n=15)`
  - `latensi median 5.92 s; maksimum 12.54 s; n=20`
- **Sumber caption:** `results/ner_eval.json, retrieval_eval.json, triage_eval.json, answer_eval.json, latency.json`.
- **Catatan visual:** sorot `LOKASI 0.4272` dengan warna amber sebagai jembatan ke slide 8.

### Slide 8 — Error Analysis

- **Tujuan:** menunjukkan evaluasi tidak berhenti di angka; ada diagnosis kegagalan.
- **Layout:** atas kiri bar kategori kegagalan retrieval; atas kanan bar groundedness;
  bawah tabel 4 under-triage.
- **Teks on-slide:**
  - Judul: `Di mana model gagal, dan seberapa berbahaya?`
  - Data error: `Under-triage: 4 kasus`, `Recall Darurat: 5/7 = 0.7143`, `Retrieval gagal top-5: 15/218`, `Grounded test: 9/15`, `Spot check manusia: 8/10`, `Kesepakatan manusia–judge: 9/10 (kappa 0.7368)`
  - Takeaway: `Under-triage berat ada 2: nyeri dada menjalar dan nyeri testis → Perlu dokter, seharusnya Darurat.`
- **Data teks untuk chart retrieval failures (15 total):**
  - `Topik klinis/populasi khusus 10`
  - `Kombinasi gejala/pemicu 4`
  - `Gaya hidup umum 1`
- **Data teks untuk groundedness:**
  - `LLM judge (test) 9/15 = 0.60`
  - `Manusia (10 kasus) 8/10 = 0.80`
  - `Kesepakatan 0.90; kappa 0.7368`
- **Data teks untuk tabel under-triage:**
  - `r0798 | Perlu dokter | Mandiri | pusing/mual setelah KB implan`
  - `r0451 | Perlu dokter | Mandiri | kepala bayi 3 bulan peyang`
  - `r0716 | Darurat | Perlu dokter | nyeri dada kiri menjalar ke lengan`
  - `r2048 | Darurat | Perlu dokter | nyeri testis kiri 2 hari`
- **Data teks NER error:** `LOKASI F1 0.4272; 25 span prediksi berlebih; token terlewat: mata 3, perut 2, wajah 2`; `TINDAKAN terlewat: operasi 3, persalinan 3`.
- **Sumber caption:** `results/triage_eval.json, retrieval_failures_taxonomy.json, ner_eval.json, answer_human.json`.
- **Catatan visual:** warna merah untuk dua under-triage berat; jangan tampilkan semua ID.

### Slide 9 — Etika, Keamanan & Keterbatasan

- **Tujuan:** memenuhi indikator etika/keamanan dan keterbatasan secara eksplisit.
- **Layout:** tiga kolom: Etika & keamanan; Keterbatasan; Batas klaim.
- **Teks on-slide:**
  - Judul: `Aman dipakai sebagai literasi awal, bukan alat medis`
  - Kolom 1: `Tanpa diagnosis/resep/dosis + disclaimer UI`, `Red flag sebelum LLM`, `API key di .env; keluhan tidak disimpan`, `Atribusi + URL Alodokter`
  - Kolom 2: `Verifikasi 71/600 label lemah`, `Tanpa tenaga medis; Darurat alami 7`, `NER satu seed; intake belum diskor`, `Sumber tunggal`
  - Kolom 3: `LLM judge ketat pada parafrasa/urgensi`, `Tidak ada uji klinis; jawaban bisa salah`
  - Takeaway: `Kegagalan sistem diarahkan ke konsultasi dokter, bukan jawaban palsu.`
- **Data teks:** `71/600` label terverifikasi; `7` sampel Darurat alami; `9/10` kesepakatan spot check; `0.7368` kappa.
- **Catatan visual:** jangan menaruh terlalu banyak bullet; pakai ikon kecil per kolom.

### Slide 10 — Pengembangan Lanjutan & Penutup

- **Tujuan:** menutup dengan rencana yang berasal dari error analysis.
- **Layout:** roadmap 3 fase horizontal; bawah satu kalimat penutup dan kontak/QR bila
  perlu.
- **Teks on-slide:**
  - Judul: `Lanjutan: dari prototipe evaluasi ke layanan masyarakat`
  - Fase 1 (data & label): `Verifikasi 500+ sampel, terutama Darurat`, `Anotasi gold field intake`
  - Fase 2 (model & sumber): `Classifier triase ringan`, `Tambah sumber Kemenkes`, `Perbaiki retrieval topik langka`
  - Fase 3 (dampak): `Pilot Posyandu/Puskesmas`, `Umpan balik kader & tenaga medis`, `Mode luring untuk lokal`
  - Closing: `Terima kasih — siap diskusi.`
- **Data teks roadmap:**
  - `Fase 1: 71 → 500+ sampel terverifikasi`
  - `Fase 2: 1 sumber → multi-sumber; 1 LLM → classifier ringan`
  - `Fase 3: lab → Posyandu/Puskesmas`
- **Catatan visual:** panah roadmap teal; tidak perlu chart angka baru. Jangan menambah
  slide terima kasih terpisah di luar halaman End.

### End (halaman tidak dihitung)

- **Tujuan:** membuka sesi tanya jawab dan menyediakan kontak.
- **Layout:** closing card gelap `#0F172A`, teks putih, satu baris kontak.
- **Teks on-slide:**
  - `Terima kasih`
  - `Siaga Sehat — Cek urgensi, ambil langkah aman.`
  - `[Nama] · [NIM] · [email/ repo]`
  - `Diskusi dan pertanyaan`
- **Catatan visual:** tidak ada data baru; hentikan timer saat sesi Q&A dimulai.
