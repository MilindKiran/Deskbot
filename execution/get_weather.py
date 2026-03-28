"""
get_weather.py — Fetch current weather for a city.
Usage: python execution/get_weather.py --city "Hyderabad"
Output: {"temp": 28, "condition": "Sunny", "humidity": 65, "city": "Hyderabad"}
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")


def get_weather(city: str) -> dict:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return {"error": "OPENWEATHER_API_KEY not set in .env"}

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}

    resp = requests.get(url, params=params, timeout=10)
    if resp.status_code == 404:
        return {"error": f"City not found: {city}"}
    resp.raise_for_status()

    data = resp.json()
    return {
        "city":      data["name"],
        "temp":      round(data["main"]["temp"]),
        "feels_like": round(data["main"]["feels_like"]),
        "condition": data["weather"][0]["main"],
        "description": data["weather"][0]["description"].capitalize(),
        "humidity":  data["main"]["humidity"],
        "wind_kph":  round(data["wind"]["speed"] * 3.6, 1),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Get current weather")
    parser.add_argument("--city", default=os.getenv("DEFAULT_CITY", "Hyderabad"), help="City name")
    args = parser.parse_args()

    try:
        result = get_weather(args.city)
        print(json.dumps(result))
        sys.exit(0 if "error" not in result else 1)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
