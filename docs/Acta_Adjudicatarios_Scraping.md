# Acta de Reunión: Estrategia de Scraping de Adjudicatarios

**Fecha:** 6 de Enero, 2026
**Foco:** Extracción de datos de contacto de adjudicatarios (Estado 7 / Adjudicada).

## Contexto General

El objetivo prioritario para 2026 es el **scraping de datos de contacto cualificados** de adjudicatarios para alimentar las campañas de email marketing. Se busca mejorar los resultados históricos mediante una nueva estrategia de extracción directa desde la plataforma del estado.

## Descubrimiento Crítico: Disponibilidad de Datos

Se ha identificado que los datos de contacto de los adjudicatarios (correo electrónico, teléfono, dirección física) están **públicamente disponibles** en la interfaz web de la plataforma de contratación pública, específicamente en la etapa de adjudicación.

- **Ubicación:** Página de visualización web del acta de adjudicación / formalización.
- **Acceso:** Enlace a documento/ficha con los datos de contacto del adjudicatario.
- **Importancia:** Estos datos _no_ se encuentran en los feeds estructurados (Atom/RSS) habituales, por lo que requieren scraping web directo de las fichas de licitación.

## Estrategia de Scraping Definida: Universo Adjudicatarios

Esta estrategia se centra en el universo de **100.000 empresas adjudicatarias**.

### 1. Metodología de Extracción

- **Origen:** Identificar licitaciones en estado "Adjudicada" (Estado 7) del último mes.
- **Proceso:**
  1.  Acceder a la URL de la licitación/adjudicación.
  2.  Navegar a la sección de adjudicación o formalización.
  3.  Extraer los datos de contacto expuestos (email, teléfono, dirección).
- **Filtrado:** Asegurar adjudicatarios únicos para evitar duplicidad en la base de datos.
- **Complejidad:** Baja. El formato de estas páginas es predecible y fijo.

### 2. Almacenamiento Estructurado

No se deben guardar listas planas de contactos. La estructura de datos debe mantener el contexto:

- **Vinculación:** Cada contacto (Adjudicatario) debe estar vinculado a la **licitación ganada**.
- **Infraestructura:** Se utilizará una infraestructura paralela a la existente (Boxea) para no sobrecargar el sistema actual.

### 3. Enfoque Técnico Incremental

Se propone un enfoque iterativo para la implementación de la herramienta de scraping:

1.  **Iteración 1:** Uso de librerías Open Source (coste cero).
2.  **Iteración 2:** Herramientas de bajo coste si la Iteración 1 es insuficiente.
3.  **Iteración 3:** Herramientas de pago más potentes como último recurso.

## Conclusiones y Siguientes Pasos

- Este enfoque resuelve el problema histórico de obtención de contactos para el segmento de adjudicatarios.
- Se aprovechará la estructura predecible de la web de contratación para obtener resultados rápidos.
