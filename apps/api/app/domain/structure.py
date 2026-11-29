"""Ekstraksi elemen penelitian dari **struktur bab** proposal (tanpa LLM).

Proposal skripsi di Indonesia umumnya mengikuti struktur baku: BAB I (Rumusan Masalah, Tujuan),
BAB III (Desain, Variabel, Populasi/Data, Instrumen, Analisis). Elemen diambil dari isi bagian
dengan judul tersebut; kutipannya selalu salinan persis teks halaman, sehingga lolos verifikasi
secara jujur. Hasilnya tetap **saran** yang harus dikonfirmasi mahasiswa.

Kosakata judul bab adalah data (config/extraction.yaml, skema `Extraction`). Bagian yang judulnya
belum terdaftar tidak akan terdeteksi; tambahkan judulnya di config atau isi manual.
"""

import re
from dataclasses import dataclass

from app.domain.ontology import Extraction, SectionVocab

# Mekanika pemotongan teks, bukan kosakata domain.
NUMBERED = re.compile(r"(?:^|(?<=\s))(\d{1,2})[.)]\s+(?=[A-Z])")
SENTENCE_END = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9“\"(])")
NEXT_HEADING = re.compile(r"(?<=\s)(?:\d+(?:\.\d+)+\.?\s+[A-Z]|BAB\s+[IVX]+\b)")
CAPTION = re.compile(r"(Tabel|Gambar|Table|Figure)\s*$")
LIST_MARK_END = re.compile(r"\d{1,2}[.)]\s*$")


@dataclass(frozen=True)
class Extracted:
    type: str
    content: str
    quote: str  # bagian kutipan yang berada di halaman `page` (verifikasi per halaman)
    page: int


def _any_word(words: list[str]) -> re.Pattern[str] | None:
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")\b") if words else None


def _document(
    pages: dict[int, str], skip: re.Pattern[str] | None
) -> tuple[str, list[tuple[int, int, int]]]:
    """Gabungkan halaman; kembalikan teks dan rentang (awal, akhir, halaman). Halaman daftar isi
    dikosongkan agar judul di daftar isi tidak dianggap bagian."""
    text, spans = "", []
    for n in sorted(pages):
        body = "" if skip and skip.search(pages[n]) else pages[n]
        start = len(text)
        text += body + "\n"
        spans.append((start, start + len(body), n))
    return text, spans


def _page_at(spans: list[tuple[int, int, int]], pos: int) -> tuple[int, int]:
    for start, end, n in spans:
        if start <= pos <= end:
            return n, end
    return spans[-1][2], spans[-1][1]


def _section(text: str, vocab: SectionVocab) -> tuple[int, int] | None:
    """Judul harus bernomor ("3.2.2 Variabel Penelitian") atau di awal baris/bagian (DOCX),
    bukan sel tabel di tengah teks. Judul induk yang isinya langsung subjudul dilewati.
    Judul `standalone` hanya sah bila berdiri sendiri di barisnya ("1.3 Tujuan", bukan
    "2.1 Tujuan Pembelajaran")."""
    headings = [(h, r"\b") for h in vocab.headings]
    headings += [(h, r"[ \t]*(?=\n|$)") for h in vocab.standalone_headings]
    for word, tail in headings:
        name = rf"(?:{re.escape(word)}|{re.escape(word.upper())}){tail}"
        pattern = rf"(?:(?<=\s)\d+(?:\.\d+)*\.?\s+{name}|(?:^|(?<=\n))\s*{name})"
        for m in re.finditer(pattern, text):
            end = len(text)
            for nxt in NEXT_HEADING.finditer(text, m.end()):
                if not CAPTION.search(text[max(0, nxt.start() - 8) : nxt.start()]):
                    end = nxt.start()
                    break
            start = _skip_heading_rest(text, m.end())
            if len(text[start:end].strip()) >= 40:
                return start, min(end, start + 4000)
    return None


def _skip_heading_rest(text: str, pos: int) -> int:
    """"3.2 Objek Kajian dan Perangkat Komputasi⏎": judul terdaftar hanya awal baris judul.
    Sisa baris pendek tanpa tanda kalimat dilewati agar tidak ikut jadi isi. Judul dan isi yang
    menyatu dalam satu baris (tanpa ganti baris) tidak diubah."""
    nl = text.find("\n", pos)
    rest = text[pos:nl] if nl != -1 else ""
    if nl != -1 and len(rest) <= 80 and not re.search(r"[.:?!]", rest):
        return nl + 1
    return pos


def _items(body: str) -> list[tuple[int, int]]:
    """Rentang item daftar bernomor 1., 2., ... (harus dimulai dari 1)."""
    marks = [m for m in NUMBERED.finditer(body)]
    seq, expected = [], 1
    for m in marks:
        if int(m.group(1)) == expected:
            seq.append(m)
            expected += 1
    # Satu item pun dihitung bila bagian dibuka dengan "1." (mis. satu tujuan penelitian);
    # "1." di tengah prosa tidak.
    if not seq or (len(seq) == 1 and body[: seq[0].start()].strip()):
        return []
    return [
        (m.end(), seq[i + 1].start() if i + 1 < len(seq) else len(body)) for i, m in enumerate(seq)
    ]


def _sentences(body: str) -> list[tuple[int, int]]:
    out, pos = [], 0
    for m in SENTENCE_END.finditer(body):
        out.append((pos, m.start()))
        pos = m.end()
    out.append((pos, len(body)))
    return [(a, b) for a, b in out if body[a:b].strip()]


