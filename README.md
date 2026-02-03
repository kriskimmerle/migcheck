# migcheck

**Python Version Upgrade Impact Checker — find what breaks when you upgrade.**

migcheck scans your Python code and tells you exactly what will break if you upgrade to a target Python version. It detects usage of removed stdlib modules, deprecated functions, deleted classes, and obsolete patterns.

## Why?

- **vermin** tells you the _minimum_ Python version your code needs
- **pyupgrade** _transforms_ syntax to newer style
- **migcheck** tells you _what breaks_ when upgrading _to_ a specific version

When upgrading from Python 3.9 to 3.14, five years of deprecations and removals hit at once. migcheck gives you the complete impact report with line numbers and replacement suggestions.

## Installation

```bash
# Just download the single file
curl -O https://raw.githubusercontent.com/kriskimmerle/migcheck/main/migcheck.py
chmod +x migcheck.py

# Or clone
git clone https://github.com/kriskimmerle/migcheck.git
```

No pip install needed. No dependencies. Just Python 3.9+.

## Usage

```bash
# What breaks upgrading to Python 3.14?
migcheck src/ --target 3.14

# What breaks going from 3.9 to 3.13 specifically?
migcheck src/ --from 3.9 --target 3.13

# Verbose output with replacement suggestions
migcheck . --target 3.14 --verbose

# CI mode: exit 1 if breaking changes found
migcheck src/ --target 3.14 --check

# JSON output
migcheck src/ --target 3.14 --json

# List all removals for a target version
migcheck --list-removals --target 3.14

# Narrow to just the 3.12→3.13 delta
migcheck --list-removals --target 3.13 --from 3.12
```

## What It Detects

### Removed Modules (PEP 594 "Dead Batteries")

Python 3.13 removed 19 stdlib modules:
`aifc`, `audioop`, `cgi`, `cgitb`, `chunk`, `crypt`, `imghdr`, `mailcap`, `msilib`, `nis`, `nntplib`, `ossaudiodev`, `pipes`, `sndhdr`, `spwd`, `sunau`, `telnetlib`, `uu`, `xdrlib`

Python 3.12 removed: `distutils`, `asynchat`, `asyncore`, `imp`

### Removed Classes & Functions

| Version | What | Replacement |
|---------|------|-------------|
| 3.10 | `collections.Mapping`, `Sequence`, etc. | `collections.abc.*` |
| 3.12 | `typing.Callable`, `Mapping`, etc. | `collections.abc.*` |
| 3.12 | `ssl.PROTOCOL_TLS*`, `ssl.wrap_socket` | `ssl.SSLContext()` |
| 3.12 | `configparser.SafeConfigParser` | `ConfigParser` |
| 3.12 | `unittest.TestCase.assertEquals`, etc. | `assertEqual` |
| 3.14 | `ast.Num`, `ast.Str`, `ast.Bytes` | `ast.Constant` |
| 3.14 | `asyncio.*ChildWatcher` | Default watcher |

### Deprecations (Still Working, But Flagged)

| Version | What | Replacement |
|---------|------|-------------|
| 3.9 | `typing.List`, `Dict`, `Tuple`, etc. | Built-in generics: `list[...]` |
| 3.6 | `os.popen()` | `subprocess.run()` |

## Example Output

```
examples/old_code.py
  ✗ L9   cgi  REMOVED (removed in 3.13)
  ✗ L10  cgitb  REMOVED (removed in 3.13)
  ✗ L21  imp  REMOVED (removed in 3.12)
  ✗ L25  collections.Mapping  REMOVED (removed in 3.10)
  ⚠ L32  typing.List  DEPRECATED
  ✗ L47  ssl.PROTOCOL_TLS  REMOVED (removed in 3.12)
  ✗ L85  ast.Num  REMOVED (removed in 3.14)

migcheck  upgrade → 3.14  1 file  Grade F (0/100)  21 breaking, 4 deprecated
```

## The `--from` Flag

Without `--from`, migcheck reports ALL known issues up to the target version.

With `--from`, it only reports issues introduced AFTER your current version — the actual delta of your upgrade:

```bash
# Full report (everything up to 3.14)
migcheck src/ --target 3.14

# Only changes between 3.12 and 3.14 (skip 3.12 and earlier removals)
migcheck src/ --from 3.12 --target 3.14
```

## CI Integration

```yaml
# GitHub Actions
- name: Check Python 3.14 readiness
  run: python3 migcheck.py src/ --target 3.14 --check
```

Exit codes:
- `0` — no breaking changes
- `1` — breaking changes or deprecations found

## Grading

| Grade | Score | Meaning |
|-------|-------|---------|
| A+ | 100 | Ready for target version |
| A | 95-99 | Minor deprecations only |
| B-F | <95 | Breaking changes need attention |

## Coverage

migcheck covers removals/deprecations across Python 3.10 through 3.14:
- **19** removed stdlib modules (PEP 594)
- **20+** removed typing aliases
- **15+** removed collections.abc aliases
- **12** removed unittest method aliases
- **6** removed ssl constants/functions
- **6** removed asyncio child watchers
- **5** removed ast node types
- And more: configparser, importlib, pkgutil, locale, xml.etree

## License

MIT
