#!/usr/bin/env python3
"""
calendario-imagenes — Genera un calendario A3 imprimible (12 páginas, 1 mes/página).

Escanea la carpeta actual buscando:
  - Fotos de mes:        Enero.jpg, 1. Enero.jpg, Mis vacaciones Enero.png
  - Fotos de día/especial: 22-01.png, 8. 17 marzo.png, 14. 25 julio.jpg

Genera:
  - calendario.html    (12 páginas A3 vertical, una por mes)
  - calendario.pdf     (si se usa --pdf, generado directamente con ReportLab)

Uso:
    cd /ruta/con/fotos
    python3 calendario.py
    python3 calendario.py --year 2027
    python3 calendario.py --output mi_cal
    python3 calendario.py --theme clásico
    python3 calendario.py --theme moderno
    python3 calendario.py --theme natural
    python3 calendario.py --theme minimal
    python3 calendario.py --theme granate
    python3 calendario.py --pdf
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import tempfile
import shutil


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
            parts = before.replace(".", " ").split()
            day_parts = []
            for part in parts:
                try:
                    day = int(part)
                    if 1 <= day <= 31:
                        day_parts.append(day)
                except ValueError:
                    continue
            if len(parts) >= 2:
                if day_parts:
                    day_month = (day_parts[-1], i + 1)
                break

    if day_month:
        return (None, day_month)

    for i, ml in enumerate(MESES_LOWER):
        if ml in name_lower:
            return (MESES[i], None)

    return (None, None)


def scan_images(directory: str, year: int):
    """Return (month_main, day_images).

    month_main:   dict month_name -> filepath
    day_images:   dict (day, month_num) -> [filepath, ...]  (list so 2+ birthdays on same day work)
    """
    month_main: dict[str, str] = {}
    day_images: dict[tuple[int, int], list[str]] = {}

    for name in sorted(os.listdir(directory)):
        if not _valid_img_ext(name):
            continue
        full = os.path.join(directory, name)

        mes, day_month = _month_from_name(name)

        if day_month:
            day, month_num = day_month
            key = (day, month_num)
            if key not in day_images:
                day_images[key] = []
            day_images[key].append(full)
            continue

        # Fallback: DD-MM.ext
        parts = name.lower().split(".")
        base_no_ext = ".".join(parts[:-1]) if len(parts) > 1 else name.lower()
        if "-" in base_no_ext:
            day_part, month_part = base_no_ext.rsplit("-", 1)
            try:
                day = int(day_part)
                month_num = int(month_part)
                if 1 <= day <= 31 and 1 <= month_num <= 12:
                    key = (day, month_num)
                    if key not in day_images:
                        day_images[key] = []
                    day_images[key].append(full)
                    continue
            except ValueError:
                pass

        if mes:
            name_lower = name.lower().split(".")[0] if "." in name.lower() else name.lower()
            if name_lower == mes.lower():
                month_main[mes] = full
            elif mes not in month_main:
                month_main[mes] = full

    return month_main, day_images


def get_month_days(year: int, month: int) -> list[list[int | None]]:
    """Return exactly 6 weeks, each 7 days (Mon-Sun). Always 6 rows."""
    import calendar
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)
    while len(weeks) < 6:
        weeks.append([0] * 7)
    return [[None if d == 0 else d for d in week] for week in weeks]


# ---------------------------------------------------------------------------
# Color themes
# ---------------------------------------------------------------------------
THEMES = {
    "clásico": {
        "title_color": "#1a237e", "title_year": "#1a237e",
        "day_normal": "#1a1a1a", "day_weekend": "#c62828",
        "day_bg": "#ffffff", "grid_border": "#cccccc",
        "font": "'Helvetica Neue', 'Arial', 'Lato', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
    "moderno": {
        "title_color": "#6c63ff", "title_year": "#8b83ff",
        "day_normal": "#1a1a2e", "day_weekend": "#e91e8c",
        "day_bg": "#ffffff", "grid_border": "#e0e0f0",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "font_title": "'Inter', sans-serif",
    },
    "natural": {
        "title_color": "#3e5f3e", "title_year": "#5a8a5a",
        "day_normal": "#2d2d2d", "day_weekend": "#b5472a",
        "day_bg": "#ffffff", "grid_border": "#d4c9b8",
        "font": "'Georgia', 'Times New Roman', serif",
        "font_title": "'Georgia', serif",
    },
    "minimal": {
        "title_color": "#111111", "title_year": "#111111",
        "day_normal": "#111111", "day_weekend": "#666666",
        "day_bg": "#ffffff", "grid_border": "#d0d0d0",
        "font": "'Helvetica Neue', 'Arial', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
    "granate": {
        "title_color": "#800020", "title_year": "#a3334d",
        "day_normal": "#1a1a1a", "day_weekend": "#800020",
        "day_bg": "#ffffff", "grid_border": "#d4b0b8",
        "font": "'Helvetica Neue', 'Arial', sans-serif",
        "font_title": "'Helvetica Neue', 'Arial Black', sans-serif",
    },
}

DEFAULT_THEME = "clásico"


# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------
def _embed_image(path: str) -> tuple[str, str] | None:
    """Embed image as base64 data URI."""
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


def _fit_image(path: str, box_w: float, box_h: float) -> tuple[float, float]:
    """Fit image into (box_w, box_h) preserving aspect ratio (contain).
    Returns (width, height) to draw at, in the same units as the box."""
    iw, ih = 3, 2  # fallback landscape 3:2
    try:
        from reportlab.lib.utils import ImageReader
        w, h = ImageReader(path).getSize()
        if w and h:
            iw, ih = w, h
    except Exception:
        pass
    scale = min(box_w / iw, box_h / ih)
    return iw * scale, ih * scale


def _draw_cover(c, path: str, x: float, y: float, w: float, h: float) -> None:
    """Draw `path` into box (x, y, w, h) using cover: fill the box, crop the
    overflow, preserve the aspect ratio (no distortion). Clips to the box so
    the crop never bleeds into neighbouring cells. Same idea as CSS
    `object-fit: cover` used by the HTML generator."""
    from reportlab.lib.utils import ImageReader
    iw, ih = 3, 2  # fallback landscape 3:2
    try:
        pw, ph = ImageReader(path).getSize()
        if pw and ph:
            iw, ih = pw, ph
    except Exception:
        pass
    scale = max(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2
    dy = y + (h - dh) / 2
    c.saveState()
    _p = c.beginPath()
    _p.rect(x, y, w, h)
    c.clipPath(_p, stroke=0)
    c.drawImage(path, dx, dy, width=dw, height=dh, mask='auto')
    c.restoreState()


def _copy_images_to_dir(images_dict: dict, tmp_dir: str) -> dict:
    """Copy images to tmp_dir, return key -> new_path."""
    result = {}
    for key, path in images_dict.items():
        basename = os.path.basename(path)
        dest = os.path.join(tmp_dir, f"img_{key[0]}_{key[1]}_{basename}")
        shutil.copy2(path, dest)
        result[key] = dest
    return result


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------
def generate_html(month_main: dict, day_images: dict,
                  year: int, theme_name: str = "clásico") -> str:
    theme = THEMES[theme_name]
    t = theme

    # Use base64 for HTML (self-contained)
    months_html = ""
    for mi in range(12):
        month_name = MESES[mi]
        month_num = mi + 1
        grid = get_month_days(year, month_num)

        # --- Header photo ---
        header_html = ""
        if month_name in month_main:
            src, _ = _embed_image(month_main[month_name]) or (None, None)
            if src:
                header_html = f'<img src="{src}" alt="{month_name}">'
            else:
                header_html = ''
        else:
            header_html = ''

        # --- Day cells ---
        day_rows = ""
        for week in grid:
            week_cells = ""
            for day_idx, day in enumerate(week):
                if day is None:
                    week_cells += '<div class="dcell empty"></div>'
                else:
                    is_weekend = day_idx >= 5
                    wc = ' weekend' if is_weekend else ''
                    photo_files = day_images.get((day, month_num), [])
                    photo_count = len(photo_files)
                    if photo_count > 0:
                        img_data = _embed_image(photo_files[0])
                        if img_data:
                            src, _ = img_data
                            photos_html = f'<div class="day-photo"><img src="{src}" alt="Día {day}"></div>'
                            if photo_count > 1:
                                extra = ""
                                for pf in photo_files[1:]:
                                    ed = _embed_image(pf)
                                    if ed:
                                        extra += f'<div class="day-photo"><img src="{ed[0]}" alt="Día {day}"></div>'
                                photos_html += extra
                            week_cells += (
                                f'<div class="dcell has-img{wc}">'
                                f'<span class="day-number">{day}</span>'
                                f'{photos_html}'
                                f'</div>'
                            )
                        else:
                            week_cells += f'<div class="dcell plain{wc}"><span class="day-number">{day}</span></div>'
                    else:
                        week_cells += f'<div class="dcell plain{wc}"><span class="day-number">{day}</span></div>'
            day_rows += f'<div class="drow">{week_cells}</div>\n'

        months_html += f"""
        <div class="page">
            <div class="month-photo">{header_html}</div>
            <div class="month-title">
                <span class="month-name">{month_name}</span>
                <span class="month-year">{year}</span>
            </div>
            <div class="day-names">
                {' '.join(f'<div class="dn">{dn}</div>' for dn in DIAS_SEMANA)}
            </div>
            <div class="calendar-grid">
                {day_rows}
            </div>
        </div>
        """

    css = f"""
    @page {{
        size: 297mm 420mm portrait;
        margin: 5mm 7mm;
        @bottom {{
            content: none;
        }}
    }}

    @page :first {{
        size: 297mm 420mm portrait;
        margin: 5mm 7mm;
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
        overflow: hidden;
    }}

    .page {{
        width: 100%;
        height: 278mm;
        page-break-after: always;
        display: flex;
        flex-direction: column;
        position: relative;
    }}
    .page:last-child {{
        page-break-after: avoid;
    }}

    .month-photo {{
        width: 100%;
        height: 60%;
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        background: {t['day_bg']};
        border-bottom: 0.5mm solid {t['grid_border']};
    }}
    .month-photo img {{
        max-width: 100%;
        max-height: 100%;
        width: auto;
        height: auto;
        object-fit: contain;
        display: block;
    }}

    .month-title {{
        text-align: center;
        padding: 1mm 2mm 0.5mm;
        display: flex;
        align-items: baseline;
        justify-content: center;
        gap: 4pt;
    }}
    .month-name {{
        font-family: {t['font_title']};
        font-size: 24pt;
        font-weight: 900;
        color: {t['title_color']};
        text-transform: uppercase;
        letter-spacing: 2pt;
    }}
    .month-year {{
        font-family: {t['font_title']};
        font-size: 24pt;
        font-weight: 400;
        color: {t['title_year']};
    }}

    .day-names {{
        display: flex;
        flex-direction: row;
        width: 100%;
        padding: 0;
        margin: 0;
    }}
    .dn {{
        flex: 0 0 calc(100% / 7);
        text-align: center;
        font-size: 5pt;
        font-weight: 700;
        color: {t['title_color']};
        text-transform: uppercase;
        border-bottom: 0.3pt solid {t['grid_border']};
        padding: 0.5mm 0;
    }}

    .calendar-grid {{
        display: flex;
        flex-direction: column;
        width: 100%;
        flex: 1;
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
        border: 0.25pt solid {t['grid_border']};
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        min-width: 0;
        box-sizing: border-box;
    }}
    .dcell.empty {{
        border: none;
        background: transparent;
    }}

    .dcell.plain {{
        align-items: center;
        justify-content: center;
    }}
    .dcell.plain .day-number {{
        font-size: 28pt;
        font-weight: 800;
        color: {t['day_normal']};
        line-height: 1;
    }}
    .dcell.plain.weekend .day-number {{
        color: {t['day_weekend']};
    }}

    .dcell.has-img {{
        flex-direction: row;
        align-items: center;
        justify-content: center;
        padding: 1mm;
        gap: 0.5mm;
    }}
    .dcell.has-img .day-number {{
        font-size: 22pt;
        font-weight: 800;
        color: {t['day_normal']};
        line-height: 1;
        flex-shrink: 0;
        text-align: center;
        min-width: 0;
        max-width: 30%;
        word-break: break-all;
    }}
    .dcell.has-img.weekend .day-number {{
        color: {t['day_weekend']};
    }}
    .dcell.has-img .day-photo {{
        width: 16mm;
        height: 16mm;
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


def generate_pdf(month_main: dict, day_images: dict,
                 year: int, theme_name: str = "clásico") -> str:
    """Generate PDF directly using ReportLab (pure Python, no system deps)."""
    try:
        from reportlab.lib.pagesizes import A3
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib.utils import ImageReader
    except ImportError:
        print("⚠  ReportLab no está instalado. Instalando...")
        try:
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "reportlab"])
        except Exception:
            pass
        from reportlab.lib.pagesizes import A3
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor
        from reportlab.lib.utils import ImageReader

    theme = THEMES[theme_name]

    # Page dimensions (A3 portrait)
    page_w, page_h = A3  # 297mm x 420mm
    margin_l = 7 * mm
    margin_r = 7 * mm
    margin_t = 6 * mm
    margin_b = 6 * mm
    usable_w = page_w - margin_l - margin_r
    usable_h = page_h - margin_t - margin_b

    # Layout constants
    header_h = 0.6 * usable_h   # 60% vertical para la foto de mes
    title_h = 18 * mm
    daynames_h = 3 * mm
    grid_h = usable_h - header_h - title_h - daynames_h
    row_h = grid_h / 6  # Always 6 rows
    col_w = usable_w / 7

    # Colors
    title_color = HexColor(theme['title_color'])
    day_normal = HexColor(theme['day_normal'])
    day_weekend = HexColor(theme['day_weekend'])
    border_color = HexColor(theme['grid_border'])

    # Determine output path: same directory as first image
    base_dir = os.path.dirname(list(month_main.values())[0]) if month_main else os.path.abspath(".")
    pdf_path = os.path.join(base_dir, "calendario.pdf")

    c = rl_canvas.Canvas(pdf_path, pagesize=A3)

    for mi in range(12):
        month_name = MESES[mi]
        month_num = mi + 1
        grid = get_month_days(year, month_num)

        # --- Header photo (60% vertical, centrada y sin distorsión) ---
        if month_name in month_main:
            img_path = month_main[month_name]
            box_w = usable_w
            box_h = header_h
            fit_w, fit_h = _fit_image(img_path, box_w, box_h)
            img_x = margin_l + (box_w - fit_w) / 2
            hdr_bot = page_h - margin_t - header_h
            img_y = hdr_bot + (box_h - fit_h) / 2
            try:
                c.drawImage(img_path, img_x, img_y, width=fit_w, height=fit_h, mask='auto')
            except Exception:
                pass

        # --- Title: single centered string "Enero 2027" ---
        c.setFont("Helvetica-Bold", 36)
        c.setFillColor(title_color)
        title_text = f"{month_name} {year}"
        tw = c.stringWidth(title_text, "Helvetica-Bold", 36)
        title_y = margin_t + page_h - margin_t - header_h - title_h + 6 * mm
        c.drawString(margin_l + (usable_w - tw) / 2, title_y, title_text)

        # --- Day names ---
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(title_color)
        daynames_y = margin_t + page_h - margin_t - header_h - title_h - daynames_h + 2 * mm
        for di, dn in enumerate(DIAS_SEMANA):
            x = margin_l + di * col_w
            dn_w = c.stringWidth(dn, "Helvetica-Bold", 7)
            c.drawString(x + col_w / 2 - dn_w / 2, daynames_y, dn)

        # --- Grid borders (top) ---
        c.setStrokeColor(border_color)
        c.setLineWidth(0.25)
        top_y = margin_t + page_h - margin_t - header_h - title_h - daynames_h
        c.line(margin_l, top_y, margin_l + usable_w, top_y)

        # --- Draw cells ---
        real_row = 0
        for week_idx, week in enumerate(grid):
            if all(d is None for d in week):
                continue

            for day_idx, day in enumerate(week):
                x = margin_l + day_idx * col_w
                y = margin_t + page_h - margin_t - header_h - title_h - daynames_h - (real_row + 1) * row_h

                is_empty = day is None
                is_weekend = day_idx >= 5
                photo_files = day_images.get((day, month_num), [])
                has_photo = not is_empty and len(photo_files) > 0
                photo_count = len(photo_files) if not is_empty else 0

                # Cell border
                c.setStrokeColor(border_color)
                c.setLineWidth(0.25)
                c.rect(x, y, col_w, row_h, fill=0, stroke=1)

                if not is_empty:
                    if photo_count == 1:
                        # Single photo: square cover-cropped photo (right),
                        # day number centered in the remaining left space.
                        size = min(col_w * 0.5, row_h * 0.72)
                        photo_x = x + col_w - size - 1.2 * mm
                        photo_y = y + (row_h - size) / 2
                        try:
                            _draw_cover(c, photo_files[0], photo_x, photo_y, size, size)
                        except Exception:
                            pass
                        fs = 32
                        c.setFont("Helvetica-Bold", fs)
                        c.setFillColor(day_weekend if is_weekend else day_normal)
                        num_w = c.stringWidth(str(day), "Helvetica-Bold", fs)
                        num_x = x + ((photo_x - x) - num_w) / 2
                        cap_h = fs * 25.4 / 72 * 0.7
                        num_y = y + row_h / 2 - cap_h / 2
                        c.drawString(num_x, num_y, str(day))
                    elif photo_count >= 2:
                        # Two photos: square cover-cropped, side by side on top;
                        # day number centered in the bottom strip.
                        size = min((col_w - 3 * mm) / 2, row_h * 0.58 - 1 * mm)
                        gap = 1.2 * mm
                        total_w = 2 * size + gap
                        start_x = x + (col_w - total_w) / 2
                        photo_y = y + row_h * 0.42 + (row_h * 0.58 - size) / 2
                        try:
                            _draw_cover(c, photo_files[0], start_x, photo_y, size, size)
                            _draw_cover(c, photo_files[1], start_x + size + gap, photo_y, size, size)
                        except Exception:
                            pass
                        fs = 28
                        c.setFont("Helvetica-Bold", fs)
                        c.setFillColor(day_weekend if is_weekend else day_normal)
                        num_w = c.stringWidth(str(day), "Helvetica-Bold", fs)
                        num_x = x + (col_w - num_w) / 2
                        cap_h = fs * 25.4 / 72 * 0.7
                        num_y = y + (row_h * 0.42) / 2 - cap_h / 2
                        c.drawString(num_x, num_y, str(day))
                    else:
                        # No photo, just number centered
                        c.setFont("Helvetica-Bold", 44)
                        c.setFillColor(day_weekend if is_weekend else day_normal)
                        num_w = c.stringWidth(str(day), "Helvetica-Bold", 44)
                        fs = 44
                        cap_h = fs * 25.4 / 72 * 0.7
                        desc = fs * 25.4 / 72 * 0.2
                        num_x = x + (col_w - num_w) / 2
                        num_y = y + row_h / 2 - (cap_h - desc) / 2
                        c.drawString(num_x, num_y, str(day))

            real_row += 1

        c.showPage()

    c.save()
    return pdf_path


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
  python3 calendario.py --theme clásico        # Azul
  python3 calendario.py --theme moderno        # Violeta
  python3 calendario.py --theme natural        # Verde sepia
  python3 calendario.py --theme minimal        # Blanco/negro
  python3 calendario.py --theme granate        # Borgoña
  python3 calendario.py --pdf                  # Genera PDF directo

