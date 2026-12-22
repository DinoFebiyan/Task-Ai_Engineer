import json
import os
import cv2

class JSONGenerator:
    def run(self, pathGambarAsli: str, dataStyled: dict, pathOutputJson: str) -> dict:
        gambar = cv2.imread(pathGambarAsli)
        if gambar is None:
            raise FileNotFoundError(f"Gambar tidak ditemukan: {pathGambarAsli}")

        tinggiGambar, lebarGambar = gambar.shape[:2]

        daftarElemen = []
        for blok in dataStyled.get("blok paragraf", []):
            daftarElemen.append({
                "id": blok["id"],
                "teks": blok["teks"],
                "bbox": blok["bbox"],
                "style": blok["style"],
                "confidence": blok.get("rata_confidence"),
            })

        hasilJson = {
            "slide": {
                "gambarAsli": pathGambarAsli,
                "backgroundBersih": dataStyled.get("background_bersih", ""),
                "lebar": lebarGambar,
                "tinggi": tinggiGambar,
            },
            "elemenTeks": daftarElemen,
        }

        folderOutput = os.path.dirname(pathOutputJson)
        if folderOutput:
            os.makedirs(folderOutput, exist_ok=True)

        with open(pathOutputJson, "w", encoding="utf-8") as fileJson:
            json.dump(hasilJson, fileJson, indent=2, ensure_ascii=False)

        return hasilJson