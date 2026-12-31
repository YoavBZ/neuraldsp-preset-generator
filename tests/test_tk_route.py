"""Tone King X's search route (`learn/tk_route.py`, unit U2) on the stand-ins of `learn/board_tk.py`: no plugin, no real
song, every value and tag made up, every file under a temp folder. The staging is proven equal to Morgan's `stage` on the
same dims; the judge to Morgan's at its latency; then the records, the trim, the song route and Phase A2. numpy behind
importorskip (CI has none)."""

import ast
import importlib.util
import itertools
import json
import math
import pathlib
import re

import pytest

from learn import board_tk as T
from learn import tk_route as TK

REPO = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (REPO / "learn" / "tk_route.py").read_text()
QUIET = {"log": lambda m: None}
FACTORY = T.stub_factory()
VOLUME, TREBLE, BASS = T.CHANNEL_KNOBS["rhythm"]
MORGAN = T.MORGAN_LATENCY


def need_audio():
    for m in ("numpy", "scipy", "pyloudnorm"):
        pytest.importorskip(m)
    import numpy as np

    return np


# --- the contract ---------------------------------------------------------------------------------------------------------------

def test_the_module_is_its_declared_interface_and_holds_its_guards():
    assert T.signature_problems(TK) == T.signature_problems(TK, T.SIGNATURES_B) == [] and T.guard_problems(TK) == []


def test_the_module_imports_only_the_standard_library_at_module_level():
    mods = set()
    for node in ast.parse(SOURCE).body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module if node.module != "learn" else "learn." + node.names[0].name)
    assert mods == {"__future__", "argparse", "json", "math", "os", "pathlib", "shutil", "sys", "time", "learn.board_tk"}


def test_no_rule_of_board_tk_is_written_again():
    """No control key, cell, fallback text or threshold of the declaration appears as a literal."""
    tree = ast.parse(SOURCE)
    docs = {ast.get_docstring(n, clean=False) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))}
    texts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value not in docs]
    keys = json.loads((REPO / "packs" / "toneking_x" / "manifest.json").read_text())["parameters"]
    codes = [c["code"] for table, _ in T.TABLES.values() for c in table]
    for text in texts:
        assert text not in keys and not any(k in text for k in keys if len(k) > 8), text
        assert not any(c in text for c in codes) and text not in T.FALLBACKS.values(), text
    numbers = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) in (int, float)}
    assert not numbers & {T.TRIM_EPS, T.SEARCH_TOL, MORGAN, *T.BUDGETS.values(), *T.CHECKPOINTS}


def test_nothing_private_is_published():
    both = SOURCE + pathlib.Path(__file__).read_text()
    assert "/" + "Users/" not in both and not re.search(r"\.(flac|mp3|wav|m4a)\b", both)


# --- the judge ---------------------------------------------------------------------------------------------------------------------

def guitar(seed=0, seconds=10.25):
    """Decaying made-up notes over a little noise, at the judge's rate."""
    np = need_audio()
    r, sr, n = np.random.default_rng(seed), 48000, int(seconds * 48000)
    y = 1e-4 * r.standard_normal(n)
    for i in range(int(seconds * 2)):
        a, f = i * sr // 2, float(r.choice([110, 147, 196, 247, 330]))
        t = np.arange(min(sr, n - a)) / sr
        y[a:a + len(t)] += 0.2 * np.exp(-3 * t) * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))
    return y


def coloured(y, a=0.6):
    from scipy.signal import lfilter

    return lfilter([1 - a], [1, -a], y)


@pytest.mark.parametrize("lag,half", [(0, "A"), (37, "B"), (-120, "A")])
def test_the_judge_is_morgans_at_its_latency(lag, half):
    np = need_audio()
    from learn import board_search_run as BSR

    x, y = guitar().astype(np.float32), coloured(guitar())
    ref = coloured(guitar(), 0.2)[12000:]
    mine, morgan = TK.j0_judge(x, ref, lag, half, MORGAN), BSR.j0_judge(x, ref, lag, half)
    got = mine(y)
    assert got == morgan(y) and 0 < got[0] < math.inf
    assert TK.half_judge(x, ref, lag, MORGAN)(y, half) == got[0]
    for bad in (np.zeros(len(y)), np.full(len(y), np.nan)):
        assert mine(bad) == morgan(bad) and mine(bad)[0] == math.inf == TK.half_judge(x, ref, lag, MORGAN)(bad, half)


def test_the_judge_follows_the_plugins_own_latency():
    """A render 11 samples later from a plugin whose latency is 11 more reads the same; at Morgan's latency it does not."""
    np = need_audio()
    x, y, ref = guitar().astype(np.float32), coloured(guitar()), coloured(guitar(), 0.2)[12000:]
    late = np.concatenate([np.zeros(11), y[:-11]])
    want = TK.j0_judge(x, ref, 5, "A", MORGAN)(y)[0]
    assert TK.j0_judge(x, ref, 5, "A", MORGAN + 11)(late)[0] == pytest.approx(want, rel=1e-9)
    assert TK.j0_judge(x, ref, 5, "A", MORGAN)(late)[0] != pytest.approx(want, rel=1e-4)
    assert TK.half_judge(x, ref, 5, MORGAN + 11)(late, "B") == pytest.approx(TK.half_judge(x, ref, 5, MORGAN)(y, "B"), rel=1e-9)
    assert TK.judge_lag(5, MORGAN) == 5 and TK.judge_lag(5, 51) == 6 and TK.judge_lag(0, MORGAN + 11) == -11


def test_apart_reads_one_render_against_another(monkeypatch):
    """The real J0 with the twin as the reference, no lag between them at any latency: 0 when they agree or differ in level only."""
    np = need_audio()
    x, y = guitar().astype(np.float32), coloured(guitar())
    for latency in (MORGAN, MORGAN + 31):
        late = np.concatenate([np.zeros(latency), y[:-latency]])
        other = np.concatenate([np.zeros(latency), coloured(guitar(), 0.2)[:-latency]])
        judge = TK.apart_judge(x, latency)
        assert judge(late, late) == 0 and judge(0.5 * late, late) == pytest.approx(0, abs=1e-9)
        assert judge(other, late) > 0.1 and judge(np.zeros(len(late)), late) == math.inf
    want = TK.half_judge(x, late[12000:], latency - MORGAN, latency)(other, "A")
    assert judge(other, late) == want != TK.half_judge(x, late[12000:], latency - MORGAN, latency)(other, "B")
    assert TK.judge_lag(latency - MORGAN, latency) == 0


# --- stub renderers ------------------------------------------------------------------------------------------------------------------

def unit_of(x, key):
    return float(x[tuple(key.rsplit("/", 1))])


def smooth(x):
    """A level with one broad peak over a few knobs and two switches, so sweeps improve and pattern moves run."""
    s = T.to_s(x)
    d = sum((float(s[k]) - u) ** 2 for k, u in ((VOLUME, 0.9), (TREBLE, 0.1), (BASS, 0.8), (T.CAB_PLACE["right"][0], 0.2)))
    d += sum((float(s[k]) / 24 - u) ** 2 for k, u in ((T.EQ_BANDS[2], 0.3), (T.EQ_BANDS[6], -0.2)))
    return 0.2 + 0.5 * math.exp(-d) + 0.04 * T.is_on(s, T.DRIVES[0]) + 0.03 * T.is_on(s, T.ROOMS["left"][0]) + (
        0.02 * (s[T.MIC_KEYS["left"]] == "7"))


@pytest.fixture(autouse=True)
def a_sealed_recipe(monkeypatch):
    """A record holds the sealed recipe; a test that opens a phase puts its own entry in place of this one."""
    monkeypatch.setattr(T, "board_entry", lambda: {T.KEY_RECIPE_3: {"recipe_sha256": "0"}})


def maker(gain=None, off=lambda n: 1.0):
    """-> (make, the renderers made). off(n): a factor on every render of the n-th process."""
    made = []

    def make():
        n = len(made)
        made.append(T.StubRenderer(lambda x: (gain or T.StubRenderer.hashed)(x) * off(n)))
        return made[-1]
    return make, made


def ones():
    return need_audio().ones(64, "float32")


def start_of(channel="rhythm", **over):
    return T.to_x(T.choose_start(T.stub_settings(channel, **over), FACTORY["neutral"])[1])


def dies(x):
    raise RuntimeError("the plugin died")


def never_ready(x):
    raise T.NotReady("the plugin or its server failed, whatever the settings: made up")


CONFIG = {"code": "TKR-ok", "mode": "reuse", "latency": 60, "dropped": []}
P = {"pkey": "made-up", "channel": "rhythm", "given_sha256": "given"}


# --- the staging is Morgan's ---------------------------------------------------------------------------------------------------------

def morgans_stage(monkeypatch, start, ref, judge, make, dropped, budget):
    """`board_search_run.stage` with its Morgan-wired names patched to the same stub dims (TRIAL_ORDER_RULE)."""
    from learn import board_search_run as BSR
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import tk_render as R

    canon = R.make_canon(FACTORY)
    for module, name, stand_in in (
            (F, "c1a_space", lambda amp, x: R.step_dims("1", x, FACTORY, dropped)), (F, "make_canon", lambda amp: canon),
            (C, "rooms_dims", lambda x: R.step_dims("2A", x, FACTORY, dropped)), (C, "make_canon", lambda amp: canon),
            (C, "mics_eq_dims", lambda x, amp, lists: R.step_dims("2B", x, FACTORY, dropped)),
            (C, "c1b_start", lambda label, amp: canon(T.to_x(label))), (C, "raw_start", lambda label, amp: T.to_x(label)),
            (C, "audible_change", lambda *a: []), (C, "dry_start_problems", lambda *a: []), (C, "plugin", lambda x, amp: x)):
        monkeypatch.setattr(module, name, stand_in)
    return BSR.stage({"pkey": "made-up", "amp": "made-up", "select": T.SELECT}, ones(), judge, make, None, start, ref,
                     T.SEARCH_TOL, log=lambda m: None, budget=budget)


CASES = {
    "hashed": {}, "smooth": {"gain": smooth}, "lead": {"channel": "lead"},
    "pedals and rooms on": {"gain": smooth, "over": {T.COMP[0]: "true", T.DRIVES[5]: "true", T.ROOMS["right"][0]: "true"}},
    "left cab off": {"over": {T.CAB_ON["left"]: "false"}}, "right cab off": {"over": {T.CAB_ON["right"]: "false"}},
    "dropped": {"gain": smooth, "dropped": (T.ATTENUATION, T.EQ_BANDS[0], T.ROOMS["left"][1])},
    "a short budget": {"gain": smooth, "budget": 30},
    "step 2 misses once": {"off": lambda n: 1.5 if n == 1 else 1.0}, "step 2 misses twice": {"off": lambda n: 1.5 if n in (1, 2) else 1.0},
    "the final is too quiet": {"off": lambda n: 1e-4 if n == 2 else 1.0},
    "both": {"off": lambda n: 1.5 if n in (1, 2) else 1e-4 if n == 3 else 1.0},
    "a start miss": {"off": lambda n: 1.5},
}


@pytest.mark.parametrize("name", CASES)
def test_the_trial_order_is_morgans(monkeypatch, name):
    need_audio()
    case = CASES[name]
    T.install_stubs(monkeypatch, "tk_render")
    gain, off, dropped, budget = case.get("gain"), case.get("off", lambda n: 1.0), case.get("dropped", ()), case.get("budget", 200)
    start, judge = start_of(case.get("channel", "rhythm"), **case.get("over", {})), T.stub_judge()
    ref = judge((gain or T.StubRenderer.hashed)(start) * ones())[0]
    make, mine = maker(gain, off)
    got = TK.stage(P, ones(), judge, make, FACTORY, start, ref, T.SEARCH_TOL, {**CONFIG, "dropped": list(dropped)}, budget=budget,
                   **QUIET)
    make, theirs = maker(gain, off)
    want = morgans_stage(monkeypatch, start, ref, judge, make, dropped, budget)
    assert [r.calls for r in mine] == [r.calls for r in theirs] and all(r.closed for r in mine)  # every setting, every process
    assert got["renders"] == want["renders"] == sum(r.renders for r in mine)
    if name == "a start miss":
        assert got["refused"] == want["refused"] and set(got["refused"]) == {"start"}
        assert all(got[f] is None for f in TK.REFUSED_FIELDS)
        return
    for f in ("step1", "step2", "final_fresh", "fallback", "searched_dims", "budget", "start_settings", "tolerance"):
        assert got[f] == want[f], f
    assert got["answer"]["settings"] == want["answer"]["settings"] and got["refused"] is None
    assert got["step1"]["evaluations"] == budget or name in ("hashed", "lead", "left cab off", "right cab off")
    kind = {"step 2 misses once": "raw_after_miss", "step 2 misses twice": "refused", "both": "refused"}.get(name, "canonical")
    assert got["step2"]["start_kind"] == kind
    assert got["fallback"] == {"the final is too quiet": "step1", "both": "start"}.get(name)
    if dropped:
        asked = {k for k in T.SEARCHED if len({r[tuple(k.rsplit("/", 1))] for m in mine for r in m.calls}) > 1}
        assert not asked & set(dropped) and asked


def test_a_wet_start_is_refused(monkeypatch):
    T.install_stubs(monkeypatch, "tk_render")
    wet = {**start_of(), tuple("reverb/reverbActive".rsplit("/", 1)): "true"}
    with pytest.raises(SystemExit, match="starts dry"):
        TK.stage(P, ones(), T.stub_judge(), maker()[0], FACTORY, wet, 1.0, T.SEARCH_TOL, CONFIG)


# --- one search, its records and the two fresh renders ------------------------------------------------------------------------------------

def run(folder, make, start=None, p=P, config=CONFIG, judge=None, x=None, lag=0, **kw):
    return TK.search(p, ones() if x is None else x, judge or T.stub_judge(), make, FACTORY, start or start_of(), config, folder,
                     lag, **QUIET, **kw)


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_a_search_hands_over_its_two_fresh_renders_and_nothing_renders_again(monkeypatch, tmp_path, mode):
    np = need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    make, made = maker(smooth)
    kept, config, folder = [], {**CONFIG, "mode": mode}, tmp_path / T.ROOT_DIR / "fit" / "run"
    rec = run(folder, make, config=config, keep=lambda which, y: kept.append((which, y)))
    used = sum(r.renders for r in made)
    assert [w for w, _ in kept] == ["start", "final"]                            # U3 reads its held half from these two
    judge, (first, last) = T.stub_judge(), (y for _, y in kept)
    assert judge(first)[0] == rec["step1"]["start"]["ref_value"] and judge(last)[0] == rec["final_fresh"]["value"]
    assert judge(last)[2] == rec["final_fresh"]["render_sha256"] and judge(last[32:])[0] < judge(first[32:])[0]
    assert rec["renders"] == used <= T.fit_renders(mode) and used > 0.9 * T.fit_renders(mode)
    assert (made[0].calls[0], made[-1].calls[-1]) == (start_of(), T.to_x(rec["answer"]["settings"]))
    assert T.record_problems("search", rec) == [] and rec["path"] == "fit/run/search.json"
    start_rec = json.loads((folder / "start.json").read_text())
    assert T.record_problems("start", start_rec) == [] and start_rec["renders"] == 2
    assert json.loads((folder / "search.json").read_text()) == json.loads(json.dumps(rec))
    assert run(folder, make, config=config, keep=lambda *a: kept.append(a)) == json.loads(json.dumps(rec))
    assert sum(r.renders for r in made) == used and len(kept) == 2               # taken up: no render, no call
    assert rec["at_limit"] == TK.range_ends(rec["searched_dims"], rec["answer"]["settings"], rec["start_settings"])
    assert np.isfinite(rec["step1"]["curve"]).all()


