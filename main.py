from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Set, Deque
import httpx
from collections import deque
from contextlib import asynccontextmanager

URL_PAISES: str = "https://restcountries.com/v3.1/all"

class BusquedaPais(BaseModel):
    minPopulation: Optional[int] = None
    maxPopulation: Optional[int] = None
    languages: Optional[List[str]] = None
    region: Optional[str] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.paises = await obtener_todos_paises()
    yield

app = FastAPI(
    title="API de Análisis Geográfico",
    description="API REST para análisis geográfico usando datos de la REST Countries API.",
    version="1.0.0",
    lifespan=lifespan
)

async def obtener_todos_paises() -> List[Dict[str, Any]]:
    async with httpx.AsyncClient() as cliente:
        respuesta = await cliente.get(URL_PAISES)
        respuesta.raise_for_status()
        return respuesta.json()

def buscar_pais_por_codigo(codigo: str, paises: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    codigo = codigo.upper()
    for pais in paises:
        if pais.get("cca3", "").upper() == codigo:
            return pais
    return None

@app.get("/countries/{codigo}/neighbors")
async def vecinos(codigo: str) -> Dict[str, Any]:
    paises: List[Dict[str, Any]] = app.state.paises
    pais: Optional[Dict[str, Any]] = buscar_pais_por_codigo(codigo, paises)
    if pais is None:
        raise HTTPException(status_code=404, detail="País no encontrado")
    codigos_vecinos: List[str] = pais.get("borders", [])
    lista_vecinos: List[Optional[Dict[str, Any]]] = [buscar_pais_por_codigo(cod, paises) for cod in codigos_vecinos]
    lista_vecinos_filtrada: List[Dict[str, Any]] = [v for v in lista_vecinos if v is not None]
    info_vecinos: List[Dict[str, Any]] = []
    for v in lista_vecinos_filtrada:
        info_vecinos.append({
            "nombre": v["name"]["common"],
            "capital": v.get("capital", ["N/A"])[0],
            "poblacion": v.get("population", 0)
        })
    poblacion_total: int = pais.get("population", 0) + sum(v.get("population", 0) for v in lista_vecinos_filtrada)
    idiomas_pais: Set[str] = set(pais.get("languages", {}).values())
    vecinos_idioma: List[str] = []
    for v in lista_vecinos_filtrada:
        if idiomas_pais.intersection(set(v.get("languages", {}).values())):
            vecinos_idioma.append(v["name"]["common"])
    return {
        "vecinos": info_vecinos,
        "poblacion_total_frontera": poblacion_total,
        "vecinos_idioma_compartido": vecinos_idioma
    }

@app.get("/route")
async def ruta(
    desde: str = Query(..., alias="from"),
    hasta: str = Query(..., alias="to")
) -> Dict[str, Any]:
    paises: List[Dict[str, Any]] = app.state.paises
    pais_inicio: Optional[Dict[str, Any]] = buscar_pais_por_codigo(desde, paises)
    pais_fin: Optional[Dict[str, Any]] = buscar_pais_por_codigo(hasta, paises)
    if pais_inicio is None or pais_fin is None:
        raise HTTPException(status_code=404, detail="País no encontrado")
    grafo: Dict[str, List[str]] = {p["cca3"]: p.get("borders", []) for p in paises}
    visitados: Set[str] = set()
    cola: Deque[List[str]] = deque([[pais_inicio["cca3"]]])
    while cola:
        camino: List[str] = cola.popleft()
        actual: str = camino[-1]
        if actual == pais_fin["cca3"]:
            return {"ruta_existe": True, "ruta": camino}
        if actual not in visitados:
            visitados.add(actual)
            for vecino in grafo.get(actual, []):
                if vecino not in visitados:
                    cola.append(camino + [vecino])
    return {"ruta_existe": False, "ruta": []}

@app.get("/regions/{region}/stats")
async def estadisticas_region(region: str) -> Dict[str, Any]:
    paises: List[Dict[str, Any]] = app.state.paises
    paises_region: List[Dict[str, Any]] = [p for p in paises if p.get("region", "").lower() == region.lower()]
    if not paises_region:
        raise HTTPException(status_code=404, detail="Región no encontrada")
    poblacion_total: int = sum(p.get("population", 0) for p in paises_region)
    poblacion_promedio: float = poblacion_total / len(paises_region) if paises_region else 0
    idiomas: Set[str] = set()
    for p in paises_region:
        idiomas.update(p.get("languages", {}).values())
    top5: List[Dict[str, Any]] = sorted(paises_region, key=lambda p: p.get("population", 0), reverse=True)[:5]
    top5_lista: List[Dict[str, Any]] = [{"nombre": p["name"]["common"], "poblacion": p.get("population", 0)} for p in top5]
    return {
        "cantidad_paises": len(paises_region),
        "poblacion_total": poblacion_total,
        "poblacion_promedio": poblacion_promedio,
        "idiomas_unicos": len(idiomas),
        "top5_poblacion": top5_lista
    }

@app.post("/countries/search")
async def buscar_paises(body: BusquedaPais) -> Dict[str, Any]:
    paises: List[Dict[str, Any]] = app.state.paises
    resultado: List[Dict[str, Any]] = []
    for p in paises:
        if body.minPopulation and p.get("population", 0) < body.minPopulation:
            continue
        if body.maxPopulation and p.get("population", 0) > body.maxPopulation:
            continue
        if body.region and p.get("region", "").lower() != body.region.lower():
            continue
        if body.languages:
            idiomas: Set[str] = set(p.get("languages", {}).values())
            if not idiomas.intersection(set(body.languages)):
                continue
        resultado.append({"nombre": p["name"]["common"], "codigo": p["cca3"]})
    return {"total": len(resultado), "paises": resultado}
