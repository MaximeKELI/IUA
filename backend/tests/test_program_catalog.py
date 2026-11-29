import pytest
from rest_framework.test import APIClient

from apps.academic.models import Faculty, Institution, Program
from apps.identity.bootstrap import seed_roles_and_permissions
from apps.identity.models import User
from apps.identity.services import assign_role


@pytest.fixture
def seeded():
    seed_roles_and_permissions()


@pytest.mark.django_db
def test_public_catalog_and_brochure(seeded):
    inst = Institution.objects.create(code="IUA", name="IUA")
    fac = Faculty.objects.create(institution=inst, code="FSEG", name="Gestion")
    Program.objects.create(
        faculty=fac,
        code="LGE",
        name="Licence Gestion",
        degree_level="license",
        is_public=True,
        is_active=True,
        presentation="Formation en management.",
        entry_level="BAC",
    )
    draft = Program.objects.create(
        faculty=fac,
        code="MDR",
        name="Master Secret",
        degree_level="master",
        is_public=False,
        is_active=True,
    )
    client = APIClient()
    listed = client.get("/api/v1/catalog/programs/")
    assert listed.status_code == 200
    slugs = {p["slug"] for p in listed.data}
    assert any("lge" in s for s in slugs)
    assert not any(draft.slug == s for s in slugs)

    pub = Program.objects.get(code="LGE")
    detail = client.get(f"/api/v1/catalog/programs/{pub.slug}/")
    assert detail.status_code == 200
    assert detail.data["name"] == "Licence Gestion"

    pdf = client.get(f"/api/v1/catalog/programs/{pub.slug}/brochure.pdf")
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    hidden = client.get(f"/api/v1/catalog/programs/{draft.slug}/")
    assert hidden.status_code == 404


@pytest.mark.django_db
def test_staff_brochure_for_draft(seeded):
    inst = Institution.objects.create(code="IUA2", name="IUA2")
    fac = Faculty.objects.create(institution=inst, code="FST", name="Sciences")
    prog = Program.objects.create(
        faculty=fac,
        code="LINF",
        name="Licence Info",
        degree_level="license",
        is_public=False,
    )
    admin = User.objects.create_user(
        email="prog-admin@demo.iua.local",
        password="SecurePass123!",
        first_name="A",
        last_name="D",
    )
    assign_role(admin, "admin")
    client = APIClient()
    client.force_authenticate(user=admin)
    res = client.get(f"/api/v1/programs/{prog.id}/brochure/")
    assert res.status_code == 200
    assert res.content[:4] == b"%PDF"
