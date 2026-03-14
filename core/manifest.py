"""manifest.py - 生成和解析备份清单 manifest.json

manifest.json 包含备份的详细信息：
- 配置详情（model, API URL, token 脱敏）
- 插件列表（名称、版本、来源）
- Skills 列表
- 系统环境信息（用于跨平台恢复）
- 文件统计
"""

import json
import sys
import subprocess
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
class SystemInfo:
    """系统环境信息"""
    platform: str  # darwin, linux, windows
    python_version: str  # Python 版本
    claude_install_path: str  # Claude 安装路径
    shell: str  # 默认 shell (bash/zsh/fish)
    home_dir: str  # 用户主目录


@dataclass
class Manifest:
    """备份清单"""
    version: str
    settings: SettingsInfo
    env_vars: Dict[str, str]
    plugins: List[PluginInfo]
    skills: List[SkillInfo]
    system: SystemInfo  # 新增：系统环境信息
    files: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，处理 dataclass 序列化"""
        return {
            "version": self.version,
            "settings": asdict(self.settings),
            "env_vars": self.env_vars,
            "plugins": [asdict(p) for p in self.plugins],
            "skills": [asdict(s) for s in self.skills],
            "system": asdict(self.system),
            "files": self.files
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Manifest':
        """从字典创建 Manifest"""
        settings = SettingsInfo(**data["settings"])
        plugins = [PluginInfo(**p) for p in data.get("plugins", [])]
        skills = [SkillInfo(**s) for s in data.get("skills", [])]

        # 处理 system 字段（向后兼容旧版本）
        system_data = data.get("system", {})
        if not system_data:
            # 旧版本 manifest，创建默认 system info
            system_data = {
                "platform": data.get("platform", "unknown"),
                "python_version": "unknown",
                "claude_install_path": "",
                "shell": "unknown",
                "home_dir": ""
            }
        system = SystemInfo(**system_data)

        return cls(
            version=data["version"],
            settings=settings,
            env_vars=data.get("env_vars", {}),
            plugins=plugins,
            skills=skills,
            system=system,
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


def extract_system_info(claude_path: Path) -> SystemInfo:
    """提取系统环境信息"""
    import os

    # 获取平台信息
    system_platform = platform.system().lower()

    # 获取 Python 版本
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    # 获取 Claude 安装路径
    claude_install_path = str(claude_path)

    # 获取默认 shell
    shell = "unknown"
    if system_platform == "darwin":  # macOS
        # macOS 默认是 zsh，但有些用户可能用 bash
        shell_env = os.environ.get("SHELL", "")
        if "zsh" in shell_env:
            shell = "zsh"
        elif "bash" in shell_env:
            shell = "bash"
        elif "fish" in shell_env:
            shell = "fish"
    elif system_platform == "linux":
        shell_env = os.environ.get("SHELL", "")
        if "bash" in shell_env:
            shell = "bash"
        elif "zsh" in shell_env:
            shell = "zsh"
        elif "fish" in shell_env:
            shell = "fish"

    # 获取用户主目录
    home_dir = str(Path.home())

    return SystemInfo(
        platform=system_platform,
        python_version=python_version,
        claude_install_path=claude_install_path,
        shell=shell,
        home_dir=home_dir
    )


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
    """提取 Skills 信息

    目录结构:
    ~/.claude/plugins/cache/
    ├── claude-plugins-official/
    │   └── superpowers/           # 插件名
    │       └── 4.3.1/             # 版本号
    │           └── skills/        # skills 目录
    │               └── brainstorming/
    │                   └── SKILL.md
    """
    skills = []
    cache_dir = claude_path / "plugins" / "cache"

    if not cache_dir.exists():
        return skills

    # 遍历所有插件源目录 (第一层: source)
    for source_dir in sorted(cache_dir.iterdir()):
        if not source_dir.is_dir():
            continue

        # 遍历插件目录 (第二层: plugin_name)
        for plugin_dir in sorted(source_dir.iterdir()):
            if not plugin_dir.is_dir():
                continue

            # 遍历版本目录 (第三层: version)
            for version_dir in sorted(plugin_dir.iterdir()):
                if not version_dir.is_dir():
                    continue

                skills_dir = version_dir / "skills"
                if not skills_dir.exists():
                    continue

                # 遍历 skill 目录
                for skill_item in sorted(skills_dir.iterdir()):
                    if skill_item.is_dir():
                        # 检查是否有 SKILL.md 文件
                        skill_md = skill_item / "SKILL.md"
                        if skill_md.exists():
                            # 提取位置信息：source/plugin/version/skills/skill
                            skills.append(SkillInfo(
                                name=skill_item.name,
                                location=f"{source_dir.name}/{plugin_dir.name}/{version_dir.name}/skills/{skill_item.name}"
                            ))

    return skills


def extract_user_skills_info(claude_path: Path) -> List[SkillInfo]:
    """提取用户自定义 Skills 信息

    用户自定义 Skills 存储在 ~/.claude/skills/ 目录中，
    这是独立于插件的技能目录，用于用户自己创建的技能。

    目录结构:
    ~/.claude/skills/
    ├── my-custom-skill/
    │   └── SKILL.md
    └── another-skill/
        ├── SKILL.md
        └── references/
            └── some-reference.md
    """
    skills = []
    user_skills_dir = claude_path / "skills"

    if not user_skills_dir.exists():
        return skills

    # 遍历用户自定义 skills 目录
    for skill_item in sorted(user_skills_dir.iterdir()):
        if skill_item.is_dir():
            # 检查是否有 SKILL.md 文件
            skill_md = skill_item / "SKILL.md"
            if skill_md.exists():
                skills.append(SkillInfo(
                    name=skill_item.name,
                    location=f"user/{skill_item.name}"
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

    # 提取 Skills 信息 - 包括插件内的 Skills 和用户自定义 Skills
    skills = extract_skills_info(claude_path)
    user_skills = extract_user_skills_info(claude_path)
    skills.extend(user_skills)  # 合并用户自定义 skills

    # 提取系统环境信息
    system_info = extract_system_info(claude_path)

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
        system=system_info,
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
