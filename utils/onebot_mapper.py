"""
OneBot 12 message mapper for chatroom integration.
Converts internal chatroom messages to OneBot 12 format and vice versa.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class OneBotUser:
    """OneBot 12 user representation."""
    user_id: str
    username: str
    nickname: Optional[str] = None
    sex: Optional[str] = None
    age: Optional[int] = None
    area: Optional[str] = None
    country: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    group_id: Optional[int] = None
    role: Optional[str] = None
    title: Optional[str] = None
    level: Optional[str] = None
    last_active_time: Optional[int] = None
    online: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "nickname": self.nickname or self.username,
            "sex": self.sex,
            "age": self.age,
            "area": self.area,
            "country": self.country,
            "province": self.province,
            "city": self.city,
            "group_id": self.group_id,
            "role": self.role,
            "title": self.title,
            "level": self.level,
            "last_active_time": self.last_active_time,
            "online": self.online
        }


@dataclass
class OneBotMessage:
    """OneBot 12 message representation."""
    message_id: str
    time: int
    message_type: str  # private, group
    sub_type: str  # friend, group, etc
    user_id: str
    group_id: Optional[int] = None
    message: Optional[str] = None
    message_seq: Optional[int] = None
    message_id_field: Optional[int] = None
    _forward: Optional[bool] = False
    raw_message: Optional[str] = None
    font: Optional[int] = None
    sender: Optional[Dict[str, Any]] = None
    target: Optional[Dict[str, Any]] = None
    anonymous: Optional[Dict[str, Any]] = None
    at_sender_id: Optional[str] = None
    to_id: Optional[str] = None
    comment: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "time": self.time,
            "message_type": self.message_type,
            "sub_type": self.sub_type,
            "user_id": self.user_id,
            "group_id": self.group_id,
            "message": self.message,
            "message_seq": self.message_seq,
            "message_id_field": self.message_id_field,
            "forward": self._forward,
            "raw_message": self.raw_message,
            "font": self.font,
            "sender": self.sender,
            "target": self.target,
            "anonymous": self.anonymous,
            "at_sender_id": self.at_sender_id,
            "to_id": self.to_id,
            "comment": self.comment
        }


@dataclass
class OneBotNotice:
    """OneBot 12 notice event representation."""
    notice_type: str  # group_upload, group_recall, etc
    sub_type: str
    user_id: str
    group_id: Optional[int] = None
    message_id: Optional[int] = None
    message_seq: Optional[int] = None
    file: Optional[Dict[str, Any]] = None
    operator_id: Optional[str] = None
    old_level: Optional[str] = None
    new_level: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "notice_type": self.notice_type,
            "sub_type": self.sub_type,
            "user_id": self.user_id,
            "group_id": self.group_id,
            "message_id": self.message_id,
            "message_seq": self.message_seq,
            "file": self.file,
            "operator_id": self.operator_id,
            "old_level": self.old_level,
            "new_level": self.new_level
        }


@dataclass
class OneBotRequest:
    """OneBot 12 request event representation."""
    request_type: str  # friend, group
    user_id: str
    sub_type: str
    comment: str
    group_id: Optional[int] = None
    message_id: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_type": self.request_type,
            "user_id": self.user_id,
            "sub_type": self.sub_type,
            "comment": self.comment,
            "group_id": self.group_id,
            "message_id": self.message_id
        }


@dataclass
class OneBotMetaEvent:
    """OneBot 12 meta event representation."""
    meta_event_type: str  # heartbeat, liveness_check
    self_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "meta_event_type": self.meta_event_type,
            "self_id": self.self_id
        }


class OneBotMessageMapper:
    """Map between chatroom messages and OneBot 12 format."""
    
    def __init__(self, app_id: int, agent_username: str = "AI"):
        self.app_id = app_id
        self.agent_username = agent_username
        self.message_counter = 0
        self.user_cache: Dict[str, OneBotUser] = {}
        self.group_id = 10001
    
    def chatroom_to_onebot_message(
        self,
        username: str,
        content: str,
        timestamp: str,
        is_private: bool = False,
        target_user: Optional[str] = None
    ) -> OneBotMessage:
        """
        Convert chatroom message to OneBot 12 format.
        
        Args:
            username: Sender's username
            content: Message content
            timestamp: ISO timestamp string
            is_private: Whether this is a private message
            target_user: Target user for private messages
            
        Returns:
            OneBotMessage instance
        """
        self.message_counter += 1
        
        # Parse timestamp
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        time_unix = int(dt.timestamp())
        
        # Map username to user ID
        user_id = self._get_or_create_user_id(username)
        
        # Create message
        msg_type = "private" if is_private else "group"
        sub_type = "friend" if is_private else "group"
        
        sender = {
            "user_id": user_id,
            "nickname": username,
            "sex": "unknown",
            "age": 0
        }
        
        if is_private and target_user:
            target_id = self._get_or_create_user_id(target_user)
            target = {
                "user_id": target_id,
                "nickname": target_user
            }
        else:
            target = None
        
        return OneBotMessage(
            message_id=f"msg_{self.message_counter}",
            time=time_unix,
            message_type=msg_type,
            sub_type=sub_type,
            user_id=user_id,
            group_id=self.group_id,
            message=content,
            message_seq=self.message_counter,
            sender=sender,
            target=target
        )
    
    def onebot_to_chatroom_message(
        self,
        onebot_msg: OneBotMessage,
        bot_app_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Convert OneBot 12 message to chatroom format.
        
        Args:
            onebot_msg: OneBotMessage instance
            bot_app_id: App ID of the bot sending the message
            
        Returns:
            Dict with username and content
        """
        # Determine if message is from a bot or human user
        if bot_app_id:
            # Message from registered bot
            username = f"Bot_{bot_app_id}"
        else:
            # Message from regular user
            user_id = onebot_msg.user_id
            username = user_id.replace("user_", "")
        
        return {
            "username": username,
            "content": onebot_msg.message or "",
            "message_type": onebot_msg.message_type,
            "timestamp": datetime.fromtimestamp(onebot_msg.time).isoformat()
        }
    
    def chatroom_to_onebot_notice(
        self,
        username: str,
        notice_type: str,
        sub_type: str
    ) -> OneBotNotice:
        """
        Convert chatroom event to OneBot 12 notice.
        
        Args:
            username: Related username
            notice_type: Type of notice (join, leave, etc)
            sub_type: Sub-type of notice
            
        Returns:
            OneBotNotice instance
        """
        user_id = self._get_or_create_user_id(username)
        
        return OneBotNotice(
            notice_type=notice_type,
            sub_type=sub_type,
            user_id=user_id,
            group_id=self.group_id
        )
    
    def create_heartbeat(self) -> Dict[str, Any]:
        """Create heartbeat meta event."""
        return {
            "meta_event_type": "heartbeat",
            "self_id": str(self.app_id),
            "interval": 30
        }
    
    def create_login_notice(self) -> Dict[str, Any]:
        """Create login successful notice."""
        return {
            "time": int(datetime.now().timestamp()),
            "self_id": str(self.app_id),
            "notice_type": "login",
            "sub_type": "connect"
        }
    
    def _get_or_create_user_id(self, username: str) -> str:
        """Get or create user ID for username."""
        if username not in self.user_cache:
            user_id = f"user_{username.replace(' ', '_').lower()}"
            self.user_cache[username] = OneBotUser(
                user_id=user_id,
                username=username,
                nickname=username
            )
        return self.user_cache[username].user_id
    
    def get_user_info(self, username: str) -> Optional[OneBotUser]:
        """Get user info by username."""
        return self.user_cache.get(username)
    
    def get_all_users(self) -> list[OneBotUser]:
        """Get all cached users."""
        return list(self.user_cache.values())
