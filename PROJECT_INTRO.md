# JVAV 项目介绍

JVAV 是一个由 Python 实现的脑波原生编程语言项目。当前解释器是 `src/JvavDK27.py`，配套静态发布站点、`jvavpkg` 包管理器、示例程序和自测脚本喵。

## 设计

- 语言把 Python 内置函数反写：`tnirp` 对应 `print`、`nel` 对应 `len`、`egnar` 对应 `range`、`mus` 对应 `sum`。
- 关键字同样反写：`fi`、`esle`、`rof`、`elihw`、`yrt`、`tpecxe`、`ni`、`ton`、`nruter`。
- 所有 `.jvav` 代码在 `SafeEvaluator` 沙箱中执行，属性访问受到限制。
- 插件可以从内置插件和 jvavpkg 安装的 library/plugin 包中加载。

## 运行

```powershell
python src/JvavDK27.py -c "tnirp('hi')"
python src/JvavDK27.py -f examples/comprehensive_test.jvav
python src/JvavDK27.py info
```

包管理器命令：

```powershell
python src/jvavpkg.py info BR-get/two_sum
python src/jvavpkg.py install BR-get/two_sum
python src/jvavpkg.py list
```

## 发布信息

<!-- release-block:release -->
<!-- release:start -->
- 发行：JVAV DK 27 v6
- SHA256：`1D29F00D214C8A744623BCDAA83DE1FB4997601EA351427F597095E81EFDCAFD`
- 下载：https://github.com/BR-get/jvav/releases/tag/v6
<!-- release:end -->

发布事实的唯一来源是 `release.json`。修改版本、日期、测试数或产物哈希后，运行 `python src/sync_release_info.py --write`，再用 `--check` 校验喵。
