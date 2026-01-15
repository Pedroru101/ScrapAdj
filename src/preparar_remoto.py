"""
preparar_remoto.py
Descarga TODAS las licitaciones adjudicadas de los últimos 24 meses,
excluye las que ya están en progreso local, y las divide en 12 partes
para ejecución en máquinas remotas.
"""
import requests
import json
import time
import os
import math
from datetime import datetime, timedelta

# API Config
API_URL = "http://api.dev.equaltenders.com:9080/api/v1/tenders/filter"
HEADERS = {"Content-Type": "application/json"}

# Rutas
PROGRESS_FILE = "data/progress.json"
OUTPUT_DIR = "Remoto"
TOTAL_MACHINES = 12

def calcular_fechas_24_meses():
    """Retorna fecha inicio (hace 24 meses) y fecha fin (hoy)."""
    hoy = datetime.now()
    hace_24_meses = hoy - timedelta(days=730)  # ~24 meses
    return hace_24_meses.strftime("%Y-%m-%d"), hoy.strftime("%Y-%m-%d")

def build_payload(page, fecha_inicio, fecha_fin):
    """Payload simplificado: solo Adjudicadas en los últimos 24 meses."""
    return {
        "filter": {
            "and": [
                {"field": "status.code", "operator": "=", "value": "ADJ"},
                {"field": "publicationDate", "operator": ">=", "value": fecha_inicio},
                {"field": "publicationDate", "operator": "<=", "value": fecha_fin}
            ]
        },
        "fields": ["_id", "title", "detail", "awardee", "idAwardee"],
        "page": page,
        "perPage": 100,
        "sortBy": "publicationDate",
        "sortOrder": "desc",
        "totalCount": True
    }

def cargar_ids_procesados():
    """Carga los IDs ya procesados del archivo de progreso local."""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return set(data.get("processed_ids", []))
    return set()

def fetch_all_tenders():
    """Descarga todas las licitaciones adjudicadas de la API."""
    fecha_inicio, fecha_fin = calcular_fechas_24_meses()
    print(f"Buscando licitaciones adjudicadas desde {fecha_inicio} hasta {fecha_fin}...")
    
    all_tenders = []
    current_page = 1
    total_pages = 1
    MAX_PAGES = 5000  # Hasta 500,000 licitaciones
    
    while current_page <= total_pages and current_page <= MAX_PAGES:
        print(f"  Página {current_page}/{total_pages}...", end=" ")
        
        try:
            response = requests.post(
                API_URL, 
                headers=HEADERS, 
                json=build_payload(current_page, fecha_inicio, fecha_fin),
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            
            tenders = data.get("data", [])
            pagination = data.get("pagination", {})
            
            all_tenders.extend(tenders)
            
            total_pages = pagination.get("lastPage", 1)
            total_records = pagination.get("totalRecords", 0)
            
            print(f"OK ({len(tenders)} items, total: {len(all_tenders)}/{total_records})")
            
            current_page += 1
            time.sleep(0.3)
            
        except requests.exceptions.RequestException as e:
            print(f"ERROR: {e}")
            break
    
    return all_tenders

def dividir_en_maquinas(tenders, num_maquinas):
    """Divide la lista de tenders en N partes iguales."""
    chunk_size = math.ceil(len(tenders) / num_maquinas)
    return [tenders[i:i + chunk_size] for i in range(0, len(tenders), chunk_size)]

def main():
    print("=" * 60)
    print("PREPARACIÓN DE DISTRIBUCIÓN REMOTA")
    print("=" * 60)
    
    # 1. Cargar IDs ya procesados
    ids_procesados = cargar_ids_procesados()
    print(f"\nIDs ya procesados (a excluir): {len(ids_procesados)}")
    
    # 2. Descargar todas las licitaciones (con campo awardee)
    print("\n[1/3] Descargando licitaciones de la API...")
    todos = fetch_all_tenders()
    print(f"Total descargadas: {len(todos)}")
    
    # 3. Filtrar las ya procesadas Y Desduplicar por Adjudicatario
    print("\n[2/3] Filtrando y Desduplicando...")
    
    # Primero quitamos las ya procesadas
    pendientes = [t for t in todos if t['_id'] not in ids_procesados]
    print(f"  Pendientes (no procesadas): {len(pendientes)}")

    # Ahora desduplicamos por Adjudicatario (1 por Awardee)
    unicos = []
    vistos = set()
    
    for t in pendientes:
        # Usar idAwardee si existe, sino el nombre 'awardee'
        clave = t.get('idAwardee') or t.get('awardee')
        
        # Si no tiene ninguno (raro), usamos "UNKNOWN_" + ID como fallback
        if not clave:
            clave = "UNKNOWN_" + t['_id']
            
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(t)
            
    print(f"  Únicos por Adjudicatario: {len(unicos)} (Reducción: {len(pendientes)} -> {len(unicos)})")
    
    # 4. Dividir en 12 máquinas
    print(f"\n[3/3] Dividiendo en {TOTAL_MACHINES} máquinas...")
    partes = dividir_en_maquinas(unicos, TOTAL_MACHINES)
    
    for i, parte in enumerate(partes, start=1):
        output_path = os.path.join(OUTPUT_DIR, f"Maquina{i}", "tenders.json")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump({"data": parte, "total": len(parte)}, f, indent=2, ensure_ascii=False)
        
        print(f"  Maquina{i}: {len(parte)} licitaciones -> {output_path}")
    
    print("\n" + "=" * 60)
    print("LISTO! Archivos generados en carpeta 'Remoto/'")
    print("=" * 60)

if __name__ == "__main__":
    main()
