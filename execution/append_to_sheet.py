"""
append_to_sheet.py — Append rows to a Google Sheet.
Usage: python execution/append_to_sheet.py --sheet_id "1BxiMV..." --rows '[["Name","Qty"],["Pasta",200]]'
Output: {"success": true, "url": "https://docs.google.com/..."}
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / "weatherbot.env")


def get_sheets_service():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
    creds  = None
    token_path = Path(__file__).parent.parent / "token_sheets.json"
    creds_path = Path(__file__).parent.parent / "credentials.json"

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())

    return build("sheets", "v4", credentials=creds)


def append_to_sheet(sheet_id: str, rows: list) -> dict:
    service = get_sheets_service()
    sheets  = service.spreadsheets()

    body = {"values": rows}
    result = sheets.values().append(
        spreadsheetId=sheet_id,
        range="Sheet1",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body=body,
    ).execute()

    updated_range = result.get("updates", {}).get("updatedRange", "")
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
    return {
        "success":       True,
        "updated_range": updated_range,
        "rows_added":    len(rows),
        "url":           url,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Append rows to Google Sheet")
    parser.add_argument("--sheet_id", default=os.getenv("GOOGLE_SHEET_ID"), help="Sheet ID")
    parser.add_argument("--rows",     required=True, help="JSON array of rows")
    args = parser.parse_args()

    if not args.sheet_id:
        print(json.dumps({"error": "GOOGLE_SHEET_ID not set"}))
        sys.exit(1)

    try:
        rows   = json.loads(args.rows)
        result = append_to_sheet(args.sheet_id, rows)
        print(json.dumps(result))
        sys.exit(0)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
