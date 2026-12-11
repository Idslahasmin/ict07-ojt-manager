from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils import timezone
from django.conf import settings

from .models import CustomUser, Attendance, DailyTaskLog, WeeklyReport


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            error = "Invalid username or password."

    return render(request, 'accounts/login.html', {
        'error': error
    })


@login_required
def dashboard(request):

    # ADVISER DASHBOARD
    if request.user.role == 'ADVISER':

        students = CustomUser.objects.filter(
            role='STUDENT'
        ).order_by('username')

        total_students = students.count()

        pending_logs = DailyTaskLog.objects.filter(
            status='PENDING'
        ).count()

        total_reports = WeeklyReport.objects.count()

        pending_reports = WeeklyReport.objects.filter(
            status='PENDING'
        ).count()

        required_hours = settings.OJT_REQUIRED_HOURS

        for student in students:

            approved_attendance = Attendance.objects.filter(
                student=student,
                status='APPROVED',
                clock_in__isnull=False,
                clock_out__isnull=False
            )

            total_seconds = 0

            for record in approved_attendance:
                duration = record.clock_out - record.clock_in

                if duration.total_seconds() > 0:
                    total_seconds += duration.total_seconds()

            student.approved_hours = round(
                total_seconds / 3600, 2
            )

            student.completion_percentage = round(
                min(
                    (student.approved_hours / required_hours) * 100,
                    100
                ),
                2
            ) if required_hours > 0 else 0

        return render(request, 'accounts/adviser_dashboard.html', {
            'students': students,
            'total_students': total_students,
            'pending_logs': pending_logs,
            'total_reports': total_reports,
            'pending_reports': pending_reports,
            'required_hours': required_hours,
        })

    # STUDENT DASHBOARD
    today = timezone.localdate()

    attendance = Attendance.objects.filter(
        student=request.user,
        date=today
    ).first()

    student_logs = DailyTaskLog.objects.filter(
        student=request.user
    )

    total_logs = student_logs.count()

    approved_logs = student_logs.filter(
        status='APPROVED'
    ).count()

    pending_logs = student_logs.filter(
        status='PENDING'
    ).count()

    rejected_logs = student_logs.filter(
        status='REJECTED'
    ).count()

    # CALCULATE APPROVED OJT HOURS
    approved_attendance = Attendance.objects.filter(
        student=request.user,
        status='APPROVED',
        clock_in__isnull=False,
        clock_out__isnull=False
    )

    total_seconds = 0

    for record in approved_attendance:
        duration = record.clock_out - record.clock_in

        if duration.total_seconds() > 0:
            total_seconds += duration.total_seconds()

    total_approved_hours = round(total_seconds / 3600, 2)

    required_hours = settings.OJT_REQUIRED_HOURS

    remaining_hours = round(
        max(required_hours - total_approved_hours, 0),
        2
    )

    completion_percentage = round(
        min((total_approved_hours / required_hours) * 100, 100),
        2
    ) if required_hours > 0 else 0

    return render(request, 'accounts/dashboard.html', {
        'attendance': attendance,
        'total_logs': total_logs,
        'approved_logs': approved_logs,
        'pending_logs': pending_logs,
        'rejected_logs': rejected_logs,
        'total_approved_hours': total_approved_hours,
        'required_hours': required_hours,
        'remaining_hours': remaining_hours,
        'completion_percentage': completion_percentage,
    })


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def clock_in(request):

    if request.method == 'POST' and request.user.role == 'STUDENT':

        today = timezone.localdate()

        attendance, created = Attendance.objects.get_or_create(
            student=request.user,
            date=today
        )

        if attendance.clock_in is None:
            attendance.clock_in = timezone.now()
            attendance.save()

    return redirect('dashboard')


@login_required
def clock_out(request):

    if request.method == 'POST' and request.user.role == 'STUDENT':

        today = timezone.localdate()

        try:
            attendance = Attendance.objects.get(
                student=request.user,
                date=today
            )

            if attendance.clock_in and attendance.clock_out is None:
                attendance.clock_out = timezone.now()
                attendance.save()

        except Attendance.DoesNotExist:
            pass

    return redirect('dashboard')


