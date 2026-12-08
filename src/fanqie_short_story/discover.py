"""Read only the public metadata needed for the short story picker."""

from __future__ import annotations

import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from . import __version__
from .link import NoRedirect


FEED_URL = "https://api.fanqiesdk.com/api/novel/channel/homepage/new_category/book_list/v1/"
MAX_FEED_BYTES = 1024 * 1024
PAGE_SIZE = 20
CATEGORIES = {
    "suspense": (10, 0, ("悬疑灵异", "悬疑惊悚", "悬疑")),
    "family": (125, 0, ("婚姻家庭",)),
    "urban": (261, 1, ("都市日常",)),
    "historical": (5, 0, ("古代言情",)),
}


class DiscoverError(Exception):
    """A displayable error without data from the remote response."""


def discover_stories(category: object) -> list[dict[str, str]]:
    if not isinstance(category, str) or category not in CATEGORIES:
        raise ValueError("请选择支持的短篇题材")
    category_id, gender, labels = CATEGORIES[category]
    query = urlencode({
        "aid": 1967,
        "offset": 0,
        "limit": PAGE_SIZE,
        "category_id": category_id,
        "gender": gender,
        "genre_type": 180,
        "word_count": 9,
        "creation_status": 9,
    })
    request = Request(
        f"{FEED_URL}?{query}",
        headers={"Accept": "application/json", "User-Agent": f"FanqieShortStoryExporter/{__version__}"},
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=12) as response:
            raw = response.read(MAX_FEED_BYTES + 1)
        if len(raw) > MAX_FEED_BYTES:
            raise DiscoverError("推荐列表过大，请稍后重试")
        payload = json.loads(raw)
    except HTTPError as error:
        raise DiscoverError(f"番茄暂时无法提供推荐（HTTP {error.code}）") from None
    except (URLError, OSError) as error:
        raise DiscoverError("暂时连不上番茄，请稍后重试") from error
    except (UnicodeError, ValueError, RecursionError) as error:
        raise DiscoverError("暂时读不到推荐列表，请稍后重试") from error

    data = payload.get("data") if isinstance(payload, dict) and payload.get("code") == 0 else None
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise DiscoverError("暂时读不到推荐列表，请稍后重试")

    stories = []
    seen = set()
    for item in rows[:PAGE_SIZE]:
        if not isinstance(item, dict) or str(item.get("genre")) != "8" or item.get("category") not in labels:
            continue
        book_id = str(item.get("book_id", ""))
        title = item.get("book_name")
        if not re.fullmatch(r"[0-9]{1,24}", book_id) or book_id == "0" or book_id in seen:
            continue
        if not isinstance(title, str) or not title.strip():
            continue
        seen.add(book_id)
        author = item.get("author")
        stories.append({
            "id": book_id,
            "title": title.strip()[:160],
            "author": author.strip()[:80] if isinstance(author, str) else "",
            "category": item["category"],
        })
    return stories
