# Concurrent load and speed testing

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Development

## How many shoppers and orders can one server handle before errors or slowdowns appear?

Unit and concurrency tests prove correctness for a handful of threads, but they do not measure throughput or tail latency under sustained traffic. [deploy/speed_test.py](../../deploy/speed_test.py) drives concurrent buyers against a local trial copy of the stack and reports calls per second, median (p50), and 95th-percentile (p95) latency across three workloads.

```mermaid
flowchart TD
    A["Register N test buyers on localhost"] --> B["Phase 1: Concurrent browsing (list, detail, facets)"]
    B --> C["Phase 2: Ordering different SKUs"]
    C --> D["Phase 3: Everyone ordering the same hot SKU"]
    D --> E["Report calls/s, p50, p95, paid orders/min, errors"]
```

[deploy/speed_test.py · L161–167](../../deploy/speed_test.py#L161-L167)

```python
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--url", default="http://localhost:8088")
parser.add_argument("--buyers", type=int, default=20)
parser.add_argument("--seconds", type=float, default=15)
options = parser.parse_args()
if urlsplit(options.url).hostname not in {"localhost", "127.0.0.1"}:
    sys.exit("This test creates buyers and orders, so it only runs against this computer.")
```

Because the script registers synthetic buyers and places paid orders, it refuses to run against any host other than `localhost` or `127.0.0.1`.

[deploy/speed_test.py · L56–74](../../deploy/speed_test.py#L56-L74)

```python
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
```

Each simulated visitor keeps one HTTP connection open and uses `OnePacketConnection` to send headers and body in a single `sendall()`, avoiding a 40 ms delayed-ACK stall between Python's default two-write request and Docker Desktop. During ordering phases, HTTP `409` responses are treated as expected when stock runs out; any unexpected status increments the error counter and returns exit code `1`.

## What did it find?

Results with 20 buyers on one laptop. Compare them with each other, not with a real server:

| gunicorn | Product lists per second | Paid orders per minute | Same product for everyone |
| :--- | ---: | ---: | ---: |
| 2 processes × 4 threads (old default) | 70–100 | about 1,000 | – |
| 4 processes × 2 threads (new default) | 209 | 3,243 | 2,117 |
| 4 processes × 4 threads | – | 2,817 | 1,970 |
| 8 processes × 2 threads | – | 4,191 | 2,264 |

Threads of one Python process take turns on the processor, so more processes help and more threads don’t. The price is memory: about 240 MB instead of 155 MB. Set `WEB_CONCURRENCY` to about one process per processor core.

When everyone buys the same product, they wait for the same stock row. That limit stays whatever the number of processes.

## Failure and recovery

Run the script only against a seeded disposable copy (for example, `compose.prod.yaml` listening on `http://localhost:8088` with `ALLOW_SIMULATED_PAYMENTS=true`). Measurements on a laptop reflect local CPU, disk, and Docker Desktop overhead rather than production hardware capacity.

## How to check

The rate limits would stop the test buyers, so add these lines to the trial `.env.prod` first. Never use them on a real server.

```text
THROTTLE_AUTH_REGISTER=10000/min
THROTTLE_AUTH_LOGIN=10000/min
THROTTLE_PAYMENT=10000/min
```

With a disposable seeded stack running on `http://localhost:8088`, run from the repository root:

```powershell
python deploy/speed_test.py --url http://localhost:8088 --buyers 20 --seconds 15
```

Expect `0` unexpected error lines and exit code `0`.

Related · [Testing and quality gates](testing-and-quality-gates.md) · [Many requests at once](../concept/concurrency.md)

---

Previous · [Testing and quality gates](testing-and-quality-gates.md) · Next · [Adding a feature](adding-a-feature.md)
