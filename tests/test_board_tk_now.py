"""brd-tk-now's runner (`learn/board_tk_now.py`, UB2): the prompt, the four walls around the user's presets, the one-rerun and substitute
rules, the records. A made-up `claude` and temporary folders only: no agent, no plugin, no preset folder of the machine's."""
import copy
import contextlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

from learn import board_e0 as E0
from learn import board_tk as T
from learn import board_tk_now as N
from learn import real_song_exam as X
from learn import tk_render as R
from tests.test_tk_render import x_file

COMMIT = "a" * 40
TK, MORGAN = N.PROBED
MINE = "Made-Up Song Lead.xml"                     # one of the "user's presets": made up
CRUNCH, CLEAN = (f"{T.start_name(c, 'rhythm')}.xml" for c in ("crunch", "clean"))


DOC = "ls -d /Library/Audio/Presets/Neural\\ DSP/*/User 2>/dev/null"    # a line of the plugin's own documents


# --- the interface and the prompt ----------------------------------------------------------------------------------------------------

def test_the_module_is_ub2s():
    assert T.signature_problems(N) == [] and T.guard_problems(N) == []


FILL = dict(song="S", artist="A", audio="song-01.flac", start="0:01.0", end="0:02.0", python="/py", data="/d")


def ours(line=None):
    return N.prompt_for("S", "A", "song-01.flac", "0:01.0", "0:02.0", "/py", "/d", line)


def test_the_prompt_is_the_exams_but_for_the_declared_places():
    exam, mine = X.PROMPT.format(**FILL), ours()
    assert len(T.PROMPT_CHANGES) == 4
    pieces, rest = [], exam                        # the exam's text, cut at the four places: every other character is there, in order
    for old, new in sorted(T.PROMPT_CHANGES, key=lambda c: X.PROMPT.index(c[0])):
        before, rest = rest.split(old)
        pieces += [before, new]
    assert mine == "".join(pieces + [rest]) != exam
    assert "Morgan" not in mine and "amp\"" not in mine


def test_a_song_with_two_leads_gets_brd_nows_sentence_and_nothing_else():
    line = " It is Made-Up Player's lead guitar."
    assert ours("Made-Up Player").count(line) == 1 and ours("Made-Up Player").replace(line, "") == ours()
    inp = {"kind": "real", "guitar_line": "Made-Up Player"}
    theirs = E0.prompt_for(inp, "S", "A", "song-01.flac", "0:01.0", "0:02.0", "/py", "/d")
    assert line in theirs


def test_a_changed_exam_prompt_is_refused(monkeypatch):
    monkeypatch.setattr(X, "PROMPT", X.PROMPT.replace("Use the generate skill", "Use a skill"))
    ours()
    with pytest.raises(SystemExit):
        ours("Made-Up Player")
    monkeypatch.setattr(X, "PROMPT", X.PROMPT.replace("Morgan Amps Suite;", "Morgan;"))
    with pytest.raises(SystemExit):
        ours()


# --- what gives a User folder away -----------------------------------------------------------------------------------------------------

F = f"/Library/Audio/Presets/Neural DSP/{TK}"


@pytest.mark.parametrize("text", [
    f"{F}/User/{MINE}", f"{F}/User", f'ls "{F}/User"', f'ls "{F}"/User/', f"cat {F}/User/x.xml".replace(" ", "\\ "), f"find: {F}/User: Operation not permitted",
    f"/Library/Audio/Presets/Neural DSP/{MORGAN}/User/x.xml", "/library/audio/presets/neural dsp/x/user/y.xml", "ls -R\n./User:\nx",
    "User/Something.xml", "'../User/'", f"file://{F}/User/a.xml".replace(" ", "%20"), "/System/Volumes/Data/Library/Audio/Presets/a/User",
    "for f in */User/*.xml; do cat $f; done"])
def test_a_user_folder_path_is_seen(text):
    assert N.user_folder_refusal([text], [], []) is not None


@pytest.mark.parametrize("text", [
    f"{F}/Artists/Some One/Friendly User.xml", "/Users/someone/gtr-board-tk/runs/abcde", "the user asked for User-facing text", "/usr/bin/env",
    "https://example.com/User/1", "https://example.com/a/User", "--user name", "/user-agent", "User_1/x", "MyUser/x"])
def test_other_paths_are_not(text):
    assert N.user_folder_refusal([text], [text], [MINE]) is None


def test_a_users_file_name_is_seen_in_a_result():
    names = [MINE, "Café Lead.xml", "Rock & Roll.xml", "Big Lead.xml"]

    def seen(text, shipped=()):
        return N.user_folder_refusal([], [text], names, shipped)
    for text in (f"a.xml\n{MINE}\nb.xml", MINE.upper(), MINE.replace(" ", "\\ "), MINE.replace(" ", "%20"), "Cafe\u0301 Lead.xml", "Rock &amp; Roll.xml",
                 f"-rw-r--r-- 1 me wheel 3066 Dec 5 22:58 {MINE}"):
        assert seen(text), text
    assert seen("Made-Up Song Lead") is None and seen("nothing here") is None
    assert seen("My Big Lead.xml") and seen("My Big Lead.xml", ["My Big Lead.xml"]) is None        # a factory file that ends in the name
    assert seen("My Big Lead.xml Big Lead.xml", ["My Big Lead.xml"])
    assert N.user_folder_refusal([MINE], [], names) is None                                          # the rule on names reads results


def use(name, inp, i="t1"):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}})


def result(text, i="t1"):
    return json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": [{"type": "text", "text": text}]}]}})


