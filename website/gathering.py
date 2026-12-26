"""The starting content of the HPGT Gathering page. Everything can be changed in the portal."""

LINK = 'https://meet.google.com/zms-hmbm-tgx'
WELCOME = 'Welcome to HPGT Gathering'
MESSAGE = ('One online room where the HPGT family meets to pray, worship, learn and plan together. '
           'Wherever you are, you are welcome to join us.')
CLOSED = 'The online room is closed at the moment. Please come back at the time of the next gathering.'
# (name, icon, description); the days and times are added in the portal.
ACTIVITIES = [
    ('Morning Devotions', 'sun', 'Start the day together with Scripture and reflection.'),
    ('Prayers', 'hands-praying', 'Pray together for one another, for patients and for our communities.'),
    ('Sunday Services', 'church', 'Worship together and hear the Word of God.'),
    ('Leadership Meetings', 'users', 'HPGT leaders meet to plan and guide the ministry.'),
    ('Training', 'graduation-cap', 'Learn and grow in healthcare, faith and service.'),
    ('Fellowship', 'handshake', 'Share, encourage one another and build friendships.'),
]


def load_gathering(apps):
    """Create the page content once. Running it again keeps every change made in the portal."""
    Gathering = apps.get_model('website', 'Gathering')
    if Gathering.objects.exists():
        return
    gathering = Gathering.objects.create(meeting_link=LINK, welcome=WELCOME, message=MESSAGE, closed_message=CLOSED)
    Activity = apps.get_model('website', 'GatheringActivity')
    for order, (name, icon, description) in enumerate(ACTIVITIES):
        Activity.objects.create(gathering=gathering, name=name, icon=icon, description=description, display_order=order)
