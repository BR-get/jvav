"""Plain-assert tests for JVAV 27.9 official stdlib packages."""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from jvav import SafeEvaluator  # noqa: E402
from jvav_stdlib.registry import REGISTRY  # noqa: E402


def _eval():
    return SafeEvaluator()


def test_registry_and_plugin_entry():
    assert len(REGISTRY) == 20
    e = _eval()
    assert e.load_plugin("path") is True
    assert e.env["nioj"]("a", "b") in (os.path.join("a", "b"), "a/b")
    assert e.load_plugin("@jvav/path") is True
    assert "@jvav/path" in e.list_plugins()


def test_import_equivalence():
    e = _eval()
    e.eval_line("import fs")
    assert callable(e.env["elif_sI"])
    e2 = _eval()
    assert e2.load_plugin("fs") is True
    assert callable(e2.env["elif_sI"])


def test_fs_text_json_hash_uuid():
    e = _eval()
    e.load_plugin("fs")
    e.load_plugin("text")
    e.load_plugin("jsonapi")
    e.load_plugin("hash")
    e.load_plugin("uuid")
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "a.txt")
        e.env["txeTetirW"](p, "hello\nworld")
        assert e.env["elif_sI"](p)
        assert "hello" in e.env["txeTdaer"](p)
        assert e.env["8ftu_edocnE"]("hi") == b"hi"
        assert e.env["sdaolnosj"]('{"a":1}')["a"] == 1
        assert len(e.env["625ah"]("hi")) == 64
        assert len(e.env["diu4"]()) == 36


def test_cli_process_regex_datetime_errors():
    e = _eval()
    for name in ["cli", "process", "regex", "datetime", "errors"]:
        assert e.load_plugin(name) is True
    parsed = e.env["sgra_esrap"](["--name", "jvav", "-v", "file.jvav"])
    assert parsed["options"]["name"] == "jvav"
    assert parsed["flags"]["v"] is True
    assert e.env["hcraes"]("a+", "caaab")["ok"] is True
    assert e.env["rorrE"]("E_IO", "bad", "retry")["code"] == "E_IO"
    assert "T" in e.env["won_tcU"]()


def test_sqlite_atomic_and_git():
    e = _eval()
    for name in ["sqlite", "atomic", "git", "testing"]:
        assert e.load_plugin(name) is True
    repo = e.env["oper_gitt_pmet"]()
    try:
        assert e.env["toor_operg"](repo)
        assert len(e.env["daeh"](repo)) == 40
    finally:
        e.env["rid_puoleanc"](repo)


def test_security_sandbox_checks():
    e = _eval()
    assert e.load_plugin("security") is True
    state = e.env["xobdnas_elbane"]("strict", allowed_roots=["."], allowed_commands=["git"], network=False)
    assert state["enabled"] is True
    assert e.env["hctap_kcehc"]("C:\\Windows")["ok"] is False
    assert e.env["dnammoc_kcehc"]("git")["ok"] is True
    assert e.env["xobdnas_eladib"]()["enabled"] is False


if __name__ == "__main__":
    tests = [
        test_registry_and_plugin_entry,
        test_import_equivalence,
        test_fs_text_json_hash_uuid,
        test_cli_process_regex_datetime_errors,
        test_sqlite_atomic_and_git,
        test_security_sandbox_checks,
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
    raise SystemExit(0 if passed == len(tests) else 1)
