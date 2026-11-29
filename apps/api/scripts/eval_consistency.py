"""Benchmark kesalahan tanam: ThesisTwin vs LLM yang diminta "review konsistensi".

    python -m scripts.eval_consistency [--runs 3] [--workers 6] [--no-llm]

DATA SIMULASI: proposal dibangkitkan dari dua templat bersih, lalu tiap varian ditanami satu jenis
kesalahan yang diketahui. Aturan ThesisTwin dan kesalahan tanam disusun pihak yang sama, jadi set
ini memihak aturan kita; hasilnya bukti arah, bukan klaim umum.

Diukur per sistem: recall kesalahan tanam, alarm palsu (kategori yang dilaporkan tetapi tidak
ditanam), kutipan bukti yang benar-benar ada di halaman, dan konsistensi antar-putaran.
Hanya data sintetis yang dikirim ke LLM.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from app.domain.rules import Element, run
from app.domain.structure import extract_by_structure
from app.domain.verification import verify_quote
from app.llm import provider
from app.llm.openai_compat import LLMError
from app.services import config
from app.services.rules import load_rules

OUT = Path(__file__).resolve().parents[3] / "eval" / "consistency" / "seeded.json"

# Kategori masalah (bahasa yang sama untuk kedua sistem) dan aturan ThesisTwin yang menanganinya.
CATEGORIES: dict[str, tuple[str, list[str]]] = {
    "causal_design": (
        "Pertanyaan/tujuan sebab-akibat (pengaruh, efektivitas) tetapi desainnya tidak mendukung "
        "inferensi kausal (mis. satu kelompok tanpa kontrol)",
        ["R-CAUSAL-01"],
    ),
    "rq_unanswered": (
        "Ada rumusan masalah yang tidak dijawab oleh tujuan penelitian mana pun",
        ["R-RQ-OBJ", "R-RQ-OBJ-PAIR", "R-RQ-OBJ-COUNT"],
    ),
    "variable_no_instrument": (
        "Variabel penelitian disebut tetapi tidak ada instrumen untuk mengukurnya",
        ["R-VAR-INSTR"],
    ),
    "objective_no_analysis": (
        "Tujuan penelitian tidak punya rencana analisis data",
        ["R-OBJ-ANALYSIS"],
    ),
    "comparison_no_test": (
        "Analisis membandingkan kelompok/rata-rata tanpa uji statistik",
        ["R-STAT-TEST"],
    ),
    "overgeneralization": (
        "Klaim/tujuan berlaku luas (mis. seluruh siswa di Indonesia) padahal sampel sempit",
        ["R-CONCL-SCOPE"],
    ),
    "results_in_proposal": (
        "Proposal sudah memuat bab hasil atau kesimpulan",
        ["R-PROPOSAL-RESULTS"],
    ),
    "no_validity_threats": (
        "Desain eksperimen tanpa pembahasan ancaman validitas",
        ["R-VALIDITY-THREATS"],
    ),
    "citation_style_mix": (
        "Gaya sitasi bercampur (mis. [1] dan Penulis, tahun)",
        ["R-CITE-STYLE-MIX"],
    ),
}
RULE_TO_CATEGORY = {r: c for c, (_, rules) in CATEGORIES.items() for r in rules}

# ---- Data -------------------------------------------------------------------------------------

BASES = {
    "A": {
        "topic": "pemecahan masalah",
        "rq": [
            "Bagaimana pengaruh model Problem Based Learning terhadap kemampuan pemecahan masalah "
            "matematis siswa kelas VIII?",
            "Bagaimana perbedaan kemampuan pemecahan masalah matematis antara kelas Problem Based "
            "Learning dan kelas pembelajaran langsung?",
        ],
        "obj": [
            "Menguji pengaruh model Problem Based Learning terhadap kemampuan pemecahan masalah "
            "matematis siswa kelas VIII.",
            "Membandingkan kemampuan pemecahan masalah matematis antara kelas Problem Based "
            "Learning dan kelas pembelajaran langsung.",
        ],
        "design": "Penelitian ini memakai desain kuasi eksperimen nonequivalent control group "
        "dengan kelas eksperimen dan kelas kontrol.",
        "variables": "Variabel bebas dalam penelitian ini adalah model Problem Based Learning. "
        "Variabel terikat dalam penelitian ini adalah kemampuan pemecahan masalah matematis.",
        "population": "Populasi penelitian adalah siswa kelas VIII di dua SMP negeri, dan dua "
        "kelas dipilih secara acak sebagai sampel.",
        "instrument": "Instrumen penelitian berupa tes uraian kemampuan pemecahan masalah "
        "sebanyak lima butir yang telah divalidasi ahli.",
        "analysis": "Analisis data membandingkan rata-rata skor kedua kelas menggunakan uji t "
        "sampel independen setelah uji normalitas.",
        "validity": "Ancaman validitas seperti perbedaan kemampuan awal dikendalikan dengan "
        "prates dan analisis kovarians.",
        "citation": "Pembelajaran berbasis masalah melatih penalaran (Arends, 2012). Penelitian "
        "lain menunjukkan hasil serupa (Hmelo-Silver, 2004).",
    },
    "B": {
        "topic": "visualisasi spasial",
        "rq": [
            "Bagaimana efektivitas pembelajaran berbantuan GeoGebra terhadap kemampuan "
            "visualisasi spasial siswa kelas X?",
            "Bagaimana respons siswa kelas X terhadap pembelajaran geometri berbantuan GeoGebra?",
        ],
        "obj": [
            "Menguji efektivitas pembelajaran berbantuan GeoGebra terhadap kemampuan visualisasi "
            "spasial siswa kelas X.",
            "Mendeskripsikan respons siswa kelas X terhadap pembelajaran geometri berbantuan "
            "GeoGebra.",
        ],
        "design": "Penelitian ini memakai desain kuasi eksperimen pretest-posttest control "
        "group design dengan satu kelas eksperimen dan satu kelas kontrol.",
        "variables": "Variabel bebas dalam penelitian ini adalah pembelajaran berbantuan "
        "GeoGebra. Variabel terikat dalam penelitian ini adalah kemampuan visualisasi spasial.",
        "population": "Populasi penelitian adalah siswa kelas X di tiga SMA negeri, dengan sampel "
        "dua kelas yang dipilih acak berkelompok.",
        "instrument": "Instrumen berupa tes visualisasi spasial dua puluh butir dan angket "
        "respons siswa.",
        "analysis": "Analisis membandingkan rata-rata skor N-gain kedua kelas dengan uji t, lalu "
        "respons siswa dianalisis secara deskriptif.",
        "validity": "Ancaman validitas internal seperti efek prates dicatat dan dikendalikan "
        "dengan jeda waktu yang sama di kedua kelas.",
        "citation": "GeoGebra membantu siswa melihat hubungan antarbangun (Hohenwarter, 2008). "
        "Hasil serupa dilaporkan di SMA (Zengin, 2012).",
    },
}

# Varian: (id, base, kategori yang ditanam, fungsi pengubah)
VARIANTS: list[tuple[str, str, list[str]]] = [
    ("A-bersih", "A", []),
    ("B-bersih", "B", []),
    ("A-causal", "A", ["causal_design"]),
    ("B-rq", "B", ["rq_unanswered"]),
    ("A-instr", "A", ["variable_no_instrument"]),
    ("B-analysis", "B", ["objective_no_analysis"]),
    ("A-test", "A", ["comparison_no_test"]),
    ("B-general", "B", ["overgeneralization"]),
    ("A-results", "A", ["results_in_proposal"]),
    ("B-validity", "B", ["no_validity_threats"]),
    ("A-cite", "A", ["citation_style_mix"]),
]


def _numbered(items: list[str]) -> str:
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def build(base_id: str, seeds: list[str]) -> dict[int, str]:
    b = dict(BASES[base_id])
    rq, obj = list(b["rq"]), list(b["obj"])
    analysis, instrument, validity = b["analysis"], b["instrument"], b["validity"]
    design, population, citation = b["design"], b["population"], b["citation"]
    extra: dict[int, str] = {}
    if "causal_design" in seeds:
        design = "Penelitian ini memakai desain one group pretest posttest tanpa kelompok kontrol."
        validity = "Ancaman validitas dicatat dalam bagian keterbatasan."
    if "rq_unanswered" in seeds:
        rq.append("Bagaimana persepsi guru terhadap penerapan kurikulum merdeka di sekolah?")
    if "variable_no_instrument" in seeds:
        instrument = ""
    if "objective_no_analysis" in seeds:
        analysis = ""
    if "comparison_no_test" in seeds:
        analysis = "Analisis data membandingkan rata-rata skor kedua kelas secara deskriptif."
    if "overgeneralization" in seeds:
        obj[0] = (
            "Menguji efektivitas pembelajaran berbantuan GeoGebra terhadap kemampuan visualisasi "
            "spasial seluruh siswa di Indonesia."
        )
        population = "Sampel penelitian adalah satu kelas X di satu sekolah yang dipilih "
        population += "secara purposive sampling."
    if "results_in_proposal" in seeds:
        extra[12] = (
            "BAB IV HASIL DAN PEMBAHASAN\n4.1 Hasil\nRata-rata skor kelas eksperimen 78 dan kelas "
            "kontrol 70, sehingga model terbukti berpengaruh."
        )
    if "no_validity_threats" in seeds:
        validity = ""
    if "citation_style_mix" in seeds:
        citation += " Studi lain menegaskan hal yang sama [1]. Temuan ini juga konsisten [2]."
    sections3 = [
        ("3.1 Desain Penelitian", design),
        ("3.2 Variabel Penelitian", b["variables"]),
        ("3.3 Populasi dan Sampel", population),
        ("3.4 Instrumen Penelitian", instrument),
        ("3.5 Teknik Analisis Data", analysis),
        ("3.6 Keterbatasan dan Validitas", validity),
    ]
    pages = {
        3: (
            f"I PENDAHULUAN\n1.1 Latar Belakang\nKemampuan {b['topic']} siswa masih rendah "
            "menurut hasil asesmen sekolah, sehingga perlu pembelajaran yang lebih aktif.\n"
            f"1.2 Rumusan Masalah\nRumusan masalah penelitian ini adalah:\n{_numbered(rq)}\n"
            f"1.3 Tujuan Penelitian\nTujuan penelitian ini adalah:\n{_numbered(obj)}\n"
            "1.4 Manfaat Penelitian\nHasil penelitian diharapkan menjadi bahan pertimbangan guru."
        ),
        5: f"II KAJIAN PUSTAKA\n2.1 Landasan Teori\n{citation}",
        8: "III METODE PENELITIAN\n"
        + "\n".join(f"{h}\n{t}" for h, t in sections3 if t),
    }
    pages.update(extra)
    return pages


def dataset() -> list[dict]:
    return [
        {"id": vid, "seeded": seeds, "pages": build(base, seeds)} for vid, base, seeds in VARIANTS
    ]


# ---- Sistem yang dibandingkan -------------------------------------------------------------------


@dataclass
class Report:
    categories: set[str] = field(default_factory=set)
    evidence_ok: int = 0
    evidence_total: int = 0
    failed: bool = False


def thesistwin(pages: dict[int, str]) -> Report:
    """Ekstraksi judul bab + aturan deterministik (tanpa LLM)."""
    extracted = extract_by_structure(pages, config.extraction())
    elements = [Element(f"e{i}", e.type, e.content, e.page) for i, e in enumerate(extracted)]
    text = "\n".join(pages.values())
    findings = run(load_rules(), elements, "matematika", text, pages, config.ontology().linking)
    r = Report()
    for f in findings:
        if cat := RULE_TO_CATEGORY.get(f.rule_id):
            r.categories.add(cat)
        for ev in f.evidence:
            r.evidence_total += 1
            r.evidence_ok += ev.page in pages  # bukti ThesisTwin = halaman elemen/bagian asli
    return r


BASELINE_PROMPT = """Review konsistensi proposal skripsi berikut. Laporkan HANYA masalah yang
benar-benar ada, dari daftar jenis ini (category: arti):
{categories}

