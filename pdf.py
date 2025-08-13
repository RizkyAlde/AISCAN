import streamlit as st
import pytesseract
import os
import tempfile
import pandas as pd
from pdf2image import convert_from_path
from PyPDF2 import PdfMerger
from PIL import Image
import re

# Pastikan path Tesseract benar (Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
os.environ['TESSDATA_PREFIX'] = r"C:\Program Files\Tesseract-OCR\tessdata"

st.title("📄 OCR PDF - Ekstrak Data & Buat PDF Searchable")

uploaded_file = st.file_uploader("Upload file PDF", type=["pdf"])

if uploaded_file is not None:
    with tempfile.TemporaryDirectory() as temp_dir:
        pdf_path = os.path.join(temp_dir, uploaded_file.name)
        
        # Simpan PDF yang diupload
        with open(pdf_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        st.info("🔄 Mengubah PDF menjadi gambar...")
        images = convert_from_path(pdf_path, dpi=200)

        all_data = []
        pdf_merger = PdfMerger()

        for page_num, img in enumerate(images, start=1):
            st.write(f"📄 Memproses halaman {page_num}...")

            # OCR untuk teks
            text = pytesseract.image_to_string(img, lang="ind")

            # Ekstrak informasi dari teks (regex bisa disesuaikan sesuai format dokumen)
            nama = re.search(r"Nama Pelanggan\s*:\s*(.+)", text)
            alamat = re.search(r"Alamat\s*:\s*(.+)", text)
            kel_kec = re.search(r"(Kelurahan|Desa|Kecamatan)\s*:\s*(.+)", text)
            kota_kab = re.search(r"(Kota|Kabupaten)\s*:\s*(.+)", text)
            no_hp = re.search(r"(?:No.?HP|WhatsApp)\s*:\s*(\+?\d+)", text)
            status = re.search(r"Status\s*:\s*(.+)", text)
            nik = re.search(r"\b\d{16}\b", text)  # Ambil NIK (16 digit)

            all_data.append({
                "Nama": nama.group(1).strip() if nama else "",
                "Alamat": alamat.group(1).strip() if alamat else "",
                "Kelurahan/Kecamatan": kel_kec.group(2).strip() if kel_kec else "",
                "Kota/Kabupaten": kota_kab.group(2).strip() if kota_kab else "",
                "No HP/WA": no_hp.group(1).strip() if no_hp else "",
                "Status Verifikasi": status.group(1).strip() if status else "",
                "NIK": nik.group(0) if nik else ""
            })

            # OCR ke PDF searchable
            pdf_bytes = pytesseract.image_to_pdf_or_hocr(img, lang="ind", extension='pdf')
            temp_pdf_path = os.path.join(temp_dir, f"page_{page_num}.pdf")
            with open(temp_pdf_path, "wb") as f:
                f.write(pdf_bytes)
            pdf_merger.append(temp_pdf_path)

        # Simpan Excel
        df = pd.DataFrame(all_data)
        excel_path = os.path.join(temp_dir, "data_pelanggan.xlsx")
        df.to_excel(excel_path, index=False)

        # Simpan PDF searchable
        searchable_pdf_path = os.path.join(temp_dir, "output_searchable.pdf")
        with open(searchable_pdf_path, "wb") as f:
            pdf_merger.write(f)

        # Download button untuk Excel & PDF
        with open(excel_path, "rb") as f:
            st.download_button("📥 Download Data Excel", f, file_name="data_pelanggan.xlsx")

        with open(searchable_pdf_path, "rb") as f:
            st.download_button("📥 Download PDF Searchable", f, file_name="output_searchable.pdf")

        st.success("✅ Proses selesai!")
