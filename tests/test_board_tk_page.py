"""brd-tk-tame's runner and brdtk-1's page (learn/board_tk_page.py; unit UB3 of Tone King's Phase B), on stand-ins: no plugin, no
render, no installed folder. Every song, preset and answer here is made up."""

import ast
import builtins
import hashlib
import json
import pathlib
import re
import sys

import pytest

from learn import board_tk as T
from learn import board_tk_page as P
from tests.test_tk_route import songs, stock  # noqa: F401  (fixtures: the real route on the made-up plugin)

TAGS = T.STUB_TAGS
FIRST = T.check_tags(TAGS)["first"]
S6 = "6" * 64
ORDER = T.song_order(TAGS)
FIVE = ["record", "guitar", "di", "A", "B"]                                          # a card's clips, in order
REAL_CLIPS = getattr(P, "_song_clips", None)                                         # the page's own; World puts a stand-in there
TONE = re.compile(r"\b(bright|dark|thin|thick|boomy|fizzy|muddy|harsh|dull|warm|nasal|scooped|honky|brittle|tight|loose|tags?)\b", re.I)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def made_up_clips(tag, title, folder, row, data):
    """`P._song_clips` without numpy: five small files. -> (their seconds, the card's clips)."""
    out = []
    for c, label in P.CLIPS:
        path = P._page(data) / "clips" / f"{tag}-{c}.mp4"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{tag} {c}")
        out.append({"id": c, "label": label, "file": f"clips/{path.name}", "sha256": sha(path)})
    return 10.0, out


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse(pathlib.Path(P.__file__).read_text())
    mods = {(n.module if isinstance(n, ast.ImportFrom) else a.name).split(".")[0]
            for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert mods == {"__future__", "argparse", "hashlib", "json", "math", "os", "pathlib", "random", "re", "sys", "time", "unicodedata", "learn"}


def test_the_interface_and_the_guards():
    assert T.signature_problems(P) == [] and T.guard_problems(P) == []


def test_the_folders_are_the_plugins_own():
    from learn import morgan_edition as ME
    from packs.loader import load_pack

    assert P.PRESETS == ME.PRESETS_ROOT and ME.FACTORY == P.PRESETS / P.MORGAN
    assert load_pack(T.PACK).display_name == P.PLUGIN


# --- the stand-in world ---------------------------------------------------------------------------------------------------------------

class World:
    """A data root, a ledger, the two plugins' User folders and the units' stand-ins."""

    def __init__(self, monkeypatch, tmp, songs=None, lead=()):
        self.mp, self.data, self.ledger, self.lines, self.drop = monkeypatch, tmp / "data", {}, [], set()
        T.stub_songs(self.data, lead, None, None)
        self.units(songs or {})
        monkeypatch.setattr(T, "board_entry", self.entry)
        monkeypatch.setattr(P, "titles", lambda: {t: (f"Song {t[-2:]}", "the solo" if i % 2 else None) for i, t in enumerate(TAGS)})
        monkeypatch.setattr(P, "_song_clips", made_up_clips, raising=False)
        root = tmp / "presets"
        monkeypatch.setattr(P, "PRESETS", root)
        self.tk, self.other = root / P.PLUGIN / "User", root / P.MORGAN / "User"
        for folder in (self.tk, self.other):
            (folder / "Sub").mkdir(parents=True)
            (folder / "Mine.xml").write_text("the user's own")
            (folder / "Sub" / "Deep.xml").write_text("deeper")

    def units(self, songs):
        out = T.install_stubs(self.mp, "tk_render", "tk_route", "board_tk_now", data=self.data, songs=songs)
        R, route = out["tk_render"], out["tk_route"]
        R.DEFAULT, R.factory_root = "Default", lambda root=None: pathlib.Path("factory")

        def write_preset(settings, path, name, template):
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "x") as f:
                json.dump({"name": name, "settings": settings, "template": str(template)}, f)
            return sha(path)
        R.write_preset, R.read_preset = write_preset, lambda path: json.loads(pathlib.Path(path).read_text())["settings"]
        self.asked = []
        for i, tag in enumerate(TAGS):                                               # the stored run each song began with
            (self.data / "stored" / tag).mkdir(parents=True, exist_ok=True)
            (self.data / "stored" / tag / "window.npz").write_text(f"the audio of {tag}")
            (self.data / "stored" / tag / "window.json").write_text(json.dumps(
                {"start_s": 18.5 + 30 * i, "duration_s": 435.6, "song": "/Users/someone/Private Folder/a file.mp3"}))
        route.stored_run = lambda tag, data=None: {"files": {p.name: p for p in (self.data / "stored" / tag).iterdir()}}

        real = route.checked_route

        def named(tag, given, cls, data=None, pass2=False, log=print, **kw):     # the stand-in names no hash of halves.jsonl; the real one does
            self.asked.append(tag)
            log(f"{tag}: a line about one song")
            rec = real(tag, given, cls, data=data, pass2=pass2, log=log, **kw)
            folder = T.path_of("song_pass2" if pass2 else "song", data, tag=tag)
            if rec:
                (folder / "window.npz").write_text(f"the audio of {tag}")
            if rec and rec["halves"]["sha256"] == "0":
                rec["halves"]["sha256"] = sha(folder / "halves.jsonl")
                (folder / "route.json").write_text(json.dumps(rec))
            return rec
        route.checked_route = named

    def entry(self):
        return {k: v for k, v in {**T.stub_entry("B", self.data), **self.ledger}.items() if k not in self.drop}

    def log(self, line):
        self.lines.append(line)

    def run(self, **kw):
        return P.run(self.data, make=object, log=self.log, **kw)

    def all_songs(self):
        for _ in range(4):
            body = self.run()
            if body and T.KEY_SONGS in body:
                return body
        raise AssertionError("the run did not end")

    def answered6(self):
        path = T.path_of("survey6_flag", self.data)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"answered": True, "answers_sha256": S6}))
        self.ledger[T.KEY_BRDI_ANSWERS] = {"sha256": S6}

    def key(self):
        self.ledger.update(self.all_songs())
        self.answered6()
        return P.write_key(self.data)

    def fake_match(self, more=False):
        """A match record without numpy: every letter's file with another output gain."""
        key, key_sha = P._load(P._file("key", self.data, more), "key")
        songs, _, _ = P._letters_of(self.data, more, self.entry())
        rows = {}
        for tag, title, two in songs:
            rows[tag] = {"spread_db": 0.0, "letters": {L: {"file_sha256": P._put(
                {**s, T.OUTPUT: "1.5"}, P._page(self.data) / "final" / f"{P.preset_name(title, L)}.xml", P.preset_name(title, L))}
                for L, s in two.items()}}
        return P._write_once(P._file("match", self.data, more), {"schema": P.MATCH_SCHEMA, "key_sha256": key_sha, "songs": rows, "renders": 0})

    def sealed(self, more=False):
        self.fake_match(more)
        P.cards(self.data, more)
        self.ledger.update(P.seal_doc(self.data, more))

    def answers(self, want, more=False, name="answers.json", **fields):
        """The exported answers for preferences in card order: 1 brd-tk-tame, 0 brd-tk-now, 0.5 a tie, None left out."""
        order = [t for m in (False, True)[:1 + more] for t in json.loads(P._file("key", self.data, m).read_text())["order"]]
        songs = json.loads(T.path_of("key", self.data).read_text())["songs"]
        out = {}
        for i, (tag, w) in enumerate(zip(order, want)):
            if w is not None:
                L = {e: L for L, e in songs[tag]["letters"].items()}
                out[tag] = {"closer": "tie" if w == 0.5 else L[T.TAME if w else T.NOW], **{k: v[i] for k, v in fields.items() if i in v}}
        path = self.data / name
        path.write_text(json.dumps({"answers": out}))
        self.ledger[T.KEY_READ_MORE if more else T.KEY_READ] = {"sha256": sha(path)}
        return path


@pytest.fixture
def world(monkeypatch, tmp_path):
    return lambda **kw: World(monkeypatch, tmp_path, **kw)


# --- the runner -----------------------------------------------------------------------------------------------------------------------

def test_the_first_song_alone_then_the_lead_one_then_the_rest(world):
    lead = next(t for t in reversed(TAGS) if t != FIRST)
    w = world(lead=[lead])
    w.drop = {T.KEY_PRE}
    body = w.run()
    assert set(w.asked) == {FIRST} and set(body) == {T.KEY_PRE} and T.SEAL_FIELDS[T.KEY_PRE] == ("tkp", "sha256")
    assert body[T.KEY_PRE] == {"tkp": "TKP-ok", "sha256": sha(T.path_of("pre", w.data, tag=FIRST))}
    assert w.run() == body and w.asked == [FIRST]                                 # not sealed: nothing more runs, the body again
    w.drop = {T.KEY_PRE_LEAD}
    assert set(w.run()) == {T.KEY_PRE_LEAD} and w.asked == [FIRST, lead]
    w.drop = set()
    body = w.run()
    assert set(body) == {T.KEY_SONGS} and w.asked == T.run_order(TAGS, [lead])
    assert body[T.KEY_SONGS]["routes"] == {t: sha(T.path_of("song", w.data, tag=t) / "route.json") for t in TAGS}
    assert w.run() == body and len(w.asked) == 11                                 # one record a song: nothing runs twice


def test_a_check_needs_one_process(world):
    w = world()
    with pytest.raises(SystemExit, match="one process"):
        w.run(shard=(0, 2))
    with pytest.raises(SystemExit, match="no shard"):
        w.run(shard=(2, 2))
    w.run()
    assert w.run(shard=(1, 2)) is None and w.run(shard=(0, 2)) is not None and sorted(w.asked) == sorted(TAGS)


