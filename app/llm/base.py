from abc import ABC, abstractmethod


class LLMError(Exception):
    """Raised when the language model cannot answer (down, slow, bad reply)."""


class LLMProvider(ABC):
    @abstractmethod
    def generate(self, system: str, prompt: str) -> str:
        ...