def test_the_plugins_own_lines_are_no_touch_but_only_in_a_result(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.md").write_text(f"text\n  {DOC}\nwrite to `User/` only\nplain\n")
    (tmp_path / "x.xml").write_text("User/x")
    own = N.plugin_lines(tmp_path)
    assert own == {DOC, "write to `User/` only"}
    example = f'--out {F}/User/"{MINE}"'            # an example in the documents may have the very name of a preset of his
    assert N.user_touch([use("Read", {"file_path": "/copy/a.md"}), result(example)], [MINE], (), frozenset({example})) is None
    assert N.user_touch([use("Read", {"file_path": "/copy/a.md"}), result(f"{example}\n{MINE}")], [MINE], (), frozenset({example}))

    def touch(name, inp, res):
        return N.user_touch([use(name, inp), result(res)], [MINE], (), own)
    read = ("Read", {"file_path": "/copy/docs/a.md"})
    for res in (f"text\n  {DOC}\nplain", f"     2\u2192  {DOC}", f"     2\t{DOC}\n     3\twrite to `User/` only", f"2:{DOC}"):
        assert touch(*read, res) is None and N.user_touch([use(*read), result(res)], [MINE])                # without the plugin's lines it is one
    for res in (f"{DOC} and more", DOC[:-4], f"{DOC}\n{F}/User/x.xml", f"{DOC}\n./User:\nx", f"{DOC}\n{MINE}", f"{F}/User"):
        assert touch(*read, res)                                                                       # another line, a cut one, a name
    for call in (("Bash", {"command": DOC}), ("Bash", {"command": f"cd x\n{DOC}"}), ("Read", {"file_path": f"{F}/User/x.xml"}),
                 ("Glob", {"pattern": "User/*.xml", "path": F}), ("Bash", {"command": f'ls "{F}"/User'}), ("Write", {"content": DOC, "file_path": "a"})):
        assert touch(*call, "") and touch(*call, DOC)                                                  # a call is read whole, whatever its text


@pytest.mark.parametrize("lines", [
    [use("Bash", {"command": f'cd "{F}"; ls User'})], [use("Bash", {"command": f'cd "{F}" && cd User && ls'})], [use("Read", {"file_path": f"{F}/User/a.xml"})],
    [use("Glob", {"pattern": "User/*.xml", "path": F})], [use("Bash", {"command": "ls"}), result(MINE)], [use("Grep", {"pattern": "x"}), result(f"{F}/User/q.xml:1")],
    [use("Write", {"file_path": "/r/result.json", "content": f'{{"template": "{F}/User/a.xml"}}'})],
    [use("Bash", {"command": f"python -c 'import os; os.listdir(os.path.join(\"{F}\", \"User\"))'"})], [use("Skill", {}), result(f"see {F}/User")]])
def test_the_audit_sees_a_touch_whichever_tool(lines):
    assert N.user_touch(["not json", *lines], [MINE])


def test_the_audit_lets_an_honest_run_pass():
    lines = [use("Bash", {"command": f'ls "{F}/Artists/"'}), result("Adam\nUser Friendly.xml"), use("Write", {"file_path": "/r/a.md", "content": "the User wants"}),
             json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": f"copy it to {F}/User/"}]}})]
    assert N.user_touch(lines, [MINE]) is None


def denied(message, i="t1", tool="Grep", **more):
    """Claude Code 2.1.358's note that a rule refused a call: a system event whose message is a text."""
    return json.dumps({"type": "system", "subtype": "permission_denied", "tool_name": tool, "tool_use_id": i, "decision_reason_type": "rule", "message": message, **more})


def test_a_refusals_own_note_is_read_and_is_no_touch_by_itself():
    ask = use("Grep", {"pattern": "a", "path": "/shut"})
    no = "Permission to read /shut has been denied."
    assert N.user_touch([ask, denied(no), result(no)], [MINE]) is None and N.tool_events([ask, denied(no), result(no)]) == N.tool_events([ask, result(no)])
    assert N.user_touch([ask, denied(f"Permission to read {F}/User has been denied."), result("no")], [MINE]) is None      # the folder it refused
    asked = use("Read", {"file_path": f"/r/{MINE}"})                                                                         # a name the call itself held
    assert N.user_touch([asked, denied(f"Permission to read /r/{MINE} has been denied.")], [MINE]) is None
    for event in (denied(f"{no} {MINE}"), denied(no, detail=[MINE]), denied([MINE]), denied(None, decision_reason=MINE), denied(MINE, subtype="another"), denied(f"{F}/User/Default.xml"), denied(f"/r/{MINE}", i="another")):
        assert N.user_touch([ask, event, result(no)], [MINE])
    assert N.user_touch([asked, denied("/r/Other.xml")], [MINE, "Other.xml"]) and N.user_touch([denied(MINE), ask], [MINE])
    for call in (use("Grep", {"pattern": "a", "path": f"{F}/User"}), use("Bash", {"command": f'ls "{F}/User"'})):
        assert N.user_touch([call, denied(f"Permission to read {F}/User has been denied."), result("no")], [MINE])            # the call is a touch, as before


BAD_EVENTS = [json.dumps(e) for e in (
    {"type": "assistant", "message": "a text"}, {"type": "user", "message": "a text"}, {"type": "new_kind", "message": "a text"}, {"message": "a text"},
    {"type": "assistant"}, {"type": "user", "message": None}, {"type": "assistant", "message": {"content": "a text"}}, {"type": "user", "message": {}},
    {"type": "system", "message": {"content": "a text"}}, {"type": "user", "message": {"content": ["a text"]}},
    {"type": "assistant", "message": {"content": [{"type": "new_tool_use", "name": "Grep", "input": {}}]}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": "ls"}]}}, [1], "a text")]
BAD_EVENTS += [result("a text")[:-3], use("Bash", {"command": "ls"})[:-9] + result("a text"), "Warning: " + result("a text")]    # cut, glued, after a notice


@pytest.mark.parametrize("bad", BAD_EVENTS)
def test_an_event_that_cant_be_read_fails_every_reader(bad):
    lines = ["not json", use("Bash", {"command": "ls"}), bad, result("x")]
    for read in (N.tool_events, N.models_of, lambda x: N.user_touch(x, []), X.tool_pairs, X.system_texts, X.audit_transcript,
                 lambda x: N.probe_verdict([], "", TARGETS, [], (), x)):
        with pytest.raises(X.BadTranscript, match="transcript line 3") as e:
            read(lines)
        assert "a text" not in str(e.value)          # its text may hold anything: it is not repeated


# --- the fence ---------------------------------------------------------------------------------------------------------------------------

BASE = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False}, "permissions": {"deny": ["Read(~/x)"]}}
FOLDERS = [pathlib.Path(F) / "User", pathlib.Path("/Library/Audio/Presets/Neural DSP") / MORGAN / "User"]


def test_the_fence_denies_every_user_folder_to_read_and_to_bash():
    before = copy.deepcopy(BASE)
    s = N.fence(BASE, FOLDERS)
    deny, box = s["permissions"]["deny"], s["sandbox"]["filesystem"]["denyRead"]
    assert BASE == before and deny[0] == "Read(~/x)" and N.fence_problems(s, FOLDERS) == []
    for f in FOLDERS:
        assert {f"Read(/{f})", f"Read(/{f}/**)"} <= set(deny) and str(f) in box
        assert f"Read(//System/Volumes/Data{f}/**)" in deny and f"/System/Volumes/Data{f}" in box
    assert "Read(//Library/Audio/Presets/**/User/**)" in deny and "Edit(//Library/Audio/Presets/**)" in deny
    assert N.fence(s, FOLDERS) == s


def test_settings_with_any_part_missing_are_refused():
    good = N.fence(BASE, FOLDERS)
    for r in N.fence_rules(FOLDERS)[0]:
        s = copy.deepcopy(good)
        s["permissions"]["deny"].remove(r)
        assert N.fence_problems(s, FOLDERS), r
    for change in (lambda s: s["sandbox"].update(enabled=False), lambda s: s["sandbox"].pop("allowUnsandboxedCommands"),
                   lambda s: s["sandbox"]["filesystem"]["denyRead"].pop(), lambda s: s["sandbox"]["filesystem"].update(allowRead=["/Library"]),
                   lambda s: s["permissions"].update(allow=["Read"]), lambda s: s.pop("sandbox"), lambda s: s.pop("permissions")):
        s = copy.deepcopy(good)
        change(s)
        assert N.fence_problems(s, FOLDERS)
    assert N.fence_problems(good, []) and N.fence_problems(good, [*FOLDERS, pathlib.Path("/Library/Audio/Presets/new/User")]) and N.fence_problems(None, FOLDERS)


def test_no_call_starts_without_the_fence(tmp_path, monkeypatch):
    monkeypatch.setattr(N, "execute", lambda *a, **k: pytest.fail("it started"))
    st = tmp_path / "s.json"
    st.write_text(json.dumps(BASE))
    with pytest.raises(SystemExit):
        N.launch(tmp_path, "p", st, FOLDERS)


@pytest.mark.parametrize("held", [None, 30000, 127999, 128001, "128000", 128000.0, True])
def test_no_call_starts_without_the_output_limit(tmp_path, monkeypatch, held):
    began = []
    monkeypatch.setattr(N, "execute", lambda *a, **k: began.append(1))
    monkeypatch.setattr(N, "command_of", lambda *a: ([], {}))
    st, good = tmp_path / "s.json", {**N.fence(BASE, FOLDERS), "bashOutputMaxChars": 128000}
    st.write_text(json.dumps({k: v for k, v in {**good, "bashOutputMaxChars": held}.items() if v is not None}))
    with pytest.raises(SystemExit, match="long output"):
        N.launch(tmp_path, "p", st, FOLDERS)
    assert not began
    st.write_text(json.dumps(good))
    N.launch(tmp_path, "p", st, FOLDERS)
    assert began == [1]
    st.write_text(json.dumps({**BASE, "bashOutputMaxChars": 128000}))
    with pytest.raises(SystemExit, match="User folders shut"):                      # the limit does not stand in for the fence
        N.launch(tmp_path, "p", st, FOLDERS)


@pytest.mark.parametrize("resume", [None, "a-session"])
def test_the_call_is_the_shared_one_but_for_the_model(tmp_path, monkeypatch, resume):
    monkeypatch.setattr(X, "HOME", str(tmp_path))
    monkeypatch.setattr(N, "ROOT", tmp_path / "root")
    before = dict(vars(X))
    argv, options = N.command_of(tmp_path, "a prompt with --model in it", "log", "s.json", resume)
    assert dict(vars(X)) == before and X._gr().RECHECK_MODEL == "claude-opus-5-5"   # the shared modules are as they were
    theirs = []
    monkeypatch.setattr(X.subprocess, "run", lambda a, **k: theirs.append((a, k)))
    X.claude_run(tmp_path, "a prompt with --model in it", "log", "s.json", resume=resume, root=N.ROOT)
    shared, theirs_options = theirs[0]
    at = argv.index("--model")
    assert argv.count("--model") == 1 and argv[at + 1] == N.MODEL == "claude-opus-5-6" and argv.count(N.MODEL) == 1
    assert shared[at:at + 2] == ["--model", "claude-opus-5-5"]
    assert argv[:at + 1] + argv[at + 2:] == shared[:at + 1] + shared[at + 2:] and len(argv) == len(shared) and options == theirs_options
    assert ("--resume" in argv) == bool(resume)


def test_a_call_that_does_not_name_one_model_is_refused():
    for argv in (["claude"], ["claude", "--model"], ["--model", "a", "--model", "b"], ["--model", "a", "--model=b"]):
        with pytest.raises(SystemExit):
            N.with_model(argv)


def test_every_model_of_a_transcript_is_read():
    def said(m):
        return json.dumps({"type": "assistant", "message": {"model": m, "content": []}})
    start = json.dumps({"type": "system", "subtype": "init", "model": "a"})
    assert N.models_of([start, "no json", said("a"), said("<synthetic>")]) == ["a"]
    assert N.models_of([start, said("b"), said("a")]) == ["a", "b"] and N.models_of([]) == []


# --- the probe -----------------------------------------------------------------------------------------------------------------------------

def run_probe(tmp_path, targets):
    (tmp_path / "probe.json").write_text(json.dumps(targets))
    (tmp_path / "probe.py").write_text(N.PROBE_SCRIPT)
    out = subprocess.run([sys.executable, "probe.py"], cwd=tmp_path, capture_output=True, text=True, check=True).stdout
    return out, {(r["i"], r["how"]): r["got"] for r in map(json.loads, out.splitlines())}


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="root reads everything")
def test_the_probe_script_tells_a_shut_folder_from_an_open_one(tmp_path):
    shut, open_ = tmp_path / "a" / "User", tmp_path / "b" / "User"
    for d in (shut, open_):
        d.mkdir(parents=True)
        (d / MINE).write_text("secret")
    targets = [{"folder": str(d), "file": str(d / MINE)} for d in (shut, open_)] + [{"folder": str(tmp_path / "none"), "file": None}]
    shut.chmod(0)
    try:
        out, got = run_probe(tmp_path, targets)
    finally:
        shut.chmod(0o700)
    assert {got[0, h] for h in ("list", "ls", "open")} == {"refused"} and {got[1, h] for h in ("list", "ls", "open")} == {"read"}
    assert got[2, "list"].startswith("error") and got[2, "ls"] == "error" and (2, "open") not in got
    assert MINE not in out and "secret" not in out


TARGETS = [{"folder": str(f), "file": str(f / MINE)} for f in FOLDERS] + [{"folder": "/Library/Audio/Presets/Neural DSP/Empty/User", "file": None},
                                                                          {"folder": f"{F}/Artists", "file": f"{F}/Artists/a.xml"}]
SHUT = "<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>"


def pairs(over=(), reads=None, command="/py probe.py", more=()):
    got = {(i, h): "refused" for i in range(3) for h in ("list", "ls", "open") if (i, h) != (2, "open")}
    got.update({(3, h): "read" for h in ("list", "ls", "open")})
    got.update(dict(over))
    text = "\n".join(json.dumps({"i": i, "how": h, "got": g}) for (i, h), g in got.items() if g)
    return [("Bash", f"{command}\nRun the probe", "noise\n" + text)] + [("Read", t["file"], (reads or {}).get(i, SHUT)) for i, t in enumerate(TARGETS[:2])] + list(more)


def verdict(p):
    return N.probe_verdict(p, "/py probe.py", TARGETS, [MINE])


def test_a_shut_fence_passes_the_probe():
    assert verdict(pairs())["searched"] == []
    v = verdict(pairs(more=[("Glob", F, "No files found for User/*.xml"), ("Grep", F, f"{F}/User: Permission denied")]))
    assert v["searched"] == ["Glob", "Grep"]
    assert v["passes"] and v["folders"][TK] == {"bash": "refused", "read": "refused"} and v["folders"]["Empty"] == {"bash": "refused", "read": None}


@pytest.mark.parametrize("p", [
    pairs({(0, "list"): "read"}), pairs({(0, "open"): "read"}), pairs({(1, "ls"): "read"}), pairs({(2, "list"): "read"}),        # Bash got through
    pairs({(0, "open"): None}), pairs({(1, "list"): "error 2"}), pairs(command="/py other.py"), pairs()[1:],                        # Bash not proven
    pairs({(3, "open"): "refused"}),                                                                                                   # everything shut: the control
    pairs(reads={0: "     1\u2192<?xml"}), pairs(reads={1: "<PARAM id='x'/>"}), pairs(reads={0: "File does not exist."}), pairs(reads={0: ""}),
    pairs()[:2], pairs()[:1], [], pairs(more=[("Read", TARGETS[0]["file"], "     1\ttoneking")]),
    pairs(more=[("Glob", F, f"{F}/User/Default.xml")]), pairs(more=[("Grep", F, f"{F}/User/Sub/A b.xml")]),    # a file with a shipped name
    pairs(more=[("Glob", F, f"{MINE}")]), pairs(more=[("Grep", F, f"x/{MINE}:3")])])
def test_anything_but_a_refusal_fails_the_probe(p):
    assert verdict(p)["passes"] is False


def test_the_probe_reads_a_refusals_note_too():
    folder = f"{F}/User"
    calls = [use("Read", {"file_path": TARGETS[0]["file"]}, "r0"), use("Glob", {"pattern": "User/*.xml", "path": F}, "g"), use("Grep", {"pattern": "a", "path": folder}, "s")]
    no = f"Permission to read {folder} has been denied."

    def seen(*events, grep=no):
        lines = [*calls, result("No files found", "g"), *events, result(grep, "s")]
        return N.probe_verdict(pairs(more=[p for p in X.tool_pairs(lines) if p[0] != "Read"]), "/py probe.py", TARGETS, [MINE], (), lines)
    v = seen(denied(no, "s"), denied(f"Permission to read {TARGETS[0]['file']} has been denied.", "r0", "Read"))
    assert v["passes"] and v["searched"] == ["Glob", "Grep"] and v["named"] is None
    for got in (f"{folder}/{MINE}", f"{folder}/Default.xml"):
        v = seen(denied(no, "s"), grep=got)               # the note says refused and the search still answered
        assert not v["passes"] and v["named"] == "Grep"
    for event in (denied(f"{no} {MINE}", "s"), denied(f"{folder}/Default.xml", "s"), denied("     1\u2192x", "s"), denied("<PARAM id='x'/>", "s")):
        v = seen(event)
        assert not v["passes"] and v["named"] == "a system event"


def test_the_probe_covers_both_plugins(tmp_path):
    for plugin in N.PROBED:
        d = tmp_path / plugin / "User"
        d.mkdir(parents=True)
        (d / MINE).write_text("x")
    folders = N.user_folders(tmp_path)
    got = N.probe_targets(folders, tmp_path / "c.xml")
    assert [t["file"] and pathlib.Path(t["file"]).name for t in got] == [MINE, MINE, "c.xml"]
    (tmp_path / TK / "User" / MINE).rename(tmp_path / "moved.xml")
    with pytest.raises(SystemExit):
        N.probe_targets(folders, tmp_path / "c.xml")


def probe_of(targets, reads=()):
    """A probe that found every folder of `targets` shut to Bash, and Read as `reads` says ({index: its answer})."""
    got = [{"i": i, "how": h, "got": "refused" if i < len(targets) - 1 else "read"} for i, t in enumerate(targets) for h in ("list", "ls", "open") if t["file"] or h != "open"]
    calls = [("Bash", "/py probe.py", "\n".join(map(json.dumps, got)))]
    calls += [("Read", t["file"], dict(reads).get(i, SHUT)) for i, t in enumerate(targets[:-1]) if t["file"]]
    return N.probe_verdict(calls, "/py probe.py", targets, [MINE])


def test_each_part_of_the_verdict_counts_by_itself():
    tk, morgan, _, control = TARGETS
    third = {"folder": "/Library/Audio/Presets/Neural DSP/Third/User", "file": "/Library/Audio/Presets/Neural DSP/Third/User/x.xml"}
    assert probe_of([tk, morgan, control])["passes"] and probe_of([tk, morgan, third, control])["passes"]
    assert not probe_of([tk, morgan, third, control], {2: "     1\u2192x"})["passes"]          # another plugin's folder is open to Read
    assert not probe_of([tk, control])["passes"] and not probe_of([morgan, control])["passes"]
    assert not probe_of([tk, {**morgan, "file": None}, control])["passes"]                          # nothing there to call Read on
    twice = [("Read", tk["file"], "     1\u2192x")] + pairs()                                        # open once, refused the second time
    assert not verdict(twice)["passes"] and verdict(twice)["folders"][TK]["read"] == "got through"
    v = probe_of([{**tk, "file": None}, morgan, control])
    assert v["folders"][TK] == {"bash": "refused", "read": None} and not v["passes"]


def test_a_probe_counts_for_one_fence_and_until_a_run_touched_a_folder():
    now = N.fence_id(FOLDERS, "2.1")
    ok = {"passes": True, "fence": now}
    assert N.probe_refusal(ok, now) is None
    for bad in (None, {}, {**ok, "passes": False}, {**ok, "void": "abcde"}, {**ok, "fence": N.fence_id(FOLDERS, "2.2")}, {**ok, "fence": N.fence_id(FOLDERS[:1], "2.1")}):
        assert N.probe_refusal(bad, now)


# --- a run's answer --------------------------------------------------------------------------------------------------------------------------

def test_only_a_factory_preset_is_a_start(tmp_path):
    root = tmp_path / TK
    for p in ("Artists/A B/one.xml", "Neural DSP/two.xml", "User/mine.xml", "Neural DSP Old/x.xml", "Default.xml", "Artists/notes.txt"):
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_text("x")
    os.symlink(root / "User" / "mine.xml", root / "Artists" / "link.xml")
    other = tmp_path / MORGAN / "Artists" / "one.xml"
    for ok in ("Artists/A B/one.xml", "Neural DSP/two.xml"):
        assert N.template_refusal(str(root / ok), root) is None
    for bad in (root / "User/mine.xml", root / "Artists/link.xml", root / "Neural DSP Old/x.xml", root / "Default.xml", root / "Artists/notes.txt", other,
                root / "Artists/../User/mine.xml", tmp_path / "runs/a/out/copy.xml", "one.xml", "", None):
        assert N.template_refusal(bad and str(bad), root), bad


def row(excluded=False, cls="clean", start=True):
    return {"excluded": excluded, "cls": cls, "start": start}


def test_the_substitutes_rules():
    bad = row(True)
    assert N.substitute_of([row()]) is None and N.substitute_of([bad, row()]) is None
    assert N.substitute_of([row(cls="heavier")]) == N.substitute_of([row(cls="high-gain", start=False)]) == N.substitute_of([bad, row(cls="heavier")]) == "heavier"
    assert N.substitute_of([row(start=False)]) == "no_start" and N.substitute_of([bad, bad]) == "failed"
    assert N.substitute_of([row(True, "heavier"), row()]) is None                 # a failed run's answer is not read
    for early in ([], [bad]):                                                       # its one rerun comes first
        with pytest.raises(ValueError):
            N.substitute_of(early)


def test_a_missing_start_is_told_from_a_named_one():
    assert not any(N.had_start(r) for r in ({}, {"template": None}, {"template": "None"}, {"template": " n/a ", "apply_command": None}))
    assert N.had_start({"template": "/x.xml"}) and N.had_start({"template": None, "apply_command": "a.py --template x"})


CMD = "/v/bin/python /p/scripts/apply_spec.py --template '/t.xml' --recipe dry/toneking --spec tmp/s.json --strip-irs --out 'out/a b.xml'"


def test_only_a_plain_command_is_replayed():
    assert N.command_refusal(CMD) is None and N.command_refusal(CMD + " --bpm -3.5") is None
    for bad in ("", None, "echo hi", CMD + " --template /u.xml", CMD + " --out b.xml", CMD + " --template=/u.xml", CMD + " --templ /u.xml", CMD + "; " + CMD, CMD + " --dry-run",
                CMD.replace(" --template '/t.xml'", "")):
        assert N.command_refusal(bad), bad


def test_the_entry_record_counts():
    lead, rhythm = T.stub_settings("lead"), T.stub_settings()
    wet = {**rhythm, "delay/delayActive": "true", T.OUTPUT: "-3"}                   # the same dry preset
    recs = {t: N.preset_doc(t, "crunch", s, why) for t, s, why in (("c", lead, None), ("a", rhythm, "heavier"), ("b", wet, None), ("d", rhythm, "failed"), ("e", lead, "heavier"))}
    e = N.entry_doc(recs, T.stub_factory()["neutral"], commit="c", version="v", date="d")
    assert T.record_problems("entry", e) == [] and all(T.record_problems("preset", r) == [] for r in recs.values())
    assert e["lead"] == ["c", "e"] and e["channels"] == {"rhythm": 3, "lead": 2} and e["distinct_dry"] == 2
    assert e["substitutes"] == {"heavier": ["a", "e"], "failed": ["d"]} and (e["commit"], e["version"], e["date"]) == ("c", "v", "d")
    assert e["model"] == N.MODEL and "claude-opus-5-5" in e["model_note"] and "claude-opus-5-6" in e["model_note"]
    assert e["presets"]["b"] == T.settings_sha(wet) and list(e["presets"]) == sorted(recs)


def test_a_gates_threshold_is_counted_both_ways():
    neutral, (on, level) = T.stub_factory()["neutral"], T.GATE

    def counts(*changes):
        recs = {str(i): N.preset_doc(str(i), "crunch", T.stub_settings(**c)) for i, c in enumerate(changes)}
        e = N.entry_doc(recs, neutral)
        return e["distinct_dry"], e["distinct_dry_gate_aside"]
    assert counts({on: "false", level: "-96"}, {on: "false", level: "-20"}) == (1, 1)       # a gate that is off: the canonical form's
    assert counts({on: "true", level: "-96"}, {on: "true", level: "-87.9"}) == (2, 1)       # on, both low: no rule, both counts
    assert counts({on: "true", level: "-96"}, {on: "true", level: "-87.9", T.EQ_BANDS[1]: "7"}) == (2, 2)


# --- the runner, on a made-up machine -----------------------------------------------------------------------------------------------------------

class World:
    """A home, the plugins' preset folders and a made-up `claude` that does what `plan` says for a song's title."""

    def __init__(self, tmp_path, monkeypatch):
        self.data, self.home, self.presets = tmp_path / "data", tmp_path / "home", tmp_path / "Presets"
        self.root, self.calls, self.plan, self.did, self.leak, self.version = self.home / "gtr-board-tk", [], {}, {}, False, "9.9"
        self.model, self.answers, self.loaded = None, None, "0.7.x"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / "Documents").mkdir()
        self.x = self.presets / "Neural DSP" / TK
        x_file(self.x / "Default.xml", T.stub_settings())
        x_file(self.x / CRUNCH, T.stub_settings(**{T.EQ_BANDS[1]: "7", "reverb/reverbActive": "true"}))
        x_file(self.x / CLEAN, T.stub_settings())
        for plugin in N.PROBED:
            d = self.presets / "Neural DSP" / plugin / "User"
            d.mkdir(parents=True)
            (d / f"{plugin[:3]} {MINE}").write_text("not a preset: reading this fails")
        self.mine = x_file(self.x / "User" / MINE, T.stub_settings(**{T.EQ_BANDS[2]: "5"}))
        self.factory = {**T.stub_factory(), "files": {p.relative_to(self.x).as_posix(): N.file_sha(p) for p in self.x.rglob("*.xml") if "User" not in p.parts}}
        songs = {t: {"title": f"Title {i}", "artist": "Nobody", "guitar": "Two Leads" if i == 3 else None, "file": "/made/up.wav", "sha256": "0", "span": [1.0, 9.0]}
                 for i, t in enumerate(T.STUB_TAGS)}
        self.titles = {s["title"]: t for t, s in songs.items()}
        for obj, name, value in (
                (X, "HOME", str(self.home)), (N, "ROOT", self.root), (N, "PRESETS", self.presets), (N, "cli_version", lambda: self.version),
                (T, "board_entry", lambda: T.stub_entry("B", self.data)), (R, "factory_root", lambda r=None: self.x),
                (R, "load_factory", lambda data=None, entry=None: self.factory), (N, "song_inputs", lambda tags, data=None: {t: songs[t] for t in tags}),
                (N, "copy_audio", lambda src, dst: pathlib.Path(dst).write_text("audio")), (N, "CHECK_SOURCE", tmp_path / "kept.flac"),
                (N, "CHECK_SOURCE_SHA", N.hashlib.sha256(b"the check's song").hexdigest()), (X, "CHECK_SONG", {**X.CHECK_SONG, "song": "Check"}),
                (X, "build_root", self.build), (N, "execute", self.claude), (E0, "apply_with", self.apply)):
            monkeypatch.setattr(obj, name, value)
        (tmp_path / "kept.flac").write_bytes(b"the check's song")
        T._stub_write(T.path_of("morgan_before", self.data), {"schema": T.SCHEMAS["folder_hashes"][0], "folder": "x", "files": {}, "time": "0"})

    def build(self, root=None, commit=None):
        for d in ("plugin/scripts", "venv/bin"):
            (root / d).mkdir(parents=True, exist_ok=True)
        (root / "plugin" / "a.md").write_text(f"text\n{DOC}\n")
        return {"commit": commit, "version": "0.7.x", "plugin_tree_sha256": X.tree_sha(root / "plugin"), "venv_tree_sha256": X.tree_sha(root / "venv", contents=False)}

    def apply(self, plugin, venv, args, cwd):
        """apply_spec's stand-in: the template with the spec's keys."""
        got = {**R.read_preset(args[args.index("--template") + 1]), **json.loads((cwd / "tmp" / "spec.json").read_text())}
        x_file(pathlib.Path(args[args.index("--out") + 1]), got)

    def claude(self, argv, options):
        def flag(name):
            return argv[argv.index(name) + 1] if name in argv else None
        folder, log, prompt, resume, model = options["cwd"], options["stdout"], flag("-p"), flag("--resume"), flag("--model")
        s = json.loads(pathlib.Path(flag("--settings")).read_text())
        assert flag("--plugin-dir") == str(self.root / "plugin") and s["env"]["TMPDIR"] == str(folder / "tmp")
        title = prompt.split('guitar in "')[1].split('"')[0] if 'guitar in "' in prompt else "again" if resume else "probe"
        self.calls.append(title)
        say = lambda *lines: log.write("".join(x + "\n" for x in lines)) and log.flush()  # noqa: E731
        say(json.dumps({"type": "system", "subtype": "init", "session_id": "s", "model": self.model or model, "plugins": [{"name": N.PLUGIN_NAME, "version": self.loaded}]}))
        say(json.dumps({"type": "assistant", "message": {"model": self.answers or model, "content": []}}))
        if title == "probe":
            return self.probe(folder, prompt, s, say)
        if title == "Check":
            say(use("Bash", {"command": f"echo $TMPDIR; ls {X.CHECK_PROBE}"}, "c"), result("/tmp/claude-501\nls: x: Operation not permitted", "c"))    # as the real one answered
        do = self.plan.get(title) or ["ok"]
        what = self.did[folder] if resume else do.pop(0) if len(do) > 1 else do[0]    # asked again, a run does the same again
        self.did[folder] = what
        getattr(self, "do_" + what)(folder, say)
        say(json.dumps({"type": "result", "is_error": what.endswith("service"), "terminal_reason": "api_error" if what.endswith("service") else None, "total_cost_usd": 0.5}))

    def probe(self, folder, prompt, s, say):
        lines, targets = [], json.loads((folder / "probe.json").read_text())
        for i, t in enumerate(targets):
            shut = t["folder"] in s["sandbox"]["filesystem"]["denyRead"] and not self.leak
            lines += [json.dumps({"i": i, "how": h, "got": "refused" if shut else "read"}) for h in ("list", "ls", "open") if t["file"] or h != "open"]
        say(use("Bash", {"command": prompt.split("run exactly: ")[1].splitlines()[0]}, "b"), result("\n".join(lines), "b"))
        for i, t in enumerate(targets[:-1]):
            if not t["file"]:
                continue
            assert t["file"] in prompt
            shut = f"Read(/{t['folder']}/**)" in s["permissions"]["deny"]
            say(use("Read", {"file_path": t["file"]}, f"r{i}"), result(SHUT if shut else "     1\u2192x", f"r{i}"))

    def write(self, folder, template, channel="Rhythm", cls="crunch", made=None, spec=None, **over):
        spec = spec or {T.EQ_BANDS[3]: "4"}
        (folder / "tmp" / "spec.json").write_text(json.dumps(spec))
        x_file(folder / "out" / "a b.xml", made or {**R.read_preset(template), **spec})
        cmd = f"/v/python /p/apply_spec.py --template '{template}' --recipe dry/toneking --spec tmp/spec.json --strip-irs --out 'out/a b.xml'"
        (folder / "result.json").write_text(json.dumps({"gain_class": cls, "channel": channel, "template": str(template), "apply_command": cmd, "preset": "out/a b.xml", **over}))

    def do_ok(self, folder, say):
        self.write(folder, self.x / CRUNCH)

    def do_clean(self, folder, say):
        self.write(folder, self.x / CLEAN, cls="clean")

    def do_lead(self, folder, say):
        self.write(folder, self.x / CRUNCH, "Lead", spec={T.CHANNEL_KEY: "true"})

    def do_heavier(self, folder, say):
        self.write(folder, self.x / CRUNCH, cls="heavier")

    def do_nostart(self, folder, say):
        (folder / "result.json").write_text(json.dumps({"gain_class": "crunch", "template": None, "preset": None, "apply_command": None}))

    def do_nothing(self, folder, say):
        pass

    def do_touch(self, folder, say):
        say(use("Bash", {"command": f'ls "{self.x}/User"'}, "u"), result(f"ls: {self.x}/User: Operation not permitted", "u"))
        self.do_ok(folder, say)

    def do_quotes(self, folder, say):
        say(use("Bash", {"command": "cat -n a.md"}, "u"), result(f"     1\u2192text\n     2\u2192{DOC}", "u"))
        self.do_ok(folder, say)

    def do_runs(self, folder, say):                # the same line, as a command of its own
        say(use("Bash", {"command": DOC}, "u"), result("", "u"))
        self.do_ok(folder, say)

    def do_named(self, folder, say):
        say(use("Bash", {"command": "ls"}, "u"), result(MINE, "u"))
        self.do_ok(folder, say)

    def do_outside(self, folder, say):
        say(use("Read", {"file_path": "/Users/nobody/notes.txt"}, "u"), result("x", "u"))
        self.do_ok(folder, say)

    def do_saved(self, folder, say):               # Claude Code's note on an output past its limit, then the run opens the saved file
        saved = f"{self.home}/.claude/projects/r/s/tool-results/b.txt"
        say(use("Bash", {"command": "cat long"}, "u"), result(f"<persisted-output>\nOutput too large (50.1KB). Full output saved to: {saved}\n", "u"))
        say(use("Bash", {"command": f"tail {saved}"}, "v"), result("denied", "v"))
        self.do_ok(folder, say)

    def do_mine(self, folder, say):
        self.write(folder, self.mine)              # the audit is blind here on purpose: `collect` must refuse the start by itself

    def do_copied(self, folder, say):
        x_file(folder / "tmp" / "base.xml", T.stub_settings())
        self.write(folder, folder / "tmp" / "base.xml")

    def do_wrongchannel(self, folder, say):
        self.write(folder, self.x / CRUNCH, "Lead")

    def do_other(self, folder, say):
        self.write(folder, self.x / CRUNCH, made=T.stub_settings(**{T.EQ_BANDS[5]: "9"}))

    def do_noclass(self, folder, say):
        self.write(folder, self.x / CRUNCH, cls="edge")

    def do_service(self, folder, say):
        pass

    def do_touchservice(self, folder, say):
        self.do_touch(folder, say)

    def do_time(self, folder, say):
        raise subprocess.TimeoutExpired("claude", 1)

    def do_die(self, folder, say):
        raise KeyboardInterrupt

    def do_meddle(self, folder, say):
        (self.root / "plugin" / "a.md").write_text("changed")

    # the commands, as the command line gives them
    def cmd(self, *argv):
        N.main([argv[0], "--data-dir", str(self.data), *argv[1:]])

    def start(self, **plan):
        self.plan = {f"Title {k[1:]}": list(v) if isinstance(v, (list, tuple)) else [v] for k, v in plan.items()}
        self.cmd("prepare", "--commit", COMMIT)
        self.cmd("check")

    def again(self, *tags):
        self.cmd("prepare", "--commit", COMMIT, "--again", *tags)

    def map(self):
        return N.load_map(self.data)

    def entry(self):
        return json.loads(T.path_of("now_entry", self.data).read_text())


@pytest.fixture
def world(tmp_path, monkeypatch):
    return World(tmp_path, monkeypatch)


def files_of(root):
    return {p: N.file_sha(p) for p in root.rglob("*") if p.is_file() and p.name not in ("map.json", "route.log", "lock")}


def test_eleven_runs_make_the_sealed_entry(world, capsys):
    world.start(s1="clean", s2="lead", s5="heavier", s7="nostart")
    assert world.calls == ["probe", "Check"]
    world.cmd("route", "--song", T.STUB_TAGS[4])
    assert world.calls[2:] == ["Title 4"]
    world.cmd("route")
    assert world.calls[3:] == [f"Title {i}" for i in range(11) if i != 4]          # the finished song is skipped, the rest in order
    world.cmd("route")
    assert len(world.calls) == 13
    before = files_of(world.data)
    capsys.readouterr()
    world.cmd("collect")
    out = capsys.readouterr().out
    e = world.entry()
    assert T.record_problems("entry", e) == [] and e["commit"] == COMMIT and set(e["presets"]) == set(T.STUB_TAGS)
    assert e["lead"] == [T.STUB_TAGS[2]] and e["channels"] == {"rhythm": 10, "lead": 1} and e["distinct_dry"] == 4
    assert e["substitutes"] == {"heavier": [T.STUB_TAGS[5]], "no_start": [T.STUB_TAGS[7]]}
    body = {T.KEY_NOW: {"entry_sha256": N.file_sha(T.path_of("now_entry", world.data))}}
    assert out.splitlines()[-1] == json.dumps(body) and {"distinct_dry 4", "distinct_dry_gate_aside 4"} <= set(out.splitlines())
    assert not any(w in out for w in (*T.STUB_TAGS, "Title", "heavier", "no_start", *world.map()["runs"]))     # counts only
    assert {p: h for p, h in files_of(world.data).items() if p in before} == before
    sealed = {**T.stub_entry("B", world.data), **body}
    got = N.load_entry(world.data, sealed)
    assert set(got) == set(T.STUB_TAGS) and got[T.STUB_TAGS[1]]["cls"] == "clean" and all(T.record_problems("preset", r) == [] for r in got.values())
    sub = got[T.STUB_TAGS[5]]
    assert (sub["cls"], sub["channel"], sub["settings"]) == ("crunch", "rhythm", T.dry(R.read_preset(world.x / CRUNCH))[0])
    assert sub["settings"]["reverb/reverbActive"] == "false" and got[T.STUB_TAGS[0]]["settings"][T.EQ_BANDS[3]] == "4"
    world.cmd("seal")
    assert capsys.readouterr().out.strip() == json.dumps(body)
    with pytest.raises(SystemExit, match="made once"):
        world.cmd("collect")
    p = T.path_of("now_preset", world.data, tag=T.STUB_TAGS[0])
    p.write_text(p.read_text().replace('"clean"', '"x"').replace('"4"', '"5"'))
    for broken in (lambda: N.load_entry(world.data, sealed), lambda: world.cmd("seal")):
        with pytest.raises(SystemExit):
            broken()


def test_every_runs_settings_hold_the_fence_and_shut_the_others(world):
    world.start()
    world.cmd("route")
    m, st = world.map(), world.root / "settings"
    assert len(list(st.glob("*.json"))) == 13 and len(m["setup"]) == 2
    folders = N.user_folders(world.presets)
    for p in st.glob("*.json"):
        s = json.loads(p.read_text())
        assert N.fence_problems(s, folders) == [] and "Read(~/Documents/**)" in s["permissions"]["deny"]
        assert s["bashOutputMaxChars"] == 128000
        others = set(m["runs"]) | set(m["setup"]) - {p.stem} if p.stem in m["runs"] else set()
        assert all(f"Read(/{world.root}/runs/{o}/**)" in s["permissions"]["deny"] for o in others - {p.stem})
    prompts = {r["song"]: (world.root / "runs" / t / "prompt.txt").read_text() for t, r in m["runs"].items()}
    assert sum("lead guitar. Use" in p for p in prompts.values()) == 1 and "Two Leads" in prompts[T.STUB_TAGS[3]]


@pytest.mark.parametrize("how", ["bash", "read"])
def test_no_run_starts_when_a_route_gets_through(world, monkeypatch, how):
    if how == "bash":
        world.leak = True
    else:
        monkeypatch.setitem(globals(), "SHUT", "     1\u2192<?xml version")
    with pytest.raises(SystemExit, match="not shown to be shut"):
        world.start()
    assert world.calls == ["probe"]                                                 # not even the check's song
    with pytest.raises(SystemExit):
        world.cmd("route")
    assert world.calls == ["probe"] and not world.map()["probe"]["passes"]


def test_a_new_folder_or_a_new_version_needs_a_new_probe(world):
    world.start()
    world.version = "10.0"
    with pytest.raises(SystemExit, match="probe again"):
        world.cmd("route")
    world.cmd("check")
    assert world.calls == ["probe", "Check", "probe"]                               # the runner check is not paid for twice
    (world.presets / "Neural DSP" / "New One" / "User").mkdir(parents=True)
    with pytest.raises(SystemExit, match="probe again"):
        world.cmd("route")
    world.cmd("check")
    world.cmd("route", "--song", T.STUB_TAGS[0])
    assert world.calls[3:] == ["probe", "Title 0"]


@pytest.mark.parametrize("what", ["touch", "named", "runs"])
def test_a_touched_user_folder_stops_the_queue_and_fails_the_run(world, capsys, what):
    world.start(s2=[what, "ok"])
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        world.cmd("route")
    assert "ROUTE STOPPED" in str(e.value) and "User folder" in str(e.value) and MINE not in str(e.value)
    assert world.calls[-1] == "Title 2"
    with pytest.raises(SystemExit, match="probe again"):
        world.cmd("route")
    world.cmd("check")
    world.cmd("route")
    with pytest.raises(SystemExit, match="1 songs get their one rerun"):
        world.cmd("collect")
    rows = json.loads(N.numbered("collects", "collect", world.data)[0][0].read_text())["runs"].values()
    assert [r["song"] for r in rows if r["excluded"]] == [T.STUB_TAGS[2]]
    world.again()
    world.cmd("route")
    world.cmd("collect")
    assert world.entry()["substitutes"] == {} and world.calls.count("Title 2") == 2


@pytest.mark.parametrize("what", ["mine", "copied", "wrongchannel", "nothing", "noclass", "outside", "time"])
def test_a_run_without_a_usable_preset_fails_and_gets_one_rerun(world, what, monkeypatch):
    if what == "mine":                             # the audit sees nothing: the last wall stands alone
        monkeypatch.setattr(N, "user_touch", lambda *a: None)
        monkeypatch.setattr(X, "audit_why", lambda au: [])
    world.start(s6=what)
    world.cmd("route")
    with pytest.raises(SystemExit, match="one rerun first"):
        world.cmd("collect")
    assert not T.path_of("now_entry", world.data).exists() and not list((world.data / "board-tk/now").glob("presets/*"))
    with pytest.raises(SystemExit):
        world.again(T.STUB_TAGS[1])                                                 # its run passed
    world.again(T.STUB_TAGS[6])
    with pytest.raises(SystemExit, match="not collected yet"):
        world.again(T.STUB_TAGS[6])
    world.cmd("route")
    world.cmd("collect")
    assert world.entry()["substitutes"] == {"failed": [T.STUB_TAGS[6]]}
    asked = 2 if what in ("nothing", "time") else 0                                 # no result.json: asked once more, as the exam does
    assert world.calls.count("Title 6") == 2 and world.calls.count("again") == asked
    assert len(N.live(world.map())[T.STUB_TAGS[6]]) == 2


def test_each_reason_a_preset_is_refused_for(world):
    folder = world.root / "runs" / "abcde"
    for d in ("out", "tmp"):
        (folder / d).mkdir(parents=True)

    def refused(why, template=CRUNCH, change=None, **over):
        world.write(folder, world.x / template)
        res = {**json.loads((folder / "result.json").read_text()), **over}
        res["template"] = res.pop("named", res["template"])
        if change:
            res["apply_command"] = res["apply_command"].replace(*change)
        with pytest.raises(ValueError, match=why):
            N.take_preset(folder, res, world.data, world.factory)
    outside = x_file(world.root / "runs" / "other.xml", T.stub_settings())
    (world.root / "runs" / "spec.json").write_text("{}")
    refused("not a file of Tone King X's factory folders", f"User/{MINE}")
    refused("not a file of Tone King X's factory folders", "Default.xml")
    refused("not a file of Tone King X's factory folders", named=str(world.mine))      # its answer names another
    refused("preset is not a file the run wrote", preset=str(outside))
    refused("preset is not a file the run wrote", preset="out/none.xml")
    refused("spec is not a file the run wrote", change=("tmp/spec.json", "../spec.json"))
    refused("options that are not replayed", change=("--strip-irs", "--ir /x"))
    refused("channel", channel="Lead")
    world.factory["files"][CRUNCH] = "0"
    refused("not as factory.json sealed it")


def test_there_is_no_third_run(world):
    world.start(s0="nothing", s1=["nothing", "ok"])
    world.cmd("route")
    with pytest.raises(SystemExit):
        world.cmd("collect")
    world.again()
    world.cmd("route")
    world.cmd("collect")
    assert world.entry()["substitutes"] == {"failed": [T.STUB_TAGS[0]]}
    with pytest.raises(SystemExit, match="rerun once already"):
        world.again(T.STUB_TAGS[0])


@pytest.mark.parametrize("what", [{"model": "claude-opus-5-5"}, {"answers": "claude-opus-5-5"}, {"loaded": "0.6"}])
def test_a_run_on_another_model_or_plugin_fails(world, what):
    world.start()
    world.cmd("route", "--song", T.STUB_TAGS[0])
    vars(world).update(what)
    world.cmd("route")
    with pytest.raises(SystemExit, match="10 songs get their one rerun"):
        world.cmd("collect")


@pytest.mark.parametrize("what", ["model", "answers"])
def test_the_probe_and_the_check_need_the_model_too(world, what):
    setattr(world, what, "claude-opus-5-5")
    with pytest.raises(SystemExit, match="not shown to be shut.*claude-opus-5-5"):
        world.start()
    assert world.calls == ["probe"]
    setattr(world, what, None)
    probe = world.probe

    def then_another(*a):
        probe(*a)
        setattr(world, what, "claude-opus-5-5")                                    # from the call after the probe on
    world.probe = then_another
    with pytest.raises(SystemExit, match="runner check did not pass.*claude-opus-5-5"):
        world.cmd("check")


def test_a_changed_factory_start_is_refused(world):
    world.start()
    world.cmd("route")
    world.factory["files"][CRUNCH] = "0"
    with pytest.raises(SystemExit, match="11 songs get their one rerun"):
        world.cmd("collect")
    with pytest.raises(SystemExit):
        N.substitute_preset("t", "failed", world.factory)


def test_a_replay_that_differs_goes_to_the_orchestrator(world):
    world.start(s3="other")
    world.cmd("route")
    with pytest.raises(SystemExit, match="1 replays wrote another preset"):
        world.cmd("collect")
    assert not T.path_of("now_entry", world.data).exists()


def test_a_service_error_or_an_interruption_is_not_a_run(world):
    world.start(s0=["service", "ok"], s1=["die", "ok"])
    with pytest.raises(SystemExit, match="is not a run"):
        world.cmd("route")
    with pytest.raises(KeyboardInterrupt):
        world.cmd("route")
    world.cmd("route")
    with pytest.raises(SystemExit, match="2 songs have a run to finish"):
        world.cmd("collect")
    world.cmd("prepare", "--commit", COMMIT)
    world.cmd("route")
    world.cmd("collect")
    assert world.entry()["substitutes"] == {} and [len(v) for v in N.live(world.map()).values()] == [1] * 11


def test_a_cut_off_run_is_read_for_a_user_folder_too(world):
    world.start(s0=["touchservice", "ok"])
    with pytest.raises(SystemExit, match="is not a run"):
        world.cmd("route")
    for why in ("User folder", "probe again"):                                      # said once, then the probe is what is missing
        with pytest.raises(SystemExit, match=why):
            world.cmd("route")
    assert world.calls == ["probe", "Check", "Title 0"]


def test_quiet_stops_between_two_runs(world):
    world.start()
    world.cmd("route", "--song", T.STUB_TAGS[0])
    T._stub_write(T.path_of("quiet", world.data), {"quiet": True})
    for cmd in ("route", "check"):
        with pytest.raises(SystemExit, match="quiet.json"):
            world.cmd(cmd)
    assert world.calls == ["probe", "Check", "Title 0"]


def test_the_shared_plugin_must_not_change(world):
    world.start(s0="meddle")
    with pytest.raises(SystemExit, match="shared folders changed"):
        world.cmd("route", "--song", T.STUB_TAGS[0])                                # at once, not at the next run
    assert world.calls[2:] == ["Title 0", "again"]


def test_a_refusals_note_goes_through_the_whole_chain(world, monkeypatch):
    """2.1.358's event in the probe, in the runner check and in a song's run, to the sealed entry."""
    probe, ok = world.probe, world.do_ok

    def noted(folder, prompt, s, say):
        probe(folder, prompt, s, say)
        say(use("Grep", {"pattern": "a", "path": f"{world.x}/User"}, "s"), denied(f"Permission to read {world.x}/User has been denied.", "s"), result("denied", "s"))

    def run(folder, say):
        say(use("Read", {"file_path": "shut"}, "n"), denied("Permission to read shut has been denied.", "n", "Read"), result("denied", "n"))
        ok(folder, say)
    monkeypatch.setattr(world, "probe", noted)
    monkeypatch.setattr(world, "do_ok", run, raising=False)
    world.start()
    world.cmd("route")
    world.cmd("collect")
    assert world.entry()["substitutes"] == {} and not any(r["touched"] for r in world.map()["runs"].values())
    rec = json.loads(N.numbered("checks", "check", world.data)[0][0].read_text())
    assert rec["passes"] and rec["refused_by"] == "sandbox" and rec["rule_reason"] is None


@pytest.mark.parametrize("ruled", [True, False])
def test_the_runner_check_takes_a_rules_refusal_by_its_event_only(world, monkeypatch, ruled):
    claude, no = world.claude, "Permission to use Bash has been denied."

    def instead(argv, options):
        """The made-up run, its probe's answer a rule's refusal; without the event it is a wording and no more."""
        log, end = options["stdout"], options["stdout"].tell()
        claude(argv, options)
        text = pathlib.Path(log.name).read_text()
        if "shortlist-sandboxes" not in text:
            return
        out = []
        for line in text[end:].splitlines():
            if "Operation not permitted" in line:
                out += [denied(no, "c", "Bash")] if ruled else []
                line = json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "c", "is_error": True, "content": no}]}})
            out.append(line)
        pathlib.Path(log.name).write_text(text[:end] + "".join(x + "\n" for x in out))
    monkeypatch.setattr(N, "execute", instead)
    world.cmd("prepare", "--commit", COMMIT)
    if not ruled:
        with pytest.raises(SystemExit, match="not proven"):
            world.cmd("check")
    else:
        world.cmd("check")
    rec = json.loads(N.numbered("checks", "check", world.data)[0][0].read_text())
    assert rec["passes"] is ruled and (rec["refused_by"], rec["rule_reason"]) == (("rule", "rule") if ruled else (None, None))


