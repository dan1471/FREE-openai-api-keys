"""Strict, attributable educational video search through the YouTube Data API."""

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from assistant.chat import GRADES, LANGUAGES

API_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
EMAIL_PATTERN = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
MAX_TOPIC_LENGTH = 160


class ResourceSearchError(RuntimeError):
    """Raised when educational video search cannot return safe results."""


def search_videos(topic: str, grade: str, language: str) -> list[dict[str, str]]:
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("Enter a learning topic to search.")
    topic = topic.strip()
    if len(topic) > MAX_TOPIC_LENGTH:
        raise ValueError(f"Keep the search topic to {MAX_TOPIC_LENGTH} characters or fewer.")
    if EMAIL_PATTERN.search(topic) or PHONE_PATTERN.search(topic):
        raise ValueError("Search with a learning topic only; remove email addresses or phone numbers.")
    if not isinstance(grade, str) or grade not in GRADES:
        raise ValueError("Choose a grade from kindergarten through grade 12.")
    if not isinstance(language, str) or language not in LANGUAGES:
        raise ValueError("Choose a supported response language.")

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        raise ResourceSearchError(
            "Video search is not configured. Set YOUTUBE_API_KEY on this device to enable it."
        )

    grade_label = "K-12" if grade == "not_specified" else f"grade {grade}"
    params = {
        "key": api_key,
        "part": "snippet",
        "type": "video",
        "safeSearch": "strict",
        "videoEmbeddable": "true",
        "maxResults": "5",
        "order": "relevance",
        "q": f"{topic} {grade_label} educational lesson",
        "fields": "items(id(videoId),snippet(title,description,channelTitle,publishedAt))",
    }
    if language != "auto":
        params["relevanceLanguage"] = language
    request = Request(f"{API_URL}?{urlencode(params)}", headers={"Accept": "application/json"})

    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise ResourceSearchError(
            f"YouTube video search returned HTTP {error.code}. Check the search configuration."
        ) from None
    except (URLError, TimeoutError):
        raise ResourceSearchError("Could not reach YouTube video search. Try again later.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ResourceSearchError("YouTube video search returned an invalid response.") from None

    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ResourceSearchError("YouTube video search returned an unexpected response.")

    results = []
    for item in payload["items"]:
        if not isinstance(item, dict):
            continue
        video_id = item.get("id", {}).get("videoId") if isinstance(item.get("id"), dict) else None
        snippet = item.get("snippet")
        if not isinstance(video_id, str) or not VIDEO_ID_PATTERN.fullmatch(video_id):
            continue
        if not isinstance(snippet, dict):
            continue
        title = snippet.get("title")
        channel = snippet.get("channelTitle")
        if not isinstance(title, str) or not title.strip() or not isinstance(channel, str) or not channel.strip():
            continue
        description = snippet.get("description", "")
        published = snippet.get("publishedAt", "")
        results.append(
            {
                "title": title[:240],
                "channel": channel[:120],
                "description": description[:600] if isinstance(description, str) else "",
                "published_at": published[:30] if isinstance(published, str) else "",
                "url": f"https://www.youtube.com/watch?v={video_id}",
            }
        )
    return results
