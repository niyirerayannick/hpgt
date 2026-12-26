"""The organizational chart: its starting structure and what visitors see.

The structure comes from the HPGT organisational chart, which is based on the HPGT Statutes.
"""
from django.db.models import Prefetch, Q

DARK, GREEN, TEAL, GREY = '#004540', '#1a7d38', '#12705f', '#5b6b69'

EXECUTIVE_POSITIONS = [
    'Chairperson and Legal Representative', 'Vice-Chairperson and Deputy Legal Representative',
    'General Secretary', 'Treasurer',
]

# (slug, name, articles, category, color, description: one line per fact in the chart)
UNITS = [
    ('general-assembly', 'General Assembly', 'Art. 33–35', 'assembly', DARK, ['All effective members']),
    ('families', '12 Families', 'Art. 41–42', 'families', GREEN, []),
    ('board-of-governance', 'Board of Governance', 'Art. 16–22', 'board', DARK, [
        'Supreme organ', 'Executive Committee members', 'Chairs and members: Audit and Conflict Resolution',
        'Chairs of all Commissions', 'Family representatives', 'Director of administration (secretary, no vote)']),
    ('permanent-commissions', 'Permanent Commissions', 'Art. 36–40', 'commissions', GREEN, []),
    ('audit-committee', 'Audit Committee', 'Art. 28–29', 'committee', TEAL, [
        '3 auditors from effective members', '2-year term, renewable once', 'Audits finances, policies and assets']),
    ('executive-committee', 'Executive Committee', 'Art. 23–27', 'committee', TEAL, [
        'Chairperson (Legal Representative)', 'Vice-Chairperson (Deputy Legal Representative)',
        'General Secretary', 'Treasurer', 'Elected by the General Assembly']),
    ('conflict-resolution-committee', 'Conflict Resolution Committee', 'Art. 30–32', 'committee', TEAL, [
        '3 effective members', 'Choose their own chairperson', 'Settles disputes amicably first']),
    ('administrative-organ', 'Administrative Organ', 'Art. 48', 'administration', GREY, [
        'Director of administration', 'Manages day-to-day activities']),
]
COMMISSIONS = ['Research & Communication', 'Education & Training', 'Ethics & Code of Conduct']
FAMILIES = ['Cornerstone', 'Light', 'Moriah', 'Asher', 'Elyon', 'Tsidekenu', 'Jana', 'Goshen',
            'Blessed Generation', 'Salem', 'Rehoboth', 'Pishon']

# (source, target, type, label, articles)
RELATIONSHIPS = [
    ('general-assembly', 'board-of-governance', 'elects', 'elects', 'Art. 35'),
    ('board-of-governance', 'executive-committee', 'delegates', 'delegates powers', 'Art. 27'),
    ('audit-committee', 'board-of-governance', 'reports', 'reports to the Board', 'Art. 29'),
    ('board-of-governance', 'conflict-resolution-committee', 'elects', 'elects', 'Art. 31'),
    ('permanent-commissions', 'board-of-governance', 'represents', 'chairs sit on the Board', ''),
    ('families', 'board-of-governance', 'represents', 'representatives sit on the Board', ''),
    ('families', 'general-assembly', 'part_of', 'part of', ''),
    ('executive-committee', 'administrative-organ', 'supervises', 'supervises', 'Art. 48'),
]

# Earlier team titles that match one Executive Committee position in the chart.
CONFIRMED = dict(zip(['President and Legal Representative', 'Deputy Legal Representative', 'Secretary', 'Treasurer'],
                     EXECUTIVE_POSITIONS))

# The unit that fits the other team titles; these people keep their own title as position.
PLACES = {
    'Advisor': 'board-of-governance',
    'Public Relations Officer': 'research-communication-commission',
    'IT Officer': 'administrative-organ',
}


