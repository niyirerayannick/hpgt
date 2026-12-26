"""Import the photos and public content recovered from hpgt.org.

Safe to run repeatedly: it fills empty image slots and replaces only text that
still has its original seeded value, so edits made in the admin are kept.
"""
from datetime import date

from django.conf import settings
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from website.models import Copy, Entry, HeroSlide, PageImage, SiteSetting

MEDIA = settings.BASE_DIR / 'website' / 'seed_media'

EMAIL = 'info@hpgt.org'
PHONE = '+250 788 500 628'

SLIDES = ['screening-team', 'conference', 'screening-check', 'community-session']

PAGE_IMAGES = {
    'breadcrumb': 'screening-test',
    'home_photo_1': 'screening-test',
    'home_photo_2': 'screening-room',
    'home_photo_3': 'team-discussion',
    'about_photo_0': 'mission-banner',
    'about_photo_1': 'audience',
    'about_photo_2': 'screening-check',
    'team_photo_0': 'team-discussion',
}

# key: (original seeded text, new text)
COPY = {
    'home_017': ('People Reached', 'People Screened in Cyeru, 2024'),
    'home_018': ('Communities Served', 'HPGT Families'),
    'home_023': ('Know About HPGT', 'Our Core Values'),
    'home_030': ('To serve individuals and communities through Christian-inspired holistic care and training.',
                 'To provide comprehensive healthcare that addresses the physical, emotional, and spiritual needs of individuals, guided by Christian principles. We are committed to training, outreach, and service that transforms healthcare delivery and empowers communities to thrive in health and hope.'),
    'home_031': ('A world where healthcare nurtures physical, emotional and spiritual well-being.',
                 'We aspire to be a driving force in global health transformation, ensuring that healthcare is guided by empathy, faith, and a commitment to holistic healing. Our vision is a world where every individual receives compassionate and comprehensive healthcare that nurtures both the body and the spirit.'),
    'home_051': ('Major Partners', 'Our Partners'),
    'about_000': ('Years of service', 'Serving since'),
    'about_003': ('HPGT is a Christian healthcare ministry established in Rwanda in 2018 by six midwifery students.',
                  'Healthcare Professionals in Global Transformation (HPGT) is an international Christian ministry headquartered in Rwanda, made up of healthcare workers, staff and students in health-related fields. It was started in 2018 by six Christian midwifery students at the University of Rwanda, Huye campus.'),
    'about_004': ('Our mission is to bring holistic, compassionate care to communities through healthcare, training and service.',
                  'We are committed to providing holistic care that addresses physical, emotional and spiritual well-being. Through training, outreach, patient care and advocacy, we strive to uplift vulnerable communities and ensure access to quality healthcare rooted in Christian values.'),
    'about_007': ('People Reached', 'People Screened in Cyeru, 2024'),
    'about_008': ('Communities Served', 'HPGT Families'),
    'about_013': ('To advance holistic healthcare through Christian values, professional training, outreach and service.',
                  'To provide comprehensive healthcare that addresses the physical, emotional, and spiritual needs of individuals, guided by Christian principles. We are committed to training, outreach, and service that transforms healthcare delivery and empowers communities to thrive in health and hope.'),
    'about_015': ('A world where healthcare is guided by compassion, faith and care for body, mind and spirit.',
                  'We aspire to be a driving force in global health transformation, ensuring that healthcare is guided by empathy, faith, and a commitment to holistic healing. Our vision is a world where every individual receives compassionate and comprehensive healthcare that nurtures both the body and the spirit.'),
    'about_016': ('We support healthcare workers with training and professional development.',
                  'Our core values are Compassion, delivering care with empathy and kindness; Integrity, maintaining honesty and professionalism; Holistic Care, addressing physical, emotional, and spiritual well-being; and Service, prioritizing the needs of individuals and communities with selflessness.'),
    'about_017': ('We aim to strengthen community health, dignity and purposeful service.',
                  'Our motto: "Your holistic care; our engine to move forward."'),
    'faith_002': ('HPGT is a Christian ministry guided by faith, compassion and service.',
                  "The main purpose of the ministry is to teach people to live a purposeful life with empathy, and to express God's purpose for human life by doing what we were created to do (Ephesians 2:10). We work to promote, maintain and improve the quality of life and well-being of all people (Psalm 103:3-4)."),
    'families_002': ('HPGT ministry groups will be listed here after confirmation.',
                     'Meet the families behind our charity activities.'),
    'gallery_002': ('Approved HPGT photographs and videos will appear here.',
                    'Moments from our community outreach, health screening and training activities.'),
    'blogs_001': ('Concorde KUBWIMANA', 'HPGT'),
    'blogs_002': ('Conservation & Restoration', 'Community Outreach'),
}

