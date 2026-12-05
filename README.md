# commitmsg

Suggest a conventional commit message from your git diff. No AI, no network, no dependencies: it reads the diff and applies simple rules, so it is instant and private.

```
$ git add -A
$ python commitmsg.py --staged
feat(app): add app.py
```

Or pipe any diff:

```
git diff HEAD~1 | python commitmsg.py
```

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

```
python -m pytest
```

MIT licensed.
