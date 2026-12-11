from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Attendance, DailyTaskLog, WeeklyReport


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ('OJT Information', {
            'fields': ('role',),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('OJT Information', {
            'fields': ('role',),
        }),
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'clock_in', 'clock_out', 'status')
    list_filter = ('status', 'date')
    search_fields = ('student__username',)


@admin.register(DailyTaskLog)
class DailyTaskLogAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'status', 'created_at')
    list_filter = ('status', 'date')
    search_fields = ('student__username', 'task_description')


@admin.register(WeeklyReport)
class WeeklyReportAdmin(admin.ModelAdmin):
    list_display = ('student', 'week_start', 'week_end', 'status', 'uploaded_at')
    list_filter = ('status',)
    search_fields = ('student__username',)