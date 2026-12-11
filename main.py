import os
import secrets
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="SMART CHAT API", description="Your own Gemini-powered chat API.", version="1.0.0")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
API_KEYS = {k.strip() for k in os.getenv("API_KEYS", os.getenv("API_KEY", "")).split(",") if k.strip()}


class Message(BaseModel):
    role: Literal["user", "assistant", "model"] = "user"
    content: str = Field(min_length=1, max_length=30000)


class ChatRequest(BaseModel):
    message: str | None = Field(default=None, max_length=30000)
    messages: list[Message] = Field(default_factory=list, max_length=50)
    system: str | None = Field(default=None, max_length=10000)
    image_base64: str | None = None
    image_mime_type: str = "image/jpeg"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_output_tokens: int = Field(default=2048, ge=1, le=8192)


def require_api_key(authorization: str | None = Header(default=None)):
    if not API_KEYS:
        raise HTTPException(status_code=503, detail="API_KEYS is not configured")
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not any(secrets.compare_digest(supplied.strip(), k) for k in API_KEYS):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return supplied


@app.get("/")
async def root():
    return {"name": "SMART CHAT API", "version": app.version, "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok", "provider": "gemini", "model": GEMINI_MODEL,
            "gemini_configured": bool(GEMINI_API_KEY), "api_keys_configured": bool(API_KEYS)}


@app.post("/chat")
async def chat(payload: ChatRequest, _: str = Depends(require_api_key)):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY is not configured")

    contents = []
    for item in payload.messages:
        contents.append({"role": "model" if item.role in ("assistant", "model") else "user",
                         "parts": [{"text": item.content}]})
    if payload.message:
        contents.append({"role": "user", "parts": [{"text": payload.message}]})
    if payload.image_base64:
        if not contents or contents[-1]["role"] != "user":
            contents.append({"role": "user", "parts": []})
        contents[-1]["parts"].append({"inline_data": {
            "mime_type": payload.image_mime_type, "data": payload.image_base64
        }})
    if not contents:
        raise HTTPException(status_code=422, detail="Provide message or messages")

    body = {"contents": contents, "generationConfig": {
        "temperature": payload.temperature, "maxOutputTokens": payload.max_output_tokens
    }}
    if payload.system:
        body["systemInstruction"] = {"parts": [{"text": payload.system}]}

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(url, headers={"x-goog-api-key": GEMINI_API_KEY}, json=body)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Gemini request timed out")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Could not reach Gemini")

    if response.status_code == 429:
        raise HTTPException(status_code=429, detail="Gemini rate limit or quota reached")
    if response.status_code in (400, 401, 403):
        raise HTTPException(status_code=502, detail="Gemini rejected the request; check provider key and request")
    if response.status_code >= 500 or response.is_error:
        raise HTTPException(status_code=502, detail="Gemini service or request failed")

    data = response.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=502, detail="Gemini returned no answer")
    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "".join(p.get("text", "") for p in parts if "text" in p).strip()
    if not answer:
        raise HTTPException(status_code=502, detail="Gemini returned an empty answer")
    return {"ok": True, "model": GEMINI_MODEL, "reply": answer, "usage": data.get("usageMetadata", {})}
