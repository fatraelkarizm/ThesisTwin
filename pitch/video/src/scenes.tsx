import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Heading, Kicker, Paper, Screen, useEnter } from "./parts";
import { C, SERIF } from "./theme";

const pad = { position: "absolute" as const, left: 160, right: 160, top: 120 };

/** 1. Rantai skripsi yang putus saat satu bagian diubah. */
export function Hook() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const chain = ["Rumusan masalah", "Tujuan", "Metode", "Analisis"];
  const broken = frame > 6.5 * fps;
  return (
    <Paper>
      <div style={pad}>
        <Kicker>Masalahnya</Kicker>
        <Heading>Skripsi bukan satu dokumen.</Heading>
        <Heading delay={1.2} size={56}>
          <span style={{ color: C.muted }}>Ia rantai keputusan yang saling bergantung.</span>
        </Heading>
        <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 90 }}>
          {chain.map((c, i) => (
            <ChainBox key={c} label={c} index={i} last={i === chain.length - 1} broken={broken} />
          ))}
        </div>
      </div>
    </Paper>
  );
}

function ChainBox({ label: c, index: i, last, broken }: { label: string; index: number; last: boolean; broken: boolean }) {
  const enter = useEnter(2 + i * 0.4);
  const hit = broken && i === 0;
  const affected = broken && i > 0;
  return (
              <div style={{ display: "flex", alignItems: "center", gap: 18, ...enter }}>
                <div
                  style={{
                    padding: "26px 34px",
                    borderRadius: 12,
                    fontSize: 32,
                    fontWeight: 600,
                    background: hit ? C.warnSoft : C.surface,
                    border: `3px ${affected ? "dashed" : "solid"} ${hit || affected ? C.warn : C.line}`,
                    color: hit || affected ? C.warn : C.ink,
                  }}
                >
                  {c}
                  {hit ? <div style={{ fontSize: 20, fontWeight: 500 }}>diubah</div> : null}
                  {affected ? <div style={{ fontSize: 20, fontWeight: 500 }}>tidak nyambung?</div> : null}
                </div>
                {last ? null : (
                  <span style={{ fontSize: 40, color: broken ? C.warn : C.muted }}>{broken ? "⇢" : "→"}</span>
                )}
              </div>
  );
}

function Stat({ value, label, source, delay }: { value: string; label: string; source: string; delay: number }) {
  return (
    <div
      style={{
        ...useEnter(delay),
        flex: 1,
        background: C.surface,
        border: `1px solid ${C.line}`,
        borderRadius: 14,
        padding: "34px 36px",
      }}
    >
      <div style={{ fontFamily: SERIF, fontSize: 76, fontWeight: 600, color: C.warn }}>{value}</div>
      <div style={{ fontSize: 30, marginTop: 8, lineHeight: 1.3 }}>{label}</div>
      <div style={{ fontSize: 20, marginTop: 18, color: C.muted }}>{source}</div>
    </div>
  );
}

/** 2. Bukti masalah (angka dari abstrak & studi yang dikutip README). */
export function Problem() {
  return (
    <Paper>
      <div style={pad}>
        <Kicker>Yang kami temukan</Kicker>
        <Heading size={60}>Mahasiswa tersesat, dosen membaca ulang.</Heading>
        <div style={{ display: "flex", gap: 28, marginTop: 60 }}>
          <Stat
            value="7–14 hari"
            label="menunggu feedback untuk satu putaran revisi"
            source="Wawancara tim: 7 mahasiswa tingkat akhir, 1 dosen pembimbing"
            delay={0.6}
          />
          <Stat
            value="45,1%"
            label="dosen: mahasiswa sulit mengaitkan Bab 1 sampai 4"
            source="Rangkuti dkk. (2013), 113 dosen pembimbing"
            delay={1.6}
          />
          <Stat
            value="Jarang"
            label="draf revisi menyebut apa yang berubah"
            source="Dosen pembimbing yang kami wawancarai"
            delay={8}
          />
        </div>
      </div>
    </Paper>
  );
}

/** 3. Solusi: posisi produk dan empat pertanyaan yang dijawab. */
export function Solution() {
  const qs = ["Di mana aku sekarang?", "Apa yang tidak konsisten?", "Apa dampaknya kalau kuubah?", "Apa langkah berikutnya?"];
  return (
    <Paper>
      <div style={pad}>
        <Kicker>Solusi kami</Kicker>
        <Heading size={96}>
          Thesis<span style={{ color: C.brand }}>Twin</span>
        </Heading>
        <Heading delay={1} size={46}>
          <span style={{ color: C.muted }}>ThesisTwin tidak menulis skripsimu. Ia menjaga kamu tidak tersesat.</span>
        </Heading>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginTop: 56 }}>
          {qs.map((q, i) => (
            <Question key={q} text={q} delay={4 + i * 0.5} />
          ))}
        </div>
      </div>
    </Paper>
  );
}

function Question({ text: q, delay }: { text: string; delay: number }) {
  return (
            <div
              style={{
                ...useEnter(delay),
                fontSize: 34,
                fontWeight: 500,
                padding: "22px 28px",
                borderLeft: `5px solid ${C.brand}`,
                background: C.surface,
                borderRadius: 8,
              }}
            >
              {q}
            </div>
  );
}

export function ProposalDemo() {
  return (
    <Screen
      src="shots/01-proposal.png"
      title="1 · Isi proposal terbaca"
      origin="40% 70%"
      highlights={[
        { x: 272, y: 333, w: 1600, h: 76, at: 1, label: "7 jenis elemen terbaca, semua kutipan cocok dengan sumber" },
        { x: 297, y: 520, w: 799, h: 80, at: 7.5, label: "R1–R2 dipasangkan dengan T1–T2", labelSide: "below" },
      ]}
    />
  );
}

