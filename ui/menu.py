"""ui/menu.py"""
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from pathlib import Path
import tempfile
import datetime

from core.config import get_claude_path, get_archives_dir
from core.backup import create_backup, list_backups, display_backup_details
from core.restore import restore_from_archive, get_restore_items, parse_backup_metadata
from core.archiver import extract_archive
from core.manifest import load_manifest

console = Console()


def show_main_menu():
    """显示主菜单"""
    while True:
        console.print()
        console.print(Panel(
            "[bold cyan]Claude Code 备份恢复工具 v1.1[/bold cyan]\n\n"
            f"当前 Claude 配置路径: [yellow]{get_claude_path()}[/yellow]",
            border_style="cyan"
        ))

        action = questionary.select(
            "请选择操作:",
            choices=[
                "创建备份",
                "查看备份列表",
                "查看备份详情",
                "从备份恢复",
                "删除备份",
                "退出"
            ]
        ).ask()

        if action == "创建备份":
            handle_create_backup()
        elif action == "查看备份列表":
            handle_list_backups()
        elif action == "查看备份详情":
            handle_view_backup_details()
        elif action == "从备份恢复":
            handle_restore()
        elif action == "删除备份":
            handle_delete()
        elif action == "退出":
            break


def handle_create_backup():
    """处理创建备份"""
    confirm = questionary.confirm("确认创建备份?").ask()
    if confirm:
        create_backup()
        console.print("\n按任意键继续...")
        input()


