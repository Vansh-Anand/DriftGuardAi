import os
import requests
from app.providers.base_provider import BaseProvider

class GeminiProvider(BaseProvider):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def generate(self, query: str, model: str, system_prompt: str = "You are a helpful assistant.") -> str:
        if not self.api_key:
            return "Gemini API Error: API key not found."

        # E.g., model = "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
        headers = {
            "Content-Type": "application/json"
        }
        
        # Format the system prompt as part of the context or a system instruction if supported
        data = {
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": [
                {
                    "parts": [{"text": query}]
                }
            ]
        }

        try:
            res = requests.post(url, headers=headers, json=data)
            if res.status_code == 200:
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return f"Gemini API Error {res.status_code}: {res.text}"
        except Exception as e:
            return f"Gemini API Exception: {str(e)}"

    def judge(self, prompt: str, model: str = None) -> str:
        system_prompt = (
            "You are an objective AI judge. "
            "Consider factual consistency, missing information, and contradictions. "
            "Respond with ONLY a valid JSON object containing a single key 'judge_score' with a float value between 0.0 and 1.0."
        )
        return self.generate(prompt, "gemini-1.5-pro", system_prompt)

    def health_check(self) -> bool:
        if not self.api_key:
            return False
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={self.api_key}"
            res = requests.get(url, timeout=5)
            return res.status_code == 200
        except Exception:
            return False
