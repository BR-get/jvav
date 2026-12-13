# AGENTS.md

JVAV is a Python-implemented "brainwave" programming language (`.jvav` files interpreted by `src/jvav.py`, currently JVAV 27.7) plus a hand-written static HTML/CSS/JS release site and a GitHub-based package manager (`src/jvavpkg.py`). Nuitka is the primary packaging path; PyInstaller artifacts remain as legacy compatibility builds.

## Layout
- `src/jvav.py` — the only live interpreter (JVAV 27.7). `legacy/interpreters/src/JvavDK25.py` / `legacy/interpreters/src/JvavDK26.py` are legacy; don't touch.
- `src/jvavpkg.py` — package manager (info/install/uninstall/list/update). Installs to `~/.jvav/packages/` (global) or `./.jvav/packages/` (project-local).
- `src/jvav_stdlib/` — 19 official `@jvav/<domain>` packages. `plugin load <short-name>` is the preferred API; `import` remains equivalent. Each package self-reports reversed names and standard aliases.
- `*.html` at repo root + `downloads/index.html` + `downloads/archive/index.html` — static site. `help.html` is the main doc; `help-pkg.html`/`help-cli.html`/`help-protocol.html`/`help-security.html` are sub-docs linked via a shared `.doc-nav` tab bar (active page highlighted).
- `examples/*.jvav` — sample programs. `tests/test_repl_function.py`, `tests/test_jvavpkg.py`, `tests/test_enevj.py`, `tests/test_install_script.py`, `tests/test_github_actions.py`, `tests/test_jvav_stdlib.py` — plain-assert self-tests, no pytest.
- `.github/workflows/jvav-ci.yml` — manual GitHub Actions workflow: static checks, local build artifacts, draft release, and installer smoke from build artifacts.

## Language quirk
`.jvav` reverses Python builtins: `print`→`tnirp`, `len`→`nel`, `range`→`egnar`, `str`→`rts`, `dict`→`tcid`, and **`sum`→`mus`** (this is the corrected form — older files used the wrong `nus`; keep `mus`). All code runs in the `SafeEvaluator` sandbox in `src/jvav.py`. Tests and examples must use the reversed names.

## Commands
- Run interpreter tests: `python tests/test_repl_function.py` (11 tests)
- Run package-manager tests: `python tests/test_jvavpkg.py` (19 tests; offline, uses a fake GitHub client)
- Run enevj/installer/Actions/stdlib tests: `python tests/test_enevj.py` · `python tests/test_install_script.py` · `python tests/test_github_actions.py` · `python tests/test_jvav_stdlib.py` · `python tools/check_stdlib_manifest.py`
- Manual CI: GitHub Actions → `JVAV CI` → Run workflow. It never runs on push/PR.
- Run a script: `python src/jvav.py -f file.jvav` · one line: `-c "tnirp('hi')"` · REPL: no args · self-check: `info` · release check: `python src/sync_release_info.py --check`
- Package manager: `python src/jvavpkg.py <info|install|uninstall|list|update|pack>` — one package per GitHub repo; repo files direct (no Releases), git tag = version; >100MB assets via `jvavpkg.links` external links with mandatory SHA256. `pack` packages local `*.jvav` into a `.jvavpkg`. `install`/`update` accept `--auto-install`; short-name aliases come from `JVAVPKG_AUTO_REPOS=name=owner/repo`.
- Build: `python -m PyInstaller jvav.spec --clean --noconfirm` then copy `dist\jvav.exe` → `downloads\`. Build `jvavpkg.exe` from `jvavpkg.spec` the same way. `build/` and `dist/` are gitignored.
- Nuitka pilot (both exes verified): `python -m nuitka --onefile --assume-yes-for-downloads --no-deployment-flag=self-execution --output-dir=nuitka_build --output-filename=<name>_nuitka.exe src\<file>.py` — auto-downloads Dependency Walker + Zig (no MSVC needed on this box; `--mingw64` is unsupported on Python 3.13). The `--no-deployment-flag=self-execution` flag is required for the interpreter (else `-c`/`-f` args are rejected as self-recursion). Builds ~24% smaller, ~50% faster startup than PyInstaller. `jvav` and `jvavpkg` Nuitka builds passed function + sandbox verification. Copy to `downloads\`. `nuitka_build/` is gitignored.

## Gotchas
- CLI is only `-c`, `-f`, `info`; anything else drops into the REPL. `main()` is src/jvav.py:991. Docs referencing `[init|build|run|verify]` commands are fictional — don't resurrect them.
- Release facts live in `release.json`; run `python src/sync_release_info.py --write` to update marked blocks and `--check` to verify. Rebuilding `jvav.exe` or `jvavpkg.exe` changes its SHA256; update `release.json` and sync the docs.
- Test counts are currently 11 interpreter + 19 package-manager + 4 enevj + 4 installer + 4 GitHub Actions + 6 stdlib (48 total). Update these numbers in `release.json` when adding tests.
- Package-manager `jvavpkg.json` dependency keys are `owner/repo`; short names only resolve after first install writes them to local `registry.json`.
- `jvav.spec` bundles `assets/logo.ico` and lists `hiddenimports`; update both if imports are added. `jvavpkg.spec` builds the standalone package manager.
- The interpreter auto-discovers jvavpkg-installed `library`/`plugin` packages (from `~/.jvav/packages` and `./.jvav/packages`) as loadable plugins — `plugin load <name>` injects their `src/*.jvav` functions into `env` and recursively loads local package dependencies. Missing dependencies and cycles fail the load. Program-type packages are not loaded as plugins.
- `.jvav` sandbox blocks attribute access in exec mode — package/library source must not use `.method()` calls (e.g. no `dict.setdefault`), use reversed helpers instead.
- `src/jvav.py` rewraps stdout/stderr to UTF-8 on Windows at import (~line 31); `src/report.py`, `src/verify_production_status.py`, `examples/PROJECT_SUMMARY.py`, and `src/jvavpkg.py` do the same. Other `.py` files contain Chinese text that may render as mojibake in this shell — don't "fix" or re-encode them.




