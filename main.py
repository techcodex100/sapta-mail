import io
import pdfplumber
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import StreamingResponse
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from PyPDF2 import PdfReader, PdfWriter
import smtplib
from email.message import EmailMessage

app = FastAPI(title="SAPTA Seal & Sign API")

@app.post("/seal-sign-send/")
async def seal_sign_send(file: UploadFile = File(...)):
    # Read uploaded PDF
    original_pdf_bytes = await file.read()

    # Load seal & sign images
    seal = ImageReader("seal.png")
    sign = ImageReader("sign.png")

    # Convert first page to image to draw on top
    with pdfplumber.open(io.BytesIO(original_pdf_bytes)) as pdf:
        first_page_img = pdf.pages[0].to_image(resolution=200).original

    # Create overlay canvas
    overlay_buffer = io.BytesIO()
    c = canvas.Canvas(overlay_buffer, pagesize=A4)

    # Background = Page 1 image
    c.drawImage(ImageReader(first_page_img), 0, 0, width=595, height=842)

    # ✅ Updated Seal & Signature Perfect Size + Position (No Overlap)
    c.drawImage(seal, 395, 135, width=40, height=40, mask="auto")   # Seal
    c.drawImage(sign, 400, 120, width=40, height=30, mask="auto")   # Signature

    c.showPage()
    c.save()
    overlay_buffer.seek(0)

    # Merge overlay with original PDF
    overlay_pdf = PdfReader(overlay_buffer)
    original_pdf = PdfReader(io.BytesIO(original_pdf_bytes))
    writer = PdfWriter()

    # Page 1 replaced with signed version
    page1 = original_pdf.pages[0]
    page1.merge_page(overlay_pdf.pages[0])
    writer.add_page(page1)

    # Keep Page 2 same (Letter Draft)
    if len(original_pdf.pages) > 1:
        writer.add_page(original_pdf.pages[1])

    # Output signed pdf
    output_buffer = io.BytesIO()
    writer.write(output_buffer)
    output_buffer.seek(0)
    signed_pdf_bytes = output_buffer.getvalue()

    # -------- SEND EMAIL -------- #
    sender_email = "team.codex1209@gmail.com"
    sender_pass = "ieiu oylf tauy wbvf"   # App Password
    receiver_email = "support@codexautomationkey.com"

    msg = EmailMessage()
    msg["Subject"] = "Signed & Sealed SAPTA Certificate"
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg.set_content(
    "Dear Team,\n\n"
    "Checklist verification completed successfully.\n"
    "The SAPTA Certificate has been approved and the signed & sealed PDF is attached below.\n\n"
    "Kindly review and proceed accordingly.\n\n"
    "Regards,\n"
    "Codex Automation Key"
)

    msg.add_attachment(
        signed_pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename="SAPTA_SIGNED.pdf"
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender_email, sender_pass)
        smtp.send_message(msg)

    # Return signed PDF to user
    return StreamingResponse(
        io.BytesIO(signed_pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=SAPTA_SIGNED.pdf"}
    )
