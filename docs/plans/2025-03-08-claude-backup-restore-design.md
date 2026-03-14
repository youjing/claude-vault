# Claude Code Vault 设计文档

**日期:** 2025-03-08
**状态:** 已实现，v1.3 完整环境恢复中
**最后更新:** 2025-03-08 (添加完整环境恢复支持)

## 1. 概述

一个用于备份和恢复 Claude Code 配置的交互式终端工具，支持一键备份所有配置（设置、插件、Skills、环境变量等），并可选择性恢复。

**v1.3 新特性：** 支持在全新电脑上完整恢复 Claude Code 环境，包括兼容性检查、交互式配置恢复、插件依赖检查和环境初始化脚本生成。

### 1.1 用户需求

- **形式:** 交互式终端程序
- **备份内容:** settings.json、插件系统、Skills、模型配置、环境变量、系统环境信息
- **存储位置:** ./archives/
- **恢复方式:**
  - 标准恢复：交互式选择每项恢复
  - 完整环境恢复：一键恢复整个环境（适用于新电脑）
- **平台:** macOS + Linux

## 2. 整体架构

```
claude-migration/
├── claude_vault.py          # 主入口
├── core/
│   ├── backup.py             # 备份逻辑
│   ├── restore.py            # 恢复逻辑
│   ├── archiver.py           # 压缩/解压处理
│   └── config.py             # 配置管理
├── ui/
│   └── menu.py               # 交互式菜单
├── utils/
│   ├── path_helper.py        # 路径处理 (macOS/Linux)
│   └── validation.py         # 数据验证
├── archives/                 # 备份存档目录
└── requirements.txt          # 依赖
```

## 3. 数据结构

### 3.1 备份内容清单

| 类别 | 源路径 | 说明 |
|------|--------|------|
| 基础配置 | `~/.claude/settings.json` | 主配置文件 |
| 环境变量 | 从 settings.json 的 env 字段提取 | API token, base URL 等 |
| 模型配置 | 从 settings.json 的 model 字段提取 | opus/sonnet/haiku |
| 插件列表 | `~/.claude/plugins/installed_plugins.json` | 已安装插件 |
| 插件缓存 | `~/.claude/plugins/cache/` | 插件文件（包含 Skills） |
| Marketplace | `~/.claude/plugins/marketplaces/` | marketplace 配置 |

**Skills 说明：** Skills 是插件的子组件，存储在插件目录的 `skills/` 子目录中，不能单独安装或备份。备份插件时会自动包含所有相关 Skills。

**用户自定义 Skills：** 用户也可以在 `~/.claude/skills/` 目录中创建自己的 Skills，这些是独立于插件的技能文件。

### 3.2 Archive 命名格式

`claude-backup-YYYYMMDD-HHMMSS.tar.gz`

### 3.3 Archive 内部结构

```
claude-backup-20250308-143000/
├── metadata.json           # 备份元信息（时间、版本、大小等）
├── manifest.json           # 备份详情清单（配置、插件、Skills列表）
├── settings/
│   ├── settings.json       # 原始配置
│   ├── env.json            # 环境变量（单独提取，便于恢复时选择）
│   └── model.json          # 模型配置
└── plugins/
    ├── installed_plugins.json
    ├── cache/              # 插件缓存（包含 Skills）
    └── marketplaces/       # marketplace 配置
```

### 3.3.1 Skills 目录结构

Skills 作为插件的子组件存储，目录结构如下：

```
~/.claude/plugins/cache/
├── claude-plugins-official/          # 插件源 (第一层)
│   ├── superpowers/                  # 插件名 (第二层)
│   │   └── 4.3.1/                    # 版本号 (第三层)
│   │       └── skills/               # Skills 目录
│   │           ├── brainstorming/
│   │           │   └── SKILL.md
│   │           ├── test-driven-development/
│   │           │   └── SKILL.md
│   │           └── ...
│   └── frontend-design/
│       └── 96276205880a/
│           └── skills/
│               └── frontend-design/
│                   └── SKILL.md
└── anthropic-agent-skills/
    └── document-skills/
        └── 69c0b1a06741/
            └── skills/
                ├── pdf/
                │   └── SKILL.md
                ├── docx/
                │   └── SKILL.md
                └── ...
```

