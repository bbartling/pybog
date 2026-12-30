"""In-process HTTPS mock Niagara station for CI (no external network)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import ssl
import subprocess
import tempfile
import threading
import unicodedata
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from .client import Box, Station

LOGIN_TYPE = "application/x-niagara-login-support"
MOCK_USER = "admin"
MOCK_PASSWORD = "testpass"


class MockStationState:
    def __init__(self) -> None:
        self.root = "h-station"
        self.slot_values: dict[str, Any] = {}
        self.session_id = "mock-session"
        self.last_load_path = "/"

    def set_value(self, path: str, value: Any) -> None:
        self.slot_values[path] = value

    def get_value(self, path: str, default: Any = 0) -> Any:
        return self.slot_values.get(path, default)


def _scram_server_final(
    password: str, client_first_bare: str, server_first: str, client_final_bare: str
) -> str:
    pw = unicodedata.normalize("NFKC", password).encode()
    fields = dict(part.split("=", 1) for part in server_first.split(","))
    salted = hashlib.pbkdf2_hmac("sha256", pw, base64.b64decode(fields["s"]), int(fields["i"]), 32)
    server_key = hmac.new(salted, b"Server Key", hashlib.sha256).digest()
    auth_msg = f"{client_first_bare},{server_first},{client_final_bare}".encode()
    return base64.b64encode(hmac.new(server_key, auth_msg, hashlib.sha256).digest()).decode()


class _Handler(BaseHTTPRequestHandler):
    state: MockStationState
    password: str
    scram: dict[str, str]
    sessions: set[str]

    def log_message(self, *_args: Any) -> None:
        return

    def _send(self, status: int, body: bytes, ctype: str = "text/plain", cookie: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/j_security_check"):
            token = "pybog-mock-session"
            self.sessions.add(token)
            self._send(200, b"ok", cookie=f"JSESSIONID={token}; Path=/")
            return
        if self.path.startswith("/prelogin"):
            self._send(200, b"")
            return
        self._send(404, b"not found")

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8", "replace")
        if self.path == "/login":
            self._send(200, b"")
            return
        if self.path == "/j_security_check/":
            self._scram(body)
            return
        if self.path == "/box/":
            self._box(json.loads(body))
            return
        self._send(404, b"not found")

    @staticmethod
    def _form_fields(body: str) -> dict[str, str]:
        parsed: dict[str, str] = {}
        for segment in body.split("&"):
            if "=" not in segment:
                continue
            key, value = segment.split("=", 1)
            parsed[key] = urllib.parse.unquote(value)
        return parsed

    def _scram(self, body: str) -> None:
        fields = self._form_fields(body)
        action = fields.get("action", "")
        if action == "sendClientFirstMessage":
            raw = fields.get("clientFirstMessage", "")
            client_first = raw.split(",,", 1)[-1]
            self.scram["client_first_bare"] = client_first
            match = re.search(r"r=([^,]+)", client_first)
            client_nonce = match.group(1) if match else "n"
            server_nonce = base64.b64encode(os.urandom(8)).decode()
            server_first = f"r={client_nonce}{server_nonce},s={base64.b64encode(b'saltmock').decode()},i=4096"
            self.scram["server_first"] = server_first
            self._send(200, server_first.encode(), LOGIN_TYPE)
            return
        if action == "sendClientFinalMessage":
            client_final = fields.get("clientFinalMessage", "")
            final_bare = client_final.rsplit(",p=", 1)[0]
            signature = _scram_server_final(
                self.password,
                self.scram.get("client_first_bare", ""),
                self.scram.get("server_first", ""),
                final_bare,
            )
            token = "pybog-mock-session"
            self.sessions.add(token)
            self._send(200, f"v={signature}".encode(), LOGIN_TYPE, cookie=f"JSESSIONID={token}; Path=/")
            return
        self._send(403, b"denied")

    def _box(self, frame: dict[str, Any]) -> None:
        cookie = self.headers.get("Cookie", "")
        if "JSESSIONID=" not in cookie:
            self._send(401, b"login required")
            return
        messages: list[dict[str, Any]] = []
        for index, msg in enumerate(frame.get("m", [])):
            channel = msg.get("c")
            key = msg.get("k")
            if channel == "ssession" and key == "make":
                messages.append({"r": index, "t": "rt", "b": self.state.session_id})
                continue
            if channel == "ssession" and key == "makessc":
                messages.append({"r": index, "t": "rt", "b": {"isReadonly": False}})
                continue
            if channel == "ssession" and key == "loadRoot":
                messages.append({"r": index, "t": "rt", "b": {"h": self.state.root}})
                continue
            if channel == "ssession" and key == "callssc":
                body = msg.get("b") or {}
                sck = body.get("sck")
                if sck == "loadRoot":
                    messages.append({"r": index, "t": "rt", "b": {"h": self.state.root}})
                    continue
                if sck == "syncTo":
                    for op in (body.get("scarg") or {}).get("ops", []):
                        if op.get("nm") == "s":
                            slot = op.get("n", "").replace(".", "/")
                            path = f"/Logic/{slot}"
                            value = (op.get("b") or {}).get("v")
                            self.state.set_value(path, value)
                            self.state.set_value(f"{path}/value", value)
                    messages.append({"r": index, "t": "rt", "b": {}})
                    continue
                if sck == "loadSlotPath":
                    spi = (body.get("scarg") or {}).get("spi") or []
                    entries = []
                    for item in spi:
                        entries.append({"n": item["sn"], "v": {"h": self.state.root, "t": "baja:Folder"}})
                    messages.append({"r": index, "t": "rt", "b": entries})
                    continue
                if sck == "loadSlots":
                    ordinal = (body.get("scarg") or {}).get("o", "")
                    slot_path = "/" + ordinal.split("slot:")[-1].lstrip(":").lstrip("/")
                    self.state.last_load_path = slot_path
                    out_value = self.state.get_value(f"{slot_path}/out/value")
                    if out_value is None:
                        out_value = self.state.get_value(f"{slot_path}/value", "false")
                    bson = {
                        "h": self.state.root,
                        "t": "baja:Component",
                        "s": [
                            {
                                "n": "out",
                                "t": "baja:StatusBoolean",
                                "s": [
                                    {"n": "value", "t": "baja:Boolean", "v": str(out_value).lower()},
                                    {"n": "status", "t": "baja:Status", "v": "0"},
                                ],
                            }
                        ],
                    }
                    messages.append(
                        {
                            "r": index,
                            "t": "rt",
                            "b": [{"evs": {"ops": [{"nm": "l", "h": self.state.root, "b": bson}]}}],
                        }
                    )
                    continue
                messages.append({"r": index, "t": "rt", "b": {}})
                continue
            if channel == "ssession" and key == "pollchgs":
                slot_path = self.state.last_load_path
                out_value = self.state.get_value(f"{slot_path}/out/value")
                if out_value is None:
                    out_value = self.state.get_value(f"{slot_path}/out", "false")
                value = out_value
                bson = {
                    "h": self.state.root,
                    "t": "kitControl:BooleanConst",
                    "s": [
                        {
                            "n": "out",
                            "t": "baja:StatusBoolean",
                            "s": [
                                {"n": "value", "t": "baja:Boolean", "v": str(value).lower()},
                                {"n": "status", "t": "baja:Status", "v": "0"},
                            ],
                        }
                    ],
                }
                messages.append(
                    {
                        "r": index,
                        "t": "rt",
                        "b": [{"evs": {"ops": [{"nm": "l", "h": self.state.root, "b": bson}]}}],
                    }
                )
                continue
            if channel == "ssession" and key == "del":
                messages.append({"r": index, "t": "rt", "b": {}})
                continue
            messages.append({"r": index, "t": "rt", "b": {}})
        payload: dict[str, Any] = {"m": messages}
        if self.state.session_id:
            payload["id"] = self.state.session_id
        self._send(200, json.dumps(payload).encode(), "application/json")


class MockStationServer:
    def __init__(self, *, password: str = MOCK_PASSWORD) -> None:
        self.state = MockStationState()
        self.password = password
        self._httpd: HTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port = 0
        self._cert_dir = tempfile.TemporaryDirectory(prefix="pybog-mock-station-")

    def start(self) -> int:
        handler = type(
            "BoundHandler",
            (_Handler,),
            {"state": self.state, "password": self.password, "scram": {}, "sessions": set()},
        )
        self._httpd = HTTPServer(("127.0.0.1", 0), handler)
        cert, key = _write_localhost_cert(Path(self._cert_dir.name))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        self._httpd.socket = context.wrap_socket(self._httpd.socket, server_side=True)
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.port

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
        self._cert_dir.cleanup()

    def connect(self) -> tuple[Station, Box]:
        station = Station("127.0.0.1", self.port, verify_tls=False)
        station.login(MOCK_USER, self.password)
        return station, station.open_box()


def _write_localhost_cert(directory: Path) -> tuple[str, str]:
    cert = directory / "cert.pem"
    key = directory / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
        ],
        check=True,
        capture_output=True,
    )
    return str(cert), str(key)


def load_replay(path: Path) -> list[dict[str, Any]]:
    """Optional recorded BOX/login exchanges for regression tests."""
    return json.loads(path.read_text(encoding="utf-8"))