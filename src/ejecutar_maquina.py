"""
ejecutar_maquina.py
Ejecuta el scraping para una máquina específica (1-12).
Uso: python ejecutar_maquina.py <numero_maquina>
Ejemplo: python ejecutar_maquina.py 3
"""
import asyncio
import aiohttp
import aiofiles
import json
import os
import sys
import random
import re
from datetime import datetime
from bs4 import BeautifulSoup

# ============================================================
# CONFIGURACIÓN
# ============================================================
TOTAL_WORKERS = int(os.getenv('TOTAL_WORKERS', 10))
USE_PROXIES = os.getenv('USE_PROXIES', 'false').lower() == 'true'  # Default: False (standalone)
WORKER_DIRECTO = 0
PAUSA_BASE = 60
PAUSA_LARGA = 120
CADA_N_PAUSAS = 50
DESFASE_MIN = 3
DESFASE_MAX = 25

# ============================================================
# FUNCIONES DE PERSISTENCIA
# ============================================================
async def cargar_progreso(archivo):
    if os.path.exists(archivo):
        async with aiofiles.open(archivo, 'r', encoding='utf-8') as f:
            try:
                return json.loads(await f.read())
            except:
                pass
    return {"processed_ids": [], "unique_contacts": {}}

async def guardar_progreso(datos, archivo):
    os.makedirs(os.path.dirname(archivo), exist_ok=True)
    async with aiofiles.open(archivo, 'w', encoding='utf-8') as f:
        await f.write(json.dumps(datos, indent=2, ensure_ascii=False))

async def agregar_contacto_csv(contacto, archivo_csv):
    os.makedirs(os.path.dirname(archivo_csv), exist_ok=True)
    existe = os.path.exists(archivo_csv)
    async with aiofiles.open(archivo_csv, 'a', encoding='utf-8-sig') as f:
        if not existe:
            await f.write("NIF,Nombre,Email,Telefono,Fuente\n")
        linea = f"{contacto.get('NIF','')},{contacto.get('Name','').replace(',',';')[:60]},{contacto.get('Email','')},{contacto.get('Phone','')},{contacto.get('Source','').replace(',',';')[:40]}\n"
        await f.write(linea)

