"""
Example ChatBot client for OneBot 12 integration.
This script demonstrates how to connect to the chatroom via OneBot protocol.
"""

import asyncio
import websockets
import json
import time
import sys


class ChatBotClient:
    """Simple ChatBot client for OneBot 12 chatroom."""
    
    def __init__(self, ws_url: str, token: str, bot_name: str = "DemoBot"):
        self.ws_url = ws_url
        self.token = token
        self.bot_name = bot_name
        self.app_id = 20001
        self.ws = None
        self.connected = False
        self.reconnect_delay = 5
    
    async def connect(self):
        """Connect to the chatroom WebSocket."""
        headers = {"X-OneBot-API-Key": self.token}
        
        try:
            self.ws = await websockets.connect(self.ws_url, extra_headers=headers)
            self.connected = True
            print(f"[{self.bot_name}] Connected to chatroom")
            
            # Handle messages
            async for message in self.ws:
                await self.handle_message(message)
                
        except websockets.exceptions.ConnectionClosed:
            print(f"[{self.bot_name}] Connection closed")
            await self.reconnect()
        except Exception as e:
            print(f"[{self.bot_name}] Connection error: {e}")
            await self.reconnect()
    
    async def reconnect(self):
        """Reconnect with delay."""
        print(f"[{self.bot_name}] Reconnecting in {self.reconnect_delay}s...")
        await asyncio.sleep(self.reconnect_delay)
        await self.connect()
    
    async def handle_message(self, message: str):
        """Process incoming message."""
        try:
            data = json.loads(message)
            post_type = data.get("post_type", "")
            
            if post_type == "message":
                await self.on_chatroom_message(data)
            elif post_type == "notice":
                await self.on_notice(data)
            elif post_type == "meta_event":
                if data.get("meta_event_type") == "heartbeat":
                    print(f"[{self.bot_name}] Heartbeat received")
            
        except json.JSONDecodeError:
            print(f"[{self.bot_name}] Invalid JSON: {message}")
        except Exception as e:
            print(f"[{self.bot_name}] Error handling message: {e}")
    
    async def on_chatroom_message(self, data: dict):
        """Handle message from chatroom."""
        message = data.get("message", "")
        user_id = data.get("user_id", "")
        message_type = data.get("message_type", "group")
        group_id = data.get("group_id")
        time_unix = data.get("time", 0)
        
        print(f"[{self.bot_name}] Received message: {message}")
        
        # Simple response logic
        if "hello" in message.lower() or "hi" in message.lower():
            await self.send_message(
                group_id=group_id,
                message="Hello! I'm your chatbot assistant. How can I help?",
                message_type=message_type
            )
        elif "time" in message.lower():
            current_time = time.strftime("%H:%M:%S")
            await self.send_message(
                group_id=group_id,
                message=f"Current time: {current_time}",
                message_type=message_type
            )
        elif "help" in message.lower():
            await self.send_message(
                group_id=group_id,
                message="I can tell you the time, answer greetings, or help with basic questions.",
                message_type=message_type
            )
    
    async def on_notice(self, data: dict):
        """Handle notice event."""
        notice_type = data.get("notice_type", "")
        print(f"[{self.bot_name}] Notice: {notice_type}")
    
    async def send_message(
        self,
        group_id: int,
        message: str,
        message_type: str = "group"
    ):
        """Send message to chatroom."""
        if not self.connected:
            print(f"[{self.bot_name}] Not connected, cannot send message")
            return
        
        onebot_msg = {
            "post_type": "message",
            "message_type": message_type,
            "sub_type": "group" if message_type == "group" else "friend",
            "user_id": f"user_{self.app_id}",
            "group_id": group_id,
            "message": message,
            "time": int(time.time())
        }
        
        try:
            await self.ws.send(json.dumps(onebot_msg))
            print(f"[{self.bot_name}] Sent message: {message}")
        except Exception as e:
            print(f"[{self.bot_name}] Error sending message: {e}")
    
    async def send_command(self, group_id: int, command: str):
        """Send a command to chatroom."""
        await self.send_message(
            group_id=group_id,
            message=f"/{command}",
            message_type="group"
        )


async def main():
    """Main entry point."""
    # Configuration
    WS_URL = "ws://localhost:8080"  # Change to wss:// for HTTPS
    TOKEN = "your_onebot_token_here"  # Set your token
    BOT_NAME = "DemoBot"
    
    # Create and start bot
    bot = ChatBotClient(WS_URL, TOKEN, BOT_NAME)
    
    try:
        await bot.connect()
    except KeyboardInterrupt:
        print(f"\n[{BOT_NAME}] Stopped by user")
    except Exception as e:
        print(f"[{BOT_NAME}] Fatal error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
