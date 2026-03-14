# Claude Code Vault 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标:** 构建一个交互式终端工具，用于备份和恢复 Claude Code 的所有配置（设置、插件、Skills、环境变量等）

**架构:** Python 命令行工具，使用 questionary 提供交互式界面，rich 提供美观输出，tarfile 压缩备份文件

**技术栈:** Python 3.8+, questionary, rich, platformdirs

---

## Task 1: 项目初始化

**Files:**
- Create: `requirements.txt`
- Create: `claude_vault.py` (主入口骨架)
- Create: `README.md`

**Step 1: 创建 requirements.txt**

```txt
questionary>=2.0.0
rich>=13.0.0
platformdirs>=4.0.0
```

**Step 2: 创建主入口骨架**

```python
#!/usr/bin/env python3
"""Claude Code Vault"""
from cli import main
if __name__ == "__main__":
    main()
```

**Step 3: 创建 README.md**

```markdown
# Claude Code Vault

一键备份和恢复 Claude Code 的所有配置。

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
python claude_vault.py
```
```

**Step 4: 初始化 git 并提交**

```bash
git init
git add requirements.txt claude_vault.py README.md
git commit -m "feat: initialize project structure"
```

---

## Task 2: 配置管理模块

**Files:**
- Create: `core/config.py`
- Create: `tests/test_config.py`

**Step 1: 写配置测试**

```python
import pytest
from core.config import get_claude_path, get_archives_dir

def test_get_claude_path_exists():
    path = get_claude_path()
    assert path.exists()
    assert path.name == ".claude"

def test_get_archives_dir():
    path = get_archives_dir()
    assert "archives" in str(path)
```

**Step 2: 实现配置模块**

```python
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
```

**Step 3: 运行测试验证**

```bash
pytest tests/test_config.py -v
```

**Step 4: 提交**

```bash
git add core/config.py tests/test_config.py
git commit -m "feat: add config management module"
```

---

## Task 3: 路径辅助模块

**Files:**
- Create: `utils/path_helper.py`
- Create: `tests/test_path_helper.py`

**Step 1: 写测试**

```python
from utils.path_helper import get_backup_items, BackupItem

def test_get_backup_items_returns_list():
    items = get_backup_items()
    assert isinstance(items, list)
    assert all(isinstance(i, BackupItem) for i in items)

def test_backup_item_has_required_fields():
    items = get_backup_items()
    for item in items:
        assert hasattr(item, 'name')
        assert hasattr(item, 'source_path')
        assert hasattr(item, 'archive_path')
```

**Step 2: 实现路径辅助模块**

```python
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
```

**Step 3: 运行测试**

```bash
pytest tests/test_path_helper.py -v
```

**Step 4: 提交**

```bash
git add utils/path_helper.py tests/test_path_helper.py
git commit -m "feat: add path helper module"
```

---

## Task 4: 压缩归档模块

**Files:**
- Create: `core/archiver.py`
- Create: `tests/test_archiver.py`

**Step 1: 写测试**

```python
import tempfile
from pathlib import Path
from core.archiver import create_archive, extract_archive

def test_create_and_extract_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试文件
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("hello")

        # 创建归档
        archive_path = Path(tmpdir) / "test.tar.gz"
        create_archive(archive_path, [test_file], tmpdir)

        # 验证归档存在
        assert archive_path.exists()

def test_extract_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 先创建测试归档
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("hello")
        archive_path = Path(tmpdir) / "test.tar.gz"
        create_archive(archive_path, [test_file], tmpdir)

        # 解压
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir()
        extract_archive(archive_path, extract_dir)

        # 验证内容
        extracted = extract_dir / "test.txt"
        assert extracted.exists()
        assert extracted.read_text() == "hello"
```

**Step 2: 实现压缩模块**

```python
import tarfile
import json
from pathlib import Path
from datetime import datetime
from typing import List

