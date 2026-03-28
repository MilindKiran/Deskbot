# Skill: Get News

## When to use
User asks for news, headlines, what's happening, current events.

## Script
```bash
python execution/get_news.py --category "technology" --limit 3
```

**Output:**
```json
{"headlines":["Headline 1","Headline 2","Headline 3"],"category":"technology","count":3}
```

## Inputs
| Input | Source | Default |
|-------|--------|---------|
| category | User request | `general` |
| limit | Fixed | 3 |

**Categories:** `general`, `technology`, `sports`, `health`, `science`, `business`, `entertainment`

## Workflow
1. Detect category from request (e.g. "tech news" → `technology`).
2. Run script.
3. Summarize top 2 headlines in `speak_text`. Show first in `display_text`.

## Response Format
```json
{
  "action": "run_script",
  "command": "python execution/get_news.py --category \"technology\" --limit 3"
}
```
After result arrives:
```json
{
  "action": "respond",
  "display_text": "Tech News\nOpenAI releases GPT-5",
  "speak_text": "Top tech story: OpenAI releases GPT-5. Also: Apple unveils new chip lineup."
}
```

## Edge Cases
- Missing API key → `"NEWS_API_KEY not configured."`
- No results → `"No news found for that category."`
- Headline too long for display → truncate at 21 chars with `...`
