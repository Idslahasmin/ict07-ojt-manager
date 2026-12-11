from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),

    # Student Attendance
    path('clock-in/', views.clock_in, name='clock_in'),
    path('clock-out/', views.clock_out, name='clock_out'),

    # Student Daily Task Logs
    path('daily-task-logs/', views.daily_task_logs, name='daily_task_logs'),

    # Student Weekly Reports
    path('weekly-reports/', views.upload_weekly_report, name='upload_weekly_report'),

    # Adviser Daily Logs
    path('adviser/daily-logs/', views.adviser_daily_logs, name='adviser_daily_logs'),
    path(
        'adviser/review-log/<int:log_id>/',
        views.review_daily_log,
        name='review_daily_log'
    ),

    # Adviser Weekly Reports
    path(
        'adviser/weekly-reports/',
        views.adviser_weekly_reports,
        name='adviser_weekly_reports'
    ),
    path(
        'adviser/review-report/<int:report_id>/',
        views.review_weekly_report,
        name='review_weekly_report'
    ),

    # Adviser Attendance
    path(
        'adviser/attendance/',
        views.adviser_attendance,
        name='adviser_attendance'
    ),
    path(
        'adviser/review-attendance/<int:attendance_id>/',
        views.review_attendance,
        name='review_attendance'
    ),

    # Adviser Student Search (Fetch API)
    path(
        'adviser/search-students/',
        views.search_students,
        name='search_students'
    ),

    # Adviser Student Progress Chart API
    path(
        'adviser/student-progress-data/',
        views.student_progress_data,
        name='student_progress_data'
    ),

    # Adviser Attendance Search and Filter (Fetch API)
    path(
        'adviser/search-attendance/',
        views.search_attendance,
        name='search_attendance'
    ),
]