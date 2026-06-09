# Publishing SiftMark

This checklist keeps releases boring and repeatable.

## Local Checks

```bash
python3 -m unittest discover -s tests
siftmark version
siftmark fetch http://example.com --ignore-robots
printf '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n' | siftmark mcp
```

## Build Check

Build a wheel into a temporary directory:

```bash
python3 -m pip wheel . -w /tmp/siftmark-dist
```

## GitHub Release

1. Make sure `pyproject.toml`, `src/siftmark/__init__.py`, and `CHANGELOG.md` use the same version.
2. Push `main` and wait for CI to pass.
3. Create a GitHub release tag, for example `v0.2.0`.
4. Include the CLI, MCP, and UI highlights in the release notes.

## PyPI

Recommended path: configure PyPI Trusted Publishing for `xiaokillua/siftmark`, then add a release workflow that publishes on GitHub release tags.

Manual fallback:

```bash
python3 -m pip install build twine
python3 -m build
python3 -m twine upload dist/*
```

Do not publish to PyPI until the project name is available and the account owner has confirmed the package identity.
