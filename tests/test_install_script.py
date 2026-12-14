"""Plain-assert tests for install.ps1 and installer docs (no pytest)."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_installer_parameters_and_features():
    text = (ROOT / "install.ps1").read_text(encoding="utf-8")
    for token in [
        "DefaultInstall", "InstallDir", "InstallDirectory", "Channel",
        "PathScope", "NoPath", "Force", "SelfTest", "RepairPath",
        "Uninstall", "Rollback", "NoCache", "NoSamples", "NoShortcuts",
        "LocalAssetDir", "SkipSha256Check", "enevj.exe", "SHA256", "versions/",
        "install.json", "Test-FileLocked", "Assert-SafeInstallBase", "ReparsePoint",
        "$newFiles", "backup-",
    ]:
        assert token in text, token
    assert "api.github.com" not in text
    assert "releases/download/v27." in text
    assert "Get-CandidateScore" in text


def test_release_defaults_and_assets():
    data = json.loads((ROOT / "release.json").read_text(encoding="utf-8"))
    assert data["version"] == "27.9"
    assert data["release_tag"] == "v27.9"
    assert data["default_channel"] == "nuitka-stable"
    artifacts = data["artifacts"]
    assert artifacts["jvav_nuitka"]["asset"] == "jvav.exe"
    assert artifacts["jvav_nuitka"]["channel"] == "nuitka-stable"
    assert artifacts["jvav_nuitka"]["recommended"] is True
    assert artifacts["jvav_pyinstaller"]["asset"] == "jvav-pyinstaller.exe"
    assert artifacts["jvav_pyinstaller"]["channel"] == "pyinstaller-legacy"
    assert artifacts["jvav_pyinstaller"]["recommended"] is False


def test_docs_install_command():
    downloads = (ROOT / "downloads" / "index.html").read_text(encoding="utf-8")
    assert "irm https://jvav-with-u.top/install.ps1 | iex" in downloads
    assert "install-wizard" in downloads

    stdlib = (ROOT / "help-stdlib.html").read_text(encoding="utf-8")
    assert 'href="./assets/styles.css"' in stdlib
    assert "20 个官方包" in stdlib
    assert "httpserver" in stdlib

    archive = (ROOT / "downloads" / "archive" / "index.html").read_text(encoding="utf-8")
    assert "jvav_dk26.exe" in downloads
    assert "jvav_JVAV26.exe" not in downloads
    assert "jvav_dk26.exe" in archive
    assert "jvav_JVAV26.exe" not in archive
    assert "releases/download/v27.9/jvavpkg.exe" in downloads
    assert "releases/download/v27.9/jvavpkg-pyinstaller.exe" in downloads
    assert "releases/download/v6/jvavpkg" not in downloads


def test_source_layout():
    assert (ROOT / "src" / "jvav.py").is_file()
    assert (ROOT / "src" / "enevj.py").is_file()
    assert not (ROOT / "src" / "JvavDK27.py").exists()
    assert (ROOT / "src" / "jvavpkg.py").is_file()


if __name__ == "__main__":
    tests = [test_installer_parameters_and_features, test_release_defaults_and_assets,
             test_docs_install_command, test_source_layout]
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

