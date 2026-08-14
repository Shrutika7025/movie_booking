import os
import qrcode
from io import BytesIO
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle


def generate_ticket_pdf(booking):
    """
    Generate a professional PDF ticket for a booking.
    Returns the file path of the generated PDF.
    """
    # Create tickets directory if not exists
    tickets_dir = os.path.join(settings.BASE_DIR, 'tickets')
    os.makedirs(tickets_dir, exist_ok=True)
    
    filename = f"ticket_{booking.booking_id}.pdf"
    filepath = os.path.join(tickets_dir, filename)
    
    # Create PDF
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50
    )
    
    # Get styles
    styles = getSampleStyleSheet()
    elements = []
    
    # Header
    header_style = styles['Heading1']
    header_style.textColor = HexColor('#e94560')
    header_style.alignment = 1  # Center
    elements.append(Paragraph("MOVIEBOOK", header_style))
    elements.append(Spacer(1, 10))
    
    # Ticket Title
    title_style = styles['Heading2']
    title_style.alignment = 1
    elements.append(Paragraph("MOVIE TICKET", title_style))
    elements.append(Spacer(1, 20))
    
    # Booking ID
    booking_style = styles['Normal']
    booking_style.alignment = 1
    elements.append(Paragraph(f"<b>Booking ID:</b> {booking.booking_id}", booking_style))
    elements.append(Spacer(1, 20))
    
    # Movie Details Table
    movie_data = [
        ['Movie', booking.show.movie.title],
        ['Theater', booking.show.screen.theater.name],
        ['Screen', booking.show.screen.name],
        ['Date', booking.show.show_time.strftime('%B %d, %Y')],
        ['Time', booking.show.show_time.strftime('%I:%M %p')],
        ['Duration', f"{booking.show.movie.duration} minutes"],
    ]
    
    movie_table = Table(movie_data, colWidths=[2*inch, 4*inch])
    movie_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (0, -1), HexColor('#ffffff')),
        ('BACKGROUND', (1, 0), (1, -1), HexColor('#f5f5f5')),
        ('TEXTCOLOR', (1, 0), (1, -1), HexColor('#000000')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(movie_table)
    elements.append(Spacer(1, 20))
    
    # Seats Details
    seats = [f"{bs.seat.row}{bs.seat.number} ({bs.seat.seat_type.upper()})" for bs in booking.booking_seats.all()]
    seats_str = ", ".join(seats)
    
    seats_data = [
        ['Seats', seats_str],
        ['Total Amount', f"₹{booking.total_amount}"],
        ['Status', booking.status.upper()],
    ]
    
    seats_table = Table(seats_data, colWidths=[2*inch, 4*inch])
    seats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (0, -1), HexColor('#ffffff')),
        ('BACKGROUND', (1, 0), (1, -1), HexColor('#f5f5f5')),
        ('TEXTCOLOR', (1, 0), (1, -1), HexColor('#000000')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(seats_table)
    elements.append(Spacer(1, 30))
    
    # Generate QR Code
    qr_data = f"Booking:{booking.booking_id}|Movie:{booking.show.movie.title}|Theater:{booking.show.screen.theater.name}|Seats:{seats_str}"
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    # Save QR temporarily
    qr_path = os.path.join(tickets_dir, f"qr_{booking.booking_id}.png")
    with open(qr_path, 'wb') as f:
        f.write(qr_buffer.getvalue())
    
    # Add QR Code to PDF
    qr_image = Image(qr_path, width=1.5*inch, height=1.5*inch)
    qr_data = [['Scan for Verification', qr_image]]
    qr_table = Table(qr_data, colWidths=[3*inch, 3*inch])
    qr_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (0, 0), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(qr_table)
    elements.append(Spacer(1, 20))
    
    # Footer
    footer_style = styles['Normal']
    footer_style.alignment = 1
    footer_style.fontSize = 9
    footer_style.textColor = HexColor('#666666')
    elements.append(Paragraph("This is a computer-generated ticket. Please carry a valid ID for verification.", footer_style))
    elements.append(Spacer(1, 5))
    elements.append(Paragraph("For support, contact support@moviebook.com", footer_style))
    
    # Build PDF
    doc.build(elements)
    
    # Clean up QR temp file
    if os.path.exists(qr_path):
        os.remove(qr_path)
    
    return filepath