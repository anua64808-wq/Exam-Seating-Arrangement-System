import pandas as pd

# Create sample faculty data
faculty_data = {
    'FacultyId': [101, 102, 103, 104, 105],
    'Name': ['Dr. John Smith', 'Prof. Sarah Johnson', 'Dr. Michael Brown', 'Prof. Emily Davis', 'Dr. Robert Wilson'],
    'dept': [1, 2, 1, 3, 2],
    'Phone': ['9876543210', '9876543211', '9876543212', '9876543213', '9876543214'],
    'Email': ['john.smith@university.edu', 'sarah.johnson@university.edu', 'michael.brown@university.edu', 'emily.davis@university.edu', 'robert.wilson@university.edu'],
    'Working': [True, True, True, True, True],
    'WorkingHours': [0, 0, 0, 0, 0]
}

df = pd.DataFrame(faculty_data)
df.to_excel('faculty.xlsx', index=False)
print('Sample faculty.xlsx file created successfully!')