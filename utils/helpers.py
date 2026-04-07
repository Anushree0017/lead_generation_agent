"""Shared utility functions for the lead generation pipeline."""

import json
import logging
import re
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def extract_domain(url: str) -> str:
    """Extract the root domain from a URL for deduplication.

    Args:
        url: Full URL string.

    Returns:
        Domain string (e.g., 'example.com').
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        # Strip 'www.' prefix
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return url


def deduplicate_by_domain(results: list[dict]) -> list[dict]:
    """Remove duplicate entries sharing the same domain.

    Args:
        results: List of dicts, each containing a 'url' key.

    Returns:
        Deduplicated list keeping the first occurrence of each domain.
    """
    seen_domains: set[str] = set()
    unique: list[dict] = []
    for item in results:
        domain = extract_domain(item.get("url", ""))
        if domain and domain not in seen_domains:
            seen_domains.add(domain)
            unique.append(item)
    return unique


def strip_code_fences(text: str) -> str:
    """Remove markdown code fences (```json ... ```) from LLM output.

    Args:
        text: Raw LLM response string.

    Returns:
        Clean string ready for json.loads.
    """
    text = text.strip()
    # Match ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    return text


def parse_json_response(raw: str) -> dict:
    """Parse a JSON string from an LLM response with code-fence stripping.

    Args:
        raw: Raw string from LLM.

    Returns:
        Parsed Python dict.

    Raises:
        ValueError: If JSON cannot be parsed.
    """
    cleaned = strip_code_fences(raw)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON parse error: {e}\nRaw text:\n{cleaned[:500]}")


def invoke_with_retry(chain, inputs: dict, retries: int = 1) -> dict:
    """Invoke a LangChain chain and parse JSON output, retrying on parse failure.

    Args:
        chain: A LangChain Runnable (prompt | llm).
        inputs: Dict of template variables.
        retries: Number of extra attempts after the first failure.

    Returns:
        Parsed JSON dict from LLM response.

    Raises:
        ValueError: If all attempts fail.
    """
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = chain.invoke(inputs)
            return parse_json_response(response.content)
        except ValueError as e:
            last_error = e
            if attempt < retries:
                logger.warning(f"Attempt {attempt + 1} failed, retrying... ({e})")
    raise ValueError(f"All {retries + 1} attempts failed. Last error: {last_error}")
