"""Phase 2 of the move to the X editions (`research/masx_checks.py`, ledger `phase_masx_product_checks`): every
measure and rule on synthetic arrays, before anything renders, and the declaration that mirrors them."""

from __future__ import annotations

import json
import math
import pathlib

import pytest

np = pytest.importorskip("numpy")

from research import masx_checks as M  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
SR = M.SR


def _tone(hz=440.0, seconds=2.0, amplitude=0.1, channels=2):
    t = np.arange(int(seconds * SR)) / SR
    x = amplitude * np.cos(2 * np.pi * hz * t)
    return np.stack([x] * channels, axis=1) if channels > 1 else x


def _noise(seconds=2.0, seed=1, amplitude=0.1):
    return amplitude * np.random.default_rng(seed).standard_normal(int(seconds * SR))


# --- measures --------------------------------------------------------------------------------------------------

def test_relative_difference_is_the_residual_against_the_reference():
    ref = _tone()
    assert M.rel_diff_db(ref, ref) == -math.inf
    assert M.rel_diff_db(ref * 1.01, ref) == pytest.approx(-40.0, abs=1e-6)
    assert M.rel_diff_db(ref * 1.1, ref) == pytest.approx(-20.0, abs=1e-6)
    # only the first 0.5 s counts when asked: a difference after it is not seen
    late = ref.copy()
    late[SR:] *= 2
    assert M.rel_diff_db(late, ref, 0.5) == -math.inf and M.rel_diff_db(late, ref) > -10
    with pytest.raises(ValueError, match="silent"):
        M.rel_diff_db(ref, np.zeros_like(ref))
    with pytest.raises(ValueError, match="channel"):
        M.rel_diff_db(ref, ref[:, 0])


def test_the_leading_zero_run_counts_exact_zeros_on_every_channel():
    x = _tone(channels=2)
    x[:480] = 0.0
    assert M.leading_zero_ms(x) == pytest.approx(10.0, abs=0.05)
    x[:481, 0] = 0.0
    x[480, 1] = 1e-12                 # one channel alive ends the run
    assert M.leading_zero_ms(x) == pytest.approx(10.0, abs=0.05)
    assert M.leading_zero_ms(np.zeros((SR, 2))) == pytest.approx(1000.0)
    assert M.leading_zero_ms(_tone(channels=1)) == 0.0


def test_bands_cover_80_hz_to_8_khz():
    centres = M.band_centres()
    assert len(centres) == 21
    assert centres[0] == pytest.approx(78.75, abs=0.01) and centres[-1] == pytest.approx(8000.0)


def test_a_level_change_is_matched_out_and_a_tilt_is_not():
    noise = _noise(seconds=4.0)
    assert M.level_matched_mean_diff_db(noise * 2.0, noise) == pytest.approx(0.0, abs=1e-9)
    tilted = np.convolve(noise, np.ones(8) / 8, mode="same")          # a low-pass, its first null at 6 kHz
    assert M.level_matched_mean_diff_db(tilted, noise) > 1.0


def test_the_repeat_floor_is_measure_eq_basis_s_band_difference():
    """tk-repeat reads its floor the way the renderer's band-noise floors are measured."""
    for module in ("scipy", "soundfile", "pyloudnorm"):
        pytest.importorskip(module)
    from analysis.features import third_octave_bands

    noise = np.stack([_noise(seconds=4.0)] * 2, axis=1)
    assert M.repeat_floor_db(noise * 2.0, noise) == pytest.approx(20 * math.log10(2), abs=1e-6)
    assert M.repeat_floor_db(noise, noise.copy()) == 0.0
    nudged = noise.copy()
    nudged[1000:2000] *= 1.05
    a, b = (third_octave_bands(x.mean(axis=1), SR) for x in (nudged, noise))
    want = max(abs(x - y) for x, y in zip(a["band_db"], b["band_db"]))
    assert M.repeat_floor_db(nudged, noise) == pytest.approx(want) and want > 0


