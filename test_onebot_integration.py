"""
Test suite for OneBot 12 API integration.
Tests WebSocket connections, message forwarding, and API endpoints.
"""

import pytest
import asyncio
import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.onebot_mapper import OneBotMessageMapper
from utils.api_keys import APIKeyManager, BotConfig
from utils.onebot_server import OneBotWebSocketServer


class TestOneBotMessageMapper:
    """Test OneBot message mapper functionality."""
    
    def setup_method(self):
        self.mapper = OneBotMessageMapper(app_id=10001)
    
    def test_chatroom_to_onebot_message(self):
        """Test converting chatroom message to OneBot format."""
        msg = self.mapper.chatroom_to_onebot_message(
            username="testuser",
            content="Hello world",
            timestamp="2026-03-09T12:00:00+00:00"
        )
        
        assert msg.message_type == "group"
        assert msg.sub_type == "group"
        assert msg.message == "Hello world"
        assert msg.user_id == "user_testuser"
        assert msg.sender["nickname"] == "testuser"
    
    def test_chatroom_to_onebot_private_message(self):
        """Test converting private message to OneBot format."""
        msg = self.mapper.chatroom_to_onebot_message(
            username="sender",
            content="Private message",
            timestamp="2026-03-09T12:00:00+00:00",
            is_private=True,
            target_user="receiver"
        )
        
        assert msg.message_type == "private"
        assert msg.sub_type == "friend"
        assert msg.target["user_id"] == "user_receiver"
    
    def test_onebot_to_chatroom_message(self):
        """Test converting OneBot message to chatroom format."""
        from utils.onebot_mapper import OneBotMessage
        
        onebot_msg = OneBotMessage(
            message_id="msg_1",
            time=1709985600,
            message_type="group",
            sub_type="group",
            user_id="user_testuser",
            message="Test message",
            sender={"user_id": "user_testuser", "nickname": "testuser"}
        )
        
        result = self.mapper.onebot_to_chatroom_message(onebot_msg)
        
        assert result["username"] == "testuser"
        assert result["content"] == "Test message"
    
    def test_create_heartbeat(self):
        """Test heartbeat event creation."""
        heartbeat = self.mapper.create_heartbeat()
        
        assert heartbeat["meta_event_type"] == "heartbeat"
        assert heartbeat["self_id"] == "10001"
        assert heartbeat["interval"] == 30


class TestAPIKeyManager:
    """Test API key management functionality."""
    
    def setup_method(self):
        self.manager = APIKeyManager(config_path="test_bot_configs.json")
    
    def teardown_method(self):
        # Clean up test file
        if os.path.exists("test_bot_configs.json"):
            os.remove("test_bot_configs.json")
    
    def test_register_bot(self):
        """Test bot registration."""
        bot = self.manager.register_bot(
            app_id=20001,
            token="test_token_123",
            username="test_bot",
            nickname="Test Bot"
        )
        
        assert bot.app_id == 20001
        assert bot.token == "test_token_123"
        assert bot.username == "test_bot"
        assert bot.nickname == "Test Bot"
        assert bot.is_enabled == True
    
    def test_validate_token(self):
        """Test token validation."""
        # Register a bot first
        self.manager.register_bot(
            app_id=20002,
            token="valid_token",
            username="validate_bot"
        )
        
        # Validate token
        bot = self.manager.validate_token("valid_token")
        
        assert bot is not None
        assert bot.app_id == 20002
        assert bot.username == "validate_bot"
    
    def test_invalid_token(self):
        """Test invalid token rejection."""
        bot = self.manager.validate_token("invalid_token")
        assert bot is None
    
    def test_disable_bot(self):
        """Test bot disabling."""
        self.manager.register_bot(
            app_id=20003,
            token="disable_token",
            username="disable_bot"
        )
        
        # Should validate before disable
        assert self.manager.validate_token("disable_token") is not None
        
        # Disable bot
        success = self.manager.disable_bot(20003)
        assert success == True
        
        # Should not validate after disable
        assert self.manager.validate_token("disable_token") is None
    
    def test_duplicate_app_id(self):
        """Test duplicate app ID rejection."""
        self.manager.register_bot(
            app_id=20004,
            token="token_1",
            username="bot_1"
        )
        
        with pytest.raises(ValueError):
            self.manager.register_bot(
                app_id=20004,
                token="token_2",
                username="bot_2"
            )
    
    def test_duplicate_token(self):
        """Test duplicate token rejection."""
        self.manager.register_bot(
            app_id=20005,
            token="dup_token",
            username="bot_1"
        )
        
        with pytest.raises(ValueError):
            self.manager.register_bot(
                app_id=20006,
                token="dup_token",
                username="bot_2"
            )
    
    def test_list_bots(self):
        """Test listing all bots."""
        self.manager.register_bot(app_id=30001, token="t1", username="b1")
        self.manager.register_bot(app_id=30002, token="t2", username="b2")
        self.manager.register_bot(app_id=30003, token="t3", username="b3")
        
        bots = self.manager.list_bots()
        
        assert len(bots) == 3
        app_ids = [bot.app_id for bot in bots]
        assert 30001 in app_ids
        assert 30002 in app_ids
        assert 30003 in app_ids


