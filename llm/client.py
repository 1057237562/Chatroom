"""
LLM Client for OpenAI Compatible backend.

This module provides an async HTTP client for communicating with OpenAI
compatible language model backends.
"""

import httpx
from typing import Any, Optional


class LLMClient:
    """
    Async client for OpenAI compatible API endpoints.
    
    This client supports standard OpenAI chat completions API and can be
    used with any OpenAI compatible backend (e.g., vLLM, Ollama, LM Studio).
    """
    
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str = "default-model",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: str = "You are a helpful assistant.",
        timeout: float = 30.0
    ):
        """
        Initialize the LLM client.
        
        Args:
            base_url: Base URL of the OpenAI compatible API
            api_key: API key for authentication
            model: Default model to use
            temperature: Temperature for response generation
            max_tokens: Maximum tokens in response
            system_prompt: System prompt for the assistant
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self.timeout = timeout
        
        # Create HTTP client with headers
        self._client = httpx.AsyncClient(
            base_url=f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            timeout=timeout
        )
    
    async def chat_completions(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> dict[str, Any]:
        """
        Send a chat completion request to the LLM.
        
        Args:
            messages: List of message objects with 'role' and 'content' keys
            model: Model to use (overrides default)
            temperature: Temperature (overrides default)
            max_tokens: Max tokens (overrides default)
            stream: Whether to stream the response
            
        Returns:
            Response dictionary from the API
            
        Raises:
            httpx.HTTPError: If the request fails
        """
        request_data = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": stream
        }
        
        response = await self._client.post(
            "/chat/completions",
            json=request_data
        )
        
        response.raise_for_status()
        return response.json()
    
    async def generate_response(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        conversation_history: Optional[list[dict[str, str]]] = None
    ) -> str:
        """
        Generate a response to a user message.
        
        Args:
            user_message: The user's message
            system_prompt: System prompt (overrides default)
            conversation_history: Previous conversation messages
            
        Returns:
            The generated response
            
        Raises:
            httpx.HTTPError: If the request fails
            ValueError: If the response format is unexpected
        """
        # Build the message list
        messages: list[dict[str, str]] = []
        
        # Add system prompt
        messages.append({
            "role": "system",
            "content": system_prompt or self.system_prompt
        })
        
        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history)
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        # Get response
        response = await self.chat_completions(messages)
        
        # Extract the response content
        if "choices" not in response or len(response["choices"]) == 0:
            raise ValueError("No choices in response")
        
        choice = response["choices"][0]
        if "message" not in choice or "content" not in choice["message"]:
            raise ValueError("No content in response")
        
        return choice["message"]["content"]
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self) -> "LLMClient":
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.close()
    
    def __del__(self) -> None:
        """Destructor to ensure client is closed."""
        try:
            import asyncio
            if not self._client.is_closed:
                asyncio.get_event_loop().run_until_complete(self.close())
        except Exception:
            pass