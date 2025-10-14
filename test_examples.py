"""
Ejemplos de uso de la Geographic Analysis API
Este archivo contiene ejemplos de cómo usar cada endpoint de la API
"""

import httpx
import asyncio
import json

# URL base de la API
BASE_URL = "http://localhost:8000"

async def test_api():
    """Función para probar todos los endpoints de la API"""
    
    async with httpx.AsyncClient() as client:
        print("Probando Geographic Analysis API\n")
        
        # 1. Health Check
        print("1. Health Check")
        try:
            response = await client.get(f"{BASE_URL}/health")
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.json()}\n")
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 2. Información de la API
        print("2. Información de la API")
        try:
            response = await client.get(f"{BASE_URL}/")
            print(f"   Status: {response.status_code}")
            print(f"   Response: {json.dumps(response.json(), indent=2)}\n")
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 3. Análisis de Vecindad - Chile
        print("3. Análisis de Vecindad - Chile")
        try:
            response = await client.get(f"{BASE_URL}/countries/CHL/neighbors")
            print(f"   Status: {response.status_code}")
            data = response.json()
            print(f"   País: {data['country_name']}")
            print(f"   Vecinos: {len(data['neighbors'])}")
            print(f"   Población total fronteriza: {data['total_border_population']:,}")
            print(f"   Vecinos con idiomas compartidos: {data['shared_language_neighbors']}\n")
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 4. Ruta terrestre Chile a Brasil
        print("4. Ruta terrestre Chile a Brasil")
        try:
            response = await client.get(f"{BASE_URL}/route?from=CHL&to=BRA")
            print(f"   Status: {response.status_code}")
            data = response.json()
            print(f"   Tiene ruta: {data['has_route']}")
            if data['has_route']:
                print(f"   Ruta: {' -> '.join(data['route'])}")
            print(f"   Mensaje: {data['message']}\n")
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 5. Estadísticas de América
        print("5. Estadísticas de América")
        try:
            response = await client.get(f"{BASE_URL}/regions/Americas/stats")
            print(f"   Status: {response.status_code}")
            data = response.json()
            print(f"   Región: {data['region']}")
            print(f"   Total países: {data['total_countries']}")
            print(f"   Población total: {data['total_population']:,}")
            print(f"   Población promedio: {data['average_population']:,.2f}")
            print(f"   Idiomas únicos: {data['unique_languages_count']}")
            print("   Top 5 países por población:")
            for i, country in enumerate(data['top_5_by_population'], 1):
                print(f"     {i}. {country['name']}: {country['population']:,}\n")
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 6. Búsqueda avanzada - Países de habla hispana en América
        print("6. Búsqueda avanzada - Países de habla hispana en América")
        try:
            search_data = {
                "languages": ["Spanish"],
                "region": "Americas"
            }
            response = await client.post(f"{BASE_URL}/countries/search", json=search_data)
            print(f"   Status: {response.status_code}")
            data = response.json()
            print(f"   Total resultados: {data['total_results']}")
            print("   Países encontrados:")
            for country in data['countries']:
                print(f"     - {country['name']} ({country['code']})")
            print()
        except Exception as e:
            print(f"   Error: {e}\n")
        
        # 7. Búsqueda con filtros de población
        print("7. Búsqueda con filtros de población (10M - 100M habitantes)")
        try:
            search_data = {
                "min_population": 10000000,
                "max_population": 100000000,
                "region": "Americas"
            }
            response = await client.post(f"{BASE_URL}/countries/search", json=search_data)
            print(f"   Status: {response.status_code}")
            data = response.json()
            print(f"   Total resultados: {data['total_results']}")
            print("   Países encontrados:")
            for country in data['countries'][:10]:  # Mostrar solo los primeros 10
                print(f"     - {country['name']} ({country['code']})")
            if len(data['countries']) > 10:
                print(f"     ... y {len(data['countries']) - 10} más")
            print()
        except Exception as e:
            print(f"   Error: {e}\n")

def print_usage_instructions():
    """Imprime instrucciones de uso"""
    print("""
INSTRUCCIONES DE USO:

1. Ejecutar la API:
   python main.py
   
   O con uvicorn:
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload

2. Ejecutar estos ejemplos:
   python test_examples.py

3. Acceder a la documentación:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

4. Ejemplos de endpoints:
   - Vecinos de Chile: GET http://localhost:8000/countries/CHL/neighbors
   - Ruta Chile-Brasil: GET http://localhost:8000/route?from=CHL&to=BRA
   - Stats de América: GET http://localhost:8000/regions/Americas/stats
   - Búsqueda: POST http://localhost:8000/countries/search
""")

if __name__ == "__main__":
    print_usage_instructions()
    print("Ejecutando ejemplos...\n")
    asyncio.run(test_api())
