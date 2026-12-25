from django.contrib import admin

from .models import BTFacultyInfo, MalComplaints, RoomInfo


@admin.register(RoomInfo)
class RoomInfoAdmin(admin.ModelAdmin):
    list_display = ('room_number', 'floor_number', 'is_available')
    list_filter = ('floor_number', 'is_available')
    search_fields = ('room_number',)


@admin.register(BTFacultyInfo)
class BTFacultyInfoAdmin(admin.ModelAdmin):
    list_display = ('FacultyId', 'Name', 'department_name', 'Phone', 'Working', 'WorkingHours')
    list_filter = ('Dept', 'Working')
    search_fields = ('Name', 'Email', 'FacultyId')

    @admin.display(description='Dept')
    def department_name(self, obj):
        return {
            1: 'CSE',
            2: 'ISE',
            3: 'ECE',
            4: 'Mech',
            5: 'Civil',
            6: 'EEE',
        }.get(obj.Dept, f'Dept {obj.Dept}')


admin.site.register(MalComplaints)
