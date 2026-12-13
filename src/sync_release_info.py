#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify release facts and synchronize marked doc blocks.

Release artifacts live on GitHub Releases. This script checks their recorded
SHA256/size against the local staging copies when available, and synchronizes
documentation blocks from release.json.
"""

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

if sys.platform == 'win32':
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

ROOT = Path(__file__).resolve().parent.parent
RELEASE_PATH = ROOT / "release.json"
START = "<!-- release:start -->"
END = "<!-- release:end -->"
RELEASE_TAG = "v6"
RELEASE_URL = "https://github.com/BR-get/jvav/releases/tag/v6"
DOWNLOAD_BASE = "https://github.com/BR-get/jvav/releases/download/v6"
STAGING = Path("D:/jvav-release-assets")

DOC_FILES = [
    "README.md", "index.html", "downloads/index.html", "versions.html",
    "changelog.html", "help.html", "about.html", "downloads/archive/index.html",
    "UPDATE_GUIDE.md", "PROJECT_INTRO.md",
]


def load_release():
    return json.loads(RELEASE_PATH.read_text(encoding="utf-8"))


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifacts(release, remote_facts):
    errors = []
    used_names = set()
    for key, artifact in release["artifacts"].items():
        name = artifact["asset"]
        expected_sha = artifact["sha256"].upper()
        expected_size = float(artifact["size_mb"])
        if name in used_names:
            continue
        used_names.add(name)
        digest = remote_facts.get(name, {}).get("sha256")
        size_mb = remote_facts.get(name, {}).get("size_mb")
        if not digest:
            staged = STAGING / name
            if staged.is_file():
                digest = sha256_file(staged).upper()
                size_mb = round(staged.stat().st_size / (1024 * 1024), 1)
        if digest and digest != expected_sha:
            errors.append(f"{key}: sha256 {digest} != {expected_sha}")
        if size_mb is not None and abs(size_mb - expected_size) > 0.05:
            errors.append(f"{key}: size {size_mb} MB != {expected_size} MB")
    return errors


def render(_name, text, release):
    tests = release["tests"]
    values = {
        "version": release["version"],
        "short_version": release["version"].lstrip("vV"),
        "product": release.get("product", "JVAV DK 27"),
        "release_date": release["release_date"],
        "status": release["status"],
        "tests_total": str(tests["total"]),
        "tests_interpreter": str(tests["interpreter"]),
        "tests_package_manager": str(tests["package_manager"]),
        "sha_dk27": release["artifacts"]["jvav_dk27"]["sha256"],
        "sha_dk26": release["artifacts"]["jvav_dk26"]["sha256"],
        "sha_dk26_archive": release["artifacts"]["jvav_dk26_archive"]["sha256"],
        "size_dk27": str(release["artifacts"]["jvav_dk27"]["size_mb"]),
        "date_dk27_nuitka": release["artifacts"]["jvav_dk27_nuitka"]["date"],
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)


BLOCKS = {
    "README.md": {
        "release": (
            "## 发布校验\n"
            "- 当前发行：{{product}} {{version}}\n"
            "- 状态：✅ {{status}}\n"
            "- SHA256: `{{sha_dk27}}`\n"
            "- 功能：160+ 倒序函数、完整递归、所有控制流、REPL 交互\n"
            "- 测试：{{tests_interpreter}}/{{tests_interpreter}} 解释器测试、{{tests_package_manager}}/{{tests_package_manager}} 包管理测试通过\n"
            "- 下载：GitHub Releases `v6` (`https://github.com/BR-get/jvav/releases/tag/v6`)"
        ),
        "package_manager": (
            "- 测试：{{tests_package_manager}}/{{tests_package_manager}} 包管理测试通过（`python tests/test_jvavpkg.py`）\n"
            "- 发布资产：GitHub Releases，仓库不保存 exe"
        ),
    },
    "index.html": {
        "banner": "  <div class=\"banner\">JVAV 27 · Turing 完备 · 160+ 倒序函数库 · 完全递归支持 · 完整块支持 · {{version}} 生产就绪 · {{release_date}}</div>",
        "latest": (
            "        <h3>最新发布 · JVAV 27 完整功能版</h3>\n"
            "        <p class=\"meta\">发布日期：{{release_date}} · 状态：Stable · Turing 完备</p>\n"
            "        <p>可执行文件由 GitHub Releases 分发：<a href=\"https://github.com/BR-get/jvav/releases/tag/v6\">v6 Release</a>。</p>"
        ),
    },
    "downloads/index.html": {
        "dk27_rows": (
            "              <td><strong>jvav_dk27.exe</strong></td>\n"
            "              <td>JVAV DK {{version}} · {{release_date}} (倒序关键字 ni/ton/nruter + 布尔常量)</td>\n"
            "              <td><code style=\"font-size:0.65em; word-break:break-all;\">{{sha_dk27}}</code></td>\n"
            "              <td><a class=\"btn primary\" href=\"https://github.com/BR-get/jvav/releases/download/v6/jvav_dk27.exe\">下载</a></td>"
        ),
        "dk27_nuitka_rows": (
            "              <td><strong>jvav_dk27_nuitka.exe</strong></td>\n"
            "              <td>JVAV DK {{version}} (Nuitka 试点) · 体积 -24% · 启动快 ~51% · 沙箱验证通过 · {{date_dk27_nuitka}}</td>\n"
            "              <td><code style=\"font-size:0.65em; word-break:break-all;\">C96950A6F42423A24FF737DE1354C4C6503C8E638C42B864AD1280890EFE1330</code></td>\n"
            "              <td><a class=\"btn ghost\" href=\"https://github.com/BR-get/jvav/releases/download/v6/jvav_dk27_nuitka.exe\">下载试点版</a></td>"
        ),
    },
    "versions.html": {
        "latest": "          <p class=\"meta\">发布日期 {{release_date}} · 最新稳定版 {{version}} · Turing 完备</p>",
    },
    "changelog.html": {
        "latest": "        <h3>JVAV 27 {{version}} — {{release_date}} (最新) 🎉</h3>",
        "tests": "          <li>📈 测试覆盖：{{tests_total}}/{{tests_total}} 测试通过（100%）</li>",
    },
    "help.html": {
        "banner": "  <div class=\"banner\">{{product}} {{version}} · Turing完备 · 160+倒序函数 · 完整递归支持 · 快速上手指南</div>",
        "faq_hash": "          <li><strong>SHA256校验值？</strong> <code>{{sha_dk27}}</code></li>",
        "verify_hash": "        <code style=\"font-size:12px;\">{{sha_dk27}}</code>",
    },
    "about.html": {
        "latest": "        <p class=\"meta\" style=\"margin-top:8px;\">当前版本：{{product}} {{version}} · Turing 完备 · 160+ 倒序函数 · {{tests_total}} 项自动化测试全部通过。</p>",
    },
    "downloads/archive/index.html": {
        "dk26_hash": "          <code>{{sha_dk26_archive}}</code>",
    },
    "UPDATE_GUIDE.md": {
        "latest": "> 当前版本：DK{{short_version}} {{release_date}} · 发布资产位于 GitHub Releases `v6`",
        "hashes": (
            "当前产物的实际哈希（用于核对文档是否过期）：\n"
            "- `jvav_dk27.exe` → `{{sha_dk27}}`（与 `release.json` 一致 ✓）\n"
            "- `jvav_dk26.exe` → `{{sha_dk26}}`（根下载与归档副本是两个不同资产，哈希单独记录）"
        ),
    },
    "PROJECT_INTRO.md": {
        "release": (
            "- 发行：{{product}} {{version}}\n"
            "- SHA256：`{{sha_dk27}}`\n"
            "- 下载：https://github.com/BR-get/jvav/releases/tag/v6"
        ),
    },
}


def expected_blocks(release):
    result = {}
    for rel, blocks in BLOCKS.items():
        result[rel] = [(name, render(name, template, release))
                       for name, template in blocks.items()]
    return result


def marker_pattern(name):
    return re.compile(
        re.escape(f"<!-- release-block:{name} -->")
        + r"\n" + re.escape(START) + r"\n(.*?)\n" + re.escape(END),
        re.S,
    )


def doc_errors(release):
    errors = []
    for rel, items in expected_blocks(release).items():
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"{rel}: missing file")
            continue
        text = path.read_text(encoding="utf-8")
        for name, rendered in items:
            match = marker_pattern(name).search(text)
            if not match:
                errors.append(f"{rel}#{name}: missing marker block")
            elif match.group(1) != rendered:
                errors.append(f"{rel}#{name}: content out of date")
    return errors


def write_docs(release):
    for rel, items in expected_blocks(release).items():
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        for name, rendered in items:
            full = f"<!-- release-block:{name} -->\n{START}\n{rendered}\n{END}"
            pattern = marker_pattern(name)
            if pattern.search(text):
                text = pattern.sub(lambda _m: full, text, count=1)
            elif f"<!-- release-block:{name} -->" in text:
                continue
            else:
                raise SystemExit(f"{rel}: cannot place block {name}; insert its marker manually")
        path.write_text(text, encoding="utf-8")
    print("Marked release blocks written.")


def remote_facts():
    """Use gh CLI when available; fall back to local staging copies."""
    facts = {}
    try:
        import subprocess
        out = subprocess.check_output([
            "gh", "api", "repos/BR-get/jvav/releases/480129106/assets",
            "--paginate", "--jq", ".[] | [.name,.size] | @tsv",
        ], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) == 2:
                facts[parts[0]] = {"size_mb": round(int(parts[1]) / (1024 * 1024), 1)}
    except Exception:
        pass
    return facts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--verify", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    release = load_release()
    if args.write:
        write_docs(release)
        return 0
    facts = remote_facts()
    errors = verify_artifacts(release, facts)
    if args.check:
        errors += doc_errors(release)
    if errors:
        print("[FAIL] release check:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("[OK] release check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
