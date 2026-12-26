from django.db import migrations

from website.gathering import load_gathering


def fill(apps, schema_editor):
    # A new, empty site gets everything from deploy/seed instead.
    if not apps.get_model('website', 'Entry').objects.exists():
        return
    load_gathering(apps)
    # The Sunday services page is replaced by the gathering page.
    apps.get_model('website', 'Copy').objects.filter(key__startswith='sunday_services_').delete()


class Migration(migrations.Migration):
    dependencies = [('website', '0020_gathering')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
