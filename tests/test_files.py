import pathlib
import tempfile
from typer.testing import CliRunner
from devtool.cli import app

runner = CliRunner()


def test_find_large_invalid_path():
    result = runner.invoke(app, ["files", "find-large", "/nonexistent"])
    assert result.exit_code != 0


def test_find_large_empty_dir():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["files", "find-large", tmp])
        assert result.exit_code == 0
        assert "No" in result.stdout or "Found 0" in result.stdout or "0 B" in result.stdout


def test_find_large_finds_files():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "big.txt").write_text("x" * 10000)
        (root / "small.txt").write_text("x")
        result = runner.invoke(app, ["files", "find-large", tmp, "--min-size", "1KB"])
        assert result.exit_code == 0
        assert "big.txt" in result.stdout
        assert "small.txt" not in result.stdout


def test_find_large_min_size():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "a.txt").write_text("x" * 500)
        result = runner.invoke(app, ["files", "find-large", tmp, "--min-size", "1KB"])
        assert result.exit_code == 0
        assert "Found 0" in result.stdout or "No" in result.stdout


def test_find_large_top_n():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for i in range(5):
            (root / f"file{i}.txt").write_text("x" * (i + 1) * 100)
        result = runner.invoke(app, ["files", "find-large", tmp, "--min-size", "100B", "--top", "2"])
        assert result.exit_code == 0
        assert "file4" in result.stdout
        assert "file3" in result.stdout


def test_duplicates_invalid_path():
    result = runner.invoke(app, ["files", "duplicates", "/nonexistent"])
    assert result.exit_code != 0


def test_duplicates_no_duplicates():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "a.txt").write_text("content_a")
        (root / "b.txt").write_text("content_b")
        result = runner.invoke(app, ["files", "duplicates", tmp])
        assert result.exit_code == 0
        assert "No duplicate" in result.stdout


def test_duplicates_finds_duplicates():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        content = "duplicate content here" * 100
        (root / "original.txt").write_text(content)
        (root / "copy.txt").write_text(content)
        (root / "unique.txt").write_text("something else")
        result = runner.invoke(app, ["files", "duplicates", tmp])
        assert result.exit_code == 0
        assert "original.txt" in result.stdout
        assert "copy.txt" in result.stdout


def test_duplicates_min_size_filter():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        content = "tiny"
        (root / "a.txt").write_text(content)
        (root / "b.txt").write_text(content)
        result = runner.invoke(app, ["files", "duplicates", tmp, "--min-size", "1KB"])
        assert result.exit_code == 0
        assert "No duplicate" in result.stdout


def test_empty_invalid_path():
    result = runner.invoke(app, ["files", "empty", "/nonexistent"])
    assert result.exit_code != 0


def test_empty_finds_empty_files():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "empty.txt").touch()
        (root / "not_empty.txt").write_text("x")
        result = runner.invoke(app, ["files", "empty", tmp])
        assert result.exit_code == 0
        assert "empty.txt" in result.stdout
        assert "not_empty.txt" not in result.stdout


def test_empty_finds_empty_dirs():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        empty_dir = root / "empty_dir"
        empty_dir.mkdir()
        result = runner.invoke(app, ["files", "empty", tmp])
        assert result.exit_code == 0
        assert "empty_dir" in result.stdout


def test_empty_clean_dir():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "file.txt").write_text("x")
        result = runner.invoke(app, ["files", "empty", tmp])
        assert result.exit_code == 0
        assert "0" in result.stdout


def test_stats_invalid_path():
    result = runner.invoke(app, ["files", "stats", "/nonexistent"])
    assert result.exit_code != 0


def test_stats_empty_dir():
    with tempfile.TemporaryDirectory() as tmp:
        result = runner.invoke(app, ["files", "stats", tmp])
        assert result.exit_code == 0
        assert "Files" in result.stdout or "0" in result.stdout


def test_stats_counts():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "a.py").write_text("x")
        (root / "b.py").write_text("y")
        (root / "c.txt").write_text("z")
        sub = root / "src"
        sub.mkdir()
        (sub / "d.py").write_text("w")
        result = runner.invoke(app, ["files", "stats", tmp])
        assert result.exit_code == 0
        assert "3" in result.stdout or "Files" in result.stdout
        assert ".py" in result.stdout
        assert ".txt" in result.stdout