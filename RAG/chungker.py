from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
from parser import parse_pdf

def chunk_docs(docs: list[Document]) -> list[Document]:
    header = [
        ("###", "bagian"),
        ("####", "sub_bagian"),
    ]

    Markdown_Splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=header,
        strip_headers=False
    )

    Character_Splitter = RecursiveCharacterTextSplitter(
        chunk_size=1800,
        chunk_overlap=300,
        separators=["\n\n", "\n", " ", ""]
    )

    hasil_akhir_chunks = []

    for doc in docs:
        First_Chunk = Markdown_Splitter.split_text(doc.page_content)
        Second_Chunk = Character_Splitter.split_documents(First_Chunk)

        for Chunk in Second_Chunk:
            Hasil_Chunk = Chunk.page_content.strip()

            if not Hasil_Chunk:
                continue

            metadata_gabungan = {**doc.metadata, **Chunk.metadata}
            halaman = metadata_gabungan.get("halaman_pdf")
            sumber = metadata_gabungan.get("sumber")

            if not Hasil_Chunk.startswith("[Sumber:"):
                Chunk.page_content = f"[Sumber: {sumber} | Halaman PDF: {halaman}]\n{Hasil_Chunk}"
            else:
                Chunk.page_content = Hasil_Chunk

            Chunk.metadata = metadata_gabungan
            hasil_akhir_chunks.append(Chunk)

    print(f"[OK] {len(docs)} halaman dipecah menjadi {len(hasil_akhir_chunks)}")
    return hasil_akhir_chunks

if __name__ == "__main__":
    nama_file_pdf = "Laporan Keuangan Bank Mandiri 2025.pdf"

    with open(nama_file_pdf, "rb") as berkas:
        Parsing_Doc = parse_pdf(berkas.read(),nama_file_pdf,halaman_uji=[4, 7])

    Chunks = chunk_docs(Parsing_Doc)

    for i, Chunk in enumerate(Chunks, start=1):
        print("\n" + "=" * 50)
        print(f"CHUNK KE-{i}")
        print(f"Jumlah karakter: {len(Chunk.page_content)}")
        print(f"Metadata: {Chunk.metadata}")
        print(f"Isi:\n{Chunk.page_content}")