**注意：** 不是所有插件都包含 Skills 目录。只有提供特定功能的插件才会有 skills 子目录。

### 3.3.2 用户自定义 Skills 目录结构

用户可以在 `~/.claude/skills/` 目录中创建自己的 Skills：

```
~/.claude/skills/
├── my-custom-skill/
│   └── SKILL.md
└── company-workflows/
    ├── SKILL.md
    └── references/
        └── company-policies.md
```

**创建用户自定义 Skill：**

1. 创建技能目录：
   ```bash
   mkdir -p ~/.claude/skills/my-custom-skill
   ```

2. 创建 SKILL.md 文件：
   ```yaml
   ---
   name: my-custom-skill
   description: A custom skill for my specific workflow
   ---

   # My Custom Skill

   Instructions for using this skill...
   ```

**注意事项：**
- 用户自定义 Skills 的 location 格式为 `user/skillname`
- 插件 Skills 的 location 格式为 `source/plugin/version/skills/skillname`
- 备份时两者都会被包含并分别显示

### 3.4 metadata.json 结构

```json
{
  "version": "1.0",
  "created_at": "2025-03-08T14:30:00+08:00",
  "claude_version": "unknown",
  "platform": "darwin",
  "items": {
    "settings": true,
    "plugins": true,
    "skills": true,
    "env": true
  },
  "size_bytes": 2500000
}
```

### 3.5 manifest.json 结构 (v1.1 新增)

```json
{
  "version": "1.0",
  "settings": {
    "model": "opus",
    "api_base_url": "https://open.bigmodel.cn/api/anthropic",
    "api_token_masked": "sk-xxxx...xxxx (32 chars)",
    "enabled_plugins": ["glm-plan-usage", "document-skills", "playwright", ...],
    "enabled_plugins_count": 9
  },
  "env_vars": {
    "ANTHROPIC_AUTH_TOKEN": "sk-xxxx...xxxx (32 chars)",
    "ANTHROPIC_BASE_URL": "https://open.bigmodel.cn/api/anthropic",
    "API_TIMEOUT_MS": "3000000",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"
  },
  "plugins": [
    {"name": "glm-plan-usage", "version": "0.0.1", "source": "zai-coding-plugins"},
    {"name": "document-skills", "version": "69c0b1a", "source": "anthropic-agent-skills"},
    {"name": "playwright", "version": "96276205880a", "source": "claude-plugins-official"},
    {"name": "superpowers", "version": "4.3.1", "source": "claude-plugins-official"}
  ],
  "skills": [
    {"name": "brainstorming", "location": "superpowers/skills"},
    {"name": "test-driven-development", "location": "superpowers/skills"},
    {"name": "code-review", "location": "superpowers/skills"},
    {"name": "pdf", "location": "document-skills/skills"}
  ],
  "files": {
    "settings/settings.json": 745,
    "plugins/": "10.2 MB"
  }
}
```

## 4. 用户界面设计

### 4.1 主菜单

```
╭─────────────────────────────────────────────────────────╮
│           Claude Code Vault v1.0                         │
╰─────────────────────────────────────────────────────────╮

当前 Claude 配置路径: ~/.claude

请选择操作:
  [1] 创建备份
  [2] 查看备份列表
  [3] 从备份恢复
  [4] 删除备份
  [5] 退出

请输入选项 [1-5]:
```

### 4.2 创建备份流程

```
正在扫描 Claude 配置...
找到以下内容:
  ✓ 基础配置 (settings.json)
  ✓ 环境变量 (API_TOKEN, BASE_URL, ...)
  ✓ 模型配置 (opus)
  ✓ 已安装插件 (9 个)
  ✓ Skills (若干)

备份名称: claude-backup-20250308-143000
预计大小: ~2.3 MB

确认创建备份? [Y/n]:
```

### 4.3 恢复流程（交互式选择）

```
选择备份: claude-backup-20250308-143000
  备份时间: 2025-03-08 14:30:00
  包含内容: settings, plugins, skills

正在分析可恢复项目...

当前配置 vs 备份配置:
  ┌─────────────────────────────────────────────────┐
  │ [?] 是否恢复 settings.json?                     │
  │   当前: model=opus, 9 个插件                    │
  │   备份: model=opus, 9 个插件                    │
  │                                                  │
  │   > (Y) 是  (n) 否  (s) 跳过全部                │
  └─────────────────────────────────────────────────┘

  ┌─────────────────────────────────────────────────┐
  │ [?] 是否恢复环境变量 (ANTHROPIC_AUTH_TOKEN)?    │
  │   警告: 这将覆盖您当前的 API 配置                │
  │                                                  │
  │   > (Y) 是  (n) 否                              │
  └─────────────────────────────────────────────────┘
```

