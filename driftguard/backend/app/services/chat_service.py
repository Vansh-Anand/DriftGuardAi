import os
import requests
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

def ask_gemini(query: str, model: str = "llama-3.3-70b-versatile", prompt_version: str = "v1"):
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Groq API Error: GROQ_API_KEY not found in environment."
            
        print("API KEY:", api_key[:10] + "...")
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        if prompt_version == "v1":
            system_prompt = """
            Answer in 2-3 sentences only.
            Be concise.
            Maximum 50 words.
            """
        elif prompt_version == "v2":
            system_prompt = """
            Answer in detail.
            Maximum 150 words.
            """
        elif prompt_version == "v3":
            system_prompt = """
            Answer technically.
            Maximum 250 words.
            No code examples.
            No tables.
            No markdown formatting.
            Do not generate code unless explicitly asked.
            """
        else:
            system_prompt = "You are a helpful assistant."

        data = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": query
                }
            ]
        }
        res = requests.post(url, headers=headers, json=data)
        if res.status_code == 200:
            return res.json()["choices"][0]["message"]["content"]
        else:
            return f"Groq API Error {res.status_code}: {res.text}"
    except Exception as e:
        return f"Groq API Exception: {str(e)}"
