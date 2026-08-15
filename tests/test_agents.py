from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def test_agents_opencode():
    result = runner.invoke(app, ["agents", "opencode"])
    assert result.exit_code == 0
    assert "OpenCode" in result.stdout
    assert "oc-study" in result.stdout
    assert "oc-dev" in result.stdout
    assert "oc-review" in result.stdout
    assert "oc-agent" in result.stdout
    assert "study" in result.stdout
    assert "dev" in result.stdout
    assert "review" in result.stdout
    assert "agent" in result.stdout
    assert "autonomous" in result.stdout


def test_agents_opencode_descriptions():
    result = runner.invoke(app, ["agents", "opencode"])
    assert result.exit_code == 0
    assert "Belajar" in result.stdout
    assert "Implementasi" in result.stdout
    assert "Code review" in result.stdout
    assert "multi-step" in result.stdout


def test_agents_claude():
    result = runner.invoke(app, ["agents", "claude"])
    assert result.exit_code == 0
    assert "Claude Code" in result.stdout
    assert "claude-free" in result.stdout
    assert "claude-agent" in result.stdout
    assert "claude-fable" in result.stdout
    assert "claude-evolink" in result.stdout


def test_agents_claude_providers():
    result = runner.invoke(app, ["agents", "claude"])
    assert result.exit_code == 0
    assert "FreeModel" in result.stdout
    assert "AgentRouter" in result.stdout
    assert "Aerolink" in result.stdout
    assert "EvoLink" in result.stdout


def test_agents_claude_mcp_variants():
    result = runner.invoke(app, ["agents", "claude"])
    assert result.exit_code == 0
    assert "claude-free-mcp" in result.stdout
    assert "claude-agent-mcp" in result.stdout
    assert "claude-fable-mcp" in result.stdout
    assert "claude-evolink-mcp" in result.stdout


def test_agents_claude_env_vars():
    result = runner.invoke(app, ["agents", "claude"])
    assert result.exit_code == 0
    assert "AGENTROUTER_API_KEY" in result.stdout
    assert "FABLE_PROVIDER_API_KEY" in result.stdout
    assert "EVOLINK_API_KEY" in result.stdout


def test_agents_claude_base_urls():
    result = runner.invoke(app, ["agents", "claude"])
    assert result.exit_code == 0
    assert "agentrouter.org" in result.stdout
    assert "capi.aerolink.lat" in result.stdout
    assert "direct.evolink.ai" in result.stdout


def test_oc_info_valid_profile():
    result = runner.invoke(app, ["agents", "oc-info", "dev"])
    assert result.exit_code == 0
    assert "OpenCode" in result.stdout
    assert "dev" in result.stdout
    assert "oc-dev" in result.stdout
    assert "Skill" in result.stdout or "Skills" in result.stdout


def test_oc_info_study():
    result = runner.invoke(app, ["agents", "oc-info", "study"])
    assert result.exit_code == 0
    assert "study" in result.stdout
    assert "oc-study" in result.stdout


def test_oc_info_review():
    result = runner.invoke(app, ["agents", "oc-info", "review"])
    assert result.exit_code == 0
    assert "review" in result.stdout
    assert "oc-review" in result.stdout


def test_oc_info_agent():
    result = runner.invoke(app, ["agents", "oc-info", "agent"])
    assert result.exit_code == 0
    assert "agent" in result.stdout
    assert "oc-agent" in result.stdout
    assert "autonomous" in result.stdout


def test_oc_info_invalid_profile():
    result = runner.invoke(app, ["agents", "oc-info", "nonexistent"])
    assert result.exit_code != 0
    assert "not found" in result.stdout.lower()


def test_cc_info_free():
    result = runner.invoke(app, ["agents", "cc-info", "free"])
    assert result.exit_code == 0
    assert "FreeModel" in result.stdout
    assert "claude-free" in result.stdout
    assert "claude-free-mcp" in result.stdout


def test_cc_info_agent():
    result = runner.invoke(app, ["agents", "cc-info", "agent"])
    assert result.exit_code == 0
    assert "AgentRouter" in result.stdout
    assert "agentrouter.org" in result.stdout
    assert "AGENTROUTER_API_KEY" in result.stdout


def test_cc_info_fable():
    result = runner.invoke(app, ["agents", "cc-info", "fable"])
    assert result.exit_code == 0
    assert "Aerolink" in result.stdout
    assert "capi.aerolink.lat" in result.stdout
    assert "FABLE_PROVIDER_API_KEY" in result.stdout


def test_cc_info_evolink():
    result = runner.invoke(app, ["agents", "cc-info", "evolink"])
    assert result.exit_code == 0
    assert "EvoLink" in result.stdout
    assert "direct.evolink.ai" in result.stdout
    assert "EVOLINK_API_KEY" in result.stdout


def test_cc_info_invalid():
    result = runner.invoke(app, ["agents", "cc-info", "nonexistent"])
    assert result.exit_code != 0
    assert "not found" in result.stdout.lower()


def test_agents_help():
    result = runner.invoke(app, ["agents", "--help"])
    assert result.exit_code == 0
    assert "opencode" in result.stdout
    assert "claude" in result.stdout
    assert "oc-info" in result.stdout
    assert "cc-info" in result.stdout