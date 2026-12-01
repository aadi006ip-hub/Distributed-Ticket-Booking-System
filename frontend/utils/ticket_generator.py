
from io import BytesIO

import qrcode

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.utils import simpleSplit


def generate_ticket(booking, movie, email):

    if booking["status"] != "CONFIRMED":
        raise ValueError("Booking is not confirmed")

    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=(600, 390)
    )

    pdf.setTitle("CineBook Ticket")

    booking_id = str(booking["id"])

    movie_name = movie.get("name", "Movie Ticket")

    cinema = movie.get("venue", "Cinema")

    seats = ", ".join(
        seat["seat_id"]
        for seat in booking["seats"]
    )

    amount = booking["amount_cents"] / 100

    # Background

    pdf.setFillColor(HexColor("#FFFFFF"))
    pdf.rect(0, 0, 600, 390, fill=1, stroke=0)

    # Header

    pdf.setFillColor(HexColor("#172033"))
    pdf.rect(0, 310, 600, 80, fill=1, stroke=0)

    pdf.setFillColor(HexColor("#FFFFFF"))
    pdf.setFont("Helvetica-Bold", 26)
    pdf.drawString(30, 350, "CINEBOOK")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(30, 330, "Your movie. Your seat.")

    pdf.setFillColor(HexColor("#86EFAC"))
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawRightString(570, 350, "CONFIRMED")

    # Movie details

    pdf.setFillColor(HexColor("#172033"))
    pdf.setFont("Helvetica-Bold", 20)

    for index, line in enumerate(
        simpleSplit(movie_name, "Helvetica-Bold", 20, 520)[:2]
    ):
        pdf.drawString(30, 280 - index * 23, line)

    pdf.setFont("Helvetica", 12)
    pdf.drawString(30, 230, f"Cinema: {cinema}")

    pdf.setStrokeColor(HexColor("#CBD5E1"))
    pdf.line(30, 215, 570, 215)

    # Ticket details

    pdf.setFont("Helvetica", 11)

    details = [
        f"Customer: {email}",
        f"Show ID: {booking['show_id']}",
        f"Seats: {seats}",
        f"Amount Paid: INR {amount:,.2f}",
        "Payment: Successful (Simulation)"
    ]

    y = 193

    for detail in details:
        lines = simpleSplit(
            detail, "Helvetica", 11, 360
        )

        for line in lines:
            pdf.drawString(30, y, line)
            y -= 15

        y -= 5

    # Generate QR code

    qr = qrcode.make(
        f"CINEBOOK:{booking_id}"
    )

    qr_buffer = BytesIO()

    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    pdf.drawImage(
        ImageReader(qr_buffer),
        440,
        92,
        width=115,
        height=115
    )

    pdf.setFont("Helvetica", 9)
    pdf.drawCentredString(
        497, 80, "Booking Reference"
    )

    # Booking ID

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(30, 64, "Booking ID:")

    pdf.setFont("Helvetica", 9)
    pdf.drawString(30, 48, booking_id)

    # Footer

    pdf.setFillColor(HexColor("#F1F5F9"))
    pdf.rect(0, 0, 600, 32, fill=1, stroke=0)

    pdf.setFillColor(HexColor("#475569"))
    pdf.setFont("Helvetica", 9)

    pdf.drawCentredString(
        300,
        12,
        "DEMO TICKET - NOT VALID FOR ACTUAL ADMISSION"
    )

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    return buffer.getvalue()
