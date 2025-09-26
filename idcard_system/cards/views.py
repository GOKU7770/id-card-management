import qrcode
from io import BytesIO
from django.shortcuts import render, get_object_or_404
from reportlab.lib.pagesizes import mm
from reportlab.pdfgen import canvas
from django.core.files.base import ContentFile
from .models import IDCard, EmailLog
from django.http import HttpResponse
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
import os
from django.core.mail import EmailMessage
from django.conf import settings
from django.core.files.storage import default_storage
import time
import random
import barcode  
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont, ImageOps
from django.shortcuts import get_object_or_404
from fpdf import FPDF
from django.contrib.auth.decorators import login_required, user_passes_test

def is_admin(user):
    return user.is_staff  # Only allow staff users
 
@login_required
def home(request):
    """Fetch all employee records and apply search & filters."""
    

    # Get search & filter parameters from the request
    search_query = request.GET.get("search", "").strip()
    filter_by = request.GET.get("filter_by", "")
    filter_value = request.GET.get("filter_value", "").strip()
    show_inactive = request.GET.get("show_inactive") == "true"

    # Get all employees
    all_cards = IDCard.objects.all()

    #  Hide inactive employees unless "Show Inactive" is checked
    if not show_inactive:
        all_cards = all_cards.filter(emp_leaving_date__isnull=True)

    #  Apply search filter (Name, ID, Designation, Email)
    if search_query:
        all_cards = all_cards.filter(
            emp_name__icontains=search_query
        ) | all_cards.filter(
            emp_id__icontains=search_query
        ) | all_cards.filter(
            emp_designation__icontains=search_query
        ) | all_cards.filter(
            emp_email__icontains=search_query
        )

    #  Apply dropdown filters (Designation, Blood Group, Joining Date)
    if filter_by and filter_value:
        filter_args = {f"{filter_by}__icontains": filter_value}
        all_cards = all_cards.filter(**filter_args)

    # Fetch email logs (if you have email logs)
    email_logs = EmailLog.objects.all().order_by("-sent_at")

    return render(
        request, "home.html",
        {
            "all_cards": all_cards,
            "email_logs": email_logs,
            "show_inactive": show_inactive,
        }
    )

@login_required
@user_passes_test(is_admin)
def id_card_view(request, emp_id):
    """Displays the ID card in a template."""
    id_card = get_object_or_404(IDCard, emp_id=emp_id)

    # If the QR code is missing, generate and save it
    if not id_card.qr_code:
        qr_code_file = generate_qr_code(id_card)
        id_card.qr_code.save(f'qr_{id_card.emp_id}.png', qr_code_file, save=True)

    return render(request, 'id_card.html', {'id_card': id_card})


def generate_qr_code(id_card):
    """Generates a QR Code for the given IDCard instance."""
    qr_data = f"Name: {id_card.emp_name}\nID: {id_card.emp_id}\nDesignation: {id_card.emp_designation}\nEmail: {id_card.emp_email }\nJoining Date :{id_card.emp_joining}"
    
    qr = qrcode.make(qr_data)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())

