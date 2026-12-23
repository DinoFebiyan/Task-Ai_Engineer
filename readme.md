# AI Engineer Intern Technical Test

Repository ini berisi dua implementasi sistem yang saya bangun untuk technical test **AI Engineer Intern**:

1. **Task A (`RAG/`):** Pipeline **Multimodal RAG** berbasis REST API untuk memprses laporan PDF yang berisi data multimodal(teks, tabel, grafik, dan infografis) ke dalam vector database, lalu menjawab pertanyaan user dengan validasi relevansi pertanyaan dan pengecekan fakta otomatis menggunakan LangGraph.
2. **Task B (`Text_Extraction/`):** Pipeline **Layout-Aware Text Extraction** untuk memisahkan teks dan background dari gambar slide presentasi, mengekstrak koordinat serta style teks, dan merendernya menjadi halaman HTML yang bisa diedit maupun disimpan sebagai PNG.

---

## Struktur Repository

```text
dinofebiyan-task-ai_engineer/
├── RAG/
│   ├── parser.py               # Tahap 1: Ekstraksi teks dari halaman PDF menjadi Markdown menggunakan api Gemini
│   ├── chunker.py              # Tahap 2: Chunking/memecah teks berbasis header Markdown dan panjang karakter agar menjadi bagian kecil per paragraf
│   ├── embedding_db.py         # Tahap 3: Penyimpanan chunk teks melalui proses embedding ke ChromaDB
│   ├── rag_graph.py            # Tahap 4: Logika utama, alur tanya-jawab dan evaluasi jawaban dengan LangGraph
│   ├── main.py                 # Tahap 5: Pembuatan endpoint dengan FastAPI
│   ├── test_retrieval.py       # Testing similarity
│   └── requirements.txt        # Daftar dependensi Python Task A
└── Text_Extraction/
    ├── ocr_validator.py        # Tahap 1: Deteksi teks menggunakan EasyOCR, filtering logo menggunakan gemini, dan validasi gemini
    ├── paragraph_grouper.py    # Tahap 2: Pengelompokan baris teks hasil deteksi menjadi satu blok paragraf
    ├── style_extractor.py      # Tahap 3: Ekstraksi style dari setiap teks hasil deteksi
    ├── inpainter.py            # Tahap 4: Penghapusan teks asli pada gambar menggunakan OpenCV untuk menghilangkan bug teks ganda
    ├── json_generator.py       # Tahap 5: Perapian output json
    ├── html_generator.py       # Tahap 6: Pembuat HTML dengan editor
    ├── main.py                 # Eksekusi pipeline end-to-end Task B
    └── requirements.txt        # Daftar dependensi Python Task B
```
## Task A: Multimodal RAG

### Latar Belakang & Masalah

Membaca dan mencari informasi spesifik di dalam dokumen laporan yang panjang membutuhkan waktu lama jika dilakukan secara manual. Kita sebenarnya bisa memanfaatkan AI untuk membantu merangkum dan menjawab pertanyaan dari dokumen tersebut dengan cepat. Namun, penggunaan AI secara langsung memiliki dua kendala utama:

1. **Rawan Halusinasi:** Model AI bisa saja mengarang jawaban atau meleset dari angka dan aturan yang tertulis di dokumen jika tidak dibatasi dan divalidasi secara ketat.
2. **Format Dokumen Campuran (Multimodal):** Laporan keuangan tidak hanya berisi paragraf teks, tetapi juga tabel, grafik, hingga infografis. Kalau menggunakan ektraktor teks PDF biasa memiliki kemungkinan untuk melewatkan data penting di dalam grafik karena kurang jelasnya teks atau kehilangan konteks karena urutan teks yang berantakan.

Untuk mengatasi masalah ini, saya membangun pipeline **Multimodal RAG** yang bisa mengekstrak setiap halaman PDF menjadi gambar agar bisa dibaca secara visual oleh Gemini untuk menghasilkan format Markdown yang terstruktur sebelum dichunk dan disimpan ke ChromaDB. Saat menjawab pertanyaan, saya menerapkan konsep **LangGraph** yang bisa melakukan pengecekan berulang terhadap relevansi dokumen terhadap pertanyaan dan memverifikasi fakta dalam dokumen agar jawaban yang keluar benar-benar sesuai isi dokumen.

