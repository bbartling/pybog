"""HTTPS SCRAM login and BOX JSON transport for a running Niagara 4 station.

Design adapted from the MIT-licensed `niagara-workbench-skill` project
(https://github.com/Maxxis20/niagara-workbench-skill, scripts/nweb.py). PyBog
reimplements the station-side protocol here for bench equivalence checks;
it is not a copy of that repository's CLI.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import http.cookiejar
import json
import os
import ssl
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

LOGIN_TYPE = "application/x-niagara-login-support"

STATUS_VALUE = {
    "baja:StatusNumeric": "baja:Double",
    "baja:StatusBoolean": "baja:Boolean",
    "baja:StatusString": "baja:String",
    "baja:StatusEnum": "baja:DynamicEnum",
}


class StationError(Exception):
    pass


class BoxError(StationError):
    pass


class Station:
    def __init__(self, host: str, port: int = 443, *, verify_tls: bool = False, timeout: float | None = None):
        timeout = timeout or float(os.environ.get("PYBOG_STATION_HTTP_TIMEOUT", "60"))
        self.base = f"https://{host}" if int(port) == 443 else f"https://{host}:{port}"
        ctx = ssl.create_default_context()
        if not verify_tls:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ctx),
            urllib.request.HTTPCookieProcessor(self.jar),
        )
        self.timeout = timeout
        self._cred: tuple[str, str] | None = None

    def request(
        self, path: str, data: bytes | None = None, ctype: str | None = None, headers: dict | None = None
    ) -> tuple[int, str, bytes]:
        req = urllib.request.Request(self.base + path, data=data, headers=headers or {})
        if ctype:
            req.add_header("Content-Type", ctype)
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                return response.status, response.geturl(), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.geturl(), exc.read()

    def login(self, user: str, password: str) -> None:
        self._cred = (user, password)
        user_n = unicodedata.normalize("NFKC", user)
        pw = unicodedata.normalize("NFKC", password).encode("utf-8")
        self.request("/prelogin")
        self.request(
            "/login",
            urllib.parse.urlencode({"j_username": user}).encode(),
            "application/x-www-form-urlencoded",
        )
        nonce = base64.b64encode(os.urandom(16)).decode()
        first_bare = f"n={user_n.replace('=', '=3D').replace(',', '=2C')},r={nonce}"
        status, _, body = self.request(
            "/j_security_check/",
            ("action=sendClientFirstMessage&clientFirstMessage=n,," + first_bare).encode(),
            LOGIN_TYPE,
        )
        server_first = body.decode("utf-8", "replace").strip()
        if status != 200 or "r=" not in server_first:
            raise StationError(f"login refused at first SCRAM step (HTTP {status})")
        fields = dict(part.split("=", 1) for part in server_first.split(","))
        if not fields["r"].startswith(nonce):
            raise StationError("station answered with a different SCRAM nonce")
        salted = hashlib.pbkdf2_hmac("sha256", pw, base64.b64decode(fields["s"]), int(fields["i"]), 32)
        client_key = hmac.new(salted, b"Client Key", hashlib.sha256).digest()
        final_bare = f"c=biws,r={fields['r']}"
        auth_msg = (first_bare + "," + server_first + "," + final_bare).encode()
        proof = base64.b64encode(
            bytes(
                a ^ b
                for a, b in zip(
                    client_key,
                    hmac.new(hashlib.sha256(client_key).digest(), auth_msg, hashlib.sha256).digest(),
                    strict=True,
                )
            )
        ).decode()
        status, _, body = self.request(
            "/j_security_check/",
            f"action=sendClientFinalMessage&clientFinalMessage={final_bare},p={proof}".encode(),
            LOGIN_TYPE,
        )
        server_final = body.decode("utf-8", "replace").strip()
        if status != 200 or not server_final.startswith("v="):
            raise StationError(f"login refused at final SCRAM step (HTTP {status})")
        server_key = hmac.new(salted, b"Server Key", hashlib.sha256).digest()
        if base64.b64decode(server_final[2:]) != hmac.new(server_key, auth_msg, hashlib.sha256).digest():
            raise StationError("station SCRAM server signature mismatch")
        status, url, _ = self.request("/j_security_check/")
        if "/login" in url or "/prelogin" in url:
            raise StationError(f"login did not establish a session ({url})")

    def open_box(self) -> Box:
        return Box(self)


def _simple(typ: str, value: Any) -> str:
    text = str(value)
    if typ == "baja:Boolean":
        low = text.lower()
        if low in ("true", "1", "on", "yes", "active"):
            return "true"
        if low in ("false", "0", "off", "no", "inactive"):
            return "false"
        raise BoxError(f"not a boolean: {text}")
    return text


def _strip_bson(node: dict[str, Any] | list | Any) -> Any:
    if isinstance(node, dict):
        return {key: _strip_bson(val) for key, val in node.items() if key not in ("d", "dn", "td", "l", "nc", "stub")}
    if isinstance(node, list):
        return [_strip_bson(item) for item in node]
    return node


class Box:
    def __init__(self, station: Station):
        self.station = station
        self.n = 0
        self.sid: str | None = None
        self.types: dict[str, Any] = {}
        self.root: str | None = None
        self.readonly: bool | None = None
        self.sid = self.frame([{"c": "ssession", "k": "make", "b": {}}])[0]
        responses = self.frame(
            [
                self._ss("makessc", scid="station", scts="box:ComponentSpaceSessionHandler", scarg="station:"),
                self._ss("callssc", scid="station", sck="loadRoot", scarg=None),
            ]
        )
        self.readonly = responses[0].get("isReadonly")
        self.root = responses[1]["h"]

    def close(self) -> None:
        try:
            self.frame([self._ss("del")])
        except BoxError:
            pass

    def _ss(self, key: str, **arg: Any) -> dict[str, Any]:
        return {"c": "ssession", "k": key, "b": dict(arg, id=self.sid)}

    def frame(self, msgs: list[dict[str, Any]]) -> list[Any]:
        payload = {
            "p": "box",
            "v": "2.3",
            "n": self.n,
            "m": [dict(message, r=index, t="rt") for index, message in enumerate(msgs)],
        }
        if self.sid:
            payload["id"] = self.sid
        self.n += 1
        status, _, body = self.station.request(
            "/box/", json.dumps(payload).encode(), "application/json"
        )
        try:
            messages = json.loads(body)["m"]
        except (ValueError, KeyError) as exc:
            raise BoxError(
                f"HTTP {status} from /box/: {body[:200].decode('utf-8', 'replace')}"
            ) from exc
        out: list[Any] = []
        for message in messages:
            if message.get("t") == "e":
                detail = message.get("b") or {}
                raise BoxError(html.unescape(str(detail.get("m") or "station refused the BOX request")))
            out.append(message.get("b"))
        return out

    def call(self, key: str, arg: Any) -> Any:
        return self.frame([self._ss("callssc", scid="station", sck=key, scarg=arg)])[0]

    def sync(self, *ops: dict[str, Any]) -> Any:
        return self.call("syncTo", {"nm": "sync", "ver": 1.0, "ops": list(ops)})

    def walk(self, path: str) -> tuple[str, str, str, list[tuple[str, Any]]]:
        parts = [part for part in path.split("/") if part]
        if not parts:
            return self.root or "", "/", "baja:Station", []
        slot_path_info, ordinal = [], "slot:/"
        for index, part in enumerate(parts):
            slot_path_info.append({"o": ordinal, "sn": part})
            ordinal += ("/" if index else "") + part
        result = self.call("loadSlotPath", {"spi": slot_path_info, "bo": "local:|station:|slot:/"})
        handle, component_path, component_type = self.root or "", "", "baja:Station"
        rest: list[tuple[str, Any]] = []
        for entry in result:
            value = entry.get("v") or {}
            if value.get("h") and not rest:
                handle = value["h"]
                component_path += "/" + entry["n"]
                component_type = value.get("t", "")
            else:
                rest.append((entry["n"], value))
        names = [entry["n"] for entry in result]
        rest.extend((part, None) for part in parts[len(names) :])
        return handle, component_path or "/", component_type, rest

    def handle(self, path: str) -> str:
        handle, component_path, _, rest = self.walk(path)
        if rest:
            tail = "/".join(name for name, _ in rest)
            raise BoxError(f"{path} is not a component ({component_path} is; below: {tail})")
        return handle

    def exists(self, path: str) -> bool:
        try:
            self.handle(path)
            return True
        except BoxError:
            return False

    def load(self, path: str, depth: int = 0) -> dict[str, Any]:
        handle = self.handle(path)
        self.call("loadSlots", {"o": "station:|slot:" + ("/" + path.strip("/")), "d": depth})
        for event in self.frame([self._ss("pollchgs")])[0] or []:
            for op in (event.get("evs") or {}).get("ops", []):
                if op.get("nm") == "l" and op.get("h") == handle:
                    return op["b"]
        raise BoxError(f"station sent no slots for {path}")

    def slot_type(self, parent_type: str, name: str) -> str | None:
        for slot in self.contract(parent_type):
            if slot.get("n") == name and slot.get("st") == "p":
                return (slot.get("v") or {}).get("t")
        return None

    def contract(self, typespec: str) -> list[dict[str, Any]]:
        if typespec not in self.types:
            self.types.update(
                self.frame([{"c": "reg", "k": "loadTypes", "b": {"t": [typespec], "ec": True}}])[0]
            )
        chain: list[str] = []
        current = typespec
        while current and current in self.types and current not in chain:
            chain.append(current)
            parent = self.types[current].get("p")
            if parent and parent not in self.types:
                self.types.update(
                    self.frame([{"c": "reg", "k": "loadTypes", "b": {"t": [parent], "ec": True}}])[0]
                )
            current = parent
        slots: list[dict[str, Any]] = []
        for type_name in reversed(chain):
            for child in self.types[type_name].get("c", []):
                slots.append(dict(child, **{"from": type_name}))
        return slots

    def set(self, path: str, value: Any, typ: str | None = None) -> str:
        handle, component_path, component_type, rest = self.walk(path)
        if not rest:
            raise BoxError(f"{path} is a component; name the slot, e.g. {path}/<slot>")
        names = [name for name, _ in rest]
        if typ is None:
            component = self.load(component_path)
            node, slot_type = component, component_type
            for slot_name in names:
                child = next((item for item in node.get("s", []) if item.get("n") == slot_name), None)
                next_type = (child or {}).get("t") or (
                    self.slot_type(slot_type, slot_name) if slot_type else None
                )
                if child is None and next_type is None:
                    raise BoxError(f"{component_path} has no slot {'/'.join(names)}")
                slot_type, node = next_type or "", child or {}
            if slot_type in STATUS_VALUE:
                self.sync(
                    {
                        "nm": "s",
                        "h": handle,
                        "n": "/".join(names + ["value"]),
                        "b": {"nm": "p", "t": STATUS_VALUE[slot_type], "v": _simple(STATUS_VALUE[slot_type], value)},
                    }
                )
                self.sync(
                    {
                        "nm": "s",
                        "h": handle,
                        "n": "/".join(names + ["status"]),
                        "b": {"nm": "p", "t": "baja:Status", "v": "0"},
                    }
                )
                return slot_type
            typ = slot_type
        if typ is None:
            raise BoxError(f"cannot infer type for {path}")
        self.sync(
            {
                "nm": "s",
                "h": handle,
                "n": "/".join(names),
                "b": {"nm": "p", "t": typ, "v": _simple(typ, value)},
            }
        )
        return typ

    def add(self, parent: str, name: str, bson: dict[str, Any]) -> str:
        response = self.sync({"nm": "a", "h": self.handle(parent), "n": name, "b": bson})
        return (response[0] or {}).get("nn", name) if response else name

    def remove(self, path: str) -> None:
        parent, name = path.rstrip("/").rsplit("/", 1)
        self.sync({"nm": "v", "h": self.handle(parent or "/"), "n": name})

    def read_slot_value(self, path: str) -> tuple[Any, str | None]:
        """Read a slot path; for status slots return (value, status_code)."""
        parent, slot = path.rstrip("/").rsplit("/", 1)
        loaded = self.load(parent or "/")
        node = loaded
        for part in slot.split("/"):
            node = next(item for item in node.get("s", []) if item.get("n") == part)
        if "v" in node and "s" not in node:
            return node["v"], None
        if node.get("t") in STATUS_VALUE:
            kids = {child.get("n"): child for child in node.get("s", [])}
            return kids.get("value", {}).get("v"), kids.get("status", {}).get("v")
        return node.get("v"), None

    def read_out(self, component_path: str) -> tuple[Any, str | None]:
        return self.read_slot_value(f"{component_path.rstrip('/')}/out")


def bql_csv(station: Station, base: str, query: str) -> str:
    base = "/" + base.strip("/")
    status, _, body = station.request(
        "/ord?"
        + urllib.parse.quote(
            f"station:|slot:{base}|bql:{query}|view:file:ITableToCsv", safe=":|/;=,'()*%$^~!@"
        )
    )
    if status != 200:
        raise StationError(f"BQL refused (HTTP {status})")
    return body.decode("utf-8", "replace")