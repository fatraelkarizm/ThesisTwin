"""Orkestrasi ekstraksi: redact -> LLM -> validasi skema (+retry) -> verifikasi evidence."""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.domain.redaction import redact
from app.domain.status import Status
from app.domain.verification import Verdict, verify_quote
from app.llm.base import LLMClient
from app.schemas.extraction import ExtractedElementIn, ExtractionPayload

_PROMPT = """Ekstrak elemen penelitian dari potongan proposal di bawah.

Jenis elemen yang boleh dipakai (element_type: arti):
{types}

Aturan:
1. `quote` = salinan PERSIS satu kalimat atau butir dari teks, tanpa diubah atau diringkas.
2. `page` = nomor dari penanda [halaman N] tempat kutipan itu berada.
3. `content` = inti elemen memakai kata-kata dokumen, boleh dipersingkat, tanpa penilaian.
4. Butir bernomor (mis. rumusan masalah 1, 2, 3) menjadi elemen terpisah.
5. Jangan mengarang. Lewati jenis yang tidak ada di teks. Abaikan daftar isi dan daftar pustaka.
6. `confidence` = keyakinanmu 0 sampai 1.

Jawab hanya JSON:
{{"elements":[{{"element_type":"...","content":"...","quote":"...","page":1,"confidence":0.9}}]}}

{body}"""


@dataclass(frozen=True)
class VerifiedElement:
    element: ExtractedElementIn
    status: Status
    verdict: Verdict
    score: float


@dataclass
class ExtractionReport:
    elements: list[VerifiedElement] = field(default_factory=list)
    attempts: int = 0
    schema_failed: bool = False  # semua percobaan invalid -> serahkan ke konfirmasi manual

    @property
    def verified_ratio(self) -> float:
        if not self.elements:
            return 0.0
        return sum(e.verdict is Verdict.VERIFIED for e in self.elements) / len(self.elements)


def extract_elements(
    llm: LLMClient,
    pages: dict[int, str],
    max_attempts: int = 3,
    types: Mapping[str, str] | None = None,
) -> ExtractionReport:
    """`types`: id tipe -> arti, dari ontologi. Elemen bertipe lain dibuang."""
    # LLM hanya melihat teks yang sudah diredaksi; verifikasi juga terhadap teks itu.
    safe_pages = {n: redact(t) for n, t in pages.items()}
    body = "\n\n".join(f"[halaman {n}]\n{t}" for n, t in sorted(safe_pages.items()))
    type_list = "\n".join(f"- {k}: {v}" for k, v in (types or {}).items()) or "- (bebas)"
    prompt = _PROMPT.format(types=type_list, body=body)
    report = ExtractionReport()

    payload: ExtractionPayload | None = None
    for _ in range(max_attempts):
        report.attempts += 1
        try:
            payload = ExtractionPayload.model_validate(json.loads(llm.complete_json(prompt)))
            break
        except (json.JSONDecodeError, ValidationError):
            continue

    if payload is None:
        report.schema_failed = True
        return report

    for el in payload.elements:
        if types is not None and el.element_type not in types:
            continue
        v = verify_quote(el.quote, el.page, safe_pages)
        report.elements.append(VerifiedElement(el, v.status(), v.verdict, v.score))
    return report