@pytest.mark.parametrize("budget", [60, 200])
def test_what_tk_fit_reads_of_a_search(monkeypatch, tmp_path, budget):
    """U3's contract: the checkpoints' and the start's values, the hashes of the very audio `keep` is given (float64 on
    disk, as a fit stores it), and `renders` with the start's in it."""
    np = need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    make, made = maker(smooth)
    judge = T.stub_judge()
    rec = run(tmp_path, make, budget=budget, judge=judge,
              keep=lambda which, y: np.save(tmp_path / f"{which}.npy", np.asarray(y, np.float64)))
    rec = json.loads(json.dumps(rec))
    curve, start = rec["step1"]["curve"], json.loads((tmp_path / "start.json").read_text())
    assert set(rec["step1"]["checkpoints"]) >= {str(c) for c in T.CHECKPOINTS}
    for c in T.CHECKPOINTS:
        assert rec["step1"]["checkpoints"][str(c)]["value"] == min(curve[:c])    # the best so far; no trial is unusable here
    assert rec["step1"]["start"]["value"] == curve[0] == pytest.approx(start["value"], rel=T.SEARCH_TOL)
    for which, held in (("start", start), ("final", rec["final_fresh"])):
        assert judge(np.load(tmp_path / f"{which}.npy"))[2] == held["render_sha256"]
    assert start["renders"] == 2 and rec["renders"] == 2 + rec["stage_renders"] == sum(r.renders for r in made)


def test_the_real_judges_hash_survives_the_fits_float64_copy(tmp_path):
    """The plugin renders float32; a fit keeps float64. The judge's sha256 is of the judged section either way."""
    np = need_audio()
    x, y = guitar().astype(np.float32), coloured(guitar()).astype(np.float32)
    judge = TK.j0_judge(x, guitar()[12000:], 0, "A", MORGAN)
    np.save(tmp_path / "start.npy", np.asarray(y, np.float64))
    assert judge(np.load(tmp_path / "start.npy")) == judge(y)


def test_a_stored_record_of_anything_else_is_not_taken_up(monkeypatch, tmp_path):
    np = need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    run(tmp_path, maker(smooth)[0], budget=10)
    for change in ({"p": {**P, "given_sha256": "another"}}, {"x": 2 * np.ones(64, np.float32)}, {"lag": 3}, {"budget": 11},
                   {"config": {**CONFIG, "latency": 61}}, {"config": {**CONFIG, "mode": "fresh"}},
                   {"config": {**CONFIG, "dropped": [T.ATTENUATION]}}):
        with pytest.raises(SystemExit, match="another"):
            run(tmp_path, maker(smooth)[0], **{"budget": 10, **change})


def test_the_records_say_the_lag_they_were_judged_at(monkeypatch, tmp_path):
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    rec = run(tmp_path, maker(smooth)[0], budget=10, lag=-21)
    assert rec["lag"] == -21 and [json.loads((tmp_path / f).read_text())["lag"] for f in ("start.json", "search.json")] == [-21, -21]


def test_an_interrupted_search_takes_up_its_start(monkeypatch, tmp_path):
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")

    def stop(x):
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, maker(lambda x, n=itertools.count(): smooth(x) if next(n) < 9 else stop(x))[0])
    assert [f.name for f in tmp_path.iterdir()] == ["start.json"]
    kept = {}
    make, made = maker(smooth)
    rec = run(tmp_path, make, budget=10, keep=kept.__setitem__)
    assert set(kept) == {"final"} and rec["renders"] == 2 + sum(r.renders for r in made)     # the stored start is counted


def test_a_start_miss_is_run_once_more_and_only_once(monkeypatch, tmp_path):
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    make, made = maker(smooth, lambda n: 1.5 if n == 1 else 1.0)                  # the first attempt's step 1 is off
    rec = run(tmp_path / "a", make, budget=10)
    first = json.loads((tmp_path / "a" / "search.json").read_text())
    assert set(first["refused"]) == {"start"} and rec["refused"] is None and rec["path"] == "a/search-rerun.json"
    assert rec["renders"] == sum(r.renders for r in made) and (tmp_path / "a" / "search-rerun.json").exists()
    assert run(tmp_path / "a", make, budget=10)["answer"] == rec["answer"]       # taken up
    make, made = maker(smooth, lambda n: 1.0 if n == 0 else 1.5)
    rec = run(tmp_path / "b", make, budget=10)
    assert set(rec["refused"]) == {"start"} and len(made) == 3 and T.record_problems("search", rec) == []
    run(tmp_path / "b", make, budget=10)
    assert len(made) == 3                                                        # never a third


def test_a_start_without_a_score_is_refused(monkeypatch, tmp_path):
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    make, made = maker(smooth)
    rec = run(tmp_path, make, judge=lambda y, xs=None: (math.inf, -1.0, "x"))
    assert rec["refused"] == {"start_score": math.inf} and rec["renders"] == 2 == sum(r.renders for r in made)
    assert run(tmp_path, make) == rec


def test_a_start_that_is_silent_stops_the_search(monkeypatch, tmp_path):
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    with pytest.raises(T.SilentTrial):
        run(tmp_path, maker(lambda x: 0.0)[0])
    assert not (tmp_path / "start.json").exists()


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_a_silent_trial_stops_the_search_and_is_never_scored(monkeypatch, tmp_path, mode):
    """2026-12-24: X's stopped engine renders exact zeros. No search record, so nothing took the silence as a score."""
    need_audio()
    T.install_stubs(monkeypatch, "tk_render")
    said, config = [], {**CONFIG, "mode": mode}
    make, made = maker(lambda x: smooth(x) if unit_of(x, TREBLE) < 0.6 else 0.0)
    with pytest.raises(T.SilentTrial, match="SILENT RENDER: 1 of"):
        TK.search(P, ones(), T.stub_judge(), make, FACTORY, start_of(), config, tmp_path, 0, log=said.append, budget=60)
    assert not (tmp_path / "search.json").exists() and any("SILENT RENDER" in line for line in said) and all(r.closed for r in made)
    n = sum(r.renders for r in made)
    assert f"1 of {n} renders" in said[-1]


def test_a_silent_render_stops_a2_with_no_record_and_no_rerun_spent(songs):
    """Not a fault of the song: `fault.json` would spend A2's only rerun on it."""
    n = itertools.count()
    with pytest.raises(T.SilentTrial):
        a2(songs, gain=lambda x: loud(x) if next(n) < 12 else 0.0)
    folder = T.path_of("check_song", songs.data, tag=SONG)
    assert folder.exists() and not (folder / TK.FAULT_FILE).exists() and not (folder / "route.json").exists()
    assert TK.a2_codes(songs.data) == {} and T.a2_code(a2(songs)[0]) == "TKS-works"      # it resumes once that is settled


@pytest.mark.parametrize("at", [0, 5, 40])
def test_a_plugin_that_is_not_ready_spends_nothing_anywhere(songs, at):
    """SILENCE_RULE: A2's song and a song of Phase B stop with no record and no fault file, and the same command goes on later."""
    def gain(n):
        return lambda x: never_ready(x) if next(n) == at else loud(x)
    with pytest.raises(T.NotReady):
        a2(songs, gain=gain(itertools.count()))
    folder = T.path_of("check_song", songs.data, tag=SONG)
    assert not (folder / TK.FAULT_FILE).exists() and not (folder / "route.json").exists() and TK.a2_codes(songs.data) == {}
    assert T.a2_code(a2(songs)[0]) == "TKS-works"
    songs.phase("B")
    given, n = T.stub_settings(), itertools.count()
    make, _ = maker(gain(n))
    with pytest.raises(T.NotReady):
        TK.checked_route(SONG, given, "crunch", data=songs.data, make=make, **QUIET)
    assert not (folder_of(songs) / TK.FAULT_FILE).exists() and not (folder_of(songs) / "route.json").exists()
    assert T.run_state(SONG, songs.data) == "open"                               # no pass is spent
    rec = TK.checked_route(SONG, given, "crunch", data=songs.data, make=maker(loud)[0], **QUIET)
    assert rec["route"] == "search" and T.tkp_code(TK.pre_doc(SONG, "first", songs.data)) == "TKP-ok"


class Drifts(T.StubRenderer):
    """A process that drifts by `by` a render in one sample; its memory grows by the render."""
    by = 0.0

    def memory_mb(self):
        return 100.0 + self.renders

    def render(self, di32, select, x):
        y = super().render(di32, select, x)
        y[7] += self.by * self.renders
        return y


@pytest.mark.parametrize("by", [0.0, 1e-12])
def test_the_first_song_renders_its_start_again_and_one_bit_of_difference_holds_the_rest(songs, monkeypatch, by):
    """START_AGAIN_RULE, through every wrapper of the route."""
    monkeypatch.setattr(Drifts, "by", by)
    made = []

    def make():
        made.append(Drifts(loud))
        return made[-1]
    given, lines = T.stub_settings(), []
    rec = TK.song_route(SONG, given, "crunch", data=songs.data, make=make, **{**QUIET, "log": lines.append})
    found = json.loads((folder_of(songs) / "search.json").read_text())
    got, step1 = found["start_again"], max(made, key=lambda r: r.renders)
    first, last = got["renders"]
    assert got["bit_exact"] is (by == 0.0) and last == step1.renders and last - first == len(found["step1"]["trials"])
    assert got["memory_mb"] == [100.0 + first, 100.0 + last] and step1.calls[-1] == step1.calls[0] == T.to_x(found["start_settings"])
    assert any("once more in one process" in line for line in lines) and rec["renders"] == sum(r.renders for r in made)
    doc = TK.pre_doc(SONG, "first", songs.data)
    assert doc["start_again"] == got and T.tkp_code(doc) == ("TKP-ok" if by == 0.0 else "TKP-open")
    for none in (None, {}, {"bit_exact": None}, {"bit_exact": 1}):
        assert T.tkp_code({**doc, "start_again": none}) == "TKP-open"
    assert T.tkp_code({**doc, "check": "lead", "start_again": None}) == "TKP-ok"      # the rule is the first song's


def _with(path, **change):
    """The record at path with fields changed (None: taken out). -> a call that puts it back."""
    good = path.read_bytes()
    rec = {**json.loads(good), **change}
    path.write_text(json.dumps({k: v for k, v in rec.items() if k not in change or v is not None}))
    return lambda: path.write_bytes(good)


@pytest.mark.parametrize("sha, why", [(None, "names no recipe"), ("another", "another recipe")])
def test_a_record_of_an_older_checkout_is_never_used(songs, sha, why):
    """RECORD_RECIPE_RULE: the start, the search and the route of a song, taken up again, and read by the check."""
    given, folder = T.stub_settings(), folder_of(songs)
    want = T.recipe_sha()
    route(songs, given)
    assert {json.loads((folder / f"{n}.json").read_text())["recipe_sha256"] for n in ("start", "search", "route")} == {want}
    back = _with(folder / "route.json", recipe_sha256=sha)
    with pytest.raises(SystemExit, match=why):
        route(songs, given)
    with pytest.raises(SystemExit, match=f"route: .*{why}"):
        TK.pre_doc(SONG, "first", songs.data)
    back()
    back = _with(folder / "search.json", recipe_sha256=sha)
    with pytest.raises(SystemExit, match=f"search: .*{why}"):
        TK.pre_doc(SONG, "first", songs.data)
    whole = (folder / "route.json").read_bytes()
    (folder / "route.json").unlink()
    with pytest.raises(SystemExit, match=why):                                   # resumed: the search is not taken up
        route(songs, given)
    assert sum(r.renders for r in songs.made) == 0 and not (folder / "fault.json").exists()
    back()
    (folder / "search.json").unlink()
    _with(folder / "start.json", recipe_sha256=sha)
    with pytest.raises(SystemExit, match=why):
        route(songs, given)
    assert sum(r.renders for r in songs.made) == 0
    (folder / "route.json").write_bytes(whole)
    assert route(songs, given) == json.loads(whole)


def test_a2s_own_route_names_no_recipe_and_reads_as_it_is(songs):
    """Made before the rule: marked as recipe 2's, taken as it is in A2's own folder and nowhere else."""
    given, where, lines = T.stub_settings(), T.path_of("check_song", songs.data, tag=SONG), []
    songs.phase("A2")
    route(songs, given, folder=where)
    _with(where / "route.json", recipe_sha256=None)
    old = json.loads((where / "route.json").read_text())
    make, made = maker(loud)
    assert TK.song_route(SONG, given, "crunch", data=songs.data, make=make, folder=where, log=lines.append) == old and made == []
    assert "recipe_sha256" not in old and any(T.KEY_RECIPE_2 in line for line in lines)
    assert TK.song_row(where, SONG)[0]["route"] == "search"
    _with(where / "route.json", recipe_sha256="another")
    with pytest.raises(SystemExit, match="another recipe"):
        route(songs, given, folder=where)


def test_no_other_song_renders_its_start_again(songs):
    rec = route(songs, T.stub_settings(), tag=OTHER)
    assert rec["route"] == "search" and "start_again" not in json.loads((folder_of(songs, OTHER) / "search.json").read_text())


def test_silence_after_the_search_stops_the_song_too(songs):
    """The steps after the search (the level on the stock guitars, the trim) stop on it as the search does."""
    with pytest.raises(T.SilentTrial):
        route(songs, T.stub_settings(**WET), gain=lambda x: 0.0 if T.to_s(x)["reverb/reverbActive"] == "true" else loud(x))
    assert (folder_of(songs) / "search.json").exists() and not (folder_of(songs) / "route.json").exists()


def test_a_song_renders_through_the_default_renderer_only(songs, monkeypatch):
    from match import renderer_au

    from learn import tk_render

    make, made = maker(loud)
    monkeypatch.setattr(tk_render, "new_renderer", make)
    monkeypatch.setattr(TK, "before_renders", lambda make: None)
    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "__init__", lambda *a, **kw: pytest.fail("another renderer was opened"))
    rec = TK.song_route(SONG, T.stub_settings(**WET), "crunch", data=songs.data, **QUIET)
    assert rec["route"] == "search" and rec["renders"] == sum(r.renders for r in made) > 0


