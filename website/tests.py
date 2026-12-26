import tempfile
from datetime import date,timedelta
from io import BytesIO,StringIO
from unittest import mock
from pathlib import Path
from PIL import Image
from django.apps import apps
from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase,Client,override_settings
from django.urls import reverse
from django.core.management import call_command
from django.conf import settings
from django.utils import timezone
from . import daily
from .models import DailyVerse, Entry, Gathering, Inquiry, Copy, Member, OrganizationalMembership, OrganizationalRelationship, OrganizationalUnit, SiteSetting
from .views import PAGES
from lxml import html
from website.organization import place_team
from website.gathering import load_gathering
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):call_command('seed_hpgt',verbosity=0)
    def test_all_routes(self):
        for name in PAGES:
            path={'home':'/','terms':'/legal/terms-and-conditions/','privacy':'/legal/privacy-policy/'}.get(name,f'/{name}/')
            with self.subTest(path=path):
                response=self.client.get(path)
                self.assertEqual(response.status_code,200)
                self.assertContains(response,'HPGT')
                self.assertNotContains(response,'info@sei.org.rw')
    def test_home_sections(self):
        response=self.client.get('/')
        doc=html.fromstring(response.content)
        self.assertEqual(len(doc.xpath('//main/section')),8)
        self.assertNotContains(response,'Explore Our Community Projects')
        for name in ['hero-slider-active-2','our-camping-section-2','home-stories']:
            self.assertTrue(doc.xpath(f'//section[contains(@class,"{name}")]'))
    def test_questions_are_on_the_contact_page(self):
        self.assertNotContains(self.client.get('/'),'faq-section')
        page=self.client.get('/contact/');self.assertContains(page,'Frequently Asked Question');self.assertEqual(len(html.fromstring(page.content).xpath('//*[@class="accordion-item"]')),5)
    def test_dynamic_program(self):
        p=Entry.objects.create(kind='program',title='Test program',slug='test-program',summary='Example only',published=True)
        self.assertContains(self.client.get('/programs/'),p.title)
        self.assertContains(self.client.get(p.get_absolute_url()),p.summary)
        p.published=False;p.save()
        self.assertEqual(self.client.get(p.get_absolute_url()).status_code,404)
    def test_news_detail(self):
        p=Entry.objects.create(kind='news',title='Test news article',slug='test-news',summary='Example only',body='Test article.',published=True)
        self.assertContains(self.client.get('/blogs/'),p.title)
        result=self.client.get(p.get_absolute_url())
        self.assertContains(result,'blog-card-5')
        self.assertContains(result,p.title)
    def test_merged_pages(self):
        cases={'mention':'/blogs/','release':'/publications/','announcement':'/events/?tab=announcements'}
        for kind,url in cases.items():
            with self.subTest(kind=kind):
                item=Entry.objects.create(kind=kind,title=f'Sample {kind} item',slug='sample',summary='Example only',published=True)
                self.assertContains(self.client.get(url),item.title)
                self.assertContains(self.client.get(item.get_absolute_url()),f'href="{url}"')
                item.published=False;item.save()
                self.assertNotContains(self.client.get(url),item.title)
        event=Entry.objects.create(kind='event',title='Sample event item',slug='sample',published=True)
        self.assertContains(self.client.get('/events/'),event.title)
        self.assertNotContains(self.client.get('/events/?tab=announcements'),event.title)
    def test_old_urls_redirect(self):
        for old,new in {'/sunday-services/':'/gathering/','/team/':'/organizational-chart/','/team.html':'/organizational-chart/','/content/family/moria/':'/content/family/moriah/','/mention/':'/blogs/','/public-release/':'/publications/','/annoucement/':'/events/?tab=announcements','/announcements/':'/events/?tab=announcements'}.items():
            with self.subTest(old=old):self.assertRedirects(self.client.get(old),new,status_code=301,fetch_redirect_response=False)
    def test_news_menu(self):
        doc=html.fromstring(self.client.get('/').content)
        expected=[('News & Media','/blogs/'),('Publications','/publications/'),('Events','/events/'),('Gallery','/gallery/'),('Daily Bible Verse','/devotionals/')]
        for menu in ('main-menu-3','off-canvas-menu'):
            links=doc.xpath(f'(//*[contains(concat(" ",@class," ")," {menu} ")]//ul[@class="sub-menu"])[2]//a')
            self.assertEqual([(a.text_content().strip(),a.get('href')) for a in links],expected)
    def test_copy_edit(self):
        p=Copy.objects.get(key='home_000');p.value='New heading';p.save()
        self.assertContains(self.client.get('/'),'New heading')
    def test_contact_form(self):
        data={'name':'Test User','phone':'','email':'test@example.org','category':'General Inquiry','subject':'Test inquiry','message':'Example message'}
        response=self.client.post('/contact/',data)
        self.assertRedirects(response,'/contact/?sent=1')
        self.assertEqual(Inquiry.objects.count(),1)
    def test_invalid_contact(self):
        self.assertEqual(self.client.post('/contact/',{'name':'Incomplete'}).status_code,200)
        self.assertEqual(Inquiry.objects.count(),0)
    def test_contact_form_keeps_what_was_typed(self):
        page=self.client.post('/contact/',{'name':'Typed Name','email':'wrong','category':'Media','subject':'Typed subject','message':'Typed <b>message</b>'})
        doc=html.fromstring(page.content);self.assertEqual(Inquiry.objects.count(),0)
        self.assertEqual([doc.xpath(f'//form//input[@name="{n}"]/@value')[0] for n in ('name','email','phone','subject')],['Typed Name','wrong','','Typed subject'])
        self.assertEqual(doc.xpath('//select[@name="category"]/option[@selected]/@value'),['Media'])
        self.assertEqual(doc.xpath('//textarea[@name="message"]')[0].text_content(),'Typed <b>message</b>')
        self.assertContains(self.client.get('/contact/?sent=1'),'Your message has been received')
        self.assertNotContains(page,'map-section')
    def test_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/contact/',{}).status_code,403)
    def test_banner_on_every_page_except_home(self):
        self.assertNotContains(self.client.get('/'),'page-banner')
        item=Entry.objects.filter(kind='program',published=True).first()
        paths=[f'/{name}/' for name in PAGES if name not in ('home','terms','privacy')]
        for path in paths+['/legal/terms-and-conditions/','/legal/privacy-policy/','/search/',item.get_absolute_url()]:
            with self.subTest(path=path):
                doc=html.fromstring(self.client.get(path).content)
                self.assertEqual(len(doc.xpath('//section[@class="page-banner"]//h1[normalize-space()]')),1)
                self.assertFalse(doc.xpath('//section[contains(@class,"breadcrumb-section")]'))
    def test_search(self):
        Entry.objects.create(kind='news',title='Hidden research draft',slug='draft',published=False)
        response=self.client.get('/search/',{'q':'research'})
        self.assertContains(response,'/content/program/research/')
        self.assertNotContains(response,'Hidden research draft')
        self.assertContains(self.client.get('/search/',{'q':'donate'}),'<h3>Donate</h3>')
        self.assertNotContains(self.client.get('/search/',{'q':'<script>x'}),'<script>x')
        self.assertEqual(self.client.get('/search/').status_code,200)
    def test_static_assets(self):
        for path in ['/', '/about/', '/programs/', '/organizational-chart/', '/blogs/', '/contact/']:
            document=html.fromstring(self.client.get(path).content)
            for url in document.xpath('//@src|//@href'):
                if url.startswith('/static/'):
                    self.assertTrue((settings.BASE_DIR/url.lstrip('/')).is_file(),url)


