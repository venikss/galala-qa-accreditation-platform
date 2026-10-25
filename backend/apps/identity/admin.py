from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

admin.site.register(User, UserAdmin)

from .models import EmailDelivery
@admin.register(EmailDelivery)
class EmailDeliveryAdmin(admin.ModelAdmin):
    list_display=['id','recipient','purpose','status','attempts','created_at','sent_at','error_code']
    fields=['id','recipient','purpose','status','attempts','created_at','sent_at','next_attempt_at','error_code']
    readonly_fields=fields
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
