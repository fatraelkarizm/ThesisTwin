"""AI menjelaskan satu temuan dengan membaca utas topiknya (memori lintas versi), ADR-003.

LLM hanya menjelaskan dan bertanya; keputusan tetap di aturan dan manusia (AGENTS.md §3.2).
Teks diredaksi sebelum dikirim. Keluaran ditolak bila bukan pertanyaan atau memuat vonis.
"""

import json

from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ElementRow, Project, TopicNoteRow
from app.domain.guardrails import verdict_terms_in
from app.domain.redaction import redact
from app.llm import provider
from app.llm.openai_compat import LLMError
from app.services import audit, topics
from app.services.documents import ai_allowed
from app.services.rules import rule_meta
from app.services.topics import AUTHOR_LABEL


class LLMUnavailable(RuntimeError):
    """LLM belum dikonfigurasi (BASE_URL, API_KEY, LLM_MODEL)."""


class AINotAllowed(PermissionError):
    """Mode lokal: mahasiswa belum mengizinkan AI pihak ketiga membaca proyek ini."""


class ExplanationFailed(RuntimeError):
    """LLM gagal atau keluarannya melanggar penjaga bahasa setelah semua percobaan."""


MAX_NOTES = 20

_PROMPT = """Kamu membantu mahasiswa memahami SATU temuan konsistensi di proposal skripsinya.
Kamu tidak menulis kalimat skripsi, tidak menilai benar atau salah, dan tidak memberi perintah.

Temuan: {title}
Mengapa muncul: {why}
Pertanyaan dari aturan: {clarification}
Landasan aturan: {basis}

Kutipan bukti dari proposal:
{evidence}

Riwayat diskusi topik ini, dari lama ke baru:
{thread}

Tugas:
1. "explanation": 2 sampai 4 kalimat yang menjelaskan mengapa temuan ini perlu dijernihkan,
   dengan memperhitungkan riwayat (alasan atau catatan mahasiswa dan dosen). Jangan mengulang
   hal yang sudah dijawab di riwayat. Pakai kata "kamu".
2. "questions": 1 sampai 3 pertanyaan pemantik yang membantu mahasiswa memutuskan sendiri.

Jawab hanya JSON: {{"explanation": "...", "questions": ["...?"]}}"""


class Explanation(BaseModel):
    explanation: str = Field(min_length=20, max_length=1500)
    questions: list[str] = Field(min_length=1)

    @field_validator("questions")
    @classmethod
    def _are_questions(cls, qs: list[str]) -> list[str]:
        # Lebih dari tiga pertanyaan tidak ditolak, cukup dipotong; yang bukan pertanyaan ditolak.
        qs = [q.strip() for q in qs][:3]
        if not all(q.endswith("?") for q in qs):
            raise ValueError("pertanyaan harus diakhiri tanda tanya")
        return qs

    def verdicts(self) -> list[str]:
        return verdict_terms_in(" ".join([self.explanation, *self.questions]))


def explain(session: Session, finding_id: str, max_attempts: int = 3) -> TopicNoteRow:
    client = provider.configured_client()
    if client is None:
        raise LLMUnavailable()
    finding, topic = topics.finding_topic(session, finding_id)
    project = session.get(Project, finding.project_id) if finding.project_id else None
    if project is None or not ai_allowed(project):
        raise AINotAllowed(finding_id)
    rule = rule_meta().get(finding.rule_id)
    ids = [e.element_id for e in finding.evidence if e.element_id]
    quotes = list(session.scalars(select(ElementRow).where(ElementRow.id.in_(ids))))
    notes = topics.thread(session, topic.id)[-MAX_NOTES:]
    prompt = _PROMPT.format(
        title=finding.title,
        why=finding.why_flagged,
        clarification=finding.suggested_clarification,
        basis=(rule.basis if rule and rule.basis else "-"),
        evidence="\n".join(f"- hal. {e.page}: “{redact(e.quote)}”" for e in quotes)
        or "- (tidak ada)",
        thread="\n".join(
            f"- v{n.version_no or '?'} {AUTHOR_LABEL.get(n.author, n.author)}: {redact(n.text)}"
            for n in notes
        )
        or "- (belum ada)",
    )

    result: Explanation | None = None
    rejected: list[str] = []  # alasan penolakan per percobaan, untuk audit (tanpa isi)
    for _ in range(max_attempts):
        try:
            candidate = Explanation.model_validate(json.loads(client.complete_json(prompt)))
        except LLMError as exc:
            rejected.append(str(exc))
            break
        except json.JSONDecodeError:
            rejected.append("bukan JSON")
            continue
        except ValidationError as exc:
            fields = {str(e["loc"][0]) for e in exc.errors() if e["loc"]}
            rejected.append("skema: " + ", ".join(sorted(fields)))
            continue
        if words := candidate.verdicts():
            rejected.append("vonis: " + ", ".join(words))
            continue
        result = candidate
        break

    audit.record(
        session,
        "system",
        "llm_explain",
        "finding",
        finding.id,
        {"ok": result is not None, "rejected": rejected, "notes_read": len(notes)},
    )
    if result is None:
        session.commit()
        raise ExplanationFailed()
    text = result.explanation + "\n" + "\n".join(f"• {q}" for q in result.questions)
    note = topics.add_note(
        session,
        topic.id,
        "ai",
        "explanation",
        text,
        topics.version_no(session, finding.version_id),
        ai_generated=True,
    )
    session.commit()
    return note
