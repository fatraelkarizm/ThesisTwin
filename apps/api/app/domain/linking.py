"""Pencocokan per butir antarelemen (mis. rumusan masalah ke tujuan) tanpa LLM. Murni.

Skor = kemiripan himpunan kata dasar (Jaccard) setelah kata umum dibuang. Kata dasar memakai
pemenggal imbuhan bahasa Indonesia yang ringan, cukup untuk "mengukur" ~ "pengukuran". Hasilnya
hanya **saran pasangan**: aturan memakainya untuk bertanya, bukan memvonis.
"""

import re
from dataclasses import dataclass

from pydantic import BaseModel, Field

from app.domain.rules import Element, normalize

# Tanpa "di-", "ke-", "-i": lebih sering merusak (DistilBERT, energi, efisiensi) daripada membantu.
_PREFIXES = ("meng", "meny", "mem", "men", "me", "peng", "peny", "pem", "pen", "per", "pe",
             "ber", "ter")
_SUFFIXES = ("kan", "an", "nya")
_WORD = re.compile(r"[a-z0-9]+")


class Linking(BaseModel):
    """Parameter pencocokan (config/ontology.yaml `linking`)."""

    stopwords: list[str] = Field(default_factory=list)
    min_shared: int = Field(default=2, ge=1)  # kata dasar sama minimal
    min_score: float = Field(default=0.12, ge=0, le=1)  # Jaccard minimal
    # Pasangan lemah dibuang bila jauh di bawah pasangan terbaik butir yang sama (sumber atau
    # sasaran), agar kata umum seperti "siswa" tidak memasangkan semua butir.
    relative_to_best: float = Field(default=0.5, ge=0, le=1)


@dataclass(frozen=True)
class Link:
    src: str
    dst: str
    score: float
    shared: tuple[str, ...]  # kata dasar yang sama, untuk ditampilkan sebagai alasan


def stem(word: str) -> str:
    """Pemenggal imbuhan sederhana; kata pendek dibiarkan agar tidak rusak."""
    w = word.lower()
    for s in _SUFFIXES:
        if w.endswith(s) and len(w) - len(s) >= 5:
            w = w[: -len(s)]
            break
    for p in _PREFIXES:
        if w.startswith(p) and len(w) - len(p) >= 4:
            w = w[len(p) :]
            break
    return w


def terms(text: str, cfg: Linking) -> set[str]:
    stop = {stem(w) for w in cfg.stopwords}
    words = _WORD.findall(normalize(text))
    return {s for w in words if len(w) >= 4 and (s := stem(w)) not in stop}


def link_items(sources: list[Element], targets: list[Element], cfg: Linking) -> list[Link]:
    """Semua pasangan sumber-sasaran yang cukup mirip. Satu RM boleh dijawab beberapa tujuan."""
    tgt_terms = {t.id: terms(t.content, cfg) for t in targets}
    candidates: list[Link] = []
    for s in sources:
        a = terms(s.content, cfg)
        for t in targets:
            b = tgt_terms[t.id]
            shared = a & b
            union = a | b
            score = len(shared) / len(union) if union else 0.0
            if len(shared) >= cfg.min_shared and score >= cfg.min_score:
                candidates.append(Link(s.id, t.id, round(score, 3), tuple(sorted(shared))))
    best_src: dict[str, float] = {}
    best_dst: dict[str, float] = {}
    for link in candidates:
        best_src[link.src] = max(best_src.get(link.src, 0.0), link.score)
        best_dst[link.dst] = max(best_dst.get(link.dst, 0.0), link.score)
    floor = cfg.relative_to_best
    return [
        link
        for link in candidates
        if link.score >= floor * best_src[link.src] and link.score >= floor * best_dst[link.dst]
    ]
