"""From the song file to the preset's file in `scripts/model_preset.py` (the full-flow audit's second list, 2026-12-30):
which window is asked for, what stops a run before a preset is made and what the user is told, a finished folder used
for another song, and what the writer accepts.

The stages run as real child processes of a stand-in interpreter: a script that writes what each stage writes and fails
as a real one does. No numpy but where a test says so; nothing renders and nothing is separated."""

from __future__ import annotations

import ast
import json
import math
import os
import pathlib
import re
import struct
import sys
import zipfile

import pytest

REPO_ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import model_preset as M  # noqa: E402
from format.parser import parse_file  # noqa: E402
from format.structured import build  # noqa: E402

EXAMPLE = REPO_ROOT / "samples" / "Example_Clean_PR12.xml"
SETTINGS = {"parameters/outputGain": "7.3", "parameters/gateActive": "true", "pr12Amp/pr12Volume": "0.4"}
PRESET = {"amp": "pr12", "cls": "clean", "select": 1, "settings": SETTINGS,
          "distances": {"pr12": 0.1, "sw50r": 0.2, "ac20": 0.3},
          "output_gain": {"from": 5.0, "to": 7.3, "wanted": 2.3, "shortfall": 0.0}}
LUFS = {"pr12": [-14.0, -15.0], "sw50r": [-13.0, -16.0], "ac20": [-12.0, -14.0]}
CANARY = {"render_sha256": "c" * 64, "plugin": "X", "plugin_version": "1.0.0", "same_as_release": True}

STAND_IN = '''#!{python}
"""A stage's stand-in: {{stage: {{"code", "err", "lufs", "level_db", "canary"}}}} in behave.json beside this file."""
import json, os, pathlib, struct, sys, zipfile
here = pathlib.Path(__file__).parent
do = json.loads((here / "behave.json").read_text())
a = sys.argv[1:]
if a[0] == "-c":                                             # the script's own look at the song file
    if "duration_s" in do:
        print(json.dumps({{"duration_s": do["duration_s"]}}))
        sys.exit(0)
    os.execv({python!r}, [{python!r}, *a])
stage = "canary" if a[0].endswith("route_canary.py") else a[2]
with open(here / "calls.jsonl", "a") as f:
    f.write(json.dumps([stage, a[3:]]) + "\\n")
me = do.get(stage, {{}})
if me.get("err"):
    sys.stderr.write(me["err"])
if me.get("code"):
    sys.exit(me["code"])
sys.path.insert(0, {repo!r})


def npy(level_db):
    x = struct.pack("<f", 10 ** (level_db / 20) if level_db is not None else 0.0) * 480000
    head = "{{'descr': '<f4', 'fortran_order': False, 'shape': (480000,), }}"
    head += " " * (-(len(head) + 11) % 64) + "\\n"
    return b"\\x93NUMPY\\x01\\x00" + struct.pack("<H", len(head)) + head.encode() + x


if stage == "separate":
    import argparse
    from learn import product_path as PP                     # the real stage's own choice of windows
    p = argparse.ArgumentParser()
    p.add_argument("song"); p.add_argument("--out"); p.add_argument("--start", type=float)
    p.add_argument("--part", type=float, nargs=2); p.add_argument("--part-from"); p.add_argument("--version", default="stem")
    b = p.parse_args(a[3:])
    dur = do["duration_s"]
    w = {{"song": b.song, "duration_s": dur, "version": b.version}}
    if b.start is not None:
        w.update(start_s=b.start, chosen_by="given")
    else:
        span = b.part or [0.0, dur]
        starts = PP.candidate_starts(span, dur)
        if not starts:
            raise SystemExit(f"the part {{tuple(span)}} holds no 10-s window clear of the track's ends")
        w.update(start_s=starts[0], part_s=list(span), part_from=b.part_from if b.part else "the whole song (no part named)",
                 chosen_by="selector: the medoid tone of the windows " + me.get("how", "steady and present"))
    w["window"] = {{"steady": me.get("steady", True), "exposure_db": me.get("exposure_db", -4.0)}}
    out = pathlib.Path(b.out)
    with zipfile.ZipFile(out / "window.npz", "w") as z:
        z.writestr("mix.npy", npy(-14.0)); z.writestr("stem.npy", npy(me.get("level_db", -18.0)))
    (out / "window.json").write_text(json.dumps(w))
elif stage == "canary":
    pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(do.get("canary", {canary!r})))
else:
    d = pathlib.Path(a[3])
    name, body = {{"answers": ("answers.json", {{"cls": "clean"}}), "render": ("renders.json", {{"lufs": do.get("lufs", {lufs!r})}}),
                  "pick": ("preset.json", {preset!r})}}[stage]
    (d / name).write_text(json.dumps(body))
'''


