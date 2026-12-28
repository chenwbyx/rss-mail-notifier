"""配置模块 - RSS 源及相关设置。

新增 RSS 源只需在 ``RSS_FEEDS`` 列表中增加一个字典即可，
程序其他部分无需修改。

每个源包含以下字段：

* ``name`` - 显示名称（用于日志、邮件分组、状态 key）
* ``url`` - RSS/Atom 源地址
* ``category`` - 分类标签（用于整理，不影响运行逻辑）
"""

from __future__ import annotations

RSS_FEEDS: list[dict[str, str]] = [
    # ── 综合技术 ─────────────────────────────────────────
    {
        "name": "阮一峰",
        "url": "https://www.ruanyifeng.com/blog/atom.xml",
        "category": "综合技术",
    },
    # ── 每日新闻 ─────────────────────────────────────────
    {
        "name": "60s读懂世界",
        "url": "https://60s.viki.moe/v2/60s/rss",
        "category": "每日新闻",
    },
]
