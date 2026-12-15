import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path


def utc_string(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


class Rejected(Exception):
    def __init__(self, status: int, code: str) -> None:
        self.status = status
        self.code = code


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=3)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as connection:
            connection.executescript(Path(__file__).with_name("001.sql").read_text())

    def seed(self) -> None:
        now = datetime.now(timezone.utc)
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if connection.execute("SELECT 1 FROM slots LIMIT 1").fetchone() is None:
                connection.executemany(
                    "INSERT INTO slots (starts_at) VALUES (?)",
                    [(utc_string(now + timedelta(days=day)),) for day in range(1, 4)],
                )

    def available(self) -> list[dict[str, object]]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT s.id, s.starts_at FROM slots s
                LEFT JOIN bookings b ON b.slot_id = s.id
                WHERE b.id IS NULL AND s.starts_at > ?
                ORDER BY s.starts_at
                """,
                (utc_string(datetime.now(timezone.utc)),),
            )
            return [{"id": row[0], "starts_at": row[1]} for row in rows]

    def book(self, slot_id: int, student: str) -> int:
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            slot = connection.execute(
                "SELECT starts_at FROM slots WHERE id = ?", (slot_id,)
            ).fetchone()
            if slot is None:
                raise Rejected(404, "slot_not_found")
            if slot[0] <= utc_string(datetime.now(timezone.utc)):
                raise Rejected(409, "slot_expired")
            result = connection.execute(
                """
                INSERT INTO bookings (slot_id, student) VALUES (?, ?)
                ON CONFLICT (slot_id) DO NOTHING
                """,
                (slot_id, student),
            )
            booking_id = result.lastrowid
            if result.rowcount == 0 or booking_id is None:
                raise Rejected(409, "slot_taken")
            return booking_id

    def cancel(self, booking_id: int, student: str) -> None:
        with closing(self.connect()) as connection, connection:
            result = connection.execute(
                "DELETE FROM bookings WHERE id = ? AND student = ?",
                (booking_id, student),
            )
            if result.rowcount == 0:
                raise Rejected(404, "booking_not_found")
