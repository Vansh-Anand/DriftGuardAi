import requests
import time

def run_test():
    url = "http://localhost:8000/run-experiment"
    payload = {
        "query": "Explain backpropagation in neural networks.",
        "baseline_model": "llama-3.3-70b-versatile",
        "candidate_model": "llama-3.1-8b-instant",
        "baseline_prompt": "v1",
        "candidate_prompt": "v2"
    }
    
    print("Testing /run-experiment endpoint...")
    for _ in range(5):
        try:
            response = requests.post(url, json=payload)
            if response.status_code == 200:
                print("Analyze Drift POST successful!")
                print(f"Drift Score: {response.json().get('drift_score')}%")
                break
        except requests.exceptions.ConnectionError:
            print("Server not ready yet, retrying...")
            time.sleep(2)
            
    # Check incidents
    incidents = requests.get("http://localhost:8000/incidents").json()
    if len(incidents) > 0:
        latest = incidents[0]
        print("\n--- Latest Incident ---")
        print(f"ID: {latest.get('id')}")
        print(f"Query: {latest.get('query')}")
        print(f"Root Cause: {latest.get('root_cause')}")
        print(f"Confidence: {latest.get('confidence')}%")
        
        detail = requests.get(f"http://localhost:8000/incidents/{latest.get('id')}").json()
        print("\n--- Incident Detail View Data ---")
        print(f"Similarity: {detail.get('drift_report', {}).get('similarity')}")
        print("Evidence:")
        for e in detail.get('evidence', []):
            print(f"- {e}")
    else:
        print("No incidents found!")

if __name__ == "__main__":
    run_test()
