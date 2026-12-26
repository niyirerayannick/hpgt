from django.db import models
from django.urls import reverse

class SiteSetting(models.Model):
    email=models.EmailField(blank=True,help_text='Verify before publication.')
    phone=models.CharField(max_length=40,blank=True,help_text='Verify before publication.')
    address=models.CharField(max_length=200,default='Nyamata, Bugesera, Rwanda')
    def __str__(self):return 'HPGT contact information'

class Copy(models.Model):
    key=models.CharField(max_length=100,unique=True)
    value=models.TextField()
    class Meta:
        verbose_name_plural='Website text'
    def __str__(self):return self.key+' — '+self.value[:65]

class HeroSlide(models.Model):
    position=models.PositiveSmallIntegerField(unique=True)
    image=models.ImageField(upload_to='hero/%Y/%m/',blank=True)
    class Meta:ordering=['position']
    def __str__(self):return f'Hero position {self.position}'

class Entry(models.Model):
    TYPES=[(x,x.title()) for x in ['program','project','news','team','event','publication','partner','mention','announcement','release','family','gallery','devotional','service']]
    kind=models.CharField(max_length=20,choices=TYPES)
    title=models.CharField(max_length=200)
    slug=models.SlugField(max_length=200)
    category=models.CharField(max_length=100,blank=True)
    summary=models.TextField(blank=True)
    body=models.TextField(blank=True)
    image=models.ImageField(upload_to='content/%Y/%m/',blank=True)
    published_on=models.DateField(null=True,blank=True)
    published=models.BooleanField(default=False)
    sort_order=models.PositiveIntegerField(default=0)
    class Meta:
        ordering=['sort_order','-published_on','title']
        constraints=[models.UniqueConstraint(fields=['kind','slug'],name='unique_kind_slug')]
    def __str__(self):return self.title
    @property
    def image_url(self):return self.image.url if self.image else '/static/hpgt/img/placeholder.png'
    def get_absolute_url(self):return reverse('entry',kwargs={'kind':self.kind,'slug':self.slug})

class Inquiry(models.Model):
    name=models.CharField(max_length=150)
    email=models.EmailField()
    phone=models.CharField(max_length=40,blank=True)
    category=models.CharField(max_length=80)
    subject=models.CharField(max_length=200)
    message=models.TextField()
    submitted_at=models.DateTimeField(auto_now_add=True)
    resolved=models.BooleanField(default=False)
    def __str__(self):return self.subject

class PageImage(models.Model):
    key=models.CharField(max_length=100,unique=True)
    image=models.ImageField(upload_to='pages/%Y/%m/',blank=True)
    description=models.CharField(max_length=200,blank=True)
    def __str__(self):return self.key
