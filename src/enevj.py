#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""enevj - JVAV environment and runtime manager.

Single-file, standard-library-only CLI. Frozen to enevj.exe for distribution.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCHEMA_VERSION = 1
DEFAULT_RUNTIME = "jvav27-27.8@nuitka-stable"
HOME_DIR = Path.home() / ".enevj"
ENVS_DIR = HOME_DIR / "envs"
RUNTIMES_DIR = HOME_DIR / "runtimes"
CACHE_DIR = HOME_DIR / "cache"
LOG_DIR = HOME_DIR / "logs"
PROJECT_ENV = Path(".jvav") / "env.json"
PROJECT_LOCK = Path(".jvav") / "env.lock.json"


def ensure_home() -> None:
    for path in (HOME_DIR, ENVS_DIR, RUNTIMES_DIR, CACHE_DIR, LOG_DIR):
        path.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def valid_name(name: str) -> bool:
    return bool(name) and all(ch.isalnum() or ch in "-_." for ch in name)


def env_path(name: str) -> Path:
    return ENVS_DIR / name / "env.json"


def read_env(name: str):
    path = env_path(name)
    data = load_json(path, None)
    if not isinstance(data, dict):
        raise SystemExit(f"[enevj] environment not found: {name}")
    return data


def write_env(name: str, runtime: str, packages=None) -> None:
    save_json(env_path(name), {
        "schema_version": SCHEMA_VERSION,
        "name": name,
        "runtime": runtime,
        "packages": packages or {},
    })


def project_env_name() -> str:
    data = load_json(Path(PROJECT_ENV), {})
    return data.get("name", "")


def runtime_dir(runtime: str) -> Path:
    if "@" not in runtime:
        raise SystemExit(f"[enevj] runtime must use runtime@channel form: {runtime}")
    name, channel = runtime.split("@", 1)
    version = name.split("-")[-1] or "27.8"
    return RUNTIMES_DIR / name / channel / version


def runtime_bin(runtime: str) -> Path:
    path = runtime_dir(runtime) / "bin"
    path.mkdir(parents=True, exist_ok=True)
    return path


def runtime_status(runtime: str) -> str:
    try:
        path = runtime_dir(runtime)
    except SystemExit:
        return "invalid"
    bin_dir = path / "bin"
    if not bin_dir.is_dir():
        return "missing"
    if any(p.is_file() for p in bin_dir.iterdir()):
        return "installed"
    return "missing"


def cmd_create(args) -> None:
    ensure_home()
    if not valid_name(args.env):
        raise SystemExit("[enevj] invalid environment name")
    if env_path(args.env).exists() and not args.force:
        raise SystemExit(f"[enevj] environment already exists: {args.env}")
    write_env(args.env, args.runtime)
    print(f"[enevj] created {args.env} ({args.runtime})")


def cmd_list(_args) -> None:
    ensure_home()
    items = sorted(p.parent.name for p in ENVS_DIR.glob("*/env.json"))
    if not items:
        print("No environments.")
        return
    current = project_env_name()
    for name in items:
        marker = "*" if name == current else " "
        data = read_env(name)
        runtime = data.get("runtime", "?")
        print(f"{marker} {name:16} {runtime:38} {runtime_status(runtime)}")


def cmd_doctor(args) -> int:
    ensure_home()
    items = sorted(p.parent.name for p in ENVS_DIR.glob("*/env.json"))
    if not items:
        print("No environments.")
        return 0
    issues = 0
    for name in items:
        data = read_env(name)
        runtime = data.get("runtime", "?")
        status = runtime_status(runtime)
        if status == "installed":
            print(f"[ok] {name}: {runtime}")
            continue
        issues += 1
        print(f"[issue] {name}: {runtime} is {status}")
        if args.fix:
            if runtime_status(DEFAULT_RUNTIME) == "installed":
                data["runtime"] = DEFAULT_RUNTIME
                save_json(env_path(name), data)
                print(f"[fix] {name} -> {DEFAULT_RUNTIME}")
            else:
                print(f"[next] install {DEFAULT_RUNTIME}, then rerun: enevj doctor --fix")
    if issues and not args.fix:
        print("[next] run: enevj doctor --fix")
        return 1
    return 0


def cmd_current(_args) -> None:
    name = project_env_name()
    if not name:
        print("No project environment selected.")
        return
    data = read_env(name)
    print(f"{name}  {data.get('runtime', '?')}")


def cmd_use(args) -> None:
    read_env(args.env)
    save_json(Path(PROJECT_ENV), {
        "schema_version": SCHEMA_VERSION,
        "name": args.env,
    })
    print(f"[enevj] project environment: {args.env}")


