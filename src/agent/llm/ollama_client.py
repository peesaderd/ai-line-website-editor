"""Ollama LLM Client for AI Agent"""

import json
import httpx
from typing import Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential
from src.config import get_settings


class OllamaClient:
    """Client for interacting with Ollama self-hosted LLM"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        fallback_model: Optional[str] = None,
        timeout: int = 120
    ):
        settings = get_settings()
        self.base_url = base_url or settings.OLLAMA_HOST
        self.model = model or settings.OLLAMA_MODEL
        self.fallback_model = fallback_model or settings.OLLAMA_FALLBACK_MODEL
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)

    def _make_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make request to Ollama API"""
        try:
            response = self._client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise Exception(f"Ollama request failed: {str(e)}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        stream: bool = False,
        **kwargs
    ) -> str:
        """Generate text using Ollama"""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                **kwargs
            }
        }
        
        if system:
            payload["system"] = system

        try:
            result = self._make_request(payload)
            return result.get("response", "")
        except Exception as e:
            # Try fallback model
            if self.fallback_model:
                payload["model"] = self.fallback_model
                result = self._make_request(payload)
                return result.get("response", "")
            raise e

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat completion using Ollama"""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            **kwargs
        }
        
        try:
            response = self._client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            return result.get("message", {}).get("content", "")
        except Exception as e:
            if self.fallback_model:
                payload["model"] = self.fallback_model
                response = self._client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )
                response.raise_for_status()
                result = response.json()
                return result.get("message", {}).get("content", "")
            raise e

    def check_health(self) -> bool:
        """Check if Ollama is healthy"""
        try:
            response = self._client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False

    def list_models(self) -> List[str]:
        """List available models"""
        try:
            response = self._client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
            return []
        except Exception:
            return []