@pytest.mark.parametrize("does, code", [("fault", "TKP-fault"), ("tame_level", "TKP-hold")])
def test_a_check_that_did_not_pass_has_one_more_pass(world, does, code):
    w = world(songs={FIRST: does})
    assert w.run() is None and w.run() is None and w.asked == [FIRST]             # nothing to seal, never tried again there
    assert any(code in x for x in w.lines) and not any("sha256" in x for x in w.lines)
    w.units({})
    if code == "TKP-hold":
        with pytest.raises(SystemExit, match=T.KEY_PRE_FIX["first"]):
            w.run(pass2=True)
        w.ledger[T.KEY_PRE_FIX["first"]] = {"cause": "made up", "fix": "made up"}
    body = w.run(pass2=True)
    assert body == {T.KEY_PRE: {"tkp": "TKP-ok", "sha256": sha(T.path_of("pre_pass2", w.data, tag=FIRST))}}
    body = w.run()
    assert body[T.KEY_SONGS]["routes"][FIRST] == sha(T.path_of("song_pass2", w.data, tag=FIRST) / "route.json")


def test_a_second_fault_of_a_check_ends_it(world):
    w = world(songs={FIRST: "fault"})
    w.run()
    body = w.run(pass2=True)
    assert body[T.KEY_PRE]["tkp"] == "TKP-fault"
    w.ledger.update(body)
    assert w.run() == body and w.run(pass2=True) == body and set(w.asked) == {FIRST}


def test_no_song_starts_while_the_user_plays(world):
    w = world()
    w.run()
    quiet = T.path_of("quiet", w.data)
    from learn import tk_route
    real = tk_route.checked_route

    def then_quiet(*a, **kw):
        out = real(*a, **kw)
        if len(w.asked) == 4:
            quiet.write_text('{"quiet": true}')
        return out
    w.mp.setattr(tk_route, "checked_route", then_quiet)
    with pytest.raises(SystemExit, match="quiet"):
        w.run()
    assert len(w.asked) == 4
    quiet.write_text('{"quiet": false}')
    assert set(w.run()) == {T.KEY_SONGS} and len(w.asked) == 11


def test_the_machine_is_checked_before_each_song(world):
    from learn import product_parity as PP

    w, seen = world(), []
    w.mp.setattr(PP, "disk_guard", lambda: seen.append("disk"))
    w.mp.setattr(PP, "machine_check", lambda: seen.append("slot"))
    P.run(w.data, log=w.log)
    P.run(w.data, log=w.log)
    assert seen == ["disk", "slot"] * 11


@pytest.mark.parametrize("silent", [False, True])
def test_another_song_that_stops_runs_once_more(world, silent):
    bad = [t for t in TAGS if t != FIRST][3]
    w = world(songs={bad: "fault"})
    if silent:
        from learn import tk_route
        real = tk_route.checked_route

        def silence(tag, given, cls, data=None, pass2=False, **kw):
            if tag != bad:
                return real(tag, given, cls, data=data, pass2=pass2, **kw)
            folder = T.path_of("song_pass2" if pass2 else "song", data, tag=tag)
            T.require_song(tag, folder, data)                                      # the guard comes first, as in the real one
            T._stub_write(folder / "fault.json", {"schema": "x", "tag": tag, "why": "SilentTrial: SILENT RENDER", "time": ""})
        w.mp.setattr(tk_route, "checked_route", silence)
    w.run()
    w.lines.clear()
    with pytest.raises(SystemExit, match="recorded"):
        w.run()
    fault, cause = T.path_of("song", w.data, tag=bad) / "fault.json", T.path_of("cause", w.data, tag=bad)
    assert json.loads(w.lines[-1]) == T.cause_doc(bad, w.data) and str(cause) in w.lines[-2] and not cause.exists()
    asked, before = list(w.asked), fault.read_bytes()
    with pytest.raises(SystemExit, match="1 song"):                                # the others wait, and it is not tried again
        w.run()
    for text in (None, "", "for another stop"):                                    # no cause, an empty one, one of another stop
        if text is not None:
            doc = T.cause_doc(bad, w.data, text)
            cause.write_text(json.dumps({**doc, **({"fault_sha256": "0"} if text else {})}))
        with pytest.raises(SystemExit, match="cause of its stop is not recorded"):
            w.run(pass2=True)
    assert set(w.asked) <= {*asked, bad} and not T.path_of("song_pass2", w.data, tag=bad).exists()
    cause.write_text(json.dumps(T.cause_doc(bad, w.data, "made up")))
    if not silent:                                                                # it ends this time
        w.units({})
        body = w.run(pass2=True)
        assert body[T.KEY_SONGS]["routes"][bad] == sha(T.path_of("song_pass2", w.data, tag=bad) / "route.json")
        assert body[T.KEY_SONGS]["totals"]["stopped_twice"] == 0 and w.run() == body
        w.ledger.update(body)
        w.answered6()
        assert P.write_key(w.data)["songs"][bad]["letters"]
        return
    body = w.run(pass2=True)                                                      # it stops again: no card, and the others go on
    assert len(body[T.KEY_SONGS]["routes"]) == 11 and fault.read_bytes() == before
    assert body[T.KEY_SONGS]["routes"][bad] == sha(T.path_of("song_pass2", w.data, tag=bad) / "fault.json")
    assert body[T.KEY_SONGS]["totals"]["stopped_twice"] == 1 and w.run() == body
    assert any(bad in x and "stopped twice" in x and "SILENT RENDER" in x for x in w.lines)
    assert P.beside(w.data)["songs"][bad] == 0
    w.ledger.update(body)
    w.answered6()
    key = P.write_key(w.data)
    assert key["songs"][bad] == {"letters": None, "presets": {T.NOW: key["songs"][bad]["presets"][T.NOW]}} and bad not in key["order"]
    with pytest.raises(SystemExit, match="no song waits"):
        w.run(pass2=True)


def test_the_songs_seal_says_nothing_of_one_song(world):
    """The ledger is public: the same form for every song, a hash; whatever happened to a song shows in the counts alone."""
    w = world(songs={TAGS[5]: "tame_level", TAGS[6]: "same"})
    body = w.all_songs()[T.KEY_SONGS]
    assert set(body) == {"routes", "totals"} and set(body["routes"]) == set(TAGS)
    assert all(re.fullmatch("[0-9a-f]{64}", v) for v in body["routes"].values()) and not any(t in json.dumps(body["totals"]) for t in TAGS)
    assert body["totals"] == {"songs": 11, "searched": 10, "fell_back": {"tame_level": 1}, "stopped_twice": 0, "two_sounds": 9,
                              "enough_for_a_page": True, "renders": body["totals"]["renders"]}


def test_the_real_routes_records_are_read(monkeypatch, tmp_path, songs):  # noqa: F811
    """tk_route itself on the made-up plugin: its record is taken up, and its kept renders' scores are found in its halves.jsonl."""
    given = T.stub_settings()
    from tests.test_tk_route import SONG, folder_of, route

    rec = route(songs, given)
    preset = {"settings": given, "cls": "crunch"}
    state, got, path = P.song_record(SONG, preset, songs.data)
    assert state == "done" and got == json.loads(json.dumps(rec)) and path == folder_of(songs) / "route.json"
    halves = path.with_name("halves.jsonl")
    assert sha(halves) == got["halves"]["sha256"] and path.with_name("rebuilt.npy").exists()
    lines = [json.loads(x) for x in halves.read_text().splitlines()]
    first, last = (P.kept_score(lines, got["kept"][k]) for k in ("start", "trimmed"))
    assert 0 < last < first                                                       # the made-up plugin's search does gain
    with pytest.raises(SystemExit, match="another"):
        P.song_record(SONG, {**preset, "settings": {**given, T.EQ_BANDS[0]: "3"}}, songs.data)


def test_a_refusal_is_no_fault(world):
    w = world()
    w.run()
    from learn import tk_route
    w.mp.setattr(tk_route, "checked_route", lambda *a, **kw: P._stop("DISK GUARD"))
    with pytest.raises(SystemExit, match="DISK GUARD"):
        w.run()
    assert not list(T.root(w.data).rglob("fault.json"))


def test_a_song_made_from_another_preset_is_refused(world):
    w = world()
    w.all_songs()
    path = T.path_of("song", w.data, tag=TAGS[4]) / "route.json"
    good = json.loads(path.read_text())
    for change in ({"given_sha256": "0"}, {"tag": "x"}, {"cls": "x"}, {"schema": "x"}, {"route": "fallback"}):
        path.write_text(json.dumps({**good, **change}))
        with pytest.raises(SystemExit):
            w.run()
    for sha, why in (("x", "another recipe"), (None, "names no recipe")):         # RECORD_RECIPE_RULE
        path.write_text(json.dumps({**good, "recipe_sha256": sha}))
        with pytest.raises(SystemExit, match=why):
            P.song_record(TAGS[4], P._entry_now(w.data, T.board_entry())[TAGS[4]], w.data)
    path.write_text(json.dumps(good))
    path.with_name("fault.json").write_text("{}")
    with pytest.raises(SystemExit, match="no record allowed"):
        w.run()


def test_what_is_printed_names_no_song(world, capsys):
    w = world(songs={TAGS[5]: "tame_level", TAGS[6]: "same"})
    w.key()
    for line in w.lines:
        assert T.KEY_SONGS in line or not any(t in line for t in TAGS)
    assert any('"fell_back": {"tame_level": 1}' in x and '"two_sounds": 9' in x for x in w.lines)
    assert "a line about one song" in (T.root(w.data) / "logs" / "songs" / f"{TAGS[5]}.log").read_text()
    w.sealed()
    for argv in (["files"], ["install"], ["read", "--answers", str(w.answers([1] * 7))]):
        if argv[0] == "read":
            P.beside(w.data)
        P.main([*argv, "--data-dir", str(w.data)])
    said = capsys.readouterr().out
    assert not any(t in said for t in TAGS) and "Song" not in said


# --- the score beside --------------------------------------------------------------------------------------------------------------------

