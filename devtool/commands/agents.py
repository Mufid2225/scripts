import json
import pathlib
import re

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

agents_app = typer.Typer(no_args_is_help=True)
console = Console()

OPENCODE_PROFILES_ROOT = pathlib.Path.home() / ".config" / "opencode" / "profiles"

OPENCODE_PROFILES = [
    {
        "name": "study",
        "command": "oc-study",
        "default_agent": "study",
        "description": "Belajar, eksplorasi, diskusi, memahami konsep mendalam",
    },
    {
        "name": "dev",
        "command": "oc-dev",
        "default_agent": "dev",
        "description": "Implementasi, debugging, refactoring, coding efisien",
    },
    {
        "name": "review",
        "command": "oc-review",
        "default_agent": "review",
        "description": "Code review: bug, security, performa, arsitektur",
    },
    {
        "name": "agent",
        "command": "oc-agent",
        "default_agent": "autonomous",
        "description": "Tugas multi-step mandiri, terstruktur, terverifikasi",
    },
]

CLAUDE_PROVIDERS = [
    {
        "command": "claude-free",
        "mcp_command": "claude-free-mcp",
        "provider": "FreeModel",
        "base_url": "(from settings.json)",
        "model": "(default)",
        "env_key": None,
        "env_scope": None,
    },
    {
        "command": "claude-agent",
        "mcp_command": "claude-agent-mcp",
        "provider": "AgentRouter",
        "base_url": "https://agentrouter.org",
        "model": "claude-opus-5",
        "env_key": "AGENTROUTER_API_KEY",
        "env_scope": "User",
    },
    {
        "command": "claude-fable",
        "mcp_command": "claude-fable-mcp",
        "provider": "Aerolink",
        "base_url": "https://capi.aerolink.lat",
        "model": "claude-fable-5",
        "env_key": "FABLE_PROVIDER_API_KEY",
        "env_scope": "User",
    },
    {
        "command": "claude-evolink",
        "mcp_command": "claude-evolink-mcp",
        "provider": "EvoLink AI",
        "base_url": "https://direct.evolink.ai",
        "model": "claude-fable-5",
        "env_key": "EVOLINK_API_KEY",
        "env_scope": "User",
    },
]


def _strip_jsonc_comments(text: str) -> str:
    """Remove // comments from JSONC text, preserving strings."""
    result = []
    i = 0
    in_string = False
    string_char = None

    while i < len(text):
        char = text[i]

        if in_string:
            result.append(char)
            if char == "\\" and i + 1 < len(text):
                result.append(text[i + 1])
                i += 2
                continue
            if char == string_char:
                in_string = False
            i += 1
            continue

        if char in ('"', "'"):
            in_string = True
            string_char = char
            result.append(char)
            i += 1
            continue

        if char == "/" and i + 1 < len(text) and text[i + 1] == "/":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue

        result.append(char)
        i += 1

    return "".join(result)


def _load_profile_jsonc(path: pathlib.Path) -> dict | None:
    """Load and parse a JSONC profile file."""
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
        cleaned = _strip_jsonc_comments(raw)
        return json.loads(cleaned)
    except (json.JSONDecodeError, OSError):
        return None


@agents_app.command(name="opencode")
def agents_opencode():
    """List all OpenCode workflow profiles."""
    table = Table(title="OpenCode Profiles")
    table.add_column("Command", style="cyan")
    table.add_column("Profile", style="white")
    table.add_column("Default Agent", style="white")
    table.add_column("Description", style="dim")

    for p in OPENCODE_PROFILES:
        table.add_row(p["command"], p["name"], p["default_agent"], p["description"])

    console.print(table)


@agents_app.command(name="claude")
def agents_claude():
    """List all Claude Code provider profiles."""
    table = Table(title="Claude Code Providers")
    table.add_column("Command", style="cyan")
    table.add_column("Provider", style="white")
    table.add_column("Base URL", style="dim")
    table.add_column("Model", style="white")

    for p in CLAUDE_PROVIDERS:
        table.add_row(p["command"], p["provider"], p["base_url"], p["model"])

    console.print(table)

    mcp_table = Table(title="MCP Variants (load ~/.claude/global-mcp.json)", show_header=False)
    mcp_table.add_column("Command", style="cyan")
    for p in CLAUDE_PROVIDERS:
        mcp_table.add_row(p["mcp_command"])

    console.print(mcp_table)

    env_table = Table(title="API Key Environment Variables", show_header=False)
    env_table.add_column("Provider", style="white")
    env_table.add_column("Env Var", style="cyan")
    env_table.add_column("Scope", style="dim")

    for p in CLAUDE_PROVIDERS:
        if p["env_key"]:
            env_table.add_row(p["provider"], p["env_key"], p["env_scope"])
        else:
            env_table.add_row(p["provider"], "[dim]No key required[/dim]", "-")

    console.print(env_table)


