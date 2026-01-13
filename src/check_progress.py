import json
import os

try:
    if os.path.exists('../data/progress.json'):
        with open('../data/progress.json', 'r', encoding='utf-8') as f:
            prog = json.load(f)
            processed_count = len(prog.get("processed_ids", []))
            unique_count = len(prog.get("unique_contacts", {}))
    else:
        processed_count = 0
        unique_count = 0

    if os.path.exists('../data/tenders.json'):
        with open('../data/tenders.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            total_count = len(data.get("data", []))
    else:
        total_count = 0

    print(f"Total Tenders: {total_count}")
    print(f"Processed: {processed_count}")
    print(f"Unique Contacts Found: {unique_count}")
    print(f"Remaining: {total_count - processed_count}")
    
except Exception as e:
    print(f"Error checking progress: {e}")
