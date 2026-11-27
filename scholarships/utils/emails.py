"""Scholarship email notifications via Gmail SMTP (bilingual FR / EN)."""
from django.conf import settings

from webinars.utils.emails import send_email


def send_scholarship_confirmation(application):
    sch = application.scholarship
    ref = f"APP-{application.pk:05d}"
    body = (
        f"Bonjour {application.full_name},\n\n"
        f"Nous avons bien reçu votre candidature :\n"
        f"Bourse : {sch.title}\n"
        f"Université : {sch.university}\n"
        f"Pays : {sch.get_country_display()}\n"
        f"Référence : {ref}\n\n"
        f"Notre équipe l'examinera et vous répondra sous 5 à 7 jours ouvrables.\n"
        f"Une question ? Écrivez-nous : {settings.CONTACT_EMAIL}\n\n"
        f"────────────────────\n\n"
        f"Hello {application.full_name},\n\n"
        f"We have received your application:\n"
        f"Scholarship: {sch.title}\n"
        f"University: {sch.university}\n"
        f"Country: {sch.get_country_display()}\n"
        f"Reference: {ref}\n\n"
        f"Our team will review it and get back to you within 5-7 business days.\n"
        f"Questions? Email us: {settings.CONTACT_EMAIL}"
    )
    return send_email(
        application.email,
        f"📬 Candidature reçue / Application received – {ref}",
        body,
    )


STATUS_TEXT = {
    'reviewing': (
        "Votre candidature est maintenant en cours d'examen par notre équipe.",
        "Your application is now under review by our team.",
    ),
    'accepted': (
        "Félicitations ! Votre candidature a été ACCEPTÉE. "
        "Nous vous contacterons bientôt avec les prochaines étapes.",
        "Congratulations! Your application has been ACCEPTED. "
        "We will contact you soon with the next steps.",
    ),
    'rejected': (
        "Malheureusement, votre candidature n'a pas été retenue cette fois. "
        "N'hésitez pas à postuler à d'autres opportunités.",
        "Unfortunately, your application was not selected this time. "
        "Please apply to other opportunities.",
    ),
}


def send_scholarship_status_update(application):
    texts = STATUS_TEXT.get(application.status)
    if not texts:
        return {'success': False, 'message': 'No message for this status'}
    fr, en = texts
    ref = f"APP-{application.pk:05d}"
    title = application.scholarship.title
    body = (
        f"Bonjour {application.full_name},\n\n{fr}\n\n"
        f"Bourse : {title}\nRéférence : {ref}\n\n"
        f"────────────────────\n\n"
        f"Hello {application.full_name},\n\n{en}\n\n"
        f"Scholarship: {title}\nReference: {ref}"
    )
    return send_email(
        application.email,
        f"📬 Mise à jour / Scholarship update – {ref}",
        body,
    )
