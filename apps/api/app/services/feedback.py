"""Simpan feedback dosen yang ditempel mahasiswa dan pasangkan tiap baris ke elemen versi itu."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DocumentVersion, ElementRow, FeedbackRow
from app.domain.feedback import anchor_feedback, split_feedback
from app.domain.rules import Element
from app.services import audit, config


class VersionMissing(LookupError):
    pass


def _type_names() -> dict[str, list[str]]:
    """Nama jenis elemen yang mungkin disebut dosen: label, nama ringkas, dan bagian "a/b"."""
    out: dict[str, list[str]] = {}
    for t in config.ontology().element_types:
        names = {t.label, t.short or t.label, *t.label.split("/"), *t.aliases}
        out[t.id] = sorted(n for n in names if n)
    return out


def add_feedback(session: Session, version_id: str, text: str) -> list[FeedbackRow]:
    if session.get(DocumentVersion, version_id) is None:
        raise VersionMissing(version_id)
    rows = session.scalars(select(ElementRow).where(ElementRow.version_id == version_id))
    elements = [Element(r.id, r.type, r.content, r.page, r.verified) for r in rows]
    names, cfg = _type_names(), config.ontology().linking
    added = []
    for line in split_feedback(text):
        anchor = anchor_feedback(line, elements, names, cfg)
        row = FeedbackRow(
            version_id=version_id,
            text=line,
            anchor_element_id=anchor.element_id if anchor else None,
            anchor_type=anchor.type if anchor else None,
            anchor_text=anchor.quote if anchor else None,
        )
        session.add(row)
        added.append(row)
    audit.record(session, "mahasiswa", "feedback_pasted", "version", version_id, {"n": len(added)})
    session.commit()
    return added


def list_feedback(session: Session, version_id: str) -> list[FeedbackRow]:
    return list(
        session.scalars(
            select(FeedbackRow).where(FeedbackRow.version_id == version_id).order_by(FeedbackRow.id)
        )
    )
