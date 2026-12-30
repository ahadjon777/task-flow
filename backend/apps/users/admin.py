from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (('TASKFLOW ma’lumotlari', {'fields': ('role', 'manager', 'phone', 'position')}),)
    add_fieldsets = BaseUserAdmin.add_fieldsets + (('TASKFLOW ma’lumotlari', {'fields': ('role', 'manager', 'phone', 'position')}),)
    list_display = ('username', 'first_name', 'last_name', 'role', 'manager', 'is_active')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'first_name', 'last_name', 'phone')