def test_the_pooled_score(world):
    import math

    w = world(songs={TAGS[5]: "tame_level"})
    w.run()
    with pytest.raises(SystemExit, match="not ended"):
        P.beside(w.data)
    w.all_songs()
    rec = P.beside(w.data)
    assert rec["songs"][TAGS[5]] == 0 and rec["songs"][TAGS[4]] == pytest.approx(math.log(0.5))
    assert rec["pooled"]["mean"] == pytest.approx(10 / 11 * math.log(0.5)) and rec["pooled"]["at_zero"] == 1
    assert rec["pooled"]["lo90"] < rec["pooled"]["mean"] < rec["pooled"]["hi90"] < 0 and rec["pooled"]["reading"] == "closer by the score"
    with pytest.raises(SystemExit, match="once"):
        P.beside(w.data)
    T.path_of("beside", w.data).unlink()
    (T.path_of("song", w.data, tag=TAGS[4]) / "halves.jsonl").write_text("{}\n")
    with pytest.raises(SystemExit, match="halves"):
        P.beside(w.data)


def test_a_kept_renders_score():
    lines = [{"render_sha256": "s", "a": 9.0, "b": 9.0}, {"render_sha256": "s", "a": 1.0, "b": 3.0}, {"render_sha256": "t", "a": None, "b": 4.0}]
    assert P.kept_score(lines, "s") == 2.0 and P.kept_score(lines, "t") == 4.0       # the last line; the half that is not blank
    for bad in ("u", None):
        with pytest.raises(ValueError):
            P.kept_score(lines, bad)
    with pytest.raises(ValueError):
        P.kept_score([{"render_sha256": "s", "a": 1.0, "b": float("inf")}], "s")


def test_the_scores_words():
    said = {(-0.05, 0.05): "not readable", (-0.04, -0.01): "not readable", (-0.3, -0.06): "closer", (0.06, 0.3): "farther", (-0.3, 0.1): "undecided",
            (None, None): "undecided"}
    for (lo, hi), word in said.items():
        assert P.score_reading(lo, hi).startswith(word)


# --- survey6 and the songs' seal come first -------------------------------------------------------------------------------------------------

STEPS = {"key": P.write_key, "files": P.stage_files, "match": lambda d: P.match(d, make=object), "cards": P.cards, "seal": P.seal_doc,
         "install": P.install, "read": lambda d: P.read(d / "a.json", d)}


@pytest.mark.parametrize("step", STEPS)
@pytest.mark.parametrize("flag, seal", [
    (None, S6), ({"answered": True, "answers_sha256": S6}, None), ({"answered": True, "answers_sha256": "7" * 64}, S6),
    ({"answered": "true", "answers_sha256": S6}, S6), ({"answered": False, "answers_sha256": S6}, S6), ({"answered": True}, S6)])
def test_nothing_of_the_page_opens_before_survey6(world, step, flag, seal):
    w = world()
    w.ledger.update(w.all_songs())
    if flag is not None:
        T.path_of("survey6_flag", w.data).write_text(json.dumps(flag))
    if seal:
        w.ledger[T.KEY_BRDI_ANSWERS] = {"sha256": seal}
    with pytest.raises(SystemExit, match="survey6"):
        STEPS[step](w.data)
    assert not (T.root(w.data) / "page").exists() and len(list(w.tk.rglob("*.xml"))) == 2


def test_no_key_before_the_songs_audit(world):
    w = world()
    body = w.all_songs()
    w.answered6()
    with pytest.raises(SystemExit, match=T.KEY_SONGS):
        P.write_key(w.data)
    for bad in ({"routes": {}}, {}, {**body[T.KEY_SONGS], "routes": {**body[T.KEY_SONGS]["routes"], TAGS[2]: "0"}},
                {**body[T.KEY_SONGS], "totals": {}}, {"routes": body[T.KEY_SONGS]["routes"]}, "x"):
        w.ledger[T.KEY_SONGS] = bad
        with pytest.raises(SystemExit, match=T.KEY_SONGS):
            P.write_key(w.data)
    assert not T.path_of("key", w.data).exists()
    w.ledger[T.KEY_SONGS] = {**body[T.KEY_SONGS], "audit": "made up"}
    assert P.write_key(w.data)["cards"] == 7


# --- the key ------------------------------------------------------------------------------------------------------------------------------

def test_the_key_takes_the_first_seven_that_have_a_card(world):
    skip = [ORDER[1], ORDER[4]]
    w = world(songs=dict(zip(skip, ("same", "tame_level"))))
    key = w.key()
    assert T.record_problems("key", key) == [] and key["cards"] == 7 and key["order"] == [t for t in ORDER if t not in skip][:7]
    for tag, s in key["songs"].items():
        assert (s["letters"] is None) == (tag in skip) and set(s["presets"]) == {T.NOW, T.TAME}
        assert s["letters"] is None or sorted(s["letters"].values()) == sorted([T.TAME, T.NOW])
    with pytest.raises(SystemExit, match="once"):
        P.write_key(w.data)


def test_a_thin_page_is_refused(world):
    w = world(songs={t: "same" for t in ORDER[:6]})
    w.ledger.update(w.all_songs())
    w.answered6()
    assert any('"enough_for_a_page": false' in x for x in w.lines)
    with pytest.raises(SystemExit, match="BRDTK-thin"):
        P.write_key(w.data)
    assert not T.path_of("key", w.data).exists()


def test_the_letters_are_blind_and_seeded_a_song():
    s = T.stub_settings()
    moved = {**s, T.EQ_BANDS[0]: "6"}
    neutral = T.stub_factory()["neutral"]
    tags = [f"t{i}" for i in range(200)]
    got = P.letters({t: {T.NOW: s, T.TAME: moved} for t in tags}, neutral)
    a = [got[t]["letters"]["A"] for t in tags]
    assert 70 < a.count(T.TAME) < 130 and got == P.letters({t: {T.TAME: moved, T.NOW: s} for t in reversed(tags)}, neutral)
    assert P.letters({"t3": {T.NOW: s, T.TAME: moved}}, neutral)["t3"] == got["t3"]             # a song's own, whatever else is there
    assert [x["letters"] for x in P.letters({t: {T.NOW: s, T.TAME: moved} for t in tags}, neutral, seed=1).values()] != [
        got[t]["letters"] for t in sorted(tags)]
    louder = {**s, T.OUTPUT: "3"}
    assert P.letters({"t": {T.NOW: s, T.TAME: louder}}, neutral)["t"]["letters"] is None         # the output gain is no difference


def test_two_presets_with_other_effects_are_no_card(world):
    w = world()
    w.all_songs()
    path = T.path_of("song", w.data, tag=ORDER[0]) / "route.json"
    rec = json.loads(path.read_text())
    rec["settings"]["delay/delayActive"] = "true"
    path.write_text(json.dumps(rec))
    if ORDER[0] == FIRST:
        w.ledger[T.KEY_PRE] = w.entry()[T.KEY_PRE]
    w.ledger.update(w.all_songs())
    w.answered6()
    with pytest.raises(SystemExit, match="effects"):
        P.write_key(w.data)


# --- the files and the cards -----------------------------------------------------------------------------------------------------------------

def test_the_files_say_the_song_and_the_letter_only(world):
    w = world()
    key = w.key()
    got = P.stage_files(w.data)
    assert P.stage_files(w.data) == got and list(got) == key["order"]                # resumes
    folder = P._page(w.data) / "staged"
    assert len(list(folder.iterdir())) == 14
    for path in folder.iterdir():
        body = json.loads(path.read_text())
        assert re.fullmatch(r"Song \d\d - [AB]\.xml", path.name) and body["name"] == path.stem and body["template"].endswith("Default.xml")
        letter, tag = path.stem[-1], f"stub-{path.stem[5:7]}"
        assert T.settings_sha(body["settings"]) == key["songs"][tag]["presets"][key["songs"][tag]["letters"][letter]]
    path.write_text(json.dumps({**body, "settings": {**body["settings"], T.EQ_BANDS[3]: "1"}}))
    with pytest.raises(SystemExit, match="does not hold"):
        P.stage_files(w.data)


def test_real_x_files(world, tmp_path):
    """The real writer and reader on a made-up X file: both letters from one template, nothing in a file says which entry it is."""
    from learn import tk_render as stub  # noqa: F401  (the stand-in is what the page finds)
    import importlib.util

    w = world()
    w.key()
    spec = importlib.util.spec_from_file_location("real_tk_render", P.PLUGIN_ROOT / "learn" / "tk_render.py")
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    from tests.test_tk_render import x_file

    x_file(tmp_path / "x" / "Default.xml", T.stub_settings())
    for name in ("write_preset", "read_preset"):
        w.mp.setattr(stub, name, getattr(real, name))
    w.mp.setattr(stub, "factory_root", lambda root=None: tmp_path / "x")
    P.stage_files(w.data)
    files = sorted((P._page(w.data) / "staged").iterdir())
    assert len(files) == 14
    for path in files:
        raw = path.read_bytes().lower()
        assert not any(x in raw for x in (b"brd", b"tame", b"stock", b"search")) and path.stem.lower().encode() in raw


def test_the_cards(world):
    w = world()
    key = w.key()
    w.fake_match()
    doc = P.cards(w.data)
    assert [c["song_id"] for c in doc["cards"]] == key["order"] and [c["card"] for c in doc["cards"]] == list(range(1, 8))
    notes = " ".join(doc["page_notes"])
    assert "turn up your monitor or headphones, not the plugin" in notes
    assert "headphones" in notes and "by its name" in notes and "editor closed" in notes and "saved in this page" in notes and P.PLUGIN in notes
    for c in doc["cards"]:
        closer, close, enough, di = c["questions"]
        assert c["presets"] == [f"{c['title']} - {L}" for L in "AB"] and c["files"] == [f"{n}.xml" for n in c["presets"]]
        assert c["db"] == f"survey8/{c['song_id']}" and c["letters"] == ["A", "B"] and "editor closed" in c["note"]
        assert [o["value"] for o in closer["options"]] == ["A", "B", "tie"] and closer["optional"] is False
        assert {o["value"] for o in close["options"]} == set(T.CLOSE_VALUES) and close["optional"] and close["per_letter"]
        assert enough["optional"] and "close enough to use?" in enough["label"]
        assert [b["label"] for b in c["checkboxes"]] == ["I looked at the knobs for this song", "I recognised one of the presets"]
        assert [(o["value"], o["label"]) for o in di["options"]] == [("good", "Good"), ("usable", "Usable"), ("bad", "Bad")] and di["optional"]
        saved = [q["id"] for q in c["questions"]] + [b["id"] for b in c["checkboxes"]] + [c["text"]["id"], *c["page_saves"]]
        assert sorted(saved) == sorted(T.PAGE_ANSWER) and c["page_saves"] == ["preset_heard_before_pick"]      # one answer a card, whole
    assert len({c["db"] for c in doc["cards"]}) == 7
    said = json.dumps(doc).lower()
    for word in (T.NOW, T.TAME, T.DIAL, "brd-", "stock", "search", "wah", "letters': {", "spread", "gain"):
        assert word not in said


