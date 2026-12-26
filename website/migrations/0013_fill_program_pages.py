from pathlib import Path

from django.db import migrations

from website.program_pages import fill_pages

MEDIA = Path(__file__).resolve().parent.parent / 'seed_media'


def fill(apps, schema_editor):
    # A new, empty site has no programs yet and gets everything from deploy/seed.
    fill_pages(apps, MEDIA)


class Migration(migrations.Migration):
    dependencies = [('website', '0012_program_photos_and_stats')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
