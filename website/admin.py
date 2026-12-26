import json
import re

from django import forms
from django.conf import settings
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from django.utils.text import slugify

from . import models
from .models import Copy, DailyVerse, Entry, HeroSlide, Inquiry, PageImage, SiteSetting

admin.site.site_header = 'HPGT Content Management'
admin.site.site_title = 'HPGT Admin'
admin.site.index_title = 'Manage the website'


@admin.display(description='Photo')
def thumbnail(obj):
    if not obj.image:
        return 'No photo'
    return format_html('<img src="{}" alt="" style="width:90px;height:60px;object-fit:cover;border-radius:4px">', obj.image.url)


class FixedItems:
    """The page layout decides which of these exist, so they are only edited."""
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# --- Entries -----------------------------------------------------------------
class EntryForm(forms.ModelForm):
    kind = None

    class Meta:
        model = Entry
        exclude = ['kind']

    def clean(self):
        data = super().clean()
        # Two entries of one kind cannot share an address, so number repeats.
        base = data.get('slug') or slugify(data.get('title', '')) or self.kind
        base, slug, number = base[:190], base[:190], 2
        others = Entry.objects.filter(kind=self.kind).exclude(pk=self.instance.pk)
        while others.filter(slug=slug).exists():
            slug, number = f'{base}-{number}', number + 1
        data['slug'] = slug
        self.instance.kind = self.kind
        return data


class EntryAdmin(admin.ModelAdmin):
    kind = None
    fields_shown = ['title', 'summary', 'body', 'image', 'published_on']
    labels = {}
    required = []
    form = EntryForm
    list_display = [thumbnail, 'title', 'published', 'sort_order']
    list_display_links = ['title']
    list_filter = ['published']
    list_editable = ['published', 'sort_order']
    search_fields = ['title', 'summary', 'body']
    save_on_top = True

    def get_queryset(self, request):
        return super().get_queryset(request).filter(kind=self.kind)

    def get_fieldsets(self, request, obj=None):
        return [
            (None, {'fields': [*self.fields_shown, 'published']}),
            ('Order and web address', {'classes': ['collapse'], 'fields': ['sort_order', 'slug']}),
        ]

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.kind = self.kind
        fields = form.base_fields
        if not fields:
            return form
        for name, label in {'title': 'Title', 'summary': 'Short description', 'body': 'Full text',
                            'image': 'Photo', 'published_on': 'Date', 'published': 'Show on website',
                            'sort_order': 'Order', 'slug': 'Web address', **self.labels}.items():
            if name in fields:
                fields[name].label = label
        for name in self.required:
            fields[name].required = True
        fields['slug'].required = False
        fields['slug'].help_text = 'Created from the title when left empty. Changing it breaks old links.'
        fields['sort_order'].help_text = 'Smaller numbers are shown first.'
        fields['published'].help_text = 'Untick to hide this from visitors.'
        return form

    def get_changeform_initial_data(self, request):
        return {'published': True, 'published_on': timezone.localdate(), **super().get_changeform_initial_data(request)}


def register(model, kind, **options):
    if 'published_on' in options.get('fields_shown', EntryAdmin.fields_shown):
        options['list_display'] = [thumbnail, 'title', 'published_on', 'published', 'sort_order']
    admin.site.register(model, type(model.__name__ + 'Admin', (options.pop('base', EntryAdmin),), {
        'kind': kind, '__module__': __name__, **options}))


class PhotosInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class PhotosField(forms.ImageField):
    widget = PhotosInput(attrs={'accept': 'image/*'})

    def clean(self, data, initial=None):
        return [super(PhotosField, self).clean(item, initial) for item in data or []]


class GalleryForm(EntryForm):
    more_photos = PhotosField(required=False, label='More photos',
                              help_text='Optional. Select several photos to add them all with the same caption.')


class GalleryAdmin(EntryAdmin):
    form = GalleryForm
    fields_shown = ['title', 'image']
    labels = {'title': 'Caption'}
    required = ['image']

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None:
            fieldsets[0][1]['fields'].insert(2, 'more_photos')
        return fieldsets

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        for number, photo in enumerate([] if change else form.cleaned_data.get('more_photos') or [], 2):
            slug = f'{obj.slug[:180]}-photo-{number}'
            while Entry.objects.filter(kind=self.kind, slug=slug).exists():
                slug += 'x'
            Entry.objects.create(kind=self.kind, title=obj.title, slug=slug, image=photo,
                                 published=obj.published, sort_order=obj.sort_order)


class ProgramPhotoInline(admin.TabularInline):
    model = models.ProgramPhoto
    fields = [thumbnail, 'image', 'caption', 'sort_order']
    readonly_fields = [thumbnail]
    extra = 1


class ProgramStatInline(admin.TabularInline):
    model = models.ProgramStat
    extra = 1


