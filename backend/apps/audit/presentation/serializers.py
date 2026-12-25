"""Response serializers for the admin history."""

from rest_framework import serializers

from apps.audit.domain.entities import AuditAction


class AuditEntryResponseSerializer(serializers.Serializer):
    """One line of the history."""

    id = serializers.UUIDField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    actor_email = serializers.CharField(source="actor.email", read_only=True)
    action = serializers.ChoiceField(choices=[a.value for a in AuditAction], read_only=True)
    target_id = serializers.UUIDField(source="subject.target_id", read_only=True, allow_null=True)
    target_label = serializers.CharField(source="subject.label", read_only=True)
    amount_satang = serializers.IntegerField(
        source="subject.amount_satang", read_only=True, allow_null=True
    )
    note = serializers.CharField(source="subject.note", read_only=True)
    request_id = serializers.CharField(read_only=True)


class PagedAuditEntryResponseSerializer(serializers.Serializer):
    """Paginated history envelope."""

    items = AuditEntryResponseSerializer(many=True, read_only=True)
    total_count = serializers.IntegerField(read_only=True)
    page = serializers.IntegerField(read_only=True)
    page_size = serializers.IntegerField(read_only=True)
    total_pages = serializers.IntegerField(read_only=True)
