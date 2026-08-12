from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from ziroom_mcp.backends import PlaywrightBackend


def test_filters_open_url_adds_flag_without_losing_filters():
    current = (
        "https://wh.ziroom.com/z/z1-r0/"
        "?p=x1&qwd=%E5%85%89%E8%B0%B7%E5%B9%BF%E5%9C%BA&cp=1500TO2200&isOpen=0"
    )

    opened = PlaywrightBackend._filters_open_url(current)

    assert opened == (
        "https://wh.ziroom.com/z/z1-r0/"
        "?p=x1&qwd=%E5%85%89%E8%B0%B7%E5%B9%BF%E5%9C%BA&cp=1500TO2200&isOpen=1"
    )


def test_filters_open_url_does_not_duplicate_existing_flag():
    current = "https://wh.ziroom.com/z/?isOpen=1&sort=2"

    opened = PlaywrightBackend._filters_open_url(current)

    assert opened == "https://wh.ziroom.com/z/?sort=2&isOpen=1"


@pytest.mark.asyncio
async def test_active_texts_reads_direct_and_parent_group_activation():
    class Container:
        def __init__(self):
            self.selector = ""

        def locator(self, selector: str):
            self.selector = selector
            return "active-links"

    container = Container()
    link_texts = AsyncMock(return_value=["长租1年"])

    with patch.object(PlaywrightBackend, "_link_texts", link_texts):
        selected = await PlaywrightBackend._active_texts(container)

    assert selected == ["长租1年"]
    assert container.selector == "a.active, .opt-type.active > a.opt-name"
    link_texts.assert_awaited_once_with("active-links")
