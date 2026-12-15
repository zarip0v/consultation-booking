import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from src.store import Rejected, Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / "db.sqlite")
        self.store.initialize()
        self.store.seed()

    def test_seed_is_idempotent(self):
        expected = self.store.available()
        self.store.seed()
        self.assertEqual(self.store.available(), expected)
        self.assertEqual(len(expected), 3)

    def test_booking_state_transitions(self):
        booking = self.store.book(1, "alice")
        with self.assertRaises(Rejected) as conflict:
            self.store.book(1, "bob")
        self.assertEqual(conflict.exception.code, "slot_taken")
        with self.assertRaises(Rejected) as ownership:
            self.store.cancel(booking, "bob")
        self.assertEqual(ownership.exception.code, "booking_not_found")
        with closing(self.store.connect()) as connection:
            rows = connection.execute("SELECT student FROM bookings").fetchall()
        self.assertEqual(rows, [("alice",)])
        self.store.cancel(booking, "alice")
        self.assertEqual(self.store.available()[0]["id"], 1)
