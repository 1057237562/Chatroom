# OneBot 12 API Integration Guide

## Overview

This chatroom now supports OneBot 12 protocol, allowing external ChatBot clients to connect and interact with the chatroom. The implementation provides both WebSocket and HTTP API interfaces with authentication via API keys.

## Features

- ✅ Standard OneBot 12 WebSocket protocol
- ✅ API key authentication (`X-OneBot-API-Key` header)
- ✅ HTTP and HTTPS support
- ✅ Bidirectional messaging (chatroom ↔ bots)
- ✅ Bot registration and management via HTTP API
- ✅ Message forwarding to connected bots
- ✅ Original AI Agent functionality preserved

## Quick Start

### 1. Configuration

Edit `.env` file to configure OneBot settings:

```bash
# OneBot 12 Configuration
ONEBOT_APP_ID=10001
ONEBOT_TOKEN=your_secure_token_here
ONEBOT_HTTP_PORT=8080
ONEBOT_HTTPS_PORT=8443
ONEBOT_ENABLE_HTTP=true
ONEBOT_ENABLE_HTTPS=true
ONEBOT_HEARTBEAT_INTERVAL=30
```

### 2. Start the Chatroom

```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
python main.py
```

The OneBot server will automatically start with these endpoints:
- WebSocket (HTTP): `ws://localhost:8080`
- WebSocket (HTTPS): `wss://localhost:8443`
- HTTP API: `http://localhost:8080`
- HTTPS API: `https://localhost:8443`

### 3. Register Your Bot

Use the HTTP API to register your ChatBot:

```bash
curl -X POST http://localhost:8080/api/onebot/bots \
  -H "Content-Type: application/json" \
  -d '{
    "app_id": 20001,
    "token": "my_bot_token",
    "username": "my_bot",
    "nickname": "My Awesome Bot",
    "permissions": ["send_message", "read_messages"]
  }'
```

### 4. Connect via WebSocket

Connect to the WebSocket endpoint with your API key:

```python
import asyncio
import websockets
import json

async def connect_to_chatroom():
    uri = "ws://localhost:8080"
    headers = {"X-OneBot-API-Key": "my_bot_token"}
    
    async with websockets.connect(uri, extra_headers=headers) as ws:
        # Receive login notice
        async for message in ws:
            data = json.loads(message)
            print(f"Received: {data}")
            
            # Send heartbeat
            if data.get("meta_event_type") == "heartbeat":
                await ws.send(json.dumps({
                    "post_type": "meta_event",
                    "meta_event_type": "heartbeat",
                    "self_id": 20001
                }))

asyncio.run(connect_to_chatroom())
```

## API Endpoints

### Bot Management

#### List Registered Bots
```
GET /api/onebot/bots
```

Response:
```json
{
  "success": true,
  "bots": [
    {
      "app_id": 20001,
      "token": "my_bot_token",
      "username": "my_bot",
      "nickname": "My Awesome Bot",
      "is_enabled": true,
      "permissions": ["send_message", "read_messages"]
    }
  ],
  "count": 1
}
```

#### Register Bot
```
POST /api/onebot/bots
```

Request:
```json
{
  "app_id": 20001,
  "token": "my_bot_token",
  "username": "my_bot",
  "nickname": "My Bot",
  "permissions": ["send_message", "read_messages"],
  "metadata": {"version": "1.0"}
}
```

#### Unregister Bot
```
DELETE /api/onebot/bots/{app_id}
```

### OneBot 12 WebSocket Events

#### Message Event (from bot to chatroom)
```json
{
  "post_type": "message",
  "message_type": "group",
  "sub_type": "group",
  "message_id": 123,
  "user_id": "user_my_bot",
  "group_id": 10001,
  "message": "Hello from bot!",
  "time": 1709985600
}
```

#### Private Message
```json
{
  "post_type": "message",
  "message_type": "private",
  "sub_type": "friend",
  "user_id": "user_my_bot",
  "message": "Private message",
  "time": 1709985600
}
```

#### API Action (bot requesting action)
```json
{
  "action": "send_group_msg",
  "params": {
    "group_id": 10001,
    "message": "Bot wants to send a message"
  },
  "echo": "request_123"
}
```

