from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile, ZIP_DEFLATED
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path.cwd()
OUT = ROOT / "dist"
OUT.mkdir(exist_ok=True)

source = "https://raw.githubusercontent.com/google/fonts/main/ofl/notoserifhebrew/NotoSerifHebrew%5Bwdth%2Cwght%5D.ttf"
download = OUT / "source.ttf"
urlretrieve(source, download)

font = TTFont(download)
axes = {a.axisTag for a in font["fvar"].axes}
location = {}
if "wght" in axes:
    location["wght"] = 900
if "wdth" in axes:
    location["wdth"] = 75
if location:
    font = instantiateVariableFont(font, location, inplace=True)

names = font["name"]
for name_id, value in ((1, "Keter Hakodesh"), (2, "Regular"), (4, "Keter Hakodesh"), (6, "KeterHakodesh-Regular"), (16, "Keter Hakodesh"), (17, "Regular")):
    for record in names.names:
        if record.nameID == name_id:
            record.string = value.encode(record.getEncoding(), errors="replace")
names.setName("Keter Hakodesh", 1, 3, 1, 0x409)
names.setName("Regular", 2, 3, 1, 0x409)
names.setName("Keter Hakodesh", 4, 3, 1, 0x409)
names.setName("KeterHakodesh-Regular", 6, 3, 1, 0x409)

# Add a restrained ornamental crown to Hebrew letter outlines.
# The decoration is part of the glyph itself, not a colored overlay.
import unicodedata
from fontTools.pens.ttGlyphPen import TTGlyphPen

glyph_set = font.getGlyphSet()
cmap = font.getBestCmap()
glyf = font["glyf"]
decorated = set()

def add_crown(glyph_name):
    original = glyf[glyph_name]
    if original.isComposite():
        # Drawing through the glyph set resolves composite components safely.
        pass
    bounds = original
    try:
        bounds.recalcBounds(glyf)
        x_min, y_min, x_max, y_max = bounds.xMin, bounds.yMin, bounds.xMax, bounds.yMax
    except Exception:
        return
    advance = font["hmtx"].metrics[glyph_name][0]
    if x_max <= x_min or advance <= 0:
        return
    width = min(300, max(150, int((x_max - x_min) * 0.58)))
    cx = (x_min + x_max) // 2
    y = y_max + 28
    half = width // 2
    pen = TTGlyphPen(glyph_set)
    glyf[glyph_name].draw(pen, glyph_set)
    # A small three-point crown with curved shoulders and a diamond finial.
    pen.moveTo((cx-half, y))
    pen.lineTo((cx-half, y+24))
    pen.curveTo((cx-half+24, y+18), (cx-half+38, y+58), (cx-42, y+68))
    pen.lineTo((cx, y+112))
    pen.lineTo((cx+42, y+68))
    pen.curveTo((cx+half-38, y+58), (cx+half-24, y+18), (cx+half, y+24))
    pen.lineTo((cx+half, y))
    pen.closePath()
    # Fine horizontal band beneath the crown.
    pen.moveTo((cx-half, y-12))
    pen.lineTo((cx+half, y-12))
    pen.lineTo((cx+half, y-2))
    pen.lineTo((cx-half, y-2))
    pen.closePath()
    # Central jewel.
    pen.moveTo((cx, y+128))
    pen.lineTo((cx+17, y+111))
    pen.lineTo((cx, y+94))
    pen.lineTo((cx-17, y+111))
    pen.closePath()
    glyf[glyph_name] = pen.glyph()
    decorated.add(glyph_name)

for codepoint, glyph_name in cmap.items():
    if 0x0590 <= codepoint <= 0x05FF and unicodedata.category(chr(codepoint)).startswith("L"):
        add_crown(glyph_name)

if decorated:
    for glyph_name in decorated:
        glyf[glyph_name].recalcBounds(glyf)
    top = max(glyf[glyph_name].yMax for glyph_name in decorated)
    font["head"].yMax = max(font["head"].yMax, top + 20)
    font["hhea"].ascent = max(font["hhea"].ascent, top + 20)
    if "OS/2" in font:
        font["OS/2"].sTypoAscender = max(font["OS/2"].sTypoAscender, top + 20)
        font["OS/2"].usWinAscent = max(font["OS/2"].usWinAscent, top + 20)

font.flavor = None
ttf = OUT / "KeterHakodesh.ttf"
font.save(ttf)

install = r'''$ErrorActionPreference = "Stop"
$fontFile = Join-Path $PSScriptRoot "KeterHakodesh.ttf"
$fontsDir = Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts"
New-Item -ItemType Directory -Force -Path $fontsDir | Out-Null
$target = Join-Path $fontsDir "KeterHakodesh.ttf"
Copy-Item -Force $fontFile $target
$regPath = "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts"
New-Item -Path $regPath -Force | Out-Null
New-ItemProperty -Path $regPath -Name "Keter Hakodesh (TrueType)" -Value $target -PropertyType String -Force | Out-Null
Write-Host "הגופן הותקן. מומלץ לסגור ולפתוח מחדש תוכנות."
'''
(OUT / "Install.ps1").write_text(install, encoding="utf-8-sig")

uninstall = r'''$regPath = "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts"
Remove-ItemProperty -Path $regPath -Name "Keter Hakodesh (TrueType)" -ErrorAction SilentlyContinue
$target = Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts\KeterHakodesh.ttf"
Remove-Item $target -Force -ErrorAction SilentlyContinue
Write-Host "הגופן הוסר."
'''
(OUT / "Uninstall.ps1").write_text(uninstall, encoding="utf-8-sig")
(OUT / "הוראות.txt").write_text("כתר הקודש – חבילת גופן\n\n1. חלץ את קובץ ה-ZIP.\n2. לחץ לחיצה ימנית על Install.ps1 ובחר הפעל באמצעות PowerShell.\n3. הגופן מותקן למשתמש הנוכחי.\n\nלהסרה: הפעל את Uninstall.ps1.\nנדרש חיבור אינטרנט בזמן תהליך הבנייה בלבד.\n", encoding="utf-8")
with ZipFile(OUT / "Keter_Hakodesh_Windows_Font_Package.zip", "w", ZIP_DEFLATED) as z:
    for p in OUT.iterdir():
        if p.is_file() and p.name != "source.ttf" and p.name != "Keter_Hakodesh_Windows_Font_Package.zip":
            z.write(p, p.name)
