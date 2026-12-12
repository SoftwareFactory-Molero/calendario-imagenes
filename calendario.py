#!/usr/bin/env python3
"""
calendario-imagenes — Genera un calendario A3 imprimible (12 páginas, 1 mes/página).

Escanea la carpeta actual buscando:
  - Fotos de mes:        Enero.jpg, 1. Enero.jpg, Mis vacaciones Enero.png
  - Fotos de día/especial: 22-01.png, 8. 17 marzo.png, 14. 25 julio.jpg

Genera:
  - calendario.html    (12 páginas A3 vertical, una por mes)
  -> Imprimir desde el navegador: Ctrl+P → Guardar como PDF

Uso:
    cd /ruta/con/fotos
    python3 calendario.py
    python3 calendario.py --year 2027
    python3 calendario.py --output mi_cal
    python3 calendario.py --theme clásico
    python3 calendario.py --theme moderno
    python3 calendario.py --theme natural
    python3 calendario.py --theme minimal
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
MESES_LOWER = [m.lower() for m in MESES]
DIAS_SEMANA = ["LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES", "SÁBADO", "DOMINGO"]


# ---------------------------------------------------------------------------
# Image scanning
# ---------------------------------------------------------------------------
IMAGEN_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".svg", ".tiff", ".tif"}


def _valid_img_ext(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() in IMAGEN_EXTS


def _month_from_name(name: str) -> tuple[str | None, tuple[int, int] | None]:
    """Check if filename contains a month name (case-insensitive).
    Returns (month_name_or_None, day_month_tuple_or_None).

    Supported patterns:
      - Month photos: "Enero.jpg", "1. Enero.jpg", "Mis vacaciones Enero.png"
      - Day photos: "05-01.png", "8. 17 marzo.png", "14. 25 julio.jpg"
        (Day photos need 2 numbers before the month: "N. DD mes")
    """
    name_lower = name.lower()
    _, ext = os.path.splitext(name_lower)
    if ext:
        name_lower = name_lower[: -len(ext)]

    day_month = None
    # Check for "N. DD mes" pattern (day photos): "8. 17 marzo", "14. 25 julio"
    # Also matches "32. 24 noviembre" where first number is just an ID
    # Rule: if there are 2+ numbers before the month, the LAST valid one is the day
    for i, ml in enumerate(MESES_LOWER):
        pattern = f" {ml}"
        if pattern in name_lower:
            idx = name_lower.index(pattern)
            before = name_lower[:idx].strip()
            # Split by dot or space
            parts = before.replace(".", " ").split()
            day_parts = []
            for part in parts:
                try:
                    day = int(part)
                    if 1 <= day <= 31:
                        day_parts.append(day)
                except ValueError:
                    continue
            # Day photo if there are 2+ numbers before the month (e.g. "8. 17", "32. 24")
            # The last valid number is the day
            if len(parts) >= 2:
                if day_parts:
                    day_month = (day_parts[-1], i + 1)
                else:
                    # No valid day numbers, treat as month photo
                    pass
                break

    if day_month:
        return (None, day_month)

    # Check for month name in filename (month photos)
    for i, ml in enumerate(MESES_LOWER):
        if ml in name_lower:
            return (MESES[i], None)

    return (None, None)


def scan_images(directory: str, year: int):
    """Return (month_main, day_images).

    month_main:   dict month_name -> filepath  (best single photo per month)
    day_images:   dict (day, month_num) -> filepath   e.g. (22, 1) -> "22-01.png"
    """
    month_main: dict[str, str] = {}
    day_images: dict[tuple[int, int], str] = {}

    for name in sorted(os.listdir(directory)):
        if not _valid_img_ext(name):
            continue
        full = os.path.join(directory, name)

        mes, day_month = _month_from_name(name)

        # If it's a day photo (DD mes pattern)
        if day_month:
            day, month_num = day_month
            day_images[(day, month_num)] = full
            continue

        # Fallback: check for DD-MM.ext pattern (old format)
        parts = name.lower().split(".")
        base_no_ext = ".".join(parts[:-1]) if len(parts) > 1 else name.lower()
        if "-" in base_no_ext:
            day_part, month_part = base_no_ext.rsplit("-", 1)
            try:
                day = int(day_part)
                month_num = int(month_part)
                if 1 <= day <= 31 and 1 <= month_num <= 12:
                    day_images[(day, month_num)] = full
                    continue
            except ValueError:
                pass

        # If it's a month photo
        if mes:
            name_lower = name.lower().split(".")[0] if "." in name.lower() else name.lower()
            # Exact match: "Enero.jpg"
            if name_lower == mes.lower():
                month_main[mes] = full
            # Contains match: "1. Enero.jpg", "Mis vacaciones Enero.png"
            elif mes not in month_main:
                month_main[mes] = full

    return month_main, day_images
def get_month_days(year: int, month: int) -> list[list[int | None]]:
    """Return a list of exactly 6 weeks, each week is a list of 7 days (Mon-Sun).

    None means empty cell (day outside the month or padding row).
    Always returns 6 rows to keep uniform cell sizes across all months.
    """
    import calendar
    cal = calendar.Calendar(firstweekday=0)  # Monday
    weeks = cal.monthdayscalendar(year, month)
    # Pad to always 6 rows
    while len(weeks) < 6:
        weeks.append([0] * 7)
    return [[None if d == 0 else d for d in week] for week in weeks]


# ---------------------------------------------------------------------------
# Color themes
# ---------------------------------------------------------------------------
THEMES = {
    "clásico": {
        "title_color": "#1a237e",
        "title_year": "#1a237e",
        "day_normal": "#1a1a1a",
        "day_weekend": "#c62828",
        "day_bg": "#ffffff",
        "grid_border": "#cccccc",
        "font": "'Helvetica Neue', 'Arial', 'Lato', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
    "moderno": {
        "title_color": "#6c63ff",
        "title_year": "#8b83ff",
        "day_normal": "#1a1a2e",
        "day_weekend": "#e91e8c",
        "day_bg": "#ffffff",
        "grid_border": "#e0e0f0",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "font_title": "'Inter', sans-serif",
    },
    "natural": {
        "title_color": "#3e5f3e",
        "title_year": "#5a8a5a",
        "day_normal": "#2d2d2d",
        "day_weekend": "#b5472a",
        "day_bg": "#ffffff",
        "grid_border": "#d4c9b8",
        "font": "'Georgia', 'Times New Roman', serif",
        "font_title": "'Georgia', serif",
    },
    "minimal": {
        "title_color": "#111111",
        "title_year": "#111111",
        "day_normal": "#111111",
        "day_weekend": "#666666",
        "day_bg": "#ffffff",
        "grid_border": "#d0d0d0",
        "font": "'Helvetica Neue', 'Arial', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
    "granate": {
        "title_color": "#800020",
        "title_year": "#a3334d",
        "day_normal": "#1a1a1a",
        "day_weekend": "#800020",
        "day_bg": "#ffffff",
        "grid_border": "#d4b0b8",
        "font": "'Helvetica Neue', 'Arial', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
}

DEFAULT_THEME = "clásico"


# ---------------------------------------------------------------------------
# Image embedding
# ---------------------------------------------------------------------------
def _embed_image(path: str) -> tuple[str, str] | None:
    """Embed image as base64 data URI. Returns (src, mime) or None."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        ext = os.path.splitext(path)[1].lower()
        mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                    ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp",
                    ".svg": "image/svg+xml", ".tiff": "image/tiff", ".tif": "image/tiff"}
        mime = mime_map.get(ext, "image/jpeg")
        import base64
        b64 = base64.b64encode(data).decode()
        return (f"data:{mime};base64,{b64}", mime)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------