def photo(name='photo.png'):
    data=BytesIO();Image.new('RGB',(8,8),'green').save(data,'PNG')
    return SimpleUploadedFile(name,data.getvalue(),'image/png')


# The program form also holds rows of photos and statistics.
INLINES={f'{rows}-{part}_FORMS':0 for rows in ('photos','stats') for part in ('TOTAL','INITIAL')}


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_hpgt',verbosity=0)
        cls.boss=User.objects.create_superuser('boss','boss@example.org','test-only-pass')
    def setUp(self):
        media=tempfile.TemporaryDirectory();self.addCleanup(media.cleanup)
        override=override_settings(MEDIA_ROOT=media.name);override.enable();self.addCleanup(override.disable)
        self.client.force_login(self.boss)
    def add(self,section,**data):
        return self.client.post(f'/admin/website/{section}/add/',{'title':'Portal item','summary':'Short','body':'Long text','slug':'','sort_order':0,'published':'on','published_on':'2026-12-20',**INLINES,**data})
    def test_every_section_opens(self):
        for model in apps.get_app_config('website').get_models():
            if model not in admin.site._registry:continue
            with self.subTest(model=model.__name__):
                base=f'/admin/website/{model._meta.model_name}/'
                self.assertEqual(self.client.get(base).status_code,200)
                item=admin.site._registry[model].get_queryset(None).first()
                if item:self.assertEqual(self.client.get(f'{base}{item.pk}/change/').status_code,200)
    def test_create_update_and_delete(self):
        pages={'program':'/programs/','project':'/projects/','news':'/blogs/','mention':'/blogs/','event':'/events/','announcement':'/events/?tab=announcements','publication':'/publications/','release':'/publications/','gallery':'/gallery/','partner':'/about/','family':'/families/','devotional':'/devotionals/'}
        for section,page in pages.items():
            with self.subTest(section=section):
                name=f'Made in portal {section}'
                self.assertRedirects(self.add(section,title=name,image=photo()),f'/admin/website/{section}/')
                item=Entry.objects.get(title=name);self.assertEqual(item.kind,section)
                self.assertContains(self.client.get(page),name)
                self.assertEqual(self.client.get(item.get_absolute_url()).status_code,200)
                url=f'/admin/website/{section}/{item.pk}/'
                self.client.post(url+'change/',{'title':name+' edited','slug':item.slug,'sort_order':0,'published':'on','published_on':'2026-12-20',**INLINES})
                self.assertContains(self.client.get(page),name+' edited')
                self.client.post(url+'delete/',{'post':'yes'})
                self.assertFalse(Entry.objects.filter(pk=item.pk).exists())
    def test_same_title_twice(self):
        for _ in range(2):self.assertEqual(self.add('event').status_code,302)
        self.assertEqual(sorted(Entry.objects.filter(title='Portal item').values_list('slug',flat=True)),['portal-item','portal-item-2'])
    def test_event_location_and_project_card(self):
        self.add('event',title='Kigali day',location='Kigali Arena');self.assertContains(self.client.get('/events/'),'Kigali Arena')
        self.add('project',title='Card project');page=self.client.get('/projects/')
        self.assertContains(page,'View details');self.assertContains(page,'cols-3')
    def test_gallery_many_photos(self):
        self.add('gallery',title='Camp',image=photo(),more_photos=[photo('b.png'),photo('c.png')])
        self.assertEqual(Entry.objects.filter(kind='gallery',title='Camp',published=True).exclude(image='').count(),3)
        self.assertEqual(self.add('gallery',title='Bad',image=photo(),more_photos=[SimpleUploadedFile('x.png',b'no')]).status_code,200)
        self.assertFalse(Entry.objects.filter(title='Bad').exists())
    def test_program_photos_and_statistics(self):
        self.assertEqual(self.add('program',title='Eye care',image=photo(),**{'photos-TOTAL_FORMS':2,'photos-0-image':photo('one.png'),'photos-0-caption':'First photo','photos-0-sort_order':0,
            'photos-1-image':photo('two.png'),'photos-1-sort_order':1,'stats-TOTAL_FORMS':1,'stats-0-value':'76+','stats-0-label':'people checked','stats-0-sort_order':0}).status_code,302)
        item=Entry.objects.get(title='Eye care');page=self.client.get(item.get_absolute_url())
        self.assertEqual(len(html.fromstring(page.content).xpath('//*[contains(@class,"program-photos")]//img')),2)
        self.assertContains(page,'First photo');self.assertContains(page,'people checked');self.assertNotContains(page,'detail-sidebar')
        item.photos.all().delete();item.stats.all().delete();page=self.client.get(item.get_absolute_url())
        self.assertNotContains(page,'program-photos');self.assertNotContains(page,'program-stats')
    def test_publication_pdf(self):
        self.assertEqual(self.add('publication',title='Fake',document=SimpleUploadedFile('a.pdf',b'<html>')).status_code,200)
        self.add('publication',title='No file');page=self.client.get('/publications/')
        self.assertNotContains(page,'4.52 MB');self.assertNotContains(page,'fa-download')
        self.add('publication',title='Real',document=SimpleUploadedFile('a.pdf',b'%PDF-1.4 test'))
        page=self.client.get('/publications/');self.assertContains(page,'fa-download');self.assertContains(page,'20 Dec, 2026')
    def test_contact_details(self):
        SiteSetting.objects.update(address='New Street 1',office_hours='Mon-Fri 8:00-17:00',youtube='')
        page=self.client.get('/events/');self.assertContains(page,'New Street 1');self.assertContains(page,'Mon-Fri 8:00-17:00');self.assertNotContains(page,'fa-youtube')
    def test_visitors_and_layout_are_protected(self):
        self.assertEqual(self.client.get('/admin/website/copy/add/').status_code,403)
        self.client.logout();self.assertEqual(self.add('event').status_code,302);self.assertFalse(Entry.objects.filter(title='Portal item').exists())


