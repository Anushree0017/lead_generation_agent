# 🎯 Goal

The program takes a business description as input and outputs:

1. Ideal Customer Profiles (ICPs)
2. Relevant companies (leads)
3. A score + reasoning for each lead

---

# 🧱 Tech Stack

* Python 3.11+
* LangChain
* OpenAI (Chat models)
* asyncio + aiohttp (for async scraping)
* requests + BeautifulSoup (fallback scraping)
* dotenv (for API keys)

---

# 📁 Project Structure

Create the following structure:

project/
│
├── agents/
│   ├── icp_agent.py
│   ├── query_agent.py
│   ├── scoring_agent.py
│
├── tools/
│   ├── search.py
│   ├── scraper.py
│
├── pipelines/
│   ├── lead_pipeline.py
│
├── utils/
│   ├── helpers.py
│
├── main.py
├── requirements.txt
├── .env.example

---

# ⚙️ Functional Requirements

## 1. ICP Agent (agents/icp_agent.py)

Input: business description (string)

Output (JSON):

* 3 ICPs
* each ICP contains:

  * segment name
  * industry
  * company size
  * pain points

Use a structured prompt and enforce JSON output.

---

## 2. Query Generator Agent (agents/query_agent.py)

Input: ICPs

Output:

* 3–5 Google-style search queries per ICP

Example:
"top Shopify brands in India"
"fast growing ecommerce startups USA"

---

## 3. Search Tool (tools/search.py)

Implement a function:
search_companies(query: str) -> list

Use Tavily API (or mock if no key is provided).

Return:
[
{
"title": "...",
"url": "...",
"snippet": "..."
}
]

---

## 4. Scraper Tool (tools/scraper.py)

Two layers:

### A. Async scraper (primary)

* Use aiohttp
* Fetch multiple URLs concurrently

### B. Fallback scraper

* requests + BeautifulSoup

Extract:

* visible paragraph text
* limit to ~2000 characters

---

## 5. Lead Pipeline (pipelines/lead_pipeline.py)

This is the orchestrator.

Flow:

1. Generate ICPs
2. Generate search queries
3. Run search for each query
4. Collect and deduplicate URLs
5. Async scrape all URLs
6. Pair each URL with scraped content
7. Send to scoring agent

IMPORTANT:

* Use asyncio.gather for scraping
* Limit concurrency (e.g., semaphore = 5)

---

## 6. Scoring Agent (agents/scoring_agent.py)

Input:

* business description
* ICPs
* company content

Output (JSON):
{
"company": "...",
"score": 1-10,
"reason": "...",
"matched_icp": "..."
}

---

## 7. CLI Interface (main.py)

* Prompt user:
  "Describe your business: "

* Run pipeline

* Print clean output:

  * ICPs
  * Top 5 leads sorted by score

Format nicely for terminal (use indentation, separators)

---

# ⚡ Async Requirements

* Use asyncio.run() in main
* Scraping must be concurrent
* Add timeout handling
* Handle failures gracefully

---

# 🧠 Prompting Rules

* Always request JSON outputs from LLM
* Add basic validation (try/except json.loads)
* Retry once if parsing fails

---

# 🧹 Code Quality Requirements

* Modular functions (no giant files)
* Type hints everywhere
* Docstrings for all public functions
* Logging (basic print statements are fine)
* Avoid hardcoding API keys

---

# 🔐 Environment Variables

Use:
OPENAI_API_KEY=
TAVILY_API_KEY=

Provide a .env.example file.

---

# 📦 requirements.txt

Include all dependencies.

---

# 🚫 Explicit Constraints

* Do NOT build a FastAPI or Flask app
* Do NOT use a database
* Do NOT use vector DB / embeddings
* Do NOT over-engineer

Keep it simple but clean.

---

# ✅ Expected Outcome

Running:

python main.py

Should:

1. Ask for business input
2. Run full pipeline
3. Print:

   * ICPs
   * Leads with scores + reasons

---

# ⭐ Bonus 

* Deduplicate domains (not just URLs)
* Limit results to top 10 sites
* Sort leads by score

---

Focus on clarity, correctness, and simplicity over cleverness.
