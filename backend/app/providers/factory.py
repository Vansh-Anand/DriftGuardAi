from app.database.connection import SessionLocal
from app.models.models import SystemSettings
from app.providers.base_provider import BaseProvider
from app.providers.groq_provider import GroqProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.gemini_provider import GeminiProvider
from app.providers.ollama_provider import OllamaProvider

def get_settings():
    db = SessionLocal()
    try:
        settings = db.query(SystemSettings).first()
        if not settings:
            settings = SystemSettings()
            db.add(settings)
            db.commit()
            db.refresh(settings)
        return settings
    finally:
        db.close()

class ProviderFactory:
    @staticmethod
    def get(provider_name: str) -> BaseProvider:
        settings = get_settings()
        name = provider_name.upper()
        
        if name == "OPENAI":
            return OpenAIProvider(api_key=settings.openai_api_key)
        elif name == "ANTHROPIC":
            return AnthropicProvider(api_key=settings.anthropic_api_key)
        elif name == "GEMINI":
            return GeminiProvider(api_key=settings.gemini_api_key)
        elif name == "OLLAMA":
            return OllamaProvider()
        else:
            return GroqProvider(api_key=settings.groq_api_key)

    @staticmethod
    def get_provider() -> BaseProvider:
        settings = get_settings()
        return ProviderFactory.get(settings.active_provider)
