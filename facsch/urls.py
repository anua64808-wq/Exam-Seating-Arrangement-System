from django.urls import path
from . import views

urlpatterns = [
    path('',views.facsch, name='facsch'),
    path('input',views.input),
    path('input/',views.input, name='input'),
    path('faclogin/', views.faclogin, name='faclogin'),
    path('facdash/',views.facdash, name='facdash'),
    path('adminlogin/',views.adminlogin, name='adminlogin'),
    path('adminlogout/', views.adminlogout, name='adminlogout'),
    path('admindash/', views.admindash, name='admindash'),
    path('rooms-data/', views.rooms_data, name='rooms_data'),
    path('export-faculty/', views.export_faculty_xlsx, name='export_faculty'),
    path('export-students/', views.export_students_xlsx, name='export_students'),
]