from pydantic import BaseModel, Field


class ExtractedElementIn(BaseModel):
    """Kontrak output LLM. `quote` wajib agar evidence bisa diverifikasi. Tipe yang tidak ada di
    ontologi (config/ontology.yaml) dibuang oleh services/extraction.py."""

    element_type: str = Field(min_length=1)
    content: str = Field(min_length=1)
    quote: str = Field(min_length=1)
    page: int = Field(ge=1)
    confidence: float = Field(ge=0, le=1)


class ExtractionPayload(BaseModel):
    elements: list[ExtractedElementIn]
