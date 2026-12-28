# Arquitectura — Calendario Imágenes

Última actualización: 2026-12-28

## Qué es

Una herramienta CLI en Python que genera un calendario A3 vertical imprimible a partir de fotos de una carpeta. Produce HTML y, opcionalmente, PDF. No es una aplicación web ni mantiene un servicio levantado: se ejecuta cuando se la llama.

## Componentes

- **CLI:** `calendario.py`, con argparse y opciones de año, salida, tema, directorio y PDF.
- **Escaneo de imágenes:** lee nombres de archivo para identificar foto del mes y fotos de días/especiales.
- **Generador HTML:** plantilla CSS, mosaicos y cuadrícula de días.
- **Generador PDF:** ReportLab (opcional, se importa solo si se usa `--pdf`), con fotos recortadas/ajustadas y tipografía.
- **Empaquetado:** script `bin/calendario` y `~/.local/bin/calendario` ejecutan un contenedor one-off con la carpeta actual montada en `/data`.
- **Imagen:** `Dockerfile` basada en `flonchis-finance-backend:latest`, que aporta dependencias/fuentes; el código se copia y el entrypoint es la CLI.

## Flujo principal

1. El usuario indica (o usa la carpeta actual) la carpeta con fotos.
2. La CLI clasifica imágenes por nombre/mes y genera el modelo de meses/días.
3. Genera `calendario.html` (y `calendario.pdf` si se pide).
4. Con el wrapper Docker, monta la carpeta, ejecuta `--rm` y elimina el contenedor al terminar.

## Datos y archivos

- Entrada: imágenes en la carpeta (JPG/PNG/WebP/otros soportados).
- Salida: HTML/PDF en la carpeta de salida o actual.
- No hay base de datos ni estado remoto. No se requiere backup.
- Las fuentes/dependencias vienen con la imagen base; si se cambia de imagen, hay que verificar fuentes y ReportLab.

## Despliegue y uso

- No hay contenedor permanente, puertos ni `restart`.
- `docker compose run --rm app ...` o el wrapper `calendario`.
- Para PDF, ReportLab debe estar disponible; la imagen base lo incluye.
- Si se construye una imagen independiente, probar fuentes, tamaño de papel y calidad de fotos antes de reemplazar la base actual.

## Operación

- Verificación rápida: `calendario --help` y una generación de prueba en una carpeta temporal.
- Errores típicos: falta de imágenes, nombres no reconocidos, fuentes/PDF fallido o permisos de escritura.
- No se requiere mantenimiento de servidor; el coste es el de la ejecución y el tamaño de las imágenes.