def test_a_silent_render_is_a_stop_before_any_sound_and_after_it():
    np = need_audio()
    level, quiet, loud_ = {"g": 0.0}, start_of(), ones()
    make = T.silence_stops(lambda: T.StubRenderer(lambda x: level["g"]), log=lambda m: None)
    assert T.silence_stops(make) is make
    with pytest.raises(T.SilentTrial, match="1 of 1"):
        make().render(loud_, 0, quiet)
    level["g"] = 1.0
    r = make()
    assert np.array_equal(r.render(loud_, 0, quiet), loud_) and r.renders == 1
    assert not r.render(np.zeros(8), 0, quiet).any()                             # a silent input is no fault
    level["g"] = 0.0
    for one in (r, make()):                                                      # a later render, and another process's first
        with pytest.raises(T.SilentTrial):
            one.render(loud_, 0, quiet)


# --- the replay ----------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gain", [None, smooth])
def test_the_replay_walks_the_searchs_own_path(monkeypatch, tmp_path, gain):
    need_audio()
    from learn import board_tame as BT

    T.install_stubs(monkeypatch, "tk_render")
    run(tmp_path, maker(gain)[0], config={**CONFIG, "dropped": [T.ATTENUATION]})
    rec = json.loads((tmp_path / "search.json").read_text())
    got = TK.replay(rec, FACTORY)
    assert got["answer_matches"] is True and got["path"][0] == rec["start_settings"]
    assert got["path_values"] == BT.path_values(got["path"]) and len(got["path"]) > 2
    assert got["path"][-1] == rec["answer"]["settings"] or got["step2"]["xb"] == got["step2"]["xa"]
    for spoil in (lambda r: r["step1"]["trials"][3]["t"].update({VOLUME: "0.123"}), lambda r: r["step1"]["trials"].pop(),
                  lambda r: r["step1"]["searched_keys"].pop(), lambda r: r["dropped"].clear(),
                  lambda r: r["step2"]["trace"].pop(), lambda r: r["answer"]["settings"].update({VOLUME: "0.123"})):
        bad = json.loads(json.dumps(rec))
        spoil(bad)
        with pytest.raises(BT.ReplayMismatch):
            TK.replay(bad, FACTORY)
    loose = TK.replay({**rec, "answer": {"settings": {}}}, FACTORY, strict=False)
    assert loose["step2"] is None and "stored one" in loose["step2_error"] and loose["path"]


def test_the_replay_is_morgans_on_the_same_dims(monkeypatch, tmp_path):
    need_audio()
    from learn import board_tame as BT

    T.install_stubs(monkeypatch, "tk_render")
    rec = run(tmp_path, maker(smooth)[0])
    with monkeypatch.context() as m:
        morgans_stage(m, start_of(), 1.0, T.stub_judge(), maker(smooth)[0], (), 1)                # patches Morgan's names
        want = BT.replay({**rec, "amp": "made-up"}, None)
    got = TK.replay(rec, FACTORY)
    assert got["path"] == want["path"] and got["path_values"] == want["path_values"]
    assert got["step2"]["xb"] == want["step2"]["xb"] and got["step1"]["accepted"] == want["step1"]["accepted"]


# --- the trim-back and the level ------------------------------------------------------------------------------------------------------------

def noise(n=60000, seed=3):
    np = need_audio()
    return (0.1 * np.random.default_rng(seed).standard_normal(n)).astype(np.float32)


def db(v):
    return 10 ** (v / 20)


def loud(x):
    """The smooth level behind an output gain, 6 dB quieter with the reverb on."""
    s = T.to_s(x)
    return smooth(x) * db(float(s[T.OUTPUT]) - 6 * T.is_on(s, "reverb/reverbActive"))


def faint(x):
    """`loud` with one pedal that hardly matters: the search turns it on, the trim can give it back."""
    return loud(x) * (1 + 0.0005 * T.is_on(T.to_s(x), T.DRIVES[5]))


def by_level(x32, share):
    """A judge whose best render plays at `share` of the input's level."""
    np = need_audio()
    return T.stub_judge(share * float(np.sqrt(np.mean(np.square(np.asarray(x32, np.float64))))))


WET = {"reverb/reverbActive": "true", "reverb/reverbMix": "0.3", "wahParameters/sectionActive": "true", "delay/delayMix": "0.2",
       T.GATE[0]: "true", T.GATE[1]: "-70"}


@pytest.fixture
def stock(monkeypatch):
    need_audio()
    from learn import board_tame_run as TR

    monkeypatch.setattr(TR, "stock_dis", lambda cls: (["made-up 1", "made-up 2"], [noise(seed=11), noise(seed=12)]))


def searched(monkeypatch, folder, gain, given, share=0.8, config=CONFIG, budget=60, stock_gain=None, judge_of=by_level):
    """A search and its trim on the same stub. stock_gain(x): a factor on the stock DIs only; judge_of(x32, share): the judge.
    -> (record, the trim's answer, the renderers the trim made, make)."""
    T.install_stubs(monkeypatch, "tk_render")
    x32, made = noise(), []

    class Renderer(T.StubRenderer):
        def render(self, di, select, x):
            y = super().render(di, select, x)
            return y if stock_gain is None or di[0] == x32[0] else y * stock_gain(x)

    def make():
        made.append(Renderer(gain))
        return made[-1]
    judge, start = judge_of(x32, share), T.to_x(T.choose_start(given, FACTORY["neutral"])[1])
    rec = run(folder, make, start, {**P, "given_sha256": T.settings_sha(given)}, config, judge, x32, budget=budget)
    given_lufs = TK.stock_lufs(make, given, "clean")
    made.clear()
    return rec, TK.trim(rec, given, "clean", given_lufs, x32, judge, make, FACTORY, config, **QUIET), made, make


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_the_trim_goes_back_toward_the_start_and_keeps_the_given_gate(monkeypatch, tmp_path, stock, mode):
    given = T.stub_settings(**WET)
    rec, got, made, make = searched(monkeypatch, tmp_path, faint, given, config={**CONFIG, "mode": mode})
    last = got["record"]["passes"][-1]
    assert got["fallback"] is None and got["record"]["kept"] == "trim" and last["level_ok"]
    assert got["renders"] == sum(r.renders for r in made) and last["final_fresh"]["loss"] <= T.TRIM_EPS + T.SEARCH_TOL
    assert {k: got["settings"][k] for k in T.GATE} == {k: given[k] for k in T.GATE}
    assert TK.not_dry(got["settings"]) == [] and got["settings"][T.OUTPUT] == given[T.OUTPUT]
    start, answer = rec["start_settings"], rec["answer"]["settings"]
    moved, left = ({k for k in T.SEARCHED if s[k] != start[k]} - set(T.GATE) for s in (answer, got["settings"]))
    assert moved - left == {T.DRIVES[5]} and left < moved and last["trim"]["steps"] and "result" not in last["trim"]
    assert json.loads(json.dumps(got["record"]))["eps"] == T.TRIM_EPS
    # the trim's evaluations run in the mode A1 fixed: one process for all of them, or one of two renders each
    assert made[0].calls == [T.to_x(rec["answer"]["settings"])] * 2                        # the reference, its own session
    assert (max(len(r.calls) for r in made) == 2) is (mode == "fresh")
    settings, level, used = TK.set_level(make, T.merge_block(got["settings"], T.dry(given)[1]), TK.stock_lufs(make, given, "clean"),
                                         "clean", got["lufs"])
    assert used == 0 and {"from", "to", "wanted", "shortfall"} <= set(level) and level["shortfall"] == 0
    assert {k: v for k, v in settings.items() if k in T.BLOCK_KEYS} == {k: given[k] for k in T.BLOCK_KEYS}     # the wah too
    played, asked = (TK.stock_lufs(make, s, "clean") for s in (settings, given))
    assert sum(played) / 2 == pytest.approx(sum(asked) / 2, abs=0.06)            # the plugin's 0.1 dB steps
    assert TK.set_level(make, settings, asked, "clean")[2] == 4                  # measured when it is not handed over


def costs(pedal, loss):
    """`by_level`, every score worse by `loss` (ln) while `pedal` is off."""
    def judge_of(x32, share):
        real = by_level(x32, share)

        def judge(y, xs=None):
            v, pk, sha = real(y, xs)
            return v * (1 if T.is_on(T.to_s(xs), pedal) else math.exp(loss)), pk, sha
        return judge
    return judge_of


@pytest.mark.parametrize("loss,back", [(0.7 * T.TRIM_EPS, True), (1.5 * T.TRIM_EPS, False)])
def test_the_trim_gives_back_only_what_costs_less_than_its_tolerance(monkeypatch, tmp_path, stock, loss, back):
    """A pedal that is worth `loss` by the score, on in the answer: given back under TRIM_EPS, kept above it."""
    given, pedal = T.stub_settings(), T.DRIVES[5]

    def flat(x):                                                                 # the level hears the volume only
        return 0.4 + 0.3 * unit_of(x, VOLUME)
    rec, got, _, _ = searched(monkeypatch, tmp_path, flat, given, judge_of=costs(pedal, loss))
    assert T.is_on(rec["answer"]["settings"], pedal) and got["fallback"] is None
    trim = got["record"]["passes"][0]["trim"]
    assert trim["round1"][pedal]["loss"] == pytest.approx(loss, abs=1e-6)
    assert T.is_on(got["settings"], pedal) is not back and trim["loss"] <= T.TRIM_EPS


def test_the_given_presets_gate_is_kept_not_the_searchs(monkeypatch, tmp_path, stock):
    """The search moves the gate; the written preset has the given one's."""
    given = T.stub_settings(**{T.GATE[0]: "true", T.GATE[1]: "-70"})

    def gated(x):
        return loud(x) * (1 - 0.3 * abs(unit_of(x, T.GATE[1]) + 20) / 96)
    rec, got, _, _ = searched(monkeypatch, tmp_path, gated, given)
    answer = rec["answer"]["settings"]
    assert answer[T.GATE[1]] != given[T.GATE[1]] and got["fallback"] is None
    assert {k: got["settings"][k] for k in T.GATE} == {k: given[k] for k in T.GATE}


def test_a_silent_control_reads_as_the_starts_after_the_trim(monkeypatch, tmp_path, stock):
    """A pedal's knobs moved in the answer while it is on; the trim switches it off, and the knobs go back with it."""
    from learn import board_tame as BT

    given = T.stub_settings()
    rec, got, _, make = searched(monkeypatch, tmp_path, faint, given)
    start, x32 = rec["start_settings"], noise()
    pedal, knob = T.DRIVES[5], T.DRIVES[6]
    assert not T.is_on(start, pedal) and T.is_on(rec["answer"]["settings"], pedal) and not T.is_on(got["settings"], pedal)
    real, seen = BT.trim_back, []

    def leaves_the_knob(*a, **kw):                                               # as when the walk gave the switch back first
        tb = real(*a, **kw)
        tb["result"] = {**tb["result"], knob: "0.9"}
        seen.append(dict(tb["result"]))
        return tb
    monkeypatch.setattr(BT, "trim_back", leaves_the_knob)
    out = TK.trim(rec, given, "clean", TK.stock_lufs(make, given, "clean"), x32, by_level(x32, 0.8), make, FACTORY, CONFIG, **QUIET)
    assert seen[0][knob] == "0.9" != start[knob] and not T.is_on(seen[0], pedal)
    assert out["settings"][knob] == start[knob] and out["record"]["passes"][0]["tidied"] == [knob]


def test_a_control_switched_on_at_its_silent_value_keeps_it():
    """A room and a pedal the answer plays at the values they read as when off: the start's stored ones would be heard."""
    from learn import board_tame as BT

    def canon(s):
        return T.canon(s, neutral)
    neutral, specs = FACTORY["neutral"], [{"module": k.rsplit("/", 1)[0], "key": k.rsplit("/", 1)[1], "kind": T.SPEC[k][0],
                                           "lo": T.SPEC[k][1], "hi": T.SPEC[k][2]} for k in T.SEARCHED]
    (on, level), (pedal, knob, other) = T.ROOMS["left"], T.DRIVES[5:8]
    start = T.stub_settings(**{level: "0", T.ROOMS["right"][1]: "0", knob: "0.9"})
    scored = {**start, on: "true", level: neutral[level], pedal: "true", knob: neutral[knob]}
    assert neutral[level] != "0" and neutral[knob] != "0.9"
    assert BT.tidy_inert(scored, start, specs, canon) == (scored, [])
    silent = {**scored, on: "false", pedal: "false"}
    assert BT.tidy_inert(silent, start, specs, canon) == (start, sorted([level, knob]))


@pytest.mark.parametrize("worse,usable", [(0.0, True), (0.1, True), (0.1, False)])
def test_a_trimmed_preset_over_the_allowance_is_said_and_still_written(monkeypatch, tmp_path, stock, worse, usable):
    """One plain line, never a stop; none when the trimmed preset is unusable, since the search's answer is written then."""
    from learn import board_tame as BT
    from learn import scratch_search as SS

    given, lines, real = T.stub_settings(), [], BT.trim_back
    rec, got, _, make = searched(monkeypatch, tmp_path, faint, given)
    x32 = noise()

    def optimist(*a, **kw):
        tb = real(*a, **kw)
        if not usable:
            monkeypatch.setattr(SS, "usable", lambda *a: "made up")              # from the fresh final on
        return {**tb, "v_ref": tb["v_ref"] * math.exp(-worse)}
    monkeypatch.setattr(BT, "trim_back", optimist)
    out = TK.trim(rec, given, "clean", TK.stock_lufs(make, given, "clean"), x32, by_level(x32, 0.8), make, FACTORY, CONFIG,
                  log=lines.append)
    final, kept = out["record"]["passes"][-1]["final_fresh"], out["record"]["kept"]
    assert out["fallback"] is None and final["over_eps"] is (worse > 0) and kept == ("trim" if usable else "search_answer")
    assert not usable or out["settings"] == got["settings"]
    assert lines[1:] == [f"{rec['part']}: the trimmed preset scores {final['loss']:.3f} worse than the search's answer; the "
                         f"trim-back allows {T.TRIM_EPS}"] * (worse > 0 and usable)


def volume_only(floor_db):
    """The level is the volume's alone, down to floor_db at 0."""
    return lambda x: db(floor_db * (1 - unit_of(x, VOLUME)) + float(x[tuple(T.OUTPUT.rsplit("/", 1))]))


def test_the_level_condition_holds_the_trim_to_what_the_output_gain_can_reach(monkeypatch, tmp_path, stock):
    """The judge wants a render 56 dB down; the output control has 24 dB."""
    from learn import loudness_step as L

    given = T.stub_settings(**{VOLUME: "1"})
    rec, got, made, _ = searched(monkeypatch, tmp_path, volume_only(-56), given, share=db(-56))
    trim = got["record"]["passes"][0]["trim"]
    assert 56 * (1 - float(rec["answer"]["settings"][VOLUME])) > L.RANGE[1] + 1 and trim["level"]["repaired"]
    assert got["fallback"] is None and len(got["record"]["passes"]) == 1
    down = 56 * (1 - float(got["settings"][VOLUME]))
    assert down <= L.RANGE[1] + 1 + 1e-6 and abs(got["record"]["passes"][0]["level"]["shortfall"]) <= 1


