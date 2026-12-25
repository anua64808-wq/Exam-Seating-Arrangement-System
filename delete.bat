@echo off
cd /d "c:\Users\user\Downloads\Seating-Arrangement-and-Invigilator-Scheduling-main\Seating-Arrangement-and-Invigilator-Scheduling-main"
rmdir /s /q application_images
if exist application_images (
    echo Failed to delete application_images
) else (
    echo Successfully deleted application_images
)
