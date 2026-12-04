#!/usr/bin/env python3
"""Extract equations from UMAPE PDF for verification audit."""

import pdfplumber
import sys

# Fix encoding for Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

pdf_path = r"C:\Users\JOYNU\Downloads\umape_implementaton\UMAPE_A_UAV-Assisted_Secure_Mutual_Authentication_Protocol_Using_Edge-Computing_for_Enhanced_IoV_Systems.pdf"

def extract_pdf_content():
    """Extract specific sections about registration and authentication."""
    with pdfplumber.open(pdf_path) as pdf:
        print(f"Total pages: {len(pdf.pages)}\n")
        
        # Extract specific key pages
        key_pages = {
            3: "Vehicle/RSU/UAV Registration Phase",
            4: "Authentication Protocol Steps",
            5: "Authentication Protocol Steps (continued)",
            6: "Security Analysis",
        }
        
        for target_page in key_pages:
            if target_page <= len(pdf.pages):
                page = pdf.pages[target_page - 1]  # 0-indexed
                text = page.extract_text()
                print(f"\n{'='*80}")
                print(f"PAGE {target_page}: {key_pages[target_page]}")
                print(f"{'='*80}")
                print(text)
                print("\n")

if __name__ == "__main__":
    extract_pdf_content()