export function FindingsDemo() {
  return (
    <Screen
      src="shots/03-temuan.png"
      title="2 · Temuan berupa pertanyaan + memori"
      origin="40% 60%"
      highlights={[
        { x: 289, y: 212, w: 1130, h: 22, at: 0.8, label: "Pertanyaan, bukan vonis" },
        { x: 289, y: 245, w: 520, h: 26, at: 3.5, label: "Bukti halaman", labelSide: "below" },
        { x: 302, y: 506, w: 1540, h: 224, at: 7.5, label: "AI membaca riwayat (berlabel AI)" },
      ]}
    />
  );
}

export function SimulateDemo() {
  return (
    <Screen
      src="shots/02-simulasi.png"
      title="3 · Simulasi “kalau ini diubah?”"
      origin="45% 30%"
      highlights={[
        { x: 297, y: 157, w: 1215, h: 288, at: 2.5, label: "Bagian yang ikut perlu dicek" },
        { x: 1553, y: 71, w: 320, h: 470, at: 6 },
      ]}
    />
  );
}

export function FeedbackDemo() {
  return (
    <Screen
      src="shots/04-versi.png"
      title="4 · Feedback dosen dilacak lintas versi"
      origin="50% 75%"
      highlights={[
        { x: 272, y: 462, w: 1600, h: 344, at: 1, label: "Feedback WhatsApp, dipasangkan ke bagian proposal" },
        { x: 285, y: 528, w: 156, h: 24, at: 6.5, label: "Bagian ini sudah berubah di v2", labelSide: "right" },
      ]}
    />
  );
}

export function BriefDemo() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const second = frame > 6 * fps;
  return second ? (
    <Screen
      src="shots/05-dosen.png"
      title="5 · Halaman dosen, tanpa akun"
      origin="50% 50%"
      highlights={[{ x: 601, y: 413, w: 704, h: 157, at: 6.6, label: "Pertanyaan latihan sidang, dinilai dosen" }]}
    />
  ) : (
    <Screen
      src="shots/06-dosen-perubahan.png"
      title="5 · Halaman dosen, tanpa akun"
      origin="50% 40%"
      highlights={[
        { x: 600, y: 30, w: 705, h: 150, at: 0.8, label: "Apa yang berubah", labelSide: "right" },
        { x: 600, y: 560, w: 705, h: 268, at: 3, label: "Komentar dosen yang ditindaklanjuti" },
      ]}
    />
  );
}

function Row({ k, a, b, delay, win }: { k: string; a: string; b: string; delay: number; win?: boolean }) {
  return (
    <div
      style={{
        ...useEnter(delay),
        display: "grid",
        gridTemplateColumns: "1.3fr 1fr 1fr",
        fontSize: 32,
        padding: "20px 28px",
        borderBottom: `1px solid ${C.line}`,
        background: win ? C.brandSoft : C.surface,
      }}
    >
      <span>{k}</span>
      <span style={{ fontWeight: 600, color: win ? C.brand : C.ink }}>{a}</span>
      <span style={{ color: C.muted }}>{b}</span>
    </div>
  );
}

/** 4. Kenapa bukan chatbot: benchmark kesalahan tanam (docs/reports/2026-11-29-benchmark-kesalahan-tanam.md). */
export function Compare() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const lock = interpolate(frame, [8 * fps, 9 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <Paper>
      <div style={{ ...pad, top: 90 }}>
        <Kicker>Kenapa tidak pakai chatbot saja?</Kicker>
        <Heading size={54}>11 proposal simulasi, 9 jenis kesalahan ditanam, tiap sistem dijalankan 3 kali</Heading>
        <div style={{ marginTop: 40, borderRadius: 14, overflow: "hidden", border: `1px solid ${C.line}` }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1.3fr 1fr 1fr",
              fontSize: 26,
              fontWeight: 600,
              padding: "16px 28px",
              background: C.paper,
              color: C.muted,
            }}
          >
            <span />
            <span>ThesisTwin</span>
            <span>Chatbot “review konsistensi”</span>
          </div>
          <Row k="Kesalahan tanam ditemukan" a="100%" b="100%" delay={0.8} />
          <Row k="Bukti halaman valid" a="100%" b="100%" delay={1.6} />
          <Row k="Hasil sama di 3 putaran" a="11 dari 11" b="7 dari 11" delay={4} win />
          <Row k="Data ke luar tanpa izin" a="Tidak ada" b="Selalu" delay={6.5} win />
        </div>
        <div style={{ opacity: lock, marginTop: 26, fontSize: 22, color: C.muted }}>
          Data simulasi; set disusun tim sehingga memihak aturan kami. Klaim kami: konsisten dan privat, bukan lebih
          pintar.
        </div>
      </div>
    </Paper>
  );
}

export function Closing() {
  return (
    <Paper>
      <div style={{ ...pad, top: 230, textAlign: "center", left: 0, right: 0 }}>
        <Heading size={110}>
          Thesis<span style={{ color: C.brand }}>Twin</span>
        </Heading>
        <Heading delay={0.8} size={44}>
          <span style={{ color: C.muted }}>Mahasiswa tidak tersesat. Dosen tidak membaca ulang dari awal.</span>
        </Heading>
        <div style={{ ...useEnter(2), marginTop: 50, fontSize: 26, color: C.muted }}>
          Tim Reuni Kejauhan · STACK 2026 · Case 1: Smarter Campus and Learning
        </div>
      </div>
    </Paper>
  );
}
