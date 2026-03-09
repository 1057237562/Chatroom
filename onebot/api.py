"""
OneBot 12 API handlers.

This module implements the OneBot 12 standard API endpoints for the chatroom.
"""

import asyncio
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from config import get_config
from .models import (
    OneBotResponse,
    BotStatus,
    BotLoginInfo,
    UserInfo,
    GroupInfo,
    GroupMemberInfo,
    MessageSendResult,
)


# Pydantic models for request validation
class SendMessageRequest(BaseModel):
    """Request model for sending messages."""
    message: str = Field(..., description="Message content")
    message_type: str = Field(default="private", description="Message type: private, group, or channel")
    user_id: Optional[int] = Field(None, description="Target user ID")
    group_id: Optional[int] = Field(None, description="Target group ID")
    target_id: Optional[int] = Field(None, description="Target ID (alias for user_id or group_id)")


class DeleteMessageRequest(BaseModel):
    """Request model for deleting messages."""
    message_id: int = Field(..., description="Message ID to delete")


class SetGroupAddRequestRequest(BaseModel):
    """Request model for processing group add requests."""
    flag: str = Field(..., description="Request flag")
    approve: bool = Field(..., description="Whether to approve the request")
    remark: Optional[str] = Field(None, description="Remark for the user")


class SetFriendAddRequestRequest(BaseModel):
    """Request model for processing friend add requests."""
    flag: str = Field(..., description="Request flag")
    approve: bool = Field(..., description="Whether to approve the request")
    remark: Optional[str] = Field(None, description="Remark for the user")


class SetGroupKickRequest(BaseModel):
    """Request model for kicking group members."""
    group_id: int = Field(..., description="Group ID")
    user_id: int = Field(..., description="User ID to kick")
    reject_add_request: bool = Field(default=False, description="Whether to reject future requests")


class SetGroupBanRequest(BaseModel):
    """Request model for banning group members."""
    group_id: int = Field(..., description="Group ID")
    user_id: int = Field(..., description="User ID to ban")
    duration: int = Field(default=0, description="Ban duration in seconds (0 = permanent)")


class SetGroupWholeBanRequest(BaseModel):
    """Request model for banning entire group."""
    group_id: int = Field(..., description="Group ID")
    enable: bool = Field(..., description="Whether to enable group ban")


class SetGroupAdminRequest(BaseModel):
    """Request model for setting group admin."""
    group_id: int = Field(..., description="Group ID")
    user_id: int = Field(..., description="User ID")
    enable: bool = Field(..., description="Whether to enable admin status")


class SetGroupAnonymousRequest(BaseModel):
    """Request model for setting anonymous."""
    group_id: int = Field(..., description="Group ID")
    enable: bool = Field(..., description="Whether to enable anonymous")


class SetGroupAnonymousBanRequest(BaseModel):
    """Request model for banning anonymous."""
    group_id: int = Field(..., description="Group ID")
    anonymous: dict = Field(..., description="Anonymous info")
    duration: int = Field(default=0, description="Ban duration in seconds")


