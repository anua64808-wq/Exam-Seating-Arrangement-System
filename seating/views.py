import io
import smtplib
import zipfile
from datetime import date
from math import ceil

from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.contrib.admin.views.decorators import staff_member_required
import pandas as pd
import xlsxwriter as xlsxwriter
import openpyxl
from django.http import HttpResponse
from django.conf import settings
from django.core.mail import EmailMessage
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from .models import *
from django.db.models import Count, Q
from facsch.models import RoomInfo
from .qr_generator import generate_qr_image, generate_qr_payload

DEPARTMENT_NAMES = {
    1: 'CSE',
    2: 'ISE',
    3: 'ECE',
    4: 'Mech',
    5: 'Civil',
    6: 'EEE',
}


def get_selected_departments(raw_values):
    departments = []
    for value in raw_values:
        if not value:
            continue
        try:
            departments.append(int(value))
        except (TypeError, ValueError):
            continue
    return list(dict.fromkeys(departments))


def build_alternating_student_order(selected_departments):
    selected_departments = get_selected_departments(selected_departments)
    if not selected_departments:
        return []

    dept_students = {
        dept: list(BTStudentInfo.objects.filter(Dept=dept).order_by('RollNo'))
        for dept in selected_departments
    }

    ordered_students = []
    while any(dept_students.get(dept) for dept in selected_departments):
        for dept in selected_departments:
            students = dept_students.get(dept, [])
            if students:
                ordered_students.append(students.pop(0))
    return ordered_students