Response:
```json
{
  "status": "ok",
  "retcode": 0,
  "data": {
    "message_id": 1,
    "send_time": 1709985600
  },
  "echo": "request_123"
}
```

#### Login Notice
```json
{
  "time": 1709985600,
  "self_id": "10001",
  "notice_type": "login",
  "sub_type": "connect"
}
```

## Example Bot Implementation

Here's a complete example of a ChatBot that connects to your chatroom:

```python
import asyncio
import websockets
import json
import time

class ChatBot:
    def __init__(self, ws_url, token):
        self.ws_url = ws_url
        self.token = token
        self.app_id = 20001
        self.connected = False
    
    async def connect(self):
        """Connect to chatroom WebSocket."""
        headers = {"X-OneBot-API-Key": self.token}
        
        async with websockets.connect(self.ws_url, extra_headers=headers) as ws:
            self.connected = True
            print("Connected to chatroom")
            
            async for message in ws:
                data = json.loads(message)
                await self.handle_message(data)
    
    async def handle_message(self, data):
        """Handle incoming messages."""
        post_type = data.get("post_type")
        
        if post_type == "message":
            # Message from chatroom
            message = data.get("message", "")
            user_id = data.get("user_id", "")
            
            # Process message
            if "hello" in message.lower():
                # Respond to chatroom
                await self.send_message(data.get("group_id"), "Hello! How can I help?")
        
        elif post_type == "meta_event":
            # Heartbeat
            if data.get("meta_event_type") == "heartbeat":
                print("Received heartbeat")
    
    async def send_message(self, group_id, message):
        """Send message to chatroom."""
        await self.ws.send(json.dumps({
            "post_type": "message",
            "message_type": "group",
            "sub_type": "group",
            "user_id": f"user_{self.app_id}",
            "group_id": group_id,
            "message": message,
            "time": int(time.time())
        }))
    
    async def send_api_action(self, action, params):
        """Send API action to chatroom."""
        await self.ws.send(json.dumps({
            "action": action,
            "params": params,
            "echo": f"action_{int(time.time())}"
        }))

# Usage
async def main():
    bot = ChatBot("ws://localhost:8080", "my_bot_token")
    await bot.connect()

asyncio.run(main())
```

## Message Flow

### From Chatroom to Bots
1. User sends message in chatroom
2. Message is formatted as OneBot message
3. All connected bots receive the message via WebSocket
4. Bots can process and respond

### From Bots to Chatroom
1. Bot sends message via WebSocket
2. Message is converted to chatroom format
3. Message is broadcast to all chatroom users
4. Message appears as coming from "Bot_{app_id}"

## Security Considerations

1. **API Key Management**: Use strong, unique tokens for each bot
2. **HTTPS**: Enable HTTPS in production (set `ONEBOT_ENABLE_HTTPS=true`)
3. **Permissions**: Grant minimal required permissions to bots
4. **Rate Limiting**: Consider implementing rate limiting for bot messages

## Troubleshooting

### Connection Issues
- Check if `ONEBOT_TOKEN` is set correctly
- Verify API key in WebSocket headers
- Ensure SSL certificates exist for HTTPS

### Message Not Receiving
- Check bot registration status: `GET /api/onebot/bots`
- Verify bot is enabled
- Check WebSocket connection logs

### HTTP API Not Working
- Verify `ONEBOT_ENABLE_HTTP=true`
- Check port configuration
- Ensure no firewall blocking

## FAQ

**Q: Can bots send messages as specific users?**
A: No, bot messages appear as "Bot_{app_id}" to distinguish them from human users.

**Q: How many bots can connect simultaneously?**
A: There's no hard limit, but each connection uses resources. Monitor server capacity.

**Q: Do bots receive messages from other bots?**
A: Yes, all messages are forwarded to all connected bots.

**Q: Can bots execute commands?**
A: Bots can send messages that look like commands. They'll be processed like regular user messages.

**Q: What happens if the chatroom restarts?**
A: All bot connections are closed. Bots need to reconnect and re-register.

## Support

For issues or questions:
1. Check the logs in the console
2. Review `test_onebot_integration.py` for examples
3. Examine the OneBot 12 specification for protocol details
