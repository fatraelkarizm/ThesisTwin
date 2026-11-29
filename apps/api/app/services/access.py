"""Kunci akses proyek (belum ada akun mahasiswa).

Saat proyek dibuat, mahasiswa menerima kunci acak satu kali; server hanya menyimpan hash SHA-256.
Setiap endpoint proyek, versi, temuan, dan pertanyaan memeriksa header `X-Project-Token`.
Tautan dosen (`/share/{token}`) tetap memakai token tautannya sendiri.

Proyek lama yang dibuat sebelum fitur ini tidak punya hash dan tetap terbuka, agar data yang
sudah ada tidak terkunci; ini batasan yang dicatat, bukan perilaku yang diinginkan untuk pilot.
"""

import hashlib
import hmac
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentVersion, FindingRow, Project, StressQuestionRow

HEADER = "X-Project-Token"


class AccessDenied(PermissionError):
    pass


def new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(24)
    return token, _hash(token)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def project_of(session: Session, params: dict[str, str]) -> str | None:
    """Proyek pemilik sumber daya di path. None = path tanpa id proyek atau id tidak ditemukan
    (endpoint sendiri yang menjawab 404)."""
    if pid := params.get("project_id"):
        return pid
    version_id = params.get("version_id")
    if question_id := params.get("question_id"):
        version_id = session.scalar(
            select(StressQuestionRow.version_id).where(StressQuestionRow.id == question_id)
        )
    if finding_id := params.get("finding_id"):
        return session.scalar(select(FindingRow.project_id).where(FindingRow.id == finding_id))
    if version_id:
        return session.scalar(
            select(Document.project_id)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .where(DocumentVersion.id == version_id)
        )
    return None


def check(session: Session, project_id: str, header: str | None) -> None:
    project = session.get(Project, project_id)
    if project is None or project.access_hash is None:  # tidak ada / proyek lama tanpa kunci
        return
    # Header boleh memuat beberapa kunci (satu per proyek yang tersimpan di browser).
    offered = [t.strip() for t in (header or "").split(",") if t.strip()]
    if not any(hmac.compare_digest(_hash(t), project.access_hash) for t in offered):
        raise AccessDenied(project_id)
