import json
import shutil
import tempfile
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional
from rich.console import Console
from rich.table import Table

from core.config import get_claude_path
from core.archiver import extract_archive

console = Console()


@dataclass
class RestoreItem:
    name: str
    description: str
    has_current: bool
    current_value: str
    backup_value: str


def parse_backup_metadata(archive_dir: Path) -> dict:
    """Parse backup metadata.json from archive directory.

    Args:
        archive_dir: Path to extracted archive directory

    Returns:
        Metadata dictionary

    Raises:
        ValueError: If metadata.json not found
    """
    meta_path = archive_dir / "metadata.json"
    if not meta_path.exists():
        raise ValueError("Invalid backup: metadata.json not found")

    with open(meta_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _get_model_from_settings(settings_path: Path) -> str:
    """Extract model name from settings.json"""
    try:
        with open(settings_path, encoding='utf-8') as f:
            settings = json.load(f)
            return settings.get('model', 'unknown')
    except (json.JSONDecodeError, IOError):
        return 'unknown'


def get_restore_items(archive_dir: Path, claude_path: Path) -> List[RestoreItem]:
    """Get list of items that can be restored from archive.

    Args:
        archive_dir: Path to extracted archive directory
        claude_path: Path to Claude configuration directory

    Returns:
        List of RestoreItem objects
    """
    items = []

    # Check settings.json
    settings_path = claude_path / "settings.json"
    backup_settings = archive_dir / "settings" / "settings.json"

    has_current = settings_path.exists()
    current_model = "unknown"
    backup_model = "unknown"

    if has_current:
        current_model = _get_model_from_settings(settings_path)

    if backup_settings.exists():
        backup_model = _get_model_from_settings(backup_settings)

    items.append(RestoreItem(
        name="settings",
        description="基础配置文件",
        has_current=has_current,
        current_value=f"model={current_model}",
        backup_value=f"model={backup_model}"
    ))

    # Check plugins directory
    plugins_path = claude_path / "plugins"
    backup_plugins = archive_dir / "plugins"

    has_plugins = plugins_path.exists()
    backup_plugins_count = 0
    current_plugins_count = 0

    if backup_plugins.exists():
        backup_plugins_count = len([d for d in backup_plugins.iterdir() if d.is_dir()])

    if has_plugins:
        current_plugins_count = len([d for d in plugins_path.iterdir() if d.is_dir()])

    items.append(RestoreItem(
        name="plugins",
        description="插件系统",
        has_current=has_plugins,
        current_value=f"{current_plugins_count} plugins",
        backup_value=f"{backup_plugins_count} plugins"
    ))

    return items


def restore_item(item: RestoreItem, archive_dir: Path, claude_path: Path) -> bool:
    """Restore a single item from archive.

    Args:
        item: RestoreItem to restore
        archive_dir: Path to extracted archive directory
        claude_path: Path to Claude configuration directory

    Returns:
        True if restore succeeded, False otherwise
    """
    if item.name == "settings":
        src = archive_dir / "settings" / "settings.json"
        dst = claude_path / "settings.json"
        if src.exists():
            # Create parent directory if needed
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            return True

    elif item.name == "plugins":
        src = archive_dir / "plugins"
        dst = claude_path / "plugins"
        if src.exists():
            # Create parent directory if needed
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Copy entire directory
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            return True

    return False


def restore_from_archive(
    archive_path: Path,
    selections: Dict[str, bool],
    claude_path: Optional[Path] = None
) -> None:
    """Restore selected items from archive.

    Args:
        archive_path: Path to backup archive file
        selections: Dictionary mapping item names to restore flag
        claude_path: Optional Claude config path (defaults to get_claude_path())
    """
    if claude_path is None:
        claude_path = get_claude_path()

    # Extract to temporary directory
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir(exist_ok=True)

        console.print("[yellow]正在解压备份...[/yellow]")
        metadata = extract_archive(archive_path, extract_dir)

        # Display backup info
        console.print(f"\n[cyan]Backup: {metadata.get('created_at', 'Unknown')}[/cyan]")
        console.print(f"[cyan]Platform: {metadata.get('platform', 'Unknown')}[/cyan]")
        console.print(f"[cyan]Version: {metadata.get('version', 'Unknown')}[/cyan]\n")

        # Get restore items
        items = get_restore_items(extract_dir, claude_path)

        # Display restore table
        table = Table(title="可恢复的项目", show_header=True, header_style="bold magenta")
        table.add_column("项目", style="cyan", width=20)
        table.add_column("描述", style="white", width=20)
        table.add_column("当前值", style="yellow", width=25)
        table.add_column("备份值", style="green", width=25)
        table.add_column("状态", style="white", width=10)

        for item in items:
            will_restore = selections.get(item.name, False)
            status = "[green]将恢复[/green]" if will_restore else "[dim]跳过[/dim]"
            table.add_row(
                item.name,
                item.description,
                item.current_value if item.has_current else "[dim]不存在[/dim]",
                item.backup_value,
                status
            )

        console.print(table)

        # Perform restore
        console.print("\n[yellow]开始恢复...[/yellow]")
        restored_count = 0
        for item in items:
            if selections.get(item.name, False):
                if restore_item(item, extract_dir, claude_path):
                    console.print(f"  [green]✓[/green] {item.name}: {item.description}")
                    restored_count += 1
                else:
                    console.print(f"  [red]✗[/red] {item.name}: 恢复失败")

        if restored_count > 0:
            console.print(f"\n[green]成功恢复 {restored_count} 个项目[/green]")
        else:
            console.print("\n[yellow]没有项目被恢复[/yellow]")


def list_archive_contents(archive_path: Path) -> dict:
    """List contents of backup archive without extracting.

    Args:
        archive_path: Path to backup archive file

    Returns:
        Metadata dictionary from archive
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir(exist_ok=True)
        metadata = extract_archive(archive_path, extract_dir)
        return metadata
