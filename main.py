"""AI Personal Assistant for Work Automation — CLI entry point.

Run: python main.py
"""
from __future__ import annotations

from rich.console import Console
from rich.table import Table

from modules import document_generator, email_manager, meeting_summarizer, task_scheduler

console = Console()


def menu() -> None:
    console.print("\n[bold cyan]AI Personal Assistant[/bold cyan]")
    console.print("1) Sort & draft replies for inbox")
    console.print("2) Summarize a meeting transcript")
    console.print("3) Manage tasks")
    console.print("4) Generate a document (report / resume / notes)")
    console.print("5) Exit")


def handle_email() -> None:
    console.print("\n[bold]Processing inbox...[/bold] (demo data unless IMAP configured)")
    results = email_manager.process_inbox()
    for r in results:
        console.print(f"\n[yellow]From:[/yellow] {r.sender}")
        console.print(f"[yellow]Subject:[/yellow] {r.subject}")
        console.print(f"[yellow]Category:[/yellow] {r.category}")
        if r.suggested_reply:
            console.print(f"[green]Suggested reply:[/green] {r.suggested_reply}")


def handle_meeting() -> None:
    console.print("\nPaste the meeting transcript/notes, then press Enter twice to finish:")
    lines = []
    while True:
        line = input()
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    transcript = "\n".join(lines).strip()
    if not transcript:
        console.print("[red]No transcript provided.[/red]")
        return
    summary = meeting_summarizer.summarize_transcript(transcript)
    console.print("\n" + summary.markdown)


def handle_tasks() -> None:
    console.print("\na) Add task  b) List tasks  c) Complete task  d) Delete task")
    choice = input("Choose: ").strip().lower()

    if choice == "a":
        title = input("Task title: ").strip()
        priority = input("Priority (low/medium/high) [medium]: ").strip() or "medium"
        due_date = input("Due date (YYYY-MM-DD, optional): ").strip() or None
        task = task_scheduler.add_task(title, priority, due_date)
        console.print(f"[green]Added task {task.id}: {task.title}[/green]")

    elif choice == "b":
        tasks = task_scheduler.list_tasks(include_done=True)
        table = Table()
        for col in ["ID", "Title", "Priority", "Due", "Done"]:
            table.add_column(col)
        for t in tasks:
            table.add_row(t.id, t.title, t.priority, t.due_date or "-", "✔" if t.done else "")
        console.print(table)

    elif choice == "c":
        task_id = input("Task ID to complete: ").strip()
        ok = task_scheduler.complete_task(task_id)
        console.print("[green]Done![/green]" if ok else "[red]Task not found.[/red]")

    elif choice == "d":
        task_id = input("Task ID to delete: ").strip()
        ok = task_scheduler.delete_task(task_id)
        console.print("[green]Deleted.[/green]" if ok else "[red]Task not found.[/red]")


def handle_document() -> None:
    doc_type = input(f"Document type {document_generator.DOC_TYPES}: ").strip().lower()
    prompt = input("Describe what you want in it: ").strip()
    if doc_type not in document_generator.DOC_TYPES or not prompt:
        console.print("[red]Invalid input.[/red]")
        return
    path = document_generator.generate_document(doc_type, prompt)
    console.print(f"[green]Saved to {path}[/green]")


def main() -> None:
    # Surface any overdue/due-today tasks up front
    try:
        due = task_scheduler.due_today_or_overdue()
        if due:
            console.print(f"[bold red]Reminder:[/bold red] {len(due)} task(s) due today or overdue.")
    except Exception:
        pass

    while True:
        menu()
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                handle_email()
            elif choice == "2":
                handle_meeting()
            elif choice == "3":
                handle_tasks()
            elif choice == "4":
                handle_document()
            elif choice == "5":
                console.print("Goodbye!")
                break
            else:
                console.print("[red]Invalid choice.[/red]")
        except RuntimeError as e:
            console.print(f"[red]{e}[/red]")
        except Exception as e:
            console.print(f"[red]Unexpected error: {e}[/red]")


if __name__ == "__main__":
    main()
