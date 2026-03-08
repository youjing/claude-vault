import tarfile
import json
from pathlib import Path
from datetime import datetime
from typing import List, Union
from utils.path_helper import BackupItem


def create_archive(archive_path: Path, items: Union[List[Path], List[BackupItem]], base_dir: Path, metadata: dict = None, manifest: dict = None) -> None:
    """Create compressed archive.

    Args:
        archive_path: Path where the archive will be created
        items: List of Path objects (legacy) or BackupItem objects (preferred)
        base_dir: Base directory for temporary operations
        metadata: Metadata dictionary to include in archive
        manifest: Manifest dictionary to include in archive (v1.1)
    """
    if metadata is None:
        metadata = {}

    base_dir = Path(base_dir)

    with tarfile.open(archive_path, "w:gz") as tar:
        # Add metadata.json
        meta_path = base_dir / "metadata.json"
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        tar.add(meta_path, arcname="metadata.json")
        meta_path.unlink()

        # Add manifest.json if provided (v1.1)
        if manifest:
            manifest_path = base_dir / "manifest.json"
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, indent=2, ensure_ascii=False)
            tar.add(manifest_path, arcname="manifest.json")
            manifest_path.unlink()

        # Add files
        for item in items:
            # Handle both Path (legacy) and BackupItem objects
            if isinstance(item, Path):
                source_path = item
                archive_prefix = ""
            else:
                source_path = item.source_path
                archive_prefix = item.archive_path

            if source_path.is_file():
                if archive_prefix:
                    arcname = archive_prefix
                else:
                    arcname = source_path.name
                tar.add(source_path, arcname=arcname)
            elif source_path.is_dir():
                for file_path in source_path.rglob("*"):
                    if file_path.is_file():
                        if archive_prefix:
                            # For directories, archive_path should be like "plugins/"
                            # We strip trailing slash to properly join
                            prefix = archive_prefix.rstrip("/")
                            arcname = f"{prefix}/{file_path.relative_to(source_path)}"
                        else:
                            arcname = str(file_path)
                        tar.add(file_path, arcname=arcname)


def extract_archive(archive_path: Path, extract_dir: Path) -> dict:
    """Extract archive and return metadata"""
    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(extract_dir, filter="data")

    # Read metadata
    meta_path = extract_dir / "metadata.json"
    with open(meta_path, 'r') as f:
        return json.load(f)


def generate_archive_name() -> str:
    """Generate archive filename with timestamp"""
    return f"claude-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.tar.gz"
