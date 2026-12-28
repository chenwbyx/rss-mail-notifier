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
            raise ValueError(
                "BARK_DEVICE_KEY is missing or empty. Check GitHub Actions Secrets."
            )

        for feed_name, feed_articles in articles.items():
            for article in feed_articles:
                # 60s 正文通常很长，Bark 只发标题和链接；邮件保留完整内容。
                if feed_name == "60s读懂世界":
                    body = "今日新闻内容较长，点击下方链接查看完整内容。"
                else:
                    body = article.summary.strip() or article.title
                    if len(body) > 300:
                        body = body[:300].rstrip() + "…"

                payload = {
                    "device_key": self._device_key,
                    "title": f"{feed_name}｜{article.title[:120]}",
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
                        response_text = response.read().decode("utf-8", errors="replace")
                        if response.status < 200 or response.status >= 300:
                            raise RuntimeError(
                                f"Bark returned HTTP {response.status}: {response_text[:500]}"
                            )
                        try:
                            result = json.loads(response_text) if response_text else {}
                        except json.JSONDecodeError:
                            result = {}
                        if isinstance(result, dict) and result.get("code") not in (None, 200):
                            raise RuntimeError(
                                f"Bark API rejected the push: {response_text[:500]}"
                            )
                        print(f"Bark accepted push: {feed_name} - {article.title}")
                except urllib.error.HTTPError as exc:
                    error_body = exc.read().decode("utf-8", errors="replace")
                    raise RuntimeError(
                        f"Bark HTTP {exc.code}: {error_body[:500]}"
                    ) from exc
                except urllib.error.URLError as exc:
                    raise RuntimeError(f"Bark network error: {exc.reason}") from exc
