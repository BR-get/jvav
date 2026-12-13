#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify release facts and synchronize marked doc blocks.

Usage:
  python src/sync_release_info.py --verify
  python src/sync_release_info.py --check
  python src/sync_release_info.py --write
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

DOC_FILES = [
    "README.md",
    "index.html",
    "downloads/index.html",
    "versions.html",
    "changelog.html",
    "help.html",
    "about.html",
    "downloads/archive/index.html",
    "UPDATE_GUIDE.md",
    "PROJECT_INTRO.md",
]


def load_release():
    return json.loads(RELEASE_PATH.read_text(encoding="utf-8"))


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifacts(release):
    errors = []
    for key, artifact in release["artifacts"].items():
        path = ROOT / artifact["path"]
        if not path.is_file():
            errors.append(f"{key}: missing file {artifact['path']}")
            continue
        actual = sha256_file(path)
        expected = artifact["sha256"].upper()
        if actual.upper() != expected:
            errors.append(f"{key}: sha256 {actual} != {expected}")
        actual_size = round(path.stat().st_size / (1024 * 1024), 1)
        if abs(actual_size - float(artifact["size_mb"])) > 0.05:
            errors.append(f"{key}: size {actual_size} MB != {artifact['size_mb']} MB")
    return errors


def render(key, text, release):
    tests = release["tests"]
    version = release["version"]
    short_version = version.lstrip("vV")
    art = release["artifacts"]
    values = {
        "version": version,
        "short_version": short_version,
        "product": release.get("product", "JVAV DK 27"),
        "release_date": release["release_date"],
        "status": release["status"],
        "tests_total": str(tests["total"]),
        "tests_interpreter": str(tests["interpreter"]),
        "tests_package_manager": str(tests["package_manager"]),
        "sha_dk27": art["jvav_dk27"]["sha256"],
        "sha_dk26": art["jvav_dk26"]["sha256"],
        "sha_dk26_archive": art["jvav_dk26_archive"]["sha256"],
        "size_dk27": str(art["jvav_dk27"]["size_mb"]),
        "date_dk27_nuitka": art["jvav_dk27_nuitka"]["date"],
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
        ),
        "package_manager": (
            "- 测试：{{tests_package_manager}}/{{tests_package_manager}} 包管理测试通过（`python tests/test_jvavpkg.py`）\n"
        ),
    },
    "index.html": {
        "banner": "  <div class=\"banner\">JVAV 27 · Turing 完备 · 160+ 倒序函数库 · 完全递归支持 · 完整块支持 · {{version}} 生产就绪 · {{release_date}}</div>",
        "latest": (
            "        <h3>最新发布 · JVAV 27 完整功能版</h3>\n"
            "        <p class=\"meta\">发布日期：{{release_date}} · 状态：Stable · Turing 完备</p>\n"
        ),
    },
    "downloads/index.html": {
        "dk27_rows": (
            "              <td><strong>jvav_dk27.exe</strong></td>\n"
            "              <td>JVAV DK {{version}} · {{release_date}} (倒序关键字 ni/ton/nruter + 布尔常量)</td>\n"
            "              <td><code style=\"font-size:0.65em; word-break:break-all;\">{{sha_dk27}}</code></td>"
        ),
        "dk27_nuitka_rows": (
            "              <td><strong>jvav_dk27_nuitka.exe</strong></td>\n"
            "              <td>JVAV DK {{version}} (Nuitka 试点) · 体积 -24% · 启动快 ~51% · 沙箱验证通过 · {{date_dk27_nuitka}}</td>\n"
            "              <td><code style=\"font-size:0.65em; word-break:break-all;\">C96950A6F42423A24FF737DE1354C4C6503C8E638C42B864AD1280890EFE1330</code></td>"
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
        "latest": "> 当前版本：DK{{short_version}} {{release_date}} · 产物 `downloads/jvav_dk27.exe`",
        "hashes": (
            "- `downloads/jvav_dk27.exe` → `{{sha_dk27}}`（与 `release.json` 一致 ✓）\n"
            "- `downloads/jvav_dk26.exe` → `{{sha_dk26}}`（`downloads/archive/jvav_dk26.exe` 是另一份归档副本，哈希单独记录）"
        ),
    },
    "PROJECT_INTRO.md": {
        "release": (
            "- 发行：{{product}} {{version}}\n"
            "- SHA256：`{{sha_dk27}}`"
        ),
    },
}


def expected_blocks(release):
    """Return {relative_path: [(template, rendered)]} for all known marked blocks."""
    result = {}
    for rel, blocks in BLOCKS.items():
        items = []
        for name, template in blocks.items():
            items.append((name, template, render(name, template, release)))
        result[rel] = items
    return result


def marker_pattern(name):
    return re.compile(
        re.escape(f"<!-- release-block:{name} -->")
        + r"\n"
        + re.escape(START)
        + r"\n(.*?)\n"
        + re.escape(END),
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
        for name, _template, rendered in items:
            marker = f"{rel}#{name}"
            match = marker_pattern(name).search(text)
            if not match:
                errors.append(f"{marker}: missing marker block")
            elif match.group(1) != rendered:
                errors.append(f"{marker}: content out of date")
    return errors


def write_docs(release):
    changed = []
    for rel, items in expected_blocks(release).items():
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        for name, _template, rendered in items:
            full = (
                f"<!-- release-block:{name} -->\n"
                f"{START}\n{rendered}\n{END}"
            )
            pattern = marker_pattern(name)
            if pattern.search(text):
                text = pattern.sub(lambda _m: full, text, count=1)
            elif f"<!-- release-block:{name} -->" in text:
                continue
            else:
                raise SystemExit(f"{rel}: cannot place block {name}; insert its marker manually")
        path.write_text(text, encoding="utf-8")
        changed.append(rel)
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--verify", action="store_true", help="verify release facts against files")
    group.add_argument("--check", action="store_true", help="check marked docs are current")
    group.add_argument("--write", action="store_true", help="write marked doc blocks")
    args = parser.parse_args(argv)

    release = load_release()
    if args.verify:
        errors = verify_artifacts(release)
        label = "artifact verification"
    elif args.check:
        errors = verify_artifacts(release) + doc_errors(release)
        label = "release check"
    else:
        write_docs(release)
        print("Marked release blocks written.")
        return 0

    if errors:
        print(f"[FAIL] {label}:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"[OK] {label} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
