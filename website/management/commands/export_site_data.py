"""Save the current content and photos into deploy/seed for a fresh server."""
import shutil

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from website.models import Entry, HeroSlide, Member, PageImage, ProgramPhoto

SEED = settings.BASE_DIR / 'deploy' / 'seed'


class Command(BaseCommand):
    help = 'Export website content and photos. Accounts and visitor messages are not included.'

    def handle(self, *args, **options):
        media = SEED / 'media'
        if media.exists():
            shutil.rmtree(media)
        media.mkdir(parents=True)
        call_command('dumpdata', 'website', exclude=['website.inquiry'], indent=1,
                     output=str(SEED / 'content.json'), verbosity=0)
        names = {obj.image.name for model in (Entry, HeroSlide, PageImage, ProgramPhoto)
                 for obj in model.objects.all() if obj.image}
        names |= {obj.document.name for obj in Entry.objects.all() if obj.document}
        names |= {member.photo.name for member in Member.objects.all() if member.photo}
        for name in names:
            target = media / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(settings.MEDIA_ROOT / name, target)
        self.stdout.write(self.style.SUCCESS(f'Exported content and {len(names)} files.'))
