"""
OneBot 12 WebSocket server for chatroom integration.
Provides OneBot 12 compatible WebSocket interface for external ChatBot clients.
"""

import asyncio
import json
import logging
import ssl
from typing import Dict, Optional, Callable, Set, List
from datetime import datetime
import websockets
from websockets.server import WebSocketServerProtocol

from utils.api_keys import APIKeyManager, BotConfig
from utils.onebot_mapper import OneBotMessageMapper, OneBotMessage

logger = logging.getLogger(__name__)


class OneBotWebSocketServer:
    """OneBot 12 WebSocket server implementation."""
    
    def __init__(
        self,
        app_id: int,
        token: str,
        http_port: int = 8080,
        https_port: int = 8443,
        enable_http: bool = True,
        enable_https: bool = True,
        auth_required: bool = True,
        header_name: str = "X-OneBot-API-Key"
    ):
        self.app_id = app_id
        self.token = token
        self.http_port = http_port
        self.https_port = https_port
        self.enable_http = enable_http
        self.enable_https = enable_https
        self.auth_required = auth_required
        self.header_name = header_name
        
        self.api_manager = APIKeyManager()
        self.mapper = OneBotMessageMapper(app_id=app_id)
        self.clients: Dict[WebSocketServerProtocol, BotConfig] = {}
        self.message_handlers: Set[Callable] = set()
        self.broadcast_handlers: Set[Callable] = set()
        self.running = False
        self.server: Optional[WebSocketServerProtocol] = None
        
        # Register default token
        if token:
            try:
                self.api_manager.register_bot(
                    app_id=app_id,
                    token=token,
                    username="system",
                    nickname="System"
                )
            except ValueError:
                pass  # Already exists
    
    def on_message(self, handler: Callable):
        """Register a message handler."""
        self.message_handlers.add(handler)
        return handler
    
    def on_broadcast(self, handler: Callable):
        """Register a broadcast handler."""
        self.broadcast_handlers.add(handler)
        return handler
    
    async def start(self):
        """Start the WebSocket server."""
        self.running = True
        
        # Start HTTP server if enabled
        if self.enable_http:
            asyncio.create_task(self._start_http_server())
            logger.info(f"OneBot HTTP server starting on port {self.http_port}")
        
        # Start HTTPS server if enabled
        if self.enable_https:
            asyncio.create_task(self._start_https_server())
            logger.info(f"OneBot HTTPS server starting on port {self.https_port}")
        
        # Send login notice
        await self._send_login_notice()
        
        logger.info("OneBot WebSocket server started")
    
    async def stop(self):
        """Stop the WebSocket server."""
        self.running = False
        
        # Close all client connections
        for client in list(self.clients.keys()):
            await client.close(1001, "Server shutting down")
        
        logger.info("OneBot WebSocket server stopped")
    
    async def _start_http_server(self):
        """Start HTTP WebSocket server."""
        try:
            async with websockets.serve(
                self._handle_client,
                "0.0.0.0",
                self.http_port,
                ping_interval=20,
                ping_timeout=20
            ) as server:
                logger.info(f"OneBot HTTP server running on port {self.http_port}")
                self.server = server
                while self.running:
                    await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"HTTP server error: {e}")
    
    async def _start_https_server(self):
        """Start HTTPS WebSocket server."""
        try:
            # Load SSL certificate
            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ssl_context.load_cert_chain(
                certfile="cert.pem",
                keyfile="key.pem"
            )
            
            async with websockets.serve(
                self._handle_client,
                "0.0.0.0",
                self.https_port,
                ssl=ssl_context,
                ping_interval=20,
                ping_timeout=20
            ) as server:
                logger.info(f"OneBot HTTPS server running on port {self.https_port}")
                self.server = server
                while self.running:
                    await asyncio.sleep(1)
        except FileNotFoundError:
            logger.warning("SSL certificates not found, HTTPS server not started")
        except Exception as e:
            logger.error(f"HTTPS server error: {e}")
    
    async def _handle_client(
        self,
        websocket: WebSocketServerProtocol,
        path: str
    ):
        """Handle client WebSocket connection."""
        # Get API key from headers
        api_key = None
        if self.auth_required:
            api_key = websocket.request_headers.get(self.header_name)
            if not api_key:
                await websocket.close(1008, "API key required")
                return
        
        # Validate API key
        bot_config = None
        if api_key:
            bot_config = self.api_manager.validate_token(api_key)
            if not bot_config:
                await websocket.close(1008, "Invalid API key")
                return
        
        # Register client
        self.clients[websocket] = bot_config
        
        # Send login notice
        login_notice = {
            "time": int(datetime.now().timestamp()),
            "self_id": str(self.app_id),
            "notice_type": "login",
            "sub_type": "connect"
        }
        await websocket.send(json.dumps(login_notice))
        
        logger.info(f"Client connected: {bot_config.username if bot_config else 'anonymous'}")
        
        try:
            async for message in websocket:
                await self._handle_message(websocket, message, bot_config)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            # Remove client
            if websocket in self.clients:
                del self.clients[websocket]
            logger.info(f"Client disconnected: {bot_config.username if bot_config else 'anonymous'}")
    
    async def _handle_message(
        self,
        websocket: WebSocketServerProtocol,
        message: str,
        bot_config: Optional[BotConfig]
    ):
        """Handle incoming WebSocket message."""
        try:
            data = json.loads(message)
            msg_type = data.get("post_type", "")
            
            if msg_type == "message":
                await self._handle_message_event(data, bot_config)
            elif msg_type == "request":
                await self._handle_request_event(data, bot_config)
            elif msg_type == "notice":
                await self._handle_notice_event(data, bot_config)
            elif msg_type == "meta_event":
                await self._handle_meta_event(data, bot_config)
            else:
                # Try to process as action
                await self._handle_action(data, websocket, bot_config)
            
            # Notify registered handlers
            for handler in self.message_handlers:
                try:
                    await handler(data, bot_config)
                except Exception as e:
                    logger.error(f"Message handler error: {e}")
        
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON received: {message}")
        except Exception as e:
            logger.error(f"Error handling message: {e}")
    
    async def _handle_message_event(
        self,
        data: Dict,
        bot_config: Optional[BotConfig]
    ):
        """Handle message event."""
        # Extract message details
        message = data.get("message", "")
        user_id = data.get("user_id", "")
        group_id = data.get("group_id")
        message_type = data.get("message_type", "private")
        
        # Convert to chatroom format
        username = self._user_id_to_username(user_id)
        
        # Send to chatroom
        await self._broadcast_to_chatroom({
            "username": username,
            "content": message,
            "message_type": message_type,
            "bot_app_id": bot_config.app_id if bot_config else None
        })
        
        logger.info(f"Received message from {username}: {message}")
    
    async def _handle_request_event(
        self,
        data: Dict,
        bot_config: Optional[BotConfig]
    ):
        """Handle request event (friend/group add)."""
        logger.info(f"Received request: {data}")
        
        # You can implement approval logic here
        # For now, we'll just log it
    
    async def _handle_notice_event(
        self,
        data: Dict,
        bot_config: Optional[BotConfig]
    ):
        """Handle notice event."""
        notice_type = data.get("notice_type", "")
        logger.info(f"Received notice: {notice_type}")
        
        # Map to chatroom events
        if notice_type == "group_upload":
            # File upload notice
            pass
        elif notice_type == "group_recall":
            # Message recall notice
            pass
    
    async def _handle_meta_event(
        self,
        data: Dict,
        bot_config: Optional[BotConfig]
    ):
        """Handle meta event (heartbeat)."""
        meta_type = data.get("meta_event_type", "")
        if meta_type == "heartbeat":
            logger.debug("Received heartbeat")
    
    async def _handle_action(
        self,
        data: Dict,
        websocket: WebSocketServerProtocol,
        bot_config: Optional[BotConfig]
    ):
        """Handle API action requests."""
        action = data.get("action", "")
        params = data.get("params", {})
        
        if action == "send_private_msg":
            await self._send_private_msg(action, params, websocket, bot_config)
        elif action == "send_group_msg":
            await self._send_group_msg(action, params, websocket, bot_config)
        elif action == "get_login_info":
            await self._send_response(websocket, action, self._get_login_info())
        elif action == "get_user_info":
            await self._send_response(websocket, action, self._get_user_info(params))
        elif action == "get_group_info":
            await self._send_response(websocket, action, self._get_group_info(params))
        elif action == "get_group_list":
            await self._send_response(websocket, action, self._get_group_list())
        else:
            await self._send_response(websocket, action, {
                "retcode": 0,
                "data": {},
                "message": "Action not implemented"
            })
    
    async def _send_private_msg(
        self,
        action: str,
        params: Dict,
        websocket: WebSocketServerProtocol,
        bot_config: Optional[BotConfig]
    ):
        """Send private message action."""
        user_id = str(params.get("user_id"))
        message = params.get("message", "")
        
        # Convert to chatroom format
        username = self._user_id_to_username(user_id)
        
        await self._broadcast_to_chatroom({
            "username": username,
            "content": message,
            "message_type": "private",
            "bot_app_id": bot_config.app_id if bot_config else None
        })
        
        await self._send_response(websocket, action, {
            "message_id": 1,
            "send_time": int(datetime.now().timestamp())
        })
    
    async def _send_group_msg(
        self,
        action: str,
        params: Dict,
        websocket: WebSocketServerProtocol,
        bot_config: Optional[BotConfig]
    ):
        """Send group message action."""
        group_id = params.get("group_id")
        message = params.get("message", "")
        
        # Send to all connected clients
        msg_data = {
            "message": message,
            "group_id": group_id
        }
        
        for client in self.clients:
            try:
                await client.send(json.dumps(msg_data))
            except Exception as e:
                logger.error(f"Error sending to client: {e}")
        
        await self._send_response(websocket, action, {
            "message_id": 1,
            "send_time": int(datetime.now().timestamp())
        })
    
    async def _send_response(
        self,
        websocket: WebSocketServerProtocol,
        action: str,
        data: Dict
    ):
        """Send API response."""
        response = {
            "status": "ok",
            "retcode": 0,
            "data": data,
            "echo": data.get("echo")
        }
        await websocket.send(json.dumps(response))
    
    def _get_login_info(self) -> Dict:
        """Get login info."""
        return {
            "user_id": str(self.app_id),
            "nickname": "System",
            "online": True
        }
    
    def _get_user_info(self, params: Dict) -> Dict:
        """Get user info."""
        user_id = str(params.get("user_id"))
        username = self._user_id_to_username(user_id)
        
        return {
            "user_id": user_id,
            "nickname": username,
            "sex": "unknown",
            "age": 0,
            "gender": "unknown"
        }
    
    def _get_group_info(self, params: Dict) -> Dict:
        """Get group info."""
        group_id = params.get("group_id")
        
        return {
            "group_id": group_id,
            "group_name": "Chatroom",
            "member_count": len(self.clients),
            "max_member_count": 1000
        }
    
    def _get_group_list(self) -> List[Dict]:
        """Get group list."""
        return [{
            "group_id": self.mapper.group_id,
            "group_name": "Chatroom",
            "member_count": len(self.clients)
        }]
    
    def _user_id_to_username(self, user_id: str) -> str:
        """Convert user ID to username."""
        return user_id.replace("user_", "")
    
    def _username_to_user_id(self, username: str) -> str:
        """Convert username to user ID."""
        return f"user_{username.replace(' ', '_').lower()}"
    
    async def _broadcast_to_chatroom(self, message_data: Dict):
        """Broadcast message to chatroom WebSocket."""
        # This will be connected to main.py's WebSocket endpoint
        # For now, we'll store it for later integration
        logger.info(f"Broadcasting to chatroom: {message_data}")
        
        # Notify broadcast handlers
        for handler in self.broadcast_handlers:
            try:
                await handler(message_data)
            except Exception as e:
                logger.error(f"Broadcast handler error: {e}")
    
    async def _send_login_notice(self):
        """Send login notice to all clients."""
        notice = {
            "time": int(datetime.now().timestamp()),
            "self_id": str(self.app_id),
            "notice_type": "login",
            "sub_type": "connect"
        }
        
        for client in self.clients:
            try:
                await client.send(json.dumps(notice))
            except Exception as e:
                logger.error(f"Error sending login notice: {e}")
    
    async def send_message_to_client(
        self,
        user_id: str,
        message: str
    ):
        """Send message to specific client."""
        # This would send a message from chatroom to a bot
        pass
    
    async def send_broadcast_to_clients(self, message: Dict):
        """Send broadcast message to all clients."""
        for client in self.clients:
            try:
                await client.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending broadcast: {e}")