def cmd_remove(args) -> None:
    path = env_path(args.env).parent
    if not path.exists():
        raise SystemExit(f"[enevj] environment not found: {args.env}")
    shutil.rmtree(path)
    if project_env_name() == args.env:
        for candidate in (Path(PROJECT_ENV),):
            if candidate.exists():
                candidate.unlink()
    print(f"[enevj] removed {args.env}")


def resolve_runtime_for_env(env: str) -> str:
    if env:
        return read_env(env).get("runtime", DEFAULT_RUNTIME)
    name = project_env_name()
    if name:
        return read_env(name).get("runtime", DEFAULT_RUNTIME)
    return os.environ.get("ENEVJ_RUNTIME", DEFAULT_RUNTIME)


def cmd_run(args) -> None:
    runtime = resolve_runtime_for_env(args.env)
    if not args.command:
        raise SystemExit("[enevj] run requires -- <command...>")
    status = runtime_status(runtime)
    if status != "installed":
        raise SystemExit(
            f"[enevj] runtime is {status}: {runtime}. "
            f"next: install it with install.ps1 or run 'enevj doctor --fix'"
        )
    env = os.environ.copy()
    env["PATH"] = str(runtime_bin(runtime)) + os.pathsep + env.get("PATH", "")
    env["ENEVJ_RUNTIME"] = runtime
    if args.env:
        env["ENEVJ_ENV"] = args.env
    command = list(args.command)
    resolved = shutil.which(command[0], path=env["PATH"])
    if resolved:
        command[0] = resolved
    raise SystemExit(subprocess.run(command, env=env).returncode)


def cmd_exec(args) -> None:
    env_name = os.environ.get("ENEVJ_ENV", "")
    if not env_name:
        raise SystemExit("[enevj] no active environment; use 'enevj activate <env>' or 'enevj run <env> -- ...'")
    cmd_run(argparse.Namespace(env=env_name, command=args.command))


def cmd_runtime_list(_args) -> None:
    ensure_home()
    found = []
    for path in RUNTIMES_DIR.glob("*/*/*"):
        if path.is_dir():
            found.append(f"{path.parent.parent.name}@{path.parent.name}={path.name}")
    print("Known runtimes:")
    for item in sorted(found) or [f"{DEFAULT_RUNTIME} (default, may not be installed)"]:
        print(f"  {item}")


def cmd_runtime_use(args) -> None:
    name = project_env_name()
    if not name:
        raise SystemExit("[enevj] no project environment; run 'enevj use <env>' first")
    data = read_env(name)
    data["runtime"] = args.runtime
    save_json(env_path(name), data)
    print(f"[enevj] {name} -> {args.runtime}")


def cmd_runtime_remove(args) -> None:
    path = runtime_dir(args.runtime)
    if not path.exists():
        raise SystemExit(f"[enevj] runtime not installed: {args.runtime}")
    shutil.rmtree(path)
    print(f"[enevj] removed runtime {args.runtime}")


def cmd_runtime_install(args) -> None:
    ensure_home()
    path = runtime_dir(args.runtime)
    path.mkdir(parents=True, exist_ok=True)
    # Runtime install is normally performed by install.ps1. This command records
    # an already installed runtime directory and validates its bin directory.
    if not (path / "bin").is_dir():
        (path / "bin").mkdir(parents=True, exist_ok=True)
    print(f"[enevj] registered runtime {args.runtime} at {path}")


def cmd_export(args) -> None:
    name = args.env or project_env_name()
    if not name:
        raise SystemExit("[enevj] no environment selected")
    data = read_env(name)
    lock_path = Path(args.output) if args.output else Path(PROJECT_LOCK)
    package_lock = load_json(Path(".jvav") / "jvavpkg.lock.json", {})
    packages = {k: {
        "repo": v.get("repo"),
        "version": v.get("version"),
        "constraint": v.get("constraint"),
        "installed_by": v.get("installed_by"),
    } for k, v in package_lock.items()} if isinstance(package_lock, dict) else {}
    lock = {
        "schema_version": SCHEMA_VERSION,
        "name": name,
        "runtime": data.get("runtime", DEFAULT_RUNTIME),
        "packages": packages,
        "sources": {"jvavpkg": "GitHub repository files; hashes recorded by jvavpkg"},
    }
    save_json(lock_path, lock)
    print(f"[enevj] exported {lock_path}")


def cmd_import(args) -> None:
    lock_path = Path(args.lock)
    lock = load_json(lock_path, None)
    if not isinstance(lock, dict):
        raise SystemExit(f"[enevj] invalid lock file: {lock_path}")
    name = args.env or lock.get("name", "imported")
    write_env(name, lock.get("runtime", DEFAULT_RUNTIME), lock.get("packages", {}))
    save_json(Path(PROJECT_LOCK), lock)
    print(f"[enevj] imported {name}; install packages with jvavpkg if needed")


