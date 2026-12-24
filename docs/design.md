# Desain: Siaga Sehat — Agen Triage Keluhan Kesehatan (UAS PBA 2026/2027)

Tanggal: 2026-12-24
Tema: Pengabdian Masyarakat
Status: menunggu persetujuan

## 1. Intent

Masyarakat Indonesia sering mencari jawaban kesehatan di internet sebelum ke fasilitas
kesehatan. Pencarian itu menghasilkan informasi mentah, tidak terstruktur, dan tanpa
penunjuk urgensi. Agen ini menerima keluhan dalam bahasa Indonesia, mengubahnya menjadi
ringkasan terstruktur (gejala, lokasi, dugaan kondisi, tindakan, obat, usia, jenis
kelamin, durasi), menentukan tingkat urgensi, lalu menyusun jawaban yang bersumber dari
jawaban dokter yang ada di dataset, dengan rujukan ke sumber.

Sasaran: literasi kesehatan dan triase awal, bukan pengganti dokter.

## 2. Goals

- Pipeline NLP end-to-end: ekstraksi terstruktur, triase, retrieval, penyusunan jawaban.
- Setiap tahap punya metrik dan error analysis sendiri.
- Demo berjalan di MacBook Air M2/16GB, UI Streamlit, LLM via API.
- Batas keamanan jelas: tidak diagnosis, tidak resep, tidak dosis.

## 3. Non-goals

- Diagnosis penyakit.
- Rekomendasi obat atau dosis.
- Fine-tuning LLM.
- Bahasa selain Indonesia.
- Akun pengguna, penyimpanan riwayat, aplikasi mobile.
- Vector database (2.159 dokumen cukup dengan numpy).
- Skor metrik untuk field intake usia, jenis kelamin, durasi.

## 4. Anti-goals

- Agen yang mengarang fakta medis di luar sumber retrieval.
- Agen yang menurunkan urgensi kasus darurat.
- Klaim akurasi klinis. Produk ini alat bantu literasi, bukan alat medis.

## 5. Kendala

- Data: `data/medical-qna-raw.json`, 2.221 rekaman, 8,1 MB.
- Komputasi lokal: M2/16GB, PyTorch MPS. Tanpa GPU eksternal.
- LLM hanya lewat API, dengan batas kuota ketat.
- Waktu: satu orang, kurang dari satu minggu.

## 6. Fakta dataset yang menentukan desain

| Fakta                                                                       | Dampak                                                |
| --------------------------------------------------------------------------- | ----------------------------------------------------- |
| `answer` terenkode ganda (string JSON di dalam string JSON)                 | Wajib `json.loads(answer)` lalu bersihkan HTML        |
| 2.220 dari 2.221 jawaban memuat tautan artikel Alodokter                    | Tautan dipakai sebagai bacaan lanjut                  |
| 62 teks pertanyaan duplikat persis                                          | Dedupe sebelum split, cegah kebocoran                 |
| 1.641 dari 5.449 span muncul lebih dari sekali di teksnya; tidak ada offset | Perlu aturan penentuan posisi                         |
| 83 span tidak cocok persis sebagai substring                                | Normalisasi, lalu buang bila tetap gagal              |
| 225 rekaman tanpa anotasi                                                   | Masuk split, tetapi tidak dipakai untuk NER           |
| `usia` di 1.034 pertanyaan, jenis kelamin 751, durasi 1.274                 | Field intake bisa diekstrak, tetapi tidak diberi skor |
| Kata red flag muncul di 296 rekaman                                         | Benih aturan triase                                   |
| Tidak ada label urgensi                                                     | Triase perlu label buatan + verifikasi manual         |

## 7. Pendekatan yang dipertimbangkan

**A. Full pipeline: NER fine-tune + retrieval + LLM (dipilih).**
Ekstraksi memakai model pra-latih yang di-fine-tune, retrieval memakai embedding, triase
dan penyusunan jawaban memakai LLM. Setiap tahap punya metrik yang berdiri sendiri,
sehingga error analysis bisa lokalisasi kegagalan. Mendukung CPMK0503: evaluasi solusi
inovatif.

