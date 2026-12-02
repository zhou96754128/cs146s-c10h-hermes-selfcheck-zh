#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deliverable-selfcheck 技能的可执行实现（C10H 演示用）。

用法:
    python3 selfcheck_run.py <交付目录> "<模式1>,<模式2>,..."

步骤对应 SKILL.md:
  1/2 文件名通配匹配 -> 命中/缺失
  3   逐文件输出 相对路径 | 字节数 | sha256 前 16 位
  5   任一缺失 -> VERDICT FAIL，否则 GREEN
"""
import fnmatch
import hashlib
import os
import sys


def sha16(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def main():
    if len(sys.argv) < 3:
        print("用法: selfcheck_run.py <目录> \"<模式1>,<模式2>,...\"")
        return 2
    root = sys.argv[1]
    modes = [m.strip() for m in sys.argv[2].split(",") if m.strip()]

    if not os.path.isdir(root):
        print("VERDICT | FAIL（目录不存在: %s）" % root)
        return 2

    # 只统计顶层文件，目录条目一律不算交付物
    files = sorted(
        f for f in os.listdir(root)
        if os.path.isfile(os.path.join(root, f))
    )

    total_hit = 0
    total_miss = 0
    print("DIR | %s" % root)
    print("FILES | 顶层文件 %d 个" % len(files))

    for mode in modes:
        # 平台口径是通配模式（*xxx*）；不带通配符时退回子串匹配
        pat = mode if ("*" in mode or "?" in mode) else ("*%s*" % mode)
        hits = [f for f in files if fnmatch.fnmatch(f, pat)]
        misses = 0 if hits else 1
        total_hit += len(hits)
        total_miss += misses
        print("MODE | %-8s | 命中 %d / 缺失 %d" % (mode, len(hits), misses))
        for name in hits:
            p = os.path.join(root, name)
            print("FILE | %s | %d B | sha256:%s" % (name, os.path.getsize(p), sha16(p)))

    verdict = "GREEN" if total_miss == 0 else "FAIL"
    print("SUMMARY | 命中 %d / 缺失模式 %d" % (total_hit, total_miss))
    print("VERDICT | %s" % verdict)
    return 0 if total_miss == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
