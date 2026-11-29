"""Memori per topik: temuan yang sama di versi berbeda berbagi satu utas catatan. Murni."""

import hashlib

from app.domain.rules import normalize


def topic_key(rule_id: str, why_flagged: str) -> str:
    """Kunci topik stabil lintas versi: aturan + alasan (satu aturan bisa punya banyak topik,
    mis. tiap bagian wajib yang hilang)."""
    digest = hashlib.sha256(normalize(why_flagged).encode()).hexdigest()[:16]
    return f"{rule_id}:{digest}"


def should_reraise(previous_quotes: list[str], current_quotes: list[str]) -> bool:
    """Temuan yang sudah ditolak dimunculkan lagi hanya bila teks bagian terkaitnya berubah.

    Temuan tingkat dokumen (tanpa elemen, mis. bagian wajib tidak ditemukan) dibedakan lewat
    kunci topiknya; kutipan kosong di kedua versi berarti tidak berubah.
    """
    return sorted(map(normalize, previous_quotes)) != sorted(map(normalize, current_quotes))
