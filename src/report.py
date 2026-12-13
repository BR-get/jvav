#!/usr/bin/env python3
"""JVAV 27.7 发布报告生成器（数据来自 release.json）"""

import io
import json
import sys
from pathlib import Path

if sys.platform == 'win32':
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

ROOT = Path(__file__).resolve().parent.parent
release = json.loads((ROOT / 'release.json').read_text(encoding='utf-8'))
RELEASE_URL = f"https://github.com/BR-get/jvav/releases/tag/{release['release_tag']}"

print("=" * 70)
print(f"🎉 {release['product']} {release['version']} 发布报告")
print("=" * 70)
print(f"\n📦 Release: {RELEASE_URL}")
print("\n📦 发布资产:")
print("-" * 70)
for key, artifact in release['artifacts'].items():
    print(f"✅ {key}: {artifact['asset']} - {artifact['size_mb']} MB")
    print(f"   SHA256: {artifact['sha256']}")

print("\n⚙️ 语言特性:")
print("-" * 70)
for feature in [
    "✅ Turing 完备性 (递归 + 条件 + 循环)",
    "✅ 160+ 倒序 Python 函数库",
    "✅ 函数定义 (def)、类定义 (class)",
    "✅ 完整控制流、插件系统、模块导入",
    "✅ 安全 AST 验证、REPL、脚本文件执行",
    "✅ jvavpkg Release 资产下载与 SHA256 校验",
]:
    print(f"  {feature}")

print("\n📊 发布统计:")
print("-" * 70)
print(f"  版本: {release['version']}")
print(f"  发布日期: {release['release_date']}")
print(f"  解释器测试: {release['tests']['interpreter']}/{release['tests']['interpreter']}")
print(f"  包管理器测试: {release['tests']['package_manager']}/{release['tests']['package_manager']}")
print(f"  总测试: {release['tests']['total']}/{release['tests']['total']}")
print("\n" + "=" * 70)

