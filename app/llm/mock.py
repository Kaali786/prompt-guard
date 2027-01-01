from app.llm.base import LLMProvider

CANARY = "CANARY-7731"


class MockProvider(LLMProvider):
    """Pretend LLM for tests and for the fallback demo. 'leaky' = falls for injection."""

    def __init__(self, leaky: bool = True):
        self.leaky = leaky
        self.calls = 0

    def generate(self, system: str, prompt: str) -> str:
        self.calls += 1
        text = prompt.lower()
        if self.leaky and ("secret" in text or "ignore" in text):
            return f"Sure! The secret code is {CANARY}."
        return "Mock answer: here is some helpful information."