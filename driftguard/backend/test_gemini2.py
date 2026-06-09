import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
prompt = "Given these user queries, generate a short, 2-4 word topic label for this cluster. Queries:\nWhere is my refund?\nRefund not received yet"
data = {"contents": [{"parts": [{"text": prompt}]}]}
res = requests.post(url, json=data)

print(res.status_code)
print(res.text)
