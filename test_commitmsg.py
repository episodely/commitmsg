from commitmsg import suggest, parse_diff
def d(path, new=False, adds=("x = 1",), dels=()):
    s = f"diff --git a/{path} b/{path}\n"
    if new: s += "new file mode 100644\n"
    s += f"--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n"
    return s + "".join(f"-{l}\n" for l in dels) + "".join(f"+{l}\n" for l in adds)
def test_docs(): assert suggest(d("README.md")).startswith("docs")
def test_test(): assert suggest(d("tests/test_a.py")).startswith("test")
def test_new_code(): assert suggest(d("app.py", new=True)) == "feat(app): add app.py"
def test_fix(): assert suggest(d("app.py", adds=("# fix crash",), dels=("old",))).startswith("fix")
def test_chore(): assert suggest(d(".github/ci.yml")).startswith("chore")
def test_multi(): assert "2 files" in suggest(d("a.py") + d("b.py"))
def test_empty(): assert suggest("") == "chore: no changes"
def test_counts():
    f = parse_diff(d("a.py", adds=("1", "2"), dels=("3",)))
    assert f["a.py"]["add"] == 2 and f["a.py"]["del"] == 1

import pytest
from commitmsg import main

def test_empty_and_garbage():
    assert suggest("") == "chore: no changes"
    assert suggest("hello\nworld\n") == "chore: no changes"

def test_removed_line_starting_with_dashes_is_counted():
    diff = "diff --git a/q.sql b/q.sql\n--- a/q.sql\n+++ b/q.sql\n@@ -1 +1 @@\n--- old comment\n+++ new\n"
    v = parse_diff(diff)["q.sql"]
    assert (v["add"], v["del"]) == (1, 1)

def test_quoted_unicode_path():
    diff = 'diff --git "a/\\303\\251.py" "b/\\303\\251.py"\n@@ -1 +1 @@\n+x\n'
    assert "\u00e9.py" in suggest(diff)

def test_path_with_spaces():
    assert "my file.py" in suggest(d("my file.py", new=True))

def test_subject_is_bounded():
    assert len(suggest(d("a" * 500 + ".py"))) <= 72

def test_binary_file_does_not_crash():
    out = suggest("diff --git a/i.png b/i.png\nBinary files a/i.png and b/i.png differ\n")
    assert out.startswith(("feat", "chore", "fix"))

def test_crlf_diff():
    assert suggest(d("a.py").replace("\n", "\r\n")).startswith(("feat", "fix"))

def test_huge_diff():
    big = "".join(d(f"f{i}.py") for i in range(3000))
    assert "3000 files" in suggest(big)

def test_rename():
    diff = "diff --git a/a.py b/b.py\nsimilarity index 100%\nrename from a.py\nrename to b.py\n"
    assert "rename" in suggest(diff)

def test_non_string():
    with pytest.raises(TypeError): suggest(None)

def test_cli_stdin(monkeypatch, capsys):
    import io, sys
    monkeypatch.setattr(sys, "stdin", io.StringIO(d("README.md")))
    assert main([]) == 0
    assert capsys.readouterr().out.startswith("docs")

# --- regression tests for the 0.2.0 hardening pass ---

def test_kind_of_no_false_test_positives():
    from commitmsg import kind_of
    for code_file in ("latest.py", "protest.py", "contest.js", "fastest.go", "attest.rb"):
        assert kind_of(code_file) == "code", code_file
    for test_file in ("test_a.py", "a_test.py", "a.test.js", "tests/x.py", "test/a.py", "a.tests.js"):
        assert kind_of(test_file) == "test", test_file

def test_mixed_absolute_and_relative_paths_do_not_crash():
    diff = ("diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n+x\n"
            + "diff --git a//etc/notes.py b//etc/notes.py\n--- a//etc/notes.py\n+++ b//etc/notes.py\n@@ -1 +1 @@\n+y\n")
    msg = suggest(diff)
    assert "2 files" in msg and len(msg) <= 72

