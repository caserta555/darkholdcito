import argparse
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

API_URL = "https://marvel.fandom.com/api.php"
WIKI_BASE = "https://marvel.fandom.com/wiki/"

RAIZ = Path(__file__).resolve().parent.parent
CACHE_DIR = Path(__file__).resolve().parent / ".cache_fandom"

MESES = [
    ("January", "ENE", "01"),
    ("February", "FEB", "02"),
    ("March", "MAR", "03"),
    ("April", "ABR", "04"),
    ("May", "MAY", "05"),
    ("June", "JUN", "06"),
    ("July", "JUL", "07"),
    ("August", "AGO", "08"),
    ("September", "SEP", "09"),
    ("October", "OCT", "10"),
    ("November", "NOV", "11"),
    ("December", "DIC", "12"),
]
NOMBRE_A_CORTO = {nombre: corto for nombre, corto, _ in MESES}

SERIES_CONFIG = [
    {
        "codigo": "EVE",
        "titulo_corto": "Blood Hunt",
        "categoria": "Blood_Hunt_Vol_1",
        "prefijo_titulo": "Blood Hunt Vol 1 ",
    },
    {
        "codigo": "FF",
        "titulo_corto": "Fantastic Four",
        "categoria": "Fantastic_Four_Vol_7",
        "prefijo_titulo": "Fantastic Four Vol 7 ",
    },
    {
        "codigo": "SPI",
        "titulo_corto": "Amazing Spider-Man",
        "categoria": "Amazing_Spider-Man_Vol_6",
        "prefijo_titulo": "Amazing Spider-Man Vol 6 ",
    },
    {
        "codigo": "AVE",
        "titulo_corto": "Avengers",
        "categoria": "Avengers_Vol_9",
        "prefijo_titulo": "Avengers Vol 9 ",
    },
    {
        "codigo": "UXM",
        "titulo_corto": "Uncanny X-Men",
        "categoria": "Uncanny_X-Men_Vol_6",
        "prefijo_titulo": "Uncanny X-Men Vol 6 ",
    },
]


def fetch_json(url: str) -> dict:
    req = Request(
        url,
        headers={
            "User-Agent": "ElDarkholdcitoBot/1.0 (local comic catalog script)",
            "Accept": "application/json",
        },
    )
    with urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def obtener_paginas_categoria(categoria: str) -> list[str]:
    titulos = []
    cmcontinue = ""
    while True:
        params = (
            f"?action=query&list=categorymembers&cmtitle=Category:{quote(categoria)}"
            f"&cmnamespace=0&cmlimit=500&format=json"
        )
        if cmcontinue:
            params += f"&cmcontinue={quote(cmcontinue)}"
        data = fetch_json(API_URL + params)
        members = data.get("query", {}).get("categorymembers", [])
        for m in members:
            titulo = m.get("title", "")
            if re.search(r"_\d+$", titulo.replace(" ", "_")):
                titulos.append(titulo)
        cmcontinue = data.get("continue", {}).get("cmcontinue", "")
        if not cmcontinue:
            break
        time.sleep(0.35)
    return sorted(set(titulos))


def obtener_html_parseado(titulo: str, usar_cache: bool = True) -> str:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    nombre_seguro = re.sub(r"[^A-Za-z0-9._-]", "_", titulo) + ".json"
    ruta_cache = CACHE_DIR / nombre_seguro

    if usar_cache and ruta_cache.exists():
        data = json.loads(ruta_cache.read_text(encoding="utf-8"))
        return data.get("html", "")

    url = (
        f"{API_URL}?action=parse&page={quote(titulo)}"
        f"&prop=text&format=json&redirects=1"
    )
    data = fetch_json(url)
    html_text = data.get("parse", {}).get("text", {}).get("*", "")
    if usar_cache and html_text:
        ruta_cache.write_text(json.dumps({"html": html_text}, ensure_ascii=False), encoding="utf-8")
    return html_text


