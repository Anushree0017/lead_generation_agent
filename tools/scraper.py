"""Scraper Tool — async-first website content extractor with sync fallback."""

import asyncio
import logging
from typing import Optional

import aiohttp
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_MAX_CHARS = 2000
_TIMEOUT_SECONDS = 10
_CONCURRENCY_LIMIT = 5
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def scrape_urls(urls: list[str]) -> list[dict]:
    """Scrape multiple URLs concurrently, falling back to sync on async failure.

    Args:
        urls: List of URLs to fetch.

    Returns:
        List of dicts with keys: url, content (str), success (bool).
    """
    semaphore = asyncio.Semaphore(_CONCURRENCY_LIMIT)
    connector = aiohttp.TCPConnector(ssl=False)
    timeout = aiohttp.ClientTimeout(total=_TIMEOUT_SECONDS)

    async with aiohttp.ClientSession(
        headers=_HEADERS, connector=connector, timeout=timeout
    ) as session:
        tasks = [_async_scrape_one(url, session, semaphore) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=False)

    # For any failed async scrape, attempt sync fallback
    final: list[dict] = []
    for result in results:
        if result["success"]:
            final.append(result)
        else:
            logger.debug(f"Async failed for {result['url']}, trying sync fallback.")
            fallback = fallback_scrape(result["url"])
            final.append(fallback)

    return final


def fallback_scrape(url: str) -> dict:
    """Synchronous scraper using requests + BeautifulSoup.

    Args:
        url: URL to fetch.

    Returns:
        Dict with keys: url, content, success.
    """
    try:
        response = requests.get(
            url, timeout=_TIMEOUT_SECONDS, headers=_HEADERS, allow_redirects=True
        )
        response.raise_for_status()
        content = _extract_text(response.text)
        return {"url": url, "content": content, "success": bool(content)}
    except Exception as e:
        logger.warning(f"Sync scrape failed for {url}: {e}")
        return {"url": url, "content": "", "success": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


async def _async_scrape_one(
    url: str, session: aiohttp.ClientSession, semaphore: asyncio.Semaphore
) -> dict:
    """Fetch and extract text from a single URL asynchronously."""
    async with semaphore:
        try:
            async with session.get(url) as response:
                html = await response.text(errors="replace")
                content = _extract_text(html)
                return {"url": url, "content": content, "success": bool(content)}
        except asyncio.TimeoutError:
            logger.warning(f"Timeout: {url}")
            return {"url": url, "content": "", "success": False, "error": "timeout"}
        except Exception as e:
            logger.warning(f"Async scrape error for {url}: {e}")
            return {"url": url, "content": "", "success": False, "error": str(e)}


def _extract_text(html: str) -> str:
    """Extract visible paragraph text from HTML, capped at _MAX_CHARS.

    Strips scripts, styles, navigation, and footer elements before
    collecting paragraph text.

    Args:
        html: Raw HTML string.

    Returns:
        Clean text string up to _MAX_CHARS characters.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove non-content tags
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    # Collect meaningful paragraphs
    paragraphs = [
        p.get_text(separator=" ", strip=True)
        for p in soup.find_all("p")
        if len(p.get_text(strip=True)) > 20  # skip tiny fragments
    ]

    # Also grab heading text for context
    headings = [
        h.get_text(separator=" ", strip=True)
        for h in soup.find_all(["h1", "h2", "h3"])
        if h.get_text(strip=True)
    ]

    combined = " | ".join(headings[:5]) + " " + " ".join(paragraphs)
    return combined.strip()[:_MAX_CHARS]
