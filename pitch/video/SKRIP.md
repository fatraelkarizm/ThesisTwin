# Skrip video pitch ThesisTwin (2 pembicara, 2:00)

Video: `out/thesistwin-pitch.mp4` (1920×1080, 30 fps, tepat 120 detik). Subtitle di video mengikuti tabel ini persis, jadi kalian bisa **membacakannya langsung** saat video diputar, atau **merekam suara** lalu menempelkannya (lihat bagian akhir).

Semua tampilan aplikasi di video memakai **data simulasi** (proyek "Proposal Skripsi GeoGebra (simulasi)"), bukan proposal mahasiswa nyata.

| Waktu | Pembicara | Kalimat | Di layar |
|---|---|---|---|
| 0:00–0:06 | A | Skripsi bukan satu dokumen. Rumusan masalah, tujuan, metode, dan analisis saling bergantung. | Judul + rantai RM → Tujuan → Metode → Analisis |
| 0:06–0:12 | A | Ubah satu bagian, bagian lain diam-diam ikut tidak nyambung. | Rantai putus: RM "diubah", sisanya "tidak nyambung?" |
| 0:12–0:20 | B | Dari wawancara kami, mahasiswa menunggu 7 sampai 14 hari untuk satu putaran revisi. | Kartu "7–14 hari" (wawancara 7 mahasiswa, 1 dosen) dan "45,1%" (Rangkuti dkk., 2013) |
| 0:20–0:27 | B | Dan dosen harus membaca ulang dari awal, karena draf revisi jarang menyebut apa yang berubah. | Kartu "Jarang" |
| 0:27–0:32 | A | Ini ThesisTwin. ThesisTwin tidak menulis skripsimu. | Nama produk |
| 0:32–0:37 | A | ThesisTwin menjaga supaya kamu tidak tersesat saat menyelesaikannya. | Empat pertanyaan yang dijawab ThesisTwin |
| 0:37–0:44 | B | Unggah draf. ThesisTwin membaca rumusan masalah sampai analisis, lengkap dengan halaman sumbernya. | Demo 1: Isi Proposal, sorotan 7/7 elemen & kutipan cocok |
| 0:44–0:52 | B | Lalu memasangkan tiap rumusan masalah dengan tujuan yang menjawabnya. | Sorotan R1–R2 ↔ T1–T2 di peta |
| 0:52–0:59 | A | Aturan metodologi memunculkan temuan berupa pertanyaan, bukan vonis, dan selalu dengan bukti halaman. | Demo 2: temuan desain kausal, sorotan pertanyaan & bukti halaman |
| 0:59–1:06 | A | Keputusan dan catatanmu diingat di setiap versi, jadi AI tidak mengulang hal yang sudah kamu jawab. | Utas: penjelasan AI (berlabel) + catatan mahasiswa |
| 1:06–1:16 | B | Mau mengubah rumusan masalah? Simulasi menunjukkan tujuan, desain, dan analisis mana yang ikut perlu dicek. | Demo 3: simulasi "Kalau ini diubah?" |
| 1:16–1:22 | A | Feedback dosen dari WhatsApp tinggal ditempel, lalu dipasangkan ke bagian proposal. | Demo 4: komentar dosen dari chat |
| 1:22–1:28 | A | Setelah revisi diunggah, kelihatan komentar mana yang bagiannya sudah berubah. | Sorotan "Bagian ini sudah berubah di v2" |
| 1:28–1:39 | B | Dosen menerima satu halaman tanpa perlu akun: apa yang berubah, komentar yang ditindaklanjuti, dan pertanyaan latihan sidang. | Demo 5: halaman dosen (perubahan → komentar → pertanyaan penguji) |
| 1:39–1:46 | A | Kenapa tidak pakai chatbot saja? Di sebelas proposal simulasi, keduanya menemukan semua kesalahan yang kami tanam. | Tabel benchmark |
| 1:46–1:52 | A | Bedanya, ThesisTwin memberi hasil yang sama setiap kali dijalankan, dan tanpa izinmu tidak ada teks yang keluar. | Sorotan "11 dari 11 vs 7 dari 11" dan "Tidak ada vs Selalu" |
| 1:52–2:00 | B | ThesisTwin. Mahasiswa tidak tersesat, dosen tidak perlu membaca ulang dari awal. | Penutup + nama tim |

Pembagian: **A** membuka masalah, solusi, temuan & feedback, dan perbandingan; **B** memberi bukti masalah, demo baca proposal, simulasi, halaman dosen, dan menutup. Ganti label "Pembicara A/B" dengan nama kalian di `src/script.ts` (konstanta `SPEAKERS`).

## Dasar setiap klaim

- 7–14 hari, draf revisi jarang menyebut perubahan: wawancara tim (abstrak, [docs/source/02-abstract.md](../../docs/source/02-abstract.md)).
- 45,1%: Rangkuti dkk. (2013), 113 dosen pembimbing (README §2).
- Benchmark: [docs/reports/2026-11-29-benchmark-kesalahan-tanam.md](../../docs/reports/2026-11-29-benchmark-kesalahan-tanam.md). Data simulasi dan memihak aturan kami; karena itu klaimnya **konsisten dan privat**, bukan lebih pintar. Catatan kecil ini juga tampil di video.
- "Tanpa izinmu tidak ada teks yang keluar": proyek baru default mode lokal (ADR-003, commit `f1899e3`).

## Tips membaca

- Tempo ±2,4 kata per detik; setiap baris sudah muat di slotnya. Jeda singkat antar-pembicara sudah ada di timeline.
- Kalau membacakan langsung, latih 2–3 kali bersama video; pegang ritme subtitle, jangan mendahului.
- Kata yang ditekankan: "bukan satu dokumen", "pertanyaan, bukan vonis", "tanpa akun", "hasil yang sama setiap kali".

## Menempelkan rekaman suara

1. Rekam satu file audio 2 menit mengikuti tabel (mis. dengan OBS/Audacity), simpan sebagai `public/voice.mp3`.
2. Di `src/script.ts`, ubah `VOICE_FILE` menjadi `"voice.mp3"`.
3. `npm run render` → `out/thesistwin-pitch.mp4` baru dengan suara.
