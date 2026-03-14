"""env_restore.py - 完整的环境恢复功能

支持在新电脑上恢复 Claude Code 环境：
- Claude 安装检查
- 系统兼容性验证
- 交互式配置恢复
- 插件依赖检查
- 环境初始化脚本生成
"""

import platform
import sys
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

from core.config import get_claude_path
from core.manifest import Manifest, load_manifest

console = Console()


@dataclass
class CompatibilityReport:
    """兼容性检查报告"""
    is_compatible: bool
    platform_match: bool
    python_version_ok: bool
    claude_installed: bool
    claude_path_exists: bool
    warnings: List[str]
    errors: List[str]


def check_claude_installation() -> Tuple[bool, str]:
    """检查 Claude Code 是否已安装

    Returns:
        (is_installed, version_info)
    """
    claude_path = get_claude_path()

    if not claude_path.exists():
        return False, "Claude 配置目录不存在"

    # 检查是否有 settings.json
    settings_path = claude_path / "settings.json"
    if not settings_path.exists():
        return False, "settings.json 不存在"

    # 尝试获取版本信息
    try:
        with open(settings_path, 'r') as f:
            settings = json.load(f)
            model = settings.get('model', 'unknown')
            return True, f"Claude Code (model: {model})"
    except Exception:
        return True, "Claude Code (无法确定版本)"


def check_compatibility(manifest: Manifest) -> CompatibilityReport:
    """检查备份与当前系统的兼容性

    Args:
        manifest: 备份清单对象

    Returns:
        CompatibilityReport 对象
    """
    current_platform = platform.system().lower()
    current_python = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    report = CompatibilityReport(
        is_compatible=True,
        platform_match=True,
        python_version_ok=True,
        claude_installed=False,
        claude_path_exists=False,
        warnings=[],
        errors=[]
    )

    # 检查平台兼容性
    if manifest.system.platform != current_platform:
        report.platform_match = False
        report.warnings.append(
            f"平台不匹配: 备份来自 {manifest.system.platform}，当前系统是 {current_platform}"
        )
        # 不同平台不完全兼容，但不阻止恢复
        report.is_compatible = False

    # 检查 Python 版本
    try:
        backup_python = manifest.system.python_version
        backup_major = int(backup_python.split('.')[0])
        current_major = sys.version_info.major

        if backup_major != current_major:
            report.python_version_ok = False
            report.warnings.append(
                f"Python 大版本不同: 备份使用 Python {backup_python}，当前使用 Python {current_python}"
            )
    except Exception:
        pass

    # 检查 Claude 安装
    claude_path = get_claude_path()
    report.claude_path_exists = claude_path.exists()

    is_installed, version_info = check_claude_installation()
    report.claude_installed = is_installed

    if not is_installed:
        report.errors.append(
            f"Claude Code 未安装或未初始化: {version_info}"
        )
        report.is_compatible = False

    return report


