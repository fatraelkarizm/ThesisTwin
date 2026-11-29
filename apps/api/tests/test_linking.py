"""Pencocokan per butir: rumusan masalah ke tujuan (domain/linking.py), tanpa LLM."""

from app.domain.linking import Linking, link_items, stem
from app.domain.rules import Element
from app.services.config import ontology


def E(id_, type_, content):
    return Element(id_, type_, content, 6)


def _cfg() -> Linking:
    return ontology().linking


def test_light_stemming_joins_word_families():
    assert stem("mengukur") == stem("pengukuran") == "ukur"
    assert stem("membandingkan") == stem("perbandingan") == "banding"
    assert stem("efisiensi") == "efisiensi"


# Kasus dari proposal Fatra (Metodologi Penelitian): tiga RM, empat tujuan.
RQS = [
    E("r1", "research_question", "Bagaimana besaran emisi karbon dan konsumsi energi yang "
      "dihasilkan oleh model Deep Learning (BERT dan DistilBERT) selama proses pelatihan?"),
    E("r2", "research_question", "Apa temuan hasil dari setiap tahapan metodologi CRISP-DM dalam "
      "konteks analisis perbandingan emisi karbon?"),
    E("r3", "research_question", "Model manakah yang terbukti paling efisien dari segi jejak "
      "karbon tanpa mengorbankan kinerja akurasi?"),
]
OBJS = [
    E("t1", "objective", "Mengukur dan membandingkan total emisi karbon serta konsumsi energi "
      "antara model heavyweight (BERT) dan model lightweight (DistilBERT)."),
    E("t2", "objective", "Mengimplementasikan tahapan CRISP-DM secara sistematis dalam konteks "
      "pengukuran emisi karbon model Deep Learning."),
    E("t3", "objective", "Mengidentifikasi model yang memiliki efisiensi karbon terbaik dengan "
      "tetap mempertahankan kinerja yang optimal."),
    E("t4", "objective", "Memberikan rekomendasi penerapan praktik Green AI bagi peneliti."),
]


def test_each_question_links_to_the_objective_that_answers_it():
    best = {}
    for link in link_items(RQS, OBJS, _cfg()):
        if link.src not in best or link.score > best[link.src].score:
            best[link.src] = link
    assert {s: link.dst for s, link in best.items()} == {"r1": "t1", "r2": "t2", "r3": "t3"}
    assert "konsumsi" in best["r1"].shared and "energi" in best["r1"].shared


def test_unrelated_question_has_no_link():
    lonely = E("r9", "research_question", "Bagaimana persepsi guru terhadap kurikulum merdeka?")
    assert link_items([lonely], OBJS, _cfg()) == []


def test_unpaired_rule_flags_only_the_unanswered_question():
    from app.domain.rules import run
    from app.services.rules import load_rules

    lonely = E("r9", "research_question", "Bagaimana persepsi guru terhadap kurikulum merdeka?")
    findings = run(load_rules(), RQS + [lonely] + OBJS, "matematika", linking=_cfg())
    unpaired = [f for f in findings if f.rule_id == "R-RQ-OBJ-PAIR"]
    assert len(unpaired) == 1
    assert [e.element for e in unpaired[0].evidence] == ["r9"]
    assert unpaired[0].suggested_clarification.endswith("?")


def test_common_words_alone_do_not_pair_every_item():
    rqs = [
        E("r1", "research_question", "Bagaimana kemampuan penalaran matematis siswa kelas VIII "
          "dalam membuktikan sifat segitiga?"),
        E("r2", "research_question", "Kesalahan apa saja yang paling sering dilakukan siswa ketika "
          "menyusun bukti?"),
    ]
    objs = [
        E("t1", "objective", "Menganalisis kemampuan penalaran matematis siswa kelas VIII dalam "
          "membuktikan sifat segitiga."),
        E("t2", "objective", "Mengidentifikasi jenis kesalahan siswa ketika menyusun bukti."),
    ]
    assert {(link.src, link.dst) for link in link_items(rqs, objs, _cfg())} == {
        ("r1", "t1"),
        ("r2", "t2"),
    }
