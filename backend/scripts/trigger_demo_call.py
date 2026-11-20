from __future__ import annotations

import argparse
import sys
from pathlib import Path

from twilio.rest import Client

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Trigger a live Sahayak Twilio demo call.")
    parser.add_argument(
        "--url",
        required=True,
        help="Public HTTPS base URL (e.g. https://xxxx.trycloudflare.com or Cloud Run URL).",
    )
    parser.add_argument(
        "--to",
        required=True,
        help="Verified recipient phone number in E.164 format (e.g. +917276617357).",
    )
    args = parser.parse_args()

    settings = get_settings()
    twiml_url = args.url.rstrip("/") + "/twiml"

    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    call = client.calls.create(
        to=args.to,
        from_=settings.twilio_phone_number,
        url=twiml_url,
    )
    print(f"Calling {args.to} from {settings.twilio_phone_number}...")
    print(f"TwiML URL: {twiml_url}")
    print(f"Call SID:  {call.sid} (status={call.status})")


if __name__ == "__main__":
    main()
