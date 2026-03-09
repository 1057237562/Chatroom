"""
API key management for OneBot 12 integration.
Handles registration and authentication of external ChatBot clients.
"""

import json
import os
from typing import Dict, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class BotConfig:
    """Configuration for a registered bot."""
    app_id: int
    token: str
    username: str
    nickname: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_active: Optional[datetime] = None
    is_enabled: bool = True
    permissions: List[str] = field(default_factory=lambda: ["send_message", "read_messages"])
    metadata: Dict[str, any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "app_id": self.app_id,
            "token": self.token,
            "username": self.username,
            "nickname": self.nickname,
            "created_at": self.created_at.isoformat(),
            "last_active": self.last_active.isoformat() if self.last_active else None,
            "is_enabled": self.is_enabled,
            "permissions": self.permissions,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "BotConfig":
        created_at = data.get("created_at")
        last_active = data.get("last_active")
        return cls(
            app_id=data["app_id"],
            token=data["token"],
            username=data["username"],
            nickname=data.get("nickname"),
            created_at=datetime.fromisoformat(created_at) if created_at else datetime.now(),
            last_active=datetime.fromisoformat(last_active) if last_active else None,
            is_enabled=data.get("is_enabled", True),
            permissions=data.get("permissions", ["send_message", "read_messages"]),
            metadata=data.get("metadata", {})
        )


class APIKeyManager:
    """Manages API keys and bot registrations."""
    
    def __init__(self, config_path: str = "bot_configs.json"):
        self.config_path = config_path
        self.bots: Dict[int, BotConfig] = {}
        self.tokens: Dict[str, int] = {}  # token -> app_id mapping
        self._load_configs()
    
    def _load_configs(self):
        """Load bot configurations from file."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    data = json.load(f)
                    for bot_data in data.get("bots", []):
                        bot = BotConfig.from_dict(bot_data)
                        self.bots[bot.app_id] = bot
                        self.tokens[bot.token] = bot.app_id
            except Exception as e:
                print(f"Error loading bot configs: {e}")
    
    def _save_configs(self):
        """Save bot configurations to file."""
        data = {
            "bots": [bot.to_dict() for bot in self.bots.values()],
            "updated_at": datetime.now().isoformat()
        }
        os.makedirs(os.path.dirname(self.config_path) or '.', exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def register_bot(
        self,
        app_id: int,
        token: str,
        username: str,
        nickname: Optional[str] = None,
        permissions: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> BotConfig:
        """
        Register a new bot.
        
        Args:
            app_id: Unique app ID for the bot
            token: API token for authentication
            username: Username for the bot
            nickname: Optional display name
            permissions: List of permissions
            metadata: Additional metadata
            
        Returns:
            BotConfig instance
        """
        # Check if app_id already exists
        if app_id in self.bots:
            raise ValueError(f"App ID {app_id} already registered")
        
        # Check if token is duplicate
        if token in self.tokens:
            raise ValueError(f"Token already in use")
        
        bot = BotConfig(
            app_id=app_id,
            token=token,
            username=username,
            nickname=nickname or username,
            permissions=permissions or ["send_message", "read_messages"],
            metadata=metadata or {}
        )
        
        self.bots[app_id] = bot
        self.tokens[token] = app_id
        self._save_configs()
        
        return bot
    
    def unregister_bot(self, app_id: int) -> bool:
        """
        Remove a registered bot.
        
        Args:
            app_id: App ID of bot to remove
            
        Returns:
            True if bot was removed, False if not found
        """
        if app_id not in self.bots:
            return False
        
        bot = self.bots[app_id]
        del self.tokens[bot.token]
        del self.bots[app_id]
        self._save_configs()
        
        return True
    
    def validate_token(self, token: str) -> Optional[BotConfig]:
        """
        Validate API token.
        
        Args:
            token: Token to validate
            
        Returns:
            BotConfig if valid, None otherwise
        """
        app_id = self.tokens.get(token)
        if app_id and app_id in self.bots:
            bot = self.bots[app_id]
            if bot.is_enabled:
                bot.last_active = datetime.now()
                self._save_configs()
                return bot
        return None
    
    def get_bot(self, app_id: int) -> Optional[BotConfig]:
        """Get bot by app_id."""
        return self.bots.get(app_id)
    
    def get_bot_by_token(self, token: str) -> Optional[BotConfig]:
        """Get bot by token."""
        app_id = self.tokens.get(token)
        return self.bots.get(app_id) if app_id else None
    
    def list_bots(self) -> List[BotConfig]:
        """List all registered bots."""
        return list(self.bots.values())
    
    def enable_bot(self, app_id: int) -> bool:
        """Enable a bot."""
        if app_id in self.bots:
            self.bots[app_id].is_enabled = True
            self._save_configs()
            return True
        return False
    
    def disable_bot(self, app_id: int) -> bool:
        """Disable a bot."""
        if app_id in self.bots:
            self.bots[app_id].is_enabled = False
            self._save_configs()
            return True
        return False
    
    def update_bot_metadata(
        self,
        app_id: int,
        metadata: Dict
    ) -> bool:
        """Update bot metadata."""
        if app_id in self.bots:
            self.bots[app_id].metadata.update(metadata)
            self._save_configs()
            return True
        return False
    
    def check_permission(self, app_id: int, permission: str) -> bool:
        """Check if bot has specific permission."""
        bot = self.bots.get(app_id)
        if bot:
            return permission in bot.permissions
        return False