class Song:
    """A song file, a work folder and the command, on the stand-in stages."""

    def __init__(self, root, monkeypatch, capsys):
        self.root, self.capsys = root, capsys
        self.song, self.work, self.out = root / "song.wav", root / "w", root / "o.xml"
        self.song.write_bytes(b"a song")
        self.py = root / "stand-in" / "python"
        self.py.parent.mkdir()
        self.py.write_text(STAND_IN.format(python=sys.executable, repo=str(REPO_ROOT), canary=CANARY, lufs=LUFS, preset=PRESET))
        self.py.chmod(0o755)
        self.behave(duration_s=200.0)
        monkeypatch.setattr(M, "ADOPTED", EXAMPLE)
        monkeypatch.setattr(M, "template_for", lambda amp, cls: EXAMPLE)
        monkeypatch.setattr(M, "interpreters", lambda: {r: self.py for r in ("msst", "torch", "main")})

    def behave(self, **do):
        (self.py.parent / "behave.json").write_text(json.dumps(do))

    def calls(self):
        """The stages run since the last look: [(stage, its arguments)]."""
        p = self.py.parent / "calls.jsonl"
        got = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
        p.unlink(missing_ok=True)
        return got

    def run(self, *extra, route="model"):
        """The command. -> (exit code, what it printed on both streams)."""
        code = 0
        try:
            M.run(M.build_parser().parse_args(["--song", str(self.song), "--cls", "clean", "--work", str(self.work), "--out",
                                               str(self.out), "--force", "--route", route, *extra]))
        except SystemExit as e:
            code = e.code
        got = self.capsys.readouterr()
        return code, got.out + got.err


@pytest.fixture
def song(tmp_path, monkeypatch, capfd):
    return Song(tmp_path, monkeypatch, capfd)                  # capfd: the children's own output too


def stages(calls):
    return [c[0] for c in calls]


def window(song):
    return json.loads((song.work / "window.json").read_text())


# --- PR-4: a part or a file whose every 10-s window is near the track's ends ------------------------------------------------

NEAR = {"an intro of 10 s": (200.0, ["--part", "0", "10"], 0.0), "an intro of 11.9 s": (200.0, ["--part", "0", "11.9"], 1.9),
        "the last 11 s": (200.0, ["--part", "189", "200"], 189.0), "a part past the end": (200.0, ["--part", "189", "230"], 189.0),
        "a file of 12 s": (12.0, [], 1.0), "a file of 10 s": (10.0, [], 0.0)}


@pytest.mark.parametrize("name", list(NEAR))
def test_a_part_or_file_near_the_tracks_ends_is_read_and_said(song, name):
    dur, extra, start = NEAR[name]
    song.behave(duration_s=dur)
    code, said = song.run(*extra)
    assert code == 0 and song.out.exists(), said
    assert window(song)["start_s"] == start
    line = next(x for x in said.splitlines() if x.startswith("Window:"))
    assert f"Window: {start:.1f} s" in line and "within 2 s of the track's start or end" in line and "farthest" in line
    assert "steady" not in line
    assert ("over the whole song" in line) if not extra else (f"in the part {float(extra[1]):.1f}-" in line)
    song.calls()
    code, said = song.run(*extra)                                         # the same command resumes: nothing runs again
    assert code == 0 and song.calls() == [] and line in said


CUT = "name a part inside the file (its last 10 s start at 190.0 s)"


