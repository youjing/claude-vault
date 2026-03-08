import platformdirs
from pathlib import Path
from rich.console import Console

console = Console()

def get_claude_path() -> Path:
    """获取 Claude 配置目录路径"""
    home = Path.home()
    claude_path = home / ".claude"
    if not claude_path.exists():
        console.print("[red]错误: Claude 配置目录不存在[/red]")
        console.print(f"请确认 Claude Code 已安装: {claude_path}")
        raise FileNotFoundError(f"Claude config not found: {claude_path}")
    return claude_path

def get_archives_dir() -> Path:
    """获取备份存档目录"""
    current = Path.cwd()
    archives_dir = current / "archives"
    archives_dir.mkdir(exist_ok=True)
    return archives_dir

def get_settings_path() -> Path:
    """获取 settings.json 路径"""
    return get_claude_path() / "settings.json"

def get_plugins_path() -> Path:
    """获取插件目录路径"""
    return get_claude_path() / "plugins"