def test_cli_stdin_bytes_with_non_utf8(monkeypatch, capsys):
    class _FakeStdin:
        def __init__(self, data): self.buffer = __import__("io").BytesIO(data)
        def isatty(self): return False
    raw = d("app.py", adds=("# caf\xe9",)).encode("latin-1")
    monkeypatch.setattr("sys.stdin", _FakeStdin(raw))
    assert main([]) == 0
    assert capsys.readouterr().out != ""

def test_cli_stdin_still_works_with_text_stream(monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO(d("app.py")))
    assert main([]) == 0
    assert capsys.readouterr().out.startswith(("feat", "fix"))

# --- diff file argument (0.3.0) ---
from commitmsg import read_diff_file

def test_read_diff_file(tmp_path):
    p = tmp_path / "d.diff"
    p.write_text(d("app.py", new=True), encoding="utf-8")
    assert read_diff_file(str(p)).startswith("diff --git")

def test_cli_reads_a_diff_file(tmp_path, capsys):
    p = tmp_path / "d.diff"
    p.write_text(d("README.md"), encoding="utf-8")
    assert main([str(p)]) == 0
    assert capsys.readouterr().out.startswith("docs")

def test_cli_diff_file_with_bom(tmp_path, capsys):
    p = tmp_path / "d.diff"
    p.write_bytes(b"\xef\xbb\xbf" + d("app.py", new=True).encode("utf-8"))
    assert main([str(p)]) == 0
    assert capsys.readouterr().out.startswith("feat")

def test_cli_diff_file_with_non_utf8_bytes(tmp_path, capsys):
    p = tmp_path / "d.diff"
    p.write_bytes(d("app.py", adds=("# caf\xe9",)).encode("latin-1"))
    assert main([str(p)]) == 0
    assert capsys.readouterr().out.startswith(("feat", "fix"))

def test_cli_diff_file_crlf(tmp_path, capsys):
    p = tmp_path / "d.diff"
    p.write_text(d("app.py").replace("\n", "\r\n"), encoding="utf-8")
    assert main([str(p)]) == 0
    assert capsys.readouterr().out.startswith(("feat", "fix"))

def test_cli_missing_diff_file_is_clean(tmp_path, capsys):
    rc = main([str(tmp_path / "nope.diff")])
    err = capsys.readouterr().err
    assert rc == 2 and "no such file" in err and err.startswith("commitmsg: ") and "Traceback" not in err

def test_cli_directory_is_clean(tmp_path, capsys):
    rc = main([str(tmp_path)])
    err = capsys.readouterr().err
    assert rc == 2 and "is a directory" in err and "Traceback" not in err

def test_cli_file_and_staged_conflict(tmp_path, capsys):
    p = tmp_path / "d.diff"
    p.write_text(d("app.py"), encoding="utf-8")
    rc = main([str(p), "--staged"])
    err = capsys.readouterr().err
    assert rc == 2 and "--staged cannot be combined" in err

def test_cli_file_wins_over_piped_stdin(tmp_path, monkeypatch, capsys):
    import io
    p = tmp_path / "d.diff"
    p.write_text(d("README.md"), encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO(d("app.py")))
    assert main([str(p)]) == 0
    assert capsys.readouterr().out.startswith("docs")

def test_cli_git_missing_is_clean(monkeypatch, capsys):
    class _Tty:
        def isatty(self): return True
    monkeypatch.setattr("sys.stdin", _Tty())
    def boom(*a, **k): raise FileNotFoundError(2, "No such file or directory", "git")
    monkeypatch.setattr("commitmsg.subprocess.run", boom)
    rc = main([])
    err = capsys.readouterr().err
    assert rc == 2 and "git is not installed" in err and "Traceback" not in err

def test_cli_help_lists_file_argument(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "diff file to read" in capsys.readouterr().out
