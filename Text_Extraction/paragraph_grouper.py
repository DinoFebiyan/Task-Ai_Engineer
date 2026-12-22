import json

class ParagraphGrouper:
    def __init__(self, ToleransiBesar: float = 0.50, maksAtasBawah: float = 0.90, toleransiAlignment: int = 65):
        self.ToleransiBesar = ToleransiBesar
        self.maksAtasBawah = maksAtasBawah
        self.toleransiAlignment = toleransiAlignment

    def _satuKolom(self, blokAktif: dict, barisBaru: dict) -> bool:
        kiriBlok = blokAktif["bbox"]["x"]
        kananBlok = kiriBlok + blokAktif["bbox"]["width"]
        kiriBaru = barisBaru["bbox"]["x"]
        kananBaru = kiriBaru + barisBaru["bbox"]["width"]
        return not (kananBaru < kiriBlok or kiriBaru > kananBlok)

    def _gabungBlok(self, blokAktif: dict, barisBaru: dict) -> bool:
        BboxTerakhir = blokAktif["bbox_perbaris"][-1]
        bboxBaru = barisBaru["bbox"]

        #mengecek apakah blok 1 kolom
        if not self._satuKolom(blokAktif, barisBaru):
            return False

        #cek besar teks
        tinggiBboxTerakhir = BboxTerakhir["height"]
        tinggiBboxBaru = bboxBaru["height"]
        rataTinggi = (tinggiBboxTerakhir + tinggiBboxBaru) / 2.0
        selisihBesar = abs(tinggiBboxTerakhir - tinggiBboxBaru) / max(1.0, rataTinggi)
        if selisihBesar > self.ToleransiBesar:
            return False

        #cek apabila jarak vertikal terlalu jauh atau terlalu dekat atau y yang terlalu menumpuk
        sisiBawahBboxTerakhir = BboxTerakhir["y"] + tinggiBboxTerakhir
        jarakVertikal = bboxBaru["y"] - sisiBawahBboxTerakhir
        if jarakVertikal < (-0.25 * rataTinggi) or jarakVertikal > (self.maksAtasBawah * rataTinggi):
            return False

        #jika semua cek lolos, cek alignment agar tidak terlalu jauh
        tengahBboxTerakhir = BboxTerakhir["x"] + BboxTerakhir["width"] / 2.0
        tengahBboxBaru = bboxBaru["x"] + bboxBaru["width"] / 2.0
        rataKiri = abs(BboxTerakhir["x"] - bboxBaru["x"]) <= self.toleransiAlignment
        rataTengah = abs(tengahBboxTerakhir - tengahBboxBaru) <= self.toleransiAlignment

        return rataKiri or rataTengah

    def _gabungBbox(self, bboxPerbaris: list[dict]) -> dict:
        sisiTerkiri = min(b["x"] for b in bboxPerbaris)
        sisiTeratas = min(b["y"] for b in bboxPerbaris)
        sisiTerkanan = max(b["x"] + b["width"] for b in bboxPerbaris)
        sisiTerbawah = max(b["y"] + b["height"] for b in bboxPerbaris)
        return {
            "x": sisiTerkiri,
            "y": sisiTeratas,
            "width": sisiTerkanan - sisiTerkiri,
            "height": sisiTerbawah - sisiTeratas,
        }

    def run(self, dataOcr: dict) -> dict:
        daftarBaris = dataOcr.get("teks terdeteksi", [])
        if not daftarBaris:
            hasil = dict(dataOcr)
            hasil["blok paragraf"] = []
            return hasil

        barisUrut = sorted(daftarBaris, key=lambda b: (b["bbox"]["y"], b["bbox"]["x"]))
        sudahMemilikiBlok = [False] * len(barisUrut)
        daftarBlok = []

        for i, dataBaris in enumerate(barisUrut):
            if sudahMemilikiBlok[i]:
                continue

            sudahMemilikiBlok[i] = True
            blokAktif = {
                "id": len(daftarBlok) + 1,
                "teks": dataBaris["teks"],
                "bbox": dict(dataBaris["bbox"]),
                "bbox_perbaris": [dict(dataBaris["bbox"])],
                "daftar_baris": [dataBaris],
                "rata_confidence": dataBaris["ocr confidence"],
            }

            adaTambahan = True
            while adaTambahan:
                adaTambahan = False
                for j in range(i + 1, len(barisUrut)):
                    if sudahMemilikiBlok[j]:
                        continue
                    barisBaru = barisUrut[j]
                    if self._gabungBlok(blokAktif, barisBaru):
                        sudahMemilikiBlok[j] = True
                        blokAktif["teks"] += "\n" + barisBaru["teks"]
                        blokAktif["bbox_perbaris"].append(dict(barisBaru["bbox"]))
                        blokAktif["daftar_baris"].append(barisBaru)
                        blokAktif["bbox"] = self._gabungBbox(blokAktif["bbox_perbaris"])

                        totalConf = sum(b["ocr confidence"] for b in blokAktif["daftar_baris"])

                        blokAktif["rata_confidence"] = round(totalConf / len(blokAktif["daftar_baris"]), 4)
                        adaTambahan = True
                        break
                    elif self._satuKolom(blokAktif, barisBaru):
                        break

            daftarBlok.append(blokAktif)

        hasil = dict(dataOcr)
        hasil["blok paragraf"] = daftarBlok
        return hasil


if __name__ == "__main__":
    from ocr_validator import OCRValidator

    validator = OCRValidator()
    grouper = ParagraphGrouper()

    gambarPath = "ppt/Profile Image Studio  Let's Enable Digital Transformation with Us (2)_page-0004.jpg"
    dataOcr = validator.run(gambarPath)
    dataParagraf = grouper.run(dataOcr)
    print(json.dumps(dataParagraf, indent=2, ensure_ascii=False))