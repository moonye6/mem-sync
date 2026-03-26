---
name: Memory Sync
slug: memory-sync
version: 2.2.0
description: 本地记忆存储与多渠道同步（Notion + 飞书）。支持字段分拆写入 Notion。
metadata:
  triggers:
    - memory-sync
    - 存入记忆
    - 记忆同步
  requires:
    env:
      - NOTION_DATABASE_ID (optional, 用于 Notion 同步)
      - FEISHU_MEMORY_FOLDER_TOKEN (optional, 用于飞书同步)
---

# Memory Sync 🧠📝

**本地 + Notion + 飞书 多渠道记忆同步**

将 Agent 的记忆按身份和日期存储到本地文件，并可选同步到 Notion 数据库或飞书文档。

## 快速使用

### 存入记忆

```bash
# 仅本地存储
python3 ~/.agents/skills/memory-sync/scripts/sync.py -c "记忆内容"

# 同步到 Notion
python3 ~/.agents/skills/memory-sync/scripts/sync.py -c "内容" --sync notion

# 同步到飞书
python3 ~/.agents/skills/memory-sync/scripts/sync.py -c "内容" --sync feishu

# 同步到所有渠道（带标签）
python3 ~/.agents/skills/memory-sync/scripts/sync.py \
  -c "内容" -t "标题" -a main \
  --tags 记忆 工作 \
  --sync all
```

### 推荐方式（由皓月执行）

直接在对话中说：
- "存入记忆：xxx"
- "同步记忆到飞书"
- "存入记忆并同步到 Notion 和飞书"

## 📋 Notion 数据库字段

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| **Name** | Title | 记忆标题 | "字段分拆测试" |
| **Agent** | Select | Agent 身份 | main, moon_operation... |
| **Date** | Date | 记忆日期 | 2026-03-26 |
| **Content** | Text | 记忆内容 | 今天深圳天气不好 |
| **Tags** | Multi-select | 标签 | 记忆, 天气 |
| **Source** | Select | 来源渠道（可选） | telegram, web, api |
| **Priority** | Select | 优先级（可选） | high, medium, low |

## 参数说明

| 参数 | 缩写 | 说明 | 默认值 |
|------|------|------|--------|
| `--content` | `-c` | 记忆内容 | 必填 |
| `--title` | `-t` | 记忆标题 | 从内容提取 |
| `--agent-id` | `-a` | Agent 身份 | 当前 Agent |
| `--date` | `-d` | 日期 | 今天 |
| `--tags` | | 标签（空格分隔） | 空 |
| `--sync` | | 同步渠道 (notion/feishu/all) | 无 |
| `--no-sync` | | 不同步到任何渠道 | - |
| `--query` | `-q` | 查询记忆 | - |
| `--list` | `-l` | 列出记忆 | - |
| `--limit` | | 限制结果数 | 10 |

## 同步渠道

| 渠道 | 方式 | 状态 |
|------|------|------|
| 本地 | Python 脚本 | ✅ 稳定 |
| Notion | mcporter + Notion MCP | ✅ 字段分拆 |
| 飞书 | OpenClaw feishu_doc | ✅ 稳定 |

## 本地存储结构

```
~/self-improving/projects/
├── main/                    # 皓月
│   └── 2026-03-26.md
├── moon_operation/          # 月运
│   └── 2026-03-26.md
├── moon_tech/               # 月姬
│   └── 2026-03-26.md
├── moon_pencil/             # 月笔
│   └── 2026-03-26.md
├── moon_zen/                # 月道
│   └── 2026-03-26.md
├── moon_search/             # 月搜
│   └── 2026-03-26.md
├── moon_wxchannels/         # 月视
│   └── 2026-03-26.md
└── moon_video_bot/          # 月频
    └── 2026-03-26.md
```

## 配置

### 环境变量

```bash
# ~/.env

# Notion 同步
NOTION_DATABASE_ID=your-database-id-here

# 飞书同步
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
FEISHU_APP_SECRET=your-app-secret-here
FEISHU_MEMORY_FOLDER_TOKEN=your-folder-token-here
FEISHU_MEMORY_SPACE_ID=your-space-id-here
FEISHU_MEMORY_PARENT_NODE=your-parent-node-here
```

## 使用场景

| 场景 | 命令/请求 |
|------|----------|
| 仅本地 | `python3 sync.py -c "内容"` |
| Notion 同步 | `python3 sync.py -c "内容" --sync notion` |
| 飞书同步 | `python3 sync.py -c "内容" --sync feishu` |
| 多渠道同步 | `python3 sync.py -c "内容" --sync all` |
| 带标签同步 | `python3 sync.py -c "内容" --tags 记忆 工作 --sync all` |
| 查询记忆 | `python3 sync.py -q "关键词"` |

## 文件结构

```
/root/.agents/skills/memory-sync/
├── SKILL.md              # 本文件
├── scripts/
│   └── sync.py           # 主脚本
└── references/
    └── notion-fields.md  # Notion 字段设计
```

## 版本历史

### v2.2.0 (2026-03-26)
- ✨ Notion 字段分拆写入
- 📝 支持 Agent, Date, Content, Tags 字段

### v2.1.0 (2026-03-26)
- 📝 飞书同步改由皓月执行（使用 OpenClaw feishu_doc 工具）
- ✅ 提高飞书同步可靠性

### v2.0.0 (2026-03-26)
- ✨ 新增飞书同步支持
- ✨ 支持多渠道选择

### v1.0.0 (2026-03-25)
- 🎉 初始版本