## 5. 错误处理和边缘情况

| 场景 | 处理方式 |
|------|----------|
| Claude 未安装 | 检测 `~/.claude` 是否存在，不存在则提示并退出 |
| 备份目录无权限 | 尝试创建，失败则提示权限问题 |
| 恢复时 Claude 正在运行 | 警告用户，建议关闭后继续 |
| 备份文件损坏 | 校验 metadata.json，损坏则跳过该备份 |
| 磁盘空间不足 | 备份前检查可用空间 |
| 跨版本恢复 | metadata 记录 Claude 版本，警告版本差异 |
| 覆盖敏感配置 | API Token 等敏感操作需二次确认 |

## 6. 技术栈

- **语言:** Python 3.8+
- **依赖库:**
  - `questionary` - 交互式命令行界面
  - `rich` - 美化终端输出
  - `platformdirs` - 跨平台路径处理

## 7. 安装方式

```bash
pip install -r requirements.txt
python claude_vault.py
```

或单文件模式：
```bash
pip install questionary rich platformdirs
python claude_vault.py
```

---

## 8. v1.1 新增功能 (2025-03-08)

### 8.1 新增功能概述

1. **备份时显示详细信息** - 创建备份时展示配置、插件、Skills等详细信息
2. **manifest.json** - 在备份中生成详细清单文件
3. **查看备份详情** - 新增菜单项，可查看任意备份的详细信息

### 8.2 更新的主菜单

```
╭─────────────────────────────────────────────────────────╮
│           Claude Code Vault v1.1                         │
╰─────────────────────────────────────────────────────────╯

当前 Claude 配置路径: ~/.claude

请选择操作:
  [1] 创建备份
  [2] 查看备份列表
  [3] 查看备份详情  ← 新增
  [4] 从备份恢复
  [5] 删除备份
  [6] 退出

请输入选项 [1-6]:
```

### 8.3 增强的备份创建流程

```
正在扫描 Claude 配置...

📋 配置详情:
  • 模型: opus
  • API Base URL: https://open.bigmodel.cn/api/anthropic
  • API Token: sk-xxxx...xxxx (32 chars)
  • 已启用插件: 9 个

📦 已安装插件:
  1. glm-plan-usage@0.0.1 (zai-coding-plugins)
  2. document-skills@69c0b1a (anthropic-agent-skills)
  3. playwright@96276205880a (claude-plugins-official)
  4. superpowers@4.3.1 (claude-plugins-official)
  ...

🎯 Skills:
  • brainstorming (superpowers)
  • test-driven-development (superpowers)
  • code-review (superpowers)
  • pdf (document-skills)
  ...

📊 文件统计:
  • settings.json: 745 bytes
  • plugins/: ~10.2 MB

备份名称: claude-backup-20250308-143000
预计大小: ~10.2 MB

确认创建备份? [Y/n]:
```

### 8.4 查看备份详情功能

```
选择要查看的备份:
  > claude-backup-20250308-143000.tar.gz

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  备份详情: claude-backup-20250308-143000.tar.gz
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📅 创建时间: 2025-03-08 14:30:00
🖥️  平台: darwin
💾 大小: 10.2 MB

📋 配置信息:
  • 模型: opus
  • API: https://open.bigmodel.cn/api/anthropic
  • Token: sk-xxxx...xxxx

📦 插件 (4 个):
  • glm-plan-usage@0.0.1
  • document-skills@69c0b1a
  • playwright@96276205880a
  • superpowers@4.3.1

🎯 Skills (8 个):
  • brainstorming
  • test-driven-development
  • code-review
  • writing-plans
  ...

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

按任意键返回...
```

### 8.5 实现细节

#### 新增文件/修改

| 文件 | 修改内容 |
|------|----------|
| `core/manifest.py` | 新增：生成和解析 manifest.json |
| `core/backup.py` | 修改：创建备份时生成 manifest，显示详细信息 |
| `ui/menu.py` | 修改：添加"查看备份详情"菜单项和处理函数 |

