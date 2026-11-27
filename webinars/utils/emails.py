"""Email notifications via Gmail SMTP (bilingual FR / EN)."""
import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

logger = logging.getLogger(__name__)


def _signature():
    return (
        "\n\n--\n"
        "Diawara Digital & Software (DDS-Mali)\n"
        f"{settings.CONTACT_EMAIL} | {settings.SITE_URL}"
    )


def send_email(to_email, subject, body, attachments=None):
    """Send a plain-text email. Returns {'success': bool, 'message': str}.

    attachments: optional list of (filename, content_bytes, mimetype) tuples.
    """
    if not to_email:
        return {'success': False, 'message': 'No recipient email'}
    try:
        message = EmailMessage(
            subject=subject,
            body=body + _signature(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
            reply_to=[settings.CONTACT_EMAIL],
        )
        for filename, content, mimetype in (attachments or []):
            message.attach(filename, content, mimetype)
        message.send(fail_silently=False)
        return {'success': True, 'message': 'Sent'}
    except Exception as e:
        logger.exception("Email send error to %s", to_email)
        return {'success': False, 'message': str(e)}


def send_webinar_confirmation(registration):
    w = registration.webinar
    when = timezone.localtime(w.date).strftime('%d/%m/%Y %H:%M') + ' GMT'

    details_fr = (
        f"Webinaire : {w.title}\n"
        f"Date : {when}\n"
        f"Intervenant : {w.speaker_name} – {w.speaker_role}\n"
    )
    details_en = (
        f"Webinar: {w.title}\n"
        f"Date: {when}\n"
        f"Speaker: {w.speaker_name} – {w.speaker_role}\n"
    )
    access_fr = access_en = ""
    if w.zoom_link:
        access_fr += f"Lien de la réunion : {w.zoom_link}\n"
        access_en += f"Meeting link: {w.zoom_link}\n"
    if w.zoom_password:
        access_fr += f"Mot de passe : {w.zoom_password}\n"
        access_en += f"Password: {w.zoom_password}\n"

    body = (
        f"Bonjour {registration.full_name},\n\n"
        f"Votre inscription est confirmée.\n\n{details_fr}{access_fr}\n"
        f"À bientôt !\n\n"
        f"────────────────────\n\n"
        f"Hello {registration.full_name},\n\n"
        f"Your registration is confirmed.\n\n{details_en}{access_en}\n"
        f"See you soon!"
    )
    return send_email(
        registration.email,
        f"✅ Inscription confirmée / Registration confirmed – {w.title}",
        body,
    )


def send_certificate_email(registration, cert_url: str):
    from .certificate import generate_certificate

    w = registration.webinar
    attachments = []
    try:
        safe_name = "".join(
            ch if ch.isalnum() or ch in " -_" else "_" for ch in registration.full_name
        ).strip().replace(" ", "_")
        attachments.append((
            f"Certificat_DDS-Mali_{safe_name}.pdf",
            generate_certificate(registration),
            "application/pdf",
        ))
    except Exception:
        logger.exception("Certificate PDF generation failed for %s", registration.pk)
    body = (
        f"Bonjour {registration.full_name},\n\n"
        f"Félicitations ! Vous avez participé avec succès à : {w.title}.\n"
        f"Votre certificat est joint à cet e-mail (PDF). Il reste aussi disponible ici :\n{cert_url}\n\n"
        f"Merci de votre participation !\n\n"
        f"────────────────────\n\n"
        f"Hello {registration.full_name},\n\n"
        f"Congratulations! You successfully completed: {w.title}.\n"
        f"Your certificate is attached to this email (PDF). It is also available here:\n{cert_url}\n\n"
        f"Thank you for participating!"
    )
    return send_email(
        registration.email,
        f"🎓 Votre certificat / Your certificate – {w.title}",
        body,
        attachments=attachments,
    )