class DailyVerseTests(TestCase):
    def test_every_day_has_a_verse_without_early_repeats(self):
        total=sum(map(len,daily._halves()));seen={}
        for n in range(total*3):
            day=daily.FIRST_DAY+timedelta(days=n);number,position=divmod(n,total);ref=daily._round(number)[position]['ref']
            if ref in seen:self.assertGreater(n-seen[ref],180,ref)
            seen[ref]=n
        self.assertEqual(len(seen),total);self.assertGreater(total,366)
        self.assertTrue(daily.verse_for(date(2126,10,26))['text'])
        self.assertEqual(daily.verse_for(date(2030,5,1)),daily.verse_for(date(2030,5,1)))
    def test_page_photo_and_dates(self):
        today=timezone.localdate();verse=daily.verse_for(today)
        self.assertContains(self.client.get('/devotionals/'),verse['ref'])
        page=self.client.get(f'/devotionals/{today}/');self.assertContains(page,'og:image');self.assertContains(page,f'http://testserver/devotionals/{today}/square.jpg')
        for size,shape in daily.SIZES.items():
            reply=self.client.get(f'/devotionals/{today}/{size}.jpg');self.assertEqual(reply['Content-Type'],'image/jpeg')
            self.assertEqual(Image.open(BytesIO(reply.content)).size,shape)
        for bad in (today+timedelta(days=1),'2025-12-31','2026-02-30'):
            self.assertEqual(self.client.get(f'/devotionals/{bad}/').status_code,404);self.assertEqual(self.client.get(f'/devotionals/{bad}/story.jpg').status_code,404)
        self.client.force_login(User.objects.create_superuser('boss','b@example.org','test-only-pass'))
        self.assertEqual(self.client.get(f'/devotionals/{today+timedelta(days=9)}/').status_code,200)
    def test_chosen_verse_replaces_the_automatic_one(self):
        today=timezone.localdate();DailyVerse.objects.create(date=today,reference='Chosen 1:1',text='A chosen text.')
        self.assertContains(self.client.get('/devotionals/'),'A chosen text.')
    def test_previous_verses_by_month(self):
        def days(url):return html.fromstring(self.client.get(url).content).xpath('//ol[@class="verse-list"]//time/@datetime')
        with mock.patch('website.views.timezone.localdate',return_value=date(2027,3,10)):
            self.assertEqual((len(days('/devotionals/')),days('/devotionals/')[0]),(10,'2027-03-10'))
            february=days('/devotionals/?month=2027-02');self.assertEqual((len(february),february[0],february[-1]),(28,'2027-02-28','2027-02-01'))
            self.assertEqual(len(days('/devotionals/2026-10-26/')),31)
            for bad in ('2027-04','2025-12','2027-13','x','9999-99'):self.assertEqual(days('/devotionals/?month='+bad)[0],'2027-03-10')
            page=html.fromstring(self.client.get('/devotionals/').content)
            self.assertEqual(page.xpath('//nav[@class="verse-years"]/a/text()'),['2027','2026']);self.assertEqual(len(page.xpath('//nav[@class="verse-months"]/a')),3)
            DailyVerse.objects.create(date=date(2027,2,14),reference='Chosen 2:2',text='Chosen text.')
            self.assertContains(self.client.get('/devotionals/?month=2027-02'),'Chosen 2:2')
    def test_photo_shows_current_contact_details(self):
        url=f'/devotionals/{timezone.localdate()}/square.jpg';before=self.client.get(url).content
        SiteSetting.objects.create(email='new@example.org',phone='+250 700 000 000')
        self.assertEqual(daily.contacts(),('www.hpgt.org','new@example.org','+250 700 000 000'))
        self.assertNotEqual(self.client.get(url).content,before)
    def test_all_text_fits(self):
        for half in daily._halves():
            for v in half:
                font,lines,step=daily._fit('“'+v['text']+'”',880,520,66)
                self.assertLessEqual(len(lines)*step,520,v['ref']);self.assertGreaterEqual(font.size,34,v['ref'])