class TestOneBotServer:
    """Test OneBot server functionality."""
    
    def test_server_initialization(self):
        """Test server initialization."""
        server = OneBotWebSocketServer(
            app_id=40001,
            token="test_token",
            http_port=9001,
            https_port=9002
        )
        
        assert server.app_id == 40001
        assert server.token == "test_token"
        assert server.http_port == 9001
        assert server.https_port == 9002
        assert server.auth_required == True
        assert server.running == False
    
    def test_server_with_http_disabled(self):
        """Test server with HTTP disabled."""
        server = OneBotWebSocketServer(
            app_id=40002,
            token="test_token",
            http_port=9001,
            enable_http=False,
            enable_https=False
        )
        
        assert server.enable_http == False
        assert server.enable_https == False
    
    def test_message_handler_registration(self):
        """Test message handler registration."""
        server = OneBotWebSocketServer(app_id=40003, token="test")
        
        async def test_handler(data, bot_config):
            pass
        
        server.on_message(test_handler)
        
        assert test_handler in server.message_handlers
    
    def test_broadcast_handler_registration(self):
        """Test broadcast handler registration."""
        server = OneBotWebSocketServer(app_id=40003, token="test")
        
        async def test_broadcast(data):
            pass
        
        server.on_broadcast(test_broadcast)
        
        assert test_broadcast in server.broadcast_handlers


@pytest.fixture
def api_manager():
    """Create API manager for testing."""
    manager = APIKeyManager(config_path="test_configs.json")
    yield manager
    if os.path.exists("test_configs.json"):
        os.remove("test_configs.json")


class TestIntegration:
    """Integration tests for OneBot system."""
    
    def test_bot_registration_workflow(self, api_manager):
        """Test complete bot registration workflow."""
        # Register bot
        bot = api_manager.register_bot(
            app_id=50001,
            token="workflow_token",
            username="workflow_bot",
            nickname="Workflow Bot",
            permissions=["send_message", "read_messages", "manage_users"]
        )
        
        # Validate token
        validated = api_manager.validate_token("workflow_token")
        assert validated is not None
        assert validated.app_id == 50001
        
        # Check permissions
        assert api_manager.check_permission(50001, "send_message") == True
        assert api_manager.check_permission(50001, "manage_users") == True
        assert api_manager.check_permission(50001, "delete_messages") == False
        
        # Disable bot
        api_manager.disable_bot(50001)
        assert api_manager.validate_token("workflow_token") is None
        
        # Re-enable bot
        api_manager.enable_bot(50001)
        assert api_manager.validate_token("workflow_token") is not None
        
        # Update metadata
        api_manager.update_bot_metadata(50001, {"version": "1.0", "status": "active"})
        bot = api_manager.get_bot(50001)
        assert bot.metadata["version"] == "1.0"
        
        # Unregister bot
        success = api_manager.unregister_bot(50001)
        assert success == True
        assert api_manager.validate_token("workflow_token") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
