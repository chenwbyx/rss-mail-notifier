"""RSS 获取模块 - 解析 RSS/Atom 源并提取新文章。"""

from __future__ import annotations

import html
import logging
import re
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

import feedparser

from rss_notifier.notifiers import Article

logger = logging.getLogger(__name__)
_RETRYABLE_STATUS_CODES = {502, 503, 504}
_MAX_RETRIES = 3
_RETRY_BASE_DELAY = 1.0


def fetch_new_articles(feed_name: str, feed_url: str, last_id: str | None = None) -> list[Article]:
    """获取新文章；last_id 为 None 时只取最新一篇。"""
    logger.debug("Fetching: %s (%s)", feed_name, feed_url)
    req = urllib.request.Request(feed_url, headers={"User-Agent": "rss-mail-notifier/1.0"})
    feed = feedparser.parse(_fetch_with_retry(req, feed_name))

    if feed.bozo and not feed.entries:
        raise ValueError(f"Failed to parse feed '{feed_name}': {feed.bozo_exception}")
    if not feed.entries:
        logger.debug("No entries found for '%s'.", feed_name)
        return []

    entries = list(feed.entries)
    if last_id is None:
        new_entries = [entries[0]]
    else:
        new_entries = []
        for entry in entries:
            entry_id = getattr(entry, "id", "") or getattr(entry, "link", "")
            if entry_id == last_id:
                break
            new_entries.append(entry)

    articles = [_parse_entry(entry, feed_name) for entry in new_entries]
    logger.debug("Found %d new article(s) for '%s'.", len(articles), feed_name)
    return articles


def _fetch_with_retry(req: urllib.request.Request, feed_name: str) -> bytes:
    last_error: Exception | None = None
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in _RETRYABLE_STATUS_CODES or attempt == _MAX_RETRIES:
                break
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt == _MAX_RETRIES:
                break
        delay = _RETRY_BASE_DELAY * (2 ** (attempt - 1))
        logger.warning("Feed '%s' request failed: %s; retrying in %.0fs", feed_name, last_error, delay)
        time.sleep(delay)
    raise ValueError(f"Failed to fetch feed '{feed_name}': {last_error}") from last_error


def _clean_summary(value: str) -> str:
    value = re.sub(r"<br\\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"</(?:p|div|li|h[1-6])\\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value)
    return re.sub(r"[ \t]+\n", "\n", value).strip()


def _parse_entry(entry: object, feed_name: str) -> Article:
    title = getattr(entry, "title", "无标题") or "无标题"
    link = getattr(entry, "link", "") or ""
    article_id = getattr(entry, "id", "") or link

    summary = getattr(entry, "summary", "") or getattr(entry, "description", "") or ""
    content_items = getattr(entry, "content", None)
    if content_items and isinstance(content_items, list):
        summary = getattr(content_items[0], "value", "") or summary
    summary = _clean_summary(str(summary))

    published_raw = getattr(entry, "published", "") or ""
    published_parsed = getattr(entry, "published_parsed", None)
    if not published_raw and published_parsed is None:
        published_raw = getattr(entry, "updated", "") or ""
        published_parsed = getattr(entry, "updated_parsed", None)

    return Article(
        feed_name=feed_name,
        title=title,
        link=link,
        published=_format_published(published_raw, published_parsed),
        article_id=article_id,
        summary=summary,
    )


def _format_published(raw: str, parsed: object | None) -> str:
    if parsed is not None:
        try:
            dt = datetime(*parsed[:6], tzinfo=timezone.utc)  # type: ignore[misc,index]
            return dt.strftime("%Y-%m-%d %H:%M UTC")
        except (TypeError, ValueError):
            pass
    return str(raw) if raw else "未知"
