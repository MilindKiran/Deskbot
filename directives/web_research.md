# Skill: Web Research

## When to use
User asks a question that needs a current answer not covered by other skills.
Use as fallback when no dedicated script exists.

Examples: "What's the price of iPhone 15?", "Who won the last IPL?", "What time is sunrise today?"

## Script
```bash
python execution/web_research.py --query "iPhone 15 price in India" --limit 3
```

**Output:**
```json
{"results":[{"title":"...","url":"...","snippet":"..."}],"query":"...","count":3}
```

## Inputs
| Input | Source | Default |
|-------|--------|---------|
| query | User request (rephrase as a clean search query) | — |
| limit | Fixed | 3 |

## Workflow
1. Rephrase user's question as a short, clear search query.
2. Run script.
3. Extract the key fact from the top snippet.
4. Synthesize a one-sentence answer.

## Response Format
```json
{
  "action": "run_script",
  "command": "python execution/web_research.py --query \"iPhone 15 price India 2024\" --limit 3"
}
```
After result arrives:
```json
{
  "action": "respond",
  "display_text": "iPhone 15\nFrom ₹79,900 (India)",
  "speak_text": "The iPhone 15 starts at around 79,900 rupees in India."
}
```

## Edge Cases
- No results → `"Couldn't find anything for that query."`
- Ambiguous query → ask user to clarify before searching
- Sensitive/harmful query → refuse politely
