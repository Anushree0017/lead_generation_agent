"""Scoring Agent — scores a company as a lead and matches it to an ICP."""

import json
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from utils.helpers import invoke_with_retry

logger = logging.getLogger(__name__)

_SCORING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "You are a B2B lead qualification expert. "
                "You evaluate companies as sales leads and return structured JSON scores."
            ),
        ),
        (
            "human",
            """Score the following company as a potential lead for the business described below.

--- BUSINESS DESCRIPTION ---
{business_description}

--- OUR IDEAL CUSTOMER PROFILES ---
{icps_json}

--- COMPANY TO EVALUATE ---
URL: {url}

Website Content:
{company_content}

Task:
1. Read the company content carefully.
2. Determine how well this company matches any of our ICPs.
3. Assign a score from 1 (poor fit) to 10 (perfect fit).

Return ONLY a valid JSON object — no markdown, no extra text:
{{
  "company": "<company name extracted from content, or domain if unclear>",
  "score": <integer 1–10>,
  "reason": "<2–3 sentence explanation referencing specific ICP criteria>",
  "matched_icp": "<segment_name of the best matching ICP, or 'None' if no match>"
}}""",
        ),
    ]
)


def score_company(
    business_description: str,
    icps: list[dict],
    url: str,
    company_content: str,
    llm: ChatOpenAI,
) -> dict:
    """Score a single company as a lead using the LLM.

    Args:
        business_description: The user's business description.
        icps: List of ICP dicts.
        url: The company's URL.
        company_content: Scraped text from the company website.
        llm: Initialised ChatOpenAI instance.

    Returns:
        Dict with keys: company, score (int), reason, matched_icp.
    """
    logger.info(f"Scoring: {url}")

    if not company_content.strip():
        logger.warning(f"No content for {url}, assigning score 0.")
        return {
            "company": _domain_from_url(url),
            "score": 0,
            "reason": "No website content could be retrieved for this company.",
            "matched_icp": "None",
            "url": url,
        }

    chain = _SCORING_PROMPT | llm
    result = invoke_with_retry(
        chain,
        {
            "business_description": business_description,
            "icps_json": json.dumps(icps, indent=2),
            "url": url,
            "company_content": company_content[:2000],
        },
    )
    result["url"] = url
    return result


def score_companies(
    business_description: str,
    icps: list[dict],
    scraped_results: list[dict],
    llm: ChatOpenAI,
) -> list[dict]:
    """Score a list of scraped company pages.

    Args:
        business_description: The user's business description.
        icps: List of ICP dicts.
        scraped_results: List of dicts with 'url' and 'content' keys.
        llm: Initialised ChatOpenAI instance.

    Returns:
        List of scored lead dicts, sorted by score descending.
    """
    leads: list[dict] = []
    for item in scraped_results:
        try:
            lead = score_company(
                business_description=business_description,
                icps=icps,
                url=item["url"],
                company_content=item.get("content", ""),
                llm=llm,
            )
            leads.append(lead)
        except Exception as e:
            logger.error(f"Scoring failed for {item['url']}: {e}")
            leads.append(
                {
                    "company": _domain_from_url(item["url"]),
                    "score": 0,
                    "reason": f"Scoring error: {e}",
                    "matched_icp": "None",
                    "url": item["url"],
                }
            )

    leads.sort(key=lambda x: x.get("score", 0), reverse=True)
    return leads


def _domain_from_url(url: str) -> str:
    """Extract a readable name from a URL."""
    from urllib.parse import urlparse
    try:
        domain = urlparse(url).netloc
        return domain.replace("www.", "") if domain else url
    except Exception:
        return url
