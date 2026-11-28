"""Library loans, career applications, mobility, equivalence, arrival checklist."""

from __future__ import annotations

import secrets
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.academic.models import StudentProfile
from apps.core.permissions import require_permission
from apps.teaching.student_models import (
    ArrivalChecklist,
    CareerApplication,
    CareerOpportunity,
    EquivalenceRequest,
    LibraryItem,
    LibraryLoan,
    MobilityRequest,
)


def student_profile(user):
    return StudentProfile.objects.filter(user=user).first()


class LibraryLoanSerializer(serializers.ModelSerializer):
    item_title = serializers.CharField(source="item.title", read_only=True)

    class Meta:
        model = LibraryLoan
        fields = (
            "id",
            "item",
            "item_title",
            "borrowed_at",
            "due_at",
            "returned_at",
            "status",
        )
        read_only_fields = ("borrowed_at", "due_at", "returned_at", "status")


class CareerApplicationSerializer(serializers.ModelSerializer):
    opportunity_title = serializers.CharField(source="opportunity.title", read_only=True)

    class Meta:
        model = CareerApplication
        fields = (
            "id",
            "opportunity",
            "opportunity_title",
            "cover_note",
            "status",
            "created_at",
        )
        read_only_fields = ("status", "created_at")


class MobilityRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = MobilityRequest
        fields = (
            "id",
            "partner_name",
            "destination_country",
            "program_interest",
            "motivation",
            "semester",
            "status",
            "staff_note",
            "created_at",
        )
        read_only_fields = ("status", "staff_note", "created_at")


class EquivalenceRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquivalenceRequest
        fields = (
            "id",
            "tracking_token",
            "full_name",
            "email",
            "country",
            "source_diploma",
            "target_program",
            "notes",
            "documents",
            "status",
            "staff_note",
            "created_at",
        )
        read_only_fields = ("tracking_token", "status", "staff_note", "created_at")


class LibraryLoanViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LibraryLoanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        profile = student_profile(self.request.user)
        if not profile:
            return LibraryLoan.objects.none()
        return LibraryLoan.objects.filter(student=profile).select_related("item").order_by("-borrowed_at")

    @action(detail=False, methods=["post"])
    def borrow(self, request):
        profile = student_profile(request.user)
        if not profile:
            return Response({"detail": "Profil étudiant requis."}, status=400)
        item_id = request.data.get("item")
        item = LibraryItem.objects.filter(pk=item_id, available=True).first()
        if not item:
            return Response({"detail": "Ouvrage indisponible."}, status=400)
        active = LibraryLoan.objects.filter(student=profile, status=LibraryLoan.Status.ACTIVE).count()
        if active >= 3:
            return Response({"detail": "Maximum 3 emprunts actifs."}, status=400)
        loan = LibraryLoan.objects.create(
            item=item,
            student=profile,
            due_at=timezone.now() + timedelta(days=21),
        )
        item.available = False
        item.save(update_fields=["available", "updated_at"])
        return Response(LibraryLoanSerializer(loan).data, status=201)

    @action(detail=True, methods=["post"])
    def return_loan(self, request, pk=None):
        profile = student_profile(request.user)
        loan = self.get_queryset().filter(pk=pk).first()
        if not loan or loan.student_id != getattr(profile, "id", None):
            return Response({"detail": "Emprunt introuvable."}, status=404)
        if loan.status == LibraryLoan.Status.RETURNED:
            return Response(LibraryLoanSerializer(loan).data)
        loan.status = LibraryLoan.Status.RETURNED
        loan.returned_at = timezone.now()
        loan.save(update_fields=["status", "returned_at", "updated_at"])
        loan.item.available = True
        loan.item.save(update_fields=["available", "updated_at"])
        return Response(LibraryLoanSerializer(loan).data)


class CareerApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = CareerApplicationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        profile = student_profile(self.request.user)
        if not profile:
            return CareerApplication.objects.none()
        return CareerApplication.objects.filter(student=profile).select_related("opportunity")

    def perform_create(self, serializer):
        profile = student_profile(self.request.user)
        if not profile:
            raise serializers.ValidationError({"detail": "Profil étudiant requis."})
        opp = serializer.validated_data["opportunity"]
        if not CareerOpportunity.objects.filter(pk=opp.pk, is_active=True).exists():
            raise serializers.ValidationError({"opportunity": "Offre inactive."})
        serializer.save(student=profile, status=CareerApplication.Status.SUBMITTED)


class MobilityRequestViewSet(viewsets.ModelViewSet):
    serializer_class = MobilityRequestSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.has_perm_code("services.request.manage") or user.is_superuser:
            return MobilityRequest.objects.select_related("student__user").all().order_by("-created_at")
        profile = student_profile(user)
        if not profile:
            return MobilityRequest.objects.none()
        return MobilityRequest.objects.filter(student=profile).order_by("-created_at")

    def perform_create(self, serializer):
        profile = student_profile(self.request.user)
        if not profile:
            raise serializers.ValidationError({"detail": "Profil étudiant requis."})
        serializer.save(student=profile, status=MobilityRequest.Status.SUBMITTED)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        if not (
            request.user.has_perm_code("services.request.manage") or request.user.is_superuser
        ):
            return Response({"detail": "Permission refusée."}, status=403)
        obj = self.get_object()
        new_status = request.data.get("status")
        if new_status not in {
            MobilityRequest.Status.APPROVED,
            MobilityRequest.Status.REJECTED,
            MobilityRequest.Status.DONE,
        }:
            return Response({"detail": "Statut invalide."}, status=400)
        obj.status = new_status
        if "staff_note" in request.data:
            obj.staff_note = request.data.get("staff_note") or ""
        obj.save()
        return Response(MobilityRequestSerializer(obj).data)


class EquivalenceCreateThrottle(AnonRateThrottle):
    scope = "equivalence"
    rate = "10/hour"


class EquivalenceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = EquivalenceRequestSerializer
    queryset = EquivalenceRequest.objects.all().order_by("-created_at")
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action in ("create", "track"):
            return [AllowAny()]
        if self.action in ("list", "retrieve", "review"):
            return [require_permission("services.request.manage")()]
        return [IsAuthenticated()]

    def get_throttles(self):
        if self.action == "create":
            return [EquivalenceCreateThrottle()]
        return super().get_throttles()

    def perform_create(self, serializer):
        serializer.save(
            tracking_token=secrets.token_urlsafe(16),
            status=EquivalenceRequest.Status.SUBMITTED,
        )

    @action(detail=False, methods=["get"], url_path="track/(?P<token>[^/.]+)")
    def track(self, request, token=None):
        obj = EquivalenceRequest.objects.filter(tracking_token=token).first()
        if not obj:
            return Response({"detail": "Dossier introuvable."}, status=404)
        return Response(
            {
                "tracking_token": obj.tracking_token,
                "status": obj.status,
                "status_label": obj.get_status_display(),
                "full_name": obj.full_name,
                "source_diploma": obj.source_diploma,
                "target_program": obj.target_program,
                "created_at": obj.created_at,
            }
        )

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        obj = self.get_object()
        new_status = request.data.get("status")
        if new_status not in {
            EquivalenceRequest.Status.UNDER_REVIEW,
            EquivalenceRequest.Status.ACCEPTED,
            EquivalenceRequest.Status.REJECTED,
        }:
            return Response({"detail": "Statut invalide."}, status=400)
        obj.status = new_status
        if "staff_note" in request.data:
            obj.staff_note = request.data.get("staff_note") or ""
        obj.save()
        return Response(EquivalenceRequestSerializer(obj).data)


@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def arrival_checklist(request):
    row, _ = ArrivalChecklist.objects.get_or_create(user=request.user)
    if request.method == "GET":
        return Response({"items": row.items or {}, "updated_at": row.updated_at})
    items = request.data.get("items")
    if not isinstance(items, dict):
        return Response({"detail": "items doit être un objet."}, status=400)
    row.items = items
    row.save(update_fields=["items", "updated_at"])
    return Response({"items": row.items, "updated_at": row.updated_at})
