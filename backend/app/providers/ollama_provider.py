import os
import requests
from app.providers.base_provider import BaseProvider

class OllamaProvider(BaseProvider):
    def __init__(self, endpoint: str = None):
        # Default to local ollama endpoint if none provided
        self.endpoint = endpoint or os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434")

    def generate(self, query: str, model: str, system_prompt: str = "You are a helpful assistant.") -> str:
        url = f"{self.endpoint}/api/chat"
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ],
            "stream": False
        }

        try:
            res = requests.post(url, json=data)
            if res.status_code == 200:
                return res.json()["message"]["content"]
            else:
                return f"Ollama API Error {res.status_code}: {res.text}"
        except Exception as e:
            return f"Ollama API Exception: {str(e)}"

    def judge(self, prompt: str, model: str = None) -> str:
        system_prompt = (
            "You are an objective AI judge. "
            "Consider factual consistency, missing information, and contradictions. "
            "Respond with ONLY a valid JSON object containing a single key 'judge_score' with a float value between 0.0 and 1.0."
        )
        return self.generate(prompt, "llama3", system_prompt)

    def health_check(self) -> bool:
        try:
            url = f"{self.endpoint}/api/tags"
            res = requests.get(url, timeout=5)
            return res.status_code == 200
        except Exception:
            return False
