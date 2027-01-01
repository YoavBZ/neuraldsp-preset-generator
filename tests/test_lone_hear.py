"""brdlo-0 (learn/lone_hear.py): the chain's rules, the go line, the page and its key, on made-up songs. No model, render or real answer."""

import hashlib
import json
import pathlib
import random
import re
import shutil
import struct
import subprocess

import pytest

from learn import board_tk_html as H
from learn import lone_hear as L
from tests.test_board_tk_html import WORLD, embedded, said

NODE = shutil.which("node")
SLUGS = list(L.SONGS)
MOISES = SLUGS[:3]


# --- the declaration ------------------------------------------------------------------------------------------------------------------

def test_the_ledger_holds_this_codes_declaration():
    doc = json.loads((L.PLUGIN_ROOT / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t["test_id"] == "board")
    assert L.declared_refusal(board) is None
    rec = board[L.PHASE]
    assert (rec["chain"]["edge_low_db"], rec["chain"]["edge_high_db"], rec["chain"]["mask_least_db"]) == (0.7, 3.0, 0.7)
    assert len(rec["songs"]) == 6 and [c["code"] for c in rec["cells"]] == [c for c, _, _ in L.CELLS] and rec["seed"] == L.SEED
    assert "push the declaration" in L.declared_refusal({}) and "edge" not in L.declared_refusal({L.PHASE: {**rec, "seed": 1}})


# --- the chain's rules ------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("drop, takes", [(-5.0, "today"), (0.69, "today"), (0.70, "mid"), (2.99, "mid"), (3.00, "today"), (27.0, "today")])
def test_step_one_by_what_leaves(drop, takes):
    assert L.step1(drop) == takes


@pytest.mark.parametrize("first, off, kept", [("today", 0.69, True), ("today", 0.70, False), ("mid", 0.0, False)])
def test_the_chain_keeps_todays_only_when_nothing_was_taken(first, off, kept):
    assert L.chain_kept(first, off) is kept


def test_the_mask_takes_out_what_the_acoustic_guitar_owns():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    t = np.arange(48000) / 48000
    low, high, none = np.sin(2 * np.pi * 300 * t), np.sin(2 * np.pi * 3000 * t), np.zeros(48000)
    mid = slice(8000, 40000)
    assert np.allclose(L.mask(low + high, low, high)[mid], low[mid], atol=1e-3)
    assert np.allclose(L.mask(low + high, low, none), low + high, atol=1e-6)
    assert np.allclose(L.mask(low, none, none), low, atol=1e-6)                       # neither guitar: nothing is taken
    assert np.allclose(L.mask(low, low, low)[mid], low[mid] / 2, atol=1e-6)


def test_the_tone_check_reads_octaves_from_320_hz():
    flat = [0.0] * len(L.OCTAVES)
    assert L.tone_flags(flat, flat) == []
    assert L.tone_flags(flat, [-9, -9, -9, -2.99, 0, 0, -3.0, 0, 0]) == [2560]
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    got = L.octaves(np.sin(2 * np.pi * 1000 * np.arange(96000) / 48000))
    assert got.index(max(got)) == 4 and abs(max(got) + 3.01) < 0.05


def test_a_moises_clip_is_lined_up_with_the_window(tmp_path):
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    sf = pytest.importorskip("soundfile")
    rng = np.random.default_rng(1)
    n, late, start = 14 * L.SR, 480, 2.0
    guitar, band = rng.normal(0, .05, n), rng.normal(0, .05, n)
    at = slice(int(start * L.SR), int(start * L.SR) + L.N)

    def put(name, x):
        sf.write(tmp_path / name, np.stack([x, x], 1), L.SR, subtype="FLOAT")
        return str(tmp_path / name)

    later = lambda x: np.concatenate([np.zeros(late), x[:-late]])  # noqa: E731
    song, mix = put("song.wav", guitar + band), (guitar + band)[at]
    for spec in ({"how": "song less backing", "song": song, "backing": put("b.wav", later(band))},
                 {"how": "lead", "lead": put("g.wav", later(guitar))},
                 {"how": "mix less fitted backing", "backing": put("half.wav", later(band) / 2)}):
        clip, seen = L.moises_clip(spec, start, guitar[at], mix)
        assert seen["lag"] == -late and len(clip) == L.N
        err = np.sqrt(np.mean((clip - guitar[at]) ** 2)) / np.sqrt(np.mean(guitar[at] ** 2))
        assert err < 0.02, spec["how"]
    with pytest.raises(SystemExit, match="line up"):
        L.moises_clip({"how": "lead", "lead": put("other.wav", rng.normal(0, .05, n))}, start, guitar[at], mix)


def test_what_keeps_a_separation_waiting():
    me = [(7, "/x/bin/python -m learn.lone_hear versions"), (8, "/bin/zsh -c python -m learn.lone_hear; pgrep au_render_server"),
          (9, "/usr/bin/caffeinate -i python -m learn.lone_hear"), (10, "/x/Python -m pytest -q tests"), (11, "grep au_render_server")]
    assert L.busy(me, {7}) is None and L.busy(me, set()) == 7
    assert L.busy([*me, (12, "/Users/x/Application Support/au_render_server 48000")], {7}) == 12
    assert L.busy([(13, "/x/python3.14 scripts/model_preset.py a")], set()) == 13 and L.busy([(1, "")], set()) is None


def test_no_separation_is_made_twice_or_past_the_count(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    monkeypatch.setattr(L, "guards", lambda first=False: None)
    w, made = L.Work(tmp_path), []
    go = lambda k: w.make(k, lambda: made.append(k) or {"x": np.zeros(4)}, x=f"{k}/x.npy")  # noqa: E731
    go("a"), go("a")
    assert made == ["a"] and w.count() == 1
    for i in range(L.SEPARATIONS - 1):
        go(f"b{i}")
    with pytest.raises(SystemExit, match="no more"):
        go("c")


# --- the go line --------------------------------------------------------------------------------------------------------------------------

def made_key(kept=()):
    """Every song: A the chain, B the repeat, C another, D Moises on three. Kept: no chain clip."""
    out = {}
    for s in SLUGS:
        hidden = {"A": "chain", "B": "repeat", "C": "mid", **({"D": "moises"} if s in MOISES else {})}
        if s in kept:
            hidden.pop("A")
        out[s] = {"hidden": hidden, "dry": {"1": "today", "2": "chain"}, "chain": L.KEPT if s in kept else "clip", "two_electrics": s == SLUGS[1]}
    return out


def made_answers(key, preferred=0, damaged=0, loose=0, moises=0):
    """The first `preferred` songs prefer the chain, the last `damaged` tick it; the rest say no difference."""
    out = {}
    for i, (s, k) in enumerate(key.items()):
        a = {"copy": {x: "none" for x in k["hidden"]}, "dry": "same"}
        if "A" in k["hidden"] and i < preferred:
            a["copy"]["A"] = "this"
        if "A" in k["hidden"] and i >= len(key) - damaged:
            a["off_A"] = True
        if i < loose:
            a["copy"]["B"] = "this"
        if "D" in k["hidden"] and i < moises:
            a["copy"]["D"] = "this"
        out[s] = a
    return out


@pytest.mark.parametrize("kw, cell", [
    (dict(loose=2, preferred=6, moises=3), "LON-loose"), (dict(loose=1, preferred=3), "LON-go"),
    (dict(preferred=3, damaged=1, moises=3), "LON-go"), (dict(preferred=3, damaged=2, moises=3), "LON-tool-missing"),
    (dict(preferred=3, damaged=2, moises=1), "LON-stop"), (dict(preferred=2, moises=2), "LON-tool-missing"), (dict(preferred=2, moises=1), "LON-stop"),
    (dict(preferred=6, damaged=3), "LON-stop"), (dict(preferred=6), "LON-go"), (dict(), "LON-stop"), (dict(moises=3), "LON-tool-missing")])
def test_every_result_has_its_cell(kw, cell):
    key = made_key()
    got = L.reading(key, made_answers(key, **kw))
    assert got["cell"] == cell and got["then"] == {c: t for c, _, t in L.CELLS}[cell] and sum(got["counts"].values()) == 6


def test_this_one_with_the_tick_is_damaged():
    assert L.song_class("this", True) == L.DAMAGED == L.song_class("today", True) == L.song_class("none", True)
    assert L.song_class("this", False) == L.PREFERRED and L.song_class("today", False) == L.song_class("none", False) == L.NOT_BETTER
    key = made_key()
    answers = made_answers(key, preferred=3)
    answers[SLUGS[2]]["off_A"] = True
    got = L.reading(key, answers)
    assert got["counts"] == {L.PREFERRED: 2, L.DAMAGED: 1, L.NOT_BETTER: 3} and got["cell"] == "LON-stop"


def test_a_song_that_kept_todays_is_not_better():
    key = made_key(kept=SLUGS[5:])
    got = L.reading(key, made_answers(key, preferred=6))
    assert got["songs"][SLUGS[5]]["chain"] == L.NOT_BETTER and got["songs"][SLUGS[5]]["chain_note"] == L.KEPT
    assert got["cell"] == "LON-go" and got["counts"][L.PREFERRED] == 5


@pytest.mark.parametrize("spoil", [
    lambda k, a: a.pop(SLUGS[4]), lambda k, a: a[SLUGS[0]]["copy"].pop("C"), lambda k, a: a[SLUGS[0]]["copy"].update(A=None),
    lambda k, a: a[SLUGS[3]].pop("dry"), lambda k, a: a[SLUGS[3]].update(dry="better"), lambda k, a: k.pop(SLUGS[5]),
    lambda k, a: a.update(another={}), lambda k, a: k[SLUGS[3]]["hidden"].pop("A"), lambda k, a: k[SLUGS[3]]["hidden"].pop("B"),
    lambda k, a: k[SLUGS[0]]["hidden"].pop("D"), lambda k, a: a[SLUGS[2]].pop("copy")])
def test_anything_missing_is_read_as_a_fault(spoil):
    key = made_key()
    answers = made_answers(key, preferred=6)
    spoil(key, answers)
    got = L.reading(key, answers)
    assert got["cell"] == "LON-fault" and got["missing"] and "songs" not in got and "counts" not in got


def test_the_dry_guitars_are_read_from_either_side_and_decide_nothing():
    key = made_key()
    key[SLUGS[1]]["dry"] = {"1": "chain", "2": "today"}
    answers = made_answers(key, preferred=3)
    for a in answers.values():
        a["dry"] = "cleaner"
    got = L.reading(key, answers)
    assert [got["songs"][s]["chain_dry_guitar_against_todays"] for s in SLUGS[:3]] == ["cleaner", "worse", "cleaner"] and got["cell"] == "LON-go"


def test_the_lead_rhythm_models_are_asked_for_beside_the_cell():
    key = made_key()
    answers = made_answers(key)
    answers[SLUGS[1]]["copy"]["D"] = "this"
    assert L.reading(key, answers)["ask_for_the_lead_rhythm_models"] is True
    answers[SLUGS[1]]["copy"]["A"] = "this"
    assert L.reading(key, answers)["ask_for_the_lead_rhythm_models"] is False


# --- the page, on a made-up data root -------------------------------------------------------------------------------------------------------

def fake_mp4(y, out, cache):
    """The same samples give the same bytes, as the encoder's cache does; the time it was made is in it."""
    head = struct.pack(">I4s", 32, b"mvhd") + bytes(4) + b"\x01\x02\x03\x04" * 2 + bytes(12)
    body = hashlib.sha256(y.tobytes()).digest() * (20 + int(abs(float(y[1000])) * 1e6) % 50)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(struct.pack(">I4s", 8 + len(head), b"moov") + head + struct.pack(">I4s", 8 + len(body), b"mdat") + body)


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Six made-up songs as `versions` leaves them: 4 take the middle stem, 1 has side stems, 1 kept today's."""
    np = pytest.importorskip("numpy")
    for m in ("scipy", "pyloudnorm"):
        pytest.importorskip(m)
    from learn import board_page as BP
    from learn import scratch_search as SS

    monkeypatch.setattr(BP, "write_mp4", fake_mp4)
    rng, t = np.random.default_rng(0), np.arange(L.N) / L.SR
    tone = lambda g: (g * (np.sin(2 * np.pi * 440 * t) + rng.normal(0, .1, L.N))).astype(np.float32)  # noqa: E731
    cfg, root = {"songs": {}, "tone": {}}, L.hear(tmp_path)
    for i, s in enumerate(SLUGS):
        run, d = tmp_path / "runs" / s, root / s
        run.mkdir(parents=True), (d / "run").mkdir(parents=True)
        mix, stem, dry = tone(.2), tone(.1), tone(.02)
        np.savez(run / "window.npz", mix=mix, stem=stem, sep_mix=mix)
        np.save(run / "rebuilt.npy", dry.astype(np.float64))
        (run / "window.json").write_text(json.dumps({"song": "/secret/place.mp3", "start_s": 60.5, "duration_s": 200.0}))
        (run / "rebuild.json").write_text(json.dumps({"stem_sha256": SS.npy_sha(stem)}))
        kept, wide = s == "back-in-black", s == "how-long"
        for name, x in {"today": stem, "record": mix, "mid": tone(.001 if wide else .09), "chain": tone(.08), "side-l": tone(.05), "side-r": tone(.05),
                        "moises": tone(.3)}.items():
            if not (name == "chain" and kept or name[:4] == "side" and not wide or name == "moises" and s not in MOISES):
                L._save(d / f"{name}.npy", x)
        if not kept:
            np.save(d / "run" / "rebuilt.npy", tone(.03))
            (d / "run" / "rebuild.json").write_text(json.dumps({"stem_sha256": SS.npy_sha(np.load(d / "chain.npy"))}))
        L._put(d / "steps.json", {"drop_db": 30.0 if wide else 0.1 if kept else 1.0, "step1": "today" if wide or kept else "mid", "mask_db": 0.1,
                                  "chain": L.KEPT if kept else "clip", "off_db": -120.0, **({"moises": {}} if s in MOISES else {})})
        cfg["songs"][s] = {"run": f"runs/{s}", "two_electrics": i == 1, "moises": {"how": "lead"} if s in MOISES else None}
    (tmp_path / "board-lone" / "config.json").write_text(json.dumps(cfg))
    L._put(root / "tone-check.json", {"windows": {"released": {"octaves_changed_by_3_db_from_320_hz": [5120]}}})
    L._put(root / "stored.json", L._stored_shas(tmp_path, cfg))
    return tmp_path


def built(data):
    assert L.check(data)["ok"]
    rec = L.page(data)
    return rec, L.hear(data) / "page", json.loads((L.hear(data) / "key.json").read_text())["songs"]


def test_check_holds_today_to_the_stored_stem(world):
    import numpy as np

    got = L.check(world)
    assert got["ok"] and got["tone_flags"] == {"released": [5120]}
    for s in SLUGS:
        with np.load(world / "runs" / s / "window.npz") as z:
            assert got["songs"][s]["sha256"]["today"] == hashlib.sha256(z["stem"].tobytes()).hexdigest() == got["songs"][s]["sha256"]["stored_stem"]
    assert got["songs"]["how-long"]["hidden"] == ["repeat", "chain", "moises", "side-l", "side-r"]
    assert "chain" not in got["songs"]["back-in-black"]["hidden"]


@pytest.mark.parametrize("name, fault", [("today", "today is not the stored stem"), ("chain", "not made from the chain"), ("mid", "finite samples")])
def test_check_finds_a_wrong_clip(world, name, fault):
    import numpy as np

    path = L.hear(world) / "hotel-california" / f"{name}.npy"
    x = np.load(path)
    np.save(path, x * 0 if name == "mid" else x * np.float32(.9))
    got = L.check(world)
    assert not got["ok"] and any(f.startswith("hotel-california") and fault in f for f in got["faults"])
    with pytest.raises(SystemExit, match="not ok"):
        L.page(world)


def test_check_finds_a_stored_run_that_changed(world):
    (world / "runs" / "how-long" / "window.json").write_text("{}")
    assert any("the stored run changed" in f for f in L.check(world)["faults"])


def test_the_page_has_every_clip_it_names(world):
    rec, folder, key = built(world)
    page = embedded((folder / "index.html").read_text())
    assert [c["id"] for c in page["cards"]] == L.card_order() and page["db"] == "lone0"
    named = {x["file"] for c in page["cards"] for x in c["clips"]}
    assert named == {f"clips/{p.name}" for p in (folder / "clips").iterdir()} and len(named) == rec["clips"]
    assert {p.name for p in folder.iterdir()} == {"index.html", "clips"} and (folder.parent / "key.json").exists()
    for c in page["cards"]:
        n = {"how-long": 5, "back-in-black": 2}.get(c["id"], 4 if c["id"] in MOISES else 3)
        assert c["letters"] == list(key[c["id"]]["hidden"]) == list("ABCDEF"[:n]) and c["window"].startswith("1:00.5 to 1:10.5")
        assert [x["id"] for x in c["clips"]] == ["record", "today", *(f"clip-{x}" for x in c["letters"]), "dry-1", "dry-2"]
    assert H.online_refusal("", rec["put_online"]) is None and len(rec["put_online"]) == len(named) + 1


def test_no_file_says_which_clip_it_is(world):
    _, folder, key = built(world)
    raw = {p.name: p.read_bytes() for p in (folder / "clips").iterdir()}
    assert len({len(b) for b in raw.values()}) == 1 and len(set(raw.values())) == len(raw)     # one size, and no file twice
    audio = lambda b: next(b[a:e] for k, a, e in L._boxes(b, 0, len(b)) if k == b"mdat")  # noqa: E731
    for s in SLUGS:
        x = next(x for x, c in key[s]["hidden"].items() if c == "repeat")
        assert audio(raw[f"{s}-clip-{x}.mp4"]) == audio(raw[f"{s}-today.mp4"])                 # the repeat holds today's audio
    assert all(b"\x01\x02\x03\x04" not in b[:60] for b in raw.values())                        # no time


def test_the_page_says_nothing_of_what_a_clip_is(world):
    _, folder, key = built(world)
    html = (folder / "index.html").read_text()
    assert not L.tells(embedded(html)) and not re.search(r"Tone King|/secret|\.mp3|[0-9a-f]{40}|runs/|kept today", html)
    text = said(html)
    assert not L.TELLS.search(text) and "survey8" not in html
    other = json.loads(json.dumps(key))                                                        # the page is the same whatever the letters hold
    for c, k in zip(embedded(html)["cards"], other.values()):
        assert json.dumps(L.card_of(c["id"], dict.fromkeys(k["hidden"]), c["window"])) == json.dumps(c)
    for words in ("Which should the preset copy?", "This one", "Today's", "No difference", "The song's guitar is thinner, duller or missing",
                  "Cleaner", "Same", "Worse"):
        assert words in json.dumps(embedded(html))


def test_the_saving_is_the_earlier_cards(world):
    _, folder, _ = built(world)
    html, was = (folder / "index.html").read_text(), H.TEMPLATE.read_text()
    for a, b in (("// --- the rules", "// --- the page"), ("// Saving. Each answer", "</script>")):
        assert html.split(a)[1].split(b)[0] == was.split(a)[1].split(b)[0]


def test_a_page_is_never_written_over(world):
    _, folder, _ = built(world)
    was = (folder / "index.html").read_bytes()
    L.page(world)
    (folder / "index.html").write_bytes(was + b" ")
    with pytest.raises(SystemExit, match="another page"):
        L.page(world)
    assert (folder / "index.html").read_bytes() == was + b" "


def test_one_level_a_card_and_no_clip_over_full_scale():
    got, down = L.gains({"today": -20.0, "dry": -23.0}, {"today": -6.0, "dry": -5.0}, -20.0)
    assert down == pytest.approx(-1.0) and got == {"today": pytest.approx(-1.0), "dry": pytest.approx(2.0)}
    assert L.gains({"today": -20.0}, {"today": -6.0}, -20.0) == ({"today": 0.0}, 0.0)


def test_a_clips_file_loses_its_time_and_grows_to_the_size():
    raw = struct.pack(">I4s", 40, b"moov") + struct.pack(">I4s", 32, b"mvhd") + bytes(4) + b"\xff" * 20 + struct.pack(">I4s", 12, b"mdat") + b"abcd"
    got = L.plain_mp4(raw, 100, random.Random(1))
    assert len(got) == 100 and got[20:28] == bytes(8) and got[28:40] == b"\xff" * 12 and got[40:52] == raw[40:52]
    assert got[52:60] == struct.pack(">I4s", 48, b"free") and got != L.plain_mp4(raw, 100, random.Random(2))
    with pytest.raises(ValueError):
        L.plain_mp4(raw, 55, random.Random(1))


def test_the_letters_are_the_seeds():
    assert L.hidden_order(["repeat", "chain", "mid"], "x") == L.hidden_order(["mid", "repeat", "chain"], "x")
    assert len({tuple(L.hidden_order(L.HIDDEN, s).values()) for s in SLUGS}) > 1 and sorted(L.card_order()) == sorted(SLUGS)
    assert len({tuple(L.hidden_order(L.HIDDEN, "x", seed=i).values()) for i in range(9)}) > 1


# --- the page's whole script, in node ---------------------------------------------------------------------------------------------------------

def run_page(html, steps):
    if not NODE:
        pytest.skip("no node")
    script = html.split("<script>", 1)[1].split("</script>")[0]
    world_js = WORLD.replace("survey8", "lone0").replace("@@PAGE@@", json.dumps(embedded(html)))
    world_js = world_js.replace("write:(i,value)=>", 'tick:(i,k,checked)=>fire("change",{type:"checkbox",checked,dataset:{k},closest:()=>card(i)}),\n'
                                                     '  shown:()=>els.cards.innerHTML,done:()=>els.prog.textContent,\n  write:(i,value)=>', 1)
    js = f"const SCRIPT={json.dumps(script)};" + world_js
    js += "(async()=>{" + steps + "})().then(x=>{console.log(JSON.stringify(x));process.exit(0)},e=>{console.error(e);process.exit(1)})"
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


def test_the_cards_as_the_page_draws_them(world):
    _, folder, key = built(world)
    html = (folder / "index.html").read_text()
    drawn = run_page(html, "const p=load();await sleep(400);return p.shown()")
    cards = drawn.split("<section ")[1:]
    assert len(cards) == 6 and "undefined" not in drawn
    for c, text in zip(embedded(html)["cards"], cards):
        plays = re.findall(r'class="clip" data-c="([^"]+)"', text)
        assert plays == [x["id"] for x in c["clips"]] and c["title"] in text and c["window"] in text
        assert re.findall(r'data-k="copy" data-l="(\w)"', text) == c["letters"] and text.count('data-k="dry"') == 1
        assert re.findall(r'data-k="off_(\w)"', text) == c["letters"] and text.count('data-k="note"') == 1


def test_answers_go_through_the_saving_and_the_read_takes_them(world, tmp_path):
    """Every question answered on the page's own script: saved in the store, and read from what "Copy answers" gives."""
    _, folder, key = built(world)
    html = (folder / "index.html").read_text()
    cards = embedded(html)["cards"]
    steps = ["const p=load();await sleep(400);const at=[p.done()];"]
    for i, c in enumerate(cards):
        for x in c["letters"]:
            pick = "this" if key[c["id"]]["hidden"][x] == "chain" else "none"
            steps.append(f'p.tap({i},"copy","{pick}","{x}");')
        if i == 0:
            steps.append('at.push(p.done());p.tick(0,"off_A",true);p.write(0,"a note");')
        steps.append(f'p.tap({i},"dry","cleaner");')
        if i == 0:
            steps.append('at.push(p.done());')
    steps.append("at.push(p.done());await sleep(3000);return [at,p.line(),PAGE.cards.map((c,i)=>doc(i))]")
    at, line, docs = run_page(html, "".join(steps))
    assert at == ["0 of 6 songs", "0 of 6 songs", "1 of 6 songs", "6 of 6 songs"] and line == "Saved"
    answers = {c["id"]: d for c, d in zip(cards, docs)}
    assert answers[cards[0]["id"]]["off_A"] is True and answers[cards[0]["id"]]["note"] == "a note"
    assert not any("preset_heard_before_pick" in d for d in docs)
    path = tmp_path / "answers.json"
    path.write_text(json.dumps({"answers": answers}))
    got = L.read(path, world)
    assert got["cell"] == "LON-go" and sum(got["counts"].values()) == 6
    answers.pop(cards[2]["id"])
    path.write_text(json.dumps({"answers": answers}))
    with pytest.raises(SystemExit, match="LON-fault"):
        L.read(path, world)
    path.write_text(json.dumps(answers))
    with pytest.raises(SystemExit, match="as the page copies them"):
        L.read(path, world)


def test_nothing_is_deleted_and_no_place_is_in_the_code():
    src = pathlib.Path(L.__file__).read_text()
    assert src.count(".unlink(") == 1 and "tmp.unlink()" in src and "rmtree" not in src
    assert not re.search(r"Downloads|auditions|product-20|\b[0-9a-f]{12}\b|\.wav|\.mp3", src)
