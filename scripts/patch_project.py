#!/usr/bin/env python3
"""Aplica a identidade Newteen Cloud ao código oficial do Nextcloud Android.

Uso: python3 patch_project.py <pasta do nextcloud/android>

Regra: o que é essencial (servidor fixo, applicationId) FALHA a compilação se
não for encontrado, para nunca publicares um APK sem a ligação ao teu servidor.
O que é cosmético apenas gera um aviso.
"""
import re
import shutil
import sys
from pathlib import Path

APP_ID = "pt.newteen.cloud"
SERVER = "https://cloud.newteen.pt"

root = Path(sys.argv[1]).resolve()
res = root / "app" / "src" / "main" / "res"
kit = Path(__file__).resolve().parents[1]
warnings = []


def fail(msg):
    raise SystemExit(f"ERRO: {msg}")


def values_files():
    # Só ficheiros base (values/), nunca traduções (values-xx/). 'main' primeiro.
    src = root / "app" / "src"
    files = sorted(src.glob("*/res/values/*.xml"), key=lambda p: (p.parts[-4] != "main", str(p)))
    return files


def set_resource(tag, name, value, required):
    """Altera <tag name="name">...</tag> (ou <tag name="name" />) no ficheiro base onde estiver."""
    open_re = re.compile(rf'<{tag}\b[^>]*\bname="{re.escape(name)}"[^>]*>', re.S)
    for f in values_files():
        text = f.read_text(encoding="utf-8")
        m = open_re.search(text)
        if not m:
            continue
        opening = m.group(0)
        if opening.endswith("/>"):  # forma vazia: <string name="x" />
            new_open = opening[:-2].rstrip() + ">"
            end = m.end()
        else:
            new_open = opening
            close = text.find(f"</{tag}>", m.end())
            if close == -1:
                continue
            end = close + len(f"</{tag}>")
        text = text[: m.start()] + new_open + value + f"</{tag}>" + text[end:]
        f.write_text(text, encoding="utf-8")
        print(f"  ok  {tag} {name} -> {value}  ({f.relative_to(root)})")
        return
    msg = f'<{tag} name="{name}"> não existe no upstream.'
    if required:
        diagnose(name)
        fail(msg)
    warnings.append(msg)


def diagnose(name):
    """Mostra onde (e como) o nome aparece no upstream, para ajustarmos o patch."""
    print(f"--- DIAGNÓSTICO: ocorrências de '{name}' no código upstream ---")
    n = 0
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix not in {".xml", ".kts", ".gradle", ".properties", ".kt", ".java"}:
            continue
        if any(x in f.parts for x in (".git", "build", ".gradle")):
            continue
        try:
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if name in line:
                    print(f"{f.relative_to(root)}:{i}: {line.strip()[:160]}")
                    n += 1
                    if n >= 25:
                        print("(...mais ocorrências omitidas)")
                        return
        except OSError:
            pass
    if n == 0:
        print("(nenhuma ocorrência)")
    print("Ficheiros de valores base encontrados:")
    for f in values_files()[:40]:
        print("  ", f.relative_to(root))


if not values_files():
    fail("Estrutura inesperada: não encontrei app/src/*/res/values/*.xml.")

print("Textos, servidor e identificadores:")
# --- Essencial: servidor fixo ---------------------------------------------
set_resource("string", "server_url", SERVER, required=True)
set_resource("bool", "show_server_url_input", "false", required=True)
# --- Marca (best effort) ---------------------------------------------------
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
for name, value in {"primary": "#008AC2", "primary_dark": "#004B66", "color_accent": "#00A0E3"}.items():
    set_resource("color", name, value, required=False)

# --- Ícones e recursos do kit ---------------------------------------------
print("Ícones:")
src_res = kit / "branding" / "app" / "src" / "main" / "res"
for sub in src_res.iterdir():
    if sub.is_dir():
        dst = res / sub.name
        dst.mkdir(parents=True, exist_ok=True)
        for f in sub.iterdir():
            if f.is_file():
                shutil.copy2(f, dst / f.name)
print("  ok  mipmaps/drawables copiados")

# --- applicationId ----------------------------------------------------------
gradle = next((p for p in (root / "app" / "build.gradle.kts", root / "app" / "build.gradle") if p.exists()), None)
if not gradle:
    fail("app/build.gradle(.kts) não encontrado.")
g = gradle.read_text(encoding="utf-8")
pat = re.compile(r'(applicationId\s*=?\s*)"[^"]+"')
n = len(pat.findall(g))
if n == 0:
    fail("applicationId não encontrado no Gradle; não alterei o identificador.")
gradle.write_text(pat.sub(rf'\1"{APP_ID}"', g), encoding="utf-8")
print(f"  ok  applicationId -> {APP_ID}  ({n} ocorrência(s) em {gradle.name})")

for w in warnings:
    print(f"AVISO: {w}")
print("Personalização Newteen Cloud aplicada.")
