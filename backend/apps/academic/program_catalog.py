"""Public program catalog + PDF brochure (plaquette)."""

from __future__ import annotations

from io import BytesIO

from django.db.models import Q
from django.http import HttpResponse
from django.utils.text import slugify
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.academic.models import CourseUnit, Program


class CatalogThrottle(AnonRateThrottle):
    scope = "program_catalog"
    rate = "120/hour"


DEGREE_LABEL = {
    "license": "Licence / Bachelor",
    "master": "Master / MSc",
    "doctorate": "Doctorat / PhD",
    "certificate": "Certificat",
    "other": "Formation",
}


class PublicProgramListSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.name", read_only=True)
    degree_label = serializers.SerializerMethodField()

    class Meta:
        model = Program
        fields = (
            "id",
            "slug",
            "code",
            "name",
            "degree_level",
            "degree_label",
            "duration_years",
            "description",
            "faculty_name",
            "entry_level",
            "study_modes",
            "internship_required",
            "campus_location",
            "sector",
            "keywords",
            "is_public",
        )

    def get_degree_label(self, obj):
        return DEGREE_LABEL.get(obj.degree_level, obj.degree_level)


class PublicProgramDetailSerializer(PublicProgramListSerializer):
    course_units = serializers.SerializerMethodField()

    class Meta(PublicProgramListSerializer.Meta):
        fields = PublicProgramListSerializer.Meta.fields + (
            "presentation",
            "admission_conditions",
            "careers",
            "contact_info",
            "director_name",
            "course_units",
        )

    def get_course_units(self, obj):
        units = (
            CourseUnit.objects.filter(program=obj)
            .prefetch_related("subjects")
            .order_by("semester", "code")
        )
        out = []
        for u in units:
            out.append(
                {
                    "id": str(u.id),
                    "code": u.code,
                    "name": u.name,
                    "credits": str(u.credits),
                    "semester": u.semester,
                    "subjects": [
                        {
                            "code": s.code,
                            "name": s.name,
                            "hours": s.hours,
                            "coefficient": str(s.coefficient),
                        }
                        for s in u.subjects.all().order_by("code")
                    ],
                }
            )
        return out


def _public_qs():
    return (
        Program.objects.filter(is_public=True, is_active=True)
        .select_related("faculty")
        .order_by("degree_level", "name")
    )


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([CatalogThrottle])
def catalog_programs_list(request):
    qs = _public_qs()
    degree = request.query_params.get("degree_level")
    if degree:
        qs = qs.filter(degree_level=degree)
    q = (request.query_params.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(name__icontains=q) | Q(keywords__icontains=q) | Q(code__icontains=q)
        )
    return Response(PublicProgramListSerializer(qs[:100], many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([CatalogThrottle])
def catalog_program_detail(request, slug: str):
    program = _public_qs().filter(slug=slug).first()
    if not program:
        return Response({"detail": "Formation introuvable."}, status=404)
    return Response(PublicProgramDetailSerializer(program).data)


def _build_brochure_pdf(program: Program) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 56

    def line(text: str, size=11, bold=False, gap=16):
        nonlocal y
        if y < 64:
            c.showPage()
            y = height - 56
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        # wrap roughly
        max_chars = 95 if size <= 11 else 70
        text = text or ""
        while text:
            chunk = text[:max_chars]
            text = text[max_chars:]
            c.drawString(48, y, chunk)
            y -= gap

    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2, y, "Institut Universitaire d'Abidjan")
    y -= 22
    c.setFont("Helvetica", 9)
    c.drawCentredString(width / 2, y, "Plaquette de formation · Digital Campus")
    y -= 28

    line(program.name.upper(), size=13, bold=True, gap=18)
    line(f"{DEGREE_LABEL.get(program.degree_level, program.degree_level)} · {program.code}", size=10)
    line(f"Faculté : {program.faculty.name if program.faculty_id else '—'}", size=10)
    if program.entry_level:
        line(f"Niveau d'entrée : {program.entry_level}", size=10)
    line(f"Durée : {program.duration_years} an(s)", size=10)
    if program.study_modes:
        line(f"Régime : {program.study_modes}", size=10)
    if program.campus_location:
        line(f"Lieu : {program.campus_location}", size=10)
    if program.sector:
        line(f"Secteur : {program.sector}", size=10)
    line(f"Stage : {'Obligatoire' if program.internship_required else 'Selon maquette'}", size=10)
    if program.director_name:
        line(f"Responsable : {program.director_name}", size=10)
    y -= 8

    body = program.presentation or program.description
    if body:
        line("Présentation", size=12, bold=True, gap=18)
        for para in body.split("\n"):
            line(para.strip() or " ", size=9, gap=12)
        y -= 6

    if program.admission_conditions:
        line("Admission", size=12, bold=True, gap=18)
        for para in program.admission_conditions.split("\n"):
            line(para.strip() or " ", size=9, gap=12)
        y -= 6

    units = CourseUnit.objects.filter(program=program).prefetch_related("subjects").order_by("semester", "code")
    if units.exists():
        line("Maquette / Unités d'enseignement", size=12, bold=True, gap=18)
        for u in units:
            line(
                f"S{u.semester} · {u.code} — {u.name} ({u.credits} ECTS)",
                size=9,
                bold=True,
                gap=12,
            )
            for s in u.subjects.all().order_by("code"):
                line(f"  · {s.code} {s.name} — {s.hours}h · coef {s.coefficient}", size=8, gap=11)

    if program.careers:
        y -= 4
        line("Débouchés", size=12, bold=True, gap=18)
        for para in program.careers.split("\n"):
            line(para.strip() or " ", size=9, gap=12)

    if program.contact_info:
        y -= 4
        line("Contact", size=12, bold=True, gap=18)
        for para in program.contact_info.split("\n"):
            line(para.strip() or " ", size=9, gap=12)

    y -= 12
    line("Document généré électroniquement — IUA Digital Campus", size=8, gap=10)
    c.showPage()
    c.save()
    return buf.getvalue()


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([CatalogThrottle])
def catalog_program_brochure_pdf(request, slug: str):
    program = _public_qs().filter(slug=slug).first()
    # Staff can download brochure even if not yet public
    if not program and request.user and request.user.is_authenticated:
        program = Program.objects.select_related("faculty").filter(slug=slug).first()
    if not program:
        return Response({"detail": "Formation introuvable."}, status=404)
    pdf = _build_brochure_pdf(program)
    filename = f"plaquette-{slugify(program.slug or program.code)}.pdf"
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
