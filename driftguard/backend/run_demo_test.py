import requests
import time

BASE_URL = "http://127.0.0.1:8000"

def chat(query, prompt_version="v3", model="llama-3.3-70b-versatile"):
    res = requests.post(f"{BASE_URL}/chat", json={
        "query": query,
        "model": model,
        "prompt_version": prompt_version
    })
    try:
        return res.json()
    except:
        print("Chat Error:", res.text)

def analyze_drift(query, baseline_model, candidate_model, baseline_prompt, candidate_prompt):
    res = requests.post(f"{BASE_URL}/analyze-drift", json={
        "query": query,
        "baseline_model": baseline_model,
        "candidate_model": candidate_model,
        "baseline_prompt": baseline_prompt,
        "candidate_prompt": candidate_prompt
    })
    try:
        return res.json()
    except:
        print("Analyze Drift Error:", res.text)

def run_pipeline():
    res = requests.post(f"{BASE_URL}/pipeline/run")
    try:
        return res.json()
    except:
        print("Pipeline Error:", res.text)

print("Waiting for backend to start...")
time.sleep(2)

print("Generating Baseline Traces (v3)...")
queries = [
    "Reset password", "Forgot password", "Login issue",
    "Refund delayed", "Fee payment failed", "Billing issue",
    "Admission process", "Eligibility criteria", "Application deadline"
]

for q in queries:
    print(f"Chat: {q}")
    chat(q, "v3", "llama-3.3-70b-versatile")
    
print("\nRunning pipeline 3 times to build DNA baseline...")
for i in range(3):
    print(f"Pipeline run {i+1}...")
    run_pipeline()
    time.sleep(2)

print("\nInjecting Drift Traces (v1)...")
for q in queries:
    print(f"Chat (drift): {q}")
    chat(q, "v1", "llama-3.1-8b-instant")
    
print("\nAnalyzing drift for cluster updates...")
for i, q in enumerate(queries):
    print(f"Analyze: {q}")
    if i % 3 == 0:
        # MODEL DRIFT
        analyze_drift(q, "llama-3.3-70b", "llama-3.1-8b", "v3", "v3")
    elif i % 3 == 1:
        # PROMPT DRIFT
        analyze_drift(q, "llama-3.3-70b", "llama-3.3-70b", "v3", "v1")
    else:
        # COMBINED DRIFT
        analyze_drift(q, "llama-3.3-70b", "llama-3.1-8b", "v3", "v1")
    time.sleep(1)
    
print("\nUpdating Cluster Drift aggregates...")
requests.get(f"{BASE_URL}/cluster-drift")

print("\nRunning pipeline to detect DNA drift, Root Cause, and Recommendations...")
final_res = run_pipeline()
print(final_res)

print("\nDemo Data Generation Complete! Open the dashboard.")
