"""Constraint engine deterministik (technical-design §2; abstrak §6: "each flag cites a rule").

Murni: tanpa IO. Aturan datang sebagai data (rules/*.yaml) yang divalidasi model di bawah.
Menambah aturan = menambah data + contoh, bukan mengubah engine.
LLM tidak memutuskan apa pun di sini.
"""

import re
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.status import Status

if TYPE_CHECKING:
    from app.domain.linking import Linking

_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)


def normalize(text: str) -> str:
    """Huruf kecil; tanda baca/tanda hubung jadi spasi: 'Pre-Test' -> 'pre test'."""
    return " ".join(_NON_WORD.sub(" ", text.lower()).split())


def has_term(text: str, terms: list[str]) -> bool:
    padded = f" {normalize(text)} "
    return any(f" {normalize(t)} " in padded for t in terms)


# ---- Elemen masukan (hasil ekstraksi yang sudah diverifikasi) -------------------------------


@dataclass(frozen=True)
class Element:
    id: str
    type: str  # research_question | objective | variable | method | instrument | analysis | ...
    content: str
    page: int
    verified: bool = True  # kutipan cocok dengan halaman (domain/verification.py)


@dataclass(frozen=True)
class Evidence:
    element: str
    page: int


@dataclass(frozen=True)
class RuleFinding:
    rule_id: str
    priority: str
    title: str
    why_flagged: str
    suggested_clarification: str
    evidence: list[Evidence] = field(default_factory=list)
    status: Status = Status.AI_SUGGESTED


# ---- Skema aturan -------------------------------------------------------------------------


class Match(BaseModel):
    types: list[str] = Field(min_length=1)
    any_terms: list[str] = Field(default_factory=list)  # kosong = semua elemen bertipe itu
    label: str | None = None  # nama yang ditampilkan di temuan, mis. "rumusan masalah"

    def select(self, elements: list[Element]) -> list[Element]:
        return [
            e
            for e in elements
            if e.type in self.types and (not self.any_terms or has_term(e.content, self.any_terms))
        ]


class ConflictCheck(BaseModel):
    """Terpicu bila elemen yang cocok dengan `a` DAN elemen yang cocok dengan `b` sama-sama ada."""

    kind: Literal["conflict"]
    a: Match
    b: Match


class RequiresCheck(BaseModel):
    """Terpicu bila ada elemen `source` tetapi tidak ada satu pun elemen `target`."""

    kind: Literal["requires"]
    source: Match
    target: Match


class Section(BaseModel):
    name: str
    any_terms: list[str] = Field(min_length=1)
    # Bagian dianggap ada bila elemen bertipe ini sudah terbaca, walau judulnya berbeda
    # (mis. "Pertanyaan yang Diajukan" berisi rumusan masalah).
    satisfied_by_types: list[str] = Field(default_factory=list)


class RequiredSectionsCheck(BaseModel):
    """Terpicu per bagian wajib panduan yang istilahnya tidak muncul di teks dokumen."""

    kind: Literal["required_sections"]
    sections: list[Section] = Field(min_length=1)


class CountMatchCheck(BaseModel):
    """Terpicu bila jumlah elemen `a` dan `b` sama-sama > 0 tetapi berbeda."""

    kind: Literal["count_match"]
    a: Match
    b: Match


class MissingTermsCheck(BaseModel):
    """Terpicu bila elemen `when` ada, tetapi dokumen tidak memuat satu pun istilah `absent`
    (mis. desain eksperimen tanpa pembahasan ancaman validitas)."""

    kind: Literal["missing_terms"]
    when: Match
    absent: list[str] = Field(min_length=1)


class ForbiddenSectionsCheck(BaseModel):
    """Terpicu per bagian yang **tidak seharusnya** ada di dokumen (mis. Bab Hasil di proposal)."""

    kind: Literal["forbidden_sections"]
    sections: list[Section] = Field(min_length=1)


class Pattern(BaseModel):
    name: str  # ditampilkan di temuan, mis. "IEEE [1]"
    regex: str  # dicocokkan pada teks asli (bukan hasil normalize): tanda baca bermakna di sini

    @field_validator("regex")
    @classmethod
    def _compiles(cls, v: str) -> str:
        try:
            re.compile(v)
        except re.error as exc:  # pesan validasi yang menyebut file aturan, bukan crash
            raise ValueError(f"regex tidak valid: {exc}") from exc
        return v


