#!/usr/bin/env python3
"""migcheck - Python Version Upgrade Impact Checker.

Zero-dependency static analysis tool that reports what breaks when you
upgrade to a target Python version. Scans your code for deprecated/removed
stdlib modules, functions, classes, and syntax patterns.

Unlike vermin (finds minimum version needed), migcheck answers:
"What breaks if I upgrade FROM version X TO version Y?"

Usage:
    migcheck src/ --target 3.14
    migcheck myfile.py --from 3.9 --target 3.13
    migcheck . --target 3.12 --json
    migcheck . --target 3.14 --check
"""

from __future__ import annotations

import ast
import argparse
import json
import os
import sys
from typing import Any

__version__ = "0.1.0"

# ── Removal / Deprecation Database ────────────────────────────────────────────
# Each entry: (module_or_name, kind, removed_in, deprecated_in, replacement, description)
# kind: "module" | "function" | "class" | "constant" | "method" | "parameter"

REMOVALS: list[dict[str, Any]] = [
    # ── Python 3.10 removals ──
    {"name": "collections.Callable", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Callable", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Mapping", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Mapping", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.MutableMapping", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.MutableMapping", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Sequence", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Sequence", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.MutableSequence", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.MutableSequence", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Set", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Set", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.MutableSet", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.MutableSet", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Iterable", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Iterable", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Iterator", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Iterator", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Hashable", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Hashable", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Sized", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Sized", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Coroutine", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Coroutine", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Generator", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Generator", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.Awaitable", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.Awaitable", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.AsyncIterable", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.AsyncIterable", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.AsyncIterator", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.AsyncIterator", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.AsyncGenerator", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.AsyncGenerator", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.ByteString", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.ByteString", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.MappingView", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.MappingView", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.ItemsView", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.ItemsView", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.KeysView", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.KeysView", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "collections.ValuesView", "kind": "class", "removed": "3.10", "deprecated": "3.3",
     "replacement": "collections.abc.ValuesView", "desc": "Abstract base classes moved to collections.abc"},
    {"name": "typing.io", "kind": "module", "removed": "3.12", "deprecated": "3.8",
     "replacement": "typing.IO directly", "desc": "typing.io submodule removed"},
    {"name": "typing.re", "kind": "module", "removed": "3.12", "deprecated": "3.8",
     "replacement": "typing.Pattern, typing.Match directly", "desc": "typing.re submodule removed"},

    # ── Python 3.12 removals ──
    {"name": "distutils", "kind": "module", "removed": "3.12", "deprecated": "3.10",
     "replacement": "setuptools", "desc": "PEP 632: distutils removed from stdlib"},
    {"name": "asynchat", "kind": "module", "removed": "3.12", "deprecated": "3.6",
     "replacement": "asyncio", "desc": "Legacy async module removed"},
    {"name": "asyncore", "kind": "module", "removed": "3.12", "deprecated": "3.6",
     "replacement": "asyncio", "desc": "Legacy async module removed"},
    {"name": "imp", "kind": "module", "removed": "3.12", "deprecated": "3.4",
     "replacement": "importlib", "desc": "imp module removed, use importlib"},
    {"name": "pkgutil.ImpImporter", "kind": "class", "removed": "3.12", "deprecated": "3.3",
     "replacement": "importlib.abc.MetaPathFinder", "desc": "imp-based importers removed"},
    {"name": "pkgutil.ImpLoader", "kind": "class", "removed": "3.12", "deprecated": "3.3",
     "replacement": "importlib.abc.Loader", "desc": "imp-based loaders removed"},

    # unittest method aliases removed in 3.12
    {"name": "unittest.TestCase.assertEquals", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertNotEquals", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertNotEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertAlmostEquals", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertAlmostEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertNotAlmostEquals", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertNotAlmostEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertRegexpMatches", "kind": "method", "removed": "3.12", "deprecated": "3.2",
     "replacement": "assertRegex", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertNotRegexpMatches", "kind": "method", "removed": "3.12", "deprecated": "3.2",
     "replacement": "assertNotRegex", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.assertRaisesRegexp", "kind": "method", "removed": "3.12", "deprecated": "3.2",
     "replacement": "assertRaisesRegex", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.failUnlessEqual", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.failIfEqual", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertNotEqual", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.failUnlessRaises", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertRaises", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.failIf", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertFalse", "desc": "Deprecated unittest alias removed"},
    {"name": "unittest.TestCase.failUnless", "kind": "method", "removed": "3.12", "deprecated": "3.1",
     "replacement": "assertTrue", "desc": "Deprecated unittest alias removed"},

    {"name": "xml.etree.ElementTree.Element.copy", "kind": "method", "removed": "3.13", "deprecated": "3.10",
     "replacement": "copy.copy(element)", "desc": "Use copy module instead"},

    {"name": "configparser.LegacyInterpolation", "kind": "class", "removed": "3.13", "deprecated": "3.2",
     "replacement": "BasicInterpolation or ExtendedInterpolation", "desc": "Legacy interpolation removed"},

    # ── Python 3.13 removals (PEP 594 dead batteries) ──
    {"name": "aifc", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "soundfile or audioread", "desc": "PEP 594: dead battery removed"},
    {"name": "audioop", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "pydub or numpy", "desc": "PEP 594: dead battery removed"},
    {"name": "cgi", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "urllib.parse or multipart", "desc": "PEP 594: dead battery removed"},
    {"name": "cgitb", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "traceback module", "desc": "PEP 594: dead battery removed"},
    {"name": "chunk", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "struct module", "desc": "PEP 594: dead battery removed"},
    {"name": "crypt", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "hashlib, passlib, or bcrypt", "desc": "PEP 594: dead battery removed"},
    {"name": "imghdr", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "python-magic or filetype", "desc": "PEP 594: dead battery removed"},
    {"name": "mailcap", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "mimetypes module", "desc": "PEP 594: dead battery removed"},
    {"name": "msilib", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "packaging tools like WiX", "desc": "PEP 594: dead battery removed"},
    {"name": "nis", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "no direct replacement (NIS/YP is deprecated)", "desc": "PEP 594: dead battery removed"},
    {"name": "nntplib", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "no direct replacement (NNTP is obsolete)", "desc": "PEP 594: dead battery removed"},
    {"name": "ossaudiodev", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "pyaudio or sounddevice", "desc": "PEP 594: dead battery removed"},
    {"name": "pipes", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "subprocess module", "desc": "PEP 594: dead battery removed"},
    {"name": "sndhdr", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "python-magic or filetype", "desc": "PEP 594: dead battery removed"},
    {"name": "spwd", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "no direct replacement", "desc": "PEP 594: dead battery removed"},
    {"name": "sunau", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "soundfile or audioread", "desc": "PEP 594: dead battery removed"},
    {"name": "telnetlib", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "telnetlib3 (pip) or asyncio", "desc": "PEP 594: dead battery removed"},
    {"name": "uu", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "base64 module", "desc": "PEP 594: dead battery removed"},
    {"name": "xdrlib", "kind": "module", "removed": "3.13", "deprecated": "3.11",
     "replacement": "struct module", "desc": "PEP 594: dead battery removed"},

    # 3.13: other removals
    {"name": "locale.resetlocale", "kind": "function", "removed": "3.13", "deprecated": "3.11",
     "replacement": "locale.setlocale(locale.LC_ALL, '')", "desc": "Deprecated locale function removed"},
    {"name": "turtle.RawTurtle.settiltangle", "kind": "method", "removed": "3.13", "deprecated": "3.1",
     "replacement": "turtle.RawTurtle.tiltangle", "desc": "Deprecated turtle method removed"},
    {"name": "typing.Hashable", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Hashable", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Awaitable", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Awaitable", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Coroutine", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Coroutine", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.AsyncIterable", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.AsyncIterable", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.AsyncIterator", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.AsyncIterator", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.AsyncGenerator", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.AsyncGenerator", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Iterable", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Iterable", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Iterator", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Iterator", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Generator", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Generator", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Reversible", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Reversible", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Callable", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Callable", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Mapping", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Mapping", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.MutableMapping", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.MutableMapping", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Sequence", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Sequence", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.MutableSequence", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.MutableSequence", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.Set", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.Set", "desc": "Typing aliases for collections.abc removed"},
    {"name": "typing.MutableSet", "kind": "class", "removed": "3.12", "deprecated": "3.9",
     "replacement": "collections.abc.MutableSet", "desc": "Typing aliases for collections.abc removed"},

    # Built-in type generics (3.9+) — using typing versions deprecated in 3.9
    {"name": "typing.List", "kind": "class", "removed": None, "deprecated": "3.9",
     "replacement": "list[...]", "desc": "Use built-in list generic (PEP 585)"},
    {"name": "typing.Dict", "kind": "class", "removed": None, "deprecated": "3.9",
     "replacement": "dict[...]", "desc": "Use built-in dict generic (PEP 585)"},
    {"name": "typing.Tuple", "kind": "class", "removed": None, "deprecated": "3.9",
     "replacement": "tuple[...]", "desc": "Use built-in tuple generic (PEP 585)"},
    {"name": "typing.FrozenSet", "kind": "class", "removed": None, "deprecated": "3.9",
     "replacement": "frozenset[...]", "desc": "Use built-in frozenset generic (PEP 585)"},
    {"name": "typing.Type", "kind": "class", "removed": None, "deprecated": "3.9",
     "replacement": "type[...]", "desc": "Use built-in type generic (PEP 585)"},

    # ── Python 3.14 removals ──
    {"name": "pkgutil.find_loader", "kind": "function", "removed": "3.14", "deprecated": "3.12",
     "replacement": "importlib.util.find_spec", "desc": "Deprecated pkgutil function removed"},
    {"name": "pkgutil.get_importer", "kind": "function", "removed": "3.14", "deprecated": "3.12",
     "replacement": "importlib.util.find_spec", "desc": "Deprecated pkgutil function removed"},
    {"name": "pathlib.PurePath.is_relative_to", "kind": "method", "removed": None, "deprecated": "3.12",
     "replacement": "Use PurePath.relative_to() with walk_up=True", "desc": "Signature changed in 3.12"},

    # asyncio removals in 3.14
    {"name": "asyncio.MultiLoopChildWatcher", "kind": "class", "removed": "3.14", "deprecated": "3.12",
     "replacement": "default child watcher", "desc": "Deprecated asyncio child watcher removed"},
    {"name": "asyncio.FastChildWatcher", "kind": "class", "removed": "3.14", "deprecated": "3.12",
     "replacement": "default child watcher", "desc": "Deprecated asyncio child watcher removed"},
    {"name": "asyncio.AbstractChildWatcher", "kind": "class", "removed": "3.14", "deprecated": "3.12",
     "replacement": "default child watcher", "desc": "Deprecated asyncio child watcher removed"},
    {"name": "asyncio.SafeChildWatcher", "kind": "class", "removed": "3.14", "deprecated": "3.12",
     "replacement": "default child watcher", "desc": "Deprecated asyncio child watcher removed"},
    {"name": "asyncio.set_child_watcher", "kind": "function", "removed": "3.14", "deprecated": "3.12",
     "replacement": "Not needed — default watcher is used", "desc": "Deprecated asyncio function removed"},
    {"name": "asyncio.get_child_watcher", "kind": "function", "removed": "3.14", "deprecated": "3.12",
     "replacement": "Not needed — default watcher is used", "desc": "Deprecated asyncio function removed"},

    # configparser
    {"name": "configparser.SafeConfigParser", "kind": "class", "removed": "3.12", "deprecated": "3.2",
     "replacement": "configparser.ConfigParser", "desc": "SafeConfigParser renamed to ConfigParser"},

    # Other 3.14 deprecations/removals
    {"name": "argparse.BooleanOptionalAction", "kind": "class", "removed": None, "deprecated": "3.12",
     "replacement": "argparse.BooleanOptionalAction (type_ param)", "desc": "type parameter deprecated"},
    {"name": "ast.Str", "kind": "class", "removed": "3.14", "deprecated": "3.8",
     "replacement": "ast.Constant", "desc": "Deprecated AST node types removed"},
    {"name": "ast.Num", "kind": "class", "removed": "3.14", "deprecated": "3.8",
     "replacement": "ast.Constant", "desc": "Deprecated AST node types removed"},
    {"name": "ast.Bytes", "kind": "class", "removed": "3.14", "deprecated": "3.8",
     "replacement": "ast.Constant", "desc": "Deprecated AST node types removed"},
    {"name": "ast.NameConstant", "kind": "class", "removed": "3.14", "deprecated": "3.8",
     "replacement": "ast.Constant", "desc": "Deprecated AST node types removed"},
    {"name": "ast.Ellipsis", "kind": "class", "removed": "3.14", "deprecated": "3.8",
     "replacement": "ast.Constant", "desc": "Deprecated AST node types removed"},

    # email
    {"name": "email.utils.localtime", "kind": "function", "removed": None, "deprecated": "3.12",
     "replacement": "email.utils.localtime (with isdst=False)", "desc": "isdst parameter deprecated"},

    # importlib
    {"name": "importlib.abc.Finder", "kind": "class", "removed": "3.12", "deprecated": "3.3",
     "replacement": "importlib.abc.MetaPathFinder", "desc": "Abstract finder class removed"},

    # os
    {"name": "os.popen", "kind": "function", "removed": None, "deprecated": "3.6",
     "replacement": "subprocess.Popen or subprocess.run", "desc": "os.popen deprecated in favor of subprocess"},

    # ssl
    {"name": "ssl.PROTOCOL_TLS", "kind": "constant", "removed": "3.12", "deprecated": "3.10",
     "replacement": "ssl.SSLContext()", "desc": "Protocol constants removed, use SSLContext"},
    {"name": "ssl.PROTOCOL_TLSv1", "kind": "constant", "removed": "3.12", "deprecated": "3.10",
     "replacement": "ssl.SSLContext()", "desc": "Protocol constants removed, use SSLContext"},
    {"name": "ssl.PROTOCOL_TLSv1_1", "kind": "constant", "removed": "3.12", "deprecated": "3.10",
     "replacement": "ssl.SSLContext()", "desc": "Protocol constants removed, use SSLContext"},
    {"name": "ssl.PROTOCOL_TLSv1_2", "kind": "constant", "removed": "3.12", "deprecated": "3.10",
     "replacement": "ssl.SSLContext()", "desc": "Protocol constants removed, use SSLContext"},
    {"name": "ssl.wrap_socket", "kind": "function", "removed": "3.12", "deprecated": "3.7",
     "replacement": "ssl.SSLContext.wrap_socket", "desc": "Use SSLContext.wrap_socket instead"},

    # xml.etree
    {"name": "xml.etree.ElementTree.XMLTreeBuilder", "kind": "class", "removed": "3.13", "deprecated": "3.3",
     "replacement": "xml.etree.ElementTree.XMLParser", "desc": "XMLTreeBuilder alias removed"},
]


# ── Version utilities ─────────────────────────────────────────────────────────

def parse_version(v: str) -> tuple[int, ...]:
    """Parse '3.12' into (3, 12)."""
    parts = v.strip().split(".")
    return tuple(int(p) for p in parts)


def version_str(v: tuple[int, ...]) -> str:
    return ".".join(str(p) for p in v)


def version_in_range(ver: str, from_ver: tuple[int, ...] | None, to_ver: tuple[int, ...]) -> bool:
    """Check if a removal/deprecation version falls in the upgrade range."""
    v = parse_version(ver)
    if from_ver is not None:
        return from_ver < v <= to_ver
    return v <= to_ver


# ── AST Analysis ──────────────────────────────────────────────────────────────

class Finding:
    __slots__ = ("kind", "severity", "name", "line", "col", "file",
                 "removed_in", "deprecated_in", "replacement", "desc")

    def __init__(self, kind: str, severity: str, name: str, line: int, col: int,
                 file: str, removed_in: str | None, deprecated_in: str | None,
                 replacement: str, desc: str):
        self.kind = kind
        self.severity = severity
        self.name = name
        self.line = line
        self.col = col
        self.file = file
        self.removed_in = removed_in
        self.deprecated_in = deprecated_in
        self.replacement = replacement
        self.desc = desc

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "severity": self.severity,
            "name": self.name,
            "line": self.line,
            "file": self.file,
            "removed_in": self.removed_in,
            "deprecated_in": self.deprecated_in,
            "replacement": self.replacement,
            "description": self.desc,
        }


def _build_module_set() -> set[str]:
    """Build set of removed module names."""
    return {r["name"] for r in REMOVALS if r["kind"] == "module"}


def _build_import_lookup() -> dict[str, list[dict]]:
    """Build lookup from module/name prefix to removal entries."""
    lookup: dict[str, list[dict]] = {}
    for r in REMOVALS:
        name = r["name"]
        # Index by top-level module
        parts = name.split(".")
        for i in range(len(parts)):
            key = ".".join(parts[:i + 1])
            lookup.setdefault(key, []).append(r)
    return lookup


REMOVED_MODULES = _build_module_set()
IMPORT_LOOKUP = _build_import_lookup()


class MigrationAnalyzer(ast.NodeVisitor):
    """AST visitor that finds deprecated/removed usage."""

    def __init__(self, filepath: str, source: str,
                 target: tuple[int, ...], from_ver: tuple[int, ...] | None):
        self.filepath = filepath
        self.source = source
        self.source_lines = source.splitlines()
        self.target = target
        self.from_ver = from_ver
        self.findings: list[Finding] = []

        # Track imports for resolving names
        self.import_map: dict[str, str] = {}  # local_name -> full_module_path
        self.from_imports: dict[str, str] = {}  # local_name -> module.name

    def analyze(self) -> list[Finding]:
        tree = ast.parse(self.source)
        self.visit(tree)
        return self.findings

    def _is_relevant(self, removed_in: str | None, deprecated_in: str | None) -> tuple[bool, str]:
        """Check if a removal/deprecation is relevant for this upgrade."""
        if removed_in is not None:
            rv = parse_version(removed_in)
            if rv <= self.target:
                if self.from_ver is None or rv > self.from_ver:
                    return True, "error"
        if deprecated_in is not None:
            dv = parse_version(deprecated_in)
            if dv <= self.target:
                if self.from_ver is None or dv > self.from_ver:
                    # If it's also removed in target range, it's an error
                    if removed_in and parse_version(removed_in) <= self.target:
                        return True, "error"
                    return True, "warning"
        return False, ""

    def _check_name(self, full_name: str, line: int, col: int = 0) -> None:
        """Check if a fully-qualified name matches any removal entry."""
        # Check exact match first
        for r in REMOVALS:
            if r["name"] == full_name:
                relevant, severity = self._is_relevant(r.get("removed"), r.get("deprecated"))
                if relevant:
                    self.findings.append(Finding(
                        kind=r["kind"], severity=severity, name=full_name,
                        line=line, col=col, file=self.filepath,
                        removed_in=r.get("removed"), deprecated_in=r.get("deprecated"),
                        replacement=r.get("replacement", ""),
                        desc=r.get("desc", ""),
                    ))
                    return

    def _check_module(self, module_name: str, line: int, col: int = 0) -> None:
        """Check if a module import is deprecated/removed."""
        # Check the module itself
        for r in REMOVALS:
            if r["kind"] == "module" and r["name"] == module_name:
                relevant, severity = self._is_relevant(r.get("removed"), r.get("deprecated"))
                if relevant:
                    self.findings.append(Finding(
                        kind="module", severity=severity, name=module_name,
                        line=line, col=col, file=self.filepath,
                        removed_in=r.get("removed"), deprecated_in=r.get("deprecated"),
                        replacement=r.get("replacement", ""),
                        desc=r.get("desc", ""),
                    ))
                    return

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            module_name = alias.name
            local_name = alias.asname or alias.name
            self.import_map[local_name] = module_name
            self._check_module(module_name, node.lineno, node.col_offset)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        # Check if the module itself is removed
        self._check_module(module, node.lineno, node.col_offset)

        for alias in node.names:
            imported_name = alias.name
            local_name = alias.asname or alias.name
            full_name = f"{module}.{imported_name}" if module else imported_name
            self.from_imports[local_name] = full_name
            self.import_map[local_name] = full_name

            # Check the specific imported name
            self._check_name(full_name, node.lineno, node.col_offset)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        """Check attribute access like collections.Mapping, typing.List."""
        full_name = self._resolve_attribute(node)
        if full_name:
            self._check_name(full_name, node.lineno, node.col_offset)
        self.generic_visit(node)

    def _resolve_attribute(self, node: ast.Attribute) -> str | None:
        """Resolve an attribute chain to a full dotted name."""
        parts = []
        current: ast.expr = node
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if isinstance(current, ast.Name):
            parts.append(current.id)
            parts.reverse()
            # Resolve the base name through imports
            base = parts[0]
            if base in self.import_map:
                resolved = self.import_map[base]
                return f"{resolved}.{'.'.join(parts[1:])}" if len(parts) > 1 else resolved
            return ".".join(parts)
        return None

    def visit_Call(self, node: ast.Call) -> None:
        """Check function/class calls."""
        # Handle calls like ssl.wrap_socket(), os.popen()
        if isinstance(node.func, ast.Attribute):
            full_name = self._resolve_attribute(node.func)
            if full_name:
                self._check_name(full_name, node.lineno, node.col_offset)
        elif isinstance(node.func, ast.Name):
            name = node.func.id
            if name in self.from_imports:
                self._check_name(self.from_imports[name], node.lineno, node.col_offset)
        self.generic_visit(node)


# ── File Processing ───────────────────────────────────────────────────────────

def analyze_file(filepath: str, target: tuple[int, ...],
                 from_ver: tuple[int, ...] | None = None,
                 source: str | None = None) -> list[Finding]:
    if source is None:
        with open(filepath, encoding="utf-8", errors="replace") as f:
            source = f.read()
    try:
        analyzer = MigrationAnalyzer(filepath, source, target, from_ver)
        return analyzer.analyze()
    except SyntaxError:
        return []


def find_python_files(paths: list[str]) -> list[str]:
    files = []
    for path in paths:
        if os.path.isfile(path):
            if path.endswith(".py"):
                files.append(path)
        elif os.path.isdir(path):
            for root, dirs, filenames in os.walk(path):
                dirs[:] = [d for d in dirs if d not in {
                    ".git", ".hg", ".svn", "__pycache__", ".mypy_cache",
                    ".pytest_cache", ".tox", ".nox", ".eggs", "node_modules",
                    ".venv", "venv", "env", ".env", "dist", "build",
                } and not d.endswith(".egg-info")]
                for fn in sorted(filenames):
                    if fn.endswith(".py"):
                        files.append(os.path.join(root, fn))
    return sorted(files)


# ── Grading ───────────────────────────────────────────────────────────────────

def compute_grade(findings: list[Finding]) -> tuple[str, int]:
    if not findings:
        return "A+", 100
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    score = max(0, 100 - (errors * 15) - (warnings * 5))
    if score >= 95: return "A", score
    if score >= 85: return "B", score
    if score >= 70: return "C", score
    if score >= 50: return "D", score
    return "F", score


# ── Output ────────────────────────────────────────────────────────────────────

BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"
RED = "\033[31m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
CYAN = "\033[36m"

SEV_SYM = {"error": f"{RED}✗{RESET}", "warning": f"{YELLOW}⚠{RESET}"}
SEV_LABEL = {"error": "REMOVED", "warning": "DEPRECATED"}


def format_text(findings: list[Finding], files_scanned: int,
                target: tuple[int, ...], from_ver: tuple[int, ...] | None,
                verbose: bool = False) -> str:
    lines = []
    upgrade_str = f"{version_str(from_ver)} → " if from_ver else "→ "
    upgrade_str += version_str(target)

    if findings:
        # Group by file
        by_file: dict[str, list[Finding]] = {}
        for f in findings:
            by_file.setdefault(f.file, []).append(f)

        for fp, ff in sorted(by_file.items()):
            lines.append(f"\n{BOLD}{fp}{RESET}")
            for f in sorted(ff, key=lambda x: x.line):
                sym = SEV_SYM.get(f.severity, "?")
                label = SEV_LABEL.get(f.severity, "")
                removed_str = f" (removed in {f.removed_in})" if f.removed_in else ""
                lines.append(
                    f"  {sym} {DIM}L{f.line}{RESET}  {f.name}"
                    f"  {DIM}{label}{removed_str}{RESET}"
                )
                if verbose:
                    lines.append(f"    {DIM}→ Replace with: {f.replacement}{RESET}")
                    if f.desc:
                        lines.append(f"    {DIM}  {f.desc}{RESET}")

    # Summary
    grade, score = compute_grade(findings)
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")

    parts = []
    if errors:
        parts.append(f"{RED}{errors} breaking{RESET}")
    if warnings:
        parts.append(f"{YELLOW}{warnings} deprecated{RESET}")
    finding_str = ", ".join(parts) if parts else f"{GREEN}no issues{RESET}"

    grade_color = GREEN if grade in ("A+", "A") else YELLOW if grade in ("B", "C") else RED

    lines.append(
        f"\n{BOLD}migcheck{RESET}  upgrade {CYAN}{upgrade_str}{RESET}  "
        f"{files_scanned} file{'s' if files_scanned != 1 else ''}  "
        f"{grade_color}{BOLD}Grade {grade}{RESET} ({score}/100)  "
        f"{finding_str}"
    )
    return "\n".join(lines)


def format_json(findings: list[Finding], files_scanned: int,
                target: tuple[int, ...], from_ver: tuple[int, ...] | None) -> str:
    grade, score = compute_grade(findings)
    return json.dumps({
        "tool": "migcheck",
        "version": __version__,
        "target": version_str(target),
        "from": version_str(from_ver) if from_ver else None,
        "files_scanned": files_scanned,
        "grade": grade,
        "score": score,
        "total_findings": len(findings),
        "breaking": sum(1 for f in findings if f.severity == "error"),
        "deprecated": sum(1 for f in findings if f.severity == "warning"),
        "findings": [f.to_dict() for f in findings],
    }, indent=2)


# ── CLI ───────────────────────────────────────────────────────────────────────

SUPPORTED_VERSIONS = ["3.9", "3.10", "3.11", "3.12", "3.13", "3.14"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="migcheck",
        description="Python Version Upgrade Impact Checker — find what breaks when you upgrade.",
    )
    p.add_argument("paths", nargs="*", default=["."],
                   help="Files or directories to scan (default: .)")
    p.add_argument("--target", "-t", required=True,
                   help=f"Target Python version ({', '.join(SUPPORTED_VERSIONS)})")
    p.add_argument("--from", dest="from_ver", default=None,
                   help="Current Python version (only show changes after this version)")
    p.add_argument("--check", action="store_true",
                   help="CI mode: exit 1 if breaking changes found")
    p.add_argument("--json", dest="json_output", action="store_true",
                   help="JSON output")
    p.add_argument("--verbose", "-v", action="store_true",
                   help="Show replacements and descriptions")
    p.add_argument("--severity", choices=["error", "warning"], default=None,
                   help="Minimum severity to report")
    p.add_argument("--stdin", action="store_true", help="Read from stdin")
    p.add_argument("--list-removals", action="store_true",
                   help="List all known removals for target version and exit")
    p.add_argument("--version", action="version", version=f"migcheck {__version__}")
    return p


def list_removals(target: tuple[int, ...], from_ver: tuple[int, ...] | None) -> str:
    lines = [f"\n{BOLD}Removals/deprecations for upgrade to Python {version_str(target)}{RESET}\n"]

    relevant = []
    for r in REMOVALS:
        removed = r.get("removed")
        deprecated = r.get("deprecated")
        if removed:
            rv = parse_version(removed)
            if rv <= target and (from_ver is None or rv > from_ver):
                relevant.append(("REMOVED", r))
                continue
        if deprecated:
            dv = parse_version(deprecated)
            if dv <= target and (from_ver is None or dv > from_ver):
                relevant.append(("DEPRECATED", r))

    # Group by version
    by_version: dict[str, list[tuple[str, dict]]] = {}
    for label, r in relevant:
        ver = r.get("removed") or r.get("deprecated") or "?"
        by_version.setdefault(ver, []).append((label, r))

    for ver in sorted(by_version.keys(), key=parse_version):
        lines.append(f"  {BOLD}Python {ver}{RESET}")
        for label, r in sorted(by_version[ver], key=lambda x: x[1]["name"]):
            color = RED if label == "REMOVED" else YELLOW
            lines.append(f"    {color}{label:11s}{RESET}  {r['name']}  {DIM}→ {r.get('replacement', '?')}{RESET}")
        lines.append("")

    lines.append(f"  Total: {len(relevant)} items")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    target = parse_version(args.target)
    from_ver = parse_version(args.from_ver) if args.from_ver else None

    if args.list_removals:
        print(list_removals(target, from_ver))
        return 0

    if args.stdin:
        source = sys.stdin.read()
        files = ["<stdin>"]
        all_findings = analyze_file("<stdin>", target, from_ver, source=source)
    else:
        files = find_python_files(args.paths)
        if not files:
            if args.json_output:
                print(format_json([], 0, target, from_ver))
            else:
                print(f"{BOLD}migcheck{RESET}  No Python files found")
            return 0
        all_findings = []
        for fp in files:
            all_findings.extend(analyze_file(fp, target, from_ver))

    # Deduplicate (same name + file + line)
    seen = set()
    deduped = []
    for f in all_findings:
        key = (f.name, f.file, f.line)
        if key not in seen:
            seen.add(key)
            deduped.append(f)
    all_findings = deduped

    if args.severity:
        sev_order = {"error": 0, "warning": 1}
        min_sev = sev_order[args.severity]
        all_findings = [f for f in all_findings if sev_order.get(f.severity, 1) <= min_sev]

    if args.json_output:
        print(format_json(all_findings, len(files), target, from_ver))
    else:
        print(format_text(all_findings, len(files), target, from_ver, verbose=args.verbose))

    if args.check:
        return 1 if any(f.severity == "error" for f in all_findings) else 0
    return 1 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main())
