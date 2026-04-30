#!/usr/bin/env python3
"""网页变更检测器 - 监控目标页面变化并通知"""

import hashlib
import argparse
import json
import time
import smtplib
from pathlib import Path
from datetime import datetime

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class WebMonitor:
    def __init__(self, cache_file: str = ".web-monitor-cache.json"):
        self.cache_file = Path(cache_file)
        self.cache = self._load_cache()
    
    def _load_cache(self) -> dict:
        if self.cache_file.exists():
            with open(self.cache_file) as f:
                return json.load(f)
        return {}
    
    def _save_cache(self):
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f, indent=2)
    
    def check_url(self, url: str) -> dict:
        """检查单个URL是否发生变更"""
        if not HAS_REQUESTS:
            return {"error": "需要安装 requests: pip install requests"}
        
        try:
            resp = requests.get(url, timeout=30)
            content_hash = hashlib.md5(resp.content).hexdigest()
            now = datetime.now().isoformat()
            
            previous = self.cache.get(url)
            changed = previous and previous.get("hash") != content_hash
            
            result = {
                "url": url,
                "status_code": resp.status_code,
                "changed": changed,
                "hash": content_hash,
                "size": len(resp.content),
                "checked_at": now
            }
            
            self.cache[url] = {"hash": content_hash, "last_checked": now}
            self._save_cache()
            
            return result
            
        except Exception as e:
            return {"url": url, "error": str(e), "checked_at": datetime.now().isoformat()}


def main():
    parser = argparse.ArgumentParser(description="网页变更检测器")
    parser.add_argument("url", help="要监控的URL")
    parser.add_argument("--interval", type=int, default=3600, help="检查间隔(秒)，默认3600")
    parser.add_argument("--once", action="store_true", help="只检查一次")
    args = parser.parse_args()
    
    monitor = WebMonitor()
    
    if args.once:
        result = monitor.check_url(args.url)
        status = "已变更 ⚠️" if result.get("changed") else "无变更 ✅"
        print(f"[{result.get('checked_at', 'N/A')}] {args.url} -> {status}")
        if "error" in result:
            print(f"  错误: {result['error']}")
    else:
        print(f"开始监控 {args.url}，每 {args.interval}s 检查一次...")
        while True:
            result = monitor.check_url(args.url)
            if result.get("changed"):
                print(f"[{result['checked_at']}] ⚠️ 页面已变更! ({result.get('size', '?')} bytes)")
            else:
                print(f"[{result['checked_at']}] ✅ 无变更")
            time.sleep(args.interval)


if __name__ == "__main__":
    main()
