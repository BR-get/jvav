# JVAV 更新 / 发布指南

本文档描述修改解释器或发布新版（version bump）时必须执行的完整流程。发布事实的单一来源是 `release.json`，标记的文档块由 `src/sync_release_info.py` 同步；遗漏某处时可用 `--check` 检出。

<!-- release-block:latest -->
<!-- release:start -->
> 当前版本：JVAV 27.7 · 发布日期 2026-12-14 · 发布资产位于 GitHub Releases `v27.7`
<!-- release:end -->
<!-- release:end -->

## 1. 修改解释器代码

唯一在运行的源码是 `src/jvav.py`（JVAV 27.7）。`src/JvavDK25.py`、`src/JvavDK26.py` 是遗留版本，**不要改动**。

关键代码位置：
- 倒序内置函数表：`SafeEvaluator._install_reversed_helpers()`（新增函数在这里加）
- 倒序关键字映射：模块级 `_KW_MAP`（`src/jvav.py:64`），当前支持 `esle/elihw/rof/yrt/tpecxe/fi/ni/ton/nruter`（对应 `else/while/for/except/if/in/not/return`）
- CLI 入口：`main()`（`src/jvav.py:991`），仅支持 `-c`、`-f`、`info`；其余输入进入 REPL

若新增了 `import`，必须同步更新 `jvav.spec` 的 `hiddenimports` 列表（PyInstaller 依赖它），并确认 `assets/logo.ico` 仍在 `datas` 中。

## 2. 修改后必须通过的验证

```powershell
# 在仓库根目录执行：
python tests/test_repl_function.py                          # 单元测试（无 pytest，assert 自测）
python tests/test_jvavpkg.py                                # 包管理器测试
python src/jvav.py -c "tnirp('hi')"                     # 单行命令
python src/jvav.py info                                 # 自检
python src/sync_release_info.py --verify                    # 核对产物哈希与体积
# 逐个运行所有示例，全部必须退出码 0：
Get-ChildItem examples -Filter *.jvav | % { python src/jvav.py -f $_.FullName }
```

注意：示例和测试文件使用倒序内置函数（`tnirp/nel/egnar/rts/tcid`）和倒序关键字（`fi/esle/rof/elihw/yrt/tpecxe/ni/ton`），不要改成 Python 原名。

## 3. 构建与哈希

```powershell
python -m PyInstaller jvav.spec --clean --noconfirm
Copy-Item dist\jvav.exe downloads\jvav.exe -Force
(Get-FileHash downloads\jvav.exe -Algorithm SHA256).Hash
```

`build/` 和 `dist/` 已 gitignore，**不要提交**；只提交 `downloads/jvav.exe`。

<!-- release-block:hashes -->
<!-- release:start -->
- `jvav.exe` → `448EF6FFAAFCE13B54F0B8E338A5FBCB5664B88BDBD2B1CDE5EC63ED30AB8EA8`
- `jvavpkg.exe` → `DD199E313E4E97878D66FBF826B49FA347ACE9CECDD2932A48B91128F0F4CCC2`
- `jvav-pyinstaller.exe` → `E295EABCF150184ED1F2C4008E389FA9DD65A5F86F8662E3D44236E6AB83F8DA`
<!-- release:end -->

## 4. 发布信息来源与同步范围

发布事实只写入 `release.json`。`src/report.py`、`src/verify_production_status.py` 与带 `<!-- release:start -->` / `<!-- release:end -->` 标记的文档块从这里读取。

代码或产物变化时仍需人工检查：

| 文件 | 需要改的内容 |
|---|---|
| `src/jvav.py` | 代码逻辑、倒序函数/关键字表 |
| `jvav.spec` | 新增 import 时更新 `hiddenimports` |
| `release.json` | 版本号、发布日期、测试数、产物 SHA256 与体积 |
| `changelog.html` | 新增版本条目（旧条目保留） |
| `downloads/*.exe` | 新构建的二进制 |
| 标记的 HTML/Markdown 块 | 运行 `python src/sync_release_info.py --write` 后由脚本更新 |

## 5. 已解决的历史不一致

早期发布中同步过测试数、发布日期、文件大小、JVAV26 根下载与归档副本的哈希、插件数与 GBK 控制台编码。现在这些事实统一由 `release.json` 管理，历史数值不再散布在发布清单中。

## 6. 完整发布流程（checklist）

1. 在 `src/jvav.py` 完成代码修改
2. 跑第 2 节全部验证（测试 + 全部示例）
3. 在 `changelog.html` 顶部新增版本条目
4. 按第 3 节重新构建 exe 并计算新 SHA256
5. 更新 `release.json` 中的版本号、日期、测试数、SHA256 与体积
6. 运行 `python src/sync_release_info.py --write` 同步标记的文档块
7. 运行 `python src/sync_release_info.py --check`、`python src/verify_production_status.py` 与 `python src/report.py` 核对输出
8. 提交变更（只提交源码、spec、文档与 `downloads/*.exe`，不提交 `build/`、`dist/`）