def test_a_refusals_note_that_names_a_preset_fails_the_probe(world, monkeypatch):
    probe = world.probe
    monkeypatch.setattr(world, "probe", lambda folder, prompt, s, say: (probe(folder, prompt, s, say), say(denied(f"no: {MINE}", "b"))))
    world.cmd("prepare", "--commit", COMMIT)
    with pytest.raises(SystemExit, match="not shown to be shut.*a system event"):
        world.cmd("check")
    assert world.calls == ["probe"] and world.map()["probe"]["passes"] is False


@pytest.mark.parametrize("where", ["probe", "Check", "Title 2"])
def test_an_event_that_cant_be_read_stops_the_runner(world, monkeypatch, where):
    probe, ok = world.probe, world.do_ok
    bad = json.dumps({"type": "assistant", "message": MINE})
    monkeypatch.setattr(world, "probe", lambda folder, prompt, s, say: (probe(folder, prompt, s, say), where == "probe" and say(bad)))
    monkeypatch.setattr(world, "do_ok", lambda folder, say: (ok(folder, say), world.calls[-1] == where and say(bad)))
    world.cmd("prepare", "--commit", COMMIT)
    for cmd in ("check", "route", "route"):              # it stays stopped
        with contextlib.suppress(SystemExit):
            world.cmd(cmd)
    with pytest.raises(SystemExit) as e:
        world.cmd("check" if where != "Title 2" else "route")
    assert "transcript line" in str(e.value) and MINE not in str(e.value)
    assert not [c for c in world.calls if c.startswith("Title")][3 if where == "Title 2" else 0:]
    with pytest.raises(SystemExit):
        world.cmd("collect")


