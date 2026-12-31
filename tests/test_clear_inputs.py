"""brd-clear's stop test, unit U1 (`learn/clear_inputs.py`): the waveform test and its acceptance, which dry recording is
whose, the dry sum's delay and level, the write guard, the folders' hashes, and `timing` then `sums` end to end on a
made-up data root. Every sound, name and tag here is made up."""

import json

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")
pytest.importorskip("pyloudnorm")

from learn import board_clear as BC      # noqa: E402
from learn import clear_inputs as CI     # noqa: E402

SR, N, LEAD = CI.SR, CI.N, CI.LEAD


def playing(seed, n=LEAD + N, level=0.1):
    """A made-up guitar: band-limited noise struck twice a second."""
    from scipy import signal

    r = np.random.default_rng(seed)
    x = signal.sosfilt(signal.butter(2, [100, 3000], "band", fs=SR, output="sos"), r.standard_normal(n))
    t = np.arange(n) / SR
    x *= np.exp(-3 * (t % .5)) * (0.3 + r.random(int(t[-1] * 2) + 1)[(t * 2).astype(int)])
    return level * x / np.abs(x).max()


def amp_of(di, raw, gain=0.5, sign=-1):
    """The amp track of a DI (lead-in and 10 s): `raw` samples later, its own level and polarity."""
    return sign * gain * np.roll(di, raw)[LEAD:]


def reading(a, b, w):
    r = lambda x: None if x is None else {"raw": x, "peak": 5.0, "polarity": 1}    # noqa: E731
    return {"A": r(a), "B": r(b), "all": r(w)}


# --- the constants are the modules' ---------------------------------------------------------------------------------------

def test_the_constants_are_the_boards():
    from learn import board_dyn as D
    from learn import pretrain_set as PS

    assert (CI.LEAD, CI.LATENCY, CI.SR, CI.N) == (D.LEAD, PS.LATENCY, PS.SR, int(PS.SEC_S * PS.SR))
    assert BC.TIMING_TOL == 48 and CI.halves() == {"A": (1.0, 5.5), "B": (5.5, 10.0)}


# --- the waveform test ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("raw,sign", [(24, 1), (92, -1), (0, 1), (-30, -1)])
def test_the_delay_is_read_with_its_sign_whatever_the_polarity(raw, sign):
    di = playing(1)
    r = CI.read_delay(amp_of(di, raw, sign=sign), di[LEAD:])
    assert [r[h]["raw"] for h in ("A", "B", "all")] == [raw] * 3
    assert r["all"]["polarity"] == sign and CI.verdict(r) == (True, None, raw)


def test_another_players_recording_gives_no_clear_peak():
    a, b = playing(1), playing(2)
    own = CI.read_delay(amp_of(a, 24), a[LEAD:])["all"]["peak"]
    other = CI.read_delay(amp_of(a, 24), b[LEAD:])["all"]["peak"]
    assert own > 3 and other < 2


@pytest.mark.parametrize("r,ok", [
    (reading(10, 58, 30), True),                     # 48 apart: accepted, the whole window's reading used
    (reading(10, 59, 30), False),                    # 49 apart
    (reading(10, 12, 400), False),                   # the whole window reads elsewhere
    (reading(None, 12, 12), False), (reading(10, None, 10), False)])
def test_acceptance(r, ok):
    got, why, raw = CI.verdict(r)
    assert got is ok and (why is None) is ok and raw == (r["all"]["raw"] if ok else None)


def test_a_half_that_is_silent_or_out_of_time_is_not_accepted():
    di = playing(3)
    amp = amp_of(di, 24)
    late = amp.copy()
    late[int(5.5 * SR):] = np.roll(amp, 200)[int(5.5 * SR):]
    assert not CI.verdict(CI.read_delay(late, di[LEAD:]))[0]
    amp[int(5.5 * SR):] = 0
    r = CI.read_delay(amp, di[LEAD:])
    assert r["B"] is None and "silent" in CI.verdict(r)[1]


# --- which dry recording is whose -----------------------------------------------------------------------------------------

