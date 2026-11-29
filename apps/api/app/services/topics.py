"""Memori per topik: utas catatan mahasiswa, dosen, sistem, dan AI untuk satu temuan lintas versi.

Utas append-only. Dipakai untuk mengingat keputusan (temuan yang ditolak tidak muncul lagi bila
bagian terkaitnya tidak berubah), penjelasan AI, dan pertanyaan latihan sidang.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DocumentVersion, ElementRow, FindingRow, TopicNoteRow, TopicRow
from app.domain.stress import Defended
from app.domain.topics import topic_key
from app.services.findings import FindingNotFound

AUTHOR_LABEL = {"student": "mahasiswa", "supervisor": "dosen", "system": "sistem", "ai": "AI"}


def ensure_topic(
    session: Session, project_id: str, rule_id: str, why_flagged: str, title: str
) -> tuple[TopicRow, bool]:
    """Topik untuk (proyek, aturan, alasan); dibuat bila belum ada. Kembalikan (topik, baru?)."""
    key = topic_key(rule_id, why_flagged)
    row = session.scalar(
        select(TopicRow).where(TopicRow.project_id == project_id, TopicRow.key == key)
    )
    if row:
        return row, False
    row = TopicRow(
        id=f"T-{uuid.uuid4().hex[:10]}",
        project_id=project_id,
        key=key,
        rule_id=rule_id,
        title=title,
    )
    session.add(row)
    session.flush()
    return row, True


def add_note(
    session: Session,
    topic_id: str,
    author: str,
    kind: str,
    text: str,
    version_no: int | None = None,
    ai_generated: bool = False,
) -> TopicNoteRow:
    note = TopicNoteRow(
        topic_id=topic_id,
        author=author,
        kind=kind,
        text=text,
        version_no=version_no,
        ai_generated=ai_generated,
    )
    session.add(note)
    session.flush()
    return note


def add_event_once(session: Session, topic_id: str, version_no: int, text: str) -> None:
    """Peristiwa sistem; "Cek ulang" berkali-kali di versi yang sama tidak menggandakannya."""
    exists = session.scalar(
        select(TopicNoteRow.id).where(
            TopicNoteRow.topic_id == topic_id,
            TopicNoteRow.kind == "event",
            TopicNoteRow.version_no == version_no,
            TopicNoteRow.text == text,
        )
    )
    if exists is None:
        add_note(session, topic_id, "system", "event", text, version_no)


def thread(session: Session, topic_id: str) -> list[TopicNoteRow]:
    return list(
        session.scalars(
            select(TopicNoteRow).where(TopicNoteRow.topic_id == topic_id).order_by(TopicNoteRow.id)
        )
    )


def version_no(session: Session, version_id: str | None) -> int | None:
    v = session.get(DocumentVersion, version_id) if version_id else None
    return v.version_no if v else None


def finding_topic(
    session: Session, finding_id: str, project_id: str | None = None
) -> tuple[FindingRow, TopicRow]:
    """Topik milik temuan. `project_id` dari tautan dosen: tautan proyek A tidak boleh membaca
    atau menulis utas proyek B."""
    f = session.get(FindingRow, finding_id)
    if f is None or (project_id is not None and f.project_id != project_id):
        raise FindingNotFound(finding_id)
    if f.topic_id is None:  # temuan lama sebelum fitur memori
        if f.project_id is None:
            raise FindingNotFound(finding_id)
        topic, _ = ensure_topic(session, f.project_id, f.rule_id, f.why_flagged, f.title)
        f.topic_id = topic.id
        session.commit()
    topic = session.get(TopicRow, f.topic_id)
    if topic is None:
        raise FindingNotFound(finding_id)
    return f, topic


def write_note(
    session: Session, finding_id: str, author: str, text: str, project_id: str | None = None
) -> TopicNoteRow:
    f, topic = finding_topic(session, finding_id, project_id)
    note = add_note(session, topic.id, author, "note", text, version_no(session, f.version_id))
    session.commit()
    return note


def defended_topics(session: Session, project_id: str) -> list[Defended]:
    """Topik yang keputusan terakhirnya "ditolak" dan punya alasan dari mahasiswa."""
    out: list[Defended] = []
    for topic in session.scalars(select(TopicRow).where(TopicRow.project_id == project_id)):
        latest = session.execute(
            select(FindingRow.status)
            .join(DocumentVersion, DocumentVersion.id == FindingRow.version_id)
            .where(FindingRow.topic_id == topic.id)
            .order_by(DocumentVersion.version_no.desc())
        ).first()
        if latest is None or latest[0] != "rejected":
            continue
        reason = session.scalar(
            select(TopicNoteRow.text)
            .where(
                TopicNoteRow.topic_id == topic.id,
                TopicNoteRow.author == "student",
                TopicNoteRow.kind == "note",
            )
            .order_by(TopicNoteRow.id.desc())
        )
        if reason:
            out.append(Defended(topic.id, topic.title, reason))
    return out


def previous_decision(
    session: Session, topic_id: str, current_version_no: int
) -> tuple[FindingRow, int, list[str]] | None:
    """Temuan topik ini di versi sebelum versi sekarang, beserta kutipan bukti elemennya."""
    row = session.execute(
        select(FindingRow, DocumentVersion.version_no)
        .join(DocumentVersion, DocumentVersion.id == FindingRow.version_id)
        .where(FindingRow.topic_id == topic_id, DocumentVersion.version_no < current_version_no)
        .order_by(DocumentVersion.version_no.desc())
    ).first()
    if row is None:
        return None
    finding, prev_no = row[0], row[1]
    ids = [e.element_id for e in finding.evidence if e.element_id]
    quotes = list(session.scalars(select(ElementRow.quote).where(ElementRow.id.in_(ids))))
    return finding, prev_no, quotes