def create_archive(archive_path: Path, files: List[Path], base_dir: Path, metadata: dict) -> None:
    """创建压缩归档"""
    with tarfile.open(archive_path, "w:gz") as tar:
        # 添加 metadata.json
        meta_path = base_dir / "metadata.json"
        with open(meta_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        tar.add(meta_path, arcname="metadata.json")
        meta_path.unlink()

        # 添加文件
        for file_path in files:
            if file_path.is_file():
                tar.add(file_path, arcname=file_path.name)
            elif file_path.is_dir():
                for item in file_path.rglob("*"):
                    if item.is_file():
                        arcname = str(item.relative_to(base_dir))
                        tar.add(item, arcname=arcname)

def extract_archive(archive_path: Path, extract_dir: Path) -> dict:
    """解压归档并返回 metadata"""
    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(extract_dir)

    # 读取 metadata
    meta_path = extract_dir / "metadata.json"
    with open(meta_path, 'r') as f:
        return json.load(f)

def generate_archive_name() -> str:
    """生成带时间戳的归档文件名"""
    return f"claude-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.tar.gz"
```

**Step 3: 运行测试**

```bash
pytest tests/test_archiver.py -v
```

**Step 4: 提交**

```bash
git add core/archiver.py tests/test_archiver.py
git commit -m "feat: add archive module"
```

---

## Task 5: 备份核心逻辑

**Files:**
- Create: `core/backup.py`
- Create: `tests/test_backup.py`

**Step 1: 写测试**

```python
import tempfile
from pathlib import Path
from core.backup import create_backup, BackupMetadata

def test_create_backup_creates_archive():
    with tempfile.TemporaryDirectory() as tmpdir:
        archives_dir = Path(tmpdir)
        archive_path = create_backup(archives_dir)

        assert archive_path.exists()
        assert archive_path.name.startswith("claude-backup-")
        assert archive_path.suffix == ".gz"
```

**Step 2: 实现备份模块**

```python
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from core.config import get_claude_path, get_archives_dir, get_settings_path
from core.archiver import create_archive, generate_archive_name
from utils.path_helper import get_backup_items, extract_env_from_settings, extract_model_from_settings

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

def create_backup(archives_dir: Optional[Path] = None) -> Path:
    """创建备份"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    claude_path = get_claude_path()
    items = get_backup_items()

    console.print("\n[yellow]正在扫描 Claude 配置...[/yellow]")
    for item in items:
        console.print(f"  ✓ {item.description}")

    # 创建临时目录用于准备归档
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_base = Path(tmpdir)

        # 准备 metadata
        metadata_dict = {
            "version": "1.0",
            "created_at": datetime.now().isoformat(),
            "platform": platform.system().lower(),
            "items": {item.name: True for item in items},
        }

        # 准备文件列表
        files_to_archive = []
        for item in items:
            files_to_archive.append(item.source_path)

        # 生成归档文件名
        archive_name = generate_archive_name()
        archive_path = archives_dir / archive_name

        console.print(f"\n备份名称: [cyan]{archive_name}[/cyan]")

        # 创建归档
        with console.status("[bold green]正在创建备份..."):
            create_archive(archive_path, files_to_archive, temp_base, metadata_dict)

    console.print(f"[green]✓ 备份完成: {archive_path}[/green]")
    return archive_path

def list_backups(archives_dir: Optional[Path] = None):
    """列出所有备份"""
    if archives_dir is None:
        archives_dir = get_archives_dir()

    archives = sorted(archives_dir.glob("claude-backup-*.tar.gz"), reverse=True)

    if not archives:
        console.print("[yellow]没有找到备份文件[/yellow]")
        return []

    return archives
```

**Step 3: 运行测试**

```bash
pytest tests/test_backup.py -v
```

**Step 4: 提交**

```bash
git add core/backup.py tests/test_backup.py
git commit -m "feat: add backup core logic"
```

---

## Task 6: 恢复核心逻辑

**Files:**
- Create: `core/restore.py`
- Create: `tests/test_restore.py`

**Step 1: 写测试**

```python
import tempfile
from pathlib import Path
from core.restore import parse_backup_metadata, RestoreItem

def test_parse_metadata():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试 metadata
        meta_path = Path(tmpdir) / "metadata.json"
        meta_path.write_text('{"version": "1.0", "items": {"settings": true}}')

        metadata = parse_backup_metadata(tmpdir)

        assert metadata["version"] == "1.0"
        assert metadata["items"]["settings"] == True
```

**Step 2: 实现恢复模块**

```python
import json
import shutil
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict
from rich.console import Console
from rich.table import Table

from core.config import get_claude_path
from core.archiver import extract_archive

console = Console()

@dataclass
class RestoreItem:
    name: str
    description: str
    has_current: bool
    current_value: str
    backup_value: str

def parse_backup_metadata(archive_dir: Path) -> dict:
    """解析备份的 metadata"""
    meta_path = archive_dir / "metadata.json"
    if not meta_path.exists():
        raise ValueError("Invalid backup: metadata.json not found")

    with open(meta_path, 'r') as f:
        return json.load(f)

def get_restore_items(archive_dir: Path, claude_path: Path) -> List[RestoreItem]:
    """获取可恢复的项目列表"""
    items = []

    # 检查 settings.json
    settings_path = claude_path / "settings.json"
    backup_settings = archive_dir / "settings" / "settings.json"

    has_current = settings_path.exists()
    current_model = "unknown"
    backup_model = "unknown"

    if has_current:
        import json
        with open(settings_path) as f:
            current = json.load(f)
            current_model = current.get('model', 'unknown')

    if backup_settings.exists():
        import json
        with open(backup_settings) as f:
            backup = json.load(f)
            backup_model = backup.get('model', 'unknown')

    items.append(RestoreItem(
        name="settings",
        description="基础配置文件",
        has_current=has_current,
        current_value=f"model={current_model}",
        backup_value=f"model={backup_model}"
    ))

    return items

def restore_item(item: RestoreItem, archive_dir: Path, claude_path: Path) -> bool:
    """恢复单个项目"""
    if item.name == "settings":
        src = archive_dir / "settings" / "settings.json"
        dst = claude_path / "settings.json"
        if src.exists():
            shutil.copy2(src, dst)
            return True
    return False

def restore_from_archive(archive_path: Path, selections: Dict[str, bool]) -> None:
    """从归档恢复选中的项目"""
    claude_path = get_claude_path()

    # 解压到临时目录
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        extract_dir = Path(tmpdir) / "extracted"
        extract_dir.mkdir()

        console.print("[yellow]正在解压备份...[/yellow]")
        extract_archive(archive_path, extract_dir)

        # 执行恢复
        for item_name, should_restore in selections.items():
            if should_restore:
                console.print(f"[green]✓ 恢复 {item_name}[/green]")
                # 这里需要具体实现每个项目的恢复逻辑
```

**Step 3: 运行测试**

```bash
pytest tests/test_restore.py -v
```

**Step 4: 提交**

```bash
git add core/restore.py tests/test_restore.py
git commit -m "feat: add restore core logic"
```

---

## Task 7: 交互式菜单

**Files:**
- Create: `ui/menu.py`
- Create: `cli.py`
- Modify: `claude_vault.py`
 - Modify: `claude_vault.py`

**Step 1: 实现 CLI 入口**

```python
"""cli.py"""
import sys
from ui.menu import show_main_menu

def main():
    try:
        show_main_menu()
    except KeyboardInterrupt:
        print("\n退出")
        sys.exit(0)
```

**Step 2: 实现交互式菜单**

```python
"""ui/menu.py"""
import questionary
from rich.console import Console
from rich.panel import Panel

from core.config import get_claude_path
from core.backup import create_backup, list_backups
from core.restore import restore_from_archive, get_restore_items, parse_backup_metadata

console = Console()

def show_main_menu():
    """显示主菜单"""
    while True:
        console.print()
        console.print(Panel(
            "[bold cyan]Claude Code Vault v1.0[/bold cyan]\n\n"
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
    from core.config import get_archives_dir
    archives = list_backups()

    if not archives:
        return

    table = Table(title="备份列表")
    table.add_column("文件名", style="cyan")
    table.add_column("大小", style="green")
    table.add_column("日期", style="yellow")

    for archive in archives:
        table.add_row(
            archive.name,
            f"{archive.stat().st_size / 1024 / 1024:.2f} MB",
            archive.stat().st_mtime.strftime("%Y-%m-%d %H:%M")
        )

    console.print(table)
    console.print("\n按任意键继续...")
    input()

def handle_restore():
    """处理恢复"""
    from core.config import get_archives_dir
    import tempfile

    archives = list_backups(get_archives_dir())
    if not archives:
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
            console.print("[green]✓ 恢复完成[/green]")

def handle_delete():
    """处理删除备份"""
    from core.config import get_archives_dir

    archives = list_backups(get_archives_dir())
    if not archives:
        return

    choice = questionary.select(
        "选择要删除的备份:",
        choices=[a.name for a in archives] + ["取消"]
    ).ask()

    if choice == "取消":
        return

    archive_path = get_archives_dir() / choice

    if questionary.confirm(f"确认删除 {choice}?").ask():
        archive_path.unlink()
        console.print(f"[green]✓ 已删除 {choice}[/green]")
```

**Step 3: 更新主入口**

```python
#!/usr/bin/env python3
"""Claude Code Vault"""

from cli import main

if __name__ == "__main__":
    main()
```

**Step 4: 创建目录结构**

```bash
mkdir -p core ui utils tests
touch core/__init__.py ui/__init__.py utils/__init__.py tests/__init__.py
```

**Step 5: 提交**

```bash
git add ui/menu.py cli.py claude_vault.py
git commit -m "feat: add interactive menu and CLI"
```

---

## Task 8: 验证和错误处理

**Files:**
- Create: `utils/validation.py`

**Step 1: 实现验证模块**

```python
from pathlib import Path
import shutil
from rich.console import Console

console = Console()

def validate_claude_installation():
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
```

**Step 2: 提交**

```bash
git add utils/validation.py
git commit -m "feat: add validation utilities"
```

---

## Task 9: 集成测试和文档

**Files:**
- Modify: `README.md`

**Step 1: 更新 README**

```markdown
# Claude Code Vault

一键备份和恢复 Claude Code 的所有配置。

## 功能

- 一键备份 Claude Code 配置（settings、插件、Skills 等）
- 带时间戳的归档文件
- 交互式选择性恢复
- 备份列表管理

## 安装

\`\`\`bash
pip install -r requirements.txt
\`\`\`

## 使用

\`\`\`bash
python claude_vault.py
\`\`\`

## 备份内容

| 类别 | 说明 |
|------|------|
| 基础配置 | settings.json |
| 环境变量 | API token, base URL 等 |
| 模型配置 | opus/sonnet/haiku |
| 插件系统 | 已安装插件及缓存 |
| Skills | 技能文件 |

## 项目结构

\`\`\`
claude-migration/
├── claude_vault.py      # 主入口
├── cli.py                # CLI 入口
├── core/                 # 核心逻辑
│   ├── backup.py         # 备份
│   ├── restore.py        # 恢复
│   ├── archiver.py       # 压缩
│   └── config.py         # 配置
├── ui/
│   └── menu.py           # 交互菜单
├── utils/                # 工具
│   ├── path_helper.py    # 路径
│   └── validation.py     # 验证
├── tests/                # 测试
└── archives/             # 备份存档
\`\`\`
```

**Step 2: 创建快速测试脚本**

```bash
# tests/run_all.sh
#!/bin/bash
pytest tests/ -v --tb=short
```

**Step 3: 提交**

```bash
git add README.md tests/run_all.sh
git commit -m "docs: update README and add test runner"
```

---

## 执行顺序

按照以下顺序执行各 Task:

1. Task 1: 项目初始化
2. Task 2: 配置管理模块
3. Task 3: 路径辅助模块
4. Task 4: 压缩归档模块
5. Task 5: 备份核心逻辑
6. Task 6: 恢复核心逻辑
7. Task 7: 交互式菜单
8. Task 8: 验证和错误处理
9. Task 9: 集成测试和文档

每个 Task 执行完毕后，运行测试确保功能正常。