def load_structure(apps):
    """Create what is missing. Running it again keeps every change made in the portal."""
    from django.utils.text import slugify
    Unit = apps.get_model('website', 'OrganizationalUnit')
    Relationship = apps.get_model('website', 'OrganizationalRelationship')

    def unit(slug, **values):
        return Unit.objects.get_or_create(slug=slug, defaults=values)[0]

    units = {}
    for order, (slug, name, articles, category, color, lines) in enumerate(UNITS):
        units[slug] = unit(slug, name=name, articles=articles, category=category, color=color,
                           description='\n'.join(lines), display_order=order)
    for group, category, names in (('permanent-commissions', 'commission', COMMISSIONS), ('families', 'family', FAMILIES)):
        for order, name in enumerate(names):
            unit(slugify(name) + ('-family' if category == 'family' else '-commission'), name=name, category=category,
                 articles=units[group].articles, color=GREEN, parent=units[group], display_order=order)
    for source, target, kind, label, articles in RELATIONSHIPS:
        Relationship.objects.get_or_create(source=units[source], target=units[target], relationship_type=kind,
                                           defaults={'label': label, 'articles': articles})


def move_team(apps):
    """Copy the earlier team profiles. Titles that the site does not know get no unit."""
    Entry, Member = apps.get_model('website', 'Entry'), apps.get_model('website', 'Member')
    Unit, Membership = apps.get_model('website', 'OrganizationalUnit'), apps.get_model('website', 'OrganizationalMembership')
    executive = Unit.objects.get(slug='executive-committee')
    places = {title: Unit.objects.get(slug=slug) for title, slug in PLACES.items()}
    for person in Entry.objects.filter(kind='team').order_by('sort_order', 'title'):
        title = person.summary.strip()
        position = CONFIRMED.get(title)
        member, new = Member.objects.get_or_create(full_name=person.title, defaults={
            'photo': person.image.name if person.image else '', 'biography': person.body, 'active': person.published,
            'professional_information': '' if position or title in places else person.summary})
        if new and position:
            Membership.objects.create(member=member, unit=executive, position=position,
                                      display_order=EXECUTIVE_POSITIONS.index(position))
        elif new and title in places:
            Membership.objects.create(member=member, unit=places[title], position=title, display_order=person.sort_order)


def place_team(apps):
    """Give the team members who have no unit yet the one that fits their title."""
    Member, Unit = apps.get_model('website', 'Member'), apps.get_model('website', 'OrganizationalUnit')
    Membership = apps.get_model('website', 'OrganizationalMembership')
    for title, slug in PLACES.items():
        unit = Unit.objects.filter(slug=slug).first()
        if not unit:
            continue
        for member in Member.objects.filter(professional_information=title, memberships=None).order_by('pk'):
            Membership.objects.create(member=member, unit=unit, position=title, display_order=member.pk)
            member.professional_information = ''
            member.save(update_fields=['professional_information'])


def chart():
    """Published units, with their current members and the relationships between them."""
    from .models import OrganizationalMembership, OrganizationalRelationship, OrganizationalUnit
    current = OrganizationalMembership.objects.current().select_related('member')
    units = list(OrganizationalUnit.objects.filter(Q(parent=None) | Q(parent__published=True), published=True)
                 .prefetch_related(Prefetch('memberships', current, to_attr='people')))
    shown = {unit.pk: unit for unit in units}
    for unit in units:
        unit.parts = [part for part in units if part.parent_id == unit.pk]
        unit.group = shown.get(unit.parent_id)
        unit.links = []
    relationships = [r for r in OrganizationalRelationship.objects.all() if r.source_id in shown and r.target_id in shown]
    for r in relationships:
        # Reuse the loaded units, so no extra queries are needed.
        r.source, r.target = shown[r.source_id], shown[r.target_id]
        r.source.links.append(r)
        r.target.links.append(r)
    return {'units': [unit for unit in units if not unit.parent_id], 'all_units': units, 'relationships': relationships}


def visible_members():
    from .models import Member, OrganizationalMembership
    return Member.objects.filter(memberships__in=OrganizationalMembership.objects.current()).distinct()