class MixedPatternsCheck(BaseModel):
    """Terpicu bila >= 2 pola gaya penulisan masing-masing muncul >= `min_each` kali
    (mis. sitasi IEEE dan APA bercampur). Konsistensi, bukan benar/salah gaya tertentu."""

    kind: Literal["mixed_patterns"]
    patterns: list[Pattern] = Field(min_length=2)
    min_each: int = Field(default=2, ge=1)


class UnpairedCheck(BaseModel):
    """Terpicu per elemen `source` yang tidak punya pasangan `target` yang mirip isinya
    (domain/linking.py), mis. rumusan masalah yang tidak jelas dijawab tujuan mana."""

    kind: Literal["unpaired"]
    source: Match
    target: Match


Check = Annotated[
    UnpairedCheck
    | ConflictCheck
    | RequiresCheck
    | RequiredSectionsCheck
    | CountMatchCheck
    | MissingTermsCheck
    | ForbiddenSectionsCheck
    | MixedPatternsCheck,
    Field(discriminator="kind"),
]


class Example(BaseModel):
    elements: list[dict[str, str | int]] = Field(default_factory=list)
    document_text: str = ""


class Direction(BaseModel):
    """Arah yang bisa dieksplorasi mahasiswa: bukan vonis, perintah, atau teks skripsi."""

    option: str  # mis. "Mempertahankan klaim kausal"
    implication: str  # yang ikut berubah / perlu dicek bila arah ini dipilih


# Asal landasan aturan, agar dosen bisa menilai bobotnya.
SourceType = Literal["prodi_guideline", "methodology", "math_writing", "publication_style"]


class Rule(BaseModel):
    id: str = Field(pattern=r"^R-[A-Z0-9]+(-[A-Z0-9]+)*$")
    enabled: bool = True
    programs: list[str] = Field(default_factory=lambda: ["*"])
    priority: Literal["high", "medium", "low"]
    title: str
    why_flagged: str
    suggested_clarification: str
    check: Check
    # Wajib: contoh yang harus memicu dan yang tidak boleh memicu (docs/alignment-rules.md).
    examples: dict[Literal["fires", "quiet"], Example]
    reviewed_by_supervisor: bool = False
    # Dasar metodologis aturan (prinsip/rujukan), agar temuan bisa diperiksa dosen.
    basis: str | None = None
    # Rujukan akademik (APA). Tanpa nomor halaman: tim memverifikasi halaman sebelum dipakai.
    references: list[str] = Field(default_factory=list)
    source_types: list[SourceType] = Field(min_length=1)
    directions: list[Direction] = Field(default_factory=list)
    # Pertanyaan penguji untuk Defense Stress-Test bila temuan aturan ini terbuka.
    # {<tipe elemen>} diisi isi elemen terkait, mis. {method}.
    defense_question: str | None = None
    # Istilah yang dicari di panduan prodi (config/guidelines) untuk rujukan halaman temuan.
    guideline_terms: list[str] = Field(default_factory=list)

    def applies_to(self, program: str) -> bool:
        return self.enabled and ("*" in self.programs or program in self.programs)


# ---- Engine -------------------------------------------------------------------------------


def _status(evidence: list[Element]) -> Status:
    # Temuan hanya "saran AI" bila semua evidence-nya terverifikasi; selain itu perlu konfirmasi.
    if evidence and all(e.verified for e in evidence):
        return Status.AI_SUGGESTED
    return Status.NEEDS_USER_CONFIRMATION


def _finding(
    rule: Rule, evidence: list[Element], why: str | None = None, detail: str | None = None
) -> RuleFinding:
    return RuleFinding(
        rule_id=rule.id,
        priority=rule.priority,
        # Satu aturan bisa menghasilkan beberapa temuan: detail membuat judulnya bisa dibedakan.
        title=f"{rule.title}: {detail}" if detail else rule.title,
        why_flagged=why or rule.why_flagged,
        suggested_clarification=rule.suggested_clarification,
        evidence=[Evidence(e.id, e.page) for e in evidence],
        status=_status(evidence),
    )


TOC_PAGE = re.compile(r"\bDAFTAR (ISI|TABEL|GAMBAR|LAMPIRAN)\b")


def locate(pages: dict[int, str], terms: list[str]) -> int | None:
    """Halaman pertama (di luar daftar isi) yang memuat salah satu istilah."""
    for n in sorted(pages):
        if not TOC_PAGE.search(pages[n]) and has_term(pages[n], terms):
            return n
    return None


def _first_page(pages: dict[int, str], regex: str) -> int | None:
    for n in sorted(pages):
        if not TOC_PAGE.search(pages[n]) and re.search(regex, pages[n]):
            return n
    return None


