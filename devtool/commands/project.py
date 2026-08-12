import json
import os
import pathlib
import sys

import typer
from rich.console import Console
from rich.table import Table
from rich.tree import Tree as RichTree

project_app = typer.Typer(no_args_is_help=True)
console = Console()

INDICATOR_FILES = {
    "TypeScript": ["tsconfig.json", "tsconfig.base.json"],
    "JavaScript": ["package.json"],
    "Python": ["pyproject.toml", "setup.py", "requirements.txt", "Pipfile"],
    "Go": ["go.mod", "go.sum"],
    "Rust": ["Cargo.toml"],
    "Java": ["pom.xml", "build.gradle", "build.gradle.kts"],
    "Ruby": ["Gemfile"],
    "PHP": ["composer.json"],
    "C#": ["*.csproj", "*.sln"],
}

FRAMEWORKS = {
    "Next.js": ["next.config.js", "next.config.mjs", "next.config.ts"],
    "React": [],
    "Vue": ["vue.config.js", "nuxt.config.js"],
    "Svelte": ["svelte.config.js"],
    "Angular": ["angular.json"],
    "Django": ["manage.py"],
    "Flask": [],
    "FastAPI": [],
    "Express": [],
    "Laravel": ["artisan"],
}

PACKAGE_MANAGERS = {
    "bun": ["bun.lockb", "bun.lock"],
    "pnpm": ["pnpm-lock.yaml"],
    "yarn": ["yarn.lock"],
    "npm": ["package-lock.json"],
    "pip": ["requirements.txt"],
    "poetry": ["poetry.lock"],
    "uv": ["uv.lock"],
    "cargo": ["Cargo.lock"],
    "go": ["go.sum"],
}


def _detect_language(root: pathlib.Path) -> str:
    for lang, files in INDICATOR_FILES.items():
        for f in files:
            matches = list(root.glob(f))
            if matches:
                return lang
    return "Unknown"


def _detect_framework(root: pathlib.Path) -> str:
    for fw, files in FRAMEWORKS.items():
        for f in files:
            if (root / f).exists():
                return fw
    return "-"


def _detect_package_manager(root: pathlib.Path) -> str:
    for pm, files in PACKAGE_MANAGERS.items():
        for f in files:
            if (root / f).exists():
                return pm
    return "-"


def _has_git(root: pathlib.Path) -> bool:
    return (root / ".git").is_dir()


def _has_docker(root: pathlib.Path) -> bool:
    docker_files = list(root.glob("Dockerfile*")) + list(root.glob("docker-compose*.yml")) + list(root.glob("docker-compose*.yaml"))
    return len(docker_files) > 0


def _has_env_file(root: pathlib.Path) -> bool:
    env_patterns = [".env", ".env.local", ".env.development", ".env.production"]
    for p in env_patterns:
        if (root / p).exists():
            return True
    return False


@project_app.command(name="info")
def project_info(
    path: str = typer.Argument(".", help="Path to the project directory."),
):
    """Show project information: language, framework, package manager, etc."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    name = root.name
    lang = _detect_language(root)
    framework = _detect_framework(root)
    pkg_manager = _detect_package_manager(root)
    git = _has_git(root)
    docker = _has_docker(root)
    env = _has_env_file(root)

    table = Table(title=f"[bold]Project: {name}[/bold]", show_header=False, padding=(0, 1))
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Path", str(root))
    table.add_row("Language", lang)
    table.add_row("Framework", framework)
    table.add_row("Package Manager", pkg_manager)
    table.add_row("Git", "[green]Yes[/green]" if git else "[dim]No[/dim]")
    table.add_row("Docker", "[green]Yes[/green]" if docker else "[dim]No[/dim]")
    table.add_row("Environment File", "[green]Found[/green]" if env else "[dim]Not found[/dim]")

    console.print(table)


def _build_tree(directory: pathlib.Path, tree: RichTree, max_depth: int = 4, current_depth: int = 0):
    if current_depth >= max_depth:
        return

    items = sorted(directory.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
    ignore = {".git", "node_modules", "__pycache__", ".venv", "venv", ".next", "dist", "build", ".turbo", ".cache"}

    for item in items:
        if item.name in ignore or item.name.startswith("."):
            continue
        if item.is_dir():
            branch = tree.add(f"[bold blue]{item.name}/[/bold blue]")
            _build_tree(item, branch, max_depth, current_depth + 1)
        else:
            tree.add(f"[green]{item.name}[/green]")


@project_app.command(name="tree")
def project_tree(
    path: str = typer.Argument(".", help="Path to the project directory."),
    depth: int = typer.Option(4, "--depth", "-d", help="Maximum depth to traverse."),
):
    """Show project directory tree (ignores .git, node_modules, etc.)."""
    root = pathlib.Path(path).resolve()
    if not root.is_dir():
        console.print(f"[red]Error:[/red] '{path}' is not a valid directory.")
        raise typer.Exit(code=1)

    tree = RichTree(f"[bold]{root.name}[/bold]")
    _build_tree(root, tree, max_depth=depth)
    console.print(tree)