# calendario-imagenes

Genera un calendario A3 vertical imprimible con **collage de fotos** estilo referencia adjunta.

## Uso con Docker

```bash
# cd a la carpeta con tus fotos
cd /ruta/con/tus/fotos

# Generar calendario
calendario --year 2027 --theme clásico

# Con PDF
calendario --year 2027 --pdf
```

## Wrapper ejecutable

Se instala automáticamente en `~/.local/bin/calendario`:

```bash
calendario --year 2027
calendario --year 2027 --theme moderno --output vacaciones
calendario --year 2028 --dry-run
```

## Preparar la carpeta

Coloca las imágenes en la carpeta desde donde ejecutes `calendario`:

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

## Uso local (sin Docker)

```bash
python3 calendario.py --year 2027 --theme clásico
```

## Documentación

- [Arquitectura](docs/ARCHITECTURE.md)

## Contenedor: un solo uso, nunca siempre levantado

El wrapper no deja un servicio corriendo: cada llamada crea un contenedor `...-run-...` con `--rm` y lo elimina al terminar. No publica puertos ni define `restart`. Para verificar que no queda nada:

```bash
docker ps --filter ancestor=calendario-imagenes-app:latest
```

Debe devolver vacío (salvo una ejecución en curso).

## Estructura del calendario

Cada tarjeta de mes contiene:
1. **Collage de fotos**: Mosaico de 3×2 (foto principal grande + hasta 5 fotos extra)
2. **Título**: Nombre del mes grande + año, centrado
3. **Nombres de días**: Lun-Dom en mayúsculas pequeñas
4. **Grid**: 5 filas × 7 columnas con bordes finos, fin de semana en rojo

## Project

https://github.com/orgs/SoftwareFactory-Molero/projects/15
