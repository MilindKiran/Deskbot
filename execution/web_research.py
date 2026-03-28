"""
web_research.py — Search the web and return text snippets.
Usage: python execution/web_research.py --query "pasta carbonara recipe" --limit 3
Output: {"results": [{"title": "...", "url": "...", "snippet": "..."}], "query": "..."}
"""

import argparse
import json
import sys

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def search_duckduckgo(query: str, limit: int = 3) -> list[dict]:
    """Scrape DuckDuckGo HTML results (no API key needed)."""
    url = "https://html.duckduckgo.com/html/"
    resp = requests.post(url, data={"q": query}, headers=HEADERS, timeout=15)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []

    for result in soup.select(".result")[:limit * 2]:
        title_el   = result.select_one(".result__title")
        snippet_el = result.select_one(".result__snippet")
        link_el    = result.select_one(".result__url")

        if not title_el:
            continue

        title   = title_el.get_text(strip=True)
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""
        url_str = link_el.get_text(strip=True) if link_el else ""

        if title and snippet:
            results.append({"title": title, "url": url_str, "snippet": snippet})
            if len(results) >= limit:
                break

    return results


def fetch_page_text(url: str, max_chars: int = 2000) -> str:
    """Fetch a page and return clean text."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        return text[:max_chars]
    except Exception:
        return ""


def web_research(query: str, limit: int = 3) -> dict:
    results = search_duckduckgo(query, limit)
    return {"results": results, "query": query, "count": len(results)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search the web")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--limit", type=int, default=3, help="Number of results")
    args = parser.parse_args()

    try:
        result = web_research(args.query, args.limit)
        print(json.dumps(result))
        sys.exit(0)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
