from __future__ import annotations

import asyncio
import concurrent.futures
import datetime
import sys
from typing import TYPE_CHECKING

from playwright.async_api import async_playwright

if TYPE_CHECKING:
    from main import PdfRequest

# ---------------------------------------------------------------------------
# Margin mapping (mm)
# ---------------------------------------------------------------------------

_MARGIN_MM: dict[str, int] = {
    "None": 0,
    "Narrow": 10,
    "Normal": 20,
    "Wide": 30,
}

# Minimum bottom margin when a footer is rendered (so it isn't clipped)
_FOOTER_BOTTOM_MIN_MM = 15


def _margin_value(settings: "PdfRequest") -> dict[str, str]:
    """Return a Playwright margin dict (all values as '…mm' strings)."""
    mm = _MARGIN_MM.get(settings.pdfMargin, 20)
    top = f"{mm}mm"
    left = f"{mm}mm"
    right = f"{mm}mm"

    needs_footer = (
        settings.showPageNumbers or settings.showAuthor or settings.showGeneratedDate
    )
    if needs_footer:
        bottom_mm = max(mm, _FOOTER_BOTTOM_MIN_MM)
        bottom = f"{bottom_mm}mm"
    else:
        bottom = f"{mm}mm"

    return {"top": top, "bottom": bottom, "left": left, "right": right}


# ---------------------------------------------------------------------------
# Footer template builder
# ---------------------------------------------------------------------------

_FOOTER_STYLE = (
    "margin: 0; padding: 0 16px; width: 100%; box-sizing: border-box; "
    "display: flex; align-items: center; justify-content: space-between; "
    "font-size: 8px; color: #888; font-family: sans-serif; line-height: 1;"
)


def _page_number_html(fmt: str) -> str:
    if fmt == "Page N":
        return 'Page <span class="pageNumber"></span>'
    if fmt == "N / Total":
        return '<span class="pageNumber"></span> / <span class="totalPages"></span>'
    # plain "N"
    return '<span class="pageNumber"></span>'


def _build_footer_template(settings: "PdfRequest") -> str:
    """
    Build an HTML footer template for Playwright's display_header_footer.

    Playwright replaces <span class="pageNumber"> and <span class="totalPages">
    with live values at render time.  The template must be valid standalone HTML
    with inline styles only (external CSS is not loaded for header/footer).
    """
    needs_footer = (
        settings.showPageNumbers or settings.showAuthor or settings.showGeneratedDate
    )
    if not needs_footer:
        return "<span></span>"

    # Build left-slot content
    meta_parts: list[str] = []
    if settings.showAuthor and settings.author:
        meta_parts.append(settings.author)
    if settings.showGeneratedDate:
        meta_parts.append(datetime.date.today().isoformat())
    left_html = " · ".join(meta_parts) if meta_parts else ""

    # Build page-number slot content
    page_num_html = _page_number_html(settings.pageNumberFormat) if settings.showPageNumbers else ""

    # Determine which slot gets page numbers
    pos = settings.pageNumberPosition
    if pos == "Bottom Left":
        left_slot = page_num_html
        center_slot = left_html
        right_slot = ""
    elif pos == "Bottom Right":
        left_slot = left_html
        center_slot = ""
        right_slot = page_num_html
    else:  # Bottom Center (default)
        left_slot = left_html
        center_slot = page_num_html
        right_slot = ""

    return (
        f'<div style="{_FOOTER_STYLE}">'
        f'<span style="flex:1;text-align:left">{left_slot}</span>'
        f'<span style="flex:1;text-align:center">{center_slot}</span>'
        f'<span style="flex:1;text-align:right">{right_slot}</span>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Page format helper
# ---------------------------------------------------------------------------

# Playwright accepts 'A4', 'Letter', 'A5' directly as named formats.
# For landscape we pass `landscape=True`; the named format already covers both
# dimensions in Playwright's understanding.

_VALID_FORMATS = {"A4", "Letter", "A5"}


def _page_format(settings: "PdfRequest") -> str:
    return settings.pageSize if settings.pageSize in _VALID_FORMATS else "A4"


# ---------------------------------------------------------------------------
# Main PDF generation function
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Playwright runner (must execute in a thread with a ProactorEventLoop on Windows)
# ---------------------------------------------------------------------------

async def _run_playwright(settings: "PdfRequest") -> bytes:
    """Core Playwright coroutine — must run inside a ProactorEventLoop on Windows."""
    footer_template = _build_footer_template(settings)
    needs_footer = (
        settings.showPageNumbers or settings.showAuthor or settings.showGeneratedDate
    )
    margin = _margin_value(settings)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Load the pre-built HTML and wait for fonts / SVG data URIs to settle
        await page.set_content(settings.html, wait_until="networkidle")

        pdf_bytes = await page.pdf(
            format=_page_format(settings),
            landscape=(settings.orientation == "landscape"),
            print_background=True,
            margin=margin,
            display_header_footer=needs_footer,
            header_template="<span></span>",  # required placeholder when display_header_footer=True
            footer_template=footer_template,
        )

        await browser.close()

    return pdf_bytes


def _run_in_thread(settings: "PdfRequest") -> bytes:
    """
    Run Playwright inside a dedicated thread that owns a fresh ProactorEventLoop.

    Uvicorn on Windows defaults to SelectorEventLoop, which cannot spawn
    subprocesses (required by Playwright to launch Chromium).  By executing
    in a new thread we can create an explicit ProactorEventLoop without
    touching uvicorn's loop at all.
    """
    if sys.platform == "win32":
        loop = asyncio.ProactorEventLoop()
    else:
        loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_run_playwright(settings))
    finally:
        loop.close()
        asyncio.set_event_loop(None)


async def generate_pdf(settings: "PdfRequest") -> bytes:
    """Dispatch PDF generation to a thread with a compatible event loop."""
    running_loop = asyncio.get_running_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        pdf_bytes = await running_loop.run_in_executor(executor, _run_in_thread, settings)
    return pdf_bytes
