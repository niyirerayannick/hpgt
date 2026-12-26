import re
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.urls import reverse
from django.utils import timezone

def validate_pdf(file):
    start=file.read(5);file.seek(0)
    if start!=b'%PDF-':raise ValidationError('Upload a PDF file.')

class SiteSetting(models.Model):
    email=models.EmailField(blank=True,help_text='Verify before publication.')
    phone=models.CharField(max_length=40,blank=True,help_text='Verify before publication.')
    whatsapp=models.CharField('WhatsApp number',max_length=40,blank=True,default='+250 784 816 879')
    address=models.CharField(max_length=200,default='Nyamata, Bugesera, Rwanda')
    office_hours=models.CharField(max_length=200,blank=True,default='to be confirmed')
    facebook=models.URLField(blank=True,default='https://www.facebook.com/hpgt.org')
    twitter=models.URLField('X (Twitter)',blank=True,default='https://twitter.com/hpgt_org')
    instagram=models.URLField(blank=True,default='https://www.instagram.com/hpgt_org/')
    youtube=models.URLField('YouTube',blank=True,default='https://www.youtube.com/@healthprofessionalsinglobal')
    class Meta:verbose_name=verbose_name_plural='Contact details & social links'
    def __str__(self):return 'HPGT contact information'
    @property
    def whatsapp_link(self):
        digits=''.join(c for c in self.whatsapp if c in '0123456789').removeprefix('00')
        # wa.me needs the country code instead of the leading zero.
        if digits.startswith('0'):digits='250'+digits[1:]
        return f'https://wa.me/{digits}' if digits else ''

class Copy(models.Model):
    key=models.CharField(max_length=100,unique=True)
    value=models.TextField()
    class Meta:
        verbose_name='text'
        verbose_name_plural='Website text'
    def __str__(self):return self.key+' — '+self.value[:65]

class HeroSlide(models.Model):
    position=models.PositiveSmallIntegerField(unique=True)
    image=models.ImageField(upload_to='hero/%Y/%m/',blank=True)
    class Meta:
        ordering=['position']
        verbose_name='homepage slide photo'
    def __str__(self):return f'Slide {self.position+1}'

class Entry(models.Model):
    TYPES=[(x,x.title()) for x in ['program','project','news','team','event','publication','partner','mention','announcement','release','family','gallery','devotional','service']]
    kind=models.CharField(max_length=20,choices=TYPES)
    title=models.CharField(max_length=200)
    slug=models.SlugField(max_length=200)
    category=models.CharField(max_length=100,blank=True)
    summary=models.TextField(blank=True)
    body=models.TextField(blank=True)
    image=models.ImageField(upload_to='content/%Y/%m/',blank=True)
    document=models.FileField('PDF file',upload_to='documents/%Y/%m/',blank=True,validators=[validate_pdf])
    location=models.CharField(max_length=200,blank=True)
    website=models.URLField(blank=True)
    published_on=models.DateField(null=True,blank=True)
    published=models.BooleanField(default=False)
    sort_order=models.PositiveIntegerField(default=0)
    class Meta:
        ordering=['sort_order','-published_on','title']
        constraints=[models.UniqueConstraint(fields=['kind','slug'],name='unique_kind_slug')]
    def __str__(self):return self.title
    @property
    def image_url(self):return self.image.url if self.image else '/static/hpgt/img/placeholder.png'
    @property
    def document_size(self):
        try:return self.document.size if self.document else None
        except OSError:return None
    def get_absolute_url(self):return reverse('entry',kwargs={'kind':self.kind,'slug':self.slug})

class ProgramPhoto(models.Model):
    program=models.ForeignKey(Entry,on_delete=models.CASCADE,related_name='photos')
    image=models.ImageField('photo',upload_to='programs/%Y/%m/')
    caption=models.CharField(max_length=150,blank=True)
    sort_order=models.PositiveIntegerField('order',default=0)
    class Meta:
        ordering=['sort_order','pk']
        verbose_name='photo'
    def __str__(self):return self.caption or 'Photo'

