import json
import logging
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

from src.store import Rejected, Store

MAX_BODY = 4096
LOG = logging.getLogger("consultations")


def positive_id(value: object) -> int:
    if type(value) is not int or not 0 < value < 2**63:
        raise Rejected(400, "invalid_id")
    return value


class Server(ThreadingHTTPServer):
    def __init__(
        self, address: tuple[str, int], store: Store, users: dict[str, str]
    ) -> None:
        self.store = store
        self.users = users
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = 5

    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        self.respond()

    def do_POST(self) -> None:
        self.respond()

    def do_DELETE(self) -> None:
        self.respond()

    def respond(self) -> None:
        start = monotonic()
        try:
            status, payload = self.dispatch()
        except Rejected as error:
            status, payload = error.status, {"error": error.code}
        except (sqlite3.Error, TimeoutError):
            status, payload = 503, {"error": "temporarily_unavailable"}
        body = json.dumps(payload).encode() if payload is not None else b""
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        if body:
            self.send_header("Content-Type", "application/json")
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()
        if body:
            self.wfile.write(body)
        LOG.info(
            "method=%s status=%d elapsed_ms=%.2f",
            self.command,
            status,
            (monotonic() - start) * 1000,
        )

    def dispatch(self) -> tuple[int, object]:
        path = urlsplit(self.path).path
        if self.command == "GET" and path == "/health":
            return 200, {"status": "ok"}
        scheme, _, token = self.headers.get("Authorization", "").partition(" ")
        student = self.server.users.get(token)
        if scheme.lower() != "bearer" or student is None:
            raise Rejected(401, "unauthorized")
        store = self.server.store
        if self.command == "GET" and path == "/v1/slots":
            return 200, {"slots": store.available()}
        if self.command == "POST" and path == "/v1/bookings":
            slot_id = self.read_slot_id()
            return 201, {"id": store.book(slot_id, student), "slot_id": slot_id}
        if self.command == "DELETE" and path.startswith("/v1/bookings/"):
            raw_id = path.removeprefix("/v1/bookings/")
            if not raw_id.isascii() or not raw_id.isdecimal() or len(raw_id) > 19:
                raise Rejected(400, "invalid_id")
            store.cancel(positive_id(int(raw_id)), student)
            return 204, None
        raise Rejected(404, "route_not_found")

    def read_slot_id(self) -> int:
        if self.headers.get_content_type() != "application/json":
            raise Rejected(415, "expected_json")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size > MAX_BODY:
                raise Rejected(413, "body_too_large")
            if size <= 0:
                raise Rejected(400, "invalid_json")
            payload = json.loads(self.rfile.read(size))
        except (ValueError, RecursionError) as error:
            raise Rejected(400, "invalid_json") from error
        if not isinstance(payload, dict) or payload.keys() != {"slot_id"}:
            raise Rejected(400, "invalid_json")
        return positive_id(payload["slot_id"])


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    store = Store(Path(os.getenv("DB_PATH", "data/consultations.db")))
    token_a = os.environ["STUDENT_A_TOKEN"]
    token_b = os.environ["STUDENT_B_TOKEN"]
    if not token_a or not token_b or token_a == token_b:
        raise ValueError("Set two distinct nonempty student tokens")
    store.initialize()
    if os.getenv("SEED_DEMO") == "1":
        store.seed()
    host = os.getenv("BIND_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8080"))
    with Server(
        (host, port), store, {token_a: "student-a", token_b: "student-b"}
    ) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
