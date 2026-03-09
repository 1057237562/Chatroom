"""
Configuration loader for OneBot 12 Chatroom.

This module provides a configuration manager that loads settings from config.yaml
and supports environment variable overrides for sensitive values.
"""

import os
from pathlib import Path
from typing import Any, Optional

try:
    import yaml
except ImportError:
    yaml = None


class ConfigError(Exception):
    """Exception raised when configuration is invalid or missing."""
    pass


class ConfigManager:
    """
    Configuration manager that loads and manages application settings.
    
    Supports loading from YAML file and environment variable overrides.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the configuration manager.
        
        Args:
            config_path: Path to the configuration file. Defaults to 'config.yaml'
                        in the current working directory.
        """
        if config_path is None:
            config_path = "config.yaml"
        
        self._config_path = Path(config_path)
        self._config: dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        if not self._config_path.exists():
            raise ConfigError(f"Configuration file not found: {self._config_path}")
        
        if yaml is None:
            raise ConfigError("PyYAML is not installed. Install it with: pip install pyyaml")
        
        with open(self._config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f) or {}
        
        # Apply environment variable overrides
        self._apply_env_overrides()
    
    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to configuration."""
        # Server configuration
        if "SERVER_HOST" in os.environ:
            self._config.setdefault("server", {})["host"] = os.environ["SERVER_HOST"]
        if "SERVER_PORT" in os.environ:
            self._config.setdefault("server", {})["port"] = int(os.environ["SERVER_PORT"])
        if "SERVER_DEBUG" in os.environ:
            self._config.setdefault("server", {})["debug"] = os.environ["SERVER_DEBUG"].lower() in ("true", "1", "yes")
        
        # OneBot configuration
        if "ONEBOT_API_VERSION" in os.environ:
            self._config.setdefault("onebot", {})["api_version"] = os.environ["ONEBOT_API_VERSION"]
        if "ONEBOT_BOT_ID" in os.environ:
            self._config.setdefault("onebot", {})["bot_id"] = os.environ["ONEBOT_BOT_ID"]
        if "ONEBOT_BOT_NICKNAME" in os.environ:
            self._config.setdefault("onebot", {})["bot_nickname"] = os.environ["ONEBOT_BOT_NICKNAME"]
        if "ONEBOT_SECRET" in os.environ:
            self._config.setdefault("onebot", {})["secret"] = os.environ["ONEBOT_SECRET"]
        
        # LLM configuration
        if "LLM_BASE_URL" in os.environ:
            self._config.setdefault("llm", {})["base_url"] = os.environ["LLM_BASE_URL"]
        if "LLM_API_KEY" in os.environ:
            self._config.setdefault("llm", {})["api_key"] = os.environ["LLM_API_KEY"]
        if "LLM_MODEL" in os.environ:
            self._config.setdefault("llm", {})["model"] = os.environ["LLM_MODEL"]
        if "LLM_TEMPERATURE" in os.environ:
            self._config.setdefault("llm", {})["temperature"] = float(os.environ["LLM_TEMPERATURE"])
        if "LLM_MAX_TOKENS" in os.environ:
            self._config.setdefault("llm", {})["max_tokens"] = int(os.environ["LLM_MAX_TOKENS"])
        if "LLM_SYSTEM_PROMPT" in os.environ:
            self._config.setdefault("llm", {})["system_prompt"] = os.environ["LLM_SYSTEM_PROMPT"]
        
        # Chatroom configuration
        if "CHATROOM_MAX_USERS" in os.environ:
            self._config.setdefault("chatroom", {})["max_users"] = int(os.environ["CHATROOM_MAX_USERS"])
        if "CHATROOM_MESSAGE_HISTORY" in os.environ:
            self._config.setdefault("chatroom", {})["message_history"] = int(os.environ["CHATROOM_MESSAGE_HISTORY"])
        if "CHATROOM_IMAGE_UPLOAD_ENABLED" in os.environ:
            self._config.setdefault("chatroom", {})["image_upload_enabled"] = os.environ["CHATROOM_IMAGE_UPLOAD_ENABLED"].lower() in ("true", "1", "yes")
        if "CHATROOM_IMAGE_MAX_SIZE_MB" in os.environ:
            self._config.setdefault("chatroom", {})["image_max_size_mb"] = int(os.environ["CHATROOM_IMAGE_MAX_SIZE_MB"])
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value by key.
        
        Args:
            key: Configuration key (e.g., "server.host", "llm.api_key")
            default: Default value if key is not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_server(self) -> dict[str, Any]:
        """Get server configuration."""
        return self._config.get("server", {})
    
    def get_onebot(self) -> dict[str, Any]:
        """Get OneBot configuration."""
        return self._config.get("onebot", {})
    
    def get_llm(self) -> dict[str, Any]:
        """Get LLM configuration."""
        return self._config.get("llm", {})
    
    def get_chatroom(self) -> dict[str, Any]:
        """Get chatroom configuration."""
        return self._config.get("chatroom", {})
    
    @property
    def host(self) -> str:
        """Get server host."""
        return self.get("server.host", "0.0.0.0")
    
    @property
    def port(self) -> int:
        """Get server port."""
        return self.get("server.port", 8000)
    
    @property
    def debug(self) -> bool:
        """Get debug mode flag."""
        return self.get("server.debug", False)
    
    @property
    def bot_id(self) -> str:
        """Get bot ID."""
        return self.get("onebot.bot_id", "10001")
    
    @property
    def bot_nickname(self) -> str:
        """Get bot nickname."""
        return self.get("onebot.bot_nickname", "ChatBot")
    
    @property
    def api_secret(self) -> str:
        """Get API secret."""
        return self.get("onebot.secret", "")
    
    @property
    def llm_base_url(self) -> str:
        """Get LLM base URL."""
        return self.get("llm.base_url", "http://localhost:8080/v1")
    
    @property
    def llm_api_key(self) -> str:
        """Get LLM API key."""
        return self.get("llm.api_key", "")
    
    @property
    def llm_model(self) -> str:
        """Get LLM model name."""
        return self.get("llm.model", "default-model")
    
    @property
    def llm_temperature(self) -> float:
        """Get LLM temperature."""
        return self.get("llm.temperature", 0.7)
    
    @property
    def llm_max_tokens(self) -> int:
        """Get LLM max tokens."""
        return self.get("llm.max_tokens", 2048)
    
    @property
    def llm_system_prompt(self) -> str:
        """Get LLM system prompt."""
        return self.get("llm.system_prompt", "You are a helpful assistant in a chatroom.")
    
    @property
    def chatroom_max_users(self) -> int:
        """Get chatroom max users."""
        return self.get("chatroom.max_users", 100)
    
    @property
    def chatroom_message_history(self) -> int:
        """Get chatroom message history."""
        return self.get("chatroom.message_history", 50)
    
    @property
    def chatroom_image_upload_enabled(self) -> bool:
        """Get image upload enabled flag."""
        return self.get("chatroom.image_upload_enabled", True)
    
    @property
    def chatroom_image_max_size_mb(self) -> int:
        """Get image max size in MB."""
        return self.get("chatroom.image_max_size_mb", 5)
    
    def __repr__(self) -> str:
        return f"ConfigManager(config_path={self._config_path})"


# Global configuration instance
_config_instance: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """
    Get the global configuration instance.
    
    Returns:
        ConfigManager instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance


def reload_config() -> ConfigManager:
    """
    Reload the configuration from file.
    
    Returns:
        Updated ConfigManager instance
    """
    global _config_instance
    _config_instance = ConfigManager()
    return _config_instance