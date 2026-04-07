"""CLI entry point for the Lead Generation Pipeline."""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

# Load .env before any other imports that read env vars
load_dotenv()

from pipelines.lead_pipeline import run_pipeline  # noqa: E402

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.WARNING,
    format="%(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Output directory
# ---------------------------------------------------------------------------

_OUTPUTS_DIR = Path(__file__).parent / "outputs"

_SEP = "-" * 60


# ---------------------------------------------------------------------------
# File writers — one per agent output + one formatted report
# ---------------------------------------------------------------------------


def _write_icps(icps: list[dict], out_dir: Path) -> Path:
    """Write ICP Agent output to outputs/icps.json."""
    path = out_dir / "icps.json"
    path.write_text(
        json.dumps({"icps": icps}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def _write_queries(queries: list[str], out_dir: Path) -> Path:
    """Write Query Agent output to outputs/queries.json."""
    path = out_dir / "queries.json"
    path.write_text(
        json.dumps({"queries": queries}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def _write_leads(leads: list[dict], out_dir: Path) -> Path:
    """Write Scoring Agent output to outputs/leads.json."""
    path = out_dir / "leads.json"
    path.write_text(
        json.dumps({"leads": leads}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def _write_report(
    business_description: str,
    icps: list[dict],
    leads: list[dict],
    out_dir: Path,
    top_n: int = 5,
) -> Path:
    """Write a human-readable summary report to outputs/report.txt."""
    lines: list[str] = []

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines += [
        "=" * 60,
        "  LEAD GENERATION PIPELINE — REPORT",
        f"  Generated: {timestamp}",
        "=" * 60,
        "",
        "BUSINESS DESCRIPTION",
        _SEP,
        business_description,
        "",
    ]

    # ICPs
    lines += ["IDEAL CUSTOMER PROFILES", _SEP]
    for i, icp in enumerate(icps, 1):
        lines.append(f"\n[{i}] {icp.get('segment_name', 'Unknown')}")
        lines.append(f"    Industry     : {icp.get('industry', '-')}")
        lines.append(f"    Company Size : {icp.get('company_size', '-')}")
        pain_points = icp.get("pain_points", [])
        if pain_points:
            lines.append("    Pain Points  :")
            for pp in pain_points:
                lines.append(f"      - {pp}")
    lines.append("")

    # Leads
    top_leads = sorted(leads, key=lambda x: x.get("score", 0), reverse=True)[:top_n]
    lines += [f"TOP {top_n} LEADS  (sorted by score)", _SEP]
    if not top_leads:
        lines.append("  No leads found.")
    else:
        for i, lead in enumerate(top_leads, 1):
            score = lead.get("score", 0)
            lines.append(f"\n[{i}] {lead.get('company', 'Unknown')}")
            lines.append(f"    URL         : {lead.get('url', '-')}")
            lines.append(f"    Score       : {score}/10")
            lines.append(f"    Matched ICP : {lead.get('matched_icp', '-')}")
            lines.append(f"    Reason      : {lead.get('reason', '-')}")

    lines += ["", "=" * 60]

    path = out_dir / "report.txt"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


async def _main() -> None:
    print("\nLEAD GENERATION PIPELINE")
    print(_SEP)

    if not os.getenv("OPENAI_API_KEY"):
        print("\nERROR: OPENAI_API_KEY is not set.")
        print("Copy .env.example to .env and add your keys.")
        sys.exit(1)

    if not os.getenv("TAVILY_API_KEY"):
        print("WARNING: TAVILY_API_KEY not set — mock search results will be used.")

    business_description = input("\nDescribe your business:\n> ").strip()
    if not business_description:
        print("ERROR: Business description cannot be empty.")
        sys.exit(1)

    print("\nRunning pipeline — this may take 30-90 seconds...\n")

    try:
        results = await run_pipeline(business_description)
    except Exception as e:
        logger.exception("Pipeline failed.")
        print(f"\nERROR: Pipeline failed — {e}")
        sys.exit(1)

    # Create outputs directory
    _OUTPUTS_DIR.mkdir(exist_ok=True)

    # Save each agent's output + report
    p_icps    = _write_icps(results["icps"], _OUTPUTS_DIR)
    p_queries = _write_queries(results["queries"], _OUTPUTS_DIR)
    p_leads   = _write_leads(results["leads"], _OUTPUTS_DIR)
    p_report  = _write_report(
        business_description, results["icps"], results["leads"], _OUTPUTS_DIR
    )

    print(f"  Saved: {p_icps.relative_to(Path.cwd()) if p_icps.is_relative_to(Path.cwd()) else p_icps}")
    print(f"  Saved: {p_queries.relative_to(Path.cwd()) if p_queries.is_relative_to(Path.cwd()) else p_queries}")
    print(f"  Saved: {p_leads.relative_to(Path.cwd()) if p_leads.is_relative_to(Path.cwd()) else p_leads}")
    print(f"  Saved: {p_report.relative_to(Path.cwd()) if p_report.is_relative_to(Path.cwd()) else p_report}")
    print(f"\n{_SEP}")
    print("COMPLETED")
    print(_SEP)


if __name__ == "__main__":
    asyncio.run(_main())
