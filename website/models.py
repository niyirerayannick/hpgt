import re
from django.db import models
from django.core.exceptions import ValidationError
from django.urls import reverse

def validate_pdf(file):
    start=file.read(5);file.seek(0)
    if start!=b'%PDF-':raise ValidationError('Upload a PDF file.')

class SiteSetting(models.Model):
    email=models.EmailField(blank=True,help_text='Verify before publication.')
    phone=models.CharField(max_length=40,blank=True,help_text='Verify before publication.')
    address=models.CharField(max_length=200,default='Nyamata, Bugesera, Rwanda')
    office_hours=models.CharField(max_length=200,blank=True,default='to be confirmed')
    facebook=models.URLField(blank=True,default='https://www.facebook.com/hpgt.org')
    twitter=models.URLField('X (Twitter)',blank=True,default='https://twitter.com/hpgt_org')
    instagram=models.URLField(blank=True,default='https://www.instagram.com/hpgt_org/')
    youtube=models.URLField('YouTube',blank=True,default='https://www.youtube.com/@healthprofessionalsinglobal')
    class Meta:verbose_name=verbose_name_plural='Contact details & social links'
    def __str__(self):return 'HPGT contact information'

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
class Service(Entry):
    class Meta:proxy=True;verbose_name='Sunday service';verbose_name_plural='Sunday services'
