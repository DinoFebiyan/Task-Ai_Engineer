import base64
import html
import mimetypes
import os

class HTMLGenerator:
    def __init__(self, fontFamily: str = "'Inter', 'Segoe UI', Arial, sans-serif"):
        self.fontFamily = fontFamily

    def run(self, dataJson: dict, pathOutputHtml: str) -> str:
        infoSlide = dataJson["slide"]
        lebarGambar = infoSlide["lebar"]
        tinggiGambar = infoSlide["tinggi"]
        pathGambarAsli = infoSlide.get("gambarAsli", "Slide")
        namaSlide = os.path.splitext(os.path.basename(pathGambarAsli))[0]

        folderHtml = os.path.dirname(os.path.abspath(pathOutputHtml))
        pathBgAbsolut = os.path.abspath(infoSlide["backgroundBersih"])

        mimeType, _ = mimetypes.guess_type(pathBgAbsolut)
        if not mimeType:
            mimeType = "image/png"
        with open(pathBgAbsolut, "rb") as fileBg:
            bgBase64 = base64.b64encode(fileBg.read()).decode("utf-8")
        bgDataUri = f"data:{mimeType};base64,{bgBase64}"

        daftarDivTeks = []
        for elemen in dataJson.get("elemenTeks", []):
            elId = elemen["id"]
            bbox = elemen["bbox"]
            style = elemen["style"]

            teksHtml = html.escape(elemen["teks"]).replace("\n", "<br>")

            gayaInline = (
                f"left: {max(0, bbox['x'] - 6)}px; "
                f"top: {bbox['y']}px; "
                f"width: {bbox['width'] + 12}px; "
                f"min-height: {bbox['height']}px; "
                f"color: {style['colorHex']}; "
                f"font-size: {style['fontSizePx']}px; "
                f"font-weight: {style['fontWeight']}; "
                f"text-align: {style['textAlign']};"
            )

            divBlok = (
                f'<div class="blok-teks" data-id="{elId}" '
                f'contenteditable="true" spellcheck="false" style="{gayaInline}">'
                f'{teksHtml}'
                f'<span class="move-handle" contenteditable="false" title="Geser Posisi">⁘</span>'
                f'<span class="handle tl" data-arah="tl" contenteditable="false"></span>'
                f'<span class="handle tr" data-arah="tr" contenteditable="false"></span>'
                f'<span class="handle bl" data-arah="bl" contenteditable="false"></span>'
                f'<span class="handle br" data-arah="br" contenteditable="false"></span>'
                f'</div>'
            )
            daftarDivTeks.append(divBlok)

        semuaBlokHtml = "\n".join(daftarDivTeks)

        isiHtml = f"""<!DOCTYPE html>
        <html lang="id">
        <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{html.escape(namaSlide)}</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Poppins:wght@400;600;700&family=Roboto:wght@400;700&display=swap" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js"></script>
        <style>
            * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            }}
            body {{
            background-color: #1e293b;
            font-family: {self.fontFamily};
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
            padding: 16px;
            color: #0f172a;
            overflow-x: hidden;
            }}
            .editor-bar {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            background: #ffffff;
            padding: 8px 14px;
            border-radius: 10px;
            margin-bottom: 16px;
            z-index: 100;
            }}
            .pemisah {{
            width: 1px;
            height: 24px;
            background-color: #e2e8f0;
            margin: 0 4px;
            }}
            select.pilih-font {{
            padding: 6px 10px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 14px;
            min-width: 140px;
            background: #f8fafc;
            cursor: pointer;
            }}
            .kontrol-ukuran {{
            display: flex;
            align-items: center;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            overflow: hidden;
            }}
            .kontrol-ukuran button {{
            background: #f8fafc;
            border: none;
            padding: 6px 10px;
            cursor: pointer;
            font-size: 15px;
            font-weight: bold;
            }}
            .kontrol-ukuran button:hover {{
            background: #e2e8f0;
            }}
            .kontrol-ukuran input {{
            width: 52px;
            text-align: center;
            border: none;
            border-left: 1px solid #cbd5e1;
            border-right: 1px solid #cbd5e1;
            font-size: 14px;
            padding: 5px 0;
            }}
            .btn-tool {{
            background: transparent;
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 14px;
            cursor: pointer;
            color: #334155;
            display: flex;
            align-items: center;
            justify-content: center;
            }}
            .btn-tool:hover {{
            background: #f1f5f9;
            }}
            .btn-tool.aktif {{
            background: #10b981;
            color: #ffffff;
            }}
            .warna-wrapper {{
            position: relative;
            display: flex;
            flex-direction: column;
            align-items: center;
            cursor: pointer;
            padding: 2px 8px;
            border-radius: 6px;
            }}
            .warna-wrapper:hover {{
            background: #f1f5f9;
            }}
            .warna-wrapper span {{
            font-weight: 700;
            font-size: 15px;
            line-height: 1;
            }}
            #garis-warna {{
            width: 18px;
            height: 3px;
            background: #000000;
            margin-top: 2px;
            }}
            #input-warna {{
            position: absolute;
            opacity: 0;
            width: 100%;
            height: 100%;
            cursor: pointer;
            }}
            .btn-simpan {{
            background: ##0b0a47;
            color: #ffffff;
            border: none;
            padding: 7px 14px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            margin-left: 8px;
            }}
            .btn-simpan:hover {{
            background: #1d4ed8;
            }}
            #viewport-wrapper {{
            width: 100%;
            position: relative;
            overflow: hidden;
            }}
            #kanvas-slide {{
            position: absolute;
            top: 0;
            left: 50%;
            width: {lebarGambar}px;
            height: {tinggiGambar}px;
            background-image: url('{bgDataUri}');
            background-size: 100% 100%;
            background-repeat: no-repeat;
            transform-origin: top center;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
            }}
            .blok-teks {{
            position: absolute;
            line-height: 1.18;
            letter-spacing: -0.01em;
            white-space: pre-wrap;
            word-wrap: break-word;
            padding: 2px 4px;
            outline: 2px solid transparent;
            cursor: text;
            }}
            .blok-teks:hover {{
            outline: 2px dashed rgba(56, 189, 248, 0.8);
            }}
            .blok-teks.terpilih,
            .blok-teks:focus {{
            outline: 2px solid #2563eb;
            background-color: rgba(37, 99, 235, 0.04);
            z-index: 10;
            }}
            .move-handle {{
            display: none;
            position: absolute;
            top: -34px;
            left: 50%;
            transform: translateX(-50%);
            width: 32px;
            height: 28px;
            background: #2563eb;
            color: #ffffff;
            font-size: 18px;
            line-height: 28px;
            text-align: center;
            border-radius: 6px;
            cursor: move;
            pointer-events: auto;
            user-select: none;
            z-index: 25;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
            }}
            .handle {{
            display: none;
            position: absolute;
            width: 18px;
            height: 18px;
            background: #ffffff;
            border: 3px solid #2563eb;
            border-radius: 3px;
            pointer-events: auto;
            user-select: none;
            z-index: 20;
            }}
            .blok-teks.terpilih .move-handle,
            .blok-teks:focus .move-handle,
            .blok-teks.terpilih .handle,
            .blok-teks:focus .handle {{
            display: block;
            }}
            .handle.tl {{ top: -9px; left: -9px; cursor: nwse-resize; }}
            .handle.tr {{ top: -9px; right: -9px; cursor: nesw-resize; }}
            .handle.bl {{ bottom: -9px; left: -9px; cursor: nesw-resize; }}
            .handle.br {{ bottom: -9px; right: -9px; cursor: nwse-resize; }}
        </style>
        </head>
        <body>
        <div class="editor-bar">
            <select id="pilih-font" class="pilih-font" onchange="ubahFont(this.value)">
            <option value="'Inter', sans-serif">Inter</option>
            <option value="'Poppins', sans-serif">Poppins</option>
            <option value="'Roboto', sans-serif">Roboto</option>
            <option value="Arial, sans-serif">Arial</option>
            </select>

            <div class="pemisah"></div>

            <div class="kontrol-ukuran">
            <button type="button" onclick="ubahUkuran(-1)">−</button>
            <input type="number" id="input-ukuran" value="60" onchange="setUkuranLangsung(this.value)">
            <button type="button" onclick="ubahUkuran(1)">+</button>
            </div>

            <div class="pemisah"></div>

            <button type="button" id="btn-bold" class="btn-tool" onclick="toggleBold()"><b>B</b></button>
            <button type="button" id="btn-italic" class="btn-tool" onclick="toggleItalic()"><i>I</i></button>
            <button type="button" id="btn-underline" class="btn-tool" onclick="toggleUnderline()"><u>U</u></button>

            <div class="pemisah"></div>

            <div class="warna-wrapper" title="Warna Teks">
            <span>T</span>
            <div id="garis-warna"></div>
            <input type="color" id="input-warna" oninput="ubahWarna(this.value)">
            </div>

            <div class="pemisah"></div>

            <button type="button" id="align-left" class="btn-tool" onclick="setAlign('left')" title="Rata Kiri">☰</button>
            <button type="button" id="align-center" class="btn-tool" onclick="setAlign('center')" title="Rata Tengah">≡</button>
            <button type="button" id="align-right" class="btn-tool" onclick="setAlign('right')" title="Rata Kanan">≣</button>
            <button type="button" id="align-justify" class="btn-tool" onclick="setAlign('justify')" title="Rata Kiri-Kanan">▤</button>

            <button type="button" class="btn-simpan" onclick="simpanSebagaiPng()">Simpan PNG</button>
        </div>

        <div id="viewport-wrapper">
            <div id="kanvas-slide">
        {semuaBlokHtml}
            </div>
        </div>

        <script>
            const lebarAsli = {lebarGambar};
            const tinggiAsli = {tinggiGambar};
            let skalaAktif = 1;
            let blokAktif = null;

            function sesuaikanSkala() {{
            const wrapper = document.getElementById('viewport-wrapper');
            const kanvas = document.getElementById('kanvas-slide');
            const lebarTersedia = wrapper.clientWidth || (window.innerWidth - 32);
            skalaAktif = Math.min(1, lebarTersedia / lebarAsli);

            kanvas.style.transform = `translateX(-50%) scale(${{skalaAktif}})`;
            wrapper.style.height = `${{tinggiAsli * skalaAktif}}px`;
            }}

            function pilihBlok(el) {{
            document.querySelectorAll('.blok-teks').forEach(b => b.classList.remove('terpilih'));
            blokAktif = el;
            blokAktif.classList.add('terpilih');

            const styleKomputasi = window.getComputedStyle(blokAktif);
            document.getElementById('input-ukuran').value = parseInt(styleKomputasi.fontSize, 10);

            const isBold = parseInt(styleKomputasi.fontWeight, 10) >= 600;
            document.getElementById('btn-bold').classList.toggle('aktif', isBold);
            document.getElementById('btn-italic').classList.toggle('aktif', styleKomputasi.fontStyle === 'italic');
            document.getElementById('btn-underline').classList.toggle('aktif', styleKomputasi.textDecorationLine.includes('underline'));

            const hexWarna = rgbKeHex(styleKomputasi.color);
            document.getElementById('input-warna').value = hexWarna;
            document.getElementById('garis-warna').style.backgroundColor = hexWarna;

            ['left', 'center', 'right', 'justify'].forEach(al => {{
                document.getElementById('align-' + al).classList.toggle('aktif', styleKomputasi.textAlign === al);
            }});
            }}

            function rgbKeHex(rgb) {{
            const hasil = rgb.match(/\\d+/g);
            if (!hasil) return '#000000';
            return '#' + hasil.slice(0, 3).map(x => parseInt(x, 10).toString(16).padStart(2, '0')).join('');
            }}

            function ubahFont(font) {{
            if (blokAktif) blokAktif.style.fontFamily = font;
            }}

            function ubahUkuran(delta) {{
            if (!blokAktif) return;
            const saatIni = parseInt(window.getComputedStyle(blokAktif).fontSize, 10);
            const baru = Math.max(8, saatIni + delta);
            blokAktif.style.fontSize = baru + 'px';
            document.getElementById('input-ukuran').value = baru;
            }}

            function setUkuranLangsung(val) {{
            if (!blokAktif) return;
            const baru = Math.max(8, parseInt(val, 10) || 12);
            blokAktif.style.fontSize = baru + 'px';
            }}

            function toggleBold() {{
            if (!blokAktif) return;
            const isBold = parseInt(window.getComputedStyle(blokAktif).fontWeight, 10) >= 600;
            blokAktif.style.fontWeight = isBold ? '400' : '700';
            document.getElementById('btn-bold').classList.toggle('aktif', !isBold);
            }}

            function toggleItalic() {{
            if (!blokAktif) return;
            const isItalic = window.getComputedStyle(blokAktif).fontStyle === 'italic';
            blokAktif.style.fontStyle = isItalic ? 'normal' : 'italic';
            document.getElementById('btn-italic').classList.toggle('aktif', !isItalic);
            }}

            function toggleUnderline() {{
            if (!blokAktif) return;
            const isUnder = window.getComputedStyle(blokAktif).textDecorationLine.includes('underline');
            blokAktif.style.textDecoration = isUnder ? 'none' : 'underline';
            document.getElementById('btn-underline').classList.toggle('aktif', !isUnder);
            }}

            function ubahWarna(hex) {{
            if (!blokAktif) return;
            blokAktif.style.color = hex;
            document.getElementById('garis-warna').style.backgroundColor = hex;
            }}

            function setAlign(align) {{
            if (!blokAktif) return;
            blokAktif.style.textAlign = align;
            ['left', 'center', 'right', 'justify'].forEach(al => {{
                document.getElementById('align-' + al).classList.toggle('aktif', al === align);
            }});
            }}

            document.querySelectorAll('.blok-teks').forEach(el => {{
            el.addEventListener('focus', () => pilihBlok(el));
            el.addEventListener('mousedown', () => pilihBlok(el));
            }});

            document.addEventListener('mousedown', (e) => {{
            if (!e.target.closest('.blok-teks') && !e.target.closest('.editor-bar')) {{
                document.querySelectorAll('.blok-teks').forEach(b => b.classList.remove('terpilih'));
                blokAktif = null;
            }}
            }});

            let sedangDrag = null;
            let sedangResize = null;

            document.querySelectorAll('.move-handle').forEach(mover => {{
            mover.addEventListener('mousedown', (e) => {{
                e.preventDefault();
                e.stopPropagation();

                const blok = mover.parentElement;
                pilihBlok(blok);
                sedangDrag = {{
                blok: blok,
                startX: e.clientX,
                startY: e.clientY,
                awalLeft: parseFloat(blok.style.left) || 0,
                awalTop: parseFloat(blok.style.top) || 0
                }};
            }});
            }});

            document.querySelectorAll('.handle').forEach(handle => {{
            handle.addEventListener('mousedown', (e) => {{
                e.preventDefault();
                e.stopPropagation();

                const blok = handle.parentElement;
                pilihBlok(blok);
                sedangResize = {{
                blok: blok,
                arah: handle.getAttribute('data-arah'),
                startX: e.clientX,
                startY: e.clientY,
                awalLeft: parseFloat(blok.style.left) || 0,
                awalTop: parseFloat(blok.style.top) || 0,
                awalWidth: blok.offsetWidth,
                awalHeight: blok.offsetHeight
                }};
            }});
            }});

            window.addEventListener('mousemove', (e) => {{
            if (sedangDrag) {{
                const dx = (e.clientX - sedangDrag.startX) / skalaAktif;
                const dy = (e.clientY - sedangDrag.startY) / skalaAktif;
                const {{ blok, awalLeft, awalTop }} = sedangDrag;

                const maxLeft = Math.max(0, lebarAsli - blok.offsetWidth);
                const maxTop = Math.max(0, tinggiAsli - blok.offsetHeight);

                blok.style.left = Math.min(maxLeft, Math.max(0, awalLeft + dx)) + 'px';
                blok.style.top = Math.min(maxTop, Math.max(0, awalTop + dy)) + 'px';
                return;
            }}

            if (sedangResize) {{
                const dx = (e.clientX - sedangResize.startX) / skalaAktif;
                const dy = (e.clientY - sedangResize.startY) / skalaAktif;
                const {{ blok, arah, awalLeft, awalTop, awalWidth, awalHeight }} = sedangResize;

                let baruLeft = awalLeft;
                let baruTop = awalTop;
                let baruWidth = awalWidth;
                let baruHeight = awalHeight;

                if (arah.includes('r')) {{
                baruWidth = Math.max(40, awalWidth + dx);
                }}
                if (arah.includes('l')) {{
                const potensiWidth = awalWidth - dx;
                if (potensiWidth >= 40) {{
                    baruWidth = potensiWidth;
                    baruLeft = awalLeft + dx;
                }}
                }}
                if (arah.includes('b')) {{
                baruHeight = Math.max(20, awalHeight + dy);
                }}
                if (arah.includes('t')) {{
                const potensiHeight = awalHeight - dy;
                if (potensiHeight >= 20) {{
                    baruHeight = potensiHeight;
                    baruTop = awalTop + dy;
                }}
                }}

                blok.style.left = baruLeft + 'px';
                blok.style.top = baruTop + 'px';
                blok.style.width = baruWidth + 'px';
                blok.style.minHeight = baruHeight + 'px';
            }}
            }});

            window.addEventListener('mouseup', () => {{
            sedangDrag = null;
            sedangResize = null;
            }});

            async function simpanSebagaiPng() {{
            const kanvas = document.getElementById('kanvas-slide');
            document.querySelectorAll('.blok-teks').forEach(b => b.classList.remove('terpilih'));
            blokAktif = null;

            const leftSebelumnya = kanvas.style.left;
            const transformSebelumnya = kanvas.style.transform;

            kanvas.style.left = '0px';
            kanvas.style.transform = 'none';

            const hasilCanvas = await html2canvas(kanvas, {{
                width: lebarAsli,
                height: tinggiAsli,
                x: 0,
                y: 0,
                scrollX: 0,
                scrollY: 0,
                scale: 1
            }});

            kanvas.style.left = leftSebelumnya;
            kanvas.style.transform = transformSebelumnya;

            const link = document.createElement('a');
            link.download = document.title + '_edited.png';
            link.href = hasilCanvas.toDataURL('image/png');
            link.click();
            }}

            window.addEventListener('resize', sesuaikanSkala);
            sesuaikanSkala();
        </script>
        </body>
        </html>
        """

        if folderHtml:
            os.makedirs(folderHtml, exist_ok=True)

        with open(pathOutputHtml, "w", encoding="utf-8") as fileHtml:
            fileHtml.write(isiHtml)

        return pathOutputHtml