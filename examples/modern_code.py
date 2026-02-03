"""Example of modern Python code that passes migcheck for 3.14."""

# Modern imports
from collections.abc import Mapping, Sequence, MutableMapping
import importlib
import subprocess
import urllib.parse
import traceback
import base64
import struct

# Modern typing (PEP 585 built-in generics)
def modern_function(items: list[int]) -> dict[str, tuple[int, ...]]:
    return {}


# Modern ssl usage
import ssl

def make_ssl_context():
    ctx = ssl.SSLContext()
    return ctx


# Modern subprocess usage
def run_command(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


# Modern unittest
import unittest

class ModernTests(unittest.TestCase):
    def test_modern_methods(self):
        self.assertEqual(1, 1)
        self.assertNotEqual(1, 2)
        self.assertRegex("abc", r"a.*c")


# Modern configparser
import configparser

def parse_config():
    parser = configparser.ConfigParser()
    return parser


# Modern ast
import ast

def check_ast():
    node = ast.Constant(value=42)
    node2 = ast.Constant(value="hello")