@agents_app.command(name="oc-info")
def agents_oc_info(
    profile: str = typer.Argument(..., help="OpenCode profile name (study, dev, review, agent)."),
):
    """Show detailed information about an OpenCode profile."""
    valid_names = [p["name"] for p in OPENCODE_PROFILES]
    if profile not in valid_names:
        console.print(f"[red]Error:[/red] Profile '{profile}' not found.")
        console.print(f"[dim]Valid profiles: {', '.join(valid_names)}[/dim]")
        raise typer.Exit(code=1)

    config_path = OPENCODE_PROFILES_ROOT / profile / "profile.jsonc"
    data = _load_profile_jsonc(config_path)

    if not data:
        console.print(f"[red]Error:[/red] Could not load profile config: {config_path}")
        raise typer.Exit(code=1)

    info_lines = []
    info_lines.append(f"[cyan]Profile:[/cyan]     {profile}")

    cmd = next((p["command"] for p in OPENCODE_PROFILES if p["name"] == profile), "-")
    info_lines.append(f"[cyan]Command:[/cyan]    {cmd}")

    default_agent = data.get("default_agent", "-")
    info_lines.append(f"[cyan]Agent:[/cyan]      {default_agent}")

    instructions = data.get("instructions", [])
    if instructions:
        info_lines.append(f"[cyan]Instructions:[/cyan] {', '.join(instructions)}")

    console.print(Panel("\n".join(info_lines), title=f"OpenCode Profile: {profile}"))

    skills_paths = data.get("skills", {}).get("paths", [])
    if skills_paths:
        skill_names = [pathlib.Path(s).name for s in skills_paths]
        skill_table = Table(title=f"Skills ({len(skill_names)})", show_header=False)
        skill_table.add_column("Skill", style="white")
        for name in skill_names:
            skill_table.add_row(name)
        console.print(skill_table)

    plugins = data.get("plugin", [])
    if plugins:
        plugin_table = Table(title="Plugins", show_header=False)
        plugin_table.add_column("Plugin", style="white")
        for p in plugins:
            plugin_table.add_row(p)
        console.print(plugin_table)


@agents_app.command(name="cc-info")
def agents_cc_info(
    provider: str = typer.Argument(..., help="Claude provider name (free, agent, fable, evolink)."),
):
    """Show detailed information about a Claude Code provider."""
    aliases = {
        "free": "claude-free",
        "agent": "claude-agent",
        "fable": "claude-fable",
        "evolink": "claude-evolink",
    }
    resolved = aliases.get(provider, f"claude-{provider}")

    data = next((p for p in CLAUDE_PROVIDERS if p["command"] == resolved), None)

    if not data:
        console.print(f"[red]Error:[/red] Provider '{provider}' not found.")
        console.print(f"[dim]Valid providers: free, agent, fable, evolink[/dim]")
        raise typer.Exit(code=1)

    info_lines = []
    info_lines.append(f"[cyan]Provider:[/cyan]     {data['provider']}")
    info_lines.append(f"[cyan]Command:[/cyan]      {data['command']}")
    info_lines.append(f"[cyan]MCP variant:[/cyan] {data['mcp_command']}")
    info_lines.append(f"[cyan]Base URL:[/cyan]    {data['base_url']}")
    info_lines.append(f"[cyan]Model:[/cyan]       {data['model']}")

    if data["env_key"]:
        env_val = _check_env_var(data["env_key"])
        info_lines.append(f"[cyan]API Key env:[/cyan] {data['env_key']}")
        info_lines.append(f"[cyan]Scope:[/cyan]       {data['env_scope']}")
        info_lines.append(f"[cyan]Key set:[/cyan]     {env_val}")
    else:
        info_lines.append(f"[cyan]API Key:[/cyan]    [dim]None required (uses settings.json)[/dim]")

    console.print(Panel("\n".join(info_lines), title=f"Claude Code Provider: {data['provider']}"))


def _check_env_var(name: str) -> str:
    """Check if environment variable is set (User scope, without revealing value)."""
    import os

    user_val = __import__("ctypes").windll.kernel32.GetEnvironmentVariableW(name, None, 0)
    try:
        import subprocess

        result = subprocess.run(
            ["powershell", "-Command", f"[Environment]::GetEnvironmentVariable('{name}', 'User')"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.stdout.strip():
            return "[green]Yes[/green]"
    except Exception:
        pass

    if os.environ.get(name):
        return "[green]Yes (process scope)[/green]"

    return "[red]No[/red]"