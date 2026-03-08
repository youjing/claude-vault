import pytest
from core.config import get_claude_path, get_archives_dir

def test_get_claude_path_exists():
    path = get_claude_path()
    assert path.exists()
    assert path.name == ".claude"

def test_get_archives_dir():
    path = get_archives_dir()
    assert "archives" in str(path)
