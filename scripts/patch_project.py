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

# ---------------------------------------------------------------------------
# MENU DO CABEÇALHO (substitui Assistente / Talk / Notes / Mais)
# Lista de RESERVA: a app usa a lista definida no servidor (app newteenlinks) e
# só recorre a esta se nunca conseguiu falar com o servidor.
# Ícones: mail, calendar, chat, contacts, notes, photo, folder, tasks, link, apps
# ---------------------------------------------------------------------------
BUTTONS = [   # até 3 botões visíveis: (nome, caminho, ícone)
    ("Mail", "/apps/mail", "mail"),
    ("Calendário", "/apps/calendar", "calendar"),
    ("Talk", "/apps/spreed", "chat"),
]
MORE = [      # lista do botão "Mais": (nome, caminho)
    ("Contactos", "/apps/contacts"),
    ("Notas", "/apps/notes"),
    ("Fotos", "/apps/photos"),
    ("Painel", "/apps/dashboard"),
]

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


# ---------------------------------------------------------------------------
# Menu personalizado no cabeçalho do menu lateral (lista lida do servidor)
# ---------------------------------------------------------------------------
ICON_PATHS = {
    "mail": "M20,4H4C2.9,4 2.01,4.9 2.01,6L2,18c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V6c0,-1.1 -0.9,-2 -2,-2zM20,8l-8,5 -8,-5V6l8,5 8,-5v2z",
    "calendar": "M19,3h-1V1h-2v2H8V1H6v2H5C3.89,3 3.01,3.9 3.01,5L3,19c0,1.1 0.89,2 2,2h14c1.1,0 2,-0.9 2,-2V5c0,-1.1 -0.9,-2 -2,-2zM19,19H5V8h14v11z",
    "chat": "M20,2H4C2.9,2 2,2.9 2,4v18l4,-4h14c1.1,0 2,-0.9 2,-2V4C22,2.9 21.1,2 20,2z",
    "contacts": "M12,12c2.21,0 4,-1.79 4,-4s-1.79,-4 -4,-4 -4,1.79 -4,4 1.79,4 4,4zM12,14c-2.67,0 -8,1.34 -8,4v2h16v-2c0,-2.66 -5.33,-4 -8,-4z",
    "notes": "M3,18h12v-2H3v2zM3,6v2h18V6H3zM3,13h18v-2H3v2z",
    "photo": "M21,19V5c0,-1.1 -0.9,-2 -2,-2H5c-1.1,0 -2,0.9 -2,2v14c0,1.1 0.9,2 2,2h14c1.1,0 2,-0.9 2,-2zM8.5,13.5l2.5,3.01L14.5,12l4.5,6H5l3.5,-4.5z",
    "folder": "M10,4H4c-1.1,0 -1.99,0.9 -1.99,2L2,18c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2V8c0,-1.1 -0.9,-2 -2,-2h-8l-2,-2z",
    "tasks": "M9,16.17L4.83,12l-1.42,1.41L9,19 21,7l-1.41,-1.41z",
    "link": "M3.9,12c0,-1.71 1.39,-3.1 3.1,-3.1h4V7H7c-2.76,0 -5,2.24 -5,5s2.24,5 5,5h4v-1.9H7c-1.71,0 -3.1,-1.39 -3.1,-3.1zM8,13h8v-2H8v2zM17,7h-4v1.9h4c1.71,0 3.1,1.39 3.1,3.1s-1.39,3.1 -3.1,3.1h-4V17h4c2.76,0 5,-2.24 5,-5s-2.24,-5 -5,-5z",
    "apps": "M4,8h4V4H4V8zM10,20h4v-4h-4V20zM4,20h4v-4H4V20zM4,14h4v-4H4V14zM10,14h4v-4h-4V14zM16,4v4h4V4H16zM10,8h4V4h-4V8zM16,14h4v-4h-4V14zM16,20h4v-4h-4V20z",
}