# title: (image, summary, body)
PROGRAMS = {
    'Healthcare Provision': ('screening-team',
        'Free screening campaigns for non-communicable diseases, with health advice for communities.',
        'We carry out screening campaigns, where we test freely for non-communicable diseases and give advice accordingly. We also help patients in palliative care, and advocate for people who cannot afford standard healthcare services.\n\nOur outreach programs raise awareness and provide screenings for communicable and non-communicable diseases, as well as mental health conditions.'),
    'Training & Capacity Building': ('conference',
        'Equipping healthcare providers with special skills and knowledge for holistic care.',
        'We equip healthcare providers, and all healthcare related personnel, with special skills and knowledge to care for people in a holistic approach, and to give special care to mental health and palliative patients.\n\nWe provide Training of Trainers in the areas of career guidance in healthcare, palliative care and mental health. We also organize training sessions and conferences for healthcare professionals, students, and community members.\n\nProverbs 9:9'),
    'Research': ('workshop',
        'Identifying the root causes of community health problems and suggesting solutions.',
        'We remain observant on the trends of health-related issues, and the possible solutions. Our research focuses on health problems in the community, identifying their root causes and suggesting possible solutions to the concerned organs.'),
    'Violence Prevention & Advocacy': ('community-session',
        'Fighting domestic and gender-based violence and advocating for victims.',
        'We are committed to fight against any form of violence in families and the society. We advocate for the victims, and help them to detach themselves from painful feelings.'),
    'Faith & Community Service': ('audience',
        'Practical support for people in need through hospital and community visits.',
        'We focus on equipping the needy in a holistic perspective. As far as the body is concerned, we provide food, hygienic materials and financial support to the needy. This is done by periodic hospital and community visits, and follow up.\n\nHebrews 13:16'),
    'Healing & Counseling': ('team-discussion',
        'A healing place for individuals, couples and families on their journey to wholeness.',
        'We do healing and counseling for individuals, couples and families. We provide a healing place for persons on their journey to wholeness. The broken hearts with wounds from families and the society find shelter, comfort and healing with us.\n\nIsaiah 40:1'),
    'Patient Hospital Visits': ('screening-check',
        'Medical care and spiritual support for patients in hospital.',
        'Our healthcare professionals visit hospitals to provide both medical care and spiritual support, ensuring a holistic healing approach that addresses physical, emotional, and spiritual needs.'),
    'Palliative & Home Care': ('screening-test',
        'Palliative and home-based care for people with chronic or terminal conditions.',
        'We offer palliative and home-based care for individuals with chronic or terminal conditions.'),
}

TEAM_SILHOUETTES = {
    'Emmanuel Barutwanayo': 'profile-1', 'Egide Uwizera': 'profile-1',
    'Jean Felix Hakizimana': 'profile-1', 'Sarah Nikure': 'profile-2',
    'Jean de Dieu Bikorimana': 'profile-1', 'Joyeuse Niyonkuru': 'profile-2',
    'Sarah Byukusenge': 'profile-2', 'Yves Gashugi': 'profile-1',
    'Janvier Rukundo': 'profile-1',
}

FAMILIES = ['Cornerstone', 'Salem', 'Rehoboth', 'Moriah', 'Goshen', 'Tsidekenu',
            'Jana', 'Blessed Generation', 'Light', 'Pishon', 'Elyon', 'Asher']

PARTNERS = ['Bugesera District', 'Nyamata Level II Teaching Hospital',
            'African Evangelistic Enterprise (AEE)', 'IZERE Clinic',
            'Rwanda Diabetic Association', 'ARMELS', 'BraveTech']

GALLERY = [
    ('screening-team', 'Health screening'), ('screening-check', 'Screening check'),
    ('screening-test', 'Rapid testing'), ('screening-room', 'Screening session'),
    ('screening-desk', 'Screening desk'), ('fitness-stretching', 'Community fitness: stretching'),
    ('fitness-warmup', 'Community fitness: warm-up'), ('fitness-exercise', 'Community fitness: exercise'),
    ('mission-banner', 'Sharing our vision and mission'), ('community-session', 'Community outreach session'),
    ('audience', 'Community gathering'), ('team-discussion', 'Team discussion'),
    ('conference', 'Conference'), ('workshop', 'Workshop'),
]

