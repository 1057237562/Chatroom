# OneBot 12 Setup Quick Start

## Prerequisites
- Python 3.10+
- SSL certificates (`cert.pem` and `key.pem`) for HTTPS support

## Setup Steps

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and update:
```bash
cp .env.example .env
```

Edit `.env`:
```bash
# OneBot 12 Configuration
ONEBOT_APP_ID=10001
ONEBOT_TOKEN=your_secure_random_token_here
ONEBOT_HTTP_PORT=8080
ONEBOT_HTTPS_PORT=8443
ONEBOT_ENABLE_HTTP=true
ONEBOT_ENABLE_HTTPS=true
```

### 3. Start the Chatroom
```bash
python main.py
```

The OneBot server will start automatically on:
- HTTP: `ws://localhost:8080`
- HTTPS: `wss://localhost:8443`

### 4. Test Connection

**Option 1: Use the example bot**
```bash
# Edit example_bot.py with your token
python example_bot.py
```

**Option 2: Manual WebSocket test**
```python
import asyncio
import websockets
import json

async def test():
    async with websockets.connect("ws://localhost:8080", 
                                   extra_headers={"X-OneBot-API-Key": "your_token"}) as ws:
        async for msg in ws:
            print(json.loads(msg))

asyncio.run(test())
```

## Verify Bot Registration

Check registered bots:
```bash
curl http://localhost:8080/api/onebot/bots
```

Register a new bot:
```bash
curl -X POST http://localhost:8080/api/onebot/bots \
  -H "Content-Type: application/json" \
  -d '{
    "app_id": 20001,
    "token": "my_bot_token",
    "username": "my_bot",
    "nickname": "My Bot"
  }'
```

## Testing OneBot Integration

Run the test suite:
```bash
python -m pytest test_onebot_integration.py -v
```

All 16 tests should pass.

## Common Issues

**"API key required"** - Check your `ONEBOT_TOKEN` in `.env`

**"Invalid API key"** - Verify the token matches what's registered

**"SSL certificate not found"** - Generate certificates or disable HTTPS:
```bash
ONEBOT_ENABLE_HTTPS=false
```

**"Connection refused"** - Check if ports 8080/8443 are available

## Next Steps

1. Read `ONEBOT_INTEGRATION.md` for detailed API documentation
2. Customize `example_bot.py` for your use case
3. Register multiple bots for advanced features
4. Configure bot permissions in registration
