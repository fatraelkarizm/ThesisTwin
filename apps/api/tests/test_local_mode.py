"""Mode lokal: tanpa izin AI pihak ketiga, tidak ada teks proyek yang dikirim ke LLM."""

from tests.test_e2e_review import _upload
from tests.test_llm_pipeline import DOC, FakeLLM
from tests.test_projects_api import client  # noqa: F401  (fixture)
from tests.test_topics import RQ1, _doc, _rq_obj


def _install(monkeypatch, fake):
    monkeypatch.setattr("app.llm.provider.configured_client", lambda: fake)
    return fake


def _project(client, **body):  # noqa: F811
    r = client.post("/projects", json={"title": "S", "program": "matematika", **body})
    pid = r.json()["id"]
    client.post(f"/projects/{pid}/consent")
    return r.json(), pid


def test_new_project_is_local_by_default_and_never_calls_the_llm(client, monkeypatch):  # noqa: F811
    fake = _install(monkeypatch, FakeLLM({"elements": []}))
    created, pid = _project(client)
    assert created["ai_allowed"] is False
    r = client.post(f"/projects/{pid}/documents", files={"file": ("p.docx", DOC)})
    assert r.json()["ai_pending"] is False
    vid = r.json()["version"]["id"]
    (finding,) = _rq_obj(client, _upload(client, pid, _doc(RQ1)))
    assert client.post(f"/findings/{finding['id']}/explain").status_code == 403
    assert client.post(f"/versions/{vid}/reextract").json()["ai_pending"] is False
    assert fake.prompts == []  # tidak ada satu panggilan pun


def test_opt_in_and_toggle(client, monkeypatch):  # noqa: F811
    fake = _install(monkeypatch, FakeLLM({"elements": []}))
    created, pid = _project(client, ai_allowed=True)
    assert created["ai_allowed"] is True
    _upload(client, pid, DOC)
    assert len(fake.prompts) == 1

    r = client.patch(f"/projects/{pid}", json={"ai_allowed": False})
    assert r.status_code == 200 and r.json()["ai_allowed"] is False
    _upload(client, pid, _doc(RQ1))
    assert len(fake.prompts) == 1  # dimatikan: tidak ada panggilan baru