class ImportTests(TestCase):
    def setUp(self):
        media=tempfile.TemporaryDirectory();self.addCleanup(media.cleanup);self.media=media.name
        override=override_settings(MEDIA_ROOT=media.name);override.enable();self.addCleanup(override.disable)
    def run_import(self):call_command('import_hpgt_content',stdout=StringIO())
    def test_pages_have_photos(self):
        self.run_import()
        for path in ['/','/about/','/programs/','/projects/','/blogs/','/events/','/organizational-chart/','/families/','/gallery/']:
            with self.subTest(path=path):
                response=self.client.get(path)
                self.assertContains(response,'/media/')
                self.assertNotContains(response,'placeholder.png')
        for item in Entry.objects.filter(published=True):
            # Team profiles moved to the organizational chart.
            self.assertEqual(self.client.get(item.get_absolute_url()).status_code,301 if item.kind=='team' else 200)
    def test_rerun_keeps_admin_edits(self):
        self.run_import()
        Copy.objects.filter(key='home_051').update(value='Edited')
        Entry.objects.filter(slug='research').update(body='Edited body',published=False)
        Entry.objects.filter(slug='egide-uwizera').update(published=False)
        before=Entry.objects.count();self.run_import()
        self.assertEqual(Entry.objects.count(),before)
        self.assertEqual(Copy.objects.get(key='home_051').value,'Edited')
        item=Entry.objects.get(slug='research')
        self.assertEqual((item.body,item.published),('Edited body',False))
        self.assertFalse(Entry.objects.get(slug='egide-uwizera').published)
    def test_packaged_content_loads_once(self):
        with self.settings(MEDIA_ROOT=Path(self.media)):
            call_command('load_site_data',stdout=StringIO())
            total=Entry.objects.count()
            self.assertGreater(total,0)
            for item in Entry.objects.exclude(image=''):self.assertTrue((Path(self.media)/item.image.name).is_file(),item.image.name)
            Entry.objects.filter(kind='gallery').delete()
            left=Entry.objects.count()
            call_command('load_site_data',stdout=StringIO())
            self.assertEqual(Entry.objects.count(),left)
        self.assertNotIn('"website.inquiry"',(settings.BASE_DIR/'deploy/seed/content.json').read_text(encoding='utf-8'))