def test_the_wobble_rate_of_a_chorused_sine():
    t = np.arange(6 * SR) / SR
    for rate in (6.7, 2.0):
        x = (1 + 0.3 * np.sin(2 * np.pi * rate * t)) * np.sin(2 * np.pi * 440 * t)
        assert M.wobble_hz(np.stack([x, x], axis=1)) == pytest.approx(rate, abs=0.1)
    assert M.wobble_hz(np.sin(2 * np.pi * 440 * t)) is None            # no modulation, nothing read
    faint = (1 + 0.002 * np.sin(2 * np.pi * 5 * t)) * np.sin(2 * np.pi * 440 * t)
    assert M.wobble_hz(faint) is None                                  # under the 0.5% depth
    with pytest.raises(ValueError):
        M.wobble_hz(np.zeros(SR))


# --- rules ------------------------------------------------------------------------------------------------------

def test_morgan_parity_stops_above_minus_40_db():
    assert M.morgan_parity_rule({"pr12": -52.4, "sw50r": -42.6, "ac20": -60})["code"] == "MQ-parity-holds"
    assert M.morgan_parity_rule({"pr12": -40.0})["code"] == "MQ-parity-holds"        # at -40 is not worse
    stopped = M.morgan_parity_rule({"pr12": -52.4, "sw50r": -39.9})
    assert stopped["code"] == "MQ-parity-stop" and stopped["stop"] and stopped["worst"] == "sw50r"
    with pytest.raises(ValueError):
        M.morgan_parity_rule({})


def test_bit_identity_needs_every_render_equal():
    a = _tone()
    assert M.bit_identity_rule({"p1-new": (a, a.copy()), "p2-changed": (a, a.copy())})["code"] == "MQ-same"
    b = a.copy()
    b[100, 0] = np.nextafter(b[100, 0], 1.0)
    out = M.bit_identity_rule({"p1-new": (a, a.copy()), "p2-changed": (a, b)})
    assert out["code"] == "MQ-differs-stop" and out["stop"] and out["differ"] == ["p2-changed"]
    assert M.bit_identity_rule({"x": (a, a[:-1])})["code"] == "MQ-differs-stop"


def test_the_warm_up_tail_decides_the_pages_pre_roll():
    quiet = M.warmup_tail_rule(-55.0, -70.0)
    assert quiet["code"] == "MQ-tail-quiet" and quiet["page_preroll_s"] == 0.0
    loud = M.warmup_tail_rule(-30.0, -70.0)
    assert loud["code"] == "MQ-tail-preroll" and loud["page_preroll_s"] == 1.0 and loud["preroll_arm_db"] == -70.0
    assert loud["preroll_arm_passes"] is True
    both = M.warmup_tail_rule(-30.0, -35.0)                          # the fallback, without evidence that it helps
    assert both["code"] == "MQ-tail-unproven" and both["page_preroll_s"] == 1.0 and not both["preroll_arm_passes"]
    assert "without evidence" in both["means"]
    assert M.warmup_tail_rule(-40.0, -40.0)["code"] == "MQ-tail-quiet"   # at the bound passes


def test_the_eq_basis_ships_records_its_floor_or_does_not_ship():
    assert M.eq_basis_rule(True, 0.2)["code"] == "MQ-basis-ships"
    assert M.eq_basis_rule(True, 0.23)["calibration"] == {}
    floor = M.eq_basis_rule(True, 0.41)
    assert floor["code"] == "MQ-basis-floor" and floor["calibration"] == {"reused_instance_band_noise_db": 0.41}
    assert M.eq_basis_rule(False, 0.1)["code"] == "MQ-basis-none"
    assert M.eq_basis_rule(True, None)["code"] == "MQ-basis-none"


def test_a_silent_tone_king_x_skips_its_other_rows():
    assert M.tk_first_rule(0.0)["skip_tone_king"] and M.tk_first_rule(0.0)["code"] == "MQ-tk-silent"
    assert M.tk_first_rule(float("nan"))["code"] == "MQ-tk-silent"
    assert M.tk_first_rule(0.2)["code"] == "MQ-tk-renders"


def _arms(none=(0.0, -60.0), warm=(0.0, -60.0), preroll=(0.0, -60.0)):
    """(onset ms, carry-over dB[, lead-in dB]) per arm; the lead-in defaults to silent."""
    return {name: {"onset_ms": [v[0], v[0]], "carry_db": [v[1], v[1] - 1],
                   "lead_in_db": [v[2] if len(v) > 2 else -math.inf] * 4}
            for name, v in (("none", none), ("warm", warm), ("preroll", preroll))}


