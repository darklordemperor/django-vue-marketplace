"""DRF views for the admin history."""

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import IsPlatformAdmin
from apps.audit.container import AuditContainer
from apps.audit.presentation.serializers import PagedAuditEntryResponseSerializer
from shared_kernel.presentation.pagination import PAGE_QUERY_PARAMETERS, parse_page_params


class AdminAuditEntryListAPIView(APIView):
    """GET /api/v1/audit/admin/entries/ — What admins did, newest first."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Audit"],
        summary="List what admins did, newest first (paginated)",
        parameters=PAGE_QUERY_PARAMETERS,
        responses={200: PagedAuditEntryResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        page = AuditContainer.list_audit_entries_query().execute(
            parse_page_params(request, default_page_size=20)
        )
        return Response(PagedAuditEntryResponseSerializer(page).data)