Organización de fotos:
  Enero.jpg, 1. Enero.jpg, Vacaciones Enero.png  → foto del mes
  05-01.png, 14. 25 julio.jpg, 8. 17 marzo.png   → fotos cumpleaños/eventos

PDF:
  python3 calendario.py --pdf   → calendario.pdf (impresión perfecta)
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
    parser.add_argument("--pdf", action="store_true",
                        help="Genera PDF directo con ReportLab")

    args = parser.parse_args()

    work_dir = args.dir if args.dir else os.getcwd()
    work_dir = os.path.abspath(work_dir)

    if not os.path.isdir(work_dir):
        print(f"❌  El directorio '{work_dir}' no existe.")
        sys.exit(1)

    print(f"📂 Escaneando: {work_dir}")
    print(f"📅 Calendario {args.year} — Tema: {args.theme}\n")

    month_main, day_images = scan_images(work_dir, args.year)

    total_month = sum(1 for mes in MESES if mes in month_main)
    if total_month > 0:
        print(f"  📷  {total_month}/12 meses con foto")
    else:
        print("\n  ⚠  No se encontraron fotos de mes.")
        print("     Nombra las fotos: Enero.jpg, Mis vacaciones Enero.png, ...")

    total_day = len(day_images)
    if total_day > 0:
        print(f"\n  🎂  {total_day} días con foto(s) de cumpleaños/eventos:")
        for (day, month_num) in sorted(day_images.keys()):
            paths = day_images[(day, month_num)]
            rels = ", ".join(os.path.relpath(p, work_dir) for p in paths)
            print(f"     {day:2d}/{month_num:02d}  →  {rels}")
    else:
        print("\n  ⚠  No se encontraron fotos de día.")
        print("     Nombra las fotos: DD-MM.png (ej: 22-01.png = 22 de enero)")

    if args.dry_run:
        print("\n✅ Dry run completado.")
        return

    if args.pdf:
        # Generate PDF directly
        try:
            pdf_path = generate_pdf(month_main, day_images, args.year, args.theme)
            print(f"\n✅ {pdf_path}")
        except Exception as e:
            print(f"⚠  Error PDF: {e}")
            print("   Imprime desde el HTML (Ctrl+P → Guardar como PDF)")
            # Fallback to HTML
            html_content = generate_html(month_main, day_images, args.year, args.theme)
            base_name = args.output or "calendario"
            html_path = os.path.join(work_dir, f"{base_name}.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            print(f"   {html_path}")
    else:
        # Generate HTML
        html_content = generate_html(month_main, day_images, args.year, args.theme)
        base_name = args.output or "calendario"
        html_path = os.path.join(work_dir, f"{base_name}.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"\n✅ {html_path}")


if __name__ == "__main__":
    main()
