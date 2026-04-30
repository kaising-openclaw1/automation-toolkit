#!/usr/bin/env python3
"""日志实时监控 - 追踪错误和异常"""

import re
import argparse
import time
from pathlib import Path
from datetime import datetime


class LogMonitor:
    """监控日志文件中的关键模式"""
    
    DEFAULT_PATTERNS = {
        'ERROR': re.compile(r'\bERROR\b', re.IGNORECASE),
        'CRITICAL': re.compile(r'\bCRITICAL\b', re.IGNORECASE),
        'EXCEPTION': re.compile(r'\bEXCEPTION\b|Traceback', re.IGNORECASE),
        'WARNING': re.compile(r'\bWARN(ING)?\b', re.IGNORECASE),
    }
    
    def __init__(self, filepath: str, patterns: dict = None):
        self.filepath = Path(filepath)
        self.patterns = patterns or self.DEFAULT_PATTERNS
        self.position = 0
    
    def tail(self, callback=None, poll_interval: float = 0.5):
        """持续监控日志文件新增内容"""
        print(f"开始监控: {self.filepath}")
        
        # 跳到文件末尾
        if self.filepath.exists():
            self.position = self.filepath.stat().st_size
        
        while True:
            if not self.filepath.exists():
                time.sleep(poll_interval)
                continue
            
            current_size = self.filepath.stat().st_size
            if current_size < self.position:
                self.position = 0  # 文件被截断了
            
            if current_size > self.position:
                with open(self.filepath, 'r') as f:
                    f.seek(self.position)
                    new_content = f.read()
                    self.position = f.tell()
                
                for line in new_content.splitlines():
                    self._analyze_line(line, callback)
            
            time.sleep(poll_interval)
    
    def _analyze_line(self, line: str, callback=None):
        """分析日志行"""
        for pattern_name, pattern in self.patterns.items():
            if pattern.search(line):
                timestamp = datetime.now().strftime("%H:%M:%S")
                level_color = {'ERROR': '🔴', 'CRITICAL': '🚨', 'EXCEPTION': '💥', 'WARNING': '⚠️'}
                icon = level_color.get(pattern_name, '📋')
                print(f"[{timestamp}] {icon} [{pattern_name}] {line.strip()}")
                if callback:
                    callback(pattern_name, line)
                break


def main():
    parser = argparse.ArgumentParser(description="日志实时监控工具")
    parser.add_argument("logfile", help="日志文件路径")
    parser.add_argument("--interval", type=float, default=0.5, help="轮询间隔(秒)")
    args = parser.parse_args()
    
    monitor = LogMonitor(args.logfile)
    monitor.tail(poll_interval=args.interval)


if __name__ == "__main__":
    main()