**B. LLM-only, tanpa fine-tune.**
Semua ekstraksi dan triase lewat satu prompt LLM. Paling cepat dibuat, tetapi hampir
tidak ada metrik yang bisa dilaporkan: tidak ada model yang dievaluasi, hanya prompt.
Nilai akademik rendah untuk UAS.

**C. RAG saja tanpa NER dan tanpa triase.**
Jawaban diambil dari embedding lalu dirangkum. Sederhana, tetapi tidak menjawab masalah
triase dan tidak menghasilkan ringkasan terstruktur yang berguna bagi kader atau perawat.

Alasan pilih A: B kehilangan dimensi evaluasi, C kehilangan inti pengabdian (triase dan
ringkasan intake).

## 8. Arsitektur

```
keluhan (teks bebas)
  │
  ├─ 0. Red flag   aturan leksikon pada keluhan mentah → Darurat langsung, berhenti
  ├─ 1. Intake     NER (IndoBERT fine-tune) → GEJALA, LOKASI, PENYAKIT, TINDAKAN, OBAT
  │                + regex → usia, jenis kelamin, durasi
  │                → JSON terstruktur; field kosong memicu pertanyaan lanjutan (maks 2 giliran)
  ├─ 2. Triage     LLM klasifikasi → Mandiri | Perlu dokter | Darurat
  ├─ 3. Retrieve   embedding atas ~2.159 jawaban dokter → top-3 + skor
  ├─ 4. Answer     LLM menyusun jawaban hanya dari top-3, sitasi [1][2][3] → tautan
  └─ 5. Guardrail  tanpa diagnosis, tanpa resep, tanpa dosis, tolak di luar domain
Streamlit chat
```

Red flag berjalan pada keluhan mentah sebelum apa pun, termasuk sebelum pertanyaan
lanjutan intake. Kasus darurat tidak pernah menunggu giliran tanya-jawab.

### 8.1 Persiapan data

1. Muat JSON, dedupe berdasarkan `text` yang dinormalisasi (lowercase, spasi dirapatkan),
   pertahankan kemunculan pertama. Perkiraan hasil ~2.159 rekaman. Laporkan jumlah yang
   dibuang.
2. Dekode `answer` dengan `json.loads`, bersihkan HTML, simpan teks polos dan daftar tautan.
3. Bangun offset anotasi: cari `token` secara case-insensitive di `text`.
   - Satu kemunculan: pakai.
   - Lebih dari satu: pakai kemunculan pertama, tandai ambigu.
   - Nol: coba cocokkan setelah normalisasi spasi dan tanda baca; bila tetap gagal, buang.
     Laporkan jumlah per kategori.
4. Split 80/10/10, stratifikasi menurut himpunan label dominan, seed tetap. Satu split
   dipakai ulang di semua tahap.

### 8.2 Model

- NER: `indobenchmark/indobert-base-p1`, token classification, HuggingFace + PyTorch MPS.
  Sekitar 2.000 sampel, 3 epoch, satu seed. Bila MPS bermasalah, jalankan di CPU.
- Embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensi).
  Indeks berupa matriks numpy, pencarian dengan cosine similarity.
  `ponytail:` numpy cukup untuk 2.159 dokumen; ganti ke FAISS atau vector DB hanya bila
  korpus tumbuh di atas ~100 ribu dokumen.
- LLM: lewat API. Model murah untuk pelabelan massal, model lebih kuat untuk runtime dan
  demo. Semua respons LLM di-cache ke disk (JSONL, kunci = hash prompt + model) supaya
  pengulangan tidak menghabiskan kuota.

### 8.3 Triase

Tiga kelas: **Mandiri** (perawatan mandiri dan pantau), **Perlu dokter** (konsultasi dalam
waktu dekat), **Darurat** (IGD sekarang).

