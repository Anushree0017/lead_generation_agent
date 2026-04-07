"""Query Agent — generates search queries from Ideal Customer Profiles."""

import json
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from utils.helpers import invoke_with_retry

logger = logging.getLogger(__name__)

_QUERY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "You are a B2B sales researcher who crafts precise Google-style search "
                "queries to find companies matching a given customer profile. "
                "You output only structured JSON."
            ),
        ),
        (
            "human",
            """Given the following Ideal Customer Profiles (ICPs), generate 3 to 5 search queries per ICP
to find real companies that match each profile.

ICPs:
{icps_json}

Return ONLY a valid JSON object — no markdown, no extra text:
{{
  "queries": [
    "<search query 1>",
    "<search query 2>",
    "..."
  ]
}}

Guidelines:
- Produce 3–5 queries per ICP (9–15 queries total).
- Queries should be Google-style: specific, actionable, and likely to surface company websites.
- Include industry terms, geographic modifiers, and size indicators where relevant.
- Example queries: "top Shopify brands in India 2024", "fast growing ecommerce startups USA seed funding"
- Return only the JSON object.""",
        ),
    ]
)


def generate_queries(icps: list[dict], llm: ChatOpenAI) -> list[str]:
    """Generate Google-style search queries for each ICP.

    Args:
        icps: List of ICP dicts (output of generate_icps).
        llm: Initialised ChatOpenAI instance.

    Returns:
        Flat list of search query strings (9–15 total).

    Raises:
        ValueError: If the LLM fails to return parseable JSON after retries.
    """
    logger.info("Generating search queries...")
    chain = _QUERY_PROMPT | llm
    icps_json = json.dumps(icps, indent=2)
    result = invoke_with_retry(chain, {"icps_json": icps_json})

    queries = result.get("queries", [])
    if not queries:
        raise ValueError("Query Agent returned empty 'queries' list.")

    logger.info(f"Generated {len(queries)} search queries.")
    return queries
