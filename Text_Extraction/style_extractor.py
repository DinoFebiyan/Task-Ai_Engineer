import json
import cv2
import numpy as np

class StyleExtractor:
    def __init__(self, rasioFontSize: float = 0.75, batasBoldDensity: float = 0.20):
        self.rasioFontSize = rasioFontSize
        self.batasBoldDensity = batasBoldDensity

    def _ekstrakWarnaDanKetebalan(self, gambar: np.ndarray, bboxBaris: dict) -> tuple[str, int]:
        tinggi, lebar = gambar.shape[:2]
        sisiKiri = max(0, bboxBaris["x"])
        sisiAtas = max(0, bboxBaris["y"])
        sisiKanan = min(lebar, bboxBaris["x"] + bboxBaris["width"])
        sisiBawah = min(tinggi, bboxBaris["y"] + bboxBaris["height"])

        potongan = gambar[sisiAtas:sisiBawah, sisiKiri:sisiKanan]
        if potongan.size == 0:
            return "#000000", 400

        # menentukan warna dengan metode otsu untuk memisahkan huruf dengan latar belakang menggunakan kecerahan piksel
        abu = cv2.cvtColor(potongan, cv2.COLOR_BGR2GRAY)
        _, maskOtsu = cv2.threshold(abu, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        #menyimpan piksel tepi untuk menentukan mayoritas warna latar belakang
        tepiAtas = maskOtsu[0:2, :].flatten()
        tepiBawah = maskOtsu[-2:, :].flatten()
        tepiKiri = maskOtsu[:, 0:2].flatten()
        tepiKanan = maskOtsu[:, -2:].flatten()
        #menggabungkan semua pixel
        semuaTepi = np.concatenate([tepiAtas, tepiBawah, tepiKiri, tepiKanan])

        #menentukan apakah huruf berwarna gelap atau terang berdasarkan minoritas warna
        if np.mean(semuaTepi) > 127:
            maskHuruf = maskOtsu == 0
        else:
            maskHuruf = maskOtsu == 255

        #mengambil warna bgr yang true berdasarkan maskHuruf
        pikselHuruf = potongan[maskHuruf]

        #kalau isinya false semua, langsung buat hitam saja
        if len(pikselHuruf) == 0:
            return "#000000", 400

        bgrMedian = np.median(pikselHuruf, axis=0)
        b = int(bgrMedian[0])
        g = int(bgrMedian[1])
        r = int(bgrMedian[2])
        warnaHex = f"#{r:02X}{g:02X}{b:02X}"

        totalPiksel = potongan.shape[0] * potongan.shape[1]
        kepadatanStroke = len(pikselHuruf) / max(1, totalPiksel)
        fontWeight = 700 if kepadatanStroke >= self.batasBoldDensity else 400

        return warnaHex, fontWeight

    def _estimasiAlignment(self, daftarBboxBaris: list[dict]) -> str:
        if len(daftarBboxBaris) <= 1:
            return "center"

        daftarKiri = []
        daftarTengah = []
        daftarKanan = []

        for baris in daftarBboxBaris:
            daftarKiri.append(baris["x"])
            daftarTengah.append(baris["x"] + (baris["width"] / 2.0))
            daftarKanan.append(baris["x"] + baris["width"])

        rentangKiri = max(daftarKiri) - min(daftarKiri)
        rentangTengah = max(daftarTengah) - min(daftarTengah)
        rentangKanan = max(daftarKanan) - min(daftarKanan)

        if rentangKiri <= rentangTengah and rentangKiri <= rentangKanan:
            return "left"
        if rentangTengah < rentangKiri and rentangTengah < rentangKanan:
            return "center"
        return "right"

    def run(self, pathGambar: str, dataParagraf: dict) -> dict:
        gambar = cv2.imread(pathGambar)
        if gambar is None:
            raise FileNotFoundError(f"Gambar tidak ditemukan: {pathGambar}")

        hasil = dict(dataParagraf)
        daftarBlokBaru = []

        for blok in dataParagraf.get("blok paragraf", []):
            blokBaru = dict(blok)
            daftarBboxBaris = blok.get("bbox_perbaris", [blok["bbox"]])

            totalTinggi = 0
            for b in daftarBboxBaris:
                totalTinggi += b["height"]
            rataTinggi = totalTinggi / max(1, len(daftarBboxBaris))
            fontSizePx = max(10, int(round(rataTinggi * self.rasioFontSize)))

            persenanLebar = 0.56 #0,56 itu rata rata lebar perhuruf, sebenernya fontsize mengukur tinggi, nah lebar itu rata ratanya 0,56% tinggi
            daftarBarisTeks = blok["teks"].split("\n")
            for baris in range(len(daftarBarisTeks)):
                teksBaris = daftarBarisTeks[baris]
                if baris < len(daftarBboxBaris) and len(teksBaris) > 0:
                    lebarKotakBaris = daftarBboxBaris[baris]["width"]
                    estimasiLebarTeks = len(teksBaris) * persenanLebar * fontSizePx
                    if estimasiLebarTeks > lebarKotakBaris:
                        fontSizePx = int(lebarKotakBaris / (len(teksBaris) * persenanLebar))

            barisSampel = daftarBboxBaris[0]
            for b in daftarBboxBaris:
                if b["width"] > barisSampel["width"]:
                    barisSampel = b

            warnaHex, fontWeight = self._ekstrakWarnaDanKetebalan(gambar, barisSampel)

            textAlign = self._estimasiAlignment(daftarBboxBaris)

            blokBaru["style"] = {
                "colorHex": warnaHex,
                "fontSizePx": fontSizePx,
                "fontWeight": fontWeight,
                "textAlign": textAlign,
            }
            daftarBlokBaru.append(blokBaru)

        hasil["blok paragraf"] = daftarBlokBaru
        return hasil


if __name__ == "__main__":
    from ocr_validator import OCRValidator
    from paragraph_grouper import ParagraphGrouper

    gambarPath = "ppt/Profile Image Studio  Let's Enable Digital Transformation with Us (2)_page-0001.jpg"

    validator = OCRValidator()
    grouper = ParagraphGrouper()
    styler = StyleExtractor()

    dataOcr = validator.run(gambarPath)
    dataParagraf = grouper.run(dataOcr)
    dataStyle = styler.run(gambarPath, dataParagraf)

    print(json.dumps(dataStyle, indent=2, ensure_ascii=False))