"""Example code using deprecated/removed Python features.

This file uses patterns that break on various Python versions.
Run: migcheck examples/old_code.py --target 3.14 --verbose
"""

# ── Removed modules (PEP 594 dead batteries) ─────────────────────────────────

import cgi                    # Removed in 3.13
import cgitb                  # Removed in 3.13
import telnetlib              # Removed in 3.13
import uu                     # Removed in 3.13
import nntplib                # Removed in 3.13
import pipes                  # Removed in 3.13
import imghdr                 # Removed in 3.13
import sndhdr                 # Removed in 3.13
import aifc                   # Removed in 3.13

# ── Removed in 3.12 ──────────────────────────────────────────────────────────

import imp                    # Removed in 3.12 (use importlib)

# ── collections.abc moved ────────────────────────────────────────────────────

from collections import Mapping        # Removed in 3.10
from collections import Sequence       # Removed in 3.10
from collections import MutableMapping # Removed in 3.10


# ── typing deprecations ──────────────────────────────────────────────────────

from typing import List, Dict, Tuple   # Deprecated in 3.9 (use list, dict, tuple)
from typing import Callable            # Removed in 3.12 (use collections.abc.Callable)
from typing import Mapping as TMapping # Removed in 3.12


def old_function(items: List[int]) -> Dict[str, Tuple[int, ...]]:
    """Function using deprecated typing generics."""
    return {}


# ── ssl deprecated constants ─────────────────────────────────────────────────

import ssl

def make_ssl_context():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS)  # Removed in 3.12
    return ctx


# ── os.popen deprecated ──────────────────────────────────────────────────────

import os

def run_old_command(cmd):
    return os.popen(cmd).read()       # Deprecated


# ── unittest deprecated aliases ───────────────────────────────────────────────

import unittest

class OldTests(unittest.TestCase):
    def test_old_methods(self):
        self.assertEquals(1, 1)         # Removed in 3.12
        self.assertNotEquals(1, 2)      # Removed in 3.12
        self.assertRegexpMatches("abc", r"a.*c")  # Removed in 3.12


# ── configparser deprecated ──────────────────────────────────────────────────

import configparser

def parse_config():
    parser = configparser.SafeConfigParser()  # Removed in 3.12
    return parser


# ── ast deprecated node types ─────────────────────────────────────────────────

import ast

def check_ast():
    # These node types removed in 3.14
    node = ast.Num()          # Removed in 3.14
    node2 = ast.Str()         # Removed in 3.14
    node3 = ast.Bytes()       # Removed in 3.14


# ── asyncio deprecated child watchers ────────────────────────────────────────

import asyncio

def setup_watcher():
    # Removed in 3.14
    watcher = asyncio.SafeChildWatcher()
