"""Ekstraksi LLM di alur unggah (ADR-003), memakai LLM palsu. Tidak ada panggilan jaringan."""

import json
import urllib.error

import pytest

from app.db.models import AuditLog
from app.llm.openai_compat import LLMError, OpenAICompatClient
from tests.test_docx import _p, make_docx
from tests.test_e2e_review import _upload
from tests.test_projects_api import client  # noqa: F401  (fixture)

RQ = "Bagaimana kemampuan representasi matematis siswa kelas VIII?"
METHOD = "Penelitian ini memakai survei deskriptif pada 30 siswa."
DOC = make_docx(
    _p("Rumusan Masalah", "Heading1")
    + _p(RQ)
    + _p("Rencana Kerja", "Heading1")  # judul tak baku: tidak tertangkap ekstraksi judul bab
    + _p(METHOD + " Hubungi 081234567890.")
    + _p("Daftar Pustaka", "Heading1")
    + _p("Sugiyono. (2019). Metode penelitian. Alfabeta.")
)


class FakeLLM:
    def __init__(self, reply: dict | Exception) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def complete_json(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if isinstance(self.reply, Exception):
            raise self.reply
        return json.dumps(self.reply)


def _el(type_: str, quote: str, page: int) -> dict:
    return {
        "element_type": type_,
        "content": quote,
        "quote": quote,
        "page": page,
        "confidence": 0.8,
    }


def _project(client):  # noqa: F811
    body = {"title": "S", "program": "matematika", "ai_allowed": True}  # izin AI pihak ketiga
    pid = client.post("/projects", json=body).json()["id"]
    client.post(f"/projects/{pid}/consent")
    return pid


@pytest.fixture
def use_llm(monkeypatch):
    def install(fake: FakeLLM) -> FakeLLM:
        monkeypatch.setattr("app.llm.provider.configured_client", lambda: fake)
        return fake

    return install


def test_verified_llm_element_is_added_as_ai_and_fake_quote_is_dropped(client, use_llm):  # noqa: F811
    fake = use_llm(
        FakeLLM(
            {
                "elements": [
                    _el("method", METHOD, 2),
                    _el("analysis", "Data dianalisis dengan uji t berpasangan.", 2),  # karangan
                    _el("research_question", RQ, 1),  # sudah ada dari judul bab
                    _el("hasil", RQ, 1),  # tipe di luar ontologi
                ]
            }
        )
    )
    vid = _upload(client, _project(client), DOC)
    els = client.get(f"/versions/{vid}/elements").json()
    assert sorted((e["type"], e["source"]) for e in els) == [
        ("method", "ai"),
        ("research_question", "auto"),
    ]
    method = next(e for e in els if e["type"] == "method")
    assert method["verified"] and method["status"] == "ai_suggested"

    prompt = fake.prompts[0]
    assert "081234567890" not in prompt  # diredaksi sebelum dikirim
    assert "Alfabeta" not in prompt  # daftar pustaka tidak dikirim
    assert "method:" in prompt  # jenis elemen dari ontologi


def test_llm_failure_falls_back_to_heading_extraction(client, use_llm):  # noqa: F811
    from app.db.session import get_session
    from app.main import app

    use_llm(FakeLLM(LLMError("LLM HTTP 401")))
    vid = _upload(client, _project(client), DOC)
    assert [e["type"] for e in client.get(f"/versions/{vid}/elements").json()] == [
        "research_question"
    ]
    session = next(app.dependency_overrides[get_session]())  # sesi database test, bukan asli
    row = session.query(AuditLog).filter_by(action="llm_extraction", entity_id=vid).one()
    assert json.loads(row.meta_json)["failed"] is True


def test_reextract_with_llm_does_not_duplicate(client, use_llm):  # noqa: F811
    use_llm(FakeLLM({"elements": [_el("method", METHOD, 2)]}))
    vid = _upload(client, _project(client), DOC)
    assert client.post(f"/versions/{vid}/reextract").json()["added"] == 0


class _Res:
    def __init__(self, body: dict) -> None:
        self.body = json.dumps(body).encode()

    def read(self) -> bytes:
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_adapter_sends_openai_compatible_request():
    seen = {}

    def opener(req, timeout):
        seen.update(
            url=req.full_url,
            auth=req.headers["Authorization"],
            agent=req.get_header("User-agent"),
            body=json.loads(req.data),
        )
        return _Res({"choices": [{"message": {"content": '{"elements": []}'}}]})

    c = OpenAICompatClient("https://llm.example/v1/", "k-123", "model-x", opener=opener)
    assert c.complete_json("halo") == '{"elements": []}'
    assert seen["url"] == "https://llm.example/v1/chat/completions"
    assert seen["auth"] == "Bearer k-123"
    assert seen["agent"] == "ThesisTwin/0.1"  # bukan Python-urllib (diblokir Cloudflare)
    assert seen["body"]["model"] == "model-x" and seen["body"]["temperature"] == 0
    assert seen["body"]["response_format"] == {"type": "json_object"}


def test_adapter_error_hides_response_body():
    def opener(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

    c = OpenAICompatClient("https://llm.example/v1", "rahasia", "m", opener=opener)
    with pytest.raises(LLMError) as err:
        c.complete_json("teks proposal")
    assert str(err.value) == "LLM HTTP 401" and "rahasia" not in str(err.value)


def test_upload_returns_before_llm_and_status_tracks_the_background_job(client, use_llm):  # noqa: F811
    use_llm(FakeLLM({"elements": [_el("method", METHOD, 2)]}))
    pid = _project(client)
    r = client.post(f"/projects/{pid}/documents", files={"file": ("p.docx", DOC)})
    body = r.json()
    assert body["ai_pending"] is True and body["auto_elements"] == 1  # judul bab saja di request
    # TestClient menjalankan pekerjaan latar belakang setelah respons dikirim.
    (version,) = client.get(f"/projects/{pid}/versions").json()
    assert version["ai_status"] == "done"
    types = {e["type"] for e in client.get(f"/versions/{version['id']}/elements").json()}
    assert types == {"research_question", "method"}


def test_failed_llm_job_marks_version_failed(client, use_llm):  # noqa: F811
    use_llm(FakeLLM(LLMError("LLM HTTP 500")))
    pid = _project(client)
    _upload(client, pid, DOC)
    (version,) = client.get(f"/projects/{pid}/versions").json()
    assert version["ai_status"] == "failed"
