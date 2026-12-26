import json

from django.conf import settings
from django.db import migrations

from website.organization import load_structure, move_team

# The spelling used in the official chart.
FAMILIES = {('moria', 'Moria'): ('moriah', 'Moriah'), ('gosheni', 'Gosheni'): ('goshen', 'Goshen'),
            ('tsedkenu', 'Tsedkenu'): ('tsidekenu', 'Tsidekenu')}


def fill(apps, schema_editor):
    Entry, Copy = apps.get_model('website', 'Entry'), apps.get_model('website', 'Copy')
    # A new, empty site gets everything from deploy/seed instead.
    if not Entry.objects.exists():
        return
    load_structure(apps)
    move_team(apps)
    for (slug, title), (new_slug, new_title) in FAMILIES.items():
        if not Entry.objects.filter(kind='family', slug=new_slug).exists():
            Entry.objects.filter(kind='family', slug=slug, title=title).update(slug=new_slug, title=new_title)
    text = json.loads((settings.BASE_DIR / 'templates' / 'site' / 'copy.json').read_text(encoding='utf-8'))
    for key in ('team_008', 'team_009'):
        if key in text:
            Copy.objects.get_or_create(key=key, defaults={'value': text[key]})


class Migration(migrations.Migration):
    dependencies = [('website', '0016_organizational_chart')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
