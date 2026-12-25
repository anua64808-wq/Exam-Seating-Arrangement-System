from django.core.management.base import BaseCommand

from facsch.models import RoomInfo


class Command(BaseCommand):
    help = 'Add sample room data for the admin dashboard summary.'

    def handle(self, *args, **options):
        rooms = [
            ('A-101', 1, True),
            ('A-102', 1, True),
            ('A-103', 1, False),
            ('A-104', 1, True),
            ('A-105', 1, True),
            ('A-106', 1, True),
            ('B-201', 2, True),
            ('B-202', 2, True),
            ('B-203', 2, False),
            ('B-204', 2, True),
            ('B-205', 2, True),
            ('B-206', 2, True),
            ('C-301', 3, True),
            ('C-302', 3, True),
            ('C-303', 3, True),
            ('C-304', 3, True),
            ('C-305', 3, True),
            ('D-401', 4, True),
            ('D-402', 4, True),
            ('D-403', 4, True),
            ('D-404', 4, True),
            ('D-405', 4, True),
            ('D-406', 4, True),
        ]

        created_count = 0
        for room_number, floor_number, is_available in rooms:
            obj, created = RoomInfo.objects.update_or_create(
                room_number=room_number,
                defaults={
                    'floor_number': floor_number,
                    'seats': 35,
                    'is_available': is_available,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Room data ready. Added {created_count} new rooms.')
        )
