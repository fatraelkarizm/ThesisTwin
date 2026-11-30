from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session, object_session, sessionmaker

from app.api.deps import project_access
from app.db.models import Project
from app.db.session import get_session, get_session_factory
from app.domain.brief import Brief, render_text
from app.domain.comments import CommentStatus
from app.domain.status import Role, Status
from app.domain.structure import page_notes
from app.parsing.detect import PDF_MEDIA
from app.schemas.review import (
    AnswerIn,
    CommentReviewIn,
    ElementIn,
    ElementOut,
    FeedbackIn,
    FeedbackOut,
    FindingOut,
    GraphEdge,
    GraphGap,
    GraphOut,
    GuidelineRefOut,
    NoteIn,
    NoteOut,
    ShareOut,
    StatusIn,
    StressQuestionOut,
    TopicOut,
    TopicThreadOut,
)
from app.services import config, explain, feedback, guidelines, pipeline, share, topics
from app.services import review as svc
from app.services import stress as stress_svc
from app.services.findings import change_status
from app.services.rules import rule_meta

router = APIRouter(tags=["review"], dependencies=[Depends(project_access)])


def _finding_out(row) -> FindingOut:
    out = FindingOut.model_validate(row)
    rule = rule_meta().get(out.rule_id)
    if rule:
        out.basis, out.references = rule.basis, rule.references
        out.source_types, out.directions = list(rule.source_types), rule.directions
        session = object_session(row)
        project = session.get(Project, row.project_id) if session and row.project_id else None
        if project:
            out.guideline_refs = [
                GuidelineRefOut(page=r.page, snippet=r.snippet)
                for r in guidelines.refs_for(project.program, rule, row.title)
            ]
    return out


SessionDep = Annotated[Session, Depends(get_session)]


@router.post("/versions/{version_id}/elements", status_code=status.HTTP_201_CREATED)
def add_element(version_id: str, body: ElementIn, session: SessionDep) -> ElementOut:
    row = svc.add_element(session, version_id, body.type, body.content, body.quote, body.page)
    return ElementOut.model_validate(row)


@router.get("/versions/{version_id}/elements")
def list_elements(version_id: str, session: SessionDep) -> list[ElementOut]:
    return [ElementOut.model_validate(r) for r in svc.list_elements(session, version_id)]


@router.post("/versions/{version_id}/feedback", status_code=status.HTTP_201_CREATED)
def paste_feedback(version_id: str, body: FeedbackIn, session: SessionDep) -> list[FeedbackOut]:
    """Feedback dosen dari chat/catatan: tiap baris dipasangkan ke elemen versi ini."""
    rows = feedback.add_feedback(session, version_id, body.text)
    return [FeedbackOut.model_validate(f) for f in rows]


@router.get("/versions/{version_id}/feedback")
def list_feedback(version_id: str, session: SessionDep) -> list[FeedbackOut]:
    svc.get_version(session, version_id)
    return [FeedbackOut.model_validate(f) for f in feedback.list_feedback(session, version_id)]


@router.get("/versions/{version_id}/page-notes")
def version_page_notes(version_id: str, session: SessionDep) -> dict[str, list[int]]:
    """Halaman tanpa teks (pindaian/gambar) dan padat rumus: elemen di sana perlu dicek manual."""
    version = svc.get_version(session, version_id)
    notes = page_notes(svc.pages(version), config.extraction())
    # "Tanpa teks" berarti pindaian/gambar, hanya bermakna di PDF. Bagian DOCX yang berisi judul
    # bab saja memang pendek dan bukan hasil pindai.
    no_text = notes.no_text if version.media_type == PDF_MEDIA else []
    return {"no_text": no_text, "math_heavy": notes.math_heavy}


@router.get("/versions/{version_id}/graph")
def graph(version_id: str, session: SessionDep) -> GraphOut:
    g, rows = svc.version_graph(session, version_id)
    by_id = {r.id: r for r in rows}
    return GraphOut(
        nodes=[ElementOut.model_validate(by_id[n.id]) for n in g.nodes],
        edges=[GraphEdge(src=e.src, dst=e.dst, type=e.type) for e in g.edges],
        gaps=[
            GraphGap(from_type=x.from_type, to_type=x.to_type, relation=x.relation) for x in g.gaps
        ],
    )


