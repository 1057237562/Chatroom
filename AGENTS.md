# Agent Guidelines for Chatroom Project

## Environment
- Python 3.12+
- No virtualenv required (uses system Python or `venv/`)
- FastAPI + uvicorn server

## Build & Test Commands

### Run All Tests
```bash
python -m pytest test_*.py -v
```

### Run Single Test File
```bash
python -m pytest test_onebot_integration.py -v
python -m pytest test_agent_integration.py -v
```

### Run Single Test Case
```bash
python -m pytest test_onebot_integration.py::TestAPIKeyManager::test_register_bot -v
```

### Run Tests with Coverage
```bash
python -m pytest test_*.py --cov=utils --cov=command -v
```

### Type Check (if mypy configured)
```bash
mypy . --ignore-missing-imports
```

### Lint (if flake8/pylint configured)
```bash
flake8 . --max-line-length=100 --ignore=E501,W503
```

### Start Server
```bash
python main.py
# Or with uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload --ssl-keyfile key.pem --ssl-certfile cert.pem
```

### Generate SSL Certificates
```bash
python generate_cert.py
python generate_cert.py --ip 192.168.1.100 --domains localhost,example.com
```

## Code Style Guidelines

### Imports (Order & Style)
```python
# 1. Standard library (sorted)
import asyncio
import json
import logging
from typing import Optional, Dict, List

# 2. Third-party
from fastapi import FastAPI, WebSocket
from dataclasses import dataclass

# 3. Local imports (relative)
from utils import AIAgent
from command.base import CommandBase
```

**Use Python 3.9+ typing syntax:**
- ✅ `dict[str, Any]`, `list[str]`, `set[int]`
- ❌ `Dict[str, Any]`, `List[str]`, `Set[int]` (no typing module imports)

### Type Hints
```python
# Always annotate function parameters and return types
async def process_message(
    self,
    message: AgentMessage,
    current_users: list[str],
    available_commands: list[str]
) -> AgentResponse:
    pass

# Use Optional for nullable values
def get_user(username: str) -> Optional[UserInfo]:
    pass

# Use union syntax for multiple types
def parse_data(data: str | bytes) -> dict:
    pass
```

### Naming Conventions
- **Classes**: `PascalCase` (e.g., `OneBotWebSocketServer`, `AIAgent`)
- **Functions/Methods**: `snake_case` (e.g., `process_message`, `handle_command`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `HTTP_PORT`, `ONEBOT_APP_ID`)
- **Private attributes**: `_prefix` (e.g., `_commands`, `_message_cache`)
- **Module names**: `snake_case` (e.g., `onebot_server`, `api_keys`)

### Formatting
- **Indentation**: 4 spaces (no tabs)
- **Line length**: Max 100 characters
- **Blank lines**: Two blank lines between functions/classes, one between methods
- **Quotes**: Single quotes for strings (e.g., `"error"`, `'info'`)

### Error Handling
```python
# Use try-except with specific exceptions
try:
    result = await some_async_operation()
except ValueError as e:
    logger.warning(f"Value error: {e}")
    return None
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    raise

# Never silently catch all exceptions
# ❌ except: pass
# ✅ except Exception as e: logger.error(e); raise
```

### Logging
```python
logger = logging.getLogger(__name__)

# Use appropriate log levels
logger.debug("Detailed debug info")
logger.info("Informational message")
logger.warning("Warning condition")
logger.error("Error occurred")
logger.critical("Critical error")
```

### Async/Await Patterns
```python
# Use asyncio.create_task for fire-and-forget
asyncio.create_task(save_message(username, content))

# Use asyncio.wait_for with timeout
response = await asyncio.wait_for(operation(), timeout=30)

# Use async/await on all I/O operations
async def fetch_data():
    result = await database.query()
    return result
```

### Data Classes
```python
@dataclass
class MessageData:
    """Structured data for messages."""
    username: str
    content: str
    timestamp: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)
```

### FastAPI Patterns
```python
@app.get("/api/endpoint")
async def get_endpoint(
    limit: int = 50,
    offset: int = 0,
    username: str | None = None
) -> dict:
    """Endpoint with query parameters."""
    try:
        # Your logic
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"Error: {e}")
        return {"success": False, "error": str(e)}
```

### Database Operations
```python
# Use async sqlite3 (aiosqlite)
async def save_message(username: str, content: str, timestamp: str):
    async with db_connection() as conn:
        await conn.execute(
            "INSERT INTO messages VALUES (?, ?, ?)",
            (username, content, timestamp)
        )
        await conn.commit()
```

### OneBot Integration
- Use `OneBotWebSocketServer` for WebSocket connections
- Use `APIKeyManager` for bot authentication
- Use `OneBotMessageMapper` for message conversion
- Always validate API keys before processing messages

### Command System
- Extend `CommandBase` for new commands
- Implement `validate()` for argument checking
- Return `CommandResponse` from `execute()`
- Use `CommandContext` for execution context

## Important Files
- `main.py` - Application entry point
- `utils/` - AI agent, OneBot integration
- `command/` - Command system
- `db/` - Database operations
- `.env` - Environment variables (never commit)
- `config.json` - OneBot configuration

## Testing Best Practices
- Write tests for new features
- Use pytest fixtures for setup/teardown
- Test edge cases and error conditions
- Mock external dependencies when possible

## Security Notes
- Never commit `.env` or API keys
- Use HTTPS/WSS in production
- Validate all user inputs
- Sanitize filenames for uploads
- Use strong API tokens for OneBot