@pytest.mark.parametrize("dur,extra,said", [
    (200.0, ["--part", "0", "9.9"], "at least 10 s before the file's end"),
    (200.0, ["--part", "193", "230"], f"holds 7.0 s of this 200.0-s file, and the model reads a 10-s window: {CUT}"),
    (200.0, ["--part", "195", "210"], CUT), (200.0, ["--part", "-5", "8"], CUT),
    (200.0, ["--part", "230", "260"], "lies outside this 200.0-s file: check its time"),
    (200.0, ["--part", "200", "210"], "lies outside this 200.0-s file: check its time"),
    (8.0, [], "is 8.0 s long, and the model reads a 10-s window"),
    (8.0, ["--part", "0", "12"], "is 8.0 s long, and the model reads a 10-s window")])
def test_under_ten_seconds_is_a_clear_stop(song, dur, extra, said):
    """A part cut by the file's end is never sent to --start: past the file's last 10 s that reads silence."""
    song.behave(duration_s=dur)
    code, got = song.run(*extra)
    assert code not in (0, None) and said in got and ("--start" in got) == (extra[1:] == ["0", "9.9"])
    assert "Traceback" not in got and song.calls() == [] and not song.out.exists()


def test_the_part_a_cut_off_part_is_sent_to_is_read(song):
    song.behave(duration_s=243.06)
    last = re.search(r"its last 10 s start at ([\d.]+) s", song.run("--part", "240", "250")[1]).group(1)
    assert song.run("--part", last, "243.1")[0] == 0 and window(song)["start_s"] == pytest.approx(233.0, abs=0.07)


def test_a_ten_second_part_is_read_whatever_its_decimals(song):
    """16.4 - 6.4 is a hair under 10 for the computer, and 12.04 - 10 a hair under 2.04, so some parts of exactly 10 s
    were refused, or had no window to pick. Away from the track's ends nothing is said about them."""
    assert 16.4 - 6.4 < 10 and 12.04 - 10 < 2.04
    code, said = song.run("--part", "6.4", "16.4")
    assert code == 0 and window(song)["start_s"] == 6.4, said
    for f in song.work.glob("*"):
        f.unlink()
    code, said = song.run("--part", "2.04", "12.04")
    line = next(x for x in said.splitlines() if x.startswith("Window:"))
    assert code == 0 and window(song)["start_s"] == 2.04 and "the only 10-s window in the part 2.0-12.0 s" in line


def test_a_near_window_where_the_guitar_does_not_hold_steady_says_so(song):
    song.behave(duration_s=200.0, separate={"steady": False})
    assert "does not hold steady" in song.run("--part", "0", "11")[1]


@pytest.mark.parametrize("extra", [["--part", "0", "11"], ["--part", "2.04", "12.04"]])
def test_a_near_window_with_a_weak_guitar_says_so(song, extra):
    """As the picker's own line does, at its own bound (`product_path.PRESENT_DB`)."""
    for db, weak in ((-12.1, True), (-12.0, False)):
        for f in song.work.glob("*"):
            f.unlink()
        song.behave(duration_s=200.0, separate={"exposure_db": db})
        line = next(x for x in song.run(*extra)[1].splitlines() if x.startswith("Window:"))
        assert ("there may be little guitar in it" in line) is weak


def test_the_pickers_line_says_when_the_guitar_is_weak(song):
    song.behave(duration_s=200.0, separate={"how": "steady only"})
    line = next(x for x in song.run("--part", "30", "60")[1].splitlines() if x.startswith("Window:"))
    assert "there may be little guitar in it" in line and "in the part 30.0-60.0 s" in line


@pytest.mark.parametrize("asked", [[], ["--part", "0", "11"], ["--part", "30", "60"], ["--start", "2"]])
def test_a_folder_of_a_window_near_the_ends_answers_its_own_part_only(song, asked):
    assert song.run("--part", "0", "10")[0] == 0
    song.calls()
    code, said = song.run(*asked)
    assert code not in (0, None) and "use a new --work" in said and song.calls() == []


