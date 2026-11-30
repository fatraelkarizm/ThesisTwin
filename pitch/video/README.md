# Video pitch ThesisTwin (Remotion)

Video 2 menit untuk 2 pembicara: masalah → solusi → demo fitur → kenapa bukan chatbot → penutup. Skrip dan pembagian pembicara: [SKRIP.md](SKRIP.md).

Bukan bagian aplikasi; dependensinya terpisah dari `apps/`.

```bash
cd pitch/video
npm install
npm run studio   # pratinjau & sunting interaktif di browser
npm run render   # out/thesistwin-pitch.mp4 (1920x1080, 30 fps, 120 dtk)
```

- **Teks, nama pembicara, timing:** `src/script.ts`.
- **Adegan & sorotan:** `src/scenes.tsx` (koordinat sorotan = piksel tangkapan layar 1920×893).
- **Tangkapan layar:** `public/shots/`, diambil dari aplikasi yang berjalan dengan proyek **data simulasi**. Untuk membuat ulang data itu (API harus jalan di :8000, LLM opsional):

  ```bash
  cd apps/api && .venv/Scripts/python.exe ../../pitch/video/seed_demo.py "$(pwd)"
  ```

  Skrip mencetak id proyek, kunci akses, dan token tautan dosen; ambil ulang tangkapan layar dari halaman `/proyek`, `/temuan` (v1), `/versi`, `/dosen/<token>`, dan `/upload?baru=1`.
- `out/` tidak di-commit (file video besar).