@login_required
def daily_task_logs(request):

    if request.user.role != 'STUDENT':
        return redirect('dashboard')

    if request.method == 'POST':

        task_description = request.POST.get(
            'task_description', ''
        ).strip()

        learning_outcome = request.POST.get(
            'learning_outcome', ''
        ).strip()

        if task_description:

            DailyTaskLog.objects.create(
                student=request.user,
                task_description=task_description,
                learning_outcome=learning_outcome
            )

            return redirect('daily_task_logs')

        error = "Please enter your daily task."

    else:
        error = None

    logs = DailyTaskLog.objects.filter(
        student=request.user
    ).order_by('-date', '-created_at')

    return render(request, 'accounts/daily_task_logs.html', {
        'logs': logs,
        'error': error
    })


@login_required
def upload_weekly_report(request):

    if request.user.role != 'STUDENT':
        return redirect('dashboard')

    if request.method == 'POST':

        week_start = request.POST.get('week_start')
        week_end = request.POST.get('week_end')
        report_file = request.FILES.get('report_file')

        if not week_start or not week_end or not report_file:
            error = "Please complete all fields and select a PDF report."

        elif week_start > week_end:
            error = "The week start date cannot be later than the week end date."

        elif not report_file.name.lower().endswith('.pdf'):
            error = "Only PDF files are allowed."

        elif report_file.size > 5 * 1024 * 1024:
            error = "File size must not exceed 5 MB."

        else:
            file_signature = report_file.read(5)
            report_file.seek(0)

            if file_signature != b'%PDF-':
                error = "Invalid PDF file. Please upload a valid PDF document."

            else:
                WeeklyReport.objects.create(
                    student=request.user,
                    week_start=week_start,
                    week_end=week_end,
                    report_file=report_file
                )

                return redirect('upload_weekly_report')

    else:
        error = None

    reports = WeeklyReport.objects.filter(
        student=request.user
    ).order_by('-uploaded_at')

    return render(request, 'accounts/weekly_reports.html', {
        'reports': reports,
        'error': error
    })


@login_required
def adviser_daily_logs(request):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    logs = DailyTaskLog.objects.select_related(
        'student'
    ).order_by('-created_at')

    return render(request, 'accounts/adviser_daily_logs.html', {
        'logs': logs
    })


@login_required
def review_daily_log(request, log_id):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    if request.method == 'POST':

        log = get_object_or_404(DailyTaskLog, id=log_id)

        action = request.POST.get('action')
        feedback = request.POST.get('feedback', '').strip()

        if action in ['APPROVED', 'REJECTED']:

            log.status = action
            log.adviser_feedback = feedback
            log.reviewed_by = request.user

            log.save()

    return redirect('adviser_daily_logs')


# ADVISER WEEKLY REPORT REVIEW
@login_required
def adviser_weekly_reports(request):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    reports = WeeklyReport.objects.select_related(
        'student'
    ).order_by('-uploaded_at')

    return render(request, 'accounts/adviser_weekly_reports.html', {
        'reports': reports
    })


@login_required
def review_weekly_report(request, report_id):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    if request.method == 'POST':

        report = get_object_or_404(
            WeeklyReport,
            id=report_id
        )

        action = request.POST.get('action')
        feedback = request.POST.get('feedback', '').strip()

        if action in ['APPROVED', 'REJECTED']:

            report.status = action
            report.adviser_feedback = feedback
            report.reviewed_by = request.user

            report.save()

    return redirect('adviser_weekly_reports')


# ADVISER ATTENDANCE REVIEW
@login_required
def adviser_attendance(request):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    attendance_records = Attendance.objects.select_related(
        'student'
    ).order_by('-date', '-created_at')

    return render(request, 'accounts/adviser_attendance.html', {
        'attendance_records': attendance_records
    })


@login_required
def review_attendance(request, attendance_id):

    if request.user.role != 'ADVISER':
        return redirect('dashboard')

    if request.method == 'POST':

        attendance = get_object_or_404(
            Attendance,
            id=attendance_id
        )

        action = request.POST.get('action')

        if (
            action in ['APPROVED', 'REJECTED']
            and attendance.clock_in
            and attendance.clock_out
        ):
            attendance.status = action
            attendance.approved_by = request.user
            attendance.save()

    return redirect('adviser_attendance')


