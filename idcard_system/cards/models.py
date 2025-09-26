from django.db import models
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
from django.utils.timezone import now
import barcode
from barcode.writer import ImageWriter


# Define choices for designation
DESIGNATION_CHOICES = [
    ("Project Manager", "Project Manager"),
    ("Frontend Developer", "Frontend Developer"),
    ("Backend Developer", "Backend Developer"),
    ("Fullstack Developer", "Fullstack Developer"),
    ("UI/UX Designer", "UI/UX Designer"),
    ("Software Tester", "Software Tester"),
    ("DevOps Engineer", "DevOps Engineer"),
    ("Data Scientist", "Data Scientist"),
    ("Data Analyst", "Data Analyst"),
    ("Business Analyst", "Business Analyst"),
    ("Product Manager", "Product Manager"),
    ("Technical Lead", "Technical Lead"),
    ("Customer Service", "Customer Service"),
    ("HR", "HR"),
    ("Sales", "Sales"),
    ("Other", "Other"),  # Allows manual input
]
BLOOD_CHOICES = [
    ("A+", "A+"),
    ("A-", "A-"),
    ("B+", "B+"),
    ("B-", "B-"),
    ("O+", "O+"),
    ("O-", "O-"),
    ("AB+", "AB+"),
    ("AB-", "AB-"),
]


# Define choices for work hours
WORK_HOURS_CHOICES = [(str(i), str(i)) for i in range(4, 13)] + [("Other", "Other")]


class IDCard(models.Model):
    emp_id = models.CharField(max_length=20, unique=True, editable=False)  #  Auto-generated
    emp_name = models.CharField(max_length=100)
    emp_designation = models.CharField(
        max_length=50, choices=DESIGNATION_CHOICES, default="Other"
    )  # Choice + Manual Input
    emp_custom_designation = models.CharField(
        max_length=50, blank=True, null=True
    )  # Optional Manual Entry

    emp_dob = models.DateField()
    emp_blood_group = models.CharField(max_length=5, choices=BLOOD_CHOICES,default = " ")
    emp_number = models.CharField(max_length=15)
    emp_email = models.EmailField(max_length=100)
    emp_joining_date = models.DateField()
    emp_leaving_date = models.DateField(blank=True, null=True)
    emp_work_time = models.CharField(
        max_length=10, choices=WORK_HOURS_CHOICES, default="Other"
    )
    emp_custom_work_time = models.CharField(
        max_length=10, blank=True, null=True
    )  # Optional Manual Entry
    emp_address = models.TextField()

    emp_photo = models.ImageField(upload_to="employee_photos/")
    qr_code = models.ImageField(upload_to="qr_codes/", blank=True, null=True)
    barcode = models.ImageField(upload_to="barcodes/", blank=True, null=True)

    is_active = models.BooleanField(default=True)  # To hide records

    def generate_qr_code(self):
        """Generates a QR code with updated employee details."""
        qr_data = f"Name: {self.emp_name}\nID: {self.emp_id}\nDesignation: {self.emp_designation}\nEmail: {self.emp_email[:30]}..."
        qr = qrcode.make(qr_data)
        buffer = BytesIO()
        qr.save(buffer, format="PNG")
        self.qr_code.save(f"qr_{self.emp_id}.png", ContentFile(buffer.getvalue()), save=False)

    def generate_barcode(self):
        """Generates a barcode for the employee ID."""
        barcode_class = barcode.get_barcode_class("code128")
        barcode_obj = barcode_class(self.emp_id, writer=ImageWriter())
        buffer = BytesIO()
        barcode_obj.write(buffer, options={"write_text": False})
        self.barcode.save(f"barcode_{self.emp_id}.png", ContentFile(buffer.getvalue()), save=False)

    def save(self, *args, **kwargs):
        """Ensures QR code, barcode, and emp_id are auto-generated."""
        #  Generate Auto-Incrementing emp_id
        if not self.emp_id:
            last_emp = IDCard.objects.order_by("-id").first()  # Get last entry
            if last_emp and last_emp.emp_id.startswith("RSPL2024-"):
                last_number = int(last_emp.emp_id.split("-")[-1])  # Extract number
                new_number = f"{last_number + 1:02d}"  # Increment & format (e.g., 01 -> 02)
            else:
                new_number = "01"  # First entry starts with 01

            self.emp_id = f"RSPL2024-{new_number}"  #  Final formatted ID

        #  Clear manual input if a choice is selected
        if self.emp_designation != "Other":
            self.emp_custom_designation = None

        if self.emp_work_time != "Other":
            self.emp_custom_work_time = None

        #  Generate QR Code & Barcode
        self.generate_qr_code()
        self.generate_barcode()

        super().save(*args, **kwargs)  # Call the original save method

    def __str__(self):
        return f"{self.emp_name} ({self.emp_id})"



class EmailLog(models.Model):
    emp_id = models.CharField(max_length=15)  # Employee ID
    emp_email = models.EmailField()  # Recipient Email
    sent_at = models.DateTimeField(default=now)  # Timestamp when sent
    status = models.CharField(max_length=10, choices=[('Success', 'Success'), ('Failed', 'Failed')], default='Success')
    error_message = models.TextField(blank=True, null=True)  # Store error if email fails

    def __str__(self):
        return f"Email to {self.emp_email} - {self.status} ({self.sent_at})"