def display_compatibility_report(report: CompatibilityReport, manifest: Optional[Manifest] = None):
    """显示兼容性检查报告

    Args:
        report: 兼容性报告
        manifest: 备份清单（用于显示详细信息）
    """
    from rich.table import Table

    console.print("\n[bold cyan]🔍 系统兼容性检查[/bold cyan]\n")

    # 状态摘要
    if report.is_compatible:
        console.print("[green]✓ 系统完全兼容，可以安全恢复[/green]")
    else:
        console.print("[yellow]⚠ 发现兼容性问题，请检查以下详情[/yellow]")

    console.print("")

    # 详细检查结果
    rich_table = Table(show_header=False)
    rich_table.add_column("检查项", style="cyan", width=20)
    rich_table.add_column("状态", width=10)
    rich_table.add_column("详情", style="yellow")

    if manifest:
        if report.platform_match:
            rich_table.add_row("平台", "[green]✓[/green]", f"{manifest.system.platform} → {platform.system().lower()}")
        else:
            rich_table.add_row("平台", "[yellow]![/yellow]", f"{manifest.system.platform} → {platform.system().lower()}")
    else:
        rich_table.add_row("平台", "[green]✓[/green]", platform.system().lower())

    if report.claude_installed:
        rich_table.add_row("Claude", "[green]✓[/green]", "已安装")
    else:
        rich_table.add_row("Claude", "[red]✗[/red]", "未安装")

    if report.python_version_ok:
        rich_table.add_row("Python", "[green]✓[/green]", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        rich_table.add_row("Python", "[yellow]![/yellow]", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

    console.print(rich_table)

    # 警告和错误
    if report.warnings:
        console.print("\n[yellow]⚠ 警告:[/yellow]")
        for warning in report.warnings:
            console.print(f"  • {warning}")

    if report.errors:
        console.print("\n[red]✗ 错误:[/red]")
        for error in report.errors:
            console.print(f"  • {error}")

    # 安装指引
    if not report.claude_installed:
        console.print(Panel(
            """[bold cyan]Claude Code 安装指引[/bold cyan]

请先安装 Claude Code CLI：

[yellow]1. 使用 npm 安装:[/yellow]
   npm install -g @anthropic-ai/claude-code

[yellow]2. 或使用 Homebrew (macOS):[/yellow]
   brew install claude-code

安装后运行 [green]claude[/green] 进行初始化配置。""",
            title="[bold red]需要安装 Claude Code[/bold red]",
            border_style="red"
        ))


def restore_settings_interactive(archive_dir: Path, claude_path: Path) -> bool:
    """交互式恢复配置（包括 API Token）

    Args:
        archive_dir: 解压后的备份目录
        claude_path: Claude 配置目录

    Returns:
        是否恢复成功
    """
    backup_settings = archive_dir / "settings" / "settings.json"
    if not backup_settings.exists():
        console.print("[yellow]备份中没有 settings.json[/yellow]")
        return False

    # 读取备份配置
    with open(backup_settings, 'r') as f:
        backup_config = json.load(f)

    # 显示备份中的配置信息
    console.print("\n[bold cyan]📋 备份中的配置:[/bold cyan]")
    console.print(f"  • 模型: [yellow]{backup_config.get('model', 'unknown')}[/yellow]")
    console.print(f"  • API URL: [yellow]{backup_config.get('env', {}).get('ANTHROPIC_BASE_URL', 'default')}[/yellow]")

    # 询问是否恢复配置
    if not Confirm.ask("\n是否恢复此配置（不包括 API Token）?", default=True):
        return False

    # 创建目标目录
    claude_path.mkdir(parents=True, exist_ok=True)
    target_settings = claude_path / "settings.json"

    # 备份现有配置
    if target_settings.exists():
        backup_name = f"settings.json.backup.{int(Path.cwd().exists())}"
        shutil.copy2(target_settings, claude_path / backup_name)
        console.print(f"[dim]已备份现有配置到 {backup_name}[/dim]")

    # 恢复配置（移除 API Token）
    env = backup_config.get('env', {})
    if 'ANTHROPIC_AUTH_TOKEN' in env:
        console.print("[yellow]注意: API Token 需要重新设置[/yellow]")
        # 设置占位符
        env['ANTHROPIC_AUTH_TOKEN'] = 'YOUR_API_TOKEN_HERE'

    backup_config['env'] = env

    # 写入配置
    with open(target_settings, 'w') as f:
        json.dump(backup_config, f, indent=2)

    console.print("[green]✓ 配置已恢复[/green]")
    console.print("[yellow]请手动设置 ANTHROPIC_AUTH_TOKEN 环境变量[/yellow]")

    return True


def check_plugin_dependencies(manifest: Manifest) -> List[str]:
    """检查插件依赖

    Args:
        manifest: 备份清单

    Returns:
        依赖检查信息列表
    """
    dependencies_info = []

    # 根据插件类型推断依赖
    for plugin in manifest.plugins:
        deps = []
        if plugin.name == "playwright":
            deps.append("playwright (需要运行 playwright install)")
        elif plugin.name == "glm-plan-usage":
            deps.append("zai-coding 相关依赖")

        if deps:
            dependencies_info.append(
                f"  • [cyan]{plugin.name}[/cyan]: {', '.join(deps)}"
            )

    return dependencies_info


def generate_restore_script(manifest: Manifest, output_path: Path) -> bool:
    """生成环境恢复脚本

    Args:
        manifest: 备份清单
        output_path: 脚本输出路径

    Returns:
        是否生成成功
    """
    system = manifest.system
    is_macos = system.platform == "darwin"
    is_linux = system.platform == "linux"

    if is_macos or is_linux:
        script_content = f"""#!/bin/bash
# Claude Code 环境恢复脚本
# 从备份生成: {manifest.system.platform} @ {manifest.system.claude_install_path}

set -e

echo "🔧 开始恢复 Claude Code 环境..."

# 检查 Claude Code 是否安装
if ! command -v claude &> /dev/null; then
    echo "❌ Claude Code 未安装"
    echo "请先安装: npm install -g @anthropic-ai/claude-code"
    exit 1
fi

echo "✓ Claude Code 已安装"

# 检查 Python 版本
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{{print $2}}')
echo "📦 Python 版本: $PYTHON_VERSION"

# 恢复配置
echo "📋 恢复配置文件..."
# 配置文件已在恢复流程中处理

echo "📦 已安装的插件:"
"""

        # 添加插件列表
        for plugin in manifest.plugins:
            script_content += f'echo "  - {plugin.name}@{plugin.version}"\n'

        # 添加插件依赖检查
        script_content += "\n# 检查插件依赖\n"
        for plugin in manifest.plugins:
            if plugin.name == "playwright":
                script_content += "if command -v playwright &> /dev/null; then\n"
                script_content += "    echo '安装 Playwright 浏览器...'\n"
                script_content += "    playwright install\n"
                script_content += "fi\n"

        script_content += """
echo "✓ 环境恢复完成!"
echo "请设置 API Token 后开始使用"
"""

        with open(output_path, 'w') as f:
            f.write(script_content)

        # 设置执行权限
        import os
        os.chmod(output_path, 0o755)

        return True
    else:
        # Windows 脚本
        script_content = f"""@echo off
REM Claude Code 环境恢复脚本
REM 从备份生成: {manifest.system.platform}

echo 🔧 开始恢复 Claude Code 环境...

where claude >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Claude Code 未安装
    echo 请先安装: npm install -g @anthropic-ai/claude-code
    exit /b 1
)

echo ✓ Claude Code 已安装

echo 📦 已安装的插件:
"""
        for plugin in manifest.plugins:
            script_content += f'echo   - {plugin.name}@{plugin.version}\n'

        script_content += "\necho ✓ 环境恢复完成!\n"

        with open(output_path, 'w') as f:
            f.write(script_content)

        return True


def full_environment_restore(archive_path: Path) -> bool:
    """完整的环境恢复流程

    Args:
        archive_path: 备份文件路径

    Returns:
        是否恢复成功
    """
    import tempfile
    from core.archiver import extract_archive

    console.print("\n[bold cyan]🚀 开始完整环境恢复[/bold cyan]\n")

    # 解压备份
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir(exist_ok=True)

        console.print("[yellow]正在解压备份...[/yellow]")
        extract_archive(archive_path, extract_dir)

        # 读取 manifest
        manifest_path = extract_dir / "manifest.json"
        if not manifest_path.exists():
            console.print("[red]备份中没有 manifest.json[/red]")
            return False

        manifest = load_manifest(manifest_path)

        # 1. 兼容性检查
        report = check_compatibility(manifest)
        display_compatibility_report(report, manifest)

        if not Confirm.ask("\n是否继续恢复?", default=True):
            console.print("[yellow]恢复已取消[/yellow]")
            return False

        # 2. 交互式配置恢复
        if not restore_settings_interactive(extract_dir, get_claude_path()):
            console.print("[yellow]跳过配置恢复[/yellow]")

        # 3. 插件依赖检查
        deps_info = check_plugin_dependencies(manifest)
        if deps_info:
            console.print("\n[bold cyan]📦 插件依赖检查:[/bold cyan]")
            for info in deps_info:
                console.print(info)

        # 4. 生成恢复脚本
        script_path = Path.cwd() / "restore-claude-env.sh"
        if generate_restore_script(manifest, script_path):
            console.print(f"\n[green]✓ 恢复脚本已生成: {script_path}[/green]")

        # 5. 恢复插件和用户自定义 skills
        console.print("\n[yellow]正在恢复插件和 Skills...[/yellow]")

        plugins_src = extract_dir / "plugins"
        plugins_dst = get_claude_path() / "plugins"
        if plugins_src.exists():
            if plugins_dst.exists():
                shutil.rmtree(plugins_dst)
            shutil.copytree(plugins_src, plugins_dst)
            console.print("[green]✓ 插件已恢复[/green]")

        skills_src = extract_dir / "skills"
        skills_dst = get_claude_path() / "skills"
        if skills_src.exists():
            if skills_dst.exists():
                shutil.rmtree(skills_dst)
            shutil.copytree(skills_src, skills_dst)
            console.print("[green]✓ 用户自定义 Skills 已恢复[/green]")

    console.print("\n[bold green]✓ 环境恢复完成![/bold green]")
    console.print("\n[cyan]下一步:[/cyan]")
    console.print("  1. 设置 ANHROPIC_AUTH_TOKEN 环境变量")
    console.print("  2. 运行 claude 验证安装")
    console.print("  3. 运行恢复脚本安装插件依赖")

    return True
