import os
import requests
from app.providers.base_provider import BaseProvider

class GroqProvider(BaseProvider):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")

    def generate(self, query: str, model: str, system_prompt: str = "You are a helpful assistant.") -> str:
        if not self.api_key:
            return "Groq API Error: API key not found."

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ]
        }

        try:
            res = requests.post(url, headers=headers, json=data)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"]
            else:
                return f"Groq API Error {res.status_code}: {res.text}"
        except Exception as e:
            return f"Groq API Exception: {str(e)}"

    def judge(self, prompt: str, model: str = None) -> str:
        system_prompt = (
            "You are an objective AI judge. "
            "Consider factual consistency, missing information, and contradictions. "
            "Respond with ONLY a valid JSON object containing a single key 'judge_score' with a float value between 0.0 and 1.0."
        )
        return self.generate(prompt, "llama-3.3-70b-versatile", system_prompt)

    def health_check(self) -> bool:
        if not self.api_key:
            return False
        try:
            url = "https://api.groq.com/openai/v1/models"
            headers = {"Authorization": f"Bearer {self.api_key}"}
            res = requests.get(url, headers=headers, timeout=5)
            return res.status_code == 200
        except Exception:
            return False
