import os
from reportlab.lib.pagesizes import letter # type: ignore
from reportlab.pdfgen import canvas # type: ignore
from reportlab.lib.colors import Color, HexColor # type: ignore
from reportlab.lib.units import inch # type: ignore

def generate_medical_report(patient, collector, logo_path, output_path):
    """
    Generates a high-fidelity medical invoice-style PDF report.
    patient: The Patient model instance.
    collector: The Collector/Doctor instance.
    logo_path: Path to the official logo for watermarking.
    output_path: Where to save the temporary PDF.
    """
    try:
        c = canvas.Canvas(output_path, pagesize=letter)
        width, height = letter
        
        # Colors from the user's template
        primary_blue = HexColor("#4f46e5") # A nice professional indigo/blue
        secondary_blue = HexColor("#1e1b4b")
        text_gray = HexColor("#64748b")
        
        # 1. TOP HEADER BAR
        c.setFillColor(primary_blue)
        c.rect(0, height - 0.6*inch, width, 0.6*inch, fill=1)
        c.setFillColor(Color(1, 1, 1))
        c.setFont("Helvetica-Bold", 18)
        c.drawCentredString(width/2, height - 0.4*inch, "TAX INVOICE")
        
        # 2. MEDICAL INVOICE TITLE
        c.setFillColor(primary_blue)
        c.setFont("Helvetica-Bold", 24)
        c.drawCentredString(width/2, height - 1.2*inch, "MEDICAL INVOICE")
        
        # 3. INSTITUTION DETAILS
        c.setFillColor(secondary_blue)
        c.setFont("Helvetica", 10)
        c.drawCentredString(width/2, height - 1.5*inch, "Address: Church Street Bengaluru")
        c.drawCentredString(width/2, height - 1.7*inch, "Phone no: +91-1075314648 +91-8029924749")
        
        # 4. PARTY DETAILS SECTION
        c.setFillColor(HexColor("#f1f5f9"))
        c.rect(0.5*inch, height - 2.1*inch, width - 1*inch, 0.3*inch, fill=1)
        c.setFillColor(secondary_blue)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(0.6*inch, height - 2.*inch, "Party's Name")
        
        c.setFillColor(Color(0,0,0))
        c.setFont("Helvetica", 11)
        y = height - 2.4*inch
        c.drawString(0.6*inch, y, f"Name: {patient.name}"); y -= 0.2*inch
        c.drawString(0.6*inch, y, f"Address: {patient.contact_info}"); y -= 0.2*inch
        c.drawString(0.6*inch, y, f"GSTIN NO: {collector.license_id if hasattr(collector, 'license_id') else 'SECURE-NODE-24'}")
        
        # 5. TABLE HEADER
        y = height - 3.2*inch
        c.setFillColor(primary_blue)
        c.rect(0.5*inch, y, width - 1*inch, 0.35*inch, fill=1)
        c.setFillColor(Color(1, 1, 1))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(0.6*inch, y + 0.12*inch, "S.No")
        c.drawString(1.2*inch, y + 0.12*inch, "Items / Procedure")
        c.drawString(3.5*inch, y + 0.12*inch, "HSN")
        c.drawString(4.5*inch, y + 0.12*inch, "RATE")
        c.drawString(5.5*inch, y + 0.12*inch, "MRP")
        c.drawString(6.5*inch, y + 0.12*inch, "TAX")
        c.drawString(7.5*inch, y + 0.12*inch, "Amount")
        
        # 6. TABLE CONTENT (Medical History Mapping)
        y -= 0.4*inch
        c.setFillColor(Color(0,0,0))
        c.setFont("Helvetica", 10)
        history = patient.medical_history.split('\n') if patient.medical_history else ["General Diagnosis"]
        for i, item in enumerate(history[:10]): # Limit to 10 lines for layout
             c.drawString(0.6*inch, y, f"{i+1}.")
             c.drawString(1.2*inch, y, item.strip()[:40])
             c.drawString(3.5*inch, y, f"{1000 + i}")
             c.drawString(4.5*inch, y, "xxxx")
             c.drawString(5.5*inch, y, "xxxx")
             c.drawString(6.5*inch, y, "xxxx")
             c.drawString(7.5*inch, y, "xxxx")
             y -= 0.3*inch
        
        # 7. SUB TOTAL BAR
        y_bot = 2.5*inch
        c.setFillColor(primary_blue)
        c.rect(0.5*inch, y_bot, width - 1*inch, 0.35*inch, fill=1)
        c.setFillColor(Color(1,1,1))
        c.drawString(0.6*inch, y_bot + 0.12*inch, "Sub Total")
        c.drawRightString(width - 0.6*inch, y_bot + 0.12*inch, "xxxx")
        
        # 8. FOOTER BOXES
        y_bot -= 1.2*inch
        c.setStrokeColor(text_gray)
        c.rect(0.5*inch, y_bot, 4*inch, 1*inch) # Amount in words / Terms
        c.rect(4.5*inch, y_bot, width - 5*inch, 1*inch) # Seal & Signature
        
        c.setFillColor(Color(0,0,0))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(0.6*inch, y_bot + 0.85*inch, "Amount in words:")
        c.drawString(0.6*inch, y_bot + 0.2*inch, "Terms and Conditions")
        
        c.drawCentredString(width - 1.25*inch, y_bot + 0.15*inch, "Seal & Signature")
        
        # 9. WATERMARK (Centered and Straight)
        if logo_path and os.path.exists(logo_path):
            from PIL import Image
            from io import BytesIO
            
            # Process logo to remove background (white/near-white noise)
            wm_img = Image.open(logo_path).convert("RGBA")
            datas = wm_img.getdata()
            newData = []
            for item in datas:
                # If pixel is near-white (threshold 190), make it transparent
                if item[0] > 190 and item[1] > 190 and item[2] > 190:
                    newData.append((255, 255, 255, 0))
                else:
                    newData.append(item)
            wm_img.putdata(newData)
            
            # Save processed image to buffer for ReportLab
            img_buffer = BytesIO()
            wm_img.save(img_buffer, format="PNG")
            img_buffer.seek(0)
            
            from reportlab.lib.utils import ImageReader # type: ignore
            logo_reader = ImageReader(img_buffer)
            
            logo_w = 4*inch
            logo_h = (logo_w * wm_img.height) / wm_img.width
            c.setFillAlpha(0.08) # More subtle watermark for better background visibility
            c.drawImage(logo_reader, (width - logo_w)/2, (height - logo_h)/2, width=logo_w, height=logo_h, mask='auto', preserveAspectRatio=True)
            
        c.save()
        return True
    except Exception as e:
        print(f"Report Generation Error: {e}")
        return False
