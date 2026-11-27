from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Scholarship, ScholarshipApplication
from .forms import ScholarshipApplicationForm
from .utils.emails import send_scholarship_confirmation


def scholarship_list(request):
    from django.utils import timezone
    country = request.GET.get('country', '')
    level   = request.GET.get('level', '')
    today   = timezone.now().date()

    qs = Scholarship.objects.filter(is_active=True)
    if country:
        qs = qs.filter(country=country)
    if level:
        qs = qs.filter(level=level)

    open_scholarships   = qs.filter(deadline__gte=today).order_by('deadline')
    closed_scholarships = qs.filter(deadline__lt=today).order_by('-deadline')
    featured = Scholarship.objects.filter(is_active=True, is_featured=True, deadline__gte=today)

    return render(request, 'scholarships/list.html', {
        'open_scholarships':   open_scholarships,
        'closed_scholarships': closed_scholarships,
        'featured':   featured,
        'country':    country,
        'level':      level,
        'country_choices': Scholarship.COUNTRY_CHOICES,
        'level_choices':   Scholarship.LEVEL_CHOICES,
    })

def scholarship_detail(request, pk):
    scholarship = get_object_or_404(Scholarship, pk=pk, is_active=True)
    form = ScholarshipApplicationForm()

    if request.method == 'POST':
        form = ScholarshipApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            app = form.save(commit=False)
            app.scholarship = scholarship
            app.save()
            # Send email confirmation
            result = send_scholarship_confirmation(app)
            messages.success(request,
                f'✅ Candidature envoyée / Application submitted! Ref: APP-{app.pk:05d}. '
                'Check your email for confirmation.')
            if not result['success']:
                messages.warning(request,
                    '⚠️ Le courriel de confirmation n\'a pas pu être envoyé. '
                    '/ The confirmation email could not be sent.')
            return redirect('scholarships:detail', pk=pk)

    return render(request, 'scholarships/detail.html', {'scholarship': scholarship, 'form': form})
