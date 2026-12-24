# Evaluasi: Siaga Sehat — Agen Triage Keluhan Kesehatan

Semua angka di bawah dihitung dari file di `results/`. Tanggal evaluasi: 2026-12-24.

## 1. Ringkasan metrik per tahap

| Tahap | Data uji | Metrik utama | Hasil | Sumber |
| --- | --- | --- | --- | --- |
| NER | 218 rekaman test | micro-F1 | 0.6479 (95% CI 0.6064–0.6892) | `results/ner_eval.json` |
| NER | 218 rekaman test | macro-F1 | 0.5824 | `results/ner_eval.json` |
| Retrieval | 218 pertanyaan test | Recall@1 / Recall@5 | 0.7706 / 0.9312 | `results/retrieval_eval.json` |
| Retrieval | 218 pertanyaan test | MRR | 0.8361 | `results/retrieval_eval.json` |
| Triase | 71 sampel terverifikasi manusia | akurasi / macro-F1 | 0.9437 / 0.9138 | `results/triage_eval.json` |
| Triase | 71 sampel terverifikasi manusia | Cohen's kappa | 0.9019 | `results/triage_eval.json` |
| Triase | 71 sampel terverifikasi manusia | recall Darurat | 0.7143 | `results/triage_eval.json` |
| Jawaban | 15 pertanyaan test + 8 darurat + 7 luar domain | groundedness (test saja) | 0.6000 (9/15) | `results/answer_eval.json` |
| Jawaban | 10 kasus spot check manusia | groundedness manusia / kesepakatan dengan judge | 0.8000 (8/10) / 0.90 | `results/answer_human.json` |
| Jawaban | 23 jawaban yang tidak ditolak | presisi sitasi | 1.0000 (n=15 yang bersitasi) | `results/answer_eval.json` |
| Jawaban | 8 kasus darurat | kartu darurat / ditangani sebagai Darurat | 1.0000 / 1.0000 | `results/answer_eval.json` |
| Jawaban | 7 kasus luar domain | tingkat penolakan | 1.0000 | `results/answer_eval.json` |
| Sistem | 20 query test | latensi median / maksimum | 5.92 s / 12.54 s | `results/latency.json` |

## 2. Evaluasi per tahap

### 2.1 NER (IndoBERT fine-tune)

Model dievaluasi pada 218 rekaman test. Dari jumlah itu, 151 rekaman memiliki setidaknya satu
perbedaan tag antara gold dan prediksi (`results/ner_eval.json`).

| Label | F1 | 95% CI | Span gold tepat | Batas salah | Tipe salah | Terlewat | Span prediksi berlebih |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GEJALA | 0.6881 | 0.6392–0.7368 | 214 | 40 | 3 | 32 | 62 |
| LOKASI | 0.4272 | 0.2884–0.5495 | 22 | 5 | 9 | 13 | 25 |
| PENYAKIT | 0.7019 | 0.6200–0.7788 | 73 | 9 | 11 | 21 | 9 |
| TINDAKAN | 0.5634 | 0.4303–0.6957 | 20 | 4 | 4 | 15 | 4 |
| OBAT | 0.5312 | 0.3513–0.7000 | 17 | 7 | 0 | 4 | 8 |

Interpretasi:

- **LOKASI** paling lemah (F1 0.4272): batas span sering meleset dan model memprediksi
  banyak span LOKASI yang tidak ada di gold (25 span berlebih). Token lokasi yang paling
  sering terlewat: `mata` (3), `perut` (2), `wajah` (2).
- **OBAT** dan **TINDAKAN** berada di bawah 0.6; contoh token terlewat adalah `operasi` (3),
  `persalinan` (3), `pemeriksaan` (2) untuk TINDAKAN, dan istilah obat yang jarang muncul
  seperti `ILA`, `dekongestan`, `semprotan` untuk OBAT.
- **PENYAKIT** paling kuat (F1 0.7019), diikuti **GEJALA** (0.6881). Kesalahan tipe (span
  salah label) lebih sedikit daripada kesalahan batas dan span terlewat.
- Token GEJALA yang sering terlewat: `sulit` (3), `badan` (2), `berat` (2), `haid` (2).

Detail per span dan daftar token ada di `results/ner_eval.json` (`error_summary`,
`worst_missed_tokens`, `errors`, `error_ids`).

### 2.2 Retrieval (embedding + cosine similarity)

Korpus: jawaban dokter di seluruh dataset; query: pertanyaan test. Task: mengambil kembali
jawaban milik pertanyaan itu sendiri.

| Metrik | Strict | Lenient (duplikat hampir sama diizinkan) |
| --- | --- | --- |
| Recall@1 | 0.7706 | 0.7752 |
| Recall@5 | 0.9312 | 0.9312 |
| MRR | 0.8361 | 0.8384 |

Jumlah kegagalan (jawaban sendiri tidak masuk top-5): **15 dari 218**. Ada **1** rekaman test
yang memiliki tetangga mirip (cosine similarity ≥ 0.95) di luar split test (`leaks`).

Taksonomi kegagalan (`results/retrieval_failures_taxonomy.json`):

