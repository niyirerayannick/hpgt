from django.contrib import admin
from .models import Copy, SiteSetting, HeroSlide, Entry, Inquiry
@admin.register(Copy)
class CopyAdmin(admin.ModelAdmin):
    list_display=['key','value']
    search_fields=['key','value']
@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    list_display=['title','kind','published','published_on','sort_order']
    list_filter=['kind','published']
    search_fields=['title','summary','body']
    prepopulated_fields={'slug':['title']}
    list_editable=['published','sort_order']
@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display=['subject','name','category','submitted_at','resolved']
    list_filter=['category','resolved']
    readonly_fields=['name','email','phone','category','subject','message','submitted_at']
    def has_add_permission(self,request):return False
admin.site.register(SiteSetting)
admin.site.register(HeroSlide)
admin.site.site_header='HPGT Content Management'
admin.site.site_title='HPGT Admin'
from .models import PageImage
admin.site.register(PageImage)