class ProgramStat(models.Model):
    program=models.ForeignKey(Entry,on_delete=models.CASCADE,related_name='stats')
    value=models.CharField('number',max_length=20,help_text='For example: 585+')
    label=models.CharField('what it counts',max_length=80,help_text='For example: people reached')
    note=models.CharField('where and when',max_length=100,blank=True,help_text='For example: Kibungo, June 2026')
    sort_order=models.PositiveIntegerField('order',default=0)
    class Meta:
        ordering=['sort_order','pk']
        verbose_name='statistic'
    def __str__(self):return f'{self.value} {self.label}'
    @property
    def parts(self):
        """A plain number counts up on the page; the rest ("+", "%") stays as it is."""
        match=re.fullmatch(r'(\d+)([^\d.,]*)',self.value.strip())
        return {'number':match[1],'rest':match[2]} if match else None

class Inquiry(models.Model):
    name=models.CharField(max_length=150)
    email=models.EmailField()
    phone=models.CharField(max_length=40,blank=True)
    category=models.CharField(max_length=80)
    subject=models.CharField(max_length=200)
    message=models.TextField()
    submitted_at=models.DateTimeField(auto_now_add=True)
    resolved=models.BooleanField(default=False)
    class Meta:verbose_name='visitor message'
    def __str__(self):return self.subject

class DailyVerse(models.Model):
    date=models.DateField(unique=True)
    reference=models.CharField(max_length=80,help_text='For example: John 3:16')
    text=models.TextField(max_length=400,help_text='Up to 400 characters, so it fits on the photo.')
    class Meta:
        ordering=['-date']
        verbose_name='verse for a special day'
        verbose_name_plural='verses for special days'
    def __str__(self):return f'{self.date} - {self.reference}'

class PageImage(models.Model):
    key=models.CharField(max_length=100,unique=True)
    image=models.ImageField(upload_to='pages/%Y/%m/',blank=True)
    description=models.CharField(max_length=200,blank=True)
    class Meta:verbose_name='page photo'
    def __str__(self):return self.key

# One admin section per kind of entry. They share the Entry table.
class Program(Entry):
    class Meta:proxy=True;verbose_name='program';verbose_name_plural='programs'
class Project(Entry):
    class Meta:proxy=True;verbose_name='project';verbose_name_plural='projects'
class News(Entry):
    class Meta:proxy=True;verbose_name='news article';verbose_name_plural='news articles'
class Mention(Entry):
    class Meta:proxy=True;verbose_name='media mention';verbose_name_plural='media mentions'
class Event(Entry):
    class Meta:proxy=True;verbose_name='event';verbose_name_plural='events'
class Announcement(Entry):
    class Meta:proxy=True;verbose_name='announcement';verbose_name_plural='announcements'
class Publication(Entry):
    class Meta:proxy=True;verbose_name='publication';verbose_name_plural='publications'
class Release(Entry):
    class Meta:proxy=True;verbose_name='public release';verbose_name_plural='public releases'
class Gallery(Entry):
    class Meta:proxy=True;verbose_name='gallery photo';verbose_name_plural='gallery photos'
class Team(Entry):
    class Meta:proxy=True;verbose_name='team member';verbose_name_plural='team members'
class Partner(Entry):
    class Meta:proxy=True;verbose_name='partner';verbose_name_plural='partners'
class Family(Entry):
    class Meta:proxy=True;verbose_name='family';verbose_name_plural='families'
class Devotional(Entry):
    class Meta:proxy=True;verbose_name='devotional';verbose_name_plural='devotionals'

