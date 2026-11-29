from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_session
from app.services import access
from app.storage import LocalStorage


def get_storage() -> LocalStorage:
    return LocalStorage(settings.storage_dir)


def project_access(request: Request, session: Annotated[Session, Depends(get_session)]) -> None:
    """Dipasang di router proyek & review: id di path harus milik proyek yang kuncinya dikirim."""
    project_id = access.project_of(session, request.path_params)
    if project_id:
        access.check(session, project_id, request.headers.get(access.HEADER))
