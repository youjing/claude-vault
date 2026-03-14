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


def display_backup_details(manifest: Manifest, verbose: bool = False) -> None:
    """显示备份详细信息

    Args:
        manifest: 备份清单对象
        verbose: 是否显示详细信息（所有 skills 列表）
    """
    from collections import defaultdict

    # 配置详情
    console.print("\n[bold cyan]📋 配置详情:[/bold cyan]")
    console.print(f"  • 模型: [yellow]{manifest.settings.model}[/yellow]")
    console.print(f"  • API Base URL: [yellow]{manifest.settings.api_base_url}[/yellow]")
    console.print(f"  • API Token: [yellow]{manifest.settings.api_token_masked}[/yellow]")
    console.print(f"  • 已启用插件: [yellow]{manifest.settings.enabled_plugins_count}[/yellow] 个")

    # 系统环境信息
    console.print(f"\n[bold cyan]💻 系统环境:[/bold cyan]")
    console.print(f"  • 平台: [yellow]{manifest.system.platform}[/yellow]")
    console.print(f"  • Python: [yellow]{manifest.system.python_version}[/yellow]")
    console.print(f"  • Shell: [yellow]{manifest.system.shell}[/yellow]")
    console.print(f"  • Claude 路径: [yellow]{manifest.system.claude_install_path}[/yellow]")

    # 插件列表
    if manifest.plugins:
        console.print(f"\n[bold cyan]📦 已安装插件 ([yellow]{len(manifest.plugins)}[/yellow] 个):[/bold cyan]")
        for i, plugin in enumerate(manifest.plugins[:10], 1):  # 最多显示 10 个
            # 截断过长的版本号
            version = plugin.version[:16] + "..." if len(plugin.version) > 16 else plugin.version
            console.print(f"  {i}. [green]{plugin.name}[/green]@[cyan]{version}[/cyan] "
                          f"([dim]{plugin.source}[/dim])")
        if len(manifest.plugins) > 10:
            console.print(f"  ... 还有 [yellow]{len(manifest.plugins) - 10}[/yellow] 个插件")

    # Skills 列表 - 始终显示
    console.print(f"\n[bold cyan]🎯 Skills ([yellow]{len(manifest.skills)}[/yellow] 个):[/bold cyan]")

    if manifest.skills:
        # 分离用户自定义 Skills 和插件 Skills
        user_skills = []
        plugin_skills = []

        for skill in manifest.skills:
            if skill.location.startswith("user/"):
                user_skills.append(skill)
            else:
                plugin_skills.append(skill)

        # 显示用户自定义 Skills
        if user_skills:
            console.print(f"  [bold]用户自定义 Skills ([yellow]{len(user_skills)}[/yellow] 个):[/bold]")
            for skill in user_skills:
                console.print(f"    • [green]{skill.name}[/green] [dim]({skill.location})[/dim]")
            if plugin_skills:
                console.print()

        # 显示插件 Skills
        if plugin_skills:
            if user_skills:
                console.print(f"  [bold]插件 Skills ([yellow]{len(plugin_skills)}[/yellow] 个):[/bold]")
            # 按插件分组显示 (source/plugin)
            skills_by_plugin = defaultdict(list)
            for skill in plugin_skills:
                # location 格式: source/plugin/version/skills/skill
                parts = skill.location.split('/')
                if len(parts) >= 2:
                    plugin_key = f"{parts[0]}/{parts[1]}"
                    skills_by_plugin[plugin_key].append(skill.name)

            # 按插件名排序并显示
            for plugin_key, skill_names in sorted(skills_by_plugin.items()):
                count = len(skill_names)
                if verbose or count <= 5:
                    # 详细模式或 skills 数量少时，显示所有
                    skills_str = ", ".join([f"[green]{s}[/green]" for s in skill_names])
                    console.print(f"  • [cyan]{plugin_key}[/cyan]: [yellow]{count}[/yellow] skills")
                    console.print(f"    {skills_str}")
                else:
                    # 简洁模式，只显示前 5 个
                    displayed = skill_names[:5]
                    skills_str = ", ".join([f"[green]{s}[/green]" for s in displayed])
                    console.print(f"  • [cyan]{plugin_key}[/cyan]: [yellow]{count}[/yellow] skills - {skills_str} [dim]...还有 {count - 5} 个[/dim]")
    else:
        console.print("  [dim]未找到任何 Skills[/dim]")
        console.print("  [dim]提示: Skills 存储在插件目录中，可能当前插件不包含 Skills[/dim]")
        console.print("  [dim]      用户自定义 Skills 可存放在 ~/.claude/skills/[/dim]")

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
