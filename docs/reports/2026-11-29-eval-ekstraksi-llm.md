# Evaluasi ekstraksi: judul bab vs judul bab + LLM (2026-11-29)

> **DATA SIMULASI.** Tiga proposal buatan ([eval/extraction/synthetic.json](../../eval/extraction/synthetic.json)), bukan milik mahasiswa nyata. Kunci jawaban disusun AI (Claude) saat membuat data dan **belum diperiksa anotator manusia**. Angka di bawah menunjukkan arah, bukan hasil pilot; target 80% di abstrak tetap hipotesis.

- **Model:** `deepseek-v4-flash-0731` lewat tokenizer.id ([ADR-003](../adr/ADR-003-llm-provider.md)), `temperature 0`.
- **Cara ulang:** `cd apps/api && python -m scripts.eval_extraction` (atau `--no-llm` untuk judul bab saja).
- **Cocok** = jenis elemen sama dan kutipan ternormalisasi saling memuat (aturan dedup yang sama dengan aplikasi).

## Set uji

| Proposal | Isi | Elemen kunci |
|---|---|---|
| S1 judul baku | Subjudul baku, daftar bernomor | 10 |
| S2 judul tidak baku | "Pertanyaan yang Diajukan", "Sasaran", "Pendekatan", "Partisipan", "Alat Ukur", "Pengolahan Data" | 8 |
| S3 naratif | Elemen di dalam paragraf, tanpa subjudul per elemen | 6 |

## Hasil (putaran 3, setelah petunjuk jenis elemen ditambahkan)

| Proposal | Judul bab saja (F1) | Judul bab + LLM (F1) |
|---|---|---|
| S1 | 1,00 | 1,00 |
| S2 | 0,00 | 0,89 |
| S3 | 0,00 | 0,92 |
| **Semua (24 elemen)** | **0,59** (P 1,00 · R 0,42) | **0,94** (P 0,89 · R 1,00) |

Semua kutipan dari LLM ditemukan di halaman yang dirujuk (0 dibuang). Rata-rata 38 detik per panggilan.

## Yang ditemukan dan diubah selama evaluasi

| Putaran | Masalah | Tindakan |
|---|---|---|
| 1 | S3 gagal: batas waktu 60 dtk habis (model berpikir dulu, ±30–60 dtk) | Batas waktu jadi 120 dtk (`llm_timeout_s`) |
| 2 | Kalimat latar belakang dilabeli "klaim" di ketiga proposal (3 salah) | `llm_hint` per jenis elemen di [config/ontology.yaml](../../apps/api/config/ontology.yaml); "klaim" = hipotesis, bukan latar belakang. Salah label klaim hilang |
| 3 | Kalimat rumusan masalah/tujuan dilabeli ulang "variabel" (3 salah) | **Belum diperbaiki.** Aturan "satu kalimat satu jenis" akan membuang elemen yang benar (populasi yang ada di dalam kalimat metode) |

## Batasan

- Hanya 3 dokumen pendek buatan; gaya penulisan proposal nyata lebih beragam (rumus, tabel, kutipan panjang).
- Kunci jawaban disusun oleh pihak yang sama dengan pembuat data, sehingga bisa bias ke format yang "mudah".
- LLM bersifat tidak deterministik walau `temperature 0`; hasil antar-putaran bisa berbeda.
- Belum diukur: biaya per proposal nyata, akurasi pada PDF hasil pindai, dan perbandingan dengan baseline "LLM diminta mereview konsistensi" (lihat [baseline-audit](../feedback/baseline-audit.md)).
