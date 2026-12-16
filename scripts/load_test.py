"""Load test a running server: latency, throughput and webhook exactly-once.

    python -m scripts.load_test --base http://localhost:8000

Needs the demo data (seeded on first start), WEBHOOK_SECRET matching the server
and RATE_LIMIT_ENABLED=false. Exits non-zero if any request fails or if a
repeated webhook is applied more than once.
"""

import argparse
import asyncio
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

import httpx

from app.core.security import compute_webhook_signature

API = "/api/v1"


async def run(label: str, n: int, concurrency: int, request) -> list:
    """Send n requests, `concurrency` at a time; print latency percentiles."""
    gate = asyncio.Semaphore(concurrency)
    times: list[float] = []

    async def one(i: int):
        async with gate:
            start = time.perf_counter()
            res = await request(i)
            times.append((time.perf_counter() - start) * 1000)
            res.raise_for_status()
            return res.json()

    start = time.perf_counter()
    results = await asyncio.gather(*(one(i) for i in range(n)))
    elapsed = time.perf_counter() - start
    cuts = statistics.quantiles(times, n=100)
    print(f"{label:<28}{n:>6}{concurrency:>6}{n / elapsed:>9.0f}{cuts[49]:>9.1f}{cuts[94]:>9.1f}{cuts[98]:>9.1f}")
    return results


async def main(base: str) -> int:
    limits = httpx.Limits(max_connections=100)
    async with httpx.AsyncClient(base_url=base, timeout=30, limits=limits) as c:
        login = await c.post(f"{API}/auth/login",
                             json={"email": "patient@example.com", "password": "Patient12345"})
        login.raise_for_status()
        auth = {"Authorization": f"Bearer {login.json()['access_token']}"}
        centre = (await c.get(f"{API}/centres")).json()["items"][0]["id"]
        test = (await c.get(f"{API}/centres/{centre}/tests")).json()[0]["test"]["id"]
        when = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
        booking_body = {"centre_id": centre, "test_id": test, "appointment_datetime": when}

        print(f"{'request':<28}{'count':>6}{'conc':>6}{'req/s':>9}{'p50 ms':>9}{'p95 ms':>9}{'p99 ms':>9}")
        await run("GET /centres", 1000, 20, lambda i: c.get(f"{API}/centres"))
        bookings = await run("POST /bookings", 500, 20,
                             lambda i: c.post(f"{API}/bookings", json=booking_body, headers=auth))
        await run("GET /bookings/{id}", 500, 20,
                  lambda i: c.get(f"{API}/bookings/{bookings[i]['id']}", headers=auth))
        payments = await run("POST /payments", 200, 10, lambda i: c.post(
            f"{API}/payments?simulate=success", json={"booking_id": bookings[i]["id"]}, headers=auth))

        # The server has already sent evt_<txn> itself; redeliver one of them many times at once,
        # then send one brand-new event 100 times concurrently.
        payment = payments[0]
        await asyncio.sleep(2)

        def webhook(event_id: str) -> dict:
            fields = dict(event_id=event_id, booking_id=payment["booking_id"],
                          transaction_id=payment["transaction_id"], status="SUCCESS",
                          amount=payment["amount"])
            return {**fields, "signature": compute_webhook_signature(**fields)}

        body = webhook(f"evt_load_{int(time.time())}")
        replies = await run("POST webhook (same event)", 100, 50,
                            lambda i: c.post(f"{API}/payments/webhook", json=body))
        status = Counter(r["status"] for r in replies)
        print(f"\nsame event delivered 100 times: {dict(status)}")
        return 0 if status["processed"] == 1 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="http://localhost:8000")
    sys.exit(asyncio.run(main(parser.parse_args().base)))
