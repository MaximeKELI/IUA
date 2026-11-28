from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.admissions.models import AdmissionApplication
from apps.admissions.serializers import (
    AdmissionApplicationSerializer,
    AdmissionDocumentsSerializer,
    AdmissionReviewSerializer,
    AdmissionRiChecklistSerializer,
)
from apps.core.permissions import require_permission
from apps.events.services import emit_event


class AdmissionCreateThrottle(AnonRateThrottle):
    scope = "admission"
    rate = "10/hour"


DEFAULT_DOCUMENTS = [
    {"id": "passport", "label": "Passeport (scan)", "provided": False, "url": ""},
    {"id": "diploma", "label": "Diplôme / relevés", "provided": False, "url": ""},
    {"id": "photo", "label": "Photo d'identité", "provided": False, "url": ""},
    {"id": "funding", "label": "Preuve de financement", "provided": False, "url": ""},
    {"id": "visa", "label": "Visa / intention visa", "provided": False, "url": ""},
]

DEFAULT_RI = {
    "visa": False,
    "housing": False,
    "insurance": False,
    "interview": False,
    "fees": False,
}


class AdmissionApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = AdmissionApplicationSerializer
    queryset = AdmissionApplication.objects.all()
    http_method_names = ["get", "post", "patch", "head", "options"]
    filterset_fields = ("status", "country")
    search_fields = ("email", "passport", "program", "nationality")
    ordering_fields = ("created_at", "status")

    def get_permissions(self):
        if self.action in ("create", "track"):
            return [AllowAny()]
        if self.action in ("list", "retrieve", "review", "set_ri_checklist", "partial_update"):
            return [require_permission("services.request.manage")()]
        if self.action == "set_documents":
            return [AllowAny()]  # token-gated in action
        return [IsAuthenticated()]

    def get_throttles(self):
        if self.action in ("create", "set_documents"):
            return [AdmissionCreateThrottle()]
        return super().get_throttles()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        app = serializer.save(
            status=AdmissionApplication.Status.SUBMITTED,
            documents=list(DEFAULT_DOCUMENTS),
            ri_checklist=dict(DEFAULT_RI),
        )
        emit_event(
            event_type="APPLICATION_SUBMITTED",
            aggregate_type="AdmissionApplication",
            aggregate_id=str(app.id),
            payload={
                "email": app.email,
                "program": app.program,
                "tracking_token": app.tracking_token,
            },
            source="admissions",
        )
        try:
            from apps.teaching.ops_views import log_audit

            log_audit(None, "admission.submitted", "AdmissionApplication", f"{app.email} ({app.id})")
        except Exception:
            import logging

            logging.getLogger("iua.audit").exception("admission audit failed")
        return Response(AdmissionApplicationSerializer(app).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="track/(?P<token>[^/.]+)")
    def track(self, request, token=None):
        """Public status lookup by tracking token (no account required)."""
        app = AdmissionApplication.objects.filter(tracking_token=token).first()
        if not app:
            return Response({"detail": "Dossier introuvable."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "tracking_token": app.tracking_token,
                "status": app.status,
                "status_label": app.get_status_display(),
                "program": app.program,
                "email": app.email,
                "created_at": app.created_at,
                "reviewed_at": app.reviewed_at,
                "documents": app.documents or [],
                "ri_checklist": app.ri_checklist or {},
            }
        )

    @action(detail=False, methods=["post"], url_path="documents")
    def set_documents(self, request):
        """Public update of document checklist via tracking token."""
        ser = AdmissionDocumentsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        app = AdmissionApplication.objects.filter(
            tracking_token=ser.validated_data["tracking_token"]
        ).first()
        if not app:
            return Response({"detail": "Dossier introuvable."}, status=status.HTTP_404_NOT_FOUND)
        if app.status in (AdmissionApplication.Status.ACCEPTED, AdmissionApplication.Status.REJECTED):
            return Response({"detail": "Dossier déjà tranché."}, status=status.HTTP_400_BAD_REQUEST)
        app.documents = ser.validated_data["documents"]
        app.save(update_fields=["documents", "updated_at"])
        return Response(AdmissionApplicationSerializer(app).data)

    @action(detail=True, methods=["post"], url_path="ri-checklist")
    def set_ri_checklist(self, request, pk=None):
        app = self.get_object()
        ser = AdmissionRiChecklistSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        app.ri_checklist = {**(app.ri_checklist or {}), **ser.validated_data["ri_checklist"]}
        app.save(update_fields=["ri_checklist", "updated_at"])
        return Response(AdmissionApplicationSerializer(app).data)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        app = self.get_object()
        ser = AdmissionReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        app.status = ser.validated_data["status"]
        if "staff_note" in ser.validated_data:
            app.staff_note = ser.validated_data["staff_note"]
        app.reviewed_by = request.user
        app.reviewed_at = timezone.now()
        app.save()
        if app.status == AdmissionApplication.Status.ACCEPTED:
            try:
                _provision_accepted_applicant(app)
            except Exception:
                import logging

                logging.getLogger("iua.admissions").exception("provision on accept failed")
            emit_event(
                event_type="APPLICATION_APPROVED",
                aggregate_type="AdmissionApplication",
                aggregate_id=str(app.id),
                payload={
                    "email": app.email,
                    "program": app.program,
                    "tracking_token": app.tracking_token,
                },
                source="admissions",
            )
        elif app.status == AdmissionApplication.Status.REJECTED:
            emit_event(
                event_type="APPLICATION_REJECTED",
                aggregate_type="AdmissionApplication",
                aggregate_id=str(app.id),
                payload={"email": app.email, "staff_note": app.staff_note},
                source="admissions",
            )
        try:
            from apps.teaching.ops_views import log_audit

            log_audit(
                request.user,
                f"admission.{app.status}",
                "AdmissionApplication",
                f"{app.email} ({app.id})",
            )
        except Exception:
            import logging

            logging.getLogger("iua.audit").exception("admission review audit failed")
        return Response(AdmissionApplicationSerializer(app).data)


def _provision_accepted_applicant(app: AdmissionApplication) -> None:
    """Create student user shell after acceptance (password via reset flow)."""
    import secrets

    from django.db import transaction

    from apps.academic.models import StudentProfile
    from apps.identity.models import User
    from apps.identity.services import assign_role

    local = (app.email or "candidat").split("@")[0][:40]
    with transaction.atomic():
        user = User.objects.filter(email__iexact=app.email).first()
        if not user:
            user = User.objects.create_user(
                email=app.email.lower(),
                password=secrets.token_urlsafe(24),
                first_name=local[:150] or "Candidat",
                last_name=(app.nationality or "Admis")[:150],
                is_active=True,
            )
        assign_role(user, "student")
        if not StudentProfile.objects.filter(user=user).exists():
            StudentProfile.objects.create(
                user=user,
                student_number=f"ADM-{str(app.id)[:8].upper()}",
                status="active",
                level="",
            )
        try:
            from apps.notifications.services import notify_user

            notify_user(
                user=user,
                title="Admission acceptée",
                body="Votre candidature IUA a été acceptée. Définissez votre mot de passe via « Mot de passe oublié ».",
                category="admissions",
                email=False,
            )
        except Exception:
            pass
