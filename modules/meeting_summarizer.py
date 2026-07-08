"""Turn a raw meeting transcript or notes into a structured summary."""
from __future__ import annotations

from dataclasses import dataclass

from modules.claude_client import get_client

SYSTEM_PROMPT = """\
You are a meeting-notes assistant. Given a raw transcript or rough notes,
produce a clean, well-structured Markdown summary with these sections:

## Summary
2-4 sentence overview of what the meeting was about.

## Key Discussion Points
Bulleted list of the main topics covered.

## Decisions Made
Bulleted list of concrete decisions (write "None recorded" if there weren't any).

## Action Items
A table with columns: Owner | Action | Due date (use "TBD" if not stated).

Keep it concise and skip filler. Do not invent details that aren't
supported by the transcript.
"""


@dataclass
class MeetingSummary:
    markdown: str


def summarize_transcript(transcript: str) -> MeetingSummary:
    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    client = get_client()
    markdown = client.ask(transcript, system=SYSTEM_PROMPT, max_tokens=1200)
    return MeetingSummary(markdown=markdown)
