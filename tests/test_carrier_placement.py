"""Where the rebuilt guitar sits against the separated guitar (`learn/carrier_placement.py`; flow audit 2026-12-30, R-1),
read through the product's own step (`product_rebuild.do_carrier`) on made-up guitars with known answers. Zero renders,
no local data."""
import functools
import json

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("pyloudnorm")

from learn import board as B                                                      # noqa: E402
from learn import carrier_placement as CP                                         # noqa: E402
from learn import product_rebuild as PR                                           # noqa: E402

SR, LATENCY, MS = 48000, 52, 48
SECONDS, RATE, BAR = 10, 4, 8                      # four notes a second, eight to the bar (2 s)
SEEDS = (1, 2, 3, 7)                               # right guitars; the envelope reading refuses all but the last


@functools.lru_cache(maxsize=None)
def riff(seed):
    """A made-up picked guitar: a bar of decaying harmonic notes over 2.5 octaves played five times, no two notes alike in
    timing, phase or level (a player, not a loop)."""
    r = np.random.default_rng(seed)
    x, step, bar = np.zeros(SECONDS * SR), SR // RATE, r.integers(0, 30, BAR)
    for i in range(SECONDS * RATE):
        at = i * step + int(r.integers(0, 480))
        f, t = 82.4 * 2 ** (bar[i % BAR] / 12) * (1 + r.normal(0, 5e-4)), np.arange(len(x) - at) / SR
        x[at:] += (sum(np.sin(2 * np.pi * f * k * t + r.uniform(0, 6.28)) / k for k in range(1, 9))
                   * np.exp(-t * r.uniform(2, 6)) * r.uniform(0.3, 1.0))
    return x / np.abs(x).max()


def filtered(x, gain):
    return np.fft.irfft(np.fft.rfft(x) * gain(np.fft.rfftfreq(len(x), 1 / SR)), len(x))


def amp(x, drive=30.0, low_cut=300.0):
    """A stand-in amp: drive, a 5 kHz low-pass, then a second-order low cut, and the plugin's 52 samples of latency."""
    y = filtered(np.tanh(drive * x + 0.3) - np.tanh(0.3),
                 lambda f: (1j * f / (1j * f + low_cut)) ** 2 / (1 + (f / 5000) ** 4))
    return np.concatenate([np.zeros(LATENCY), y[:-LATENCY]])


