from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .emulation import ViewportConfig


def _require_playwright() -> Any:
    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:  # pragma: no cover - depends on local env
        raise RuntimeError(
            "Playwright is required. Install dependencies with `pip install -e .` "
            "and then run `playwright install chromium`."
        ) from exc
    return async_playwright


@dataclass(slots=True)
class ChromiumHarness:
    """Owns the Playwright/Chromium lifecycle for capture runs."""

    headless: bool = True
    slow_mo_ms: int | None = None
    launch_args: list[str] | None = None

    _playwright: Any = None
    _browser: Any = None

    async def __aenter__(self) -> "ChromiumHarness":
        await self.start()
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.close()

    async def start(self) -> None:
        if self._browser is not None:
            return
        async_playwright = _require_playwright()
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo_ms,
            args=self.launch_args or [],
        )

    async def close(self) -> None:
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None

    @property
    def browser(self) -> Any:
        if self._browser is None:
            raise RuntimeError("ChromiumHarness.start() must be called before use")
        return self._browser

    async def new_context(self, viewport: ViewportConfig, **overrides: Any) -> Any:
        options = viewport.context_options()
        options.update(overrides)
        return await self.browser.new_context(**options)

    async def open_page(
        self,
        url: str,
        *,
        viewport: ViewportConfig,
        wait_until: str = "networkidle",
        timeout_ms: int | None = 30_000,
        context_overrides: dict[str, Any] | None = None,
    ) -> Any:
        """Create a fresh context and navigate to a page.

        The returned page owns its context. Callers can close `page.context` when
        finished, or simply close the browser harness.
        """

        context = await self.new_context(viewport, **(context_overrides or {}))
        page = await context.new_page()
        await page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        return page

    async def new_cdp_session(self, page: Any) -> Any:
        return await page.context.new_cdp_session(page)
