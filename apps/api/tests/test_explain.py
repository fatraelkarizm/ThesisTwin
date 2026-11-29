"""AI menjelaskan temuan dengan membaca utas topiknya (LLM palsu, tanpa jaringan)."""

import json

import pytest

from app.domain.guardrails import verdict_terms_in
from tests.test_e2e_review import _upload
from tests.test_llm_pipeline import FakeLLM
from tests.test_projects_api import client  # noqa: F401  (fixture)
from tests.test_topics import RQ1, _doc, _rq_obj

GOOD = {
    "explanation": "Kamu pernah menyebut tujuan ada di subbab Sasaran. Pembaca dan penguji "
    "mencari tujuan di judul yang lazim, jadi hubungan keduanya perlu terlihat jelas.",
    "questions": [
        "Apakah judul subbab Sasaran sudah memperlihatkan bahwa isinya tujuan penelitian?"
    ],
}


def test_verdict_terms_are_whole_words():
    assert verdict_terms_in("Desain ini salah.") == ["salah"]
    assert verdict_terms_in("Rumusan masalah sudah ada.") == []  # "masalah" bukan "salah"


@pytest.fixture
def finding(client):  # noqa: F811
    body = {"title": "S", "program": "matematika", "ai_allowed": True}  # izin AI pihak ketiga
    pid = client.post("/projects", json=body).json()["id"]
    client.post(f"/projects/{pid}/consent")
    vid = _upload(client, pid, _doc(RQ1))
    (f,) = _rq_obj(client, vid)
    client.post(
        f"/findings/{f['id']}/notes",
        json={"text": "Tujuan ada di subbab Sasaran. HP 081234567890."},
    )
    return f


def _install(monkeypatch, fake):
    monkeypatch.setattr("app.llm.provider.configured_client", lambda: fake)
    return fake


def test_explanation_reads_thread_and_is_stored_as_ai_note(client, finding, monkeypatch):  # noqa: F811
    fake = _install(monkeypatch, FakeLLM(GOOD))
    r = client.post(f"/findings/{finding['id']}/explain")
    assert r.status_code == 201, r.text
    note = r.json()
    assert note["author"] == "ai" and note["kind"] == "explanation" and note["ai_generated"]
    assert GOOD["questions"][0] in note["text"]

    prompt = fake.prompts[0]
    assert "Tujuan ada di subbab Sasaran." in prompt  # memori utas ikut dibaca
    assert "081234567890" not in prompt  # tetap diredaksi
    assert RQ1 in prompt  # kutipan bukti
    thread = client.get(f"/findings/{finding['id']}/topic").json()["notes"]
    assert thread[-1]["kind"] == "explanation"


def test_verdict_output_is_rejected_and_not_stored(client, finding, monkeypatch):  # noqa: F811
    bad = {
        "explanation": "Rumusan masalahmu salah karena tidak ada tujuan.",
        "questions": ["Mengapa?"],
    }
    _install(monkeypatch, FakeLLM(bad))
    r = client.post(f"/findings/{finding['id']}/explain")
    assert r.status_code == 502
    kinds = [n["kind"] for n in client.get(f"/findings/{finding['id']}/topic").json()["notes"]]
    assert "explanation" not in kinds


def test_without_llm_explain_is_unavailable(client, finding):  # noqa: F811
    assert client.post(f"/findings/{finding['id']}/explain").status_code == 503


def test_fake_llm_reply_shape():
    assert json.loads(json.dumps(GOOD))["questions"][0].endswith("?")
