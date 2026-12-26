from pathlib import Path

from django.core.files import File
from django.db import migrations

LOGOS = Path(__file__).resolve().parent.parent / 'seed_media' / 'partners'


def add_logos(apps, schema_editor):
    # Only fills empty logos; one uploaded in the portal is kept.
    Entry = apps.get_model('website', 'Entry')
    for path in sorted(LOGOS.glob('*.png')):
        partner = Entry.objects.filter(kind='partner', slug=path.stem).first()
        if partner and not partner.image:
            with path.open('rb') as handle:
                partner.image.save(path.name, File(handle), save=True)


class Migration(migrations.Migration):
    dependencies = [('website', '0008_family_names_only')]
    operations = [migrations.RunPython(add_logos, migrations.RunPython.noop)]
