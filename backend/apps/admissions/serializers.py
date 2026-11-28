from rest_framework import serializers

from apps.admissions.models import AdmissionApplication


class AdmissionApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdmissionApplication
        fields = (
            "id",
            "country",
            "nationality",
            "passport",
            "phone",
            "email",
            "program",
            "diploma",
            "payment_preference",
            "status",
            "tracking_token",
            "documents",
            "ri_checklist",
            "reminder_sent_at",
            "staff_note",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "status",
            "tracking_token",
            "reminder_sent_at",
            "staff_note",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        )


class AdmissionReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            AdmissionApplication.Status.UNDER_REVIEW,
            AdmissionApplication.Status.ACCEPTED,
            AdmissionApplication.Status.REJECTED,
        ]
    )
    staff_note = serializers.CharField(required=False, allow_blank=True)


class AdmissionDocumentsSerializer(serializers.Serializer):
    tracking_token = serializers.CharField()
    documents = serializers.ListField(child=serializers.DictField(), allow_empty=True)


class AdmissionRiChecklistSerializer(serializers.Serializer):
    ri_checklist = serializers.DictField()
