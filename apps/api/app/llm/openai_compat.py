"""Adapter LLM untuk API berformat OpenAI (`POST {base}/chat/completions`), ADR-003.

Memakai pustaka standar agar tidak menambah dependensi. Satu-satunya tempat kode memanggil LLM;
teks yang masuk ke sini harus sudah diredaksi (services/extraction.py).
"""

import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

SYSTEM = (
    "Kamu mengekstrak elemen penelitian dari proposal skripsi berbahasa Indonesia. "
    "Kamu tidak menulis, menilai, atau memperbaiki isi skripsi. Jawab hanya JSON."
)


class LLMError(RuntimeError):
    """Panggilan gagal (jaringan, kunci, kuota, format). Pemanggil jatuh ke ekstraksi tanpa LLM."""


Opener = Callable[[urllib.request.Request, float], Any]


def _urlopen(req: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310 (URL dari setelan server)


class OpenAICompatClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_s: float = 60.0,
        opener: Opener = _urlopen,
    ) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout_s = timeout_s
        self._open = opener

    def complete_json(self, prompt: str) -> str:
        body = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
        }
        req = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                # User-Agent bawaan urllib diblokir sebagian gateway (Cloudflare error 1010).
                "User-Agent": "ThesisTwin/0.1",
            },
            method="POST",
        )
        started = time.monotonic()
        try:
            with self._open(req, self.timeout_s) as res:
                data = json.loads(res.read())
        except urllib.error.HTTPError as exc:
            # Isi respons error bisa memuat potongan prompt; cukup kode status yang dicatat.
            raise LLMError(f"LLM HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise LLMError(f"LLM tidak bisa dihubungi: {type(exc).__name__}") from None
        finally:
            elapsed_ms = (time.monotonic() - started) * 1000
            log.info("llm call model=%s latency_ms=%d", self.model, elapsed_ms)
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError):
            raise LLMError("LLM mengembalikan format yang tidak dikenal") from None