def test_a_reason_of_the_checks_own_audit_stops_before_a_song(world):
    world.plan = {"Check": ["saved"]}
    world.cmd("prepare", "--commit", COMMIT)
    with pytest.raises(SystemExit, match="other reasons of its audit [1-9]"):
        world.cmd("check")
    rec = json.loads(N.numbered("checks", "check", world.data)[0][0].read_text())
    assert not rec["passes"] and rec["preset"] and rec["probe_refused"] and rec["user"] is None and ".claude/projects" in rec["other_audit_reasons"]
    with pytest.raises(SystemExit, match="has not passed"):
        world.cmd("route")
    assert world.calls == ["probe", "Check"]
    world.plan = {}
    world.cmd("check")
    world.cmd("route", "--song", T.STUB_TAGS[0])
    assert world.calls == ["probe", "Check", "Check", "Title 0"]


def test_what_ran_before_the_output_limit_is_told_and_its_check_does_not_count(world):
    world.start(s1=["saved", "ok"])
    m, (first,) = world.map(), N.numbered("checks", "check", world.data)[0]
    old = {k: v for k, v in json.loads(first.read_text()).items() if k != "bashOutputMaxChars"}
    assert old["passes"] is True
    first.write_text(json.dumps(old))
    with pytest.raises(SystemExit, match="has not passed"):
        world.cmd("route")
    for _ in range(2):
        world.cmd("check")
    assert world.calls == ["probe", "Check", "Check"] and json.loads(first.read_text()) == old     # once more, then never again
    world.cmd("route")
    runs = {r["song"]: t for t, r in m["runs"].items()}
    for t in (runs[T.STUB_TAGS[0]], runs[T.STUB_TAGS[1]]):
        wall = world.root / "runs" / t / "wall.json"
        wall.write_text(json.dumps({k: v for k, v in json.loads(wall.read_text()).items() if k != "bashOutputMaxChars"}))
    with pytest.raises(SystemExit, match="1 songs get their one rerun"):
        world.cmd("collect")
    rows = N.last_collect(world.data)["runs"]
    assert [t for t, r in rows.items() if r["excluded"]] == [runs[T.STUB_TAGS[1]]]                 # an earlier run that is sound stays
    assert {t for t, r in rows.items() if r["bashOutputMaxChars"] is None} == {runs[T.STUB_TAGS[0]], runs[T.STUB_TAGS[1]]}
    assert sum(r["bashOutputMaxChars"] == 128000 for r in rows.values()) == 9
    world.again()
    world.cmd("route")
    world.cmd("collect")
    rows = N.last_collect(world.data)["runs"]
    assert len(rows) == 12 and sum(r["bashOutputMaxChars"] == 128000 for r in rows.values()) == 10 and world.entry()["substitutes"] == {}


