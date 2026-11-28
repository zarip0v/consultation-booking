"""Exercise booking, conflict and cancellation against a running demo server."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:" + os.getenv("PORT", "8080")


def call(method, path, expected, token, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        BASE + path,
        method=method,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=5) as response:
            status, body = response.status, response.read()
    except HTTPError as error:
        status, body = error.code, error.read()
    print(method, path, status, body.decode())
    if status != expected:
        raise SystemExit(f"Expected {expected}, received {status}")
    return json.loads(body) if body else None


def main():
    student_a = os.getenv("STUDENT_A_TOKEN", "demo-a")
    student_b = os.getenv("STUDENT_B_TOKEN", "demo-b")
    slot = call("GET", "/v1/slots", 200, student_a)["slots"][0]["id"]
    booking = call("POST", "/v1/bookings", 201, student_a, {"slot_id": slot})
    path = f"/v1/bookings/{booking['id']}"
    try:
        call("POST", "/v1/bookings", 409, student_b, {"slot_id": slot})
        call("POST", "/v1/bookings", 400, student_a, {"slot_id": 0})
        call("DELETE", path, 404, student_b)
    finally:
        call("DELETE", path, 204, student_a)
    slots = call("GET", "/v1/slots", 200, student_a)["slots"]
    if slot not in [item["id"] for item in slots]:
        raise SystemExit("Cancelled slot did not become available")


if __name__ == "__main__":
    main()
