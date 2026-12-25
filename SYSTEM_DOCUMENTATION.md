# Examination Seating Arrangement & Invigilator Scheduling System

## System Overview

This Django-based application automates the examination seating arrangement and faculty invigilator scheduling process. It provides a complete solution for managing exam logistics including:

- **Automated Seating Arrangement**: Intelligently arrange students to prevent cheating
- **Faculty Scheduling**: Efficiently schedule invigilators across exam halls
- **Malpractice Tracking**: Report and track examination malpractice incidents
- **Email Notifications**: Automated notifications for faculty about their duties
- **Data Management**: Easy import/export of student, faculty, and subject data via Excel

---

## System Architecture

### Technologies Used
- **Backend**: Django 6.0.7
- **Database**: SQLite3 / PostgreSQL (configurable)
- **Frontend**: Bootstrap 5, HTML/CSS
- **Task Queue**: Celery with RabbitMQ/CloudAMQP
- **Data Format**: Excel (.xlsx, .xls)

### Database Models

#### Seating App
- `BTStudentInfo` - Student information and details
- `BTSubjectInfo` - Course/subject catalog
- `BTRollLists` - Student roll assignments
- `BTStudnetRegistrations` - Course registrations for students

#### Faculty Scheduling App
- `BTFacultyInfo` - Faculty member details
- `MalComplaints` - Malpractice incident reports

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- pip (Python package manager)
- Virtual Environment (venv)

### Installation Steps

1. **Clone/Extract the project**
   ```bash
   cd Seating-Arrangement-and-Invigilator-Scheduling-main
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # Linux/Mac
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install django celery python-dotenv psycopg2-binary openpyxl pandas
   ```

4. **Create database**
   ```bash
   python manage.py migrate
   ```

5. **Create superuser (admin account)**
   ```bash
   python manage.py createsuperuser
   ```

6. **Run development server**
   ```bash
   python manage.py runserver
   ```

7. **Access the application**
   - Open browser: http://127.0.0.1:8000/
   - Admin panel: http://127.0.0.1:8000/admin/

---

## System Workflow

### 1. Data Upload Phase

#### Step 1.1: Upload Student Data
- Navigate to **📋 Student Input** page
- Upload two Excel files:
  - **Student Information**: Contains student details
  - **Subject Information**: Contains course details

**Required Student File Columns:**
- RegNo, RollNo, Name, Regulation, Dept, AdmissionYear, Gender, Category, GuardianName, Phone, Email, Address1, Address2, Cycle

**Required Subject File Columns:**
- Year, Sem, Regulation, Mode, Dept, SubId, SubCode, SubName, Credits, Type, Category

#### Step 1.2: Upload Faculty Data
- Navigate to **👨‍🏫 Faculty Input** page
- Upload Excel file with faculty information

**Required Faculty File Columns:**
- FacultyId, Name, Dept, Phone, Email, Working, WorkingHours

### 2. Seating Arrangement Phase

#### Step 2.1: Prepare Seating Layout
- Create Excel file with exam hall layout
- Use **yellow color** for available seats
- Use **red color** for blocked/damaged seats
- Each sheet represents one exam hall

#### Step 2.2: Generate Seating
- Navigate to **🏫 Seating Arrangement** page
- Upload registration file and seating layout file
- System generates optimal arrangement
- Download output Excel file with assigned seats

**Algorithm Features:**
- Prevents same subject students from sitting adjacent
- Optimizes space utilization
- Handles multiple exam halls
- Generates balanced seating

### 3. Faculty Scheduling Phase

#### Step 3.1: Configure Scheduling Parameters
- Navigate to **📅 Scheduling** page
- Enter:
  - Number of exam days
  - Number of exam rooms
  - Sessions per day
  - Hours per session

#### Step 3.2: Generate Schedule
- Click "Generate Schedule"
- System assigns faculty based on working hours
- Email notifications sent automatically
- Download schedule as Excel or print

### 4. Faculty Login & Reporting

#### Step 4.1: Faculty Access
- Navigate to **🔑 Faculty Login**
- **Default Credentials**:
  - Username: Faculty ID (e.g., 101)
  - Password: FacultyID + Last4CharsOfName (e.g., 101Smith → 101mith)

#### Step 4.2: Report Malpractice
- After login, access Faculty Dashboard
- Fill malpractice report form with:
  - Student roll number
  - Type of malpractice
  - Detailed description
- Submit report

### 5. Admin Dashboard & Review

#### Step 5.1: Admin Access
- Navigate to **⚙️ Admin Login**
- Use Django admin credentials (created during setup)

#### Step 5.2: Review Tickets
- Admin Dashboard displays all malpractice reports
- Review each ticket with details
- Take appropriate action
- Delete resolved tickets
- Export faculty data if needed

---

## Page-by-Page Guide

### 🏠 Home Page
- Landing page with system overview
- Quick access to all major features
- Key statistics and workflows
- Call-to-action buttons

### 📋 Student Input Page
- Upload student and subject information
- Bulk import functionality
- Error handling and validation
- Success/error messages

### 👥 Seating Arrangement Page
- Upload registration and hall layout files
- Automatic arrangement generation
- Download output as Excel
- Detailed instructions provided

### 👨‍🏫 Faculty Input Page
- Upload faculty member information
- Validation of required fields
- Import status tracking
- Bulk faculty management

### 📅 Scheduling Page
- Configure exam schedule parameters
- Set number of days, rooms, sessions
- Generate invigilator schedule
- Output options: Download or Print
- Automatic email notifications