### Tech Stack
* **API & Server:** Python, FastAPI, Uvicorn
* **PDF & Multimodal LLM:** PyMuPDF, Google Gemini 3.5-flash-lite
* **Embedding & Vector DB:** gemini-embedding-001, ChromaDB
* **Orchestration:** LangChain, LangGraph

### Cara Kerja Sistem

1. **Ingestion Pipeline (`POST /ingestion`):**
* `parser.py` merender setiap halaman PDF menjadi gambar JPEG lalu meminta Gemini mengekstrak isinya ke 4 bagian Markdown: `TEKS & POIN BERNOMOR`, `TABEL`, `GRAFIK / DONUT CHART`, `INFOGRAFIS / DIAGRAM ALUR` lengkap dengan metadata halamannya untuk nantinya memvalidasi fakta jawaban.
* `chunker.py` memecah hasil ekstraksi berdasarkan heading dan ukuran teks serta menambahkan label di setiap chunk `[Sumber: ... | Halaman PDF: ...]`.
* `embedding_db.py` membuat penyimpanan data konteks berbasis embedding dengan menggunakan `gemini-embedding-001`, dan menyimpannya ke ChromaDB agar ketika ada pertanyaan, sistem tidak perlu mengekstrak berkali kali file pdf.


2. **Question Answering Pipeline (`POST /query`):**\
* `get_docs`: Mengambil 1 *chunk* paling relevan dari ChromaDB.
* `cek_relevansi`: Mengecek apakah dokumen yang ditemukan memiliki relevansi dengan pertanyaan yang diajukan user. Kalau tidak relevan, alur langsung berhenti dan mengembalikan pesan penolakan karena sumber dokumen yang digunakan sebagai acuan jawaban tidak ada.
* `generate_jawaban`: Menyusun jawaban berdasarkan konteks dokumen yang telah disimpan.
* `evaluasi_jawaban`: Memeriksa apakah semua fakta dan angka di jawaban benar-benar ada di dokumen. Jika belum sesuai, sistem akan mengulang generasi sebelum memberikan informasi bahwa jawaban tidak bisa dibuat.


### Endpoint

| Method | Endpoint | Fungsi | Input |
| --- | --- | --- | --- |
| `GET` | `/` | Cek status API dan daftar endpoint | - |
| `POST` | `/ingestion` | Menerima dokumen PDF, mengekstrak data, dan simpan ke ChromaDB | (`file`: `.pdf`) |
| `POST` | `/query` | Menerima pertanyaan dan mengirim jawaban beserta halaman sumber | JSON `{"pertanyaan": "..."}` |

**Contoh Request `/query`:**

```json
{
  "pertanyaan": "Berapa nominal dan persentase pertumbuhan kredit di sektor tambang dan konstruksi?"
}

```

**Contoh Response `/query`:**

```json
{
  "pertanyaan": "Berapa nominal dan persentase pertumbuhan kredit di sektor tambang dan konstruksi?",
  "jawaban": "Berdasarkan tabel Kredit yang Diberikan Berdasarkan Sektor Ekonomi:\n- Sektor Tambang: tumbuh Rp 11.614.853 juta (7,98%).\n- Sektor Konstruksi: tumbuh Rp 8.264.848 juta (8,27%).",
  "validasi": {
    "is_relevant": true,
    "is_grounded": true,
    "jumlah_percobaan_generasi": 1
  },
  "metadata_sumber": [
    {
      "nomor": 1,
      "file_sumber": "Laporan Keuangan Bank Mandiri 2025.pdf",
      "halaman_pdf": 4,
      "isi": "[Sumber: Laporan Keuangan Bank Mandiri 2025.pdf | Halaman PDF: 4] ### 2. TABEL..."
    }
  ]
}

```

### Instalasi & Cara Menjalankan sistem Multimodal RAG

```bash
cd RAG
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

```

Buat file `.env` di folder `RAG/`:

```env
GOOGLE_API_KEY= api google

```

Jalankan server:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000

