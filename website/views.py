import calendar
import json
from datetime import date,timedelta
from django.conf import settings
from django.db.models import Q
from django.urls import reverse
from django.http import Http404,HttpResponse
from django.shortcuts import render,get_object_or_404,redirect
from django.utils import timezone
from . import daily,organization
from django.contrib import messages
from .models import Entry,Copy,Gathering,SiteSetting,HeroSlide,PageImage
from .forms import InquiryForm
PAGES={'home':'Home','about':'About HPGT','organizational-chart':'Organizational Chart','programs':'Programs','projects':'Projects','blogs':'News & Media','publications':'Publications','events':'Events','contact':'Contact Us','terms':'Terms & Conditions','privacy':'Privacy Policy','gallery':'Gallery','faith':'Statement of Faith','ethics':'Ethics & Code of Conduct','families':'Our Families','devotionals':'Daily Bible Verse','gathering':'HPGT Gathering','donate':'Donate','volunteer':'Volunteer'}
GROUPS={'programs':'program','projects':'project','news':'news','events':'event','publications':'publication','partners':'partner','mentions':'mention','announcements':'announcement','releases':'release','families':'family','gallery':'gallery','devotionals':'devotional'}
# Pages that list two kinds of entry together.
MERGED={'blogs':['news','mention'],'publications':['publication','release']}
def ctx(title):
    default=json.loads((settings.BASE_DIR/'templates/site/copy.json').read_text(encoding='utf-8'))
    default.update(dict(Copy.objects.values_list('key','value')))
    slides={str(s.position):s.image.url for s in HeroSlide.objects.all() if s.image}
    result={'title':title,'description':'Healthcare Professionals in Global Transformation (HPGT) – faith, healthcare and community service.','copy':default,'settings':SiteSetting.objects.first(),'slides':slides,'images':{i.key:i.image.url for i in PageImage.objects.all() if i.image}}
    for key,kind in GROUPS.items():result[key]=Entry.objects.filter(kind=kind,published=True)
    return result
def verse_day(request,day):
    # Visitors see today and earlier; staff can also look ahead.
    try:day=date.fromisoformat(day)
    except ValueError:raise Http404
    if day<daily.FIRST_DAY or (day>timezone.localdate() and not request.user.is_staff):raise Http404
    return day
def month_archive(wanted,day,last):
    # The verses of one month, newest first, with links to the other months.
    first=daily.FIRST_DAY
    try:month=date.fromisoformat(wanted+'-01')
    except ValueError:month=day.replace(day=1)
    if not first.replace(day=1)<=month<=last:month=min(day,last).replace(day=1)
    days=[d for d in (month.replace(day=n) for n in range(calendar.monthrange(month.year,month.month)[1],0,-1)) if first<=d<=last]
    months=[date(month.year,n,1) for n in range(1,13)]
    years=[{'year':y,'month':date(y,min(month.month,last.month) if y==last.year else month.month,1)} for y in range(last.year,first.year-1,-1)]
    return {'month':month,'years':years,'months':[{'date':m,'open':first.replace(day=1)<=m<=last} for m in months],
        'month_days':[{'date':d,**v} for d,v in zip(days,daily.verses_for(days))]}
def verse_context(request,day):
    today=timezone.localdate();last=date.max if request.user.is_staff else today
    before,after=day-timedelta(days=1),day+timedelta(days=1)
    archive=month_archive(request.GET.get('month',''),day,date(today.year+1,12,31) if request.user.is_staff else today)
    link=reverse('verse',args=[day.isoformat()])
    return {'verse':daily.verse_for(day),'day':day,'today':today,**archive,
        'before':before if before>=daily.FIRST_DAY else None,'after':after if after<=last else None,
        'link':request.build_absolute_uri(link),'photo':request.build_absolute_uri(link+'square.jpg')}
def verse(request,day):
    return render(request,'site/devotionals.html',{**ctx(PAGES['devotionals']),**verse_context(request,verse_day(request,day))})
def verse_photo(request,day,size):
    day=verse_day(request,day);item=daily.verse_for(day)
    response=HttpResponse(daily.draw_photo(day,size,item['ref'],item['text'],daily.template_for(size),daily.contacts()),content_type='image/jpeg')
    response['Cache-Control']='private, no-store' if day>timezone.localdate() else 'public, max-age=300'
    return response
def page(request,name='home'):
    context=ctx(PAGES[name])
    if name=='home':
        # News first; recent events fill the row while there are few articles.
        context['stories']=[*context['news'][:3],*context['events'][:3]][:3]
    if name=='devotionals':context.update(verse_context(request,timezone.localdate()))
    if name=='organizational-chart':context.update(organization.chart())
    if name=='gathering':
        gathering=Gathering.objects.first()
        context.update(gathering=gathering,activities=gathering.activities.filter(published=True) if gathering else [])
    if name in MERGED:
        context[name if name=='publications' else 'news']=Entry.objects.filter(kind__in=MERGED[name],published=True)
    if name=='events':
        tab='announcements' if request.GET.get('tab')=='announcements' else 'events'
        context.update(tab=tab,tab_items=context[tab])
    if name in ('contact','volunteer','donate'):
        form=InquiryForm(request.POST or None)
        if request.method=='POST' and form.is_valid():
            form.save();return redirect('/contact/?sent=1')
        context.update(form=form,message_sent=request.GET.get('sent')=='1')
    return render(request,'site/'+name+'.html',context)
PARENTS={'program':'programs','project':'projects','news':'blogs','team':'organizational-chart','event':'events','publication':'publications','partner':'about','mention':'blogs','announcement':'events','release':'publications','family':'families','gallery':'gallery','devotional':'devotionals','service':'gathering'}
def entry(request,kind,slug):
    # Team profiles moved to the organizational chart.
    if kind=='team':return redirect('organizational-chart',permanent=True)
    item=get_object_or_404(Entry,kind=kind,slug=slug,published=True)
    parent=PARENTS[kind]
    template='program-detail' if kind=='program' else 'news-detail' if kind in ['news','announcement','release','mention','devotional','service'] else 'detail'
    return render(request,f'site/{template}.html',{**ctx(item.title),'item':item,'parent':{'title':'Announcements','url':'/events/?tab=announcements'} if kind=='announcement' else {'title':PAGES[parent],'url':reverse(parent)}})
SEARCH_KINDS=['program','project','news','event','publication','announcement','release','mention','devotional','service']
def search(request):
    query=request.GET.get('q','').strip()[:100]
    results=[]
    if query:
        # Legal pages have no named route, so they are not listed here.
        results=[{'kind':'Page','title':title,'url':reverse(name)} for name,title in PAGES.items() if name not in ('terms','privacy') and query.lower() in title.lower()]
        entries=Entry.objects.filter(Q(title__icontains=query)|Q(summary__icontains=query)|Q(body__icontains=query),published=True)
        results+=[{'kind':e.get_kind_display(),'title':e.title,'summary':e.summary,'url':e.get_absolute_url()} for e in entries.filter(kind__in=SEARCH_KINDS)]
        members=organization.visible_members().filter(Q(full_name__icontains=query)|Q(memberships__position__icontains=query))
        results+=[{'kind':'Member','title':m.full_name,'summary':m.professional_information,'url':reverse('organizational-chart')} for m in members]
    return render(request,'site/search.html',{**ctx('Search'),'query':query,'results':results})
