"""Plain-assert checks for the GitHub Actions workflow."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_workflow_exists_and_manual_only():
    text = (ROOT / ".github" / "workflows" / "jvav-ci.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in text
    assert "  push:" not in text
    assert "  pull_request:" not in text


def test_workflow_jobs_are_split():
    text = (ROOT / ".github" / "workflows" / "jvav-ci.yml").read_text(encoding="utf-8")
    for job in ["static-checks:", "build:", "release-consistency:", "release-draft:", "installer-smoke:"]:
        assert job in text, job
    assert "name: Create draft Release" in text
    assert "name: Installer smoke (local build)" in text
    assert "python tests/test_github_actions.py" in text


def test_workflow_uses_local_build_artifacts():
    text = (ROOT / ".github" / "workflows" / "jvav-ci.yml").read_text(encoding="utf-8")
    assert "actions/upload-artifact@v4" in text
    assert "actions/download-artifact@v4" in text
    assert "LocalAssetDir" in text
    assert "SkipSha256Check" in text
    assert "GITHUB_PATH" in text
    assert "Write-Warning" in text


def test_release_consistency_separate_message():
    text = (ROOT / ".github" / "workflows" / "jvav-ci.yml").read_text(encoding="utf-8")
    assert "release-consistency:" in text
    assert "Compare build hashes with release.json" in text
    assert "::notice::Build SHA256 differs from release.json" in text
    assert "published asset hashes remain authoritative" in text
    assert "${BASE_TAG}-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}" in text
    assert "TITLE=$(python -c" in text
    assert '--title "$TITLE"' in text
    assert "release.json -Raw" in text
    assert "[regex]::Escape($release.version)" in text
    assert "[regex]::Escape($release.release_tag)" in text
    assert "27.6" not in text
    assert "v27\\.6" not in text


if __name__ == "__main__":
    tests = [test_workflow_exists_and_manual_only, test_workflow_jobs_are_split,
             test_workflow_uses_local_build_artifacts,
             test_release_consistency_separate_message]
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