def handle_list_backups():
    """处理查看备份列表"""
    archives = list_backups()

    if not archives:
        console.print("\n按任意键继续...")
        input()
        return

    table = Table(title="备份列表")
    table.add_column("文件名", style="cyan")
    table.add_column("大小", style="green")
    table.add_column("日期", style="yellow")

    for archive in archives:
        size_mb = archive.stat().st_size / 1024 / 1024
        date_str = datetime.datetime.fromtimestamp(archive.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        table.add_row(
            archive.name,
            f"{size_mb:.2f} MB",
            date_str
        )

    console.print(table)
    console.print("\n按任意键继续...")
    input()


def handle_view_backup_details():
    """处理查看备份详情"""
    archives = list_backups()

    if not archives:
        console.print("[yellow]没有可用的备份[/yellow]")
        console.print("\n按任意键继续...")
        input()
        return

    # 选择备份
    choice = questionary.select(
        "选择要查看的备份:",
        choices=[a.name for a in archives] + ["取消"]
    ).ask()

    if choice == "取消" or choice is None:
        return

    archive_path = get_archives_dir() / choice

    # 解压并读取 manifest
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir(exist_ok=True)
        extract_archive(archive_path, extract_dir)

        # 读取 manifest
        manifest_path = extract_dir / "manifest.json"
        metadata = parse_backup_metadata(extract_dir)

        if manifest_path.exists():
            manifest = load_manifest(manifest_path)
            _display_backup_info(choice, metadata, manifest)
        else:
            # 旧备份没有 manifest，显示基本信息
            _display_backup_info_basic(choice, metadata)

    console.print("\n按任意键继续...")
    input()


def _display_backup_info(archive_name: str, metadata: dict, manifest) -> None:
    """显示备份详细信息（有 manifest）"""
    console.print()
    console.print(Panel(
        f"[bold cyan]备份详情: {archive_name}[/bold cyan]",
        border_style="cyan"
    ))

    # 基本信息
    console.print(f"📅 创建时间: [yellow]{metadata.get('created_at', 'unknown')[:19]}[/yellow]")
    console.print(f"🖥️  平台: [yellow]{metadata.get('platform', 'unknown')}[/yellow]")
    size_mb = metadata.get('size_bytes', 0) / 1024 / 1024
    console.print(f"💾 大小: [yellow]{size_mb:.1f} MB[/yellow]")

    # 配置信息
    console.print(f"\n[bold cyan]📋 配置信息:[/bold cyan]")
    console.print(f"  • 模型: [yellow]{manifest.settings.model}[/yellow]")
    console.print(f"  • API: [yellow]{manifest.settings.api_base_url}[/yellow]")
    console.print(f"  • Token: [yellow]{manifest.settings.api_token_masked}[/yellow]")

    # 插件
    if manifest.plugins:
        console.print(f"\n[bold cyan]📦 插件 ([yellow]{len(manifest.plugins)}[/yellow] 个):[/bold cyan]")
        for plugin in manifest.plugins[:10]:
            console.print(f"  • [green]{plugin.name}[/green]@[cyan]{plugin.version}[/cyan]")
        if len(manifest.plugins) > 10:
            console.print(f"  ... 还有 [yellow]{len(manifest.plugins) - 10}[/yellow] 个")

    # Skills
    if manifest.skills:
        console.print(f"\n[bold cyan]🎯 Skills ([yellow]{len(manifest.skills)}[/yellow] 个):[/bold cyan]")
        for skill in manifest.skills[:10]:
            console.print(f"  • [cyan]{skill.name}[/cyan]")
        if len(manifest.skills) > 10:
            console.print(f"  ... 还有 [yellow]{len(manifest.skills) - 10}[/yellow] 个")

    # 文件信息
    if manifest.files:
        console.print(f"\n[bold cyan]📊 文件信息:[/bold cyan]")
        for path, size in manifest.files.items():
            console.print(f"  • {path}: [yellow]{size}[/yellow]")


def _display_backup_info_basic(archive_name: str, metadata: dict) -> None:
    """显示备份基本信息（无 manifest，兼容旧版本）"""
    console.print()
    console.print(Panel(
        f"[bold cyan]备份详情: {archive_name}[/bold cyan]",
        border_style="cyan"
    ))

    console.print(f"📅 创建时间: [yellow]{metadata.get('created_at', 'unknown')[:19]}[/yellow]")
    console.print(f"🖥️  平台: [yellow]{metadata.get('platform', 'unknown')}[/yellow]")
    size_mb = metadata.get('size_bytes', 0) / 1024 / 1024
    console.print(f"💾 大小: [yellow]{size_mb:.1f} MB[/yellow]")
    console.print(f"\n[dim]注: 此备份为旧版本，不包含详细清单信息[/dim]")


def handle_restore():
    """处理恢复"""
    archives = list_backups()
    if not archives:
        console.print("[yellow]没有可用的备份，请先创建备份[/yellow]")
        console.print("\n按任意键继续...")
        input()
        return

    # 选择备份
    choice = questionary.select(
        "选择要恢复的备份:",
        choices=[a.name for a in archives]
    ).ask()

    if not choice:
        return

    archive_path = get_archives_dir() / choice

    # 解压并分析
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir(exist_ok=True)
        metadata = extract_archive(archive_path, extract_dir)

        console.print(f"[cyan]备份时间: {metadata.get('created_at', 'unknown')[:19]}[/cyan]")
        console.print(f"[cyan]包含内容: {', '.join(metadata.get('items', {}).keys())}[/cyan]\n")

        # 交互式选择
        restore_items = get_restore_items(extract_dir, get_claude_path())
        selections = {}

        for item in restore_items:
            current = f"当前: {item.current_value}" if item.has_current else "当前: 无"
            backup = f"备份: {item.backup_value}"

            confirm = questionary.confirm(
                f"是否恢复 {item.name}?\n  {current}\n  {backup}",
                default=True
            ).ask()

            selections[item.name] = confirm

        # 执行恢复
        if questionary.confirm("\n确认执行恢复?").ask():
            restore_from_archive(archive_path, selections)
            console.print("[green]恢复完成[/green]")
            console.print("\n按任意键继续...")
            input()


def handle_delete():
    """处理删除备份"""
    archives = list_backups()
    if not archives:
        console.print("[yellow]没有可用的备份[/yellow]")
        console.print("\n按任意键继续...")
        input()
        return

    choice = questionary.select(
        "选择要删除的备份:",
        choices=[a.name for a in archives] + ["取消"]
    ).ask()

    if choice == "取消" or choice is None:
        return

    archive_path = get_archives_dir() / choice

    if questionary.confirm(f"确认删除 {choice}?").ask():
        archive_path.unlink()
        console.print(f"[green]已删除 {choice}[/green]")
        console.print("\n按任意键继续...")
        input()
