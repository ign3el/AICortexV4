import os

# Clear output file
open("pdf_content_utf8.txt", "w", encoding="utf-8").close()

files = [
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\2024 RTLS Asset Tagging.pdf",
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\Asset Tagging Implementation Overview.pdf",
    r"C:\Users\sahte\Desktop\CCAD Dashboard\Training Docs\Cleveland Clinic Training_.pdf"
]

for file_path in files:
    print(f"\n--- START FILE: {os.path.basename(file_path)} ---")
    try:
        reader = pypdf.PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        with open("pdf_content_utf8.txt", "a", encoding="utf-8") as f:
            f.write(f"\n--- START FILE: {os.path.basename(file_path)} ---\n")
            f.write(text)
            f.write(f"\n--- END FILE: {os.path.basename(file_path)} ---\n")
    except Exception as e:
        with open("pdf_content_utf8.txt", "a", encoding="utf-8") as f:
            f.write(f"Error reading {file_path}: {e}\n")
    print(f"--- END FILE: {os.path.basename(file_path)} ---")