def _mixed(
    rule: Rule, check: MixedPatternsCheck, text: str, pages: dict[int, str]
) -> list[RuleFinding]:
    counts = {p.name: len(re.findall(p.regex, text)) for p in check.patterns}
    used = [p for p in check.patterns if counts[p.name] >= check.min_each]
    if len(used) < 2:
        return []
    detail = ", ".join(f"{p.name} {counts[p.name]}×" for p in used)
    found = [(p.name, _first_page(pages, p.regex)) for p in used]
    evidence = [Evidence(f"pattern:{name}", page) for name, page in found if page is not None]
    status = Status.AI_SUGGESTED if len(evidence) == len(found) else Status.NEEDS_USER_CONFIRMATION
    f = _finding(rule, [], f"{rule.why_flagged} ({detail})", detail)
    return [replace(f, evidence=evidence, status=status)]


def evaluate(
    rule: Rule,
    elements: list[Element],
    document_text: str = "",
    pages: dict[int, str] | None = None,
    linking: "Linking | None" = None,
) -> list[RuleFinding]:
    check = rule.check
    if isinstance(check, UnpairedCheck):
        return _unpaired(rule, check, elements, linking)
    if isinstance(check, ConflictCheck):
        a, b = check.a.select(elements), check.b.select(elements)
        return [_finding(rule, a + b)] if a and b else []
    if isinstance(check, RequiresCheck):
        source = check.source.select(elements)
        return [_finding(rule, source)] if source and not check.target.select(elements) else []
    if isinstance(check, CountMatchCheck):
        a, b = check.a.select(elements), check.b.select(elements)
        if a and b and len(a) != len(b):
            counts = (
                f"{len(a)} {check.a.label or check.a.types[0]}, "
                f"{len(b)} {check.b.label or check.b.types[0]}"
            )
            return [_finding(rule, a + b, f"{rule.why_flagged} ({counts})", counts)]
        return []
    if isinstance(check, MissingTermsCheck):
        when = check.when.select(elements)
        return [_finding(rule, when)] if when and not has_term(document_text, check.absent) else []
    if isinstance(check, MixedPatternsCheck):
        return _mixed(rule, check, document_text, pages or {})
    if isinstance(check, ForbiddenSectionsCheck):
        out = []
        for s in check.sections:
            if not has_term(document_text, s.any_terms):
                continue
            page = locate(pages or {}, s.any_terms)
            f = _finding(rule, [], f"{rule.why_flagged} ({s.name})", s.name)
            if page is not None:  # teks bagian itu sendiri adalah bukti, dan halamannya diketahui
                f = replace(
                    f, evidence=[Evidence(f"section:{s.name}", page)], status=Status.AI_SUGGESTED
                )
            out.append(f)
        return out
    present = {e.type for e in elements}
    missing = [
        s
        for s in check.sections
        if not has_term(document_text, s.any_terms) and not present & set(s.satisfied_by_types)
    ]
    return [_finding(rule, [], f"{rule.why_flagged} ({s.name})", s.name) for s in missing]


def _short(text: str, n: int = 70) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _unpaired(
    rule: Rule, check: UnpairedCheck, elements: list[Element], cfg: "Linking | None"
) -> list[RuleFinding]:
    from app.domain.linking import Linking, link_items  # hindari impor melingkar

    sources, targets = check.source.select(elements), check.target.select(elements)
    if not sources or not targets:  # tanpa sasaran sama sekali sudah ditangani aturan "requires"
        return []
    linked = {link.src for link in link_items(sources, targets, cfg or Linking())}
    return [
        _finding(rule, [s], f"{rule.why_flagged} (“{_short(s.content)}”)", _short(s.content, 50))
        for s in sources
        if s.id not in linked
    ]


def run(
    rules: list[Rule],
    elements: list[Element],
    program: str,
    document_text: str = "",
    pages: dict[int, str] | None = None,
    linking: "Linking | None" = None,
) -> list[RuleFinding]:
    return [
        f
        for r in rules
        if r.applies_to(program)
        for f in evaluate(r, elements, document_text, pages, linking)
    ]


def example_elements(example: Example) -> list[Element]:
    return [
        Element(
            id=str(raw.get("id", f"E{i}")),
            type=str(raw["type"]),
            content=str(raw["content"]),
            page=int(raw.get("page", 1)),
        )
        for i, raw in enumerate(example.elements, start=1)
    ]
