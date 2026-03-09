# OneBot 12 Chatroom with OpenAI Integration

A FastAPI-based chatroom application that supports OneBot 12 standard API endpoints and OpenAI Compatible backend integration for AI-powered responses.

## Features

- **WebSocket-based real-time chat**: Multi-user chat with username management
- **OneBot 12 API**: Standard API endpoints for bot integration
- **OpenAI Compatible LLM**: AI-powered chatbot responses
- **Image upload**: Upload and share images in chat
- **Configuration-driven**: All settings configurable via YAML file and environment variables

## Requirements

- Python 3.8+
- fastapi
- uvicorn[standard]
- python-multipart
- pyyaml
- httpx

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

The application uses [`config.yaml`](config.yaml) for configuration. Copy the default configuration and modify as needed:

```bash
cp config.yaml config.local.yaml  # Optional: create local config
```

### Configuration Options

| Section | Key | Default | Description |
|---------|-----|---------|-------------|
| server | host | "0.0.0.0" | Host address to bind to |
| server | port | 8000 | Port to listen on |
| server | debug | false | Enable debug mode |
| onebot | api_version | "12" | OneBot API version |
| onebot | bot_id | "10001" | Bot ID |
| onebot | bot_nickname | "ChatBot" | Bot display name |
| onebot | secret | "" | API secret for authentication |
| llm | base_url | "http://localhost:8080/v1" | OpenAI API endpoint |
| llm | api_key | "your-api-key-here" | API key for authentication |
| llm | model | "default-model" | Default model to use |
| llm | temperature | 0.7 | Response randomness |
| llm | max_tokens | 2048 | Maximum response length |
| llm | system_prompt | "You are a helpful assistant..." | System instruction |
| chatroom | max_users | 100 | Maximum concurrent users |
| chatroom | message_history | 50 | Message history per user |
| chatroom | image_upload_enabled | true | Enable image upload |
| chatroom | image_max_size_mb | 5 | Maximum image size |

### Environment Variable Overrides

You can override configuration values using environment variables:

| Environment Variable | Configuration Key |
|---------------------|-------------------|
| SERVER_HOST | server.host |
| SERVER_PORT | server.port |
| SERVER_DEBUG | server.debug |
| ONEBOT_BOT_ID | onebot.bot_id |
| ONEBOT_BOT_NICKNAME | onebot.bot_nickname |
| ONEBOT_SECRET | onebot.secret |
| LLM_BASE_URL | llm.base_url |
| LLM_API_KEY | llm.api_key |
| LLM_MODEL | llm.model |
| LLM_TEMPERATURE | llm.temperature |
| LLM_MAX_TOKENS | llm.max_tokens |
| LLM_SYSTEM_PROMPT | llm.system_prompt |
| CHATROOM_MAX_USERS | chatroom.max_users |
| CHATROOM_IMAGE_UPLOAD_ENABLED | chatroom.image_upload_enabled |
| CHATROOM_IMAGE_MAX_SIZE_MB | chatroom.image_max_size_mb |

## Running the Server

```bash
# Basic usage
uvicorn main:app --reload

# With custom config file
uvicorn main:app --reload --env-file .env

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### WebSocket Endpoint

**`ws://localhost:8000/ws`**

Real-time chat endpoint. Connect via WebSocket and send JSON messages:

```json
{
  "type": "message",
  "text": "Hello, world!"
}
```

Response types:
- `message`: Chat message from another user
- `userlist`: Updated user list
- `info`: System information
- `error`: Error message

### OneBot 12 API Endpoints

