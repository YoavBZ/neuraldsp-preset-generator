"""Phase B's three units joined, on made-up songs: `morgan --when before`, brd-tk-now's runner behind a made-up `claude`, the songs'
route on a made-up plugin, the page and its read, each by its own command and each on the files the one before it wrote. The ledger
starts with Phase B's guard alone; it gets nothing but what the commands print and what the orchestrator writes by hand."""

import json
import pathlib

import pytest

from learn import board_tk as T
from learn import board_tk_now as N
from learn import board_tk_page as P
from learn import tk_render as R
from learn import tk_route as TK
from tests import test_board_tk_now as TN
from tests import test_tk_route as TR
from tests.test_tk_route import stock  # noqa: F401  (a fixture)

TAGS = T.STUB_TAGS
FIRST = T.check_tags(TAGS)["first"]


class Chain(TN.World):
    """brd-tk-now's made-up machine, with the real route and page behind it and one ledger for all."""

    def __init__(self, tmp_path, monkeypatch):
        super().__init__(tmp_path, monkeypatch)
        T.path_of("morgan_before", self.data).unlink()                          # the page's own command writes it here
        self.now, self.breaks, self.made = None, {}, []
        import numpy as np

        from learn import board_build as BB
        from learn import board_dial_run as DR
        from learn import board_page as BP
        from learn import board_tame_page as TP
        from learn import product_parity as PP
        from learn import product_rebuild as PR

        run_song, self.clips = P._run_song, {}

        def clip(y, out, cache):                                                # the encoder left out: what it is given is kept
            self.clips[out.name] = np.array(y)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(self.clips[out.name].tobytes())
            return P._sha(out)

        def named(tag, *a):
            self.now = tag
            return run_song(tag, *a)
        for obj, name, value in (
                (T, "board_entry", lambda: self.ledger), (P, "PRESETS", self.presets / "Neural DSP"), (P, "_run_song", named),
                (P, "titles", lambda: {t: (title, None) for title, t in self.titles.items()}),
                (R, "new_renderer", self.renderer), (BP, "write_mp4", clip), (PP, "disk_guard", lambda: None), (PP, "machine_check", lambda: None),
                (TP, "t_default", lambda data=None: -20.0), (DR, "released_songs", lambda: [["released", t] for t in TAGS]),
                (BB, "carrier_checks", lambda x, gin, **_: (x, {"why": None})), (PR, "lufs_carrier_checks", lambda x, gin, **_: (x, {"why": None})),
                (PR, "average_refusal", lambda path=None: None), (T, "BUDGETS", {"step1": 25, "rooms": 6, "mics_eq": 10}),
                (TK, "half_judge", TR.level_halves),
                (T, "search_config", lambda data=None, entry=None: TR.CONFIG)):
            monkeypatch.setattr(obj, name, value)
        self.ledger = T.stub_entry("B")                                         # after the budgets: the declaration names them
        for tag in TAGS:
            TR.stored_song(self.data, tag, cls="clean" if tag == TAGS[1] else "crunch")

    def renderer(self):
        """The made-up plugin: a song named in `breaks` loses it on the way, as many passes as it says."""
        chain = self

        class Renderer(T.StubRenderer):
            def render(self, di, select, x):
                if chain.breaks.get(chain.now) and self.renders == 3:
                    chain.breaks[chain.now] -= 1
                    raise RuntimeError("the plugin stopped")
                return super().render(di, select, x)
        self.made.append(Renderer(TR.loud))
        return self.made[-1]

    def page(self, *argv):
        P.main([*argv, "--data-dir", str(self.data)])

    def stub(self, tag):
        return json.loads(T.path_of("now_preset", self.data, tag=tag).read_text())


@pytest.fixture
def chain(tmp_path, monkeypatch, stock):  # noqa: F811
    TR.need_audio()
    return Chain(tmp_path, monkeypatch)


