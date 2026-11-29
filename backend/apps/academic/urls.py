from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.academic.document_verify import document_verify
from apps.academic.document_views import (
    student_admission_letter_pdf,
    student_attestation_pdf,
    student_equivalence_pdf,
    student_transcript_pdf,
)
from apps.academic.program_catalog import (
    catalog_program_brochure_pdf,
    catalog_program_detail,
    catalog_programs_list,
)
from apps.academic.views import (
    AcademicYearViewSet,
    AdminRequestViewSet,
    CohortViewSet,
    CourseUnitViewSet,
    DepartmentViewSet,
    EnrollmentViewSet,
    FacultyViewSet,
    GradeViewSet,
    InstitutionViewSet,
    ProgramViewSet,
    StaffProfileViewSet,
    StudentProfileViewSet,
    SubjectViewSet,
    TeachingAssignmentViewSet,
)

router = DefaultRouter()
router.register(r"institutions", InstitutionViewSet, basename="institutions")
router.register(r"faculties", FacultyViewSet, basename="faculties")
router.register(r"departments", DepartmentViewSet, basename="departments")
router.register(r"programs", ProgramViewSet, basename="programs")
router.register(r"academic-years", AcademicYearViewSet, basename="academic-years")
router.register(r"cohorts", CohortViewSet, basename="cohorts")
router.register(r"course-units", CourseUnitViewSet, basename="course-units")
router.register(r"subjects", SubjectViewSet, basename="subjects")
router.register(r"students", StudentProfileViewSet, basename="students")
router.register(r"staff", StaffProfileViewSet, basename="staff")
router.register(r"enrollments", EnrollmentViewSet, basename="enrollments")
router.register(r"teaching-assignments", TeachingAssignmentViewSet, basename="teaching-assignments")
router.register(r"grades", GradeViewSet, basename="grades")
router.register(r"admin-requests", AdminRequestViewSet, basename="admin-requests")

urlpatterns = [
    path("documents/attestation/", student_attestation_pdf, name="documents-attestation"),
    path("documents/transcript/", student_transcript_pdf, name="documents-transcript"),
    path("documents/admission-letter/", student_admission_letter_pdf, name="documents-admission"),
    path("documents/equivalence/", student_equivalence_pdf, name="documents-equivalence"),
    path("documents/verify/<path:token>/", document_verify, name="documents-verify"),
    path("catalog/programs/", catalog_programs_list, name="catalog-programs"),
    path("catalog/programs/<slug:slug>/", catalog_program_detail, name="catalog-program-detail"),
    path(
        "catalog/programs/<slug:slug>/brochure.pdf",
        catalog_program_brochure_pdf,
        name="catalog-program-brochure",
    ),
    *router.urls,
]
