# Skill: Append to Google Sheet

## When to use
User wants to log data, record a note, track something.
"Log my weight as 72kg", "Record today's sales as 50000", "Add a row to my sheet"

## Script
```bash
python execution/append_to_sheet.py --rows '[["2026-03-28", "Weight", "72kg"]]'
```

**Output:**
```json
{"success":true,"updated_range":"Sheet1!A5:C5","rows_added":1,"url":"https://docs.google.com/..."}
```

## Inputs
| Input | Source |
|-------|--------|
| rows | JSON array of arrays. Each inner array is one row. |
| sheet_id | From `GOOGLE_SHEET_ID` in .env (optional override) |

**Row format:** Always include date as first column.
Example: `[["2026-03-28", "Category", "Value"]]`

## Confirmation Required
Always confirm before writing.

```json
{
  "action": "ask_confirm",
  "confirm_message": "Log to sheet:\n2026-03-28 Weight 72kg",
  "confirm_command": "python execution/append_to_sheet.py --rows '[[\"2026-03-28\",\"Weight\",\"72kg\"]]'"
}
```

## After Write
```json
{
  "action": "respond",
  "display_text": "Sheet updated\n+1 row logged",
  "speak_text": "Done, I've logged that to your spreadsheet."
}
```

## Edge Cases
- Auth not set up → `"Google credentials not configured."`
- Sheet ID missing → `"GOOGLE_SHEET_ID not set in weatherbot.env."`
- Write failure → report the error from the script
