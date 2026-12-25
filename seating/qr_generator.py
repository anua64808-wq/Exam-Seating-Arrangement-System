import io
import json

import qrcode
from qrcode import constants


def generate_qr_payload(
    student_name,
    roll_no,
    reg_no,
    dept,
    room_no,
    seat_no,
    cycle='N/A',
    section='N/A',
    exam_date='N/A',
):
    """Build a JSON payload that stores all seat-allocation details for a student."""
    payload = {
        'student_name': student_name,
        'roll_no': roll_no,
        'reg_no': reg_no,
        'dept': dept,
        'room_no': room_no,
        'seat_no': seat_no,
        'cycle': cycle,
        'section': section,
        'exam_date': exam_date,
    }
    return json.dumps(payload, sort_keys=True)


def generate_qr_image(data):
    """Generate a PNG image for the given QR payload."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    image = qr.make_image(fill_color='black', back_color='white')
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    return buffer.getvalue()
