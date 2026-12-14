"""Plain-assert tests for enevj (no pytest)."""

import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("enevj", ROOT / "src" / "enevj.py")
enevj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(enevj)


def _isolated_home(tmp):
    home = Path(tmp) / "home"
    enevj.HOME_DIR = home
    enevj.ENVS_DIR = home / "envs"
    enevj.RUNTIMES_DIR = home / "runtimes"
    enevj.CACHE_DIR = home / "cache"
    enevj.LOG_DIR = home / "logs"
    enevj.ensure_home()


def test_environment_lifecycle():
    tmp = tempfile.mkdtemp()
    old_dirs = (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
                enevj.CACHE_DIR, enevj.LOG_DIR)
    old_cwd = os.getcwd()
    try:
        _isolated_home(tmp)
        os.chdir(tmp)
        enevj.cmd_create(type("A", (), {"env": "dev", "runtime": enevj.DEFAULT_RUNTIME, "force": False})())
        assert enevj.env_path("dev").is_file()
        enevj.cmd_use(type("A", (), {"env": "dev"})())
        assert enevj.project_env_name() == "dev"
        enevj.cmd_runtime_use(type("A", (), {"runtime": "jvav27-27.9@pyinstaller-legacy"})())
        assert enevj.read_env("dev")["runtime"].endswith("pyinstaller-legacy")
        enevj.cmd_remove(type("A", (), {"env": "dev"})())
        assert not enevj.env_path("dev").exists()
    finally:
        os.chdir(old_cwd)
        (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
         enevj.CACHE_DIR, enevj.LOG_DIR) = old_dirs


def test_runtime_registration_and_directories():
    tmp = tempfile.mkdtemp()
    old_dirs = (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
                enevj.CACHE_DIR, enevj.LOG_DIR)
    try:
        _isolated_home(tmp)
        runtime = "jvav27-27.9@nuitka-stable"
        enevj.cmd_runtime_install(type("A", (), {"runtime": runtime})())
        path = enevj.runtime_dir(runtime)
        assert path.parts[-3:] == ("jvav27-27.9", "nuitka-stable", "27.9")
        assert (path / "bin").is_dir()
        assert enevj.runtime_status(runtime) == "missing"
        (path / "bin" / "jvav.exe").write_text("stub", encoding="utf-8")
        assert enevj.runtime_status(runtime) == "installed"
    finally:
        (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
         enevj.CACHE_DIR, enevj.LOG_DIR) = old_dirs


def test_export_import_roundtrip():
    tmp = tempfile.mkdtemp()
    old_dirs = (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
                enevj.CACHE_DIR, enevj.LOG_DIR)
    old_cwd = os.getcwd()
    try:
        _isolated_home(tmp)
        os.chdir(tmp)
        enevj.cmd_create(type("A", (), {"env": "dev", "runtime": enevj.DEFAULT_RUNTIME, "force": False})())
        enevj.cmd_use(type("A", (), {"env": "dev"})())
        out = Path(tmp) / "env.lock.json"
        enevj.cmd_export(type("A", (), {"env": None, "output": str(out)})())
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["runtime"] == enevj.DEFAULT_RUNTIME
        assert data["schema_version"] == 1
        enevj.cmd_import(type("A", (), {"lock": str(out), "env": "copy"})())
        assert enevj.read_env("copy")["runtime"] == enevj.DEFAULT_RUNTIME
    finally:
        os.chdir(old_cwd)
        (enevj.HOME_DIR, enevj.ENVS_DIR, enevj.RUNTIMES_DIR,
         enevj.CACHE_DIR, enevj.LOG_DIR) = old_dirs


def test_init_pwsh_output():
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        enevj.cmd_init(type("A", (), {"shell": "pwsh", "write": False})())
    text = buf.getvalue()
    assert "function enevj_activate" in text
    assert "function enevj_deactivate" in text
    assert "ENEVJ_OLD_PATH" in text


if __name__ == "__main__":
    tests = [test_environment_lifecycle, test_runtime_registration_and_directories,
             test_export_import_roundtrip, test_init_pwsh_output]
    passed = 0
    for test in tests:
        try:
            test()
            print(f"  PASS  {test.__name__}")
            passed += 1
        except Exception as exc:
            print(f"  FAIL  {test.__name__}: {exc}")
    print(f"\n{passed}/{len(tests)} passed")
    sys.exit(0 if passed == len(tests) else 1)

