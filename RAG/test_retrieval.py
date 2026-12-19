from embedding_db import get_from_db

db = get_from_db()

pertanyaan = "Apa saja saluran pengaduan yang disediakan oleh Bank Mandiri?"

hasil = db.similarity_search(
    pertanyaan,
    k=2
)

for hasil in hasil:
    print(f"\nHalaman: {hasil.metadata['halaman_pdf']}")
    print(hasil.page_content)