def test_every_card_shows_the_part_of_the_song(world):
    w = world()
    w.key()
    w.fake_match()
    doc = P.cards(w.data)
    for c in doc["cards"]:
        i = TAGS.index(c["song_id"])
        start = 18.5 + 30 * i
        assert {k: c["window"][k] for k in ("start_s", "end_s", "file_s")} == {"start_s": start, "end_s": start + 10, "file_s": 435.6}
        clock = [f"{int(t // 60)}:{int(t % 60):02d}.5" for t in (start, start + 10)]
        assert c["window"]["text"] == f"Compare the presets at {clock[0]} to {clock[1]} of your song file, which is 7:16 long."
    assert not re.search(r"made (for|from|of|with)|fitted|based on", json.dumps(doc), re.I)       # true of one letter only: it stays off the page
    assert "Private" not in json.dumps(doc) and "a file" not in json.dumps(doc) and "at the times the card shows" in " ".join(doc["page_notes"])


@pytest.mark.parametrize("seconds, text", [(0, "0:00"), (18.5, "0:18.5"), (59.96, "1:00"), (60, "1:00"), (125.04, "2:05"), (601.7, "10:01.7")])
def test_a_time_as_the_card_says_it(seconds, text):
    assert P.clock(seconds) == text


@pytest.mark.parametrize("wrong", ["audio", "none", "late", "before"])
def test_a_window_that_is_not_the_songs_own_makes_no_card(world, wrong):
    w = world()
    tag = w.key()["order"][3]
    w.fake_match()
    stored = w.data / "stored" / tag
    if wrong == "audio":                                                             # the run was made again since, on another part
        (stored / "window.npz").write_text("other audio")
    elif wrong == "none":
        (stored / "window.json").unlink()
    else:
        (stored / "window.json").write_text(json.dumps({"start_s": 430.0 if wrong == "late" else -1.0, "duration_s": 435.6}))
    with pytest.raises(SystemExit, match="window"):
        P.cards(w.data)
    assert not T.path_of("cards", w.data).exists()


def test_every_card_plays_all_five_clips(world):
    w = world()
    w.key()
    w.fake_match()
    doc = P.cards(w.data)
    for c in doc["cards"]:
        assert [x["id"] for x in c["clips"]] == FIVE
        assert [x["label"] for x in c["clips"]] == ["Record", "Separated guitar", "DI", "DI + preset A", "DI + preset B"]
        for x in c["clips"]:
            assert x["file"] == f"clips/{c['song_id']}-{x['id']}.mp4" and x["sha256"] == sha(P._page(w.data) / x["file"])
        assert "both play through it" in c["clips_note"] and "after your pick" in c["clips_note"]
    assert len({x["file"] for c in doc["cards"] for x in c["clips"]}) == 35 == len(list((P._page(w.data) / "clips").iterdir()))


def test_no_list_of_tone_words_anywhere(world):
    """The user's rule of 2026-12-26: which is closer, and a free note. Every choice the page offers is one of these."""
    w = world()
    w.key()
    w.fake_match()
    doc = P.cards(w.data)
    offered = {"closer": ["A", "B", "tie"], "close": ["very", "close", "some", "far"], "enough": ["yes", "no"], "di": ["good", "usable", "bad"]}
    for c in doc["cards"]:
        assert {q["id"]: [o["value"] for o in q["options"]] for q in c["questions"]} == offered and c["text"]["kind"] == "text"
    assert not TONE.search(json.dumps([doc["page_notes"], [{k: v for k, v in c.items() if k != "title"} for c in doc["cards"]]]))


def test_the_page_says_the_same_of_both_letters(world):
    """Whatever a card holds for A it holds for B, the letter aside; the entries can change places and the cards do not change."""
    w = world()
    w.key()
    w.fake_match()
    doc = P.cards(w.data)
    for c in doc["cards"]:
        a, b = ({k: v for k, v in x.items() if k != "sha256"} for x in c["clips"][3:])
        assert {k: v.replace("A", "B") if k != "file" else v.replace("-A.", "-B.") for k, v in a.items()} == b
        assert c["presets"][0][:-1] == c["presets"][1][:-1] and c["files"][0].replace(" - A.", " - B.") == c["files"][1]
        assert set(c) - {"part"} == set(doc["cards"][0]) - {"part"}
    key = json.loads(T.path_of("key", w.data).read_text())
    swapped = {**key, "songs": {t: {**s, "letters": s["letters"] and dict(zip("AB", (s["letters"]["B"], s["letters"]["A"])))}
                                for t, s in key["songs"].items()}}
    for folder in ("staged", "final"):
        for path in (P._page(w.data) / folder).glob("*"):
            path.unlink()
    for name in ("key", "match", "cards"):
        T.path_of(name, w.data).unlink()
    T.path_of("key", w.data).write_text(json.dumps(swapped))
    w.fake_match()
    again = P.cards(w.data)
    assert again["cards"] == doc["cards"] and again["page_notes"] == doc["page_notes"]


@pytest.mark.parametrize("fault, says", [("schema", "older"), ("gone", "card 3"), ("changed", "card 3"), ("no clips", "card 1"),
                                         ("key", "another key or match"), ("match", "another key or match")])
def test_only_these_cards_are_sealed(world, fault, says):
    """Cards an older checkout made, cards whose clips are not there any more, and cards of another key or match."""
    w = world()
    w.key()
    w.fake_match()
    doc, path = P.cards(w.data), T.path_of("cards", w.data)
    clip = P._page(w.data) / "clips" / f"{ORDER[2]}-B.mp4"
    if fault == "gone":
        clip.unlink()
    elif fault == "changed":
        clip.write_text("another clip")
    else:
        path.write_text(json.dumps({**doc, **{"schema": {"schema": "tk-cards-1"}, "key": {"key_sha256": "0"}, "match": {"match_sha256": "0"},
                                              "no clips": {"cards": [{k: v for k, v in c.items() if k != "clips"} for c in doc["cards"]]}}[fault]}))
    with pytest.raises(SystemExit, match=says):
        P.seal_doc(w.data)


@pytest.mark.parametrize("letter", "AB")
@pytest.mark.parametrize("fault", ["gone", "changed"])
def test_a_clip_that_is_gone_stops_the_install(world, letter, fault):
    w = world()
    w.key()
    w.sealed()
    path = P._page(w.data) / "clips" / f"{ORDER[2]}-{letter}.mp4"
    path.unlink() if fault == "gone" else path.write_text("another clip")
    with pytest.raises(SystemExit, match="card 3"):
        P.install(w.data)
    assert not list(w.tk.glob("Song*"))


@pytest.mark.parametrize("left", [["A"], ["B"], ["di"], ["record", "guitar"], FIVE])
def test_a_card_without_all_its_clips_is_refused(world, left):
    w = world()
    w.key()
    w.fake_match()

    def fewer(tag, *a):
        seconds, got = made_up_clips(tag, *a)
        return seconds, [x for x in got if tag != ORDER[1] or x["id"] not in left]
    w.mp.setattr(P, "_song_clips", fewer)
    with pytest.raises(SystemExit, match="card 2"):
        P.cards(w.data)
    assert not T.path_of("cards", w.data).exists()


def test_cards_from_an_older_match_are_refused(world):
    """The level match before this change kept no render: its record has the older schema, and nothing is made from it."""
    w = world()
    w.key()
    rec = w.fake_match()
    T.path_of("match", w.data).write_text(json.dumps({**rec, "schema": "tk-match-1"}))
    for step in (P.cards, P.seal_doc):
        with pytest.raises(SystemExit, match="older"):
            step(w.data)


@pytest.mark.parametrize("text", ["today's output", "the stock one", "brd-x", "it uses a wah", "made by a search", "the trimmed one"])
def test_a_text_that_tells_is_refused(world, text):
    w = world()
    w.key()
    w.fake_match()
    w.mp.setattr(P, "LEVEL_NOTE", text)
    with pytest.raises(SystemExit, match="could tell"):
        P.cards(w.data)
    assert not T.path_of("cards", w.data).exists()


def test_a_name_that_tells_is_refused_but_a_songs_own_title_is_not(world):
    w = world()
    w.key()
    w.mp.setattr(P, "titles", lambda: {t: (f"Searching {t[-2:]} Today", "the wah solo") for t in TAGS})
    w.fake_match()
    real = P.preset_name
    for tells in ("tame", "stock", "brd-x"):
        w.mp.setattr(P, "preset_name", lambda title, letter, tells=tells: f"{title} - {letter} {tells}")
        with pytest.raises(SystemExit, match="could tell"):
            P.cards(w.data)
    w.mp.setattr(P, "preset_name", real)
    assert len(P.cards(w.data)["cards"]) == 7


def test_the_seal_holds_hashes_and_tags_only(world):
    w = world()
    key = w.key()
    w.fake_match()
    P.cards(w.data)
    body = P.seal_doc(w.data)[T.KEY_RELEASED]
    assert list(body["songs"]) == key["order"] and all(set(v) == {"A", "B"} for v in body["songs"].values())
    text = json.dumps(body)
    assert not any(x in text for x in (T.TAME, T.NOW, "Song ", "/")) and not any(
        s in text for v in key["songs"].values() for s in v["presets"].values())       # a preset's own hash would tell the letters
    w.data.joinpath(T.ROOT_DIR, "page", "key.json").write_text(json.dumps({**key, "time": "later"}))
    with pytest.raises(SystemExit, match="another key"):
        P.seal_doc(w.data)