def test_a_miss_on_the_stock_dis_is_repaired_once_with_the_measured_excess(monkeypatch, tmp_path, stock):
    given = T.stub_settings(**{VOLUME: "1"})

    def quieter(x):
        return db(-12 * (1 - unit_of(x, VOLUME)))
    rec, got, made, _ = searched(monkeypatch, tmp_path, volume_only(-30), given, share=db(-24), stock_gain=quieter)
    one, two = got["record"]["passes"]
    assert one["level_ok"] is False and two["level_ok"] is True and got["fallback"] is None
    assert one["level_extra"] == 0 and two["level_extra"] == pytest.approx(one["level"]["shortfall"] - 1)
    assert got["renders"] == sum(r.renders for r in made)


def test_a_second_miss_falls_back(monkeypatch, tmp_path, stock):
    given = T.stub_settings(**{T.EQ_SWITCH: "false"})

    def far(x):                                                                  # every form the search can write is 45 dB down
        return db(-45 * T.is_on(T.to_s(x), T.EQ_SWITCH))
    rec, got, made, _ = searched(monkeypatch, tmp_path, loud, given, stock_gain=far)
    assert got["fallback"] == "tame_level" and got["settings"] is None and len(got["record"]["passes"]) == 2
    assert got["record"]["passes"][0]["level_ok"] is False
    assert got["record"]["kept"] == "fallback" and got["renders"] == sum(r.renders for r in made)


def test_an_answer_that_does_not_render_back_falls_back_after_two_tries(monkeypatch, tmp_path, stock):
    given = T.stub_settings()
    rec, got, _, make = searched(monkeypatch, tmp_path, loud, given)
    x32 = noise()
    args = (given, "clean", [-20.0, -20.0], x32, by_level(x32, 0.8), make, FACTORY, CONFIG)
    off = {**rec, "final_fresh": {**rec["final_fresh"], "value": 1.02 * rec["final_fresh"]["value"]}}
    got = TK.trim(off, *args, **QUIET)
    assert got["fallback"] == "tame_reference" and got["renders"] == 4 and got["record"]["reference"]["attempt"] == 1
    for kind in ("step1", "start"):                                              # the search's own fallback: no fresh final of it
        got = TK.trim({**rec, "fallback": kind, "final_fresh": {**rec["final_fresh"], "value": math.inf}}, *args, **QUIET)
        assert got["fallback"] == "tame_reference" and got["renders"] == 0
    got = TK.trim({**rec, "budget": rec["budget"] + 1}, *args, **QUIET)
    assert got["fallback"] == "tame_replay" and got["renders"] == 0 and got["record"]["replay_error"]


def test_an_unusable_trimmed_render_leaves_the_searchs_answer(monkeypatch, tmp_path, stock):
    from learn import scratch_search as SS

    given = T.stub_settings(**WET)
    rec, got, _, make = searched(monkeypatch, tmp_path, loud, given)
    x32, asked = noise(), []
    judge = by_level(x32, 0.8)

    def fails_on_the_trimmed(y, xs=None):
        asked.append(xs)
        fresh = T.to_s(xs) == got["settings"] and sum(T.to_s(a) == got["settings"] for a in asked) > 1
        return (math.inf, None, "x") if fresh else judge(y, xs)
    out = TK.trim(rec, given, "clean", TK.stock_lufs(make, given, "clean"), x32, fails_on_the_trimmed, make, FACTORY, CONFIG, **QUIET)
    if out["record"]["kept"] == "trim":                                          # the trimmed setting was first asked fresh
        pytest.fail("the fresh render was not the second one of that setting")
    assert out["record"]["kept"] == "search_answer" and SS.usable(math.inf, None, -57)
    assert out["settings"] == {**rec["answer"]["settings"], **{k: given[k] for k in T.GATE}}


def test_a_silent_stock_render_stops(monkeypatch, stock):
    with pytest.raises(T.Silent):
        TK.stock_lufs(maker(lambda x: 0.0)[0], T.stub_settings(), "clean")
    with pytest.raises(RuntimeError, match="silent"):
        TK.stock_lufs(maker(lambda x: 1e-9)[0], T.stub_settings(), "clean")


# --- one song --------------------------------------------------------------------------------------------------------------------------------

SONG, OTHER = T.STUB_TAGS[0], T.STUB_TAGS[5]
N_STEM = 266000                                                                  # 5.5 s and a little: half A whole


def stored_song(data, tag, cls="crunch", carrier=True, blank=False, n=N_STEM):
    """A made-up stored run where the released songs' are."""
    np = need_audio()
    from learn import board_rebuild_run as RR
    from learn import board_tame as BT
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    d = data / BT.SONG_SETS["released"]["dir"] / tag
    d.mkdir(parents=True)
    di = guitar(len(tag), n / 48000).astype(np.float32)
    stem = np.zeros(n, np.float32) if blank else coloured(di, 0.3).astype(np.float32)
    np.savez(d / "window.npz", stem=stem, mix=stem + 0.1 * guitar(7, n / 48000).astype(np.float32)[:n])
    (d / "window.json").write_text(json.dumps({"start_s": 61.5, "duration_s": 200.25, "song": "a made-up file"}))
    np.save(d / "rebuilt.npy", di.astype(np.float64))
    (d / "rebuild.json").write_text(json.dumps({"fallback": None, "stem_sha256": SS.npy_sha(np.asarray(stem, np.float64)),
                                                "di_sha256": PR.file_sha(d / "rebuilt.npy")}))
    (d / "preset.json").write_text(json.dumps({"cls": cls}))
    sha = SS.npy_sha(RR.silence_plus(di)) if carrier else "another"
    (d / "carrier.json").write_text(json.dumps({"carrier_sha256": sha}))
    return d


def level_halves(x32, ref, lag, latency, share=0.8):
    judge = by_level(x32, share)
    return lambda y, half: judge(y)[0] * {"A": 0.99, "B": 1.01}[half]            # their mean is the level judge's


@pytest.fixture
def songs(monkeypatch, tmp_path, stock):
    """Two stored songs, a small budget, a judge that hears level, and the guards open for `phase`."""
    need_audio()
    from learn import board_build as BB
    from learn import board_dial_run as DR
    from learn import product_rebuild as PR

    def checks(x, gin, **_):
        return x, {"why": None}
    monkeypatch.setattr(BB, "carrier_checks", checks)
    monkeypatch.setattr(PR, "lufs_carrier_checks", checks)
    monkeypatch.setattr(PR, "average_refusal", lambda path=None: None)
    monkeypatch.setattr(DR, "released_songs", lambda: [["released", t] for t in T.STUB_TAGS])
    monkeypatch.setattr(T, "BUDGETS", {"step1": 25, "rooms": 6, "mics_eq": 10})
    real = TK.half_judge
    monkeypatch.setattr(TK, "j0_judge", lambda x32, *a: by_level(x32, 0.8))      # A2's folders
    monkeypatch.setattr(TK, "half_judge", level_halves)                          # Phase B's: `window_judge` reads it on both halves
    for tag in (SONG, OTHER):
        stored_song(tmp_path, tag)
    T.stub_draw(tmp_path)
    T.stub_songs(tmp_path)                                                       # brd-tk-now sealed, the first song's check TKP-ok

    def phase(name, **kw):
        T.install_stubs(monkeypatch, "tk_render", "tk_fit", phase=name, data=tmp_path, **kw)
    phase("B")
    return type("Songs", (), {"data": tmp_path, "phase": staticmethod(phase), "judge": staticmethod(real), "made": None})


def route(songs, given, tag=SONG, cls="crunch", gain=loud, off=lambda n: 1.0, **kw):
    make, songs.made = maker(gain, off)
    return TK.song_route(tag, given, cls, data=songs.data, make=make, **{**QUIET, **kw})


def folder_of(songs, tag=SONG):
    return T.path_of("song", songs.data, tag=tag)


def test_a_song_goes_through_the_whole_route(songs):
    given = T.stub_settings(**WET)
    rec = route(songs, given)
    assert T.record_problems("route", rec) == [] and (rec["route"], rec["code"], rec["reason"]) == ("search", None, None)
    assert rec["wah"] is True and rec["start_form"] == T.START_FORMS[0] and rec["levelling"] == "lufs" and not rec["class_clash"]
    assert all(rec["settings"][k] == given[k] for k in T.BLOCK_KEYS + T.GATE) and rec["block"] == T.dry(given)[1]
    assert set(rec["settings"]) == set(given) and rec["settings"] != given
    assert rec["renders"] == sum(r.renders for r in songs.made) and rec["trim"]["passes"] and rec["level"]["to"] is not None
    assert set(rec["at_limit"]["after"]) <= set(rec["at_limit"]["before"]) and all(rec["hashes"].values())
    wet = [r for r in songs.made for c in r.calls if T.to_s(c)["reverb/reverbActive"] == "true"]
    assert len(wet) == 8                                                         # the 4 stock-DI renders of each preset only
    assert json.loads((folder_of(songs) / "route.json").read_text()) == json.loads(json.dumps(rec))
    made = len(songs.made)
    again = TK.song_route(SONG, given, "crunch", data=songs.data, make=lambda: pytest.fail("rendered"), **QUIET)
    assert again == json.loads(json.dumps(rec)) and len(songs.made) == made
    for other, cls in (({**given, VOLUME: "0.9"}, "crunch"), (given, "clean")):
        with pytest.raises(SystemExit, match="another"):
            route(songs, other, cls=cls)


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_every_render_of_the_route_names_every_writable_control(songs, mode):
    """TkRenderer.render's contract: `x` holds each key that is not NEVER, as text: trials, trim and stock DIs alike."""
    whole = {tuple(k.rsplit("/", 1)) for g in T.GROUPS if g[1] != T.NEVER for k in g[2]}
    rec = route(songs, T.stub_settings(**WET), config={**CONFIG, "mode": mode})
    assert rec["route"] == "search" and sum(len(r.calls) for r in songs.made) == rec["renders"]
    for x in (x for r in songs.made for x in r.calls):
        assert whole <= set(x) and all(isinstance(v, str) for v in x.values())


def test_an_interrupted_song_takes_up_its_search(songs):
    def broken(n):
        if n == 6:
            raise KeyboardInterrupt
        return 1.0
    given = T.stub_settings()
    with pytest.raises(KeyboardInterrupt):
        route(songs, given, off=broken)
    assert (folder_of(songs) / "search.json").exists() and not (folder_of(songs) / "route.json").exists()
    before = json.loads((folder_of(songs) / "search.json").read_text())["renders"]
    rec = route(songs, given)
    assert rec["route"] == "search" and rec["renders"] == before + sum(r.renders for r in songs.made)


def test_a_clash_with_the_stored_class_is_counted_and_levels_by_its_own(songs):
    rec = route(songs, T.stub_settings(), cls="clean")
    assert rec["class_clash"] and rec["stored_cls"] == "crunch" and rec["levelling"] == "rule" == json.loads(
        (folder_of(songs) / "carrier.json").read_text())["levelling"]


def no_route(songs, given, code, **kw):
    """The declared failure: the given preset, unchanged, with its name. -> the record."""
    rec = route(songs, given, **kw)
    assert (rec["route"], rec["code"], rec["reason"]) == ("fallback", code, T.FALLBACKS[code])
    assert rec["settings"] == given and rec["level"] is None and rec["given_sha256"] == T.settings_sha(rec["settings"])
    assert T.record_problems("route", rec) == [] and rec["renders"] == sum(r.renders for r in songs.made)
    return rec


@pytest.mark.parametrize("code,over", [
    ("custom_ir", {T.MIC_KEYS["right"]: T.CUSTOM_IR}), ("transpose", {"parameters/transpose": "2"}),
    ("start_forms", {"ampParameters/sectionActive": "false"}), ("both_cabs_off", dict.fromkeys(T.CAB_ON.values(), "false"))])
def test_a_given_preset_the_search_cannot_start_from(songs, code, over):
    assert no_route(songs, T.stub_settings(**{**WET, **over}), code)["renders"] == 0


def test_no_start_form(songs, monkeypatch):
    from learn import tk_render as R

    monkeypatch.setattr(R, "choose_start", lambda s, f: (None, None, {"gate on": ["x"]}))
    assert no_route(songs, T.stub_settings(), "start_forms")["start_form_changes"] == {"gate on": ["x"]}


@pytest.mark.parametrize("named,code", [("rebuild", "rebuild"), ("assets", "rebuild"), ("carrier", "carrier"), ("average", "average")])
def test_a_carrier_that_failed(songs, monkeypatch, named, code):
    from learn import board_build as BB
    from learn import product_rebuild as PR

    if named in ("rebuild", "assets"):
        p = T.data_root(songs.data) / "auditions" / "product-2026-12-08" / SONG / "rebuild.json"
        p.write_text(json.dumps({**json.loads(p.read_text()), "fallback": named}))
    elif named == "carrier":
        monkeypatch.setattr(BB, "carrier_checks", lambda x, gin, **_: (None, {"why": "made up"}))
    else:
        monkeypatch.setattr(PR, "average_refusal", lambda path=None: "another average")
    assert no_route(songs, T.stub_settings(**WET), code, cls="clean")["renders"] == 0


def test_a_carrier_that_is_not_the_one_its_record_names_is_refused(songs, monkeypatch):
    np = need_audio()
    from learn import product_rebuild as PR

    real = TK.prepare_song

    def swapped(*a, **kw):
        folder = real(*a, **kw)
        x = np.load(folder / PR.FILES["carrier"])
        np.save(folder / PR.FILES["carrier"], 0.5 * x)
        return folder
    monkeypatch.setattr(TK, "prepare_song", swapped)
    with pytest.raises(SystemExit, match="the carrier is not the one"):
        route(songs, T.stub_settings())
    assert songs.made == [] and not (folder_of(songs) / "route.json").exists()


def test_the_controls_left_at_a_range_end_are_kept_from_before_the_trim(songs, monkeypatch):
    """The trim gives one back: `before` is the search's list, `after` the written preset's."""
    ends = [T.EQ_BANDS[0], VOLUME]
    real_search, real_trim = TK.search, TK.trim

    def search(*a, **kw):
        return {**real_search(*a, **kw), "at_limit": list(ends)}

    def trim(rec, *a, **kw):
        out = real_trim(rec, *a, **kw)
        return {**out, "settings": {**out["settings"], ends[0]: rec["start_settings"][ends[0]], ends[1]: "1"}}
    monkeypatch.setattr(TK, "search", search)
    monkeypatch.setattr(TK, "trim", trim)
    rec = route(songs, T.stub_settings())
    assert rec["route"] == "search" and rec["at_limit"]["before"] == ends and VOLUME in rec["at_limit"]["after"]
    assert ends[0] not in rec["at_limit"]["after"]


