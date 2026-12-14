#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jvavpkg.py - JVAV 包管理器 (P1/P2)

一包一仓库，清单与源码直存，Git tag = 版本。
二进制资产优先从 GitHub Release 获取；jvavpkg.links 仍可用于大文件外链（强制 SHA256 校验）。

命令:
  jvavpkg.py info <name|owner/repo> [--version <tag>]
  jvavpkg.py install <name> [--version <tag>] [--local] [--auto-install]
  jvavpkg.py uninstall <name> [--local]
  jvavpkg.py list [--local]
  jvavpkg.py update [name] [--local] [--auto-install]
  jvavpkg.py pack [src] [--name <n>] [--version <v>] [--main <f>] [--out <p>]

环境变量:
  GITHUB_TOKEN  可选，提升 GitHub API 限流（匿名 60/h -> 5000/h）

包仓库布局:
  <repo>/
    jvavpkg.json        清单
    jvavpkg.links       超 100MB 资产外链（# 文件名<TAB>SHA256<TAB>URL）
    dist/<name>-<ver>-win64.exe      program 二进制
    dist/<name>-<ver>-src.jvavpkg    library/plugin 源码包

安装位置:
  global: ~/.jvav/packages/<name>/
  local : <cwd>/.jvav/packages/<name>/
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

warnings.filterwarnings("ignore", message="Bad certificate in Windows certificate store.*")

if sys.platform == 'win32':
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

__version__ = "27.8"
API_BASE = "https://api.github.com"
RAW_BASE = "https://raw.githubusercontent.com"
MANIFEST_FILE = "jvavpkg.json"
LINKS_FILE = "jvavpkg.links"
PLATFORM = "win64"


class JVAVPkgError(Exception):
    """Package manager error."""


def _version_tuple(tag: str) -> tuple:
    nums = re.findall(r"\d+", str(tag).lstrip("vV"))[:3]
    while len(nums) < 3:
        nums.append("0")
    return tuple(int(x) for x in nums)


def _satisfies(version_tag: str, constraint: str) -> bool:
    """Check a semver-ish constraint such as '>=1.0.0,<2.0.0'."""
    if not constraint or not constraint.strip():
        return True
    clauses = [c.strip() for c in str(constraint).split(",") if c.strip()]
    for clause in clauses:
        if clause in ("*", "latest", "any", ">=0.0.0"):
            continue
        m = re.match(r"^\s*(>=|<=|==|=|<>|>|<)?\s*([vV]?\d[\w.]*)\s*$", clause)
        if not m:
            continue
        op = m.group(1) or "=="
        v = _version_tuple(version_tag)
        t = _version_tuple(m.group(2))
        checks = {
            ">=": v >= t, "<=": v <= t, ">": v > t, "<": v < t,
        }
        if not checks.get(op, v == t):
            return False
    return True


def _merge_constraints(old: str, new: str) -> str:
    """Combine two constraints conservatively."""
    old = (old or "latest").strip()
    new = (new or "latest").strip()
    if old == new:
        return old
    if old == "latest":
        return new
    if new == "latest":
        return old
    return f"{old},{new}"