@functools.lru_cache(maxsize=None)
def backing(seed=90):
    """The rest of the band: another riff an octave down and a drum hit on every note."""
    r, n = np.random.default_rng(seed), SECONDS * SR
    x = np.interp(np.arange(n) / 2, np.arange(n), riff(seed))
    x = x / np.abs(x).max()
    for at in range(0, n, SR // RATE):
        x[at:] += r.normal(size=n - at) * np.exp(-np.arange(n - at) / (0.05 * SR))
    return x


def separated(seed):
    """What the separator hands over: the amped guitar with a faint rest of the backing in it."""
    y = amp(riff(seed))
    return y / np.abs(y).max() + 0.1 * backing()


def rebuilt(seed):
    """What the net makes of it: the dry guitar, duller and with some noise, 52 samples ahead of the stem."""
    return (filtered(riff(seed), lambda f: 1 / (1 + (f / 3000) ** 2))
            + 0.003 * np.random.default_rng(seed).normal(size=SECONDS * SR))


def noise_like(x, seed=7):
    """Noise with the guitar's own long-term colour."""
    r = np.random.default_rng(seed)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    edges = np.geomspace(20, 24000, 60)
    m = np.abs(np.fft.rfft(x))
    band = np.digitize(f, edges)
    level = np.array([np.sqrt(np.mean(m[band == b] ** 2)) if np.any(band == b) else 0 for b in range(len(edges) + 1)])
    return np.fft.irfft(level[band] * np.exp(1j * r.uniform(0, 2 * np.pi, len(f))), len(x))


@pytest.fixture
def carrier_of(tmp_path, monkeypatch):
    """`do_carrier` end to end on a made-up stem and rebuilt guitar. -> carrier.json as written."""
    from learn import song_bank as SB
    from learn.direc_check import to_lufs

    monkeypatch.setattr(SB, "measure", to_lufs)                                   # the average guitar is local data
    monkeypatch.setattr(PR, "average_refusal", lambda path=None: None)

    def run(stem, di, levelling="lufs", **kw):
        d = tmp_path / str(len(list(tmp_path.iterdir())))
        d.mkdir()
        np.savez(d / "window.npz", stem=stem)
        PR.do_rebuild(d, recipe=lambda fold, s: di)
        got = PR.do_carrier(d, levelling=levelling, **kw)
        assert json.loads((d / "carrier.json").read_text()) == json.loads(json.dumps(got, default=float))
        assert (d / "carrier.npy").exists() == (got["fallback"] is None)
        return got
    return run


# --- the product's step ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("levelling", ["rule", "lufs"])
@pytest.mark.parametrize("seed", SEEDS)
def test_the_right_guitar_is_accepted_behind_drive_and_a_low_cut(seed, levelling, carrier_of):
    got = carrier_of(separated(seed), rebuilt(seed), levelling)
    chk = got["check"]
    assert got["fallback"] is None and chk["why"] is None, chk
    assert chk["reading"] == "phase" and chk["peak_height"] > 9 and abs(chk["placement_ms"]) < 1
    assert chk["placement_ms"] == pytest.approx((chk["delay_samples"] + LATENCY) / MS)      # the raw delay, less the lead


WRONG = {
    "5 ms late": lambda: np.roll(rebuilt(1), 5 * MS),
    "5 ms early": lambda: np.roll(rebuilt(1), -5 * MS),
    "one bar off": lambda: np.roll(rebuilt(1), BAR * SR // RATE),
    "another song's guitar": lambda: rebuilt(2),
    "noise": lambda: np.random.default_rng(0).normal(size=SECONDS * SR),
    "noise in the guitar's colour": lambda: noise_like(rebuilt(1)),
    "the stem itself, not rebuilt": lambda: separated(1),
    "the backing": backing,
}

SAYS = {"5 ms late": "ms too late", "5 ms early": "ms too early", "the stem itself, not rebuilt": "1.1 ms too late",
        "the backing": "1.1 ms too late"}           # the last two sit at lag 0: 52 samples from where a rebuilt guitar sits


@pytest.mark.parametrize("kind", WRONG)
def test_a_wrong_carrier_is_refused_for_its_place(kind, carrier_of):
    got = carrier_of(separated(1), WRONG[kind]())
    assert min(got["check"]["activity"].values()) >= B.ACTIVE                     # nothing else is wrong with it
    assert got["fallback"] == "carrier" and got["carrier_sha256"] is None, got["check"]
    assert SAYS.get(kind, "does not match the separated one at any delay") in got["check"]["why"]
    assert "None" not in got["check"]["why"]


# --- the numbers -------------------------------------------------------------------------------------------------------------------

def place(delay=-LATENCY, height=20.0):
    return {"finite": True, "samples": B.CARRIER_SAMPLES, "activity": {"A": 1.0, "B": 1.0}, "reading": CP.PHASE,
            "delay_samples": delay, "peak_height": height, "placement_ms": None}


@pytest.mark.parametrize("off,ok", [(0, True), (48, True), (-48, True), (49, False), (-49, False)])
def test_the_limit_is_48_samples_each_way(off, ok):
    """Under the lead itself (52), or the bare stem and the backing pass."""
    assert (B.carrier_refusal(place(-LATENCY + off)) is None) is ok


def test_the_floor_is_9():
    """Under it no right guitar was read (16.8 at least on 83 built songs); at 12 more of them go (`carrier_placement`)."""
    assert B.carrier_refusal(place(height=9.0)) is None
    assert "stands 9.0 times over the rest, a clear one at least 9" in B.carrier_refusal(place(height=8.99))


def test_a_carrier_that_drifts_has_no_clear_place(carrier_of):
    n = SECONDS * SR
    x = np.interp(np.arange(n) - np.linspace(0, 20 * MS, n), np.arange(n), rebuilt(1))         # 0 to 20 ms late
    got = carrier_of(separated(1), x)["check"]
    assert got["placement_ms"] is None and got["peak_height"] < CP.FLOOR and "at any delay" in got["why"]


def test_level_and_polarity_do_not_matter():
    y, x = separated(3), rebuilt(3)
    want = CP.phase_delay(y, x)
    for other in (CP.phase_delay(0.01 * y, x), CP.phase_delay(y, -30 * x)):
        assert other == (want[0], pytest.approx(want[1]))
    assert CP.phase_delay(y, 0 * x)[1] == 0


def test_a_place_that_was_not_measured_says_so():
    for rec in ({**place(), "peak_height": None}, {"finite": True, "samples": B.CARRIER_SAMPLES, "placement_ms": None,
                                                    "activity": {"A": 1.0, "B": 1.0}}):
        assert B.carrier_refusal(rec) == CP.NOT_MEASURED


# --- the boards' earlier reading, by name only ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("levelling", ["rule", "lufs"])
@pytest.mark.parametrize("seed", SEEDS)
def test_a_sealed_run_replays_with_the_reading_it_was_sealed_under(seed, levelling, carrier_of):
    """carrier.json as 0.7.146 wrote it: the envelope's lag, its 2 ms limit, its words, and no key it did not have."""
    from learn import scratch_codec as SC

    y, x = separated(seed), rebuilt(seed)
    old = carrier_of(y, x, levelling, placement=CP.ENVELOPE)
    ms = SC.envelope_lag_ms(y, x)
    why = None if abs(ms) <= 2 else f"placed {ms} ms off, outside +-2 ms"
    assert old["check"] == {"why": why, "finite": True, "samples": B.CARRIER_SAMPLES, "activity": {"A": 1.0, "B": 1.0},
                            "placement_ms": ms}
    assert list(old) == ["schema", "rebuild_sha256", "levelling", "fallback", "check", "carrier_sha256"]
    assert (old["fallback"], old["carrier_sha256"] is None) == (("carrier", True) if why else (None, False))
    assert (why is None) == (seed == SEEDS[-1])               # it refuses three of these four right guitars
    if why is None:
        assert old["carrier_sha256"] == carrier_of(y, x, levelling)["carrier_sha256"]      # the reading never moves a sample


def test_an_unknown_reading_is_refused():
    with pytest.raises(SystemExit, match="no placement reading"):
        CP.read(np.zeros(8), np.zeros(8), "loudness")


def test_a_stored_record_without_a_name_was_read_by_the_envelope():
    for old in (None, {"check": {"placement_ms": -3.0}}, {"fallback": "average"}):
        assert CP.reading_of(old) == CP.ENVELOPE
    assert CP.reading_of({"check": {"reading": CP.PHASE}}) == CP.PHASE


# --- which run uses which -----------------------------------------------------------------------------------------------------------

@pytest.fixture
def asked(monkeypatch):
    """The readings the boards' shared checks and the product's step were called with."""
    from learn import board_build as BB
    from learn import board_dyn as D

    got = []

    def note(*a, placement=None, **k):
        got.append(placement)
        return None, {"why": "noted"}
    monkeypatch.setattr(BB, "carrier_checks", note)
    monkeypatch.setattr(D, "carrier_check", note)
    monkeypatch.setattr(PR, "do_carrier", lambda d, **k: note(**k)[1])
    return got


def test_the_sealed_boards_keep_the_reading_they_were_sealed_under(asked):
    from learn import board_cardcheck_run as KR
    from learn import board_dyn_check as DC
    from learn import board_dyn_page_run as DP
    from learn import board_one_check as OC
    from learn import board_realamp_run as RA
    from learn import board_rebuild2_run as P2
    from learn import board_rebuild3_run as P3
    from learn import board_rebuild4_run as P4
    from learn import board_rebuild_run as R
    from learn import board_retrain_run as RT

    kw = {"data": "/made/up", "guard": False}
    ctxs = [C(**kw) for C in (R.Ctx, KR.Ctx, RT.Ctx, DC.Ctx, RA._ctx_class())]
    ctxs += [P2.Ctx(**kw, pg=pg) for pg in (P2.PAGE2, P3.PAGE3, P4.PAGE4, DP.PAGE)]
    for ctx in ctxs:
        ctx.carrier_checks(None, None)
    DC.checked_carrier(ctxs[3], None, None, "lufs")
    OC.rule_repro(np.zeros(8), np.zeros(8), "sha")
    assert asked == [CP.ENVELOPE] * (len(ctxs) + 2)


def test_a_new_page_reads_by_phase_unless_its_own_adapter_says_otherwise(asked):
    """A new page's adapter usually extends a sealed one: it must not take that page's reading along."""
    from learn import board_dyn_page_run as DP
    from learn import board_rebuild2_run as P2

    for base in (P2.Page2, DP.PageDyn):
        new, sealed = type("New", (base,), {}), type("Old", (base,), {"PLACEMENT": CP.ENVELOPE})
        for pg in (new(), sealed()):
            P2.Ctx(data="/made/up", guard=False, pg=pg).carrier_checks(None, None)
    assert [p or CP.PHASE for p in asked] == [CP.PHASE, CP.ENVELOPE] * 2


@pytest.mark.parametrize("which", ["clean", "crunch"])
def test_the_parity_checks_replay_the_boards_reading(which, asked, tmp_path):
    from learn import product_parity as PP
    from learn import product_parity_crunch as PC

    src = {"clean": PP.CLEAN, "crunch": PC.CRUNCH}[which]
    t = src.tags[0]
    d = PP.work(t, tmp_path, src)
    d.mkdir(parents=True)
    (d / "rebuild.json").write_text(json.dumps({"di_sha256": "a" * 64}))
    PP.song_inputs({}, t, tmp_path, src=src)
    assert asked == [CP.ENVELOPE]


@pytest.mark.parametrize("stored,want", [({"placement_ms": -1.0}, CP.ENVELOPE), ({"reading": CP.PHASE}, CP.PHASE)])
def test_a_run_held_to_a_stored_carrier_reads_as_that_carrier_was_read(stored, want, tmp_path, monkeypatch):
    """The Tone King route on a stored Morgan run (`tk_route.prepare_song`): an older run's songs as sealed, a later
    one's by PHASE, so that neither falls back where its stored run did not."""
    from learn import board_dial_run as DR
    from learn import tk_route as TK

    run = tmp_path / "stored"
    run.mkdir()
    for n in TK.COPIED:
        (run / n).write_text(n)
    (run / "preset.json").write_text(json.dumps({"cls": "crunch"}))
    (run / "carrier.json").write_text(json.dumps({"carrier_sha256": "c0", "check": stored}))
    monkeypatch.setattr(DR, "released_songs", lambda: [["released", "aaaaaaaaaaaa"]])
    monkeypatch.setattr(DR, "stored_files", lambda s, t, data=None: {p.name: p for p in run.iterdir()})
    got = []
    monkeypatch.setattr(PR, "do_carrier",
                        lambda d, levelling, placement: got.append(placement) or {"carrier_sha256": "c0"})
    TK.prepare_song("aaaaaaaaaaaa", "crunch", folder=tmp_path / "song")
    assert got == [want]


@pytest.mark.parametrize("stored,want", [(None, CP.ENVELOPE), ({"placement_ms": -1.0}, CP.ENVELOPE),
                                         ({"reading": CP.PHASE}, CP.PHASE)])
def test_the_dial_and_its_second_start_read_as_their_stored_run_was_read(stored, want, tmp_path, monkeypatch):
    """`board_dial_run.make_folder` (its built songs keep no carrier.json: the sealed boards') and
    `board_multi.random_song`, whose carriers must be the stored run's."""
    from learn import board_dial_run as DR
    from learn import board_multi as M

    def write(d, **files):
        d.mkdir(parents=True, exist_ok=True)
        for n, v in files.items():
            (d / f"{n.replace('_', '.')}").write_text(v if isinstance(v, str) else json.dumps(v))
        return {f.name: f for f in d.iterdir()}
    files = write(tmp_path / "stored", window_npz="w", window_json="{}", rebuilt_npy="r", rebuild_json="{}",
                  preset_json={"cls": "crunch"}, **({"carrier_json": {"check": stored}} if stored else {}))
    monkeypatch.setattr(DR, "stored_files", lambda s, t, data=None: files)
    monkeypatch.setattr(DR, "dial_source", lambda s, t, data=None: files["preset.json"])
    monkeypatch.setattr(DR, "write_refusal", lambda p, data=None: None)
    got = []
    monkeypatch.setattr(PR, "do_carrier", lambda d, levelling, placement: got.append(placement) or
                        {"carrier_sha256": "c0"})
    shas = {n: DR.file_sha(f) for n, f in files.items()}
    song = {"files": shas, "dial": {"sha256": shas["preset.json"]}, "stored_cls": "crunch",
            "stored_carrier_sha256": "c0"}
    assert DR.make_folder("dial", "released", "r1", {"songs": {"released/r1": song}}, tmp_path)["check"]["same_carrier"]
    if stored:
        dial = DR.folder("dial", "released", "r1", tmp_path)
        write(dial, carrier_json={"carrier_sha256": "c0", "check": stored},
              route_json={"route": "rebuild", "select": 0, "settings": {}}, preset_json={"cls": "crunch", "select": 0,
                                                                                       "settings": {}, "amp": "a"})

        def loud(*a):
            raise KeyboardInterrupt                                               # the carrier is read before any render
        monkeypatch.setattr(DR, "tame_source", lambda s, t, data=None: files["preset.json"])
        with pytest.raises(KeyboardInterrupt):
            M.random_song("released", "released", "r1", {"songs": {"released/r1": {**song, "tame": song["dial"]}}},
                          {"songs": {"released/r1": {"form": "", "amp": "a", "cls": "crunch", "start": {}, "draws": []}}},
                          tmp_path, loud=loud)
    assert got == [want] * (2 if stored else 1)
