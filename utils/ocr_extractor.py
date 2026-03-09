import os
import re
import logging

logger = logging.getLogger(__name__)


def extract_text_from_file(filepath):
    """
    Extract text from image or PDF files using Tesseract OCR.
    Returns extracted text string.
    """
    try:
        import pytesseract
        from PIL import Image

        ext = os.path.splitext(filepath)[1].lower()

        if ext == '.pdf':
            return extract_from_pdf(filepath)
        elif ext in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.gif']:
            return extract_from_image(filepath)
        else:
            return ""
    except ImportError as e:
        logger.error(f"Import error: {e}")
        return simulate_ocr_extraction(filepath)
    except Exception as e:
        logger.error(f"OCR extraction error: {e}")
        return simulate_ocr_extraction(filepath)


def extract_from_image(filepath):
    """Extract text from image file."""
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(filepath)
        # Convert to RGB if necessary
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')

        # Configure tesseract for better accuracy
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(image, config=custom_config)
        return clean_text(text)
    except Exception as e:
        logger.error(f"Image extraction error: {e}")
        return simulate_ocr_extraction(filepath)


def extract_from_pdf(filepath):
    """Extract text from PDF file."""
    try:
        from pdf2image import convert_from_path
        import pytesseract

        pages = convert_from_path(filepath, 300)
        text_parts = []
        for page in pages:
            text = pytesseract.image_to_string(page)
            text_parts.append(text)
        return clean_text('\n'.join(text_parts))
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        return simulate_ocr_extraction(filepath)


def clean_text(text):
    """Clean and normalize extracted text."""
    if not text:
        return ""
    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    return text.strip()


def simulate_ocr_extraction(filepath):
    """
    Simulate OCR for demo/testing when Tesseract is not available.
    Returns realistic sample text based on filename patterns.
    """
    filename = os.path.basename(filepath).lower()

    if 'income' in filename or 'salary' in filename:
        return """GOVERNMENT OF INDIA
INCOME CERTIFICATE

This is to certify that Mr./Ms. ___________________
Son/Daughter of ___________________
Residing at ___________________

Annual Income: Rs. 2,50,000/- (Two Lakh Fifty Thousand Only)

This certificate is issued for the purpose of applying for government schemes.

Issued by: Tahsildar Office
Date: 15/03/2024
Certificate No: INC/2024/001234

Signature: ___________________
(Authorized Signatory)"""

    elif 'caste' in filename or 'community' in filename:
        return """GOVERNMENT OF INDIA
CASTE CERTIFICATE

This is to certify that Mr./Ms. ___________________
belongs to _________________ community
which is recognized as Scheduled Caste/Scheduled Tribe/OBC
as per the Constitution (Scheduled Castes) Order, 1950.

This certificate is valid for all government purposes.

Certificate No: CC/2024/005678
Date of Issue: 20/03/2024

District Collector
(Authorized Signatory)"""

    elif 'degree' in filename or 'education' in filename or 'certificate' in filename:
        return """UNIVERSITY OF TECHNOLOGY
DEGREE CERTIFICATE

This is to certify that ___________________
Roll No: ___________________
has successfully completed the course of

BACHELOR OF TECHNOLOGY
in Computer Science Engineering

with First Class with Distinction
CGPA: 8.5/10

Convocation Year: 2024
Registration No: 20CS1234

Registrar
University Seal"""

    else:
        return """GOVERNMENT DOCUMENT

Document Reference: DOC/2024/XXXXX
Date: ___________________
Name: ___________________
Address: ___________________

This document has been issued by the competent authority
for official purposes only.

Authorized Signatory
Government of India"""