@router.post("/versions/{version_id}/reextract")
def reextract(
    version_id: str,
    session: SessionDep,
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    tasks: BackgroundTasks,
) -> dict[str, int | bool]:
    """Baca ulang dokumen dengan kosakata judul bab terbaru; hanya menambah elemen baru."""
    r = pipeline.reextract(session, version_id)
    if r.ai_pending:
        tasks.add_task(pipeline.run_llm_job, factory, version_id)
    return {"added": r.added, "findings": r.findings, "ai_pending": r.ai_pending}


@router.post("/versions/{version_id}/check")
def run_check(version_id: str, session: SessionDep) -> list[FindingOut]:
    return [_finding_out(f) for f in svc.run_check(session, version_id)]


@router.get("/versions/{version_id}/findings")
def list_findings(version_id: str, session: SessionDep) -> list[FindingOut]:
    svc.get_version(session, version_id)
    return [_finding_out(f) for f in svc.list_findings(session, version_id)]


@router.post("/findings/{finding_id}/status")
def student_status(finding_id: str, body: StatusIn, session: SessionDep) -> FindingOut:
    row = change_status(
        session, finding_id, Status(body.target), "mahasiswa", Role.STUDENT, note=body.note
    )
    return _finding_out(row)


def topic_thread(
    session: Session, finding_id: str, project_id: str | None = None
) -> TopicThreadOut:
    _, topic = topics.finding_topic(session, finding_id, project_id)
    notes = [NoteOut.model_validate(n) for n in topics.thread(session, topic.id)]
    return TopicThreadOut(topic=TopicOut.model_validate(topic), notes=notes)


@router.get("/findings/{finding_id}/topic")
def finding_topic(finding_id: str, session: SessionDep) -> TopicThreadOut:
    return topic_thread(session, finding_id)


@router.post("/findings/{finding_id}/explain", status_code=status.HTTP_201_CREATED)
def explain_finding(finding_id: str, session: SessionDep) -> NoteOut:
    """Penjelasan AI yang membaca utas topik; disimpan di utas sebagai catatan berlabel AI."""
    return NoteOut.model_validate(explain.explain(session, finding_id))


@router.post("/findings/{finding_id}/notes", status_code=status.HTTP_201_CREATED)
def student_note(finding_id: str, body: NoteIn, session: SessionDep) -> NoteOut:
    return NoteOut.model_validate(topics.write_note(session, finding_id, "student", body.text))


@router.post("/versions/{version_id}/comments/{comment_id}")
def review_comment(
    version_id: str, comment_id: str, body: CommentReviewIn, session: SessionDep
) -> dict[str, bool]:
    svc.review_comment(session, version_id, comment_id, body.addressed)
    return {"addressed": body.addressed}


@router.get("/projects/{project_id}/comments")
def comments(project_id: str, session: SessionDep) -> list[CommentStatus]:
    return svc.latest_comments(session, project_id)


@router.get("/projects/{project_id}/brief")
def brief(project_id: str, session: SessionDep) -> Brief:
    return svc.build_brief(session, project_id)


@router.get("/projects/{project_id}/brief.txt", response_class=PlainTextResponse)
def brief_text(project_id: str, session: SessionDep) -> str:
    return render_text(svc.build_brief(session, project_id))


@router.post("/projects/{project_id}/share", status_code=status.HTTP_201_CREATED)
def create_share(project_id: str, session: SessionDep) -> ShareOut:
    link, token = share.create_link(session, project_id)
    return ShareOut(token=token, path=f"/dosen/{token}", expires_at=link.expires_at)


@router.post("/versions/{version_id}/stress-test")
def stress_test(
    version_id: str, session: SessionDep, regenerate: bool = False
) -> list[StressQuestionOut]:
    rows = stress_svc.generate(session, version_id, regenerate)
    return [StressQuestionOut.model_validate(q) for q in rows]


@router.get("/versions/{version_id}/stress-test")
def get_stress_test(version_id: str, session: SessionDep) -> list[StressQuestionOut]:
    return [
        StressQuestionOut.model_validate(q) for q in stress_svc.list_questions(session, version_id)
    ]


@router.post("/stress-questions/{question_id}/answer")
def answer(question_id: str, body: AnswerIn, session: SessionDep) -> StressQuestionOut:
    return StressQuestionOut.model_validate(stress_svc.answer(session, question_id, body.answer))
