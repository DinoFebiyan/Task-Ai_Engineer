import os
import cv2
import numpy as np

class Inpainter:
    def __init__(self, paddingMask: int = 6, radiusInpaint: int = 5):
        self.paddingMask = paddingMask
        self.radiusInpaint = radiusInpaint

    def _maskText(self, tinggiGambar: int, lebarGambar: int, daftarBlok: list[dict]) -> np.ndarray:
        mask = np.zeros((tinggiGambar, lebarGambar), dtype=np.uint8)

        for blok in daftarBlok:
            daftarBboxBaris = blok.get("bbox_perbaris") or [blok["bbox"]]
            for bbox in daftarBboxBaris:
                sisiKiri = max(0, bbox["x"] - self.paddingMask)
                sisiAtas = max(0, bbox["y"] - self.paddingMask)
                sisiKanan = min(lebarGambar, bbox["x"] + bbox["width"] + self.paddingMask)
                sisiBawah = min(tinggiGambar, bbox["y"] + bbox["height"] + self.paddingMask)

                mask[sisiAtas:sisiBawah, sisiKiri:sisiKanan] = 255

        return mask

    def run(self, pathGambar: str, dataStyled: dict, pathOutput: str) -> dict:
        gambar = cv2.imread(pathGambar)
        if gambar is None:
            raise FileNotFoundError(f"Gambar tidak ditemukan: {pathGambar}")

        tinggiGambar, lebarGambar = gambar.shape[:2]
        daftarBlok = dataStyled.get("blok paragraf", [])

        maskText = self._maskText(tinggiGambar, lebarGambar, daftarBlok)

        gambarHasil = cv2.inpaint(gambar, maskText, inpaintRadius=self.radiusInpaint, flags=cv2.INPAINT_TELEA)

        folderOutput = os.path.dirname(pathOutput)
        if folderOutput:
            os.makedirs(folderOutput, exist_ok=True)
        cv2.imwrite(pathOutput, gambarHasil)

        hasil = dict(dataStyled)
        hasil["background_bersih"] = pathOutput
        return hasil


if __name__ == "__main__":
    from ocr_validator import OCRValidator
    from paragraph_grouper import ParagraphGrouper
    from style_extractor import StyleExtractor
    import json

    gambarPath = "ppt/Profile Image Studio  Let's Enable Digital Transformation with Us (2)_page-0001.jpg"
    outputPath = "output/clean_bg_page_0001.png"

    validator = OCRValidator()
    grouper = ParagraphGrouper()
    styler = StyleExtractor()
    inpainter = Inpainter()

    dataOcr = validator.run(gambarPath)
    dataParagraf = grouper.run(dataOcr)
    dataStyled = styler.run(gambarPath, dataParagraf)
    dataFinal = inpainter.run(gambarPath, dataStyled, outputPath)

    print("Background bersih berhasil disimpan di:", dataFinal["background_bersih"])
    print(json.dumps(dataFinal, indent=2, ensure_ascii=False))