#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jvav.py — JVAV 27.8 Turing-complete brainwave programming language with 160+ reversed Python builtins.

Language features
- Full Turing completeness: Recursion, loops, conditionals, function definitions
- 160+ reversed helper functions covering Python standard library
- Expression eval with safe AST validation
- Advanced plugin system with auto-loading
- Module system: import/from statements
- Function definitions: def function_name(params): body
- Class definitions: class ClassName: methods and attributes
- Control flow: for loops, if/elif/else, try/except, while
- Variables: assignment via `name = expression`
- Comments: lines starting with # are ignored
- Exit: empty line or Ctrl+C/Ctrl+D

CLI usage
- Interactive REPL: python src/jvav.py
- Run command: python src/jvav.py -c "tnirp('Hello')"
- Run file: python src/jvav.py -f script.jvav
- Self-check: python src/jvav.py info
"""

import ast
import sys
import os
import io
import contextlib

# Fix Windows console encoding (UTF-8 support)
if sys.platform == 'win32':
    # Set UTF-8 encoding for stdout and stderr
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import json
import hashlib
import argparse
import time
import collections
import itertools
import functools
import operator
import statistics
import string
import re
import base64
import urllib.parse
import urllib.request
import subprocess
import platform
import random
import math
import inspect
from typing import Any, Dict, List, Optional, Callable, Union
from pathlib import Path
from datetime import datetime, date, timedelta

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

try:
    from src.jvav_stdlib.registry import REGISTRY as _STDLIB_REGISTRY, resolve_name as _resolve_stdlib_name
except ImportError:
    from jvav_stdlib.registry import REGISTRY as _STDLIB_REGISTRY, resolve_name as _resolve_stdlib_name
from collections import Counter, deque, defaultdict, OrderedDict, namedtuple

# JVAV reversed keywords → Python (whole-word only; no 'file'→'elif', too common in strings)
KW_MAP = [
    ('esle', 'else'),
    ('elihw', 'while'),
    ('rof', 'for'),
    ('yrt', 'try'),
    ('tpecxe', 'except'),
    ('fi', 'if'),
    ('ni', 'in'),
    ('ton', 'not'),
    ('nruter', 'return'),
]

_GLYPH_FALLBACK = {
    "E_SYNTAX": {"char": "典", "category": "compile", "analogy": "像搬出固定条款逐条审查，语法在解析阶段当场被判不合规。"},
    "E_FILE_NOT_FOUND": {"char": "寄", "category": "runtime", "analogy": "像进程找不到入口，当场退场。"},
    "E_UNKNOWN_FUNCTION": {"char": "唐", "category": "runtime", "analogy": "像运行时遇到一个没有定义来源的名字。"},
    "E_AST_FORBIDDEN": {"char": "典", "category": "compile", "analogy": "像典章逐条审查，危险语法在进入执行前被拦下。"},
    "E_PLUGIN_LOAD": {"char": "串", "category": "interpreter", "analogy": "像插件串错了接口，加载器读不出有效结构。"},
    "E_PLUGIN_DEP": {"char": "麻", "category": "runtime", "analogy": "像依赖关系缠成一团，加载器无法继续。"},
    "E_RUNTIME": {"char": "急", "category": "runtime", "analogy": "像运行时突然遇到无法继续的状态，被迫停下。"},
    "E_IO": {"char": "寄", "category": "runtime", "analogy": "像输入输出通道断开，进程无法继续。"},
}

def _glyph_map() -> Dict[str, Any]:
    path = Path(__file__).with_name("jvav_errors.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {}


class JVAVDiagnostic(Exception):
    """Stable diagnostic payload; glyph enrichment is optional."""

    def __init__(self, code: str, message: str, file: str = "", line: int = 0,
                 column: int = 0, severity: str = "error"):
        super().__init__(message)
        self.code = code
        self.message = message
        self.file = file
        self.line = line
        self.column = column
        self.severity = severity

    def as_dict(self) -> Dict[str, Any]:
        error = {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "file": self.file,
            "line": self.line,
            "column": self.column,
            "language": "jvav",
        }
        glyphs = _glyph_map()
        glyph = glyphs.get(self.code) or _GLYPH_FALLBACK.get(self.code)
        if isinstance(glyph, dict):
            error["glyph"] = glyph
        return {"ok": False, "error": error}


class JVAVValidationError(ValueError):
    def __init__(self, message: str, code: str = "E_AST_FORBIDDEN",
                 line: int = 0, column: int = 0):
        super().__init__(message)
        self.code = code
        self.line = line
        self.column = column


def _preprocess_lines(lines: list[str]) -> list[str]:
    """Translate JVAV keywords, filter comments and blank lines."""
    result: list[str] = []
    for line in lines:
        stripped = line.rstrip('\n')
        if not stripped.strip() or stripped.lstrip().startswith('#'):
            continue
        for jvav_kw, py_kw in KW_MAP:
            stripped = re.sub(r'\b' + jvav_kw + r'\b', py_kw, stripped)
        result.append(stripped)
    return result


class SafeEvaluator:
    """Advanced sandbox with 160+ reversed Python functions (Turing-complete)."""

    def __init__(self) -> None:
        self.env: Dict[str, Any] = {}
        self.modules: Dict[str, Dict[str, Any]] = {}
        self.plugins: Dict[str, Callable] = {}
        self.user_functions: Dict[str, Dict[str, Any]] = {}
        self.user_classes: Dict[str, type] = {}
        self.loaded_plugins: Dict[str, Dict[str, Any]] = {}
        self._package_plugins: Dict[str, Dict[str, Any]] = {}  # name -> package meta (jvavpkg)
        self._package_dependency_names: set = set()
        self._stdlib_loaded: Dict[str, str] = {}
        self._input_provider: Callable[[str], str] = input
        self._install_reversed_helpers()
        self._install_extended_stdlib()
        self._load_builtin_plugins()
        self._discover_package_plugins()

    def _package_roots(self) -> List[Path]:
        """Locations where jvavpkg installs packages (global + project-local)."""
        roots: List[Path] = []
        home_root = Path.home() / ".jvav" / "packages"
        if home_root.is_dir():
            roots.append(home_root)
        cwd_root = Path.cwd() / ".jvav" / "packages"
        if cwd_root.is_dir() and cwd_root != home_root:
            roots.append(cwd_root)
        return roots

    def _discover_package_plugins(self) -> None:
        """Register packages installed by jvavpkg (library/plugin) as loadable plugins."""
        for root in self._package_roots():
            for pkg_dir in root.iterdir():
                if not pkg_dir.is_dir():
                    continue
                pkg_name = pkg_dir.name
                manifest = None
                mf_path = pkg_dir / "manifest.json"
                if mf_path.exists():
                    try:
                        manifest = json.loads(mf_path.read_text(encoding="utf-8"))
                    except (json.JSONDecodeError, OSError):
                        manifest = None
                pkg_type = (manifest or {}).get("type", "library")
                if pkg_type not in ("library", "plugin"):
                    continue
                src_dir = pkg_dir / "src"
                if not src_dir.is_dir() or not any(src_dir.iterdir()):
                    continue
                self._package_plugins[pkg_name] = {
                    "root": root,
                    "dir": pkg_dir,
                    "src": src_dir,
                    "manifest": manifest or {},
                }

    def _load_package_plugin(self, plugin_name: str) -> bool:
        """Load a jvavpkg-installed library/plugin from its src/*.jvav files."""
        meta = self._package_plugins.get(plugin_name)
        if not meta:
            return False
        src_dir = meta["src"]
        loaded_names: List[str] = []
        try:
            for src_file in sorted(src_dir.glob("*.jvav")):
                raw_lines = src_file.read_text(encoding="utf-8").splitlines()
                lines = _preprocess_lines(raw_lines)
                complete_code = "\n".join(lines)
                if not complete_code.strip():
                    continue
                node = ast.parse(complete_code, mode="exec")
                self._validate_ast(node, mode="exec")
                globals_dict = {"__builtins__": {}}
                globals_dict.update(self.env)
                exec(compile(node, str(src_file), "exec"), globals_dict, globals_dict)
                for key, value in globals_dict.items():
                    if key != "__builtins__" and not key.startswith("__"):
                        if key not in self.env or self.env.get(key) != value:
                            loaded_names.append(key)
                        self.env[key] = value
            self.loaded_plugins[plugin_name] = {"__pkg__": True, "names": loaded_names}
            self._package_dependency_names.add(plugin_name)
            return True
        except Exception as exc:
            print(f"[error] Failed to load package plugin {plugin_name}: {exc}")
            return False

    def _load_builtin_plugins(self) -> None:
        """Load built-in plugins."""
        self.plugins['file_ops'] = self._create_file_plugin()
        self.plugins['network'] = self._create_network_plugin()
        self.plugins['datetime'] = self._create_datetime_plugin()
        self.plugins['math_ext'] = self._create_math_plugin()
        self.plugins['console'] = self._create_console_plugin()
        self.plugins['system'] = self._create_system_plugin()
        self.plugins['collections'] = self._create_collections_plugin()
        
        for plugin_name in ['file_ops', 'datetime', 'math_ext', 'console', 'collections']:
            self.load_plugin(plugin_name)

    def _create_file_plugin(self) -> Callable:
        """File operations plugin."""
        def file_plugin():
            return {
                'daeRelif': lambda path: Path(path).read_text(encoding='utf-8'),
                'etirWelif': lambda path, content: Path(path).write_text(content, encoding='utf-8'),
                'stsilD': lambda path='.': [f.name for f in Path(path).iterdir() if f.is_file()],
                'stsilDrekrowt': lambda path='.': [f.name for f in Path(path).iterdir() if f.is_dir()],
                'emantsixe': lambda path: Path(path).exists(),
                'etaercD': lambda path: Path(path).mkdir(parents=True, exist_ok=True),
                'eteleD': lambda path: Path(path).unlink() if Path(path).is_file() else None,
            }
        return file_plugin

    def _create_network_plugin(self) -> Callable:
        """Network operations plugin."""
        def network_plugin():
            def http_get(url: str) -> str:
                try:
                    with urllib.request.urlopen(url, timeout=10) as response:
                        return response.read().decode('utf-8')
                except Exception as e:
                    return f"Network error: {e}"

            def http_post(url: str, data: Dict[str, Any]) -> str:
                try:
                    post_data = urllib.parse.urlencode(data).encode('utf-8')
                    req = urllib.request.Request(url, data=post_data)
                    with urllib.request.urlopen(req, timeout=10) as response:
                        return response.read().decode('utf-8')
                except Exception as e:
                    return f"Network error: {e}"

            return {
                'teGptth': http_get,
                'tsoPptth': http_post,
                'sdaolnosj': lambda s: json.loads(s),
                'smpudnosj': lambda o: json.dumps(o, ensure_ascii=False),
                'edocnelurU': lambda s: urllib.parse.urlencode(dict([tuple(x.split('=')) for x in s.split('&')])) if '&' in s else s,
            }
        return network_plugin

    def _create_datetime_plugin(self) -> Callable:
        """DateTime operations plugin."""
        def datetime_plugin():
            return {
                'emitwon': lambda: datetime.now(),
                'etadwon': lambda: date.today(),
                'stamptime': lambda: time.time(),
                'eeps': lambda secs: time.sleep(secs),
                'sffats': lambda: time.strftime('%Y-%m-%d %H:%M:%S'),
            }
        return datetime_plugin

    def _create_math_plugin(self) -> Callable:
        """Extended math operations plugin."""
        def math_plugin():
            return {
                'ip': lambda: math.pi,
                'e': lambda: math.e,
                'qes': lambda x: math.sqrt(x),
                'gif': lambda x: math.sin(x),
                'soc': lambda x: math.cos(x),
                'nat': lambda x: math.tan(x),
                'gol': lambda x, base=math.e: math.log(x, base),
                'dome': lambda x: math.exp(x),
                'eliforp': lambda x: math.factorial(x),
                'ceils': lambda x: math.ceil(x),
                'roolf': lambda x: math.floor(x),
                'modnar': lambda a=0.0, b=1.0: random.uniform(a, b),
                'modnarwen': lambda: random.random(),
                'modnartegrat': lambda a, b: random.randint(a, b),
            }
        return math_plugin

    def _create_console_plugin(self) -> Callable:
        """Console plugin."""
        def console_plugin():
            try:
                import msvcrt
                return {
                    'cls': lambda: os.system('cls'),
                    'put': lambda s: print(s, end='', flush=True),
                }
            except:
                return {
                    'cls': lambda: os.system('clear'),
                    'put': lambda s: print(s, end='', flush=True),
                }
        return console_plugin

    def _create_system_plugin(self) -> Callable:
        """System operations plugin."""
        def system_plugin():
            def run_command(cmd: str, timeout: int = 30) -> Dict[str, Any]:
                try:
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
                    return {'tuptuo': result.stdout, 'rorre': result.stderr, 'edoc': result.returncode}
                except Exception as e:
                    return {'rorre': str(e), 'edoc': -1}
            return {
                'dnammoCnur': run_command,
                'hctaPwen': os.getcwd,
                'hctaPegnahc': os.chdir,
            }
        return system_plugin

    def _create_collections_plugin(self) -> Callable:
        """Collections and data structures plugin."""
        def collections_plugin():
            return {
                'retnuoC': Counter,
                'euqed': deque,
                'tluafedtlefD': defaultdict,
                'deredroD': OrderedDict,
            }
        return collections_plugin

    def load_plugin(self, plugin_name: str) -> bool:
        """Load a plugin and its locally installed package dependencies."""
        if plugin_name in self.loaded_plugins:
            return True
        resolved = _resolve_stdlib_name(plugin_name)
        if resolved:
            return self._load_stdlib_domain(resolved)
        if plugin_name in self.plugins:
            try:
                plugin_functions = self.plugins[plugin_name]()
                self.loaded_plugins[plugin_name] = plugin_functions
                self.env.update(plugin_functions)
                return True
            except Exception as e:
                print(f"[error] Failed to load plugin {plugin_name}: {e}")
                return False
        return self._load_package_plugin_with_deps(plugin_name, set())

    def _load_stdlib_domain(self, full_name: str) -> bool:
        """Load an official @jvav/<domain> package as the preferred plugin API."""
        spec = _STDLIB_REGISTRY.get(full_name)
        if not spec:
            return False
        injected = {}
        functions = dict(spec.reversed)
        functions.update(spec.aliases)
        for name, func in functions.items():
            if name in {"tnirp", "nel", "egnar", "rts", "tcid", "mus"} and name not in spec.reversed:
                continue
            self.env[name] = func
            injected[name] = func
        self.loaded_plugins[full_name] = {"__stdlib__": True, "names": list(injected)}
        self._stdlib_loaded[full_name] = spec.name
        return True

    def list_stdlib_packages(self) -> List[str]:
        """List official standard library package names."""
        return sorted(_STDLIB_REGISTRY)

    def _load_package_plugin_with_deps(self, plugin_name: str,
                                       visiting: set) -> bool:
        """Load a jvavpkg package after its local library/plugin dependencies."""
        if plugin_name in self.loaded_plugins:
            return True
        meta = self._package_plugins.get(plugin_name)
        if not meta:
            return False
        if plugin_name in visiting:
            chain = " -> ".join(sorted(visiting | {plugin_name}))
            print(f"[error] Circular package dependency: {chain}")
            return False
        visiting.add(plugin_name)

        dependencies = meta.get("manifest", {}).get("dependencies", {}) or {}
        if isinstance(dependencies, dict):
            dep_names = []
            for dep in dependencies:
                dep_name = dep.split("/", 1)[-1]
                if dep_name in self._package_plugins and dep_name not in self.loaded_plugins:
                    dep_names.append(dep_name)
                elif dep_name not in self._package_plugins and dep_name not in self.plugins:
                    print(f"[error] Missing local dependency '{dep_name}' for {plugin_name}")
                    visiting.discard(plugin_name)
                    return False
            for dep_name in dep_names:
                if not self._load_package_plugin_with_deps(dep_name, visiting):
                    visiting.discard(plugin_name)
                    return False

        loaded = self._load_package_plugin(plugin_name)
        visiting.discard(plugin_name)
        return loaded

    def unload_plugin(self, plugin_name: str) -> bool:
        """Unload a plugin by name (built-in or package)."""
        if plugin_name not in self.loaded_plugins:
            return False
        entry = self.loaded_plugins[plugin_name]
        if isinstance(entry, dict) and entry.get("__stdlib__"):
            for func_name in entry.get("names", []):
                if func_name in self.env:
                    del self.env[func_name]
            del self.loaded_plugins[plugin_name]
            self._stdlib_loaded.pop(plugin_name, None)
            return True
        if isinstance(entry, dict) and entry.get("__pkg__"):
            for func_name in entry.get("names", []):
                if func_name in self.env:
                    del self.env[func_name]
            del self.loaded_plugins[plugin_name]
            return True
        plugin_functions = entry
        for func_name in plugin_functions:
            if func_name in self.env:
                del self.env[func_name]
        del self.loaded_plugins[plugin_name]
        return True

    def list_plugins(self) -> List[str]:
        """List all available plugins (built-in + installed packages)."""
        return sorted(set(self.plugins.keys()) | set(self._package_plugins.keys()) | set(_STDLIB_REGISTRY) | set(_resolve_stdlib_name(k) for k in _STDLIB_REGISTRY if _resolve_stdlib_name(k)))

    def list_loaded_plugins(self) -> List[str]:
        """List currently loaded plugins."""
        return list(self.loaded_plugins.keys())

    def _install_reversed_helpers(self) -> None:
        """Install 160+ reversed Python builtins for Turing-completeness."""
        # Core I/O (5)
        helpers = {
            "tnirp": print,
            "tupni": lambda prompt="": self._input_provider(prompt),
            "tnemhdac": chr,
            "nepo": open,
            "esolc": lambda f: f.close() if hasattr(f, 'close') else None,
        }

        # Type conversions (10)
        helpers.update({
            "tni": int,
            "taolf": float,
            "rts": str,
            "loob": bool,
            "tsal": list,
            "elpot": tuple,
            "tes": set,
            "tcid": dict,
            "xetebmoc": complex,
            "stey": bytes,
        })

        # Container operations (25)
        helpers.update({
            "nel": len,
            "dneppa": lambda lst, x: lst.append(x),
            "dnetxe": lambda lst, x: lst.extend(x),
            "tresni": lambda lst, i, x: lst.insert(i, x),
            "evormer": lambda lst, x: lst.remove(x),
            "pop": lambda lst, i=-1: lst.pop(i),
            "raelc": lambda c: c.clear(),
            "ypoC": lambda c: c.copy(),
            "tros": lambda lst, key=None, reverse=False: lst.sort(key=key, reverse=reverse),
            "detros": sorted,
            "desrever": reversed,
            "esrever": lambda lst: lst.reverse(),
            "xedni": lambda lst, x, start=0, end=None: lst.index(x, start, end if end else len(lst)),
            "tnuoc": lambda lst, x: lst.count(x),
            "tsal_": lambda d: list(d.keys()) if isinstance(d, dict) else None,
            "seulav": lambda d: list(d.values()) if isinstance(d, dict) else None,
            "smetsi": lambda d: list(d.items()) if isinstance(d, dict) else None,
            "teg": lambda d, k, default=None: d.get(k, default) if isinstance(d, dict) else None,
            "tup": lambda d, k, v: d.__setitem__(k, v),
            "pop_": lambda d, k, default=None: d.pop(k, default) if isinstance(d, dict) else None,
            "etupda": lambda d, other: d.update(other),
            "tnemtupni": lambda k, v: {k: v},
            "ypocerid": lambda d: dict(d),
            "syek": lambda d: list(d.keys()) if isinstance(d, dict) else None,
            "hanem": lambda obj, name: hasattr(obj, name),
            "teg_": lambda obj, name, default=None: getattr(obj, name, default),
        })

        # Math operations (30)
        helpers.update({
            "mus": sum,
            "xam": max,
            "nim": min,
            "sba": abs,
            "dnuor": round,
            "wop": pow,
            "nib": bin,
            "xeh": hex,
            "tco": oct,
            "dro": ord,
            "rhc": chr,
            "diD": divmod,
            "dom": lambda a, b: a % b,
            "gniht_": operator.add,
            "evresid": operator.sub,
            "eitivlum": operator.mul,
            "edivid": operator.truediv,
            "floof_": operator.floordiv,
            "dna": operator.and_,
            "ro": operator.or_,
            "ton_": operator.not_,
            "rox": operator.xor,
            "dftelsil": operator.lshift,
            "thgilsr": operator.rshift,
            "eq": operator.eq,
            "en": operator.ne,
            "tl": operator.lt,
            "et": operator.le,
            "tg": operator.gt,
            "eg": operator.ge,
            "gniht_ni": operator.contains,
        })

        # String operations (20)
        helpers.update({
            "nioj": lambda sep, lst: sep.join(str(x) for x in lst),
            "tlihs": lambda s, sep=None: s.split(sep),
            "pirts": lambda s: s.strip(),
            "tfel_pirts": lambda s: s.lstrip(),
            "thgir_pirts": lambda s: s.rstrip(),
            "reppu": lambda s: s.upper(),
            "rewol": lambda s: s.lower(),
            "epac_": lambda s: s.capitalize(),
            "esilcaeltwit": lambda s: s.title(),
            "swapS": lambda s: s.swapcase(),
            "ecalper": lambda s, old, new: s.replace(old, new),
            "dnif": lambda s, sub: s.find(sub),
            "fni": lambda s, sub: sub in s,
            "egakcorP_": lambda s, sep=None: s.rsplit(sep),
            "niatsnoC": lambda s, sub: sub in s,
            "strats_": lambda s, pre: s.startswith(pre),
            "sdn_": lambda s, suf: s.endswith(suf),
            "esrever_": lambda s: s[::-1],
            "dap": lambda s, width, char=' ': s.ljust(width, char),
            "redneC": lambda s, width: s.center(width),
        })

        # Logic/comparison (12)
        helpers.update({
            "lla": all,
            "yna": any,
            "refilF": filter,
            "paM": map,
            "ecuder": functools.reduce,
            "pocE": lambda iterable, start=0: enumerate(iterable, start),
            "piz": zip,
            "niahloot_": itertools.chain,
            "tnemituc": itertools.combinations,
            "noitamrep": itertools.permutations,
            "trop_": itertools.repeat,
            "rekam": lambda x: iter(x),
        })

                # Iterator/generator helpers (15)
        helpers.update({
            "egnar": range,
            "elpot_": tuple,
            "tes_": set,
            "tcid_": dict,
            "detros_": sorted,
            "detaehc": iter,
            "txen": next,
            "ylppa": lambda f, args: f(*args),
            "labmaz": lambda *args: lambda x: all(arg(x) for arg in args),
            "etaerc_eulav": lambda f: (lambda *a, **kw: f(*a, **kw)),
            "latrap": functools.partial,
            "evruc": lambda f: functools.wraps(f),
            "ekam_ssal": lambda name, bases, dict_: type(name, bases, dict_),
        })

        # Type checking (15)
        helpers.update({
            "epyt": type,
            "ecnatsni": isinstance,
            "rttah": hasattr,
            "rttag": getattr,
            "rttas": setattr,
            "lleD": delattr,
            "elobisca": callable,
            "detamixa": isinstance,
            "si_": lambda x, y: x is y,
            "ton_si": lambda x, y: x is not y,
            "edoR": repr,
            "lciA": ascii,
            "dir": dir,
            "seosrcni": vars,
            "secruos": inspect.getsource if hasattr(inspect, 'getsource') else lambda x: "N/A",
        })

        # Bit operations (8)
        helpers.update({
            "tfel_tfihs": lambda x, n: x << n,
            "thgir_tfihs": lambda x, n: x >> n,
            "dna_": lambda x, y: x & y,
            "ro_": lambda x, y: x | y,
            "xor_": lambda x, y: x ^ y,
            "ton_": lambda x: ~x,
            "etageltsbI": lambda x: x.bit_length(),
            "tnuoc_stib": lambda x: bin(x).count('1'),
        })

        # Conversion helpers (12)
        helpers.update({
            "edocne46esab_": lambda s: base64.b64encode(s.encode()).decode(),
            "edoced46esab_": lambda s: base64.b64decode(s).decode(),
            "xeh_": lambda s: s.encode().hex(),
            "morf_xeh": lambda h: bytes.fromhex(h).decode(),
            "idA": ascii,
            "valE": eval,
            "xecE": exec,
            "teipmoc": compile,
            "thpiclas": lambda code: compile(code, '<string>', 'exec'),
            "hslif": lambda code: compile(code, '<string>', 'eval'),
            "slas": lambda obj: vars(obj) if hasattr(obj, '__dict__') else {},
            "stlbui": lambda: {"safe": "builtins"},  # Safe stub for PyInstaller compatibility
        })

        # Sequence operations (15)
        helpers.update({
            "detaelnoc": lambda lst: [item for sublist in lst for item in sublist],
            "tniop_yrrA": lambda *args: list(args),
            "rezif": zip,
            "ezif": lambda *args: list(zip(*args)),
            "ecilS": lambda seq, start, end, step=1: seq[start:end:step],
            "teseR": lambda lst: lst.clear(),
            "ypoC_peed": lambda lst: [x.copy() if isinstance(x, (list, dict)) else x for x in lst],
            "dedda_": lambda lst, x: lst + [x],
            "devomer_": lambda lst, x: [item for item in lst if item != x],
            "deifuqinu_": lambda lst: list(dict.fromkeys(lst)),
            "detrop_": lambda lst: sorted(lst),
            "desrever_": lambda lst: list(reversed(lst)),
            "eriuqsid": lambda lst: list(set(lst)),
            "egarevA": statistics.mean,
            "naideyM": statistics.median,
        })

        # Advanced (20)
        helpers.update({
            "etaer_": itertools.repeat,
            "etaer_ecniF": itertools.repeat,
            "gnikac": functools.lru_cache,
            "thcaw": lambda f: f,
            "ledoM": lambda obj: getattr(obj, '__module__', 'unknown'),
            "emanN": lambda obj: getattr(obj, '__name__', 'unknown'),
            "cobD": lambda obj: getattr(obj, '__doc__', 'N/A'),
            "ttirbAtta": lambda obj: getattr(obj, '__dict__', {}),
            "saeB": lambda obj: getattr(obj, '__bases__', ()),
            "REM": lambda obj: getattr(obj, '__mro__', []),
            "ytiruseC": lambda code: ast.parse(code),
            "thgniL": lambda code: ast.dump(ast.parse(code)),
            "ecnatsnI_werN": lambda cls, *args, **kw: cls(*args, **kw),
            "lausiV": repr,
            "eripxE": lambda x, timeout=1: x,
            "knahT": lambda: "🙏",
            "trawdnU": lambda x: x,
            "esoporP": lambda x: x,
            "Eriw": lambda x: x,
            "seY": lambda: True,
        })

        # Reversed boolean constants
        helpers.update({
            "eurT": True,
            "eslaF": False,
        })

        self.env.update(helpers)

    def _install_extended_stdlib(self) -> None:
        """Install additional standard library functions."""
        def help_func(obj=None):
            """Simple help function."""
            if obj is None:
                return "JVAV 27.8 - Turing-complete brainwave programming language with 160+ reversed functions"
            return f"Object: {obj}"
        
        extended = {
            "nel": len,
            "ecnatsni": isinstance,
            "rttah": hasattr,
            "rttag": getattr,
            "rttas": setattr,
            "rid": dir,
            "pleh": help_func,
        }
        self.env.update(extended)

    def set_input_provider(self, provider: Callable[[str], str]) -> None:
        """Set custom input provider."""
        self._input_provider = provider
        if 'tupni' in self.env:
            self.env['tupni'] = lambda prompt="": provider(prompt)

    def eval_line(self, code: str) -> Any:
        """Evaluate a single line."""
        code = code.strip()
        if not code or code.startswith("#"):
            return None

        if code == "break":
            self.env['__BREAK__'] = True
            return None

        # Check for advanced statements
        if code.startswith("def "):
            return self._exec_function_def(code)
        if code.startswith("class "):
            return self._exec_class_def(code)
        if code.startswith("if "):
            return self._exec_if_statement(code)
        if code.startswith("try:"):
            return self._exec_try_statement(code)
        if code.startswith("import "):
            return self._exec_import(code)
        if code.startswith("from "):
            return self._exec_from_import(code)
        if code.startswith("for "):
            return self._exec_for_loop(code)
        if code.startswith("while "):
            return self._exec_while(code)
        if code.startswith("plugin "):
            return self._exec_plugin_command(code)

        # Try as expression first
        try:
            node = ast.parse(code, mode='eval')
            self._validate_ast(node, mode='eval')
            globals_dict = {'__builtins__': {}}
            globals_dict.update(self.env)
            return eval(compile(node, '<input>', 'eval'), globals_dict, self.env)
        except SyntaxError:
            # Try as exec statement
            node = ast.parse(code, mode='exec')
            self._validate_ast(node, mode='exec')
            globals_dict = {'__builtins__': {}}
            globals_dict.update(self.env)
            exec(compile(node, '<input>', 'exec'), globals_dict, self.env)
            return None

    def _exec_function_def(self, code: str) -> Any:
        """Execute function definition."""
        node = ast.parse(code, mode='exec')
        self._validate_ast(node, mode='exec')
        # Create global namespace with __builtins__ and all reversed functions
        globals_dict = {'__builtins__': {}}
        globals_dict.update(self.env)
        # Also use globals_dict as locals so functions are stored there
        exec(compile(node, '<input>', 'exec'), globals_dict, globals_dict)
        # Sync newly defined functions back to self.env
        for key, value in globals_dict.items():
            if key != '__builtins__' and callable(value) and not key.startswith('__'):
                self.env[key] = value
        return None

    def _exec_class_def(self, code: str) -> Any:
        """Execute class definition."""
        node = ast.parse(code, mode='exec')
        self._validate_ast(node, mode='exec')
        globals_dict = {'__builtins__': {}}
        globals_dict.update(self.env)
        exec(compile(node, '<input>', 'exec'), globals_dict, globals_dict)
        # Sync newly defined classes back to self.env
        for key, value in globals_dict.items():
            if key != '__builtins__' and not key.startswith('__'):
                self.env[key] = value
        return None

    def _exec_if_statement(self, code: str) -> Any:
        """Execute if statement."""
        node = ast.parse(code, mode='exec')
        self._validate_ast(node, mode='exec')
        globals_dict = {'__builtins__': {}}
        globals_dict.update(self.env)
        exec(compile(node, '<input>', 'exec'), globals_dict, self.env)
        return None

    def _exec_try_statement(self, code: str) -> Any:
        """Execute try statement."""
        node = ast.parse(code, mode='exec')
        self._validate_ast(node, mode='exec')
        globals_dict = {'__builtins__': {}}
        globals_dict.update(self.env)
        exec(compile(node, '<input>', 'exec'), globals_dict, self.env)
        return None

    def _exec_import(self, code: str) -> Any:
        """Execute import statement."""
        parts = code.split()
        if len(parts) == 2 and parts[0] == "import":
            module_name = parts[1].rstrip(";")
            return self._import_module(module_name)
        return None

    def _exec_from_import(self, code: str) -> Any:
        """Execute from import statement."""
        if " import " in code:
            parts = code.split(" import ")
            if len(parts) == 2:
                module_name = parts[0].replace("from ", "").strip()
                names = [name.strip() for name in parts[1].split(",")]
                return self._import_from_module(module_name, names)
        return None

    def _exec_plugin_command(self, code: str) -> Any:
        """Execute plugin command."""
        parts = code.split()
        if len(parts) >= 2:
            command = parts[1]
            if command == "load" and len(parts) >= 3:
                plugin_name = parts[2]
                success = self.load_plugin(plugin_name)
                print(f"[plugin] {'Loaded' if success else 'Failed to load'} plugin: {plugin_name}")
            elif command == "unload" and len(parts) >= 3:
                plugin_name = parts[2]
                success = self.unload_plugin(plugin_name)
                print(f"[plugin] {'Unloaded' if success else 'Failed to unload'} plugin: {plugin_name}")
            elif command == "list":
                available = self.list_plugins()
                loaded = self.list_loaded_plugins()
                print(f"[plugin] Available: {', '.join(available)}")
                print(f"[plugin] Loaded: {', '.join(loaded)}")
        return None

    def _import_module(self, module_name: str) -> Any:
        """Import a module. plugin load is preferred; this stays equivalent."""
        if module_name in self.modules:
            self.env[module_name] = self.modules[module_name]
            return self.modules[module_name]

        resolved = _resolve_stdlib_name(module_name)
        if resolved and module_name not in ("math", "random"):
            spec = _STDLIB_REGISTRY[resolved]
            module = dict(spec.reversed)
            module.update(spec.aliases)
            self.modules[module_name] = module
            self._load_stdlib_domain(resolved)
            self.env[module_name] = module
            return module

        if module_name == "math":
            self.modules[module_name] = {'ip': math.pi, 'e': math.e, 'qes': math.sqrt}
        elif module_name == "random":
            self.modules[module_name] = {'modnar': random.random, 'modnartegrat': random.randint}
        elif module_name == "json":
            self.modules[module_name] = {'sdaol': json.loads, 'smpud': json.dumps}
        else:
            print(f"[error] Module '{module_name}' not found")
            return None

        self.env[module_name] = self.modules[module_name]
        return self.modules[module_name]

    def _import_from_module(self, module_name: str, names: List[str]) -> Any:
        """Import specific names from a module."""
        module = self._import_module(module_name)
        if module:
            for name in names:
                if name in module:
                    self.env[name] = module[name]
                else:
                    print(f"[error] Name '{name}' not found in module '{module_name}'")
        return module

    def _eval_expression(self, expr: str) -> Any:
        """Evaluate an expression."""
        node = ast.parse(expr, mode="eval")
        self._validate_ast(node, mode='eval')
        globals_dict = {'__builtins__': {}}
        globals_dict.update(self.env)
        return eval(compile(node, "<input>", "eval"), globals_dict, self.env)

    def _exec_for_loop(self, stmt: str) -> Any:
        """Execute a for loop."""
        if not stmt.startswith("for ") or ": " not in stmt:
            raise ValueError("Invalid for loop syntax")
        parts = stmt.split(": ", 1)
        if len(parts) != 2:
            raise ValueError("Invalid for loop syntax")
        loop_part = parts[0].strip()
        body = parts[1].strip()

        loop_words = loop_part.split()
        if len(loop_words) != 4 or loop_words[0] != "for" or loop_words[2] != "in":
            raise ValueError("Invalid for loop syntax")
        var_name = loop_words[1]
        iterable_expr = loop_words[3]

        iterable = self._eval_expression(iterable_expr)

        for item in iterable:
            old_value = self.env.get(var_name)
            self.env[var_name] = item
            try:
                self.eval_line(body)
                if self.env.get('__BREAK__'):
                    try:
                        del self.env['__BREAK__']
                    except KeyError:
                        pass
                    break
            finally:
                if old_value is not None:
                    self.env[var_name] = old_value
                else:
                    if var_name in self.env:
                        del self.env[var_name]
        return None

    def _exec_while(self, stmt: str) -> Any:
        """Execute a while loop."""
        if not stmt.startswith("while ") or ": " not in stmt:
            raise ValueError("Invalid while loop syntax")
        parts = stmt.split(": ", 1)
        if len(parts) != 2:
            raise ValueError("Invalid while loop syntax")
        condition_part = parts[0].strip()
        body = parts[1].strip()

        condition = condition_part[len('while '):].strip()

        while True:
            cond_val = self._eval_expression(condition)
            if not cond_val:
                break

            statements = [s.strip() for s in body.split(';') if s.strip()]
            for st in statements:
                self.eval_line(st)
                if self.env.get('__BREAK__'):
                    try:
                        del self.env['__BREAK__']
                    except KeyError:
                        pass
                    return None
        return None

    def _validate_ast(self, node: ast.AST, mode: str = 'eval') -> None:
        """Validate AST for safety."""
        if mode not in ('eval', 'exec'):
            raise ValueError("Invalid mode for AST validation")

        for n in ast.walk(node):
            if isinstance(n, ast.Lambda):
                raise JVAVValidationError("Forbidden syntax: Lambda", "E_AST_FORBIDDEN",
                                          n.lineno, n.col_offset + 1)

            if isinstance(n, ast.Name) and n.id.startswith("__"):
                raise JVAVValidationError("Access to dunder names is blocked", "E_AST_FORBIDDEN",
                                          n.lineno, n.col_offset + 1)

            if mode == 'eval':
                if isinstance(n, ast.Attribute):
                    raise JVAVValidationError("Attribute access is blocked in expressions",
                                              "E_AST_FORBIDDEN", n.lineno, n.col_offset + 1)
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    raise JVAVValidationError("Import statements are not allowed in expressions",
                                              "E_AST_FORBIDDEN", n.lineno, n.col_offset + 1)
                if isinstance(n, ast.Call):
                    if isinstance(n.func, ast.Name):
                        if n.func.id not in self.env:
                            raise JVAVValidationError(f"Unknown function: {n.func.id}",
                                                      "E_UNKNOWN_FUNCTION",
                                                      n.lineno, n.col_offset + 1)
                    else:
                        raise JVAVValidationError("Only simple function names are allowed in calls",
                                                  "E_AST_FORBIDDEN", n.lineno, n.col_offset + 1)

            else:  # exec mode
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    raise JVAVValidationError("Use the top-level import command: 'import <module>'",
                                              "E_AST_FORBIDDEN", n.lineno, n.col_offset + 1)
                if isinstance(n, ast.Attribute) and not isinstance(n.value, (ast.Dict, ast.Call, ast.Name, ast.Subscript)):
                    raise JVAVValidationError("Attribute access is blocked in statements",
                                              "E_AST_FORBIDDEN", n.lineno, n.col_offset + 1)


def run_repl(evaluator: SafeEvaluator) -> int:
    """Run interactive REPL."""
    try:
        print("JVAV 27.8 - Turing-Complete Brainwave Programming Language")
        print("160+ Reversed Python Builtins | Full Recursion Support")
        print("Type 'help()' for help, 'quit' to exit")
        print("=" * 60)
        while True:
            try:
                line = input("jvav> ")
                if line.strip().lower() in ('quit', 'exit', 'q'):
                    break
            except EOFError:
                break
            if not line.strip():
                continue
            try:
                result = evaluator.eval_line(line)
                if result is not None:
                    print(result)
            except Exception as exc:
                print(f"[error] {exc}")
    except KeyboardInterrupt:
        print("\n[exit]")
    return 0


def run_command(evaluator: SafeEvaluator, command: str) -> int:
    """Run a single command."""
    try:
        commands = [cmd.strip() for cmd in command.split(';') if cmd.strip()]
        for cmd in commands:
            result = evaluator.eval_line(cmd)
            if result is not None:
                print(result)
        return 0
    except Exception as exc:
        print(f"[error] {exc}")
        return 1


def run_file(evaluator: SafeEvaluator, file_path: str, diagnostics: bool = False) -> int:
    """Run a file with top-level plugin commands supported."""
    try:
        if file_path.endswith('.jvavpkg'):
            with open(file_path, 'r', encoding='utf-8') as f:
                package = json.load(f)
            main_content = package["files"]["main.jvav"]
            raw_lines = main_content.split('\n')
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                raw_lines = f.readlines()

        # JVAV reversed keywords → Python (whole-word only: no 'file'→'elif', too common in strings)
        _KW_MAP = KW_MAP

        plugin_commands = []
        pending = []

        def _preprocess_lines(lines: list[str]) -> list[str]:
            """Preprocessor - translate keywords, filter comments, extract plugin commands."""
            result: list[str] = []

            for line in lines:
                stripped = line.rstrip('\n')
                if not stripped.strip() or stripped.lstrip().startswith('#'):
                    continue
                if re.match(r'^\s*plugin\s+(load|unload|list)\b', stripped):
                    plugin_commands.append(stripped.strip())
                    continue
                for jvav_kw, py_kw in _KW_MAP:
                    stripped = re.sub(r'\b' + jvav_kw + r'\b', py_kw, stripped)
                result.append(stripped)

            return result

        lines = _preprocess_lines(raw_lines)
        for command in plugin_commands:
            evaluator._exec_plugin_command(command)
        evaluator.set_input_provider(lambda prompt='': '1')

        # Join all lines preserving indentation and execute as a single block
        complete_code = '\n'.join(lines)
        
        if not complete_code.strip():
            return 0
        
        try:
            # Parse and validate the complete code
            node = ast.parse(complete_code, mode='exec')
            
            # Validate AST
            evaluator._validate_ast(node, mode='exec')
            
            # Execute the complete code block with proper namespace
            globals_dict = {'__builtins__': {}}
            globals_dict.update(evaluator.env)
            exec(compile(node, '<file>', 'exec'), globals_dict, globals_dict)
            # Sync all variables and functions back to evaluator.env
            for key, value in globals_dict.items():
                if key != '__builtins__' and not key.startswith('__'):
                    evaluator.env[key] = value
            return 0
        except SyntaxError as e:
            if diagnostics:
                raise JVAVDiagnostic("E_SYNTAX", f"Syntax error: {e.msg}",
                                     file_path, e.lineno or 0, e.offset or 0)
            print(f"[error] Syntax error: {e.msg} on line {e.lineno}")
            return 1
        except JVAVValidationError as e:
            if diagnostics:
                raise JVAVDiagnostic(e.code, str(e), file_path, e.line, e.column)
            print(f"[error] {e}")
            return 1
        except Exception as exc:
            if diagnostics:
                raise JVAVDiagnostic("E_RUNTIME", str(exc), file_path)
            print(f"[error] {exc}")
            return 1
    except JVAVDiagnostic:
        raise
    except FileNotFoundError:
        if diagnostics:
            raise JVAVDiagnostic("E_FILE_NOT_FOUND", f"File not found: {file_path}",
                                 file_path, 1, 1)
        print(f"[error] File not found: {file_path}")
        return 1
    except Exception as exc:
        if diagnostics:
            raise JVAVDiagnostic("E_IO", str(exc), file_path)
        print(f"[error] {exc}")
        return 1


def run_file_json(evaluator: SafeEvaluator, file_path: str) -> int:
    """Strict diagnostics mode: stdout gets one JSON object, all logs go to stderr."""
    real_stdout = sys.stdout
    try:
        with contextlib.redirect_stdout(sys.stderr):
            run_file(evaluator, file_path, diagnostics=True)
        payload = {"ok": True}
        real_stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        real_stdout.flush()
        return 0
    except JVAVDiagnostic as diag:
        real_stdout.write(json.dumps(diag.as_dict(), ensure_ascii=False) + "\n")
        real_stdout.flush()
        return 1
    except Exception as exc:
        diag = JVAVDiagnostic("E_RUNTIME", str(exc), file_path)
        real_stdout.write(json.dumps(diag.as_dict(), ensure_ascii=False) + "\n")
        real_stdout.flush()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="JVAV 27.8 - Turing-complete brainwave programming language.")
    parser.add_argument("--version", action="version", version="jvav 27.8")
    parser.add_argument("--diagnostics", choices=["text", "json"], default="text",
                        help="Diagnostics output mode; json is for editors")
    parser.add_argument("-c", dest="command", help="Run a single command and exit", default=None)
    parser.add_argument("-f", "--file", dest="file_path", help="Run commands from a file and exit", default=None)
    parser.add_argument("action", nargs="?", help="Action to perform: run, info", default=None)
    parser.add_argument("target", nargs="*", help="Target for action", default=[])
    args = parser.parse_args(argv)

    if args.diagnostics == "json" and not args.file_path:
        diag = JVAVDiagnostic(
            "E_IO",
            "-f <file> is required when --diagnostics json is used",
            "", 1, 1,
        )
        sys.stdout.write(json.dumps(diag.as_dict(), ensure_ascii=False) + "\n")
        sys.stdout.flush()
        return 2

    evaluator = SafeEvaluator()
    if args.command:
        return run_command(evaluator, args.command)
    elif args.file_path:
        evaluator.env["jvav_argv"] = ([args.action] if args.action else []) + list(args.target)
        if args.diagnostics == "json":
            return run_file_json(evaluator, args.file_path)
        return run_file(evaluator, args.file_path)
    elif args.action == "info":
        print("JVAV 27.8 - Turing-Complete Brainwave Programming Language")
        print("Features:")
        print("  ✓ 160+ Reversed Python Builtins")
        print("  ✓ Full Recursion Support (Turing-complete)")
        print("  ✓ Function Definitions & Classes")
        print("  ✓ All Control Flow (if/elif/else/try/except/for/while)")
        print("  ✓ Plugin System with Auto-loading")
        print("  ✓ Module Imports (math, random, json, etc.)")
        print("  ✓ Safe AST Validation")
        return 0
    else:
        return run_repl(evaluator)


if __name__ == "__main__":
    sys.exit(main())

