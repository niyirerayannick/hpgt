"""Outreach photos (website/seed_media/outreach) and where they are shown."""
from datetime import date

# Hero slide position: (photo it replaces, new photo)
HERO = {
    0: ('screening-team', 'testing-table'),
    1: ('conference', 'ultrasound-training'),
    2: ('screening-check', 'outreach-team'),
    3: ('community-session', 'consultation'),
}

PAGE_IMAGES = {
    'home_photo_1': ('screening-test', 'hpgt-volunteers'),
    'home_photo_2': ('screening-room', 'doctors-desk'),
    'home_photo_3': ('team-discussion', 'mobile-clinic-team'),
    'about_photo_1': ('audience', 'kacyiru-volunteers-seated'),
    'about_photo_2': ('screening-check', 'preparing-screening'),
    'team_photo_0': ('team-discussion', 'nyabageni-team'),
}

GALLERY = [
    ('mobile-clinic-team', 'HPGT team at the mobile clinic'),
    ('kacyiru-volunteers', 'Medical Campaign 2025 volunteers, Kacyiru'),
    ('nyabageni-team', 'Nyabageni outreach team, Musanze'),
    ('ultrasound-training', 'Learning together at the ultrasound station'),
    ('testing-table', 'Testing station, Kacyiru'),
    ('consultation', 'Medical consultation, Kacyiru'),
    ('outreach-team', 'HPGT outreach team'),
    ('preparing-screening', 'Preparing the screening table'),
    ('doctors-desk', 'Consultation desk, Kacyiru'),
    ('kacyiru-volunteers-seated', 'Volunteers and partners, Kacyiru'),
    ('hpgt-volunteers', 'HPGT volunteers'),
    ('eye-screening', 'Eye screening station, Kacyiru'),
    ('ultrasound', 'Ultrasound service, Kacyiru'),
    ('clinician', 'HPGT clinician at work'),
    ('registration', 'Welcoming participants'),
    ('recording', 'Recording results'),
    ('gloves', 'Getting ready for testing'),
    ('laboratory-team', 'Laboratory team, Kacyiru'),
    ('hpgt-speaker', 'HPGT speaking at Medical Campaign 2025'),
    ('mobile-clinic', 'Mental health mobile clinic'),
    ('campaign-day', 'Medical Campaign 2025, Kacyiru'),
    ('partners-team', 'Kwizera Charity Foundation team'),
    ('morning-briefing', 'Volunteers gathering before the outreach'),
    ('team-briefing', 'Team briefing'),
    ('listening', 'Healthcare volunteers at the briefing'),
    ('volunteers', 'Outreach volunteers'),
]

EVENTS = [
    {'slug': 'community-health-outreach-kibungo-ntarama', 'photo': 'bugesera-outreach',
     'title': 'Community Health Outreach, Kibungo',
     'location': 'Kibungo, Ntarama, Bugesera District', 'published_on': date(2026, 6, 13),
     'summary': 'More than 585 people reached by 93 volunteers.',
     'body': 'HPGT held a community health outreach in Kibungo, Ntarama, Bugesera District, on 13 June 2026. '
             'With 93 volunteers, the outreach reached more than 585 people.\n\n'
             'Services included general consultation, laboratory tests, ophthalmology, pediatrics, medical imaging, '
             'dental care, gynecology and obstetrics, mental health support and health education. Community Based '
             'Health Insurance, clothes and shoes were also donated.\n\n'
             'The full report is available on the Publications page.'},
    {'slug': 'medical-campaign-2025-kacyiru', 'photo': 'kacyiru-volunteers',
     'title': 'Medical Campaign 2025',
     'location': 'Solace, Kacyiru, Gasabo District, Kigali', 'published_on': date(2025, 7, 11),
     'summary': 'Free health insurance and free body check-ups, 11–12 July 2025.',
     'body': 'HPGT joined Kwizera Charity Foundation, Solace Ministries, Precious Sight Foundation and other partners '
             'for Medical Campaign 2025, held at Solace in Kacyiru, Kigali, on 11 and 12 July 2025.\n\n'
             'The campaign offered free health insurance and free body check-ups. Healthcare professionals and '
             'volunteers welcomed participants for registration, consultation, testing, eye screening and ultrasound.'},
    {'slug': 'nyabageni-outreach-and-mass-screening', 'photo': 'nyabageni-team',
     'title': 'Nyabageni Outreach and Mass Screening',
     'location': 'Nyabageni, Musanze District', 'published_on': None,
     'summary': 'Community outreach and mass screening in Musanze District.',
     'body': 'HPGT healthcare professionals and volunteers held an outreach and mass screening in Nyabageni, '
             'Musanze District.'},
]


def add_photos(apps, folder):
    """Place the photos. Photos and entries changed in the portal are kept."""
    from django.core.files import File
    from django.db.models import F
    from django.utils.text import slugify
    Entry, HeroSlide, PageImage = (apps.get_model('website', name) for name in ('Entry', 'HeroSlide', 'PageImage'))

    def attach(obj, photo):
        with (folder / f'{photo}.jpg').open('rb') as handle:
            obj.image.save(f'{photo}.jpg', File(handle), save=True)

    def is_original(obj, photo):
        return not obj.image or obj.image.name.rsplit('/', 1)[-1].startswith(photo)

    for model, field, places in ((HeroSlide, 'position', HERO), (PageImage, 'key', PAGE_IMAGES)):
        for key, (old, new) in places.items():
            obj = model.objects.filter(**{field: key}).first()
            if obj and is_original(obj, old):
                attach(obj, new)

    Entry.objects.filter(kind='gallery').update(sort_order=F('sort_order') + len(GALLERY))
    for order, (photo, title) in enumerate(GALLERY):
        item, new = Entry.objects.get_or_create(kind='gallery', slug=slugify(title), defaults={
            'title': title, 'sort_order': order, 'published': True})
        if new:
            attach(item, photo)

    for data in EVENTS:
        fields = {k: v for k, v in data.items() if k not in ('slug', 'photo')}
        item, new = Entry.objects.get_or_create(kind='event', slug=data['slug'], defaults={**fields, 'published': True})
        if new:
            attach(item, data['photo'])

    # The first outreach had no place set, so its card showed the default address.
    Entry.objects.filter(kind='event', slug='community-outreach-mass-screening-and-evangelical-concert', location='').update(
        location='Cyeru, Nyamata, Bugesera District')
