"""
smart_home.py — Control a Home Assistant device.
Usage: python execution/smart_home.py --device "living room light" --action "turn on"
Output: {"device": "light.living_room", "state": "on", "success": true}
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")

ACTION_MAP = {
    "turn on":  ("homeassistant", "turn_on"),
    "on":       ("homeassistant", "turn_on"),
    "turn off": ("homeassistant", "turn_off"),
    "off":      ("homeassistant", "turn_off"),
    "toggle":   ("homeassistant", "toggle"),
}


def resolve_entity(device: str) -> str:
    """Map a friendly device name to a Home Assistant entity_id."""
    device_map_path = Path(__file__).parent.parent / "data" / "device_map.json"
    if device_map_path.exists():
        device_map = json.loads(device_map_path.read_text())
        lower_dev  = device.lower()
        for name, entity_id in device_map.items():
            if name.lower() == lower_dev or lower_dev in name.lower():
                return entity_id
    # Fallback: try to construct entity_id with light domain
    slug = device.lower().replace(" ", "_")
    return slug if "." in slug else f"light.{slug}"


def control_device(device: str, action: str) -> dict:
    ha_url   = os.getenv("HOME_ASSISTANT_URL", "http://homeassistant.local:8123")
    ha_token = os.getenv("HOME_ASSISTANT_TOKEN")

    if not ha_token:
        return {"error": "HOME_ASSISTANT_TOKEN not set in .env"}

    entity_id = resolve_entity(device)
    action_lower = action.lower()

    if action_lower not in ACTION_MAP:
        return {"error": f"Unknown action '{action}'. Use: turn on, turn off, toggle"}

    domain, service = ACTION_MAP[action_lower]

    # Determine domain from entity_id if possible
    if "." in entity_id:
        domain = entity_id.split(".")[0]

    headers = {
        "Authorization": f"Bearer {ha_token}",
        "Content-Type":  "application/json",
    }
    payload = {"entity_id": entity_id}
    url     = f"{ha_url}/api/services/{domain}/{service}"

    resp = requests.post(url, headers=headers, json=payload, timeout=10)
    resp.raise_for_status()

    # Get current state
    state_resp = requests.get(
        f"{ha_url}/api/states/{entity_id}",
        headers=headers, timeout=10
    )
    current_state = state_resp.json().get("state", "unknown") if state_resp.ok else "unknown"

    return {
        "device":    entity_id,
        "action":    action,
        "state":     current_state,
        "success":   True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Control a smart home device")
    parser.add_argument("--device", required=True, help="Device name or entity_id")
    parser.add_argument("--action", required=True, help="Action: turn on, turn off, toggle")
    args = parser.parse_args()

    try:
        result = control_device(args.device, args.action)
        print(json.dumps(result))
        sys.exit(0 if "error" not in result else 1)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
