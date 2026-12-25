import math

from django.shortcuts import render
# Create your views here.
from django.shortcuts import redirect
import pandas as pd
from django.http import HttpResponse
from django.db.models import Count, Sum
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from .models import *
from django.contrib.auth import authenticate, login, logout
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from datetime import date, timedelta
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows

from seating.models import BTStudentInfo, StudentSeatingAssignment
from seating.qr_generator import generate_qr_image, generate_qr_payload

DEPARTMENT_NAMES = {
    1: 'CSE',
    2: 'ISE',
    3: 'ECE',
    4: 'Mech',
    5: 'Civil',
    6: 'EEE',
}


def build_faculty_schedule(faculty, rooms, days, sessions, hours, exam_name, start_date):
    workload = {member.pk: max(0, member.WorkingHours) for member in faculty}
    schedule = []

    for day_index in range(days):
        exam_date = start_date + timedelta(days=day_index)
        for session_number in range(1, sessions + 1):
            assigned_faculty = set()
            for room in rooms:
                available_faculty = sorted(
                    (member for member in faculty if member.pk not in assigned_faculty),
                    key=lambda member: (workload[member.pk], member.FacultyId),
                )
                member = available_faculty[0]
                assigned_faculty.add(member.pk)
                workload[member.pk] += hours
                schedule.append({
                    'exam_name': exam_name,
                    'day_number': day_index + 1,
                    'exam_date': exam_date,
                    'session_name': f'Session {session_number}',
                    'room_number': room.room_number,
                    'faculty_name': member.Name,
                    'faculty_id': member.FacultyId,
                })

    return schedule

# Create your views here.

@staff_member_required(login_url='adminlogin')
def input(request):
    if request.method == 'POST':
        xcel_file = request.FILES.get('faculty')
        if not xcel_file:
            return render(request, 'faculty.html', {
                'error': 'Please select an Excel file to upload.'
            })

        filename = xcel_file.name.lower()
        if not (filename.endswith('.xlsx') or filename.endswith('.xls')):
            return render(request, 'faculty.html', {
                'error': 'Invalid file type. Please upload an Excel file with .xlsx or .xls extension.'
            })

        try:
            fac_file = pd.read_excel(xcel_file, engine='openpyxl')
        except ValueError as exc:
            return render(request, 'faculty.html', {
                'error': f'Unable to read Excel file: {exc}'
            })

        # Check required columns
        required_columns = ['FacultyId', 'Name', 'dept', 'Phone', 'Email', 'Working', 'WorkingHours']
        missing_columns = [col for col in required_columns if col not in fac_file.columns]
        if missing_columns:
            return render(request, 'faculty.html', {
                'error': f'Missing required columns: {", ".join(missing_columns)}'
            })

        imported_count = 0
        skipped_count = 0

        for _, row in fac_file.iterrows():
            try:
                # Check if faculty already exists
                if BTFacultyInfo.objects.filter(FacultyId=row['FacultyId']).exists():
                    skipped_count += 1
                    continue

                faculty_instance = BTFacultyInfo(
                    FacultyId=row['FacultyId'],
                    Name=row['Name'],
                    Dept=row['dept'],
                    Phone=str(row['Phone']),
                    Email=row['Email'],
                    Working=bool(row['Working']),
                    WorkingHours=int(row['WorkingHours'])
                )
                faculty_instance.save()
                imported_count += 1

            except Exception as e:
                return render(request, 'faculty.html', {
                    'error': f'Error importing faculty with ID {row["FacultyId"]}: {e}'
                })

        success_message = f'Successfully imported {imported_count} faculty members.'
        if skipped_count > 0:
            success_message += f' Skipped {skipped_count} existing records.'

        return render(request, 'faculty.html', {
            'success': success_message
        })

    return render(request, 'faculty.html')

