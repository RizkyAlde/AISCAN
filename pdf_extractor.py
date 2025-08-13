import streamlit as st
import pandas as pd
import pytesseract
from PyPDF2 import PdfReader
from pdf2image import convert_from_path
import tempfile
import os
import re
import cv2
from fuzzywuzzy import fuzz
import numpy as np


# Path Tesseract (hanya untuk Windows, sesuaikan path di PC kamu)
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ==== Fungsi Image Preprocessing ====
def preprocess_image(pil_image):
    img = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh

# ==== Fungsi OCR ====
def extract_text(pil_image):
    processed = preprocess_image(pil_image)
    text = pytesseract.image_to_string(processed, lang='ind')
    return text

# ==== Fungsi Parsing Slide 1 ====
def parse_slide1(text):
    data = {
        "Nama Pelanggan": "",
        "Alamat": "",
        "Kelurahan/Kecamatan": "",
        "Kota/Kabupaten": "",
        "No HP/WA": "",
        "Status Verifikasi": ""
    }
    # Regex untuk ambil data
    nama = re.search(r"Nama\s*:\s*(.*)", text, re.IGNORECASE)
    alamat = re.search(r"Alamat\s*:\s*(.*)", text, re.IGNORECASE)
    kelurahan = re.search(r"(Kelurahan|Kecamatan)\s*:\s*(.*)", text, re.IGNORECASE)
    kota = re.search(r"(Kota|Kabupaten)\s*:\s*(.*)", text, re.IGNORECASE)
    no_hp = re.search(r"(No HP|WA|No WA)\s*:\s*(.*)", text, re.IGNORECASE)
    status = re.search(r"Status\s*Verifikasi\s*:\s*(.*)", text, re.IGNORECASE)

    if nama: data["Nama Pelanggan"] = nama.group(1).strip()
    if alamat: data["Alamat"] = alamat.group(1).strip()
    if kelurahan: data["Kelurahan/Kecamatan"] = kelurahan.group(2).strip()
    if kota: data["Kota/Kabupaten"] = kota.group(2).strip()
    if no_hp: data["No HP/WA"] = no_hp.group(2).strip() if no_hp.lastindex >= 2 else no_hp.group(1).strip()
    if status: data["Status Verifikasi"] = status.group(1).strip()

    return data

# ==== Fungsi Parsing Slide 2 (NIK) ====
def parse_slide2(text, target_name):
    nik_match = re.search(r"\b\d{16}\b", text)
    nik = nik_match.group(0) if nik_match else ""

    # Cek kesamaan nama
    best_match_score = fuzz.token_sort_ratio(target_name.lower(), text.lower())
    if best_match_score >= 70:  # threshold kecocokan nama
        return nik
    else:
        return ""

# ==== Streamlit App ====
st.title("📄 PDF to Excel - Extract Customer & NIK")

uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])

if uploaded_file:
    temp_dir = tempfile.mkdtemp()
    pdf_path = os.path.join(temp_dir, uploaded_file.name)
    with open(pdf_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    images = convert_from_path(pdf_path)
    data_rows = []

    for i in range(0, len(images), 2):
        slide1_text = extract_text(images[i]) if i < len(images) else ""
        slide2_text = extract_text(images[i+1]) if (i+1) < len(images) else ""

        slide1_data = parse_slide1(slide1_text)
        nik = parse_slide2(slide2_text, slide1_data["Nama Pelanggan"])
        slide1_data["NIK"] = nik
        data_rows.append(slide1_data)

    df = pd.DataFrame(data_rows)
    st.dataframe(df)

    excel_path = os.path.join(temp_dir, "result.xlsx")
    df.to_excel(excel_path, index=False)
    with open(excel_path, "rb") as f:
        st.download_button(
            label="📥 Download Excel",
            data=f,
            file_name="extracted_data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