JAVA_TEMPLATE = """package com.nextcloud.client.newteen;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.PopupMenu;
import android.widget.TextView;

import com.owncloud.android.R;
import com.owncloud.android.ui.activity.ExternalSiteWebView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Newteen Cloud: botoes do cabecalho do menu lateral com links lidos do servidor
 * (app Nextcloud "newteenlinks"). Sem rede, usa a ultima lista guardada ou a lista de reserva.
 */
public final class NewteenMenu {
    private static final String SERVER = "@@SERVER@@";
    private static final String LINKS_URL = SERVER + "/index.php/apps/newteenlinks/api/v1/links";
    private static final String PREFS = "newteen_menu";
    private static final String KEY = "links_json";
    private static final String DEFAULTS = "@@DEFAULTS@@";
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();

    private NewteenMenu() { }

    private static final class Parsed {
        final List<String[]> buttons = new ArrayList<>();
        final List<String[]> more = new ArrayList<>();
    }

    public static void apply(final Activity activity, final View banner) {
        try {
            final SharedPreferences prefs = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            final String cached = prefs.getString(KEY, DEFAULTS);
            if (!render(activity, banner, cached)) {
                render(activity, banner, DEFAULTS);
            }
            refresh(activity, banner, prefs, cached);
        } catch (Exception e) {
            // nunca partir o menu lateral por causa desta personalizacao
        }
    }

    private static void refresh(final Activity activity, final View banner,
                                final SharedPreferences prefs, final String current) {
        IO.execute(() -> {
            try {
                final HttpURLConnection conn = (HttpURLConnection) new URL(LINKS_URL).openConnection();
                try {
                    conn.setConnectTimeout(5000);
                    conn.setReadTimeout(5000);
                    conn.setRequestProperty("Accept", "application/json");
                    if (conn.getResponseCode() != 200) {
                        return;
                    }
                    final String body = read(conn.getInputStream());
                    if (body.equals(current) || parse(body) == null) {
                        return;
                    }
                    prefs.edit().putString(KEY, body).apply();
                    activity.runOnUiThread(() -> {
                        if (!activity.isFinishing()) {
                            render(activity, banner, body);
                        }
                    });
                } finally {
                    conn.disconnect();
                }
            } catch (Exception e) {
                // sem rede: mantem o que ja esta no ecra
            }
        });
    }

    private static String read(final InputStream in) throws Exception {
        final StringBuilder sb = new StringBuilder();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            final char[] buf = new char[2048];
            int n;
            while ((n = r.read(buf)) > 0 && sb.length() < 65536) {
                sb.append(buf, 0, n);
            }
        }
        return sb.toString();
    }

    private static Parsed parse(final String json) {
        try {
            final JSONObject root = new JSONObject(json);
            final Parsed out = new Parsed();
            collect(root.getJSONArray("buttons"), out.buttons, 3);
            collect(root.optJSONArray("more"), out.more, 30);
            return out;
        } catch (Exception e) {
            return null;
        }
    }

    private static void collect(final JSONArray array, final List<String[]> target, final int max) {
        if (array == null) {
            return;
        }
        for (int i = 0; i < array.length() && target.size() < max; i++) {
            final JSONObject o = array.optJSONObject(i);
            if (o == null) {
                continue;
            }
            final String name = o.optString("name", "").trim();
            String url = o.optString("url", "").trim();
            final String icon = o.optString("icon", "link");
            if (url.startsWith("/") && !url.startsWith("//")) {
                url = SERVER + url;
            }
            if (name.isEmpty() || !url.startsWith("https://")) {
                continue;
            }
            target.add(new String[] {name, url, icon});
        }
    }

    private static boolean render(final Activity activity, final View banner, final String json) {
        final Parsed parsed = parse(json);
        if (parsed == null) {
            return false;
        }
        final int[] ids = {
            R.id.drawer_ecosystem_assistant,
            R.id.drawer_ecosystem_talk,
            R.id.drawer_ecosystem_notes
        };
        for (int i = 0; i < ids.length; i++) {
            final View tile = banner.findViewById(ids[i]);
            if (tile == null) {
                continue;
            }
            if (i >= parsed.buttons.size()) {
                tile.setVisibility(View.GONE);
                continue;
            }
            final String[] b = parsed.buttons.get(i);
            tile.setVisibility(View.VISIBLE);
            label(tile, b[0], b[2]);
            tile.setOnClickListener(v -> open(activity, b[0], b[1]));
        }
        final View more = banner.findViewById(R.id.drawer_ecosystem_more);
        if (more != null) {
            if (parsed.more.isEmpty()) {
                more.setVisibility(View.GONE);
            } else {
                more.setVisibility(View.VISIBLE);
                more.setOnClickListener(v -> showMore(activity, v, parsed.more));
            }
        }
        return true;
    }

    private static int iconRes(final String name) {
        switch (name) {
@@ICONSWITCH@@
            default:
                return R.drawable.newteen_ic_link;
        }
    }

    private static void label(final View tile, final String title, final String icon) {
        if (!(tile instanceof ViewGroup)) {
            return;
        }
        final ViewGroup group = (ViewGroup) tile;
        for (int i = 0; i < group.getChildCount(); i++) {
            final View child = group.getChildAt(i);
            if (child instanceof TextView) {
                ((TextView) child).setText(title);
            } else if (child instanceof ImageView) {
                ((ImageView) child).setImageResource(iconRes(icon));
                child.setContentDescription(title);
            }
        }
    }

    private static void showMore(final Activity activity, final View anchor, final List<String[]> items) {
        final PopupMenu popup = new PopupMenu(activity, anchor);
        for (int i = 0; i < items.size(); i++) {
            popup.getMenu().add(0, i, i, items.get(i)[0]);
        }
        popup.setOnMenuItemClickListener(item -> {
            final String[] m = items.get(item.getItemId());
            open(activity, m[0], m[1]);
            return true;
        });
        popup.show();
    }

    private static void open(final Activity activity, final String title, final String url) {
        final Intent intent = new Intent(activity, ExternalSiteWebView.class);
        intent.putExtra(ExternalSiteWebView.EXTRA_TITLE, title);
        intent.putExtra(ExternalSiteWebView.EXTRA_URL, url);
        intent.putExtra(ExternalSiteWebView.EXTRA_SHOW_SIDEBAR, false);
        activity.startActivity(intent);
    }
}
"""


