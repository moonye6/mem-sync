#!/usr/bin/env python3
"""
Memory Sync - 本地记忆存储与多渠道同步（Notion + 飞书 Wiki）

使用方法:
    python sync.py --content "记忆内容"
    python sync.py -c "内容" --sync notion
    python sync.py -c "内容" --sync feishu
    python sync.py -c "内容" --sync all
    python sync.py --query "关键词"
    python sync.py --list

同步渠道:
    - notion: 同步到 Notion 数据库
    - feishu: 同步到飞书 Wiki 知识库
    - all: 同步到所有已配置的渠道
    - 不指定: 仅本地存储
"""

import argparse
import json
import subprocess
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Set
from enum import Enum

# 配置
BASE_DIR = Path.home() / "self-improving" / "projects"
MEMORY_TEMPLATE = """# {date} {agent_id} 记忆

## 记忆条目

"""

ENTRY_TEMPLATE = """### {time} {title}

{content}

**标签**: {tags}

---

"""


class SyncChannel(Enum):
    """同步渠道枚举"""
    NOTION = "notion"
    FEISHU = "feishu"


def get_env(key: str, default: str = None) -> Optional[str]:
    """获取环境变量"""
    return os.environ.get(key, default)


def get_default_agent_id() -> str:
    """获取默认 Agent ID"""
    return get_env("AGENT_ID") or get_env("OPENCLAW_AGENT", "default")


def extract_title(content: str) -> str:
    """从内容提取标题"""
    lines = content.strip().split("\n")
    if lines:
        first_line = lines[0].strip()
        title = first_line.lstrip("#").strip()
        if len(title) > 50:
            title = title[:47] + "..."
        return title or "无标题"
    return "无标题"


def parse_sync_channels(sync_arg: Optional[str]) -> Set[SyncChannel]:
    """解析同步渠道参数"""
    if not sync_arg:
        return set()
    
    sync_arg = sync_arg.lower().strip()
    
    if sync_arg == "all":
        return {SyncChannel.NOTION, SyncChannel.FEISHU}
    
    channels = set()
    for part in sync_arg.split(","):
        part = part.strip()
        if part == "notion":
            channels.add(SyncChannel.NOTION)
        elif part == "feishu":
            channels.add(SyncChannel.FEISHU)
    
    return channels