CYERU = ('On 17 February 2024, HPGT conducted a community outreach and mass screening campaign in Cyeru Village, Kanazi Cell, Nyamata Sector, Bugesera District, under the theme "Healthy Practices; a way towards better life".\n\n'
         'About 410 people of all ages were screened by 60 healthcare providers. Services included body mass index, blood pressure, glycaemia, HIV and Hepatitis B screening, along with breast examination and blood group identification. Follow-up was arranged with the local health centre.\n\n'
         'The campaign was carried out in partnership with Bugesera District, Nyamata Level II Teaching Hospital, African Evangelistic Enterprise (AEE), IZERE Clinic, the Rwanda Diabetic Association, ARMELS and BraveTech.')


class Command(BaseCommand):
    help = 'Import photos and public content recovered from hpgt.org; keeps admin changes.'

    def attach(self, obj, name):
        """Fill an empty image field from seed_media."""
        if obj.image:
            return
        path = MEDIA / (name if name.endswith('.png') else f'{name}.jpg')
        with path.open('rb') as handle:
            obj.image.save(path.name, File(handle), save=True)

    def entry(self, kind, title, image=None, **fields):
        obj, _ = Entry.objects.get_or_create(
            kind=kind, slug=slugify(title), defaults={'title': title, 'published': True, **fields})
        if image:
            self.attach(obj, image)
        return obj

    @transaction.atomic
    def handle(self, *args, **options):
        call_command('seed_hpgt', verbosity=0, stdout=self.stdout)

        contact = SiteSetting.objects.get(pk=1)
        contact.email = contact.email or EMAIL
        contact.phone = contact.phone or PHONE
        contact.save()

        for key, (old, new) in COPY.items():
            Copy.objects.filter(key=key, value=old).update(value=new)

        for position, name in enumerate(SLIDES):
            self.attach(HeroSlide.objects.get(position=position), name)
        for key, name in PAGE_IMAGES.items():
            self.attach(PageImage.objects.get_or_create(key=key)[0], name)

        for order, (title, (image, summary, body)) in enumerate(PROGRAMS.items()):
            item = self.entry('program', title, summary=summary, body=body, sort_order=order)
            # The original seed used the same short sentence for both fields.
            if item.body == item.summary:
                item.summary, item.body = summary, body
                item.save()
            self.attach(item, image)

        # A profile without a photo is still the untouched draft from seed_hpgt.
        for title, image in TEAM_SILHOUETTES.items():
            item = Entry.objects.filter(kind='team', slug=slugify(title)).first()
            if item and not item.image:
                item.published = True
                self.attach(item, image)

        for order, name in enumerate(FAMILIES, 1):
            self.entry('family', name, 'families-cover', sort_order=order)
        for order, name in enumerate(PARTNERS):
            logo = f'partners/{slugify(name)}.png'
            self.entry('partner', name, logo if (MEDIA / logo).exists() else None, sort_order=order)
        for order, (image, title) in enumerate(GALLERY):
            self.entry('gallery', title, image, sort_order=order)

        self.entry('project', 'Cyeru Community Outreach and Mass Screening', 'community-session',
                   summary='About 410 people screened by 60 healthcare providers in Bugesera District.',
                   body=CYERU, published_on=date(2024, 2, 17))
        self.entry('news', 'HPGT Cyeru Screening Report', 'audience', category='Community Outreach',
                   summary='Highlights of our community outreach and mass screening campaign in Cyeru Village.',
                   body=CYERU, published_on=date(2024, 3, 8))
        self.entry('event', 'Community Outreach: Mass Screening and Evangelical Concert', 'outreach-poster',
                   summary='Cyeru Village, Kanazi Cell, Nyamata Sector, Bugesera District.',
                   body='A mass screening of non-communicable diseases and a healthcare education event, followed by a social impact event and concert in the afternoon.',
                   published_on=date(2024, 2, 17), sort_order=0)
        self.entry('event', 'Fun Run/Walk', 'fitness-stretching',
                   summary='Bugesera Hospital, 8:00 - 11:00.',
                   body='A community fun run and walk.', published_on=date(2022, 6, 20), sort_order=1)
        self.entry('event', 'Protect and Serve', 'screening-room',
                   summary='Nyamata, 8:00 - 11:00.',
                   body='Serving people in need with medical support.', published_on=date(2022, 6, 20), sort_order=2)

        self.stdout.write(self.style.SUCCESS('Imported hpgt.org photos and content.'))
