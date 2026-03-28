# Skill: Smart Home Control

## When to use
User wants to control a light, fan, switch, or smart device.
"Turn on the AC", "Switch off bedroom light", "Toggle the fan"

## Script
```bash
python execution/smart_home.py --device "living room light" --action "turn on"
```

**Output:**
```json
{"device":"light.living_room","action":"turn_on","state":"on","success":true}
```

## Inputs
| Input | Source |
|-------|--------|
| device | User request (natural name, resolved via data/device_map.json) |
| action | `turn on`, `turn off`, or `toggle` |

## Confirmation Required — ALWAYS
Controlling physical devices is irreversible. Always use `ask_confirm`.

```json
{
  "action": "ask_confirm",
  "confirm_message": "Turn off bedroom\nlight?",
  "confirm_command": "python execution/smart_home.py --device \"bedroom light\" --action \"turn off\""
}
```

## After Approval
```json
{
  "action": "respond",
  "display_text": "Bedroom Light\nTurned off ✓",
  "speak_text": "Done, bedroom light is off."
}
```

## Device Map
- Devices are in `data/device_map.json`
- Format: `{"bedroom light": "light.bedroom", "living room fan": "fan.living_room"}`
- If device not in map → ask user: "What's its Home Assistant entity ID?"

## Edge Cases
- HA unreachable → `"Home Assistant not reachable."`
- Device not found → `"I don't have that device. What's its HA entity ID?"`
- Missing token → `"HOME_ASSISTANT_TOKEN not configured."`