def test_the_guitar_and_its_dry_recording_by_name():
    a = ["01_Kick.wav", "05_ElecGtr1.wav", "06_ElecGtr1DI.wav", "07_ElecGtr2.wav", "08_ElecGtr2DI.wav",
         "09_ElecGtr2DT.wav", "10_ElecGtr2DTDI.wav", "11_ElecGtr12.wav", "12_ElecGtr12DI.wav", "13_BassDI.wav"]
    b = ["GTR 1 Amp M80-x.wav", "GTR 1 DI TDP-1-x.wav", "GTR 2 Amp TF11-x.wav", "GTR 2 DI_TDP-1.wav", "VOX GTR.wav",
         "Bass DI_TDA-1.wav"]
    assert [CI.guitar_of(n) for n in a] == [None, "elecgtr1", None, "elecgtr2", None, "elecgtr2dt", None, "elecgtr12",
                                            None, None]
    assert [CI.guitar_of(n) for n in b] == ["gtr1", None, "gtr2", None, None, None]
    assert CI.guitar_of("GTR M80.x.wav") == CI.guitar_of("GTR Amp_M80.wav") == "gtr"
    assert [CI.dry_of(g, a) for g in ("elecgtr1", "elecgtr2", "elecgtr2dt", "elecgtr12", "elecgtr3")] == [
        a[2], a[4], a[6], a[8], None]
    assert (CI.dry_of("gtr1", b), CI.dry_of("gtr2", b), CI.dry_of("gtr", ["GTR DI_x.wav", *b])) == (
        b[1], b[3], "GTR DI_x.wav")
    with pytest.raises(SystemExit):
        CI.dry_of("elecgtr1", ["06_ElecGtr1DI.wav", "07_ElecGtr1DI.wav"])


# --- the dry sum ----------------------------------------------------------------------------------------------------------

def test_the_sum_puts_each_second_in_time_and_at_its_amps_level():
    true = CI.moved(CI.levelled(playing(1), "lufs"), -12).astype(np.float32)
    di = playing(2)
    s, rows, parts = CI.dry_sum(true, -20.0, [{"di": di, "delay": -28, "amp_lufs": -26.0}], "lufs")
    assert rows[0]["wanted_db"] == -6.0 and CI.lufs(parts[0]) - CI.lufs(true) == pytest.approx(-6.0, abs=1e-6)
    assert CI.residual_db(s.astype(np.float64) - true, parts[0]) < CI.RESIDUAL_DB
    k = parts[0][5000] / np.roll(di, -28)[LEAD + 5000]                       # one gain, the recording moved by its delay
    assert np.allclose(parts[0], k * np.roll(di, -28)[LEAD:LEAD + N], atol=1e-6) and k > 0
    # moved by its delay and played through a render of the plugin's latency, it lands on its amp track
    assert CI.read_delay(amp_of(di, -28 + CI.LATENCY), np.roll(parts[0], CI.LATENCY))["all"]["raw"] == 0


def test_with_no_second_the_sum_is_the_true_guitar():
    true = playing(1)[LEAD:].astype(np.float32)
    s, rows, _ = CI.dry_sum(true, -20.0, [], "lufs")
    assert np.array_equal(s, true) and rows == [] and CI.residual_db(s, true) == -400.0


def _doc(rows):
    return {"guitars": [{"role": "target"}, *({"role": "second", "levelling": "lufs", "delay": -28, **r} for r in rows)]}


def test_the_checks_tell_a_wrong_recording_a_wrong_delay_and_a_wrong_level():
    true = CI.levelled(playing(1), "lufs")[LEAD:]
    di, other = playing(2), playing(3)
    amp = amp_of(di, -28 + CI.LATENCY)
    s, rows, _ = CI.dry_sum(true, -20.0, [{"di": di, "delay": -28, "amp_lufs": -23.0}], "lufs")
    g = {"guitar": "g2", "amp": amp, "di": di, "other_dis": [other[LEAD:]]}
    ok, left = CI.second_checks([g], _doc(rows), s, true)
    v = ok["g2"]
    assert v["envelope"] > 0.95 > v["envelope_moved_5s"] and v["peak_own"] > v["peak_best_other"]
    assert v["delay_left"] == 0 and abs(v["level_error_db"]) < CI.SCALE_TOL_DB and left < CI.RESIDUAL_DB
    swapped, _ = CI.second_checks([{**g, "di": other, "other_dis": [di[LEAD:]]}], _doc(rows), s, true)
    assert swapped["g2"]["peak_own"] < swapped["g2"]["peak_best_other"]
    late, _ = CI.second_checks([g], _doc([{**rows[0], "delay": 72}]), s, true)
    assert late["g2"]["delay_left"] == -100
    loud, left = CI.second_checks([g], _doc([{**rows[0], "scale": 2 * rows[0]["scale"]}]), s, true)
    assert loud["g2"]["level_error_db"] == pytest.approx(6.02, abs=0.01) and left > CI.RESIDUAL_DB


def test_the_level_fitted_from_a_song():
    a, b, c = (playing(i)[LEAD:] for i in (1, 2, 3))
    assert CI.fit_levels(2 * (a + 0.5 * b + c), [a, b, c]) == pytest.approx([-6.02, 0.0], abs=0.05)