```

Buka `http://127.0.0.1:8000/docs` untuk mencoba endpoint lewat Swagger UI, atau jalankan `python rag_graph.py` untuk menguji langsung lewat terminal\
Lebih cepat funakan link api berikut yang sudah saya deploy: https://rag-dokumen.onrender.com/docs (klik try it out pada tampilan Swagger untuk menggunakan)

### Keterbatasan sistem Task A yang saya buat

* Retriever yang saya terapkan saat ini memakai `k=1` atau hanya menggunakan 1 sumber chunk, sehingga pertanyaan yang jawabannya tersebar di dua *chunk* berbeda akan memiliki kekurangan konteks. Namun disini saya memprioritaskan terhadap validasi halusinasi sumber, karena semakin banyak chunk semakin banyak konteks, semakin tinggi juga tingkat halusinasinya.
* Sistem saya menggunakan api gratis yang memiliki batasan kuota. Sehingga terkadang sistem eror karena demand api yang tinggi dan keterbatasan kuota, untuk mengatasi masalah ini bisa menggunakan api upgrade yang lebih memiliki banyak token.

---

## Task B: Layout-Aware Text Extraction

### Latar Belakang & Masalah

Mengedit teks pada slide presentasi yang sudah terlanjur berbentuk gambar (`.jpg` atau `.png`) cukup menyulitkan karena kita tidak bisa langsung mengklik dan mengubah tulisannya. Untuk mengubah gambar slide menjadi halaman HTML yang bisa diedit, prosesnya tidak cukup hanya mengekstrak teks mentah, karwna harus memperhatikan beberapa masalah teknis berikut:

1. **Efek Teks Ganda:** Jika elemen teks HTML yang baru langsung ditumpuk di atas gambar slide asli, tulisan lama di gambar akan tetap terlihat dan bertabrakan dengan tulisan baru.
2. **Kehilangan Tata Letak & Tipografi:** Teks hasil ekstraksi perlu ditempatkan kembali di koordinat yang asal lengkap dengan tipografinya agar tampilannya tetap seperti slide asli.
3. **Noise Grafis:** OCR biasa sering salah membaca ikon/logo sebagai huruf.

Untuk mengatasi hal tersebut, saya membuat pipeline *computer vision* yang memisahkan antara teks dengan latar belakang terlebih dulu. Kemudian teks diekstrak memakai **EasyOCR** dengan validasi **Gemini Vision** untuk area logo dan teks dengan hasil *confidence* rendah, selanjutnya barisan teks tersebut dikelompokkan menjadi satu blok paragraf, lalu teks asli yang masih menempel dihapus dari gambar menggunakan **OpenCV Inpainting**, dan terakhir, hasil inpainting dan ektrak teks disatukan untuk menjadi halaman html yang bisa diedit.

### Tech Stack

* **OCR & Vision:** EasyOCR, Google gemini-3.5-flash-lite
* **Image Processing:** OpenCV, NumPy
* **Frontend:** HTML, CSS, html2canvas

### Pipeline

1. **OCR Validator (`ocr_validator.py`):**
* Mendeteksi *bounding box* logo brand dulu memakai Gemini dan mengabaikan teks yang masuk di area logo agar logo tidak diekstrak menjadi teks biasa oleh ocr.
* Mengekstrak teks dan koordinat tiap baris teks memakai EasyOCR. Jika skor *confidence* < 0.90, potongan gambar teks tersebut dikirim ke Gemini untuk dikoreksi atau dibuang apabila ternyata hanya ikon/noise.

2. **Paragraph Grouper (`paragraph_grouper.py`):**
* Menggabungkan baris-baris yang berdekatan menjadi satu blok paragraf berdasarkan irisan kolom horizontal, kemiripan tinggi huruf, jarak vertikal, dan selisih alignment.


3. **Style Extractor (`style_extractor.py`):**
* **Warna HEX:** Memisahkan piksel huruf dan background menggunakan *Otsu Thresholding*, lalu mengambil nilai median BGR dari piksel huruf.
* **Font Weight:** Memberi nilai `700` (bold) jika teks padat, selain itu `400`.
* **Font Size & Alignment:** Mengestimasi ukuran font dari tinggi *bounding box* yang disesuaikan agar tidak melebihi lebar kotak, lalu menentukan `textAlign` (`left`, `center`, `right`) dari selisih koordinat antarbaris.


