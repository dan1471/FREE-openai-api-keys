"""Small OpenAI Chat Completions client implemented with the Python standard library."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = "gpt-4o-mini"


class ProviderError(RuntimeError):
    """Raised when the configured chat provider cannot return a response."""


def complete(messages: list[dict[str, str]], json_mode: bool = False) -> str:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ProviderError("OPENAI_API_KEY is not set. Add it to your local environment and restart Jarvis.")

    payload = {
        "model": os.environ.get("OPENAI_MODEL", DEFAULT_MODEL),
        "messages": messages,
        "max_tokens": 800,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise ProviderError(f"The chat provider returned HTTP {error.code}. Check your API key and account.") from None
    except (URLError, TimeoutError):
        raise ProviderError("Could not reach the chat provider. Check your connection and try again.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("The chat provider returned an invalid response.") from None

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("The chat provider returned an unexpected response.") from None
    if not isinstance(content, str) or not content.strip():
        raise ProviderError("The chat provider returned an empty response.")
    return content.strip()