def test_every_other_part_reaches_the_stage_as_it_was_named():
    """The learning session's condition: no other window for a song that works today. Where the picker has a window clear
    of the ends the script adds nothing to the stage's command; it names one only where the picker has none."""
    from learn import product_path as PP

    n = near = 0
    for dur in (10.0, 11.9, 12.0, 13.9, 14.0, 14.1, 20.0, 61.37, 200.0, 243.012):
        ends = [x * 0.7 for x in range(int(dur / 0.7) + 4)]
        for part in [None] + [[a, b] for a in ends for b in ends if b - a >= 10]:
            got = M.near_window(part, dur)
            if PP.candidate_starts(part or [0.0, dur], dur):
                assert got is None, (dur, part)
                n += 1
            else:
                lo, hi = (max(0.0, part[0]), min(dur, part[1])) if part else (0.0, dur)
                assert (got is None) == (hi - lo < 10 - 1e-6), (dur, part, got)
                if got is not None:
                    assert lo - 1e-3 <= got and got + 10 <= hi + 1e-3
                near += 1
    assert n > 1000 and near > 100


def test_a_named_part_or_moment_goes_to_the_stage_unchanged(song):
    for extra in (["--part", "30", "60", "--part-from", "the user"], ["--start", "0"], []):
        for f in song.work.glob("*"):
            f.unlink()
        code, _ = song.run(*extra)
        (stage, sent), *rest = song.calls()
        assert code == 0 and stage == "separate" and stages(rest) == ["answers", "render", "pick", "canary"]
        want = [str(song.song.resolve()), "--out", str(song.work.resolve())]
        want += ["--start", "0.0"] if extra == ["--start", "0"] else \
            ["--part", "30.0", "60.0", "--part-from", "the user"] if extra else []
        assert sent == want


# --- PR-1, model-2: almost no guitar in the separated window ------------------------------------------------------------------

@pytest.mark.parametrize("extra,where", [(["--part", "30", "60"], "at 30.0-40.0 s, the window read in the part 30.0-60.0 s"),
                                         (["--start", "12"], "at 12.0-22.0 s ("),
                                         (["--part", "0", "10"], "at 0.0-10.0 s, the window read in the part 0.0-10.0 s"),
                                         ([], "at 2.0-12.0 s, the window read in the whole song")])
@pytest.mark.parametrize("level", [None, -50.1])
def test_almost_no_guitar_stops_before_the_models_answer(song, extra, where, level):
    song.behave(duration_s=200.0, separate={"level_db": level, "exposure_db": -30.0})
    for again in (False, True):                                           # and the same command stops again
        code, said = song.run(*extra)
        assert code not in (0, None) and not song.out.exists(), said
        assert f"almost no guitar {where}" in said and "where the guitar plays" in said and "new --work" in said
        assert stages(song.calls()) == ([] if again else ["separate"])


@pytest.mark.parametrize("extra,where", [(["--part", "30", "60"], ", the window read in the part 30.0-60.0 s ("),
                                         (["--start", "30"], " (")])
def test_a_quiet_file_is_not_told_that_it_holds_no_guitar(song, extra, where):
    """The guitar was found, 0 to 12 dB under a mix that is itself almost silent: another part, or a louder file."""
    song.behave(duration_s=200.0, separate={"level_db": -52.0, "exposure_db": -12.0})
    code, said = song.run(*extra)
    assert code not in (0, None) and not song.out.exists() and stages(song.calls()) == ["separate"]
    assert f"The song file is almost silent at 30.0-40.0 s{where}" in said and "almost no guitar" not in said
    assert "-52 dBFS" in said and "raise the file's level" in said and "new --work" in said


def test_the_check_reads_the_stem_never_the_mix(tmp_path):
    """The learning session's condition. The same stem under a loud and a silent mix reads the same."""
    np = pytest.importorskip("numpy")
    stem, got = (np.ones(480000) * 0.001).astype(np.float32), []
    for mix in (0.0, 0.5):
        np.savez(tmp_path / "window.npz", mix=stem * 0 + np.float32(mix), stem=stem, sep_mix=stem * 0 + np.float32(mix))
        (tmp_path / "window.json").write_text(json.dumps({"start_s": 12.0, "chosen_by": "given",
                                                          "lufs": {"mix": -14.0 * mix, "stem": 0.0}}))
        got.append((round(M.stem_level_db(tmp_path), 6), M.no_guitar(tmp_path)))
    assert got[0] == got[1] and got[0][0] == -60.0 and "almost no guitar" in got[0][1]


