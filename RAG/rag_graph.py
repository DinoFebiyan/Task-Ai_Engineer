from typing import TypedDict, List
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from embedding_db import get_from_db

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

class StatusRAG(TypedDict):
    pertanyaan: str
    docs: List[Document]
    is_relevant: bool
    jawaban: str
    is_grounded: bool
    jumlah_percobaan: int

class HasilCekRelevansi(BaseModel):
    is_relevant: bool = Field(description="True jika dokumen yang disimpan relevan dengan pertanyaan yang diajukan, False jika tidak.")

class HasilEvaluasiJawaban(BaseModel):
    is_grounded: bool = Field(description="True jika seluruh fakta dan angka di jawaban didukung dokumen, False jika tidak.")

def get_docs(status: StatusRAG) -> dict:
    db_vektor = get_from_db()
    retriever = db_vektor.as_retriever(search_kwargs={"k": 2})
    results = retriever.invoke(status["pertanyaan"])
    return {"docs": results}

def cek_relevansi(status: StatusRAG) -> dict:
    joined_docs = "\n\n".join([doc.page_content for doc in status["docs"]])
    grader = llm.with_structured_output(HasilCekRelevansi)
    prompt = (
        "Periksa apakah potongan dokumen berikut memiliki informasi yang relevan untuk menjawab pertanyaan user berikut:\n"
        f"Pertanyaan: {status['pertanyaan']}\n\n"
        f"Dokumen:\n{joined_docs}"
    )
    hasil = grader.invoke(prompt)
    if not hasil.is_relevant:
        return {
            "is_relevant": False,
            "jawaban": "Maaf, saat ini belum ada informasi yang relevan untuk menjawab pertanyaan tersebut."
        }
    return {"is_relevant": True}

def generated_jawaban(status: StatusRAG) -> dict:
    docs = []
    for i, doc in enumerate(status["docs"], start=1):
        nomor_halaman = doc.metadata.get("halaman_pdf")
        docs.append(f"[Konteks #{i} - Halaman PDF {nomor_halaman}]\n{doc.page_content}")

    joined_docs = "\n\n---\n\n".join(docs)
    prompt = (
        "Jawab pertanyaan user berikutsecara akurat, lengkap, dan terstruktur HANYA berdasarkan konteks dokumen berikut.\n"
        "- Sertakan nominal, persentase, maupun poin peraturan secara utuh apabila ada.\n"
        "- Jangan menambahkan asumsi di luar dokumen.\n\n"
        f"KONTEKS:\n{joined_docs}\n\n"
        f"PERTANYAAN: {status['pertanyaan']}"
    )
    jawaban_llm = llm.invoke(prompt)
    hasil_jawaban = jawaban_llm.text
    return {
        "jawaban": hasil_jawaban,
        "jumlah_percobaan": status.get("jumlah_percobaan", 0) + 1
    }

def evaluasi_jawaban(status: StatusRAG) -> dict:
    joined_docs = "\n\n".join([doc.page_content for doc in status["docs"]])
    evaluator = llm.with_structured_output(HasilEvaluasiJawaban)
    prompt = (
        "Periksa apakah JAWABAN berikut 100% didukung oleh fakta dan angka yang tertulis di KONTEKS DOKUMEN.\n\n"
        f"KONTEKS DOKUMEN:\n{joined_docs}\n\n"
        f"JAWABAN:\n{status['jawaban']}"
    )
    hasil = evaluator.invoke(prompt)
    return {"is_grounded": hasil.is_grounded}

def route_relevant(status: StatusRAG) -> str:
    return "generate_jawaban" if status["is_relevant"] else END

def route_grounded(status: StatusRAG) -> str:
    if status["is_grounded"]:
        return END
    if status.get("jumlah_percobaan", 0) <= 1:
        return "generate_jawaban"
    return "jawaban_gagal"

def jawaban_gagal(status: StatusRAG) -> dict:
    return {
        "jawaban": "Maaf, pertanyaan yang Anda kirimkan tidak dapat dijawab secara akurat berdasarkan bukti di dalam dokumen."
    }

graph = StateGraph(StatusRAG)
graph.add_node("get_docs", get_docs)
graph.add_node("cek_relevansi", cek_relevansi)
graph.add_node("generate_jawaban", generated_jawaban)
graph.add_node("evaluasi_jawaban", evaluasi_jawaban)
graph.add_node("jawaban_gagal", jawaban_gagal)

graph.add_edge(START, "get_docs")
graph.add_edge("get_docs", "cek_relevansi")
graph.add_conditional_edges("cek_relevansi", route_relevant)
graph.add_edge("generate_jawaban", "evaluasi_jawaban")
graph.add_conditional_edges("evaluasi_jawaban", route_grounded)
graph.add_edge("jawaban_gagal", END)

graf_rag = graph.compile()

def jawab_pertanyaan(pertanyaan: str) -> dict:
    hasil = graf_rag.invoke({
        "pertanyaan": pertanyaan,
        "docs": [],
        "is_relevant": False,
        "jawaban": "",
        "is_grounded": False,
        "jumlah_percobaan": 0
    })

    metadata_sumber = [
        {
            "nomor": i,
            "file_sumber": dok.metadata.get("sumber"),
            "halaman_pdf": dok.metadata.get("halaman_pdf"),
            "isi": dok.page_content[:200].replace("\n", " ") + "..."
        }
        for i, dok in enumerate(hasil["docs"], start=1)
    ]

    return {
        "pertanyaan": pertanyaan,
        "jawaban": hasil["jawaban"],
        "validasi": {
            "is_relevant": hasil["is_relevant"],
            "is_grounded": hasil["is_grounded"],
            "jumlah_percobaan_generasi": hasil["jumlah_percobaan"]
        },
        "metadata_sumber": metadata_sumber
    }

if __name__ == "__main__":
    hasil = jawab_pertanyaan("Sebutkan presentase komposisi dana pihak ketiga (DPK) di Bank Mandiri pada tahun 2024 dan 2025?")
    print("JAWABAN:\n", hasil["jawaban"])
    print("\nVALIDASI:", hasil["validasi"])
    print("HALAMAN:", [hal["halaman_pdf"] for hal in hasil["metadata_sumber"]])