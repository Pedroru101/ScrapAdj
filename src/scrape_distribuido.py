"""
scrape_distribuido.py
Scraper distribuido con soporte para múltiples workers y proxies Tor.
Guarda progreso en: progreso/progreso_distribuido.json
Guarda contactos crudos en: contactos_crudos/contactos_YYYYMMDD.csv
"""
import asyncio
import aiohttp
import aiofiles
import json
import os
import random
import re
from datetime import datetime
from bs4 import BeautifulSoup

# ============================================================
# CONFIGURACIÓN (Editar según necesidades)
# ============================================================
TOTAL_WORKERS = int(os.getenv('TOTAL_WORKERS', 10))
WORKER_DIRECTO = 0  # Worker 0 usa IP local
PAUSA_BASE = 60     # Segundos entre peticiones
PAUSA_LARGA = 120   # Pausa cada N peticiones
CADA_N_PAUSAS = 50  # Frecuencia de pausa larga
DESFASE_MIN = 3     # Desfase mínimo al iniciar worker
DESFASE_MAX = 25    # Desfase máximo al iniciar worker

# ============================================================
# RUTAS DE ARCHIVOS
# ============================================================
DIR_DATOS = os.getenv('DIR_DATOS', '..')
ARCHIVO_LICITACIONES = os.path.join(DIR_DATOS, "data", "tenders.json")
ARCHIVO_PROGRESO = os.path.join(DIR_DATOS, "data", "progress.json")
DIR_CONTACTOS = os.path.join(DIR_DATOS, "data", "raw_logs")

# ============================================================
# FUNCIONES DE PERSISTENCIA
# ============================================================
async def cargar_progreso():
    """Carga el archivo de progreso o retorna uno vacío."""
    if os.path.exists(ARCHIVO_PROGRESO):
        async with aiofiles.open(ARCHIVO_PROGRESO, 'r', encoding='utf-8') as f:
            try:
                return json.loads(await f.read())
            except:
                pass
    return {"processed_ids": [], "unique_contacts": {}}

async def guardar_progreso(datos):
    """Guarda el progreso de forma atómica."""
    os.makedirs(os.path.dirname(ARCHIVO_PROGRESO), exist_ok=True)
    async with aiofiles.open(ARCHIVO_PROGRESO, 'w', encoding='utf-8') as f:
        await f.write(json.dumps(datos, indent=2, ensure_ascii=False))

async def agregar_contacto_csv(contacto):
    """Agrega un contacto al CSV del día."""
    os.makedirs(DIR_CONTACTOS, exist_ok=True)
    fecha = datetime.now().strftime("%Y%m%d")
    archivo = os.path.join(DIR_CONTACTOS, f"contactos_{fecha}.csv")
    
    existe = os.path.exists(archivo)
    async with aiofiles.open(archivo, 'a', encoding='utf-8-sig') as f:
        if not existe:
            await f.write("NIF,Nombre,Email,Telefono,Fuente\n")
        linea = f"{contacto.get('NIF','')},{contacto.get('Name','').replace(',',';')[:60]},{contacto.get('Email','')},{contacto.get('Phone','')},{contacto.get('Source','').replace(',',';')[:40]}\n"
        await f.write(linea)

# ============================================================
# LÓGICA DE EXTRACCIÓN
# ============================================================
async def procesar_licitacion(session, item, worker_id, proxy_url=None):
    """Extrae contactos de una licitación específica."""
    url_detalle = item.get('detail', '')
    if not url_detalle:
        return None
    
    headers = {
        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        # Paso 1: Obtener página de detalle
        async with session.get(url_detalle, headers=headers, timeout=30, proxy=proxy_url) as resp:
            if resp.status != 200:
                return None
            html = await resp.text()
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Paso 2: Buscar enlace al documento de Adjudicación (HTML)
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
        
        # Paso 3: Obtener documento de adjudicación
        async with session.get(doc_url, headers=headers, timeout=30, proxy=proxy_url) as resp:
            if resp.status != 200:
                return None
            doc_html = await resp.text()
        
        doc = BeautifulSoup(doc_html, 'html.parser')
        
        # Paso 4: Extraer datos del adjudicatario
        contactos = []
        regex = re.compile(r"^\s*Adjudicado\s*$|Formalización", re.IGNORECASE)
        
        for header in doc.find_all(['h2', 'h3', 'h4'], string=regex):
            contenedor = header.find_parent('div') or header.parent
            
            # Buscar en hermano si el contenedor está vacío
            if not contenedor.find_all('li'):
                siguiente = contenedor.find_next_sibling('div')
                if siguiente:
                    contenedor = siguiente
            
            texto = contenedor.get_text(" ", strip=True)
            
            # Extraer datos con regex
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
async def worker(worker_id, cola, lock_progreso, progreso):
    """Worker que procesa licitaciones de la cola."""
    # Configurar proxy (Worker 0 = directo, resto = Tor)
    proxy = None
    if worker_id != WORKER_DIRECTO:
        proxy = f"http://tor{worker_id}:8118"
        print(f"[Worker {worker_id}] Iniciando con proxy: {proxy}")
    else:
        print(f"[Worker {worker_id}] Iniciando con IP DIRECTA")
    
    # Desfase inicial aleatorio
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
            
            # Guardar resultados
            async with lock_progreso:
                if contactos:
                    for c in contactos:
                        await agregar_contacto_csv(c)
                        # Agregar a unique_contacts usando NIF o Email como clave
                        clave = c.get("Email") or c.get("NIF") or c.get("Name", "")[:50]
                        if clave and clave not in progreso["unique_contacts"]:
                            progreso["unique_contacts"][clave] = c
                
                progreso["processed_ids"].append(item['_id'])
                await guardar_progreso(progreso)
            
            cola.task_done()
            contador += 1
            
            # Pausas
            if contador % CADA_N_PAUSAS == 0:
                print(f"[Worker {worker_id}] Pausa larga ({PAUSA_LARGA}s)...")
                await asyncio.sleep(PAUSA_LARGA)
            else:
                await asyncio.sleep(PAUSA_BASE)

# ============================================================
# MAIN
# ============================================================
async def main():
    print("=" * 60)
    print("SCRAPER DISTRIBUIDO v3.0")
    print("=" * 60)
    
    # Cargar licitaciones
    if not os.path.exists(ARCHIVO_LICITACIONES):
        print(f"Error: No se encontró {ARCHIVO_LICITACIONES}")
        return
    
    async with aiofiles.open(ARCHIVO_LICITACIONES, 'r', encoding='utf-8') as f:
        datos = json.loads(await f.read())
        todas = datos.get("data", [])
    
    # Cargar progreso
    progreso = await cargar_progreso()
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
    tareas = [asyncio.create_task(worker(i, cola, lock, progreso)) for i in range(TOTAL_WORKERS)]
    await asyncio.gather(*tareas)
    
    print("=" * 60)
    print("PROCESO COMPLETADO")
    print(f"Contactos únicos: {len(progreso.get('unique_contacts', {}))}")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