def test_a_quiet_guitar_over_the_floor_is_read(song):
    song.behave(duration_s=200.0, separate={"level_db": -49.9})
    assert song.run("--start", "12")[0] == 0


def test_a_folder_answered_before_the_check_keeps_its_preset(song):
    """An older run's finished folder: its preset exists, with the stage's own warning; it is not judged again."""
    song.behave(duration_s=200.0, separate={"level_db": -76.0})
    assert song.run("--start", "12")[0] not in (0, None)
    (song.work / "answers.json").write_text(json.dumps({"cls": "clean"}))        # as the older script went on
    code, said = song.run("--start", "12")
    assert code == 0 and stages(song.calls()) == ["separate", "render", "pick", "canary"], said


def test_the_floor_is_the_products_own_line_and_its_own_measure(tmp_path):
    """No new number: under it `product_rebuild.near_silent_warning` already says that the separator found almost no
    guitar. The stem's level is read without numpy, and is the warning's own to a hundredth of a dB."""
    from learn import board_rebuild2 as R2

    assert M.NO_GUITAR_DB == R2.NO_REBUILD_STEM_DB == -50.0
    np = pytest.importorskip("numpy")
    from learn import board_rebuild2_run as P2

    rng = np.random.default_rng(0)
    for k in (0.3, 0.003, 0.0):
        x = (rng.standard_normal(480000) * k).astype(np.float32)
        np.savez(tmp_path / "window.npz", mix=x * 0 + 1, stem=x, sep_mix=x * 0 + 1)
        assert abs(M.stem_level_db(tmp_path) - P2.stem_rms_db(x)) < 0.01


@pytest.mark.parametrize("body", [None, b"", b"not a zip"])
def test_a_window_that_cannot_be_read_is_left_to_the_stage(tmp_path, body):
    if body is not None:
        (tmp_path / "window.npz").write_bytes(body)
    assert M.stem_level_db(tmp_path) is None


# --- PR-2: a finished folder answers its own song only -------------------------------------------------------------------------

def test_a_changed_song_file_is_not_answered_with_the_old_preset(song):
    assert song.run("--part", "30", "60")[0] == 0
    song.calls()
    assert song.run("--part", "30", "60")[0] == 0 and song.calls() == []            # the same file: nothing runs
    song.song.write_bytes(b"another song under the same name")
    code, said = song.run("--part", "30", "60")
    assert code not in (0, None) and "has changed since" in said and "new --work" in said and song.calls() == []


@pytest.mark.parametrize("made,asked", [(["--part", "30", "60"], []), (["--start", "12"], []), (["--start", "0"], []),
                                        ([], ["--part", "30", "60"]),
                                        (["--part", "30", "60"], ["--part", "30", "61"])])
@pytest.mark.parametrize("record", [True, False])
def test_another_part_or_none_is_not_answered_with_the_old_part(song, made, asked, record):
    """Also in a folder made before the script kept a record: window.json tells its part."""
    assert song.run(*made)[0] == 0
    song.calls()
    if not record:
        (song.work / "asked.json").unlink()
    code, said = song.run(*asked)
    assert code not in (0, None) and "use a new --work" in said and song.calls() == []


def test_a_folder_from_before_the_record_keeps_working(song):
    assert song.run("--part", "30", "60")[0] == 0
    (song.work / "asked.json").unlink()
    song.song.write_bytes(b"another export")                                  # no hash to compare with: as before
    song.calls()
    assert song.run("--part", "30", "60")[0] == 0 and song.calls() == []
    assert not (song.work / "asked.json").exists()                            # and none is made up afterwards


def test_an_older_folder_of_the_whole_song_still_resumes(song):
    """window.json holds the whole song's span as its part: rerun as it was made, it names no part that was dropped."""
    assert song.run()[0] == 0
    (song.work / "asked.json").unlink()
    song.calls()
    code, said = song.run()
    assert code == 0 and song.calls() == [] and "over the whole song" in said


def test_an_older_folder_refuses_another_song(song):
    assert song.run("--part", "30", "60")[0] == 0
    (song.work / "asked.json").unlink()
    song.calls()
    song.song = song.root / "other.wav"
    song.song.write_bytes(b"another song")
    code, said = song.run("--part", "30", "60")
    assert code not in (0, None) and "holds another song" in said and "use a new --work" in said and song.calls() == []