def test_the_cheapest_passing_arm_sets_the_warm_up_and_the_pre_roll():
    out = M.tk_arm_rule(_arms())
    assert out["code"] == "MQ-arm-none" and out["calibration"] == {"change_warmup_s": 0.0}
    assert out["page_preroll_s"] == 0.0
    out = M.tk_arm_rule(_arms(none=(0.0, -16.5)))                       # X's carry-over, as learn measured Morgan's
    assert out["code"] == "MQ-arm-warm" and out["calibration"] == {"change_warmup_s": 1.0}
    out = M.tk_arm_rule(_arms(none=(380.0, -60.0), warm=(380.0, -60.0)))   # the original's muted start
    assert out["code"] == "MQ-arm-preroll" and out["page_preroll_s"] == 1.5
    assert out["calibration"] == {"change_warmup_s": 0.0}
    edge = M.tk_arm_rule(_arms(none=(10.0, -40.0)))
    assert edge["code"] == "MQ-arm-none"                                 # at the bounds passes
    failed = M.tk_arm_rule(_arms(none=(11.0, -60), warm=(11.0, -60), preroll=(0.0, -39.0)))
    assert failed["code"] == "MQ-arm-fails" and failed["arm"] is None
    assert M.parity_arm(failed) == "preroll" and M.parity_arm(out) == "preroll"
    assert M.parity_arm(M.tk_arm_rule(_arms())) == "none"


def test_amendment_2_adds_the_lead_in_and_expects_the_audits_reading():
    """The audit's figures (first attempt, read after the data): none 27.3 ms of zeros, warm -8 dB in the lead-in,
    preroll passing everything -> MQ-arm-preroll. A lead-in at -40 dB passes; above fails the arm."""
    audit = _arms(none=(27.3, -21.2, -33.6), warm=(0.0, -61.6, -8.2), preroll=(0.0, -62.5, -126.3))
    out = M.tk_arm_rule(audit)
    assert out["code"] == "MQ-arm-preroll" and out["page_preroll_s"] == 1.5
    assert out["calibration"] == {"change_warmup_s": 0.0}
    assert M.tk_arm_rule(_arms(warm=(0.0, -60.0, -40.0)))["code"] == "MQ-arm-none"
    assert M.tk_arm_rule(_arms(none=(0.0, -60.0, -39.0)))["code"] == "MQ-arm-warm"
    with pytest.raises(ValueError, match="before amendment 2"):
        M.tk_arm_rule({a: {"onset_ms": [0], "carry_db": [-60]} for a in ("none", "warm", "preroll")})


def test_the_lead_in_reads_output_in_the_dis_silent_start():
    di = _tone(seconds=2.0, channels=1)
    di[:961] = 0.0
    assert M.di_lead_frames(di) == 961 and M.di_lead_frames(np.zeros(10)) == 10
    clean = _tone(seconds=2.0)
    clean[:961] = 0.0
    assert M.lead_in_db(clean, 961) == -math.inf
    tail = _tone(seconds=2.0)
    tail[:961] *= 10 ** (-8 / 20)                                     # a warm-up tail 8 dB under steady
    assert M.lead_in_db(tail, 961) == pytest.approx(-8.0, abs=0.05)   # a 20 ms window of a tone
    with pytest.raises(ValueError):
        M.lead_in_db(tail, 0)


def test_tone_king_parity_is_bounded_by_the_originals_own_repeat():
    inside = {"clean": {"x_vs_original_db": 0.3, "original_repeat_db": 0.4},
              "crunch": {"x_vs_original_db": 0.5, "original_repeat_db": 0.5}}
    assert M.tk_parity_rule(inside)["code"] == "MQ-tk-carries"
    outside = dict(inside, crunch={"x_vs_original_db": 0.51, "original_repeat_db": 0.5})
    out = M.tk_parity_rule(outside)
    assert out["code"] == "MQ-tk-unconfirmed" and out["outside"] == ["crunch"]
    exact = {"clean": {"x_vs_original_db": 0.01, "original_repeat_db": 0.0}}
    assert M.tk_parity_rule(exact)["code"] == "MQ-tk-unconfirmed"        # a bit-exact original bounds at zero