# --- the level match -----------------------------------------------------------------------------------------------------------------------

def level_world(w, monkeypatch, broken=False):
    """A renderer whose level is the output gain and the EQ band the stand-in search moves. broken: once its output gain has changed, a
    preset with that band moved plays 3 dB louder than it should."""
    np = pytest.importorskip("numpy")
    from learn import board_tame_page as TP

    monkeypatch.setattr(TP, "t_default", lambda data=None: -20.0)
    monkeypatch.setattr(TP, "lufs_full", lambda y: float(20 * np.log10(np.sqrt(np.mean(np.square(y))))))
    for i, tag in enumerate(TAGS):
        np.save(T.counted_folder(tag, w.data) / "rebuilt.npy", np.random.default_rng(1).uniform(-0.1, 0.1, 4800))
        stem, rest = (np.random.default_rng(k + i).uniform(-0.2, 0.2, 4800) for k in (20, 40))
        np.savez(w.data / "stored" / tag / "window.npz", stem=stem, mix=stem + rest)
        T.counted_folder(tag, w.data).joinpath("window.npz").write_bytes((w.data / "stored" / tag / "window.npz").read_bytes())
    made = []

    def gain(x):
        out, band = (float(x[tuple(k.rsplit("/", 1))]) for k in (T.OUTPUT, T.EQ_BANDS[0]))
        return 10 ** ((round(out, 1) + band / 4 + (3 if broken and out != 0 and band else 0)) / 20)

    def make():
        made.append(T.StubRenderer(gain))
        return made[-1]
    return make, made


def test_the_level_match(world, monkeypatch):
    w = world()
    key = w.key()
    make, made = level_world(w, monkeypatch)
    P.stage_files(w.data)
    quiet = T.path_of("quiet", w.data)
    real = P._match_song

    def then_quiet(*a):
        quiet.write_text(json.dumps({"quiet": len(list((P._page(w.data) / "match-songs").glob("*"))) == 2}))
        return real(*a)
    monkeypatch.setattr(P, "_match_song", then_quiet)
    with pytest.raises(SystemExit, match="quiet"):                                 # stops between two songs, and goes on there
        P.match(w.data, make=make, log=w.log)
    assert len(list((P._page(w.data) / "match-songs").iterdir())) == 3 and not T.path_of("match", w.data).exists()
    quiet.write_text('{"quiet": false}')
    monkeypatch.setattr(P, "_match_song", real)
    rec = P.match(w.data, make=make, log=w.log)
    assert rec["renders"] == 56 == sum(r.renders for r in made) and list(rec["songs"]) == key["order"] and all(r.closed for r in made)
    assert not any(t in x for t in TAGS for x in w.lines if T.KEY_SONGS not in x)
    for tag, s in rec["songs"].items():
        assert s["spread_db"] <= 0.1 and s["target_lufs"] == -20.0
        for L, r in s["letters"].items():
            name = f"Song {tag[-2:]} - {L}.xml"
            was, now = (json.loads((P._page(w.data) / d / name).read_text())["settings"] for d in ("staged", "final"))
            assert {k for k in was if was[k] != now[k]} == {T.OUTPUT} and float(now[T.OUTPUT]) == r["gain_after"]
            assert r["file_sha256"] == sha(P._page(w.data) / "final" / name) and r["null_db"] < -100
            assert r["peak_after_dbfs"] == pytest.approx(-20 + 20 * 0.2385, abs=0.3)                 # uniform noise peaks 4.8 dB over its level
    with pytest.raises(SystemExit, match="once"):
        P.match(w.data, make=make)


@pytest.mark.parametrize("gone", ["di", "A", "B"])
def test_a_song_record_of_an_older_match_is_refused_first(world, monkeypatch, gone):
    """A song matched before its renders were kept has no clip to give: said before anything renders or is written."""
    w = world()
    key = w.key()
    make, made = level_world(w, monkeypatch)
    P.match(w.data, make=make, log=w.log)
    songs = P._page(w.data) / "match-songs"
    T.path_of("match", w.data).unlink()
    (songs / f"{key['order'][0]}.json").unlink()                                   # the first song would render: the fault is on the last
    path = songs / f"{key['order'][-1]}.json"
    rec = json.loads(path.read_text())
    (rec if gone == "di" else rec["letters"][gone]).pop("di_sha256" if gone == "di" else "render_sha256")
    path.write_text(json.dumps(rec))
    before, n = snap(P._page(w.data)), len(made)
    with pytest.raises(SystemExit, match="older"):
        P.match(w.data, make=make, log=w.log)
    assert snap(P._page(w.data)) == before and len(made) == n


def test_an_interrupted_songs_renders_are_all_counted(world, monkeypatch):
    np = pytest.importorskip("numpy")
    w = world()
    key = w.key()
    make, made = level_world(w, monkeypatch)
    real, saved = np.save, []

    def stops(path, y, *a, **kw):
        saved.append(path)
        if len(saved) == 4:                                                       # the second song's second letter, after all its renders
            raise RuntimeError("the disk is full")
        return real(path, y, *a, **kw)
    monkeypatch.setattr(np, "save", stops)
    with pytest.raises(RuntimeError):
        P.match(w.data, make=make, log=w.log)
    monkeypatch.setattr(np, "save", real)
    rec = P.match(w.data, make=make, log=w.log)
    assert rec["renders"] == sum(r.renders for r in made) == 64
    assert [rec["songs"][t]["renders"] for t in key["order"]] == [8, 16, 8, 8, 8, 8, 8] and any(x.startswith("64 renders") for x in w.lines)


@pytest.mark.parametrize("stop", [T.NotReady, T.SilentTrial])
def test_a_level_match_that_is_not_ready_or_silent_writes_nothing_of_that_song(world, monkeypatch, stop):
    w = world()
    w.key()
    make, _ = level_world(w, monkeypatch)
    P.stage_files(w.data)

    class Off(T.StubRenderer):
        def render(self, di32, select, x):
            if stop is T.NotReady:
                raise T.NotReady("made up")
            return super().render(di32, select, x)
    with pytest.raises(stop):
        P.match(w.data, make=lambda: Off(lambda x: 0.0), log=w.log)
    assert not T.path_of("match", w.data).exists() and not list((P._page(w.data) / "match-songs").glob("*"))
    silent = P.match(w.data, make=make, log=w.log)["renders"] - 56                 # a silent render was a render; one that never came was none
    assert silent == {T.NotReady: 0, T.SilentTrial: 1}[stop]


@pytest.mark.parametrize("over, plays", [(-12, 0), *((-0.01, x) for x in (0, 0.03, 0.06, 0.09)), (0.02, 0), (4, 0.03), (12, 0)])
def test_a_card_that_would_peak_over_the_limit_plays_lower_both_letters(world, monkeypatch, over, plays):
    """The searched preset plays the noise with one spike in it, so its peak is higher for its level. over: the page's level above the one
    at which that peak is at the limit; plays: dB on every render, so that the step of the output gain falls on either side of it."""
    np = pytest.importorskip("numpy")
    from learn import board_tame_page as TP

    w = world()
    w.key()
    make, _ = level_world(w, monkeypatch)

    class Spiked(T.StubRenderer):
        def render(self, di, select, x):
            y = np.array(super().render(di, select, x))
            if float(x[tuple(T.EQ_BANDS[0].rsplit("/", 1))]):
                y[1000] = 3 * np.max(np.abs(y))
            return y * 10 ** (plays / 20)
    spiked = Spiked(lambda x: 1.0).render(np.random.default_rng(1).uniform(-0.1, 0.1, 4800), 0, {tuple(T.EQ_BANDS[0].rsplit("/", 1)): "1"})
    level = -1 + TP.lufs_full(spiked) - P._peak_db(spiked) + over
    monkeypatch.setattr(TP, "t_default", lambda data=None: level)
    rec = P.match(w.data, make=lambda: Spiked(make()._gain), log=w.log)
    assert rec["renders"] == 56
    for s in rec["songs"].values():
        peaks = sorted(r["peak_after_dbfs"] for r in s["letters"].values())
        assert peaks[1] <= -1 + 1e-5 and peaks[1] - peaks[0] > 5 and s["spread_db"] <= 0.1001 and s["lowered"] == (over > 0)
        assert over < -1 or peaks[1] > -1.2                                               # not lower than it has to be
        assert s["target_lufs"] == pytest.approx(level - max(over, 0), abs=1e-3)
    assert f" {7 if over > 0 else 0} cards lowered for it" in w.lines[-1]


def test_a_final_that_still_peaks_over_full_scale_makes_no_page(world, monkeypatch):
    w = world()
    w.key()
    make, _ = level_world(w, monkeypatch)
    real, seen = P._peak_db, []
    monkeypatch.setattr(P, "_peak_db", lambda y: seen.append(1) or (0.01 if len(seen) == 4 else real(y)))      # the first card's last final
    with pytest.raises(SystemExit, match="on 1 song.*over 0 dBFS"):
        P.match(w.data, make=make, log=w.log)
    assert not T.path_of("match", w.data).exists()


def test_letters_too_far_apart_make_no_page(world, monkeypatch):
    w = world()
    w.key()
    make, _ = level_world(w, monkeypatch, broken=True)
    with pytest.raises(SystemExit, match="more than 0.5 dB"):
        P.match(w.data, make=make, log=w.log)
    assert not T.path_of("match", w.data).exists()


# --- the clips ------------------------------------------------------------------------------------------------------------------------------

def test_the_clips_levels():
    """One figure for A and B, one for the record and the guitar; all five lower together where a clip would peak too high."""
    lufs = {"record": -12.0, "guitar": -20.0, "di": -30.0, "A": -9.0, "B": -8.6}
    low = dict.fromkeys(FIVE, -60.0)
    got = P.clip_gains(lufs, low)
    assert got == pytest.approx({"record": 2.0, "guitar": 2.0, "di": 12.0, "A": -9.2, "B": -9.2})
    for c in FIVE:
        peaky = P.clip_gains(lufs, {**low, c: 1.0})
        down = {k: got[k] - peaky[k] for k in FIVE}
        assert max(down.values()) - min(down.values()) < 1e-9 and down[c] == pytest.approx(max(0, 1.0 + got[c] - P.CLIP_PEAK_DBFS))
    other = {**lufs, "A": lufs["B"], "B": lufs["A"]}                                     # the letters change places: nothing moves
    assert P.clip_gains(other, low) == got