def test_a_finished_folder_works_without_its_song_file(song):
    assert song.run("--part", "30", "60")[0] == 0
    song.song.unlink()
    assert song.run("--part", "30", "60")[0] == 0


def test_a_run_that_stopped_in_the_separation_takes_another_part_or_file(song):
    song.behave(duration_s=200.0, separate={"code": 1, "err": "no\n"})
    assert song.run("--part", "30", "60")[0] not in (0, None)
    song.behave(duration_s=200.0)
    song.song.write_bytes(b"another export")
    assert song.run("--part", "70", "90")[0] == 0 and window(song)["part_s"] == [70.0, 90.0]
    assert song.run("--part", "70", "90")[0] == 0


# --- PR-3: a file nothing here can read ------------------------------------------------------------------------------------------

def test_an_unreadable_song_gets_the_conversion_hint(song):
    pytest.importorskip("soundfile")
    pytest.importorskip("pyloudnorm")
    pytest.importorskip("scipy")
    err = "Traceback (most recent call last):\nsoundfile.LibsndfileError: Error opening 'song.m4a': Format not recognised.\n"
    song.behave(separate={"code": 1, "err": err})                             # as the real stage ends on it
    song.song = song.root / "song.m4a"
    song.song.write_bytes(b"\x00\x00\x00\x20ftypM4A " + b"\x00" * 64)
    code, said = song.run()
    assert code not in (0, None) and "Traceback" not in said and song.calls() == []
    assert "afconvert -f WAVE" in said and "song.m4a" in said and "ffmpeg -i" in said
    assert "run the same command with the converted file" in said


def test_a_song_that_is_not_there_is_said(song):
    song.song = song.root / "gone.wav"
    code, said = song.run()
    assert code not in (0, None) and "gone.wav" in said and "does not exist" in said and song.calls() == []


def test_a_readable_song_is_measured_and_a_check_that_cannot_run_stops_nothing(tmp_path):
    pytest.importorskip("soundfile")
    riff = REPO_ROOT / "samples" / "riffs" / "chords.flac"
    assert abs(M.song_seconds(riff, sys.executable) - 10.0) < 0.01
    quiet = tmp_path / "python"
    quiet.write_text(f"#!{sys.executable}\nraise SystemExit(1)\n")
    quiet.chmod(0o755)
    assert M.song_seconds(riff, quiet) is None                                 # the stage then says what is wrong


# --- PR-5: why a stage failed, and the way on ----------------------------------------------------------------------------------------

TRACE = ('Traceback (most recent call last):\n  File "x.py", line 3, in f\n    g()\nRuntimeError: the net is gone\n')


@pytest.mark.parametrize("stage", ["separate", "answers", "render", "pick"])
def test_a_failed_stage_gives_its_reason_and_the_research_path(song, stage):
    song.behave(duration_s=200.0, **{stage: {"code": 3, "err": TRACE}})
    code, said = song.run()
    assert code not in (0, None) and not song.out.exists()
    before, tail = said[:said.rindex("error: ")], said[said.rindex("error: "):]
    assert before.endswith(TRACE)                                              # the stage's own error, just above
    assert f"The {stage} stage failed (exit code 3); its own error is just above" in tail
    assert "No preset was written" in tail and "run the same command again once" in tail
    assert "If it fails again, answer by research" in " ".join(tail.split())
    assert stages(song.calls())[-1] == stage
    song.behave(duration_s=200.0)                                              # the rerun it asks for keeps what is done
    code, _ = song.run()
    assert code == 0 and stages(song.calls()) == ["separate", "answers", "render", "pick", "canary"][
        ["separate", "answers", "render", "pick"].index(stage):]


# --- model-3: a silent stock render ---------------------------------------------------------------------------------------------------