def test_the_fresh_repeat_sets_reproducibility_or_its_band_noise():
    assert M.tk_repeat_rule(True, 0.0)["calibration"] == {"fresh_process_reproducible": True}
    noisy = M.tk_repeat_rule(False, 1.2345678)
    assert noisy["code"] == "MQ-repeat-noise"
    assert noisy["calibration"] == {"fresh_process_reproducible": False, "fresh_process_band_noise_db": 1.234568}
    # not bit-exact never records a zero floor (the renderer refuses one), however small the difference
    for tiny in (0.0, 1e-9, 4e-7):
        floor = M.tk_repeat_rule(False, tiny)["calibration"]["fresh_process_band_noise_db"]
        assert floor > 0 and floor == M.REPEAT_FLOOR_MIN_DB


def test_the_chorus_follows_its_labels_or_is_crossed():
    assert M.tk_chorus_rule(6.7, 2.0)["code"] == "MQ-chorus-labels"
    assert M.tk_chorus_rule(2.0, 6.7)["code"] == "MQ-chorus-crossed"
    assert M.tk_chorus_rule(None, 6.7)["code"] == "MQ-chorus-unread"
    assert M.tk_chorus_rule(3.0, 3.0)["code"] == "MQ-chorus-unread"


def test_decide_applies_each_rows_rule_to_stored_measures():
    a = _tone()
    assert M.decide("bit-identity", {"pairs": {"x": (a, a)}})["code"] == "MQ-same"
    assert M.decide("model-path", {})["code"] == "MQ-model-waits"
    assert M.decide("tk-chorus", {"rate_high_hz": 6.7, "rate_low_hz": 2.0})["code"] == "MQ-chorus-labels"
    assert M.decide("eq-basis", {"loads": True, "floor_db": 0.1})["code"] == "MQ-basis-ships"
    with pytest.raises(KeyError):
        M.decide("nope", {})


def test_every_code_is_reachable_and_named_once():
    produced = set()
    produced |= {M.morgan_parity_rule({"a": v})["code"] for v in (-50, -30)}
    produced |= {M.bit_identity_rule({"a": (x, y)})["code"] for x, y in ((_tone(), _tone()), (_tone(), _tone() * 2))}
    produced |= {M.warmup_tail_rule(v, w)["code"] for v, w in ((-50, -70), (-30, -70), (-30, -30))}
    produced |= {M.eq_basis_rule(*v)["code"] for v in ((True, 0.1), (True, 0.5), (False, None))}
    produced |= {M.decide("model-path", {})["code"]}
    produced |= {M.tk_first_rule(v)["code"] for v in (0.0, 0.5)}
    produced |= {M.tk_arm_rule(a)["code"] for a in (
        _arms(), _arms(none=(0, -10)), _arms(none=(50, -60), warm=(50, -60)),
        _arms(none=(50, -60), warm=(50, -60), preroll=(50, -60)))}
    produced |= {M.tk_parity_rule({"a": {"x_vs_original_db": v, "original_repeat_db": 0.5}})["code"] for v in (0.1, 1)}
    produced |= {M.tk_repeat_rule(b, 1.0)["code"] for b in (True, False)}
    produced |= {M.tk_chorus_rule(*v)["code"] for v in ((6, 2), (2, 6), (None, None))}
    assert produced == set(M.CODES)


# --- the declaration --------------------------------------------------------------------------------------------

def _declaration():
    return json.loads((ROOT / "docs" / "dev-test-ledger.json").read_text(encoding="utf-8"))[M.PHASE]


def test_the_ledger_declares_these_rows_codes_and_bounds():
    d = _declaration()
    assert d["codes"] == M.CODES
    assert d["order"] == list(M.ROW_ORDER)
    assert {row: v["renders"] for row, v in d["rows"].items()} == M.RENDERS
    c = d["constants"]
    assert (c["stop_rel_db"], c["carry_rel_db"], c["carry_window_s"], c["zero_run_ms"], c["basis_floor_db"]) == (
        M.STOP_REL_DB, M.CARRY_REL_DB, M.CARRY_WINDOW_S, M.ZERO_RUN_MS, M.BASIS_FLOOR_DB)
    assert [tuple(a) for a in c["arms"]] == list(M.ARMS)
    assert d["learn_commit"] == M.LEARN_COMMIT
    assert d["renders"]["declared"] == 118 and d["renders"]["waiting"] == 12
    assert set(d["frozen_after_stop_1"]) == {"match/renderer_au.py", "scripts/au_render_server.swift",
                                             "scripts/au_probe.swift", "packs/layout.py",
                                             "packs/morgan/manifest.json: the x_layout block"}
    assert d["constants"]["repeat_floor_min_db"] == M.REPEAT_FLOOR_MIN_DB


