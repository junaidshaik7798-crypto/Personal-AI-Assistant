# AI Personal Assistant for Work Automation

A modular Python system that automates repetitive daily work tasks using the
Anthropic Claude API:

- **Email sorting + auto-replies** — classify incoming emails into
  categories (urgent / meeting / newsletter / spam / general) and draft
  context-aware replies.
- **Meeting summaries** — turn raw transcripts or notes into structured
  summaries with action items and owners.
- **Task scheduling** — a lightweight task manager with priorities, due
  dates, and reminders, persisted to a local JSON store.
- **Document generation** — generate reports, resumes, and notes as
  polished `.docx` files from a short prompt.

## Project structure

```
ai-personal-assistant/
├── main.py                  # CLI entry point (menu-driven)
├── config.py                # Configuration & environment loading
├── requirements.txt
├── .env.example              # Copy to .env and fill in your keys
├── modules/
│   ├── __init__.py
│   ├── claude_client.py     # Shared Claude API wrapper
│   ├── email_manager.py     # Email sorting + auto-reply drafting
│   ├── meeting_summarizer.py# Meeting transcript -> summary + action items
│   ├── task_scheduler.py    # Task CRUD + reminders
│   └── document_generator.py# Report/resume/notes generator (.docx)
├── data/
│   └── tasks.json           # Local task store (auto-created)
└── tests/
    └── test_task_scheduler.py
```

## Setup

```bash
cd ai-personal-assistant
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then edit .env with your ANTHROPIC_API_KEY
```

For email sorting against a real inbox, also fill in `IMAP_*` / `SMTP_*`
values in `.env`. Without them, `email_manager.py` runs in **demo mode**
against sample emails in `data/sample_emails.json`.

## Run

```bash
python main.py
```

You'll get an interactive menu:

```
1) Sort & draft replies for inbox
2) Summarize a meeting transcript
3) Manage tasks
4) Generate a document (report / resume / notes)
5) Exit
```

## Roadmap (future upgrades)

- [ ] Voice control (speech-to-text in, TTS out) via `whisper` + a TTS engine
- [ ] Google Workspace / Outlook API integration (real inbox + calendar sync)
- [ ] Persistent personal memory (vector store of past interactions/preferences)
- [ ] Web/desktop UI instead of CLI

## Notes

- The Anthropic API key is read from the `ANTHROPIC_API_KEY` environment
  variable — never hard-code it in source.
- `email_manager.py` ships with safe demo data so the project runs out of
  the box with zero external accounts configured.