@login_required
@user_passes_test(is_admin)
def generate_vertical_id_card_pdf(request, emp_id):
    """Generates a professional ID Card PDF (Front & Back) with Barcode & QR Code"""
    id_card = get_object_or_404(IDCard, emp_id=emp_id)

    # 
    front_image_path = os.path.join(settings.MEDIA_ROOT, "templates/Front.png")
    back_image_path = os.path.join(settings.MEDIA_ROOT, "templates/Back.png")

    if not os.path.exists(front_image_path) or not os.path.exists(back_image_path):
        return HttpResponse("Error: ID card template images not found.", status=500)

    #   Employee Photo (Circular)
    user_image_path = id_card.emp_photo.path if id_card.emp_photo else os.path.join(settings.MEDIA_ROOT, "default_user.jpg")
    circular_user_image = create_circular_passport_photo(user_image_path)

    #   Generate Barcode & QR Code
    barcode_image = generate_barcode(id_card.emp_id)
    qr_image = Image.open(id_card.qr_code.path) if id_card.qr_code else None

    #   Load Templates
    front_image = Image.open(front_image_path).convert("RGBA")
    back_image = Image.open(back_image_path).convert("RGBA")

    #   Draw on Templates
    front_draw = ImageDraw.Draw(front_image)
    back_draw = ImageDraw.Draw(back_image)

    #   Load Fonts
    try:
        name_font = ImageFont.truetype("arial.ttf", 34) 
        designation_font = ImageFont.truetype("arial.ttf", 28)  
        info_font = ImageFont.truetype("arial.ttf", 30) 
        label_font = ImageFont.truetype("arial.ttf", 31)  #   Labels
        footer_font = ImageFont.truetype("arial.ttf", 22)
    except IOError:
        name_font = designation_font = info_font = label_font = footer_font = ImageFont.load_default()

    #   Positioning Adjustments
    image_width = front_image.width
    text_color = (255, 255, 255)
    label_color = (46, 157, 166) 

    #   Employee Photo (Centered Above Name)
    photo_x = (image_width - circular_user_image.width) // 2
    photo_y = 240  
    front_image.paste(circular_user_image, (photo_x, photo_y), circular_user_image)

    #   Employee Name (Centered Below Photo)
    name_text = id_card.emp_name.upper()
    name_x = (image_width - front_draw.textbbox((0, 0), name_text, font=name_font)[2]) // 2
    name_y = photo_y + 350  
    front_draw.text((name_x, name_y), name_text, font=name_font, fill=text_color)

    #   Designation (Centered Below Name)
    designation_text = id_card.emp_designation.upper()
    designation_x = (image_width - front_draw.textbbox((0, 0), designation_text, font=designation_font)[2]) // 2
    designation_y = name_y + 60    
    front_draw.text((designation_x, designation_y), designation_text, font=designation_font, fill=(255, 204, 0))

    #   Employee Info (Left Aligned)
    info_positions = {
        "ID No": (100, designation_y + 60),
        "DOB": (100, designation_y + 110),
        "Blood": (100, designation_y + 160),
        "Phone": (100, designation_y + 210),
        "E-mail": (100, designation_y + 260),
        "Joining Date": (100, designation_y + 310),
    }
    info_values = [
        id_card.emp_id,
        id_card.emp_dob.strftime("%d/%m/%Y"),
        id_card.emp_blood_group,
        id_card.emp_number,
        id_card.emp_email if len(id_card.emp_email) <= 34 else id_card.emp_email[:34] + "...",
        id_card.emp_joining_date.strftime("%d/%m/%Y"),
    ]
    for (label, pos), value in zip(info_positions.items(), info_values):
        front_draw.text(pos, f"{label}: ", font=label_font, fill=label_color)  #   Label Color Applied
        front_draw.text((pos[0] + 200, pos[1]), value, font=info_font, fill=text_color)  #   Data in White


    #   Barcode (Bottom Centered)
    barcode_x = (image_width - barcode_image.width) // 2
    barcode_y = info_positions["Joining Date"][1] + 80 
    front_image.paste(barcode_image, (barcode_x, barcode_y))


    #   QR Code 
    if qr_image:
        qr_image = qr_image.resize((330, 330)) 
        qr_x = (back_image.width - qr_image.width) // 2
        qr_y = 400  
        back_image.paste(qr_image, (qr_x, qr_y), qr_image)

  

    #   Save Temporary Images
    front_temp_path = os.path.join(settings.MEDIA_ROOT, "id_cards/front_temp.png")
    back_temp_path = os.path.join(settings.MEDIA_ROOT, "id_cards/back_temp.png")
    front_image.save(front_temp_path)
    back_image.save(back_temp_path)

    #   Create PDF
    pdf_output_filename = f"id_card_{id_card.emp_id}_{int(time.time())}.pdf"
    pdf_output_path = os.path.join(settings.MEDIA_ROOT, "id_cards", pdf_output_filename)

    pdf = FPDF()
    pdf.add_page()
    pdf.image(front_temp_path, x=0, y=0, w=pdf.w)
    pdf.add_page()
    pdf.image(back_temp_path, x=0, y=0, w=pdf.w)
    pdf.output(pdf_output_path, "F")

    #   Cleanup Temp Files
    os.remove(front_temp_path)
    os.remove(back_temp_path)

    #   Provide PDF as Download
    with open(pdf_output_path, "rb") as pdf_file:
        response = HttpResponse(pdf_file.read(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{pdf_output_filename}"'
        return response
 

# Function to Create a Circular Employee Photo
def create_circular_passport_photo(user_image_path, size=(320, 320)):
    try:
        img = Image.open(user_image_path).convert("RGBA")
        img = img.resize(size, Image.Resampling.LANCZOS)
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size[0], size[1]), fill=255)
        circular_img = Image.new("RGBA", size)
        circular_img.paste(img, mask=mask)
        return circular_img
    except Exception as e:
        print(f"Error processing user image: {e}")
        return None

