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


# --- env check tests ---

def test_check_invalid_path():
    result = runner.invoke(app, ["env", "check", "/nonexistent"])
    assert result.exit_code != 0


def test_check_no_env():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "No .env" in result.stdout or "No env" in result.stdout.lower()


def test_check_with_env():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret123\nPORT=3000\nDATABASE_URL=pg://localhost\n")
        (root / ".env.example").write_text("API_KEY=\nPORT=\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert ".env" in result.stdout
        assert "DATABASE_URL" in result.stdout
        assert "missing variable" in result.stdout.lower()


def test_check_env_gitignored():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _init_git_repo(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        (root / ".gitignore").write_text(".env\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "gitignored" in result.stdout.lower()


def test_check_env_not_gitignored():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _init_git_repo(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "tracked" in result.stdout.lower() or "not tracked" in result.stdout.lower()


def test_check_with_example():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\nDATABASE_URL=pg://localhost\n")
        (root / ".env.example").write_text("API_KEY=\nDATABASE_URL=\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert ".env.example" in result.stdout


def test_check_missing_example():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "missing" in result.stdout.lower()


def test_check_env_vs_example_mismatch():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\nDATABASE_URL=pg://localhost\n")
        (root / ".env.example").write_text("DATABASE_URL=\nPORT=3000\n")
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "API_KEY" in result.stdout
        assert "PORT" in result.stdout


def test_check_suspicious_tracked():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        _init_git_repo(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        (root / ".gitignore").write_text(".env\n")
        (root / "credentials.json").write_text('{"key": "value"}')
        subprocess.run(["git", "-C", tmp, "add", "credentials.json"], capture_output=True, timeout=10)
        subprocess.run(["git", "-C", tmp, "commit", "-m", "add creds"], capture_output=True, timeout=10)
        result = runner.invoke(app, ["env", "check", tmp])
        assert result.exit_code == 0
        assert "credentials.json" in result.stdout


# --- env compare tests ---

def test_compare_invalid_path():
    result = runner.invoke(app, ["env", "compare", "/nonexistent"])
    assert result.exit_code != 0


def test_compare_no_env():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code != 0


def test_compare_no_example():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code != 0


def test_compare_same_vars():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\nPORT=3000\n")
        (root / ".env.example").write_text("API_KEY=\nPORT=\n")
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code == 0
        assert "same" in result.stdout.lower() or "API_KEY" in result.stdout


def test_compare_missing_in_example():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\nDATABASE_URL=pg://localhost\n")
        (root / ".env.example").write_text("DATABASE_URL=\n")
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code == 0
        assert "API_KEY" in result.stdout
        assert "example" in result.stdout.lower()


def test_compare_missing_in_env():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("API_KEY=secret\n")
        (root / ".env.example").write_text("API_KEY=\nREDIS_URL=\n")
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code == 0
        assert "REDIS_URL" in result.stdout


def test_compare_empty_files():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".env").write_text("# empty\n")
        (root / ".env.example").write_text("# empty\n")
        result = runner.invoke(app, ["env", "compare", tmp])
        assert result.exit_code == 0
        assert "No variables" in result.stdout or "same" in result.stdout.lower()