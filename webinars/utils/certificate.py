import io
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from PIL import Image
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = 1200, 896
CREAM = (0xF9 / 255, 0xF7 / 255, 0xF2 / 255)
NAVY = (0x0B / 255, 0x25 / 255, 0x45 / 255)
GREY = (0.45, 0.45, 0.45)

MOIS_FR = [
    'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
    'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre',
]


def _template_path():
    return Path(settings.BASE_DIR) / 'static' / 'certificate' / 'certificate_template.png'


def _safe(text):
    return text.encode('cp1252', 'replace').decode('cp1252')


def _y(y_img):
    return PAGE_H - y_img


def _mask(c, x0, x1, y0_img, y1_img):
    c.setFillColorRGB(*CREAM)
    c.rect(x0, _y(y1_img), x1 - x0, y1_img - y0_img, fill=1, stroke=0)


def _fit(c, text, font, size, max_w, min_size=14):
    while size > min_size and c.stringWidth(text, font, size) > max_w:
        size -= 1
    return size


def _duration_fr(minutes):
    h, m = divmod(int(minutes), 60)
    if h and m:
        return f'{h} h {m:02d} min'
    if h:
        return f'{h} h'
    return f'{m} min'


def _date_fr(dt):
    dt = timezone.localtime(dt) if timezone.is_aware(dt) else dt
    return dt.day, MOIS_FR[dt.month - 1], dt.year


def generate_certificate(registration):
    """Return the PDF bytes of the certificate (template + dynamic French text)."""
    webinar = registration.webinar
    jour, mois, annee = _date_fr(webinar.date)

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(PAGE_W, PAGE_H))
    c.setTitle(_safe(f'Certificat - {registration.full_name}'))

    with Image.open(_template_path()) as img:
        c.drawImage(ImageReader(img.convert('RGB')), 0, 0, width=PAGE_W, height=PAGE_H)

    _mask(c, 240, 960, 587, 625)
    _mask(c, 240, 960, 626, 661)
    _mask(c, 440, 740, 662, 696)
    _mask(c, 204, 392, 737, 759)

    name = _safe(registration.full_name.strip())
    size = _fit(c, name, 'Times-BoldItalic', 36, 640, 18)
    c.setFillColorRGB(*NAVY)
    c.setFont('Times-BoldItalic', size)
    c.drawCentredString(PAGE_W / 2, _y(534) + 8, name)

    title = _safe(webinar.title.strip().upper())
    t_size = 21
    lines = simpleSplit(title, 'Helvetica-Bold', t_size, 800)
    while len(lines) > 2 and t_size > 12:
        t_size -= 1
        lines = simpleSplit(title, 'Helvetica-Bold', t_size, 800)
    if len(lines) > 2:
        lines = lines[:2]
    if len(lines) == 2:
        t_size = min(t_size, 17)
        lines = simpleSplit(title, 'Helvetica-Bold', t_size, 800)[:2]
    c.setFillColorRGB(*NAVY)
    c.setFont('Helvetica-Bold', t_size)
    if len(lines) == 1:
        c.drawCentredString(PAGE_W / 2, _y(612), lines[0])
    else:
        c.drawCentredString(PAGE_W / 2, _y(605), lines[0])
        c.drawCentredString(PAGE_W / 2, _y(624), lines[1])

    sub = _safe(
        f"(Durée : {_duration_fr(webinar.duration_minutes)} – Intervenant : {webinar.speaker_name})"
    )
    s_size = _fit(c, sub, 'Helvetica', 18, 800, 11)
    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.setFont('Helvetica', s_size)
    c.drawCentredString(PAGE_W / 2, _y(649), sub)

    c.setFont('Helvetica', 20)
    c.drawCentredString(PAGE_W / 2, _y(684), _safe(f'Le {jour} {mois.capitalize()} {annee}'))

    c.setFillColorRGB(*NAVY)
    c.setFont('Helvetica-Bold', 14)
    c.drawCentredString(293, _y(752), _safe(f'{jour} {mois} {annee}'.upper()))

    c.setFillColorRGB(*GREY)
    c.setFont('Helvetica', 9)
    c.drawCentredString(PAGE_W / 2, _y(796), f'Code : {registration.certificate_code}')

    c.showPage()
    c.save()
    return buffer.getvalue()