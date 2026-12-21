import json
import os
import time
import cv2
import easyocr
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

class OCRValidator:
    def __init__(self, batasConfidence: float = 0.90, bahasa: list[str] = ["id", "en"]):
        self.batasConfidence = batasConfidence
        self.bahasa = bahasa

        self.reader = easyocr.Reader(bahasa, gpu=False)

        apiKey = os.getenv("GOOGLE_API_KEY")
        self.llmClient = genai.Client(api_key=apiKey) if apiKey else None
        self.model= "gemini-3.5-flash-lite"

    def _reqBerulang(self, konten: list, maksReq: int = 3) -> str:
        if self.llmClient is None:
            raise RuntimeError("API_KEY tidak ditemukan di environment.")

        error = None
        for indeks in range(maksReq):
            model = self.model
            try:
                respons = self.llmClient.models.generate_content(
                    model=model,
                    contents=konten,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.0,
                    ),
                )
                return respons.text
            except Exception as err:
                error = err
                pesanError = str(err)
                if ("503" in pesanError or "429" in pesanError or "UNAVAILABLE" in pesanError) and indeks < maksReq - 1:
                    waktu_tunggu = 2 ** (indeks + 1)
                    time.sleep(waktu_tunggu)
                else:
                    raise err

        raise RuntimeError(f"Gagal memanggil llm setelah {maksReq} percobaan: {error}")

    def _poligonKeBbox(self, poligon: list) -> dict:
        titikX = []
        for p in poligon:
            nilaiX = float(p[0])
            nilaiX = round(nilaiX)
            nilaiX = int(nilaiX)
            titikX.append(nilaiX)
        titikY = []
        for p in poligon:
            nilaiY = float(p[1])
            nilaiY = round(nilaiY)
            nilaiY = int(nilaiY)
            titikY.append(nilaiY)
        xMin, xMax = min(titikX), max(titikX)
        yMin, yMax = min(titikY), max(titikY)
        return {
            "x": max(0, xMin),
            "y": max(0, yMin),
            "width": max(1, xMax - xMin),
            "height": max(1, yMax - yMin),
        }

    def _deteksiAreaLogo(self, gambar: np.ndarray) -> dict | None:
        if self.llmClient is None:
            return None

        tinggi, lebar = gambar.shape[:2]
        skala = 1280.0 / lebar
        GambarResize = cv2.resize(gambar, (1280, int(tinggi * skala)))
        sukses, gambar = cv2.imencode(".jpg", GambarResize, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if not sukses:
            return None

        prompt = (
            "Temukan lokasi logo perusahaan/brand (ikon beserta tulisan brand di dalam logo tersebut) pada gambar slide presentasi ini.\n"
            "Kembalikan HANYA JSON valid dengan format:\n"
            '{"found": true, "logo_bbox": [ymin, xmin, ymax, xmax]}\n'
            "dengan koordinat ternormalisasi skala 0-1000. Jika tidak ada logo, isi found: false."
        )

        try:
            hasilllm = self._reqBerulang([
                types.Part.from_bytes(data=gambar.tobytes(), mime_type="image/jpeg"),
                prompt,
            ])
            data = json.loads(hasilllm)
            if not data.get("found") or "logo_bbox" not in data:
                return None

            ymin, xmin, ymax, xmax = data["logo_bbox"]
            padding = 16
            x = max(0, int((xmin / 1000.0) * lebar) - padding)
            y = max(0, int((ymin / 1000.0) * tinggi) - padding)
            width = min(lebar - x, int(((xmax - xmin) / 1000.0) * lebar) + 2 * padding)
            height = min(tinggi - y, int(((ymax - ymin) / 1000.0) * tinggi) + 2 * padding)
            return {"x": x, "y": y, "width": width, "height": height}
        except Exception as err:
            print(f"[info] Deteksi logo dilewati karena error: {err}")
            return None

    def _inLogo(self, bboxText: dict, bboxLogo: dict | None) -> bool:
        if bboxLogo is None:
            return False

        titikTengahX = bboxText["x"] + bboxText["width"] / 2.0
        titikTengahY = bboxText["y"] + bboxText["height"] / 2.0

        didalamX = bboxLogo["x"] <= titikTengahX <= (bboxLogo["x"] + bboxLogo["width"])
        didalamY = bboxLogo["y"] <= titikTengahY <= (bboxLogo["y"] + bboxLogo["height"])
        if didalamX and didalamY:
            return True

        sisikiri = max(bboxText["x"], bboxLogo["x"])
        sisiatas = max(bboxText["y"], bboxLogo["y"])
        sisikanan = min(bboxText["x"] + bboxText["width"], bboxLogo["x"] + bboxLogo["width"])
        sisibawah = min(bboxText["y"] + bboxText["height"], bboxLogo["y"] + bboxLogo["height"])

        if sisikanan > sisikiri and sisibawah > sisiatas:
            luasIrisan = (sisikanan - sisikiri) * (sisibawah - sisiatas)
            luasTeks = bboxText["width"] * bboxText["height"]
            return (luasIrisan / luasTeks) > 0.40

        return False

    def _validasiPotonganGemini(self, potonganGambar: np.ndarray, teksOcr: str) -> dict:
        if self.llmClient is None:
            return {"status": "skip", "text": None}

        sukses, potonganGambar = cv2.imencode(".png", potonganGambar)
        if not sukses:
            return {"status": "encode gagal", "text": None}

        prompt = (
            "Baca teks yang terlihat pada potongan gambar slide presentasi ini secara persis (perhatikan huruf kapital dan tanda baca).\n"
            f"Sebagai referensi, hasil OCR sementara adalah: '{teksOcr}'.\n"
            "Kembalikan HANYA JSON valid dengan format:\n"
            '{"teks_terbaca": "...", "is_icon": false}\n'
            "Isi is_icon: true apabila gambar tersebut murni ikon/grafis tanpa huruf yang valid."
        )

        try:
            hasilllm = self._reqBerulang([
                types.Part.from_bytes(data=potonganGambar.tobytes(), mime_type="image/png"),
                prompt,
            ])
            data = json.loads(hasilllm)
            if data.get("is_icon"):
                return {"status": "tolak_icon", "text": ""}

            teksllm = str(data.get("teks_terbaca", "")).strip()
            if not teksllm:
                return {"status": "tolak_noise", "text": ""}

            if teksllm == teksOcr.strip():
                return {"status": "gemini_confirmed", "text": teksllm}
            return {"status": "gemini_corrected", "text": teksllm}
        except Exception as err:
            return {"status": f"error: {err}", "text": None}

    def run(self, pathGambar: str) -> dict:
        gambar = cv2.imread(pathGambar)
        if gambar is None:
            raise FileNotFoundError(f"Gambar tidak ditemukan")

        tinggi, lebar = gambar.shape[:2]
        bboxLogo = self._deteksiAreaLogo(gambar)
        hasilRaw = self.reader.readtext(gambar, detail=1, paragraph=False)

        barisTeksTerdeteksi = []
        for poligon, teksRaw, skorRaw in hasilRaw:
            teksOcr = str(teksRaw).strip()
            skorConf = float(skorRaw)
            bbox = self._poligonKeBbox(poligon)

            if self._inLogo(bbox, bboxLogo):
                continue

            if skorConf >= self.batasConfidence:
                status = "teks dari ocr"
                teksFinal = teksOcr
                teksllm = None
            else:
                padding = 8
                sisiAtas = max(0, bbox["y"] - padding)
                sisiBawah = min(tinggi, bbox["y"] + bbox["height"] + padding)
                sisiKiri = max(0, bbox["x"] - padding)
                sisiKanan = min(lebar, bbox["x"] + bbox["width"] + padding)
                potonganGambar = gambar[sisiAtas:sisiBawah, sisiKiri:sisiKanan]

                hasilVal = self._validasiPotonganGemini(potonganGambar, teksOcr)
                status = hasilVal["status"]
                teksllm = hasilVal["text"]

                if status == "tolak_icon":
                    continue

                teksFinal = teksllm if teksllm else teksOcr

            barisTeksTerdeteksi.append({
                "teks": teksFinal,
                "hasil ocr": teksOcr,
                "hasil llm": teksllm,
                "bbox": bbox,
                "ocr confidence": round(skorConf, 4),
                "status": status,
            })

        barisTeksTerdeteksi.sort(key=lambda b: (b["bbox"]["y"], b["bbox"]["x"]))

        return {
            "nama gambar": os.path.basename(pathGambar),
            "ukuran gambar": {"width": lebar, "height": tinggi},
            "bounding box logo": bboxLogo,
            "teks terdeteksi": barisTeksTerdeteksi,
        }


if __name__ == "__main__":
    validator = OCRValidator()
    gambar_path = "ppt/Profile Image Studio  Let's Enable Digital Transformation with Us (2)_page-0001.jpg"
    hasil = validator.run(gambar_path)
    print(json.dumps(hasil, indent=2, ensure_ascii=False))