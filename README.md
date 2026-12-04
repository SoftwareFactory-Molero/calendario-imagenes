# calendario-imagenes

Genera un calendario A3 vertical imprimible con fotos a partir de una carpeta de imágenes.

## Características

- 📷 **Fotos de mes**: Cada mes muestra una foto de cabecera
- 🎂 **Días especiales**: Imágenes para cumpleaños/eventos en días concretos
- 🎨 **3 temas**: moderno (oscuro), natural (sepia), minimal (blanco/negro)
- 🖨️ **Listo para imprimir**: Formato A3 vertical optimizado con CSS print
- 📄 **PDF**: Generación directa con weasyprint (o imprimir desde navegador)
- 📦 **Todo en un archivo**: Las imágenes se incrustan como data URIs (portable)

## Requisitos

- Python 3.9+ (usa `from __future__ import annotations` para compatibilidad)
- Para PDF: `weasyprint` (opcional, el HTML es imprimible directamente)

## Instalación

```bash
# Clona el repositorio
git clone https://github.com/SoftwareFactory-Molero/calendario-imagenes.git
cd calendario-imagenes

# (Opcional) Para generación de PDF
pip install weasyprint
```

## Uso

### Preparar la carpeta

Coloca las imágenes en una carpeta:

**Fotos de mes** (nombradas con el nombre completo del mes en español):
```
Enero.jpg
Febrero.png
Marzo.jpg
Abril.webp
...
```

**Fotos de día/especial** (formato DD-MM.ext):
```
05-01.png   → 5 de enero
14-02.jpg   → 14 de febrero
25-07.png   → 25 de julio
```

### Ejecutar

```bash
# Generar calendario.html en el directorio actual
python3 calendario.py

# Con generación de PDF (requiere weasyprint)
python3 calendario.py --pdf

# Calendario para otro año
python3 calendario.py --year 2028

# Nombre de salida personalizado
python3 calendario.py --output mi_calendario

# Tema diferente
python3 calendario.py --theme natural

# Directorio de imágenes personalizado
python3 calendario.py --dir /ruta/a/mis/fotos

# Solo listar imágenes encontradas (sin generar archivo)
python3 calendario.py --dry-run
```

### Imprimir

1. Abre `calendario.html` en tu navegador
2. Pulsa `Ctrl+P` (o `Cmd+P` en Mac)
3. Selecciona:
   - **Formato de papel**: A3
   - **Orientación**: Vertical
   - **Márgenes**: Ninguno (o mínimo)
   - **Gráficos de fondo**: ✅ Activado
4. Guarda como PDF o imprime directamente

## Argumentos

| Argumento | Descripción | Default |
|-----------|-------------|---------|
| `--year` | Año del calendario | Año actual |
| `--output` | Nombre base de salida | `calendario` |
| `--pdf` | Generar PDF además de HTML | No |
| `--theme` | Tema de colores: moderno, natural, minimal | moderno |
| `--dir` | Directorio de imágenes | Directorio actual |
| `--dry-run` | Solo listar imágenes, no generar | No |

## Formato de archivos de entrada

### Fotos de mes

El nombre del archivo debe coincidir con el nombre completo del mes en español (insensible a mayúsculas/minúsculas):

| Archivo | Mes |
|---------|-----|
| `Enero.jpg` | Enero |
| `Febrero.png` | Febrero |
| `Marzo.webp` | Marzo |
| ... | ... |

### Fotos de día

Formato: `DD-MM.ext` (día de dos dígitos, guion, mes de dos dígitos):

| Archivo | Fecha |
|---------|-------|
| `01-01.png` | 1 de enero |
| `14-02.jpg` | 14 de febrero |
| `25-12.webp` | 25 de diciembre |

## Temas disponibles

### `moderno`
Fondo oscuro con acentos violeta/rosa. Ideal para pantalla o impresión con fondos oscuros.

### `natural`
Paleta cálida sepia/verde. Estilo clásico con tipografía serif.

### `minimal`
Blanco y negro limpio. Estilo editorial profesional.

## Estructura del proyecto

```
calendario-imagenes/
├── calendario.py      # Script principal (CLI)
├── README.md
└── requirements.txt   # (opcional) weasyprint
```

## Licencia

MIT
