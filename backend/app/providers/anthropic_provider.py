import os
import requests
from app.providers.base_provider import BaseProvider

class AnthropicProvider(BaseProvider):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")

    def generate(self, query: str, model: str, system_prompt: str = "You are a helpful assistant.") -> str:
        if not self.api_key:
            return "Anthropic API Error: API key not found."

        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        data = {
            "model": model,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": query}
            ],
            "max_tokens": 1024
        }

        try:
            res = requests.post(url, headers=headers, json=data)
            if res.status_code == 200:
                return res.json()["content"][0]["text"]
            else:
                return f"Anthropic API Error {res.status_code}: {res.text}"
        except Exception as e:
            return f"Anthropic API Exception: {str(e)}"

    def judge(self, prompt: str, model: str = None) -> str:
        system_prompt = (
            "You are an objective AI judge. "
            "Consider factual consistency, missing information, and contradictions. "
            "Respond with ONLY a valid JSON object containing a single key 'judge_score' with a float value between 0.0 and 1.0."
        )
        return self.generate(prompt, model or "claude-3-5-sonnet-latest", system_prompt)

    def health_check(self) -> bool:
        if not self.api_key:
            return False
        try:
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            }
            data = {
                "model": "claude-3-haiku-20240307",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 1
            }
            res = requests.post(url, headers=headers, json=data, timeout=5)
            return res.status_code == 200
        except Exception:
            return False
