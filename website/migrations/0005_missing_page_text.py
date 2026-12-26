import json

from django.conf import settings
from django.db import migrations


def add_missing(apps, schema_editor):
    # An empty database gets its text from the packaged content instead.
    Copy = apps.get_model('website', 'Copy')
    if not Copy.objects.exists():
        return
    source = settings.BASE_DIR / 'templates' / 'site' / 'copy.json'
    for key, value in json.loads(source.read_text(encoding='utf-8')).items():
        Copy.objects.get_or_create(key=key, defaults={'value': value})


class Migration(migrations.Migration):
    dependencies = [('website', '0004_portal_modules')]
    operations = [migrations.RunPython(add_missing, migrations.RunPython.noop)]
