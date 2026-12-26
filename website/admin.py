import json
import re

from django import forms
from django.conf import settings
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.text import slugify

from . import models
from .organization import EXECUTIVE_POSITIONS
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
register(models.Partner, 'partner', fields_shown=['title', 'image', 'website'], labels={'title': 'Partner name', 'image': 'Logo', 'website': 'Website (opens when the logo is clicked)'})
register(models.Family, 'family', fields_shown=PAGE, labels={'title': 'Family name'})
register(models.Devotional, 'devotional')


@admin.register(DailyVerse)
class DailyVerseAdmin(admin.ModelAdmin):
    """Replaces the automatic verse on the dates listed here."""
    list_display = ['date', 'reference', 'text']
    search_fields = ['reference', 'text']
    date_hierarchy = 'date'


# --- Organizational chart ----------------------------------------------------
class PositionInput(forms.TextInput):
    """A normal text box that also suggests the usual positions."""
    suggestions = [*EXECUTIVE_POSITIONS, 'Chairperson', 'Representative', 'Auditor', 'Director of Administration', 'Member']

    def render(self, name, value, attrs=None, renderer=None):
        attrs = {'size': 44, **(attrs or {}), 'list': 'position-suggestions'}
        options = format_html_join('', '<option value="{}"></option>', ((text,) for text in self.suggestions))
        return format_html('{}<datalist id="position-suggestions">{}</datalist>', super().render(name, value, attrs, renderer), options)


class PositionForm(forms.ModelForm):
    class Meta:
        model = models.OrganizationalMembership
        fields = '__all__'
        widgets = {'position': PositionInput}


class PositionInline(admin.TabularInline):
    model = models.OrganizationalMembership
    form = PositionForm
    extra = 0


class UnitPositionInline(PositionInline):
    autocomplete_fields = ['member']


@admin.register(models.Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['photo_preview', 'full_name', 'positions', 'active']
    list_display_links = ['full_name']
    list_filter = ['active', 'memberships__unit']
    list_editable = ['active']
    search_fields = ['full_name', 'professional_information', 'memberships__position']
    fields = ['full_name', 'photo', 'professional_information', 'biography', 'active']
    inlines = [PositionInline]
    save_on_top = True

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('memberships__unit')

    @admin.display(description='Photo')
    def photo_preview(self, obj):
        if not obj.photo:
            return 'No photo'
        return format_html('<img src="{}" alt="" style="width:60px;height:60px;object-fit:cover;border-radius:50%">', obj.photo.url)

    @admin.display(description='Positions')
    def positions(self, obj):
        return '; '.join(f'{m.position}, {m.unit}' for m in obj.memberships.all()) or 'Not in a unit yet'


class UnitForm(forms.ModelForm):
    class Meta:
        model = models.OrganizationalUnit
        fields = '__all__'
        widgets = {'color': forms.TextInput(attrs={'type': 'color'})}


@admin.register(models.OrganizationalUnit)
class OrganizationalUnitAdmin(admin.ModelAdmin):
    form = UnitForm
    list_display = ['name', 'category', 'parent', 'display_order', 'published']
    list_filter = ['category', 'published']
    list_editable = ['display_order', 'published']
    list_select_related = ['parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ['name']}
    fields = ['name', 'description', 'category', 'parent', 'color', 'display_order', 'published', 'slug']
    inlines = [UnitPositionInline]
    save_on_top = True

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'parent':
            kwargs['queryset'] = models.OrganizationalUnit.objects.filter(parent=None)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(models.OrganizationalRelationship)
class OrganizationalRelationshipAdmin(admin.ModelAdmin):
    list_display = ['source', 'label', 'target', 'relationship_type']
    list_display_links = ['label']
    list_filter = ['relationship_type']
    list_select_related = ['source', 'target']


@admin.register(models.OrganizationalMembership)
class OrganizationalMembershipAdmin(admin.ModelAdmin):
    form = PositionForm
    list_display = ['member', 'position', 'unit', 'appointed_on', 'ended_on', 'display_order', 'published']
    list_filter = ['published', 'unit']
    list_editable = ['display_order', 'published']
    list_select_related = ['member', 'unit']
    search_fields = ['member__full_name', 'position', 'unit__name']
    autocomplete_fields = ['member']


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
              'terms': 'Terms & Conditions', 'team': 'Organizational Chart'}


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
                'breadcrumb': 'Banner at the top of every inner page', 'team_photo_0': 'Organizational Chart page: volunteer section'}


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
    fieldsets = [(None, {'fields': ['email', 'phone', 'whatsapp', 'address', 'office_hours']}),
                 ('Social links', {'description': 'Leave a link empty to hide its icon.',
                                   'fields': ['facebook', 'twitter', 'instagram', 'youtube']})]


class GatheringActivityInline(admin.TabularInline):
    model = models.GatheringActivity
    extra = 0
    fields = ['name', 'description', 'icon', 'days', 'starts_at', 'ends_at', 'display_order', 'published']


@admin.register(models.Gathering)
class GatheringAdmin(FixedItems, admin.ModelAdmin):
    list_display = ['__str__', 'meeting_link', 'available']
    fields = ['meeting_link', 'available', 'welcome', 'message', 'closed_message']
    inlines = [GatheringActivityInline]
    save_on_top = True


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['subject', 'name', 'category', 'submitted_at', 'resolved']
    list_filter = ['category', 'resolved']
    readonly_fields = ['name', 'email', 'phone', 'category', 'subject', 'message', 'submitted_at']

    def has_add_permission(self, request):
        return False
