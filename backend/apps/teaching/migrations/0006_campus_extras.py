import secrets

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def _eq_token():
    return secrets.token_urlsafe(16)


class Migration(migrations.Migration):
    dependencies = [
        ("teaching", "0005_attendance_record_indexes"),
        ("academic", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LibraryLoan",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("borrowed_at", models.DateTimeField(auto_now_add=True)),
                ("due_at", models.DateTimeField()),
                ("returned_at", models.DateTimeField(blank=True, null=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("active", "En cours"),
                            ("returned", "Rendu"),
                            ("overdue", "En retard"),
                        ],
                        db_index=True,
                        default="active",
                        max_length=16,
                    ),
                ),
                (
                    "item",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="loans",
                        to="teaching.libraryitem",
                    ),
                ),
                (
                    "student",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="library_loans",
                        to="academic.studentprofile",
                    ),
                ),
            ],
            options={"abstract": False},
        ),
        migrations.CreateModel(
            name="CareerApplication",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("cover_note", models.TextField(blank=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("submitted", "Soumise"),
                            ("reviewing", "En examen"),
                            ("shortlisted", "Présélection"),
                            ("rejected", "Refusée"),
                            ("hired", "Retenue"),
                        ],
                        default="submitted",
                        max_length=16,
                    ),
                ),
                (
                    "opportunity",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="applications",
                        to="teaching.careeropportunity",
                    ),
                ),
                (
                    "student",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="career_applications",
                        to="academic.studentprofile",
                    ),
                ),
            ],
            options={"unique_together": {("opportunity", "student")}},
        ),
        migrations.CreateModel(
            name="MobilityRequest",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("partner_name", models.CharField(blank=True, max_length=255)),
                ("destination_country", models.CharField(max_length=128)),
                ("program_interest", models.CharField(blank=True, max_length=255)),
                ("motivation", models.TextField(blank=True)),
                ("semester", models.CharField(blank=True, max_length=64)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("draft", "Brouillon"),
                            ("submitted", "Soumise"),
                            ("approved", "Approuvée"),
                            ("rejected", "Refusée"),
                            ("done", "Terminée"),
                        ],
                        default="submitted",
                        max_length=16,
                    ),
                ),
                ("staff_note", models.TextField(blank=True)),
                (
                    "student",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="mobility_requests",
                        to="academic.studentprofile",
                    ),
                ),
            ],
            options={"abstract": False},
        ),
        migrations.CreateModel(
            name="EquivalenceRequest",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tracking_token", models.CharField(db_index=True, max_length=64, unique=True)),
                ("full_name", models.CharField(max_length=255)),
                ("email", models.EmailField(db_index=True, max_length=254)),
                ("country", models.CharField(blank=True, max_length=128)),
                ("source_diploma", models.CharField(max_length=255)),
                ("target_program", models.CharField(blank=True, max_length=255)),
                ("notes", models.TextField(blank=True)),
                ("documents", models.JSONField(blank=True, default=list)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("submitted", "Soumise"),
                            ("under_review", "En examen"),
                            ("accepted", "Acceptée"),
                            ("rejected", "Refusée"),
                        ],
                        default="submitted",
                        max_length=16,
                    ),
                ),
                ("staff_note", models.TextField(blank=True)),
            ],
            options={"abstract": False},
        ),
        migrations.CreateModel(
            name="ArrivalChecklist",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("items", models.JSONField(blank=True, default=dict)),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="arrival_checklist",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"abstract": False},
        ),
    ]
