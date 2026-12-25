from django.urls import path
from . import views

urlpatterns = [
    path('input',views.input, name='input'),
    path('student-qr/<int:roll_no>/', views.student_qr, name='student_qr'),
    path('student-seat/<int:roll_no>/', views.student_seat_detail, name='student_seat_detail'),
    path('bulk-student-qr/', views.bulk_student_qr, name='bulk_student_qr'),
    path('',views.landing, name='landing'),
    path('seating/',views.home, name='home'),
    path('seating/assignment/<int:assignment_id>/<str:channel>/', views.send_seating_details, name='send_seating_details'),
    path('seating/send-all/<str:notification_type>/', views.send_all_student_notifications, name='send_all_student_notifications'),
    path('seating/send-all-phone/<str:channel>/', views.send_all_student_phone_notifications, name='send_all_student_phone_notifications'),
]