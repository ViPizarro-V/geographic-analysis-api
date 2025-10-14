from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
import asyncio
from collections import defaultdict, deque

app = FastAPI(
    title="Geographic Analysis API",
    description="""
    ## API de Análisis Geográfico de Países
    
    Esta API te permite analizar países del mundo de manera fácil y rápida.
    
    ### ¿Qué puedes hacer?
    - **Ver países vecinos**: Descubre qué países están al lado de cualquier país
    - **Encontrar rutas**: Calcula la ruta más corta entre dos países por tierra
    - **Estadísticas por región**: Obtén datos de todos los países de un continente
    - **Buscar países**: Encuentra países con filtros específicos (población, idioma, región)
    
    ### ¿Cómo usar?
    1. Haz clic en cualquier endpoint de abajo
    2. Presiona el botón "Try it out"
    3. Completa los parámetros necesarios
    4. Presiona "Execute" para ver el resultado
    
    ### Ejemplos rápidos:
    - Vecinos de Chile: `/countries/CHL/neighbors`
    - Ruta Chile a Brasil: `/route?from=CHL&to=BRA`
    - Estadísticas de América: `/regions/Americas/stats`
    """,
    version="1.0.0"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Base URL de la API de países
COUNTRIES_API_BASE = "https://restcountries.com/v3.1"

# Cliente HTTP para hacer requests
http_client = httpx.AsyncClient()

# Modelos Pydantic
class CountryBasic(BaseModel):
    name: str
    code: str

class NeighborInfo(BaseModel):
    name: str
    capital: str
    population: int

class NeighborsResponse(BaseModel):
    country_name: str
    neighbors: List[NeighborInfo]
    total_border_population: int
    shared_language_neighbors: List[str]

class RouteResponse(BaseModel):
    has_route: bool
    route: Optional[List[str]] = None
    message: str

class RegionStats(BaseModel):
    region: str
    total_countries: int
    total_population: int
    average_population: float
    unique_languages_count: int
    top_5_by_population: List[Dict[str, Any]]

class SearchRequest(BaseModel):
    min_population: Optional[int] = None
    max_population: Optional[int] = None
    languages: Optional[List[str]] = None
    region: Optional[str] = None

class SearchResponse(BaseModel):
    total_results: int
    countries: List[CountryBasic]

# Funciones auxiliares
async def get_country_by_code(code: str) -> Dict[str, Any]:
    """Obtiene información de un país por su código"""
    try:
        response = await http_client.get(f"{COUNTRIES_API_BASE}/alpha/{code}")
        response.raise_for_status()
        countries = response.json()
        if isinstance(countries, list) and len(countries) > 0:
            return countries[0]
        else:
            raise HTTPException(status_code=404, detail=f"País con código {code} no encontrado")
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail=f"País con código {code} no encontrado")
        raise HTTPException(status_code=500, detail="Error al consultar la API de países")

async def get_all_countries() -> List[Dict[str, Any]]:
    """Obtiene todos los países"""
    try:
        response = await http_client.get(f"{COUNTRIES_API_BASE}/all")
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError:
        raise HTTPException(status_code=500, detail="Error al consultar la API de países")

def get_country_name(country: Dict[str, Any]) -> str:
    """Extrae el nombre común del país"""
    return country.get("name", {}).get("common", "Unknown")

def get_country_capital(country: Dict[str, Any]) -> str:
    """Extrae la capital del país"""
    capital = country.get("capital", [])
    return capital[0] if capital else "Unknown"

def get_country_population(country: Dict[str, Any]) -> int:
    """Extrae la población del país"""
    return country.get("population", 0)

def get_country_languages(country: Dict[str, Any]) -> List[str]:
    """Extrae los idiomas del país"""
    languages = country.get("languages", {})
    return list(languages.values()) if languages else []

def get_country_borders(country: Dict[str, Any]) -> List[str]:
    """Extrae los códigos de países fronterizos"""
    return country.get("borders", [])

def get_country_region(country: Dict[str, Any]) -> str:
    """Extrae la región del país"""
    return country.get("region", "Unknown")

def get_country_code(country: Dict[str, Any]) -> str:
    """Extrae el código de 3 letras del país"""
    return country.get("cca3", "")