def test_from_the_folder_hash_to_the_read(chain, capsys):
    c, lead, other, twice, heavier = chain, TAGS[2], TAGS[4], TAGS[6], TAGS[5]

    def out(step, *argv):
        capsys.readouterr()
        step(*argv)
        return capsys.readouterr().out

    def body(text):
        """The one ledger body a command printed."""
        got = [json.loads(line[line.index("{"):]) for line in text.splitlines() if '{"phase_' in line]
        assert len(got) == 1
        return got[0]

    def refused(match, step, *argv):
        with pytest.raises(SystemExit, match=match):
            step(*argv)

    # brd-tk-now
    c.plan = {"Title 1": ["clean"], "Title 2": ["lead"], "Title 3": ["outside", "ok"], "Title 5": ["heavier"]}
    refused("hashed", c.cmd, "prepare", "--commit", TN.COMMIT)
    assert out(c.page, "morgan", "--when", "before") == "1 files\n"
    c.cmd("prepare", "--commit", TN.COMMIT)
    c.cmd("check")
    c.cmd("route")
    refused("one rerun", c.cmd, "collect")
    c.cmd("prepare", "--commit", TN.COMMIT, "--again")
    c.cmd("route")
    seal = body(out(c.cmd, "collect"))
    assert seal == body(out(c.cmd, "seal")) and set(seal) == {T.KEY_NOW}
    refused(T.KEY_NOW, c.page, "run")
    refused(T.KEY_NOW, N.load_entry, c.data)
    c.ledger.update(seal)
    entry = c.entry()
    assert entry["lead"] == [lead] and entry["substitutes"] == {"heavier": [heavier]} and len(c.calls) == 14

    # the first song, the Lead one, the rest: one stops once, one twice
    c.breaks = {other: 1, twice: 2}
    seal = body(out(c.page, "run"))
    assert seal == {T.KEY_PRE: {"tkp": "TKP-ok", "sha256": P._sha(T.path_of("pre", c.data, tag=FIRST))}}
    refused(T.KEY_PRE, TK.main, ["song", other, "--data-dir", str(c.data)])
    c.ledger.update(seal)
    n = len(c.made)
    TK.main(["song", FIRST, "--data-dir", str(c.data)])                          # the route's own command takes up the same record
    assert len(c.made) == n
    c.ledger.update(body(out(c.page, "run")))
    assert c.ledger[T.KEY_PRE_LEAD]["tkp"] == "TKP-ok" and T.path_of("pre", c.data, tag=lead).exists()
    for tag in (other, twice):
        refused("recorded first", c.page, "run")
        doc = json.loads(next(x for x in capsys.readouterr().out.splitlines() if x.startswith("{")))
        assert doc["tag"] == tag
        T._stub_write(T.path_of("cause", c.data, tag=tag), {**doc, "cause": "made up"})
        if tag == other:                                                        # its second run ends, and the queue goes on to the next stop
            refused("recorded first", c.page, "run", "--pass2")
    songs = body(out(c.page, "run", "--pass2"))
    total = songs[T.KEY_SONGS]["totals"]
    assert (total["songs"], total["stopped_twice"], total["searched"], total["fell_back"]) == (11, 1, 10, {})
    assert total["renders"] == sum(json.loads((T.counted_folder(t, c.data) / "route.json").read_text())["renders"] for t in TAGS if t != twice)
    assert body(out(c.page, "run")) == songs
    routes = {t: json.loads((T.counted_folder(t, c.data) / "route.json").read_text()) for t in TAGS if t != twice}
    for t, rec in routes.items():                                               # each search began from what the runs made, effects and all
        given = c.stub(t)
        assert rec["given_sha256"] == entry["presets"][t] and rec["cls"] == given["cls"] and T.dry(rec["settings"])[1] == T.dry(given["settings"])[1]
        assert T.channel_of(rec["settings"]) == given["channel"]
    assert (routes[TAGS[1]]["cls"], routes[TAGS[1]]["levelling"], routes[TAGS[1]]["class_clash"]) == ("clean", T.LEVELLING["clean"], False)
    assert T.is_on(routes[FIRST]["settings"], "reverb/reverbActive") and not T.is_on(routes[heavier]["settings"], "reverb/reverbActive")
    c.page("beside")

    # the page
    refused("survey6", c.page, "key")
    T._stub_write(T.path_of("survey6_flag", c.data), {"answered": True, "answers_sha256": "6" * 64})
    c.ledger[T.KEY_BRDI_ANSWERS] = {"sha256": "6" * 64}
    refused(T.KEY_SONGS, c.page, "key")
    c.ledger.update(songs)
    for step, says in (("key", "7 cards\n"), ("files", "14 files, each parsed back\n"), ("match", "56 renders"),
                       ("cards", "7 cards in cards.json, 35 clips in clips/, 0 renders\n")):
        n = sum(r.renders for r in c.made)
        assert says in out(c.page, step) and sum(r.renders for r in c.made) - n == (56 if step == "match" else 0)
    refused(T.KEY_RELEASED, c.page, "install")
    c.ledger.update(json.loads(out(c.page, "seal")))
    said = out(c.page, "install")
    assert "14 files installed" in said and "unchanged" in said
    key, names = json.loads(T.path_of("key", c.data).read_text()), {t: title for title, t in c.titles.items()}
    assert twice not in key["order"] and len(key["order"]) == 7
    for card in json.loads(T.path_of("cards", c.data).read_text())["cards"]:    # what the page plays, on the real route's own files
        assert [x["id"] for x in card["clips"]] == ["record", "guitar", "di", "A", "B"] and "1:01.5 to 1:07 of your song file" in card["window"]["text"]
        assert len({c.clips[x["file"].split("/")[1]].shape for x in card["clips"]}) == 1 and card["window"]["file_s"] == 200.25
    for t in key["order"]:                                                      # what he loads is the entry's preset, at another output gain
        for letter, e in key["songs"][t]["letters"].items():
            held = R.read_preset(P.PRESETS / P.PLUGIN / "User" / f"{names[t]} - {letter}.xml")
            want = (routes[t] if e == T.TAME else c.stub(t))["settings"]
            assert {k for k in want if held[k] != want[k]} <= {T.OUTPUT}

    # the read
    answers = pathlib.Path(c.data) / "answers.json"
    T._stub_write(answers, {"answers": {t: {"closer": next(x for x, e in key["songs"][t]["letters"].items() if e == T.TAME)} for t in key["order"]}})
    refused("7 of 7 cards are answered", c.page, "read", "--answers", str(answers))
    c.ledger[T.KEY_READ] = {"sha256": P._sha(answers)}
    assert body(out(c.page, "read", "--answers", str(answers)))[T.KEY_READ_OUT]["code"] == "BRDTK-above"
    assert out(c.page, "morgan", "--when", "after") == "1 files; 0 added; 0 gone; 0 changed\n"


