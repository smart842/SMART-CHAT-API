import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from security import (
    create_api_key, delete_api_key, get_key_record, initialize_db,
    list_api_keys, verify_admin_token,
)
from model_client import generate_reply, ModelUnavailable

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    yield

app = FastAPI(
    title="SMART-CHAT-API",
    description="Your own API backend with owner-managed API keys and a self-hosted model adapter.",
    version="1.1.0",
    lifespan=lifespan,
)

origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Admin-Token"],
)

class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1, max_length=20000)

class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    model: str = "smart-local"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=512, ge=1, le=4096)

class CreateKeyRequest(BaseModel):
    label: str = Field(default="default", min_length=1, max_length=64)

async def require_api_key(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Send Authorization: Bearer <key>")
    record = get_key_record(authorization.removeprefix("Bearer ").strip())
    if not record or not record["active"]:
        raise HTTPException(status_code=401, detail="Invalid or disabled API key")
    return record

async def require_admin(x_admin_token: str | None = Header(default=None)):
    if not verify_admin_token(x_admin_token):
        raise HTTPException(status_code=403, detail="Owner admin token is missing or invalid")

@app.get("/")
async def root():
    return {"name": "SMART-CHAT-API", "version": app.version, "docs": "/docs"}

@app.get("/health")
async def health():
    configured = bool(os.getenv("LOCAL_MODEL_URL", "").strip())
    return {
        "status": "ok",
        "service": "SMART-CHAT-API",
        "model_configured": configured,
        "model_mode": "self-hosted" if configured else "not-configured",
    }

@app.post("/admin/keys", dependencies=[Depends(require_admin)])
async def admin_create_key(body: CreateKeyRequest):
    raw_key = create_api_key(body.label)
    return {
        "created": True,
        "label": body.label,
        "api_key": raw_key,
        "warning": "Copy this key now. It cannot be shown again.",
    }

@app.get("/admin/keys", dependencies=[Depends(require_admin)])
async def admin_list_keys():
    return {"keys": list_api_keys()}

@app.delete("/admin/keys/{key_id}", dependencies=[Depends(require_admin)])
async def admin_delete_key(key_id: int):
    if not delete_api_key(key_id):
        raise HTTPException(status_code=404, detail="API key not found")
    return {"deleted": True, "key_id": key_id}

@app.post("/chat")
async def chat(body: ChatRequest, _key=Depends(require_api_key)):
    try:
        answer = await generate_reply(
            [message.model_dump() for message in body.messages],
            temperature=body.temperature,
            max_tokens=body.max_tokens,
        )
    except ModelUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    return {
        "id": "smart-chat-response",
        "object": "chat.completion",
        "model": body.model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": answer},
            "finish_reason": "stop",
        }],
    }
