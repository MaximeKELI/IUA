import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.academic.models import StudentProfile
from apps.admissions.models import AdmissionApplication
from apps.events.services import emit_event, relay_pending
from apps.identity.bootstrap import seed_roles_and_permissions
from apps.identity.models import User
from apps.identity.services import assign_role
from apps.teaching.student_models import CareerOpportunity, LibraryItem


@pytest.fixture
def seeded():
    seed_roles_and_permissions()


def _student(email: str) -> User:
    user = User.objects.create_user(
        email=email, password="SecurePass123!", first_name="S", last_name="T"
    )
    assign_role(user, "student")
    StudentProfile.objects.create(user=user, student_number=email[:12])
    return user


@pytest.mark.django_db
def test_outbox_application_approved_sends_mail(seeded):
    mail.outbox.clear()
    app = AdmissionApplication.objects.create(
        country="SN",
        nationality="SN",
        passport="P1",
        phone="+221",
        email="outbox@example.com",
        program="Licence",
    )
    emit_event(
        event_type="APPLICATION_APPROVED",
        aggregate_type="AdmissionApplication",
        aggregate_id=str(app.id),
        payload={
            "email": app.email,
            "program": app.program,
            "tracking_token": app.tracking_token,
        },
    )
    assert relay_pending() >= 1
    assert any("Admission acceptée" in m.subject for m in mail.outbox)


@pytest.mark.django_db
def test_library_borrow_and_arrival(seeded):
    user = _student("lib@demo.iua.local")
    item = LibraryItem.objects.create(title="Algo", author="CLRS", available=True)
    client = APIClient()
    client.force_authenticate(user=user)
    borrow = client.post("/api/v1/student/library-loans/borrow/", {"item": str(item.id)}, format="json")
    assert borrow.status_code == 201, borrow.data
    item.refresh_from_db()
    assert item.available is False
    put = client.put("/api/v1/student/arrival-checklist/", {"items": {"visa": True}}, format="json")
    assert put.status_code == 200
    assert put.data["items"]["visa"] is True


@pytest.mark.django_db
def test_career_and_equivalence(seeded):
    user = _student("car@demo.iua.local")
    opp = CareerOpportunity.objects.create(title="Stage data", company="IUA", is_active=True)
    client = APIClient()
    client.force_authenticate(user=user)
    app = client.post(
        "/api/v1/student/career-applications/",
        {"opportunity": str(opp.id), "cover_note": "Motivé"},
        format="json",
    )
    assert app.status_code == 201, app.data
    eq = APIClient().post(
        "/api/v1/equivalences/",
        {
            "full_name": "Ada Lovelace",
            "email": "ada@example.com",
            "source_diploma": "Bac+2",
            "target_program": "Licence Info",
        },
        format="json",
    )
    assert eq.status_code == 201, eq.data
    assert eq.data["tracking_token"]
