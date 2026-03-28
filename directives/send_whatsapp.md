# Skill: Send WhatsApp

## When to use
User wants to send a WhatsApp message to a contact.
"Message John I'll be late", "Tell Priya the meeting is at 3"

## Script
```bash
python execution/send_whatsapp.py --to "John" --message "I'll be late by 10 mins"
```

**Output:**
```json
{"delivered":true,"message_id":"wamid.xxx","to":"+91xxxxxxxxxx"}
```

## Inputs
| Input | Source |
|-------|--------|
| to | Contact name or phone number |
| message | Full message text |

## Confirmation Required — ALWAYS
Sending messages is irreversible. Always use `ask_confirm`.

**confirm_message must show both recipient AND message preview:**
```json
{
  "action": "ask_confirm",
  "confirm_message": "To John:\n\"I'll be late 10min\"",
  "confirm_command": "python execution/send_whatsapp.py --to \"John\" --message \"I'll be late by 10 mins\""
}
```

## After Delivery
```json
{
  "action": "respond",
  "display_text": "Sent to John ✓",
  "speak_text": "Message sent to John."
}
```

## Contact Resolution
- Contacts in `data/contacts.json`
- Format: `{"john": "+919xxxxxxxxx", "priya": "+918xxxxxxxxx"}`
- If contact not found → "I don't have John's number. What is it?"

## Edge Cases
- Delivery failure → `"Message failed to send."`
- Contact not found → ask for number, do not guess
- Missing credentials → `"WhatsApp API not configured."`
- Message too long (>1600 chars) → truncate and mention it
