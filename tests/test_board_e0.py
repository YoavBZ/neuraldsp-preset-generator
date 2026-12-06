"""brd-now's runner (`learn/board_e0.py`): the prompt, the made-up titles, the root's sandbox, the plugin check, the
cited-source flag, the one-rerun rule, the replay command and the entry (pure parts; nothing runs)."""
import json
import pathlib
import random

import pytest

from learn import board as B
from learn import board_e0 as E
from learn import real_song_exam as X

BUILT = {"tag": "aaaaaaaaaaaa", "kind": "built", "song": "/x/song.wav", "span": [0.0, 10.0], "class_answer": "crunch"}
REAL = {"tag": "bbbbbbbbbbbb", "kind": "real", "song": "/x/made-up.mp3", "sha256": "0" * 64, "span": [262.5, 285.0],
        "title": "Made-Up Song", "artist": "Made-Up Band", "part": "solo", "guitar": "Made-Up Player"}


def prompt(inp, title="Demo 07", artist=E.ARTIST_BUILT):
    return E.prompt_for(inp, title, artist, "song-01.flac", "0:00.0", "0:10.0", "/py", "/data")


def test_a_built_song_gets_the_title_and_one_class_answer():
    p = prompt(BUILT)
    base = X.PROMPT.format(song="Demo 07", artist=E.ARTIST_BUILT, audio="song-01.flac", start="0:00.0", end="0:10.0",
                           python="/py", data="/data")
    assert '"Demo 07" by an unsigned band' in p
    assert p.count("the part is clearly driven, not heavy") == 1
    assert p.replace("the part is clearly driven, not heavy; ", "") == base       # the exam's prompt, word for word
    assert "the part is clean" in prompt(dict(BUILT, class_answer="clean"))
    assert "Made-Up Player" not in p


def test_a_real_song_is_the_exams_prompt_and_names_one_lead_only_when_asked():
    plain = prompt(dict(REAL, guitar_line=None), "Made-Up Song", "Made-Up Band")
    assert plain == X.PROMPT.format(song="Made-Up Song", artist="Made-Up Band", audio="song-01.flac", start="0:00.0",
                                    end="0:10.0", python="/py", data="/data")
    two = prompt(dict(REAL, guitar_line="Made-Up Player"), "Made-Up Song", "Made-Up Band")
    assert two.count("It is Made-Up Player's lead guitar.") == 1 and "clean" not in two.split("To save")[0]


def test_made_up_titles_are_new():
    rng = random.Random(1)
    taken = [E.TITLE_FORM.format(n) for n in range(1, 99)]
    assert E.made_up_title(rng, taken) == "Demo 99"
    with pytest.raises(SystemExit):
        E.made_up_title(rng, taken + ["Demo 99"])


def test_the_roots_sandbox_keeps_its_own_name_and_denies_the_exams(tmp_path):
    root = pathlib.Path.home() / "made-up-root"
    w, runs, plugin, venv, sdir, keep = X.research_roots(root)
    assert runs == root / "runs" and keep == ("made-up-root", ".pyenv")
    s = X.run_settings("aaaaa", ["aaaaa", "bbbbb"], {"permissions": {"deny": []}}, ["made-up-root", "gtr-q", ".pyenv"],
                       [], {}, runs / "aaaaa", root=root)
    deny = s["permissions"]["deny"]
    assert "Read(~/gtr-q/**)" in deny and not any("made-up-root/**" in d and "Read(~/" in d for d in deny)
    assert f"Read(/{runs / 'bbbbb'}/**)" in deny and f"Edit(/{plugin}/**)" in deny and f"Read(/{sdir}/**)" in deny
    assert s["env"]["TMPDIR"] == str(runs / "aaaaa" / "tmp")
    assert X.run_allowed(runs / "aaaaa", root=root)[:3] == (runs / "aaaaa", plugin, venv)
    assert X.research_roots() == (X.WORK, X.RUNS, X.PLUGIN, X.VENV, X.SETTINGS_DIR, X.HOME_KEEP)   # the exam's own
    with pytest.raises(SystemExit):
        X.research_roots(tmp_path / "deep" / "root")