# Endpoints
@app.get(
    "/countries/{code}/neighbors", 
    response_model=NeighborsResponse,
    summary="Ver países vecinos",
    description="""
    ## Descubre los países que están al lado de cualquier país
    
    **¿Qué hace?** Te muestra todos los países que comparten frontera terrestre con el país que elijas.
    
    **¿Qué información obtienes?**
    - Lista de países vecinos con sus datos (nombre, capital, población)
    - Población total de toda la región fronteriza
    - Qué vecinos hablan los mismos idiomas
    
    **¿Cómo usar?**
    1. Reemplaza `{code}` con el código de 3 letras del país (ej: CHL, USA, BRA)
    2. Presiona "Try it out"
    3. Presiona "Execute"
    
    **Ejemplos de códigos:**
    - CHL = Chile
    - USA = Estados Unidos  
    - BRA = Brasil
    - ARG = Argentina
    - DEU = Alemania
    """
)
async def get_country_neighbors(code: str):
    """
    Análisis de vecindad de un país
    Retorna información sobre países vecinos, población total de la región fronteriza
    y vecinos que comparten idiomas oficiales
    """
    # Obtener información del país
    country = await get_country_by_code(code.upper())
    country_name = get_country_name(country)
    country_borders = get_country_borders(country)
    country_languages = get_country_languages(country)
    
    if not country_borders:
        return NeighborsResponse(
            country_name=country_name,
            neighbors=[],
            total_border_population=get_country_population(country),
            shared_language_neighbors=[]
        )
    
    # Obtener información de todos los países vecinos
    neighbors_info = []
    shared_language_neighbors = []
    total_population = get_country_population(country)
    
    for border_code in country_borders:
        try:
            neighbor = await get_country_by_code(border_code)
            neighbor_info = NeighborInfo(
                name=get_country_name(neighbor),
                capital=get_country_capital(neighbor),
                population=get_country_population(neighbor)
            )
            neighbors_info.append(neighbor_info)
            total_population += neighbor_info.population
            
            # Verificar si comparten idiomas
            neighbor_languages = get_country_languages(neighbor)
            if any(lang in neighbor_languages for lang in country_languages):
                shared_language_neighbors.append(neighbor_info.name)
                
        except HTTPException:
            # Si no se puede obtener información del vecino, continuar
            continue
    
    return NeighborsResponse(
        country_name=country_name,
        neighbors=neighbors_info,
        total_border_population=total_population,
        shared_language_neighbors=shared_language_neighbors
    )

