# Claude Code 备份恢复工具设计文档

**日期:** 2025-03-08
**状态:** 已实现，v1.1 增强设计中
**最后更新:** 2025-03-08 (添加备份详情功能)

## 1. 概述

一个用于备份和恢复 Claude Code 配置的交互式终端工具，支持一键备份所有配置（设置、插件、Skills、环境变量等），并可选择性恢复。

### 1.1 用户需求

- **形式:** 交互式终端程序
- **备份内容:** settings.json、插件系统、Skills、模型配置、环境变量
- **存储位置:** ./archives/
- **恢复方式:** 交互式选择每项
- **平台:** macOS + Linux

## 2. 整体架构

```
claude-migration/
├── claude_backup.py          # 主入口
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
| 插件缓存 | `~/.claude/plugins/cache/` | 插件文件 |
| Marketplace | `~/.claude/plugins/marketplaces/` | marketplace 配置 |
| Skills | `~/.claude/plugins/cache/*/*/skills/` | 技能文件 |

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
    ├── cache/              # 插件缓存
    └── marketplaces/       # marketplace 配置
```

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
│           Claude Code 备份恢复工具 v1.0                  │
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
python claude_backup.py
```

或单文件模式：
```bash
pip install questionary rich platformdirs
python claude_backup.py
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
│           Claude Code 备份恢复工具 v1.1                  │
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
