"""Panduan prodi dari config/guidelines/<prodi>.pdf|.docx (file dikelola tim, bukan unggahan API:
tanpa akun, siapa pun bisa menimpa panduan bila lewat API)."""

from functools import cache
from pathlib import Path

from app.domain.guideline import GuidelineRef, find_refs
from app.domain.rules import Rule
from app.parsing.docx import parse_docx
from app.parsing.pdf import read_pages
from app.services.config import CONFIG_DIR

GUIDE_DIR = CONFIG_DIR / "guidelines"


@cache
def pages_for(program: str) -> dict[int, str] | None:
    base: Path = GUIDE_DIR / program
    pdf, docx = base.with_suffix(".pdf"), base.with_suffix(".docx")
    if pdf.exists():
        return read_pages(pdf)
    if docx.exists():
        return {int(k): v for k, v in parse_docx(docx.read_bytes())["pages"].items()}
    return None


def refs_for(program: str, rule: Rule, title: str) -> list[GuidelineRef]:
    """Istilah aturan, ditambah rincian judul temuan ("...: Metode Penelitian") bila ada."""
    pages = pages_for(program)
    if not pages:
        return []
    terms = list(rule.guideline_terms)
    if ": " in title:
        terms.insert(0, title.split(": ", 1)[1])
    return find_refs(pages, terms)