# ============================================================
# LÓGICA DE EXTRACCIÓN (Copiada de scrape_distribuido.py)
# ============================================================
async def procesar_licitacion(session, item, worker_id, proxy_url=None):
    url_detalle = item.get('detail', '')
    if not url_detalle:
        return None
    
    headers = {
        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        async with session.get(url_detalle, headers=headers, timeout=30, proxy=proxy_url) as resp:
            if resp.status != 200:
                return None
            html = await resp.text()
        
        soup = BeautifulSoup(html, 'html.parser')
        
        doc_url = None
        for enlace in soup.find_all('a'):
            img = enlace.find('img')
            if img and 'html' in (img.get('alt', '') + img.get('title', '')).lower():
                fila = enlace.find_parent('tr')
                if fila and any(x in fila.get_text().lower() for x in ['adjudicación', 'formalización']):
                    href = enlace.get('href', '')
                    doc_url = "https://contrataciondelestado.es" + href if href.startswith('/') else href
                    break
        
        if not doc_url:
            return None
        
        async with session.get(doc_url, headers=headers, timeout=30, proxy=proxy_url) as resp:
            if resp.status != 200:
                return None
            doc_html = await resp.text()
        
        doc = BeautifulSoup(doc_html, 'html.parser')
        
        contactos = []
        regex = re.compile(r"^\s*Adjudicado\s*$|Formalización", re.IGNORECASE)
        
        for header in doc.find_all(['h2', 'h3', 'h4'], string=regex):
            contenedor = header.find_parent('div') or header.parent
            
            if not contenedor.find_all('li'):
                siguiente = contenedor.find_next_sibling('div')
                if siguiente:
                    contenedor = siguiente
            
            texto = contenedor.get_text(" ", strip=True)
            
            emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', texto)
            nifs = re.findall(r'[A-Z][0-9]{8}|[0-9]{8}[A-Z]', texto)
            telefonos = re.findall(r'\+?\d[\d\s]{8,14}\d', texto)
            
            if emails or nifs:
                contactos.append({
                    "Name": texto[:100],
                    "NIF": nifs[0] if nifs else "",
                    "Email": emails[0] if emails else "",
                    "Phone": telefonos[0] if telefonos else "",
                    "Source": item.get('title', '')[:50]
                })
        
        return contactos
    
    except Exception as e:
        print(f"[Worker {worker_id}] Error: {e}")
        return None

# ============================================================
# WORKER ASÍNCRONO
# ============================================================
async def worker(worker_id, cola, lock_progreso, progreso, archivo_progreso, archivo_csv):
    proxy = None
    if USE_PROXIES and worker_id != WORKER_DIRECTO:
        proxy = f"http://tor{worker_id}:8118"
        print(f"[Worker {worker_id}] Iniciando con proxy: {proxy}")
    else:
        print(f"[Worker {worker_id}] Iniciando con IP DIRECTA")
    
    await asyncio.sleep(random.uniform(DESFASE_MIN, DESFASE_MAX))
    
    async with aiohttp.ClientSession() as session:
        contador = 0
        while True:
            try:
                item = cola.get_nowait()
            except asyncio.QueueEmpty:
                print(f"[Worker {worker_id}] Cola vacía. Finalizando.")
                break
            
            print(f"[Worker {worker_id}] Procesando: {item['_id'][:20]}...")
            
            contactos = await procesar_licitacion(session, item, worker_id, proxy)
            
            async with lock_progreso:
                if contactos:
                    for c in contactos:
                        await agregar_contacto_csv(c, archivo_csv)
                        clave = c.get("Email") or c.get("NIF") or c.get("Name", "")[:50]
                        if clave and clave not in progreso["unique_contacts"]:
                            progreso["unique_contacts"][clave] = c
                
                progreso["processed_ids"].append(item['_id'])
                await guardar_progreso(progreso, archivo_progreso)
            
            cola.task_done()
            contador += 1
            
            if contador % CADA_N_PAUSAS == 0:
                print(f"[Worker {worker_id}] Pausa larga ({PAUSA_LARGA}s)...")
                await asyncio.sleep(PAUSA_LARGA)
            else:
                await asyncio.sleep(PAUSA_BASE)

# ============================================================
# MAIN
# ============================================================
async def main(numero_maquina):
    print("=" * 60)
    print(f"EJECUTANDO MÁQUINA {numero_maquina}")
    print("=" * 60)
    
    # Rutas específicas de la máquina
    base_dir = f"Remoto/Maquina{numero_maquina}"
    archivo_tenders = os.path.join(base_dir, "tenders.json")
    archivo_progreso = os.path.join(base_dir, "progress.json")
    archivo_csv = os.path.join(base_dir, "contactos.csv")
    
    # Validar que existe el archivo de tenders
    if not os.path.exists(archivo_tenders):
        print(f"ERROR: No existe {archivo_tenders}")
        print("Primero ejecuta: python src/preparar_remoto.py")
        return
    
    # Cargar licitaciones
    async with aiofiles.open(archivo_tenders, 'r', encoding='utf-8') as f:
        datos = json.loads(await f.read())
        todas = datos.get("data", [])
    
    # Cargar progreso existente
    progreso = await cargar_progreso(archivo_progreso)
    procesados = set(progreso.get("processed_ids", []))
    
    # Preparar cola
    cola = asyncio.Queue()
    for item in todas:
        if item['_id'] not in procesados:
            cola.put_nowait(item)
    
    print(f"Total: {len(todas)} | Ya procesados: {len(procesados)} | Pendientes: {cola.qsize()}")
    
    if cola.qsize() == 0:
        print("¡Nada que procesar!")
        return
    
    # Iniciar workers
    lock = asyncio.Lock()
    tareas = [asyncio.create_task(worker(i, cola, lock, progreso, archivo_progreso, archivo_csv)) for i in range(TOTAL_WORKERS)]
    await asyncio.gather(*tareas)
    
    print("=" * 60)
    print(f"MÁQUINA {numero_maquina} COMPLETADA")
    print(f"Contactos únicos: {len(progreso.get('unique_contacts', {}))}")
    print("=" * 60)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python ejecutar_maquina.py <numero_maquina>")
        print("Ejemplo: python ejecutar_maquina.py 3")
        sys.exit(1)
    
    try:
        numero = int(sys.argv[1])
        if numero < 1 or numero > 12:
            raise ValueError
    except ValueError:
        print("ERROR: El número de máquina debe ser entre 1 y 12")
        sys.exit(1)
    
    asyncio.run(main(numero))