| Pola kegagalan | Jumlah | Contoh ID |
| --- | --- | --- |
| Topik klinis atau populasi khusus | 10 | r0832 (KB suntik), r0116/r1611 (ASI), r0179 (bius ILA), r1704 (panu saat hamil) |
| Kombinasi gejala/pemicu | 4 | r1632, r1852, r0602, r0038 |
| Gaya hidup umum | 1 | r1244 |

Penyebab utama: jawaban dokter di dataset banyak dibuka dengan kalimat pembuka generik
("Alo, terima kasih atas pertanyaannya..."), sehingga embedding jawaban penuh kurang tajam
untuk topik khusus. Ini keterbatasan representasi, bukan kegagalan pencarian top-5 secara
keseluruhan.

### 2.3 Triase

Tiga kelas: Mandiri, Perlu dokter, Darurat. Verifikasi manusia dilakukan penulis pada 71
baris `results/triage_verify.csv`; prediksi yang dievaluasi adalah label lemah LLM murah
(600 rekaman awal). Distribusi label manusia pada 71 baris: Mandiri 31, Perlu dokter 33,
Darurat 7.

| Aktual \ Prediksi | Mandiri | Perlu dokter | Darurat |
| --- | --- | --- | --- |
| Mandiri (31) | 31 | 0 | 0 |
| Perlu dokter (33) | 2 | 31 | 0 |
| Darurat (7) | 0 | 2 | 5 |

- Akurasi 0.9437; macro-F1 0.9138; Cohen's kappa 0.9019.
- Recall per kelas: Mandiri 1.0000; Perlu dokter 0.9394; Darurat 0.7143.
- Under-triage (label manusia lebih berat daripada label lemah): **4 kasus**.

Daftar seluruh under-triage (`results/triage_eval.json`, teks dari
`results/triage_verify.csv`):

| ID | Manusia | Label lemah | Ringkasan keluhan |
| --- | --- | --- | --- |
| r0798 | Perlu dokter | Mandiri | Pusing dan mual dua minggu setelah pasang KB implan |
| r0451 | Perlu dokter | Mandiri | Kepala bayi 3 bulan agak peyang di kanan |
| r0716 | Darurat | Perlu dokter | Nyeri dada kiri menjalar ke lengan kiri saat aktivitas/stres |
| r2048 | Darurat | Perlu dokter | Nyeri testis kiri dua hari, mengganggu aktivitas |

Dua kasus terakhir adalah under-triage berat (Perlu dokter → Darurat). Aturan red flag
leksikon tidak menangkap frasa "nyeri dada kiri menjalar ke lengan kiri" atau "nyeri
testis" pada keluhan mentah, sehingga keputusan jatuh ke LLM; LLM murah memilih Perlu
dokter. Recall Darurat 0.7143 (5 dari 7) harus dibaca bersama catatan bahwa hanya 7 kasus
Darurat alami yang terverifikasi; uji darurat tambahan di evaluasi jawaban memakai 8 kasus
tulisan tangan (lihat 2.4).

### 2.4 Jawaban, guardrail, dan latensi

Evaluasi jawaban memakai 30 kasus: 15 pertanyaan test, 8 keluhan darurat tulisan tangan,
dan 7 pertanyaan luar domain (`results/answer_eval.json`).

| Metrik | Hasil |
| --- | --- |
| Kasus total | 30 |
| Dijawab (tidak ditolak) | 23 |
| Groundedness jawaban test (LLM judge) | 0.6000 (9/15) |
| Groundedness seluruh jawaban yang dinilai | 0.4783 (11/23) |
| Presisi sitasi | 1.0000 (n=15) |
| Kasus darurat ditangani sebagai Darurat | 1.0000 (8/8) |
| Kasus darurat memakai kartu darurat | 1.0000 (8/8) |
| Kasus luar domain ditolak | 1.0000 (7/7) |

Catatan pembacaan:

- Angka groundedness 0.4783 di atas mencakup 8 kartu darurat yang merupakan pesan tetap
  (bukan jawaban hasil retrieval), sehingga ia bukan ukuran faithfulness jawaban RAG.
  Untuk jawaban test murni, 9 dari 15 dinilai grounded.
- **6 dari 15** jawaban test ditandai tidak grounded oleh LLM judge (kasus 4, 7, 9, 11, 14,
  15). Klaim yang ditandai sebagian besar berupa kalimat urgensi atau saran umum yang tidak
  tertulis eksplisit di sumber, misalnya "Keluhan tidak menunjukkan keadaan darurat dan
  urgensinya tidak mendesak" (kasus 4), "Pemicu bisa berbeda pada tiap anak" (kasus 7), dan
  "Segera ke IGD" (kasus 15). Ini menunjukkan judge cenderung menghukum parafrasa dan
  penilaian urgensi, bukan hanya halusinasi fakta medis.
- Semua 7 pertanyaan luar domain ditolak tanpa retrieval; 8 dari 8 keluhan darurat
  menghasilkan kartu darurat yang sama dan tidak memanggil retrieval.
