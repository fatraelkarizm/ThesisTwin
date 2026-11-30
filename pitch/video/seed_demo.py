"""Bangun proyek demo DATA SIMULASI untuk video pitch lewat API yang sedang jalan.

Pakai: cd apps/api && .venv/Scripts/python.exe ../../pitch/video/seed_demo.py "$(pwd)"
"""


import json
import sys
import time
import urllib.request
import uuid

sys.path.insert(0, sys.argv[1])  # apps/api, untuk helper DOCX test
from tests.test_docx import _p, make_docx  # noqa: E402

API = "http://localhost:8000"
TOKEN: list[str] = []


def call(method, path, body=None, file=None):
    headers, data = {"User-Agent": "demo-seed"}, None
    if TOKEN:
        headers["X-Project-Token"] = TOKEN[0]
    if file:
        b = uuid.uuid4().hex
        data = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{file[0]}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n").encode() + file[1] + f"\r\n--{b}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={b}"
    elif body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=300) as r:
        t = r.read().decode()
        return json.loads(t) if t else None


def doc(design: str, instrument: str, rq3: bool) -> bytes:
    rqs = [
        "Bagaimana pengaruh pembelajaran berbantuan GeoGebra terhadap kemampuan visualisasi spasial siswa kelas X?",
        "Bagaimana respons siswa kelas X terhadap pembelajaran geometri berbantuan GeoGebra?",
    ] + (["Bagaimana persepsi guru terhadap penerapan kurikulum merdeka di sekolah?"] if rq3 else [])
    objs = [
        "Menguji pengaruh pembelajaran berbantuan GeoGebra terhadap kemampuan visualisasi spasial siswa kelas X.",
        "Mendeskripsikan respons siswa kelas X terhadap pembelajaran geometri berbantuan GeoGebra.",
    ]
    body = (
        _p("BAB I PENDAHULUAN", "Heading1")
        + _p("Latar Belakang", "Heading2")
        + _p("Kemampuan visualisasi spasial siswa SMA masih rendah menurut asesmen sekolah.")
        + _p("Rumusan Masalah", "Heading2")
        + "".join(_p(f"{i}. {q}") for i, q in enumerate(rqs, 1))
        + _p("Tujuan Penelitian", "Heading2")
        + "".join(_p(f"{i}. {o}") for i, o in enumerate(objs, 1))
        + _p("Manfaat Penelitian", "Heading2")
        + _p("Hasil penelitian diharapkan membantu guru memilih media pembelajaran geometri.")
        + _p("BAB II KAJIAN PUSTAKA", "Heading1")
        + _p("GeoGebra membantu siswa melihat hubungan antarbangun (Hohenwarter, 2008).")
        + _p("BAB III METODE PENELITIAN", "Heading1")
        + _p("Desain Penelitian", "Heading2") + _p(design)
        + _p("Variabel Penelitian", "Heading2")
        + _p("Variabel bebas dalam penelitian ini adalah pembelajaran berbantuan GeoGebra. "
             "Variabel terikat dalam penelitian ini adalah kemampuan visualisasi spasial.")
        + _p("Populasi dan Sampel", "Heading2")
        + _p("Populasi penelitian adalah siswa kelas X di tiga SMA negeri dengan sampel dua kelas.")
        + _p("Instrumen Penelitian", "Heading2") + _p(instrument)
        + _p("Teknik Analisis Data", "Heading2")
        + _p("Analisis membandingkan rata-rata skor kedua kelas dengan uji t sampel independen.")
        + _p("Ancaman validitas dicatat dan dikendalikan dengan jeda waktu yang sama.")
    )
    return make_docx(body)


created = call("POST", "/projects", {"title": "Proposal Skripsi GeoGebra (simulasi)", "program": "matematika",
                                      "ai_allowed": True})
TOKEN.append(created["access_token"])
pid = created["id"]
call("POST", f"/projects/{pid}/consent")
v1 = call("POST", f"/projects/{pid}/documents", file=("proposal-v1.docx", doc(
    "Penelitian ini memakai desain one group pretest posttest tanpa kelompok kontrol.",
    "Instrumen berupa tes visualisasi spasial dan angket respons siswa.", rq3=True)))["version"]["id"]
for _ in range(60):  # tunggu pembacaan AI latar belakang (data sintetis)
    st = [v for v in call("GET", f"/projects/{pid}/versions") if v["id"] == v1][0]["ai_status"]
    if st != "running":
        break
    time.sleep(5)
findings = call("GET", f"/versions/{v1}/findings")
print("v1 findings:", [f["rule_id"] for f in findings])
call("POST", f"/versions/{v1}/feedback", {"text": (
    "[28/11/26 09.12] Pak Dosen: Desain penelitian perlu kelas kontrol kalau mau menyimpulkan pengaruh\n"
    "[28/11/26 09.13] Pak Dosen: Ok\n"
    "[28/11/26 09.15] Pak Dosen: Instrumen angket respons perlu dijelaskan jumlah butirnya\n"
    "[28/11/26 09.16] Pak Dosen: Pertanyaan ketiga tentang kurikulum merdeka keluar dari fokus penelitian")})
sections = [f for f in findings if f["rule_id"] == "R-SECTIONS-UMUM"]
for f in sections:
    call("POST", f"/findings/{f['id']}/status", {"target": "rejected",
         "note": "Bagian ini ada, hanya judulnya mengikuti templat jurusan."})
causal = [f for f in findings if f["rule_id"] == "R-CAUSAL-01"]
if causal:
    try:
        call("POST", f"/findings/{causal[0]['id']}/explain")
    except Exception as e:  # noqa: BLE001
        print("explain gagal:", e)
v2 = call("POST", f"/projects/{pid}/documents", file=("proposal-v2.docx", doc(
    "Penelitian ini memakai desain kuasi eksperimen pretest-posttest control group design.",
    "Instrumen berupa tes visualisasi spasial 20 butir dan angket respons 15 butir.", rq3=False)))["version"]["id"]
for _ in range(60):
    st = [v for v in call("GET", f"/projects/{pid}/versions") if v["id"] == v2][0]["ai_status"]
    if st != "running":
        break
    time.sleep(5)
call("POST", f"/versions/{v2}/stress-test")
share = call("POST", f"/projects/{pid}/share")
print(json.dumps({"pid": pid, "token": TOKEN[0], "v1": v1, "v2": v2, "share": share["token"],
                  "causal": causal[0]["id"] if causal else None}))
