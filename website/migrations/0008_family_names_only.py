from django.db import migrations


def clear_numbers(apps, schema_editor):
    # Only the automatic "Family 1" labels; real descriptions are kept.
    apps.get_model('website', 'Entry').objects.filter(
        kind='family', summary__regex=r'^Family [0-9]+$').update(summary='')


class Migration(migrations.Migration):
    dependencies = [('website', '0007_daily_verse')]
    operations = [migrations.RunPython(clear_numbers, migrations.RunPython.noop)]
