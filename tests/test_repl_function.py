"""Minimal self-test for JVAV 27.9 — REPL function scope.

Run: python tests/test_repl_function.py
"""

import sys
import os
import json
import shutil
import subprocess
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from jvav import SafeEvaluator


def test_basic_reversed_fn():
    """160+ reversed builtins should work."""
    version = subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(__file__), '..', 'src', 'jvav.py'), '--version'],
        text=True, capture_output=True,
    )
    assert version.returncode == 0, version.stderr
    assert "jvav 27.9" in version.stdout

    runtime = os.path.join(os.path.dirname(__file__), '..', 'src', 'jvav.py')
    with tempfile.TemporaryDirectory() as tmp:
        missing = os.path.join(tmp, 'missing.jvav')
        proc = subprocess.run(
            [sys.executable, runtime, '--diagnostics', 'json', '-f', missing],
            text=True, capture_output=True,
        )
        assert proc.returncode == 1
        assert json.loads(proc.stdout)['error']['code'] == 'E_FILE_NOT_FOUND'

        bad = os.path.join(tmp, 'bad.jvav')
        with open(bad, 'w', encoding='utf-8') as f:
            f.write('tnirp("x"')
        proc = subprocess.run(
            [sys.executable, runtime, '-f', bad, '--diagnostics', 'json'],
            text=True, capture_output=True,
        )
        assert proc.returncode == 1
        assert json.loads(proc.stdout)['error']['code'] == 'E_SYNTAX'
        assert proc.stdout.count('\n') == 1

        ok = os.path.join(tmp, 'ok.jvav')
        with open(ok, 'w', encoding='utf-8') as f:
            f.write('tnirp("hello")')
        proc = subprocess.run(
            [sys.executable, runtime, '-f', ok, '--diagnostics', 'json'],
            text=True, capture_output=True,
        )
        assert proc.returncode == 0
        assert json.loads(proc.stdout) == {'ok': True}
        assert 'hello' in proc.stderr

    e = SafeEvaluator()
    assert e.eval_line('tnirp("hello")') is None  # print returns None


def test_function_definition():
    """def should create callable functions in shared env."""
    e = SafeEvaluator()
    e.eval_line('def add(a, b): return a + b')
    result = e.eval_line('add(2, 3)')
    assert result == 5, f"expected 5, got {result}"


def test_recursive_function():
    """Factorial via recursion — the v5 REPL scope fix."""
    e = SafeEvaluator()
    e.eval_line('def fact(n): return 1 if n <= 1 else n * fact(n-1)')
    result = e.eval_line('fact(5)')
    assert result == 120, f"expected 120, got {result}"


def test_multi_call_shared_scope():
    """Variables defined in earlier REPL lines are visible to later ones."""
    e = SafeEvaluator()
    e.eval_line('x = 10')
    e.eval_line('y = x + 5')
    result = e.eval_line('y')
    assert result == 15, f"expected 15, got {result}"


def test_fibonacci():
    """Deeper recursion: fibonacci(8) = 21."""
    e = SafeEvaluator()
    e.eval_line('def fib(n): return n if n <= 1 else fib(n-1) + fib(n-2)')
    result = e.eval_line('fib(8)')
    assert result == 21, f"expected 21, got {result}"