PAGE = ['title', 'summary', 'body', 'image']
register(models.Program, 'program', fields_shown=PAGE, labels={'image': 'Main photo'}, inlines=[ProgramPhotoInline, ProgramStatInline])
register(models.Project, 'project', fields_shown=[*PAGE, 'location', 'published_on'])
register(models.News, 'news', fields_shown=['title', 'category', 'summary', 'body', 'image', 'published_on'])
register(models.Mention, 'mention')
register(models.Event, 'event', fields_shown=[*PAGE, 'location', 'published_on'], labels={'published_on': 'Event date'}, required=['published_on'])
register(models.Announcement, 'announcement')
register(models.Publication, 'publication', fields_shown=[*PAGE, 'document', 'published_on'])
register(models.Release, 'release')
register(models.Gallery, 'gallery', base=GalleryAdmin, fields_shown=GalleryAdmin.fields_shown)
register(models.Team, 'team', fields_shown=['title', 'summary', 'image'], labels={'title': 'Full name', 'summary': 'Role'})
register(models.Partner, 'partner', fields_shown=['title', 'image'], labels={'title': 'Partner name', 'image': 'Logo'})
register(models.Family, 'family', fields_shown=PAGE, labels={'title': 'Family name'})
register(models.Devotional, 'devotional')
register(models.Service, 'service')


@admin.register(DailyVerse)
class DailyVerseAdmin(admin.ModelAdmin):
    """Replaces the automatic verse on the dates listed here."""
    list_display = ['date', 'reference', 'text']
    search_fields = ['reference', 'text']
    date_hierarchy = 'date'


# --- Page text and photos ----------------------------------------------------
def used_text_keys():
    """Text that a page really shows; older leftovers are hidden."""
    folder = settings.BASE_DIR / 'templates' / 'site'
    found = {key for path in folder.glob('*.html') for key in re.findall(r'copy\.(\w+)', path.read_text(encoding='utf-8'))}
    return found & set(json.loads((folder / 'copy.json').read_text(encoding='utf-8')))


def page_of(key):
    if key in ('home_052', 'home_053'):  # The questions moved to the contact page.
        return 'contact'
    return re.split(r'_(?=\d|intro|value)', key)[0]


PAGE_NAMES = {'blogs': 'News & Media', 'annoucement': 'Announcements', 'faith': 'Statement of Faith',
              'ethics': 'Ethics & Code of Conduct', 'devotionals': 'Daily Bible Verse', 'privacy': 'Privacy Policy',
              'terms': 'Terms & Conditions'}


def page_name(page):
    return PAGE_NAMES.get(page, page.replace('_', ' ').title())


class PageFilter(admin.SimpleListFilter):
    title = 'page'
    parameter_name = 'page'

    def lookups(self, request, model_admin):
        return sorted(((page, page_name(page)) for page in {page_of(key) for key in used_text_keys()}), key=lambda x: x[1])

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(key__in=[key for key in used_text_keys() if page_of(key) == self.value()])


@admin.register(Copy)
class CopyAdmin(FixedItems, admin.ModelAdmin):
    list_display = ['value', 'page', 'key']
    list_filter = [PageFilter]
    search_fields = ['key', 'value']
    readonly_fields = ['page', 'key']
    fields = ['page', 'key', 'value']
    ordering = ['key']

    def get_queryset(self, request):
        return super().get_queryset(request).filter(key__in=used_text_keys())

    @admin.display(description='Page')
    def page(self, obj):
        return page_name(page_of(obj.key))


@admin.register(HeroSlide)
class HeroSlideAdmin(FixedItems, admin.ModelAdmin):
    list_display = ['__str__', thumbnail]
    fields = ['image']


PHOTO_PLACES = {'verse_square': 'Daily verse photo: background for posts (1080 x 1080)',
                'verse_story': 'Daily verse photo: background for stories (1080 x 1920)',
                'breadcrumb': 'Banner at the top of every inner page', 'team_photo_0': 'Team page: volunteer section'}


@admin.register(PageImage)
class PageImageAdmin(FixedItems, admin.ModelAdmin):
    list_display = ['place', thumbnail]
    fields = ['place', 'image']
    readonly_fields = ['place']

    @admin.display(description='Where it is shown')
    def place(self, obj):
        match = re.fullmatch(r'(\w+)_photo_(\d)', obj.key)
        return PHOTO_PLACES.get(obj.key) or (f'{match[1].title()} page: photo {int(match[2]) + 1}' if match else obj.key)


@admin.register(SiteSetting)
class SiteSettingAdmin(FixedItems, admin.ModelAdmin):
    fieldsets = [(None, {'fields': ['email', 'phone', 'address', 'office_hours']}),
                 ('Social links', {'description': 'Leave a link empty to hide its icon.',
                                   'fields': ['facebook', 'twitter', 'instagram', 'youtube']})]


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['subject', 'name', 'category', 'submitted_at', 'resolved']
    list_filter = ['category', 'resolved']
    readonly_fields = ['name', 'email', 'phone', 'category', 'subject', 'message', 'submitted_at']

    def has_add_permission(self, request):
        return False