#  Function to Generate Barcode for Employee ID
def generate_barcode(employee_id):
    barcode_format = barcode.get_barcode_class("code128")
    barcode_img = barcode_format(employee_id, writer=ImageWriter())
    barcode_buffer = BytesIO()
    barcode_img.write(barcode_buffer, options={"write_text": False})

  
    barcode_resized = Image.open(barcode_buffer).convert("RGBA")
    new_width = int(barcode_resized.width * 1.1)
    new_height = int(barcode_resized.height * 0.3)  
    barcode_resized = barcode_resized.resize((new_width, new_height))

    
    padding = 10  
    padded_size = (barcode_resized.width + padding * 2, barcode_resized.height + padding * 2)
    barcode_with_padding = Image.new("RGBA", padded_size, (255, 255, 255, 255))  
    barcode_with_padding.paste(barcode_resized, (padding, padding))

    
    dark_blue_bg = Image.new("RGBA", barcode_with_padding.size, (37, 10, 125, 255))  
    final_barcode = Image.alpha_composite(dark_blue_bg, barcode_with_padding)

    return final_barcode


def send_id_card_email(id_card, pdf_path):
    """Sends an email with the employee's ID card attached."""
    subject = f"Your Employee ID Card - {id_card.emp_name}"
    message = f"""
Dear {id_card.emp_name},

Your Employee ID Card has been generated successfully. Please find it attached.

Best Regards,
HR Department
Rakini Softech Pvt. Ltd.
    """

    email = EmailMessage(
        subject,
        message,
        settings.EMAIL_HOST_USER,  
        [id_card.emp_email],  
    )

    # Attach the generated PDF
    try:
        with open(pdf_path, "rb") as pdf_file:
            email.attach(f"{id_card.emp_id}_ID_Card.pdf", pdf_file.read(), "application/pdf")

        email.send()
        # Log Successful Email
        EmailLog.objects.create(emp_id=id_card.emp_id, emp_email=id_card.emp_email, status="Success")

    except Exception as e:
        #  Log Failed Email
        EmailLog.objects.create(emp_id=id_card.emp_id, emp_email=id_card.emp_email, status="Failed", error_message=str(e))


 
