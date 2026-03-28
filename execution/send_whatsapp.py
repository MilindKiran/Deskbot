"""
send_whatsapp.py — Send a WhatsApp message via Twilio.
Usage: python execution/send_whatsapp.py --to "+91XXXXXXXXXX" --message "Hello!"
Output: {"delivered": true, "message_id": "SM..."}
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")


def resolve_number(to: str) -> str:
    """If 'to' is a name, look up in contacts.json. Otherwise use as-is."""
    contacts_path = Path(__file__).parent.parent / "data" / "contacts.json"
    if contacts_path.exists():
        contacts = json.loads(contacts_path.read_text())
        lower_to = to.lower()
        for name, number in contacts.items():
            if name.lower() == lower_to:
                return number
    return to


def send_whatsapp(to: str, message: str) -> dict:
    from twilio.rest import Client

    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token  = os.getenv("WHATSAPP_API_KEY")
    from_number = os.getenv("WHATSAPP_PHONE_ID")

    if not all([account_sid, auth_token, from_number]):
        return {"error": "TWILIO_ACCOUNT_SID, WHATSAPP_API_KEY, or WHATSAPP_PHONE_ID not set"}

    phone = resolve_number(to)
    if not phone.startswith("whatsapp:"):
        phone = f"whatsapp:{phone}"
    if not from_number.startswith("whatsapp:"):
        from_number = f"whatsapp:{from_number}"

    client = Client(account_sid, auth_token)
    msg = client.messages.create(body=message, from_=from_number, to=phone)

    return {"delivered": True, "message_id": msg.sid, "to": phone}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send WhatsApp message")
    parser.add_argument("--to",      required=True, help="Phone number or contact name")
    parser.add_argument("--message", required=True, help="Message text")
    args = parser.parse_args()

    try:
        result = send_whatsapp(args.to, args.message)
        print(json.dumps(result))
        sys.exit(0 if "error" not in result else 1)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
