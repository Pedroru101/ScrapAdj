"""
consolidar_empresas.py
Fusiona datos de empresas duplicadas por NIF para obtener registros completos.
Lee: progreso/progreso_distribuido.json
Genera: empresas_unicas/empresas_consolidadas.csv
"""
import json
import csv
import os
import re

# Rutas (relativas a la raíz del proyecto, ejecutar desde ahí)
ARCHIVO_PROGRESO = "data/progress.json"
ARCHIVO_SALIDA = "data/consolidated.csv"

def limpiar_nombre(nombre_crudo):
    """Intenta extraer solo el nombre de la empresa del bloque de texto."""
    if not nombre_crudo:
        return ""
    # Buscar hasta el patrón NIF
    match = re.match(r'^([^N]+)NIF', nombre_crudo)
    if match:
        return match.group(1).strip()
    # Si no hay NIF, tomar los primeros 80 caracteres
    return nombre_crudo[:80].strip()

def fusionar_contacto(existente, nuevo):
    """Fusiona dos diccionarios de contacto, priorizando valores no vacíos."""
    fusionado = existente.copy()
    for clave, valor in nuevo.items():
        if valor and (not fusionado.get(clave)):
            fusionado[clave] = valor
    return fusionado

def main():
    if not os.path.exists(ARCHIVO_PROGRESO):
        print(f"Error: No se encontró {ARCHIVO_PROGRESO}")
        return
    
    with open(ARCHIVO_PROGRESO, 'r', encoding='utf-8') as f:
        datos = json.load(f)
    
    contactos_crudos = datos.get("unique_contacts", {})
    print(f"Contactos crudos leídos: {len(contactos_crudos)}")
    
    # Diccionario de empresas únicas por NIF
    empresas_por_nif = {}
    
    for clave, contacto in contactos_crudos.items():
        nif = contacto.get("NIF", "").strip()
        if not nif or nif.startswith("***"):  # Ignorar NIFs ocultos/inválidos
            nif = clave  # Usar la clave original como fallback
        
        nombre_limpio = limpiar_nombre(contacto.get("Name", ""))
        
        registro = {
            "NIF": nif,
            "Nombre": nombre_limpio,
            "Email": contacto.get("Email", "").strip().lower(),
            "Telefono": contacto.get("Phone", "").strip(),
            "Fax": contacto.get("Fax", "").strip(),
            "Direccion": contacto.get("Address", "").strip(),
            "Fuente": contacto.get("Source", "").strip()[:50]
        }
        
        if nif in empresas_por_nif:
            # Fusionar con el existente
            empresas_por_nif[nif] = fusionar_contacto(empresas_por_nif[nif], registro)
        else:
            empresas_por_nif[nif] = registro
    
    print(f"Empresas únicas consolidadas: {len(empresas_por_nif)}")
    
    # Guardar CSV
    os.makedirs(os.path.dirname(ARCHIVO_SALIDA), exist_ok=True)
    with open(ARCHIVO_SALIDA, 'w', encoding='utf-8-sig', newline='') as f:
        campos = ["NIF", "Nombre", "Email", "Telefono", "Fax", "Direccion", "Fuente"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        for empresa in empresas_por_nif.values():
            writer.writerow(empresa)
    
    print(f"Archivo generado: {ARCHIVO_SALIDA}")

if __name__ == "__main__":
    main()
