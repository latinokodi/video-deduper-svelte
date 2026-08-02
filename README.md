<p align="center">
  <img src="https://raw.githubusercontent.com/latinokodi/video-deduper-svelte/main/frontend/public/favicon.png" width="80" alt="Video Deduper" />
</p>

<h1 align="center">Video Deduper</h1>
<p align="center">
  <strong>Encuentra y elimina videos duplicados. Rápido, inteligente y autocontenido.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python" />
  <img src="https://img.shields.io/badge/fastapi-0.115+-009688.svg" alt="FastAPI" />
  <img src="https://img.shields.io/badge/svelte-5-ff3e00.svg" alt="Svelte" />
  <img src="https://img.shields.io/badge/licencia-MIT-green.svg" alt="Licencia" />
</p>

---

## Qué hace

Video Deduper escanea tus carpetas y encuentra videos duplicados usando estrategias de detección inteligentes. Compara por duración, resolución o ambas — no solo por nombre o tamaño de archivo.

## Características

- **Múltiples estrategias de detección** — Por duración (±1s de tolerancia), por resolución, o modo combinado
- **Escaneo paralelo** — Procesamiento multihilo para máximo rendimiento
- **Progreso en vivo** — Avance del escaneo en tiempo real vía SSE en el navegador
- **Miniaturas** — Comparación visual lado a lado antes de eliminar
- **Eliminación segura** — Los archivos van a la Papelera (vía `send2trash`), nunca se borran permanentemente por error
- **Autocontenido** — Un solo `start.bat` se encarga de todo: virtualenv, npm install, build del frontend, inicio
- **Arquitectura SPA** — El backend sirve el frontend Svelte como archivos estáticos, sin servidor de desarrollo separado en producción

## Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| **Frontend** | Svelte 5, TypeScript, Vite |
| **Backend** | Python, FastAPI, Uvicorn |
| **Análisis de video** | OpenCV |
| **Miniaturas** | Pillow |
| **Concurrencia** | ThreadPoolExecutor + streaming SSE |

## Inicio rápido

```bat
start.bat
```

Eso es todo. En el primer inicio:
1. Crea un entorno virtual de Python e instala las dependencias
2. Instala los paquetes npm y compila el frontend
3. Inicia el servidor en `http://127.0.0.1:8766`
4. Abre Edge en modo app

## Instalación manual

```bash
# Backend
uv venv --python 3.12
uv pip install -r requirements.txt

# Frontend
cd frontend
npm install
npm run build
cd ..

# Ejecutar
python backend/main.py
```

## API

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/api/scan` | POST | Iniciar escaneo (`{"folder": "...", "strategy": "duration"}`) |
| `/api/scan/progress` | SSE | Transmitir progreso en tiempo real |
| `/api/scan/stop` | POST | Cancelar escaneo en curso |
| `/api/delete` | POST | Mover videos seleccionados a la Papelera |
| `/api/thumbnail` | GET | Servir miniaturas en caché |

## Estrategias de detección

| Estrategia | Cómo funciona | Ideal para |
|------------|--------------|------------|
| **Duración** | Agrupa videos con duración coincidente (± tolerancia) | Encontrar re-codificaciones del mismo contenido |
| **Resolución** | Agrupa videos con idéntico ancho × alto | Encontrar copias a la misma calidad |
| **Combinada** | Agrupa por duración Y resolución | Mayor precisión, menos falsos positivos |
| **Hash** | Comparación MD5 completa | Certeza absoluta — archivos idénticos |

## Estructura del proyecto

```
video-deduper-svelte/
├── backend/
│   └── main.py          # Servidor FastAPI + streaming SSE
├── core/
│   ├── scanner.py       # Escáner paralelo con estrategias de agrupación
│   ├── video_file.py    # Extracción de metadatos con OpenCV + miniaturas
│   └── utils.py         # Formateo, hashing, seguridad de rutas
├── frontend/
│   ├── src/
│   │   ├── components/  # Componentes Svelte 5
│   │   └── lib/         # Cliente API, stores, tipos
│   └── dist/            # SPA compilada (gitignored)
├── requirements.txt
└── start.bat
```

## Licencia

MIT
