"""Alur setelah unggah: simpan versi -> ekstraksi otomatis -> cek aturan.

Ekstraksi dua lapis: judul bab (deterministik, selalu jalan) lalu LLM bila dikonfigurasi (ADR-003).
Elemen LLM hanya disimpan bila kutipannya ditemukan di halaman yang dirujuk; LLM gagal atau mati
-> hasil judul bab saja. Semua elemen otomatis tetap harus dikonfirmasi mahasiswa.
"""

import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import DocumentVersion
from app.domain.rules import normalize
from app.domain.structure import extract_by_structure, llm_chunks
from app.domain.verification import Verdict
from app.llm import provider
from app.llm.openai_compat import LLMError
from app.services import audit, config, review
from app.services.documents import AddedVersion, ingest_upload
from app.services.extraction import extract_elements
from app.storage import LocalStorage


@dataclass(frozen=True)
class UploadResult:
    added: AddedVersion
    auto_elements: int
    findings: int


def process_upload(
    session: Session, storage: LocalStorage, project_id: str, filename: str, data: bytes
) -> UploadResult:
    added = ingest_upload(session, storage, project_id, filename, data)
    version = added.version
    if not added.created:  # isi sama dengan versi terakhir: tidak ada yang perlu diproses ulang
        return UploadResult(added, 0, len(review.list_findings(session, version.id)))

    count = _extract_missing(session, version)
    findings = review.run_check(session, version.id) if count else []
    return UploadResult(added, count, len(findings))


@dataclass(frozen=True)
class ReextractResult:
    added: int
    findings: int


def reextract(session: Session, version_id: str) -> ReextractResult:
    """Baca ulang versi yang sudah ada dengan kosakata ekstraksi terbaru. Hanya menambah elemen
    yang belum ada; elemen lama (termasuk yang sudah dikonfirmasi) tidak diubah atau dihapus."""
    version = review.get_version(session, version_id)
    added = _extract_missing(session, version)
    if added:
        findings = len(review.run_check(session, version.id))
    else:
        findings = len(review.list_findings(session, version.id))
    return ReextractResult(added, findings)


@dataclass(frozen=True)
class _Candidate:
    type: str
    content: str
    quote: str
    page: int
    source: str  # auto | ai


def _extract_missing(session: Session, version: DocumentVersion) -> int:
    pages = {int(k): v for k, v in json.loads(version.parsed_json).get("pages", {}).items()}
    vocab = config.extraction()
    candidates = [
        _Candidate(e.type, e.content, e.quote, e.page, "auto")
        for e in extract_by_structure(pages, vocab)
    ] + _llm_candidates(session, version, pages)

    seen = [(e.type, normalize(e.quote)) for e in review.list_elements(session, version.id)]
    added = 0
    for c in candidates:
        quote = normalize(c.quote)
        # Kutipan sama atau saling memuat (LLM sering menyertakan "1." atau memotong) = elemen sama.
        if any(t == c.type and (quote in q or q in quote) for t, q in seen):
            continue
        seen.append((c.type, quote))
        review.add_element(session, version.id, c.type, c.content, c.quote, c.page, source=c.source)
        added += 1
    return added


def _llm_candidates(
    session: Session, version: DocumentVersion, pages: dict[int, str]
) -> list[_Candidate]:
    client = provider.configured_client()
    if client is None:
        return []
    types = {t.id: t.label for t in config.ontology().element_types}
    chunks = llm_chunks(pages, config.extraction())
    out: list[_Candidate] = []
    dropped, failed = 0, False
    for chunk in chunks:
        try:
            report = extract_elements(client, chunk, types=types)
        except LLMError:
            failed = True
            break
        for v in report.elements:
            if v.verdict is Verdict.VERIFIED:
                el = v.element
                out.append(_Candidate(el.element_type, el.content, el.quote, el.page, "ai"))
            else:
                dropped += 1  # kutipan tak ditemukan: dibuang, evidence tidak boleh dikarang
    meta = {"chunks": len(chunks), "kept": len(out), "dropped": dropped, "failed": failed}
    audit.record(session, "system", "llm_extraction", "version", version.id, meta)
    session.commit()
    return out