@login_required
@user_passes_test(is_admin)
def generate_and_email_id_card_pdf(request, emp_id):
    """Generates a professional ID Card PDF (Front & Back) and sends it via email."""
    id_card = get_object_or_404(IDCard, emp_id=emp_id)

    # Paths for ID Card Templates
    front_image_path = os.path.join(settings.MEDIA_ROOT, "templates/Front.png")
    back_image_path = os.path.join(settings.MEDIA_ROOT, "templates/Back.png")

    if not os.path.exists(front_image_path) or not os.path.exists(back_image_path):
        return HttpResponse("Error: ID card template images not found.", status=500)

    # Employee Photo (Circular)
    user_image_path = id_card.emp_photo.path if id_card.emp_photo else os.path.join(settings.MEDIA_ROOT, "default_user.jpg")
    circular_user_image = create_circular_passport_photo(user_image_path)

    # Generate Barcode & QR Code
    barcode_image = generate_barcode(id_card.emp_id)
    qr_image = Image.open(id_card.qr_code.path) if id_card.qr_code else None

    # Load Templates
    front_image = Image.open(front_image_path).convert("RGBA")
    back_image = Image.open(back_image_path).convert("RGBA")

    # Draw on Templates
    front_draw = ImageDraw.Draw(front_image)
    back_draw = ImageDraw.Draw(back_image)

    # Load Fonts
    try:
        name_font = ImageFont.truetype("arial.ttf", 34)
        designation_font = ImageFont.truetype("arial.ttf", 28)
        info_font = ImageFont.truetype("arial.ttf", 30)
        label_font = ImageFont.truetype("arial.ttf", 31)
        footer_font = ImageFont.truetype("arial.ttf", 22)
    except IOError:
        name_font = designation_font = info_font = label_font = footer_font = ImageFont.load_default()

    # Positioning
    image_width = front_image.width
    text_color = (255, 255, 255)
    label_color = (46, 157, 166)  # #2E9DA6

    # Employee Photo (Centered)
    photo_x = (image_width - circular_user_image.width) // 2
    photo_y = 240
    front_image.paste(circular_user_image, (photo_x, photo_y), circular_user_image)

    # Employee Name (Centered Below Photo)
    name_text = id_card.emp_name.upper()
    name_x = (image_width - front_draw.textbbox((0, 0), name_text, font=name_font)[2]) // 2
    name_y = photo_y + 350
    front_draw.text((name_x, name_y), name_text, font=name_font, fill=text_color)

    # Designation (Centered Below Name)
    designation_text = id_card.emp_designation.upper()
    designation_x = (image_width - front_draw.textbbox((0, 0), designation_text, font=designation_font)[2]) // 2
    designation_y = name_y + 60
    front_draw.text((designation_x, designation_y), designation_text, font=designation_font, fill=(255, 204, 0))

    # Employee Info (Left Aligned)
    info_positions = {
        "ID No": (100, designation_y + 60),
        "DOB": (100, designation_y + 110),
        "Blood": (100, designation_y + 160),
        "Phone": (100, designation_y + 210),
        "E-mail": (100, designation_y + 260),
        "Joining Date": (100, designation_y + 310),
    }
    info_values = [
        id_card.emp_id,
        id_card.emp_dob.strftime("%d/%m/%Y"),
        id_card.emp_blood_group,
        id_card.emp_number,
        id_card.emp_email if len(id_card.emp_email) <= 34 else id_card.emp_email[:34] + "...",
        id_card.emp_joining_date.strftime("%d/%m/%Y"),
    ]
    for (label, pos), value in zip(info_positions.items(), info_values):
        front_draw.text(pos, f"{label}: ", font=label_font, fill=label_color)
        front_draw.text((pos[0] + 200, pos[1]), value, font=info_font, fill=text_color)

    # Barcode (Bottom Centered)
    barcode_x = (image_width - barcode_image.width) // 2
    barcode_y = info_positions["Joining Date"][1] + 80
    front_image.paste(barcode_image, (barcode_x, barcode_y))

    # QR Code (Back Page)
    if qr_image:
        qr_image = qr_image.resize((330, 330))
        qr_x = (back_image.width - qr_image.width) // 2
        qr_y = 400
        back_image.paste(qr_image, (qr_x, qr_y), qr_image)

    # Save Temporary Images
    front_temp_path = os.path.join(settings.MEDIA_ROOT, "id_cards/front_temp.png")
    back_temp_path = os.path.join(settings.MEDIA_ROOT, "id_cards/back_temp.png")
    front_image.save(front_temp_path)
    back_image.save(back_temp_path)

    # Create PDF
    pdf_output_filename = f"id_card_{id_card.emp_id}_{int(time.time())}.pdf"
    pdf_output_path = os.path.join(settings.MEDIA_ROOT, "id_cards", pdf_output_filename)

    pdf = FPDF()
    pdf.add_page()
    pdf.image(front_temp_path, x=0, y=0, w=pdf.w)
    pdf.add_page()
    pdf.image(back_temp_path, x=0, y=0, w=pdf.w)
    pdf.output(pdf_output_path, "F")

    # Cleanup Temp Files
    os.remove(front_temp_path)
    os.remove(back_temp_path)

    #  Send Email after Generating PDF
    send_id_card_email(id_card, pdf_output_path)

    email_logs = EmailLog.objects.all().order_by("-sent_at")
    return render(request, "email_success.html", {"id_card": id_card, "email_logs": email_logs})
   