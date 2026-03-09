"""
LLM module for OpenAI Compatible backend integration.

This module provides the client for communicating with OpenAI compatible
language model backends.
"""

from .client import LLMClient

__all__ = ["LLMClient"]