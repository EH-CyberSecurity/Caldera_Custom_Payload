from __future__ import annotations

import base64
import json
import ssl
import urllib.request
from typing import Any


class BeaconClient:
    def __init__(self, user_agent: str, verify_tls: bool = True) -> None:
        self.user_agent = user_agent
        self.verify_tls = verify_tls

    def _opener(self) -> urllib.request.OpenerDirector:
        ctx = ssl.create_default_context()
        if not self.verify_tls:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))

    def post_beacon(self, server: str, profile: dict) -> dict[str, Any]:
        url = f"{server.rstrip('/')}/beacon"
        body = base64.b64encode(json.dumps(profile).encode("utf-8"))
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={"User-Agent": self.user_agent},
        )
        with self._opener().open(req, timeout=120) as resp:
            raw = resp.read()
        decoded = base64.b64decode(raw)
        return json.loads(decoded)

    def download_payload(
        self,
        server: str,
        paw: str,
        platform: str,
        filename: str,
    ) -> bytes:
        url = f"{server.rstrip('/')}/file/download"
        req = urllib.request.Request(
            url,
            method="POST",
            headers={
                "file": filename,
                "platform": platform,
                "paw": paw,
                "User-Agent": self.user_agent,
            },
        )
        with self._opener().open(req, timeout=300) as resp:
            return resp.read()