#### manifest.json 数据结构

见 3.5 节定义。

---

## 9. v1.2 更新 (2025-03-08)

### 9.1 修复内容

1. **修复 Skills 扫描问题**
   - 之前 `extract_skills_info()` 只检查两层目录结构
   - 实际目录结构为三层：`source/plugin/version/skills/`
   - 修复后可正确识别所有 Skills

2. **改进 Skills 显示格式**
   - 按插件分组显示（而非按来源）
   - 显示每个插件包含的 Skills 数量
   - 添加简洁模式和详细模式（`verbose` 参数）
   - 始终显示 Skills 部分（即使为空）

3. **添加用户自定义 Skills 支持**
   - 新增 `~/.claude/skills/` 目录的备份支持
   - 新增 `extract_user_skills_info()` 函数提取用户自定义 Skills
   - 备份显示时区分用户自定义 Skills 和插件 Skills
   - 用户自定义 Skills location 格式：`user/skillname`

4. **目录结构文档化**
   - 添加 Skills 目录结构说明（3.3.1 节）
   - 添加用户自定义 Skills 目录结构说明（3.3.2 节）
   - 明确 Skills 与 Plugins 的关系

### 9.2 新的显示效果

```
🎯 Skills (34 个):
  用户自定义 Skills (2 个):
    • my-custom-skill (user/my-custom-skill)
    • company-workflows (user/company-workflows)

  插件 Skills (32 个):
  • anthropic-agent-skills/document-skills: 16 skills
    algorithmic-art, brand-guidelines, canvas-design, doc-coauthoring, docx,
    frontend-design, internal-comms, mcp-builder, pdf, pptx, skill-creator,
    slack-gif-creator, theme-factory, web-artifacts-builder, webapp-testing, xlsx
  • claude-plugins-official/frontend-design: 1 skills
    frontend-design
  • claude-plugins-official/superpowers: 14 skills
    brainstorming, dispatching-parallel-agents, executing-plans, ...
  • zai-coding-plugins/glm-plan-usage: 1 skills
    usage-query-skill
```

**无用户自定义 Skills 时的显示：**

```
🎯 Skills (32 个):
  • anthropic-agent-skills/document-skills: 16 skills - algorithmic-art, ...
  • claude-plugins-official/superpowers: 14 skills - brainstorming, ...
```

### 9.3 实现细节

| 文件 | 修改内容 |
|------|----------|
| `utils/path_helper.py` | 添加 `user_skills` 备份项（`~/.claude/skills/`） |
| `core/manifest.py` | 修复 `extract_skills_info()` 支持三层目录结构；新增 `extract_user_skills_info()` |
| `core/backup.py` | 改进 `display_backup_details()` 区分用户自定义和插件 Skills |
| `docs/.../design.md` | 添加 Skills 目录结构说明和用户自定义 Skills 文档 |

### 9.4 Skills 数据格式

manifest.json 中的 skills 数组包含插件 Skills 和用户自定义 Skills：

```json
{
  "skills": [
    {
      "name": "brainstorming",
      "location": "claude-plugins-official/superpowers/4.3.1/skills/brainstorming"
    },
    {
      "name": "pdf",
      "location": "anthropic-agent-skills/document-skills/69c0b1a06741/skills/pdf"
    },
    {
      "name": "my-custom-skill",
      "location": "user/my-custom-skill"
    },
    {
      "name": "company-workflows",
      "location": "user/company-workflows"
    }
  ]
}
```

**注意：**
- 插件 Skills location 格式：`source/plugin/version/skills/skillname`
- 用户自定义 Skills location 格式：`user/skillname`

---

## 10. v1.3 更新 (2025-03-08) - 完整环境恢复

### 10.1 新增功能

1. **系统环境信息记录**
   - 备份时记录系统平台、Python 版本、Shell 类型
   - 记录 Claude 安装路径和用户主目录
   - 支持跨平台恢复的兼容性检查

2. **Claude 安装检查**
   - 检测目标系统是否已安装 Claude Code
   - 提供 Claude Code 安装指引
   - 验证 Claude 配置目录完整性

