from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from parser import parse_pdf
from chunker import chunk_docs

load_dotenv()

db_dir = "./dbvector"
Collection_Name = "laporan_keuangan_bank_mandiri_2025"
embedding_model = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")

def store_to_db(Chunks: list[Document]) -> Chroma:
    db_vektor = Chroma(
        collection_name=Collection_Name,
        persist_directory=db_dir,
        embedding_function=embedding_model
    )

    if not Chunks:
        return db_vektor

    nama_file = Chunks[0].metadata.get("sumber")

    if nama_file:
        data_lama = db_vektor.get(where={"sumber": nama_file})

        if data_lama["ids"]:
            db_vektor.delete(ids=data_lama["ids"])
            print(f"[INFO] Chunk lama dari file '{nama_file}' telah dihapus dari ChromaDB ({db_dir}).")

    db_vektor.add_documents(Chunks)
    print(f"[OK] {len(Chunks)} chunks berhasil disimpan ke ChromaDB ({db_dir}).")
    return db_vektor

def get_from_db() -> Chroma:
    return Chroma(
        collection_name=Collection_Name,
        persist_directory=db_dir,
        embedding_function=embedding_model
    )

if __name__ == "__main__":
    nama_file_pdf = "Laporan Keuangan Bank Mandiri 2025.pdf"
    with open(nama_file_pdf, "rb") as file:
        Parsing_Doc = parse_pdf(file.read(), nama_file_pdf)
    Chunks = chunk_docs(Parsing_Doc)
    db = store_to_db(Chunks)

    search_results = db.similarity_search("pertumbuhan kredit sektor tambang dan konstruksi", k=2)
    for hasil in search_results:
        print(f"\nDitemukan di Halaman PDF: {hasil.metadata['halaman_pdf']}")
        print(hasil.page_content)