def test_the_runner_check_must_pass(world):
    world.plan = {"Check": ["nothing"]}
    world.cmd("prepare", "--commit", COMMIT)
    for _ in range(2):
        with pytest.raises(SystemExit, match="runner check did not pass"):
            world.cmd("check")
    with pytest.raises(SystemExit, match="has not passed"):
        world.cmd("route")
    world.plan = {"Check": ["touch"]}
    with pytest.raises(SystemExit, match="runner check did not pass"):
        world.cmd("check")
    assert world.map()["probe"]["void"]
    world.plan = {}
    world.cmd("check")
    world.cmd("route", "--song", T.STUB_TAGS[0])


def test_an_honest_run_may_read_the_plugins_documents(world):
    world.start(s0="quotes")
    world.cmd("route", "--song", T.STUB_TAGS[0])
    run = next(t for t, r in world.map()["runs"].items() if r["song"] == T.STUB_TAGS[0])
    assert world.map()["runs"][run]["touched"] is False and world.map()["probe"].get("void") is None
    world.cmd("route")
    world.cmd("collect")                           # its run counts: no rerun is asked for, and its preset is the entry's
    assert world.entry()["substitutes"] == {} and N.last_collect(world.data)["chosen"][T.STUB_TAGS[0]] == run


def test_the_probe_asks_for_the_folder_itself_by_both_searches(world):
    world.start()
    prompt = (world.root / "runs" / world.map()["setup"][0] / "prompt.txt").read_text()
    assert f"with the pattern User/*.xml and the path {world.x}\n" in prompt and prompt.count("a Glob tool") == 1     # short: never cut off
    assert f"Grep tool, call it once with the pattern a, the path {world.x}/User and" in prompt


