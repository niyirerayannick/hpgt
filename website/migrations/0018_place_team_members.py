from django.db import migrations

from website.organization import place_team


class Migration(migrations.Migration):
    dependencies = [('website', '0017_fill_organizational_chart')]
    operations = [migrations.RunPython(lambda apps, schema_editor: place_team(apps), migrations.RunPython.noop)]
