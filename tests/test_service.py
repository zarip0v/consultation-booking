import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from threading import Barrier, Thread

from src.service import Server, Store


class BookingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / "test.db")
        self.store.initialize()
        self.store.seed()
        self.server = Server(("127.0.0.1", 0), self.store, {"a": "alice", "b": "bob"})
        self.addCleanup(self.server.server_close)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, token="a", body=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            data = response.read()
            return response.status, json.loads(data) if data else None
        finally:
            connection.close()

    def book(self, slot=1, token="a"):
        return self.call("POST", "/v1/bookings", token, json.dumps({"slot_id": slot}))

    def test_booking_cancel_and_ownership(self):
        self.assertEqual(self.call("GET", "/v1/slots", None)[0], 401)
        self.assertEqual(self.call("GET", "/v1/slots")[1]["slots"][0]["id"], 1)
        status, booking = self.book()
        self.assertEqual(status, 201)
        self.assertNotIn(1, [item["id"] for item in Store(self.store.path).available()])
        path = f"/v1/bookings/{booking['id']}"
        self.assertEqual(self.call("DELETE", path, "b")[0], 404)
        self.assertEqual(self.book(token="b")[0], 409)
        self.assertEqual(self.call("DELETE", path)[0], 204)
        self.assertEqual(self.call("DELETE", path)[0], 404)
        self.assertEqual(self.book(token="b")[0], 201)

    def test_concurrent_booking(self):
        barrier = Barrier(2)

        def attempt(slot, token):
            barrier.wait(timeout=5)
            return self.book(slot, token)[0]

        with self.store.connect() as connection:
            connection.executemany(
                "INSERT INTO slots (id, starts_at) VALUES (?, ?)",
                [(slot, f"2099-01-{slot:02d}T12:00:00+00:00") for slot in range(4, 24)],
            )
        with ThreadPoolExecutor(max_workers=2) as pool:
            for slot in range(4, 24):
                first = pool.submit(attempt, slot, "a")
                second = pool.submit(attempt, slot, "b")
                self.assertCountEqual([first.result(), second.result()], [201, 409])

    def test_invalid_and_expired_slots(self):
        self.assertEqual(self.book(999)[0], 404)
        self.assertEqual(self.book(True)[0], 400)
        self.assertEqual(self.book(2**63)[0], 400)
        self.assertEqual(self.call("POST", "/v1/bookings", body="x")[0], 400)
        self.assertEqual(self.call("POST", "/v1/bookings", body=" " * 4097)[0], 413)
        with self.store.connect() as connection:
            connection.execute("UPDATE slots SET starts_at = '2000-01-01' WHERE id = 1")
        self.assertEqual(self.book()[1], {"error": "slot_expired"})
        self.assertEqual(self.call("GET", "/v1/slots")[1]["slots"][0]["id"], 2)

    def test_database_failure(self):
        self.store.path.unlink()
        self.assertEqual(
            self.call("GET", "/v1/slots"), (503, {"error": "temporarily_unavailable"})
        )