def test_the_stock_guitars_are_read_before_anything_renders(songs, monkeypatch):
    """U2-2: a missing list, or a recording soundfile cannot read (a RuntimeError), stops the song with nothing rendered."""
    from learn import board_tame_run as TR

    for error in (FileNotFoundError("plan.json"), RuntimeError("Error opening: unknown format"), KeyError("crunch")):
        def missing(cls, error=error):
            raise error
        with monkeypatch.context() as m:
            m.setattr(TR, "stock_dis", missing)
            with pytest.raises(SystemExit, match=f"crunch stock DIs do not read: {type(error).__name__}"):
                route(songs, T.stub_settings())
        assert songs.made == [] and not (folder_of(songs) / "search.json").exists()
        assert not (folder_of(songs) / "route.json").exists()
    assert route(songs, T.stub_settings())["route"] == "search"                  # put right, the song runs


def test_the_machine_is_checked_before_a_song_renders(songs, monkeypatch):
    from learn import product_parity as PP
    from learn import tk_render as R

    seen, given = [], T.stub_settings()
    monkeypatch.setattr(PP, "disk_guard", lambda: seen.append("disk"))
    monkeypatch.setattr(PP, "machine_check", lambda: seen.append("machine"))
    make, made = maker(loud)
    monkeypatch.setattr(R, "new_renderer", lambda: seen.append("open") or make())
    assert TK.song_route(SONG, given, "crunch", data=songs.data, **QUIET)["route"] == "search"
    assert seen[:3] == ["disk", "machine", "open"] and seen.count("machine") == 1 and made


def test_a_blank_reference(songs):
    stored_song(songs.data, "stub-07", blank=True)
    no_route(songs, T.stub_settings(), "reference", tag="stub-07")


def test_the_searchs_own_refusals(songs, monkeypatch):
    rec = no_route(songs, T.stub_settings(), "start_miss", off=lambda n: 1.0 if n == 0 else 1.5)
    assert (folder_of(songs) / "search-rerun.json").exists() and rec["trim"] is None
    monkeypatch.setattr(TK, "half_judge", lambda *a: lambda y, half: math.inf)
    no_route(songs, T.stub_settings(), "start_score", tag=OTHER)


def test_an_effect_in_the_answer(songs, monkeypatch):
    real = TK.search

    def wet(*a, **kw):
        rec = real(*a, **kw)
        rec["answer"]["settings"]["chorus/chorusActive"] = "true"
        return rec
    monkeypatch.setattr(TK, "search", wet)
    no_route(songs, T.stub_settings(), "time_effects")


@pytest.mark.parametrize("code", ["tame_replay", "tame_reference", "tame_level"])
def test_the_trims_fallbacks(songs, monkeypatch, code):
    real, seen = TK.trim, {}

    def spoiled(rec, *a, **kw):
        if code == "tame_replay":
            rec = {**rec, "budget": rec["budget"] + 1}
        if code == "tame_reference":
            rec = {**rec, "final_fresh": {**rec["final_fresh"], "value": 2 * rec["final_fresh"]["value"]}}
        if code == "tame_level":
            a = (*a[:2], [v + 60 for v in a[2]], *a[3:])                         # a level no output gain reaches
        seen.update(real(rec, *a, **kw))
        return seen
    monkeypatch.setattr(TK, "trim", spoiled)
    rec = no_route(songs, T.stub_settings(**WET), code)
    assert seen["fallback"] == code and rec["trim"] == seen["record"] and rec["at_limit"]["after"] == []


def test_every_declared_fallback_is_tested_here():
    text = pathlib.Path(__file__).read_text()
    assert all(text.count(f'"{code}"') >= 1 for code in T.FALLBACKS)
    used = set(re.findall(r'write\(given, "(\w+)"\)', SOURCE)) | set(re.findall(r'fallback="(\w+)"', SOURCE))
    assert used <= set(T.FALLBACKS) and set(TK.CARRIER_CODES.values()) <= set(T.FALLBACKS)


def test_a_carrier_off_the_stored_run_is_refused_not_a_fallback(songs):
    stored_song(songs.data, "stub-08", carrier=False)
    with pytest.raises(SystemExit, match="is not the stored"):
        route(songs, T.stub_settings(), tag="stub-08")
    assert not (folder_of(songs, "stub-08") / "route.json").exists()


def test_a_changed_copy_is_refused(songs):
    TK.prepare_song(SONG, "crunch", songs.data)
    (folder_of(songs) / "window.npz").write_bytes(b"x")
    with pytest.raises(SystemExit, match="stored run"):
        TK.prepare_song(SONG, "crunch", songs.data)


def test_the_real_judge_through_the_route(songs, monkeypatch):
    """The stored carrier, the blanked stem and the lag reach the real J0: a stub that darkens with the treble finds it."""
    np = need_audio()
    monkeypatch.setattr(TK, "half_judge", songs.judge)
    tag = "stub-07"
    stored_song(songs.data, tag, n=492000)                                       # both halves whole

    class Dark(T.StubRenderer):
        def render(self, di, select, x):
            return coloured(np.asarray(super().render(di, select, x), np.float64), 0.9 * (1 - unit_of(x, TREBLE)))
    seen = []
    given = T.stub_settings(**{TREBLE: "0"})
    rec = TK.song_route(tag, given, "crunch", data=songs.data, make=lambda: Dark(lambda x: 1.0), **{
        "log": seen.append, "config": {**CONFIG, "latency": MORGAN}})
    found = json.loads((folder_of(songs, tag) / "search.json").read_text())
    assert rec["route"] == "search" and found["final_fresh"]["value"] < 0.8 * found["step1"]["start"]["value"]
    lines = TK.read_halves(folder_of(songs, tag) / "halves.jsonl")
    assert all(x["value"] == (x["a"] + x["b"]) / 2 and x["a"] != x["b"] for x in lines) and rec["halves"]["used"] == ["A", "B"]
    assert float(rec["settings"][TREBLE]) > 0 and not any(str(found["final_fresh"]["value"])[:6] in m for m in seen)


# --- Phase B's form of the route ----------------------------------------------------------------------------------------------------------

LEFT, RIGHT = T.CAB_ON["left"], T.CAB_ON["right"]
NEW_FIELDS = {"untrimmed", "halves", "kept", "both_off", "beside"}


def one_cab(x):
    """Right alone sounds best, both cabs next, left alone (the start) worst; no cab is silent."""
    s = T.to_s(x)
    left, right = T.is_on(s, LEFT), T.is_on(s, RIGHT)
    return loud(x) * (0.0 if not (left or right) else 0.8 if not left else 0.55 if right else 0.35)


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_the_trim_never_renders_or_returns_both_cabs_off(songs, monkeypatch, mode):
    """The start has the left cab alone, the answer the right alone: putting one switch back alone asks for neither."""
    monkeypatch.setattr(T, "BUDGETS", {"step1": 60, "rooms": 16, "mics_eq": 10})
    given = T.stub_settings(**{LEFT: "true", RIGHT: "false", T.MIC_KEYS["left"]: "3", T.MIC_KEYS["right"]: "3"})
    guards, real = [], TK.never_both_off
    monkeypatch.setattr(TK, "never_both_off", lambda make: guards.append(real(make)) or guards[-1])
    rec = route(songs, given, gain=one_cab, config={**CONFIG, "mode": mode})
    answer = rec["untrimmed"]
    assert (answer[LEFT], answer[RIGHT]) == ("false", "true") and rec["route"] == "search"
    assert rec["both_off"] == len(guards[0].both_off) >= 1 and guards[0].turned_away == rec["both_off"] * (1 + (mode == "fresh"))
    assert not T.both_cabs_off(rec["settings"])
    assert not any(T.both_cabs_off(T.to_s(x)) for r in songs.made for x in r.calls)
    assert rec["renders"] == sum(r.renders for r in songs.made)                  # what the guard answered is no render


@pytest.mark.parametrize("mode,calls", [("reuse", 1), ("fresh", 2)])
def test_the_guard_answers_silence_without_the_plugin(mode, calls):
    np = need_audio()
    make, made = maker(loud)
    guard = TK.never_both_off(T.silence_stops(make, lambda m: None))
    assert T.silence_stops(guard) is guard                                       # search does not wrap it again
    x32, good = noise(), T.to_x(T.stub_settings())
    off = T.to_x(T.stub_settings(**dict.fromkeys(T.CAB_ON.values(), "false")))
    session = T.Session(guard, x32, good, mode)
    for x in (off, good, off):                                                   # in fresh mode the very first is one, too
        assert bool(np.any(session.render(x))) == (x is good)
    session.close()
    assert guard.turned_away == 2 * calls and len(guard.both_off) == 1 and all(r.closed for r in made)
    assert session.renders - guard.turned_away == sum(r.renders for r in made)
    assert T.stub_judge()(np.zeros(100))[0] == math.inf


def test_a_start_a_final_or_a_level_check_with_both_cabs_off_is_a_fault(songs, monkeypatch):
    from learn import tk_render as R

    dead = dict.fromkeys(T.CAB_ON.values(), "false")
    given, real_start, real_search, real_trim, real_stage = T.stub_settings(), R.choose_start, TK.search, TK.trim, TK._dry_stages

    def stages(*a):
        two = real_stage(*a)
        return {**two, "xb": T.to_x({**T.to_s(two["xb"]), **dead}), "seen": {**two["seen"]}}

    def answer(*a, **kw):
        rec = real_search(*a, **kw)
        return {**rec, "answer": {"settings": {**rec["answer"]["settings"], **dead}}}

    def start(s, f):
        form, x, changes = real_start(s, f)
        return form, T.to_x({**T.to_s(x), **dead}), changes
    cases = {"the start": (R, "choose_start", start), "the final": (TK, "search", answer), "the untrimmed render": (TK, "_dry_stages", stages),
             "the level check": (TK, "trim", lambda *a, **kw: (lambda out: {**out, "settings": {**out["settings"], **dead}})(real_trim(*a, **kw)))}
    for i, (what, (where, name, fake)) in enumerate(cases.items()):
        tag = f"stub-0{i + 6}"
        stored_song(songs.data, tag)
        with monkeypatch.context() as m:
            m.setattr(where, name, fake)
            with pytest.raises(RuntimeError, match=f"{what} has both cabs off"):
                route(songs, given, tag=tag)
        assert not any(T.both_cabs_off(T.to_s(x)) for r in songs.made for x in r.calls)
        assert not (folder_of(songs, tag) / "route.json").exists()


def test_the_window_is_judged_on_both_halves(monkeypatch, tmp_path):
    np = need_audio()
    n, path = 492000, tmp_path / "halves.jsonl"
    di = guitar(3, n / 48000).astype(np.float32)
    ref, y = coloured(di, 0.3), coloured(di, 0.7)
    half = TK.half_judge(di, ref, 0, MORGAN)
    judge = TK.window_judge(di, ref, 0, MORGAN, path)
    assert (judge.used, judge.blank) == (["A", "B"], [])
    a, b = half(y, "A"), half(y, "B")
    value, peak, sha = judge(y)
    assert value == (a + b) / 2 and a != b and (peak, sha) == TK.j0_judge(di, ref, 0, "A", MORGAN)(y)[1:]
    judge.part = "trim"
    bad = y.copy()
    bad[100000] = np.nan
    assert judge(bad)[:2] == (math.inf, None) and judge(np.zeros(n))[0] == math.inf
    lines = TK.read_halves(path)
    assert [x["part"] for x in lines] == ["search", "trim", "trim"] and lines[0] == {
        "part": "search", "value": value, "a": a, "b": b, "render_sha256": sha}
    assert (lines[2]["a"], lines[2]["b"]) == (math.inf, math.inf)                # unusable is a score; left out is null
    for lo, hi, used in ((0, 264000, "B"), (264000, n, "A"), (0, n, "")):        # 5.5 s: the halves' border
        blank = ref.copy()
        blank[lo:hi] = 0.0
        one = TK.window_judge(di, blank, 0, MORGAN, path)
        assert one.used == list(used) and sorted(one.used + one.blank) == ["A", "B"]
        assert one(y)[0] == (half(y, used) if used else math.inf)
        line = TK.read_halves(path)[-1]
        assert [line[h] is None for h in "ab"] == [h not in one.used for h in "AB"]


def test_a_line_cut_off_spoils_only_itself(tmp_path):
    path = tmp_path / "halves.jsonl"
    TK._add_line(path, {"value": 1.0})
    path.write_text(path.read_text() + '{"value": 2')
    TK._add_line(path, {"value": 3.0})
    assert [x["value"] for x in TK.read_halves(path)] == [1.0, 3.0] and TK.read_halves(tmp_path / "none") == []


def test_a2s_folder_keeps_a2s_form_and_half_a_gives_the_same_route(songs, monkeypatch):
    """With the judge set to half A, Phase B's route is A2's, field for field."""
    given, where, window = T.stub_settings(**WET), T.path_of("check_song", songs.data, tag=SONG), TK.window_judge

    def half_a(x32, ref, lag, latency, path=None):
        judge = window(x32, ref, lag, latency)
        judge.used, judge.blank = ["A"], ["B"]
        return judge
    monkeypatch.setattr(TK, "j0_judge", lambda x32, ref, lag, half, latency: half_a(x32, ref, lag, latency))
    songs.phase("A2")
    old = route(songs, given, folder=where)
    assert not NEW_FIELDS & set(old) and not list(where.glob("kept-*")) and not (where / "halves.jsonl").exists()
    songs.phase("B")
    monkeypatch.setattr(TK, "window_judge", half_a)
    new = route(songs, given)
    clock = {"seconds", "time"}
    assert set(new) - set(old) == NEW_FIELDS
    old["search"].pop("path"), new["search"].pop("path")                         # the folder's own
    assert new.pop("renders") == old.pop("renders") + 1                          # START_AGAIN_RULE's
    assert new["search"].pop("start_again", None) is None is old["search"].get("start_again")
    assert {k: v for k, v in new.items() if k not in NEW_FIELDS | clock} == {k: v for k, v in old.items() if k not in clock}


def test_a_song_keeps_its_three_renders_and_what_the_search_did(songs):
    np = need_audio()
    given = T.stub_settings(**WET)
    rec, folder = route(songs, given), folder_of(songs)
    found, first = (json.loads((folder / f"{n}.json").read_text()) for n in ("search", "start"))
    assert set(rec["kept"]) == set(T.SONG_KEPT) and rec["untrimmed"] == found["answer"]["settings"] and rec["both_off"] == 0
    assert rec["kept"]["start"] == first["render_sha256"] and rec["kept"]["untrimmed"] == found["final_fresh"]["render_sha256"]
    assert rec["kept"]["trimmed"] == rec["trim"]["passes"][-1]["final_fresh"]["render_sha256"]
    x32 = np.load(folder / "carrier.npy")
    for name, s in (("start", found["start_settings"]), ("untrimmed", rec["untrimmed"])):
        y = np.load(folder / f"kept-{name}.npy")
        assert y.dtype == np.float64 and np.array_equal(y, np.asarray(x32, np.float64) * loud(T.to_x(s)))
    assert all(TK.kept_sha(folder / f"kept-{k}.npy") == sha for k, sha in rec["kept"].items())
    lines = TK.read_halves(folder / "halves.jsonl")
    one, two = TK.trial_lines(found, lines)
    assert [x["value"] for x in one] == found["step1"]["curve"] and len(two) == len(found["step2"]["trace"])
    assert {x["part"] for x in lines} == {"search", "trim"}
    assert rec["beside"]["half_a_pick"] == {"step1": found["step1"]["best_index"], "step2": rec["beside"]["half_a_pick"]["step2"], "same": True}


