# Panduan Demo (diisi sendiri oleh penulis)

Catatan: batas waktu presentasi bukan bagian dari desain (`docs/design.md` §13). Dokumen ini
panduan pribadi untuk latihan dan pembagian waktu; silakan ubah sesuka hati.

## Alokasi waktu yang disarankan (total 10 menit)

| Menit | Bagian | Isi |
| --- | --- | --- |
| 0:00–1:00 | Masalah | Literasi kesehatan, triase awal, bukan diagnosis |
| 1:00–3:00 | Pipeline | Red flag → NER intake → triase → retrieval → jawaban bersitasi → guardrail |
| 3:00–6:00 | Demo langsung | Tiga kasus di bawah + satu pertanyaan lanjutan |
| 6:00–8:00 | Metrik | Tabel per tahap dari `docs/evaluation.md` |
| 8:00–9:00 | Error analysis | Under-triage, NER LOKASI lemah, groundedness |
| 9:00–10:00 | Etika, keterbatasan, lanjutan | Data Alodokter, tanpa diagnosis/resep, batas label |

## Tiga kasus demo

1. Mandiri: `gatal di tangan sejak 3 hari`
2. Perlu dokter: `Saya perempuan usia 40 tahun, ada benjolan di lengan sudah 3 bulan, dokter menyarankan biopsi. Apakah biopsi sakit?`
3. Darurat: `saya sesak napas dan nyeri dada`

Kasus 3 kena aturan red flag, jadi tidak memanggil LLM dan tidak perlu kuota.

## Cadangan bila kuota API habis saat presentasi

Respons strong model untuk kasus 1 dan 2 sudah ada di `cache/llm.jsonl`. Jangan hapus folder
`cache/`. Jika panggilan API gagal, agen otomatis memberi jawaban rujukan; untuk demo, lebih
baik tampilkan hasil yang sudah ter-cache atau gunakan jawaban yang tercatat di
`results/answer_cases.md`.
