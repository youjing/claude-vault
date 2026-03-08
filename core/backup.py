import platform
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from rich.console import Console

from core.config import get_claude_path, get_archives_dir
from core.archiver import create_archive, generate_archive_name
from utils.path_helper import get_backup_items, BackupItem

console = Console()


class BackupMetadata:
    def __init__(self, items: dict, size: int = 0):
        self.version = "1.0"
        self.created_at = datetime.now().isoformat()
        self.platform = platform.system().lower()
        self.items = items
        self.size_bytes = size

    def to_dict(self):
        return {
            "version": self.version,
            "created_at": self.created_at,
            "platform": self.platform,
            "items": self.items,
            "size_bytes": self.size_bytes
        }


def create_backup(archives_dir: Optional[Path] = None) -> Path:
    """Create backup archive"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    claude_path = get_claude_path()
    items = get_backup_items()

    console.print("\n[yellow]Scanning Claude configuration...[/yellow]")
    for item in items:
        console.print(f"  {item.description}")

    # Create temporary directory for preparing archive
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_base = Path(tmpdir)

        # Calculate total size and build items metadata
        total_size = 0
        items_metadata = {}
        for item in items:
            if item.source_path.is_file():
                total_size += item.source_path.stat().st_size
            elif item.source_path.is_dir():
                for file_path in item.source_path.rglob("*"):
                    if file_path.is_file():
                        total_size += file_path.stat().st_size
            items_metadata[item.name] = True

        # Create metadata using BackupMetadata class
        metadata = BackupMetadata(items=items_metadata, size=total_size)

        # Generate archive filename
        archive_name = generate_archive_name()
        archive_path = archives_dir / archive_name

        console.print(f"\nBackup name: [cyan]{archive_name}[/cyan]")

        # Create archive with error handling
        with console.status("[bold green]Creating backup..."):
            try:
                create_archive(archive_path, items, temp_base, metadata.to_dict())
            except Exception as e:
                console.print(f"[red]Error creating backup: {e}[/red]")
                raise

    console.print(f"[green]Backup complete: {archive_path}[/green]")
    return archive_path


def list_backups(archives_dir: Optional[Path] = None) -> List[Path]:
    """List all backup archives"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    archives = sorted(archives_dir.glob("claude-backup-*.tar.gz"), reverse=True)

    if not archives:
        console.print("[yellow]No backup files found[/yellow]")
        return []

    return archives
