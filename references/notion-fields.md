# Notion 记忆数据库字段设计

## 📋 字段结构

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| **Name** | Title | 记忆标题（必填，默认字段） | "Memory Sync 测试" |
| **Agent** | Select | Agent 身份 | main, moon_operation, moon_tech |
| **Date** | Date | 记忆日期 | 2026-03-26 |
| **Content** | Text | 记忆内容 | 今天深圳天气不好 |
| **Tags** | Multi-select | 标签 | 记忆, 工作, 学习 |
| **Source** | Select | 来源渠道 | telegram, web, api |
| **Priority** | Select | 优先级 | high, medium, low |

## 🔧 在 Notion 中添加字段

1. 打开数据库：https://www.notion.so/your-workspace/your-database-id

2. 点击右上角 **「+」** 添加以下字段：

### Agent (Select)
- 字段类型：Select
- 选项：
  - main
  - moon_operation
  - moon_tech
  - moon_pencil
  - moon_zen
  - moon_search
  - moon_wxchannels
  - moon_video_bot

### Date (Date)
- 字段类型：Date

### Content (Text)
- 字段类型：Text

### Tags (Multi-select)
- 字段类型：Multi-select
- 选项：
  - 记忆
  - 工作
  - 学习
  - 复盘
  - 想法

### Source (Select)
- 字段类型：Select
- 选项：
  - telegram
  - web
  - api
  - auto

### Priority (Select)
- 字段类型：Select
- 选项：
  - high
  - medium
  - low

## ✅ 添加完成后告诉我

我会更新 sync.py 脚本，使用新字段结构写入数据。