def test_the_plugin_check_finds_words_and_truth_files():
    texts = {"skills/a.md": "nothing here", "b.json": "made-up Demo 07 text"}
    assert E.plugin_refusal(texts, {"Demo 07"}, set(), {"a": "1" * 64}) is not None
    assert E.plugin_refusal(texts, {"Demo 08", "abc"}, set(), {"a": "1" * 64}) is None   # short words are not checked
    assert E.plugin_refusal({}, set(), {"2" * 64}, {"x.xml": "2" * 64}) is not None


def ev_text(t):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}})


def ev_tool(name, inp):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": name,
                                                                     "input": inp}]}})


def test_cited_sources_flag_fetches_urls_and_domains_not_plain_files():
    quiet = [ev_text("Nothing documents this part; I used the crunch start on result.json and apply_spec.py."),
             ev_tool("WebSearch", {"query": "Demo 07 unsigned band guitar"})]
    got = E.cited_sources(quiet, {"reasons": "no sources; the class you gave", "preset": "./out/x.xml"})
    assert got["cited"] == [] and got["searched"] == ["Demo 07 unsigned band guitar"]
    loud = quiet + [ev_tool("WebFetch", {"url": "https://made-up.example.org/page"})]
    assert E.cited_sources(loud, {})["cited"] == ["https://made-up.example.org/page"]
    assert E.cited_sources(quiet, {"reasons": "per madeupguitar.com the amp is a tweed"})["cited"] == ["madeupguitar.com"]


def row(run, excluded=False, flagged=False):
    return {"run": run, "excluded": excluded, "flagged": flagged}


def test_one_run_a_song_and_one_rerun_never_a_pick_among_passes():
    assert E.pick([row("a"), row("b")]) == "a"
    assert E.pick([row("a", excluded=True), row("b")]) == "b"
    assert E.pick([row("a", flagged=True), row("b")]) == "b"
    assert E.pick([row("a", flagged=True), row("b", excluded=True)]) is None
    assert E.again_refusal([]) is not None
    assert E.again_refusal([row("a")]) is not None
    assert E.again_refusal([row("a", flagged=True)]) is None
    assert E.again_refusal([row("a", excluded=True), row("b", flagged=True)]) is not None


def test_song_runs_leave_aborted_runs_out():
    m = {"runs": {"aaaaa": {"song": "t1", "made": "2026-11-29 10:00:00"},
                  "bbbbb": {"song": "t1", "made": "2026-11-29 09:00:00", "aborted": "first call: limit"},
                  "ccccc": {"song": "t1", "made": "2026-11-29 11:00:00"}}}
    assert E.song_runs(m) == {"t1": ["aaaaa", "ccccc"]}


def test_the_replay_swaps_only_the_out_and_resolves_the_template(tmp_path):
    cmd = "/py /plug/scripts/apply_spec.py --template ./tmp/start.xml --spec spec.json --out ./out/p.xml --strip-irs"
    args = E.replay_args(cmd, tmp_path / "r.xml", tmp_path)
    assert args == ["--template", str((tmp_path / "tmp/start.xml").resolve()), "--spec", "spec.json", "--out",
                    str(tmp_path / "r.xml"), "--strip-irs"]
    with pytest.raises(ValueError):
        E.replay_args("/py other.py --out x", tmp_path / "r.xml", tmp_path)
    with pytest.raises(ValueError):
        E.replay_args("/py apply_spec.py --template a.xml", tmp_path / "r.xml", tmp_path)