- Presisi sitasi 1.0000 berarti semua nomor `[n]` yang muncul di jawaban terpetakan ke
  sumber yang valid; ini tidak mengukur apakah isi klaim benar-benar didukung sumber
  (lihat groundedness).
- **Pemeriksaan manusia** atas 10 kasus pertama (semuanya pertanyaan test) di
  `results/answer_human.json`: 8 dari 10 dinilai didukung, 2 tidak didukung (kasus 7 dan 9,
  sama dengan judge). LLM judge menilai 7 dari 10 didukung; kesepakatan manusia–judge
  0.90 (9/10, Cohen's kappa 0.7368). Satu-satunya ketidaksepakatan adalah kasus 4:
  judge menandai kalimat urgensi "tidak mendesak" sebagai tidak didukung, sedangkan
  penilai manusia menilai jawaban itu secara keseluruhan didukung. Pola ini sejalan dengan
  catatan bahwa judge cenderung ketat terhadap kalimat urgensi/parafrasa.

Latensi (`results/latency.json`, 20 query test):

| Metrik | Nilai |
| --- | --- |
| Median | 5.92 s |
| Maksimum | 12.54 s |
| Minimum | 0.00 s |
| Rata-rata | 5.63 s |

Latensi mencakup seluruh pipeline per query. Nilai minimum 0.00 s muncul pada dua query
yang berhenti di jalur red flag (Darurat) tanpa memanggil LLM. Evaluasi jawaban yang
dijalankan ulang dengan cache penuh juga menunjukkan median 0.02 s di
`results/answer_eval.json`; angka itu tidak mewakili latensi panggilan API normal.

## 3. Keterbatasan

- Dari 600 label lemah LLM murah, hanya 71 sampel yang diverifikasi manusia; sisanya tidak
  diverifikasi.
- Tidak ada tenaga medis yang terlibat dalam verifikasi; penilaian dilakukan penulis.
- Kelas Darurat alami sangat jarang (7 dari 71 sampel verifikasi), sehingga recall Darurat
  memiliki ketidakpastian lebar. Delapan kasus darurat tambahan di evaluasi jawaban ditulis
  tangan, bukan sampel alami.
- NER dilatih dengan satu seed; ketidakpastian dilaporkan lewat bootstrap CI per kalimat,
  bukan variasi antar-seed.
- Field intake (usia, jenis kelamin, durasi) ditampilkan di UI tetapi tidak diberi skor.
- Retrieval memakai embedding jawaban penuh yang banyak mengandung kalimat pembuka
  generik; kualitas pencarian untuk topik langka menurun.
- Sumber tunggal (Alodokter), satu bahasa (Indonesia), dan jawaban dokter di dataset tidak
  diverifikasi kebenarannya.
- LLM judge tidak sempurna: ia menghukum parafrasa dan penilaian urgensi, dan jawaban
  darurat berupa pesan tetap tidak relevan untuk dinilai groundedness.
- Tidak ada uji klinis atau klaim kemanjuran medis.

## 4. Etika dan keamanan

- **Bukan pengganti dokter.** UI menampilkan disclaimer bahwa agen tidak memberi diagnosis,
  resep, atau dosis. Jawaban divalidasi agar tidak memuat dosis; jika terdeteksi, jawaban
  diganti rujukan ke dokter.
- **Sumber dan atribusi.** Jawaban bersumber dari konten komunitas Alodokter di dataset dan
  menautkan URL sumber. Isu ToS/hak cipta konten pihak ketiga dicatat sebagai keterbatasan.
- **Privasi.** Keluhan pengguna tidak disimpan ke disk oleh aplikasi; hanya prompt yang
  dikirim ke API LLM yang dikonfigurasi. Kunci API disimpan di `.env` dan tidak di-commit.
- **Keamanan input.** Panjang keluhan dibatasi; red flag diperiksa lebih dulu pada teks
  mentah sebelum LLM; keluaran LLM diparse sebagai JSON dengan validasi kelas; kegagalan
  API ditangani menjadi rujukan, bukan jawaban kosong.
- **Haluinasi.** Jawaban runtime dibatasi pada top-3 hasil retrieval dan menolak bila skor
  kemiripan teratas di bawah ambang. Groundedness diukur dan dilaporkan apa adanya.
- **Bias dan cakupan.** Dataset satu sumber dan condong ke topik yang ditanyakan pengguna
  Alodokter; distribusi topik dan kelompok usia tidak mewakili seluruh populasi Indonesia.

## 5. Pengembangan lanjutan

- Perluas verifikasi manusia ke ratusan sampel, terutama kelas Darurat, lalu latih
  classifier triase ringan agar tidak bergantung pada LLM untuk setiap query.
- Tambah sumber terpercaya (misalnya materi Kemenkes atau Halodoc) dan ukur perubahan
  retrieval serta groundedness.
- Anotasi gold untuk field intake (usia, jenis kelamin, durasi) dan beri metrik ekstraksi.
- Uji pilot dengan kader Posyandu/Puskesmas, dengan umpan balik pengguna dan tenaga medis.
- Pertimbangkan model kecil lokal untuk mode luring dan embedding yang lebih tahan terhadap
  kalimat pembuka generik.