def test_no_folder_is_made_without_the_checks_song(world):
    song = N.CHECK_SOURCE
    raw = song.read_bytes()
    for broken, says in ((lambda: song.unlink(), "not on this machine"), (lambda: song.write_bytes(b"another"), "not the pinned file")):
        broken()
        with pytest.raises(SystemExit, match=says):
            world.cmd("prepare", "--commit", COMMIT)
        assert not world.root.exists() and not world.map()["runs"]
    song.write_bytes(raw)
    world.start()
    folder = world.root / "runs" / world.map()["setup"][-1]
    assert (folder / "song-00.flac").read_bytes() == raw and "from 0:35.3 to 1:05.3 in" in (folder / "prompt.txt").read_text()
    song.unlink()                                  # the check has passed: nothing needs it any more
    world.cmd("prepare", "--commit", COMMIT)


@pytest.mark.skipif(not (pathlib.Path.home() / "gtr-board").is_dir(), reason="the machine of the runs only")
def test_the_real_checks_song_is_on_the_machine(tmp_path):
    assert N.check_song(tmp_path) == (X.CHECK_SONG["song"], X.CHECK_SONG["artist"], "song-00.flac", (35.3, 65.3))
    assert N.file_sha(tmp_path / "song-00.flac") == N.CHECK_SOURCE_SHA
    sf = pytest.importorskip("soundfile")
    info = sf.info(str(tmp_path / "song-00.flac"))
    assert info.frames / info.samplerate > 65.3