def generate_html(month_main: dict, day_images: dict,
                  year: int, theme_name: str = "clásico") -> str:
    theme = THEMES[theme_name]
    t = theme

    # Build all 12 months
    months_html = ""
    for mi in range(12):
        month_name = MESES[mi]
        month_num = mi + 1
        grid = get_month_days(year, month_num)

        # --- Single header photo ---
        header_html = ""
        if month_name in month_main:
            src, _ = _embed_image(month_main[month_name]) or (None, None)
            if src:
                header_html = f'<div class="month-photo"><img src="{src}" alt="{month_name}"></div>'
            else:
                header_html = '<div class="month-photo-placeholder"></div>'
        else:
            header_html = '<div class="month-photo-placeholder"></div>'

        # --- Build day cells (split layout for special photos) ---
        day_rows = ""
        for week in grid:
            week_cells = ""
            for day_idx, day in enumerate(week):
                if day is None:
                    week_cells += '<div class="dcell empty"></div>'
                else:
                    is_weekend = (day_idx >= 5)
                    weekend_class = ' weekend' if is_weekend else ''
                    if (day, month_num) in day_images:
                        img_data = _embed_image(day_images[(day, month_num)])
                        if img_data:
                            src, _ = img_data
                            week_cells += f'<div class="dcell has-img{weekend_class}"><div class="day-photo"><img src="{src}" alt="Día {day}"></div><span class="day-number">{day}</span></div>'
                        else:
                            week_cells += f'<div class="dcell plain{weekend_class}"><span class="day-number">{day}</span></div>'
                    else:
                        week_cells += f'<div class="dcell plain{weekend_class}"><span class="day-number">{day}</span></div>'
            day_rows += f'<div class="drow">{week_cells}</div>\n'

        months_html += f"""
        <div class="page">
            <div class="month-photo">
                {header_html}
            </div>
            <div class="month-title">
                <span class="month-name">{month_name}</span>
                <span class="month-year">{year}</span>
            </div>
            <div class="day-names">
                {" ".join(f'<div class="dn">{dn}</div>' for dn in DIAS_SEMANA)}
            </div>
            <div class="calendar-grid">
                {day_rows}
            </div>
        </div>
        """

    # Full CSS
    css = f"""
    @page {{
        size: 297mm 420mm portrait;
        margin: 6mm 8mm;
    }}

    @page :first {{
        size: 297mm 420mm portrait;
        margin: 6mm 8mm;
    }}

    * {{
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }}

    body {{
        font-family: {t['font']};
        background: white;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
    }}

    .page {{
        width: 100%;
        height: 285mm;
        page-break-after: always;
        display: flex;
        flex-direction: column;
    }}

    .page:last-child {{
        page-break-after: avoid;
    }}

    /* === Foto de cabecera (una sola) === */
    .month-photo img {{
        max-width: 100%;
        max-height: 100mm;
        width: auto;
        height: auto;
        object-fit: contain;
        display: block;
        margin: 0 auto;
    }}

    .month-photo {{
        width: 100%;
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        background: {t['day_bg']};
    }}

    .month-photo-placeholder {{
        width: 100%;
        height: 100mm;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #f0f0f0;
        color: #ccc;
        font-size: 14pt;
        letter-spacing: 3pt;
        text-transform: uppercase;
    }}

    /* === Título del mes === */
    .month-title {{
        text-align: center;
        padding: 2mm 2mm 1mm;
        display: flex;
        align-items: baseline;
        justify-content: center;
        gap: 4pt;
    }}

    .month-name {{
        font-family: {t['font_title']};
        font-size: 22pt;
        font-weight: 900;
        color: {t['title_color']};
        letter-spacing: 2pt;
        text-transform: uppercase;
    }}

    .month-year {{
        font-family: {t['font_title']};
        font-size: 22pt;
        font-weight: 400;
        color: {t['title_year']};
    }}

    /* === Nombres de días === */
    .day-names {{
        display: flex;
        flex-direction: row;
        padding: 1mm 1mm 0.5mm;
        border-bottom: 0.3pt solid {t['grid_border']};
        width: 100%;
    }}

    .dn {{
        flex: 1;
        text-align: center;
        font-size: 5pt;
        font-weight: 600;
        color: {t['title_color']};
        text-transform: uppercase;
        letter-spacing: 0.3pt;
        padding: 0;
    }}

    /* === Grid del calendario === */
    .calendar-grid {{
        display: flex;
        flex-direction: column;
        gap: 0;
        flex: 1;
        height: 100%;
    }}

    .drow {{
        display: flex;
        flex-direction: row;
        width: 100%;
        flex: 1;
    }}

    .dcell {{
        flex: 0 0 calc(100% / 7);
        padding: 0;
        border: 0.2pt solid {t['grid_border']};
        min-height: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        min-width: 0;
        box-sizing: border-box;
    }}

    .dcell.empty {{
        border: none;
        background: transparent;
        padding: 0;
    }}

    /* Días normales: centrados, grandes, negrita, rellenan todo */
    .dcell.plain {{
        display: flex;
        align-items: center;
        justify-content: center;
    }}

    .dcell.plain .day-number {{
        font-size: 26pt;
        font-weight: 800;
        color: {t['day_normal']};
        line-height: 1;
    }}

    .dcell.plain.weekend .day-number {{
        color: {t['day_weekend']};
    }}

    /* Días con foto: número izquierda, foto derecha (50/50) */
    .dcell.has-img {{
        flex-direction: row;
        align-items: center;
        justify-content: flex-start;
        padding: 1mm;
    }}

    .dcell.has-img .day-number {{
        font-size: 24pt;
        font-weight: 800;
        color: {t['day_normal']};
        padding: 0 1mm 0 0;
        line-height: 1;
    }}

    .dcell.has-img.weekend .day-number {{
        color: {t['day_weekend']};
    }}

    .dcell.has-img .day-photo {{
        width: 18mm;
        height: 18mm;
        flex-shrink: 0;
        border-radius: 2mm;
        overflow: hidden;
        border: 0.3mm solid rgba(0,0,0,0.1);
    }}

    .dcell.has-img .day-photo img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }}

    /* === Print overrides === */
    @media print {{
        .page {{ page-break-inside: avoid; }}
    }}
    """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Calendario {year}</title>
    <style>
{css}
    </style>