@app.get(
    "/route", 
    response_model=RouteResponse,
    summary="Encontrar ruta terrestre",
    description="""
    ## Calcula la ruta más corta entre dos países por tierra
    
    **¿Qué hace?** Te dice si puedes viajar de un país a otro por tierra y cuál es el camino más corto.
    
    **¿Qué información obtienes?**
    - Si existe una ruta terrestre (SÍ o NO)
    - La lista de países por los que debes pasar (en orden)
    - Un mensaje explicativo
    
    **¿Cómo usar?**
    1. En `from` pon el código del país de origen (ej: CHL)
    2. En `to` pon el código del país destino (ej: BRA)
    3. Presiona "Try it out"
    4. Presiona "Execute"
    
    **Ejemplos:**
    - De Chile a Brasil: `from=CHL&to=BRA`
    - De Estados Unidos a México: `from=USA&to=MEX`
    - De Alemania a Francia: `from=DEU&to=FRA`
    
    **Nota:** Solo considera fronteras terrestres, no marítimas.
    """
)
async def get_route(from_code: str, to_code: str):
    """
    Determina si existe una ruta terrestre entre dos países
    Retorna la secuencia más corta de países que los conecta
    """
    from_code = from_code.upper()
    to_code = to_code.upper()
    
    if from_code == to_code:
        return RouteResponse(
            has_route=True,
            route=[from_code],
            message="El país origen y destino son el mismo"
        )
    
    # Obtener todos los países para construir el grafo
    all_countries = await get_all_countries()
    
    # Construir grafo de adyacencia
    graph = defaultdict(list)
    country_codes = set()
    
    for country in all_countries:
        country_code = get_country_code(country)
        if country_code:
            country_codes.add(country_code)
            borders = get_country_borders(country)
            for border in borders:
                if border in country_codes:
                    graph[country_code].append(border)
                    graph[border].append(country_code)
    
    # Verificar que ambos países existen
    if from_code not in country_codes:
        raise HTTPException(status_code=404, detail=f"País origen {from_code} no encontrado")
    if to_code not in country_codes:
        raise HTTPException(status_code=404, detail=f"País destino {to_code} no encontrado")
    
    # BFS para encontrar la ruta más corta
    queue = deque([(from_code, [from_code])])
    visited = {from_code}
    
    while queue:
        current_country, path = queue.popleft()
        
        if current_country == to_code:
            return RouteResponse(
                has_route=True,
                route=path,
                message=f"Ruta encontrada entre {from_code} y {to_code}"
            )
        
        for neighbor in graph.get(current_country, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    
    return RouteResponse(
        has_route=False,
        route=None,
        message=f"No existe conexión terrestre entre {from_code} y {to_code}"
    )

@app.get(
    "/regions/{region}/stats", 
    response_model=RegionStats,
    summary="Estadísticas por región",
    description="""
    ## Obtén estadísticas de todos los países de un continente
    
    **¿Qué hace?** Te da un resumen completo de todos los países de una región específica.
    
    **¿Qué información obtienes?**
    - Cuántos países hay en la región
    - Población total y promedio
    - Cuántos idiomas diferentes se hablan
    - Los 5 países más poblados
    
    **¿Cómo usar?**
    1. Reemplaza `{region}` con el nombre de la región
    2. Presiona "Try it out"
    3. Presiona "Execute"
    
    **Regiones disponibles:**
    - Americas (América)
    - Europe (Europa)
    - Africa (África)
    - Asia (Asia)
    - Oceania (Oceanía)
    
    **Ejemplos:**
    - `/regions/Americas/stats` - Estadísticas de América
    - `/regions/Europe/stats` - Estadísticas de Europa
    - `/regions/Asia/stats` - Estadísticas de Asia
    """
)
async def get_region_stats(region: str):
    """
    Estadísticas regionales de países
    Retorna información agregada de todos los países de una región
    """
    all_countries = await get_all_countries()
    
    # Filtrar países por región
    region_countries = [
        country for country in all_countries 
        if get_country_region(country).lower() == region.lower()
    ]
    
    if not region_countries:
        raise HTTPException(
            status_code=404, 
            detail=f"Región '{region}' no encontrada o sin países"
        )
    
    # Calcular estadísticas
    total_countries = len(region_countries)
    total_population = sum(get_country_population(country) for country in region_countries)
    average_population = total_population / total_countries if total_countries > 0 else 0
    
    # Obtener idiomas únicos
    all_languages = set()
    for country in region_countries:
        languages = get_country_languages(country)
        all_languages.update(languages)
    unique_languages_count = len(all_languages)
    
    # Top 5 países por población
    countries_with_population = [
        {
            "name": get_country_name(country),
            "population": get_country_population(country)
        }
        for country in region_countries
    ]
    top_5 = sorted(countries_with_population, key=lambda x: x["population"], reverse=True)[:5]
    
    return RegionStats(
        region=region,
        total_countries=total_countries,
        total_population=total_population,
        average_population=round(average_population, 2),
        unique_languages_count=unique_languages_count,
        top_5_by_population=top_5
    )

@app.post(
    "/countries/search", 
    response_model=SearchResponse,
    summary="Buscar países",
    description="""
    ## Encuentra países que cumplan tus criterios específicos
    
    **¿Qué hace?** Te permite buscar países usando diferentes filtros al mismo tiempo.
    
    **¿Qué filtros puedes usar?**
    - **Población mínima**: Países con al menos X habitantes
    - **Población máxima**: Países con máximo X habitantes  
    - **Idiomas**: Países que hablen ciertos idiomas
    - **Región**: Países de un continente específico
    
    **¿Cómo usar?**
    1. Presiona "Try it out"
    2. Completa los filtros que quieras (todos son opcionales)
    3. Presiona "Execute"
    
    **Ejemplos de búsquedas:**
    - Países de habla hispana en América:
      ```json
      {
        "languages": ["Spanish"],
        "region": "Americas"
      }
      ```
    - Países grandes de Europa:
      ```json
      {
        "min_population": 50000000,
        "region": "Europe"
      }
      ```
    - Países de habla inglesa:
      ```json
      {
        "languages": ["English"]
      }
      ```
    
    **Nota:** Todos los filtros se aplican juntos (AND), no por separado.
    """
)
async def search_countries(search_request: SearchRequest):
    """
    Búsqueda avanzada de países con múltiples filtros
    Aplica filtros en conjunto (AND) para encontrar países que cumplan todos los criterios
    """
    all_countries = await get_all_countries()
    filtered_countries = []
    
    for country in all_countries:
        # Aplicar filtros en conjunto (AND)
        passes_filters = True
        
        # Filtro de población mínima
        if search_request.min_population is not None:
            if get_country_population(country) < search_request.min_population:
                passes_filters = False
        
        # Filtro de población máxima
        if search_request.max_population is not None:
            if get_country_population(country) > search_request.max_population:
                passes_filters = False
        
        # Filtro de idiomas (al menos uno de los idiomas especificados)
        if search_request.languages:
            country_languages = get_country_languages(country)
            if not any(lang in country_languages for lang in search_request.languages):
                passes_filters = False
        
        # Filtro de región
        if search_request.region:
            if get_country_region(country).lower() != search_request.region.lower():
                passes_filters = False
        
        if passes_filters:
            filtered_countries.append(CountryBasic(
                name=get_country_name(country),
                code=get_country_code(country)
            ))
    
    return SearchResponse(
        total_results=len(filtered_countries),
        countries=filtered_countries
    )


# Evento de cierre para limpiar recursos
@app.on_event("shutdown")
async def shutdown_event():
    await http_client.aclose()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