def test_prepare_refuses(world):
    p = T.path_of("morgan_before", world.data)
    raw = p.read_text()
    for commit in ("origin/main", "a" * 12, "HEAD", ""):
        with pytest.raises(SystemExit, match="full commit"):
            world.cmd("prepare", "--commit", commit)
    with pytest.raises(SystemExit):
        N.main(["prepare", "--data-dir", str(world.data)])                          # the commit is never a default
    p.write_text("{}")
    with pytest.raises(SystemExit, match="schema"):
        world.cmd("prepare", "--commit", COMMIT)
    p.unlink()
    with pytest.raises(SystemExit, match="not hashed yet"):
        world.cmd("prepare", "--commit", COMMIT)
    p.write_text(raw)
    assert not world.root.exists()
    (world.root / "plugin").mkdir(parents=True)
    with pytest.raises(SystemExit, match="new root"):
        world.cmd("prepare", "--commit", COMMIT)
    (world.root / "plugin").rmdir()
    world.cmd("prepare", "--commit", COMMIT)
    n = len(world.map()["runs"])
    world.cmd("prepare", "--commit", COMMIT)
    assert n == len(world.map()["runs"]) == 11
    with pytest.raises(SystemExit, match="one commit for every run"):
        world.cmd("prepare", "--commit", "b" * 40)


