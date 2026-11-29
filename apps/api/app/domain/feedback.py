"""Feedback dosen yang ditempel (chat WhatsApp, catatan bimbingan) -> komentar per baris yang
dipasangkan ke elemen proposal, lalu dilacak di versi berikutnya. Murni.

Pemasangan rendah hati: komentar yang menyebut jenis elemen ("tujuan", "instrumen") dipasangkan
ke elemen jenis itu yang istilahnya paling mirip; selain itu ke elemen mana pun yang istilahnya
cukup mirip; tidak ada yang cocok -> tidak menempel (status "unknown"). Hasilnya saran yang
dikonfirmasi mahasiswa, sama seperti komentar di file DOCX.
"""

import re
from dataclasses import dataclass

from app.domain.linking import Linking, terms
from app.domain.rules import Element, normalize

# "[29/11/26 10.01] Nama: " atau "29/11/26, 10.01 - Nama: " (ekspor WhatsApp).
_WA_PREFIX = re.compile(
    r"^\s*\[?\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},?\s+\d{1,2}[.:]\d{2}(?:[.:]\d{2})?\]?\s*(?:-\s*)?"
    r"[^:]{1,40}:\s*"
)
_BULLET = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+")
# Urutan butir yang disebut dosen ("tujuan kedua", "RM ke-3", "nomor 2"): tata bahasa.
_ORDINAL_WORDS = {"pertama": 1, "kesatu": 1, "kedua": 2, "ketiga": 3, "keempat": 4, "kelima": 5}
_ORDINAL_NUM = re.compile(r"\b(?:ke|nomor|no|rm|t)\s*-?\s*(\d{1,2})\b")


def _ordinal(said: str) -> int | None:
    for word, n in _ORDINAL_WORDS.items():
        if f" {word} " in said:
            return n
    m = _ORDINAL_NUM.search(said)
    return int(m.group(1)) if m else None


MIN_WORDS = 4  # baris pendek (salam, "ok", "siap") bukan komentar substansi


def split_feedback(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        line = _BULLET.sub("", _WA_PREFIX.sub("", line)).strip()
        if len(line.split()) >= MIN_WORDS:
            out.append(line)
    return out


@dataclass(frozen=True)
class Anchor:
    element_id: str
    type: str
    quote: str


def anchor_feedback(
    text: str, elements: list[Element], type_names: dict[str, list[str]], cfg: Linking
) -> Anchor | None:
    """`type_names`: id tipe -> nama yang mungkin disebut dosen (label & nama ringkas ontologi)."""
    said = f" {normalize(text)} "
    mentioned = {
        t for t, names in type_names.items() if any(f" {normalize(n)} " in said for n in names)
    }
    pool = [e for e in elements if e.type in mentioned] or elements
    nth = _ordinal(said)
    if mentioned and nth:
        for t in sorted(mentioned):  # butir ke-n dari jenis yang disebut, urut halaman
            same = sorted((e for e in pool if e.type == t), key=lambda e: e.page)
            if len(same) >= nth:
                e = same[nth - 1]
                return Anchor(e.id, e.type, e.content)
    words = terms(text, cfg)
    scored = [(len(words & terms(e.content, cfg)), e) for e in pool]
    best = max(scored, key=lambda s: s[0], default=None)
    if best is None:
        return None
    overlap, element = best
    if element.type in mentioned or overlap >= cfg.min_shared:
        return Anchor(element.id, element.type, element.content)
    return None


def feedback_state(anchor_type: str | None, anchor_text: str | None, new: list[Element]) -> str:
    """Bagian yang dikomentari berubah di versi baru? Sama seperti komentar DOCX: berubah !=
    sudah benar, jadi hasilnya "kemungkinan ditangani" dan tetap dikonfirmasi mahasiswa."""
    from app.domain.comments import UNCHANGED, CommentState
    from app.domain.diff import similarity

    if not anchor_type or not anchor_text:
        return CommentState.UNKNOWN
    scores = [similarity(anchor_text, e.content) for e in new if e.type == anchor_type]
    best = max(scores, default=0.0)
    return CommentState.NOT_ADDRESSED if best >= UNCHANGED else CommentState.POSSIBLY_ADDRESSED
