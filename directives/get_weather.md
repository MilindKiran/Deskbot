# Skill: Get Weather

## When to use
User asks about weather, temperature, humidity, conditions in any city.

## Script
```bash
python execution/get_weather.py --city "CityName"
```

**Output:**
```json
{"city":"Hyderabad","temp":28,"feels_like":30,"condition":"Sunny","description":"clear sky","humidity":65,"wind_kph":12}
```

## Inputs
| Input | Source | Default |
|-------|--------|---------|
| city | User request | `DEFAULT_CITY` from .env |

## Workflow
1. Extract city from request. If none → use DEFAULT_CITY.
2. Run script.
3. Parse JSON. Build response.

## Response Format
```json
{
  "action": "run_script",
  "command": "python execution/get_weather.py --city \"Hyderabad\""
}
```
After result arrives:
```json
{
  "action": "respond",
  "display_text": "Hyderabad\n28°C, Sunny\n65% humidity",
  "speak_text": "It's 28 degrees and sunny in Hyderabad. Feels like 30, humidity at 65%."
}
```

## Edge Cases
- City not found (404) → `"Couldn't find weather for that city."`
- Missing API key → `"OPENWEATHER_API_KEY not configured."`
- Network error → `"Weather service unavailable."`
