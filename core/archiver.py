import tarfile
import json
from pathlib import Path
from datetime import datetime
from typing import List


def create_archive(archive_path: Path, files: List[Path], base_dir: Path, metadata: dict = None) -> None:
    """Create compressed archive"""
    if metadata is None:
        metadata = {}

    base_dir = Path(base_dir)

    with tarfile.open(archive_path, "w:gz") as tar:
        # Add metadata.json
        meta_path = base_dir / "metadata.json"
        with open(meta_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        tar.add(meta_path, arcname="metadata.json")
        meta_path.unlink()

        # Add files
        for file_path in files:
            if file_path.is_file():
                tar.add(file_path, arcname=file_path.name)
            elif file_path.is_dir():
                parent = file_path.parent
                for item in file_path.rglob("*"):
                    if item.is_file():
                        arcname = str(item.relative_to(parent))
                        tar.add(item, arcname=arcname)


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