def extraer_datos_numero(titulo: str, html_text: str) -> dict | None:
    soup = BeautifulSoup(html_text, "html.parser")
    infoboxes = soup.select("aside.portable-infobox")
    if not infoboxes:
        return None

    infobox_principal = infoboxes[0]

    # Cover Date y Release Date están en el primer infobox
    cover_mes = None
    cover_anio = None
    for item in infobox_principal.select("div.pi-item.pi-data"):
        label = item.select_one("h3.pi-data-label")
        val = item.select_one("div.pi-data-value")
        if not label or not val:
            continue
        label_txt = label.get_text(" ", strip=True).lower()
        val_txt = val.get_text(" ", strip=True)

        if "cover date" in label_txt:
            m_mes = re.search(
                r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b",
                val_txt,
            )
            m_anio = re.search(r"\b(19|20)\d{2}\b", val_txt)
            if m_mes:
                cover_mes = m_mes.group(1)
            if m_anio:
                cover_anio = int(m_anio.group(0))

    release_date = ""
    rel_el = infobox_principal.select_one('[data-source="ReleaseDate"] .pi-data-value')
    if rel_el:
        release_date = rel_el.get_text(" ", strip=True)

    # Guionista y dibujante están en el segundo infobox (Writers1, Pencilers1...)
    writers = []
    pencilers = []
    for box in infoboxes:
        if not writers:
            w_el = box.select_one('[data-source="Writers1"] .pi-data-value')
            if w_el:
                writers = [a.get_text(" ", strip=True) for a in w_el.select("a")]
        if not pencilers:
            p_el = box.select_one('[data-source="Pencilers1"] .pi-data-value')
            if p_el:
                pencilers = [a.get_text(" ", strip=True) for a in p_el.select("a")]

    # Si no hubiera Writers1/Pencilers1, usa el figcaption como respaldo
    autores_txt = ""
    if writers or pencilers:
        partes = []
        if writers:
            partes.append(", ".join(writers[:2]))
        if pencilers:
            partes.append(", ".join(pencilers[:2]))
        autores_txt = " / ".join(partes)
    else:
        cap = infobox_principal.select_one("figure.pi-item.pi-image figcaption.pi-caption")
        if cap:
            autores_txt = cap.get_text(" ", strip=True)

    # Número del cómic
    m_num = re.search(r"(?:^|[\s_])(\d+)$", titulo.strip())
    numero = f"#{m_num.group(1)}" if m_num else titulo

    # Portada
    portada = ""
    img_el = infobox_principal.select_one("figure.pi-item.pi-image img")
    if img_el:
        portada = img_el.get("src", "")

    return {
        "titulo": titulo,
        "numero": numero,
        "cover_mes": cover_mes,
        "cover_anio": cover_anio,
        "release_date": release_date,
        "autores": autores_txt,
        "url": WIKI_BASE + quote(titulo.replace(" ", "_")),
        "portada": portada,
    }


def construir_matriz_html(anio: int, filas: dict[str, dict[str, list[dict]]]) -> str:
    cabeceras_meses = "".join(f"<th>{corto}</th>" for _, corto, _ in MESES)
    cuerpo_filas = []

    for cfg in SERIES_CONFIG:
        cod = cfg["codigo"]
        celdas = [f"<th>{cod}</th>"]
        for _, corto, _ in MESES:
            entradas = filas.get(cod, {}).get(corto, [])
            if not entradas:
                celdas.append('<td class="vacio">-</td>')
                continue

            numeros = ", ".join(e["numero"] for e in entradas)
            partes_tip = []
            for e in entradas:
                lineas = [f"{cfg['titulo_corto']} {e['numero']}"]
                if e["autores"]:
                    lineas.append(e["autores"])
                if e["release_date"]:
                    lineas.append(f"Release: {e['release_date']}")
                partes_tip.append("\n".join(lineas))

            tooltip_raw = "\n\n".join(partes_tip)
            tooltip_escapado = (
                html.escape(tooltip_raw, quote=True)
                .replace("\r\n", "&#10;")
                .replace("\n", "&#10;")
            )
            celdas.append(
                f'<td class="dato" tabindex="0" data-tooltip="{tooltip_escapado}">{html.escape(numeros)}</td>'
            )
        cuerpo_filas.append("      <tr>\n        " + "\n        ".join(celdas) + "\n      </tr>")

    return (
        f'<h2 class="anio-header">{anio}</h2>\n\n'
        '<div class="tabla-scroll">\n'
        '  <table class="matriz-anual">\n'
        "    <thead>\n"
        f"      <tr><th>Serie</th>{cabeceras_meses}</tr>\n"
        "    </thead>\n"
        "    <tbody>\n"
        + "\n".join(cuerpo_filas)
        + "\n    </tbody>\n"
        "  </table>\n"
        "</div>"
    )


def main():
    parser = argparse.ArgumentParser(description="Genera matriz anual Marvel desde Fandom (Cover Date).")
    parser.add_argument("--anio", type=int, default=2024, help="Año de Cover Date a extraer.")
    parser.add_argument("--sin-cache", action="store_true", help="Ignora la caché local de páginas.")
    parser.add_argument("--json-out", type=Path, help="Guarda también los datos extraídos en JSON.")
    args = parser.parse_args()

    usar_cache = not args.sin_cache
    matriz_datos = {}
    filas_html = {}

    for cfg in SERIES_CONFIG:
        cod = cfg["codigo"]
        print(f"[{cod}] Buscando categoría {cfg['categoria']}...", flush=True)
        try:
            paginas = obtener_paginas_categoria(cfg["categoria"])
        except Exception as exc:
            print(f"  Aviso: no se pudo listar {cfg['categoria']} ({exc})", flush=True)
            continue

        filas_html[cod] = {corto: [] for _, corto, _ in MESES}
        matriz_datos[cod] = []

        for titulo in paginas:
            try:
                html_text = obtener_html_parseado(titulo, usar_cache=usar_cache)
                if not html_text:
                    continue
                info = extraer_datos_numero(titulo, html_text)
                if not info or info["cover_anio"] != args.anio or not info["cover_mes"]:
                    continue
                corto = NOMBRE_A_CORTO.get(info["cover_mes"])
                if not corto:
                    continue
                filas_html[cod][corto].append(info)
                matriz_datos[cod].append(info)
                time.sleep(0.2)
            except Exception as exc:
                print(f"  Aviso en {titulo}: {exc}", flush=True)

    html_salida = construir_matriz_html(args.anio, filas_html)
    print("\n" + html_salida)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"anio": args.anio, "series": matriz_datos}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\nJSON guardado en: {args.json_out}", flush=True)


if __name__ == "__main__":
    main()