import pathlib
import subprocess

import typer
from rich.console import Console
from rich.table import Table

git_app = typer.Typer(no_args_is_help=True)
console = Console()


def _run_git(path: pathlib.Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""


@git_app.command(name="summary")
def git_summary(
    path: str = typer.Argument(".", help="Path to the git repository."),
):
    """Show git repository summary: branch, commits, status, etc."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    if not (root / ".git").is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a git repository.")
        raise typer.Exit(code=1)

    branch = _run_git(root, "rev-parse", "--abbrev-ref", "HEAD")
    commit_count = _run_git(root, "rev-list", "--count", "HEAD")
    last_commit = _run_git(root, "log", "-1", "--format=%ar")
    last_author = _run_git(root, "log", "-1", "--format=%an")
    last_message = _run_git(root, "log", "-1", "--format=%s")
    changed_files = _run_git(root, "diff", "--name-only")
    untracked = _run_git(root, "ls-files", "--others", "--exclude-standard")
    contributors = _run_git(root, "shortlog", "-sn", "HEAD")

    table = Table(title=f"[bold]Repository: {root.name}[/bold]", show_header=False, padding=(0, 1))
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Branch", branch or "-")
    table.add_row("Commits", commit_count or "-")
    table.add_row("Contributors", str(len(contributors.splitlines())) if contributors else "-")
    table.add_row("Last Commit", f"{last_commit} by [dim]{last_author}[/dim]" if last_commit else "-")
    table.add_row("Last Message", last_message[:80] if last_message else "-")

    changed_count = len(changed_files.splitlines()) if changed_files else 0
    untracked_count = len(untracked.splitlines()) if untracked else 0
    status_icon = "[green]Clean[/green]" if (changed_count == 0 and untracked_count == 0) else "[yellow]Dirty[/yellow]"
    table.add_row("Status", status_icon)
    table.add_row("Changed Files", str(changed_count))
    table.add_row("Untracked Files", str(untracked_count))

    console.print(table)