# SMART CHAT API

Your own REST API powered by Google Gemini, built with FastAPI.

## Features
- Gemini chat responses
- Optional image understanding using base64 images
- Bearer API-key authentication; supports multiple comma-separated keys
- Health endpoint and interactive Swagger docs
- No API keys or prompt contents written to application logs

## Railway environment variables

Set these in Railway → service → Variables:

| Variable | Required | Description |
| --- | --- | --- |
| GEMINI_API_KEY | Yes | Key from Google AI Studio |
| API_KEYS | Yes | Your private client key(s), comma-separated |
| GEMINI_MODEL | No | Defaults to gemini-2.5-flash |

Never commit real keys to GitHub.

## Deploy
1. Deploy this repository on Railway.
2. Add GEMINI_API_KEY and API_KEYS as service variables.
3. Open your Railway domain at /docs.

## Endpoints
- GET / — API information
- GET /health — configuration status
- POST /chat — AI response (requires Bearer API key)
- GET /docs — interactive API docs

## Chat request

```bash
curl -X POST "https://YOUR-DOMAIN/chat" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello, introduce yourself"}'
```

## Conversation history

Send prior turns in the messages array:

```json
{
  "messages": [
    {"role": "user", "content": "My name is Alex."},
    {"role": "assistant", "content": "Nice to meet you, Alex."},
    {"role": "user", "content": "What is my name?"}
  ]
}
```

## Image understanding

```json
{
  "message": "Describe this image.",
  "image_base64": "BASE64_ENCODED_IMAGE",
  "image_mime_type": "image/jpeg"
}
```

Use JPEG, PNG, or WEBP. Model support may vary.

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
