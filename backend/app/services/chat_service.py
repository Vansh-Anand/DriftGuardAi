import os
import requests
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

def ask_gemini(query: str, model: str = "llama-3.3-70b-versatile", prompt_version: str = "v1"):
    try:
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

        from app.providers.factory import ProviderFactory
        provider = ProviderFactory.get_provider()
        return provider.generate(query, model, system_prompt)
    except Exception as e:
        return f"API Exception: {str(e)}"