def test_a_lost_render_is_made_again_held_to_its_score_and_counted(songs, monkeypatch):
    given = T.stub_settings()
    real = TK.stock_lufs

    def stop(*a):
        raise KeyboardInterrupt
    monkeypatch.setattr(TK, "stock_lufs", stop)
    with pytest.raises(KeyboardInterrupt):
        route(songs, given)
    monkeypatch.setattr(TK, "stock_lufs", real)
    folder = folder_of(songs)
    before = json.loads((folder / "search.json").read_text())["renders"]
    (folder / "kept-start.npy").unlink()
    np = need_audio()
    np.save(folder / "kept-untrimmed.npy", np.ones(N_STEM + 1000000))            # another render under its name
    with pytest.raises(RuntimeError, match="did not render back"):
        route(songs, given, gain=lambda x: 0.5 * loud(x))
    rec = route(songs, given)
    assert rec["route"] == "search" and rec["renders"] == before + sum(r.renders for r in songs.made)
    assert set(rec["kept"]) == set(T.SONG_KEPT)
    assert all(TK.kept_sha(folder / f"kept-{k}.npy") == sha for k, sha in rec["kept"].items())
    assert T.tkp_code(TK.pre_doc(SONG, "first", songs.data)) == "TKP-ok"         # the kept lines do not hide the search's


def test_when_the_search_answer_stands_its_own_render_is_kept(songs, monkeypatch):
    real = TK.trim

    def kept_answer(rec, *a, **kw):
        out = real(rec, *a, **kw)
        out["record"]["kept"] = "search_answer"
        return {**out, "settings": rec["answer"]["settings"]}
    monkeypatch.setattr(TK, "trim", kept_answer)
    np = need_audio()
    monkeypatch.setattr(T, "BUDGETS", {"step1": 60, "rooms": 6, "mics_eq": 10})
    rec = route(songs, T.stub_settings(), gain=faint)
    assert rec["trim"]["passes"][-1]["trim"]["steps"]                            # the trimmed render is another one
    y = np.load(folder_of(songs) / "kept-trimmed.npy")
    assert np.array_equal(y, np.asarray(np.load(folder_of(songs) / "carrier.npy"), np.float64) * faint(T.to_x(rec["untrimmed"])))
    assert rec["renders"] == sum(r.renders for r in songs.made)


def test_the_beside_line_reads_the_stored_search(monkeypatch, tmp_path):
    T.install_stubs(monkeypatch, "tk_render")
    x32, (make, made), start = noise(), maker(loud), start_of(**{RIGHT: "false"})
    rec = run(tmp_path, make, start, judge=by_level(x32, 0.8), x=x32, budget=120)
    trials, trace = rec["step1"]["trials"], rec["step2"]["trace"]
    values = [t["value"] for t in trials]
    lines = [{"part": "search", "value": v, "a": v, "b": v, "render_sha256": "0"} for v in values + [t["value"] for t in trace]]
    lines.append({"part": "search", "value": rec["final_fresh"]["value"], "a": 1.0, "b": 1.0, "render_sha256": rec["final_fresh"]["render_sha256"]})
    earlier = [{"part": "search", "value": 9.0, "a": 9.0, "b": 9.0, "render_sha256": "1"}]
    got = TK.song_beside(rec, earlier + lines, FACTORY)
    assert got["half_a_pick"]["step1"] == rec["step1"]["best_index"] and got["half_a_pick"]["same"] is True
    lines[3]["a"] = 1e-6                                                         # half A alone would have stopped there
    assert TK.song_beside(rec, lines)["half_a_pick"] == {**got["half_a_pick"], "step1": 3, "same": False}
    for spoiled in (lines[:-1], [{**x, "a": None} for x in lines], [{**x, "value": 5.0} if i == 7 else x for i, x in enumerate(lines)], []):
        assert TK.song_beside(rec, spoiled)["half_a_pick"] is None
    best, whole = [min(values[:i]) for i in range(1, len(values) + 1)], math.log(values[0] / min(values))
    assert got["gain_share"] == {str(c): pytest.approx(math.log(values[0] / best[min(c, len(best)) - 1]) / whole) for c in T.GAIN_TRIALS}
    assert got["gain_share"]["200"] == 1.0 and TK.song_beside(rec, [])["switches"] is None
    at, tried, kept = 0, 0, 0                                                    # one switch of step 1 counted by hand
    key = T.DRIVES[0]
    assert T.SPEC[key][0] == "switch"
    for i, t in enumerate(trials):
        moved = t["t"][key] != trials[at]["t"][key]
        tried += moved
        if values[i] < min(values[:i] or [math.inf]):
            kept, at = kept + moved, i
    assert got["switches"][key] == {"tried": tried, "kept": kept} and tried > 0
    rooms = [k for k in T.rooms_keys({**rec["start_settings"], RIGHT: "false"}) if T.SPEC[k][0] == "switch"]
    assert rooms and rec["step2"]["start_kind"] == "canonical" and any(got["switches"][k]["tried"] for k in rooms if k in got["switches"])
    assert set(got["switches"]) >= {key, T.COMP[0]} and all(n["kept"] <= n["tried"] for n in got["switches"].values())


def test_the_trial_a_least_gain_would_have_halved_the_step_at(monkeypatch, tmp_path):
    """A plugin where only one control matters, and soon hardly: a later sweep gains less than the tolerance, though something."""
    T.install_stubs(monkeypatch, "tk_render")
    x32, (make, made) = noise(), maker(lambda x: 0.4 + 0.2 * unit_of(x, VOLUME) + 0.0002 * smooth(x))
    rec = run(tmp_path, make, start_of(), judge=by_level(x32, 0.9), x=x32, budget=200)
    got = TK.song_beside(rec, [], FACTORY)["least_gain_trial"]
    from learn import knob_ceiling as K

    shuffled, counts, search = [], [], K.coord_search

    class Counted(K.random.Random):                                              # a sweep shuffles its dims once
        def shuffle(self, x):
            shuffled.append(len(x))
            return super().shuffle(x)

    def counted(*a, **kw):
        out = search(*a, **kw)
        counts.append(len(shuffled))
        return out
    with monkeypatch.context() as m:
        m.setattr(K.random, "Random", Counted)
        m.setattr(K, "coord_search", counted)
        sweeps = TK.replay(rec, FACTORY)["step1"]["sweeps"]
    assert len(sweeps) == counts[0] > 1
    curve = [min(rec["step1"]["curve"][:i + 1]) for i in range(200)]
    small = [hi for lo, hi in zip(sweeps, sweeps[1:]) if math.log(curve[lo - 1] / curve[hi - 1]) < T.SEARCH_TOL]
    assert sweeps[0] == 1 and sweeps == sorted(sweeps) and got is not None and got <= small[0] and got in sweeps


def test_a_stop_is_recorded_and_its_folder_never_runs_again(songs):
    given = T.stub_settings()

    def silent(n):
        return 0.0 if n == 9 else 1.0

    def crash(n):
        if n == 9:
            raise RuntimeError("the plugin died")
        return 1.0

    def checked(off, tag=SONG, **kw):
        make, songs.made = maker(loud, off)
        return TK.checked_route(tag, given, "crunch", data=songs.data, make=make, **{**QUIET, **kw})
    for tag, off, why in ((SONG, silent, "SilentTrial: SILENT RENDER"), (OTHER, crash, "RuntimeError: the plugin died")):
        assert checked(off, tag) is None
        fault = json.loads((folder_of(songs, tag) / "fault.json").read_text())
        assert fault["why"].startswith(why) and fault["tag"] == tag and not (folder_of(songs, tag) / "route.json").exists()
        assert checked(lambda n: 1.0, tag) is None and songs.made == []          # not tried again
        with pytest.raises(SystemExit, match="never runs again"):
            route(songs, given, tag=tag)
        assert songs.made == []
    with pytest.raises(SystemExit):                                              # a refusal is no stop
        TK.checked_route("stub-09", given, "neither", data=songs.data, **QUIET)
    assert not (folder_of(songs, "stub-09") / "fault.json").exists()


def test_a_stopped_song_runs_once_more_after_its_cause_and_a_second_stop_ends_it(songs):
    """STOPPED_RULE, through the real guard."""
    given, die = T.stub_settings(), lambda n: 0.0 if n == 9 else 1.0

    def checked(tag, off=lambda n: 1.0, pass2=False):
        make, songs.made = maker(loud, off)
        return TK.checked_route(tag, given, "crunch", data=songs.data, make=make, pass2=pass2, **QUIET)
    third = "stub-06"
    stored_song(songs.data, third)
    for tag in (OTHER, third):
        assert T.run_state(tag, songs.data) == "open"
        with pytest.raises(SystemExit, match="did not stop"):
            checked(tag, pass2=True)
        assert checked(tag, die) is None and T.run_state(tag, songs.data) == "stopped"
        with pytest.raises(SystemExit, match="the cause of its stop is not recorded"):
            checked(tag, pass2=True)
        cause = T.path_of("cause", songs.data, tag=tag)
        cause.write_text(json.dumps(T.cause_doc(tag, songs.data, "made up")))
    good = checked(OTHER, pass2=True)
    assert good["route"] == "search" and T.run_state(OTHER, songs.data) == "done"
    assert T.counted_folder(OTHER, songs.data) == T.path_of("song_pass2", songs.data, tag=OTHER)
    assert checked(OTHER, pass2=True) == json.loads(json.dumps(good)) and songs.made == []    # a run that resumes reads it
    assert checked(third, die, pass2=True) is None and T.run_state(third, songs.data) == "no_card"
    assert not (T.counted_folder(third, songs.data) / "route.json").exists()
    assert checked(third, pass2=True) is None and songs.made == []
    with pytest.raises(SystemExit, match="stopped twice"):
        T.require_song(third, T.path_of("song_pass2", songs.data, tag=third), songs.data)


def test_the_pre_record_is_read_from_the_folder_alone(songs, monkeypatch):
    given, folder = T.stub_settings(**WET), folder_of(songs)
    with pytest.raises(SystemExit, match="has not come to an end"):
        TK.pre_doc(SONG, "first", songs.data)
    rec = route(songs, given)
    found = json.loads((folder / "search.json").read_text())

    def pre(**kw):
        doc = TK.pre_doc(SONG, "first", songs.data, **kw)
        assert T.record_problems("pre", doc) == [] and json.loads(json.dumps(doc)) == doc
        return doc
    doc, trials = pre(), len(found["step1"]["trials"]) + len(found["step2"]["trace"])
    assert T.tkp_code(doc) == "TKP-ok" and doc["halves"] == {"trials": trials, "both": trials, "blank": []}
    assert doc["kept"] == list(T.SONG_KEPT) and doc["renders"] == rec["renders"] and doc["final_ln"] == 0.0 and doc["pass"] == 1
    kept, lines, stored = folder / "kept-trimmed.npy", folder / "halves.jsonl", folder / "route.json"
    good = {p: p.read_bytes() for p in (kept, lines, stored)}

    def spoiled(path, data):
        path.write_bytes(data)
        out = pre()
        path.write_bytes(good[path])
        return out
    np = need_audio()
    np.save(kept, np.ones(N_STEM + 10))
    other = kept.read_bytes()
    assert spoiled(kept, other)["kept"] == ["start", "untrimmed"]
    assert spoiled(lines, good[lines] + b"\n")["halves"]["both"] == 0            # not the lines the route closed with
    route_doc = json.loads(good[stored])
    assert T.tkp_code(spoiled(stored, json.dumps({**route_doc, "route": "fallback", "code": "tame_level"}).encode())) == "TKP-hold"
    with pytest.raises(SystemExit, match="another song's"):
        spoiled(stored, json.dumps({**route_doc, "tag": OTHER}).encode())
    stored.write_bytes(good[stored])
    assert T.tkp_code(pre()) == "TKP-ok"
    final = found["final_fresh"]["value"]
    (folder / "search.json").write_text(json.dumps({**found, "final_fresh": {**found["final_fresh"], "value": 1.02 * final}}))
    assert pre()["final_ln"] == pytest.approx(math.log(1.02)) and T.tkp_code(pre()) == "TKP-open"


@pytest.mark.parametrize("half,code", [(None, "TKP-ok"), ("B", "TKP-open")])
def test_a_trial_too_quiet_to_score_holds_both_scores_and_a_blank_half_does_not(songs, monkeypatch, half, code):
    """N1: a pedal at level 0 plays 120 dB down and reads infinite on both halves; that is a score."""
    def pedal(x32, ref, lag, latency):
        level = level_halves(x32, ref, lag, latency)
        quiet = 0.05 * float(abs(x32).max())
        return lambda y, h: math.inf if float(abs(y).max()) < quiet else level(y, h)
    monkeypatch.setattr(TK, "half_judge", pedal)
    if half:
        monkeypatch.setattr(TK, "sounding_halves", lambda ref: ["A"])
    rec = route(songs, T.stub_settings(), gain=lambda x: loud(x) * (1e-6 if T.is_on(T.to_s(x), T.DRIVES[0]) else 1.0))
    lines = TK.read_halves(folder_of(songs) / "halves.jsonl")
    assert rec["route"] == "search" and any(x["a"] == math.inf for x in lines) and rec["halves"]["blank"] == ([half] if half else [])
    doc = TK.pre_doc(SONG, "first", songs.data)
    assert T.tkp_code(doc) == code and doc["halves"]["both"] == (0 if half else doc["halves"]["trials"])


def test_a_check_songs_stop_and_its_second_pass_are_read(songs, monkeypatch):
    """The first song stops, its one more pass comes through; and a fallback is a hold."""
    given = T.stub_settings()
    make, _ = maker(loud, lambda n: 0.0 if n == 9 else 1.0)
    assert TK.checked_route(SONG, given, "crunch", data=songs.data, make=make, **QUIET) is None
    doc = TK.pre_doc(SONG, "first", songs.data)
    assert T.record_problems("pre", doc) == [] and T.tkp_code(doc) == "TKP-fault" and doc["fault"].startswith("SilentTrial")
    T.path_of("pre", songs.data, tag=SONG).write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match="does not hold TKP-ok"):                # the others wait for its second pass
        TK.checked_route(OTHER, given, "crunch", data=songs.data, make=make, **QUIET)
    make, _ = maker(loud)
    assert TK.checked_route(SONG, given, "crunch", data=songs.data, make=make, pass2=True, **QUIET)["route"] == "search"
    again = TK.pre_doc(SONG, "first", songs.data, True)
    assert T.tkp_code(again) == "TKP-ok" and again["pass"] == 2 and again["check"] == "first"
    T.path_of("pre_pass2", songs.data, tag=SONG).write_text(json.dumps(again))
    assert TK.checked_route(OTHER, given, "crunch", data=songs.data, make=make, **QUIET)["route"] == "search"


