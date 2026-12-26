import json
from django.conf import settings
from django.db.models import Q
from django.urls import reverse
from django.shortcuts import render,get_object_or_404,redirect
from django.contrib import messages
from .models import Entry,Copy,SiteSetting,HeroSlide,PageImage
from .forms import InquiryForm
PAGES={'home':'Home','about':'About HPGT','team':'Our Team','programs':'Programs','projects':'Projects','blogs':'News & Updates','publications':'Publications','public-release':'Public Release','mention':'Media Mentions','annoucement':'Announcements','events':'Events','contact':'Contact Us','terms':'Terms & Conditions','privacy':'Privacy Policy','gallery':'Gallery','faith':'Statement of Faith','ethics':'Ethics & Code of Conduct','families':'Our Families','devotionals':'Daily Bible Verse','sunday-services':'Sunday Services','donate':'Donate','volunteer':'Volunteer'}
GROUPS={'programs':'program','projects':'project','news':'news','team':'team','events':'event','publications':'publication','partners':'partner','mentions':'mention','announcements':'announcement','releases':'release','families':'family','gallery':'gallery','devotionals':'devotional','services':'service'}
def ctx(title):
    default=json.loads((settings.BASE_DIR/'templates/site/copy.json').read_text(encoding='utf-8'))
    default.update(dict(Copy.objects.values_list('key','value')))
    slides={str(s.position):s.image.url for s in HeroSlide.objects.all() if s.image}
    result={'title':title,'description':'Healthcare Professionals in Global Transformation (HPGT) – faith, healthcare and community service.','copy':default,'settings':SiteSetting.objects.first(),'slides':slides,'images':{i.key:i.image.url for i in PageImage.objects.all() if i.image}}
    for key,kind in GROUPS.items():result[key]=Entry.objects.filter(kind=kind,published=True)
    return result
def page(request,name='home'):
    context=ctx(PAGES[name])
    if name=='home':
        # News first; recent events fill the row while there are few articles.
        context['stories']=[*context['news'][:3],*context['events'][:3]][:3]
    if name in ('contact','volunteer','donate'):
        form=InquiryForm(request.POST or None)
        if request.method=='POST' and form.is_valid():
            form.save();return redirect('/contact/?sent=1')
        context.update(form=form,message_sent=request.GET.get('sent')=='1')
    return render(request,'site/'+name+'.html',context)
PARENTS={'program':'programs','project':'projects','news':'blogs','team':'team','event':'events','publication':'publications','partner':'about','mention':'mention','announcement':'annoucement','release':'public-release','family':'families','gallery':'gallery','devotional':'devotionals','service':'sunday-services'}
def entry(request,kind,slug):
    item=get_object_or_404(Entry,kind=kind,slug=slug,published=True)
    parent=PARENTS[kind]
    return render(request,'site/news-detail.html' if kind in ['news','announcement','release','mention','devotional','service'] else 'site/detail.html',{**ctx(item.title),'item':item,'parent':{'title':PAGES[parent],'url':reverse(parent)}})
SEARCH_KINDS=['program','project','news','event','publication','announcement','release','mention','devotional','service']
def search(request):
    query=request.GET.get('q','').strip()[:100]
    results=[]
    if query:
        # Legal pages have no named route, so they are not listed here.
        results=[{'kind':'Page','title':title,'url':reverse(name)} for name,title in PAGES.items() if name not in ('terms','privacy') and query.lower() in title.lower()]
        entries=Entry.objects.filter(Q(title__icontains=query)|Q(summary__icontains=query)|Q(body__icontains=query),published=True)
        results+=[{'kind':e.get_kind_display(),'title':e.title,'summary':e.summary,'url':e.get_absolute_url()} for e in entries.filter(kind__in=SEARCH_KINDS)]
        results+=[{'kind':'Team','title':e.title,'summary':e.summary,'url':reverse('team')} for e in entries.filter(kind='team')]
    return render(request,'site/search.html',{**ctx('Search'),'query':query,'results':results})
