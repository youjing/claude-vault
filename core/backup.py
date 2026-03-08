import platform
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from rich.console import Console
from rich.table import Table

from core.config import get_claude_path, get_archives_dir
from core.archiver import create_archive, generate_archive_name
from core.manifest import (
    create_manifest,
    save_manifest,
    Manifest,
    PluginInfo,
    SkillInfo
)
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


def display_backup_details(manifest: Manifest) -> None:
    """显示备份详细信息"""
    # 配置详情
    console.print("\n[bold cyan]📋 配置详情:[/bold cyan]")
    console.print(f"  • 模型: [yellow]{manifest.settings.model}[/yellow]")
    console.print(f"  • API Base URL: [yellow]{manifest.settings.api_base_url}[/yellow]")
    console.print(f"  • API Token: [yellow]{manifest.settings.api_token_masked}[/yellow]")
    console.print(f"  • 已启用插件: [yellow]{manifest.settings.enabled_plugins_count}[/yellow] 个")

    # 插件列表
    if manifest.plugins:
        console.print(f"\n[bold cyan]📦 已安装插件 ([yellow]{len(manifest.plugins)}[/yellow] 个):[/bold cyan]")
        for i, plugin in enumerate(manifest.plugins[:10], 1):  # 最多显示 10 个
            console.print(f"  {i}. [green]{plugin.name}[/green]@[cyan]{plugin.version}[/cyan] "
                          f"([dim]{plugin.source}[/dim])")
        if len(manifest.plugins) > 10:
            console.print(f"  ... 还有 [yellow]{len(manifest.plugins) - 10}[/yellow] 个插件")

    # Skills 列表
    if manifest.skills:
        console.print(f"\n[bold cyan]🎯 Skills ([yellow]{len(manifest.skills)}[/yellow] 个):[/bold cyan]")
        # 按来源分组显示
        skills_by_source = {}
        for skill in manifest.skills:
            source = skill.location.split('/')[0]
            if source not in skills_by_source:
                skills_by_source[source] = []
            skills_by_source[source].append(skill.name)

        for source, skill_names in skills_by_source.items():
            displayed = skill_names[:5]  # 每个来源最多显示 5 个
            console.print(f"  • [cyan]{source}[/cyan]: {', '.join(displayed)}")
            if len(skill_names) > 5:
                console.print(f"    ... 还有 [yellow]{len(skill_names) - 5}[/yellow] 个")

    # 文件统计
    console.print(f"\n[bold cyan]📊 文件统计:[/bold cyan]")
    for path, size in manifest.files.items():
        console.print(f"  • {path}: [yellow]{size}[/yellow]")


def create_backup(archives_dir: Optional[Path] = None) -> Path:
    """创建备份"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    claude_path = get_claude_path()
    items = get_backup_items()

    console.print("\n[yellow]正在扫描 Claude 配置...[/yellow]")

    # 创建 manifest 以获取详细信息
    manifest = create_manifest(claude_path, items, 0)

    # 显示详细信息
    display_backup_details(manifest)

    # 创建临时目录用于准备归档
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_base = Path(tmpdir)

        # 计算总大小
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

        # 更新 manifest 的文件大小信息
        manifest.files = {
            item.archive_path: manifest.files.get(item.archive_path, "unknown")
            for item in items
        }

        # 创建 metadata
        metadata = BackupMetadata(items=items_metadata, size=total_size)

        # 生成归档文件名
        archive_name = generate_archive_name()
        archive_path = archives_dir / archive_name

        console.print(f"\n备份名称: [cyan]{archive_name}[/cyan]")
        size_mb = total_size / 1024 / 1024
        console.print(f"预计大小: [cyan]~{size_mb:.1f} MB[/cyan]")

        # 创建归档（包含 manifest）
        with console.status("[bold green]正在创建备份..."):
            try:
                # 创建归档时包含 manifest
                create_archive(archive_path, items, temp_base, metadata.to_dict(), manifest.to_dict())
            except Exception as e:
                console.print(f"[red]创建备份时出错: {e}[/red]")
                raise

    console.print(f"[green]✓ 备份完成: {archive_path}[/green]")
    return archive_path


def list_backups(archives_dir: Optional[Path] = None) -> List[Path]:
    """列出所有备份"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    archives = sorted(archives_dir.glob("claude-backup-*.tar.gz"), reverse=True)

    if not archives:
        console.print("[yellow]没有找到备份文件[/yellow]")
        return []

    return archives
