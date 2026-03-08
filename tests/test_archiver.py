import tempfile
from pathlib import Path
from core.archiver import create_archive, extract_archive


def test_create_and_extract_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test file
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("hello")

        # Create archive
        archive_path = Path(tmpdir) / "test.tar.gz"
        create_archive(archive_path, [test_file], tmpdir)

        # Verify archive exists
        assert archive_path.exists()


def test_extract_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        # First create test archive
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("hello")
        archive_path = Path(tmpdir) / "test.tar.gz"
        create_archive(archive_path, [test_file], tmpdir)

        # Extract
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir()
        extract_archive(archive_path, extract_dir)

        # Verify content
        extracted = extract_dir / "test.txt"
        assert extracted.exists()
        assert extracted.read_text() == "hello"