def jstr(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def install_menu():
    import json
    if len(BUTTONS) > 3:
        fail("BUTTONS tem mais de 3 itens (o cabeçalho só tem 3 botões).")
    for _, _, icon in BUTTONS:
        if icon not in ICON_PATHS:
            fail(f"Ícone desconhecido: {icon}")
    defaults = json.dumps({
        "version": 1,
        "buttons": [{"name": n, "url": p, "icon": i} for n, p, i in BUTTONS],
        "more": [{"name": n, "url": p, "icon": "link"} for n, p in MORE],
    }, ensure_ascii=True)
    switch = "".join(
        f'            case "{k}":\n                return R.drawable.newteen_ic_{k};\n' for k in ICON_PATHS)
    java = (JAVA_TEMPLATE.replace("@@SERVER@@", SERVER.rstrip("/"))
            .replace("@@DEFAULTS@@", jstr(defaults)[1:-1])
            .replace("@@ICONSWITCH@@", switch.rstrip("\n")))

    # ícones vetoriais
    drawable = root / "app" / "src" / "main" / "res" / "drawable"
    drawable.mkdir(parents=True, exist_ok=True)
    for k, d in ICON_PATHS.items():
        (drawable / f"newteen_ic_{k}.xml").write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="24dp" android:height="24dp"\n'
            '    android:viewportWidth="24" android:viewportHeight="24">\n'
            f'    <path android:fillColor="#FFFFFF" android:pathData="{d}"/>\n'
            '</vector>\n', encoding="utf-8")

    # classe Java
    jdir = root / "app" / "src" / "main" / "java" / "com" / "nextcloud" / "client" / "newteen"
    jdir.mkdir(parents=True, exist_ok=True)
    (jdir / "NewteenMenu.java").write_text(java, encoding="utf-8")

    # ligar à DrawerActivity: depois de mostrar a barra, os nossos cliques substituem os originais
    da = root / "app/src/main/java/com/owncloud/android/ui/activity/DrawerActivity.java"
    if not da.exists():
        fail("DrawerActivity.java não encontrado; o menu personalizado não foi aplicado.")
    code = da.read_text(encoding="utf-8")
    call = "showTopBanner(banner);"
    if code.count(call) != 1:
        fail(f"Esperava 1 ocorrência de '{call}' em DrawerActivity.java e encontrei {code.count(call)}. "
             "O Nextcloud mudou o menu lateral; é preciso ajustar o patch.")
    code = code.replace(call, call + "\n            com.nextcloud.client.newteen.NewteenMenu.apply(this, banner);")
    da.write_text(code, encoding="utf-8")
    print(f"  ok  menu: lista do servidor (reserva: {len(BUTTONS)} botões + {len(MORE)} em 'Mais')")


print("Menu do cabeçalho:")
install_menu()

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