@staff_member_required(login_url='adminlogin')
def facsch(request):
    available_faculty = list(
        BTFacultyInfo.objects.filter(Working=True).order_by('WorkingHours', 'Name', 'FacultyId')
    )
    available_rooms = list(
        RoomInfo.objects.filter(is_available=True).order_by('floor_number', 'room_number')
    )
    selected_faculty_ids = []
    selected_room_numbers = []
    schedule = []
    error = None
    form_values = {
        'exam_name': 'End Semester Examination',
        'start_date': date.today().isoformat(),
        'days': '3',
        'sessions': '2',
        'hours': '3',
    }

    if request.method == 'POST':
        selected_faculty_ids = list(dict.fromkeys(request.POST.getlist('faculty')))
        selected_room_numbers = list(dict.fromkeys(request.POST.getlist('rooms')))
        form_values = {
            'exam_name': request.POST.get('exam_name', '').strip() or 'End Semester Examination',
            'start_date': request.POST.get('start_date', '').strip(),
            'days': request.POST.get('days', '').strip(),
            'sessions': request.POST.get('sessions', '').strip(),
            'hours': request.POST.get('hours', '').strip(),
        }
        selected_faculty = [
            member for member in available_faculty if str(member.pk) in selected_faculty_ids
        ]
        selected_rooms = [
            room for room in available_rooms if room.room_number in selected_room_numbers
        ]

        try:
            days = int(form_values['days'])
            sessions = int(form_values['sessions'])
            hours = int(form_values['hours'])
            start_date = date.fromisoformat(form_values['start_date'])
            if not (1 <= days <= 60 and 1 <= sessions <= 4 and 1 <= hours <= 12):
                raise ValueError
        except (TypeError, ValueError):
            error = 'Enter a valid start date, 1-60 exam days, 1-4 sessions per day, and 1-12 hours per session.'
        else:
            if not selected_rooms:
                error = 'Select at least one available room.'
            elif not selected_faculty:
                error = 'Select at least one available faculty member.'
            elif len(selected_faculty) < len(selected_rooms):
                error = 'Select at least one faculty member per room to avoid double-booking.'
            else:
                schedule = build_faculty_schedule(
                    selected_faculty,
                    selected_rooms,
                    days,
                    sessions,
                    hours,
                    form_values['exam_name'],
                    start_date,
                )
                if request.POST.get('action') == 'download':
                    workbook = Workbook()
                    worksheet = workbook.active
                    worksheet.title = 'Invigilation'
                    worksheet.append([
                        'Exam', 'Day', 'Date', 'Session', 'Room', 'Faculty', 'Faculty ID',
                    ])
                    for assignment in schedule:
                        worksheet.append([
                            assignment['exam_name'],
                            assignment['day_number'],
                            assignment['exam_date'].isoformat(),
                            assignment['session_name'],
                            assignment['room_number'],
                            assignment['faculty_name'],
                            assignment['faculty_id'],
                        ])
                    response = HttpResponse(
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="invigilator_schedule.xlsx"'
                    workbook.save(response)
                    return response

    context = {
        'faculty_options': [
            {'member': member, 'selected': str(member.pk) in selected_faculty_ids}
            for member in available_faculty
        ],
        'room_options': [
            {'room': room, 'selected': room.room_number in selected_room_numbers}
            for room in available_rooms
        ],
        'selected_faculty_count': len(selected_faculty_ids),
        'selected_room_count': len(selected_room_numbers),
        'schedule': schedule,
        'error': error,
        **form_values,
    }
    return render(request, 'facsch.html', context)


@never_cache
def faclogin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        if BTFacultyInfo.objects.filter(FacultyId = username).exists():
            obj = BTFacultyInfo.objects.get(FacultyId = username)
            if password == username + obj.Name[-4:]:
                return render(request, 'facdash.html')
            else:
                return HttpResponse("userid or password are incorrect")
        else:
            return HttpResponse("userid or password are incorrect in first loop")
        
    else:
        return render(request, 'faclogin.html')


def facdash(request):
    if request.method == 'POST':
        rollno = request.POST.get('rollno')
        malmethod = request.POST.get('malmethod')
        desc = request.POST.get('description')
        if MalComplaints.objects.filter(RollNo = rollno).exists():
            return HttpResponse("Ticket with this roll number already registered")
        mal_instance = MalComplaints(
                RollNo = rollno,
                MalMethod = malmethod,
                Description = desc
        )
        mal_instance.save()
        return render(request, 'ticketsucc.html')

    else:
        if request.META.get('HTTP_REFERER', '').endswith('/sch/facdash/'):
            return render(request, 'facdash.html')
        return render(request, 'faclogin.html')

def adminlogin(request):
    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admindash')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_staff:
            login(request, user)
            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('admindash')

        return render(request, 'adminlogin.html', {
            'error': 'Invalid username or password, or this account is not authorized for administration.',
            'next': next_url,
        })

    return render(request, 'adminlogin.html', {'next': next_url})


@require_POST
def adminlogout(request):
    logout(request)
    return redirect('adminlogin')


@staff_member_required(login_url='adminlogin')
def rooms_data(request):
    if request.method == 'POST':
        room_number = request.POST.get('room_number', '').strip()
        floor_number = request.POST.get('floor_number', '').strip()
        seats = request.POST.get('seats', '').strip()
        is_available = request.POST.get('is_available') == 'on'

        if not room_number:
            return render(request, 'rooms_data.html', {'error': 'Room number is required.'})

        try:
            floor_number = int(floor_number)
            seats = int(seats)
        except (TypeError, ValueError):
            return render(request, 'rooms_data.html', {'error': 'Floor number and seats must be valid integers.'})

        if seats < 1 or seats > 35:
            return render(request, 'rooms_data.html', {'error': 'Each room must have between 1 and 35 seats.'})

        RoomInfo.objects.update_or_create(
            room_number=room_number,
            defaults={'floor_number': floor_number, 'seats': seats, 'is_available': is_available},
        )
        return render(request, 'rooms_data.html', {'success': f'Room {room_number} saved successfully with {seats} seats.'})

    return render(request, 'rooms_data.html')


def format_seating_message(assignment):
    student = assignment.student
    department_name = DEPARTMENT_NAMES.get(student.Dept, f'Dept {student.Dept}')
    return (
        f"Student Name: {student.Name}\n"
        f"USN/Roll Number: {student.RollNo}\n"
        f"Department: {department_name}\n"
        f"Exam Name: {assignment.exam_name}\n"
        f"Exam Date: {assignment.exam_date}\n"
        f"Exam Time: {assignment.exam_time}\n"
        f"Room Number: {assignment.room_number}\n"
        f"Block/Building: {assignment.room_number.split('-')[0] if '-' in assignment.room_number else 'Main Block'}\n"
        f"Row Number: {assignment.row_number}\n"
        f"Seat Number: {assignment.seat_number}"
    )


def generate_qr_for_assignment(assignment):
    payload = generate_qr_payload(
        student_name=assignment.student.Name,
        roll_no=assignment.student.RollNo,
        reg_no=assignment.student.RegNo,
        dept=DEPARTMENT_NAMES.get(assignment.student.Dept, f'Dept {assignment.student.Dept}'),
        room_no=assignment.room_number,
        seat_no=assignment.seat_number,
        cycle=str(assignment.student.Cycle) if assignment.student.Cycle else 'N/A',
        section=assignment.row_number,
        exam_date=str(assignment.exam_date),
    )
    return generate_qr_image(payload)


def send_assignment_notification(assignment, channel='all'):
    student = assignment.student
    qr_image = generate_qr_for_assignment(assignment)
    sent = False

    if channel in ('email', 'all') and student.Email:
        subject = f"Exam Seating Arrangement - {assignment.exam_name}"
        body = format_seating_message(assignment)
        email = EmailMultiAlternatives(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [student.Email],
        )
        email.attach('student_seating_qr.png', qr_image, 'image/png')
        try:
            email.send(fail_silently=False)
            sent = True
        except Exception:
            sent = False

    if channel in ('phone', 'all') and student.Phone:
        sms_message = format_seating_message(assignment)
        print(f"SMS to {student.Phone}:\n{sms_message}\nQR generated: {len(qr_image)} bytes")
        sent = True

    assignment.delivery_status = 'Sent' if sent else 'Failed'
    assignment.notification_channel = channel
    assignment.last_sent_at = timezone.now()
    assignment.save()
    return assignment.delivery_status


def generate_department_seating(selected_departments, exam_name='End Semester Examination', exam_date=None, exam_time='09:30 AM'):
    department_ids = [int(dept) for dept in selected_departments if str(dept).isdigit()]
    if not department_ids:
        return []

    department_ids = list(dict.fromkeys(department_ids))
    room_entries = list(RoomInfo.objects.filter(is_available=True).order_by('floor_number', 'room_number'))
    if not room_entries:
        return []

    students_by_dept = {
        dept_id: list(BTStudentInfo.objects.filter(Dept=dept_id).order_by('RollNo'))
        for dept_id in department_ids
    }

    ordered_students = []
    while any(students_by_dept.get(dept_id) for dept_id in department_ids):
        for dept_id in department_ids:
            dept_students = students_by_dept.get(dept_id, [])
            if dept_students:
                ordered_students.append(dept_students.pop(0))

    total_capacity = sum(room.seats for room in room_entries)
    assigned_students = ordered_students[:total_capacity]

    StudentSeatingAssignment.objects.filter(student__Dept__in=department_ids).delete()

    seat_layout = []
    for room in room_entries:
        seat_count = room.seats
        rows_needed = max(1, math.ceil(seat_count / 6))
        cols_per_row = max(1, math.ceil(seat_count / rows_needed))
        for row_index in range(1, rows_needed + 1):
            for col_index in range(1, cols_per_row + 1):
                if len(seat_layout) >= seat_count:
                    break
                seat_layout.append({
                    'room_number': room.room_number,
                    'row_number': f'R{row_index}',
                    'column_number': col_index,
                    'seat_number': f'{row_index}-{col_index}',
                })
            if len(seat_layout) >= seat_count:
                break

    assignments = []
    for idx, student in enumerate(assigned_students):
        seat = seat_layout[idx] if idx < len(seat_layout) else None
        if not seat:
            break
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number=seat['room_number'],
            row_number=seat['row_number'],
            column_number=seat['column_number'],
            seat_number=seat['seat_number'],
            exam_name=exam_name,
            exam_date=exam_date or timezone.now().date(),
            exam_time=exam_time,
            delivery_status='Pending',
            notification_channel='Pending',
        )
        assignments.append(assignment)

    return assignments