</head>
<body>
    {months_html}
</body>
</html>"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Genera un calendario A3 imprimible (12 páginas, 1 mes/página).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python3 calendario.py                        # Genera calendario.html
  python3 calendario.py --year 2027            # Año 2027
  python3 calendario.py --output mi_cal        # Salida: mi_cal.html
  python3 calendario.py --theme clásico        # Azul (como la referencia)
  python3 calendario.py --theme moderno        # Violeta oscuro
  python3 calendario.py --theme natural        # Verde sepia
  python3 calendario.py --theme minimal        # Blanco y negro

Organización de fotos:
  Enero.jpg, 1. Enero.jpg, Vacaciones Enero.png  → foto del mes
  05-01.png, 14. 25 julio.jpg, 8. 17 marzo.png   → fotos cumpleaños/eventos

Imprimir:
  Abre calendario.html en el navegador → Ctrl+P → Guardar como PDF
  Papel: A3, Vertical, Márgenes mínimos, Gráficos de fondo: ON
        """,
    )
    parser.add_argument("--year", type=int, default=datetime.date.today().year,
                        help="Año del calendario (default: año actual)")
    parser.add_argument("--output", type=str, default=None,
                        help="Nombre base de salida (default: calendario)")
    parser.add_argument("--theme", choices=sorted(THEMES.keys()), default=DEFAULT_THEME,
                        help=f"Tema de colores (default: {DEFAULT_THEME})")
    parser.add_argument("--dir", type=str, default="/data",
                        help="Directorio de imágenes (default: /data del contenedor, o carpeta actual con python3)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Solo listar imágenes, no generar archivo")

    args = parser.parse_args()

    work_dir = args.dir if args.dir else os.getcwd()
    work_dir = os.path.abspath(work_dir)

    if not os.path.isdir(work_dir):
        print(f"❌  El directorio '{work_dir}' no existe.")
        sys.exit(1)

    print(f"📂 Escaneando: {work_dir}")
    print(f"📅 Calendario {args.year} — Tema: {args.theme}\n")

    month_main, day_images = scan_images(work_dir, args.year)

    # Show month photos
    total_month = sum(1 for mes in MESES if mes in month_main)
    if total_month > 0:
        print(f"  📷  {total_month}/12 meses con foto")
    else:
        print("\n  ⚠  No se encontraron fotos de mes.")
        print("     Nombra las fotos: Enero.jpg, Mis vacaciones Enero.png, ...")

    # Show day photos
    total_day = len(day_images)
    if total_day > 0:
        print(f"\n  🎂  {total_day} fotos de día/especial:")
        for (day, month_num) in sorted(day_images.keys()):
            path = day_images[(day, month_num)]
            rel = os.path.relpath(path, work_dir)
            print(f"     {day:2d}/{month_num:02d}  →  {rel}")
    else:
        print("\n  ⚠  No se encontraron fotos de día.")
        print("     Nombra las fotos: DD-MM.png (ej: 22-01.png = 22 de enero)")

    if args.dry_run:
        print("\n✅ Dry run completado.")
        return

    # Generate HTML
    html_content = generate_html(month_main, day_images, args.year, args.theme)

    base_name = args.output or "calendario"
    html_path = os.path.join(work_dir, f"{base_name}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"\n✅ {html_path}")


if __name__ == "__main__":
    main()
