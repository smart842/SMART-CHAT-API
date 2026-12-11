# SMART-CHAT-API

Your own API backend and owner-managed API-key system. This version does **not** call Gemini, Groq, OpenAI, or any other hosted AI provider.

## Included

- FastAPI backend: `/`, `/health`, `/docs`, and `/chat`
- Owner-only API-key creation, listing, and deletion
- API keys are stored as SHA-256 hashes; the raw key is shown only once
- SQLite database for key storage
- Adapter for a self-hosted model server exposing an OpenAI-compatible `/chat/completions` endpoint

## Honest current status

The API backend and key manager can run independently. **AI replies will return HTTP 503 until you connect compute that runs your own model.** A Railway API service by itself does not include a ChatGPT-class model, and this project intentionally does not fall back to another company's AI API.

For a zero-cost first test, use `/tmp/smart_chat.db`; this is temporary storage and keys may be lost when Railway replaces the container. For durable storage later, attach a Railway Volume mounted at `/data` and set `DATABASE_PATH=/data/smart_chat.db` (check Railway storage pricing first).

## Railway Variables

- `SMART_ADMIN_TOKEN`: long private random token used only by the owner
- `DATABASE_PATH`: use `/tmp/smart_chat.db` for a zero-cost temporary test; use `/data/smart_chat.db` only after attaching a persistent volume
- `LOCAL_MODEL_URL`: leave empty until your own model server is available
- `LOCAL_MODEL_NAME`: optional model label (default `smart-local`)
- `MODEL_TIMEOUT_SECONDS`: optional (default `90`)
- `CORS_ORIGINS`: optional comma-separated allowed origins (default `*`)

Never put real secrets in GitHub.

## Create your own API key

```bash
curl -X POST https://YOUR-RAILWAY-DOMAIN/admin/keys \
  -H "X-Admin-Token: YOUR_SMART_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"label":"my-bot"}'
```

Save the returned `smart_...` key immediately. It cannot be displayed again.

List keys (only safe prefixes are shown):

```bash
curl https://YOUR-RAILWAY-DOMAIN/admin/keys \
  -H "X-Admin-Token: YOUR_SMART_ADMIN_TOKEN"
```

Delete a key:

```bash
curl -X DELETE https://YOUR-RAILWAY-DOMAIN/admin/keys/1 \
  -H "X-Admin-Token: YOUR_SMART_ADMIN_TOKEN"
```

## Chat request

After you connect your own model server:

```bash
curl -X POST https://YOUR-RAILWAY-DOMAIN/chat \
  -H "Authorization: Bearer YOUR_SMART_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Namaste SMART AI"}]}'
```

The model server must expose `POST /chat/completions` and return `choices[0].message.content`.

## Endpoints

- `GET /`
- `GET /health`
- `GET /docs`
- `POST /admin/keys` (owner token)
- `GET /admin/keys` (owner token)
- `DELETE /admin/keys/{key_id}` (owner token)
- `POST /chat` (SMART API key)
