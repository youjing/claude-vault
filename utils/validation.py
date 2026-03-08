from pathlib import Path
import shutil
from rich.console import Console

console = Console()


def validate_claude_installation() -> bool:
    """验证 Claude 安装"""
    claude_path = Path.home() / ".claude"
    if not claude_path.exists():
        console.print("[red]错误: 未找到 Claude Code 安装[/red]")
        return False
    return True


def check_disk_space(path: Path, required_mb: int) -> bool:
    """检查磁盘空间"""
    stat = shutil.disk_usage(path)
    free_mb = stat.free / 1024 / 1024
    if free_mb < required_mb:
        console.print(f"[red]错误: 磁盘空间不足[/red]")
        console.print(f"需要: {required_mb} MB, 可用: {free_mb:.0f} MB")
        return False
    return True


def validate_archive(archive_path: Path) -> bool:
    """验证备份文件"""
    if not archive_path.exists():
        console.print(f"[red]错误: 备份文件不存在[/red]")
        return False

    if not archive_path.name.startswith("claude-backup-"):
        console.print("[red]错误: 无效的备份文件[/red]")
        return False

    if not archive_path.suffix == ".gz":
        console.print("[red]错误: 备份文件格式错误[/red]")
        return False

    return True
