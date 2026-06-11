import requests
import json

url = "http://localhost:8000/run-experiment"
payload = {
  "query": "Show me how to refund",
  "baseline_model": "llama-3.1-8b-instant",
  "candidate_model": "llama-3.3-70b-versatile",
  "baseline_provider": "GROQ",
  "candidate_provider": "GROQ",
  "baseline_prompt": "v1",
  "candidate_prompt": "v2",
  "parameter_changed": True,
  "temperature_changed": True,
  "system_prompt_changed": False
}

response = requests.post(url, json=payload)
data = response.json()

print(json.dumps({
    "baseline_model": data.get("baseline_model", payload["baseline_model"]),
    "candidate_model": data.get("candidate_model", payload["candidate_model"]),
    "drift_score": data.get("drift_score"),
    "configuration_drift_score": data.get("configuration_drift_score"),
    "status": data.get("status")
}, indent=2))
