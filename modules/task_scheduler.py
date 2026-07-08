"""Lightweight task manager, persisted to a local JSON file.

No external services required — this is the "task scheduling" piece of the
assistant. `main.py` also hooks this up to a due-date reminder check.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, datetime

from config import TASKS_FILE

PRIORITIES = ["low", "medium", "high"]


@dataclass
class Task:
    id: str
    title: str
    priority: str = "medium"
    due_date: str | None = None  # ISO format YYYY-MM-DD
    done: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


def _load() -> list[dict]:
    if not TASKS_FILE.exists():
        return []
    return json.loads(TASKS_FILE.read_text())


def _save(tasks: list[dict]) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))


def add_task(title: str, priority: str = "medium", due_date: str | None = None) -> Task:
    if priority not in PRIORITIES:
        raise ValueError(f"priority must be one of {PRIORITIES}")
    task = Task(id=str(uuid.uuid4())[:8], title=title, priority=priority, due_date=due_date)
    tasks = _load()
    tasks.append(asdict(task))
    _save(tasks)
    return task


def list_tasks(include_done: bool = False) -> list[Task]:
    tasks = [Task(**t) for t in _load()]
    if not include_done:
        tasks = [t for t in tasks if not t.done]
    # Sort by priority (high first), then due date
    priority_rank = {"high": 0, "medium": 1, "low": 2}
    tasks.sort(key=lambda t: (priority_rank.get(t.priority, 1), t.due_date or "9999-99-99"))
    return tasks


def complete_task(task_id: str) -> bool:
    tasks = _load()
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = True
            _save(tasks)
            return True
    return False


def delete_task(task_id: str) -> bool:
    tasks = _load()
    new_tasks = [t for t in tasks if t["id"] != task_id]
    if len(new_tasks) == len(tasks):
        return False
    _save(new_tasks)
    return True


def due_today_or_overdue() -> list[Task]:
    today = date.today().isoformat()
    return [
        t for t in list_tasks()
        if t.due_date and t.due_date <= today
    ]
