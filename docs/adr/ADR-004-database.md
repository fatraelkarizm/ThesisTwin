# ADR-004 — Database: SQLite sekarang, PostgreSQL + pgvector sebelum pilot

- **Status:** Diusulkan (2026-11-29). Perlu persetujuan tim karena menyimpang dari abstrak.
- **Langkah:** [build-steps](../build-steps.md) 0.2

## Konteks

[Abstrak](../source/02-abstract.md) §6 menjanjikan **PostgreSQL dan pgvector untuk retrieval panduan**. Keputusan tim 2026-11-24 ([technical-design](../technical-design.md) §3) memakai **SQLite dulu** supaya pengembangan cepat. Penyimpangan ini belum pernah ditulis sebagai ADR.

Kondisi kode saat ini:
- Semua akses lewat SQLAlchemy 2 (sync); URL dari `THESISTWIN_DATABASE_URL`.
- Kode khusus SQLite hanya tiga: `PRAGMA foreign_keys` di [session.py](../../apps/api/app/db/session.py) (dilewati otomatis di dialek lain), penghapusan eksplisit yang tidak bergantung pada cascade FK, dan normalisasi zona waktu karena SQLite membuang `tzinfo`. Ketiganya aman di PostgreSQL.
- Migrasi: `create_all` + penambahan kolom nullable otomatis. Ini **tidak cukup** untuk PostgreSQL produksi (ubah tipe, hapus kolom, data lama).
- **Retrieval belum ada sama sekali.** Aturan memakai kata kunci dan pencocokan kata dasar ([linking.py](../../apps/api/app/domain/linking.py)), bukan pencarian vektor.

## Keputusan yang diusulkan

1. **Semifinal (30 Nov) dan demo Final:** tetap SQLite. Satu file, tanpa server, cukup untuk satu pengguna demo.
2. **Sebelum pilot (10 mahasiswa + 3 dosen):** pindah ke PostgreSQL dengan Alembic sebagai satu-satunya jalur migrasi; skema awal dibangkitkan dari model yang ada.
3. **pgvector hanya bila retrieval panduan dibangun.** Panduan prodi (langkah 0.5) belum tersedia, jadi belum ada yang perlu di-embed. Saat panduan tersedia: tabel `guideline_chunks(id, source, page, text, embedding vector)`; hasil retrieval hanya menjadi **rujukan landasan** temuan, tidak memutuskan alignment (AGENTS.md §3.2).

## Konsekuensi

- Pitch dan README harus menyebut terus terang: "SQLite selama pengembangan; PostgreSQL + pgvector direncanakan sebelum pilot", bukan seolah sudah memakai pgvector.
- Tanpa akses multi-pengguna serentak, SQLite bisa terkunci saat pekerjaan LLM latar belakang menulis bersamaan dengan request; untuk demo satu pengguna ini belum jadi masalah.

## Terbuka

- [ ] Tim menyetujui penyimpangan dari abstrak untuk Semifinal.
- [ ] Tempat hosting PostgreSQL untuk pilot (kampus atau layanan terkelola) dan kebijakan cadangan.
- [ ] Uji migrasi: muat data SQLite lama ke PostgreSQL dan jalankan seluruh test terhadapnya.
