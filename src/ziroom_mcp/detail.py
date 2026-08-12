"""Adapter for the reusable Ziroom listing-detail crawler skill."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import ModuleType
from typing import Any
from zoneinfo import ZoneInfo


class SkillDetailCrawler:
    """Load and call the crawler bundled with the ziroom-house-report skill."""

    def __init__(self, script_path: str | Path | None = None):
        self.script_path = Path(script_path).expanduser() if script_path else None
        self._module: ModuleType | None = None

    def crawl(
        self,
        url: str,
        *,
        timeout_seconds: int = 30,
        retries: int = 4,
        timezone: str = "Asia/Shanghai",
        include_report: bool = True,
    ) -> dict[str, Any]:
        if not 1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds 必须在 1 到 120 之间")
        if not 1 <= retries <= 10:
            raise ValueError("retries 必须在 1 到 10 之间")

        try:
            tz = ZoneInfo(timezone)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"无效时区：{timezone}") from exc

        crawler = self._load_module()
        normalized_url, listing_id = crawler.validate_url(url)
        session, html = crawler.fetch_listing(
            normalized_url, timeout_seconds, retries
        )
        listing = crawler.parse_listing(
            normalized_url, listing_id, html, session, timeout_seconds
        )
        fetched_at = crawler.datetime.now(tz)
        return {
            "listing_id": listing_id,
            "url": normalized_url,
            "fetched_at": fetched_at.isoformat(),
            "listing": listing,
            "report_markdown": (
                crawler.render_report(listing, fetched_at) if include_report else None
            ),
        }

    def _load_module(self) -> ModuleType:
        if self._module is not None:
            return self._module

        script = self._resolve_script()
        spec = importlib.util.spec_from_file_location(
            "ziroom_house_report_crawler", script
        )
        if spec is None or spec.loader is None:
            raise RuntimeError(f"无法加载详情抓取脚本：{script}")
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except SystemExit as exc:
            raise RuntimeError(str(exc)) from exc
        self._module = module
        return module

    def _resolve_script(self) -> Path:
        configured = os.getenv("ZIROOM_DETAIL_CRAWLER")
        candidates = [
            self.script_path,
            Path(configured).expanduser() if configured else None,
            Path(__file__).resolve().parents[3]
            / "get_ziroom_information"
            / "ziroom-house-report"
            / "scripts"
            / "crawl_ziroom.py",
            Path.cwd().parent
            / "get_ziroom_information"
            / "ziroom-house-report"
            / "scripts"
            / "crawl_ziroom.py",
        ]
        for candidate in candidates:
            if candidate and candidate.is_file():
                return candidate.resolve()
        raise RuntimeError(
            "未找到 ziroom-house-report 抓取脚本；请设置环境变量 "
            "ZIROOM_DETAIL_CRAWLER 指向 scripts/crawl_ziroom.py"
        )
