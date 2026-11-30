// Skrip & timeline video pitch. Ubah teks atau nama pembicara di sini; animasi mengikuti.
// Total 120 detik. Kecepatan baca ±2,4 kata/detik; tiap baris sudah dihitung muat di slotnya.

export const FPS = 30;
// Rekaman suara (opsional): taruh file di public/, mis. "voice.mp3", lalu isi namanya di sini dan
// render ulang. null = video tanpa suara (subtitle saja, untuk dibacakan langsung saat presentasi).
export const VOICE_FILE: string | null = null;
export const DURATION_S = 120;

export type Speaker = "A" | "B";
export const SPEAKERS: Record<Speaker, string> = {
  A: "Pembicara A",
  B: "Pembicara B",
};

export interface Line {
  from: number; // detik
  to: number;
  speaker: Speaker;
  text: string;
}

export const LINES: Line[] = [
  // 1. Masalah
  { from: 0, to: 6, speaker: "A", text: "Skripsi bukan satu dokumen. Rumusan masalah, tujuan, metode, dan analisis saling bergantung." },
  { from: 6, to: 12, speaker: "A", text: "Ubah satu bagian, bagian lain diam-diam ikut tidak nyambung." },
  { from: 12, to: 20, speaker: "B", text: "Dari wawancara kami, mahasiswa menunggu 7 sampai 14 hari untuk satu putaran revisi." },
  { from: 20, to: 27, speaker: "B", text: "Dan dosen harus membaca ulang dari awal, karena draf revisi jarang menyebut apa yang berubah." },
  // 2. Solusi
  { from: 27, to: 32, speaker: "A", text: "Ini ThesisTwin. ThesisTwin tidak menulis skripsimu." },
  { from: 32, to: 37, speaker: "A", text: "ThesisTwin menjaga supaya kamu tidak tersesat saat menyelesaikannya." },
  // 3. Demo
  { from: 37, to: 44, speaker: "B", text: "Unggah draf. ThesisTwin membaca rumusan masalah sampai analisis, lengkap dengan halaman sumbernya." },
  { from: 44, to: 52, speaker: "B", text: "Lalu memasangkan tiap rumusan masalah dengan tujuan yang menjawabnya." },
  { from: 52, to: 59, speaker: "A", text: "Aturan metodologi memunculkan temuan berupa pertanyaan, bukan vonis, dan selalu dengan bukti halaman." },
  { from: 59, to: 66, speaker: "A", text: "Keputusan dan catatanmu diingat di setiap versi, jadi AI tidak mengulang hal yang sudah kamu jawab." },
  { from: 66, to: 76, speaker: "B", text: "Mau mengubah rumusan masalah? Simulasi menunjukkan tujuan, desain, dan analisis mana yang ikut perlu dicek." },
  { from: 76, to: 82, speaker: "A", text: "Feedback dosen dari WhatsApp tinggal ditempel, lalu dipasangkan ke bagian proposal." },
  { from: 82, to: 88, speaker: "A", text: "Setelah revisi diunggah, kelihatan komentar mana yang bagiannya sudah berubah." },
  { from: 88, to: 99, speaker: "B", text: "Dosen menerima satu halaman tanpa perlu akun: apa yang berubah, komentar yang ditindaklanjuti, dan pertanyaan latihan sidang." },
  // 4. Kenapa bukan chatbot
  { from: 99, to: 106, speaker: "A", text: "Kenapa tidak pakai chatbot saja? Di sebelas proposal simulasi, keduanya menemukan semua kesalahan yang kami tanam." },
  { from: 106, to: 112, speaker: "A", text: "Bedanya, ThesisTwin memberi hasil yang sama setiap kali dijalankan, dan tanpa izinmu tidak ada teks yang keluar." },
  // 5. Penutup
  { from: 112, to: 120, speaker: "B", text: "ThesisTwin. Mahasiswa tidak tersesat, dosen tidak perlu membaca ulang dari awal." },
];

export const SCENES = {
  hook: [0, 12],
  problem: [12, 27],
  solution: [27, 37],
  proposal: [37, 52],
  findings: [52, 66],
  simulate: [66, 76],
  feedback: [76, 88],
  brief: [88, 99],
  compare: [99, 112],
  closing: [112, 120],
} as const satisfies Record<string, readonly [number, number]>;
