# Geographic Analysis API

API REST desarrollada en Python con FastAPI que consume la REST Countries API y proporciona endpoints con análisis geográfico de países.

## Requisitos

- Python 3.8 o superior
- FastAPI
- httpx
- pydantic
- uvicorn

## Instalación

1. **Clonar el repositorio**
   ```bash
   git clone <url-del-repositorio>
   cd geographic-analysis-api
   ```

2. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar la aplicación**
   ```bash
   python main.py
   ```

## Docker (Opcional)

```bash
# Construir y ejecutar
docker build -t geographic-analysis-api .
docker run -p 8000:8000 geographic-analysis-api
```

## Uso

Una vez ejecutada la aplicación, estará disponible en `http://localhost:8000`

### Documentación Interactiva
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Endpoints Principales

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/countries/{code}/neighbors` | GET | Análisis de vecindad de un país |
| `/route?from={code}&to={code}` | GET | Ruta terrestre más corta entre países |
| `/regions/{region}/stats` | GET | Estadísticas regionales |
| `/countries/search` | POST | Búsqueda avanzada con filtros |
| `/health` | GET | Estado de la API |

### Ejemplos Rápidos

```bash
# Vecinos de Chile
curl http://localhost:8000/countries/CHL/neighbors

# Ruta Chile a Brasil
curl "http://localhost:8000/route?from=CHL&to=BRA"

# Estadísticas de América
curl http://localhost:8000/regions/Americas/stats

# Búsqueda de países de habla hispana
curl -X POST "http://localhost:8000/countries/search" \
     -H "Content-Type: application/json" \
     -d '{"languages": ["Spanish"], "region": "Americas"}'
```

## Estructura del Proyecto

```
geographic-analysis-api/
├── main.py              # Aplicación principal FastAPI
├── requirements.txt     # Dependencias de Python
├── Dockerfile          # Configuración de Docker
├── README.md           # Documentación
└── .gitignore          # Archivos a ignorar en Git
```

## Desarrollo

```bash
# Modo desarrollo con recarga automática
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