# --- the writes -------------------------------------------------------------------------------------------------------------

def test_writes_stay_under_inputs_and_never_overwrite(tmp_path):
    p = BC.inputs_dir(tmp_path) / "t" / "x.json"
    CI.put_json(p, {"a": 1}, tmp_path)
    CI.put_json(p, {"a": 1}, tmp_path)                                      # the same: left as it is
    with pytest.raises(SystemExit, match="never overwritten"):
        CI.put_json(p, {"a": 2}, tmp_path)
    for bad in (tmp_path / "board-realamp" / "x.json", BC.inputs_dir(tmp_path) / ".." / "x.json"):
        with pytest.raises(SystemExit, match="outside"):
            CI.put_json(bad, {}, tmp_path)
    with pytest.raises(SystemExit, match="DISK GUARD"):
        CI.disk_guard(14.9)


# --- timing and sums, end to end on a made-up data root -----------------------------------------------------------------------

GOOD, BAD, ONE, MADE = "a" * 12, "b" * 12, "c" * 12, "d" * 12


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Four songs: a second guitar in time, one whose halves disagree, no second guitar, and a made song."""
    monkeypatch.setattr(BC, "SECOND_DRY", (GOOD, BAD))
    monkeypatch.setattr(BC, "ONE_GUITAR", (ONE,))
    monkeypatch.setattr(BC, "SONGS", (GOOD, BAD, ONE))
    monkeypatch.setattr(BC, "RECORD_ONEG_T", (MADE,))
    monkeypatch.setattr(BC, "RECORD_TWOG", (MADE, GOOD))
    monkeypatch.setattr(BC, "RECORD_SONGS", (MADE, GOOD))
    monkeypatch.setattr(BC, "ADDED", (MADE,))
    monkeypatch.setattr(CI, "disk_guard", lambda *a: None)
    src = tmp_path / "di.bin"
    src.write_bytes(b"a dry recording")
    for i, t in enumerate((GOOD, BAD, ONE, MADE)):
        root = CI.record_root(t, tmp_path)
        (root / "truth" / t).mkdir(parents=True)
        (root / "songs" / t).mkdir(parents=True)
        di = CI.levelled(playing(10 + i), "lufs")
        np.save(root / "truth" / t / "di.npy", di)
        np.save(root / "truth" / t / "guitar.npy", amp_of(di, 40).astype(np.float32))
        (root / "songs" / t / "place.json").write_text(json.dumps({
            "lag": -12, "cls": "crunch", "target_lufs": -20.0,
            "files": {"truth/di": CI.file_sha(root / "truth" / t / "di.npy")}}))

    def second(t):
        di = playing(20)
        amp = amp_of(di, 24, gain=0.3)
        if t == BAD:
            amp[int(5.5 * SR):] = np.roll(amp, 200)[int(5.5 * SR):]
        return [] if t == ONE else [{"guitar": "g2", "amp": amp, "di": di, "path": src}]
    monkeypatch.setattr(CI, "seconds_of", lambda t, data=None: (second(t), None))
    monkeypatch.setattr(CI, "added_second", lambda t, data=None: second(t))
    return tmp_path


def test_timing_then_sums(world):
    with pytest.raises(SystemExit, match="timing"):
        CI.do_sums(world, log=lambda m: None)
    tm = CI.do_timing(world, log=lambda m: None)
    assert {t: r["usable"] for t, r in tm["songs"].items()} == {GOOD: True, BAD: False, ONE: True}
    assert tm["songs"][GOOD]["seconds"][0]["delay"] == 24 - CI.LATENCY and tm["record"][MADE]["usable"]
    CI.do_sums(world, log=lambda m: None)
    CI.do_sums(world, log=lambda m: None)                                   # again: the same files, nothing refused
    g = BC.read_json(BC.guitars_path(GOOD, world))
    true, total = np.load(BC.true_path(GOOD, world)), np.load(BC.sum_path(GOOD, world))
    di = np.load(CI.realamp(world) / "truth" / GOOD / "di.npy")
    assert np.array_equal(true, np.roll(di, -12)[LEAD:LEAD + N].astype(np.float32)) and total.dtype == np.float32
    assert g["usable"] and g["true_sha256"] == CI.file_sha(BC.true_path(GOOD, world))
    assert g["sum_sha256"] == CI.file_sha(BC.sum_path(GOOD, world))
    want = CI.lufs(CI.seconds_of(GOOD)[0][0]["amp"]) + 20.0
    assert g["guitars"][1]["wanted_db"] == pytest.approx(want)
    assert CI.lufs(total.astype(np.float64) - true) - CI.lufs(true) == pytest.approx(want, abs=1e-3)
    assert g["guitars"][0]["delay_by_half"] == {"A": -12, "B": -12}          # the target's own delay reads the stored one
    bad = BC.read_json(BC.guitars_path(BAD, world))                         # left out and said, never replaced
    assert not bad["usable"] and "apart" in bad["why"] and bad["sum_sha256"] is None
    assert not BC.sum_path(BAD, world).exists()
    assert np.array_equal(np.load(BC.sum_path(ONE, world)), np.load(BC.true_path(ONE, world)))
    made = BC.read_json(BC.guitars_path(MADE, world, record=True))
    assert made["guitars"][1]["wanted_db"] == pytest.approx(CI.RECORD_SECOND_DB) and "doubling" in made["not_added"]
    assert BC.sum_path(GOOD, world, record=True).read_bytes() == BC.sum_path(GOOD, world).read_bytes()


# --- a folder ---------------------------------------------------------------------------------------------------------------

def _sha(x):
    from learn import scratch_search as SS

    return SS.npy_sha(x)


@pytest.fixture
def stored(tmp_path):
    """One stored search of the real-session board, made up: every record the folder is checked against."""
    t, r = GOOD, CI.realamp(tmp_path)
    m, run, w = r / "screen" / t / "model", r / "work" / "runs" / t, r / "work"
    for d in (m, run, w / "di", w / "carriers", tmp_path / "board-tame" / "trim"):
        d.mkdir(parents=True)
    stem = playing(5)[LEAD:].astype(np.float32)
    np.savez(m / "window.npz", stem=stem)
    (m / "window.json").write_text(json.dumps({"version": "stem", "lufs": {"stem": CI.lufs(stem)}}))
    (m / "preset.json").write_text(json.dumps({"cls": "clean"}))
    np.save(w / "di" / f"{t}.npy", playing(6)[LEAD:])
    car = playing(7).astype(np.float32)
    np.save(w / "carriers" / f"{t}.npy", car)
    di_sha, stem_sha = CI.file_sha(w / "di" / f"{t}.npy"), _sha(stem)
    (w / "plan.json").write_text(json.dumps({"budgets": {"step1": 200}, "songs": {t: {
        "files": {"window.npz": CI.file_sha(m / "window.npz")}, "stem_sha256": stem_sha, "di_sha256": di_sha,
        "carrier": {"sha256": _sha(car)}}}}))
    (w / "rebuild.json").write_text(json.dumps({"average_sha256": "x", "recipe": {}, "songs": {t: {
        "fold": 1, "net_sha256": "n", "stem_sha256": stem_sha, "di_sha256": di_sha}}}))
    (w / "carriers.json").write_text(json.dumps({"songs": {t: {"check": {}, "carrier_sha256": _sha(car)}}}))
    (run / "start.json").write_text(json.dumps({"plan_sha256": CI.file_sha(w / "plan.json"), "input_sha256": _sha(car),
                                                "value": 5.0}))
    (run / "search.json").write_text(json.dumps({"carrier_sha256": _sha(car)}))
    (tmp_path / "board-tame" / "trim" / "plan.json").write_text(json.dumps({"sets": {"brda-1": {"songs": {t: {
        "files": {"search.json": CI.file_sha(run / "search.json"),
                  "model_preset": CI.file_sha(m / "preset.json")}}}}}}))
    return tmp_path, run, m


def test_a_folder_holds_the_stored_searchs_files_in_the_products_form(stored):
    from learn import product_rebuild as PR

    data, _, _ = stored
    doc = CI.realamp_folder(GOOD, data)
    d = BC.folder(GOOD, data)
    assert doc["matched"] and set(doc["files"]) == set(BC.FOLDER_FILES) == {p.name for p in d.iterdir()} - {
        "folder.json"}
    assert PR.do_carrier(d) == BC.read_json(d / "carrier.json")            # the product takes the stored guitar as it is
    assert BC.read_json(d / "rebuild.json")["di_sha256"] == CI.file_sha(d / "rebuilt.npy")
    assert doc["seeds"] == CI.seeds() and CI.realamp_folder(GOOD, data) == doc


@pytest.mark.parametrize("which", ["search.json", "start.json", "preset.json", "window.json"])
def test_a_changed_stored_file_refuses(stored, which):
    data, run, m = stored
    p = (run if which in ("search.json", "start.json") else m) / which
    doc = json.loads(p.read_text())
    if which == "window.json":
        doc["lufs"]["stem"] += 1
    else:
        doc[{"start.json": "input_sha256"}.get(which, "more")] = "another"
    p.write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match=which.replace(".", r"\.")):
        CI.realamp_folder(GOOD, data)
