from abc import ABC, abstractmethod

class BaseProvider(ABC):
    @abstractmethod
    def generate(self, query: str, model: str, system_prompt: str = "You are a helpful assistant.") -> str:
        """
        Generate a response from the LLM provider.
        """
        pass

    @abstractmethod
    def judge(self, prompt: str, model: str = None) -> str:
        """
        Evaluate a prompt and return a judge score/response.
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        Verify the provider is accessible.
        """
        pass
