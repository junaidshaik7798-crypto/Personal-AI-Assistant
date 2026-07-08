"""Basic tests for task_scheduler (no API key required).

Run with: python -m pytest tests/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import task_scheduler


def setup_function():
    # Use an isolated tasks file for each test run
    config.TASKS_FILE.write_text("[]")


def test_add_and_list_task():
    task_scheduler.add_task("Write report", priority="high", due_date="2026-07-05")
    tasks = task_scheduler.list_tasks()
    assert len(tasks) == 1
    assert tasks[0].title == "Write report"
    assert tasks[0].priority == "high"


def test_complete_task():
    task = task_scheduler.add_task("Reply to client")
    assert task_scheduler.complete_task(task.id) is True
    remaining = task_scheduler.list_tasks(include_done=False)
    assert all(t.id != task.id for t in remaining)


def test_delete_task():
    task = task_scheduler.add_task("Temp task")
    assert task_scheduler.delete_task(task.id) is True
    assert task_scheduler.delete_task(task.id) is False  # already gone


def test_invalid_priority_raises():
    try:
        task_scheduler.add_task("Bad task", priority="urgent!!")
        assert False, "expected ValueError"
    except ValueError:
        pass