# AJAX SEARCH AND RISK STATUS FILTER
@login_required
def search_students(request):

    if request.user.role != 'ADVISER':
        return JsonResponse(
            {'error': 'Unauthorized access'},
            status=403
        )

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'ALL')

    students = CustomUser.objects.filter(
        role='STUDENT',
        username__icontains=search_query
    ).order_by('username')[:50]

    student_data = []

    required_hours = settings.OJT_REQUIRED_HOURS

    for student in students:

        attendance_records = Attendance.objects.filter(
            student=student,
            status='APPROVED',
            clock_in__isnull=False,
            clock_out__isnull=False
        )

        total_seconds = 0

        for record in attendance_records:
            duration = record.clock_out - record.clock_in

            if duration.total_seconds() > 0:
                total_seconds += duration.total_seconds()

        approved_hours = round(total_seconds / 3600, 2)

        completion_percentage = round(
            min((approved_hours / required_hours) * 100, 100),
            2
        ) if required_hours > 0 else 0

        if completion_percentage >= 100:
            risk_status = 'Completed'
        elif completion_percentage >= 75:
            risk_status = 'On Track'
        elif completion_percentage >= 40:
            risk_status = 'Needs Attention'
        else:
            risk_status = 'At Risk'

        if status_filter == 'COMPLETED' and risk_status != 'Completed':
            continue
        elif status_filter == 'ON_TRACK' and risk_status != 'On Track':
            continue
        elif status_filter == 'NEEDS_ATTENTION' and risk_status != 'Needs Attention':
            continue
        elif status_filter == 'AT_RISK' and risk_status != 'At Risk':
            continue

        student_data.append({
            'username': student.username,
            'approved_hours': approved_hours,
            'completion_percentage': completion_percentage,
            'risk_status': risk_status
        })

    return JsonResponse({
        'students': student_data
    })


# AJAX STUDENT PROGRESS CHART API
@login_required
def student_progress_data(request):

    if request.user.role != 'ADVISER':
        return JsonResponse(
            {'error': 'Unauthorized access'},
            status=403
        )

    students = CustomUser.objects.filter(
        role='STUDENT'
    ).order_by('username')

    required_hours = settings.OJT_REQUIRED_HOURS

    student_names = []
    approved_hours_list = []

    for student in students:

        attendance_records = Attendance.objects.filter(
            student=student,
            status='APPROVED',
            clock_in__isnull=False,
            clock_out__isnull=False
        )

        total_seconds = 0

        for record in attendance_records:
            duration = record.clock_out - record.clock_in

            if duration.total_seconds() > 0:
                total_seconds += duration.total_seconds()

        approved_hours = round(total_seconds / 3600, 2)

        student_names.append(student.username)
        approved_hours_list.append(approved_hours)

    return JsonResponse({
        'student_names': student_names,
        'approved_hours': approved_hours_list,
        'required_hours': required_hours
    })


# AJAX ATTENDANCE SEARCH AND STATUS FILTER
@login_required
def search_attendance(request):

    if request.user.role != 'ADVISER':
        return JsonResponse(
            {'error': 'Unauthorized access'},
            status=403
        )

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'ALL')

    attendance_records = Attendance.objects.select_related(
        'student'
    ).filter(
        student__username__icontains=search_query
    ).order_by('-date', '-created_at')

    if status_filter in ['PENDING', 'APPROVED', 'REJECTED']:
        attendance_records = attendance_records.filter(
            status=status_filter
        )

    attendance_records = attendance_records[:100]

    records_data = []

    csrf_token = get_token(request)

    for record in attendance_records:

        clock_in = (
            timezone.localtime(record.clock_in).strftime('%I:%M %p').lstrip('0')
            if record.clock_in else None
        )

        clock_out = (
            timezone.localtime(record.clock_out).strftime('%I:%M %p').lstrip('0')
            if record.clock_out else None
        )

        records_data.append({
            'student': record.student.username,
            'date': record.date.strftime('%b %d, %Y'),
            'clock_in': clock_in,
            'clock_out': clock_out,
            'status': record.status,
            'can_review': bool(
                record.status == 'PENDING'
                and record.clock_in
                and record.clock_out
            ),
            'review_url': reverse(
                'review_attendance',
                args=[record.id]
            ),
            'csrf_token': csrf_token
        })

    return JsonResponse({
        'records': records_data
    })