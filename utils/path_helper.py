from dataclasses import dataclass
from pathlib import Path
from typing import List
from core.config import get_claude_path
import json

@dataclass
class BackupItem:
    name: str
    source_path: Path
    archive_path: str
    description: str

def get_backup_items() -> List[BackupItem]:
    """获取所有需要备份的项目"""
    claude_path = get_claude_path()
    items = [
        BackupItem(
            name="settings",
            source_path=claude_path / "settings.json",
            archive_path="settings/settings.json",
            description="基础配置文件"
        ),
        BackupItem(
            name="plugins",
            source_path=claude_path / "plugins",
            archive_path="plugins/",
            description="插件系统"
        ),
        # 用户自定义 Skills 目录（独立于插件的技能）
        BackupItem(
            name="user_skills",
            source_path=claude_path / "skills",
            archive_path="skills/",
            description="用户自定义 Skills"
        ),
    ]
    # 只返回存在的项目
    return [i for i in items if i.source_path.exists()]

def extract_env_from_settings(settings_path: Path) -> dict:
    """从 settings.json 提取环境变量"""
    with open(settings_path, 'r') as f:
        settings = json.load(f)
    return settings.get('env', {})

def extract_model_from_settings(settings_path: Path) -> str:
    """从 settings.json 提取模型配置"""
    with open(settings_path, 'r') as f:
        settings = json.load(f)
    return settings.get('model', 'unknown')