class PartnerTests(TestCase):
    def test_partners_show_in_a_still_grid(self):
        Entry.objects.create(kind='partner', title='Clinic Without Logo', slug='no-logo', published=True)
        Entry.objects.create(kind='partner', title='Partner With Logo', slug='with-logo', website='https://partner.example/', image='content/logo.png', published=True)
        for url in ('/', '/about/'):
            response = self.client.get(url)
            self.assertContains(response, 'class="partner-card"', count=2)
            self.assertContains(response, 'Clinic Without Logo')
            self.assertContains(response, 'content/logo.png')
            self.assertNotContains(response, 'partner-marquee')
            self.assertContains(response, 'href="https://partner.example/" target="_blank"', count=1)
            self.assertContains(response, 'class="partner-link"', count=1)


class GatheringTests(TestCase):
    LINK = 'https://meet.google.com/zms-hmbm-tgx'

    @classmethod
    def setUpTestData(cls):
        call_command('seed_hpgt', verbosity=0)
        cls.gathering = Gathering.objects.get()

    def save_in_portal(self, **changes):
        self.client.force_login(User.objects.get_or_create(username='boss', is_staff=True, is_superuser=True)[0])
        activities = list(self.gathering.activities.all())
        data = {'meeting_link': self.LINK, 'available': 'on', 'welcome': 'Welcome', 'message': '', 'closed_message': 'Closed now',
                'activities-TOTAL_FORMS': len(activities), 'activities-INITIAL_FORMS': len(activities)}
        for n, activity in enumerate(activities):
            data |= {f'activities-{n}-{k}': v for k, v in {'id': activity.pk, 'gathering': self.gathering.pk, 'name': activity.name,
                     'icon': activity.icon, 'display_order': n, 'published': 'on'}.items()}
        data |= changes
        return self.client.post(f'/admin/website/gathering/{self.gathering.pk}/change/', {k: v for k, v in data.items() if v is not None})

    def join_links(self):
        return html.fromstring(self.client.get('/gathering/').content).xpath('//a[contains(@class,"gather-join")]')

    def test_button_opens_the_meeting_in_a_new_tab(self):
        [button] = self.join_links()
        self.assertEqual((button.get('href'), button.get('target'), button.text_content().strip()), (self.LINK, '_blank', 'Join HPGT Gathering'))
        self.assertIn('noopener', button.get('rel'))
        self.assertTrue(button.xpath('./i[contains(@class,"fa-video")]'))

    def test_link_in_the_menus_and_footer(self):
        doc = html.fromstring(self.client.get('/about/').content)
        for place in ('header-section-2', 'off-canvas-menu', 'footer-section'):
            self.assertEqual(len(doc.xpath(f'//*[contains(concat(" ",@class," ")," {place} ")]//a[@href="/gathering/"]')), 1, place)
        for menu in ('main-menu-3', 'off-canvas-menu'):
            names = [' '.join(a.text_content().split()) for a in doc.xpath(f'//*[contains(concat(" ",@class," ")," {menu} ")]/ul/li/a')]
            self.assertEqual(names[4:7], ['News & Updates', 'HPGT Gathering', 'Contact Us'], menu)
        self.assertNotContains(self.client.get('/about/'), 'meet.google.com')

    def test_portal_changes_the_link_and_schedule(self):
        new = 'https://meet.google.com/new-room-abc'
        self.assertEqual(self.save_in_portal(**{'meeting_link': new, 'activities-0-days': 'Every weekday', 'activities-0-starts_at': '05:30',
                                                'activities-0-ends_at': '06:00', 'activities-1-published': None}).status_code, 302)
        self.assertEqual(self.join_links()[0].get('href'), new)
        page = self.client.get('/gathering/')
        self.assertContains(page, 'Every weekday, 05:30 – 06:00 CAT')
        self.assertNotContains(page, '<h3>Prayers</h3>')

    def test_closed_room(self):
        self.assertEqual(self.save_in_portal(available=None).status_code, 302)
        page = self.client.get('/gathering/')
        self.assertContains(page, 'Closed now')
        self.assertNotContains(page, 'meet.google.com')

    def test_unsafe_links_are_refused(self):
        for link in ('javascript:alert(1)', 'http://meet.google.com/zms-hmbm-tgx', 'meet'):
            self.assertEqual(self.save_in_portal(meeting_link=link).status_code, 200, link)
        self.assertEqual(self.join_links()[0].get('href'), self.LINK)

    def test_portal_permissions(self):
        self.client.force_login(User.objects.create_user('helper', is_staff=True))
        self.assertEqual(self.client.get('/admin/website/gathering/').status_code, 403)

    def test_page_without_content(self):
        load_gathering(apps)
        self.assertEqual(Gathering.objects.count(), 1)
        Gathering.objects.all().delete()
        self.assertEqual(self.client.get('/gathering/').status_code, 200)


