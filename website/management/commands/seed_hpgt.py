import json,re
from django.apps import apps
from django.core.management.base import BaseCommand
from django.conf import settings
from django.core.management import call_command
from django.utils.text import slugify
from website.gathering import load_gathering
from website.models import Copy,SiteSetting,HeroSlide,Entry,PageImage
class Command(BaseCommand):
    help='Initialize editable copy and publicly described HPGT programs; does not overwrite admin changes.'
    def handle(self,*args,**options):
        for key,value in json.loads((settings.BASE_DIR/'templates/site/copy.json').read_text(encoding='utf-8')).items():Copy.objects.get_or_create(key=key,defaults={'value':value})
        SiteSetting.objects.get_or_create(pk=1)
        for template in (settings.BASE_DIR/'templates/site').glob('*.html'):
            for key in re.findall(r'images\.(\w+)',template.read_text(encoding='utf-8')):PageImage.objects.get_or_create(key=key)
        for i in range(4):HeroSlide.objects.get_or_create(position=i)
        programs=[('Healthcare Provision','Community health screening, patient support and advocacy for access to standard healthcare.'),('Training & Capacity Building','Training in holistic healthcare, career guidance, palliative care and mental health.'),('Research','Exploring community health challenges, their causes and potential solutions.'),('Violence Prevention & Advocacy','Supporting advocacy against domestic and gender-based violence.'),('Faith & Community Service','Christian-inspired compassionate support for physical, emotional and spiritual well-being.')]
        for i,(title,summary) in enumerate(programs):
            Entry.objects.get_or_create(kind='program',slug=slugify(title),defaults={'title':title,'summary':summary,'body':summary,'published':True,'sort_order':i})
        team=[('Emmanuel Barutwanayo','President and Legal Representative'),('Egide Uwizera','Deputy Legal Representative'),('Jean Felix Hakizimana','Secretary'),('Sarah Nikure','Treasurer'),('Jean de Dieu Bikorimana','Advisor'),('Joyeuse Niyonkuru','Advisor'),('Sarah Byukusenge','Advisor'),('Yves Gashugi','Public Relations Officer'),('Janvier Rukundo','IT Officer')]
        for i,(title,summary) in enumerate(team):
            Entry.objects.get_or_create(kind='team',slug=slugify(title),defaults={'title':title,'summary':summary,'sort_order':i,'published':False})
        call_command('seed_organization',stdout=self.stdout)
        load_gathering(apps)
        self.stdout.write(self.style.SUCCESS('Seeded HPGT content. Leadership profiles remain draft for confirmation.'))
