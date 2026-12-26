from django.db import migrations

WEBSITES = {
    'bugesera-district': 'https://www.bugesera.gov.rw/',
    'nyamata-level-ii-teaching-hospital': 'https://www.nyamatahospital.rw/',
    'african-evangelistic-enterprise-aee': 'https://aeerwanda.ngo/',
    'rwanda-diabetic-association': 'https://rwandadiabetes.rw/',
    'bravetech': 'https://bravetech.rw/',
}


def fill(apps, schema_editor):
    Entry = apps.get_model('website', 'Entry')
    for slug, url in WEBSITES.items():
        Entry.objects.filter(kind='partner', slug=slug, website='').update(website=url)


class Migration(migrations.Migration):
    dependencies = [('website', '0014_partner_website')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
