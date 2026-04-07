"""Lead Pipeline — orchestrates the full lead generation workflow."""

import logging
import os

from langchain_openai import ChatOpenAI

from agents.icp_agent import generate_icps
from agents.query_agent import generate_queries
from agents.scoring_agent import score_companies
from tools.search import run_searches
from tools.scraper import scrape_urls
from utils.helpers import deduplicate_by_domain

logger = logging.getLogger(__name__)

# Limit URLs sent to the scraper / scorer to keep costs reasonable
_MAX_URLS = 10


def _build_llm() -> ChatOpenAI:
    """Initialise the shared ChatOpenAI instance.

    Reads OPENAI_API_KEY and OPENAI_MODEL from the environment.
    Defaults to gpt-4o-mini for a good cost/quality balance.
    """
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return ChatOpenAI(model=model, temperature=0.3)


async def run_pipeline(business_description: str) -> dict:
    """Execute the full lead generation pipeline.

    Steps:
        1. Generate ICPs from business description (ICP Agent).
        2. Generate search queries from ICPs (Query Agent).
        3. Search each query via Tavily (Search Tool).
        4. Deduplicate results by domain, cap at _MAX_URLS.
        5. Async-scrape all URLs (Scraper Tool).
        6. Score each company against the ICPs (Scoring Agent).
        7. Return ICPs + sorted leads.

    Args:
        business_description: Free-text description of the user's business.

    Returns:
        Dict with keys:
            - 'icps': list of ICP dicts
            - 'queries': list of search query strings
            - 'leads': list of scored lead dicts, sorted by score desc
    """
    llm = _build_llm()

    # ------------------------------------------------------------------ #
    # Step 1 — Generate ICPs                                              #
    # ------------------------------------------------------------------ #
    print("  [1/5] Generating Ideal Customer Profiles...")
    icp_result = generate_icps(business_description, llm)
    icps: list[dict] = icp_result["icps"]

    # ------------------------------------------------------------------ #
    # Step 2 — Generate search queries                                    #
    # ------------------------------------------------------------------ #
    print("  [2/5] Generating search queries...")
    queries: list[str] = generate_queries(icps, llm)

    # ------------------------------------------------------------------ #
    # Step 3 — Run searches                                               #
    # ------------------------------------------------------------------ #
    print(f"  [3/5] Running {len(queries)} searches...")
    raw_results: list[dict] = run_searches(queries)

    # ------------------------------------------------------------------ #
    # Step 4 — Deduplicate and limit                                      #
    # ------------------------------------------------------------------ #
    unique_results = deduplicate_by_domain(raw_results)
    unique_results = unique_results[:_MAX_URLS]
    urls = [r["url"] for r in unique_results]
    print(f"  [4/5] Scraping {len(urls)} unique company URLs...")

    # ------------------------------------------------------------------ #
    # Step 5 — Async scrape                                               #
    # ------------------------------------------------------------------ #
    scraped: list[dict] = await scrape_urls(urls)

    # ------------------------------------------------------------------ #
    # Step 6 — Score leads                                                #
    # ------------------------------------------------------------------ #
    print(f"  [5/5] Scoring {len(scraped)} companies...")
    leads = score_companies(
        business_description=business_description,
        icps=icps,
        scraped_results=scraped,
        llm=llm,
    )

    return {"icps": icps, "queries": queries, "leads": leads}
