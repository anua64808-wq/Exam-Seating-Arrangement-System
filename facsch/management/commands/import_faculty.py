from django.core.management.base import BaseCommand, CommandError
import pandas as pd
from facsch.models import BTFacultyInfo
import os


class Command(BaseCommand):
    help = 'Import faculty data from Excel file'

    def add_arguments(self, parser):
        parser.add_argument(
            'excel_file',
            type=str,
            help='Path to the Excel file containing faculty data'
        )

    def handle(self, *args, **options):
        excel_file = options['excel_file']

        if not os.path.exists(excel_file):
            raise CommandError(f'File "{excel_file}" does not exist.')

        if not (excel_file.lower().endswith('.xlsx') or excel_file.lower().endswith('.xls')):
            raise CommandError('File must be an Excel file with .xlsx or .xls extension.')

        try:
            self.stdout.write(f'Reading Excel file: {excel_file}')
            fac_file = pd.read_excel(excel_file, engine='openpyxl')
            self.stdout.write(f'Found {len(fac_file)} rows in the Excel file.')
        except Exception as e:
            raise CommandError(f'Unable to read Excel file: {e}')

        # Check required columns
        required_columns = ['FacultyId', 'Name', 'dept', 'Phone', 'Email', 'Working', 'WorkingHours']
        missing_columns = [col for col in required_columns if col not in fac_file.columns]
        if missing_columns:
            raise CommandError(f'Missing required columns: {", ".join(missing_columns)}')

        imported_count = 0
        skipped_count = 0

        for _, row in fac_file.iterrows():
            try:
                # Check if faculty already exists
                if BTFacultyInfo.objects.filter(FacultyId=row['FacultyId']).exists():
                    self.stdout.write(
                        self.style.WARNING(
                            f'Skipping FacultyId {row["FacultyId"]} - already exists'
                        )
                    )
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
                self.stdout.write(f'Imported: {row["Name"]} (ID: {row["FacultyId"]})')

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Error importing row with FacultyId {row["FacultyId"]}: {e}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully imported {imported_count} faculty members. '
                f'Skipped {skipped_count} existing records.'
            )
        )