def cmd_init(args) -> None:
    if args.shell != "pwsh":
        raise SystemExit("[enevj] this build supports 'init pwsh' only")
    script = r'''
function enevj_original_prompt { $global:ENEVJ_OLD_PROMPT = $function:prompt }
if (-not $global:ENEVJ_OLD_PROMPT) { $global:ENEVJ_OLD_PROMPT = $function:prompt }
function global:prompt {
    if ($env:ENEVJ_ENV) { "($($env:ENEVJ_ENV)) " + (& $global:ENEVJ_OLD_PROMPT) }
    else { & $global:ENEVJ_OLD_PROMPT }
}
function enevj_activate {
    param([Parameter(Mandatory=$true)][string]$Name)
    $envFile = Join-Path $HOME ".enevj\envs\$Name\env.json"
    if (-not (Test-Path $envFile)) { Write-Error "environment not found: $Name"; return }
    $cfg = Get-Content $envFile -Raw | ConvertFrom-Json
    $parts = $cfg.runtime.Split('@')
    $namePart = $parts[0]
    $channel = $parts[1]
    $version = ($namePart -split '-')[-1]
    $bin = Join-Path $HOME ".enevj\runtimes\$namePart\$channel\$version\bin"
    if (-not (Test-Path $bin)) { Write-Error "runtime not installed: $($cfg.runtime)"; return }
    if (-not $env:ENEVJ_OLD_PATH) { $env:ENEVJ_OLD_PATH = $env:PATH }
    $env:PATH = "$bin;$($env:PATH)"
    $env:ENEVJ_ENV = $Name
    $env:ENEVJ_RUNTIME = $cfg.runtime
}
function enevj_deactivate {
    if ($env:ENEVJ_OLD_PATH) { $env:PATH = $env:ENEVJ_OLD_PATH; Remove-Item Env:ENEVJ_OLD_PATH }
    Remove-Item Env:ENEVJ_ENV -ErrorAction SilentlyContinue
    Remove-Item Env:ENEVJ_RUNTIME -ErrorAction SilentlyContinue
}
Set-Alias -Name activate -Value enevj_activate -Scope Global -ErrorAction SilentlyContinue
Set-Alias -Name deactivate -Value enevj_deactivate -Scope Global -ErrorAction SilentlyContinue
Write-Host "enevj PowerShell hooks loaded."
'''
    if args.write:
        profile = os.environ.get("USERPROFILE")
        if not profile:
            raise SystemExit("[enevj] USERPROFILE is not set")
        target = Path(profile) / "Documents" / "PowerShell" / "Microsoft.PowerShell_profile.ps1"
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as f:
            f.write("\n# enevj hook\n" + script)
        print(f"[enevj] wrote profile hook: {target}")
    else:
        print(script)


def build_parser():
    parser = argparse.ArgumentParser(prog="enevj", description="JVAV environment and runtime manager")
    parser.add_argument("--version", action="version", version="enevj 27.8")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create")
    p.add_argument("env")
    p.add_argument("--runtime", default=DEFAULT_RUNTIME)
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_create)

    sub.add_parser("list").set_defaults(func=cmd_list)
    sub.add_parser("current").set_defaults(func=cmd_current)
    p_doctor = sub.add_parser("doctor")
    p_doctor.add_argument("--fix", action="store_true")
    p_doctor.set_defaults(func=cmd_doctor)

    p = sub.add_parser("use")
    p.add_argument("env")
    p.set_defaults(func=cmd_use)

    p = sub.add_parser("remove")
    p.add_argument("env")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("run")
    p.add_argument("env", nargs="?")
    p.add_argument("command", nargs=argparse.REMAINDER)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("exec")
    p.add_argument("command", nargs=argparse.REMAINDER)
    p.set_defaults(func=cmd_exec)

    runtime = sub.add_parser("runtime")
    rsub = runtime.add_subparsers(dest="runtime_command", required=True)
    rsub.add_parser("list").set_defaults(func=cmd_runtime_list)
    p = rsub.add_parser("install")
    p.add_argument("runtime")
    p.set_defaults(func=cmd_runtime_install)
    p = rsub.add_parser("use")
    p.add_argument("runtime")
    p.set_defaults(func=cmd_runtime_use)
    p = rsub.add_parser("remove")
    p.add_argument("runtime")
    p.set_defaults(func=cmd_runtime_remove)

    p = sub.add_parser("export")
    p.add_argument("env", nargs="?")
    p.add_argument("-o", "--output")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("import")
    p.add_argument("lock")
    p.add_argument("env", nargs="?")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("init")
    p.add_argument("shell", choices=["pwsh"])
    p.add_argument("--write", action="store_true")
    p.set_defaults(func=cmd_init)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if hasattr(args, "command") and isinstance(args.command, list) and args.command and args.command[0] == "--":
        args.command = args.command[1:]
    return args.func(args) or 0


if __name__ == "__main__":
    raise SystemExit(main())

