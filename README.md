# commitmsg

Suggest a conventional commit message from your git diff. No AI, no network, no dependencies: it reads the diff and applies simple rules, so it is instant and private.

```
$ git add -A
$ python commitmsg.py --staged
feat(app): add app.py
```

Or read a saved diff, or pipe one in:

```
python commitmsg.py my-change.diff
git diff HEAD~1 | python commitmsg.py
```

A diff file wins over piped stdin. `--staged` reads the staged changes from git and cannot be combined with a diff file.

## Install

```
pip install commitmsg
```

Or copy `commitmsg.py` into your project, it has no dependencies.

## Rules

- only docs files -> `docs`, only tests -> `test`, only config/CI -> `chore`
- a new source file -> `feat`
- mostly deletions -> `refactor`
- diff mentions fix/bug/error/crash -> `fix`, otherwise `feat`
- scope comes from the file name or the common folder

It gives you a sensible first line to edit, not a perfect message. Always read it before committing. File names like `latest.py` are not mistaken for tests, and a diff containing non-UTF-8 bytes (binary-adjacent content) is decoded leniently instead of crashing.

Errors are one `commitmsg:` line on stderr, never a traceback: a missing diff file, a directory or `--staged` together with a file exits 2, and a failing `git diff` exits 1. If git is not installed, it says so instead of raising.

```
python -m pytest
```

MIT licensed.
