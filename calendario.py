#!/usr/bin/env python3
"""
calendario-imagenes — Genera un calendario A3 imprimible con fotos.

Escanea la carpeta actual buscando:
  - Fotos de mes:        Enero.jpg, Febrero.png, ...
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
MESES_CORTOS = [m[:3] for m in MESES]
DIAS_SEMANA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

# ---------------------------------------------------------------------------
# Image scanning
# ---------------------------------------------------------------------------
IMAGEN_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".svg", ".tiff", ".tif"}


def _valid_img_ext(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() in IMAGEN_EXTS


def scan_images(directory: str, year: int):
    """Return (month_images, day_images).

    month_images:  dict month_name -> filepath
    day_images:    dict (day, month_num) -> filepath   e.g. (22, 1) -> "22-01.png"
    """
    month_images: dict[str, str] = {}
    day_images: dict[tuple[int, int], str] = {}

    for name in sorted(os.listdir(directory)):
        if not _valid_img_ext(name):
            continue
        full = os.path.join(directory, name)
        name_lower = name.lower()

        # Match month images
        for mes in MESES:
            base = mes.lower()
            # Match: Enero.jpg, enero.png, ENERO.webp, etc.
            # Extract extension
            _, ext = os.path.splitext(name)
            name_no_ext = name_lower[: -len(ext)] if ext else name_lower
            if name_no_ext == base:
                month_images[mes] = full
                break

        # Match day images: DD-MM.ext
        parts = name_lower.split(".")
        base_no_ext = ".".join(parts[:-1]) if len(parts) > 1 else name_lower
        # Try DD-MM pattern
        if "-" in base_no_ext:
            day_part, month_part = base_no_ext.rsplit("-", 1)
            try:
                day = int(day_part)
                month_num = int(month_part)
                if 1 <= day <= 31 and 1 <= month_num <= 12:
                    day_images[(day, month_num)] = full
            except ValueError:
                pass

    return month_images, day_images


# ---------------------------------------------------------------------------
# Calendar data
# ---------------------------------------------------------------------------
def get_month_days(year: int, month: int) -> list[int | None]:
    """Return a list of lists for the calendar grid.

    Each inner list is a week (Mon-Sun).  None represents empty cells.
    """
    import calendar
    cal = calendar.Calendar(firstweekday=0)  # Monday
    weeks = cal.monthdayscalendar(year, month)
    result = []
    for week in weeks:
        row = []
        for d in week:
            if d == 0:
                row.append(None)
            else:
                row.append(d)
        result.append(row)
    # Pad last week if needed
    if result and len(result[-1]) < 7:
        missing = 7 - len(result[-1])
        result[-1].extend([None] * missing)
    return result


# ---------------------------------------------------------------------------
# Color themes
# ---------------------------------------------------------------------------
THEMES = {
    "moderno": {
        "bg": "#0f0f1a",
        "card_bg": "#1a1a2e",
        "text": "#e0e0ff",
        "text_muted": "#8888aa",
        "accent": "#6c63ff",
        "accent_light": "#8b83ff",
        "day_bg": "#16213e",
        "today_bg": "#6c63ff",
        "today_text": "#ffffff",
        "special_bg": "#ff6b6b",
        "border": "#2a2a4a",
        "header_gradient": "linear-gradient(135deg, #6c63ff 0%, #e91e8c 100%)",
        "font": "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif",
    },
    "natural": {
        "bg": "#f5f0e8",
        "card_bg": "#ffffff",
        "text": "#2d2d2d",
        "text_muted": "#777777",
        "accent": "#4a7c59",
        "accent_light": "#6a9c79",
        "day_bg": "#f0ebe3",
        "today_bg": "#4a7c59",
        "today_text": "#ffffff",
        "special_bg": "#d4765a",
        "border": "#d4c9b8",
        "header_gradient": "linear-gradient(135deg, #4a7c59 0%, #8fbc8f 100%)",
        "font": "'Georgia', 'Times New Roman', serif",
    },
    "minimal": {
        "bg": "#ffffff",
        "card_bg": "#ffffff",
        "text": "#1a1a1a",
        "text_muted": "#999999",
        "accent": "#1a1a1a",
        "accent_light": "#333333",
        "day_bg": "#f7f7f7",
        "today_bg": "#1a1a1a",
        "today_text": "#ffffff",
        "special_bg": "#ff4757",
        "border": "#e0e0e0",
        "header_gradient": "linear-gradient(135deg, #1a1a1a 0%, #444444 100%)",
        "font": "'Helvetica Neue', 'Arial', sans-serif",
    },
}

DEFAULT_THEME = "moderno"


# ---------------------------------------------------------------------------
# Font download helper
# ---------------------------------------------------------------------------
def _ensure_font(font_name: str, theme: dict) -> str:
    """Return CSS @import for the theme font if it's a web font."""
    font_map = {
        "Inter": "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap",
    }
    if font_name == "Inter":
        return f'    @import url("{font_map[font_name]}");\n'
    return ""


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------
def generate_html(month_images: dict, day_images: dict, year: int, theme_name: str = "moderno") -> str:
    theme = THEMES[theme_name]
    t = theme  # alias

    # Build all 12 months
    months_html = ""
    for mi in range(12):
        month_name = MESES[mi]
        month_num = mi + 1
        grid = get_month_days(year, month_num)

        # Header image
        header_img = ""
        if month_name in month_images:
            path = month_images[month_name]
            # Encode as data URI for portability
            try:
                with open(path, "rb") as f:
                    data = f.read()
                # Determine MIME
                ext = os.path.splitext(path)[1].lower()
                mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                            ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp",
                            ".svg": "image/svg+xml", ".tiff": "image/tiff", ".tif": "image/tiff"}
                mime = mime_map.get(ext, "image/jpeg")
                import base64
                b64 = base64.b64encode(data).decode()
                header_img = f'<img class="month-header-img" src="data:{mime};base64,{b64}" alt="{month_name}">'
            except Exception:
                header_img = f'<div class="month-header-placeholder">{month_name}</div>'

        # Build day cells
        day_cells = ""
        for week in grid:
            week_row = ""
            for day in week:
                if day is None:
                    week_row += '<div class="day-cell empty"></div>'
                else:
                    # Check for special image
                    special_img = ""
                    if (day, month_num) in day_images:
                        try:
                            with open(day_images[(day, month_num)], "rb") as f:
                                img_data = f.read()
                            _, ext = os.path.splitext(day_images[(day, month_num)])
                            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                                        ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp",
                                        ".svg": "image/svg+xml"}
                            mime = mime_map.get(ext.lower(), "image/png")
                            import base64
                            b64 = base64.b64encode(img_data).decode()
                            special_img = f'<img class="day-special-img" src="data:{mime};base64,{b64}" alt="Día especial">{day}'
                        except Exception:
                            special_img = f'<span class="day-label special">{day}</span>'
                    else:
                        special_img = f'<span class="day-label">{day}</span>'

                    week_row += f'<div class="day-cell">{special_img}</div>'
            day_cells += f'<div class="week-row">{week_row}</div>\n'

        months_html += f"""
        <div class="month-card">
            <div class="month-title">
                <span>{month_name}</span>
                <span class="year-tag">{year}</span>
            </div>
            {header_img}
            <div class="days-header">
                {" ".join(f'<div class="day-name">{dn}</div>' for dn in DIAS_SEMANA)}
            </div>
            <div class="days-grid">
                {day_cells}
            </div>
        </div>
        """

    # Full HTML
    css = f"""
    :root {{
        --bg: {t['bg']};
        --card-bg: {t['card_bg']};
        --text: {t['text']};
        --text-muted: {t['text_muted']};
        --accent: {t['accent']};
        --accent-light: {t['accent_light']};
        --day-bg: {t['day_bg']};
        --today-bg: {t['today_bg']};
        --today-text: {t['today_text']};
        --special-bg: {t['special_bg']};
        --border: {t['border']};
    }}

    @page {{
        size: A3 portrait;
        margin: 8mm;
    }}

    * {{
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }}

    body {{
        font-family: {t['font']};
        background: var(--bg);
        color: var(--text);
        padding: 0;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
    }}

    .calendar-container {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        grid-template-rows: repeat(6, 1fr);
        gap: 4mm;
        width: 100%;
        height: 100%;
    }}

    .month-card {{
        background: var(--card-bg);
        border-radius: 4mm;
        border: 0.3mm solid var(--border);
        overflow: hidden;
        display: flex;
        flex-direction: column;
        box-shadow: 0 0.5mm 2mm rgba(0,0,0,0.15);
        page-break-inside: avoid;
    }}

    .month-title {{
        background: {t['header_gradient']};
        padding: 2.5mm 3mm 2mm;
        display: flex;
        justify-content: space-between;
        align-items: baseline;
    }}

    .month-title span:first-child {{
        font-size: 9pt;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.5pt;
        color: white;
    }}

    .year-tag {{
        font-size: 7pt;
        font-weight: 300;
        color: rgba(255,255,255,0.8);
    }}

    .month-header-img {{
        width: 100%;
        height: 32mm;
        object-fit: cover;
        display: block;
    }}

    .month-header-placeholder {{
        width: 100%;
        height: 32mm;
        background: linear-gradient(135deg, var(--day-bg) 0%, var(--border) 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 14pt;
        font-weight: 300;
        color: var(--text-muted);
        letter-spacing: 3pt;
        text-transform: uppercase;
    }}

    .days-header {{
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        padding: 1.5mm 2mm 1mm;
        gap: 0;
    }}

    .day-name {{
        text-align: center;
        font-size: 5.5pt;
        font-weight: 600;
        color: var(--accent);
        text-transform: uppercase;
        letter-spacing: 0.5pt;
        padding: 0.5mm 0;
    }}

    .days-grid {{
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 0.5mm;
        padding: 0 2mm 2mm;
        flex: 1;
    }}

    .week-row {{
        display: contents;
    }}

    .day-cell {{
        background: var(--day-bg);
        border-radius: 1.5mm;
        display: flex;
        align-items: flex-start;
        justify-content: center;
        padding: 0.8mm;
        min-height: 6mm;
        position: relative;
        border: 0.2mm solid transparent;
    }}

    .day-cell.empty {{
        background: transparent;
        border: none;
    }}

    .day-label {{
        font-size: 6pt;
        font-weight: 600;
        color: var(--text);
        width: 100%;
        text-align: center;
    }}

    .day-label.special {{
        background: var(--special-bg);
        color: white;
        border-radius: 1mm;
        padding: 0.3mm 0.8mm;
        font-size: 5pt;
    }}

    .day-special-img {{
        width: 100%;
        aspect-ratio: 1;
        object-fit: cover;
        border-radius: 1mm;
        border: 0.3mm solid var(--border);
    }}

    .day-cell.has-special {{
        background: var(--card-bg);
        border-color: var(--accent);
    }}

    /* Print overrides */
    @media print {{
        body {{ background: white; }}
        .month-card {{
            box-shadow: none;
            border: 0.3mm solid #ccc;
        }}
    }}
    """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Calendario {year}</title>
    {_ensure_font('Inter', t)}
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
        description="Genera un calendario A3 imprimible con fotos desde una carpeta.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python3 calendario.py                        # Genera calendario.html
  python3 calendario.py --pdf                  # Genera calendario.html + calendario.pdf
  python3 calendario.py --year 2027            # Calendario para 2027
  python3 calendario.py --output mi_cal        # Salida: mi_cal.html / mi_cal.pdf
  python3 calendario.py --theme natural        # Tema natural/sepia
  python3 calendario.py --theme minimal        # Tema blanco y negro minimal
        """,
    )
    parser.add_argument("--year", type=int, default=datetime.date.today().year,
                        help="Año del calendario (default: año actual)")
    parser.add_argument("--output", type=str, default=None,
                        help="Nombre base de salida (default: calendario)")
    parser.add_argument("--pdf", action="store_true",
                        help="Generar PDF además de HTML (requiere weasyprint)")
    parser.add_argument("--theme", choices=sorted(THEMES.keys()), default=DEFAULT_THEME,
                        help=f"Paleta de colores (default: {DEFAULT_THEME})")
    parser.add_argument("--dir", type=str, default=None,
                        help="Directorio de imágenes (default: directorio actual)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Solo listar imágenes encontradas, no generar nada")

    args = parser.parse_args()

    # Resolve working directory
    work_dir = args.dir if args.dir else os.getcwd()
    work_dir = os.path.abspath(work_dir)

    if not os.path.isdir(work_dir):
        print(f"❌  El directorio '{work_dir}' no existe.")
        sys.exit(1)

    print(f"📂 Escaneando imágenes en: {work_dir}")
    print(f"📅 Calendario para: {args.year}")
    print(f"🎨 Tema: {args.theme}")

    # Scan images
    month_images, day_images = scan_images(work_dir, args.year)

    # Show findings
    if month_images:
        print(f"\n📷  {len(month_images)} fotos de mes encontradas:")
        for mes, path in sorted(month_images.items()):
            rel = os.path.relpath(path, work_dir)
            print(f"     {mes:12s} → {rel}")
    else:
        print("\n⚠  No se encontraron fotos de mes.")
        print("   Nombra tus fotos: Enero.jpg, Febrero.png, ...")

    if day_images:
        days_list = sorted(day_images.keys())
        print(f"\n🎂  {len(day_images)} fotos de día/especial encontradas:")
        for (day, month_num) in days_list:
            path = day_images[(day, month_num)]
            rel = os.path.relpath(path, work_dir)
            print(f"     {day:2d}/{month_num:02d}  →  {rel}")
    else:
        print("\n⚠  No se encontraron fotos de día.")
        print("   Nombra tus fotos: DD-MM.png (ej: 22-01.png = 22 de enero)")

    if args.dry_run:
        print("\n✅ Dry run completado. Sin archivo generado.")
        return

    # Generate HTML
    html_content = generate_html(month_images, day_images, args.year, args.theme)

    base_name = args.output or "calendario"
    html_path = os.path.join(work_dir, f"{base_name}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"\n✅ HTML generado: {html_path}")

    # Generate PDF if requested
    if args.pdf:
        pdf_path = os.path.join(work_dir, f"{base_name}.pdf")
        try:
            generate_pdf(html_path, pdf_path)
            print(f"✅ PDF generado: {pdf_path}")
        except ImportError:
            print("⚠  weasyprint no está disponible para generar PDF.")
            print("   Instala con: pip install weasyprint")
            print(f"   Puedes imprimir el HTML abriéndolo en el navegador y usando Ctrl+P (Imprimir → Guardar como PDF).")
        except Exception as e:
            print(f"⚠  Error generando PDF: {e}")
            print(f"   Puedes imprimir el HTML abriéndolo en el navegador y usando Ctrl+P.")


if __name__ == "__main__":
    main()
