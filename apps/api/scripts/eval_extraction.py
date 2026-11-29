"""Bandingkan ekstraksi "judul bab saja" vs "judul bab + LLM" pada set berlabel.

    python -m scripts.eval_extraction [path.json] [--no-llm]

Memanggil LLM sungguhan bila dikonfigurasi (ADR-003), jadi hanya dijalankan manual, bukan di
pytest. Data uji harus berlabel; hasil mencetak skor per jenis elemen dan per proposal.
Elemen tebakan dianggap cocok dengan kunci bila jenisnya sama dan kutipan ternormalisasi saling
memuat (aturan dedup yang sama dengan services/pipeline.py).
"""

import json
import sys
import time
from pathlib import Path

from app.domain.metrics import Item, Score, score_extraction
from app.domain.rules import normalize
from app.domain.structure import extract_by_structure, llm_chunks
from app.domain.verification import Verdict
from app.llm import provider
from app.llm.openai_compat import LLMError
from app.services import config
from app.services.extraction import extract_elements

DEFAULT = Path(__file__).resolve().parents[3] / "eval" / "extraction" / "synthetic.json"

Candidate = tuple[str, str, int]  # type, quote, page


def heading_only(pages: dict[int, str]) -> list[Candidate]:
    return [(e.type, e.quote, e.page) for e in extract_by_structure(pages, config.extraction())]


def llm_raw(pages: dict[int, str], stats: dict[str, float]) -> list[tuple[Candidate, bool]]:
    """Semua elemen jawaban LLM (satu panggilan per potongan) + apakah kutipannya terverifikasi."""
    client = provider.configured_client()
    if client is None:
        raise SystemExit("LLM belum dikonfigurasi (BASE_URL, API_KEY, LLM_MODEL).")
    types = config.ontology().llm_types()
    out: list[tuple[Candidate, bool]] = []
    for chunk in llm_chunks(pages, config.extraction()):
        started = time.monotonic()
        try:
            report = extract_elements(client, chunk, types=types)
        except LLMError as exc:
            stats["errors"] += 1
            print(f"  LLM gagal: {exc}")
            continue
        stats["seconds"] += time.monotonic() - started
        stats["calls"] += 1
        for v in report.elements:
            ok = v.verdict is Verdict.VERIFIED
            stats["raw"] += 1
            stats["raw_verified"] += ok
            out.append(((v.element.element_type, v.element.quote, v.element.page), ok))
    return out


def llm_only(raw: list[tuple[Candidate, bool]]) -> list[Candidate]:
    """Baseline: jawaban LLM apa adanya, tanpa judul bab dan tanpa verifikasi kutipan."""
    out: list[Candidate] = []
    for cand, _ in raw:
        if not any(_same(cand, c) for c in out):
            out.append(cand)
    return out


def with_llm(base: list[Candidate], raw: list[tuple[Candidate, bool]]) -> list[Candidate]:
    """Pipeline aplikasi: judul bab + elemen LLM yang kutipannya terverifikasi."""
    out = list(base)
    for cand, ok in raw:
        if ok and not any(_same(cand, c) for c in out):
            out.append(cand)
    return out


def _same(a: Candidate, b: Candidate) -> bool:
    qa, qb = normalize(a[1]), normalize(b[1])
    return a[0] == b[0] and (qa in qb or qb in qa)


def _items(pred: list[Candidate], gold: list[Candidate], tag: str) -> tuple[set[Item], set[Item]]:
    """Tebakan yang cocok dengan kunci memakai id kunci itu; sisanya jadi item salah tebak."""
    gold_items = {(g[0], f"{tag}:g{i}") for i, g in enumerate(gold)}
    pred_items: set[Item] = set()
    for j, p in enumerate(pred):
        hit = next((i for i, g in enumerate(gold) if _same(p, g)), None)
        pred_items.add((p[0], f"{tag}:g{hit}" if hit is not None else f"{tag}:p{j}"))
    return pred_items, gold_items


def _fmt(s: Score) -> str:
    return f"P {s.precision:.2f}  R {s.recall:.2f}  F1 {s.f1:.2f}  (tp {s.tp} fp {s.fp} fn {s.fn})"


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    use_llm = "--no-llm" not in sys.argv
    data = json.loads(Path(args[0] if args else DEFAULT).read_text(encoding="utf-8"))
    print(data["label"], "\n")

    modes = ["heading"] + (["llm-only", "heading+llm"] if use_llm else [])
    totals: dict[str, tuple[set[Item], set[Item]]] = {m: (set(), set()) for m in modes}
    stats = {"calls": 0.0, "seconds": 0.0, "raw": 0.0, "raw_verified": 0.0, "errors": 0.0}
    for prop in data["proposals"]:
        pages = {int(k): v for k, v in prop["pages"].items()}
        gold = [(g["type"], g["quote"], g["page"]) for g in prop["gold"]]
        for g in gold:  # kunci harus benar-benar ada di teks
            assert normalize(g[1]) in normalize(pages[g[2]]), (prop["id"], g)
        print(f"== {prop['id']}: {prop['note']}")
        base = heading_only(pages)
        preds = {"heading": base}
        if use_llm:
            raw = llm_raw(pages, stats)
            preds["llm-only"] = llm_only(raw)
            preds["heading+llm"] = with_llm(base, raw)
        for m in modes:
            p_items, g_items = _items(preds[m], gold, prop["id"])
            totals[m][0].update(p_items)
            totals[m][1].update(g_items)
            print(f"  {m:12s} {_fmt(score_extraction(p_items, g_items)['ALL'])}")

    print("\n== Total per jenis elemen")
    for m in modes:
        scores = score_extraction(*totals[m])
        print(f"[{m}]")
        for t, s in scores.items():
            print(f"  {t:18s} {_fmt(s)}")
    if use_llm:
        print(
            f"\nLLM: {stats['calls']:.0f} panggilan, rata-rata "
            f"{stats['seconds'] / max(stats['calls'], 1):.1f} dtk, "
            f"kutipan LLM mentah yang benar-benar ada di halaman: "
            f"{stats['raw_verified']:.0f}/{stats['raw']:.0f}, "
            f"{stats['errors']:.0f} gagal"
        )


if __name__ == "__main__":
    main()