def test_every_command_stops_on_a_ledger_without_phase_bs_keys(chain, capsys):
    """Each guard asks `board_entry` alone, origin/main's ledger: with no Phase B there, nothing is written by any command."""
    c = chain
    c.ledger = {k: v for k, v in c.ledger.items() if k != T.KEY_AMEND_6}
    before = sorted(c.data.rglob("*"))
    for step, argv in [(c.cmd, a) for a in (["prepare", "--commit", TN.COMMIT], ["check"], ["route"], ["collect"])] + [
            (c.page, a) for a in (["morgan", "--when", "before"], ["run"], ["run", "--pass2"], ["beside"], ["key"], ["files"], ["match"],
                                  ["cards"], ["seal"], ["install"], ["read", "--answers", "x"], ["morgan", "--when", "after"])] + [
            (lambda *a: TK.main([*a, "--data-dir", str(c.data)]), ["song", FIRST])]:
        with pytest.raises(SystemExit) as e:
            step(*argv)
        assert T.KEY_AMEND_6 in str(e.value) or "survey6" in str(e.value) or T.KEY_BRDI_ANSWERS in str(e.value), (argv, str(e.value))
    assert sorted(c.data.rglob("*")) == before and not c.made and not c.calls and not c.root.exists()


def test_the_three_units_hold_their_interfaces():
    assert all(T.signature_problems(m) == [] == T.guard_problems(m) for m in (TK, N, P)) and T.signature_problems(TK, T.SIGNATURES_B) == []