def _make_pkg(cwd, name, src_code):
    """Create a jvavpkg-installed library/plugin in cwd/.jvav/packages/<name>."""
    pkg_dir = os.path.join(cwd, '.jvav', 'packages', name)
    src_dir = os.path.join(pkg_dir, 'src')
    os.makedirs(src_dir, exist_ok=True)
    manifest = {
        "name": name,
        "type": "plugin",
        "assets": {"win64": {"source": f"dist/{name}-1.0.0-src.jvavpkg"}},
    }
    with open(os.path.join(pkg_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False)
    with open(os.path.join(src_dir, 'main.jvav'), 'w', encoding='utf-8') as f:
        f.write(src_code)


def test_package_plugin_discovery():
    """Packages installed by jvavpkg appear as available plugins."""
    tmp = tempfile.mkdtemp()
    try:
        _make_pkg(tmp, 'demo_math', "def dbod(x):\n    return x * 2\n")
        old = os.getcwd()
        try:
            os.chdir(tmp)
            e = SafeEvaluator()
            assert 'demo_math' in e.list_plugins(), f"demo_math missing in {e.list_plugins()}"
        finally:
            os.chdir(old)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_package_plugin_load_unload():
    """Loading a package injects its functions; unloading removes them."""
    tmp = tempfile.mkdtemp()
    try:
        _make_pkg(tmp, 'demo_math', "def dbod(x):\n    return x * 2\n\ndef gnis(s):\n    return s[::-1]\n")
        old = os.getcwd()
        try:
            os.chdir(tmp)
            e = SafeEvaluator()
            assert e.load_plugin('demo_math'), "load should succeed"
            assert e.env.get('dbod')(21) == 42, "dbod(21) should be 42"
            assert e.env.get('gnis')('abc') == 'cba', "gnis('abc') should be 'cba'"
            assert 'demo_math' in e.list_loaded_plugins()
            assert e.unload_plugin('demo_math')
            assert 'dbod' not in e.env, "dbod should be removed after unload"
        finally:
            os.chdir(old)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_package_plugin_missing():
    """Loading an unknown plugin returns False."""
    e = SafeEvaluator()
    assert e.load_plugin('no_such_plugin') is False


def _make_pkg_with_deps(cwd, name, src_code, deps=None):
    pkg_dir = os.path.join(cwd, '.jvav', 'packages', name)
    src_dir = os.path.join(pkg_dir, 'src')
    os.makedirs(src_dir, exist_ok=True)
    manifest = {
        "name": name,
        "type": "plugin",
        "dependencies": deps or {},
        "assets": {"win64": {"source": f"dist/{name}-1.0.0-src.jvavpkg"}},
    }
    with open(os.path.join(pkg_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False)
    with open(os.path.join(src_dir, 'main.jvav'), 'w', encoding='utf-8') as f:
        f.write(src_code)


def test_package_local_dependency_cascade():
    tmp = tempfile.mkdtemp()
    try:
        _make_pkg_with_deps(tmp, 'lib', "def dbod(x):\n    return x * 2\n")
        _make_pkg_with_deps(tmp, 'app', "def gnidda(a, b):\n    return dbod(a) + b\n",
                           deps={"lib": ">=1.0.0"})
        old = os.getcwd()
        try:
            os.chdir(tmp)
            e = SafeEvaluator()
            assert e.load_plugin('app') is True
            assert 'lib' in e.list_loaded_plugins()
            assert e.env.get('gnidda')(2, 3) == 7
        finally:
            os.chdir(old)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_package_local_dependency_cycle():
    tmp = tempfile.mkdtemp()
    try:
        _make_pkg_with_deps(tmp, 'cyc-a', "def a(): return 1\n", deps={"cyc-b": "*"})
        _make_pkg_with_deps(tmp, 'cyc-b', "def b(): return 2\n", deps={"cyc-a": "*"})
        old = os.getcwd()
        try:
            os.chdir(tmp)
            e = SafeEvaluator()
            assert e.load_plugin('cyc-a') is False
        finally:
            os.chdir(old)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_package_local_dependency_missing():
    tmp = tempfile.mkdtemp()
    try:
        _make_pkg_with_deps(tmp, 'app', "def a(): return 1\n", deps={"missing-lib": "*"})
        old = os.getcwd()
        try:
            os.chdir(tmp)
            e = SafeEvaluator()
            assert e.load_plugin('app') is False
            assert 'app' not in e.list_loaded_plugins()
        finally:
            os.chdir(old)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    tests = [
        test_basic_reversed_fn,
        test_function_definition,
        test_recursive_function,
        test_multi_call_shared_scope,
        test_fibonacci,
        test_package_plugin_discovery,
        test_package_plugin_load_unload,
        test_package_plugin_missing,
        test_package_local_dependency_cascade,
        test_package_local_dependency_cycle,
        test_package_local_dependency_missing,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except Exception as exc:
            print(f"  FAIL  {t.__name__}: {exc}")
    print(f"\n{passed}/{len(tests)} passed")
    sys.exit(0 if passed == len(tests) else 1)

