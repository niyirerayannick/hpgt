"""First photos and statistics of each program page. Later changes are made in the portal."""
import re

# Numbers come from the June 2026 outreach report and the 2024 Cyeru screening report.
KIBUNGO = 'Kibungo, June 2026'
CYERU = 'Cyeru, February 2024'

# program slug: (photos as (file, caption), statistics as (number, label, note))
PROGRAMS = {
    'healthcare-provision': ([
        ('testing-table', 'Testing station, Kacyiru'), ('consultation', 'Medical consultation, Kacyiru'),
        ('eye-screening', 'Eye screening station, Kacyiru'), ('ultrasound', 'Ultrasound service, Kacyiru'),
        ('laboratory-team', 'Laboratory team, Kacyiru'), ('preparing-screening', 'Preparing the screening table'),
    ], [('585+', 'people reached', KIBUNGO), ('410', 'people screened (about)', CYERU),
        ('262+', 'general consultations', KIBUNGO), ('198+', 'laboratory services', KIBUNGO)]),
    'training-capacity-building': ([
        ('ultrasound-training', 'Learning together at the ultrasound station'), ('workshop', 'Workshop'),
        ('listening', 'Healthcare volunteers at a briefing'), ('team-briefing', 'Team briefing'),
        ('hpgt-speaker', 'HPGT speaking at Medical Campaign 2025'), ('morning-briefing', 'Volunteers gathering before an outreach'),
    ], [('585+', 'people given health education', KIBUNGO)]),
    'research': ([
        ('recording', 'Recording results'), ('screening-desk', 'Screening desk'), ('team-discussion', 'Team discussion')], []),
    'violence-prevention-advocacy': ([
        ('mission-banner', 'Sharing our vision and mission'), ('audience', 'Community gathering'),
        ('hpgt-volunteers', 'HPGT volunteers')], []),
    'faith-community-service': ([
        ('clothing-drive', 'Clothing drive'), ('donated-clothes', 'Donated clothes'),
        ('clothes-delivery', 'Bringing donations to the community')],
        [('250', 'clothes donated', KIBUNGO), ('46+', 'people supported with health insurance', KIBUNGO),
         ('5', 'pairs of shoes donated', KIBUNGO)]),
    'healing-counseling': ([
        ('mobile-clinic', 'Mental health mobile clinic'), ('mobile-clinic-team', 'HPGT team at the mobile clinic'),
        ('consultation', 'Listening during a consultation')],
        [('15+', 'people given mental health support', KIBUNGO)]),
    'patient-hospital-visits': ([
        ('clinician', 'HPGT clinician at work'), ('screening-room', 'Screening session'),
        ('outreach-team', 'HPGT outreach team')], []),
    'palliative-home-care': ([
        ('doctors-desk', 'Consultation desk'), ('gloves', 'Getting ready to care'),
        ('hpgt-volunteers', 'HPGT volunteers')], []),
}


def fill_pages(apps, folder):
    from django.core.files import File
    Entry, Photo, Stat = (apps.get_model('website', name) for name in ('Entry', 'ProgramPhoto', 'ProgramStat'))
    # A photo the site already has is used again instead of being stored twice.
    stored = {}
    for name in Entry.objects.filter(kind='gallery').exclude(image='').values_list('image', flat=True):
        stored.setdefault(re.sub(r'(_\w{7})?\.jpg$', '', name.rsplit('/', 1)[-1]), name)
    for slug, (photos, stats) in PROGRAMS.items():
        program = Entry.objects.filter(kind='program', slug=slug).first()
        if not program:
            continue
        for order, (name, caption) in enumerate(photos):
            photo = Photo(program=program, caption=caption, sort_order=order)
            if name in stored and photo.image.storage.exists(stored[name]):
                photo.image.name = stored[name]
                photo.save()
            else:
                path = next(p for p in (folder / 'outreach' / f'{name}.jpg', folder / f'{name}.jpg') if p.exists())
                with path.open('rb') as handle:
                    photo.image.save(path.name, File(handle), save=True)
                stored[name] = photo.image.name
        for order, (value, label, note) in enumerate(stats):
            Stat.objects.create(program=program, value=value, label=label, note=note, sort_order=order)
