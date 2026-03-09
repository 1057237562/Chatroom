"""
OneBot 12 Chatroom Application.

This is a FastAPI-based chatroom application that supports:
- WebSocket-based real-time chat
- OneBot 12 standard API endpoints
- OpenAI Compatible backend integration for AI responses
- Image upload functionality

Configuration is loaded from config.yaml and can be overridden via environment variables.
"""

import asyncio
import json
import os
from typing import Optional

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import get_config
from onebot.api import OneBotAPI
from llm.client import LLMClient


# Initialize FastAPI app
app = FastAPI(
    title="OneBot 12 Chatroom",
    description="A chatroom application with OneBot 12 API and OpenAI integration",
    version="1.0.0"
)

# Load configuration
config = get_config()

# Initialize OneBot API
onebot_api = OneBotAPI()

# Initialize LLM client
llm_client: Optional[LLMClient] = None


async def init_llm_client() -> LLMClient:
    """Initialize the LLM client."""
    global llm_client
    if llm_client is None:
        llm_client = LLMClient(
            base_url=config.llm_base_url,
            api_key=config.llm_api_key,
            model=config.llm_model,
            temperature=config.llm_temperature,
            max_tokens=config.llm_max_tokens,
            system_prompt=config.llm_system_prompt
        )
    return llm_client


# In-memory store for connections and usernames
user_map: dict[WebSocket, str] = {}
current_users: set[str] = set()
# Store conversation history for LLM
conversation_history: dict[str, list[dict[str, str]]] = {}


@app.get("/")
async def root():
    """Serve the main chatroom page."""
    return FileResponse("static/index.html")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chat.
    
    The first message is treated as username if not yet set.
    Subsequent messages are broadcast to all connected users.
    """
    await websocket.accept()
    websocket_id = id(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            
            # First message is treated as username if not yet set
            if websocket not in user_map:
                username = data.strip()
                if not username:
                    await websocket.send_text(json.dumps({"type": "error", "text": "Username cannot be empty."}))
                    continue
                if username in current_users:
                    await websocket.send_text(json.dumps({"type": "error", "text": "Username already taken. Choose another."}))
                    continue
                
                user_map[websocket] = username
                current_users.add(username)
                onebot_api.update_user_map(str(websocket_id), username)
                await broadcast_user_list()
                await websocket.send_text(json.dumps({"type": "info", "text": f"Welcome, {username}!"}))
                
                # Initialize conversation history for this user
                conversation_history[username] = []
            else:
                username = user_map[websocket]
                message = data.strip()
                if message:
                    # Broadcast message to all users
                    await broadcast_message(f"{username}: {message}")
                    
                    # Process message with LLM if configured
                    if config.llm_api_key and config.llm_base_url:
                        try:
                            llm = await init_llm_client()
                            response = await llm.generate_response(
                                user_message=message,
                                conversation_history=conversation_history.get(username, [])
                            )
                            
                            # Add bot response to chat
                            bot_username = config.bot_nickname
                            await broadcast_message(f"{bot_username}: {response}")
                            
                            # Update conversation history
                            if username in conversation_history:
                                conversation_history[username].append({"role": "user", "content": message})
                                conversation_history[username].append({"role": "assistant", "content": response})
                                
                                # Limit history size
                                max_history = config.chatroom_message_history
                                if len(conversation_history[username]) > max_history * 2:
                                    conversation_history[username] = conversation_history[username][-max_history * 2:]
                        except Exception as e:
                            print(f"LLM error: {e}")
    except WebSocketDisconnect:
        if websocket in user_map:
            username = user_map.pop(websocket)
            current_users.discard(username)
            onebot_api.remove_user(str(websocket_id))
            if username in conversation_history:
                del conversation_history[username]
            await broadcast_user_list()
            print(f"Client disconnected: {username}")


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """
    Upload an image to the server.
    
    Images are stored in static/uploads and can be accessed via /static/uploads/{filename}.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")
    
    # Check file size
    max_size_mb = config.chatroom_image_max_size_mb
    max_size_bytes = max_size_mb * 1024 * 1024
    
    # Read file and check size
    file_content = await file.read()
    if len(file_content) > max_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds maximum allowed size of {max_size_mb}MB"
        )
    
    filename = file.filename or "uploaded_image.png"
    upload_dir = "static/uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    # Save file
    file_path = os.path.join(upload_dir, filename)
    with open(file_path, "wb") as buffer:
        buffer.write(file_content)
    
    return {"url": f"/static/uploads/{filename}"}


async def broadcast_user_list():
    """Broadcast the current user list to all connected clients."""
    payload = json.dumps({"type": "userlist", "users": list(current_users)})
    for ws in list(user_map.keys()):
        try:
            await ws.send_text(payload)
        except Exception:
            pass


async def broadcast_message(message: str):
    """Broadcast a message to all connected clients."""
    payload = json.dumps({"type": "message", "text": message})
    for ws in list(user_map.keys()):
        try:
            await ws.send_text(payload)
        except Exception:
            pass


# Mount OneBot API routes
app.include_router(onebot_api.router)

# Mount static files
app.mount("/static", StaticFiles(directory="static", html=True), name="static")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown."""
    global llm_client
    if llm_client:
        await llm_client.close()


@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup."""
    global llm_client
    # Pre-initialize LLM client if configured
    if config.llm_api_key and config.llm_base_url:
        try:
            llm_client = await init_llm_client()
            print(f"LLM client initialized: {config.llm_base_url}")
        except Exception as e:
            print(f"Failed to initialize LLM client: {e}")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="debug" if config.debug else "info"
    )
