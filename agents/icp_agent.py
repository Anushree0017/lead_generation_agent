"""ICP Agent — generates Ideal Customer Profiles from a business description."""

import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from utils.helpers import invoke_with_retry

logger = logging.getLogger(__name__)

_ICP_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "You are a B2B marketing strategist. When given a business description "
                "you output structured JSON and nothing else."
            ),
        ),
        (
            "human",
            """Analyze the following business and generate exactly 3 Ideal Customer Profiles (ICPs).

Business Description:
{business_description}

Return ONLY a valid JSON object matching this schema exactly — no markdown, no extra text:
{{
  "icps": [
    {{
      "segment_name": "<short name for this customer segment>",
      "industry": "<primary industry>",
      "company_size": "<e.g. 10-50 employees, 50-200 employees, 200-1000 employees>",
      "pain_points": ["<pain point 1>", "<pain point 2>", "<pain point 3>"]
    }}
  ]
}}

Rules:
- Produce exactly 3 ICP objects.
- Each ICP must have 3 pain points.
- Be specific and realistic.
- Return only the JSON object.""",
        ),
    ]
)


def generate_icps(business_description: str, llm: ChatOpenAI) -> dict:
    """Generate 3 Ideal Customer Profiles from a business description.

    Args:
        business_description: Free-text description of the user's business.
        llm: Initialised ChatOpenAI instance.

    Returns:
        Dict with key 'icps' containing a list of 3 ICP dicts, each with:
        segment_name, industry, company_size, pain_points.

    Raises:
        ValueError: If the LLM fails to return parseable JSON after retries.
    """
    logger.info("Generating ICPs...")
    chain = _ICP_PROMPT | llm
    result = invoke_with_retry(chain, {"business_description": business_description})

    icps = result.get("icps", [])
    if not icps:
        raise ValueError("ICP Agent returned empty 'icps' list.")

    logger.info(f"Generated {len(icps)} ICPs.")
    return result