### 🔑 Faculty Login Page
- Secure login for faculty
- Default password information
- Access to dashboard after login

### 👨‍🏫 Faculty Dashboard
- Report malpractice incidents
- Select incident type
- Provide detailed descriptions
- Confirmation message on submission

### ⚙️ Admin Login Page
- Administrative access
- Security notice displayed
- Django ORM authentication

### 👨‍💼 Admin Dashboard
- View all malpractice tickets
- Review incident details
- Delete resolved tickets
- Download faculty data
- System statistics

---

## Sample Data Format

### Example Student File (Excel)
```
RegNo | RollNo | Name | Regulation | Dept | AdmissionYear | Gender | Category | GuardianName | Phone | Email | Address1 | Address2 | Cycle
10001 | 21001  | John | 2.0 | 1 | 2021 | M | OBC | Smith | 9999999999 | john@example.com | Address1 | Address2 | 10
```

### Example Subject File (Excel)
```
Year | Sem | Regulation | Mode | Dept | SubId | SubCode | SubName | Credits | Type | Category
2 | 1 | 2.0 | R | 1 | 101 | CS101 | Data Structures | 4 | Theory | Major
```

### Example Faculty File (Excel)
```
FacultyId | Name | Dept | Phone | Email | Working | WorkingHours
101 | Dr. Smith | 1 | 9999999999 | smith@college.edu | TRUE | 0
```

### Example Seating Layout (Excel)
- Create sheet for each exam hall (e.g., "Hall1", "Hall2")
- Format cells:
  - Yellow (FFFF00) = available seats
  - Red (FF0000) = blocked seats
  - Rows/Columns represent seat positions

---

## Features & Capabilities

### 1. Smart Seating Algorithm
- ✅ Conflict-free seating (same subject separation)
- ✅ Multi-hall support
- ✅ Handles blocked/damaged seats
- ✅ Optimized space utilization

### 2. Faculty Scheduling
- ✅ Fair workload distribution
- ✅ Considers working hours
- ✅ Multi-room scheduling
- ✅ Automatic notifications

### 3. Malpractice Management
- ✅ Easy incident reporting
- ✅ Detailed tracking
- ✅ Admin review workflow
- ✅ Confidential handling

### 4. Email Integration
- ✅ Automated notifications
- ✅ Schedule reminders
- ✅ Celery task queue integration
- ✅ CloudAMQP support

### 5. Data Management
- ✅ Bulk import via Excel
- ✅ Data validation
- ✅ Export functionality
- ✅ Error handling

---

## Troubleshooting

### Common Issues

#### 1. Module Not Found Error
**Solution**: Install missing dependencies
```bash
pip install -r requirements.txt
# or install individually:
pip install django celery python-dotenv psycopg2-binary
```

#### 2. Database Migration Error
**Solution**: Run migrations
```bash
python manage.py migrate
```

#### 3. Excel File Upload Issues
**Solution**: 
- Ensure file format is .xlsx or .xls
- Check all required columns are present
- Verify data types and format
- Try uploading a different file

#### 4. Faculty Login Issues
**Solution**:
- Default password: FacultyID + Last4CharsOfName
- Example: Faculty ID 101, Name "Smith" → Password: 101mith
- Check spelling and case sensitivity

#### 5. Email Notifications Not Sending
**Solution**:
- Ensure Celery worker is running
- Check RabbitMQ/CloudAMQP configuration
- Verify SMTP settings in settings.py
- Check email credentials

---

## Configuration

### Settings File (epics/settings.py)

#### Email Configuration
```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'
```

#### Celery Configuration
```python
CELERY_BROKER_URL = 'amqp://user:password@hostname:5672//'
CELERY_RESULT_BACKEND = 'redis://localhost:6379'
```

#### Database Configuration
```python
# SQLite (Default)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# PostgreSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'dbname',
        'USER': 'dbuser',
        'PASSWORD': 'dbpassword',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

---

## Running Celery Worker

### For Windows:
```bash
python -m celery -A epics worker --loglevel=info --pool=solo
```

### For Linux/Mac:
```bash
celery -A epics worker --loglevel=info
```

---

## Deployment Considerations

### For Production:
1. Set `DEBUG = False` in settings.py
2. Configure allowed hosts
3. Use PostgreSQL instead of SQLite
4. Setup SSL/HTTPS
5. Use production WSGI server (Gunicorn, uWSGI)
6. Setup RabbitMQ/CloudAMQP for Celery
7. Configure proper logging
8. Setup backup strategies
9. Configure static files serving
10. Implement rate limiting

---

## API Endpoints

### Seating URLs
- `/` - Landing page
- `/input` - Student data input
- `/seating/` - Seating arrangement

### Faculty URLs
- `/sch/` - Faculty scheduling
- `/sch/input/` - Faculty data input
- `/sch/faclogin/` - Faculty login
- `/sch/facdash/` - Faculty dashboard

### Admin URLs
- `/sch/adminlogin/` - Admin login
- `/sch/admindash/` - Admin dashboard
- `/sch/export-faculty/` - Export faculty data (Excel)

---

## Support & Contact

For issues, suggestions, or improvements:
1. Check the troubleshooting section
2. Review sample data format
3. Verify all dependencies are installed
4. Check Django logs for errors
5. Review Celery worker output

---

## License & Attribution

This system was developed for automated examination management. 
Feel free to modify and extend based on your institution's requirements.

---

## Version History

**v1.0** - Initial Release
- Basic seating arrangement
- Faculty scheduling
- Malpractice reporting
- Email notifications

---

**Last Updated**: 2024
**Status**: Production Ready
