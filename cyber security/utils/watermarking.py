import cv2 # type: ignore
import numpy as np # type: ignore
import hashlib
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter # type: ignore
from itertools import islice
import os

class WatermarkManager:
    def __init__(self, key=None):
        """
        Initialize Watermark Manager.
        key: Optional secret key for LSB shuffling (invisible watermark).
        """
        self.key = key

    # ==========================================
    # 1. VISIBLE WATERMARK (Overlay with Opacity)
    # ==========================================
    def add_visible_watermark(self, input_path, text, output_path, opacity=60, logo_path=None): 
        """
        Adds a semi-transparent logo and diagonal text watermark centered on the image.
        Uses the provided logo_path if available for hospital branding.
        """
        try:
            # Open the original image
            base_image = Image.open(input_path).convert("RGBA")
            width, height = base_image.size
            
            # Create a transparent overlay
            diagonal_length = int(np.sqrt(width**2 + height**2))
            wm_layer = Image.new("RGBA", (diagonal_length, diagonal_length), (0, 0, 0, 0))
            draw = ImageDraw.Draw(wm_layer)
            
            # 1. Text Watermark is now disabled to show only the branding logo as per user request
            # Logic kept but commented out for future toggles
            # font_size = int(min(width, height) / 8) 
            # ... draw.text(...)
            
            cx, cy = diagonal_length // 2, diagonal_length // 2

            # 2. Draw Logo if provided
            if logo_path and os.path.exists(logo_path):
                # 1. Open and clean background from logo source first
                logo = Image.open(logo_path).convert("RGBA")
                logo = self._clean_logo(logo, threshold=190)

                # 2. Scale logo to be larger (1/2 of width or height)
                logo_w = int(min(width, height) / 1.8)
                logo_h = int(logo.height * (logo_w / logo.width))
                logo = logo.resize((logo_w, logo_h), Image.LANCZOS)
                
                # Apply opacity to logo (making it more subtle/watermark-like)
                # Default opacity for images is now 45 (approx 18%) for better visibility of background
                current_opacity = opacity if opacity != 60 else 45
                alpha = logo.split()[3]
                alpha = alpha.point(lambda p: int(p * (current_opacity / 255.0)))
                logo.putalpha(alpha)
                
                # Center logo on the base image
                lx = (width - logo_w) // 2
                ly = (height - logo_h) // 2
                
                # Create a layer the same size as base image
                final_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                final_layer.paste(logo, (lx, ly), logo)
            else:
                final_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))

            # Composite and save
            watermarked = Image.alpha_composite(base_image, final_layer)
            if output_path.lower().endswith('.jpg') or output_path.lower().endswith('.jpeg'):
                watermarked = watermarked.convert("RGB")
            watermarked.save(output_path)
            return True
            
        except Exception as e:
            print(f"Visible Watermark Error: {e}")
            return False

    def _clean_logo(self, logo, threshold=190):
        """
        Removes light-colored backgrounds from a logo image.
        threshold: pixel values above this are considered background.
        """
        logo = logo.convert("RGBA")
        datas = logo.getdata()
        newData = []
        for item in datas:
            # If the pixel is very bright (near white) or already transparent
            # we make it fully transparent (alpha=0).
            # This handles logos with subtle grey backgrounds or compression artifacts.
            # We use a lower threshold (190) to be more aggressive against background noise.
            if item[3] == 0:
                newData.append(item)
            elif item[0] > threshold and item[1] > threshold and item[2] > threshold:
                newData.append((255, 255, 255, 0))
            else:
                newData.append(item)
        logo.putdata(newData)
        return logo

    # (LSB methods remain unchanged...)
    def _text_to_binary(self, text):
        return ''.join(format(ord(char), '08b') for char in text)

    def _binary_to_text(self, binary_data):
        chars = [binary_data[i:i+8] for i in range(0, len(binary_data), 8)]
        text = ''
        for char in chars:
            if char == '11111110': break
            try: text += chr(int(char, 2))
            except: pass
        return text

    def _get_shuffled_indices(self, total_pixels: int, required_length: int) -> list[int]:
        indices = list(range(total_pixels))
        if self.key:
            seed = int(hashlib.sha256(self.key.encode()).hexdigest(), 16)
            random.seed(seed)
            random.shuffle(indices)
        return list(islice(indices, required_length))

    def embed_invisible_watermark(self, image_path, secret_message, output_path):
        try:
            img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
            if img is None: raise ValueError("Image read failed")
            flat_img = img.flatten()
            binary_message = self._text_to_binary(secret_message) + '11111110'
            if len(binary_message) > len(flat_img): raise ValueError("Capacity exceeded")
            indices = self._get_shuffled_indices(len(flat_img), len(binary_message))
            for i, bit in enumerate(binary_message):
                idx = indices[i]
                flat_img[idx] = (flat_img[idx] & 254) | int(bit)
            cv2.imwrite(output_path, flat_img.reshape(img.shape))
            return True
        except Exception as e:
            print(f"Invisible WM Error: {e}")
            return False

    def extract_invisible_watermark(self, image_path):
        try:
            img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
            if img is None: return "Read error"
            flat_img = img.flatten()
            indices = list(range(len(flat_img)))
            if self.key:
                random.seed(int(hashlib.sha256(self.key.encode()).hexdigest(), 16))
                random.shuffle(indices)
            binary_data, current_byte = [], []
            for idx in indices:
                current_byte.append(str(flat_img[idx] & 1))
                if len(current_byte) == 8:
                    byte = "".join(current_byte)
                    if byte == '11111110': break
                    binary_data.append(byte)
                    current_byte = []
                    if len(binary_data) > 10000: return "Ext failed"
            return self._binary_to_text("".join(binary_data))
        except Exception as e: return f"Error: {e}"

    # ==========================================
    # 3. PDF WATERMARK (Overlay)
    # ==========================================
    def add_pdf_watermark(self, input_path, text, output_path, opacity=0.5, logo_path=None):
        """
        Adds a diagonal logo and text watermark to a PDF file.
        """
        try:
            from pypdf import PdfReader, PdfWriter # type: ignore
            from reportlab.pdfgen import canvas # type: ignore
            from reportlab.lib.colors import Color # type: ignore
            from io import BytesIO
            
            if opacity > 1: opacity = opacity / 255.0

            reader = PdfReader(input_path)
            writer = PdfWriter()
            if not reader.pages: return False
            
            page_width = float(reader.pages[0].mediabox.width)
            page_height = float(reader.pages[0].mediabox.height)

            packet = BytesIO()
            c = canvas.Canvas(packet, pagesize=(page_width, page_height))
            
            # Setup watermark appearance
            c.saveState()
            
            # 1. Draw Image Logo if available
            if logo_path and os.path.exists(logo_path):
                # Process logo to remove background before adding to PDF
                from reportlab.lib.utils import ImageReader # type: ignore
                wm_img = Image.open(logo_path).convert("RGBA")
                wm_img = self._clean_logo(wm_img)
                
                img_buffer = BytesIO()
                wm_img.save(img_buffer, format="PNG")
                img_buffer.seek(0)
                logo_reader = ImageReader(img_buffer)

                logo_w = page_width / 2 # Larger logo
                logo_h = (logo_w * wm_img.height) / wm_img.width
                # Draw logo centered and straight
                c.setFillAlpha(opacity)
                c.drawImage(logo_reader, (page_width - logo_w)/2, (page_height - logo_h)/2, width=logo_w, height=logo_h, mask='auto', preserveAspectRatio=True)

            # 2. Text Watermark is now disabled
            # c.translate(page_width / 2, page_height / 2)
            # c.rotate(45)
            # c.drawCentredString(0, -20, text)
            
            c.restoreState()
            c.save()
            packet.seek(0)
            
            watermark_page = PdfReader(packet).pages[0]
            for page in reader.pages:
                page.merge_page(watermark_page)
                writer.add_page(page)

            with open(output_path, "wb") as f:
                writer.write(f)
            return True
        except Exception as e:
            print(f"PDF WM Error: {e}")
            return False

    # ==========================================
    # 4. DOCX WATERMARK (Header Text)
    # ==========================================
    def add_docx_watermark(self, input_path, text, output_path):
        """
        Adds a header watermark to DOCX (Diagonal background is complex in XML).
        """
        try:
            from docx import Document # type: ignore
            from docx.shared import Pt, RGBColor # type: ignore
            from docx.enum.text import WD_ALIGN_PARAGRAPH # type: ignore
            
            doc = Document(input_path)
            
            # Add to first section header (basic)
            section = doc.sections[0]
            header = section.header
            
            # Add paragraph
            # Check if paragraphs exist, or adding new might push content? 
            # Usually safe to just add or prepend.
            paragraph = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
            
            # Using run to style
            run = paragraph.add_run(f"\n[WATERMARK: {text}]")
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(150, 150, 150)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            
            doc.save(output_path)
            return True
            
        except Exception as e:
            print(f"DOCX Watermark Error: {e}")
            return False