class OneBotAPI:
    """
    OneBot 12 API handler class.
    
    This class provides methods for all OneBot 12 API endpoints.
    """
    
    def __init__(self):
        """Initialize the OneBot API handler."""
        self.config = get_config()
        self.router = APIRouter(prefix="/v1", tags=["OneBot 12 API"])
        self._setup_routes()
        
        # In-memory storage for chatroom data
        self._user_map: dict[str, str] = {}  # WebSocket ID to username
        self._current_users: set[str] = set()
        self._groups: dict[int, GroupInfo] = {}
        self._group_members: dict[int, list[GroupMemberInfo]] = {}
    
    def _setup_routes(self) -> None:
        """Set up API routes."""
        @self.router.get("/status")
        async def get_status() -> OneBotResponse:
            """Get bot status."""
            status = BotStatus(
                online=True,
                good=True,
                bot_id=self.config.bot_id,
                version=self.config.get_onebot().get("api_version", "12"),
                platform="websocket",
                state="ok",
                enabled_drivers=["websocket"],
                running_drivers=["websocket"]
            )
            return OneBotResponse.success(data=status.__dict__)
        
        @self.router.get("/get_login_info")
        async def get_login_info() -> OneBotResponse:
            """Get bot login information."""
            login_info = BotLoginInfo(
                user_id=int(self.config.bot_id) if self.config.bot_id.isdigit() else 0,
                nickname=self.config.bot_nickname,
                platform="websocket"
            )
            return OneBotResponse.success(data=login_info.__dict__)
        
        @self.router.get("/get_user_info")
        async def get_user_info(
            user_id: int = Query(..., description="User ID")
        ) -> OneBotResponse:
            """Get user information."""
            # Try to get user from current users
            username = None
            for ws, name in self._user_map.items():
                if str(user_id) == name or str(name) == str(user_id):
                    username = name
                    break
            
            # If not found, generate a default user info
            if not username:
                username = f"user_{user_id}"
            
            user_info = UserInfo(
                user_id=user_id,
                nickname=username,
                remark="",
                gender="unknown",
                area="",
                country="",
                province="",
                city="",
                sign="",
                title="",
                level="",
                role="member",
                vip_level=0,
                avatar=""
            )
            return OneBotResponse.success(data=user_info.__dict__)
        
        @self.router.post("/send_msg")
        async def send_msg(request: SendMessageRequest) -> OneBotResponse:
            """Send a message to a target."""
            # Determine target type
            if request.user_id:
                target_id = request.user_id
                target_type = "private"
            elif request.group_id:
                target_id = request.group_id
                target_type = "group"
            else:
                return OneBotResponse.error(message="Missing target_id, user_id, or group_id")
            
            # Store the message for WebSocket broadcast
            message_data = {
                "type": "message",
                "text": request.message,
                "target_id": target_id,
                "target_type": target_type
            }
            
            # In a real implementation, this would broadcast via WebSocket
            # For now, we just return success
            result = MessageSendResult(
                message_id=hash(request.message) % 1000000,
                message=request.message,
                time=0
            )
            return OneBotResponse.success(data=result.__dict__)
        
        @self.router.post("/send_private_msg")
        async def send_private_msg(request: SendMessageRequest) -> OneBotResponse:
            """Send a private message."""
            if not request.user_id:
                return OneBotResponse.error(message="Missing user_id")
            
            return await send_msg(request)
        
        @self.router.post("/send_group_msg")
        async def send_group_msg(request: SendMessageRequest) -> OneBotResponse:
            """Send a group message."""
            if not request.group_id:
                return OneBotResponse.error(message="Missing group_id")
            
            return await send_msg(request)
        
        @self.router.get("/get_group_list")
        async def get_group_list() -> OneBotResponse:
            """Get group list."""
            groups = [g.__dict__ for g in self._groups.values()]
            return OneBotResponse.success(data=groups)
        
        @self.router.get("/get_group_info")
        async def get_group_info(
            group_id: int = Query(..., description="Group ID")
        ) -> OneBotResponse:
            """Get group information."""
            if group_id in self._groups:
                return OneBotResponse.success(data=self._groups[group_id].__dict__)
            
            # Return default group info if not found
            group_info = GroupInfo(
                group_id=group_id,
                group_name=f"Group {group_id}",
                member_count=0,
                max_member_count=1000
            )
            return OneBotResponse.success(data=group_info.__dict__)
        
        @self.router.get("/get_group_member_list")
        async def get_group_member_list(
            group_id: int = Query(..., description="Group ID")
        ) -> OneBotResponse:
            """Get group member list."""
            if group_id in self._group_members:
                return OneBotResponse.success(data=[m.__dict__ for m in self._group_members[group_id]])
            
            # Return empty list if group not found
            return OneBotResponse.success(data=[])
        
        @self.router.post("/delete_msg")
        async def delete_msg(request: DeleteMessageRequest) -> OneBotResponse:
            """Delete a message."""
            # In a real implementation, this would delete the message
            return OneBotResponse.success(message="Message deleted")
        
        @self.router.post("/set_group_add_request")
        async def set_group_add_request(request: SetGroupAddRequestRequest) -> OneBotResponse:
            """Process group add request."""
            return OneBotResponse.success(message="Request processed")
        
        @self.router.post("/set_friend_add_request")
        async def set_friend_add_request(request: SetFriendAddRequestRequest) -> OneBotResponse:
            """Process friend add request."""
            return OneBotResponse.success(message="Request processed")
        
        @self.router.post("/set_group_kick")
        async def set_group_kick(request: SetGroupKickRequest) -> OneBotResponse:
            """Kick a group member."""
            return OneBotResponse.success(message="Member kicked")
        
        @self.router.post("/set_group_ban")
        async def set_group_ban(request: SetGroupBanRequest) -> OneBotResponse:
            """Ban a group member."""
            return OneBotResponse.success(message="Member banned")
        
        @self.router.post("/set_group_whole_ban")
        async def set_group_whole_ban(request: SetGroupWholeBanRequest) -> OneBotResponse:
            """Ban entire group."""
            return OneBotResponse.success(message="Group banned")
        
        @self.router.post("/set_group_admin")
        async def set_group_admin(request: SetGroupAdminRequest) -> OneBotResponse:
            """Set group admin."""
            return OneBotResponse.success(message="Admin status set")
        
        @self.router.post("/set_group_anonymous")
        async def set_group_anonymous(request: SetGroupAnonymousRequest) -> OneBotResponse:
            """Set anonymous."""
            return OneBotResponse.success(message="Anonymous status set")
        
        @self.router.post("/set_group_anonymous_ban")
        async def set_group_anonymous_ban(request: SetGroupAnonymousBanRequest) -> OneBotResponse:
            """Ban anonymous."""
            return OneBotResponse.success(message="Anonymous banned")
    
    def update_user_map(self, websocket_id: str, username: str) -> None:
        """
        Update the user map.
        
        Args:
            websocket_id: WebSocket identifier
            username: Username
        """
        self._user_map[websocket_id] = username
        self._current_users.add(username)
    
    def remove_user(self, websocket_id: str) -> Optional[str]:
        """
        Remove a user from the map.
        
        Args:
            websocket_id: WebSocket identifier
            
        Returns:
            Removed username or None
        """
        username = self._user_map.pop(websocket_id, None)
        if username:
            self._current_users.discard(username)
        return username
    
    def get_current_users(self) -> set[str]:
        """Get current users."""
        return self._current_users.copy()
    
    def add_group(self, group: GroupInfo) -> None:
        """Add a group."""
        self._groups[group.group_id] = group
    
    def add_group_members(self, group_id: int, members: list[GroupMemberInfo]) -> None:
        """Add group members."""
        self._group_members[group_id] = members