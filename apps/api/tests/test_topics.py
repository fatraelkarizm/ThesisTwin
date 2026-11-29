"""Memori per topik (temuan yang sama lintas versi berbagi satu utas catatan)."""

from app.domain.topics import should_reraise, topic_key
from tests.test_docx import _p, make_docx
from tests.test_e2e_review import _upload
from tests.test_projects_api import client  # noqa: F401  (fixture)

RQ1 = "Bagaimana kemampuan representasi matematis siswa kelas VIII?"
RQ2 = "Bagaimana kemampuan representasi visual siswa kelas VIII pada materi fungsi?"


def _doc(rq: str, extra: str = "") -> bytes:
    return make_docx(_p("Rumusan Masalah", "Heading1") + _p(rq) + _p(extra or "Catatan awal."))


def test_topic_key_ignores_case_and_spacing():
    assert topic_key("R-RQ-OBJ", "Tidak  ada Tujuan.") == topic_key("R-RQ-OBJ", "tidak ada tujuan")
    assert topic_key("R-RQ-OBJ", "a") != topic_key("R-VAR-INSTR", "a")


def test_reraise_only_when_related_text_changed():
    assert not should_reraise(["Bagaimana X?"], ["bagaimana  x?"])
    assert should_reraise(["Bagaimana X?"], ["Bagaimana Y?"])
    assert should_reraise([], ["Bagaimana Y?"])
    assert not should_reraise([], [])  # temuan tingkat dokumen yang tetap sama


def _rq_obj(client, vid):  # noqa: F811
    return [f for f in client.get(f"/versions/{vid}/findings").json() if f["rule_id"] == "R-RQ-OBJ"]


def test_rejected_finding_is_remembered_across_versions(client):  # noqa: F811
    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")

    v1 = _upload(client, pid, _doc(RQ1))
    (f1,) = _rq_obj(client, v1)
    r = client.post(
        f"/findings/{f1['id']}/status",
        json={"target": "rejected", "note": "Tujuan ada di subbab Sasaran."},
    )
    assert r.status_code == 200, r.text

    # v2: rumusan masalah sama -> tidak dimunculkan lagi, utas mencatat alasannya.
    v2 = _upload(client, pid, _doc(RQ1, "Catatan revisi."))
    assert _rq_obj(client, v2) == []
    notes = client.get(f"/findings/{f1['id']}/topic").json()["notes"]
    texts = [n["text"] for n in notes]
    assert any("Tujuan ada di subbab Sasaran." in t for t in texts)
    assert any("tidak dimunculkan lagi di v2" in t for t in texts)
    assert [n["author"] for n in notes if n["kind"] == "note"] == ["student"]

    # v3: rumusan masalah berubah -> muncul lagi, utas yang sama.
    v3 = _upload(client, pid, _doc(RQ2))
    (f3,) = _rq_obj(client, v3)
    thread = client.get(f"/findings/{f3['id']}/topic").json()
    assert thread["topic"]["id"] == client.get(f"/findings/{f1['id']}/topic").json()["topic"]["id"]
    assert any("muncul lagi di v3" in n["text"] for n in thread["notes"])


def test_student_and_supervisor_notes_and_project_isolation(client):  # noqa: F811
    ids = []
    for t in ("A", "B"):
        pid = client.post("/projects", json={"title": t, "program": "matematika"}).json()["id"]
        client.post(f"/projects/{pid}/consent")
        ids.append(pid)
    va = _upload(client, ids[0], _doc(RQ1))
    (fa,) = _rq_obj(client, va)

    r = client.post(f"/findings/{fa['id']}/notes", json={"text": "Akan saya diskusikan."})
    assert r.status_code == 201 and r.json()["author"] == "student"

    token_a = client.post(f"/projects/{ids[0]}/share").json()["token"]
    r = client.post(f"/share/{token_a}/findings/{fa['id']}/notes", json={"text": "Setuju."})
    assert r.status_code == 201 and r.json()["author"] == "supervisor"
    shared = client.get(f"/share/{token_a}/findings/{fa['id']}/topic").json()
    assert [n["text"] for n in shared["notes"] if n["kind"] == "note"] == [
        "Akan saya diskusikan.",
        "Setuju.",
    ]

    token_b = client.post(f"/projects/{ids[1]}/share").json()["token"]
    assert client.post(
        f"/share/{token_b}/findings/{fa['id']}/notes", json={"text": "x"}
    ).status_code == 404
    assert client.post(f"/findings/{fa['id']}/notes", json={"text": "  "}).status_code == 422


def test_deleting_project_deletes_its_topics(client):  # noqa: F811
    from app.db.models import TopicNoteRow, TopicRow
    from app.db.session import get_session
    from app.main import app

    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")
    vid = _upload(client, pid, _doc(RQ1))
    (f,) = _rq_obj(client, vid)
    client.post(f"/findings/{f['id']}/notes", json={"text": "catatan"})
    assert client.delete(f"/projects/{pid}").status_code in (200, 204)

    session = next(app.dependency_overrides[get_session]())
    assert session.query(TopicRow).count() == 0
    assert session.query(TopicNoteRow).count() == 0


def test_rejection_reason_becomes_a_defense_question(client):  # noqa: F811
    pid = client.post("/projects", json={"title": "S", "program": "matematika"}).json()["id"]
    client.post(f"/projects/{pid}/consent")
    v1 = _upload(client, pid, _doc(RQ1))
    (f1,) = _rq_obj(client, v1)
    client.post(
        f"/findings/{f1['id']}/status",
        json={"target": "rejected", "note": "Tujuan ada di subbab Sasaran."},
    )
    v2 = _upload(client, pid, _doc(RQ1, "Catatan revisi."))  # temuan tidak muncul lagi di v2
    qs = client.post(f"/versions/{v2}/stress-test").json()
    defense = [q for q in qs if q["kind"] == "defense"]
    assert len(defense) == 1
    assert "Tujuan ada di subbab Sasaran." in defense[0]["text"]
    assert defense[0]["text"].rstrip().endswith("?")
