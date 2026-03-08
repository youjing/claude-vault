"""ui/menu.py"""
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from pathlib import Path
import tempfile
import datetime

from core.config import get_claude_path, get_archives_dir
from core.backup import create_backup, list_backups
from core.restore import restore_from_archive, get_restore_items, parse_backup_metadata
from core.archiver import extract_archive

console = Console()


def show_main_menu():
    """显示主菜单"""
    while True:
        console.print()
        console.print(Panel(
            "[bold cyan]Claude Code 备份恢复工具 v1.0[/bold cyan]\n\n"
            f"当前 Claude 配置路径: [yellow]{get_claude_path()}[/yellow]",
            border_style="cyan"
        ))

        action = questionary.select(
            "请选择操作:",
            choices=[
                "创建备份",
                "查看备份列表",
                "从备份恢复",
                "删除备份",
                "退出"
            ]
        ).ask()

        if action == "创建备份":
            handle_create_backup()
        elif action == "查看备份列表":
            handle_list_backups()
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
        extract_dir.mkdir()
        metadata = extract_archive(archive_path, extract_dir)

        console.print(f"[cyan]备份时间: {metadata.get('created_at', 'unknown')}[/cyan]")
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
