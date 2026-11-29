from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    program: str = Field(min_length=1, max_length=80)
    ai_allowed: bool = False  # mode lokal kecuali mahasiswa mengizinkan AI pihak ketiga


class ProjectPatch(BaseModel):
    ai_allowed: bool


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    program: str
    consent_at: datetime | None
    ai_allowed: bool | None = None  # None = proyek lama (AI diizinkan)


class ProjectCreatedOut(ProjectOut):
    """Satu-satunya saat kunci akses dikirim. Simpan di perangkat mahasiswa."""

    access_token: str


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_no: int
    filename: str
    media_type: str
    sha256: str
    uploaded_at: datetime
    ai_status: str | None = None  # running | done | failed; None = LLM tidak dipakai

    @field_validator("uploaded_at")
    @classmethod
    def _as_utc(cls, v: datetime) -> datetime:
        # SQLite membuang zona waktu; semua waktu disimpan dalam UTC.
        return v if v.tzinfo else v.replace(tzinfo=UTC)


class UploadOut(BaseModel):
    version: VersionOut
    created: bool
    pages: int
    auto_elements: int = 0  # elemen terdeteksi dari struktur bab
    findings: int = 0
    ai_pending: bool = False  # LLM masih membaca di latar belakang


class ShareLinkOut(BaseModel):
    """Tanpa token: token hanya ditampilkan sekali saat dibuat."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    expires_at: datetime
    revoked: bool

    @field_validator("created_at", "expires_at")
    @classmethod
    def _as_utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=UTC)
