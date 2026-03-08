# Claude Code 备份恢复工具

一键备份和恢复 Claude Code 的所有配置。

## 功能

- 一键备份 Claude Code 配置（settings、插件、Skills 等）
- 带时间戳的归档文件
- 交互式选择性恢复
- 备份列表管理

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
python claude_backup.py
```

## 备份内容

| 类别 | 说明 |
|------|------|
| 基础配置 | settings.json |
| 环境变量 | API token, base URL 等 |
| 模型配置 | opus/sonnet/haiku |
| 插件系统 | 已安装插件及缓存 |
| Skills | 技能文件 |

## 项目结构

```
claude-migration/
├── claude_backup.py      # 主入口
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
```
