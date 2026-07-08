"""Email sorting + auto-reply drafting.

Runs in DEMO MODE (sample_emails.json) unless IMAP credentials are set in
.env, in which case it will connect to a real inbox read-only and fetch the
most recent messages for classification.
"""
from __future__ import annotations

import email
import imaplib
import json
from dataclasses import dataclass, field

from config import SAMPLE_EMAILS_FILE, settings
from modules.claude_client import get_client

CATEGORIES = ["urgent", "meeting", "newsletter", "spam", "general"]

_SAMPLE_EMAILS = [
    {
        "from": "boss@company.com",
        "subject": "Need the Q3 numbers by EOD",
        "body": "Hi, can you send me the updated Q3 revenue numbers before "
        "you leave today? The board meeting got moved up.",
    },
    {
        "from": "calendar@zoom.us",
        "subject": "Invitation: Weekly sync 3pm Thu",
        "body": "You have been invited to a recurring meeting: Weekly sync, "
        "Thursdays 3:00 PM - 3:30 PM.",
    },
    {
        "from": "newsletter@techdigest.com",
        "subject": "5 AI tools you need to try this week",
        "body": "This week in tech: new AI coding assistants, a roundup of "
        "productivity tools, and more.",
    },
    {
        "from": "promo@dealsnow.biz",
        "subject": "You WON'T believe this deal!!!",
        "body": "Click now to claim your FREE prize before it's gone!!!",
    },
    {
        "from": "colleague@company.com",
        "subject": "Quick question about the API docs",
        "body": "Hey, do you know where the latest API docs are? Can't find "
        "them on the wiki.",
    },
]


@dataclass
class ClassifiedEmail:
    sender: str
    subject: str
    body: str
    category: str = "general"
    suggested_reply: str | None = None


def _ensure_sample_file() -> None:
    if not SAMPLE_EMAILS_FILE.exists():
        SAMPLE_EMAILS_FILE.write_text(json.dumps(_SAMPLE_EMAILS, indent=2))


def fetch_emails(limit: int = 10) -> list[dict]:
    """Return a list of {from, subject, body} dicts.

    Uses a real IMAP inbox if credentials are configured, otherwise falls
    back to bundled sample data.
    """
    if settings.has_email_credentials:
        return _fetch_from_imap(limit)

    _ensure_sample_file()
    return json.loads(SAMPLE_EMAILS_FILE.read_text())[:limit]


def _fetch_from_imap(limit: int) -> list[dict]:
    emails: list[dict] = []
    with imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port) as imap:
        imap.login(settings.imap_user, settings.imap_password)
        imap.select("INBOX", readonly=True)
        _, message_ids = imap.search(None, "ALL")
        ids = message_ids[0].split()[-limit:]
        for msg_id in reversed(ids):
            _, msg_data = imap.fetch(msg_id, "(RFC822)")
            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)
            body = _extract_body(msg)
            emails.append(
                {
                    "from": msg.get("From", ""),
                    "subject": msg.get("Subject", ""),
                    "body": body,
                }
            )
    return emails


def _extract_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                return part.get_payload(decode=True).decode(errors="ignore")
        return ""
    return msg.get_payload(decode=True).decode(errors="ignore")


def classify_and_draft(raw_email: dict) -> ClassifiedEmail:
    """Ask Claude to categorize an email and, if appropriate, draft a reply."""
    client = get_client()

    system = (
        "You are an email triage assistant. Classify the email into exactly "
        f"one of these categories: {', '.join(CATEGORIES)}. "
        "Then, only if the category is 'urgent', 'meeting', or 'general' AND "
        "a reply is genuinely warranted, draft a short, professional reply "
        "(2-4 sentences). If no reply is needed (e.g. newsletter, spam, or "
        "an FYI that needs no response), leave the reply empty.\n\n"
        "Respond ONLY with JSON in this exact shape, no other text:\n"
        '{"category": "...", "reply": "..." or null}'
    )
    prompt = (
        f"From: {raw_email['from']}\n"
        f"Subject: {raw_email['subject']}\n\n"
        f"{raw_email['body']}"
    )

    result_text = client.ask(prompt, system=system, max_tokens=400)
    try:
        cleaned = result_text.strip().strip("`").removeprefix("json").strip()
        parsed = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        parsed = {"category": "general", "reply": None}

    return ClassifiedEmail(
        sender=raw_email["from"],
        subject=raw_email["subject"],
        body=raw_email["body"],
        category=parsed.get("category", "general"),
        suggested_reply=parsed.get("reply"),
    )


def process_inbox(limit: int = 10) -> list[ClassifiedEmail]:
    return [classify_and_draft(e) for e in fetch_emails(limit)]
