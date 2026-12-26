from django.contrib import admin
from django.http import HttpResponse
from django.urls import path,re_path
from django.conf import settings
from django.views.generic import RedirectView
from django.views.static import serve
from website.views import page,entry,search,verse,verse_photo,PAGES
# Pages merged into others; old links keep working.
MOVED={'sunday-services/':'/gathering/','team/':'/organizational-chart/','team.html':'/organizational-chart/','content/family/moria/':'/content/family/moriah/','content/family/gosheni/':'/content/family/goshen/','content/family/tsedkenu/':'/content/family/tsidekenu/','mention/':'/blogs/','public-release/':'/publications/','annoucement/':'/events/?tab=announcements','announcements/':'/events/?tab=announcements'}
urlpatterns=[*[path(old,RedirectView.as_view(url=new,permanent=True)) for old,new in MOVED.items()],re_path(r'^devotionals/(\d{4}-\d{2}-\d{2})/$',verse,name='verse'),re_path(r'^devotionals/(\d{4}-\d{2}-\d{2})/(square|story)\.jpg$',verse_photo,name='verse_photo'),path('healthz/',lambda request:HttpResponse('ok')),path('admin/',admin.site.urls),path('',page,{'name':'home'},name='home'),path('search/',search,name='search'),path('content/<str:kind>/<slug:slug>/',entry,name='entry'),path('legal/terms-and-conditions/',page,{'name':'terms'}),path('legal/privacy-policy/',page,{'name':'privacy'}),path('index.html',RedirectView.as_view(url='/',permanent=True))]
urlpatterns += [path(name+'/',page,{'name':name},name=name) for name in PAGES if name not in ['home','terms','privacy']]
# Uploads come only from staff through validated image fields.
urlpatterns+=[re_path(r'^media/(?P<path>.*)$',serve,{'document_root':settings.MEDIA_ROOT})]
