import pandas as pd
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from seating.models import BTStudentInfo
from .models import BTFacultyInfo, RoomInfo


def faculty_dept_name(dept_value):
    return {
        1: 'CSE',
        2: 'ISE',
        3: 'ECE',
        4: 'Mech',
        5: 'Civil',
        6: 'EEE',
    }.get(dept_value, f'Dept {dept_value}')


class AdminDashboardSummaryTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username='test-admin',
            password='safe-test-password',
            is_staff=True,
        )
        self.client.force_login(self.admin)

    def test_admin_dashboard_contains_room_and_branch_summary(self):
        RoomInfo.objects.create(room_number='A-101', floor_number=1, is_available=True)
        RoomInfo.objects.create(room_number='A-102', floor_number=1, is_available=False)

        BTFacultyInfo.objects.create(
            FacultyId=101,
            Name='Alice',
            Phone='111',
            Email='alice@example.com',
            Dept=1,
            Working=True,
            WorkingHours=2,
        )
        BTFacultyInfo.objects.create(
            FacultyId=102,
            Name='Bob',
            Phone='222',
            Email='bob@example.com',
            Dept=2,
            Working=True,
            WorkingHours=3,
        )

        BTStudentInfo.objects.create(
            RegNo=1001,
            RollNo=1,
            Name='Tom',
            Regulation=2020.0,
            Dept=1,
            AdmissionYear=2020,
            Gender='M',
            Category='General',
            GuardinaName='Parent',
            Phone='999',
            Email='tom@example.com',
            Address1='Road 1',
            Address2='Address 2',
            Cycle=10,
        )
        BTStudentInfo.objects.create(
            RegNo=1002,
            RollNo=2,
            Name='Jerry',
            Regulation=2020.0,
            Dept=1,
            AdmissionYear=2020,
            Gender='M',
            Category='General',
            GuardinaName='Parent',
            Phone='998',
            Email='jerry@example.com',
            Address1='Road 2',
            Address2='Address 3',
            Cycle=9,
        )

        response = self.client.get(reverse('admindash'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('total_rooms', response.context)
        self.assertIn('available_rooms', response.context)
        self.assertIn('faculty_count', response.context)
        self.assertIn('student_by_branch', response.context)
        self.assertEqual(response.context['total_rooms'], 2)
        self.assertEqual(response.context['available_rooms'], 1)
        self.assertEqual(response.context['faculty_count'], 2)
        self.assertIn(1, [item['Dept'] for item in response.context['student_by_branch']])

    def test_room_data_form_creates_room_record(self):
        response = self.client.post(reverse('rooms_data'), {
            'room_number': 'A-205',
            'floor_number': 2,
            'seats': 35,
            'is_available': 'on',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(RoomInfo.objects.filter(room_number='A-205').exists())
        self.assertTrue(RoomInfo.objects.get(room_number='A-205').is_available)
        self.assertEqual(RoomInfo.objects.get(room_number='A-205').seats, 35)

    def test_room_data_rejects_more_than_35_seats(self):
        response = self.client.post(reverse('rooms_data'), {
            'room_number': 'A-206',
            'floor_number': 2,
            'seats': 36,
            'is_available': 'on',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'between 1 and 35 seats')
        self.assertFalse(RoomInfo.objects.filter(room_number='A-206').exists())

    def test_faculty_export_uses_branch_names(self):
        BTFacultyInfo.objects.create(
            FacultyId=201,
            Name='Alice',
            Phone='999',
            Email='alice@example.com',
            Dept=1,
            Working=True,
            WorkingHours=5,
        )

        response = self.client.get(reverse('export_faculty'))

        self.assertEqual(response.status_code, 200)
        excel_stream = response.content
        df = pd.read_excel(__import__('io').BytesIO(excel_stream), engine='openpyxl')
        self.assertIn('CSE', df['Dept'].astype(str).tolist())

    def test_student_export_splits_by_department_sheet(self):
        BTStudentInfo.objects.create(
            RegNo=2001,
            RollNo=10,
            Name='Student CSE',
            Regulation=2020.0,
            Dept=1,
            AdmissionYear=2020,
            Gender='F',
            Category='General',
            GuardinaName='Parent',
            Phone='111',
            Email='cse@example.com',
            Address1='A',
            Address2='B',
            Cycle=10,
        )
        BTStudentInfo.objects.create(
            RegNo=2002,
            RollNo=11,
            Name='Student ISE',
            Regulation=2020.0,
            Dept=2,
            AdmissionYear=2020,
            Gender='F',
            Category='General',
            GuardinaName='Parent',
            Phone='112',
            Email='ise@example.com',
            Address1='C',
            Address2='D',
            Cycle=9,
        )

        response = self.client.get(reverse('export_students'))

        self.assertEqual(response.status_code, 200)
        with pd.ExcelFile(__import__('io').BytesIO(response.content), engine='openpyxl') as excel_file:
            sheet_names = excel_file.sheet_names
            self.assertIn('CSE', sheet_names)
            self.assertIn('ISE', sheet_names)

    def test_student_export_keeps_only_required_columns(self):
        BTStudentInfo.objects.create(
            RegNo=3001,
            RollNo=101,
            Name='Student Batch A',
            Regulation=2020.0,
            Dept=1,
            AdmissionYear=2021,
            Gender='M',
            Category='General',
            GuardinaName='Parent',
            Phone='5550001111',
            Email='batcha@example.com',
            Address1='A',
            Address2='B',
            Cycle=10,
        )
        BTStudentInfo.objects.create(
            RegNo=3002,
            RollNo=102,
            Name='Student Batch B',
            Regulation=2020.0,
            Dept=1,
            AdmissionYear=2024,
            Gender='F',
            Category='General',
            GuardinaName='Parent',
            Phone='5550002222',
            Email='batchb@example.com',
            Address1='C',
            Address2='D',
            Cycle=9,
        )

        response = self.client.get(reverse('export_students'))

        self.assertEqual(response.status_code, 200)
        with pd.ExcelFile(__import__('io').BytesIO(response.content), engine='openpyxl') as excel_file:
            with pd.ExcelFile(__import__('io').BytesIO(response.content), engine='openpyxl') as workbook:
                df = pd.read_excel(workbook, sheet_name='CSE')

        self.assertEqual(list(df.columns), ['RegNo', 'RollNo', 'Name', 'Dept', 'Phone', 'Email'])
        self.assertNotIn('AdmissionYear', df.columns)
        self.assertNotIn('Regulation', df.columns)
        self.assertNotIn('Gender', df.columns)


class InvigilatorSchedulingTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user(
            username='scheduler-admin',
            password='safe-test-password',
            is_staff=True,
        )
        self.client.force_login(admin)
        self.faculty = [
            BTFacultyInfo.objects.create(
                FacultyId=501 + index,
                Name=f'Faculty {index + 1}',
                Phone='111',
                Email=f'faculty{index + 1}@example.com',
                Dept=1,
                Working=True,
                WorkingHours=index,
            )
            for index in range(3)
        ]
        self.rooms = [
            RoomInfo.objects.create(room_number=f'A-10{index}', floor_number=1, seats=30)
            for index in (1, 2)
        ]
        RoomInfo.objects.create(room_number='A-103', floor_number=1, seats=30, is_available=False)

    def test_schedule_uses_selected_rooms_and_balances_without_conflicts(self):
        response = self.client.post(reverse('facsch'), {
            'exam_name': 'Midterm Examination',
            'start_date': '2026-10-12',
            'days': '2',
            'sessions': '2',
            'hours': '3',
            'faculty': [str(member.pk) for member in self.faculty[:2]],
            'rooms': [room.room_number for room in self.rooms],
            'action': 'generate',
        })

        self.assertEqual(response.status_code, 200)
        schedule = response.context['schedule']
        self.assertEqual(len(schedule), 8)
        self.assertEqual({row['room_number'] for row in schedule}, {'A-101', 'A-102'})
        self.assertEqual({row['faculty_name'] for row in schedule}, {'Faculty 1', 'Faculty 2'})
        for day_number in (1, 2):
            for session_name in ('Session 1', 'Session 2'):
                session = [
                    row for row in schedule
                    if row['day_number'] == day_number and row['session_name'] == session_name
                ]
                self.assertEqual(len({row['faculty_id'] for row in session}), 2)
        self.assertEqual([member.WorkingHours for member in self.faculty], [0, 1, 2])

    def test_schedule_requires_enough_faculty_for_selected_rooms(self):
        response = self.client.post(reverse('facsch'), {
            'exam_name': 'Midterm Examination',
            'start_date': '2026-10-12',
            'days': '1',
            'sessions': '1',
            'hours': '3',
            'faculty': [str(self.faculty[0].pk)],
            'rooms': [room.room_number for room in self.rooms],
            'action': 'generate',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least one faculty member per room')
        self.assertEqual(response.context['schedule'], [])

    def test_schedule_download_returns_excel(self):
        response = self.client.post(reverse('facsch'), {
            'exam_name': 'Midterm Examination',
            'start_date': '2026-10-12',
            'days': '1',
            'sessions': '1',
            'hours': '3',
            'faculty': [str(member.pk) for member in self.faculty[:2]],
            'rooms': [room.room_number for room in self.rooms],
            'action': 'download',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertIn('attachment; filename="invigilator_schedule.xlsx"', response['Content-Disposition'])


class AdminAuthenticationTests(TestCase):
    def test_admin_routes_redirect_anonymous_users_to_admin_login(self):
        protected_paths = [
            reverse('admindash'),
            reverse('rooms_data'),
            reverse('export_faculty'),
            reverse('export_students'),
            reverse('facsch'),
            '/sch/input/',
            '/input',
            reverse('home'),
            reverse('bulk_student_qr'),
            reverse('send_all_student_notifications', kwargs={'notification_type': 'details'}),
            reverse('send_all_student_phone_notifications', kwargs={'channel': 'sms'}),
            reverse('send_seating_details', kwargs={'assignment_id': 1, 'channel': 'email'}),
        ]

        for path in protected_paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(reverse('adminlogin')))

    def test_admin_login_accepts_staff_user_and_returns_to_requested_page(self):
        admin = get_user_model().objects.create_user(
            username='staff-admin',
            password='safe-test-password',
            is_staff=True,
        )

        response = self.client.post(reverse('adminlogin'), {
            'username': admin.username,
            'password': 'safe-test-password',
            'next': reverse('rooms_data'),
        })

        self.assertRedirects(response, reverse('rooms_data'))
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_non_staff_user_cannot_log_in_to_admin(self):
        user = get_user_model().objects.create_user(
            username='regular-user',
            password='safe-test-password',
        )

        response = self.client.post(reverse('adminlogin'), {
            'username': user.username,
            'password': 'safe-test-password',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'not authorized for administration')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_authenticated_non_staff_user_cannot_open_admin_dashboard(self):
        user = get_user_model().objects.create_user(
            username='regular-staff-user',
            password='safe-test-password',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('admindash'))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith(reverse('adminlogin')))

    def test_staff_logout_requires_post_and_clears_session(self):
        admin = get_user_model().objects.create_user(
            username='logout-admin',
            password='safe-test-password',
            is_staff=True,
        )
        self.client.force_login(admin)

        get_response = self.client.get(reverse('adminlogout'))
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(reverse('adminlogout'))
        self.assertRedirects(post_response, reverse('adminlogin'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_ignores_external_next_redirect(self):
        admin = get_user_model().objects.create_user(
            username='redirect-admin',
            password='safe-test-password',
            is_staff=True,
        )

        response = self.client.post(reverse('adminlogin'), {
            'username': admin.username,
            'password': 'safe-test-password',
            'next': 'https://example.invalid/',
        })

        self.assertRedirects(response, reverse('admindash'))
