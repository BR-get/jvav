# JVAV — 脑波原生开发平台（Real Project）

一个纯三剑客（HTML/CSS/JS）构成的现代站点，用于发布 JVAV 真实项目的下载、版本与文档信息。页面以居中横幅、充足留白和清爽排版呈现，重点强调可验证的发布链路。

> **JVAV 27 现已定位为「Turing 完备脑波编程语言」**：所有 `.jvav` 脚本由运行时解释执行，提供 160+ 倒序函数库、完整控制流、递归函数支持。JVAV 27.6 完全支持 REPL 函数作用域与递归算法。

<!-- release-block:install_wizard -->
<!-- release:start -->
Windows 一键安装：`irm https://jvav-with-u.top/install.ps1 | iex`。标准库主入口：`plugin load <domain>`。发布标签：`v27.7`。
<!-- release:end -->

## 快速开始
1) Windows 一键安装：`irm https://jvav-with-u.top/install.ps1 | iex`
2) 查看 `versions.html`、`changelog.html`、`about.html`、`help.html` 获取版本、更新、理念与上手信息。
3) 参考 `examples/` 目录下的示例程序快速上手。

## 结构
- `index.html` 主页
- `downloads/` 下载页与一键安装向导（`jvav.exe` / `jvavpkg.exe`）
- `versions.html` 版本中心（JVAV25/JVAV26/JVAV 27）
- `changelog.html` 更新日志（v1-v6 历史）
- `about.html` 项目简介
- `help.html` 快速上手
- `assets/` 样式与 Logo
- `examples/` 示例程序库
- `src/` 解释器源码
- `tests/` 测试文件

<!-- release-block:release -->
<!-- release:start -->
## 发布校验
- 当前发行：JVAV 27 27.7
- 状态：✅ Production Ready · Turing 完备脑波编程语言
- 解释器 SHA256：`448EF6FFAAFCE13B54F0B8E338A5FBCB5664B88BDBD2B1CDE5EC63ED30AB8EA8`
- 包管理器 SHA256：`DD199E313E4E97878D66FBF826B49FA347ACE9CECDD2932A48B91128F0F4CCC2`
- 测试：11/11 解释器、19/19 包管理器、48/48 总计
- 下载：https://github.com/BR-get/jvav/releases/tag/v27.7
<!-- release:end -->

## 包管理器
`jvavpkg.exe`（`src/jvavpkg.py`）—— 基于 GitHub 仓库文件的 JVAV 包管理器。

- 一包一仓库，Git tag = 版本；仓库文件直存，>100MB 资产走 `jvavpkg.links` 外链（强制 SHA256）
- 命令：`info` / `install` / `uninstall` / `list` / `update`
- 支持依赖解析、版本约束、循环与冲突检测；安装到全局 `~/.jvav/packages/` 或项目 `.jvav/packages/`
<!-- release-block:package_manager -->
<!-- release:start -->
- 发布资产：https://github.com/BR-get/jvav/releases/download/v27.7/（GitHub Releases），仓库不保存 exe
<!-- release:end -->