def test_a_silent_stock_render_is_said(song):
    from learn import product_rebuild as PR

    assert M.SILENT_LUFS == PR.SILENT_LUFS
    song.behave(duration_s=200.0, lufs={**LUFS, "ac20": [-70.0, -14.0]})
    code, said = song.run()
    line = [x for x in said.splitlines() if x.startswith("Warning:")]
    assert code == 0 and len(line) == 1 and "ac20" in line[0] and "silent" in line[0] and "pr12" not in line[0]
    assert "new --work" in line[0] and "output gain" not in line[0]                # the picked amp's renders were heard
    assert json.loads((song.work / "run.json").read_text())["silent_renders"] == ["ac20"]


@pytest.mark.parametrize("lufs", [{a: [-70.0, -70.0] for a in LUFS}, {**LUFS, "pr12": [-14.0, float("nan")]}])
def test_a_silent_render_of_the_picked_amp_names_its_level_too(song, lufs):
    song.behave(duration_s=200.0, lufs=lufs)
    said = song.run()[1]
    line = next(x for x in said.splitlines() if x.startswith("Warning:"))
    assert "pr12" in line and "the output gain was set from it too" in line


@pytest.mark.parametrize("level", [None, {"from": 5.0, "to": 6.0, "wanted": 1.0, "shortfall": 0.0}])
def test_a_gain_the_search_route_measured_again_is_not_called_far_off(song, monkeypatch, level):
    """On the rebuild route the shipped gain comes from its own renders, and a silent one stops that step. Only a record
    from before that step (0.7.139) ships the model's gain."""
    song.behave(duration_s=200.0, lufs={a: [-70.0, -70.0] for a in LUFS})
    real = M.choose_preset
    monkeypatch.setattr(M, "choose_preset", lambda *a, **k: {**real(*a, **k), "route": "rebuild", "level": level})
    line = next(x for x in song.run()[1].splitlines() if x.startswith("Warning:"))
    assert "pr12" in line and ("output gain" in line) == (level is None)


def test_no_silent_render_says_nothing(song):
    said = song.run()[1]
    assert "Warning:" not in said and json.loads((song.work / "run.json").read_text())["silent_renders"] == []
    (song.work / "renders.json").write_text("{}")                               # an odd older record
    assert "Warning:" not in song.run()[1]


# --- RO-4: a drifted canary ------------------------------------------------------------------------------------------------------------

def test_a_drifted_canary_is_a_warning_in_the_summary(song):
    song.behave(duration_s=200.0, canary={**CANARY, "same_as_release": False})
    code, said = song.run()
    lines = said.splitlines()
    warned = [i for i, x in enumerate(lines) if x.startswith("Warning:")]
    assert code == 0 and song.out.exists() and len(warned) == 1
    line = lines[warned[0]]
    assert "renders differently" in line and "songfile_setup" not in line and "verify" not in line
    assert warned[0] > next(i for i, x in enumerate(lines) if x.startswith("Route:"))


@pytest.mark.parametrize("same", [True, None])
def test_a_canary_with_nothing_against_it_warns_of_nothing(song, same):
    song.behave(duration_s=200.0, canary={**CANARY, "same_as_release": same})
    assert "Warning:" not in song.run()[1]


# --- RO-2: the writer's own check of every value ------------------------------------------------------------------------------------------

def result(**settings):
    return {**PRESET, "settings": {**SETTINGS, **settings}}


BAD = {"over its range": ("pr12EQ/pr12EQBand3", "40"), "under its range": ("parameters/outputGain", "-24.1"),
       "a rotation over 1": ("pr12Amp/pr12Volume", "1.01"), "not a mic": ("cabParameters/leftMicType", "77"),
       "half a mic": ("cabParameters/leftMicType", "1.5"), "not a switch": ("pr12EQ/pr12EQActive", "maybe"),
       "a number for a switch": ("pr12EQ/pr12EQActive", "1"), "nan": ("delay/delayTime", "nan"),
       "infinite": ("delay/delayTime", "inf"), "empty": ("pr12Amp/pr12Volume", ""), "a word": ("parameters/inputGain", "loud"),
       "a room mic that is no number": ("cabParameters/leftRoomMicType", "x"), "nothing": ("pr12Amp/pr12Volume", None)}