- Tahap A, aturan: leksikon red flag (sesak napas, nyeri dada, kejang, penurunan
  kesadaran, perdarahan hebat, tanda stroke, niat bunuh diri, perdarahan kehamilan, demam
  pada bayi). Cocok sedikit saja langsung Darurat dan pipeline berhenti. Leksikon
  disimpan sebagai file berversi, tidak diedit di dalam prompt.
- Tahap B, LLM: klasifikasi few-shot, keluaran kelas + alasan. Input runtime hanya keluhan
  pengguna, tanpa jawaban dokter.

### 8.4 Protokol label triase

1. LLM melabeli 600 rekaman stratifikasi dari split train, memakai pertanyaan **dan**
   jawaban dokter (jawaban memberi konteks klinis). Model murah, hasil di-cache.
2. Verifikasi manual: 99 sampel stratifikasi, sekitar 33 per kelas, diperiksa penulis.
3. Few-shot untuk Tahap B diambil dari rekaman berlabel lemah di split train, terpisah dari
   99 sampel terverifikasi dan dari split test.
4. Metrik: Cohen's kappa antara label lemah dan verifikasi manusia; macro-F1 dan recall per
   kelas pada 99 sampel terverifikasi; daftar kasus under-triage.
5. Batas sirkularitas: pelabelan memakai pertanyaan + jawaban, prediksi runtime memakai
   pertanyaan saja, angka akhir dilaporkan pada 99 sampel yang diverifikasi manusia.

## 9. Evaluasi

| Tahap     | Data uji                                        | Metrik                                                                    |
| --------- | ----------------------------------------------- | ------------------------------------------------------------------------- |
| NER       | split test (~215 rekaman)                       | seqeval F1 per label, satu run, bootstrap 95% CI per kalimat              |
| Retrieval | split test                                      | Recall@1, Recall@5, MRR (strict dan lenient)                              |
| Triase    | 99 terverifikasi                               | macro-F1, confusion matrix, recall Darurat, kappa                         |
| Jawaban   | 30 sampel (15 test + 8 darurat + 7 luar domain) | groundedness, presisi sitasi, tingkat entitas karangan, tingkat penolakan |
| Sistem    | 20 query                                        | latensi per query di M2                                                   |

Recall Darurat adalah angka keamanan. Penurunan urgensi (under-triage) dilaporkan
terpisah sebagai kegagalan, bukan dirata-ratakan.

Catatan metrik:

- NER memakai satu seed. Ketidakpastian dilaporkan lewat bootstrap CI atas kalimat uji,
  bukan lewat beberapa seed.
- Field intake (usia, jenis kelamin, durasi) ditampilkan di UI tetapi tidak diberi skor.
- Retrieval: gold adalah jawaban milik rekaman itu sendiri (strict). Lenient mengizinkan
  jawaban dari pertanyaan yang hampir duplikat, yaitu cosine similarity pertanyaan di atas
  0,95. Keduanya dilaporkan, beserta jumlah pasangan lintas split yang bocor.
- Groundedness dan presisi sitasi dinilai LLM judge, dengan pemeriksaan manual pada 10
  dari 30 sampel.

### 9.1 Error analysis

- NER: confusion matrix per label, kesalahan batas vs kesalahan tipe, token yang paling
  sering gagal.
- Retrieval: taksonomi kegagalan (parafrasa, kondisi langka, multi-gejala, lokasi tubuh
  berbeda, kebocoran duplikat).
- Triase: semua kasus under-triage pada 99 sampel, dengan alasan.
- Jawaban: contoh klaim tanpa dukungan sumber, sitasi yang salah.

## 10. Etika dan keamanan

- Konten jawaban berasal dari Alodokter. Setiap jawaban menampilkan tautan sumber dan
  atribusi. Catat isu ToS/hak cipta sebagai keterbatasan, bukan diabaikan.
