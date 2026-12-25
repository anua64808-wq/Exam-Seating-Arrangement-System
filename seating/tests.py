import io
import json
import smtplib
import zipfile
from unittest.mock import patch

from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.core import mail
from django.contrib.auth import get_user_model

from seating.models import BTStudentInfo, StudentSeatingAssignment
from seating.qr_generator import generate_qr_image, generate_qr_payload


class SeatAllocationQRGeneratorTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user(
            username='seating-admin',
            password='safe-test-password',
            is_staff=True,
        )
        self.client.force_login(admin)

    def make_student(self):
        return BTStudentInfo.objects.create(
            RegNo=2023001,
            RollNo=41,
            Name='Asha Kumar',
            Regulation=2023.0,
            Dept=4,
            AdmissionYear=2023,
            Gender='F',
            Category='General',
            GuardinaName='Ramesh Kumar',
            Phone='9876543210',
            Email='asha@example.com',
            Address1='Street 1',
            Address2='City',
            Cycle=10,
        )

    def test_generate_qr_payload_contains_student_seat_details(self):
        payload = generate_qr_payload(
            student_name='Asha Kumar',
            roll_no=41,
            reg_no=2023001,
            dept='CSE',
            room_no='A-101',
            seat_no='A-12',
            cycle='PHYSICS',
            section='A',
            exam_date='2026-08-16',
        )

        data = json.loads(payload)

        self.assertEqual(data['student_name'], 'Asha Kumar')
        self.assertEqual(data['roll_no'], 41)
        self.assertEqual(data['room_no'], 'A-101')
        self.assertEqual(data['seat_no'], 'A-12')
        self.assertEqual(data['section'], 'A')
        self.assertEqual(data['exam_date'], '2026-08-16')

    def test_generate_qr_image_returns_png_bytes(self):
        image_bytes = generate_qr_image('student-seat-data')

        self.assertTrue(image_bytes.startswith(b'\x89PNG'))
        self.assertGreater(len(image_bytes), 200)

    def test_student_seat_detail_page_renders_qr_and_allocation(self):
        student = BTStudentInfo.objects.create(
            RegNo=2023001,
            RollNo=41,
            Name='Asha Kumar',
            Regulation=2023.0,
            Dept=4,
            AdmissionYear=2023,
            Gender='F',
            Category='General',
            GuardinaName='Ramesh Kumar',
            Phone='9876543210',
            Email='asha@example.com',
            Address1='Street 1',
            Address2='City',
            Cycle=10,
        )

        response = self.client.get(
            reverse('student_seat_detail', kwargs={'roll_no': student.RollNo})
            + '?room_no=A-101&seat_no=A-12&section=A&exam_date=2026-08-16'
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asha Kumar')
        self.assertContains(response, 'A-101')
        self.assertContains(response, 'A-12')
        self.assertContains(response, 'student-qr')

    def test_bulk_student_qr_zip_downloads_qrs(self):
        BTStudentInfo.objects.create(
            RegNo=2023001,
            RollNo=41,
            Name='Asha Kumar',
            Regulation=2023.0,
            Dept=4,
            AdmissionYear=2023,
            Gender='F',
            Category='General',
            GuardinaName='Ramesh Kumar',
            Phone='9876543210',
            Email='asha@example.com',
            Address1='Street 1',
            Address2='City',
            Cycle=10,
        )

        response = self.client.get(
            reverse('bulk_student_qr')
            + '?room_no=A-101&section=A&exam_date=2026-08-16&seat_prefix=A'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/zip')

        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertTrue(archive.namelist())
            self.assertIn('41_Asha_Kumar.png', archive.namelist())

    @override_settings(DEFAULT_FROM_EMAIL='sender@example.com')
    def test_email_seating_details_attaches_qr_code(self):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
            exam_date='2026-09-22',
            exam_time='09:30',
        )

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'email',
        }))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Asha Kumar', mail.outbox[0].body)
        self.assertIn('Room Number: A-101', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].attachments[0][0], 'seating_qr_41.png')
        self.assertEqual(mail.outbox[0].attachments[0][2], 'image/png')
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Sent')

    @override_settings(DEFAULT_FROM_EMAIL='sender@example.com')
    def test_bulk_notifications_send_details_and_qr_email(self):
        first_student = self.make_student()
        second_student = BTStudentInfo.objects.create(
            RegNo=2023002,
            RollNo=42,
            Name='Ravi Kumar',
            Regulation=2023.0,
            Dept=4,
            AdmissionYear=2023,
            Gender='M',
            Category='General',
            GuardinaName='Suresh Kumar',
            Phone='9876543211',
            Email='ravi@example.com',
            Address1='Street 2',
            Address2='City',
            Cycle=10,
        )
        assignments = [
            StudentSeatingAssignment.objects.create(
                student=student,
                department=student.Dept,
                room_number='A-101',
                seat_number=str(index + 1),
                exam_date='2026-09-22',
                exam_time='09:30',
            )
            for index, student in enumerate((first_student, second_student))
        ]

        response = self.client.post(
            reverse('send_all_student_notifications', kwargs={'notification_type': 'details'}),
            {'assignment_ids': [assignment.id for assignment in assignments]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Room Number: A-101', mail.outbox[0].body)

        mail.outbox = []
        response = self.client.post(
            reverse('send_all_student_notifications', kwargs={'notification_type': 'qr'}),
            {'assignment_ids': [assignment.id for assignment in assignments]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].subject, 'End Semester Examination seating QR code')
        self.assertNotIn('Room Number: A-101', mail.outbox[0].body)

    @patch('seating.views.send_assignment_email', side_effect=smtplib.SMTPAuthenticationError(535, b'Bad credentials'))
    def test_email_authentication_error_returns_helpful_response(self, send_email):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'email',
        }))

        self.assertEqual(response.status_code, 502)
        self.assertContains(response, 'Gmail rejected the SMTP credentials', status_code=502)
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Failed')

    def test_missing_student_email_returns_helpful_response(self):
        student = self.make_student()
        student.Email = ''
        student.save(update_fields=['Email'])
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'email',
        }))

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'does not have an email address', status_code=400)
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Failed')

    @override_settings(DEFAULT_FROM_EMAIL='')
    def test_missing_sender_email_returns_helpful_response(self):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'email',
        }))

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'sender email is not configured', status_code=400)
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Failed')

    @override_settings(DEFAULT_FROM_EMAIL='')
    def test_bulk_email_reports_sender_configuration_failure(self):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.post(
            reverse('send_all_student_notifications', kwargs={'notification_type': 'qr'}),
            {'assignment_ids': [assignment.id]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'sender email is not configured')
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Failed')

    def test_whatsapp_notification_contains_qr_link(self):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'whatsapp',
        }))

        self.assertEqual(response.status_code, 302)
        self.assertIn('QR%20Code%3A%20http', response['Location'])
        assignment.refresh_from_db()
        self.assertEqual(assignment.delivery_status, 'Sent')
        self.assertEqual(assignment.notification_channel, 'whatsapp')

    def test_phone_notification_requires_phone_number(self):
        student = self.make_student()
        student.Phone = ''
        student.save(update_fields=['Phone'])
        assignment = StudentSeatingAssignment.objects.create(student=student)

        response = self.client.get(reverse('send_seating_details', kwargs={
            'assignment_id': assignment.id,
            'channel': 'sms',
        }))

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'does not have a phone number', status_code=400)

    @override_settings(DEFAULT_FROM_EMAIL='')
    def test_bulk_whatsapp_notifications_do_not_require_email(self):
        student = self.make_student()
        assignment = StudentSeatingAssignment.objects.create(
            student=student,
            department=student.Dept,
            room_number='A-101',
            seat_number='1-2',
        )

        response = self.client.post(
            reverse('send_all_student_phone_notifications', kwargs={'channel': 'whatsapp'}),
            {'assignment_ids': [assignment.id]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asha Kumar')
        self.assertContains(response, 'wa.me/9876543210')
        self.assertContains(response, 'QR%20Code%3A%20http')