# --- HPGT Gathering ----------------------------------------------------------
class Gathering(models.Model):
    meeting_link=models.URLField('meeting link',blank=True,validators=[RegexValidator(r'^https://','Use a link that starts with https://')],
        help_text='The online room, for example Google Meet. Visitors always use hpgt.org/gathering/, also after this link changes.')
    available=models.BooleanField('visitors can join',default=True,help_text='Untick to hide the join button and show the closed message.')
    welcome=models.CharField('welcome title',max_length=120)
    message=models.TextField('welcome message',blank=True)
    closed_message=models.CharField('closed message',max_length=250,blank=True)
    class Meta:verbose_name=verbose_name_plural='HPGT Gathering'
    def __str__(self):return 'HPGT Gathering page'
    @property
    def is_open(self):return self.available and bool(self.meeting_link)

class GatheringActivity(models.Model):
    ICONS=[('sun','Sun'),('hands-praying','Praying hands'),('church','Church'),('book-bible','Bible'),('users','People'),
        ('graduation-cap','Graduation cap'),('handshake','Handshake'),('heart','Heart'),('comments','Conversation'),('video','Video camera')]
    gathering=models.ForeignKey(Gathering,on_delete=models.CASCADE,related_name='activities')
    name=models.CharField(max_length=100)
    description=models.CharField(max_length=250,blank=True)
    icon=models.CharField(max_length=20,choices=ICONS,default='video')
    days=models.CharField(max_length=100,blank=True,help_text='For example: Every Sunday')
    starts_at=models.TimeField('start (CAT)',null=True,blank=True)
    ends_at=models.TimeField('end (CAT)',null=True,blank=True)
    display_order=models.PositiveIntegerField('order',default=0)
    published=models.BooleanField('show on website',default=True)
    class Meta:
        ordering=['display_order','pk']
        verbose_name='activity'
        verbose_name_plural='activities and schedule'
    def __str__(self):return self.name
    def clean(self):
        if self.ends_at and not self.starts_at:raise ValidationError({'starts_at':'Add the start time too.'})
    @property
    def schedule(self):
        hours=' – '.join(f'{t:%H:%M}' for t in (self.starts_at,self.ends_at) if t)
        return ', '.join(part for part in (self.days,hours and hours+' CAT') if part)

# --- Organizational chart ----------------------------------------------------
class OrganizationalUnit(models.Model):
    CATEGORIES=[('assembly','Assembly'),('board','Board'),('committee','Committee'),('commissions','Group of commissions'),
        ('commission','Commission'),('families','Group of families'),('family','Family'),('administration','Administration')]
    name=models.CharField(max_length=120)
    slug=models.SlugField(max_length=120,unique=True,help_text='The chart uses this to place the unit. Do not change it for the first eight units.')
    description=models.TextField(blank=True,help_text='One fact per line. Each line is shown on the chart and in the popup.')
    articles=models.CharField('statutory articles',max_length=60,blank=True,help_text='For example: Art. 33–35')
    category=models.CharField(max_length=20,choices=CATEGORIES)
    parent=models.ForeignKey('self',null=True,blank=True,on_delete=models.PROTECT,related_name='children',
        verbose_name='shown inside',help_text='Only for commissions and families. Leave empty for a box of its own.')
    display_order=models.PositiveIntegerField('order',default=0)
    color=models.CharField('box color',max_length=7,default='#004540',validators=[RegexValidator(r'^#[0-9a-fA-F]{6}$','Use a color such as #004540.')])
    published=models.BooleanField('show on website',default=True)
    class Meta:
        ordering=['display_order','name']
        verbose_name='organizational unit'
    def __str__(self):return self.name
    def clean(self):
        if self.parent and (self.parent_id==self.pk or self.parent.parent_id or (self.pk and self.children.exists())):
            raise ValidationError({'parent':'Choose a main unit. A unit that contains others cannot be placed inside another.'})
    @property
    def lines(self):return [line.strip() for line in self.description.splitlines() if line.strip()]
    @property
    def text_color(self):
        """White or dark text, whichever is easier to read on the box color."""
        try:parts=[int(self.color[i:i+2],16)/255 for i in (1,3,5)]
        except ValueError:return '#ffffff'
        light=sum(w*(c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4) for w,c in zip((.2126,.7152,.0722),parts))
        return '#ffffff' if 1.05/(light+.05)>=4.5 else '#0d2b26'

