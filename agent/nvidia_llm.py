import httpx

from config.settings import NVIDIA_API_KEY, NVIDIA_BASE_URL, NVIDIA_MODEL, AGENT_TEMPERATURE


class NvidiaLLM:
    """Cliente LLM simples para a API da NVIDIA."""

    def __init__(self):
        self.api_key = NVIDIA_API_KEY
        self.base_url = NVIDIA_BASE_URL.rstrip("/")
        self.model = NVIDIA_MODEL
        self.temperature = AGENT_TEMPERATURE

    def chat(self, messages: list[dict]) -> str:
        """Envia uma lista de mensagens e devolve a resposta do assistente."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }

        response = httpx.post(url, json=payload, headers=headers, timeout=120.0)
        response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]

    def simple_chat(self, prompt: str, system: str = "") -> str:
        """Método de conveniência: constrói a lista de mensagens e chama chat()."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages)
