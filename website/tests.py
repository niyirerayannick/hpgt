import tempfile
from io import StringIO
from pathlib import Path
from django.test import TestCase,Client,override_settings
from django.urls import reverse
from django.core.management import call_command
from django.conf import settings
from .models import Entry, Inquiry, Copy
from .views import PAGES
from lxml import html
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
        self.assertEqual(len(doc.xpath('//main/section')),10)
        for name in ['hero-slider-active-2','our-camping-section-2','faq-section','home-stories']:
            self.assertTrue(doc.xpath(f'//section[contains(@class,"{name}")]'))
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
        for path in ['/', '/about/', '/programs/', '/team/', '/blogs/', '/contact/']:
            document=html.fromstring(self.client.get(path).content)
            for url in document.xpath('//@src|//@href'):
                if url.startswith('/static/'):
                    self.assertTrue((settings.BASE_DIR/url.lstrip('/')).is_file(),url)


class ImportTests(TestCase):
    def setUp(self):
        media=tempfile.TemporaryDirectory();self.addCleanup(media.cleanup);self.media=media.name
        override=override_settings(MEDIA_ROOT=media.name);override.enable();self.addCleanup(override.disable)
    def run_import(self):call_command('import_hpgt_content',stdout=StringIO())
    def test_pages_have_photos(self):
        self.run_import()
        for path in ['/','/about/','/programs/','/projects/','/blogs/','/events/','/team/','/families/','/gallery/']:
            with self.subTest(path=path):
                response=self.client.get(path)
                self.assertContains(response,'/media/')
                self.assertNotContains(response,'placeholder.png')
        for item in Entry.objects.filter(published=True):
            self.assertEqual(self.client.get(item.get_absolute_url()).status_code,200)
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
