#!/usr/bin/env python3
"""Aplica a identidade Newteen Cloud ao código oficial do Nextcloud Android.

Uso: python3 patch_project.py <pasta do nextcloud/android>

Servidor fixo: o Nextcloud abre diretamente o login web (Login Flow v2) do endereço
guardado em webview_login_url e salta o campo do servidor. O que é essencial
FALHA a compilação se não for encontrado; o resto é só aviso.
"""
import re
import shutil
import sys
from pathlib import Path

APP_ID = "pt.newteen.cloud"
SERVER = "https://cloud.newteen.pt"
DEFAULT_LOGIN_PATH = "/index.php/login/v2"     # Login Flow v2 (o que a app usa para login web)

root = Path(sys.argv[1]).resolve()
res = root / "app" / "src" / "main" / "res"
kit = Path(__file__).resolve().parents[1]
warnings = []


def fail(msg):
    raise SystemExit(f"ERRO: {msg}")


def values_files():
    src = root / "app" / "src"
    return sorted(src.glob("*/res/values/*.xml"), key=lambda p: (p.parts[-4] != "main", str(p)))


def set_resource(tag, name, value, required):
    """Altera <tag name="name">..</tag> (ou <tag name="name" />) no ficheiro base onde estiver."""
    open_re = re.compile(rf'<{tag}\b[^>]*\bname="{re.escape(name)}"[^>]*>', re.S)
    for f in values_files():
        text = f.read_text(encoding="utf-8")
        m = open_re.search(text)
        if not m:
            continue
        opening = m.group(0)
        if opening.endswith("/>"):
            new_open, end = opening[:-2].rstrip() + ">", m.end()
        else:
            close = text.find(f"</{tag}>", m.end())
            if close == -1:
                continue
            new_open, end = opening, close + len(f"</{tag}>")
        f.write_text(text[: m.start()] + new_open + value + f"</{tag}>" + text[end:], encoding="utf-8")
        print(f"  ok  {name} -> {value}  ({f.relative_to(root)})")
        return
    msg = f'<{tag} name="{name}"> não existe no upstream.'
    if required:
        fail(msg)
    warnings.append(msg)


def find_login_path():
    """Lê do código oficial o caminho do login web (constante WEB_LOGIN)."""
    for f in sorted(root.rglob("*.kt")) + sorted(root.rglob("*.java")):
        if any(x in f.parts for x in (".git", "build")):
            continue
        m = re.search(r'\bWEB_LOGIN\s*(?::\s*String\s*)?=\s*"([^"]+)"', f.read_text(encoding="utf-8", errors="ignore"))
        if m:
            print(f"  ok  WEB_LOGIN = {m.group(1)}  ({f.relative_to(root)})")
            return m.group(1)
    warnings.append(f"WEB_LOGIN não encontrado; usei {DEFAULT_LOGIN_PATH}")
    return DEFAULT_LOGIN_PATH


if not values_files():
    fail("Estrutura inesperada: não encontrei app/src/*/res/values/*.xml.")

print("Servidor e identificadores:")
find_login_path()   # só informativo
login_url = SERVER.rstrip("/") + "/index.php/login/v2"
set_resource("string", "webview_login_url", login_url, required=True)   # essencial
set_resource("bool", "show_server_url_input", "false", required=False)  # esconde o campo do servidor
set_resource("bool", "disable_intro", "true", required=False)           # evita conflito com o ecrã de boas-vindas
set_resource("bool", "is_branded_client", "true", required=False)         # esconde as apps do ecossistema Nextcloud
for name, value in {
    "app_name": "Newteen Cloud",
    "name_for_branded_user_agent": "Newteen Cloud",
    "account_type": APP_ID,
    "authority": APP_ID,
    "document_provider_authority": APP_ID + ".documents",
    "file_provider_authority": APP_ID + ".files",
    "image_cache_provider_authority": APP_ID + ".imageCache.provider",
}.items():
    set_resource("string", name, value, required=False)

print("Ícones:")
src_res = kit / "branding" / "app" / "src" / "main" / "res"
for sub in src_res.iterdir():
    if sub.is_dir():
        dst = res / sub.name
        dst.mkdir(parents=True, exist_ok=True)
        for f in sub.iterdir():
            if f.is_file():
                shutil.copy2(f, dst / f.name)
print("  ok  ícones copiados")

gradle = next((p for p in (root / "app" / "build.gradle.kts", root / "app" / "build.gradle") if p.exists()), None)
if not gradle:
    fail("app/build.gradle(.kts) não encontrado.")
g = gradle.read_text(encoding="utf-8")
pat = re.compile(r'(applicationId\s*=?\s*)"[^"]+"')
n = len(pat.findall(g))
if n == 0:
    fail("applicationId não encontrado no Gradle.")
gradle.write_text(pat.sub(rf'\1"{APP_ID}"', g), encoding="utf-8")
print(f"  ok  applicationId -> {APP_ID}  ({n} ocorrência(s))")

for w in warnings:
    print(f"AVISO: {w}")
print("Personalização Newteen Cloud aplicada.")
