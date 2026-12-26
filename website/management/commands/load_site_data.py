"""Fill an empty database from deploy/seed. Does nothing once content exists."""
import shutil

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from website.models import Copy, Entry

SEED = settings.BASE_DIR / 'deploy' / 'seed'


class Command(BaseCommand):
    help = 'Load the packaged content and photos, only when the site is empty.'

    def handle(self, *args, **options):
        if Entry.objects.exists() or Copy.objects.exists():
            self.stdout.write('Content already present; nothing loaded.')
            return
        shutil.copytree(SEED / 'media', settings.MEDIA_ROOT, dirs_exist_ok=True)
        call_command('loaddata', str(SEED / 'content.json'), verbosity=0)
        self.stdout.write(self.style.SUCCESS('Loaded the packaged content and photos.'))