def test_a_fallback_keeps_no_audio_it_does_not_have(songs):
    rec = no_route(songs, T.stub_settings(), "start_miss", off=lambda n: 1.0 if n == 0 else 1.5)
    assert set(rec["kept"]) == {"start"} and rec["untrimmed"] is None is rec["beside"]
    doc = TK.pre_doc(SONG, "first", songs.data)
    assert T.tkp_code(doc) == "TKP-fault" and doc["final_ln"] is None
    rec = no_route(songs, T.stub_settings(**{"parameters/transpose": "2"}), "transpose", tag=OTHER)
    assert rec["kept"] == {} and rec["halves"] == {"used": ["A", "B"], "blank": [], "sha256": None}


# --- what may run ---------------------------------------------------------------------------------------------------------------------------

def test_only_a2s_song_runs_before_the_users_yes(songs):
    given, where = T.stub_settings(), T.path_of("check_song", songs.data, tag=SONG)
    songs.phase("A2")
    for tag, folder in ((SONG, None), (SONG, folder_of(songs)), (OTHER, None), (OTHER, T.path_of("check_song", songs.data, tag=OTHER)),
                        (OTHER, where), (SONG, songs.data / "elsewhere")):
        with pytest.raises(SystemExit):
            route(songs, given, tag=tag, folder=folder)
        assert not songs.made and not T.path_of("song", songs.data, tag=tag).exists()
    with pytest.raises(SystemExit):
        TK.main(["song", OTHER, "--data-dir", str(songs.data)])
    assert not where.exists() and not T.path_of("check_song", songs.data, tag=OTHER).exists()
    assert route(songs, given, folder=where)["route"] == "search" and not folder_of(songs).exists()
    songs.phase("B")                                                             # the yes: each song in its own folder
    assert route(songs, {**given, VOLUME: "0.4"})["given_sha256"] != json.loads((where / "route.json").read_text())["given_sha256"]


def test_the_command_takes_the_song_from_brd_tk_nows_entry(songs, monkeypatch, capsys):
    import sys
    import types

    import learn

    now, got = types.ModuleType("learn.board_tk_now"), []
    now.load_entry = lambda data=None, entry=None: {SONG: {"settings": T.stub_settings(), "cls": "crunch"}}
    monkeypatch.setitem(sys.modules, "learn.board_tk_now", now)
    monkeypatch.setattr(learn, "board_tk_now", now, raising=False)
    monkeypatch.setattr(TK, "checked_route", lambda tag, given, cls, **kw: got.append((tag, cls, kw["data"], kw["pass2"])) or {})
    TK.main(["song", SONG, "--data-dir", str(songs.data)])
    assert got == [(SONG, "crunch", str(songs.data), False)]
    with pytest.raises(SystemExit, match="one more pass follows"):               # its check is TKP-ok
        TK.main(["song", SONG, "--pass2", "--data-dir", str(songs.data)])
    monkeypatch.setattr(TK, "checked_route", lambda *a, **kw: None)
    with pytest.raises(SystemExit, match="its route stopped"):
        TK.main(["song", SONG, "--data-dir", str(songs.data)])
    with pytest.raises(SystemExit, match="holds no preset"):
        TK.main(["song", OTHER, "--data-dir", str(songs.data)])


def test_the_machine_is_checked_only_for_the_real_plugin(monkeypatch):
    from learn import product_parity as PP

    seen = []
    monkeypatch.setattr(PP, "disk_guard", lambda: seen.append("disk"))
    monkeypatch.setattr(PP, "machine_check", lambda: seen.append("machine"))
    TK.before_renders(lambda: None)
    assert seen == []
    TK.before_renders(None)
    assert seen == ["disk", "machine"]


# --- Phase A2 ----------------------------------------------------------------------------------------------------------------------------------

CLEAN, CRUNCH = "stub/clean00#x1", "stub/crunch00#x1"
THIRD = {"unit": "stub/clean01#x1", "cls": "clean", "channel": "rhythm"}         # the draw's next, whatever its class
WORKS, MORE = {CLEAN: -0.2, CRUNCH: -0.2}, {CLEAN: -0.2, CRUNCH: 0.15}


def a1_record(songs, name="a1", **over):
    """What A2 reads of A1's stored record. -> its path."""
    path = T.path_of(name, songs.data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"hold_a2": False, "before_a2": [], **over}))
    return path


def a2(songs, ds=WORKS, gain=loud, stop=None, **kw):
    """Runs the check with fits that answer `ds`; stop: interrupted before that fit (0 is the first).
    -> (its record, the units fitted)."""
    songs.phase("A2", ds=ds)
    if T.last_record("a1", songs.data) is None:
        a1_record(songs)
    from learn import tk_fit

    real, asked = tk_fit.fit_one, []

    def fit_one(row, **kws):
        if len(asked) == stop:
            raise KeyboardInterrupt
        asked.append(row["unit"])
        T.path_of("fit_run", songs.data, **row).mkdir(parents=True, exist_ok=True)
        return real(row, **kws)
    tk_fit.fit_one = fit_one
    make, songs.made = maker(gain)
    return TK.check(data=songs.data, make=make, **{**QUIET, **kw}), asked


def stored(songs, name):
    return json.loads(T.path_of(name, songs.data).read_text())


def test_a2_reads_its_cell_from_the_stored_records(songs):
    rec, asked = a2(songs)
    assert rec == stored(songs, "a2") and T.record_problems("a2", rec) == [] and T.a2_code(rec) == "TKS-works"
    assert asked == [CLEAN, CRUNCH] and [u["d"] for u in rec["units"]] == [pytest.approx(-0.2)] * 2
    route_ = json.loads((T.path_of("check_song", songs.data, tag=SONG) / "route.json").read_text())
    assert rec["song"]["tag"] == SONG and rec["song"]["route"] == route_["route"] == "search" and rec["song"]["wah"] is False
    assert rec["renders"] == 2 * T.fit_renders() + route_["renders"] and rec["at_limit"][CLEAN]["after"] is None
    assert rec["at_limit"][SONG] == {k: len(v) for k, v in route_["at_limit"].items()} and rec["seconds"] > 0
    given = T.dry(T.stub_settings())[0]                                          # its class's factory start, dry, on Rhythm
    assert route_["given_sha256"] == T.settings_sha(given) and not folder_of(songs).exists()
    assert TK.a2_doc(stored(songs, "draw")["a2"], SONG, songs.data) == rec       # nothing but the files
    with pytest.raises(SystemExit, match="written once"):
        a2(songs)
    for kw in ({"rerun": True}, {"reread": True}, {"rerun": True, "reread": True}):
        with pytest.raises(SystemExit):
            a2(songs, **kw)


@pytest.mark.parametrize("ds,code", [(MORE, "TKS-more"), ({CLEAN: 0.0, CRUNCH: 0.0}, "TKS-flat"), ({CLEAN: 0.2, CRUNCH: -0.02}, "TKS-open"),
                                     ({CLEAN: 0.06, CRUNCH: -0.2}, "TKS-works"), ({CLEAN: -0.2, CRUNCH: 0.06}, "TKS-works")])
def test_a2s_other_cells(songs, ds, code):
    assert T.a2_code(a2(songs, ds)[0]) == code == TK.a2_codes(songs.data)["a2"]


def test_a2_prints_the_mean_and_each_units_class_beside_its_cell(songs):
    lines = []
    rec, _ = a2(songs, {CLEAN: 0.06, CRUNCH: -0.2}, log=lines.append)
    assert rec["mean"] == pytest.approx(-0.07) and rec["hold_b"] is None
    assert lines[-5:-2] == ["mean d over 2 units: -0.070", f"beside, clean {CLEAN}: d +0.060", f"beside, crunch {CRUNCH}: d -0.200"]
    assert lines[-2] == rec["mixed"] == stored(songs, "a2")["mixed"] and "1 of 2 units gained" in rec["mixed"]      # R1
    assert lines[-1] == f'for the ledger\'s {T.KEY_CHECK}: {{"tks": "TKS-works", "hold_b": null}}'


def test_a_gain_of_every_unit_is_not_mixed(songs):
    assert a2(songs)[0]["mixed"] is None


@pytest.mark.parametrize("code", ["tame_replay", "start_miss"])
def test_a_song_that_fell_back_keeps_the_cell_and_holds_phase_b(songs, monkeypatch, code):
    """U2-1: the units' gain stands, and nobody is told to go on: in Phase B every song would come back as given."""
    lines = []
    if code == "tame_replay":
        from learn import board_tame as BT

        def broken(rec, factory, strict=True):
            raise BT.ReplayMismatch("made up")
        monkeypatch.setattr(TK, "replay", broken)
        rec, _ = a2(songs, log=lines.append)
    else:
        monkeypatch.setattr(TK, "search", lambda p, *a, **kw: {"refused": {"start": {}}, "renders": 6, "path": "x", "fallback": None})
        rec, _ = a2(songs, log=lines.append)
    assert T.a2_code(rec) == "TKS-works" and rec["faults"] == [] and (rec["song"]["route"], rec["song"]["code"]) == ("fallback", code)
    assert "do not ask for Phase B" in rec["hold_b"] and code in rec["hold_b"] and T.FALLBACKS[code] in rec["hold_b"]
    assert lines[-2] == rec["hold_b"] and json.loads(lines[-1].split(": ", 1)[1]) == {"tks": "TKS-works", "hold_b": rec["hold_b"]}
    assert stored(songs, "a2")["hold_b"] == rec["hold_b"]


@pytest.fixture
def held(songs, monkeypatch):
    """A2 with a song that fell back because of a made-up fault in the route, `fault["on"]`. -> (songs, its record, fault, entry)."""
    from learn import board_tame as BT

    real, fault, entry = TK.replay, {"on": True}, {}

    def replay(*a, **kw):
        if fault["on"]:
            raise BT.ReplayMismatch("made up")
        return real(*a, **kw)
    monkeypatch.setattr(TK, "replay", replay)
    rec, _ = a2(songs)
    assert rec["hold_b"]
    entry.update(T.board_entry())
    return songs, rec, fault, entry


def again(held, monkeypatch, fix=True, gain=loud, log=lambda m: None):
    songs, _, _, entry = held
    monkeypatch.setattr(T, "board_entry", lambda: {**entry, **({T.KEY_HOLD_B: {"cause": "made up", "fix": "made up"}} if fix else {})})
    make, songs.made = maker(gain)
    return TK.check(data=songs.data, make=make, log=log, song_again=True)


def test_the_song_runs_once_more_alone_after_a_recorded_fix_and_both_runs_are_kept(held, monkeypatch):
    songs, rec, fault, entry = held
    first, second = (T.path_of(n, songs.data, tag=SONG) for n in ("check_song", "check_song_again"))
    before = {p: p.read_bytes() for p in T.root(songs.data).rglob("*") if p.is_file()}
    with pytest.raises(SystemExit, match=T.KEY_HOLD_B):                          # not before the cause and the fix are on main
        again(held, monkeypatch, fix=False)
    assert songs.made == [] and not second.exists()
    fault["on"], lines = False, []
    doc = again(held, monkeypatch, log=lines.append)
    assert doc == stored(songs, "song_again") and doc["song"]["route"] == "search" and doc["hold_b"] is None and doc["fault"] is None
    assert doc["first"] == rec["song"] and doc["a2"]["record"] == "a2.json" and doc["renders"] == sum(r.renders for r in songs.made)
    assert {p: p.read_bytes() for p in before} == before                         # A2's records, the fits and the first run: untouched
    one, two = (json.loads((f / "route.json").read_text()) for f in (first, second))
    assert (one["route"], two["route"]) == ("fallback", "search") and one["given_sha256"] == two["given_sha256"]
    assert T.last_record("a2", songs.data) == T.path_of("a2", songs.data) and TK.a2_codes(songs.data) == {"a2": "TKS-works"}
    seal = json.loads(lines[-1].split(": ", 1)[1])
    assert T.KEY_SONG_AGAIN in lines[-1] and set(seal) == set(T.SEAL_FIELDS[T.KEY_SONG_AGAIN]) and seal["hold_b"] is None
    whole = {**T.stub_entry("B"), T.KEY_HOLD_B: {"cause": "x", "fix": "x"}, T.KEY_SONG_AGAIN: seal}
    whole[T.KEY_CHECK] = {**whole[T.KEY_CHECK], "hold_b": rec["hold_b"]}
    assert T.phase_refusal("B", whole) is None                                   # the printed line, sealed, is what opens B
    n = len(songs.made)
    with pytest.raises(SystemExit, match="never a third"):
        again(held, monkeypatch)
    assert n and songs.made == []


def test_a_second_hold_or_a_fault_of_the_second_run_is_written_and_holds(held, monkeypatch):
    songs, rec, fault, entry = held
    doc = again(held, monkeypatch)                                               # the fix did not help
    assert doc["song"]["route"] == "fallback" and "tame_replay" in doc["hold_b"] and doc["fault"] is None
    T.path_of("song_again", songs.data).unlink()
    import shutil

    shutil.rmtree(T.path_of("check_song_again", songs.data, tag=SONG))
    lines = []
    whole = {**T.stub_entry("B"), T.KEY_HOLD_B: {"cause": "x", "fix": "x"}}
    whole[T.KEY_CHECK] = {**whole[T.KEY_CHECK], "hold_b": rec["hold_b"]}
    doc = again(held, monkeypatch, gain=dies, log=lines.append)                 # the plugin crashes
    assert doc["song"]["route"] is None and "RuntimeError" in doc["fault"] and doc["hold_b"] == "the song's route faulted again"
    seal = json.loads(lines[-1].split(": ", 1)[1])
    assert seal["route"] is None and "second run holds" in T.phase_refusal("B", {**whole, T.KEY_SONG_AGAIN: seal})
    assert "RuntimeError" not in lines[-1] and stored(songs, "a2") == rec              # the ledger's line has no error text


def test_the_song_again_resumes_and_refuses_a_changed_first_run(held, monkeypatch):
    songs, rec, fault, entry = held
    fault["on"] = False

    def stops(x, n=itertools.count()):
        if next(n) == 30:
            raise KeyboardInterrupt
        return loud(x)
    with pytest.raises(KeyboardInterrupt):
        again(held, monkeypatch, gain=stops)
    assert (T.path_of("check_song_again", songs.data, tag=SONG) / "start.json").exists()
    assert not T.path_of("song_again", songs.data).exists()
    first = T.path_of("check_song", songs.data, tag=SONG) / "route.json"
    good = first.read_text()
    first.write_text(good + " ")
    with pytest.raises(SystemExit, match="not the record a2.json read"):
        again(held, monkeypatch)
    first.write_text(good)
    assert again(held, monkeypatch)["song"]["route"] == "search"


