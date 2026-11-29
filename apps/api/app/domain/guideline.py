"""Cari rujukan di panduan prodi untuk satu temuan: halaman + potongan teks. Murni, tanpa LLM.

Pencarian kata kunci (istilah `guideline_terms` aturan), bukan pencarian makna; ADR-004 mencatat
pgvector sebagai langkah berikutnya. Rujukan hanya memperkuat landasan temuan, tidak memutuskan.
"""

import re
from dataclasses import dataclass

TOC = re.compile(r"\bDAFTAR (ISI|TABEL|GAMBAR|LAMPIRAN)\b")


@dataclass(frozen=True)
class GuidelineRef:
    page: int
    snippet: str


def _pattern(term: str) -> re.Pattern[str]:
    words = [re.escape(w) for w in term.split()]
    return re.compile(r"\b" + r"\W+".join(words) + r"\b", re.IGNORECASE)


def find_refs(
    pages: dict[int, str], terms: list[str], max_refs: int = 2, width: int = 90
) -> list[GuidelineRef]:
    """Halaman pertama per istilah (urutan istilah = prioritas), tanpa halaman ganda."""
    refs: list[GuidelineRef] = []
    seen: set[int] = set()
    for term in terms:
        pattern = _pattern(term)
        for n in sorted(pages):
            text = pages[n]
            if n in seen or TOC.search(text):
                continue
            m = pattern.search(text)
            if not m:
                continue
            start, end = max(0, m.start() - width), min(len(text), m.end() + width)
            snippet = " ".join(text[start:end].split())
            snippet = ("…" if start else "") + snippet + ("…" if end < len(text) else "")
            refs.append(GuidelineRef(n, snippet))
            seen.add(n)
            break
        if len(refs) >= max_refs:
            break
    return refs
