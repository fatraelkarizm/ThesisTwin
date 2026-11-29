"""Kunci akses proyek: tanpa kunci yang cocok, data proyek tidak bisa dibaca atau diubah."""

from app.db.models import Project
from tests.test_e2e_review import _upload
from tests.test_projects_api import client  # noqa: F401  (fixture)
from tests.test_topics import RQ1, _doc, _rq_obj

NONE = {"X-Project-Token": ""}
WRONG = {"X-Project-Token": "kunci-salah"}


def _project(client):  # noqa: F811
    r = client.post("/projects", json={"title": "S", "program": "matematika"})
    assert r.status_code == 201 and r.json()["access_token"]
    pid = r.json()["id"]
    client.post(f"/projects/{pid}/consent")
    return pid


def test_every_project_resource_needs_the_key(client):  # noqa: F811
    pid = _project(client)
    vid = _upload(client, pid, _doc(RQ1))
    (finding,) = _rq_obj(client, vid)
    qid = client.post(f"/versions/{vid}/stress-test").json()[0]["id"]

    protected = [
        ("GET", f"/projects/{pid}"),
        ("GET", f"/projects/{pid}/versions"),
        ("GET", f"/versions/{vid}/elements"),
        ("GET", f"/versions/{vid}/findings"),
        ("GET", f"/findings/{finding['id']}/topic"),
        ("POST", f"/stress-questions/{qid}/answer"),
        ("DELETE", f"/projects/{pid}"),
    ]
    for method, url in protected:
        for headers in (NONE, WRONG):
            kwargs = {"json": {"answer": "x"}} if "answer" in url else {}
            r = client.request(method, url, headers=headers, **kwargs)
            assert r.status_code == 403, (method, url, r.status_code)
    assert client.get(f"/projects/{pid}").status_code == 200  # pemilik tetap bisa


def test_key_of_project_a_does_not_open_project_b(client):  # noqa: F811
    a = _project(client)
    token_a = client.tokens[-1]
    b = _project(client)
    assert client.get(f"/projects/{b}", headers={"X-Project-Token": token_a}).status_code == 403
    assert client.get(f"/projects/{a}", headers={"X-Project-Token": token_a}).status_code == 200


def test_supervisor_link_works_without_project_key(client):  # noqa: F811
    pid = _project(client)
    _upload(client, pid, _doc(RQ1))
    token = client.post(f"/projects/{pid}/share").json()["token"]
    assert client.get(f"/share/{token}", headers=NONE).status_code == 200


def test_legacy_project_without_key_stays_open(client):  # noqa: F811
    from app.db.session import get_session
    from app.main import app

    pid = _project(client)
    session = next(app.dependency_overrides[get_session]())
    session.get(Project, pid).access_hash = None
    session.commit()
    assert client.get(f"/projects/{pid}", headers=NONE).status_code == 200