class GitHubClient:
    """Minimal GitHub REST API client (urllib only, no third-party deps)."""

    def __init__(self, token: Optional[str] = None) -> None:
        self.token = token
        self.headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "jvavpkg",
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def _request(self, url: str) -> bytes:
        req = urllib.request.Request(url, headers=self.headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise JVAVPkgError(f"404 Not Found: {url}")
            if e.code == 403:
                raise JVAVPkgError(
                    f"403 rate limited or forbidden: {url}. "
                    "Set GITHUB_TOKEN to raise the API limit."
                )
            raise JVAVPkgError(f"HTTP {e.code} for {url}: {e.reason}")

    def get_json(self, url: str) -> Any:
        return json.loads(self._request(url).decode("utf-8"))

    def get_tags(self, owner: str, repo: str) -> List[str]:
        url = f"{API_BASE}/repos/{owner}/{repo}/tags?per_page=100&page=1"
        try:
            data = self.get_json(url)
            return [t["name"] for t in data]
        except JVAVPkgError as exc:
            if "403" not in str(exc):
                raise
            # Git tags avoid the anonymous REST limit and match jvavpkg's tag model.
            try:
                proc = subprocess.run(
                    ["git", "ls-remote", "--tags", "--refs",
                     f"https://github.com/{owner}/{repo}.git"],
                    capture_output=True, text=True, timeout=30,
                )
                if proc.returncode == 0:
                    tags = [
                        line.split("refs/tags/", 1)[1]
                        for line in proc.stdout.splitlines()
                        if "refs/tags/" in line
                    ]
                    if tags:
                        return tags
            except (OSError, subprocess.TimeoutExpired):
                pass
            raise JVAVPkgError(
                f"{exc} Install git for tag fallback or set GITHUB_TOKEN to raise the API limit."
            )

    def get_raw(self, owner: str, repo: str, ref: str, path: str) -> bytes:
        return self._request(f"{RAW_BASE}/{owner}/{repo}/{ref}/{path}")

    def get_url(self, url: str) -> bytes:
        return self._request(url)

    def get_release_asset(self, owner: str, repo: str, tag: str,
                          asset_name: str) -> bytes:
        """Download one asset from a GitHub Release via its browser download URL."""
        meta = self.get_json(f"{API_BASE}/repos/{owner}/{repo}/releases/tags/{tag}")
        for asset in meta.get("assets", []):
            if asset.get("name") == asset_name:
                url = asset.get("browser_download_url")
                if not url:
                    raise JVAVPkgError(f"Release asset {asset_name} has no download URL")
                req = urllib.request.Request(url, headers=self.headers)
                try:
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        return resp.read()
                except urllib.error.HTTPError as e:
                    raise JVAVPkgError(f"HTTP {e.code} downloading {asset_name}: {e.reason}")
        raise JVAVPkgError(f"Release asset {asset_name} not found in {owner}/{repo}@{tag}")


class PackageCache:
    """Per-command cache; avoids repeated tag and manifest requests."""

    def __init__(self, github: GitHubClient) -> None:
        self.github = github
        self.tags: Dict[tuple, List[str]] = {}
        self.manifests: Dict[tuple, Dict[str, Any]] = {}
        self.links: Dict[tuple, Dict[str, Dict[str, str]]] = {}
        self.assets: Dict[tuple, bytes] = {}

    def get_tags(self, owner: str, repo: str) -> List[str]:
        key = (owner, repo)
        if key not in self.tags:
            self.tags[key] = self.github.get_tags(owner, repo)
        return self.tags[key]

    def get_manifest(self, owner: str, repo: str, ref: str) -> Dict[str, Any]:
        key = (owner, repo, ref)
        if key not in self.manifests:
            try:
                data = self.github.get_raw(owner, repo, ref, MANIFEST_FILE)
                self.manifests[key] = json.loads(data.decode("utf-8"))
            except JVAVPkgError:
                raise JVAVPkgError(
                    f"Manifest '{MANIFEST_FILE}' not found in {owner}/{repo}@{ref}"
                )
        return self.manifests[key]

    def get_links(self, owner: str, repo: str, ref: str) -> Dict[str, Dict[str, str]]:
        key = (owner, repo, ref)
        if key not in self.links:
            try:
                text = self.github.get_raw(owner, repo, ref, LINKS_FILE).decode("utf-8")
            except JVAVPkgError:
                text = ""
            links = {}
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split()
                if len(parts) >= 3:
                    links[parts[0]] = {"sha256": parts[1].lower(), "url": parts[2]}
            self.links[key] = links
        return self.links[key]


class ResolvedNode:
    def __init__(self, name: str, repo: str, ref: str, constraint: str,
                 manifest: Dict[str, Any], parent: Optional[str] = None) -> None:
        self.name = name
        self.repo = repo
        self.ref = ref
        self.constraint = constraint
        self.manifest = manifest
        self.parents: List[str] = [parent] if parent else []


class ResolvedGraph:
    def __init__(self, root: ResolvedNode) -> None:
        self.root = root
        self.nodes: Dict[str, ResolvedNode] = {}
        self.order: List[str] = []

    def install_order(self) -> List[ResolvedNode]:
        return [self.nodes[name] for name in self.order if name != self.root.name] + [self.root]


class StateStore:
    """Registry/lock snapshot with deferred, atomic writes."""

    def __init__(self, registry_path: Path, lock_path: Path) -> None:
        self.registry_path = registry_path
        self.lock_path = lock_path
        self.registry = self._load(registry_path, {})
        self.lock = self._load(lock_path, {})

    @staticmethod
    def _load(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return default

    @staticmethod
    def _write(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp_name, path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def commit(self) -> None:
        self._write(self.registry_path, self.registry)
        self._write(self.lock_path, self.lock)


class PackageManager:
    """JVAV package manager core."""

    def __init__(self, scope: str = "global", token: Optional[str] = None) -> None:
        self.scope = scope
        self.github = GitHubClient(token)
        self.cache = PackageCache(self.github)
        self._registry_aliases: Dict[str, str] = {}
        self.root = Path.home() / ".jvav" if scope == "global" else Path.cwd() / ".jvav"
        self.packages_dir = self.root / "packages"
        self.registry_path = self.root / "registry.json"
        self.lock_path = self.root / "jvavpkg.lock.json"
        self.packages_dir.mkdir(parents=True, exist_ok=True)

    def _new_store(self) -> StateStore:
        return StateStore(self.registry_path, self.lock_path)

    def load_registry(self) -> Dict[str, str]:
        return self._new_store().registry

    def save_registry(self, registry: Dict[str, str]) -> None:
        self._new_store()._write(self.registry_path, registry)

    def load_lock(self) -> Dict[str, Any]:
        return self._new_store().lock

    def save_lock(self, lock: Dict[str, Any]) -> None:
        self._new_store()._write(self.lock_path, lock)

    def resolve_repo(self, name: str, registry: Optional[Dict[str, str]] = None) -> str:
        if "/" in name:
            return name
        registry = self.load_registry() if registry is None else registry
        if name in registry:
            return registry[name]
        raise JVAVPkgError(
            f"Unknown package '{name}'. Use 'owner/repo' or install once to register it."
        )

    def pick_version(self, owner: str, repo: str, version: str = "latest") -> str:
        tags = self.cache.get_tags(owner, repo)
        if not tags:
            raise JVAVPkgError(f"No git tags found in {owner}/{repo}")
        if version and version.lower() == "latest":
            return max(tags, key=_version_tuple)
        if version and _satisfies(max(tags, key=_version_tuple), version):
            return max((t for t in tags if _satisfies(t, version)), key=_version_tuple)
        if version in tags:
            return version
        raise JVAVPkgError(
            f"Version '{version}' not found in {owner}/{repo}. "
            f"Available: {', '.join(sorted(tags, key=_version_tuple))}"
        )

    def fetch_dependency_repo(self, dep: str, via: str,
                              registry: Optional[Dict[str, str]] = None,
                              auto_install: bool = False) -> str:
        if "/" in dep:
            return dep
        registry = self.load_registry() if registry is None else registry
        if dep in registry:
            return registry[dep]
        if dep in self._registry_aliases:
            return self._registry_aliases[dep]
        if auto_install:
            mapping = os.environ.get("JVAVPKG_AUTO_REPOS", "")
            for entry in mapping.split(","):
                if "=" in entry:
                    alias, repo = entry.split("=", 1)
                    if alias.strip() == dep:
                        return repo.strip()
            raise JVAVPkgError(
                f"Dependency '{dep}' (required by '{via}') cannot be auto-installed: "
                "add 'name=owner/repo' to JVAVPKG_AUTO_REPOS or declare it as 'owner/repo'."
            )
        raise JVAVPkgError(
            f"Dependency '{dep}' (required by '{via}') is unknown. "
            "Install 'owner/repo' once to register it, or declare it as 'owner/repo'."
        )

    def pick_version_satisfying(self, owner: str, repo: str, constraint: str, via: str) -> str:
        tags = self.cache.get_tags(owner, repo)
        if not tags:
            raise JVAVPkgError(f"No git tags found in {owner}/{repo}")
        if not constraint or constraint.strip() in ("*", "latest", "any", ">=0.0.0"):
            return max(tags, key=_version_tuple)
        candidates = [t for t in tags if _satisfies(t, constraint)]
        if not candidates:
            raise JVAVPkgError(
                f"No version of '{repo}' satisfies '{constraint}' "
                f"(required by '{via}'). Tags: {', '.join(sorted(tags, key=_version_tuple))}"
            )
        return max(candidates, key=_version_tuple)

    def resolve_dependencies(self, owner: str, repo: str, ref: str, constraint: str,
                             auto_install: bool = False) -> ResolvedGraph:
        root_manifest = self.cache.get_manifest(owner, repo, ref)
        root_name = root_manifest.get("name", repo)
        root = ResolvedNode(root_name, f"{owner}/{repo}", ref, constraint, root_manifest)
        graph = ResolvedGraph(root)
        visiting: List[str] = []
        edges: Dict[str, List[str]] = {}
        installed = self._new_store().lock

        def expand(node: ResolvedNode, parent: Optional[str]) -> None:
            name = node.name
            if name in visiting:
                chain = " -> ".join(visiting[visiting.index(name):] + [name])
                raise JVAVPkgError(f"Circular dependency detected: {chain}")
            edges.setdefault(name, [])
            if parent and parent not in edges[name]:
                edges[name].append(parent)

            if parent is not None and name in installed:
                installed_ref = installed[name]["version"]
                if not _satisfies(installed_ref, node.constraint):
                    raise JVAVPkgError(
                        f"Version conflict for '{name}': installed {installed_ref} "
                        f"does not satisfy '{node.constraint}' (required by '{parent}')"
                    )

            existing = graph.nodes.get(name)
            if existing:
                merged = _merge_constraints(existing.constraint, node.constraint)
                if not _satisfies(existing.ref, merged):
                    raise JVAVPkgError(
                        f"Version conflict for '{name}': {existing.ref} does not satisfy "
                        f"merged constraint '{merged}'"
                    )
                existing.constraint = merged
                for p in node.parents:
                    if p not in existing.parents:
                        existing.parents.append(p)
                return

            visiting.append(name)
            graph.nodes[name] = node
            dependencies = node.manifest.get("dependencies", {}) or {}
            if not isinstance(dependencies, dict):
                dependencies = json.loads(dependencies) if isinstance(dependencies, str) else {}
            for dep, dep_cons in dependencies.items():
                dep_repo = self.fetch_dependency_repo(
                    dep, via=name, registry=None, auto_install=auto_install
                )
                dep_owner, dep_name = dep_repo.split("/", 1)
                dep_ref = self.pick_version_satisfying(dep_owner, dep_name, dep_cons, via=name)
                dep_manifest = self.cache.get_manifest(dep_owner, dep_name, dep_ref)
                child_name = dep_manifest.get("name", dep_name)
                expand(ResolvedNode(child_name, dep_repo, dep_ref, dep_cons, dep_manifest, name), name)
            visiting.pop()

        expand(root, None)

        seen = set()

        def visit(current: str) -> None:
            if current in seen:
                return
            seen.add(current)
            for dep in edges.get(current, []):
                visit(dep)
            graph.order.append(current)

        for name in list(graph.nodes):
            visit(name)
        return graph

    def cmd_info(self, name: str, version: str = "latest") -> None:
        repo = self.resolve_repo(name)
        owner, repo_name = repo.split("/", 1)
        if not version or version.lower() == "latest":
            try:
                ref = "main"
                manifest = self.cache.get_manifest(owner, repo_name, ref)
            except JVAVPkgError:
                ref = self.pick_version(owner, repo_name, version)
                manifest = self.cache.get_manifest(owner, repo_name, ref)
        else:
            ref = self.pick_version(owner, repo_name, version)
            manifest = self.cache.get_manifest(owner, repo_name, ref)
        links = self.cache.get_links(owner, repo_name, ref)

        print(f"name        : {manifest.get('name', repo_name)}")
        print(f"repo        : {owner}/{repo_name}")
        print(f"version     : {ref}")
        print(f"type        : {manifest.get('type', 'library')}")
        print(f"description : {manifest.get('description', '-')}")
        print(f"author      : {manifest.get('author', '-')}")
        print(f"license     : {manifest.get('license', '-')}")
        deps = manifest.get("dependencies", {}) or {}
        print(f"dependencies: {', '.join(f'{k}{v}' for k, v in deps.items()) or 'none'}")
        for platform, assets in manifest.get("assets", {}).items():
            for kind, rel_path in assets.items():
                marker = " [external]" if Path(rel_path).name in links else ""
                print(f"asset       : {platform}/{kind} -> {rel_path}{marker}")

    def cmd_list(self) -> None:
        lock = self.load_lock()
        if not lock:
            print("No packages installed.")
            return
        for pkg_name in sorted(lock):
            info = lock[pkg_name]
            print(f"{pkg_name}  {info.get('version', '?')}  ({info.get('type', '?')})  from {info.get('repo', '?')}")

    def _reset_command_cache(self) -> None:
        self.cache = PackageCache(self.github)

    def cmd_install(self, name: str, version: str = "latest",
                    auto_install: bool = False) -> None:
        self._reset_command_cache()
        repo = self.resolve_repo(name)
        owner, repo_name = repo.split("/", 1)
        print(f"[install] resolving {repo} ...")
        ref = self.pick_version(owner, repo_name, version)
        constraint = "latest" if not version or version.lower() == "latest" else version
        graph = self.resolve_dependencies(owner, repo_name, ref, constraint, auto_install)
        store = self._new_store()
        try:
            for node in graph.install_order():
                print(f"[install] dependency: {node.name}" if node is not graph.root else "")
                self._install_one(node, store, installed_by="auto" if node is not graph.root else "user")
            store.commit()
        except Exception:
            raise

    def cmd_update(self, name: Optional[str] = None, auto_install: bool = False) -> None:
        self._reset_command_cache()
        store = self._new_store()
        targets = [name] if name else sorted(store.lock)
        if not targets:
            print("Nothing to update.")
            return

        plans = []
        for pkg_name in targets:
            if pkg_name not in store.lock:
                raise JVAVPkgError(f"'{pkg_name}' is not installed")
            info = store.lock[pkg_name]
            repo = info["repo"]
            owner, repo_name = repo.split("/", 1)
            constraint = info.get("constraint", "latest")
            new_ref = self.pick_version_satisfying(owner, repo_name, constraint, via=pkg_name)
            if new_ref == info["version"]:
                print(f"[update] {pkg_name} already at {new_ref}")
                continue
            print(f"[update] {pkg_name}: {info['version']} -> {new_ref}")
            plans.append((owner, repo_name, new_ref, constraint))

        try:
            for owner, repo_name, ref, constraint in plans:
                graph = self.resolve_dependencies(owner, repo_name, ref, constraint, auto_install)
                for node in graph.install_order():
                    self._install_one(node, store, installed_by="auto")
            store.commit()
        except Exception:
            raise

    def _download_asset(self, node: ResolvedNode) -> bytes:
        owner, repo_name = node.repo.split("/", 1)
        pkg_type = node.manifest.get("type", "library")
        assets = (node.manifest.get("assets", {}).get(PLATFORM, {}) or {})
        asset_rel = assets.get("program") if pkg_type == "program" else assets.get("source")
        asset_cfg = assets.get("release")
        if not asset_rel and not isinstance(asset_cfg, dict):
            raise JVAVPkgError(
                f"No '{'program' if pkg_type == 'program' else 'source'}' asset "
                f"for platform '{PLATFORM}' in {node.name}@{node.ref}"
            )
        basename = Path(asset_rel).name if asset_rel else "release-asset"
        if isinstance(asset_cfg, dict):
            tag = asset_cfg.get("tag") or node.ref
            asset_name = asset_cfg.get("asset") or basename
            print(f"[install] GitHub Release asset -> {owner}/{repo_name}@{tag}/{asset_name}")
            return asset_name, self.github.get_release_asset(owner, repo_name, tag, asset_name)
        links = self.cache.get_links(owner, repo_name, node.ref)
        if basename in links:
            entry = links[basename]
            print(f"[install] external link -> {entry['url']}")
            data = self.github.get_url(entry["url"])
            actual = hashlib.sha256(data).hexdigest()
            if actual != entry["sha256"].lower():
                raise JVAVPkgError(f"SHA256 mismatch for {basename}: {actual} != {entry['sha256']}")
            print(f"[install] SHA256 verified: {actual}")
            return basename, data
        return basename, self.github.get_raw(owner, repo_name, node.ref, asset_rel)

    def _install_one(self, node: ResolvedNode, store: StateStore,
                     installed_by: str = "user") -> None:
        pkg_type = node.manifest.get("type", "library")
        if pkg_type not in ("program", "library", "plugin"):
            raise JVAVPkgError(f"Unknown package type '{pkg_type}' for {node.name}")
        basename, data = self._download_asset(node)
        dest = self.packages_dir / node.name
        had_source = dest.exists()
        staged = Path(tempfile.mkdtemp(prefix=f".{node.name}-", dir=str(self.packages_dir)))
        try:
            self._install_asset(staged, pkg_type, basename, data)
            if had_source:
                for child in staged.iterdir():
                    target = dest / child.name
                    if target.is_dir():
                        shutil.rmtree(target)
                    elif target.exists():
                        target.unlink()
                    shutil.move(str(child), str(target))
            else:
                shutil.move(str(staged), str(dest))
                staged = None
            (dest / "manifest.json").write_text(
                json.dumps(node.manifest, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        finally:
            if staged and staged.exists():
                shutil.rmtree(staged, ignore_errors=True)

        store.registry[node.name] = node.repo
        self._registry_aliases[node.name] = node.repo
        store.lock[node.name] = {
            "repo": node.repo,
            "version": node.ref,
            "constraint": node.constraint,
            "type": pkg_type,
            "scope": self.scope,
            "installed_at": datetime.now().isoformat(timespec="seconds"),
            "installed_by": installed_by,
        }
        print(f"[install] {node.name}@{node.ref} (type={pkg_type})")
        print(f"[install] done: {dest}")

    def cmd_uninstall(self, name: str) -> None:
        store = self._new_store()
        if name not in store.lock:
            raise JVAVPkgError(f"'{name}' is not installed")
        del store.lock[name]
        store.registry.pop(name, None)
        self._registry_aliases.pop(name, None)
        store.commit()
        dest = self.packages_dir / name
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        print(f"[uninstall] removed {name}")

    def _install_asset(self, dest: Path, pkg_type: str, basename: str, data: bytes) -> None:
        if pkg_type == "program":
            bin_dir = dest / "bin"
            bin_dir.mkdir(parents=True, exist_ok=True)
            (bin_dir / basename).write_bytes(data)
            return
        src_dir = dest / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        if basename.endswith(".jvavpkg"):
            try:
                pkg = json.loads(data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                pkg = None
            if isinstance(pkg, dict) and isinstance(pkg.get("files"), dict):
                for fname, content in pkg["files"].items():
                    fpath = src_dir / fname
                    fpath.parent.mkdir(parents=True, exist_ok=True)
                    fpath.write_text(content, encoding="utf-8")
                return
            raise JVAVPkgError(f"Invalid source package: {basename}")
        (src_dir / basename).write_bytes(data)
        if not list(src_dir.iterdir()):
            raise JVAVPkgError(f"No usable source files extracted from {basename}")

    @staticmethod
    def _current_manifest_for(dest: Path, fallback: Dict[str, Any]) -> Dict[str, Any]:
        existing = dest / "manifest.json"
        if existing.exists():
            try:
                return json.loads(existing.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        return fallback

    def cmd_pack(self, src: str = ".", name: Optional[str] = None,
                 version: str = "1.0.0", main: Optional[str] = None,
                 out: Optional[str] = None) -> None:
        src_dir = Path(src)
        if not src_dir.is_dir():
            raise JVAVPkgError(f"Source directory not found: {src}")
        jvav_files = sorted(p for p in src_dir.iterdir() if p.is_file() and p.suffix == ".jvav")
        if not jvav_files:
            raise JVAVPkgError(f"No .jvav files found in {src}")
        pkg_name = name or src_dir.name
        pkg_version = version if version.startswith("v") else f"v{version}"
        if main:
            main_file = main
            if not (src_dir / main_file).exists():
                raise JVAVPkgError(f"Main file not found: {main_file}")
        elif (src_dir / "main.jvav").exists():
            main_file = "main.jvav"
        else:
            main_file = jvav_files[0].name
        files = {f.name: f.read_text(encoding="utf-8") for f in jvav_files}
        package = {
            "name": pkg_name,
            "version": pkg_version.lstrip("v"),
            "jvav_version": "27.8",
            "main": main_file,
            "files": files,
            "build_info": {
                "timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                "builder": "jvavpkg",
                "platform": "windows-x64",
            },
        }
        out_path = out or str(src_dir / "dist" / f"{pkg_name}-{pkg_version.lstrip('v')}-src.jvavpkg")
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[pack] packaged {pkg_name}@{pkg_version}")
        print(f"[pack] files: {', '.join(files.keys())}")
        print(f"[pack] main : {main_file}")
        print(f"[pack] output: {out_path}")
        print("[pack] manifest hint (add to jvavpkg.json assets.win64.source):")
        print(f"        dist/{Path(out_path).name}")


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--version", default="latest", help="git tag / version (default: latest)")
    parser.add_argument("--local", action="store_true", help="install into current project (.jvav/)")
    parser.add_argument("--token", default=None, help="GitHub token (or set GITHUB_TOKEN)")
    parser.add_argument("--auto-install", action="store_true",
                        help="allow resolving dependency short names via explicit owner/repo keys")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="JVAV package manager")
    parser.add_argument("--version", action="version", version=f"jvavpkg {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    p_info = sub.add_parser("info", help="show package info")
    p_info.add_argument("name")
    _add_common(p_info)
    p_list = sub.add_parser("list", help="list installed packages")
    p_list.add_argument("--local", action="store_true")
    p_install = sub.add_parser("install", help="install a package")
    p_install.add_argument("name")
    _add_common(p_install)
    p_uninstall = sub.add_parser("uninstall", help="remove an installed package")
    p_uninstall.add_argument("name")
    p_uninstall.add_argument("--local", action="store_true")
    p_update = sub.add_parser("update", help="update installed packages")
    p_update.add_argument("name", nargs="?", default=None)
    _add_common(p_update)
    p_pack = sub.add_parser("pack", help="package local .jvav files")
    p_pack.add_argument("src", nargs="?", default=".")
    p_pack.add_argument("--name", default=None)
    p_pack.add_argument("--version", default="1.0.0")
    p_pack.add_argument("--main", default=None)
    p_pack.add_argument("--out", default=None)

    args = parser.parse_args(argv)
    token = getattr(args, "token", None) or os.environ.get("GITHUB_TOKEN")
    scope = "local" if getattr(args, "local", False) else "global"
    pm = PackageManager(scope=scope, token=token)
    try:
        if args.command == "info":
            pm.cmd_info(args.name, args.version)
        elif args.command == "list":
            pm.cmd_list()
        elif args.command == "install":
            pm.cmd_install(args.name, args.version, args.auto_install)
        elif args.command == "uninstall":
            pm.cmd_uninstall(args.name)
        elif args.command == "update":
            pm.cmd_update(args.name, args.auto_install)
        elif args.command == "pack":
            pm.cmd_pack(args.src, name=args.name, version=args.version,
                        main=args.main, out=args.out)
        return 0
    except JVAVPkgError as e:
        print(f"[error] {e}")
        return 1
    except urllib.error.URLError as e:
        print(f"[error] network failure: {e.reason}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

