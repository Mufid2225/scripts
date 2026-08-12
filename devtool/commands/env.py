import pathlib
import re
import subprocess

import typer
from rich.console import Console
from rich.table import Table

env_app = typer.Typer(no_args_is_help=True)
console = Console()

ENV_FILES = [".env", ".env.local", ".env.development", ".env.production", ".env.staging"]
EXAMPLE_FILES = [".env.example", ".env.sample", ".env.template"]

# Common config files that may contain secrets
SUSPICIOUS_FILES = [
    "config.json",
    "config.yaml",
    "config.yml",
    "credentials.json",
    "secrets.json",
    "firebase.json",
    "service-account.json",
]

# Patterns that look like variable assignments in .env files
ENV_VAR_PATTERN = re.compile(r"^[A-Z_][A-Z0-9_]*\s*=", re.MULTILINE)


def _find_env_file(root: pathlib.Path) -> pathlib.Path | None:
    """Find the primary .env file."""
    for name in ENV_FILES:
        fp = root / name
        if fp.is_file():
            return fp
    return None


def _find_example_file(root: pathlib.Path) -> pathlib.Path | None:
    """Find .env.example or similar."""
    for name in EXAMPLE_FILES:
        fp = root / name
        if fp.is_file():
            return fp
    return None


def _parse_env_keys(filepath: pathlib.Path) -> set[str]:
    """Extract variable names from a .env-like file without showing values."""
    if not filepath.is_file():
        return set()
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()

    keys = set()
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_VAR_PATTERN.match(line)
        if match:
            key = match.group(0).split("=")[0].strip()
            keys.add(key)
    return keys


def _is_git_tracked(root: pathlib.Path, filepath: pathlib.Path) -> bool:
    """Check if a file is tracked by git."""
    if not (root / ".git").is_dir():
        return False
    try:
        rel = filepath.relative_to(root)
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--error-unmatch", str(rel)],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def _is_gitignored(root: pathlib.Path, filepath: pathlib.Path) -> bool:
    """Check if a file is gitignored."""
    if not (root / ".git").is_dir():
        return False
    try:
        rel = filepath.relative_to(root)
        result = subprocess.run(
            ["git", "-C", str(root), "check-ignore", str(rel)],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


@env_app.command(name="check")
def env_check(
    path: str = typer.Argument(".", help="Path to the project directory."),
):
    """Check environment configuration hygiene (security + completeness)."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    env_file = _find_env_file(root)
    example_file = _find_example_file(root)

    table = Table(title="Environment Check", show_header=False)
    table.add_column("Status", width=6)
    table.add_column("Check", style="white")

    # Check .env exists
    if env_file:
        table.add_row("[green][OK][/green]", f".env file found: {env_file.name}")
    else:
        table.add_row("[dim][--][/dim]", "No .env file found")

    # Check .env is gitignored
    if env_file:
        if _is_gitignored(root, env_file):
            table.add_row("[green][OK][/green]", ".env is gitignored")
        elif _is_git_tracked(root, env_file):
            table.add_row("[red][WARN][/red]", ".env is tracked by git (security risk!)")
        else:
            table.add_row("[green][OK][/green]", ".env is not tracked (but not in .gitignore)")

    # Check .env.example exists
    if example_file:
        table.add_row("[green][OK][/green]", f".env.example found: {example_file.name}")
    else:
        table.add_row("[yellow][WARN][/yellow]", ".env.example missing")

    # Compare variables
    if env_file and example_file:
        env_keys = _parse_env_keys(env_file)
        example_keys = _parse_env_keys(example_file)

        missing_in_example = env_keys - example_keys
        missing_in_env = example_keys - env_keys

        for key in sorted(missing_in_example):
            table.add_row("[yellow][WARN][/yellow]", f".env.example missing variable: {key}")

        for key in sorted(missing_in_env):
            table.add_row("[yellow][WARN][/yellow]", f".env missing variable: {key}")

    # Check for suspicious tracked files
    for suspicious in SUSPICIOUS_FILES:
        fp = root / suspicious
        if fp.is_file() and _is_git_tracked(root, fp):
            table.add_row("[red][WARN][/red]", f"Possible secret in tracked file: {suspicious}")

    console.print(table)


@env_app.command(name="compare")
def env_compare(
    path: str = typer.Argument(".", help="Path to the project directory."),
):
    """Compare .env and .env.example variable names (never shows values)."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    env_file = _find_env_file(root)
    example_file = _find_example_file(root)

    if not env_file:
        console.print("[red]Error:[/red] No .env file found.")
        raise typer.Exit(code=1)

    if not example_file:
        console.print("[red]Error:[/red] No .env.example file found.")
        raise typer.Exit(code=1)

    env_keys = _parse_env_keys(env_file)
    example_keys = _parse_env_keys(example_file)

    all_keys = sorted(env_keys | example_keys)

    if not all_keys:
        console.print("[dim]No variables found in either file.[/dim]")
        return

    table = Table(title=f"Environment Comparison\n{env_file.name} vs {example_file.name}")
    table.add_column("Variable", style="cyan")
    table.add_column(env_file.name, justify="center")
    table.add_column(example_file.name, justify="center")

    for key in all_keys:
        in_env = "[green]OK[/green]" if key in env_keys else "[red]MISSING[/red]"
        in_example = "[green]OK[/green]" if key in example_keys else "[red]MISSING[/red]"
        table.add_row(key, in_env, in_example)

    console.print(table)

    missing_in_example = env_keys - example_keys
    missing_in_env = example_keys - env_keys

    if missing_in_example:
        console.print(f"\n[bold]Missing from {example_file.name}:[/bold]")
        for key in sorted(missing_in_example):
            console.print(f"  [yellow]{key}[/yellow]")

    if missing_in_env:
        console.print(f"\n[bold]Missing from {env_file.name}:[/bold]")
        for key in sorted(missing_in_env):
            console.print(f"  [yellow]{key}[/yellow]")

    if not missing_in_example and not missing_in_env:
        console.print("\n[green]Both files have the same variables.[/green]")