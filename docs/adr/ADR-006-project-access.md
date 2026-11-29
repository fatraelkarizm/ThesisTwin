# ADR-006 — Kunci akses proyek (sebelum ada akun mahasiswa)

- **Status:** Diterima untuk demo (2026-11-29). Ditinjau ulang sebelum pilot.

## Konteks

Belum ada akun mahasiswa. Sebelumnya siapa pun yang mengetahui ID proyek, versi, atau temuan bisa membaca dan mengubah data lewat API. Dosen sudah memakai tautan bertoken tanpa akun (abstrak §2, AGENTS.md §3.9).

## Keputusan

- Saat proyek dibuat, API mengembalikan `access_token` acak **satu kali**; server hanya menyimpan SHA-256-nya (`projects.access_hash`).
- Router proyek dan review memeriksa header `X-Project-Token` lewat dependency `project_access` ([deps.py](../../apps/api/app/api/deps.py), [access.py](../../apps/api/app/services/access.py)). ID di path (proyek, versi, temuan, pertanyaan) dipetakan ke proyeknya; kunci tidak cocok → 403.
- Browser menyimpan kunci per proyek di `localStorage` dan mengirim semuanya (dipisah koma) di tiap permintaan.
- Tautan dosen (`/share/{token}`) tidak berubah.

## Konsekuensi dan batasan

- **Proyek lama tanpa kunci tetap terbuka** agar data yang sudah ada tidak terkunci. Untuk pilot, proyek lama harus dihapus atau diberi kunci.
- Kunci hilang bila penyimpanan browser dihapus atau pindah perangkat; belum ada pemulihan. Ini salah satu alasan akun mahasiswa diperlukan sebelum pilot.
- Siapa pun yang memegang kunci bisa mengakses proyeknya; kunci tidak boleh dibagikan di luar perangkat mahasiswa.
