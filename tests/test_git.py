import pathlib
import subprocess
import tempfile
from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def _init_git_repo(path: str) -> pathlib.Path:
    subprocess.run(["git", "init", path], capture_output=True, timeout=10)
    subprocess.run(["git", "-C", path, "config", "user.email", "test@test.com"], capture_output=True, timeout=10)
    subprocess.run(["git", "-C", path, "config", "user.name", "Tester"], capture_output=True, timeout=10)
    root = pathlib.Path(path)
    (root / "README.md").write_text("# Test")
    subprocess.run(["git", "-C", path, "add", "."], capture_output=True, timeout=10)
    subprocess.run(["git", "-C", path, "commit", "-m", "initial commit"], capture_output=True, timeout=10)
    return root


def test_git_summary_non_repo():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["git", "summary", tmp])
        assert result.exit_code != 0


def test_git_summary_invalid_path():
    result = runner.invoke(app, ["git", "summary", "/nonexistent"])
    assert result.exit_code != 0


def test_git_summary_valid():
    with tempfile.TemporaryDirectory() as tmp:
        _init_git_repo(tmp)
        result = runner.invoke(app, ["git", "summary", tmp])
        assert result.exit_code == 0
        assert "Branch" in result.stdout or "master" in result.stdout
        assert "initial commit" in result.stdout or "Commit" in result.stdout
        assert "Clean" in result.stdout


def test_git_summary_dirty():
    with tempfile.TemporaryDirectory() as tmp:
        _init_git_repo(tmp)
        root = pathlib.Path(tmp)
        (root / "untracked.txt").write_text("hello")
        result = runner.invoke(app, ["git", "summary", tmp])
        assert result.exit_code == 0
        assert "Dirty" in result.stdout or "1" in result.stdout