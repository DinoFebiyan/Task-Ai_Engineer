import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from parser import parse_pdf
from chunker import chunk_docs
from embedding_db import store_to_db, db_dir
from rag_graph import jawab_pertanyaan

app = FastAPI(
    title="Multimodal RAG PDF",
    description="End-to-End RAG PDF teks/tabel/grafik dengan validasi otomatis",
    version="1.0.0"
)

class req(BaseModel):
    pertanyaan: str = Field(..., example="Laporan posisi keuangan Bank Mandiri menujukkan apa?")

@app.get("/", summary="Health Check")
def root():
    return {"status": "online", "url api": "/docs", "upload pdf": "/ingestion", "kirim pertanyaan": "/query"}

@app.post("/ingestion", summary="Upload & Proses File PDF")
async def ingest(file: UploadFile = File(..., description="Upload file PDF")):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File harus berformat .pdf")
    try:
        data_pdf = await file.read()
        raw_file = parse_pdf(data_pdf, file.filename)
        chunks = chunk_docs(raw_file)
        store_to_db(chunks)

        return {
            "status": "berhasil",
            "nama file": file.filename,
            "total halaman yang diproses": len(raw_file),
            "total chunks yang tersimpan": len(chunks)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail= "Terjadi kesalahan saat memproses file PDF")

@app.post("/query", summary="Jawab Pertanyaan")
async def query(req: req):
    if not os.path.exists(db_dir):
        raise HTTPException(status_code=400, detail="Vector DB masih kosong. Jalankan /ingestion terlebih dahulu.")
    try:
        return jawab_pertanyaan(pertanyaan=req.pertanyaan)
    except Exception as e:
        raise HTTPException(status_code=500, detail= "Terjadi kesalahan saat menjawab pertanyaan")