import socket
import ssl
import time
from urllib.parse import urlparse
from urllib.request import urlopen

import typer
from rich.console import Console
from rich.table import Table

network_app = typer.Typer(no_args_is_help=True)
console = Console()


@network_app.command(name="port")
def port_check(
    host: str = typer.Argument(..., help="Hostname or IP address."),
    port: int = typer.Argument(..., help="Port number to check."),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Connection timeout in seconds."),
):
    """Check if a TCP port is open on the given host."""
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        console.print(f"[green][OK][/green] Port {port} is [bold green]open[/bold green] on {host}")
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        console.print(f"[red][FAIL][/red] Port {port} is [bold red]closed[/bold red] on {host}")
        console.print(f"  [dim]{e}[/dim]")
        raise typer.Exit(code=1)


@network_app.command(name="dns")
def dns_lookup(
    domain: str = typer.Argument(..., help="Domain name to look up."),
):
    """Look up DNS records (A, AAAA, MX, NS, TXT) for a domain."""
    try:
        import dns.resolver
    except ImportError:
        console.print("[red]Error:[/red] dnspython is required. Install with: pip install dnspython")
        raise typer.Exit(code=1)

    domain = domain.removesuffix(".")
    record_types = ["A", "AAAA", "MX", "NS", "TXT"]

    table = Table(title=f"DNS Records for [bold]{domain}[/bold]")
    table.add_column("Type", style="cyan")
    table.add_column("Value", style="white")

    for rtype in record_types:
        try:
            answers = dns.resolver.resolve(domain, rtype)
            for answer in answers:
                table.add_row(rtype, str(answer).replace('"', ""))
        except dns.resolver.NoAnswer:
            continue
        except dns.resolver.NXDOMAIN:
            console.print(f"[red]Error:[/red] Domain '{domain}' does not exist.")
            raise typer.Exit(code=1)
        except dns.resolver.NoNameservers:
            console.print(f"[red]Error:[/red] No nameservers available for '{domain}'.")
            raise typer.Exit(code=1)
        except Exception as e:
            table.add_row(rtype, f"[dim]Error: {e}[/dim]")

    if table.row_count == 0:
        console.print("[yellow]No DNS records found.[/yellow]")
        return

    console.print(table)


@network_app.command(name="http")
def http_check(
    url: str = typer.Argument(..., help="URL to check (e.g. https://example.com)."),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Request timeout in seconds."),
):
    """Check HTTP status, latency, SSL, and server info for a URL."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    parsed = urlparse(url)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    table = Table(title=f"HTTP Check: [bold]{url}[/bold]")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Host", host)
    table.add_row("Port", str(port))

    start = time.monotonic()
    ssl_info = "-"

    try:
        response = urlopen(url, timeout=timeout)
        elapsed = (time.monotonic() - start) * 1000
        table.add_row("Status", f"[green]{response.status} {response.reason}[/green]")
        table.add_row("Latency", f"{elapsed:.0f} ms")

        server = response.headers.get("Server", "-")
        table.add_row("Server", server)

        if parsed.scheme == "https":
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.create_connection((host, port), timeout=timeout), server_hostname=host) as sock:
                cert = sock.getpeercert()
                not_after = cert.get("notAfter", "-")
                issuer = dict(x[0] for x in cert.get("issuer", []))
                ssl_info = f"[green]Valid[/green] | Expires: {not_after}"
                table.add_row("SSL", ssl_info)
    except Exception as e:
        elapsed = (time.monotonic() - start) * 1000
        table.add_row("Status", f"[red]Error[/red]")
        table.add_row("Latency", f"{elapsed:.0f} ms")
        table.add_row("Error", str(e))

    console.print(table)