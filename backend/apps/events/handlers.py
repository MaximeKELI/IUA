"""Core cross-module event handlers for the foundation layer."""

from apps.events.models import OutboxMessage
from apps.events.registry import event_handler
from apps.notifications.services import notify_user, send_transactional_mail


@event_handler("USER_ROLE_ASSIGNED")
def on_user_role_assigned(message: OutboxMessage) -> None:
    from apps.identity.models import User

    user_id = message.aggregate_id
    role = message.payload.get("role")
    user = User.objects.filter(pk=user_id).first()
    if not user:
        return
    notify_user(
        user=user,
        title="Nouveau rôle attribué",
        body=f"Le rôle « {role} » vous a été attribué sur IUA Digital Campus.",
        category="identity",
        data={"event_id": str(message.id), "role": role},
    )


@event_handler("STUDENT_REGISTERED")
def on_student_registered(message: OutboxMessage) -> None:
    from apps.identity.models import User

    email = message.payload.get("email")
    user = User.objects.filter(email=email).first() if email else None
    if not user:
        return
    notify_user(
        user=user,
        title="Bienvenue à l'IUA",
        body="Votre dossier étudiant est actif. Accédez à votre portail Digital Campus.",
        category="admissions",
        data={"event_id": str(message.id)},
    )


@event_handler("APPLICATION_SUBMITTED")
def on_application_submitted(message: OutboxMessage) -> None:
    email = message.payload.get("email")
    token = message.payload.get("tracking_token") or ""
    program = message.payload.get("program") or "—"
    if not email:
        return
    send_transactional_mail(
        to=email,
        subject="IUA — Candidature reçue",
        body=(
            f"Bonjour,\n\n"
            f"Nous avons bien reçu votre candidature ({program}).\n"
            f"Token de suivi : {token}\n"
            f"Consultez le statut sur le portail international /suivi.\n\n"
            f"— IUA Digital Campus / Relations internationales"
        ),
    )


@event_handler("APPLICATION_APPROVED")
def on_application_approved(message: OutboxMessage) -> None:
    email = message.payload.get("email")
    program = message.payload.get("program") or "—"
    token = message.payload.get("tracking_token") or ""
    if not email:
        return
    send_transactional_mail(
        to=email,
        subject="IUA — Admission acceptée",
        body=(
            f"Bonjour,\n\n"
            f"Votre candidature à l'Institut Universitaire d'Abidjan a été acceptée.\n"
            f"Programme : {program}\n"
            f"Token de suivi : {token}\n\n"
            f"Définissez votre mot de passe via « Mot de passe oublié » sur le portail "
            f"avec l'adresse {email}.\n\n"
            f"— IUA Digital Campus / Relations internationales"
        ),
    )


@event_handler("APPLICATION_REJECTED")
def on_application_rejected(message: OutboxMessage) -> None:
    email = message.payload.get("email")
    note = (message.payload.get("staff_note") or "").strip()
    if not email:
        return
    send_transactional_mail(
        to=email,
        subject="IUA — Décision sur votre candidature",
        body=(
            f"Bonjour,\n\n"
            f"Après examen, nous ne pouvons pas donner une suite favorable "
            f"à votre candidature pour le moment.\n"
            f"{('Motif : ' + note) if note else ''}\n\n"
            f"— IUA Digital Campus / Relations internationales"
        ),
    )


@event_handler("GRADE_PUBLISHED")
def on_grade_published(message: OutboxMessage) -> None:
    from apps.identity.models import User

    user_id = message.payload.get("user_id") or message.aggregate_id
    user = User.objects.filter(pk=user_id).first()
    if not user:
        return
    title = message.payload.get("title") or "Note publiée"
    body = message.payload.get("body") or "Une note a été publiée sur votre portail."
    notify_user(
        user=user,
        title=title,
        body=body,
        category="grades",
        data={"event_id": str(message.id), "grade_id": message.payload.get("grade_id")},
    )


@event_handler("ADMIN_REQUEST_UPDATED")
def on_admin_request_updated(message: OutboxMessage) -> None:
    from apps.identity.models import User

    user_id = message.payload.get("user_id")
    user = User.objects.filter(pk=user_id).first() if user_id else None
    if not user:
        return
    title = message.payload.get("title") or "Demande mise à jour"
    body = message.payload.get("body") or ""
    notify_user(
        user=user,
        title=title,
        body=body,
        category="admin_requests",
        data={
            "event_id": str(message.id),
            "request_id": message.payload.get("request_id"),
            "status": message.payload.get("status"),
        },
    )


@event_handler("ADMISSION_REMINDER")
def on_admission_reminder(message: OutboxMessage) -> None:
    email = message.payload.get("email")
    token = message.payload.get("tracking_token") or ""
    if not email:
        return
    send_transactional_mail(
        to=email,
        subject="IUA — Relance : pièces de candidature",
        body=(
            f"Bonjour,\n\n"
            f"Votre dossier est encore en attente de pièces ou d'examen.\n"
            f"Token de suivi : {token}\n"
            f"Complétez votre dossier si besoin, puis consultez /international/suivi.\n\n"
            f"— IUA Relations internationales"
        ),
    )