@staff_member_required(login_url='adminlogin')
def admindash(request):
    selected_department_ids = []
    if request.method == 'POST':
        action = request.POST.get('action')
        selected_department_ids = [int(value) for value in request.POST.getlist('departments') if str(value).isdigit()]

        if action == 'ticket_delete':
            tktid = request.POST.get('ticketid')
            tkt = MalComplaints.objects.get(RollNo=tktid)
            tkt.delete()
        elif action in {'send_email', 'send_phone', 'send_all'}:
            channel = 'email' if action == 'send_email' else 'phone' if action == 'send_phone' else 'all'
            assignments = StudentSeatingAssignment.objects.all().order_by('room_number', 'row_number', 'column_number')
            if selected_department_ids:
                assignments = assignments.filter(student__Dept__in=selected_department_ids)
            for assignment in assignments:
                send_assignment_notification(assignment, channel)
        elif action == 'resend_student':
            assignment_id = request.POST.get('assignment_id')
            if assignment_id:
                assignment = StudentSeatingAssignment.objects.filter(id=assignment_id).first()
                if assignment:
                    send_assignment_notification(assignment, 'all')

    if not selected_department_ids:
        selected_department_ids = list(StudentSeatingAssignment.objects.values_list('student__Dept', flat=True).distinct())

    tiks = list(MalComplaints.objects.all())
    records_list = []
    for record in tiks:
        record_dict = {
            'RollNo': record.RollNo,
            'MalMethod': record.MalMethod,
            'Description': record.Description,
        }
        records_list.append(record_dict)

    total_rooms = RoomInfo.objects.count()
    available_rooms = RoomInfo.objects.filter(is_available=True).count()
    faculty_count = BTFacultyInfo.objects.count()
    max_seats_per_room = 35
    room_by_floor = list(
        RoomInfo.objects.values('floor_number')
        .annotate(room_count=Count('id'), total_seats=Sum('seats'))
        .order_by('floor_number')
    )
    student_by_branch = []
    for branch in BTStudentInfo.objects.values('Dept').annotate(student_count=Count('id')).order_by('Dept'):
        dept_value = branch.get('Dept')
        student_by_branch.append({
            'Dept': dept_value,
            'branch_name': DEPARTMENT_NAMES.get(dept_value, f'Dept {dept_value}'),
            'student_count': branch.get('student_count', 0),
        })

    department_options = [
        {'id': dept_id, 'name': dept_name}
        for dept_id, dept_name in DEPARTMENT_NAMES.items()
    ]

    assignments = StudentSeatingAssignment.objects.select_related('student').order_by('room_number', 'row_number', 'column_number')
    if selected_department_ids:
        assignments = assignments.filter(student__Dept__in=selected_department_ids)

    context = {
        'tickets': records_list,
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'faculty_count': faculty_count,
        'max_seats_per_room': max_seats_per_room,
        'room_by_floor': room_by_floor,
        'student_by_branch': student_by_branch,
        'department_options': department_options,
        'selected_departments': selected_department_ids,
        'seating_assignments': assignments,
    }
    return render(request, 'admindash.html', context)