3. **兼容性检查**
   - 平台兼容性验证
   - Python 版本兼容性警告
   - 生成详细的兼容性报告

4. **交互式配置恢复**
   - 显示备份中的配置信息
   - 允许用户选择性恢复配置
   - API Token 需要用户手动设置（安全考虑）

5. **插件依赖检查**
   - 识别需要额外依赖的插件
   - 提供依赖安装指引
   - 生成环境初始化脚本

6. **环境初始化脚本生成**
   - 自动生成恢复脚本
   - 包含插件依赖安装步骤
   - 支持后续手动执行

### 10.2 manifest.json 更新

新增 `system` 字段：

```json
{
  "system": {
    "platform": "darwin",
    "python_version": "3.12.8",
    "claude_install_path": "/Users/username/.claude",
    "shell": "zsh",
    "home_dir": "/Users/username"
  }
}
```

### 10.3 完整环境恢复流程

```
┌─────────────────────────────────────────────────────────┐
│              完整环境恢复流程 (新电脑)                   │
└─────────────────────────────────────────────────────────┘

1. 选择备份文件
   ↓
2. 系统兼容性检查
   ├─ 平台检查
   ├─ Python 版本检查
   └─ Claude 安装检查
   ↓
3. 查看兼容性报告
   ├─ ✓ 完全兼容 → 继续
   └─ ⚠ 有问题 → 显示警告，用户决定是否继续
   ↓
4. 交互式配置恢复
   ├─ 显示备份配置信息
   ├─ 询问是否恢复
   └─ 恢复配置（API Token 需手动设置）
   ↓
5. 插件依赖检查
   ├─ 识别需要额外依赖的插件
   └─ 显示依赖安装指引
   ↓
6. 恢复文件
   ├─ plugins/
   └─ skills/
   ↓
7. 生成环境初始化脚本
   └─ restore-claude-env.sh
   ↓
8. 完成提示
   ├─ 设置 API Token
   ├─ 运行初始化脚本
   └─ 验证安装
```

### 10.4 兼容性报告示例

```
🔍 系统兼容性检查

✓ 系统完全兼容，可以安全恢复

┌──────────────────────┬────────────┬─────────────────┐
│ 平台                 │ ✓          │ darwin → darwin │
│ Claude               │ ✓          │ 已安装          │
│ Python               │ ✓          │ 3.12.8          │
└──────────────────────┴────────────┴─────────────────┘
```

### 10.5 环境初始化脚本示例

```bash
#!/bin/bash
# Claude Code 环境恢复脚本
# 从备份生成: darwin @ /Users/username/.claude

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
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "📦 Python 版本: $PYTHON_VERSION"

# 恢复配置
echo "📋 恢复配置文件..."

echo "📦 已安装的插件:"
echo "  - superpowers@4.3.1"
echo "  - document-skills@69c0b1a06741"
echo "  - playwright@96276205880a"

# 检查插件依赖
if command -v playwright &> /dev/null; then
    echo '安装 Playwright 浏览器...'
    playwright install
fi

echo "✓ 环境恢复完成!"
echo "请设置 API Token 后开始使用"
```

### 10.6 实现细节

| 文件 | 修改内容 |
|------|----------|
| `core/manifest.py` | 新增 `SystemInfo` 数据类；新增 `extract_system_info()` 函数 |
| `core/backup.py` | 显示时增加系统环境信息 |
| `core/env_restore.py` | 新增完整环境恢复模块 |
| `docs/.../design.md` | 添加 v1.3 功能说明 |

### 10.7 使用示例

```python
from core.env_restore import full_environment_restore
from pathlib import Path

# 完整环境恢复
archive_path = Path("archives/claude-backup-20250308-120000.tar.gz")
full_environment_restore(archive_path)
```

### 10.8 限制和注意事项

1. **Claude Code 必须手动安装**
   - 备份工具不包含 Claude Code 安装包
   - 用户需先安装 Claude Code 再恢复配置

2. **API Token 不恢复**
   - 安全考虑，API Token 脱敏存储
   - 恢复后用户需要重新设置

3. **插件依赖需手动安装**
   - 工具会提示需要安装的依赖
   - 用户需手动运行安装命令

4. **跨平台恢复有限支持**
   - 配置可以跨平台恢复
   - 插件可能需要重新安装
   - 路径可能需要手动调整
