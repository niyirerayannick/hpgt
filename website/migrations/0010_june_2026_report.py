from datetime import date
from pathlib import Path

from django.core.files import File
from django.db import migrations

SLUG = 'hpgt-community-health-outreach-report-june-2026'
REPORTS = Path(__file__).resolve().parent.parent / 'seed_media' / 'reports'

SUMMARY = ('More than 585 people were reached by 93 volunteers during our community health outreach '
           'in Kibungo, Ntarama, Bugesera District, on 13 June 2026.')
BODY = """On 13 June 2026, HPGT held a community health outreach in Kibungo, Ntarama, Bugesera District. With 93 volunteers and a total budget of 10,742,400 Rwf, the outreach reached more than 585 people.

Services provided
• Health education: 585+
• General consultation: 262+
• Laboratory: 198+
• Ophthalmology: 76+
• Pediatrics: 61+
• Medical imaging: 53+
• Dental: 45+
• Gynecology and obstetrics: 30+
• Mental health: 15+

Social support
• Community Based Health Insurance: 46+
• Women's clothes: 120+
• Men's clothes: 80+
• Children's clothes: 50+
• Shoes: 5 pairs

The full report includes the financial report and photos from the day. Special thanks to all partners, sponsors and volunteers for your contributions."""


def add_report(apps, schema_editor):
    Entry = apps.get_model('website', 'Entry')
    # A new, empty site gets the report from deploy/seed instead.
    if not Entry.objects.exists() or Entry.objects.filter(kind='publication', slug=SLUG).exists():
        return
    report = Entry(kind='publication', slug=SLUG, title='HPGT Community Health Outreach Report – June 2026',
                   category='Community Outreach', summary=SUMMARY, body=BODY,
                   location='Kibungo, Ntarama, Bugesera', published_on=date(2026, 6, 13), published=True)
    for field, suffix in ((report.image, '.jpg'), (report.document, '.pdf')):
        with (REPORTS / f'{SLUG}{suffix}').open('rb') as handle:
            field.save(f'{SLUG}{suffix}', File(handle), save=False)
    report.save()


class Migration(migrations.Migration):
    dependencies = [('website', '0009_partner_logos')]
    operations = [migrations.RunPython(add_report, migrations.RunPython.noop)]