def test_a1s_hold_stops_the_song_again_too(held, monkeypatch):
    songs, _, fault, _ = held
    fault["on"] = False
    a1_record(songs, "a1_rerun", hold_a2=True, before_a2=["made up: not seen"])
    with pytest.raises(SystemExit, match="made up: not seen"):
        again(held, monkeypatch)
    assert songs.made == [] and not T.path_of("check_song_again", songs.data, tag=SONG).exists()


def test_the_song_again_needs_a_hold_and_goes_alone(songs):
    a2(songs)
    with pytest.raises(SystemExit, match="only after A2 held"):
        a2(songs, song_again=True)
    for other in ("rerun", "reread"):
        with pytest.raises(SystemExit, match="one at a time"):
            a2(songs, song_again=True, **{other: True})


def test_a1s_hold_stops_a2_until_it_is_recorded_as_seen(songs):
    """U2-3: read from A1's last record, the rerun's when there is one."""
    from learn import product_rebuild as PR

    seen = T.path_of("dropped_seen", songs.data)

    def held(match):
        with pytest.raises(SystemExit, match=match):
            a2(songs)
        assert not T.path_of("a2", songs.data).exists() and not (T.root(songs.data) / "fit" / "fits").exists()
    why = "orchestrator: hold A2. The output gain moved the level by 0.00 dB"
    first = a1_record(songs, hold_a2=True, before_a2=[why])
    held("The output gain moved")
    seen.write_text(json.dumps({"keys": []}))
    held("The output gain moved")
    seen.write_text(json.dumps({"keys": [], "hold_a2_seen": PR.file_sha(first)}))
    last = a1_record(songs, "a1_rerun", hold_a2=True, before_a2=["another"])
    held("another")                                                              # the first record's yes is not the rerun's
    a1_record(songs, "a1_rerun", hold_a2=None)
    held("does not say why")
    last = a1_record(songs, "a1_rerun", hold_a2=True, before_a2=["another"])
    seen.write_text(json.dumps({"keys": [], "hold_a2_seen": PR.file_sha(last)}))
    assert T.a2_code(a2(songs)[0]) == "TKS-works"


def test_a2_needs_a1s_record(songs):
    songs.phase("A2")
    with pytest.raises(SystemExit, match="A1 has no record"):
        TK.check(data=songs.data, make=maker()[0], **QUIET)


def test_a2s_song_starts_from_its_own_class(songs, monkeypatch):
    """A clean song: the clean factory start on Rhythm, the clean levelling and stock guitars."""
    from learn import board_dial_run as DR
    from learn import board_tame_run as TR

    monkeypatch.setattr(DR, "carrier_check", lambda *a: {"refusal": None})
    path = T.data_root(songs.data) / "auditions" / "product-2026-12-08" / SONG / "preset.json"
    path.write_text(json.dumps({"cls": "clean"}))
    starts = {"clean": T.stub_settings(**{VOLUME: "0.31"}), "crunch": T.stub_settings(**{VOLUME: "0.62"})}
    asked, real = [], TR.stock_dis
    monkeypatch.setattr(TR, "stock_dis", lambda cls: asked.append(cls) or real(cls))
    songs.phase("A2")
    a1_record(songs)
    from learn import tk_render as R

    monkeypatch.setattr(R, "factory_start", lambda cls, channel, root=None: (
        f"{cls} {channel}", starts[cls] if channel == "rhythm" else pytest.fail("not on Rhythm")))
    make, songs.made = maker(loud)
    TK.check(data=songs.data, make=make, **QUIET)
    rec = json.loads((T.path_of("check_song", songs.data, tag=SONG) / "route.json").read_text())
    assert (rec["cls"], rec["stored_cls"], rec["levelling"], set(asked)) == ("clean", "clean", T.LEVELLING["clean"], {"clean"})
    assert rec["given_sha256"] == T.settings_sha(T.dry(starts["clean"])[0])


def test_the_machine_is_checked_before_each_fit_and_the_song(songs, monkeypatch):
    """With the plugin's own renderer: the disk, a separation and a slot are asked for before each fit and before the song."""
    from learn import product_parity as PP

    seen = []
    monkeypatch.setattr(PP, "disk_guard", lambda: seen.append("disk"))
    monkeypatch.setattr(PP, "machine_check", lambda: seen.append("machine"))
    songs.phase("A2")
    a1_record(songs)
    from learn import tk_fit, tk_render

    real, (make, made) = tk_fit.fit_one, maker(loud)

    def fit_one(row, make=None, **kw):
        assert make is None
        seen.append(row["unit"])
        return real(row, **kw)
    monkeypatch.setattr(tk_fit, "fit_one", fit_one)
    monkeypatch.setattr(tk_render, "new_renderer", lambda: seen.append("render") or make())
    assert T.a2_code(TK.check(data=songs.data, **QUIET)) == "TKS-works" and made
    assert seen[:9] == ["disk", "machine", CLEAN, "disk", "machine", CRUNCH, "disk", "machine", "render"]
    assert set(seen[9:]) == {"render"}


def test_a_set_up_error_is_not_the_songs_fault(songs, monkeypatch):
    """U2-2: only the plugin's errors spend the one rerun. Anything else stops with no record, and the check resumes."""
    for error in (FileNotFoundError("plan.json"), KeyError("x"), ValueError("bad"), TypeError("bad")):
        def raises(*a, error=error, **kw):
            raise error
        with monkeypatch.context() as m:
            m.setattr(TK, "song_route", raises)
            with pytest.raises(type(error)):
                a2(songs)
        assert not T.path_of("a2", songs.data).exists()
        assert not (T.path_of("check_song", songs.data, tag=SONG) / TK.FAULT_FILE).exists()
    assert T.a2_code(a2(songs)[0]) == "TKS-works"


def test_no_separation_beside_a2_is_said(capsys):
    assert "Never start a separation beside A2" in TK.__doc__
    for command in ("check", "song"):
        with pytest.raises(SystemExit) as e:
            TK.main([command, "--help"])
        assert e.value.code == 0 and "Never start a separation" in " ".join(capsys.readouterr().out.split())


def test_a2_is_shut_without_its_guards(songs, monkeypatch):
    songs.phase("C0")
    a1_record(songs)
    with monkeypatch.context() as m:
        m.setattr(T, "board_entry", lambda: {})
        with pytest.raises(SystemExit):
            TK.check(data=songs.data, make=maker()[0], **QUIET)
    with pytest.raises(SystemExit, match="not yet seen"):
        T.install_stubs(monkeypatch, "tk_render", "tk_fit", phase="A2", data=songs.data, dropped=[VOLUME])
        TK.check(data=songs.data, make=maker()[0], **QUIET)
    assert not T.path_of("check_song", songs.data, tag=SONG).exists() and not T.path_of("a2", songs.data).exists()
    seen = T.path_of("dropped_seen", songs.data)
    seen.parent.mkdir(parents=True, exist_ok=True)
    seen.write_text(json.dumps({"keys": [VOLUME]}))
    make, songs.made = maker(loud)
    assert T.a2_code(TK.check(data=songs.data, make=make, **QUIET)) == "TKS-works"
    assert len({c[tuple(VOLUME.rsplit("/", 1))] for r in songs.made for c in r.calls}) == 1       # dropped: never moved


def test_an_interrupted_a2_resumes(songs):
    with pytest.raises(KeyboardInterrupt):
        a2(songs, stop=1)
    assert not T.path_of("a2", songs.data).exists()

    def stops(x, n=itertools.count()):
        if next(n) == 30:
            raise KeyboardInterrupt
        return loud(x)
    with pytest.raises(KeyboardInterrupt):
        a2(songs, gain=stops)
    first = T.path_of("fit", songs.data, unit=CLEAN, cls="clean", channel="rhythm").read_bytes()
    rec, _ = a2(songs)
    assert T.a2_code(rec) == "TKS-works" and T.path_of("fit", songs.data, unit=CLEAN, cls="clean", channel="rhythm").read_bytes() == first


def test_a_route_that_raises_is_the_songs_fault_and_is_not_tried_again(songs):
    """Recorded by name; a resumed check reads it; the one rerun moves it aside."""
    rec, _ = a2(songs, gain=dies)
    where = T.path_of("check_song", songs.data, tag=SONG)
    assert T.a2_code(rec) == "TKS-fault" and rec["song"]["route"] is None and "RuntimeError" in rec["faults"][0]
    assert rec["faults"][0].startswith("the song: ") and rec["song"]["record_sha256"]
    T.path_of("a2", songs.data).unlink()                                         # as if stopped before the record was written
    assert a2(songs)[0] == rec and songs.made == []
    again, asked = a2(songs, rerun=True)
    assert T.a2_code(again) == "TKS-works" and again["song"]["route"] == "search" and again == stored(songs, "a2_rerun")
    assert (T.aside_path(where) / TK.FAULT_FILE).exists() and [u["record_sha256"] for u in again["units"]] == [
        u["record_sha256"] for u in rec["units"]] and stored(songs, "a2") == rec
    with pytest.raises(SystemExit):
        a2(songs, rerun=True)


def test_a_refusal_is_not_a_fault(songs, monkeypatch):
    def refuses(*a, **kw):
        raise SystemExit("DISK GUARD")
    monkeypatch.setattr(TK, "song_route", refuses)
    with pytest.raises(SystemExit, match="DISK GUARD"):
        a2(songs)
    assert not T.path_of("a2", songs.data).exists() and not T.path_of("check_song", songs.data, tag=SONG).exists()


def test_a_route_record_without_a_preset_or_a_named_fallback_is_a_fault(songs):
    a2(songs)
    path = T.path_of("check_song", songs.data, tag=SONG) / "route.json"
    good, rows = json.loads(path.read_text()), stored(songs, "draw")["a2"]
    for change, fault in (({"route": "fallback", "code": "start_miss"}, False), ({"route": "fallback", "code": "x"}, True),
                          ({"settings": None}, True), ({"route": None}, True)):
        path.write_text(json.dumps({**good, **change}))
        doc = TK.a2_doc(rows, SONG, songs.data)
        assert bool(doc["faults"]) is fault and (T.a2_code(doc) == "TKS-fault") is fault
    path.unlink()
    with pytest.raises(SystemExit, match="missing"):
        TK.a2_doc(rows, SONG, songs.data)


def test_a2s_rerun_fits_again_only_what_faulted_and_resumes(songs):
    first, _ = a2(songs, {CLEAN: None, CRUNCH: -0.2})
    assert T.a2_code(first) == "TKS-fault" and first["faults"] == [f"{CLEAN}: stub"] and first["units"][0]["d"] is None
    with pytest.raises(SystemExit):
        a2(songs, reread=True)
    good, where = {CLEAN: -0.3, CRUNCH: -0.9}, {"unit": CLEAN, "cls": "clean", "channel": "rhythm"}
    with pytest.raises(KeyboardInterrupt):
        a2(songs, good, rerun=True, stop=0)                                      # moved aside, not yet fitted
    with pytest.raises(KeyboardInterrupt):
        a2(songs, good, rerun=True, stop=1)                                      # fitted, the rest not yet read
    rec, _ = a2(songs, {CLEAN: -0.7, CRUNCH: -0.9}, rerun=True)
    assert [u["d"] for u in rec["units"]] == [pytest.approx(-0.3), pytest.approx(-0.2)]         # its own work kept, the good one too
    assert rec["units"][1] == first["units"][1] and rec["song"] == first["song"] and T.a2_code(rec) == "TKS-works"
    for name in ("fit", "fit_run"):
        assert T.aside_path(T.path_of(name, songs.data, **where)).exists()
    assert T.last_record("a2", songs.data) == T.path_of("a2_rerun", songs.data)


def test_a_kept_record_that_changed_is_refused(songs):
    a2(songs, {CLEAN: None, CRUNCH: -0.2})
    path = T.path_of("fit", songs.data, unit=CRUNCH, cls="crunch", channel="rhythm")
    path.write_text(path.read_text() + " ")
    with pytest.raises(SystemExit, match="not the record a2.json read"):
        a2(songs, rerun=True)
    assert not T.path_of("a2_rerun", songs.data).exists()


@pytest.mark.parametrize("d,code", [(-0.3, "TKS-works"), (0.0, "TKS-open")])
def test_the_third_unit(songs, d, code):
    first, _ = a2(songs, MORE)
    with pytest.raises(KeyboardInterrupt):
        a2(songs, {**MORE, THIRD["unit"]: d}, reread=True, stop=0)
    rec, asked = a2(songs, {**MORE, THIRD["unit"]: d}, reread=True)
    assert asked == [THIRD["unit"]] and songs.made == [] and T.a2_code(rec) == code and rec == stored(songs, "a2_reread")
    assert rec["units"][:2] == first["units"] and rec["units"][2]["unit"] == THIRD["unit"] and rec["song"] == first["song"]
    assert rec["renders"] == first["renders"] + T.fit_renders()
    for kw in ({"reread": True}, {"rerun": True}, {}):
        with pytest.raises(SystemExit):
            a2(songs, MORE, **kw)


@pytest.mark.parametrize("second,code", [(-0.3, "TKS-works"), (None, "TKS-open")])
def test_the_third_unit_is_fitted_once_more_after_a_fault(songs, second, code):
    a2(songs, MORE)
    with pytest.raises(KeyboardInterrupt):
        a2(songs, {**MORE, THIRD["unit"]: None}, reread=True, stop=1)            # faulted, moved aside, not yet fitted again
    assert T.aside_path(T.path_of("fit", songs.data, **THIRD)).exists()
    rec, asked = a2(songs, {**MORE, THIRD["unit"]: second}, reread=True)
    assert asked == [THIRD["unit"]] and T.a2_code(rec) == code
    assert rec["faults"] == ([] if second else [f"{THIRD['unit']}: stub"])


def test_a_reread_follows_a_rerun(songs):
    a2(songs, {CLEAN: None, CRUNCH: 0.15})
    a2(songs, MORE, rerun=True)
    rec, _ = a2(songs, {**MORE, THIRD["unit"]: -0.3}, reread=True)
    assert T.a2_code(rec) == "TKS-works" and TK.a2_codes(songs.data) == {
        "a2": "TKS-fault", "a2_rerun": "TKS-more", "a2_reread": "TKS-works"}


def test_the_check_command(monkeypatch):
    got = []
    monkeypatch.setattr(TK, "check", lambda data, **kw: got.append((data, kw["rerun"], kw["reread"], kw["song_again"])))
    for flags in ([], ["--rerun"], ["--reread"], ["--song-again"]):
        TK.main(["check", *flags, "--data-dir", "d"])
    assert got == [("d", False, False, False), ("d", True, False, False), ("d", False, True, False), ("d", False, False, True)]
    for two in (["--rerun", "--reread"], ["--song-again", "--rerun"]):
        with pytest.raises(SystemExit):
            TK.main(["check", *two])
    assert importlib.util.find_spec("learn.tk_route")
