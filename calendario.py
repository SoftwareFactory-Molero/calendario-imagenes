#!/usr/bin/env python3
"""
calendario-imagenes — Genera un calendario A3 imprimible con collage de fotos.

Escanea la carpeta actual buscando:
  - Fotos de mes:        Enero.jpg, Febrero.png, ... (una principal + extra para collage)
  - Fotos de día/especial: 22-01.png (22 de enero), 15-07.jpg (15 de julio), ...

Genera:
  - calendario.html    (listo para imprimir en A3 vertical)
  - calendario.pdf     (si está instalado weasyprint)

Uso:
    cd /ruta/con/fotos
    python3 calendario.py                # solo HTML
    python3 calendario.py --pdf          # HTML + PDF
    python3 calendario.py --year 2027    # año diferente (default: actual)
    python3 calendario.py --output mi_cal  # salida: mi_cal.html / mi_cal.pdf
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


def _month_from_name(name: str) -> str | None:
    """Check if filename contains a month name (case-insensitive). Return month name or None."""
    name_lower = name.lower()
    # Remove extension
    _, ext = os.path.splitext(name_lower)
    if ext:
        name_lower = name_lower[: -len(ext)]
    # Check if any month name appears in the filename
    for i, ml in enumerate(MESES_LOWER):
        if ml in name_lower:
            return MESES[i]
    return None


def scan_images(directory: str, year: int):
    """Return (month_main, month_collage, day_images).

    month_main:   dict month_name -> filepath  (best single photo per month)
    month_collage: dict month_name -> [filepath, ...]  (ALL photos for that month, for collage)
    day_images:   dict (day, month_num) -> filepath   e.g. (22, 1) -> "22-01.png"
    """
    month_main: dict[str, str] = {}
    month_collage: dict[str, list[str]] = {m: [] for m in MESES}
    day_images: dict[tuple[int, int], str] = {}

    for name in sorted(os.listdir(directory)):
        if not _valid_img_ext(name):
            continue
        full = os.path.join(directory, name)

        # Check day images: DD-MM.ext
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

        # Check month images
        mes = _month_from_name(name)
        if mes:
            month_collage[mes].append(full)
            # Best match: exact filename first, then any match
            name_lower = name.lower().split(".")[0] if "." in name.lower() else name.lower()
            if name_lower == mes.lower():
                month_main[mes] = full
            elif mes not in month_main:
                month_main[mes] = full

    return month_main, month_collage, day_images


# ---------------------------------------------------------------------------
# Calendar data
# ---------------------------------------------------------------------------
def get_month_days(year: int, month: int) -> list[list[int | None]]:
    """Return a list of weeks, each week is a list of 7 days (Mon-Sun).

    None means empty cell (day outside the month).
    """
    import calendar
    cal = calendar.Calendar(firstweekday=0)  # Monday
    weeks = cal.monthdayscalendar(year, month)
    return [[None if d == 0 else d for d in week] for week in weeks]


# ---------------------------------------------------------------------------
# Color themes
# ---------------------------------------------------------------------------
THEMES = {
    "clásico": {
        "title_color": "#1a237e",       # Dark blue like the reference
        "title_year": "#1a237e",
        "day_normal": "#1a1a1a",
        "day_weekend": "#c62828",        # Red for Sat/Sun
        "day_bg": "#ffffff",
        "grid_border": "#cccccc",
        "font": "'Helvetica Neue', 'Arial', 'Lato', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
        "collage_bg": "#f5f5f5",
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
        "collage_bg": "#f0f0ff",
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
        "collage_bg": "#f5f0e8",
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
        "collage_bg": "#fafafa",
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
def generate_html(month_main: dict, month_collage: dict, day_images: dict,
                  year: int, theme_name: str = "clásico") -> str:
    theme = THEMES[theme_name]
    t = theme

    # Build all 12 months
    months_html = ""
    for mi in range(12):
        month_name = MESES[mi]
        month_num = mi + 1
        grid = get_month_days(year, month_num)

        # --- Build collage of month photos ---
        collage_photos = month_collage.get(month_name, [])
        collage_html = ""
        if collage_photos:
            # First photo is the main one (if exact match, otherwise first one)
            main_photo = month_main.get(month_name, collage_photos[0])
            others = [p for p in collage_photos if p != main_photo]

            # Build a responsive mosaic
            # Layout: main photo takes ~60% on left, others fill the right
            # Row 1: main (top-left) | photo2 (top-right)
            # Row 2: main (bottom-left) | photo3 (middle-right) | photo4 (top-right)
            # Row 3: empty | photo5 (bottom-right)
            #
            # Simplified: grid layout
            # [    main     ][ photo2 ][ photo3 ]
            # [    main     ][ photo4 ][ photo5 ]
            #
            # CSS Grid: 3 columns, 2 rows
            # main spans 2 rows (row 1-2, col 1)
            # photos fill the rest

            cells = []
            # Main photo: spans 2 rows, 2 columns (left side)
            src_main, _ = _embed_image(main_photo) or (None, None)
            if src_main:
                cells.append(f'<div class="collage-main"><img src="{src_main}" alt="{month_name}"></div>')
            # Other photos: one per cell
            for i, photo in enumerate(others[:5]):  # max 5 more photos
                src, _ = _embed_image(photo) or (None, None)
                if src:
                    cells.append(f'<img class="collage-thumb" src="{src}" alt="Foto {month_name}">')
                else:
                    cells.append('<div class="collage-thumb empty"></div>')

            # If less than 6 photos, fill remaining with empty slots
            total_cells = len(cells)
            if total_cells < 6:
                for _ in range(6 - total_cells):
                    cells.append('<div class="collage-thumb empty"></div>')

            collage_html = f'<div class="collage-grid">{"".join(cells)}</div>'
        else:
            # Placeholder when no photos
            collage_html = f'<div class="collage-placeholder">{month_name}</div>'

        # --- Build day cells ---
        day_rows = ""
        for week in grid:
            week_cells = ""
            for day_idx, day in enumerate(week):
                if day is None:
                    week_cells += '<div class="dcell empty"></div>'
                else:
                    # Weekend: Saturday=5, Sunday=6
                    is_weekend = (day_idx >= 5)
                    weekend_class = ' weekend' if is_weekend else ''
                    # Check for special day image
                    if (day, month_num) in day_images:
                        img_data = _embed_image(day_images[(day, month_num)])
                        if img_data:
                            src, _ = img_data
                            week_cells += f'<div class="dcell has-img{weekend_class}"><img class="day-img" src="{src}" alt="Día {day}">{day}</div>'
                        else:
                            week_cells += f'<div class="dcell{weekend_class}">{day}</div>'
                    else:
                        week_cells += f'<div class="dcell{weekend_class}">{day}</div>'
            day_rows += f'<div class="drow">{week_cells}</div>\n'

        months_html += f"""
        <div class="month-card">
            <div class="photo-collage">
                {collage_html}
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
        size: A3 portrait;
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

    .calendar-container {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        grid-template-rows: repeat(6, 1fr);
        gap: 3mm;
        width: 100%;
        height: 100%;
    }}

    .month-card {{
        display: flex;
        flex-direction: column;
        overflow: hidden;
        page-break-inside: avoid;
    }}

    /* === Collage de fotos === */
    .photo-collage {{
        background: {t['collage_bg']};
        padding: 1.5mm;
        flex-shrink: 0;
    }}

    .collage-grid {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        grid-template-rows: repeat(2, 1fr);
        gap: 1.5mm;
        height: 34mm;
    }}

    .collage-main {{
        grid-row: 1 / 3;
        grid-column: 1 / 2;
        border-radius: 1.5mm;
        overflow: hidden;
        min-height: 0;
    }}

    .collage-main img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }}

    .collage-thumb {{
        border-radius: 1.5mm;
        overflow: hidden;
        min-height: 0;
    }}

    .collage-thumb img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }}

    .collage-thumb.empty {{
        background: var(--grid-border, #e0e0e0);
        border-radius: 1.5mm;
    }}

    .collage-placeholder {{
        width: 100%;
        height: 34mm;
        display: flex;
        align-items: center;
        justify-content: center;
        background: {t['collage_bg']};
        color: #999;
        font-size: 11pt;
        font-weight: 300;
        letter-spacing: 2pt;
        text-transform: uppercase;
    }}

    /* === Título del mes === */
    .month-title {{
        text-align: center;
        padding: 2mm 2mm 1.5mm;
        display: flex;
        align-items: baseline;
        justify-content: center;
        gap: 3pt;
    }}

    .month-name {{
        font-family: {t['font_title']};
        font-size: 13pt;
        font-weight: 800;
        color: {t['title_color']};
        letter-spacing: 1pt;
        text-transform: uppercase;
    }}

    .month-year {{
        font-family: {t['font_title']};
        font-size: 13pt;
        font-weight: 300;
        color: {t['title_year']};
        letter-spacing: 0.5pt;
    }}

    /* === Nombres de días === */
    .day-names {{
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 0;
        padding: 1mm 1mm 1mm;
        border-bottom: 0.3pt solid {t['grid_border']};
    }}

    .dn {{
        text-align: center;
        font-size: 5pt;
        font-weight: 600;
        color: {t['title_color']};
        text-transform: uppercase;
        letter-spacing: 0.3pt;
    }}

    /* === Grid del calendario === */
    .calendar-grid {{
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        grid-template-rows: repeat(5, 1fr);
        gap: 0;
        flex: 1;
    }}

    .drow {{
        display: contents;
    }}

    .dcell {{
        padding: 0.5mm;
        display: flex;
        align-items: flex-start;
        justify-content: center;
        position: relative;
        border: 0.2pt solid {t['grid_border']};
        min-height: 5mm;
    }}

    .dcell.empty {{
        border: none;
        background: transparent;
    }}

    .dcell > span,
    .dcell > div {{
        font-size: 7pt;
        font-weight: 500;
        color: {t['day_normal']};
    }}

    .dcell.weekend {{
        color: {t['day_weekend']};
    }}

    .dcell.has-img {{
        padding: 1mm;
    }}

    .day-img {{
        width: 4mm;
        height: 4mm;
        object-fit: cover;
        border-radius: 0.5mm;
        position: absolute;
        top: 0.5mm;
        right: 0.5mm;
        border: 0.2mm solid rgba(0,0,0,0.15);
    }}

    /* === Print overrides === */
    @media print {{
        .month-card {{ page-break-inside: avoid; }}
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
    <div class="calendar-container">
        {months_html}
    </div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# PDF conversion
# ---------------------------------------------------------------------------
def generate_pdf(html_path: str, output_path: str) -> bool:
    """Convert HTML to PDF using weasyprint."""
    try:
        from weasyprint import HTML
    except ImportError:
        print("⚠  weasyprint no está instalado. Instalando...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "weasyprint"])
        from weasyprint import HTML

    HTML(filename=html_path).write_pdf(output_path)
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Genera un calendario A3 imprimible con collage de fotos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python3 calendario.py                        # Genera calendario.html
  python3 calendario.py --pdf                  # HTML + PDF
  python3 calendario.py --year 2027            # Año 2027
  python3 calendario.py --output mi_cal        # Salida: mi_cal.html
  python3 calendario.py --theme clásico        # Estilo referencia adjunta
  python3 calendario.py --theme moderno        # Tema violeta oscuro
  python3 calendario.py --theme natural        # Tema verde sepia
  python3 calendario.py --theme minimal        # Blanco y negro

Organización de fotos:
  Enero.jpg, Febrero.png, ...          → fotos principales del mes
  Mis vacaciones Enero.jpg, Enero2.png → fotos extra para collage
  05-01.png, 14-02.jpg, ...            → fotos de cumpleaños/eventos
        """,
    )
    parser.add_argument("--year", type=int, default=datetime.date.today().year,
                        help="Año del calendario (default: año actual)")
    parser.add_argument("--output", type=str, default=None,
                        help="Nombre base de salida (default: calendario)")
    parser.add_argument("--pdf", action="store_true",
                        help="Generar PDF además de HTML (requiere weasyprint)")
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

    month_main, month_collage, day_images = scan_images(work_dir, args.year)

    # Show month photos
    total_month = 0
    for mes in MESES:
        photos = month_collage.get(mes, [])
        if photos:
            total_month += len(photos)
            print(f"  📷  {mes:12s} ({len(photos)} foto{'s' if len(photos) > 1 else ''})")

    # Show day photos
    total_day = len(day_images)
    if total_month > 0:
        print(f"\n  {total_month} fotos de mes en total")
    else:
        print("\n  ⚠  No se encontraron fotos de mes.")
        print("     Nombra las fotos con el mes: Enero.jpg, Mis vacaciones Enero.png, ...")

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
    html_content = generate_html(month_main, month_collage, day_images, args.year, args.theme)

    base_name = args.output or "calendario"
    html_path = os.path.join(work_dir, f"{base_name}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"\n✅ {html_path}")

    if args.pdf:
        pdf_path = os.path.join(work_dir, f"{base_name}.pdf")
        try:
            generate_pdf(html_path, pdf_path)
            print(f"✅ {pdf_path}")
        except ImportError:
            print("⚠  weasyprint no disponible. Imprime desde el navegador (Ctrl+P → Guardar como PDF).")
        except Exception as e:
            print(f"⚠  Error PDF: {e}")
            print("   Imprime desde el navegador (Ctrl+P → Guardar como PDF).")


if __name__ == "__main__":
    main()