class OrganizationalRelationship(models.Model):
    TYPES=[('elects','Election'),('reports','Reporting'),('delegates','Delegation'),('supervises','Supervision'),
        ('represents','Representation'),('part_of','Part of')]
    source=models.ForeignKey(OrganizationalUnit,on_delete=models.CASCADE,related_name='outgoing',verbose_name='from')
    target=models.ForeignKey(OrganizationalUnit,on_delete=models.CASCADE,related_name='incoming',verbose_name='to')
    relationship_type=models.CharField('type',max_length=20,choices=TYPES)
    label=models.CharField('text on the line',max_length=80)
    articles=models.CharField('statutory articles',max_length=60,blank=True)
    class Meta:
        ordering=['pk']
        verbose_name='relationship between units'
        verbose_name_plural='relationships between units'
        constraints=[models.UniqueConstraint(fields=['source','target','relationship_type'],name='unique_unit_relationship'),
            models.CheckConstraint(condition=~models.Q(source=models.F('target')),name='relationship_joins_two_units',violation_error_message='Choose two different units.')]
    def __str__(self):return f'{self.source} – {self.label} – {self.target}'
    @property
    def dashed(self):return self.relationship_type in ('represents','part_of')

class Member(models.Model):
    full_name=models.CharField(max_length=150)
    photo=models.ImageField('profile photo',upload_to='members/%Y/%m/',blank=True)
    biography=models.TextField(blank=True)
    professional_information=models.CharField(max_length=200,blank=True,help_text='For example: Midwife, Nyamata Hospital')
    active=models.BooleanField(default=True,help_text='Untick to hide this person everywhere on the website.')
    class Meta:ordering=['full_name']
    def __str__(self):return self.full_name
    @property
    def initials(self):
        names=self.full_name.split()
        return ''.join(name[0] for name in (names[:1]+names[-1:] if len(names)>1 else names)).upper()

class MembershipQuerySet(models.QuerySet):
    def current(self):
        """Published, of an active member, and between the appointment and end dates."""
        day=timezone.localdate()
        return self.filter(models.Q(appointed_on=None)|models.Q(appointed_on__lte=day),models.Q(ended_on=None)|models.Q(ended_on__gte=day),
            published=True,member__active=True,unit__published=True)

class OrganizationalMembership(models.Model):
    member=models.ForeignKey(Member,on_delete=models.CASCADE,related_name='memberships')
    unit=models.ForeignKey(OrganizationalUnit,on_delete=models.CASCADE,related_name='memberships',verbose_name='organizational unit')
    position=models.CharField('position or title',max_length=120)
    display_order=models.PositiveIntegerField('order',default=0)
    appointed_on=models.DateField('appointment date',null=True,blank=True)
    ended_on=models.DateField('end date',null=True,blank=True,help_text='After this day the person is no longer shown in this unit.')
    published=models.BooleanField('show on website',default=True)
    objects=MembershipQuerySet.as_manager()
    class Meta:
        ordering=['display_order','member__full_name']
        verbose_name='position in a unit'
        verbose_name_plural='positions in units'
        constraints=[models.UniqueConstraint(fields=['member','unit','position'],condition=models.Q(ended_on=None),name='one_open_position_per_unit',
            violation_error_message='This person already holds this position in this unit.')]
    def __str__(self):return f'{self.member}: {self.position}, {self.unit}'
    def clean(self):
        if self.appointed_on and self.ended_on and self.ended_on<self.appointed_on:raise ValidationError({'ended_on':'The end date is before the appointment date.'})
