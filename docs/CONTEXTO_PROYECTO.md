# Contexto del Proyecto: Scraper Distribuido de Adjudicatarios

**Fecha:** 13 de Enero de 2026
**Estado:** En Ejecución (Dockerizado)

## 1. Objetivo

Extraer datos de contacto (Email, Teléfono, NIF) de empresas adjudicatarias de 5000 licitaciones pre-seleccionadas (`datos/tenders_data.json`).

## 2. Arquitectura Implementada

Se ha migrado de un script secuencial simple a una **arquitectura distribuida y dockerizada**:

- **Infraestructura**: Docker Compose con 13 contenedores.
  - `scraper`: Contenedor principal (Python 3.10) que corre la lógica.
  - `tor1` a `tor11`: 11 Proxies Tor independientes para rotación de IPs.
- **Lógica (`src/scrape_distribuido.py`)**:
  - **Asíncrono**: Usa `aiohttp` y `asyncio`.
  - **Workers**: 12 workers concurrentes:
    - Worker 0: Conexión Directa.
    - Workers 1-11: Conexión vía Proxies Tor.
  - **Persistencia**: Guarda progreso en tiempo real para poder detener/reanudar sin perder datos.
  - **Evasión**: Pausas aleatorias al inicio y sleeps de 60s entre peticiones (+ pausas largas de 2 min).

## 3. Estructura de Carpetas (Simplificada)

El proyecto utiliza una estructura limpia:

```text
ScrapAdj/
├── src/                           # Scripts Python
│   ├── scrape_distribuido.py      # Lógica principal
│   ├── consolidar_empresas.py     # Script de post-procesado
│   └── check_progress.py          # Monitor de estado
├── data/                          # DATOS (Input/Output)
│   ├── tenders.json               # Input de licitaciones
│   ├── progress.json              # Checkpoint de progreso
│   ├── consolidated.csv           # Output final limpio
│   └── raw_logs/                  # Logs diarios CSV
├── docs/                          # Documentación
├── docker-compose.yml             # Definición de infraestructura
└── Dockerfile                     # Build del scraper
```

## 4. Estado Actual (Snapshot)

Al momento de cerrar esta sesión:

- **Progreso**: ~891 / 5000 licitaciones procesadas.
- **Contactos Únicos**: ~766 empresas consolidadas.
- **Velocidad Estimada**: ~400-500 licitaciones/hora.
- **Ejecución**: El contenedor `scraper` está corriendo actualmente (`docker-compose up`).

## 5. Próximos Pasos (Validación)

En la siguiente sesión nos enfocaremos en:

1.  **Monitoreo**: Verificar que los 10 workers siguen estables y sin bloqueos masivos.
2.  **Validación de Datos**:
    - Ejecutar `src/consolidar_empresas.py` con un volumen mayor de datos.
    - Analizar la calidad del CSV resultante (`empresas_unicas/empresas_consolidadas.csv`).
    - Confirmar que la fusión de duplicados funciona correctamente (ej: NIF igual fusiona emails).
3.  **Visualización**: Definir si se requiere algún dashboard o reporte extra.

## 6. Comandos Clave

- **Ver logs**: `docker-compose logs -f scraper`
- **Ver progreso numérico**: `python src/check_progress.py` (requiere python local o entrar al container)
- **Detener**: `docker-compose down`
- **Reanudar**: `docker-compose up -d`
