# API de Análisis Geográfico

Una API REST hecha con FastAPI que entrega información sobre países usando datos de la [REST Countries API](https://restcountries.com).

## Funcionalidades

- **Vecinos:** Obtén una lista de países que comparten frontera con un país dado, incluyendo sus nombres, capitales, poblaciones, población total fronteriza y cuáles comparten al menos un idioma.
- **Ruta Terrestre:** Encuentra el camino más corto por tierra entre dos países, si es posible.
- **Estadísticas Regionales:** Obtén estadísticas de una región, como cuántos países tiene, población total y promedio, idiomas únicos y los 5 países más poblados.
- **Búsqueda de Países:** Busca países por población, idioma y región.

## Instalación

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Uso

La API estará disponible en `http://localhost:8000`. Puedes ver y probar todos los endpoints en `/docs`.

### Ejemplos de Endpoints

- `GET /countries/{codigo}/neighbors`
- `GET /route?from={codigo}&to={codigo}`
- `GET /regions/{region}/stats`
- `POST /countries/search`

Consulta `/docs` para ver ejemplos de cómo usar cada endpoint.

## Docker

Para ejecutar con Docker:

```bash
docker build -t geographic-analysis-api .
docker run -p 8000:8000 geographic-analysis-api
```