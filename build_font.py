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
