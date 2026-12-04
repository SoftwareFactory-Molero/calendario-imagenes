# calendario-imagenes

Genera un calendario A3 vertical imprimible con **collage de fotos** estilo referencia adjunta.

## Características

- 📷 **Collage de fotos**: Cada mes muestra un mosaico de tus fotos (principal + extras)
- 🎂 **Días especiales**: Mini-fotos en días concretos (cumpleaños, eventos)
- 🎨 **4 temas**: clásico (azul), moderno (violeta), natural (verde), minimal (B/N)
- 🖨️ **Listo para imprimir**: Formato A3 vertical optimizado con CSS print
- 📄 **PDF**: Generación directa con weasyprint (o imprimir desde navegador)
- 📦 **Portátil**: Las imágenes se incrustan como data URIs

## Instalación

```bash
git clone https://github.com/SoftwareFactory-Molero/calendario-imagenes.git
cd calendario-imagenes

# (Opcional) Para PDF
pip install weasyprint
```

## Preparar la carpeta

Coloca las imágenes en una carpeta:

**Fotos del mes** (nombre debe contener el mes en español):
```
Enero.jpg                    → foto principal de enero
Vacaciones Enero.jpg          → foto extra para collage
Enero2.png                    → foto extra para collage
...
```

**Fotos de día/especial** (formato DD-MM.ext):
```
05-01.png   → 5 de enero
14-02.jpg   → 14 de febrero
25-07.png   → 25 de julio
```

## Ejecutar

```bash
cd /ruta/con/tus/fotos

# Generar calendario.html
python3 calendario.py

# Con PDF (requiere weasyprint)
python3 calendario.py --pdf

# Otro año
python3 calendario.py --year 2028

# Nombre personalizado
python3 calendario.py --output vacaciones_2027

# Tema
python3 calendario.py --theme clásico     # Azul (como la referencia)
python3 calendario.py --theme moderno     # Violeta oscuro
python3 calendario.py --theme natural     # Verde sepia
python3 calendario.py --theme minimal     # Blanco y negro

# Solo listar imágenes
python3 calendario.py --dry-run
```

## Imprimir

1. Abre `calendario.html` en el navegador
2. `Ctrl+P` (o `Cmd+P` en Mac)
3. Configuración:
   - **Papel**: A3
   - **Orientación**: Vertical
   - **Márgenes**: Mínimo
   - **Gráficos de fondo**: ✅ Activado
4. Guardar como PDF o imprimir

## Temas

| Tema | Color del título | Estilo |
|------|------------------|--------|
| `clásico` | Azul oscuro `#1a237e` | Similar a la referencia adjunta |
| `moderno` | Violeta `#6c63ff` | Oscuro, moderno |
| `natural` | Verde bosque `#3e5f3e` | Cálido, orgánico |
| `minimal` | Negro `#111111` | Limpio, editorial |

## Estructura del calendario

Cada tarjeta de mes contiene:
1. **Collage de fotos**: Mosaico de 3×2 (foto principal grande a la izquierda + hasta 5 fotos pequeñas a la derecha)
2. **Título**: Nombre del mes grande + año, centrado
3. **Nombres de días**: Lun-Dom en mayúsculas pequeñas
4. **Grid**: 5 filas × 7 columnas con bordes finos, números a la derecha