def test_the_baselines_are_generates_and_the_riff_ships():
    assert M.DI.exists() and M.DI.parent.name == "riffs"
    skill = (ROOT / "skills" / "generate" / "SKILL.md").read_text()
    for rel in list(M.MORGAN_CLEAN.values()) + list(M.TONEKING_BASELINES.values()):
        assert f"`{rel}`" in skill, rel
    assert M.MORGAN_X.name == "Morgan Amps Suite X" and M.TONEKING_X.name == "Tone King Imperial MKII X"


def test_the_run_refuses_an_out_folder_in_the_repository_and_needs_the_learn_worktree(tmp_path):
    with pytest.raises(SystemExit, match="outside the repository"):
        M._guards(ROOT / "runs" / "masx")
    with pytest.raises(SystemExit):
        M.main(["run", "--out", str(tmp_path)])          # bit-identity runs by default: it needs the worktree
    with pytest.raises(SystemExit, match="checkout of"):
        M._check_learn_worktree(ROOT)                    # this branch is not 85fdbf41


def test_the_original_renders_unwarmed_in_morgan_parity():
    """ML's anchor compared X against the original as it always rendered: no changed-state warm-up."""
    original = M._original_morgan_class()("morgan", process_policy="fresh")
    try:
        assert original.change_warmup_s == 0.0 and original._au_triple()["subtype"] == "NMAS"
        assert "change_warmup_s" not in original._quality_identity()
    finally:
        original.close()


def test_rules_prints_without_rendering(capsys):
    M.main(["rules"])
    out = capsys.readouterr().out
    assert "model-path: 12 renders (declared, not run)" in out and "MQ-arm-fails" in out


def test_morgan_parity_compares_from_a_quarter_second_on():
    """Amendment 1: the original, unwarmed, starts from silence; X, warmed, plays from the first sample. A cold start
    like the first attempt's (silent, then rising over 0.2 s) stops the whole-render measure and passes from 0.25 s."""
    assert M.PARITY_START_S == 0.25
    original = _tone(seconds=10.0)
    original[:int(0.01 * SR)] = 0.0
    ramp = np.clip(np.arange(int(0.2 * SR)) / (0.2 * SR), 0, 1)[:, None]
    original[:len(ramp)] *= ramp
    x = _tone(seconds=10.0) * (1 + 10 ** (-48 / 20))                      # -48 dB off once both play
    whole, windowed = M.rel_diff_db(x, original), M.rel_diff_db(x, original, start_s=M.PARITY_START_S)
    assert whole > M.STOP_REL_DB and M.morgan_parity_rule({"pr12": whole})["code"] == "MQ-parity-stop"
    assert windowed == pytest.approx(-48.0, abs=0.01)
    assert M.morgan_parity_rule({"pr12": windowed})["code"] == "MQ-parity-holds"
    # start_s shifts both renders alike, and composes with `seconds`
    late = _tone(seconds=2.0)
    late[SR:] *= 2
    assert M.rel_diff_db(late, _tone(seconds=2.0), 0.5, start_s=0.5) == -math.inf
    assert M.rel_diff_db(late, _tone(seconds=2.0), 0.5, start_s=0.75) > -10


def test_the_ledger_amendment_declares_the_window_and_keeps_the_rule():
    ledger = json.loads((ROOT / "docs" / "dev-test-ledger.json").read_text(encoding="utf-8"))
    amendment = ledger[M.PHASE + "_amendment_1"]
    assert amendment["new_measure"]["start_s"] == M.PARITY_START_S
    assert amendment["rule"]["stop_rel_db"] == M.STOP_REL_DB
    assert "after" in amendment["decided"] and "orchestrator" in amendment["decided"]


def test_the_ledger_declares_amendment_2_before_the_re_run():
    ledger = json.loads((ROOT / "docs" / "dev-test-ledger.json").read_text(encoding="utf-8"))
    amendment = ledger[M.PHASE + "_amendment_2"]
    assert "after" in amendment["decided"] and "2026-11-23" in amendment["decided"]
    assert "lead-in" in amendment["rule"] and "refuses Tone King X" in amendment["rule"]
    assert (M.LEAD_IN_REL_DB, M.CARRY_REL_DB, M.ZERO_RUN_MS) == (-40.0, -40.0, 10.0)