All endpoints are available at `/v1/*`:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/status` | GET | Get bot status |
| `/v1/get_login_info` | GET | Get bot login information |
| `/v1/get_user_info` | GET | Get user information |
| `/v1/send_msg` | POST | Send a message |
| `/v1/send_private_msg` | POST | Send private message |
| `/v1/send_group_msg` | POST | Send group message |
| `/v1/get_group_list` | GET | Get group list |
| `/v1/get_group_member_list` | GET | Get group member list |
| `/v1/delete_msg` | POST | Delete a message |
| `/v1/set_group_add_request` | POST | Process group add request |
| `/v1/set_friend_add_request` | POST | Process friend add request |
| `/v1/set_group_kick` | POST | Kick group member |
| `/v1/set_group_ban` | POST | Ban group member |
| `/v1/set_group_whole_ban` | POST | Ban entire group |
| `/v1/set_group_admin` | POST | Set group admin |
| `/v1/set_group_anonymous` | POST | Set anonymous |
| `/v1/set_group_anonymous_ban` | POST | Ban anonymous |

### Image Upload

**`POST /upload`**

Upload an image to the server:

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@/path/to/your/image.png"
```

Response:
```json
{
  "url": "/static/uploads/image.png"
}
```

Images are stored in `static/uploads/` and can be accessed via `/static/uploads/{filename}`.

## OpenAI Integration

To enable AI-powered responses, configure the LLM settings in `config.yaml`:

```yaml
llm:
  base_url: "http://localhost:8080/v1"
  api_key: "your-api-key-here"
  model: "gpt-3.5-turbo"
  temperature: 0.7
  max_tokens: 2048
  system_prompt: "You are a helpful assistant in a chatroom."
```

When configured, the bot will automatically respond to messages with AI-generated responses.

### Supported Backends

This implementation works with any OpenAI Compatible API endpoint:

- **OpenAI**: `https://api.openai.com/v1`
- **Azure OpenAI**: `https://{resource}.openai.azure.com/openai/deployments/{deployment}/chat/completions`
- **vLLM**: `http://localhost:8000/v1`
- **Ollama**: `http://localhost:11434/v1`
- **LM Studio**: `http://localhost:1234/v1`
- **LocalAI**: `http://localhost:8080/v1`

## Project Structure

```
Chatroom/
├── main.py                    # Main application entry
├── config.yaml                # Configuration file
├── config.py                  # Configuration loader
├── onebot/
│   ├── __init__.py
│   ├── api.py                 # OneBot API handlers
│   └── models.py              # OneBot data models
├── llm/
│   ├── __init__.py
│   └── client.py              # OpenAI client wrapper
├── static/
│   ├── index.html
│   ├── metro.css
│   └── uploads/
├── requirements.txt
└── README.md
```

## Testing

### Test OneBot API

```bash
# Get bot status
curl http://localhost:8000/v1/status

# Get login info
curl http://localhost:8000/v1/get_login_info

# Get user info
curl "http://localhost:8000/v1/get_user_info?user_id=12345"

# Send message
curl -X POST http://localhost:8000/v1/send_msg \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "message_type": "private", "user_id": 12345}'
```

### Test LLM Integration

```bash
# Test chat completions
curl http://localhost:8080/v1/chat/completions \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-3.5-turbo",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ]
  }'
```

## Security Considerations

1. **API Secret**: Set `onebot.secret` for API authentication
2. **API Key Security**: Store API keys in environment variables
3. **Rate Limiting**: Consider adding rate limits for API endpoints
4. **CORS**: Configure CORS for cross-origin requests if needed
5. **Input Validation**: All inputs are validated via Pydantic models

## Troubleshooting

### LLM Connection Issues

If the LLM client fails to initialize, check:
- The `base_url` is accessible
- The `api_key` is valid
- The network connection is working

### WebSocket Connection Issues

If WebSocket connections fail:
- Check that the server is running on the correct port
- Verify the WebSocket URL is `ws://localhost:8000/ws`
- Check browser console for errors

### Configuration Issues

If configuration errors occur:
- Verify `config.yaml` is valid YAML
- Check for typos in configuration keys
- Ensure required fields are set

## License

MIT License

## Contributing

Contributions are welcome! Please submit pull requests or open issues for bugs and feature requests.