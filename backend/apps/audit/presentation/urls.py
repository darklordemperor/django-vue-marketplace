"""URL routing for /api/v1/audit/."""

from django.urls import path

from apps.audit.presentation.views import AdminAuditEntryListAPIView

urlpatterns = [
    path("admin/entries/", AdminAuditEntryListAPIView.as_view(), name="audit-admin-entries"),
]
