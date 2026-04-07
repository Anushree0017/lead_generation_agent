"""Search Tool — wraps Tavily API to find company URLs for a given query."""

import logging
import os

logger = logging.getLogger(__name__)

# Number of results to request per query
_MAX_RESULTS = 5


def search_companies(query: str) -> list[dict]:
    """Search for companies matching a query using Tavily.

    Falls back to a mock result set when TAVILY_API_KEY is not set.

    Args:
        query: Google-style search string.

    Returns:
        List of dicts, each with keys: title, url, snippet.
    """
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        logger.warning("TAVILY_API_KEY not set — using mock search results.")
        return _mock_search(query)

    try:
        from tavily import TavilyClient  # type: ignore

        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            max_results=_MAX_RESULTS,
            search_depth="basic",
        )
        results = response.get("results", [])
        logger.info(f"Tavily returned {len(results)} results for: '{query}'")
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", ""),
            }
            for r in results
            if r.get("url")
        ]
    except Exception as e:
        logger.error(f"Tavily search failed for '{query}': {e}")
        return []


def run_searches(queries: list[str]) -> list[dict]:
    """Run multiple search queries and return all results.

    Args:
        queries: List of search query strings.

    Returns:
        Flat list of search result dicts (title, url, snippet).
    """
    all_results: list[dict] = []
    for query in queries:
        results = search_companies(query)
        all_results.extend(results)
    logger.info(f"Total search results collected: {len(all_results)}")
    return all_results


def _mock_search(query: str) -> list[dict]:
    """Return placeholder results when no API key is available."""
    return [
        {
            "title": f"Mock Company for: {query}",
            "url": "https://example.com",
            "snippet": "This is a mock result. Set TAVILY_API_KEY to get real data.",
        }
    ]