def board_of(songs):
    return {"schema": "board-1", "version": 1, "sealed": False,
            "seeds": {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}


def built_song(t, status="open"):
    return {"tag": t, "kind": "built", "class": "clean", "span": [0.0, 10.0], "excerpt": [0.0, 10.0],
            "carrier": "true-di", "added_in": 1, "status": status,
            "seen_by": {"models": [], "lender_session": "made-up-session", "label_source": "c2 label made-up-1",
                        "carrier_recipe": "true-di"}}


def test_the_entry_covers_every_live_song_and_passes_the_boards_refusal():
    board = board_of([built_song("a" * 12), built_song("b" * 12, "spare"), built_song("c" * 12, "dropped")])
    presets = {"a" * 12: "1" * 64, "b" * 12: "2" * 64}
    doc = E.entry_doc(presets, "f" * 40, "0.7.129", "2026-11-29")
    assert B.entry_refusal(doc, board) is None
    assert doc["scope"] == "all" and doc["product_candidate"] is True and doc["name"] == B.NOW
    assert B.entry_refusal(E.entry_doc({"a" * 12: "1" * 64}, "f" * 40, "v", "2026-11-29"), board) is not None
    rec = E.preset_record("a" * 12, "3" * 64, 1, "pr12", {"m/k": 1.0})
    assert rec["xml"] == "a" * 12 + ".xml" and rec["entry"] == B.NOW


def flagged_row(run="aaaaa", **kw):
    r = {"run": run, "song": "a" * 12, "kind": "built", "excluded": False, "flagged": True, "why": [],
         "cited": ["https://made-up.example.org/what-a-demo-is"],
         "result": {"spec": {"name": "Demo 33 Intro Crunch", "parameters": []}, "recipes": ["dry/ac20", "start/crunch-ac20"]}}
    r.update(kw)
    return r


def test_a_flag_is_accepted_only_on_a_class_start_untouched():
    assert E.accept_refusal(flagged_row()) is None
    assert "not flagged" in E.accept_refusal(flagged_row(flagged=False))
    assert "self-built" in E.accept_refusal(flagged_row(kind="real"))
    assert "audit" in E.accept_refusal(flagged_row(excluded=True, why=["made-up reason"]))
    edited = {"spec": {"parameters": [{"module": "m", "key": "k", "value": 1}]}, "recipes": ["dry/ac20"]}
    assert "parameters" in E.accept_refusal(flagged_row(result=edited))
    other = {"spec": {"parameters": []}, "recipes": ["dry/ac20", "made-up/recipe"]}
    assert "recipes" in E.accept_refusal(flagged_row(result=other))
    assert E.accept_refusal(None) == "no such run"


def test_accepting_a_flag_records_it_and_makes_the_run_usable():
    rows = {"vjcrf": flagged_row("vjcrf", excluded=True, why=["made-up audit reason"]), "noicp": flagged_row("noicp")}
    assert E.pick([rows["vjcrf"], rows["noicp"]]) is None
    with pytest.raises(SystemExit, match="--reason"):
        E.accept_flags(rows, ["noicp"], "")
    with pytest.raises(SystemExit, match="refused"):
        E.accept_flags(rows, ["vjcrf"], "made-up reason")
    got = E.accept_flags(rows, ["noicp"], "the citation changed nothing")
    assert got["noicp"]["cited"] == rows["noicp"]["cited"] and got["noicp"]["reason"] == "the citation changed nothing"
    assert E.pick([rows["vjcrf"], rows["noicp"]]) == "noicp"
    doc = E.entry_doc({"a" * 12: "1" * 64}, "f" * 40, "0.7.129", "2026-11-30", got)
    assert doc["notes"]["flags_accepted"]["noicp"]["song"] == "a" * 12
    assert "notes" not in E.entry_doc({"a" * 12: "1" * 64}, "f" * 40, "0.7.129", "2026-11-30")


def test_a_second_collect_replays_to_a_fresh_path(tmp_path):
    a = E.replay_path(tmp_path, "abcde", "20261130-000000")
    a.write_text("first collect's replay")
    b = E.replay_path(tmp_path, "abcde", "20261130-000000")       # the same second: still a new path
    assert a != b and not b.exists() and b.parent.is_dir() and a.read_text() == "first collect's replay"
