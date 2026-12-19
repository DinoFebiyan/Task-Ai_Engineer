import base64
import pymupdf
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0)

def parse_pdf(data_pdf: bytes, nama_file: str, halaman_uji: list[int] = None
) -> list[Document]:
    doc = pymupdf.open(stream=data_pdf, filetype="pdf")
    docs = []

    prompt = (
        "Ekstrak SELURUH informasi dari halaman laporan keuangan ini secara lengkap dan akurat dalam Bahasa Indonesia:\n"
        "1. TEKS & POIN BERNOMOR: Salin semua paragraf dan daftar bernomor secara utuh.\n"
        "2. TABEL: Konversi tabel ke format Markdown Table sesuai kolom tahun (2023, 2024, 2025) dan Pertumbuhan (Nominal & %).\n"
        "3. GRAFIK / DONUT CHART: Tuliskan judul grafik, kategori legenda (cocokkan dengan narasi di halaman ini jika terpotong), serta sebutkan semua angka persentase tahun 2024 dan 2025 secara eksplisit.\n"
        "4. INFOGRAFIS / DIAGRAM ALUR: Jelaskan langkah berurutan sesuai arah panah dan salin semua kontak/saluran layanan yang tertera."
    )

    total_halaman = len(doc)
    indeks_target = [hal - 1 for hal in halaman_uji] if halaman_uji else range(total_halaman)

    for indeks_halaman in indeks_target:
        nomor_halaman_pdf = indeks_halaman + 1
        halaman = doc.load_page(indeks_halaman)
        gambar_halaman = halaman.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5))
        gambar_base64 = base64.b64encode(gambar_halaman.tobytes("png")).decode("utf-8")

        req = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{gambar_base64}"}},
            ]
        )
        respons = llm.invoke([req])
        hasil_teks = respons.text
        isi_terformat = f"[Sumber: {nama_file} | Halaman PDF: {nomor_halaman_pdf}]\n\n{hasil_teks}"

        docs.append(
            Document(
                page_content=isi_terformat,
                metadata={
                    "sumber": nama_file,
                    "halaman_pdf": nomor_halaman_pdf,
                    "total_halaman": total_halaman,
                },
            )
        )
        print(f"[OK] Halaman {nomor_halaman_pdf}/{total_halaman} selesai diparsing.")

    return docs

if __name__ == "__main__":
    nama_file_pdf = "Laporan Keuangan Bank Mandiri 2025.pdf"
    with open(nama_file_pdf, "rb") as file:
        hasil = parse_pdf(file.read(), nama_file_pdf, halaman_uji=[4, 6])

    for doc in hasil:
        print("\n" + "=" * 50)
        print(f"METADATA: {doc.metadata}")
        print(doc.page_content)