import tempfile
from pathlib import Path
from core.backup import create_backup, BackupMetadata


def test_create_backup_creates_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        archives_dir = Path(tmpdir)
        archive_path = create_backup(archives_dir)

        assert archive_path.exists()
        assert archive_path.name.startswith("claude-backup-")
        assert archive_path.suffix == ".gz"
