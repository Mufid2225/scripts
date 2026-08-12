import html
import socket
import ssl
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

import typer
from rich.console import Console
from rich.table import Table

web_app = typer.Typer(no_args_is_help=True)
console = Console()


def _fetch_url(url: str, timeout: float = 10.0) -> tuple[str, str, int, str, dict, float]:
    """Fetch URL, return (content, final_url, status, reason, headers, latency_ms)."""
    parsed = urlparse(url)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    start = time.monotonic()

    req = Request(url, headers={"User-Agent": "devtool/0.1"})
    response = urlopen(req, timeout=timeout)

    latency = (time.monotonic() - start) * 1000
    content = response.read()
    final_url = response.geturl()
    status = response.status
    reason = response.reason
    headers = dict(response.headers)

    return content.decode("utf-8", errors="replace"), final_url, status, reason, headers, latency


def _normalize_url(base_url: str, href: str) -> str | None:
    """Normalize relative URL to absolute, skip non-http schemes."""
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
        return None
    try:
        abs_url = urljoin(base_url, href)
        parsed = urlparse(abs_url)
        if parsed.scheme not in ("http", "https"):
            return None
        return abs_url
    except (ValueError, TypeError):
        return None


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._in_title = False
        self.title = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


class LinkParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self._links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for attr_name, attr_val in attrs:
                if attr_name == "href" and attr_val:
                    normalized = _normalize_url(self.base_url, attr_val)
                    if normalized:
                        self._links.append(normalized)

    @property
    def links(self) -> list[str]:
        return self._links


class MetaTagParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self.title = ""
        self.meta: dict[str, str] = {}
        self._in_title = False
        self._title_buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if tag == "title":
            self._in_title = True
            return

        if tag == "meta":
            name = attrs_dict.get("name", "").lower()
            prop = attrs_dict.get("property", "").lower()
            content = attrs_dict.get("content", "")
            key = prop or name
            if key and content:
                self.meta[key] = content

        if tag == "link":
            rel = attrs_dict.get("rel", "")
            href = attrs_dict.get("href", "")
            if rel == "canonical" and href:
                normalized = _normalize_url(self.base_url, href)
                if normalized:
                    self.meta["canonical"] = normalized

    def handle_data(self, data):
        if self._in_title:
            self._title_buf.append(data)

    def handle_endtag(self, tag):
        if tag == "title" and self._in_title:
            self._in_title = False
            self.title = "".join(self._title_buf).strip()


@web_app.command(name="inspect")
def web_inspect(
    url: str = typer.Argument(..., help="URL to inspect."),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Request timeout in seconds."),
):
    """Inspect a web page: status, size, title, SSL, latency."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    try:
        content, final_url, status, reason, headers, latency = _fetch_url(url, timeout=timeout)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)

    # Extract title
    parser = TitleParser()
    try:
        parser.feed(content)
    except Exception:
        pass

    content_type = headers.get("Content-Type", "-")
    content_length = len(content.encode("utf-8"))
    size_str = _format_size(content_length)

    # SSL check
    parsed = urlparse(final_url)
    ssl_status = "-"
    if parsed.scheme == "https":
        host = parsed.hostname or ""
        port = parsed.port or 443
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.create_connection((host, port), timeout=timeout), server_hostname=host) as sock:
                cert = sock.getpeercert()
                ssl_status = f"[green]Valid[/green] | Expires: {cert.get('notAfter', '-')}"
        except Exception as e:
            ssl_status = f"[red]Error: {e}[/red]"

    table = Table(title="Web Inspection", show_header=False)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("URL", url)
    table.add_row("Final URL", final_url)
    table.add_row("Status", f"[green]{status} {reason}[/green]" if status < 400 else f"[red]{status} {reason}[/red]")
    table.add_row("Content-Type", content_type)
    table.add_row("Size", size_str)
    table.add_row("Title", parser.title.strip() or "[dim]No title[/dim]")
    table.add_row("SSL", ssl_status)
    table.add_row("Response", f"{latency:.0f} ms")

    console.print(table)


def _format_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


@web_app.command(name="links")
def web_links(
    url: str = typer.Argument(..., help="URL to extract links from."),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Request timeout in seconds."),
    internal_only: bool = typer.Option(False, "--internal", help="Show only internal links."),
    external_only: bool = typer.Option(False, "--external", help="Show only external links."),
):
    """Extract all links from a web page."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    parsed_base = urlparse(url)
    base_domain = parsed_base.hostname or ""

    try:
        content, final_url, _, _, _, _ = _fetch_url(url, timeout=timeout)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)

    parser = LinkParser(final_url)
    try:
        parser.feed(content)
    except Exception:
        pass

    all_links = parser.links

    internal = []
    external = []
    seen = set()

    for link in all_links:
        if link in seen:
            continue
        seen.add(link)
        parsed = urlparse(link)
        if parsed.hostname == base_domain:
            internal.append(link)
        else:
            external.append(link)

    table = Table(title=f"Links from [bold]{base_domain}[/bold]")
    table.add_column("Type", style="cyan", width=10)
    table.add_column("URL", style="white")

    if not external_only:
        for link in internal:
            table.add_row("[dim]internal[/dim]", link)

    if not internal_only:
        for link in external:
            table.add_row("external", link)

    console.print(table)
    console.print(f"\n[dim]Internal: {len(internal)} | External: {len(external)}[/dim]")


@web_app.command(name="metadata")
def web_metadata(
    url: str = typer.Argument(..., help="URL to extract metadata from."),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Request timeout in seconds."),
):
    """Extract page metadata: title, description, OG, Twitter, robots."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    try:
        content, final_url, _, _, _, _ = _fetch_url(url, timeout=timeout)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)

    parser = MetaTagParser(final_url)
    try:
        parser.feed(content)
    except Exception:
        pass

    meta = parser.meta
    title = parser.title

    table = Table(title="Page Metadata", show_header=False)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")

    # Basic
    table.add_row("Title", title or meta.get("title", "[dim]No title[/dim]"))
    table.add_row("Description", meta.get("description", "[dim]No description[/dim]"))
    table.add_row("Canonical", meta.get("canonical", "[dim]No canonical[/dim]"))
    table.add_row("Robots", meta.get("robots", "[dim]No robots tag[/dim]"))

    # Open Graph
    og_keys = {k: v for k, v in meta.items() if k.startswith("og:")}
    if og_keys:
        table.add_row("", "")
        table.add_row("[bold]Open Graph[/bold]", "")
        for key in sorted(og_keys):
            val = og_keys[key]
            if key == "og:image":
                val = val[:80] + ("..." if len(val) > 80 else "")
            table.add_row(f"  {key}", val)

    # Twitter
    tw_keys = {k: v for k, v in meta.items() if k.startswith("twitter:")}
    if tw_keys:
        table.add_row("", "")
        table.add_row("[bold]Twitter Card[/bold]", "")
        for key in sorted(tw_keys):
            table.add_row(f"  {key}", tw_keys[key])

    console.print(table)