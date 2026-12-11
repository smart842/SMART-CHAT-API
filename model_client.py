import os
import httpx

class ModelUnavailable(Exception):
    pass

async def generate_reply(messages: list[dict], temperature: float, max_tokens: int) -> str:
    base_url = os.getenv("LOCAL_MODEL_URL", "").rstrip("/")
    if not base_url:
        raise ModelUnavailable(
            "The SMART API backend is running, but your own model server is not connected yet. "
            "No third-party AI provider is used."
        )

    payload = {
        "model": os.getenv("LOCAL_MODEL_NAME", "smart-local"),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=float(os.getenv("MODEL_TIMEOUT_SECONDS", "90"))) as client:
            response = await client.post(f"{base_url}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
        return data["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelUnavailable(
            f"Your self-hosted model server is unreachable or returned an invalid response ({type(exc).__name__})."
        ) from exc
