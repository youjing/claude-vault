# Claude Code Vault

一键备份和恢复 Claude Code 的所有配置，支持在全新电脑上完整恢复环境。

## 功能特性

- **一键备份** - 备份所有配置、插件、Skills 等
- **完整环境恢复** - 支持在全新电脑上恢复完整环境
- **兼容性检查** - 自动验证系统兼容性
- **交互式恢复** - 选择性恢复各项配置
- **用户自定义 Skills** - 支持备份和恢复用户创建的 Skills
- **备份详情查看** - 查看备份中的配置、插件、Skills 列表

## 安装

```bash
# 克隆项目
git clone <repository-url>
cd claude-migration

# 安装依赖
pip install -r requirements.txt
```

## 支持的 Claude Code 版本

- 已验证: Claude Code CLI 2.1.12
- 兼容范围: 2.x（基于 ~/.claude 目录结构）。如官方目录结构发生重大变更，需更新本工具。

## 使用方法

### 启动工具

```bash
python claude_vault.py
```

### 主菜单

```
╭──────────────────────────────────────────────────────────────────────────────╮
│           Claude Code Vault v1.3                                            │
│                                                                              │
│ 当前 Claude 配置路径: ~/.claude                                              │
╰──────────────────────────────────────────────────────────────────────────────╯

请选择操作:
  [1] 创建备份
  [2] 查看备份列表
  [3] 查看备份详情
  [4] 从备份恢复
  [5] 完整环境恢复 (新电脑)
  [6] 删除备份
  [7] 退出
```

### 创建备份

选择 `[1] 创建备份` 后，工具会扫描并显示将要备份的内容：

```
正在扫描 Claude 配置...

📋 配置详情:
  • 模型: opus
  • API Base URL: https://api.anthropic.com
  • API Token: sk-xxxx...xxxx (32 chars)
  • 已启用插件: 9 个

💻 系统环境:
  • 平台: darwin
  • Python: 3.12.8
  • Shell: zsh
  • Claude 路径: /Users/username/.claude

📦 已安装插件 (9 个):
  1. superpowers@4.3.1 (claude-plugins-official)
  2. document-skills@69c0b1a (anthropic-agent-skills)
  ...

🎯 Skills (34 个):
  用户自定义 Skills (2 个):
    • my-custom-skill
    • company-workflows

  插件 Skills (32 个):
  • superpowers: 14 skills
  • document-skills: 16 skills
```

### 完整环境恢复（新电脑）

选择 `[5] 完整环境恢复` 后，工具会：

1. **检查 Claude 安装** - 验证 Claude Code 是否已安装
2. **兼容性检查** - 验证平台、Python 版本等
3. **配置恢复** - 交互式恢复配置
4. **插件依赖检查** - 识别需要额外依赖的插件
5. **生成恢复脚本** - 创建环境初始化脚本

#### 兼容性报告示例

```
🔍 系统兼容性检查

✓ 系统完全兼容，可以安全恢复

┌──────────────────────┬────────────┬─────────────────┐
│ 平台                 │ ✓          │ darwin → darwin │
│ Claude               │ ✓          │ 已安装          │
│ Python               │ ✓          │ 3.12.8          │
└──────────────────────┴────────────┴─────────────────┘
```

## 备份内容

| 类别 | 源路径 | 说明 |
|------|--------|------|
| 基础配置 | `~/.claude/settings.json` | 主配置文件 |
| 环境变量 | 从 settings.json 提取 | API token, base URL 等 |
| 模型配置 | 从 settings.json 提取 | opus/sonnet/haiku |
| 插件系统 | `~/.claude/plugins/` | 已安装插件及缓存 |
| 用户自定义 Skills | `~/.claude/skills/` | 用户创建的 Skills |

### Skills 目录结构

```
~/.claude/
├── plugins/cache/              # 插件 Skills
│   ├── claude-plugins-official/
│   │   └── superpowers/4.3.1/skills/
│   │       ├── brainstorming/SKILL.md
│   │       └── tdd/SKILL.md
│   └── anthropic-agent-skills/
│       └── document-skills/version/skills/
│           ├── pdf/SKILL.md
│           └── docx/SKILL.md
└── skills/                     # 用户自定义 Skills
    ├── my-custom-skill/SKILL.md
    └── company-workflows/SKILL.md
```

## 项目结构

```
claude-migration/
├── claude_vault.py      # 主入口
├── cli.py                # CLI 入口
├── core/
│   ├── backup.py         # 备份逻辑
│   ├── restore.py        # 恢复逻辑
│   ├── env_restore.py    # 完整环境恢复
│   ├── archiver.py       # 压缩/解压
│   ├── manifest.py       # 备份清单生成
│   └── config.py         # 配置管理
├── ui/
│   └── menu.py           # 交互式菜单
├── utils/
│   ├── path_helper.py    # 路径处理
│   └── validation.py     # 数据验证
├── tests/                # 测试
├── docs/                 # 设计文档
│   └── plans/
│       └── 2025-03-08-claude-backup-restore-design.md
└── archives/             # 备份存档目录
```

## 使用限制

### 必须手动完成的步骤

1. **Claude Code 安装**
   - 本工具不包含 Claude Code 安装包
   - 需要先手动安装 Claude Code：
     ```bash
     npm install -g @anthropic-ai/claude-code
     # 或
     brew install claude-code
     ```

2. **API Token 设置**
   - 安全考虑，API Token 以脱敏形式存储
   - 恢复后需要重新设置：
     ```bash
     export ANTHROPIC_AUTH_TOKEN="your-token-here"
     ```

3. **插件依赖安装**
   - 工具会提示需要安装的依赖
   - 需要手动运行安装命令

### 跨平台恢复

- 配置文件可以跨平台恢复
- 插件可能需要重新安装或调整
- 路径可能需要根据系统手动修改

### 不支持的内容

- Claude Code 安装包
- 明文 API Token
- 全局系统配置
- 非 `~/.claude/` 目录下的文件

## 常见问题

### Q: 备份文件存储在哪里？

A: 默认存储在项目目录下的 `archives/` 文件夹中，文件名格式为 `claude-backup-YYYYMMDD-HHMMSS.tar.gz`。

### Q: 如何在全新电脑上恢复环境？

A:
1. 先安装 Claude Code
2. 运行本工具，选择 `[5] 完整环境恢复`
3. 按照提示完成恢复
4. 设置 API Token
5. 运行生成的恢复脚本安装插件依赖

### Q: 用户自定义 Skills 如何创建？

A: 在 `~/.claude/skills/` 目录下创建技能目录和 SKILL.md 文件：

```bash
mkdir -p ~/.claude/skills/my-skill
cat > ~/.claude/skills/my-skill/SKILL.md << 'EOF'
---
name: my-skill
description: My custom skill description
---

# My Skill

Instructions for using this skill...
EOF
```

### Q: 恢复后插件无法使用？

A: 某些插件需要额外的依赖：
- **Playwright**: 运行 `playwright install`
- **GLM Coding**: 可能需要额外的 API 配置

查看恢复时生成的依赖提示。

### Q: 可以跨平台恢复吗？

A: 部分支持：
- 配置可以恢复
- 插件文件可以恢复
- 但某些插件可能不兼容其他平台

## 版本历史

- **v1.3** (2025-03-08) - 完整环境恢复支持
- **v1.2** (2025-03-08) - 修复 Skills 扫描，用户自定义 Skills 支持
- **v1.1** (2025-03-08) - 备份详情显示，manifest.json 支持
- **v1.0** (2025-03-08) - 初始版本

## 许可证

MIT License
