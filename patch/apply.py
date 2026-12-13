#!/usr/bin/env python3
"""Накладывает Noctegram на чистые исходники Telegram. Запуск: apply.py <папка tg>"""
import json, os, pathlib, re, shutil, sys
from PIL import Image

root, here = pathlib.Path(sys.argv[1]), pathlib.Path(__file__).parent
PACKAGE, NAME = "app.noctegram.messenger", "Noctegram"

def sub(path, pattern, value):
    f = root / path
    text, n = re.subn(pattern, lambda m: value, f.read_text(encoding="utf-8"))
    if not n:
        sys.exit(f"Не найдено в {path}: {pattern}. Upstream изменился.")
    f.write_text(text, encoding="utf-8")

vars_java = "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java"
api_id, api_hash = os.environ.get("TG_API_ID", ""), os.environ.get("TG_API_HASH", "")
if not api_id.isdigit() or not re.fullmatch(r"[0-9a-f]{32}", api_hash):
    sys.exit("Добавьте секреты TG_API_ID и TG_API_HASH")
sub(vars_java, r"APP_ID = [^;]+;", f"APP_ID = {api_id};")
sub(vars_java, r"APP_HASH = [^;]+;", f'APP_HASH = "{api_hash}";')
sub("gradle.properties", r"APP_PACKAGE=\S+", f"APP_PACKAGE={PACKAGE}")
sub("TMessagesProj/src/main/res/values/strings.xml", r'<string name="AppName">[^<]*</string>', f'<string name="AppName">{NAME}</string>')

# google-services.json привязан к имени пакета
for f in root.glob("**/google-services.json"):
    data = json.loads(f.read_text())
    for client in data["client"]:
        info = client["client_info"]["android_client_info"]
        info["package_name"] = info["package_name"].replace("org.telegram.messenger", PACKAGE)
    f.write_text(json.dumps(data))

# своя иконка: заменяем png и убираем адаптивные xml, у которых есть png-замена
icon = Image.open(here / "icon.png").convert("RGBA")
replaced = set()
for f in root.glob("TMessagesProj*/src/*/res/mipmap*/ic_launcher*.png"):
    with Image.open(f) as old:
        size = old.size
    icon.resize(size, Image.LANCZOS).save(f)
    replaced.add(f.stem)
if not replaced:
    print("ВНИМАНИЕ: иконки не найдены, остаётся исходная. Не раздавайте такой APK.")
for f in root.glob("TMessagesProj*/src/*/res/mipmap-anydpi*/*.xml"):
    if f.stem in replaced:
        f.unlink()

# свои файлы поверх upstream (сюда будут добавляться функции мода)
overlay = here.parent / "overlay"
shutil.copytree(overlay, root, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".gitkeep"))
print("Noctegram наложен")