def clip_world(w, monkeypatch):
    """The page's own clips on made-up audio, the encoder left out. -> (make, made, {clip's file name: what it was given})."""
    np = pytest.importorskip("numpy")
    from learn import board_page as BP

    make, made = level_world(w, monkeypatch)
    given = {}

    def write(y, out, cache):
        given[out.name] = np.array(y)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "wb") as f:
            np.save(f, y)
        return sha(out)
    monkeypatch.setattr(BP, "write_mp4", write)
    monkeypatch.setattr(P, "_song_clips", REAL_CLIPS)
    return make, made, given


def test_the_clips_are_the_level_matchs_own_renders(world, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_tame_page as TP

    w = world()
    key = w.key()
    make, made, given = clip_world(w, monkeypatch)
    rec = P.match(w.data, make=make, log=w.log)
    assert rec["renders"] == 56 == sum(r.renders for r in made)
    doc = P.cards(w.data)
    assert sum(r.renders for r in made) == 56 and len(given) == 35                       # the clips take no render
    assert [c["song_id"] for c in doc["cards"]] == key["order"]
    for c in doc["cards"]:
        tag, two = c["song_id"], json.loads(T.path_of("key", w.data).read_text())["songs"][c["song_id"]]["letters"]
        assert c["window"]["end_s"] - c["window"]["start_s"] == pytest.approx(4800 / 48000)      # the audio's own length
        y = {x: given[f"{tag}-{x}.mp4"] for x in FIVE}
        assert len({v.shape for v in y.values()}) == 1 and set(two) == {"A", "B"}
        di = np.load(T.counted_folder(tag, w.data) / "rebuilt.npy")
        stored = np.load(T.counted_folder(tag, w.data) / "window.npz")
        own = {"record": stored["mix"], "guitar": stored["stem"], "di": di,
               **{L: di * 10 ** (rec["songs"][tag]["letters"][L]["lufs_after"] / 20) / np.sqrt(np.mean(di ** 2)) for L in "AB"}}
        gain = {x: float(np.dot(y[x], own[x]) / np.dot(own[x], own[x])) for x in FIVE}
        for x in FIVE:
            np.testing.assert_allclose(y[x], own[x] * gain[x], atol=1e-6)                  # each its own sound, at one gain
        assert gain["A"] == pytest.approx(gain["B"], rel=1e-5) and gain["record"] == pytest.approx(gain["guitar"], rel=1e-9)
        lufs = {x: TP.lufs_full(y[x]) for x in FIVE}
        assert lufs["guitar"] == pytest.approx(lufs["di"], abs=1e-4) and abs(lufs["A"] - lufs["B"]) <= 0.1001
        assert (lufs["A"] + lufs["B"]) / 2 == pytest.approx(lufs["di"], abs=1e-3)
        assert max(P._peak_db(v) for v in y.values()) <= P.CLIP_PEAK_DBFS + 1e-6 and lufs["di"] <= P.CLIP_LUFS + 1e-6
    said = json.dumps(doc)
    assert not any(x in said for x in ("lufs", "dbfs", "render"))                          # no figure of a letter on the page


@pytest.mark.parametrize("letter", "AB")
@pytest.mark.parametrize("fault", ["gone", "changed", "di", "silent", "short"])
def test_a_letter_that_lost_its_render_makes_no_card(world, monkeypatch, letter, fault):
    np = pytest.importorskip("numpy")
    w = world()
    key = w.key()
    make, _, given = clip_world(w, monkeypatch)
    P.match(w.data, make=make, log=w.log)
    tag = key["order"][0]
    path = P._page(w.data) / "renders" / f"Song {tag[-2:]} - {letter}.npy"
    was = np.load(path)
    if fault == "gone":
        path.unlink()
    elif fault == "di":
        np.save(T.counted_folder(tag, w.data) / "rebuilt.npy", was)
    else:
        np.save(path, {"changed": -was, "silent": 0 * was, "short": was[:-1]}[fault])
        if fault != "changed":                                                             # the record agrees, the sound is still not right
            m = json.loads(T.path_of("match", w.data).read_text())
            m["songs"][tag]["letters"][letter]["render_sha256"] = sha(path)
            T.path_of("match", w.data).write_text(json.dumps(m))
    with pytest.raises(SystemExit):
        P.cards(w.data)
    assert not T.path_of("cards", w.data).exists() and not given


def test_the_clips_can_be_made_once_more_without_a_render(world, monkeypatch):
    """The encoder fails on the way: the renders are kept, so the step is only repeated."""
    pytest.importorskip("numpy")
    from learn import board_page as BP

    w = world()
    w.key()
    make, made, given = clip_world(w, monkeypatch)
    P.match(w.data, make=make, log=w.log)
    good = BP.write_mp4

    def stops(y, out, cache):
        if len(given) == 9:
            raise RuntimeError("the encoder stopped")
        return good(y, out, cache)
    monkeypatch.setattr(BP, "write_mp4", stops)
    with pytest.raises(RuntimeError):
        P.cards(w.data)
    monkeypatch.setattr(BP, "write_mp4", good)
    n = len(made)
    assert not T.path_of("cards", w.data).exists() and len(P.cards(w.data)["cards"]) == 7 and len(made) == n
    before = {p.name: p.read_bytes() for p in (P._page(w.data) / "clips").iterdir()}
    with pytest.raises(SystemExit, match="once"):
        P.cards(w.data)
    assert {p.name: p.read_bytes() for p in (P._page(w.data) / "clips").iterdir()} == before


def test_the_real_encoder_treats_both_letters_alike(world, monkeypatch):
    """macOS's own encoder on made-up audio: every clip decodes to one length, and no file says more than its sound."""
    import shutil
    import subprocess

    np, sf = pytest.importorskip("numpy"), pytest.importorskip("soundfile")
    if shutil.which("afconvert") is None:
        pytest.skip("macOS's afconvert writes the clips")
    from learn import board_page as BP

    real = BP.write_mp4
    w = world()
    w.key()
    make, _, _ = clip_world(w, monkeypatch)
    monkeypatch.setattr(BP, "write_mp4", real)
    monkeypatch.setattr(P, "MATCH_DB", 1.0)
    P.match(w.data, make=make, log=w.log)
    card = P.cards(w.data)["cards"][0]
    long, folder = {}, P._page(w.data)
    for x in card["clips"]:
        subprocess.run(["afconvert", str(folder / x["file"]), str(w.data / "x.wav"), "-f", "WAVE", "-d", "LEF32"], check=True)
        y, sr = sf.read(w.data / "x.wav")
        long[x["id"]] = (len(y), sr, y.ndim)
        assert float(np.max(np.abs(y))) < 1.0
        raw = (folder / x["file"]).read_bytes()
        assert not any(word in raw.lower() for word in (b"brd", b"tame", b"song ", b"/users"))
    assert len(set(long.values())) == 1 and long["A"][2] == 1


# --- the install --------------------------------------------------------------------------------------------------------------------------

def snap(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_the_install(world):
    w = world()
    w.key()
    w.sealed()
    mine, other = snap(w.tk), snap(w.other)
    rec = P.install(w.data)
    now = snap(w.tk)
    assert len(rec["installed"]) == 14 and {k: now[k] for k in mine} == mine and len(now) == len(mine) + 14 and snap(w.other) == other
    assert rec["stopped"] is None and not any(rec["morgan_change"].values())
    assert all(now[n] == (P._page(w.data) / "final" / n).read_bytes() for n in rec["installed"])
    with pytest.raises(SystemExit):
        P.install(w.data)
    (P._page(w.data) / "install.json").unlink()
    with pytest.raises(SystemExit, match="nothing is written"):
        P.install(w.data)
    assert snap(w.tk) == now


def test_a_change_in_the_other_plugins_folder_meanwhile_is_said(world, capsys):
    w = world()
    w.key()
    w.sealed()
    real = P._sha

    def then_changed(path):
        if str(path).startswith(str(w.tk)):
            (w.other / "Mine.xml").write_text("saved by the user just now")
        return real(path)
    w.mp.setattr(P, "_sha", then_changed)
    P.main(["install", "--data-dir", str(w.data)])
    assert "CHANGED during the install" in capsys.readouterr().out
    rec = json.loads((P._page(w.data) / "install.json").read_text())
    assert rec["morgan_change"] == {"added": [], "gone": [], "changed": ["Mine.xml"]} and len(rec["installed"]) == 14


@pytest.mark.parametrize("form", ["same", "case", "link", "folder"])
def test_one_name_that_exists_stops_everything(world, form):
    w = world()
    key = w.key()
    w.sealed()
    name = f"Song {key['order'][-1][-2:]} - B.xml"                                   # the last file of all
    if form == "link":
        (w.tk / name).symlink_to(w.tk / "nowhere.xml")
    elif form == "folder":
        (w.tk / name).mkdir()
    else:
        (w.tk / (name.upper() if form == "case" else name)).write_text("the user's")
    before = sorted(p.name for p in w.tk.iterdir())
    with pytest.raises(SystemExit, match="nothing is written") as e:
        P.install(w.data)
    assert name in str(e.value) and sorted(p.name for p in w.tk.iterdir()) == before and not (w.tk / "nowhere.xml").exists()


def test_a_file_that_appears_meanwhile_is_never_opened_for_writing(world):
    w = world()
    w.key()
    w.sealed()
    real, opened = builtins.open, []

    def racing(path, mode="r", *a, **kw):
        if str(path).startswith(str(w.tk)):
            opened.append(mode)
            if len(opened) == 5:
                pathlib.Path(path).write_text("the user's, just now")
        return real(path, mode, *a, **kw)
    w.mp.setattr(builtins, "open", racing)
    with pytest.raises(SystemExit, match="STOPPED after 4 of 14"):
        P.install(w.data)
    w.mp.setattr(builtins, "open", real)
    names = sorted(p.name for p in w.tk.glob("Song*"))
    assert set(opened) == {"xb"} and len(names) == 5                                 # nothing is taken back
    assert [p.name for p in w.tk.glob("Song*") if p.read_text() == "the user's, just now"]
    rec = json.loads((P._page(w.data) / "install.json").read_text())
    assert len(rec["installed"]) == 4 and "FileExistsError" in rec["stopped"]


def test_only_tone_kings_own_folder(world, tmp_path):
    w = world()
    ok = ["Song 01 - A.xml"]
    assert P.target_refusal(ok, w.tk) is None
    for folder in (w.other, w.other / "Sub", w.other.parent, w.tk.parents[1] / "Morgan Amps Suite" / "User"):
        assert "Morgan folder" in P.target_refusal(ok, folder)
    for folder in (w.tk.parent, w.tk / "Sub", w.tk.parent / "Artists", tmp_path, w.tk / ".." / ".." / P.PLUGIN / "User", "/"):
        assert "is not" in P.target_refusal(ok, folder)
    for bad in (["../x.xml"], ["Sub/x.xml"], ["/x.xml"], [".x.xml"], ["x.txt"], [""], ["a\0.xml"], []):
        assert P.target_refusal(bad, w.tk)
    assert "same name" in P.target_refusal(["Song.xml", "song.xml"], w.tk) and "MINE.xml is in" in P.target_refusal([*ok, "MINE.xml"], w.tk)


@pytest.mark.parametrize("to", ["other", "Sub"])
def test_a_link_to_another_folder_is_refused(world, to):
    w = world()
    w.key()
    w.sealed()
    aside = w.tk.with_name("Real")
    w.tk.rename(aside)
    w.tk.symlink_to(w.other if to == "other" else aside / "Sub")
    before = snap(w.other), snap(aside)
    with pytest.raises(SystemExit, match="Morgan folder" if to == "other" else "is not"):
        P.install(w.data)
    assert (snap(w.other), snap(aside)) == before


def test_the_install_waits_for_its_seal(world):
    w = world()
    w.key()
    w.sealed()
    good = w.ledger[T.KEY_RELEASED]
    for bad in (None, {}, {**good, "key_sha256": "0"}, {**good, "match_sha256": "0"}, {**good, "cards_sha256": "0"}, "x"):
        w.ledger[T.KEY_RELEASED] = bad
        with pytest.raises(SystemExit):
            P.install(w.data)
    w.ledger[T.KEY_RELEASED] = good
    final = next((P._page(w.data) / "final").iterdir())
    final.write_text(final.read_text() + " ")
    with pytest.raises(SystemExit, match="not the matched file"):
        P.install(w.data)
    assert len(list(w.tk.glob("Song*"))) == 0


def test_the_install_refusal_is_pure(world):
    w = world()
    e = {**w.entry(), T.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "m"}, T.KEY_RELEASED_MORE: {"key_sha256": "k", "match_sha256": "m"}}
    assert P.install_refusal(e, "k", "m", True) is None
    for args in (("k", "m", False), ("k", "m", None), ("x", "m", True), ("k", "x", True), (None, None, True)):
        assert P.install_refusal(e, *args)
    assert P.install_refusal({**e, T.KEY_RELEASED: {}}, None, None, True)            # two hashes that are missing never agree
    assert "not known" in P.install_refusal(e, "k", "m", True, more=True)
    e.update({T.KEY_READ_OUT: {"code": "BRDTK-level-keep"}, T.KEY_MORE_GO: {"go": True}})
    assert P.install_refusal(e, "k", "m", True, more=True) is None


def test_nothing_in_the_module_can_delete_or_rename_in_a_users_folder():
    tree = ast.parse(pathlib.Path(P.__file__).read_text())
    calls = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    assert not set(calls) & {"rename", "remove", "rmtree", "move", "rmdir", "copy", "copyfile", "copy2", "write_bytes"}
    fn = {n.name: ast.dump(n) for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert [n for n, body in fn.items() if "unlink" in body or "attr='replace'" in body] == ["_write_once"]      # its own temporary file


def test_the_folder_is_hashed_first_of_all(world, tmp_path, monkeypatch, capsys):
    """brd-tk-now's `prepare` refuses without this record: it needs nothing of the songs, the presets or the route."""
    w = world()
    w.data = tmp_path / "empty"
    w.drop = {T.KEY_NOW, T.KEY_PRE, T.KEY_PRE_LEAD}
    for name in ("board_tk_now", "tk_route", "tk_render"):
        monkeypatch.delattr(f"learn.{name}", raising=False)
        monkeypatch.setitem(sys.modules, f"learn.{name}", None)                  # an import of it fails
    P.main(["morgan", "--when", "before", "--data-dir", str(w.data)])
    assert capsys.readouterr().out == "2 files\n"
    assert T.record_problems("folder_hashes", json.loads(T.path_of("morgan_before", w.data).read_text())) == []
    assert [p.name for p in T.root(w.data).rglob("*") if p.is_file()] == [T.path_of("morgan_before", w.data).name]


def test_the_other_plugins_folder_before_and_after(world):
    w = world()
    with pytest.raises(SystemExit):
        P.morgan("after", w.data)
    before = snap(w.other)
    rec = P.morgan("before", w.data)
    assert T.record_problems("folder_hashes", rec) == [] and set(rec["files"]) == {"Mine.xml", "Sub/Deep.xml"} and "/" not in rec["folder"][:1]
    with pytest.raises(SystemExit, match="once"):
        P.morgan("before", w.data)
    assert snap(w.other) == before
    (w.other / "Sub" / "Deep.xml").write_text("changed")
    (w.other / "New.xml").write_text("new")
    (w.other / "Mine.xml").unlink()
    assert P.morgan("after", w.data)["differs"] == {"added": ["New.xml"], "gone": ["Mine.xml"], "changed": ["Sub/Deep.xml"]}
    with pytest.raises(SystemExit, match="User folder"):
        P.morgan("before", w.data, w.tk)
    with pytest.raises(SystemExit, match="when"):
        P.morgan("later", w.data)


# --- the read ------------------------------------------------------------------------------------------------------------------------------

READS = {"BRDTK-above": [1, 1, 1, 1, 1, 1, 0], "BRDTK-below": [0, 0, 0, 0, 0, 0, 1], "BRDTK-level-newer": [1, 1, 1, 1, 0.5, 0, 0],
         "BRDTK-level-keep": [0, 0, 0, 0, 0.5, 1, 1], "BRDTK-void": [1, 1, 1, 1, 1, None, None]}


def ready_to_read(w):
    w.key()
    w.sealed()
    P.beside(w.data)


@pytest.mark.parametrize("ticks", range(8))
@pytest.mark.parametrize("box", ["controls_seen", "preset_recognised"])
def test_any_number_of_ticked_cards_is_read(ticks, box):
    order = [f"t{i}" for i in range(7)]
    songs = {t: {"letters": dict(zip("AB", (T.TAME, T.NOW)))} for t in order}
    rec = P.page_read({"order": order, "songs": songs}, {t: {"closer": "A", box: i < ticks} for i, t in enumerate(order)})
    left = rec["beside"]["unticked"]
    assert rec["code"] == "BRDTK-above" and rec["share"]["cards"] == 7 and rec["beside"]["ticked"][box] == ticks
    assert (left is None) == (ticks == 7) and (left is None or (left["cards"], left["share"], left["lo90"] is None) == (7 - ticks, 1.0, ticks > 4))


@pytest.mark.parametrize("code", READS)
def test_every_cell_of_the_read(world, code):
    w = world(songs={ORDER[9]: "same", ORDER[10]: "tame_level"})
    ready_to_read(w)
    path = w.answers(READS[code])
    rec = P.read(path, w.data)
    assert rec["code"] == code and rec["cards"] == 7 and T.record_problems("read", rec) == []
    if code == "BRDTK-void":                                                        # no read: the page can still be read once
        assert rec["share"] is None and rec["beside"] is None and not T.path_of("read", w.data).exists()
        return
    assert rec["share"]["share"] == pytest.approx(sum(READS[code]) / 7) and json.loads(T.path_of("read", w.data).read_text()) == rec
    ties = rec["beside"]["same_as_ties"]
    assert ties["same_sound_songs"] == 2 and ties["songs"] == 9 and ties["share"] == pytest.approx((sum(READS[code]) + 1) / 9)
    assert rec["beside"]["score"]["songs"] == 11 and rec["beside"]["unticked"]["share"] == rec["share"]["share"]
    with pytest.raises(SystemExit, match="once"):
        P.read(path, w.data)


def hand_key(n, cards=None):
    tags = [f"t{i:02d}" for i in range(n)]
    return {"order": tags[:cards], "cards": len(tags[:cards]), "songs": {
        t: {"letters": {"A": T.TAME, "B": T.NOW} if i % 2 else {"A": T.NOW, "B": T.TAME}, "presets": {}} for i, t in enumerate(tags)}}


def test_every_sealed_state_is_reached_by_page_read():
    key, hit = hand_key(7), {}
    L = {t: {e: x for x, e in s["letters"].items()} for t, s in key["songs"].items()}
    for code, want in READS.items():
        got = P.page_read(key, {t: {"closer": "tie" if v == 0.5 else L[t][T.TAME if v else T.NOW]}
                                for t, v in zip(key["order"], want) if v is not None})
        hit[code] = got["state"]
    thin = P.page_read(hand_key(5), {"t00": {"closer": "A"}})
    hit[thin["code"]] = thin["state"]
    assert set(hit) == {c["code"] for c in T.BRDTK_TABLE} and all(s in T.brdtk_states() for s in hit.values()) and thin["share"] is None


def test_only_closer_moves_the_cell():
    key = hand_key(7)
    base = {t: {"closer": "A"} for t in key["order"]}
    got = P.page_read(key, base)
    loud = {t: {**a, "close": {"A": "far", "B": "very"}, "enough": "no", "controls_seen": True, "preset_recognised": True, "note": "x"}
            for t, a in base.items()}
    other = P.page_read(key, loud)
    assert (got["code"], got["state"], got["share"]) == (other["code"], other["state"], other["share"])
    assert other["beside"]["unticked"] is None and other["beside"]["ticked"] == {"controls_seen": 7, "preset_recognised": 7}


def test_what_stands_beside_the_read():
    key = hand_key(9, cards=7)
    key["songs"]["t08"]["letters"] = None
    a = {t: {"closer": "B" if i % 2 == 0 else "A"} for i, t in enumerate(key["order"])}          # brd-tk-tame on every card ...
    a["t06"] = {"closer": "A", "controls_seen": True}                                            # ... but one, where he looked
    a["t01"].update(preset_recognised=True, close={"A": "very", "B": "some"}, enough="yes")
    a["t00"].update(close={"A": "close", "B": "close"}, enough="no")
    a["t02"].update(close={"B": "far", "A": ""})
    b = P.page_read(key, a)["beside"]
    assert b["unticked"]["cards"] == 5 and b["unticked"]["share"] == 1.0 and b["ticked"] == {"controls_seen": 1, "preset_recognised": 1}
    assert b["same_as_ties"]["same_sound_songs"] == 1 and b["same_as_ties"]["share"] == pytest.approx(6.5 / 8)
    assert b["ratings"][T.TAME] == {"rated": 3, "mean": pytest.approx(5 / 3)} and b["ratings"][T.NOW] == {"rated": 2, "mean": 1.5}
    assert b["ratings"]["gap"]["cards"] == 2 and b["ratings"]["gap"]["mean"] == 1.0
    assert b["enough"] == {"yes": 1, "no": 1, "yes_when_closer": {T.TAME: 1, T.NOW: 0, "tie": 0}}


def test_the_di_answers_stand_beside_and_move_nothing():
    key = hand_key(7)
    base = {t: {"closer": "A"} for t in key["order"]}
    said = {t: {**a, "di": d, "preset_heard_before_pick": d == "bad"} for (t, a), d in zip(base.items(), ("good", "good", "usable", "bad", "bad", None, ""))}
    plain, got = P.page_read(key, base), P.page_read(key, said)
    assert (got["code"], got["state"], got["share"], got["prefs"]) == (plain["code"], plain["state"], plain["share"], plain["prefs"])
    assert got["beside"]["di"] == {"good": 2, "usable": 1, "bad": 2} and plain["beside"]["di"] == {"good": 0, "usable": 0, "bad": 0}
    assert got["beside"]["heard_before_pick"] == 2 and plain["beside"]["heard_before_pick"] == 0
    mine = {"di": 0, "heard_before_pick": 0, "picked_first": 0}
    assert {**got["beside"], **mine} == {**plain["beside"], **mine}


@pytest.mark.parametrize("heard", range(8))
def test_the_share_without_the_cards_heard_first(heard):
    """Declared beside the read, by `unticked`'s rule: the cards on which no letter's clip was played before the pick."""
    key = hand_key(7)
    L = {t: {e: x for x, e in s["letters"].items()} for t, s in key["songs"].items()}
    answers = {t: {"closer": L[t][T.NOW if i < heard else T.TAME], "preset_heard_before_pick": i < heard} for i, t in enumerate(key["order"])}
    got = P.page_read(key, answers)
    left = got["beside"]["picked_first"]
    assert T.picked_first({**answers, "t00": {"preset_heard_before_pick": False}}) == [t for i, t in enumerate(key["order"]) if i >= max(heard, 1)]
    assert got["share"]["cards"] == 7 and got["beside"]["heard_before_pick"] == heard and (left is None) == (heard == 7)
    if left:
        want = T.brdtk_share([(t, 1.0) for t in key["order"][heard:]])
        assert left == want and left["cards"] == 7 - heard and left["share"] == 1.0
    assert got["code"] == P.page_read(key, {t: {"closer": a["closer"]} for t, a in answers.items()})["code"]


@pytest.mark.parametrize("bad", [{"t00": {"closer": "A", "di": "fine"}}, {"t00": {"closer": "C"}}, {"t00": {"closer": "a"}}, {"zz": {"closer": "A"}},
                                 {"t00": {"closer": "A", "enough": "maybe"}}, {"t00": {"closer": "A", "close": {"A": "great"}}}])
def test_an_answer_the_page_cannot_give_is_refused(bad):
    key = hand_key(7)
    with pytest.raises(SystemExit):
        P.page_read(key, {**{t: {"closer": "A"} for t in key["order"]}, **bad})


def test_the_read_waits_for_the_sealed_answers(world):
    w = world()
    ready_to_read(w)
    path = w.answers([1, 1, 1, 1, 1, None, None])
    del w.ledger[T.KEY_READ]
    with pytest.raises(SystemExit, match="5 of 7 cards are answered: too few"):       # said before anything is unblinded or sealed
        P.read(path, w.data)
    path = w.answers([1] * 7)
    w.ledger[T.KEY_READ] = {"sha256": "0"}
    with pytest.raises(SystemExit, match="not the ones"):
        P.read(path, w.data)
    w.answers([1] * 7)
    good = w.ledger[T.KEY_RELEASED]
    w.ledger[T.KEY_RELEASED] = {**good, "key_sha256": "0"}
    with pytest.raises(SystemExit, match="not the ones"):
        P.read(path, w.data)
    w.ledger[T.KEY_RELEASED] = good
    assert P.read(path, w.data)["code"] == "BRDTK-above"


# --- the more cards -----------------------------------------------------------------------------------------------------------------------------

def test_the_more_cards(world):
    w = world()
    ready_to_read(w)
    first = READS["BRDTK-level-newer"]
    steps = (P.write_key, P.stage_files, P.cards, P.seal_doc, P.install)

    def refused():
        for step in steps:
            with pytest.raises(SystemExit):
                step(w.data, more=True)
        assert not P._file("key", w.data, True).exists()
    refused()
    P.read(w.answers(first), w.data)
    refused()                                                                        # the read is not sealed
    w.ledger[T.KEY_READ_OUT] = {"code": "BRDTK-level-newer"}
    refused()                                                                        # no yes of the user's
    w.ledger[T.KEY_MORE_GO] = {"go": True}
    key = P.write_key(w.data, more=True)
    assert key["order"] == ORDER[7:11] and key["first_card"] == 8
    P.stage_files(w.data, more=True)
    w.sealed(more=True)
    assert [c["card"] for c in json.loads(P._file("cards", w.data, True).read_text())["cards"]] == [8, 9, 10, 11]
    assert len(P.install(w.data, more=True)["installed"]) == 8 and T.KEY_RELEASED_MORE in w.ledger
    with pytest.raises(SystemExit, match="changed after they were read"):
        P.read(w.answers([0, *first[1:], 1, 1, 1, 1], more=True), w.data, more=True)
    rec = P.read(w.answers([*first, 1, 1, 1, 1], more=True), w.data, more=True)
    assert rec["cards"] == 11 and rec["code"] == "BRDTK-above" and rec["share"]["share"] == pytest.approx(8.5 / 11)
    refused_again = pytest.raises(SystemExit)
    with refused_again:
        P.write_key(w.data, more=True)


def test_no_more_cards_after_a_decided_read(world):
    w = world()
    ready_to_read(w)
    P.read(w.answers(READS["BRDTK-above"]), w.data)
    w.ledger.update({T.KEY_READ_OUT: {"code": "BRDTK-above"}, T.KEY_MORE_GO: {"go": True}})
    with pytest.raises(SystemExit, match="not known"):
        P.write_key(w.data, more=True)


# --- the whole chain, by its commands --------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("code", READS)
def test_the_whole_chain(world, monkeypatch, capsys, code):
    """Every command in order on 11 made-up songs, one of them on Lead and one that fell back, from the first song to the read."""
    pytest.importorskip("numpy")
    w = world(lead=[ORDER[2]], songs={ORDER[3]: "tame_level"})
    from learn import product_parity as PP
    from learn import tk_render                                                      # the stand-in: it is in place by now

    monkeypatch.setattr(PP, "disk_guard", lambda: None)
    monkeypatch.setattr(PP, "machine_check", lambda: None)

    def cmd(*argv):
        P.main([*argv, "--data-dir", str(w.data)])
        out = capsys.readouterr().out
        for line in out.splitlines():
            at = line.find("{")
            if line != "{" and line.startswith(("after the audit", "{")):
                body = json.loads(line[at:])
                w.ledger.update({k: v for k, v in body.items() if k.startswith("phase_")})
        return out
    cmd("morgan", "--when", "before")
    for _ in range(3):
        cmd("run")
    assert T.KEY_SONGS in w.ledger
    cmd("beside")
    with pytest.raises(SystemExit, match="survey6"):
        cmd("key")
    w.answered6()
    assert cmd("key") == "7 cards\n"
    cmd("files")
    make, _ = level_world(w, monkeypatch)
    monkeypatch.setattr(tk_render, "new_renderer", make)
    cmd("match")
    cmd("cards")
    with pytest.raises(SystemExit, match=T.KEY_RELEASED):
        cmd("install")
    w.ledger.update(json.loads(cmd("seal")))
    assert "14 files installed" in cmd("install") and len(list(w.tk.glob("Song*"))) == 14
    out = cmd("read", "--answers", str(w.answers(READS[code])))
    assert json.loads(out.splitlines()[0])["code"] == code and not any(t in out for t in TAGS)
    assert (w.ledger.get(T.KEY_READ_OUT) or {}).get("code") == (None if code == "BRDTK-void" else code)
    cmd("morgan", "--when", "after")
    if code in T.NOT_KNOWN_CELLS:
        w.ledger[T.KEY_MORE_GO] = {"go": True}
        for step in ("key", "files", "match", "cards"):
            cmd(step, "--more")
        w.ledger.update(json.loads(cmd("seal", "--more")))
        cmd("install", "--more")
        out = cmd("read", "--more", "--answers", str(w.answers([*READS[code], 1, 1, 1], more=True)))
        assert json.loads(out.splitlines()[0])["cards"] == 10 and T.KEY_READ_MORE_OUT in w.ledger
