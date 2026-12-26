from django.contrib import admin
from django.http import HttpResponse
from django.urls import path,re_path
from django.conf import settings
from django.views.generic import RedirectView
from django.views.static import serve
from website.views import page,entry,search,PAGES
urlpatterns=[path('healthz/',lambda request:HttpResponse('ok')),path('admin/',admin.site.urls),path('',page,{'name':'home'},name='home'),path('search/',search,name='search'),path('content/<str:kind>/<slug:slug>/',entry,name='entry'),path('legal/terms-and-conditions/',page,{'name':'terms'}),path('legal/privacy-policy/',page,{'name':'privacy'}),path('announcements/',RedirectView.as_view(url='/annoucement/',permanent=True)),path('index.html',RedirectView.as_view(url='/',permanent=True)),path('team.html',RedirectView.as_view(url='/team/',permanent=True))]
urlpatterns += [path(name+'/',page,{'name':name},name=name) for name in PAGES if name not in ['home','terms','privacy']]
# Uploads come only from staff through validated image fields.
urlpatterns+=[re_path(r'^media/(?P<path>.*)$',serve,{'document_root':settings.MEDIA_ROOT})]
