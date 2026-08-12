import pathlib
import tempfile
from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def test_project_info_invalid_path():
    result = runner.invoke(app, ["project", "info", "/nonexistent/path"])
    assert result.exit_code != 0


def test_project_info_valid_path():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["project", "info", tmp])
        assert result.exit_code == 0
        assert "Project" in result.stdout


def test_project_info_detects_python():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "pyproject.toml").write_text("[project]\nname='test'")
        result = runner.invoke(app, ["project", "info", tmp])
        assert result.exit_code == 0
        assert "Python" in result.stdout


def test_project_info_detects_typescript():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "tsconfig.json").write_text("{}")
        (root / "package.json").write_text("{}")
        result = runner.invoke(app, ["project", "info", tmp])
        assert result.exit_code == 0
        assert "TypeScript" in result.stdout


def test_project_info_detects_git():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".git").mkdir()
        result = runner.invoke(app, ["project", "info", tmp])
        assert result.exit_code == 0
        assert "Yes" in result.stdout


def test_project_tree_valid():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "src").mkdir()
        (root / "src" / "main.py").write_text("print('hello')")
        (root / "README.md").write_text("# Test")
        result = runner.invoke(app, ["project", "tree", tmp, "--depth", "3"])
        assert result.exit_code == 0
        assert "main.py" in result.stdout
        assert "README.md" in result.stdout


def test_project_tree_invalid_path():
    result = runner.invoke(app, ["project", "tree", "/nonexistent"])
    assert result.exit_code != 0


def test_project_tree_ignores_git():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".git").mkdir()
        (root / "src").mkdir()
        result = runner.invoke(app, ["project", "tree", tmp, "--depth", "2"])
        assert result.exit_code == 0
        assert ".git" not in result.stdout
        assert "src" in result.stdout