@pytest.mark.parametrize("name", list(BAD))
def test_a_value_the_plugin_cannot_hold_stops_the_writer(tmp_path, capsys, name):
    path, value = BAD[name]
    out = tmp_path / "o.xml"
    with pytest.raises(SystemExit):
        M.write_preset(result(**{path: value}), out, None, EXAMPLE)
    said = capsys.readouterr().err
    assert path in said and repr(value) in said and "nothing was written" in said and not out.exists()


def test_a_control_the_pack_does_not_know_is_named(tmp_path, capsys):
    out = tmp_path / "o.xml"
    with pytest.raises(SystemExit):
        M.write_preset(result(**{"pr12Amp/pr12Sparkle": "0.5"}), out, None, EXAMPLE)
    said = capsys.readouterr().err
    assert "pr12Amp/pr12Sparkle = '0.5': not a control of the pack" in said and not out.exists()


def test_every_wrong_value_is_named_at_once(tmp_path, capsys):
    with pytest.raises(SystemExit):
        M.write_preset(result(**dict(BAD[n] for n in ("over its range", "not a mic", "not a switch"))), tmp_path / "o.xml",
                       None, EXAMPLE)
    said = capsys.readouterr().err
    assert all(p in said for p in ("pr12EQ/pr12EQBand3", "cabParameters/leftMicType", "pr12EQ/pr12EQActive"))


@pytest.mark.parametrize("path,value", [("pr12EQ/pr12EQBand3", "12"), ("pr12EQ/pr12EQBand3", "-12"), ("pr12EQ/pr12EQBand3", "1e-05"),
                                        ("pr12EQ/pr12EQBand3", "-0"), ("pr12EQ/pr12EQBand3", "0.30000000000000004"),
                                        ("pr12Amp/pr12Volume", "0"), ("pr12Amp/pr12Volume", "1"),
                                        ("pr12Amp/pr12Volume", "0.460009"), ("cabParameters/leftMicType", "10"),
                                        ("cabParameters/leftRoomMicType", "2"), ("cabParameters/leftMicType", "9.0"),
                                        ("cabParameters/leftChosenIRFilePath", ""), ("delay/delaySync", "0"),
                                        ("delay/delayTime", 380), ("delay/delayTime", "380.0")])
def test_a_value_the_plugin_can_hold_is_written_as_it_is(tmp_path, path, value):
    out = tmp_path / "o.xml"
    M.write_preset(result(**{path: value}), out, None, EXAMPLE)
    assert build(parse_file(str(out))).by_path[tuple(path.split("/"))].value == str(value)


def test_the_check_takes_every_control_at_its_ends_and_every_shipped_value():
    from packs.loader import load_pack

    pack = load_pack("morgan")
    for path, spec in pack.parameters.items():
        good = {"metered": [spec.min, spec.max], "rotation": [0, 1], "fraction": [0, 1], "switch": ["true", "false"],
                "enum": list(spec.members or ["0", "1", "2"])}.get(spec.kind, [])
        assert all(M.value_problem(spec, str(v)) is None for v in good), path
    for f in sorted((REPO_ROOT / "samples").glob("*.xml")):
        for (module, key), p in build(parse_file(str(f))).by_path.items():
            spec = pack.parameters.get(f"{module}/{key}")
            assert spec is None or M.value_problem(spec, p.value) is None, (f.name, module, key, p.value)


# --- PR-8: what the skill's report passes on ---------------------------------------------------------------------------------------------

def test_the_report_passes_on_every_note_the_script_prints():
    """What the audit and the review found left out of the reference's list of what to say, as the script prints it."""
    from packs.loader import load_pack

    text = (REPO_ROOT / "reference" / "model-path.md").read_text()
    report = " ".join(text[text.index("4. Install and report as in step 6. Say:"):
                           text.index("## What is known, and the limits")].split())
    assert all(x in report for x in ("`Warning:`", "`warning:`", "`Note:`", "`note:`", "cab's stereo switch",
                                    "canary"))
    src = (REPO_ROOT / "scripts" / "model_preset.py").read_text()
    assert all(x in src for x in ('print(f"note: {note}."', 'print(f"Warning: {DRIFTED}."', 'print(f"warning: '))
    assert all("cab's stereo switch" in r["check"] for r in load_pack("morgan").set_by_plugin.values())
