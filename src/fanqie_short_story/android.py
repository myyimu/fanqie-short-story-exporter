"""Small Android boundary around the shared export pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener

from .client import DownloadError, fetch_story
from .discover import DiscoverError, discover_stories
from .exporter import safe_stem
from .limits import MAX_SINGLE_EXPORT_BYTES
from .link import ORIGIN, SHORT_PATH, NoRedirect, ShareLink, extract_share_urls, resolve_share_link
from .render import parse_blocks, render_txt
from .web import MAX_BATCH_REQUEST_BYTES, MAX_BATCH_STORIES, prepare_batch_export, prepare_export


def discover_android_stories(category: str) -> str:
    try:
        result = {"items": discover_stories(category)}
    except (ValueError, DiscoverError) as error:
        result = {"error": str(error)}
    return json.dumps(result, ensure_ascii=False)


def android_background_share_url(text: str) -> str:
    """Validate without networking and retain only fields needed by the share page."""
    if len(text) > 16384:
        return ""
    urls = extract_share_urls(text)
    if len(urls) != 1:
        return ""
    try:
        url = urls[0]
        parsed = urlsplit(url)
        if SHORT_PATH.fullmatch(parsed.path) and not parsed.query and not parsed.fragment:
            return f"{ORIGIN}{parsed.path}"
        normalized = ShareLink.parse(url, use_shared_percent=True).referer
        return normalized if len(normalized.encode("utf-8")) <= 8192 else ""
    except ValueError:
        return ""


def prepare_android_background_export(url: str, output_path: str) -> tuple[str, str]:
    """Save the text available at the original share page's preview setting."""
    try:
        link = resolve_share_link(url, use_shared_percent=True)
        story = fetch_story(link, opener=build_opener(NoRedirect()).open)
        blocks = [block for block in parse_blocks(story.html_content) if block.kind == "text"]
        if not blocks:
            return "error", "分享页没有可保存的文字"
        data = render_txt(story, blocks).encode("utf-8")
        if len(data) > MAX_SINGLE_EXPORT_BYTES:
            return "error", "单篇导出超过大小限制"
        Path(output_path).write_bytes(data)
        return "ok", f"{safe_stem(story.title, story.post_id)}.txt"
    except (ValueError, DownloadError) as error:
        return "error", str(error)
    except OSError:
        return "error", "保存文件失败"
    except Exception:
        return "error", "保存分享页失败"


def prepare_android_export(
    share_text: str, formats_csv: str, images: str, cache_path: str
) -> tuple[str, str, str, int, int, str, str]:
    """Export pasted text into an app-owned cache file for Android's file picker.

    The return tuple is (status, name_or_message, MIME type, character count,
    failed story count, title, author). Keeping file bytes in Python avoids an
    extra Java copy.
    """
    try:
        if not isinstance(share_text, str) or len(share_text.encode("utf-8")) > MAX_BATCH_REQUEST_BYTES:
            raise ValueError("分享文案过长")
        urls = extract_share_urls(share_text)
        if not urls:
            raise ValueError("请粘贴番茄短故事分享链接或分享文案")
        if len(urls) > MAX_BATCH_STORIES:
            raise ValueError(f"一次最多处理 {MAX_BATCH_STORIES} 篇故事")

        formats = formats_csv.split(",")
        if len(urls) == 1:
            result = prepare_export(urls[0], formats, images)
        else:
            result = prepare_batch_export(urls, formats, images)
        Path(cache_path).write_bytes(result.data)
        return (
            "ok", result.name, result.content_type, result.characters,
            result.failures, result.title, result.author,
        )
    except (ValueError, DownloadError) as error:
        return ("error", str(error), "", 0, 0, "", "")
    except OSError:
        return ("error", "生成文件时出错", "", 0, 0, "", "")
    except Exception:
        return ("error", "导出失败，请稍后重试", "", 0, 0, "", "")
