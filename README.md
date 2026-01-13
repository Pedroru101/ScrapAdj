# Scraper de Adjudicatarios - Contratación del Estado

Sistema distribuido para extraer datos de contacto de empresas adjudicatarias desde la Plataforma de Contratación del Sector Público de España.

---

## Estructura del Proyecto

```text
ScrapAdj/
├── src/                           # Scripts Python
│   ├── scrape_distribuido.py      # Scraper principal
│   ├── consolidar_empresas.py     # Fusionador
│   └── check_progress.py          # Monitor
├── data/                          # DATOS (Input/Output)
│   ├── tenders.json               # Input de licitaciones
│   ├── progress.json              # Checkpoint de progreso
│   ├── consolidated.csv           # Output final (limpio)
│   └── raw_logs/                  # Logs diarios CSV
├── docs/                          # Documentación
├── docker-compose.yml             # Orquestación
├── Dockerfile                     # Imagen
├── requirements.txt
└── README.md
```

---

## Scripts Principales

### `fetch_tenders.py`

Descarga hasta 5000 licitaciones adjudicadas desde la API de Equal Tenders.

```powershell
python fetch_tenders.py
```

**Requisito:** Túnel SSH activo o API pública accesible.

---

### `scrape_distribuido.py`

Scraper asíncrono con soporte para múltiples workers y proxies Tor.

**Características:**

- 10 workers concurrentes (1 IP directa + 9 vía Tor)
- Pausa de 60s entre peticiones
- Pausa larga de 2 min cada 50 peticiones
- Guarda progreso automáticamente (resistente a interrupciones)

**Uso Local:**

```powershell
python scrape_distribuido.py
```

**Uso con Docker (recomendado):**

```powershell
docker-compose up --build
```

---

### `consolidar_empresas.py`

Lee los contactos crudos y los fusiona por NIF, combinando datos parciales.

**Ejemplo:** Si una empresa aparece 3 veces:

- Registro 1: Email ✓, Teléfono ✗
- Registro 2: Email ✗, Teléfono ✓
- Registro 3: NIF ✓

**Resultado:** Un único registro con Email + Teléfono + NIF.

```powershell
python consolidar_empresas.py
```

**Salida:** `empresas_unicas/empresas_consolidadas.csv`

---

### `check_progress.py`

Muestra el estado actual del scraping.

```powershell
python check_progress.py
```

**Salida ejemplo:**

```
Total Tenders: 5000
Processed: 891
Unique Contacts Found: 819
Remaining: 4109
```

---

## Despliegue con Docker

### Requisitos

- Docker Desktop instalado y corriendo

### Comandos

**Iniciar (primera vez):**

```powershell
docker-compose up --build
```

**Iniciar (ya construido):**

```powershell
docker-compose up
```

**Detener:**

```powershell
docker-compose down
```

**Ver logs en tiempo real:**

```powershell
docker-compose logs -f scraper
```

---

## Configuración

### Variables de Entorno (`docker-compose.yml`)

| Variable        | Descripción                               | Default    |
| --------------- | ----------------------------------------- | ---------- |
| `TOTAL_WORKERS` | Número de workers concurrentes            | 10         |
| `DIR_DATOS`     | Directorio de datos dentro del contenedor | /app/datos |

### Parámetros del Script (`scrape_distribuido.py`)

| Parámetro         | Descripción                            | Default |
| ----------------- | -------------------------------------- | ------- |
| `PAUSA_BASE`      | Segundos entre peticiones              | 60      |
| `PAUSA_LARGA`     | Pausa extendida cada N peticiones      | 120     |
| `CADA_N_PAUSAS`   | Frecuencia de pausa larga              | 50      |
| `DESFASE_MIN/MAX` | Rango de desfase inicial entre workers | 3-25s   |

---

## Escalabilidad

Para añadir más workers:

1. **Editar `docker-compose.yml`:** Añadir más servicios `torN`
2. **Actualizar variable:** `TOTAL_WORKERS=15` (o el número deseado)
3. **Reconstruir:** `docker-compose up --build`

---

## Archivos de Datos

| Archivo                                     | Descripción                         |
| ------------------------------------------- | ----------------------------------- |
| `tenders_data.json`                         | Lista base de 5000 licitaciones     |
| `progreso/progreso_distribuido.json`        | IDs procesados + contactos únicos   |
| `contactos_crudos/*.csv`                    | Datos diarios sin procesar          |
| `empresas_unicas/empresas_consolidadas.csv` | Empresas únicas con datos completos |

---

## Flujo de Trabajo Recomendado

1. **Descargar licitaciones:** `python fetch_tenders.py`
2. **Iniciar scraping:** `docker-compose up --build`
3. **(Esperar días/horas según velocidad)**
4. **Consolidar resultados:** `python consolidar_empresas.py`
5. **Usar datos:** Abrir `empresas_unicas/empresas_consolidadas.csv`

---

## Notas de Mantenimiento

- Los archivos originales (`scraping_progress.json`, etc.) se conservan como backup.
- El sistema de pausas (60s + 2min) está diseñado para evitar bloqueos de IP.
- Los proxies Tor rotan IPs automáticamente.

---
