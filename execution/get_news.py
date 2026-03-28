"""
get_news.py — Fetch top headlines.
Usage: python execution/get_news.py --category technology --limit 5
Output: {"headlines": ["...", "..."], "category": "technology", "count": 5}
"""

import argparse
import json
import os
import sys

import requests
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")

VALID_CATEGORIES = {
    "business", "entertainment", "general", "health",
    "science", "sports", "technology",
}


def get_news(category: str = "general", limit: int = 5) -> dict:
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        return {"error": "NEWS_API_KEY not set in .env"}

    category = category.lower()
    if category not in VALID_CATEGORIES:
        category = "general"

    url = "https://newsapi.org/v2/top-headlines"
    params = {
        "apiKey":   api_key,
        "category": category,
        "language": "en",
        "pageSize": min(limit, 10),
    }

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "ok":
        return {"error": data.get("message", "News API error")}

    headlines = [
        article["title"]
        for article in data.get("articles", [])
        if article.get("title") and article["title"] != "[Removed]"
    ][:limit]

    return {"headlines": headlines, "category": category, "count": len(headlines)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Get top news headlines")
    parser.add_argument("--category", default="general", help="News category")
    parser.add_argument("--limit",    type=int, default=5, help="Number of headlines")
    args = parser.parse_args()

    try:
        result = get_news(args.category, args.limit)
        print(json.dumps(result))
        sys.exit(0 if "error" not in result else 1)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