@staff_member_required(login_url='adminlogin')
def export_faculty_xlsx(request):
    faculty_data = list(BTFacultyInfo.objects.all().values('FacultyId', 'Name', 'Phone', 'Email', 'Dept', 'Working', 'WorkingHours'))
    for record in faculty_data:
        dept_value = record.get('Dept')
        record['Dept'] = DEPARTMENT_NAMES.get(dept_value, f'Dept {dept_value}')

    df = pd.DataFrame(faculty_data)

    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = 'attachment; filename="faculty_info.xlsx"'

    df.to_excel(response, index=False, engine='openpyxl')

    return response


@staff_member_required(login_url='adminlogin')
def export_students_xlsx(request):
    selected_dept = request.GET.get('dept', 'all')
    selected_dept = str(selected_dept).strip().lower()

    department_filter = []
    if selected_dept and selected_dept != 'all':
        dept_name_map = {name.lower(): value for value, name in DEPARTMENT_NAMES.items()}
        if selected_dept in dept_name_map:
            department_filter = [dept_name_map[selected_dept]]
        else:
            try:
                department_filter = [int(selected_dept)]
            except ValueError:
                department_filter = list(DEPARTMENT_NAMES.keys())
    else:
        department_filter = list(DEPARTMENT_NAMES.keys())

    workbook = Workbook()
    workbook.remove(workbook.active)

    student_columns = [
        'RegNo', 'RollNo', 'Name', 'Dept', 'Phone', 'Email'
    ]

    for dept_value in department_filter:
        dept_name = DEPARTMENT_NAMES.get(dept_value, f'Dept {dept_value}')
        worksheet = workbook.create_sheet(title=dept_name)
        student_data = list(
            BTStudentInfo.objects.filter(Dept=dept_value).values(*student_columns)
        )

        for record in student_data:
            record['Dept'] = dept_name

        if student_data:
            df = pd.DataFrame(student_data, columns=student_columns)
            df['Dept'] = df['Dept'].map(lambda value: DEPARTMENT_NAMES.get(value, value))
            for row in dataframe_to_rows(df, index=False, header=True):
                worksheet.append(row)
        else:
            worksheet.append(student_columns)

    if not workbook.sheetnames:
        default_sheet = workbook.create_sheet(title='No Data')
        default_sheet.append(student_columns)

    selected_label = 'all_departments' if selected_dept == 'all' else (
        DEPARTMENT_NAMES.get(int(selected_dept), selected_dept.title()) if selected_dept.isdigit() else selected_dept.title()
    )
    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = f'attachment; filename="student_{selected_label}.xlsx"'
    workbook.save(response)
    return response