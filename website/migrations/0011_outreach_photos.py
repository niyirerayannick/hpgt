from pathlib import Path

from django.db import migrations

from website.outreach import add_photos

PHOTOS = Path(__file__).resolve().parent.parent / 'seed_media' / 'outreach'


def place(apps, schema_editor):
    # A new, empty site gets these photos from deploy/seed instead.
    if apps.get_model('website', 'Entry').objects.exists():
        add_photos(apps, PHOTOS)


class Migration(migrations.Migration):
    dependencies = [('website', '0010_june_2026_report')]
    operations = [migrations.RunPython(place, migrations.RunPython.noop)]
