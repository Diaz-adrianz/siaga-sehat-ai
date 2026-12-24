# Naskah dan Aksi Presentasi — Siaga Sehat (10 menit)

Panduan berbicara dan bertindak per slide. Struktur visual, style guide, dan data chart
ada di `docs/slides.md`. Seluruh waktu dihitung termasuk cover dan penutup.

## Persiapan sebelum tampil (cek 5 menit sebelumnya)

- [ ] Buka slide Cover di layar presentasi.
- [ ] Jalankan `.venv/bin/streamlit run app.py`, lalu buka `http://localhost:8501` di tab
      browser dan biarkan siap.
- [ ] Pastikan `cache/llm.jsonl` ada; jangan dihapus.
- [ ] Buka `results/answer_cases.md` di tab lain sebagai fallback bila API gagal.
- [ ] Siapkan stopwatch dan minum air. Jangan membuka `.env` di layar.
- [ ] Latihan cepat tiga prompt demo di Slide 6.

## Ringkasan waktu

| Segmen | Waktu | Durasi | Aksi kunci |
| --- | --- | --- | --- |
| Cover | 0:00–0:20 | 20 s | Ucapkan pembuka |
| Slide 1 | 0:20–1:05 | 45 s | Tunjukkan masalah + stat |
| Slide 2 | 1:05–1:50 | 45 s | Jelaskan alur pipeline |
| Slide 3 | 1:50–2:35 | 45 s | Tunjukkan input → JSON + entitas |
| Slide 4 | 2:35–3:20 | 45 s | Jelaskan dua lapis triase |
| Slide 5 | 3:20–4:05 | 45 s | Jelaskan retrieval + guardrail |
| Slide 6 | 4:05–5:55 | 110 s | Demo tiga kasus di browser |
| Slide 7 | 5:55–6:45 | 50 s | Tunjuk tabel/chart metrik |
| Slide 8 | 6:45–7:35 | 50 s | Bahas under-triage + error data |
| Slide 9 | 7:35–8:20 | 45 s | Etika, keamanan, keterbatasan |
| Slide 10 | 8:20–9:25 | 65 s | Roadmap + kalimat penutup |
| End | 9:25–10:00 | 35 s | Terima kasih, buka Q&A |

## Cover — 0:00–0:20

**Aksi:** tampilkan slide Cover; berdiri di sisi kiri layar, jangan menunjuk layar dulu.

**Ucapan:**
> "Selamat pagi/siang. Saya [Nama], NIM [NIM]. Proyek saya **Siaga Sehat**—agen triage
> keluhan kesehatan berbahasa Indonesia. Tagline-nya: cek urgensi, ambil langkah aman.
> Ini bukan pengganti dokter, tetapi teman berpikir sebelum ke fasilitas kesehatan."

## Slide 1 — Masalah & Tema Pengabdian Masyarakat (0:20–1:05)

**Aksi:** pindah ke Slide 1; tunjuk tiga kartu masalah, lalu tiga angka stat.

**Ucapan:**
> "Masyarakat sering mencari informasi kesehatan di internet sebelum ke fasilitas kesehatan.
> Masalahnya, informasi itu tersebar, tidak terstruktur, dan sulit dinilai mana yang darurat.
> Dataset yang saya olah punya 2.159 rekaman unik dalam bahasa Indonesia. Dari situ saya
> membangun tujuan yang sempit dan jelas: tiga kelas urgensi—Mandiri, Perlu dokter, Darurat—
> sebagai literasi awal, bukan diagnosis."

## Slide 2 — Arsitektur End-to-End (1:05–1:50)

**Aksi:** pindah ke Slide 2; gerakkan tangan mengikuti alur dari atas ke bawah; sorot garis
merah saat menyebut red flag.

**Ucapan:**
> "Ini pipeline end-to-end-nya. Keluhan masuk ke lapisan nol: aturan red flag berbasis
> leksikon. Kalau cocok, sistem langsung mengeluarkan kartu darurat sebelum memanggil LLM
> atau retrieval. Kalau tidak, intake mengekstrak entitas dengan IndoBERT yang di-fine-tune
> dan field usia, jenis kelamin, durasi dengan regex. Setelah itu LLM melakukan triase
> few-shot, retrieval mengambil top-3 jawaban dokter, dan LLM menyusun jawaban bersitasi
> yang dijaga guardrail. Setiap kotak punya metrik evaluasinya sendiri."

## Slide 3 — Intake Terstruktur (1:50–2:35)

**Aksi:** pindah ke Slide 3; tunjuk contoh kalimat, lalu arahkan ke kotak JSON dan badge
entitas.

