from django.contrib import admin
from .models import IDCard
from .models import EmailLog
from django.contrib.auth.models import Group

admin.site.unregister(Group)

class IDCardAdmin(admin.ModelAdmin):
    list_display = ("emp_name", "emp_id", "emp_designation", "emp_joining_date", "emp_leaving_date", "is_active")
    list_filter = ("is_active", "emp_designation", "emp_blood_group")
    search_fields = ("emp_name", "emp_id", "emp_designation", "emp_email")

    actions = ["mark_as_left", "mark_as_active"]

    def mark_as_left(self, request, queryset):
        queryset.update(is_active=False)
    mark_as_left.short_description = "Mark Selected Employees as Left"

    def mark_as_active(self, request, queryset):
        queryset.update(is_active=True)
    mark_as_active.short_description = "Mark Selected Employees as Active"

admin.site.register(IDCard, IDCardAdmin)


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ('emp_id', 'emp_email', 'sent_at', 'status')
    list_filter = ('status', 'sent_at')
    search_fields = ('emp_id', 'emp_email')


admin.site.site_header = "Rakini Softech "
admin.site.site_title = "Rakini Softech ID Card Panel"
admin.site.index_title = "Welcome to Rakini Softech ID Generation Admin Panel"