4. **Inpainter (`inpainter.py`):**
* Membuat *mask* berdasarkan `bbox perbaris` dan menghapus teks asli pada gambar menggunakan algoritma **OpenCV Telea** dengan radius 5px.


5. **JSON & HTML Generator (`json_generator.py`, `html_generator.py`):**
* Menyimpan dimensi gambar, path background hasil inpainting, dan daftar elemen teks ke file `.json`.
* Merender file `.html` dengan background gambar inpainting, elemen teks dengan status editable dengan status posisi `absolute`, toolbar style (font, ukuran, B/I/U, warna, alignment), fitur *drag & resize*, serta tombol **Simpan PNG** memakai `html2canvas`.



### Instalasi & Menjalankan Task B

```bash
cd Text_Extraction
python -m venv venv
source venv/bin/activate
pip install easyocr google-genai opencv-python numpy python-dotenv

```

Buat file `.env` di folder `Text_Extraction/`:

```env
GOOGLE_API_KEY=api google

```

Mengatur path gambar input di `main.py`, lalu menjalankan program dengan:

```bash
python main.py

```

**Output yang dihasilkan (di folder `output/`):**

* `page_0001_clean.png` — Gambar latar belakang hasil inpainting yang sudah bersih tanpa teks.
* `page_0001.json` — Metadata koordinat dan style tiap blok paragraf.
* `page_0001.html` — Halaman html yang bisa dibuka langsung di browser.

atau lebih cepat buka link demo yang sudah saya buat berikut: https://ee8026c733321b816e.gradio.live/
### Keterbatasan Task B

* *Otsu thresholding* dan *inpainting* Telea yang saya gunakan menggunakan kontras warna antara teks dengan background, jika warna backgroundnya sama dengan teks otsu tresholdingnya susah untuk membedakan teks dengan bg, dan ketika bgnya berpola, hasil inpainting bisa seperti batik karena saya menggunakan telea yang menggunakan warna pixel disamping teks untuk menutup gambar yang kosong.
* Terkadang ada teks yang memiliki jarak antar baris jauh padahal satu paragraf namun ada juga teks yang antar paragrafnya berdekatan, sehingga terkadang rasio toleransi grouping yang saya tentukan tidak efektif untuk beberapa kondisi penulisan yang berbeda beda, sehingga saya beberapa kali merubah rasionya agar menjadi lebih efektif.

---

## Technical Notes

Beberapa keputusan teknis yang saya ambil selama merancang kedua pipeline ini:

* **Parsing menggunakan gambar:** Saya memilih merender halaman PDF ke gambar terlebih dahulu daripada memakai ekstraktor teks langsung, karena laporan keuangan tersebut banyak memiliki tabel dengan beberapa kolom kolom, *donut chart*, dan diagram alur yang strukturnya sering rusak jika langsung diekstrak sebagai teks.
* **Chunking dua kali:** Saya melakukan chunking dengan memecah dokumen berdasarkan header Markdown (`###` dan `####`) dulu sebelum saya chunking berdasarkan jumlah karakter untuk menjaga agar judul tabel atau sub-bab tidak terpisah karena pastinya setiap header memiliki 1 konteks, saya ingin mempertahankan konteks tersebut.
* **Validasi dengan `LangGraph`:** Saya menambahkan node `cek_relevansi` sebelum generasi jawaban dan `evaluasi_jawaban` setelahnya agar sistem bisa menolak pertanyaan di luar konteks dokumen sekaligus mencegah jawaban yang tidak sesuai fakta (*hallucination*).
* **`EasyOCR` + `Gemini`:** Saya menjalankan EasyOCR lebih dulu untuk semua baris dan hanya memanggil Gemini saat *confidence* di bawah `0.90` (dan untuk deteksi logo) agar lebih hemat kuota API dibanding mengirim seluruh potongan teks ke LLM.

---

## Demo & Hasil

* **Video Demo Task:** https://drive.google.com/drive/folders/1pSEWPY0pgYxu_o-j6gLP8KML1xWKIq3Z?usp=sharing
* **Screenshot Hasil:**\
`Task A`
![alt text](image.png)
`Task B`
![alt text](image-1.png)
