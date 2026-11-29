"""Penjaga bahasa keluaran (AGENTS.md §3.4): temuan dan penjelasan berupa pertanyaan, bukan vonis.

Dipakai untuk teks aturan (test) dan keluaran LLM (services/explain.py). Murni.
"""

from app.domain.rules import has_term

# Per kata utuh: "masalah" tidak terhitung sebagai "salah".
VERDICT_TERMS = ["bagus", "jelek", "buruk", "salah", "benar", "keliru", "gagal", "tidak valid"]


def verdict_terms_in(text: str) -> list[str]:
    return [t for t in VERDICT_TERMS if has_term(text, [t])]
