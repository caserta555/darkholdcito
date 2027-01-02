# El Darkholdcito

Grimorio y catálogo web estático de guías de cómics (con foco inicial en **Actualidad Marvel**), servido con GitHub Pages y respaldado por un servidor local sin caché y scripts de apoyo en Python.

## Estructura del proyecto

- `index.html` — Estructura base y menú lateral colapsable.
- `css/estilo.css` — Estilos, matrices anuales, tooltips flotantes y control de spoilers.
- `js/app.js` — Carga dinámica de `md/guias.json`, renderizado Markdown con `marked`, persistencia en `localStorage`, sinopsis y tooltips.
- `assets/iconos/` — Favicon, logo y Sprite/iconos de sección.
- `md/` — Índice `guias.json` y guías en Markdown por universo (`marvel/`, `dc/`, `starwars/`).
- `scripts/servidor_local.py` — Servidor HTTP local sin caché que abre `http://localhost:8000`.
- `scripts/generar_matriz_marvel.py` — Consulta la API de MediaWiki de `marvel.fandom.com` (usando `Cover Date`) para generar tablas anuales.

## Réplica en local tras `git clone`

1. Clonar y entrar al repositorio:
   ```bash
   git clone [https://github.com/caserta555/darkholdcito.git](https://github.com/caserta555/darkholdcito.git)
   cd darkholdcito
   ```

2. Crear y activar el entorno virtual e instalar dependencias:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Arrancar el servidor local sin caché (la librería estándar basta para este script):
   ```bash
   python3 scripts/servidor_local.py
   ```
   Se abrirá `http://localhost:8000`.

4. *(Opcional)* Generar/actualizar una matriz anual desde Fandom (con caché local en `scripts/.cache_fandom/`):
   ```bash
   .venv/bin/python scripts/generar_matriz_marvel.py --anio 2024 --json-out scripts/.cache_fandom/marvel_2024.json
   ```

5. Si se instalan nuevos paquetes usar: "pip freeze > requirements.txt"

## Publicación en GitHub Pages

La rama `main` (raíz `/`) se publica en `https://caserta555.github.io/darkholdcito/`. Antes de hacer `git push`, revisa con `git status` que no se cuelen `.venv/` ni `scripts/.cache_fandom/`.