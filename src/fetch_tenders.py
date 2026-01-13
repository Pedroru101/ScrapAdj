import requests
import json
import time

url = "http://localhost:3000/api/v1/tenders/filter"
headers = {
    "Content-Type": "application/json"
}

def build_payload(page):
    return {
        "filter": {
            "and": [
                {"field": "typeContract.name", "operator": "=", "value": "Servicios"},
                {"field": "publicationDate", "operator": ">=", "value": "2025-06-09"},
                {"field": "publicationDate", "operator": "<=", "value": "2026-01-09"},
                {"field": "status.code", "operator": "=", "value": "ADJ"},
                {
                    "or": [
                        {"field": "nuts.code", "operator": "in", "value": ["ES7", "ES70", "ES703", "ES704", "ES75", "ES76", "ES77", "ES78", "ES79"]},
                        {"field": "countrySubentity", "operator": "in", "value": ["Canarias", "El Hierro", "Fuerteventura", "Gran Canaria", "La Gomera", "La Palma", "Lanzarote", "Tenerife"]}
                    ]
                }
            ]
        },
        "fields": ["_id", "title", "detail"],
        "page": page,
        "perPage": 100,
        "sortBy": "publicationDate",
        "sortOrder": "desc",
        "totalCount": True
    }

all_tenders = []
current_page = 1
total_pages = 1
MAX_PAGES = 50  # Limit to 50 pages = 5000 tenders max

print("Starting pagination...")

while current_page <= total_pages and current_page <= MAX_PAGES:
    print(f"Fetching page {current_page}/{total_pages}...")
    
    try:
        response = requests.post(url, headers=headers, json=build_payload(current_page), timeout=60)
        response.raise_for_status()
        data = response.json()
        
        tenders = data.get("data", [])
        pagination = data.get("pagination", {})
        
        all_tenders.extend(tenders)
        
        total_pages = pagination.get("lastPage", 1)
        total_records = pagination.get("totalRecords", 0)
        
        print(f"  -> Got {len(tenders)} tenders. Total so far: {len(all_tenders)}/{total_records}")
        
        current_page += 1
        time.sleep(0.5)
        
    except requests.exceptions.RequestException as e:
        print(f"Error on page {current_page}: {e}")
        break

output = {
    "data": all_tenders,
    "totalFetched": len(all_tenders)
}

with open("tenders_data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"\nDone! Fetched {len(all_tenders)} tenders total. Saved to tenders_data.json")
