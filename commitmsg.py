"""Suggest a conventional commit message from a git diff."""
import re, sys, argparse, subprocess, os

def _unquote(p):
    """Decode a git-quoted path like "\\303\\251.py" (octal escapes) to text."""
    if len(p) >= 2 and p[0] == p[-1] == '"':
        raw = p[1:-1].encode("latin-1", "backslashreplace")
        raw = re.sub(rb"\\([0-7]{3})", lambda m: bytes([int(m.group(1), 8)]), raw)
        raw = raw.replace(b'\\"', b'"').replace(b"\\\\", b"\\").replace(b"\\t", b"\t").replace(b"\\n", b"\n")
        return raw.decode("utf-8", "replace")
    return p

def _header_path(line):
    m = re.match(r'^diff --git (".*?[^\\]"|a/.*?) (".*"|b/.*)$', line)
    if not m:
        return None
    p = _unquote(m.group(2))
    return p[2:] if p.startswith("b/") else p

def parse_diff(diff):
    files = {}
    cur = None
    in_hunk = False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            cur = _header_path(line)
            in_hunk = False
            if cur is not None:
                files[cur] = {"add": 0, "del": 0, "new": False, "deleted": False, "renamed": False, "binary": False}
        elif cur is None:
            continue
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk:
            if line.startswith("+"): files[cur]["add"] += 1
            elif line.startswith("-"): files[cur]["del"] += 1
        elif line.startswith("new file mode"): files[cur]["new"] = True
        elif line.startswith("deleted file mode"): files[cur]["deleted"] = True
        elif line.startswith("rename to"): files[cur]["renamed"] = True
        elif line.startswith("Binary files") or line.startswith("GIT binary patch"): files[cur]["binary"] = True
        elif line.startswith("+") and not line.startswith("+++"): files[cur]["add"] += 1
        elif line.startswith("-") and not line.startswith("---"): files[cur]["del"] += 1
    return files

TEST_NAME = re.compile(r"(^|[._\-])tests?([._\-]|$)")

def kind_of(path):
    p = path.lower()
    base = os.path.basename(p)
    if p.endswith((".md", ".rst", ".txt")) or p.startswith("docs/"): return "docs"
    if p.startswith(("tests/", "test/")) or TEST_NAME.search(base): return "test"
    if p.startswith(".github/") or base in ("dockerfile", "makefile", ".gitignore") or base.endswith((".yml", ".yaml", ".toml", ".cfg", ".lock", ".json")): return "chore"
    return "code"

def suggest(diff):
    if not isinstance(diff, str):
        raise TypeError("diff must be a string")
    files = parse_diff(diff)
    if not files:
        return "chore: no changes"
    kinds = {f: kind_of(f) for f in files}
    uniq = set(kinds.values())
    if uniq == {"docs"}: typ = "docs"
    elif uniq == {"test"}: typ = "test"
    elif uniq == {"chore"}: typ = "chore"
    elif any(v["new"] for f, v in files.items() if kinds[f] == "code"): typ = "feat"
    elif any(v["del"] > v["add"] * 2 for v in files.values()) and sum(v["del"] for v in files.values()) > 10: typ = "refactor"
    else: typ = "fix" if re.search(r"\b(fix|bug|error|crash|fail)", diff, re.I) else "feat"
    names = [os.path.splitext(os.path.basename(f))[0] for f in files]
    if len(names) == 1:
        scope = names[0]
    else:
        try:
            scope = os.path.commonpath([os.path.dirname(f) or "." for f in files]).replace(".", "") or ""
        except ValueError:
            scope = ""  # mixed absolute and relative paths
    scope = f"({scope.strip('/')})" if scope.strip("/") else ""
    if len(files) == 1:
        f, v = next(iter(files.items()))
        verb = "add" if v["new"] else "remove" if v["deleted"] else "rename" if v["renamed"] else "update"
        subject = f"{verb} {os.path.basename(f)}"
    else:
        adds = sum(v["add"] for v in files.values()); dels = sum(v["del"] for v in files.values())
        subject = f"update {len(files)} files (+{adds}/-{dels})"
    msg = f"{typ}{scope}: {subject}"
    return msg if len(msg) <= 72 else msg[:71].rstrip() + "\u2026"

def read_diff_file(path):
    """Read a saved diff as text, or raise ValueError with a message safe to print."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except FileNotFoundError:
        raise ValueError(f"no such file: {path}")
    except IsADirectoryError:
        raise ValueError(f"is a directory: {path}")
    except PermissionError:
        raise ValueError(f"permission denied: {path}")
    except OSError as exc:
        raise ValueError(f"could not read {path}: {exc.strerror or exc}")
    # diffs legitimately contain non-UTF-8 bytes: decode leniently, never crash
    return data.decode("utf-8-sig", "replace")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="commitmsg", description="Suggest a conventional commit message from a git diff.")
    ap.add_argument("file", nargs="?", help="diff file to read (default: stdin, or the working tree on a terminal)")
    ap.add_argument("--staged", action="store_true", help="use staged changes (default: stdin or working tree)")
    a = ap.parse_args(argv)
    if a.file and a.staged:
        print("commitmsg: --staged cannot be combined with a diff file", file=sys.stderr)
        return 2
    if a.file:
        try:
            diff = read_diff_file(a.file)
        except ValueError as exc:
            print(f"commitmsg: {exc}", file=sys.stderr)
            return 2
    else:
        try:
            if not sys.stdin.isatty():
                stream = getattr(sys.stdin, "buffer", None)
                diff = stream.read().decode("utf-8", "replace") if stream is not None else sys.stdin.read()
            else:
                try:
                    r = subprocess.run(["git", "diff", "--cached"] if a.staged else ["git", "diff", "HEAD"],
                                       capture_output=True, text=True, encoding="utf-8", errors="replace")
                except FileNotFoundError:
                    print("commitmsg: git is not installed or not on PATH", file=sys.stderr)
                    return 2
                if r.returncode != 0:
                    print(f"commitmsg: git diff failed: {r.stderr.strip()[:200]}", file=sys.stderr)
                    return 1
                diff = r.stdout
        except (OSError, UnicodeDecodeError) as e:
            print(f"commitmsg: cannot read diff: {e}", file=sys.stderr)
            return 2
    print(suggest(diff))
    return 0

if __name__ == "__main__":
    sys.exit(main())
