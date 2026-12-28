"""Bark 推送通知器。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from rss_notifier.notifiers import NewArticles, Notifier


class BarkNotifier(Notifier):
    """通过 Bark 将 RSS 更新推送到 iPhone。"""

    def __init__(self, device_key: str | None = None) -> None:
        self._device_key = device_key or os.environ.get("BARK_DEVICE_KEY", "")

    def send(self, articles: NewArticles) -> None:
        if not self._device_key:
            raise ValueError("Missing required environment variable: BARK_DEVICE_KEY")

        for feed_name, feed_articles in articles.items():
            for article in feed_articles:
                body = article.summary.strip() or article.title
                payload = {
                    "device_key": self._device_key,
                    "title": f"{feed_name}｜{article.title}",
                    "body": body,
                    "group": "60s-news" if feed_name == "60s读懂世界" else "rss-news",
                    "ttl": 600,
                }
                if article.link:
                    payload["url"] = article.link

                request = urllib.request.Request(
                    "https://api.day.app/push",
                    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(request, timeout=20) as response:
                        if response.status < 200 or response.status >= 300:
                            raise RuntimeError(f"Bark returned HTTP {response.status}")
                except urllib.error.URLError as exc:
                    raise RuntimeError(f"Bark push failed: {exc}") from exc
