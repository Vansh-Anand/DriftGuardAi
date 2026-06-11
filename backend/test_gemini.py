import os

API_KEY = os.environ.get("GEMINI_API_KEY", "dummy_key")

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={API_KEY}"

payload = {
    "contents": [
        {
            "parts": [{"text": "Hello"}]
        }
    ]
}

r = requests.post(url, json=payload)

print(r.status_code)
print(r.text)
