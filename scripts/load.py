"""Measure authenticated GET /v1/slots against a 1,000-slot test database."""

import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter_ns
from urllib.request import Request, urlopen


def main():
    port = os.getenv("PORT", "8080")
    token = os.environ["STUDENT_A_TOKEN"]
    url = f"http://127.0.0.1:{port}/v1/slots"

    def request(_):
        start = perf_counter_ns()
        with urlopen(
            Request(url, headers={"Authorization": f"Bearer {token}"}), timeout=5
        ) as response:
            slots = json.load(response)["slots"]
        if len(slots) != 1000:
            raise SystemExit(f"Expected 1000 free slots, received {len(slots)}")
        return (perf_counter_ns() - start) / 1e6

    request(0)
    with ThreadPoolExecutor(max_workers=4) as pool:
        samples = list(pool.map(request, range(200)))
    p95 = sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
    result = {
        "requests": len(samples),
        "workers": 4,
        "rows": 1000,
        "p95_ms": round(p95, 3),
        "max_ms": round(max(samples), 3),
        "samples_ms": [round(sample, 3) for sample in samples],
    }
    print(json.dumps(result, indent=2))
    if p95 > 300:
        raise SystemExit("p95 exceeds 300 ms")


if __name__ == "__main__":
    main()
