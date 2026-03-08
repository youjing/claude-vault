"""manifest.py - 生成和解析备份清单 manifest.json

manifest.json 包含备份的详细信息：
- 配置详情（model, API URL, token 脱敏）
- 插件列表（名称、版本、来源）
- Skills 列表
- 文件统计
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import platform


@dataclass
class PluginInfo:
    """插件信息"""
    name: str
    version: str
    source: str  # e.g., "claude-plugins-official", "anthropic-agent-skills"


@dataclass
class SkillInfo:
    """Skill 信息"""
    name: str
    location: str  # e.g., "superpowers/skills", "document-skills/skills"


@dataclass
class SettingsInfo:
    """配置信息"""
    model: str
    api_base_url: str
    api_token_masked: str
    enabled_plugins: List[str]
    enabled_plugins_count: int


@dataclass
class Manifest:
    """备份清单"""
    version: str
    settings: SettingsInfo
    env_vars: Dict[str, str]
    plugins: List[PluginInfo]
    skills: List[SkillInfo]
    files: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，处理 dataclass 序列化"""
        return {
            "version": self.version,
            "settings": asdict(self.settings),
            "env_vars": self.env_vars,
            "plugins": [asdict(p) for p in self.plugins],
            "skills": [asdict(s) for s in self.skills],
            "files": self.files
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Manifest':
        """从字典创建 Manifest"""
        settings = SettingsInfo(**data["settings"])
        plugins = [PluginInfo(**p) for p in data.get("plugins", [])]
        skills = [SkillInfo(**s) for s in data.get("skills", [])]
        return cls(
            version=data["version"],
            settings=settings,
            env_vars=data.get("env_vars", {}),
            plugins=plugins,
            skills=skills,
            files=data.get("files", {})
        )


def mask_api_token(token: Optional[str]) -> str:
    """脱敏 API Token"""
    if not token:
        return "N/A"
    token_len = len(token)
    if token_len <= 8:
        return f"{token[:4]}...{token[-4:]} ({token_len} chars)"
    return f"{token[:8]}...{token[-4:]} ({token_len} chars)"


def extract_settings_info(settings_path: Path) -> SettingsInfo:
    """从 settings.json 提取配置信息"""
    with open(settings_path, 'r', encoding='utf-8') as f:
        settings = json.load(f)

    # 提取环境变量中的 API Token
    env = settings.get('env', {})
    api_token = env.get('ANTHROPIC_AUTH_TOKEN', '')
    api_base_url = env.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com')

    # 提取已启用的插件
    enabled_plugins_dict = settings.get('enabledPlugins', {})
    enabled_plugins = list(enabled_plugins_dict.keys())

    return SettingsInfo(
        model=settings.get('model', 'unknown'),
        api_base_url=api_base_url,
        api_token_masked=mask_api_token(api_token),
        enabled_plugins=enabled_plugins,
        enabled_plugins_count=len(enabled_plugins)
    )


def extract_env_vars(settings_path: Path) -> Dict[str, str]:
    """提取环境变量（脱敏敏感信息）"""
    with open(settings_path, 'r', encoding='utf-8') as f:
        settings = json.load(f)

    env = settings.get('env', {})
    env_vars = {}

    for key, value in env.items():
        if 'TOKEN' in key or 'SECRET' in key or 'KEY' in key:
            env_vars[key] = mask_api_token(str(value))
        else:
            env_vars[key] = str(value)

    return env_vars


def extract_plugins_info(claude_path: Path) -> List[PluginInfo]:
    """提取已安装插件信息"""
    plugins = []

    # 从 installed_plugins.json 读取
    installed_json = claude_path / "plugins" / "installed_plugins.json"
    if installed_json.exists():
        with open(installed_json, 'r', encoding='utf-8') as f:
            installed = json.load(f)

        # 结构: { "version": 2, "plugins": { "plugin_id@source": [...] } }
        plugins_dict = installed.get("plugins", {})
        for plugin_id, plugin_list in plugins_dict.items():
            # plugin_id 格式: "name@source"
            if '@' in plugin_id:
                name, source = plugin_id.split('@', 1)
            else:
                name, source = plugin_id, "unknown"

            # plugin_list 是一个列表，取第一个元素获取版本信息
            if plugin_list and isinstance(plugin_list, list):
                info = plugin_list[0]
                version = info.get('version', 'unknown')
            else:
                version = 'unknown'

            plugins.append(PluginInfo(
                name=name,
                version=version,
                source=source
            ))

    return plugins


def extract_skills_info(claude_path: Path) -> List[SkillInfo]:
    """提取 Skills 信息"""
    skills = []
    cache_dir = claude_path / "plugins" / "cache"

    if not cache_dir.exists():
        return skills

    # 遍历所有插件的 skills 目录
    for source_dir in cache_dir.iterdir():
        if not source_dir.is_dir():
            continue

        # 查找 skills 子目录
        skills_dir = source_dir / "skills"
        if skills_dir.exists():
            for skill_item in skills_dir.iterdir():
                if skill_item.is_dir():
                    skills.append(SkillInfo(
                        name=skill_item.name,
                        location=f"{source_dir.name}/skills/{skill_item.name}"
                    ))

    return skills


def calculate_file_size(item_path: Path) -> str:
    """计算文件或目录的大小"""
    if item_path.is_file():
        size_bytes = item_path.stat().st_size
        if size_bytes < 1024:
            return f"{size_bytes} bytes"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes / 1024 / 1024:.1f} MB"
    elif item_path.is_dir():
        total = 0
        for item in item_path.rglob("*"):
            if item.is_file():
                try:
                    total += item.stat().st_size
                except (OSError, FileNotFoundError):
                    pass
        if total < 1024 * 1024:
            return f"{total / 1024:.1f} KB"
        else:
            return f"~{total / 1024 / 1024:.1f} MB"
    return "unknown"


def create_manifest(claude_path: Path, items: List, total_size: int) -> Manifest:
    """创建备份清单"""
    # 提取配置信息
    settings_path = claude_path / "settings.json"
    settings_info = extract_settings_info(settings_path)
    env_vars = extract_env_vars(settings_path)

    # 提取插件信息
    plugins = extract_plugins_info(claude_path)

    # 提取 Skills 信息
    skills = extract_skills_info(claude_path)

    # 文件统计
    files = {}
    for item in items:
        if hasattr(item, 'source_path'):
            files[str(item.archive_path)] = calculate_file_size(item.source_path)

    return Manifest(
        version="1.0",
        settings=settings_info,
        env_vars=env_vars,
        plugins=plugins,
        skills=skills,
        files=files
    )


def save_manifest(manifest: Manifest, manifest_path: Path) -> None:
    """保存 manifest.json"""
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest.to_dict(), f, indent=2, ensure_ascii=False)


def load_manifest(manifest_path: Path) -> Optional[Manifest]:
    """加载 manifest.json"""
    if not manifest_path.exists():
        return None

    with open(manifest_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return Manifest.from_dict(data)
