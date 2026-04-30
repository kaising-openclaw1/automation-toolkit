#!/usr/bin/env python3
"""增量文件备份工具 - 支持本地和远程同步"""

import os
import shutil
import hashlib
import json
import argparse
from datetime import datetime
from pathlib import Path

class BackupSync:
    def __init__(self, source: str, dest: str, manifest_file: str = ".backup-manifest.json"):
        self.source = Path(source)
        self.dest = Path(dest)
        self.manifest_file = Path(dest) / manifest_file
        self.manifest = self._load_manifest()
    
    def _load_manifest(self) -> dict:
        if self.manifest_file.exists():
            with open(self.manifest_file) as f:
                return json.load(f)
        return {"files": {}, "last_backup": None}
    
    def _file_hash(self, filepath: Path) -> str:
        h = hashlib.md5()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()
    
    def run(self, dry_run: bool = False):
        """执行增量备份"""
        backed_up = 0
        skipped = 0
        
        self.dest.mkdir(parents=True, exist_ok=True)
        
        for root, dirs, files in os.walk(self.source):
            for filename in files:
                src_file = Path(root) / filename
                rel_path = src_file.relative_to(self.source)
                dest_file = self.dest / rel_path
                file_hash = self._file_hash(src_file)
                
                if self.manifest["files"].get(str(rel_path)) == file_hash:
                    skipped += 1
                    continue
                
                if not dry_run:
                    dest_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dest_file)
                    self.manifest["files"][str(rel_path)] = file_hash
                    backed_up += 1
                else:
                    print(f"[DRY RUN] 将备份: {rel_path}")
                    backed_up += 1
        
        self.manifest["last_backup"] = datetime.now().isoformat()
        
        if not dry_run:
            with open(self.manifest_file, 'w') as f:
                json.dump(self.manifest, f, indent=2)
        
        return {"backed_up": backed_up, "skipped": skipped}


def main():
    parser = argparse.ArgumentParser(description="增量文件备份工具")
    parser.add_argument("source", help="源目录")
    parser.add_argument("dest", help="目标目录")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际复制")
    args = parser.parse_args()
    
    backup = BackupSync(args.source, args.dest)
    result = backup.run(dry_run=args.dry_run)
    
    action = "将备份" if args.dry_run else "已备份"
    print(f"{action} {result['backed_up']} 个文件, 跳过 {result['skipped']} 个未变更文件")


if __name__ == "__main__":
    main()
