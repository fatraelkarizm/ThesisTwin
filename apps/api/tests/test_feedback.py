"""Feedback dosen yang ditempel (chat/catatan bimbingan) dilacak lintas versi."""

from app.domain.feedback import split_feedback
from tests.test_docx import _p, make_docx
from tests.test_e2e_review import _upload
from tests.test_projects_api import client  # noqa: F401  (fixture)

WA = """[29/11/26 10.01] Pak Budi: Selamat pagi
[29/11/26 10.02] Pak Budi: Tujuan kedua belum menjawab rumusan masalah tentang respons siswa
29/11/26, 10.05 - Pak Budi: Instrumen angket respons perlu dijelaskan jumlah butirnya
Mohon desain penelitian ditegaskan apakah ada kelas kontrol"""


def test_split_strips_whatsapp_prefixes_and_greetings():
    assert split_feedback(WA) == [
        "Tujuan kedua belum menjawab rumusan masalah tentang respons siswa",
        "Instrumen angket respons perlu dijelaskan jumlah butirnya",
        "Mohon desain penelitian ditegaskan apakah ada kelas kontrol",
    ]


def _doc(instrument: str) -> bytes:
    return make_docx(
        _p("Rumusan Masalah", "Heading1")
        + _p("1. Bagaimana kemampuan visualisasi spasial siswa kelas X setelah memakai GeoGebra?")
        + _p("Tujuan Penelitian", "Heading1")
        + _p("1. Mengukur kemampuan visualisasi spasial siswa kelas X setelah memakai GeoGebra.")
        + _p("Desain Penelitian", "Heading1")
        + _p("Penelitian ini memakai desain kuasi eksperimen dengan kelas kontrol.")
        + _p("Instrumen Penelitian", "Heading1")
        + _p(instrument)
    )


def test_pasted_feedback_is_anchored_and_tracked_into_the_next_version(client):  # noqa: F811
    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")
    v1 = _upload(client, pid, _doc("Instrumen berupa tes visualisasi spasial dan angket respons."))

    r = client.post(f"/versions/{v1}/feedback", json={"text": WA})
    assert r.status_code == 201, r.text
    items = {f["text"][:9]: f for f in r.json()}
    assert items["Instrumen"]["anchor_type"] == "instrument"
    assert items["Mohon des"]["anchor_type"] == "method"
    assert len(client.get(f"/versions/{v1}/feedback").json()) == 3

    # v2: bagian instrumen direvisi, desain tetap sama.
    revised = "Instrumen berupa tes visualisasi 20 butir dan angket respons 15 butir."
    _upload(client, pid, _doc(revised))
    states = {c["text"][:9]: c["state"] for c in client.get(f"/projects/{pid}/comments").json()}
    assert states["Instrumen"] == "possibly_addressed"
    assert states["Mohon des"] == "not_addressed"

    brief = client.get(f"/projects/{pid}/brief").json()
    assert any("Instrumen angket" in c["text"] for c in brief["comments"])


def test_aliases_and_ordinals_pick_the_intended_element():
    from app.domain.feedback import anchor_feedback
    from app.domain.rules import Element
    from app.services.config import ontology
    from app.services.feedback import _type_names

    els = [
        Element("r1", "research_question", "Bagaimana penalaran siswa membuktikan segitiga?", 3),
        Element("r2", "research_question", "Kesalahan apa yang dilakukan siswa menyusun bukti?", 3),
        Element("t2", "objective", "Mengidentifikasi jenis kesalahan siswa menyusun bukti.", 4),
        Element("p1", "population", "Enam siswa kelas VIII dipilih berdasarkan nilai ulangan.", 7),
    ]
    names, cfg = _type_names(), ontology().linking
    a = anchor_feedback("Pertanyaan kedua perlu dipersempit jenis kesalahannya", els, names, cfg)
    assert a and a.element_id == "r2"
    b = anchor_feedback("Mohon jelaskan alasan memilih enam partisipan", els, names, cfg)
    assert b and b.element_id == "p1"
