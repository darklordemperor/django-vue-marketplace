"""A local HTTP server that answers like the parts of Stripe's API this project uses.

Also runs on its own for browser tests: python tests/wave6/fake_stripe.py 8020
"""

import hashlib
import hmac
import json
import sys
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qsl, urlsplit

SECRET_KEY = "sk_test_fake"
WEBHOOK_SECRET = "whsec_fake"


@dataclass
class StripeState:
    """Everything the fake remembers."""

    sessions: dict[str, dict[str, Any]] = field(default_factory=dict)
    refunds: list[dict[str, str]] = field(default_factory=list)
    replies: dict[str, dict[str, Any]] = field(default_factory=dict)
    fail_with: list[int] = field(default_factory=list)

    def pay(self, session_id: str) -> dict[str, Any]:
        """The buyer completes the payment page."""
        session = self.sessions[session_id]
        session.update(payment_status="paid", payment_intent=f"pi_{session_id}")
        return session


def signed_event(
    session: dict[str, Any], *, secret: str = WEBHOOK_SECRET, age_seconds: int = 0
) -> tuple[bytes, str]:
    """Build a checkout.session.completed event and its Stripe-Signature header."""
    event = {
        "type": "checkout.session.completed",
        "livemode": False,
        "data": {"object": session},
    }
    payload = json.dumps(event).encode()
    timestamp = str(int(time.time()) - age_seconds)
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256)
    return payload, f"t={timestamp},v1={'0' * 64},v1={digest.hexdigest()},v0=ignored"


def start_fake_stripe(port: int = 0) -> tuple[ThreadingHTTPServer, StripeState]:
    state = StripeState()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            session = state.sessions.get(path.rpartition("/")[2])
            if path.startswith("/pay/") and session is not None:
                # Browser tests land here instead of on Stripe's page, and always pay
                state.pay(session["id"])
                back_to = session["success_url"].replace("{CHECKOUT_SESSION_ID}", session["id"])
                self.send_response(303)
                self.send_header("Location", back_to)
                self.end_headers()
            elif session is None:
                self._reply(404, {"error": {"code": "resource_missing"}})
            else:
                self._reply(200, session)

        def do_POST(self) -> None:
            raw = self.rfile.read(int(self.headers["Content-Length"])).decode()
            form = dict(parse_qsl(raw))
            if self.headers["Authorization"] != f"Bearer {SECRET_KEY}":
                self._reply(401, {"error": {"type": "invalid_request_error"}})
            elif state.fail_with:
                self._reply(state.fail_with.pop(0), {"error": {"type": "api_error"}})
            else:
                self._reply(200, self._once(self.headers["Idempotency-Key"], form))

        def _once(self, key: str, form: dict[str, str]) -> dict[str, Any]:
            if key not in state.replies:
                is_refund = self.path == "/v1/refunds"
                state.replies[key] = self._refund(form) if is_refund else self._session(form)
            return state.replies[key]

        def _refund(self, form: dict[str, str]) -> dict[str, Any]:
            state.refunds.append(form)
            return {"id": f"re_{len(state.refunds)}", "status": "succeeded"}

        def _session(self, form: dict[str, str]) -> dict[str, Any]:
            assert int(form["expires_at"]) >= time.time() + 30 * 60, "Stripe refuses this"
            session_id = f"cs_test_{len(state.sessions) + 1}"
            state.sessions[session_id] = {
                "id": session_id,
                "url": f"http://{self.headers['Host']}/pay/{session_id}",
                "client_reference_id": form["client_reference_id"],
                "amount_total": int(form["line_items[0][price_data][unit_amount]"]),
                "currency": form["line_items[0][price_data][currency]"],
                "payment_status": "unpaid",
                "payment_intent": None,
                "success_url": form["success_url"],
            }
            return state.sessions[session_id]

        def _reply(self, status: int, body: dict[str, Any]) -> None:
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:
            """Keep test output quiet."""

    return ThreadingHTTPServer(("127.0.0.1", port), Handler), state


if __name__ == "__main__":
    start_fake_stripe(int(sys.argv[1]))[0].serve_forever()
