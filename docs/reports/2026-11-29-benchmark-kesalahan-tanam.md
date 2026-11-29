# Benchmark kesalahan tanam: ThesisTwin vs LLM "review konsistensi" (2026-11-29)

> **DATA SIMULASI.** 11 proposal bangkitan dari dua templat (PBL, GeoGebra): 2 bersih dan 9 varian yang masing-masing ditanami satu jenis kesalahan. Data lengkap: [eval/consistency/seeded.json](../../eval/consistency/seeded.json); ulang dengan `cd apps/api && python -m scripts.eval_consistency --runs 3`.

## Desain

- **ThesisTwin:** ekstraksi judul bab + aturan YAML deterministik, tanpa LLM. Temuan dipetakan ke kategori lewat `rule_id`.
- **Pembanding:** LLM yang sama dengan aplikasi (`deepseek-v4-flash-0731` lewat tokenizer.id), diberi seluruh teks dan **daftar kategori yang sama**, diminta melaporkan masalah beserta kutipan dan halaman. Ini membantu pembanding; LLM tanpa daftar kategori kemungkinan lebih sulit dinilai.
- Tiap dokumen dijalankan **3 kali** per sistem.

## Hasil

| | ThesisTwin (aturan) | LLM "review konsistensi" |
|---|---|---|
| Kesalahan tanam ditemukan (recall) | 1,00 | 1,00 |
| Kutipan bukti ada di halaman yang dirujuk | 1,00 | 1,00 |
| Dokumen bersih yang diberi alarm | 0 dari 6 | 0 dari 6 |
| Kategori di luar kesalahan tanam, per dokumen | 0 | 0,21 |
| **Hasil identik di 3 putaran** | **11 dari 11** | **7 dari 11** |
| Waktu | < 1 dtk total | 296 dtk untuk 33 panggilan (6 paralel) |

Ketidakkonsistenan LLM (dokumen yang hasilnya berubah antar-putaran): A-causal, B-rq, A-results, A-cite.

## Cara membaca

- **Yang bisa diklaim:** pada set ini ThesisTwin memberi hasil yang **sama setiap kali dijalankan**, seketika, dan tanpa mengirim data ke luar; LLM menemukan kesalahan yang sama tetapi jawabannya berubah di 4 dari 11 dokumen.
- **Yang tidak bisa diklaim:** ThesisTwin lebih akurat dalam menemukan masalah. Recall keduanya 1,00.
- **"Alarm tambahan" LLM tidak semuanya keliru.** Beberapa adalah masalah sekunder yang memang ada dan **tidak ditangkap aturan ThesisTwin**: rumusan masalah tambahan tentang persepsi guru (B-rq) memang tidak punya instrumen; bab hasil yang ditanam (A-results) memang membandingkan rata-rata tanpa uji dan mengklaim "terbukti berpengaruh". Yang lain keliru (mis. A-causal: "tujuan tanpa analisis" padahal analisis ada).

## Bias dan batasan

- Aturan ThesisTwin dan kesalahan tanam disusun pihak yang sama (AI pembantu tim); set ini memihak aturan yang ada.
- **Putaran pertama menemukan bug di aturan kami:** `R-CAUSAL-01` salah menandai desain *pretest-posttest control group* (eksperimen dengan kelompok kontrol) sebagai lemah untuk klaim sebab-akibat, sehingga 3 dari 6 putaran dokumen bersih diberi alarm. Aturan diperbaiki dan diberi test regresi; angka di atas adalah setelah perbaikan, jadi sedikit disetel ke set ini.
- Hanya 11 dokumen pendek; proposal nyata lebih panjang dan beragam. Belum diuji pada proposal nyata berizin.
- Satu model LLM; model lain bisa lebih atau kurang konsisten.
