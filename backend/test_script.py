import requests
import json
import time
import sys

for i in range(10):
    try:
        resp = requests.post('http://127.0.0.1:8000/analyze-drift', json={'query': 'Show me how to refund', 'baseline_model': 'llama-3.3-70b-versatile', 'candidate_model': 'llama-3.1-8b-instant'})
        print(f"Status: {resp.status_code}")
        with open('test_output.json', 'w', encoding='utf-8') as f:
            json.dump(resp.json(), f, indent=2)
        sys.exit(0)
    except Exception as e:
        print(f"Waiting for backend: {e}")
        time.sleep(3)
