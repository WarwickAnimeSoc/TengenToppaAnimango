from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Member, SUMembershipLog


class MemberInline(admin.StackedInline):
    model = Member
    can_delete = False


class OverwriteUserAdmin(UserAdmin):
    inlines = [MemberInline]

class SUMembershipLogAdmin(admin.ModelAdmin):
    model = SUMembershipLog

    list_display = [
        'warwick_id',
        'join_on',
    ]

    raw_id_fields = ['user']


admin.site.unregister(User)
admin.site.register(User, OverwriteUserAdmin)
admin.site.register(SUMembershipLog, SUMembershipLogAdmin)