**Ucapan:**
> "Contoh nyata intake: keluhan perempuan usia 40 tahun dengan benjolan di lengan selama
> tiga bulan. Regex mengambil usia 40 tahun, jenis kelamin perempuan, durasi tiga bulan.
> NER mengambil entitas GEJALA benjolan, LOKASI lengan, dan TINDAKAN biopsi. Hasilnya JSON
> terstruktur. Kalau usia, jenis kelamin, atau durasi kosong, agen mengajukan pertanyaan
> lanjutan maksimal dua giliran."

## Slide 4 — Triase Berlapis & Red Flag (2:35–3:20)

**Aksi:** pindah ke Slide 4; tunjuk lapis pertama, lalu lapis kedua; sorot angka keamanan.

**Ucapan:**
> "Triase sengaja dibuat dua lapis. Lapis pertama adalah aturan keras: sesak napas, nyeri
> dada, kejang, perdarahan hebat, niat bunuh diri—begitu cocok langsung Darurat. Lapis kedua
> adalah LLM few-shot untuk tiga kelas. Ada dua rem tambahan: keluhan yang jelas bukan
> kesehatan ditolak tanpa retrieval, dan di evaluasi 8 dari 8 kasus darurat ditangani
> sebagai Darurat, 7 dari 7 kasus luar domain ditolak."

## Slide 5 — Retrieval, Jawaban Bersitasi, Guardrail (3:20–4:05)

**Aksi:** pindah ke Slide 5; tunjuk kolom kiri lalu kanan; tunjuk contoh `[1]` dan URL.

**Ucapan:**
> "Setelah triase, embedding 384 dimensi mencari top-3 jawaban dokter dengan cosine
> similarity. Recall@5-nya 0,9312; Recall@1 0,7706; MRR 0,8361. Jawaban LLM hanya boleh
> berasal dari tiga sumber itu. Guardrail menolak jika skor teratas di bawah 0,5, jawaban
> memuat dosis, atau panggilan API gagal. Nomor sitasi seperti [1] dipetakan ke URL sumber,
> jadi presisi sitasi 100 persen pada 15 jawaban bersitasi."

## Slide 6 — Demo Langsung Tiga Kasus (4:05–5:55)

**Aksi:**
1. Pindah ke Slide 6, sebut tabel tiga kasus sekali, lalu pindah ke tab browser Streamlit.
2. Ketik kasus 1: `gatal di tangan sejak 3 hari` lalu Enter. Saat spinner
   "Menganalisis keluhan..." muncul, tetap bicara. Setelah hasil tampil, sorot badge
   `Mandiri`, durasi `3 hari`, jawaban, dan sitasi.
3. Ketik kasus 2: `Saya perempuan usia 40 tahun, ada benjolan di lengan sudah 3 bulan, dokter menyarankan biopsi. Apakah biopsi sakit?`
   Sorot badge `Perlu dokter`; tunjuk bahwa agen mengaku sumber belum cukup bila memang
   tidak menjawab, dan sitasi tetap valid.
4. Ketik kasus 3: `saya sesak napas dan nyeri dada`. Langsung tampil kartu IGD; sorot
   bahwa tidak ada sitasi karena jalur red flag.
5. Kembali ke Slide 6 dan sebut fallback kurang dari 5 detik.

**Ucapan saat demo:**
> "Kasus pertama keluhan ringan—lihat spinner saat diproses, lalu badge Mandiri, intake
> durasi tiga hari, jawaban bersitasi, dan pertanyaan lanjutan usia."
>
> "Kasus kedua lebih kompleks: perempuan 40 tahun, benjolan tiga bulan, pertanyaan biopsi.
> Sistem menilai Perlu dokter. Kalau sumber tidak membahas rasa sakit biopsi, agen tidak
> mengarang; ia menyatakan informasi belum cukup dan tetap menyertakan sitasi."
>
> "Kasus ketiga sengaja memicu red flag: sesak napas dan nyeri dada. Sistem berhenti sebelum
> LLM, mengeluarkan kartu IGD, tanpa sitasi, dan hampir instan."

**Bila API gagal atau lambat lebih dari 10 detik:** jangan menunggu di depan audience.
Kembali ke Slide 6, buka `results/answer_cases.md` atau `cache/llm.jsonl`, tunjukkan kasus
yang sudah tercatat, lalu ucapkan: "Ini hasil ter-cache dari evaluasi; agen juga otomatis
memberi rujukan bila API gagal." Lanjut ke Slide 7.

## Slide 7 — Evaluasi per Tahap (5:55–6:45)

**Aksi:** kembali ke Slide 7; tunjuk tabel ringkasan kiri, lalu bar chart NER kanan; sorot
`LOKASI` paling rendah.

