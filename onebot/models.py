"""
OneBot 12 data models.

This module defines the data structures used for OneBot 12 API responses.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class OneBotResponse:
    """
    Standard OneBot 12 response format.
    
    Attributes:
        code: Response code (0 for success, non-zero for error)
        data: Response data payload
        retcode: Return code (same as code)
        status: Response status ("ok" or "failed")
        message: Human-readable message
    """
    code: int = 0
    data: Optional[Any] = None
    retcode: int = 0
    status: str = "ok"
    message: str = "ok"
    
    @classmethod
    def success(cls, data: Any = None, message: str = "ok") -> "OneBotResponse":
        """Create a success response."""
        return cls(code=0, data=data, retcode=0, status="ok", message=message)
    
    @classmethod
    def error(cls, message: str = "error", code: int = 1) -> "OneBotResponse":
        """Create an error response."""
        return cls(code=code, data=None, retcode=code, status="failed", message=message)


@dataclass
class BotStatus:
    """Bot status information."""
    online: bool = True
    good: bool = True
    bot_id: str = ""
    version: str = "1.0.0"
    platform: str = "websocket"
    state: str = "ok"
    last_error: Optional[str] = None
    enabled_drivers: list[str] = field(default_factory=list)
    running_drivers: list[str] = field(default_factory=list)


@dataclass
class BotLoginInfo:
    """Bot login information."""
    user_id: int = 0
    nickname: str = ""
    platform: str = "websocket"


@dataclass
class UserInfo:
    """User information."""
    user_id: int = 0
    nickname: str = ""
    remark: str = ""
    gender: str = "unknown"
    age: Optional[int] = None
    area: str = ""
    country: str = ""
    province: str = ""
    city: str = ""
    sign: str = ""
    title: str = ""
    level: str = ""
    role: str = "member"
    vip_level: int = 0
    avatar: str = ""


@dataclass
class GroupInfo:
    """Group information."""
    group_id: int = 0
    group_name: str = ""
    group_memo: str = ""
    group_creator: int = 0
    group_level: int = 0
    group_flag: str = ""
    group_flag_ext: str = ""
    member_count: int = 0
    max_member_count: int = 0
    allow_member_invite: bool = False
    only_admins_invite: bool = False
    only_admins_chat: bool = False
    require_admin_invite: bool = False
    group_title: str = ""
    group_title_owner: int = 0
    group_title_time: int = 0
    group_anonymous: bool = False
    group_envelope_emoticons: bool = False
    group_conflict: bool = False


@dataclass
class GroupMemberInfo:
    """Group member information."""
    group_id: int = 0
    user_id: int = 0
    nickname: str = ""
    card: str = ""
    sex: str = "unknown"
    age: int = 0
    area: str = ""
    join_time: int = 0
    last_sent_time: int = 0
    role: str = "member"
    title: str = ""
    title_expire_time: int = 0
    unfriendly: bool = False
    card_changeable: bool = False
    level: str = ""
    group_kicked: bool = False
    group_ban_expire_time: int = 0
    shut_up_time: int = 0
    shut_up_expire_time: int = 0
    avatar: str = ""


@dataclass
class MessageSendResult:
    """Message send result."""
    message_id: int = 0
    message: str = ""
    time: int = 0