def write_local_memory(
    content: str,
    title: Optional[str] = None,
    agent_id: Optional[str] = None,
    date: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> Dict:
    """写入本地记忆文件"""
    agent_id = agent_id or get_default_agent_id()
    date = date or datetime.now().strftime("%Y-%m-%d")
    title = title or extract_title(content)
    tags = tags or []
    
    # 确保目录存在
    agent_dir = BASE_DIR / agent_id
    agent_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = agent_dir / f"{date}.md"
    
    # 准备条目
    time_str = datetime.now().strftime("%H:%M")
    tags_str = " ".join(f"#{t}" for t in tags) if tags else "#记忆"
    
    entry = ENTRY_TEMPLATE.format(
        time=time_str,
        title=title,
        content=content.strip(),
        tags=tags_str
    )
    
    # 写入文件
    if file_path.exists():
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(f"\n{entry}")
        action = "appended"
    else:
        header = MEMORY_TEMPLATE.format(date=date, agent_id=agent_id)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(header + entry)
        action = "created"
    
    return {
        "success": True,
        "action": action,
        "file": str(file_path),
        "title": title,
        "agent_id": agent_id,
        "date": date,
    }


def get_feishu_access_token() -> Optional[str]:
    """获取飞书 access token"""
    app_id = get_env("FEISHU_APP_ID")
    app_secret = get_env("FEISHU_APP_SECRET")
    
    if not app_id or not app_secret:
        return None
    
    try:
        token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        result = subprocess.run(
            ["curl", "-s", "-X", "POST", token_url,
             "-H", "Content-Type: application/json",
             "-d", json.dumps({"app_id": app_id, "app_secret": app_secret})],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        token_data = json.loads(result.stdout)
        return token_data.get("tenant_access_token")
    except:
        return None


def sync_to_notion(
    title: str,
    content: str,
    agent_id: str,
    date: str,
    tags: Optional[List[str]] = None,
    source: Optional[str] = None,
    priority: Optional[str] = None,
) -> Dict:
    """同步到 Notion（使用 mcporter 直接创建页面）
    
    字段结构：
    - Name: 标题（必填）
    - Agent: Select（agent_id）
    - Date: Date
    - Content: Text
    - Tags: Multi-select
    - Source: Select（可选）
    - Priority: Select（可选）
    """
    database_id = get_env("NOTION_DATABASE_ID")
    
    if not database_id:
        return {"success": False, "reason": "not_configured", "message": "NOTION_DATABASE_ID 未配置"}
    
    # 构建属性 JSON（必填字段）
    properties = {
        "Name": {"title": [{"text": {"content": title}}]},
        "Agent": {"select": {"name": agent_id}},
        "Date": {"date": {"start": date}},
        "Content": {"rich_text": [{"text": {"content": content[:1900]}}]},  # Notion 限制 2000 字符
    }
    
    # 添加标签
    if tags:
        properties["Tags"] = {"multi_select": [{"name": tag} for tag in tags]}
    
    # 添加可选字段
    if source:
        properties["Source"] = {"select": {"name": source}}
    if priority:
        properties["Priority"] = {"select": {"name": priority}}
    
    # 使用 mcporter 直接创建页面
    try:
        cmd = [
            "mcporter", "call", "notion.API-post-page",
            f'parent: {{"database_id": "{database_id}"}}',
            f'properties: {json.dumps(properties)}'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            if data.get("id"):
                return {"success": True, "message": "Notion 同步成功", "page_id": data["id"]}
            else:
                return {"success": False, "error": str(data)}
        else:
            return {"success": False, "error": result.stderr.strip() or "Unknown error"}
    
    except FileNotFoundError:
        return {"success": False, "error": "mcporter not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def sync_to_feishu(
    title: str,
    content: str,
    agent_id: str,
    date: str,
) -> Dict:
    """同步到飞书 Wiki
    
    流程：
    1. 创建文档
    2. 添加到 Wiki（会创建新文档）
    3. 写入内容到 Wiki 文档
    4. 更新 Wiki 标题
    """
    folder_token = get_env("FEISHU_MEMORY_FOLDER_TOKEN")
    space_id = get_env("FEISHU_MEMORY_SPACE_ID")
    parent_node_token = get_env("FEISHU_MEMORY_PARENT_NODE")
    
    if not folder_token:
        return {"success": False, "reason": "not_configured", "message": "FEISHU_MEMORY_FOLDER_TOKEN 未配置"}
    
    doc_title = f"[{agent_id}] {date} - {title}"
    
    access_token = get_feishu_access_token()
    if not access_token:
        return {"success": False, "reason": "not_configured", "message": "飞书凭证未配置"}
    
    try:
        # 1. 创建文档
        create_url = "https://open.feishu.cn/open-apis/docx/v1/documents"
        create_resp = subprocess.run(
            ["curl", "-s", "-X", "POST", create_url,
             "-H", f"Authorization: Bearer {access_token}",
             "-H", "Content-Type: application/json",
             "-d", json.dumps({"title": doc_title, "folder_token": folder_token})],
            capture_output=True, text=True, timeout=30
        )
        
        create_data = json.loads(create_resp.stdout)
        if create_data.get("code", 0) != 0:
            return {"success": False, "error": f"创建文档失败: {create_data.get('msg', 'unknown')}"}
        
        document_id = create_data.get("data", {}).get("document", {}).get("document_id")
        if not document_id:
            return {"success": False, "error": "获取 document_id 失败"}
        
        # 2. 添加到 Wiki（如果配置了）
        wiki_url = None
        target_document_id = document_id
        
        if space_id and parent_node_token:
            wiki_resp = subprocess.run(
                ["curl", "-s", "-X", "POST", 
                 f"https://open.feishu.cn/open-apis/wiki/v2/spaces/{space_id}/nodes",
                 "-H", f"Authorization: Bearer {access_token}",
                 "-H", "Content-Type: application/json",
                 "-d", json.dumps({
                     "obj_type": "docx",
                     "obj_token": document_id,
                     "parent_node_token": parent_node_token,
                     "node_type": "origin"
                 })],
                capture_output=True, text=True, timeout=30
            )
            
            wiki_data = json.loads(wiki_resp.stdout)
            if wiki_data.get("code", 0) == 0:
                node_token = wiki_data.get("data", {}).get("node", {}).get("node_token", "")
                wiki_document_id = wiki_data.get("data", {}).get("node", {}).get("obj_token", document_id)
                wiki_url = f"https://my.feishu.cn/wiki/{node_token}"
                
                # Wiki 会创建新文档
                if wiki_document_id and wiki_document_id != document_id:
                    target_document_id = wiki_document_id
                
                # 3. 更新 Wiki 标题
                update_title_url = f"https://open.feishu.cn/open-apis/wiki/v2/spaces/{space_id}/nodes/{node_token}/update_title"
                subprocess.run(
                    ["curl", "-s", "-X", "POST", update_title_url,
                     "-H", f"Authorization: Bearer {access_token}",
                     "-H", "Content-Type: application/json",
                     "-d", json.dumps({"title": doc_title})],
                    capture_output=True, text=True, timeout=10
                )
        
        # 4. 写入内容到目标文档（分多个 block）
        block_url = f"https://open.feishu.cn/open-apis/docx/v1/documents/{target_document_id}/blocks/{target_document_id}/children"
        
        # Block 1: 字段信息
        subprocess.run(
            ["curl", "-s", "-X", "POST", block_url,
             "-H", f"Authorization: Bearer {access_token}",
             "-H", "Content-Type: application/json",
             "-d", json.dumps({
                 "children": [{"block_type": 2, "text": {"elements": [{"text_run": {"content": f"**Agent**: {agent_id} | **日期**: {date}"}}]}}],
                 "index": 0
             })],
            capture_output=True, text=True, timeout=30
        )
        
        # Block 2: 内容
        subprocess.run(
            ["curl", "-s", "-X", "POST", block_url,
             "-H", f"Authorization: Bearer {access_token}",
             "-H", "Content-Type: application/json",
             "-d", json.dumps({
                 "children": [{"block_type": 2, "text": {"elements": [{"text_run": {"content": content}}]}}],
                 "index": 1
             })],
            capture_output=True, text=True, timeout=30
        )
        
        # Block 3: 标签
        subprocess.run(
            ["curl", "-s", "-X", "POST", block_url,
             "-H", f"Authorization: Bearer {access_token}",
             "-H", "Content-Type: application/json",
             "-d", json.dumps({
                 "children": [{"block_type": 2, "text": {"elements": [{"text_run": {"content": "**标签**: #记忆"}}]}}],
                 "index": 2
             })],
            capture_output=True, text=True, timeout=30
        )
        
        return {
            "success": True,
            "message": "飞书文档创建成功",
            "document_id": document_id,
            "wiki_document_id": target_document_id,
            "url": wiki_url or f"https://my.feishu.cn/docx/{document_id}",
            "wiki": wiki_url is not None
        }
        
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Timeout"}
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"JSON 解析失败: {e}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def sync_to_all_channels(
    title: str,
    content: str,
    agent_id: str,
    date: str,
    channels: Set[SyncChannel],
    tags: Optional[List[str]] = None,
    source: Optional[str] = None,
    priority: Optional[str] = None,
) -> Dict[str, Dict]:
    """同步到所有指定渠道"""
    results = {}
    
    for channel in channels:
        if channel == SyncChannel.NOTION:
            results["notion"] = sync_to_notion(
                title=title,
                content=content,
                agent_id=agent_id,
                date=date,
                tags=tags,
                source=source,
                priority=priority,
            )
        elif channel == SyncChannel.FEISHU:
            results["feishu"] = sync_to_feishu(title, content, agent_id, date)
    
    return results


def query_local(query: str, agent_id: Optional[str] = None) -> List[Dict]:
    """查询本地记忆"""
    results = []
    
    if agent_id:
        search_dirs = [BASE_DIR / agent_id]
    else:
        search_dirs = [BASE_DIR]
    
    for search_dir in search_dirs:
        if not search_dir.exists():
            continue
        
        for md_file in search_dir.rglob("*.md"):
            if md_file.stem == "index":
                continue
            try:
                content = md_file.read_text()
                if query.lower() in content.lower():
                    results.append({
                        "file": str(md_file),
                        "matches": content.lower().count(query.lower()),
                    })
            except Exception:
                pass
    
    results.sort(key=lambda x: x["matches"], reverse=True)
    return results


def list_local_memories(agent_id: Optional[str] = None, limit: int = 10) -> List[Dict]:
    """列出本地记忆"""
    results = []
    
    if agent_id:
        search_dirs = [BASE_DIR / agent_id]
    else:
        search_dirs = [BASE_DIR]
    
    for search_dir in search_dirs:
        if not search_dir.exists():
            continue
        
        for md_file in search_dir.rglob("*.md"):
            if md_file.stem == "index":
                continue
            try:
                stat = md_file.stat()
                results.append({
                    "file": str(md_file),
                    "date": md_file.stem,
                    "agent": md_file.parent.name,
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                })
            except Exception:
                pass
    
    results.sort(key=lambda x: x["modified"], reverse=True)
    return results[:limit]


def print_sync_results(results: Dict[str, Dict]):
    """打印同步结果"""
    for channel, result in results.items():
        status = "✓" if result["success"] else "✗"
        channel_name = channel.upper()
        
        if result["success"]:
            print(f"  {status} {channel_name}: {result.get('message', '同步成功')}")
            if result.get("url"):
                print(f"      URL: {result['url']}")
        elif result.get("reason") == "not_configured":
            print(f"  ℹ {channel_name}: {result.get('message', '未配置，跳过')}")
        else:
            print(f"  {status} {channel_name}: {result.get('error', '未知错误')}")


def main():
    parser = argparse.ArgumentParser(
        description="Memory Sync - 本地记忆存储与多渠道同步（Notion + 飞书 Wiki）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
同步渠道示例:
  --sync notion          仅同步到 Notion
  --sync feishu          仅同步到飞书 Wiki
  --sync notion,feishu   同时同步到两者
  --sync all             同步到所有已配置的渠道
  不指定                  仅本地存储
        """
    )
    
    # 存储操作
    parser.add_argument("-c", "--content", help="记忆内容")
    parser.add_argument("-t", "--title", help="记忆标题")
    parser.add_argument("-a", "--agent-id", help="Agent ID")
    parser.add_argument("-d", "--date", help="日期 (YYYY-MM-DD)")
    parser.add_argument("--tags", nargs="*", help="标签")
    
    # 同步选项
    parser.add_argument("--sync", dest="sync_channels", help="同步渠道 (notion/feishu/all)")
    parser.add_argument("--no-sync", action="store_true", help="不同步到任何渠道")
    parser.add_argument("--no-notion", action="store_true", help=argparse.SUPPRESS)
    
    # 查询操作
    parser.add_argument("-q", "--query", help="查询关键词")
    parser.add_argument("-l", "--list", action="store_true", help="列出记忆")
    parser.add_argument("--limit", type=int, default=10, help="限制结果数量")
    
    args = parser.parse_args()
    
    # 查询模式
    if args.query:
        local_results = query_local(args.query, args.agent_id)
        if local_results:
            print(f"🔍 本地匹配 ({len(local_results)} 条):")
            for r in local_results[:args.limit]:
                print(f"  - {r['file']} ({r['matches']} 次)")
        else:
            print("本地未找到匹配")
        return
    
    # 列表模式
    if args.list:
        results = list_local_memories(args.agent_id, args.limit)
        if results:
            print(f"📚 本地记忆 ({len(results)} 条):")
            for r in results:
                print(f"  - [{r['date']}] {r['agent']}")
        else:
            print("暂无记忆")
        return
    
    # 存储模式
    if not args.content:
        parser.error("请提供记忆内容 (--content)")
    
    # 本地存储
    result = write_local_memory(
        content=args.content,
        title=args.title,
        agent_id=args.agent_id,
        date=args.date,
        tags=args.tags,
    )
    
    print(f"✓ 本地存储: {result['file']}")
    print(f"  标题: {result['title']}")
    print(f"  身份: {result['agent_id']}")
    print(f"  日期: {result['date']}")
    
    # 解析同步渠道
    channels = set()
    if not args.no_sync and not args.no_notion:
        channels = parse_sync_channels(args.sync_channels)
    
    # 执行同步
    if channels:
        print("\n📤 同步结果:")
        sync_results = sync_to_all_channels(
            title=result["title"],
            content=args.content,
            agent_id=result["agent_id"],
            date=result["date"],
            channels=channels,
            tags=args.tags,
        )
        print_sync_results(sync_results)
    else:
        print("\nℹ 仅本地存储，未同步到任何渠道")


if __name__ == "__main__":
    main()
