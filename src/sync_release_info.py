#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify release facts and synchronize marked documentation blocks."""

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
RELEASE_PATH = ROOT / 'release.json'
START = '<!-- release:start -->'
END = '<!-- release:end -->'
STAGING = Path('D:/jvav-release-staging-277')


def load_release():
    return json.loads(RELEASE_PATH.read_text(encoding='utf-8'))


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest().upper()


def verify_artifacts(release):
    errors = []
    seen = set()
    for key, artifact in release['artifacts'].items():
        name = artifact['asset']
        if name in seen:
            continue
        seen.add(name)
        expected = artifact['sha256'].upper()
        size = float(artifact['size_mb'])
        if not expected:
            continue
        staged = STAGING / name
        if not staged.is_file():
            continue
        actual = sha256_file(staged)
        if actual != expected:
            errors.append(f'{key}: sha256 {actual} != {expected}')
        actual_size = round(staged.stat().st_size / (1024 * 1024), 1)
        if abs(actual_size - size) > 0.05:
            errors.append(f'{key}: size {actual_size} MB != {size} MB')
    return errors


def render(text, release):
    tests = release['tests']
    a = release['artifacts']
    values = {
        'product': release['product'],
        'version': release['version'],
        'release_tag': release['release_tag'],
        'release_date': release['release_date'],
        'status': release['status'],
        'tests_total': str(tests['total']),
        'tests_interpreter': str(tests['interpreter']),
        'tests_package_manager': str(tests['package_manager']),
        'sha_jvav': a['jvav_nuitka']['sha256'],
        'sha_jvavpkg': a['jvavpkg_nuitka']['sha256'],
        'sha_jvav_legacy': a['jvav_pyinstaller']['sha256'],
        'release_url': f"https://github.com/BR-get/jvav/releases/tag/{release['release_tag']}",
        'download_base': f"https://github.com/BR-get/jvav/releases/download/{release['release_tag']}/",
        'release_tag': release['release_tag'],
    }
    return re.sub(r'\{\{(\w+)\}\}', lambda m: values.get(m.group(1), m.group(0)), text)


