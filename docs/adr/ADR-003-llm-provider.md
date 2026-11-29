# ADR-003 — Provider LLM untuk ekstraksi elemen

- **Status:** Diusulkan (2026-11-29). Menunggu kunci API yang valid dan jawaban kebijakan data provider (lihat "Terbuka").
- **Langkah:** [build-steps](../build-steps.md) 0.3 · Kebutuhan: ekstraksi elemen (BR-02, FR-030)

## Konteks

Ekstraksi berbasis judul bab ([structure.py](../../apps/api/app/domain/structure.py)) gagal bila judul tidak baku dan tidak bisa membaca isi yang tidak berbentuk daftar. Tim menyediakan akses ke gateway LLM **tokenizer.id** (`https://tokenizer.id/v1`, format API OpenAI) lewat `.env` di root repo.

Guardrail yang tetap berlaku ([AGENTS.md](../../AGENTS.md) §3): LLM tidak memutuskan alignment, tidak menulis isi skripsi, evidence tidak boleh dikarang, data pribadi diredaksi, konteks minimum, semua keluaran AI berlabel dan dikonfirmasi manusia.

## Keputusan

1. **Satu adapter untuk API berformat OpenAI** (`POST {base}/chat/completions`, `response_format: json_object`, `temperature: 0`) di [app/llm/openai_compat.py](../../apps/api/app/llm/openai_compat.py), dengan pustaka standar Python (tanpa dependensi baru). Provider lain yang kompatibel cukup diganti lewat setelan.
2. **Setelan:** `BASE_URL`, `API_KEY` (nama yang sudah dipakai tim di `.env` root) atau `THESISTWIN_LLM_BASE_URL` / `THESISTWIN_LLM_API_KEY`, ditambah **`LLM_MODEL`** (atau `THESISTWIN_LLM_MODEL`). Tanpa ketiganya LLM mati dan aplikasi memakai ekstraksi judul bab saja.
3. **LLM hanya lapis kedua.** Ekstraksi judul bab selalu jalan lebih dulu; elemen LLM yang sama (tipe sama, kutipan sama atau saling memuat) tidak ditambahkan lagi.
4. **Hanya elemen dengan kutipan terverifikasi yang disimpan.** Kutipan LLM dicocokkan dengan halaman yang dirujuk ([verification.py](../../apps/api/app/domain/verification.py)); yang tidak ditemukan dibuang dan hanya jumlahnya dicatat di audit (`llm_extraction`). Elemen tersimpan bersumber `ai`, status `ai_suggested`, dan tetap harus dikonfirmasi mahasiswa.
5. **Konteks minimum** ([`llm_chunks`](../../apps/api/app/domain/structure.py)): teks dikirim mulai judul bab pertama (`body_start_headings`, sampul & lembar pengesahan memuat nama/NIM/pembimbing tidak dikirim), daftar isi dilewati, berhenti di judul daftar pustaka, dipecah per ≤ 30.000 karakter. NIM, telepon, dan email diredaksi sebelum dikirim. Semua batas ada di [config/extraction.yaml](../../apps/api/config/extraction.yaml).
6. **Gagal = jatuh ke judul bab.** Error jaringan, kunci, kuota, atau format tidak menggagalkan unggahan; audit mencatat `failed: true`. Pesan error tidak memuat isi respons provider.
7. **Test tidak pernah memanggil LLM sungguhan:** `tests/conftest.py` mematikan klien untuk semua test; test LLM memakai klien palsu.
8. **Penjelasan temuan (2026-11-29).** `POST /findings/{id}/explain` memakai adapter yang sama: LLM membaca temuan, kutipan bukti, dan utas memori topiknya (catatan mahasiswa/dosen, keputusan sebelumnya), semua diredaksi, lalu mengembalikan penjelasan singkat dan 1–3 pertanyaan. Keluaran yang bukan pertanyaan atau memuat kata vonis ([guardrails.py](../../apps/api/app/domain/guardrails.py)) ditolak. Hasil disimpan di utas sebagai catatan berlabel AI dan hanya dibuat atas permintaan mahasiswa.

## Konsekuensi

- Proposal dengan judul bab tidak baku tetap bisa terbaca, dengan biaya token per unggahan (sekitar 18.000 karakter untuk proposal 16 halaman, 53.000 karakter untuk 41 halaman).
- Provider hilir tidak dapat dipilih dari aplikasi; lihat butir terbuka soal kebijakan data.
- Nama orang di isi proposal (mis. nama sekolah atau responden yang disebut di Bab III) **tidak** diredaksi otomatis; hanya NIM, telepon, email.
- Akurasi baru diukur pada 3 proposal **sintetis** ([laporan](../reports/2026-11-29-eval-ekstraksi-llm.md)): F1 0,59 → 0,94. Target 80% di abstrak tetap hipotesis sampai gold set proposal nyata berizin dan protokol di [baseline-audit](../feedback/baseline-audit.md) dijalankan.
- Gateway di belakang Cloudflare menolak User-Agent bawaan Python; adapter mengirim `ThesisTwin/0.1`.

## Terbuka (harus dijawab sebelum memproses proposal asli peserta)

- [x] **Kunci API valid** (diganti 2026-11-29; kunci pertama ditolak gateway).
- [x] **Model:** `deepseek-v4-flash-0731` (`LLM_MODEL`). Harga per token belum dicatat; satu panggilan uji kecil tercatat USD 0,0000034.
- [~] **Kebijakan data tokenizer.id** (dibaca 2026-11-29 dari [Ketentuan Layanan](https://tokenizer.id/ketentuan) §9 dan halaman depan):
  - Gateway **tidak menyimpan isi prompt maupun respons**; hanya mencatat data teknis (model, jumlah token, biaya, waktu, status). Menyatakan tunduk pada UU No. 27/2022 (PDP).
  - Permintaan **diteruskan ke "penyedia termurah yang tersedia saat itu"**; penyedia pihak ketiga "tunduk pada kebijakan privasinya masing-masing". **Penyedia hilir per permintaan tidak diketahui**, sehingga retensi dan pemakaian untuk pelatihan di sisi penyedia tidak bisa dipastikan.
  - Tindakan: teks persetujuan unggah kini menyebut pengiriman ke penyedia pihak ketiga. Untuk pilot dengan proposal peserta, tim perlu memilih: menerima risiko ini dengan persetujuan eksplisit, meminta Tokenizer mengunci penyedia, atau memakai provider langsung dengan perjanjian data.
- [ ] Anggaran token per bulan dan batas per unggahan.
