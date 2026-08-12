from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def test_inspect_invalid_url():
    result = runner.invoke(app, ["web", "inspect", "https://this-domain-should-not-exist-123456.com", "--timeout", "3"])
    assert result.exit_code != 0


def test_inspect_valid():
    result = runner.invoke(app, ["web", "inspect", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Web Inspection" in result.stdout
    assert "example.com" in result.stdout
    assert "200" in result.stdout


def test_inspect_adds_https():
    result = runner.invoke(app, ["web", "inspect", "example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "https://" in result.stdout


def test_inspect_shows_title():
    result = runner.invoke(app, ["web", "inspect", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Example Domain" in result.stdout


def test_inspect_shows_ssl():
    result = runner.invoke(app, ["web", "inspect", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "SSL" in result.stdout


def test_inspect_shows_size():
    result = runner.invoke(app, ["web", "inspect", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Size" in result.stdout
    assert "KB" in result.stdout or "B" in result.stdout


def test_links_invalid_url():
    result = runner.invoke(app, ["web", "links", "https://this-domain-should-not-exist-123456.com", "--timeout", "3"])
    assert result.exit_code != 0


def test_links_valid():
    result = runner.invoke(app, ["web", "links", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Links" in result.stdout
    assert "example.com" in result.stdout


def test_links_internal():
    result = runner.invoke(app, ["web", "links", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Internal" in result.stdout or "internal" in result.stdout


def test_links_external():
    result = runner.invoke(app, ["web", "links", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "external" in result.stdout


def test_links_filter_internal():
    result = runner.invoke(app, ["web", "links", "https://example.com", "--internal", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Links" in result.stdout


def test_links_filter_external():
    result = runner.invoke(app, ["web", "links", "https://example.com", "--external", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Links" in result.stdout


def test_metadata_invalid_url():
    result = runner.invoke(app, ["web", "metadata", "https://this-domain-should-not-exist-123456.com", "--timeout", "3"])
    assert result.exit_code != 0


def test_metadata_valid():
    result = runner.invoke(app, ["web", "metadata", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Page Metadata" in result.stdout
    assert "Title" in result.stdout
    assert "Description" in result.stdout


def test_metadata_og():
    result = runner.invoke(app, ["web", "metadata", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Open Graph" in result.stdout or "No description" in result.stdout


def test_metadata_canonical():
    result = runner.invoke(app, ["web", "metadata", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Canonical" in result.stdout


def test_metadata_robots():
    result = runner.invoke(app, ["web", "metadata", "https://example.com", "--timeout", "10"])
    assert result.exit_code == 0
    assert "Robots" in result.stdout