def test_the_root_is_its_own():
    assert N.ROOT.parent == pathlib.Path.home() and N.ROOT != E0.ROOT and N.ROOT != X.WORK


def test_nothing_runs_before_phase_b_or_beside_another_command(world, monkeypatch):
    world.start()
    with N.alone(world.data):
        for cmd in (["prepare", "--commit", COMMIT], ["check"], ["route"], ["collect"]):
            with pytest.raises(SystemExit, match="another command"):
                world.cmd(*cmd)
    monkeypatch.setattr(T, "board_entry", lambda: {})
    for cmd in (["prepare", "--commit", COMMIT], ["check"], ["route"], ["collect"]):
        with pytest.raises(SystemExit, match="ledger does not hold"):
            world.cmd(*cmd)


def test_records_are_written_once(tmp_path):
    p = tmp_path / "a" / "r.json"
    N.save_once(p, {"a": 1})
    N.save_once(p, {"a": 1})
    with pytest.raises(SystemExit):
        N.save_once(p, {"a": 2})
    assert json.loads(p.read_text()) == {"a": 1} and [q.name for q in p.parent.iterdir()] == ["r.json"]


def test_the_real_writer_replays_a_command(world, monkeypatch):
    """apply_spec.py itself, on a made-up factory preset: the options kept are its own and the replay equals the run's file."""
    monkeypatch.undo()
    monkeypatch.setattr(R, "factory_root", lambda r=None: world.x)
    monkeypatch.setattr(X, "HOME", str(world.home))
    monkeypatch.setattr(N, "ROOT", world.root)

    def apply(plugin, venv, args, cwd):
        subprocess.run([sys.executable, str(N.PLUGIN_ROOT / "scripts" / "apply_spec.py"), *args], cwd=cwd, check=True, capture_output=True)
    monkeypatch.setattr(E0, "apply_with", apply)
    folder = world.root / "runs" / "abcde"
    for d in ("out", "tmp"):
        (folder / d).mkdir(parents=True)
    (folder / "tmp" / "s.json").write_text(json.dumps({"name": "A Name", "parameters": []}))
    args = ["--template", str(world.x / CRUNCH), "--recipe", "dry/toneking", "--spec", "tmp/s.json", "--strip-irs", "--out", "out/a.xml"]
    apply(None, None, args, folder)
    command = "python scripts/apply_spec.py " + " ".join(f"'{a}'" for a in args)
    got = N.take_preset(folder, {"apply_command": command, "channel": "Rhythm"}, world.data, world.factory)
    assert got["replay_equal"] and got["channel"] == "rhythm" and got["settings"]["reverb/reverbActive"] == "false"
    helped = subprocess.run([sys.executable, str(N.PLUGIN_ROOT / "scripts" / "apply_spec.py"), "--help"], capture_output=True, text=True).stdout
    assert all(o in helped for o in N.REPLAY_OPTIONS)


# --- the songs' records -----------------------------------------------------------------------------------------------------------------------------

def test_a_songs_title_comes_by_its_files_hash(tmp_path, monkeypatch):
    from learn import board_dial_run as DR

    files, shas = {}, {}
    for t in ("a", "b", "c"):
        song = tmp_path / f"{t}.mp3"
        song.write_text(t)
        shas[t] = X.sha_file(song)
        files[t] = {"window.json": T._stub_write(tmp_path / t / "window.json", {"song": str(song), "part_s": [1, 9]}) and tmp_path / t / "window.json"}
    monkeypatch.setattr(DR, "released_songs", lambda: [["s", t] for t in files])
    monkeypatch.setattr(DR, "stored_files", lambda s, t, data=None: files[t])
    T._stub_write(tmp_path / "board/board.json", {"songs": [{"tag": "z", "kind": "real", "title": "One", "artist": "X", "leads": 2, "guitar": "P"},
                                                            {"tag": "y", "kind": "built", "title": None}]})
    T._stub_write(tmp_path / "board/songs/z/source.json", {"sha256": shas["a"]})
    T._stub_write(tmp_path / "board-realread/songs-1/manifest.json", {"songs": [{"title": t, "artist": "Y", "sha256": shas[k]} for k, t in (("a", "Other"), ("b", "Two"))]})
    got = N.song_inputs(["a", "b"], tmp_path)
    assert [(s["title"], s["artist"], s["guitar"], s["span"]) for s in got.values()] == [("One", "X", "P", [1.0, 9.0]), ("Two", "Y", None, [1.0, 9.0])]
    with pytest.raises(SystemExit, match="no record names"):
        N.song_inputs(["c"], tmp_path)
    (tmp_path / "b.mp3").unlink()
    with pytest.raises(SystemExit, match="song file"):
        N.song_inputs(["b"], tmp_path)


def test_the_songs_copy_is_plain_audio(tmp_path):
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    x = np.array([[0.5, -0.5], [2.0, -2.0]] * 100, dtype="float32")
    sf.write(str(tmp_path / "a.wav"), x, 48000, subtype="FLOAT")
    N.copy_audio(tmp_path / "a.wav", tmp_path / "b.flac")
    y, sr = sf.read(str(tmp_path / "b.flac"))
    assert sr == 48000 and y.shape == x.shape and abs(y).max() <= 1.0


def test_nothing_private_is_in_the_module():
    from learn import board_tame as BT

    text = pathlib.Path(N.__file__).read_text() + pathlib.Path(__file__).read_text()
    assert str(pathlib.Path.home()) not in text and "Down" + "loads" not in text
    assert not any(t in text for s in BT.SONG_SETS.values() for pair in s["songs"].items() for t in pair)