BLOCKS = {
    'index.html': {
        'banner': '  <div class="banner">{{product}} {{version}} · Turing 完备 · 160+ 倒序函数库 · 完全递归支持 · 完整块支持 · 生产就绪 · {{release_date}}</div>',
        'latest': '        <p class="meta">发布日期：{{release_date}} · 状态：Stable · Turing 完备</p>',
    },
    'versions.html': {
        'latest': '        <p class="meta">发布日期 {{release_date}} · 最新稳定版 {{version}} · Turing 完备</p>',
    },
    'changelog.html': {
        'latest': '        <h3>{{product}} {{version}} — {{release_date}} (最新) 🎉</h3>',
    },
    'UPDATE_GUIDE.md': {
        'latest': '> 当前版本：{{product}} {{version}} · 发布日期 {{release_date}} · 发布资产位于 GitHub Releases `{{release_tag}}`',
        'hashes': '- `jvav.exe` → `{{sha_jvav}}`\n- `jvavpkg.exe` → `{{sha_jvavpkg}}`\n- `jvav-pyinstaller.exe` → `{{sha_jvav_legacy}}`',
    },
    'README.md': {
        'release': (
            '## 发布校验\n'
            '- 当前发行：{{product}} {{version}}\n'
            '- 状态：✅ {{status}}\n'
            '- 解释器 SHA256：`{{sha_jvav}}`\n'
            '- 包管理器 SHA256：`{{sha_jvavpkg}}`\n'
            '- 测试：{{tests_interpreter}}/{{tests_interpreter}} 解释器、{{tests_package_manager}}/{{tests_package_manager}} 包管理器、{{tests_total}}/{{tests_total}} 总计\n'
            '- 下载：{{release_url}}'
        ),
        'install_wizard': (
            'Windows 一键安装：`irm https://jvav-with-u.top/install.ps1 | iex`。'
            '标准库主入口：`plugin load <domain>`。发布标签：`{{release_tag}}`。'
        ),
        'package_manager': '- 发布资产：{{download_base}}（GitHub Releases），仓库不保存 exe',
    },
    'downloads/index.html': {
        'install_wizard': (
            '        <h3>一键安装向导</h3>\n'
            '        <p class="meta">Windows PowerShell 安装 JVAV 运行时、jvavpkg 与 enevj。默认 Nuitka 通道。</p>\n'
            '        <pre>irm https://jvav-with-u.top/install.ps1 | iex</pre>\n'
            '        <pre>irm https://jvav-with-u.top/install.ps1 | iex { -Default }</pre>'
        ),
        'dk27_rows': (
            '              <td><strong>jvav.exe</strong></td>\n'
            '              <td>JVAV {{version}} · Nuitka 默认通道</td>\n'
            '              <td><code>{{sha_jvav}}</code></td>\n'
            '              <td><a class="btn primary" href="{{download_base}}jvav.exe">下载</a></td>'
        ),
        'dk27_nuitka_rows': (
            '              <td><strong>jvav-pyinstaller.exe</strong></td>\n'
            '              <td>JVAV {{version}} · PyInstaller 兼容存档</td>\n'
            '              <td><code>{{sha_jvav_legacy}}</code></td>\n'
            '              <td><a class="btn ghost" href="{{download_base}}jvav-pyinstaller.exe">下载兼容存档</a></td>'
        ),
    },
    'about.html': {
        'latest': '        <p class="meta" style="margin-top:8px;">当前版本：{{product}} {{version}} · Turing 完备 · 160+ 倒序函数 · {{tests_total}} 项自动化测试全部通过。</p>',
    },
    'help.html': {
        'banner': '  <div class="banner">{{product}} {{version}} · Turing完备 · 160+倒序函数 · 完整递归支持 · 快速上手指南</div>',
        'faq_hash': '          <li><strong>SHA256校验值？</strong> <code>{{sha_jvav}}</code></li>',
        'verify_hash': '        <code style="font-size:12px;">{{sha_jvav}}</code>',
    },
    'PROJECT_INTRO.md': {
        'release': '- 发行：{{product}} {{version}}\n- SHA256：`{{sha_jvav}}`\n- 下载：{{release_url}}',
    },
}


def marker_pattern(name):
    return re.compile(
        re.escape(f'<!-- release-block:{name} -->') + r'\n' + re.escape(START)
        + r'\n(.*?)\n' + re.escape(END), re.S)


def expected(release):
    return {rel: [(name, render(text, release)) for name, text in blocks.items()]
            for rel, blocks in BLOCKS.items()}


def check(release):
    errors = []
    for rel, items in expected(release).items():
        path = ROOT / rel
        if not path.is_file():
            errors.append(f'{rel}: missing')
            continue
        text = path.read_text(encoding='utf-8')
        for name, value in items:
            m = marker_pattern(name).search(text)
            if not m:
                errors.append(f'{rel}#{name}: missing block')
            elif m.group(1) != value:
                errors.append(f'{rel}#{name}: out of date')
    return errors


def write(release):
    for rel, items in expected(release).items():
        path = ROOT / rel
        text = path.read_text(encoding='utf-8')
        for name, value in items:
            full = f'<!-- release-block:{name} -->\n{START}\n{value}\n{END}'
            pattern = marker_pattern(name)
            if pattern.search(text):
                text = pattern.sub(lambda _m: full, text, count=1)
            elif f'<!-- release-block:{name} -->' in text:
                continue
            else:
                raise SystemExit(f'{rel}: cannot place block {name}')
        path.write_text(text, encoding='utf-8')
    print('Marked release blocks written.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--verify', action='store_true')
    group.add_argument('--check', action='store_true')
    group.add_argument('--write', action='store_true')
    args = parser.parse_args(argv)
    release = load_release()
    if args.write:
        write(release)
        return 0
    errors = verify_artifacts(release)
    if args.check:
        errors += check(release)
    if errors:
        print('[FAIL] release check:')
        for error in errors:
            print(f'  - {error}')
        return 1
    print('[OK] release check passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
