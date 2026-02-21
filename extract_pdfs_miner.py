from pdfminer.high_level import extract_text
import os

# Clear output file
open("pdf_content_utf8.txt", "w", encoding="utf-8").close()

files = [
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\2024 RTLS Asset Tagging.pdf",
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\Asset Tagging Implementation Overview.pdf",
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\Cleveland Clinic Training_.pdf"
]

for file_path in files:
    try:
        print(f"Processing {file_path}...")
        text = extract_text(file_path)
        with open("pdf_content_utf8.txt", "a", encoding="utf-8") as f:
            f.write(f"\n--- START FILE: {os.path.basename(file_path)} ---\n")
            f.write(text)
            f.write(f"\n--- END FILE: {os.path.basename(file_path)} ---\n")
        print(f"Done with {file_path}")
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        with open("pdf_content_utf8.txt", "a", encoding="utf-8") as f:
            f.write(f"Error reading {file_path}: {e}\n")
