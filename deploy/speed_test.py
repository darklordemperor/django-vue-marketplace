"""How many visitors and orders can this server handle, and are the results still correct?

Python 3.11 or newer is all it needs. It creates buyers and orders, so it only talks to a
trial copy on this computer (see docs/infrastructure/production.md):

    python deploy/speed_test.py --url http://localhost:8088 --buyers 20 --seconds 15
"""

import argparse
import http.client
import json
import random
import secrets
import statistics
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

ADDRESS = {
    "recipient_name": "Speed Test",
    "phone": "0891112233",
    "address_line": "1 Test Road",
    "province": "Bangkok",
    "postal_code": "10310",
}


class Measurements:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.seconds: dict[str, list[float]] = defaultdict(list)
        self.errors: Counter[str] = Counter()

    def add(self, name: str, seconds: float, status: int, expected: tuple[int, ...]) -> None:
        with self._lock:
            self.seconds[name].append(seconds)
            if status not in expected:
                self.errors[f"{name}: {status}"] += 1

    def report(self, duration: float) -> None:
        for name, times in self.seconds.items():
            cuts = statistics.quantiles(times, n=100) if len(times) > 1 else times * 99
            print(
                f"  {name:<16}{len(times):>6} calls {len(times) / duration:>7.1f}/s"
                f"   half under {cuts[49] * 1000:>5.0f} ms   95% under {cuts[94] * 1000:>5.0f} ms"
            )
        for error, count in self.errors.items():
            print(f"  ERROR {error} x{count}")


class OnePacketConnection(http.client.HTTPConnection):
    """Sends headers and body together, like a browser.

    Python sends them as two packets, and Docker Desktop then waits 40 ms between the two.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._unsent = b""

    def send(self, data: Any) -> None:
        self._unsent += data

    def getresponse(self) -> http.client.HTTPResponse:
        if self.sock is None:
            self.connect()
        unsent, self._unsent = self._unsent, b""
        self.sock.sendall(unsent)
        return super().getresponse()


class Visitor:
    """One browser: its own connection, kept open between requests."""

    def __init__(self, url: str) -> None:
        parts = urlsplit(url)
        self._http = OnePacketConnection(parts.hostname or "", parts.port, timeout=60)
        self._headers = {"Content-Type": "application/json"}

    def call(
        self,
        measured: Measurements,
        name: str,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        expected: tuple[int, ...] = (200, 201),
    ) -> tuple[int, Any]:
        started = time.perf_counter()
        try:
            self._http.request(
                method, f"/api/v1{path}", json.dumps(body) if body else None, self._headers
            )
            response = self._http.getresponse()
            status, content = response.status, response.read()
        except (OSError, http.client.HTTPException):
            self._http = OnePacketConnection(self._http.host, self._http.port, timeout=60)
            status, content = 0, b""
        measured.add(name, time.perf_counter() - started, status, expected)
        try:
            return status, json.loads(content)
        except ValueError:
            return status, None

    def sign_up(self) -> "Visitor":
        status, body = self.call(
            Measurements(),
            "sign up",
            "POST",
            "/auth/register/",
            {
                "email": f"buyer-{uuid4().hex[:12]}@example.com",
                "full_name": "Speed Test",
                "password": secrets.token_urlsafe(24),
            },
        )
        if status != 201:
            sys.exit(f"Could not create a buyer ({status}): {body}")
        self._headers["Authorization"] = f"Bearer {body['tokens']['access_token']}"
        return self

    def buy(self, measured: Measurements, sku_id: str) -> str | None:
        """Cart, checkout, and payment. Returns the paid order's id, None when sold out."""
        status, _ = self.call(
            measured, "add to cart", "PUT", "/cart/items/", {"sku_id": sku_id, "quantity": 1},
            expected=(200, 409),
        )
        if status != 200:
            return None
        status, order = self.call(
            measured, "checkout", "POST", "/orders/checkout/",
            {**ADDRESS, "idempotency_key": uuid4().hex}, expected=(201, 409),
        )
        if status != 201:
            return None
        status, _ = self.call(
            measured, "pay", "POST", "/payments/checkout/",
            {"order_id": order["id"], "idempotency_key": uuid4().hex},
        )
        return str(order["id"]) if status == 200 else None


def run_for(seconds: float, visitors: list[Visitor], step: Any) -> float:
    started = time.perf_counter()

    def repeat(visitor: Visitor) -> None:
        while time.perf_counter() - started < seconds:
            step(visitor)

    with ThreadPoolExecutor(len(visitors)) as pool:
        list(pool.map(repeat, visitors))
    return time.perf_counter() - started


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8088")
    parser.add_argument("--buyers", type=int, default=20)
    parser.add_argument("--seconds", type=float, default=15)
    options = parser.parse_args()
    if urlsplit(options.url).hostname not in {"localhost", "127.0.0.1"}:
        sys.exit("This test creates buyers and orders, so it only runs against this computer.")

    setup = Measurements()
    first = Visitor(options.url)
    _, listing = first.call(setup, "setup", "GET", "/catalog/products/?page_size=50")
    slugs = [item["slug"] for item in (listing or {}).get("items", [])]
    if not slugs:
        sys.exit("No products. Run `manage.py seed_demo_marketplace` in the trial copy first.")
    skus = []
    for slug in slugs:
        _, product = first.call(setup, "setup", "GET", f"/catalog/products/{slug}/")
        skus += [sku["id"] for sku in product["skus"]]
    print(f"{options.buyers} buyers at the same time, {len(skus)} different items\n")
    with ThreadPoolExecutor(8) as pool:
        buyers = list(pool.map(lambda _: Visitor(options.url).sign_up(), range(options.buyers)))

    browsing = Measurements()

    def browse(visitor: Visitor) -> None:
        visitor.call(browsing, "product list", "GET", "/catalog/products/")
        visitor.call(browsing, "product page", "GET", f"/catalog/products/{random.choice(slugs)}/")
        visitor.call(browsing, "filters", "GET", "/catalog/facets/")

    print("Browsing")
    browsing.report(run_for(options.seconds, buyers, browse))

    def order_test(title: str, choose_sku: Any) -> int:
        measured, paid = Measurements(), Counter[str]()

        def order(visitor: Visitor) -> None:
            if visitor.buy(measured, choose_sku()):
                paid["orders"] += 1

        print(title)
        duration = run_for(options.seconds, buyers, order)
        measured.report(duration)
        print(f"  => {paid['orders'] * 60 / duration:.0f} paid orders a minute\n")
        return sum(measured.errors.values())

    failures = sum(browsing.errors.values())
    print()
    failures += order_test("Ordering different products", lambda: random.choice(skus))
    popular = skus[0]
    failures += order_test("Everyone orders the same product", lambda: popular)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
