from django.db import migrations


def rename(apps, schema_editor):
    # Only the original heading is changed; an edited one is kept.
    apps.get_model('website', 'Copy').objects.filter(
        key='blogs_000', value='HPGT News & Updates').update(value='HPGT News & Media')


class Migration(migrations.Migration):
    dependencies = [('website', '0002_pageimage')]
    operations = [migrations.RunPython(rename, migrations.RunPython.noop)]