**Ucapan:**
> "Setiap tahap diukur. NER micro-F1 0,6479 dengan 95%CI 0,6064 sampai 0,6892; label
> terkuat PENYAKIT dan GEJALA, terlemah LOKASI 0,4272. Retrieval Recall@5 0,9312. Triase
> pada 71 sampel terverifikasi manusia mencapai akurasi 0,9437, macro-F1 0,9138, dan
> Cohen's kappa 0,9019. Groundedness jawaban test 9 dari 15; spot check manusia 8 dari 10.
> Latensi median 5,92 detik. Yang paling penting untuk keselamatan: 8 dari 8 darurat
> ditangani dan 7 dari 7 luar domain ditolak."

## Slide 8 — Error Analysis (6:45–7:35)

**Aksi:** pindah ke Slide 8; tunjuk bar retrieval kiri, bar groundedness kanan, lalu tabel
under-triage bawah. Sorot dua baris merah.

**Ucapan:**
> "Evaluasi berlanjut ke analisis kegagalan. Retrieval gagal top-5 pada 15 dari 218
> pertanyaan; 10 karena topik klinis atau populasi khusus, 4 kombinasi gejala, 1 gaya hidup
> umum. NER LOKASI sering melebar: 25 span berlebih. Groundedness test 9 dari 15 oleh LLM
> judge; manusia menilai 8 dari 10 dan sepakat 9 dari 10 dengan judge—satu ketidaksepakatan
> karena judge menghukum kalimat urgensi yang dianggap parafrasa. Untuk keselamatan, ada
> empat under-triage; dua yang berat: nyeri dada menjalar ke lengan dan nyeri testis kiri
> dilabeli Perlu dokter, padahal manusia menilai Darurat. Ini alasan recall Darurat baru
> 0,7143 dan menjadi prioritas perbaikan."

## Slide 9 — Etika, Keamanan & Keterbatasan (7:35–8:20)

**Aksi:** pindah ke Slide 9; tunjuk tiga kolom; berhenti sebentar di frasa "bukan alat
medis".

**Ucapan:**
> "Dari sisi etika dan keamanan: tidak ada diagnosis, resep, atau dosis; disclaimer tampil
> di UI; kunci API disimpan di `.env` yang tidak di-commit; keluhan tidak disimpan; dan
> jawaban selalu diatribusikan ke Alodokter dengan URL. Keterbatasannya juga saya nyatakan:
> hanya 71 dari 600 label lemah yang diverifikasi manusia, tidak ada tenaga medis, sampel
> Darurat alami hanya 7, NER satu seed, field intake belum diskor, dan sumbernya tunggal.
> Jadi ini literasi awal, bukan alat medis."

## Slide 10 — Pengembangan Lanjutan & Penutup (8:20–9:25)

**Aksi:** pindah ke Slide 10; tunjuk roadmap dari kiri ke kanan; lalu lihat audience.

**Ucapan:**
> "Pengembangan lanjutannya langsung menjawab kegagalan tadi. Fase satu: perluas verifikasi
> manusia dari 71 ke 500+ sampel, terutama kelas Darurat, dan beri anotasi gold untuk field
> intake. Fase dua: latih classifier triase ringan, tambah sumber seperti Kemenkes, dan
> perbaiki retrieval untuk topik langka serta kalimat pembuka generik. Fase tiga: uji pilot
> di Posyandu atau Puskesmas dengan umpan balik kader dan tenaga medis, lalu pertimbangkan
> model lokal untuk mode luring. Intinya: **Siaga Sehat** menunjukkan pipeline NLP
> end-to-end yang terukur, aman dipakai sebagai literasi awal, dan punya peta perbaikan
> yang jelas. Terima kasih."

## End — 9:25–10:00

**Aksi:** tampilkan slide End; berhenti bicara, tersenyum, buka sesi tanya jawab. Saat
menjawab, tetap ingat batas: jangan mengklaim diagnosis atau akurasi klinis.

**Ucapan:**
> "Saya siap menerima pertanyaan dan masukan. Terima kasih."

**Pertanyaan yang mungkin ditanya (jawaban singkat siap pakai):**
- **Kenapa bukan LLM saja?** "Tanpa komponen lokal tidak ada model yang bisa dievaluasi
  per tahap; error analysis jadi tidak bisa dilokalisasi."
- **Kenapa Recall Darurat 0,7143?** "Hanya 7 sampel Darurat alami; dua under-triage berat
  berasal dari keluhan yang tidak tertangkap red flag leksikon, lalu LLM memilih Perlu
  dokter. Ini tercatat sebagai prioritas."
- **Apakah tervalidasi medis?** "Belum. Verifikasi dilakukan penulis, tanpa tenaga medis;
  tidak ada klaim klinis."
- **Berapa biaya API?** "Semua respons di-cache ke disk; demo memakai cache untuk kasus yang
  sama, dan jalur red flag tidak memanggil LLM."