class WhatsAppTests(TestCase):
    def test_contact_page_opens_whatsapp(self):
        details = SiteSetting.objects.create()
        self.assertContains(self.client.get('/contact/'), 'href="https://wa.me/250784816879"')
        for number, link in {'0784816879': 'https://wa.me/250784816879', '00250 784 816 879': 'https://wa.me/250784816879', '': ''}.items():
            details.whatsapp = number
            self.assertEqual(details.whatsapp_link, link)
        details.save()
        self.assertNotContains(self.client.get('/contact/'), 'wa.me/')
        self.client.force_login(User.objects.create_superuser('whatsapp-admin'))
        self.assertContains(self.client.get(f'/admin/website/sitesetting/{details.pk}/change/'), 'name="whatsapp"')


class OrganizationTests(TestCase):
    PAGE = '/organizational-chart/'

    @classmethod
    def setUpTestData(cls):
        call_command('seed_hpgt', verbosity=0, stdout=StringIO())
        cls.executive = OrganizationalUnit.objects.get(slug='executive-committee')

    def popup(self, slug):
        doc = html.fromstring(self.client.get(self.PAGE).content)
        return doc.xpath(f'//template[@id="org-{slug}"]')[0].text_content()

    def serve(self, name='Test Person', unit=None, **fields):
        member = Member.objects.get_or_create(full_name=name)[0]
        return OrganizationalMembership.objects.create(member=member, unit=unit or self.executive, **{'position': 'Treasurer', **fields})

    def test_structure_matches_the_chart(self):
        main = dict(OrganizationalUnit.objects.filter(parent=None).values_list('name', 'articles'))
        self.assertEqual(main, {
            'General Assembly': 'Art. 33–35', 'Board of Governance': 'Art. 16–22', 'Executive Committee': 'Art. 23–27',
            'Audit Committee': 'Art. 28–29', 'Conflict Resolution Committee': 'Art. 30–32',
            'Permanent Commissions': 'Art. 36–40', '12 Families': 'Art. 41–42', 'Administrative Organ': 'Art. 48'})
        inside = lambda slug: list(OrganizationalUnit.objects.filter(parent__slug=slug).values_list('name', flat=True))
        self.assertEqual(inside('permanent-commissions'), ['Research & Communication', 'Education & Training', 'Ethics & Code of Conduct'])
        self.assertEqual(inside('families'), ['Cornerstone', 'Light', 'Moriah', 'Asher', 'Elyon', 'Tsidekenu', 'Jana', 'Goshen',
                                              'Blessed Generation', 'Salem', 'Rehoboth', 'Pishon'])
        links = {(r.source.name, r.relationship_type, r.target.name, r.articles, r.dashed) for r in OrganizationalRelationship.objects.all()}
        self.assertEqual(links, {
            ('General Assembly', 'elects', 'Board of Governance', 'Art. 35', False),
            ('Board of Governance', 'delegates', 'Executive Committee', 'Art. 27', False),
            ('Audit Committee', 'reports', 'Board of Governance', 'Art. 29', False),
            ('Board of Governance', 'elects', 'Conflict Resolution Committee', 'Art. 31', False),
            ('Permanent Commissions', 'represents', 'Board of Governance', '', True),
            ('12 Families', 'represents', 'Board of Governance', '', True),
            ('12 Families', 'part_of', 'General Assembly', '', True),
            ('Executive Committee', 'supervises', 'Administrative Organ', 'Art. 48', False)})

    def test_page_and_menus(self):
        doc = html.fromstring(self.client.get(self.PAGE).content)
        self.assertEqual(len(doc.xpath('//article[contains(@class,"org-card")]')), 8)
        self.assertEqual(len(doc.xpath('//template[starts-with(@id,"org-")]')), 23)
        self.assertEqual(len(doc.xpath('//ul[@class="org-relationships"]/li')), 8)
        self.assertEqual(len(doc.xpath(f'//a[@href="{self.PAGE}"]')), 3)
        self.assertFalse(doc.xpath('//a[@href="/team/"]'))

    def test_article_references_are_not_shown(self):
        self.assertNotContains(self.client.get('/organizational-chart/'), 'Art. ')

    def test_seeding_again_keeps_portal_changes(self):
        OrganizationalUnit.objects.filter(slug='audit-committee').update(name='Edited name', published=False)
        count = lambda: [m.objects.count() for m in (OrganizationalUnit, OrganizationalRelationship, Member, OrganizationalMembership)]
        before = count()
        call_command('seed_organization', stdout=StringIO())
        self.assertEqual(count(), before)
        self.assertTrue(OrganizationalUnit.objects.filter(name='Edited name', published=False).exists())

    def test_empty_units(self):
        note = 'Members will be shown here once they are confirmed.'
        self.assertNotIn(note, self.popup('general-assembly'))
        self.assertIn(note, self.popup('audit-committee'))

    def test_team_is_moved_by_title(self):
        self.assertEqual(Member.objects.count(), Entry.objects.filter(kind='team').count())
        self.assertEqual(list(OrganizationalMembership.objects.filter(unit__slug='executive-committee').values_list('member__full_name', 'position', 'unit__name')), [
            ('Emmanuel Barutwanayo', 'Chairperson and Legal Representative', 'Executive Committee'),
            ('Egide Uwizera', 'Vice-Chairperson and Deputy Legal Representative', 'Executive Committee'),
            ('Jean Felix Hakizimana', 'General Secretary', 'Executive Committee'), ('Sarah Nikure', 'Treasurer', 'Executive Committee')])
        advisor = Member.objects.get(full_name='Joyeuse Niyonkuru')
        self.assertEqual((advisor.professional_information, advisor.active), ('', False))
        others = set(OrganizationalMembership.objects.exclude(unit__slug='executive-committee').values_list('member__full_name', 'position', 'unit__name'))
        expected = {
            ('Jean de Dieu Bikorimana', 'Advisor', 'Board of Governance'), ('Joyeuse Niyonkuru', 'Advisor', 'Board of Governance'),
            ('Sarah Byukusenge', 'Advisor', 'Board of Governance'), ('Yves Gashugi', 'Public Relations Officer', 'Research & Communication'),
            ('Janvier Rukundo', 'IT Officer', 'Administrative Organ')}
        self.assertEqual(others, expected)
        # People who were moved before their unit was known get it once; later portal changes stay.
        OrganizationalMembership.objects.filter(member=advisor).delete()
        place_team(apps)
        self.assertFalse(advisor.memberships.exists())
        Member.objects.filter(pk=advisor.pk).update(professional_information='Advisor')
        place_team(apps)
        self.assertEqual(advisor.memberships.get().unit.slug, 'board-of-governance')

    def test_only_published_current_members_are_shown(self):
        day = timezone.localdate()
        shown = {'Shown now': {}, 'Shown until today': {'ended_on': day}, 'Shown from today': {'appointed_on': day}}
        hidden = {'Hidden draft': {'published': False}, 'Hidden former': {'ended_on': day - timedelta(days=1)}, 'Hidden future': {'appointed_on': day + timedelta(days=1)}}
        for name, fields in {**shown, **hidden}.items():
            self.serve(name, **fields)
        self.serve('Hidden inactive')
        Member.objects.filter(full_name='Hidden inactive').update(active=False)
        text = self.popup('executive-committee')
        for name in shown:
            self.assertIn(name, text)
        self.assertNotIn('Hidden', self.client.get(self.PAGE).content.decode())
        self.assertContains(self.client.get('/search/', {'q': 'Shown now'}), 'Shown now')
        self.assertNotContains(self.client.get('/search/', {'q': 'Hidden'}), '<h3>Hidden')

    def test_one_member_in_several_units(self):
        self.serve('Test Person')
        self.serve('Test Person', OrganizationalUnit.objects.get(slug='salem-family'), position='Family representative')
        self.assertEqual(Member.objects.filter(full_name='Test Person').count(), 1)
        self.assertIn('Treasurer', self.popup('executive-committee'))
        family = self.popup('salem-family')
        self.assertIn('Test Person', family)
        self.assertIn('Family representative', family)
        self.assertNotIn('Test Person', self.popup('light-family'))

    def test_hidden_units(self):
        OrganizationalUnit.objects.filter(slug__in=['families', 'audit-committee']).update(published=False)
        doc = html.fromstring(self.client.get(self.PAGE).content)
        self.assertEqual(len(doc.xpath('//article[contains(@class,"org-card")]')), 6)
        self.assertFalse(doc.xpath('//template[@id="org-light-family"]'))
        self.assertEqual(len(doc.xpath('//ul[@class="org-relationships"]/li')), 5)

    def test_wrong_records_are_refused(self):
        self.serve()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.serve()
        day = timezone.localdate()
        with self.assertRaises(ValidationError):
            OrganizationalMembership(member=Member.objects.first(), unit=self.executive, position='X', appointed_on=day, ended_on=day - timedelta(days=1)).full_clean()
        with self.assertRaises(ValidationError):
            OrganizationalRelationship(source=self.executive, target=self.executive, relationship_type='elects', label='x').full_clean()
        self.executive.parent = self.executive
        with self.assertRaises(ValidationError):
            self.executive.full_clean()
        with self.assertRaises(ValidationError):
            OrganizationalUnit(name='X', slug='x', category='board', color='red;}').full_clean()

    def test_portal_permissions(self):
        sections = ['organizationalunit', 'organizationalrelationship', 'member', 'organizationalmembership']
        helper = User.objects.create_user('helper', password='test-only-pass', is_staff=True)
        for section in sections:
            self.assertEqual(self.client.get(f'/admin/website/{section}/').status_code, 302)
        self.client.force_login(helper)
        for section in sections:
            self.assertEqual(self.client.get(f'/admin/website/{section}/').status_code, 403)
        helper.user_permissions.add(Permission.objects.get(codename='view_member'))
        self.assertEqual(self.client.get('/admin/website/member/').status_code, 200)
        self.assertEqual(self.client.get('/admin/website/member/add/').status_code, 403)

    def test_member_added_in_the_portal(self):
        self.client.force_login(User.objects.create_superuser('boss', 'boss@example.org', 'test-only-pass'))
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            reply = self.client.post('/admin/website/member/add/', {
                'full_name': 'Portal Person', 'photo': photo(), 'active': 'on', 'memberships-TOTAL_FORMS': 1, 'memberships-INITIAL_FORMS': 0,
                'memberships-0-unit': self.executive.pk, 'memberships-0-position': 'General Secretary', 'memberships-0-display_order': 0, 'memberships-0-published': 'on'})
            self.assertRedirects(reply, '/admin/website/member/')
            self.assertIn('Portal Person', self.popup('executive-committee'))
