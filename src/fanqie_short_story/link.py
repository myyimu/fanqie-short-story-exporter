"""Validate a share link and derive the page's ordinary detail request."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


SHARE_PATH = "/ug/pages/short-story-share"
DETAIL_PATH = "/reading/ugc/postdata/detail/v1/"
ORIGIN = "https://changdunovel.com"
EXPORT_PERCENT = 100
SHORT_PATH = re.compile(r"/t/[A-Za-z0-9_-]{1,256}/?\Z")
SHARE_URL_IN_TEXT = re.compile(
    r"https://changdunovel\.com/[^\s<>\"'“”‘’]+", re.IGNORECASE
)
TRAILING_PUNCTUATION = ",.;:!?，。；：！？、)]}）】》」』"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def _one(query: dict[str, list[str]], name: str, default: str = "") -> str:
    values = query.get(name, [])
    if len(values) > 1:
        raise ValueError(f"链接中的 {name} 参数重复")
    return values[0] if values else default


def extract_share_urls(text: str) -> list[str]:
    """Find share URLs in copied text without including surrounding punctuation."""
    return [
        match.group(0).rstrip(TRAILING_PUNCTUATION)
        for match in SHARE_URL_IN_TEXT.finditer(text)
    ]


@dataclass(frozen=True)
class ShareLink:
    post_id: str
    share_code: str
    percent: int
    aid: str
    version_code: str
    forum_book_id: str

    @classmethod
    def parse(cls, raw_url: str, *, use_shared_percent: bool = False) -> "ShareLink":
        parsed = urlsplit(raw_url.strip())
        if parsed.scheme != "https" or parsed.hostname != "changdunovel.com":
            raise ValueError("只支持 changdunovel.com 的 HTTPS 短故事分享链接")
        if parsed.port is not None or parsed.path != SHARE_PATH:
            raise ValueError("链接不是短故事分享页")

        query = parse_qs(parsed.query, keep_blank_values=True)
        if _one(query, "post_type") != "13":
            raise ValueError("链接不是受支持的短故事类型")

        post_id = _one(query, "post_id")
        if not post_id.isascii() or not post_id.isdecimal():
            raise ValueError("链接缺少有效的 post_id")
        share_code = _one(query, "share_code")
        if not share_code or "\r" in share_code or "\n" in share_code:
            raise ValueError("链接缺少有效的分享代码")

        raw_percent = _one(query, "percent")
        try:
            input_percent = int(raw_percent)
        except ValueError as error:
            raise ValueError("链接缺少有效的 percent") from error
        if not 1 <= input_percent <= 100:
            raise ValueError("只接受链接中 1–100 的预览比例")

        aid = _one(query, "aid")
        version_code = _one(query, "update_version_code")
        forum_book_id = _one(query, "forum_book_id", "0")
        for name, value in (
            ("aid", aid),
            ("update_version_code", version_code),
            ("forum_book_id", forum_book_id),
        ):
            if not value.isascii() or not value.isdecimal():
                raise ValueError(f"链接缺少有效的 {name}")

        # Use the same percentage in both the request header and Referer.
        percent = input_percent if use_shared_percent else EXPORT_PERCENT
        return cls(post_id, share_code, percent, aid, version_code, forum_book_id)

    @property
    def detail_url(self) -> str:
        query = urlencode(
            {
                "aid": self.aid,
                "post_id": self.post_id,
                "source_type": "28",
                "forum_book_id": self.forum_book_id,
                "update_version_code": self.version_code,
            }
        )
        return f"{ORIGIN}{DETAIL_PATH}?{query}"

    @property
    def referer(self) -> str:
        # Keep only fields needed by the share page. Never forward user_id, did,
        # share_token, tracking fields, or a nested redirect URL.
        query = urlencode(
            {
                "post_id": self.post_id,
                "post_type": "13",
                "aid": self.aid,
                "update_version_code": self.version_code,
                "forum_book_id": self.forum_book_id,
                "share_code": self.share_code,
                "percent": self.percent,
            }
        )
        return f"{ORIGIN}{SHARE_PATH}?{query}"


def resolve_share_link(
    raw_url: str, *, timeout: float = 20, use_shared_percent: bool = False
) -> ShareLink:
    """Accept a share URL inside copied text or inspect a short-link redirect."""
    found = extract_share_urls(raw_url)
    if len(found) > 1:
        raise ValueError("一次只接受一条短故事链接")
    if found:
        raw_url = found[0]
    parsed = urlsplit(raw_url.strip())
    if (
        parsed.scheme != "https"
        or parsed.hostname != "changdunovel.com"
        or parsed.port is not None
        or not SHORT_PATH.fullmatch(parsed.path)
    ):
        return ShareLink.parse(raw_url, use_shared_percent=use_shared_percent)
    if parsed.query or parsed.fragment:
        raise ValueError("短链接不能包含额外参数")

    short_url = f"{ORIGIN}{parsed.path}"
    request = Request(short_url, headers={"Accept": "text/html"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout):
            raise ValueError("短链接没有返回有效的分享页跳转")
    except HTTPError as response:
        status = response.code
        location = response.headers.get("Location")
        response.close()
        if status not in {301, 302, 303, 307, 308} or not location:
            raise ValueError("短链接不可用或已过期") from None
    except (URLError, TimeoutError) as error:
        raise ValueError("短链接访问失败或超时") from error

    # Inspect the redirect but never request the target with tracking identifiers.
    return ShareLink.parse(urljoin(short_url, location), use_shared_percent=use_shared_percent)
