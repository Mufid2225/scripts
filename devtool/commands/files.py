import hashlib
import os
import pathlib
from collections import Counter

import typer
from rich.console import Console
from rich.table import Table

files_app = typer.Typer(no_args_is_help=True)
console = Console()

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".next", "dist", "build", ".turbo", ".cache", ".egg-info"}


def _parse_size(size_str: str) -> int:
    """Parse human size string like '100MB' to bytes."""
    size_str = size_str.strip().upper()
    units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
    for unit, multiplier in sorted(units.items(), key=lambda x: -len(x[0])):
        if size_str.endswith(unit):
            try:
                return int(float(size_str[: -len(unit)]) * multiplier)
            except ValueError:
                break
    try:
        return int(size_str)
    except ValueError:
        console.print(f"[red]Error:[/red] Invalid size format: '{size_str}'. Use e.g. 100MB, 1GB.")
        raise typer.Exit(code=1)


def _format_size(size_bytes: int) -> str:
    """Format bytes to human readable."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def _walk_files(root: pathlib.Path, ignore_dirs: set[str] = IGNORE_DIRS):
    """Walk directory tree, skipping ignored directories."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for f in filenames:
            yield pathlib.Path(dirpath) / f


@files_app.command(name="find-large")
def find_large(
    path: str = typer.Argument(".", help="Directory to scan."),
    min_size: str = typer.Option("10MB", "--min-size", "-s", help="Minimum file size (e.g. 10MB, 1GB)."),
    top: int = typer.Option(10, "--top", "-n", help="Number of results to show."),
):
    """Find the largest files in a directory."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    min_bytes = _parse_size(min_size)
    results = []

    for filepath in _walk_files(root):
        try:
            size = filepath.stat().st_size
            if size >= min_bytes:
                results.append((filepath, size))
        except (OSError, PermissionError):
            continue

    results.sort(key=lambda x: x[1], reverse=True)
    results = results[:top]

    total_size = sum(s for _, s in results)

    table = Table(title=f"Largest Files (min {_parse_size(min_size):,} bytes)")
    table.add_column("#", style="dim", width=4)
    table.add_column("File", style="white")
    table.add_column("Size", style="cyan", justify="right")

    for i, (fp, size) in enumerate(results, 1):
        try:
            rel = fp.relative_to(root)
        except ValueError:
            rel = fp
        table.add_row(str(i), str(rel), _format_size(size))

    console.print(table)
    console.print(f"\n[dim]Found {len(results)} files >= {min_size}.[/dim]")


@files_app.command(name="duplicates")
def duplicates(
    path: str = typer.Argument(".", help="Directory to scan."),
    min_size: str = typer.Option("1KB", "--min-size", "-s", help="Minimum file size to consider."),
):
    """Find duplicate files by content hash."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    min_bytes = _parse_size(min_size)
    hash_map: dict[str, list[tuple[pathlib.Path, int]]] = {}

    for filepath in _walk_files(root):
        try:
            size = filepath.stat().st_size
            if size < min_bytes:
                continue
            file_hash = hashlib.md5(filepath.read_bytes()).hexdigest()
            hash_map.setdefault(file_hash, []).append((filepath, size))
        except (OSError, PermissionError, hashlib.Error):
            continue

    groups = {h: files for h, files in hash_map.items() if len(files) > 1}

    if not groups:
        console.print("[dim]No duplicate files found.[/dim]")
        return

    total_waste = 0
    table = Table(title="Duplicate Files")
    table.add_column("Group", style="cyan", width=8)
    table.add_column("File", style="white")
    table.add_column("Size", style="cyan", justify="right")

    for group_idx, (h, files) in enumerate(groups.items(), 1):
        files.sort(key=lambda x: x[1])
        group_waste = sum(s for _, s in files[1:])
        total_waste += group_waste
        for i, (fp, size) in enumerate(files):
            try:
                rel = fp.relative_to(root)
            except ValueError:
                rel = fp
            table.add_row(f"Group {group_idx}" if i == 0 else "", str(rel), _format_size(size))

    console.print(table)
    console.print(f"\n[dim]{len(groups)} duplicate groups found.[/dim]")
    console.print(f"[dim]Potentially reclaimable: {_format_size(total_waste)}[/dim]")


@files_app.command(name="empty")
def empty(
    path: str = typer.Argument(".", help="Directory to scan."),
):
    """Find empty files (0 bytes) and empty directories."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    empty_files = []
    empty_dirs = []

    for filepath in _walk_files(root):
        try:
            if filepath.stat().st_size == 0:
                empty_files.append(filepath)
        except (OSError, PermissionError):
            continue

    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        full_dir = pathlib.Path(dirpath)
        if full_dir == root:
            continue
        try:
            contents = list(full_dir.iterdir())
            if not contents:
                empty_dirs.append(full_dir)
        except (OSError, PermissionError):
            continue

    table = Table(title="Empty Items")
    table.add_column("Type", style="cyan")
    table.add_column("Count", justify="right", style="white")
    table.add_row("Empty files (0 bytes)", str(len(empty_files)))
    table.add_row("Empty directories", str(len(empty_dirs)))
    console.print(table)

    if empty_files:
        console.print("\n[bold]Empty files:[/bold]")
        for fp in empty_files[:20]:
            try:
                rel = fp.relative_to(root)
            except ValueError:
                rel = fp
            console.print(f"  [dim]{rel}[/dim]")
        if len(empty_files) > 20:
            console.print(f"  [dim]... and {len(empty_files) - 20} more[/dim]")

    if empty_dirs:
        console.print("\n[bold]Empty directories:[/bold]")
        for dp in empty_dirs[:20]:
            try:
                rel = dp.relative_to(root)
            except ValueError:
                rel = dp
            console.print(f"  [dim]{rel}/[/dim]")
        if len(empty_dirs) > 20:
            console.print(f"  [dim]... and {len(empty_dirs) - 20} more[/dim]")


@files_app.command(name="stats")
def file_stats(
    path: str = typer.Argument(".", help="Directory to scan."),
):
    """Show file statistics: count, size, extension breakdown."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    file_count = 0
    dir_count = 0
    total_size = 0
    ext_counter: Counter[str] = Counter()

    for filepath in _walk_files(root):
        file_count += 1
        try:
            size = filepath.stat().st_size
            total_size += size
        except (OSError, PermissionError):
            pass
        ext = filepath.suffix.lower() or "(no ext)"
        ext_counter[ext] += 1

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for d in dirnames:
            dir_count += 1

    table = Table(title=f"File Stats: [bold]{root.name}[/bold]", show_header=False)
    table.add_column("Key", style="cyan")
    table.add_column("Value", justify="right", style="white")
    table.add_row("Files", f"{file_count:,}")
    table.add_row("Directories", f"{dir_count:,}")
    table.add_row("Total Size", _format_size(total_size))
    console.print(table)

    if ext_counter:
        top_exts = ext_counter.most_common(15)
        ext_table = Table(title="Extensions")
        ext_table.add_column("Extension", style="cyan")
        ext_table.add_column("Count", justify="right", style="white")
        for ext, count in top_exts:
            ext_table.add_row(ext, str(count))
        console.print(ext_table)