"""
OneBot 12 API module for the chatroom application.

This module provides OneBot 12 standard API endpoints for interacting with
the chatroom and external bots.
"""

from .api import OneBotAPI
from .models import (
    OneBotResponse,
    BotStatus,
    BotLoginInfo,
    UserInfo,
    GroupInfo,
    GroupMemberInfo,
    MessageSendResult,
)

__all__ = [
    "OneBotAPI",
    "OneBotResponse",
    "BotStatus",
    "BotLoginInfo",
    "UserInfo",
    "GroupInfo",
    "GroupMemberInfo",
    "MessageSendResult",
]