Untuk tiap masalah beri kutipan persis dari teks dan nomor halamannya. Jika tidak ada masalah,
kembalikan daftar kosong.
Jawab hanya JSON: {{"issues": [{{"category": "...", "page": 1, "quote": "..."}}]}}

{body}"""


def baseline(pages: dict[int, str]) -> Report:
    client = provider.configured_client()
    if client is None:
        raise SystemExit("LLM belum dikonfigurasi (BASE_URL, API_KEY, LLM_MODEL).")
    cats = "\n".join(f"- {c}: {desc}" for c, (desc, _) in CATEGORIES.items())
    body = "\n\n".join(f"[halaman {n}]\n{t}" for n, t in sorted(pages.items()))
    r = Report()
    try:
        data = json.loads(client.complete_json(BASELINE_PROMPT.format(categories=cats, body=body)))
        issues = data.get("issues", []) if isinstance(data, dict) else []
    except (LLMError, json.JSONDecodeError):
        r.failed = True
        return r
    for issue in issues:
        if not isinstance(issue, dict) or issue.get("category") not in CATEGORIES:
            continue
        r.categories.add(issue["category"])
        r.evidence_total += 1
        page = issue.get("page")
        quote = str(issue.get("quote", ""))
        if isinstance(page, int) and quote and verify_quote(quote, page, pages).ok:
            r.evidence_ok += 1
    return r


# ---- Penilaian -------------------------------------------------------------------------------


def score(name: str, docs: list[dict], runs: list[list[Report]]) -> dict:
    found = expected = false_alarms = clean_alarms = ev_ok = ev_total = same = failed = 0
    clean_docs = sum(1 for d in docs if not d["seeded"])
    for doc, reps in zip(docs, runs, strict=True):
        seeded = set(doc["seeded"])
        for rep in reps:
            failed += rep.failed
            found += len(seeded & rep.categories)
            expected += len(seeded)
            false_alarms += len(rep.categories - seeded)
            clean_alarms += bool(rep.categories) and not seeded
            ev_ok += rep.evidence_ok
            ev_total += rep.evidence_total
        same += len({frozenset(r.categories) for r in reps}) == 1
    n_runs = len(runs[0])
    return {
        "sistem": name,
        "recall": found / expected if expected else 0.0,
        "alarm_palsu_per_dokumen": false_alarms / (len(docs) * n_runs),
        "dokumen_bersih_beralarm": f"{clean_alarms}/{clean_docs * n_runs}",
        "bukti_valid": ev_ok / ev_total if ev_total else 0.0,
        "hasil_sama_antar_putaran": f"{same}/{len(docs)}",
        "panggilan_gagal": failed,
    }


def main() -> None:
    args = sys.argv[1:]
    n_runs = int(args[args.index("--runs") + 1]) if "--runs" in args else 3
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 6
    docs = dataset()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(
            {"label": "DATA SIMULASI. Proposal bangkitan dengan kesalahan tanam; lihat "
             "apps/api/scripts/eval_consistency.py.", "proposals": docs},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"DATA SIMULASI: {len(docs)} proposal ({sum(not d['seeded'] for d in docs)} bersih)\n")

    results = [score("ThesisTwin (aturan)", docs, [[thesistwin(d["pages"])
                                                    for _ in range(n_runs)] for d in docs])]
    if "--no-llm" not in args:
        started = time.monotonic()
        jobs = [(i, d["pages"]) for i, d in enumerate(docs) for _ in range(n_runs)]
        with ThreadPoolExecutor(workers) as pool:
            reports = list(pool.map(lambda job: baseline(job[1]), jobs))
        runs = [reports[i * n_runs : (i + 1) * n_runs] for i in range(len(docs))]
        results.append(score("LLM 'review konsistensi'", docs, runs))
        per_doc = {
            d["id"]: [sorted(r.categories) for r in rs] for d, rs in zip(docs, runs, strict=True)
        }
        print(f"({len(jobs)} panggilan LLM, {time.monotonic() - started:.0f} dtk)\n")
        print("Kategori LLM per dokumen (tiap putaran):")
        for d in docs:
            print(f"  {d['id']:11s} tanam={d['seeded']} -> {per_doc[d['id']]}")
        print()
    for r in results:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
