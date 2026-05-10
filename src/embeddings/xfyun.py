from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import struct
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib import error, parse, request

from langchain_core.embeddings import Embeddings


class XFYunEmbeddings(Embeddings):
    def __init__(
        self,
        app_id: str,
        api_key: str,
        api_secret: str,
        *,
        base_url: str = "https://emb-cn-huabei-1.xf-yun.com/",
        dimensions: int = 2560,
    ) -> None:
        self.app_id = app_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_single(text, domain="para") for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_single(text, domain="query")

    def _embed_single(self, text: str, *, domain: str) -> list[float]:
        # XFYun requires base64-encoded JSON payload in messages.text.
        message_text = base64.b64encode(
            json.dumps(
                {
                    "messages": [
                        {
                            "content": text,
                            "role": "user",
                        }
                    ]
                },
                ensure_ascii=False,
            ).encode("utf-8")
        ).decode("utf-8")

        body = {
            "header": {"app_id": self.app_id, "uid": "rag-notes", "status": 3},
            "parameter": {
                "emb": {
                    "domain": domain,
                    "feature": {"encoding": "utf8", "compress": "raw", "format": "plain"},
                }
            },
            "payload": {
                "messages": {
                    "encoding": "utf8",
                    "compress": "raw",
                    "format": "json",
                    "status": 3,
                    "text": message_text,
                }
            },
        }
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")

        req = request.Request(
            self.base_url,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                **self._auth_headers(),
            },
        )

        try:
            with request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"XFYun embedding HTTP {exc.code}: {detail}") from exc
        except error.URLError as exc:
            raise RuntimeError(f"XFYun embedding network error: {exc}") from exc

        data = json.loads(raw)
        header = data.get("header", {})
        if header.get("code") != 0:
            raise RuntimeError(
                f"XFYun embedding failed: code={header.get('code')} message={header.get('message')}"
            )

        encoded = data.get("payload", {}).get("feature", {}).get("text")
        if not encoded:
            raise RuntimeError("XFYun embedding failed: empty payload.feature.text")

        return self._decode_embedding(encoded)

    def _auth_headers(self) -> dict[str, str]:
        parsed = parse.urlparse(self.base_url)
        host = parsed.netloc
        path = parsed.path or "/"
        date = format_datetime(datetime.now(timezone.utc), usegmt=True)
        signature_origin = f"host: {host}\ndate: {date}\nPOST {path} HTTP/1.1"
        signature = base64.b64encode(
            hmac.new(
                self.api_secret.encode("utf-8"),
                signature_origin.encode("utf-8"),
                digestmod=hashlib.sha256,
            ).digest()
        ).decode("utf-8")
        authorization_origin = (
            f'api_key="{self.api_key}", algorithm="hmac-sha256", '
            f'headers="host date request-line", signature="{signature}"'
        )
        # For HTTP header auth, Authorization must be plain text.
        # (Only URL-param auth variants use base64(authorization_origin).)
        return {"host": host, "date": date, "authorization": authorization_origin}

    def _decode_embedding(self, encoded: str) -> list[float]:
        raw = base64.b64decode(encoded)
        try:
            maybe_json = raw.decode("utf-8")
            parsed = json.loads(maybe_json)
            if isinstance(parsed, list):
                return [float(v) for v in parsed]
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass

        if len(raw) % 4 != 0:
            raise RuntimeError("XFYun embedding decode failed: unexpected binary length")
        dim = len(raw) // 4
        values = list(struct.unpack(f"<{dim}f", raw))
        if self.dimensions and dim != self.dimensions:
            raise RuntimeError(
                f"XFYun embedding dimension mismatch: got {dim}, expected {self.dimensions}"
            )
        return values


def build_xfyun_embeddings(config: dict) -> Embeddings:
    app_id = os.environ.get("XFYUN_APPID")
    api_key = os.environ.get("XFYUN_API_KEY")
    api_secret = os.environ.get("XFYUN_API_SECRET")
    if not app_id:
        raise RuntimeError("XFYUN_APPID is not set")
    if not api_key:
        raise RuntimeError("XFYUN_API_KEY is not set")
    if not api_secret:
        raise RuntimeError("XFYUN_API_SECRET is not set")

    return XFYunEmbeddings(
        app_id=app_id,
        api_key=api_key,
        api_secret=api_secret,
        base_url=config.get("base_url", "https://emb-cn-huabei-1.xf-yun.com/"),
        dimensions=config.get("dimensions", 2560),
    )
