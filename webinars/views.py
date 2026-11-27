from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, Http404
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from .models import Webinar, WebinarRegistration
from .forms import WebinarRegistrationForm
from .utils.certificate import generate_certificate
from .utils.emails import send_webinar_confirmation, send_certificate_email


def webinar_list(request):
    now = timezone.now()
    all_webinars = Webinar.objects.all()

    # Auto-update status based on date+duration
    for w in all_webinars:
        from datetime import timedelta
        end_time = w.date + timedelta(minutes=w.duration_minutes)
        if timezone.now() > end_time and w.status != 'past':
            w.status = 'past'
            w.save(update_fields=['status'])
        elif w.date > timezone.now() and w.status == 'past':
            w.status = 'upcoming'
            w.save(update_fields=['status'])

    upcoming = Webinar.objects.exclude(status='past').order_by('date')
    past     = Webinar.objects.filter(status='past').order_by('-date')
    return render(request, 'webinars/list.html', {'upcoming': upcoming, 'past': past})


def webinar_detail(request, pk):
    webinar = get_object_or_404(Webinar, pk=pk)
    form = WebinarRegistrationForm()

    if request.method == 'POST':
        form = WebinarRegistrationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            if WebinarRegistration.objects.filter(webinar=webinar, email=email).exists():
                messages.warning(request, '⚠️ This email is already registered for this webinar.')
            elif webinar.is_full():
                messages.error(request, '❌ Sorry, this webinar is full.')
            else:
                reg = form.save(commit=False)
                reg.webinar = webinar
                reg.save()
                result = send_webinar_confirmation(reg)
                messages.success(request,
                    '🎉 Inscription confirmée ! / You are registered! '
                    'Check your email for the confirmation and meeting link.')
                if not result['success']:
                    messages.warning(request,
                        '⚠️ Le courriel de confirmation n\'a pas pu être envoyé. '
                        '/ The confirmation email could not be sent. We will contact you.')
                return redirect('webinars:detail', pk=pk)

    return render(request, 'webinars/detail.html', {'webinar': webinar, 'form': form})


def checkin(request, pk):
    """
    Check-in page for live webinar attendees.
    Host shares this URL in Zoom chat during the session.
    Participant enters their email → system marks them attended=True.
    """
    webinar = get_object_or_404(Webinar, pk=pk)
    checked_in = False
    error = None
    registration = None
    certificate_emailed = False

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if not email:
            error = 'Please enter your email.'
        else:
            try:
                registration = WebinarRegistration.objects.get(
                    webinar=webinar,
                    email__iexact=email
                )
                if registration.attended:
                    # Already checked in — just confirm again
                    checked_in = True
                else:
                    registration.attended = True
                    registration.save()
                    checked_in = True
                if webinar.certificate_enabled and not registration.certificate_sent:
                    cert_url = f"{settings.SITE_URL}{registration.certificate_url()}"
                    result = send_certificate_email(registration, cert_url)
                    if result['success']:
                        registration.certificate_sent = True
                        registration.save(update_fields=['certificate_sent'])
                        certificate_emailed = True
            except WebinarRegistration.DoesNotExist:
                error = 'No registration found for that email. Make sure you registered first.'

    ctx = {
        'webinar': webinar,
        'checked_in': checked_in,
        'registration': registration,
        'error': error,
        'certificate_emailed': certificate_emailed,
    }
    return render(request, 'webinars/Checkin.html', ctx)


def certificate_view(request, cert_code):
    reg = get_object_or_404(WebinarRegistration, certificate_code=cert_code)
    if not reg.attended:
        return render(request, 'webinars/certificate_not_ready.html', {'registration': reg})
    if request.GET.get('download'):
        pdf_bytes = generate_certificate(reg)
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="DDS_Certificate_{reg.full_name}.pdf"'
        return resp
    return render(request, 'webinars/certificate.html', {'registration': reg})


def certificate_pdf(request, cert_code):
    reg = get_object_or_404(WebinarRegistration, certificate_code=cert_code)
    if not reg.attended:
        return HttpResponse('Certificate not available yet.', status=403)
    pdf_bytes = generate_certificate(reg)
    resp = HttpResponse(pdf_bytes, content_type='application/pdf')
    resp['Content-Disposition'] = f'inline; filename="DDS_Certificate_{reg.full_name}.pdf"'
    return resp