- Tidak ada diagnosis, resep, atau dosis. Disclaimer tampil di UI.
- Privasi: keluhan pengguna tidak disimpan ke disk dan tidak dikirim ke layanan selain
  API LLM yang dipakai.
- Bias: dataset bersumber tunggal dan condong ke topik tertentu. Ukur distribusi topik dan
  kelompok usia, lalu laporkan celah cakupan (misalnya pediatri).
- Keamanan LLM: prompt injection lewat teks keluhan, kunci API di `.env` dan tidak
  di-commit, validasi output JSON.
- Risiko halusinasi: jawaban dibatasi pada top-3 retrieval, dan tingkat entitas karangan
  diukur.

## 11. Keterbatasan

- Label urgensi hanya 99 sampel terverifikasi; sisanya label lemah dari LLM.
- NER hanya satu seed; ketidakpastian dari bootstrap CI, bukan variasi seed.
- Field intake tidak dievaluasi. Ekstraksinya hanya demonstrasi.
- Tidak ada tenaga medis dalam verifikasi. Verifikasi dilakukan penulis.
- Pelabelan memakai model murah, prediksi runtime memakai model lebih kuat. Perbedaan
  distribusi ini dicatat, bukan disembunyikan.
- Jawaban dokter di dataset tidak diverifikasi kebenarannya.
- Satu sumber, satu bahasa, tanpa uji multi-giliran di luar 2 giliran.
- Retrieval mencari jawaban serupa, bukan pedoman medis.
- Uji klinis tidak ada. Tidak ada klaim kemanjuran.

## 12. Pengembangan lanjutan

- Perluas label terverifikasi ke 500+ dan latih classifier triase ringan.
- Tambah sumber (Halodoc, materi Kemenkes) dan ukur perubahan retrieval.
- Anotasi gold untuk field intake, lalu ukur.
- Uji pilot di Posyandu/Puskesmas dengan kader sebagai pengguna.
- Model kecil lokal untuk mode luring.

## 13. Demo

Batas waktu presentasi bukan batasan desain. Urutan dan alokasi waktu demo dicatat
terpisah di `docs/slides.md` dan `docs/demo-script.md` sebagai panduan untuk penulis,
bukan sebagai bagian dari desain.

## 14. Deliverables

- `src/` kode pipeline.
- `app.py` UI Streamlit.
- Skrip pelatihan dan evaluasi.
- `docs/design.md` dokumen ini.
- `docs/evaluation.md` hasil metrik dan error analysis.
- `README.md` cara menjalankan.

## 15. Yang tersisa untuk pembangun

- Penyedia dan SDK LLM yang dipakai, serta nama model murah dan model kuat.
- Rumusan prompt.
- Tata letak Streamlit.
- Hiperparameter pelatihan.
- `Trainer` HuggingFace atau loop manual.

## 16. Keputusan yang sudah diambil

- Campuran konsep 1 (triase) dan 2 (ringkasan intake).
- Label triase: label lemah LLM pada 600 rekaman + verifikasi manual 99 sampel.
- Model lokal hanya untuk NER dan embedding; LLM API untuk triase dan jawaban.
- Dedup sebelum split; span ambigu memakai kemunculan pertama.
- Red flag berjalan sebelum intake dan sebelum pertanyaan lanjutan.
- Few-shot triase terpisah dari 99 sampel terverifikasi dan dari split test.
- Query retrieval: keluhan mentah plus jawaban lanjutan, sama dengan jalur evaluasi.
- Sitasi: `url` thread sebagai sumber utama, tautan artikel di dalam jawaban sebagai
  bacaan lanjut.
- Tolak bila pertanyaan di luar domain kesehatan atau skor retrieval teratas di bawah
  ambang.
- Verifikasi dilakukan penulis, tanpa tenaga medis.
- Satu seed NER, dengan bootstrap CI.
- Tanpa metrik intake.
- Cache semua respons LLM ke disk.

