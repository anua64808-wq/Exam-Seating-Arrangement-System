# Quick Start Guide - Exam Seating System

## 🚀 Getting Started in 5 Minutes

### 1. Start the Server
```bash
# Activate virtual environment
.venv\Scripts\activate

# Run the server
python manage.py runserver
```

### 2. Access the System
Open your browser and go to: **http://127.0.0.1:8000/**

---

## 📊 Sample Workflow

### Step 1: Upload Student Data (5 min)
1. Click **📋 Student Input** in navigation
2. Create or prepare two Excel files:
   - `students.xlsx` - Student information
   - `subjects.xlsx` - Subject information
3. Upload both files
4. Click **Upload & Process**
5. Success message appears

### Step 2: Upload Faculty Data (2 min)
1. Click **👨‍🏫 Faculty Input** 
2. Create or prepare `faculty.xlsx` file
3. Upload the file
4. Click **Upload Faculty Data**
5. See import count and status

### Step 3: Generate Seating Arrangement (3 min)
1. Click **🏫 Seating Arrangement** (or homepage)
2. Prepare two files:
   - `registrations.xlsx` - Student registrations
   - `seating_layout.xlsx` - Hall layout (yellow=available, red=blocked)
3. Upload both files
4. Click **Generate Seating Arrangement**
5. Download the output Excel file

### Step 4: Schedule Faculty (2 min)
1. Click **📅 Scheduling** in navigation
2. Enter exam parameters:
   - Days: 5
   - Rooms: 4
   - Sessions: 2
   - Hours: 3
3. Select output format (Download/Print)
4. Click **Generate Schedule**
5. Download schedule Excel file

### Step 5: View Admin Dashboard (1 min)
1. Click **⚙️ Admin Login**
2. Use your Django admin credentials
3. View malpractice tickets (if any)
4. Download faculty data if needed

---

## 🔐 Default Login Credentials

### Faculty Login
- **Username**: Faculty ID (e.g., `101`)
- **Password**: Faculty ID + Last 4 chars of name
  - Example: Faculty ID `101`, Name `Smith` → Password: `101mith`

### Admin Login
- **Username**: Your Django admin username
- **Password**: Your Django admin password
- The account must be a Django staff account. Create one with `python manage.py createsuperuser`.
- Admin pages, uploads, scheduling, exports, and seating actions require sign-in. Student QR and seat-detail pages remain public.

---

## 📁 Excel File Templates

### Student File Format
```
RegNo | RollNo | Name | Regulation | Dept | AdmissionYear | Gender | Category | GuardianName | Phone | Email | Address1 | Cycle
10001 | 21001 | John Doe | 2.0 | 1 | 2021 | M | OBC | John Sr. | 9999999999 | john@example.com | City | 10
10002 | 21002 | Jane Smith | 2.0 | 1 | 2021 | F | General | Jane Sr. | 9888888888 | jane@example.com | City | 10
```

### Subject File Format
```
Year | Sem | Regulation | Mode | Dept | SubId | SubCode | SubName | Credits | Type | Category
2 | 1 | 2.0 | R | 1 | 101 | CS101 | Data Structures | 4 | Theory | Major
2 | 1 | 2.0 | R | 1 | 102 | CS102 | Database Systems | 4 | Theory | Major
```

### Faculty File Format
```
FacultyId | Name | Dept | Phone | Email | Working | WorkingHours
101 | Dr. Smith | 1 | 9999999999 | smith@example.com | TRUE | 0
102 | Dr. Johnson | 1 | 9888888888 | johnson@example.com | TRUE | 0
```

### Seating Layout File Format
1. Create new Excel file
2. Create sheet named `Hall1` (and `Hall2`, `Hall3` for multiple halls)
3. Format cells:
   - **Yellow** (`#FFFF00`) = Available seat
   - **Red** (`#FF0000`) = Blocked/Damaged seat
   - **Other colors** = Ignored
4. Example 10x10 hall layout with some blocked seats

---

## 🎯 Key Features at a Glance

| Feature | Purpose | Time |
|---------|---------|------|
| **Student Input** | Upload student & subject data | 5 min |
| **Faculty Input** | Upload faculty information | 2 min |
| **Seating Gen** | Generate conflict-free seating | 3 min |
| **Scheduling** | Create invigilator schedule | 2 min |
| **Admin Dashboard** | Review malpractice tickets | - |
| **Faculty Login** | Report malpractice | - |

---

## 🆘 Quick Troubleshooting

### Issue: Module not found
**Solution**: Run `pip install django celery python-dotenv psycopg2-binary openpyxl pandas`

### Issue: Database error
**Solution**: Run `python manage.py migrate`

### Issue: Excel upload fails
**Solution**: Check file format (.xlsx or .xls), verify all required columns exist

### Issue: Faculty login fails
**Solution**: Check credentials - Password is FacultyID + Last4CharactersOfName

### Issue: No data appears
**Solution**: Make sure you uploaded student data first, then faculty data, then registrations

---

## 📝 Common Tasks

### Create Admin User
```bash
python manage.py createsuperuser
```
Follow prompts to set username, email, and password.

### View Database Admin
Go to: `http://127.0.0.1:8000/admin/`

### Clear All Data
```bash
python manage.py flush
```
Warning: This deletes all data. Use only for testing!

### Export Data
Use **📊 Download Faculty Data** button in admin dashboard for faculty information export.

---

## 🎓 Understanding the System

### Seating Arrangement Algorithm
- ✅ Prevents same subject students from sitting adjacent
- ✅ Distributes students evenly across halls
- ✅ Respects blocked seats
- ✅ Handles multiple exam halls

### Faculty Scheduling Algorithm
- ✅ Distributes workload evenly
- ✅ Considers faculty working hours
- ✅ Assigns two faculty per session
- ✅ Rotates assignments fairly

### Malpractice Workflow
1. Faculty observes incident
2. Faculty logs in and submits report
3. Admin reviews on dashboard
4. Admin takes action
5. Admin deletes resolved ticket

---

## 🌐 System Pages

```
Home: http://127.0.0.1:8000/
├── Student Input: /input
├── Seating Arrangement: /seating/
├── Faculty Input: /sch/input/
├── Scheduling: /sch/
├── Faculty Login: /sch/faclogin/
├── Faculty Dashboard: /sch/facdash/
├── Admin Login: /sch/adminlogin/
└── Admin Dashboard: /sch/admindash/
```

---

## 📧 Email Setup (Optional)

To enable email notifications for faculty:

1. Edit `epics/settings.py`
2. Configure SMTP settings
3. Run Celery worker: `python -m celery -A epics worker --loglevel=info --pool=solo`

---

## 💡 Tips & Best Practices

1. **Always upload student data first** before creating seating arrangements
2. **Validate Excel files** before uploading (no missing columns)
3. **Use consistent naming** in ID numbers across all files
4. **Backup your data** before running migrations
5. **Test with sample data** first
6. **Check admin dashboard regularly** for malpractice reports
7. **Download schedules immediately** after generation
8. **Keep faculty informed** about their duties

---

## 🔒 Security Notes

- ✅ All passwords are hashed
- ✅ Admin actions are tracked
- ✅ Malpractice reports are confidential
- ✅ Never share admin credentials
- ✅ Change default passwords
- ✅ Use HTTPS in production

---

## 📞 Need Help?

1. Check **SYSTEM_DOCUMENTATION.md** for detailed guide
2. Review **README.md** for project overview
3. Check error messages in browser console
4. Review Django logs for detailed errors
5. Verify all dependencies are installed

---

**Happy Exam Management! 🎓**