def build_room_seat_layout(room, room_capacity=None):
    seats = []
    seat_count = min(int(room.seats), room_capacity) if room_capacity is not None else int(room.seats)
    rows = max(1, (seat_count + 4) // 5)
    cols = max(1, (seat_count + rows - 1) // rows)

    for row_index in range(1, rows + 1):
        for col_index in range(1, cols + 1):
            if len(seats) >= seat_count:
                break
            seats.append({
                'row_number': f'R{row_index}',
                'column_number': col_index,
                'seat_number': f'{row_index}-{col_index}',
            })
        if len(seats) >= seat_count:
            break

    return seats


def generate_seating_assignment(selected_departments, room_numbers, exam_name='End Semester Examination', exam_date=None, exam_time='09:30', room_capacity=None, total_seats=None):
    selected_departments = get_selected_departments(selected_departments)
    if not selected_departments:
        return []

    if isinstance(room_numbers, str):
        room_numbers = [room_numbers]
    selected_room_numbers = list(dict.fromkeys(room_numbers or []))
    rooms = list(RoomInfo.objects.filter(
        room_number__in=selected_room_numbers,
        is_available=True,
    ).order_by('floor_number', 'room_number'))
    if not rooms:
        return []

    ordered_students = build_alternating_student_order(selected_departments)
    arrangement = []

    seat_layout = []
    for room in rooms:
        for seat in build_room_seat_layout(room, room_capacity):
            seat['room_number'] = room.room_number
            seat_layout.append(seat)

    if total_seats:
        seat_layout = seat_layout[:total_seats]
    if len(ordered_students) > len(seat_layout):
        raise ValueError(
            f'{len(ordered_students)} students require seats, but only {len(seat_layout)} '
            'seats are available. Select more rooms or increase capacity.'
        )

    for student, seat in zip(ordered_students, seat_layout):
        arrangement.append({
            'student_name': student.Name,
            'roll_no': student.RollNo,
            'department': DEPARTMENT_NAMES.get(student.Dept, f'Dept {student.Dept}'),
            'room_number': seat['room_number'],
            'row_number': seat['row_number'],
            'column_number': seat['column_number'],
            'seat_number': seat['seat_number'],
            'exam_name': exam_name,
            'exam_date': exam_date or date.today().isoformat(),
            'exam_time': exam_time,
        })

    return arrangement

# Create your views here.
def landing(request):
    """Display the application module dashboard."""
    context = {
        'total_students': BTStudentInfo.objects.count(),
        'total_subjects': BTSubjectInfo.objects.count(),
    }
    return render(request, 'portal.html', context)

@staff_member_required(login_url='adminlogin')
def input(request):
        if request.method == 'POST':
            print("entered post")
            xcel_file1 = request.FILES.get('students')
            xcel_file2 = request.FILES.get('subjects')
            if not xcel_file1 or not xcel_file2:
                return render(request, 'input.html', {
                    'error': 'Please upload both student and subject Excel files.'
                })
            stu_file = pd.read_excel(xcel_file1)
            sub_file = pd.read_excel(xcel_file2)
            print("Entering loop")
            for index, row in stu_file.iterrows():
                print("Entered loop")
                if BTStudentInfo.objects.filter(RegNo=row['RegNo']).exists():
                    print("not working")
                    pass
                else:
                    print("working")
                    student_instance = BTStudentInfo(
                        RegNo = row['RegNo'],
                        RollNo = row['RollNo'],
                        Name = row['Name'],
                        Regulation = row['Regulation'],
                        Dept = row['Dept'],
                        AdmissionYear = row['AdmissionYear'],
                        Gender = row['Gender'],
                        Category = row['Category'],
                        GuardinaName = row['GuardianName'],
                        Phone = row['Phone'],
                        Email = row['Email'],
                        Address1 = row['Address1'],
                        Address2 = row['Address2'],
                        Cycle = row['Cycle']
                    )
                    student_instance.save()

                    roll_instance = BTRollLists(
                        Cycle = row['Cycle'],
                        Section = row['Section'],
                        Student = student_instance
                    )
                    roll_instance.save()

            for index, row in sub_file.iterrows():
                if BTSubjectInfo.objects.filter(SubName = row['SubName']).exists():
                    print("not working")
                    pass
                else:
                    print("working")
                    subject_instance = BTSubjectInfo(
                        Year = row['Year'],
                        Sem = row['Sem'],
                        Regulation = row['Regulation'],
                        Mode = row['Mode'],
                        Dept = row['Dept'],
                        SubId = row['SubId'],
                        SubCode = row['SubCode'],
                        SubName = row['SubName'],
                        Credits = row['Credits'],
                        Type = row['Type'],
                        Category = row['Category']
                    )
                    subject_instance.save()

            return render(request, 'input.html')
        else:
            return render(request, 'input.html')
     
@staff_member_required(login_url='adminlogin')
def home(request):
    rooms = list(RoomInfo.objects.filter(is_available=True).order_by('floor_number', 'room_number'))
    selected_departments = []
    selected_room_numbers = [room.room_number for room in rooms]
    arrangement = []
    exam_name = 'End Semester Examination'
    exam_date = date.today().isoformat()
    exam_time = '09:30'
    room_count = len(rooms)
    room_capacity = max((room.seats for room in rooms), default=35)
    total_seats = sum(room.seats for room in rooms)
    search_query = request.GET.get('search', '').strip()

    if request.method == 'POST':
        selected_room_numbers = list(dict.fromkeys(request.POST.getlist('rooms')))
        selected_departments = get_selected_departments(request.POST.getlist('departments'))
        exam_name = request.POST.get('exam_name', exam_name)
        exam_date = request.POST.get('exam_date', exam_date)
        exam_time = request.POST.get('exam_time', exam_time)
        try:
            room_count = max(1, int(request.POST.get('room_count', len(selected_room_numbers))))
            room_capacity = max(1, int(request.POST.get('room_capacity', room_capacity)))
            total_seats = max(1, int(request.POST.get('total_seats', total_seats)))
        except (TypeError, ValueError):
            return render(request, 'home.html', {'rooms': rooms, 'error': 'Room and seat values must be valid numbers.'})
        selected_room_numbers = selected_room_numbers[:room_count]
        room_count = len(selected_room_numbers)

        if not selected_departments:
            error = 'Please select at least one department.'
        elif not selected_room_numbers:
            error = 'Please select at least one room.'
        else:
            error = None

        if error:
            return render(request, 'home.html', {
                'rooms': rooms, 'selected_departments': selected_departments, 'generated_seating': [],
                'exam_name': exam_name, 'exam_date': exam_date, 'exam_time': exam_time,
                'selected_room_numbers': selected_room_numbers, 'room_count': room_count,
                'room_capacity': room_capacity, 'total_seats': total_seats, 'error': error,
            })

        try:
            arrangement = generate_seating_assignment(
                selected_departments, selected_room_numbers, exam_name, exam_date,
                exam_time, room_capacity, total_seats,
            )
        except ValueError as exc:
            return render(request, 'home.html', {
                'rooms': rooms, 'selected_departments': selected_departments, 'generated_seating': [],
                'exam_name': exam_name, 'exam_date': exam_date, 'exam_time': exam_time,
                'selected_room_numbers': selected_room_numbers, 'room_count': room_count,
                'room_capacity': room_capacity, 'total_seats': total_seats, 'error': str(exc),
            })

        if request.POST.get('action') in {'generate', 'regenerate'}:
            with transaction.atomic():
                StudentSeatingAssignment.objects.filter(
                    exam_name=exam_name, exam_date=exam_date, exam_time=exam_time,
                    student__Dept__in=selected_departments,
                ).delete()
                for item in arrangement:
                    student = BTStudentInfo.objects.get(RollNo=item['roll_no'])
                    assignment = StudentSeatingAssignment.objects.create(
                        student=student,
                        department=student.Dept,
                        room_number=item['room_number'],
                        row_number=item['row_number'],
                        column_number=item['column_number'],
                        seat_number=item['seat_number'],
                        exam_name=exam_name,
                        exam_date=exam_date,
                        exam_time=exam_time,
                    )
                    item['assignment_id'] = assignment.id

        if request.POST.get('download') == '1':
            df = pd.DataFrame(arrangement)
            excel_buffer = io.BytesIO()
            df.to_excel(excel_buffer, index=False, engine='openpyxl')
            excel_buffer.seek(0)
            response = HttpResponse(excel_buffer.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="seating_arrangement.xlsx"'
            return response

    if search_query:
        assignments = StudentSeatingAssignment.objects.select_related('student').filter(
            Q(student__RollNo__icontains=search_query) | Q(student__Name__icontains=search_query)
        ).order_by('room_number', 'row_number', 'column_number')
        arrangement = [{
            'assignment_id': assignment.id,
            'student_name': assignment.student.Name,
            'roll_no': assignment.student.RollNo,
            'department': DEPARTMENT_NAMES.get(assignment.department, f'Dept {assignment.department}'),
            'room_number': assignment.room_number,
            'row_number': assignment.row_number,
            'seat_number': assignment.seat_number,
            'exam_date': assignment.exam_date,
            'exam_time': assignment.exam_time,
        } for assignment in assignments]

    total_students = len(build_alternating_student_order(selected_departments))
    return render(request, 'home.html', {
        'rooms': rooms,
        'selected_departments': selected_departments,
        'generated_seating': arrangement,
        'exam_name': exam_name,
        'exam_date': exam_date,
        'selected_room_numbers': selected_room_numbers,
        'exam_time': exam_time,
        'room_count': room_count,
        'room_capacity': room_capacity,
        'total_seats': total_seats,
        'total_students': total_students,
        'selected_department_names': [DEPARTMENT_NAMES.get(department, f'Dept {department}') for department in selected_departments],
        'rooms_required': ceil(total_students / max(1, room_capacity)),
        'search_query': search_query,
    })


def build_assignment_notification(request, assignment):
    department = DEPARTMENT_NAMES.get(assignment.department, f'Dept {assignment.department}')
    qr_payload = generate_qr_payload(
        student_name=assignment.student.Name,
        roll_no=assignment.student.RollNo,
        reg_no=assignment.student.RegNo,
        dept=department,
        room_no=assignment.room_number,
        seat_no=assignment.seat_number,
        cycle=str(assignment.student.Cycle) if assignment.student.Cycle else 'N/A',
        exam_date=str(assignment.exam_date),
    )
    qr_image = generate_qr_image(qr_payload)
    qr_url = request.build_absolute_uri(
        reverse('student_qr', kwargs={'roll_no': assignment.student.RollNo})
        + f'?room_no={assignment.room_number}&seat_no={assignment.seat_number}'
        + f'&exam_date={assignment.exam_date}'
    )
    message = (
        f'Name: {assignment.student.Name}\nUSN: {assignment.student.RollNo}\n'
        f'Department: {department}\nExam Date: {assignment.exam_date}\n'
        f'Exam Time: {assignment.exam_time}\nRoom Number: {assignment.room_number}\n'
        f'Seat/Bench Number: {assignment.seat_number}\nQR Code: {qr_url}'
    )
    return message, qr_image


def send_assignment_email(request, assignment, include_details=True):
    recipient = (assignment.student.Email or '').strip()
    if not recipient:
        raise ValueError('The student does not have an email address.')
    try:
        validate_email(recipient)
    except ValidationError as exc:
        raise ValueError('The student email address is invalid.') from exc

    sender = (settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER or '').strip()
    try:
        validate_email(sender)
    except ValidationError as exc:
        raise ValueError(
            'The sender email is not configured. Set DEFAULT_FROM_EMAIL in .env and restart the server.'
        ) from exc

    message, qr_image = build_assignment_notification(request, assignment)
    body = message if include_details else 'Your student seating QR code is attached.'
    subject = f'{assignment.exam_name} seating details' if include_details else f'{assignment.exam_name} seating QR code'
    email = EmailMessage(
        subject=subject,
        body=body,
        from_email=sender,
        to=[recipient],
    )
    email.attach(f'seating_qr_{assignment.student.RollNo}.png', qr_image, 'image/png')
    email.send(fail_silently=False)
    assignment.delivery_status = 'Sent'
    assignment.notification_channel = 'email'
    assignment.save(update_fields=['delivery_status', 'notification_channel'])


@staff_member_required(login_url='adminlogin')
def send_seating_details(request, assignment_id, channel):
    assignment = get_object_or_404(StudentSeatingAssignment.objects.select_related('student'), id=assignment_id)
    if channel == 'email':
        try:
            send_assignment_email(request, assignment)
        except smtplib.SMTPAuthenticationError:
            assignment.delivery_status = 'Failed'
            assignment.save(update_fields=['delivery_status'])
            return HttpResponse(
                'Email was not sent: Gmail rejected the SMTP credentials. '
                'Set EMAIL_HOST_USER and a valid Google App Password in .env, then restart the server.',
                status=502,
            )
        except smtplib.SMTPException:
            assignment.delivery_status = 'Failed'
            assignment.save(update_fields=['delivery_status'])
            return HttpResponse(
                'Email was not sent because the SMTP server rejected the request. Check the email settings in .env.',
                status=502,
            )
        except ValueError as exc:
            assignment.delivery_status = 'Failed'
            assignment.save(update_fields=['delivery_status'])
            return HttpResponse(f'Email was not sent: {exc}', status=400)
        return HttpResponse('Seating details and QR code sent by email.')

    if channel not in {'whatsapp', 'sms'}:
        return HttpResponse('Unsupported notification channel.', status=400)

    from urllib.parse import quote
    message, _ = build_assignment_notification(request, assignment)
    phone = ''.join(char for char in str(assignment.student.Phone) if char.isdigit())
    if not phone:
        assignment.delivery_status = 'Failed'
        assignment.save(update_fields=['delivery_status'])
        return HttpResponse('The student does not have a phone number.', status=400)

    assignment.notification_channel = channel
    assignment.delivery_status = 'Sent'
    assignment.save(update_fields=['notification_channel', 'delivery_status'])
    target = f'https://wa.me/{phone}?text={quote(message)}' if channel == 'whatsapp' else f'sms:{phone}?body={quote(message)}'
    response = HttpResponse('', status=302)
    response['Location'] = target
    return response


@staff_member_required(login_url='adminlogin')
def send_all_student_phone_notifications(request, channel):
    if request.method != 'POST':
        return HttpResponse('Bulk phone notifications require a POST request.', status=405)
    if channel not in {'whatsapp', 'sms'}:
        return HttpResponse('Unsupported notification channel.', status=400)

    assignment_ids = request.POST.getlist('assignment_ids')
    assignments = StudentSeatingAssignment.objects.select_related('student').filter(
        id__in=assignment_ids,
    ).order_by('room_number', 'row_number', 'column_number')
    phone_links = []
    failures = []

    from urllib.parse import quote
    for assignment in assignments:
        phone = ''.join(char for char in str(assignment.student.Phone) if char.isdigit())
        if not phone:
            failures.append(assignment.student.Name)
            continue
        message, _ = build_assignment_notification(request, assignment)
        target = (
            f'https://wa.me/{phone}?text={quote(message)}'
            if channel == 'whatsapp'
            else f'sms:{phone}?body={quote(message)}'
        )
        phone_links.append({
            'student_name': assignment.student.Name,
            'phone': phone,
            'target': target,
        })

    return render(request, 'student_phone_notifications.html', {
        'channel': channel,
        'phone_links': phone_links,
        'failures': failures,
    })


@staff_member_required(login_url='adminlogin')
def send_all_student_notifications(request, notification_type):
    if request.method != 'POST':
        return HttpResponse('Bulk notifications require a POST request.', status=405)

    assignment_ids = request.POST.getlist('assignment_ids')
    assignments = StudentSeatingAssignment.objects.select_related('student').filter(
        id__in=assignment_ids,
    ).order_by('room_number', 'row_number', 'column_number')
    sent_count = 0
    failed_count = 0
    first_failure = None

    for assignment in assignments:
        try:
            send_assignment_email(request, assignment, include_details=notification_type == 'details')
            sent_count += 1
        except Exception as exc:
            assignment.delivery_status = 'Failed'
            assignment.notification_channel = 'email'
            assignment.save(update_fields=['delivery_status', 'notification_channel'])
            failed_count += 1
            if first_failure is None and str(exc):
                first_failure = str(exc)

    label = 'seating details' if notification_type == 'details' else 'QR codes'
    failure_message = f' First failure: {first_failure}' if first_failure else ''
    return HttpResponse(
        f'{label.title()} sent to {sent_count} student(s). '
        f'{failed_count} delivery(ies) failed.{failure_message}'
    )


def student_qr(request, roll_no):
    student = get_object_or_404(BTStudentInfo, RollNo=roll_no)
    payload = generate_qr_payload(
        student_name=student.Name,
        roll_no=student.RollNo,
        reg_no=student.RegNo,
        dept=str(student.Dept),
        room_no=request.GET.get('room_no', 'A-101'),
        seat_no=request.GET.get('seat_no', 'A-01'),
        cycle=str(student.Cycle) if student.Cycle else 'N/A',
        section=request.GET.get('section', 'A'),
        exam_date=request.GET.get('exam_date', 'N/A'),
    )
    image_bytes = generate_qr_image(payload)
    return HttpResponse(image_bytes, content_type='image/png')


def student_seat_detail(request, roll_no):
    student = get_object_or_404(BTStudentInfo, RollNo=roll_no)
    context = {
        'student': student,
        'room_no': request.GET.get('room_no', 'A-101'),
        'seat_no': request.GET.get('seat_no', 'A-01'),
        'section': request.GET.get('section', 'A'),
        'exam_date': request.GET.get('exam_date', 'N/A'),
    }
    return render(request, 'student_seat_detail.html', context)


@staff_member_required(login_url='adminlogin')
def bulk_student_qr(request):
    if request.method == 'GET' and request.GET:
        room_no = request.GET.get('room_no', 'A-101')
        section = request.GET.get('section', 'A')
        exam_date = request.GET.get('exam_date', 'N/A')
        seat_prefix = request.GET.get('seat_prefix', 'A')

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
            students = BTStudentInfo.objects.all().order_by('RollNo')
            for student in students:
                seat_no = f"{seat_prefix}-{student.RollNo}"
                payload = generate_qr_payload(
                    student_name=student.Name,
                    roll_no=student.RollNo,
                    reg_no=student.RegNo,
                    dept=str(student.Dept),
                    room_no=room_no,
                    seat_no=seat_no,
                    cycle=str(student.Cycle) if student.Cycle else 'N/A',
                    section=section,
                    exam_date=exam_date,
                )
                image_bytes = generate_qr_image(payload)
                file_name = f"{student.RollNo}_{student.Name.replace(' ', '_')}.png"
                archive.writestr(file_name, image_bytes)

        response = HttpResponse(buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="student_qr_codes.zip"'
        return response

    return render(request, 'student_qr_bulk.html')