def _clip(text: str, max_chars: int) -> str:
    text = " ".join(text.split()).strip(" ;,")
    return text if len(text) <= max_chars else text[: max_chars - 1].rstrip() + "…"


def _pick(type_: str, body: str, vocab: Extraction) -> list[tuple[int, int]]:
    if type_ == "research_question":
        items = _items(body)
        if items:  # potong tiap item sampai tanda tanya pertama
            return [
                (a, a + body[a:b].index("?") + 1) if "?" in body[a:b] else (a, b) for a, b in items
            ]
        return [s for s in _sentences(body) if body[s[0] : s[1]].rstrip().endswith("?")][:5]
    if type_ in {"objective", "claim"}:
        items = _items(body)
        if items:
            return [(a, a + (_sentences(body[a:b]) or [(0, b - a)])[0][1]) for a, b in items][:6]
        return _sentences(body)[:1]
    if type_ == "variable":
        defining = _any_word(vocab.defining_words)
        picked, seen = [], set()
        for a, b in _sentences(body):
            s = body[a:b].lower()
            kind = next((k for k in vocab.variable_kinds if f"variabel {k}" in s), None)
            if kind and kind not in seen and defining and defining.search(s):
                seen.add(kind)
                picked.append((a, b))
        return picked or _sentences(body)[:1]
    # Metode, populasi, instrumen, analisis: satu elemen per item bila bagian berupa daftar
    # bernomor (mis. tahapan prosedur), selain itu kalimat pembukanya. Kalimat pembuka sebelum
    # daftar ikut diambil bila berupa pernyataan, bukan pengantar daftar ("... berikut:").
    items = _items(body)
    if not items:
        return _sentences(body)[:1]
    head = LIST_MARK_END.sub("", body[: items[0][0]])  # teks sebelum "1." item pertama
    intro = [s for s in _sentences(head)[:1] if not head[s[0] : s[1]].rstrip().endswith(":")]
    firsts = [(a, a + (_sentences(body[a:b]) or [(0, b - a)])[0][1]) for a, b in items]
    return (intro + firsts)[:6]


def extract_by_structure(pages: dict[int, str], vocab: Extraction) -> list[Extracted]:
    text, spans = _document(pages, _any_word(vocab.skip_pages))
    out: list[Extracted] = []
    for section in vocab.sections:
        found = _section(text, section)
        if not found:
            continue
        start, end = found
        body = text[start:end]
        for a, b in _pick(section.type, body, vocab):
            raw = body[a:b].strip()
            if len(raw) < 12:
                continue
            abs_a = start + a + (len(body[a:b]) - len(body[a:b].lstrip()))
            page, page_end = _page_at(spans, abs_a)
            quote = text[abs_a : min(abs_a + len(raw), page_end)]
            clip = vocab.max_chars
            out.append(Extracted(section.type, _clip(raw, clip), _clip(quote, clip), page))
    return out


def _heading_pattern(headings: list[str]) -> re.Pattern[str] | None:
    """Judul KAPITAL cukup khas untuk dicocokkan di mana pun (PDF sering menyatukan baris);
    judul Title Case hanya bila berdiri sendiri di barisnya, agar penyebutan di kalimat lolos."""
    parts = [
        rf"\b{re.escape(h)}\b" if h.isupper() else rf"(?:^|(?<=\n))\s*{re.escape(h)}[ \t]*(?=\n|$)"
        for h in headings
    ]
    return re.compile("|".join(parts)) if parts else None


def llm_chunks(pages: dict[int, str], vocab: Extraction) -> list[dict[int, str]]:
    """Halaman yang boleh dikirim ke LLM, dipecah per kelompok <= `llm_chunk_chars`.

    Konteks minimum (AGENTS.md §3.6): sampul, lembar pengesahan, dan abstrak sebelum judul bab
    pertama tidak dikirim (memuat nama, NIM, pembimbing); daftar isi dilewati; teks mulai judul
    daftar pustaka tidak dikirim. Tanpa judul bab yang dikenali, semua halaman dianggap isi.
    """
    skip = _any_word(vocab.skip_pages)
    refs = _heading_pattern(vocab.references_headings)
    body_start = _any_word(vocab.body_start_headings)
    ordered = [n for n in sorted(pages) if not (skip and skip.search(pages[n]))]
    first = next((n for n in ordered if body_start and body_start.search(pages[n])), None)
    chunks: list[dict[int, str]] = [{}]
    size = 0
    for n in ordered:
        if first is not None and n < first:
            continue
        text = pages[n]
        cut = refs.search(text) if refs else None
        if cut:
            text = text[: cut.start()]
        if len(text.strip()) >= 20:  # sisa berupa nomor halaman saja tidak dikirim
            if size + len(text) > vocab.llm_chunk_chars and chunks[-1]:
                chunks.append({})
                size = 0
            chunks[-1][n] = text
            size += len(text)
        if cut:
            break
    return [c for c in chunks if c]


@dataclass(frozen=True)
class PageNotes:
    """Halaman yang belum bisa dibaca andal: tanpa teks (pindaian/gambar) dan padat rumus."""

    no_text: list[int]
    math_heavy: list[int]


def page_notes(pages: dict[int, str], vocab: Extraction) -> PageNotes:
    symbols = set(vocab.math_symbols)
    no_text, math_heavy = [], []
    for n in sorted(pages):
        compact = "".join(pages[n].split())
        if len(compact) < vocab.min_page_chars:
            no_text.append(n)
            continue
        math = sum(1 for ch in compact if ch in symbols)
        if math / len(compact) > vocab.math_ratio:
            math_heavy.append(n)
    return PageNotes(no_text, math_heavy)
