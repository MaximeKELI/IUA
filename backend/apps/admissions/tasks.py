"""Admission reminder cron — pending dossiers older than 7 days."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.events.services import emit_event


@shared_task(name="admissions.send_pending_reminders")
def send_pending_reminders(days: int = 7, limit: int = 50) -> int:
    from apps.admissions.models import AdmissionApplication

    cutoff = timezone.now() - timedelta(days=days)
    qs = (
        AdmissionApplication.objects.filter(
            status__in=[
                AdmissionApplication.Status.SUBMITTED,
                AdmissionApplication.Status.UNDER_REVIEW,
            ],
            created_at__lte=cutoff,
            reminder_sent_at__isnull=True,
        )
        .order_by("created_at")[:limit]
    )
    count = 0
    for app in qs:
        emit_event(
            event_type="ADMISSION_REMINDER",
            aggregate_type="AdmissionApplication",
            aggregate_id=str(app.id),
            payload={"email": app.email, "tracking_token": app.tracking_token},
            source="admissions.reminders",
        )
        app.reminder_sent_at = timezone.now()
        app.save(update_fields=["reminder_sent_at", "updated_at"])
        count += 1
    return count
