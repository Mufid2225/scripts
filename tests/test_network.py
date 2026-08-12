from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def test_port_check_invalid_port():
    result = runner.invoke(app, ["network", "port", "127.0.0.1", "99999"])
    assert result.exit_code != 0


def test_port_check_closed():
    result = runner.invoke(app, ["network", "port", "127.0.0.1", "19999", "--timeout", "1"])
    assert "closed" in result.stdout.lower() or result.exit_code != 0


def test_http_check_valid():
    result = runner.invoke(app, ["network", "http", "https://httpbin.org/status/200", "--timeout", "10"])
    assert result.exit_code == 0
    assert "200" in result.stdout or "Status" in result.stdout


def test_http_check_invalid_url():
    result = runner.invoke(app, ["network", "http", "https://this-domain-should-not-exist-123456.com", "--timeout", "3"])
    assert result.exit_code != 0 or "Error" in result.stdout


def test_http_check_adds_https():
    result = runner.invoke(app, ["network", "http", "httpbin.org/status/200", "--timeout", "10"])
    assert "https://" in result.stdout


def test_dns_lookup_valid():
    result = runner.invoke(app, ["network", "dns", "google.com"])
    assert result.exit_code == 0
    assert "A" in result.stdout or "DNS" in result.stdout


def test_dns_lookup_nxdomain():
    result = runner.invoke(app, ["network", "dns", "this-domain-should-not-exist-98765.com"])
    assert result.exit_code != 0