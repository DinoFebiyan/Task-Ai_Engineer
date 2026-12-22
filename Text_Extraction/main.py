from ocr_validator import OCRValidator
from paragraph_grouper import ParagraphGrouper
from style_extractor import StyleExtractor
from inpainter import Inpainter
from json_generator import JSONGenerator
from html_generator import HTMLGenerator

if __name__ == "__main__":
    gambarPath = "ppt/Profile Image Studio  Let's Enable Digital Transformation with Us (2)_page-0004.jpg"
    outputBgPath = "output/page_0001_clean.png"
    outputJsonPath = "output/page_0001.json"
    outputHtmlPath = "output/page_0001.html"

    # Inisialisasi semua komponen pipeline
    validator = OCRValidator()
    grouper = ParagraphGrouper()
    styler = StyleExtractor()
    inpainter = Inpainter()
    jsonGen = JSONGenerator()
    htmlGen = HTMLGenerator()

    # Eksekusi berurutan Tahap 1 - 7
    dataOcr = validator.run(gambarPath)
    dataParagraf = grouper.run(dataOcr)
    dataStyled = styler.run(gambarPath, dataParagraf)
    dataInpainted = inpainter.run(gambarPath, dataStyled, outputBgPath)
    dataJson = jsonGen.run(gambarPath, dataInpainted, outputJsonPath)
    pathHtml = htmlGen.run(dataJson, outputHtmlPath)

    print("Selesai! Silakan buka file berikut di browser:", pathHtml)