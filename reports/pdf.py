"""Renders the standalone HTML report to PDF using a Chromium-based browser."""
from __future__ import annotations

import asyncio
import logging
import os
import sys

from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

_WINDOWS_BROWSER_PATHS = (
    os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
    os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
)

_FOOTER_TEMPLATE = """
<div style="width:100%; font-size:8px; font-family:'Segoe UI', Arial, sans-serif;
            color:#94A3B8; text-align:center; padding:0 9mm;">
  Usability Evaluation Report &nbsp;&middot;&nbsp; Page
  <span class="pageNumber"></span> / <span class="totalPages"></span>
</div>
"""


def _launch_options():
    yield {}
    yield {"channel": "msedge"}
    yield {"channel": "chrome"}
    if os.name == "nt":
        for path in _WINDOWS_BROWSER_PATHS:
            if os.path.isfile(path):
                yield {"executable_path": path}


async def _render_pdf_async(html: str, out_path: str) -> tuple[bool, str]:
    async with async_playwright() as playwright:
        browser = None
        launch_errors = []
        for options in _launch_options():
            try:
                browser = await playwright.chromium.launch(headless=True, **options)
                break
            except Exception as exc:
                first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
                launch_errors.append(f"{options or 'bundled chromium'}: {first_line}")
                logger.warning("PDF browser launch failed for %s: %s", options or "bundled chromium", first_line)
        if browser is None:
            logger.error("No Chromium-based browser available for PDF export")
            return False, (
                "No Chromium-based browser could be launched. Run "
                "'playwright install chromium' or install Microsoft Edge/Google Chrome. "
                f"Details: {'; '.join(launch_errors)}"
            )

        try:
            page = await browser.new_page(viewport={"width": 1240, "height": 1600})
            await page.emulate_media(media="print")
            await page.set_content(html, wait_until="load", timeout=60000)
            await page.evaluate(
                """async () => {
                    if (document.fonts && document.fonts.ready) {
                        await document.fonts.ready;
                    }
                    await Promise.all(Array.from(document.images).map((img) =>
                        img.complete
                            ? Promise.resolve()
                            : new Promise((resolve) => {
                                img.addEventListener("load", resolve, { once: true });
                                img.addEventListener("error", resolve, { once: true });
                            })
                    ));
                }"""
            )
            await page.pdf(
                path=out_path,
                format="A4",
                print_background=True,
                display_header_footer=True,
                header_template="<span></span>",
                footer_template=_FOOTER_TEMPLATE,
                margin={"top": "10mm", "bottom": "12mm", "left": "9mm", "right": "9mm"},
            )
            if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
                return False, "The PDF renderer produced an empty file."
            return True, ""
        finally:
            await browser.close()


def _render_pdf_in_thread(html: str, out_path: str) -> tuple[bool, str]:
    # The Playwright driver is an asyncio subprocess. On Windows, uvicorn with
    # --reload/--workers runs a SelectorEventLoop that cannot spawn subprocesses,
    # so always render on a dedicated loop inside a worker thread.
    if sys.platform == "win32":
        loop = asyncio.ProactorEventLoop()
        try:
            return loop.run_until_complete(_render_pdf_async(html, out_path))
        finally:
            loop.close()
    return asyncio.run(_render_pdf_async(html, out_path))


async def render_pdf_report(html: str, out_path: str) -> tuple[bool, str]:
    """Render a self-contained HTML document to an A4 PDF at ``out_path``.

    Tries Playwright's bundled Chromium first, then installed Microsoft Edge
    and Google Chrome channels. Returns ``(True, "")`` on success or
    ``(False, reason)`` with a human-readable error message.
    """
    try:
        return await asyncio.to_thread(_render_pdf_in_thread, html, out_path)
    except Exception as exc:
        logger.exception("PDF export failed")
        detail = str(exc).strip() or type(exc).__name__
        return False, f"PDF rendering failed: {detail}"
