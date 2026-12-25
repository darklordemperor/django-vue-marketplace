"""GET /api/v1/notifications/stream/ — server-sent events when a user has something new.

An open stream lasts for minutes. On the normal web server each one would block a thread, so
this only works on the async server (the `live` service). Elsewhere it answers 204, and the
browser asks for news every half minute instead.
"""

from uuid import UUID

from asgiref.sync import sync_to_async
from django.core.handlers.asgi import ASGIRequest
from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse, StreamingHttpResponse
from django.views.decorators.http import require_GET
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.notifications.container import NotificationsContainer


@require_GET
async def notification_stream(
    request: HttpRequest,
) -> HttpResponse | StreamingHttpResponse:
    if not isinstance(request, ASGIRequest):
        return HttpResponse(status=204)
    session = await sync_to_async(_authenticate)(request)
    if session is None:
        return JsonResponse(
            {
                "error": {
                    "code": "not_authenticated",
                    "message": "Please sign in again.",
                    "details": {},
                }
            },
            status=401,
        )
    user_id, expires_at = session
    return StreamingHttpResponse(
        NotificationsContainer.live_event_stream(user_id, until=expires_at),
        content_type="text/event-stream",
        # no-transform: compressing would hold small events back
        headers={"Cache-Control": "no-cache, no-transform"},
    )


def _authenticate(request: HttpRequest) -> tuple[UUID, float] | None:
    """The user and when their access token expires."""
    try:
        found = JWTAuthentication().authenticate(Request(request))
    except AuthenticationFailed:
        return None
    finally:
        # Otherwise every open browser would keep a database connection
        connection.close()
    if found is None:
        return None
    user, token = found
    return UUID(str(user.pk)), float(token["exp"])
