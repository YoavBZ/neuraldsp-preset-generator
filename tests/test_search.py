"""The four search stages, against targets built with the answer known.

Every test renders through the synthetic chain, so a "budget" here is small and
real: the point is not that CMA-ES converges — that is Hansen's problem, not this
repository's — but that each stage does the accounting it claims, spends what it
says it spends, and abstains where abstaining is right.
"""

from __future__ import annotations

import json
import math
import pathlib
from unittest import mock

import pytest

pytest.importorskip("numpy", reason="needs the analysis extra")
pytest.importorskip("scipy", reason="needs the analysis extra")

import numpy as np

from analysis import io, refchain
from analysis.fingerprint import fingerprint
from match import search as S
from match import space as SP
from match.renderer_synth import SyntheticRenderer
from match.store import Run, Store
from tests import fixtures_audio as fx

SR = fx.SAMPLE_RATE
AMP = "sw50r"


def di():
    return fx.plucks(seconds=2.5, gap=0.9, seed=13)


def printed(audio):
    return fingerprint(io.from_samples(audio, SR), regime="probe", excerpt_s=None)


@pytest.fixture(scope="module")
def space():
    return SP.build("morgan", amp=AMP)


@pytest.fixture(scope="module")
def seed(space):
    """Every control mid-range, effects off, the EQ and the cab section on.

    `selectedAmp` is set *after* the loop on purpose: it is itself an enum dimension,
    so a loop that assigns every enum its first member overwrites it with AC20 — and
    then `amp_prefix` returns `ac20`, every `sw50r` dimension is dormant, and the
    screen finds three parameters instead of eighteen. That cost half an hour once.
    """
    values = {}
    for dimension in space.dimensions:
        if dimension.key == "selectedAmp":
            continue
        if dimension.switch:
            values[(dimension.module, dimension.key)] = (
                dimension.key.endswith("EQActive")
                or dimension.key.endswith("sectionActive"))
        elif dimension.kind == "enum":
            values[(dimension.module, dimension.key)] = int(
                sorted(dimension.members, key=int)[0])
        else:
            low, high = dimension.bounds()
            values[(dimension.module, dimension.key)] = dimension.quantise(
                (low + high) / 2.0)
    values[("", "selectedAmp")] = 2
    return values


@pytest.fixture(scope="module")
def target(space, seed):
    """A render differing from the seed in volume, treble and bass."""
    probe = di()
    scorer = S.Evaluator(SyntheticRenderer(), printed(probe), probe, space)
    truth = dict(seed)
    truth[(f"{AMP}Amp", f"{AMP}Volume")] = 80.0
    truth[(f"{AMP}Amp", f"{AMP}Treble")] = 22.0
    truth[(f"{AMP}Amp", f"{AMP}Bass")] = 72.0
    return printed(refchain.render(probe, scorer._settings(truth)))


# --- the evaluator ----------------------------------------------------------


def test_the_seed_is_live_and_the_amp_resolves(space, seed):
    """The fixture's own precondition, asserted rather than assumed, because getting
    it wrong makes every test below pass while measuring almost nothing."""
    assert space.amp_prefix(seed) == AMP
    live = space.active(seed)
    assert len(live) > 30, f"only {len(live)} dimensions live under the seed"
    assert any(d.module == f"{AMP}Amp" for d in live)


def test_a_render_is_only_paid_for_once(space, seed, target):
    """The cache is the reason the store exists: the optimiser revisits vectors, the
    re-rank re-renders the shortlist, and a render is the only expensive thing."""
    probe = di()
    with Store() as store:
        store.start_run(Run(run_id="r"))
        evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space,
                                store=store, run_id="r")
        first = evaluator.evaluate(seed)
        assert evaluator.renders == 1 and evaluator.cache_hits == 0

        again = evaluator.evaluate(seed)
        assert evaluator.renders == 1, "the second call must not render"
        assert evaluator.cache_hits == 1
        assert again.total == pytest.approx(first.total)

        evaluator.evaluate(seed, use_cache=False)
        assert evaluator.renders == 2, "an explicit repeat must bypass the cache"
        assert evaluator.cache_hits == 1


def test_nonreproducible_screen_measures_objective_repeatability(space, seed, target):
    """A 25 Hz dB outlier is not a scalar-objective floor."""
    from dataclasses import replace

    class DeterministicButDeclaredVariable(SyntheticRenderer):
        def metadata(self):
            return replace(
                super().metadata(), reproducible=False, band_noise_db=5.228794,
            )

    evaluator = S.Evaluator(
        DeterministicButDeclaredVariable(), target, di(), space,
    )
    screened = S.screen(
        evaluator, seed, only=[f"{AMP}Amp/{AMP}Volume"],
    )

    assert screened.floor == S.SENSITIVITY_FLOOR
    assert evaluator.renders == 7, "five repeats plus two range endpoints"


def test_nonreproducible_screen_uses_the_range_of_several_varying_renders(
    space, seed, target,
):
    from dataclasses import replace

    class AlternatingRenderer(SyntheticRenderer):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def metadata(self):
            return replace(super().metadata(), reproducible=False)

        def render(self, di, settings=None, **kwargs):
            result = super().render(di, settings, **kwargs)
            self.calls += 1
            # A real non-reproducible backend changes samples under identical
            # inputs. Alternate a plainly audible level so the scalar score—not
            # metadata—has an observed range the screen must retain.
            gain = 0.5 if self.calls == S.NONREPRODUCIBLE_SCREEN_SAMPLES else 1.0
            return replace(result, audio=result.audio * gain)

    evaluator = S.Evaluator(AlternatingRenderer(), target, di(), space)
    screened = S.screen(
        evaluator, seed, only=[f"{AMP}Amp/{AMP}Volume"],
    )

    assert evaluator.renders == 7
    assert screened.floor > S.SENSITIVITY_FLOOR


def test_incomplete_nonreproducible_floor_uses_metadata_and_is_reported(
    space, seed, target,
):
    from dataclasses import replace
    from match.renderer import RenderError

    class OneFailedRepeat(SyntheticRenderer):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def metadata(self):
            return replace(
                super().metadata(), reproducible=False, band_noise_db=0.6,
            )

        def render(self, di, settings=None, **kwargs):
            self.calls += 1
            if self.calls == 3:
                raise RenderError("deliberate repeat failure")
            return super().render(di, settings, **kwargs)

    evaluator = S.Evaluator(OneFailedRepeat(), target, di(), space)
    screened = S.screen(
        evaluator, seed, only=[f"{AMP}Amp/{AMP}Volume"],
    )

    assert screened.repeat_failures == 1
    assert screened.floor == pytest.approx(0.2)  # 0.6 dB / the 3 dB band scale


def test_nonreproducible_renderer_never_reads_a_cached_score(space, seed, target):
    from dataclasses import replace

    class VariableContract(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

    with Store() as store:
        store.start_run(Run(run_id="variable"))
        evaluator = S.Evaluator(
            VariableContract(), target, di(), space,
            store=store, run_id="variable",
        )
        evaluator.evaluate(seed)
        evaluator.evaluate(seed)

        assert evaluator.renders == 2
        assert evaluator.cache_hits == 0


def test_paired_profile_requires_and_scores_the_reference_waveform(space, seed):
    """The profile's 0.9 residual weight must reach a real production score.

    A fingerprint cannot supply this term. With the samples supplied, the exact
    deterministic render reaches the residual floor while a wrong tone does not.
    """
    probe = di()
    renderer = SyntheticRenderer()
    settings = dict(seed)
    settings[(f"{AMP}Amp", f"{AMP}Volume")] = 80.0
    helper = S.Evaluator(renderer, printed(probe), probe, space)
    reference = renderer.render(probe, helper._settings(settings)).audio
    target = printed(reference)

    with pytest.raises(S.SearchError, match="reference samples"):
        S.Evaluator(renderer, target, probe, space, profile="paired-v1")

    evaluator = S.Evaluator(renderer, target, probe, space,
                            profile="paired-v1", reference_audio=reference)
    exact = evaluator.evaluate(settings)
    wrong = evaluator.evaluate(seed)

    assert exact.objectives["residual"] == pytest.approx(0.0)
    assert wrong.objectives["residual"] > exact.objectives["residual"]
    assert exact.total < wrong.total


def test_the_same_vector_at_another_input_level_is_a_different_trial(space, seed,
                                                                    target):
    """Not a cache hit: a quieter DI drives the amp less hard, so it is a different
    render of the same parameters and it scores differently for a reason that has
    nothing to do with the parameters."""
    probe = di()
    with Store() as store:
        store.start_run(Run(run_id="r"))
        evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space,
                                store=store, run_id="r")
        evaluator.evaluate(seed)
        evaluator.evaluate(seed, di=np.asarray(probe) * 0.5, offset_db=-6.0)

        assert evaluator.renders == 2 and evaluator.cache_hits == 0
        offsets = sorted(t.di_offset_db for t in store.trials("r"))
        assert offsets == [-6.0, 0.0]


def test_a_backend_a_parameter_is_unknown_to_is_not_sent_it(space, seed, target):
    """The synthetic chain models 45 of Morgan's 132 and refuses the rest outright,
    which is correct of it and would otherwise turn every trial into an error."""
    renderer = SyntheticRenderer()
    supported = {"/".join(key) if isinstance(key, tuple) else key
                 for key in renderer.parameter_specs()}
    evaluator = S.Evaluator(renderer, target, di(), space)
    sent = evaluator._settings(seed)

    assert sent, "something has to be sent"
    assert set(sent) <= supported
    unmodelled = [d.path for d in space.dimensions if d.path not in supported]
    assert unmodelled, "the fixture is pointless if the backend models everything"
    assert not (set(sent) & set(unmodelled))


def test_the_prior_terms_abstain_without_a_seed_to_deviate_from(space, seed, target):
    """`0.0` would tell the objective that every candidate is exactly what a person
    would have dialled. With nothing to deviate from there is no deviation."""
    without = S.Evaluator(SyntheticRenderer(), target, di(), space)
    assert without._prior_deviation(seed) is None
    assert without._complexity(seed) is None

    with_seed = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    assert with_seed._prior_deviation(seed) == pytest.approx(0.0)
    assert with_seed._complexity(seed) == pytest.approx(0.0)

    moved = dict(seed)
    moved[(f"{AMP}Amp", f"{AMP}Volume")] = 100.0
    assert with_seed._prior_deviation(moved) > 0.0
    assert 0.0 < with_seed._complexity(moved) < 1.0


# --- the screen -------------------------------------------------------------


def test_the_screen_costs_two_renders_per_parameter_and_says_which(space, seed,
                                                                  target):
    """The whole reason it is worth doing: the cost is knowable before it is spent,
    and it turns 125 dimensions into something CMA-ES can work in."""
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    s = S.screen(evaluator, seed)
    searched, frozen, probes, movement = s.searched, s.frozen, s.probes, s.movement

    candidates = len(searched) + len(frozen)
    assert candidates > 10, f"only {candidates} parameters were screened"
    assert evaluator.renders == 1 + 2 * candidates, (
        f"{evaluator.renders} renders for {candidates} parameters plus a baseline"
    )
    assert len(probes) == evaluator.renders
    assert searched, "some parameter has to move the objective"
    assert set(searched) & set(frozen) == set()
    # The movement of every parameter, not only the frozen ones: the report's most
    # useful column was a dash for every row the screen had kept, because `searched`
    # was a bare list and the number measured for it was discarded.
    assert set(movement) == set(searched) | set(frozen)
    assert all(path in movement for path in searched)

    # Strongest first: the order a caller reads, and the order CMA-ES benefits from
    # when its budget runs out mid-generation. Weakest-first spends the last renders
    # on the controls that matter least.
    moved = [movement[path] for path in searched]
    assert moved == sorted(moved, reverse=True), dict(zip(searched, moved))
    assert moved[0] > moved[-1], "the fixture needs a spread to order at all"


def test_the_screens_probes_are_candidates_not_waste(space, seed, target):
    """Forty renders that were paid for and scored. A parameter at an extreme is a
    legitimate parameter vector, and on one measured run a probe scored 0.525 while
    the whole CMA-ES stage found nothing better than 0.694."""
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    probes = S.screen(evaluator, seed).probes

    scored = [p for p in probes if p.objectives]
    assert len(scored) > 10
    assert all(p.values for p in scored), "a probe has to carry the vector it scored"
    # And they differ from each other, so they are genuinely different vectors.
    assert len({p.total for p in scored}) > 5


def test_the_screen_does_not_screen_switches_or_selectors(space, seed, target):
    """Turning an effect off changes what is *reachable* rather than shifting a
    value, so the topology loop owns them — and a gradient over a mic-type index is
    a gradient over the order somebody listed them in."""
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    s = S.screen(evaluator, seed)
    searched, frozen = s.searched, s.frozen

    seen = set(searched) | set(frozen)
    for dimension in space.dimensions:
        if dimension.switch or dimension.kind == "enum":
            assert dimension.path not in seen, dimension.path


def test_a_parameter_that_cannot_be_screened_is_frozen_but_not_called_inert(
        space, seed, target):
    """A render that failed at an extreme taught nothing about that parameter.
    Freezing it is still right; recording zero movement would be a claim it moved
    nothing, which is a measurement nobody made.

    Constructed rather than hoped for: the gate has to be *on* for its threshold to
    reach the sound at all, and at 0 dB it silences everything. An earlier version of
    this asserted the same thing with the gate off, where `gateThreshold` is dormant
    and never screened — so it was asserting about a parameter that was not there.
    """
    with_gate = dict(seed)
    with_gate[("parameters", "gateActive")] = True
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space,
                            recipe=with_gate)
    s = S.screen(evaluator, with_gate,
                 only=["parameters/gateThreshold", f"{AMP}Amp/{AMP}Volume"])
    searched, frozen, silences = s.searched, s.frozen, s.silences

    assert "parameters/gateThreshold" in frozen
    assert "parameters/gateThreshold" in silences, (
        "one extreme silenced the render, and that is a measured fact about the "
        "control rather than a failure to measure it"
    )
    assert f"{AMP}Amp/{AMP}Volume" in searched, "the control that does work survives"

    # And the movement recorded for it is the end that *did* render, measured against
    # the baseline. This was hardcoded to `0.0`, so the report printed `0.0000` under
    # "distance moved" for a control that had moved the score — on Morgan's own
    # `gateThreshold`, by four times the floor. A fabricated measurement is worse than
    # an absent one: a reader checking the freeze decision against it concludes the
    # screen was right.
    #
    # Recomputed here rather than compared against a literal, because a literal is the
    # same mistake one level up — the first version of this assertion asserted the 0.04
    # from another fixture's run and failed at 0.0021, which is a real measurement of
    # *this* target.
    dimension = next(d for d in space.dimensions
                     if d.path == "parameters/gateThreshold")
    low, high = dimension.bounds()
    live = high if silences["parameters/gateThreshold"] == low else low
    at_live = dict(with_gate)
    at_live[("parameters", "gateThreshold")] = dimension.quantise(live)
    expected = abs(evaluator.evaluate(at_live).total
                   - evaluator.evaluate(with_gate).total)

    moved = s.movement["parameters/gateThreshold"]
    assert moved == pytest.approx(expected), (
        f"recorded {moved:.4f} for a control whose live end moved the score by "
        f"{expected:.4f}"
    )
    assert moved > 0.0, "and it is not the zero the code used to invent"
    # It is frozen anyway, and for the stated reason rather than by the arithmetic
    # happening to fall out that way: with one extreme unscoreable the screen has no
    # bound on the control's effect, so it has nothing to hand an optimiser.
    assert "parameters/gateThreshold" not in searched


def test_the_screen_refuses_a_seed_it_cannot_measure_against(space, seed, target):
    """Every movement is measured against the baseline, so a baseline that produced
    nothing comparable means the screen has no scale at all.

    The seed itself has to be the silent one — a silent *target* still compares, its
    spectrum is simply the spectrum of silence.
    """
    silent = dict(seed)
    silent[("parameters", "gateActive")] = True
    silent[("parameters", "gateThreshold")] = 0.0
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=silent)
    assert evaluator.evaluate(silent).objectives == {}, "the seed must render silent"

    with pytest.raises(S.SearchError) as raised:
        S.screen(evaluator, silent)
    assert "nothing to compare against" in str(raised.value)


# --- topology ---------------------------------------------------------------


def test_topologies_are_a_product_and_default_to_the_seed_alone(space, seed):
    """Passing nothing returns the seed, which is the honest default: guessing which
    of Morgan's 32 switches are worth enumerating is not something this can know."""
    assert len(S.topologies(space, seed)) == 1

    two = S.topologies(space, seed, switches=["delay/delayActive"])
    assert len(two) == 2
    assert {v[("delay", "delayActive")] for v in two} == {False, True}

    four = S.topologies(space, seed, switches=["delay/delayActive",
                                              "reverb/reverbActive"])
    assert len(four) == 4

    selectors = S.topologies(space, seed, selectors=["cabParameters/leftMicType"])
    members = space.by_path("cabParameters", "leftMicType").members
    assert len(selectors) == len(members)


def test_a_continuous_parameter_is_refused_as_a_switch(space, seed):
    with pytest.raises(S.SearchError) as raised:
        S.topologies(space, seed, switches=[f"{AMP}Amp/{AMP}Volume"])
    assert "not a switch" in str(raised.value)


# --- the Pareto archive -----------------------------------------------------


def make(total: float, **dimensions) -> S.Candidate:
    objectives = {"total": total, **dimensions}
    return S.Candidate(values={"x": total}, objectives=objectives, total=total)


def test_domination_is_per_dimension_not_on_the_scalar():
    """The scalar is one weighting of many, and the point of an archive is to keep
    the answers a different weighting would prefer."""
    names = ["timbre", "ambience"]
    even = make(0.5, timbre=0.5, ambience=0.5)
    better = make(0.4, timbre=0.4, ambience=0.4)
    traded = make(0.5, timbre=0.1, ambience=0.9)

    assert better.dominates(even, names)
    assert not even.dominates(better, names)
    # A trade is not domination, however the scalars compare.
    assert not better.dominates(traded, names)
    assert not traded.dominates(better, names)


def test_a_dimension_only_one_side_measured_cannot_order_them():
    """Scoring an unmeasured dimension as zero would make every candidate that could
    not measure it look better than one that could."""
    names = ["timbre", "ambience"]
    both = make(0.5, timbre=0.5, ambience=0.5)
    partial = make(0.4, timbre=0.4)

    assert partial.dominates(both, names), "on timbre alone it is better"
    assert not both.dominates(partial, names)


def test_the_archive_thins_to_perceptually_distinct_entries():
    """A shortlist of five presets differing by 0.005 is a shortlist of one that
    wastes four listening comparisons.

    The crowd has to be mutually **non-dominated** for the thinning to be what
    collapses it. An earlier version gave every crowd member the same two dimensions,
    so they dominated each other and the front was one candidate before any thinning
    happened — the test passed with `distinct` removed entirely.
    """
    # Each trades a little timbre for a little ambience, so none dominates another,
    # and all five sit within 0.008 of each other in both.
    crowd = [make(0.50 + 0.001 * i,
                  timbre=0.50 + 0.002 * i, ambience=0.50 - 0.002 * i)
             for i in range(5)]
    apart = make(0.90, timbre=0.90, ambience=0.90)

    front = S.pareto(crowd, ["timbre", "ambience"], limit=5)
    for one in crowd:
        for other in crowd:
            if one is not other:
                assert not one.dominates(other, ["timbre", "ambience"]), (
                    "the crowd must be non-dominated or this tests domination"
                )
    assert len(front) == 1, f"five near-identical candidates are one: {front}"

    # And with the threshold below their separation, all five are kept — so the
    # thinning is doing the work rather than the domination check. Patched rather than
    # passed: `distinct` was an argument nothing but this line ever set, which made it
    # look tunable by callers who had no reason to tune it.
    with mock.patch.object(S, "DISTINCT_OBJECTIVE", 0.0):
        assert len(S.pareto(crowd, ["timbre", "ambience"], limit=5)) == 5

    # A genuinely different candidate survives the thinning.
    with_apart = S.pareto(crowd + [apart], ["timbre", "ambience"], limit=5)
    assert len(with_apart) == 1, "apart is dominated, so it is not on the front"
    totals = [c.total for c in with_apart]
    assert totals == sorted(totals), "kept in score order"


def test_the_shortlists_first_entry_is_the_recommendation():
    """`best` is what every caller prints and what the CLI writes as `match-1.json`,
    so returning the last of the shortlist instead of the first would recommend the
    worst candidate it found."""
    result = S.SearchResult(shortlist=[make(0.2, timbre=0.2), make(0.9, timbre=0.9)])
    assert result.best.total == pytest.approx(0.2)
    assert S.SearchResult().best is None


def test_separation_is_the_largest_gap_not_the_smallest():
    """Two presets that differ audibly in *one* respect are two presets. Taking the
    smallest gap instead collapses them: a pair 0.8 apart in timbre and identical in
    ambience separates by 0.005, so the archive keeps one of them."""
    # Non-dominated, or the archive drops one before the thinning is consulted: each
    # is better than the other somewhere.
    one = make(0.5, timbre=0.10, ambience=0.900)
    other = make(0.5, timbre=0.90, ambience=0.895)

    assert S._separation(one, other, ["timbre", "ambience"]) == pytest.approx(0.8)
    kept = S.pareto([one, other], ["timbre", "ambience"], limit=5)
    assert len(kept) == 2, "a big difference in one dimension is a real difference"


def test_the_archive_ignores_candidates_that_never_scored():
    front = S.pareto([S.Candidate(values={}), make(0.4, timbre=0.4)], ["timbre"])
    assert len(front) == 1 and front[0].total == pytest.approx(0.4)


# --- robustness -------------------------------------------------------------


def test_the_rerank_orders_by_the_worst_input_level(space, seed, target):
    """A preset that matches at one input level and falls apart at another is not a
    match. Ordered by the worst rather than the mean, on purpose."""
    probe = di()
    evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space, recipe=seed)
    louder = dict(seed)
    louder[(f"{AMP}Amp", f"{AMP}Volume")] = 95.0
    shortlist = [evaluator.evaluate(seed), evaluator.evaluate(louder)]
    before = evaluator.renders

    reranked, caveats = S.robustness_rerank(evaluator, shortlist)

    assert evaluator.renders == before + 2 * len(shortlist), (
        "two extra renders per candidate, one per offset"
    )
    for candidate in reranked:
        assert set(candidate.by_level) == {-6.0, 0.0, 6.0}
        assert candidate.worst_level == max(candidate.by_level.values())
    worsts = [c.worst_level for c in reranked]
    assert worsts == sorted(worsts)
    assert isinstance(caveats, list)


def test_the_rerank_really_shifts_the_input_by_six_decibels(space, seed, target):
    """The `by_level` keys are labels. `10 ** (offset / 20)` mutated to `/ 10` makes the
    gain 3.98× instead of 2.0× — so every "±6 dB of input level" in the report, the CLI
    and the caveats becomes a statement about ±12 dB, and breakup depends strongly on
    level. The keys were checked and the signal was not.
    """
    probe = np.asarray(di(), dtype=np.float64)
    reference = float(np.sqrt(np.mean(probe ** 2)))
    seen = []

    class Watching(SyntheticRenderer):
        def render(self, di_samples, settings, **kwargs):
            array = np.asarray(di_samples, dtype=np.float64)
            seen.append(float(np.sqrt(np.mean(array ** 2))) / reference)
            return super().render(di_samples, settings, **kwargs)

    evaluator = S.Evaluator(Watching(), target, probe, space, recipe=seed)
    candidate = evaluator.evaluate(seed)
    seen.clear()
    S.robustness_rerank(evaluator, [candidate])

    ratios = sorted(round(value, 4) for value in seen)
    expected = sorted(round(10.0 ** (offset / 20.0), 4)
                      for offset in S.ROBUSTNESS_OFFSETS_DB)
    assert ratios == expected, (
        f"the DI was scaled by {ratios}, which is "
        f"{[round(20 * math.log10(r), 1) for r in ratios]} dB, not "
        f"{list(S.ROBUSTNESS_OFFSETS_DB)}"
    )


def test_a_stateful_backend_scores_each_shortlist_level_more_than_once(
    space, seed, target,
):
    """One render is a sample when the backend is not a function of its inputs, and
    a shortlist ordered on samples publishes an ordering it cannot support."""
    from dataclasses import replace

    class Stateful(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

    evaluator = S.Evaluator(Stateful(), target, di(), space, recipe=seed)
    louder = dict(seed)
    louder[(f"{AMP}Amp", f"{AMP}Volume")] = 95.0
    shortlist = [evaluator.evaluate(seed), evaluator.evaluate(louder)]
    before = evaluator.renders

    reranked, _ = S.robustness_rerank(evaluator, shortlist)

    # Three observations of each of three levels, less the one the search already
    # paid for at the reference level.
    per_candidate = 2 * S.SHORTLIST_REPLICATES + (S.SHORTLIST_REPLICATES - 1)
    assert evaluator.renders == before + per_candidate * len(shortlist)
    for candidate in reranked:
        assert candidate.replicates == S.SHORTLIST_REPLICATES
        assert set(candidate.by_level) == {-6.0, 0.0, 6.0}
        assert set(candidate.by_level_spread) == {-6.0, 0.0, 6.0}


def test_a_reproducible_backend_is_not_made_to_render_the_same_thing_twice(
    space, seed, target,
):
    """A second render of a deterministic backend is a copy of the first."""
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    candidate = evaluator.evaluate(seed)
    before = evaluator.renders

    S.robustness_rerank(evaluator, [candidate])

    assert evaluator.renders == before + len(S.ROBUSTNESS_OFFSETS_DB)
    assert candidate.replicates == 1
    assert candidate.by_level_spread == {}


def test_replicates_are_averaged_while_levels_are_still_taken_at_their_worst():
    """The two words are the design: variation between renders of the same settings
    is the backend's and gets averaged, variation across input level is the preset's
    and gets the worst case. Taking the worst of both would rank presets by which
    one drew the unluckiest render."""
    import itertools

    from match.renderer import RenderMetadata

    scores = itertools.chain([0.40, 0.60], itertools.repeat(0.50))

    class Drifting(SyntheticRenderer):
        def metadata(self):
            return RenderMetadata(renderer_id="synthetic", sample_rate=48000,
                                  block_size=512, reproducible=False,
                                  band_noise_db=0.2)

    evaluator = S.Evaluator(Drifting(), None, di(), S.Space([], {}), recipe={})
    evaluator.evaluate = lambda *args, **kwargs: S.Candidate(  # type: ignore
        values={}, objectives={"total": 1.0}, total=next(scores))
    candidate = S.Candidate(values={}, objectives={"total": 0.5}, total=0.50)

    S.robustness_rerank(evaluator, [candidate], offsets_db=(6.0,))

    assert candidate.by_level[0.0] == pytest.approx(0.50), (
        "0.50 handed in, 0.40 and 0.60 rendered: the mean, not the worst"
    )
    assert candidate.by_level_spread[0.0] == pytest.approx(0.20)
    # +6 dB drew 0.50 three times, so it is the quieter level — and the candidate's
    # worst is still the max across levels rather than the max across renders.
    assert candidate.by_level[6.0] == pytest.approx(0.50)
    assert candidate.worst_level == pytest.approx(0.50), (
        "0.60 was observed, but at a level whose mean is 0.50: worst across "
        "levels, mean across replicates"
    )


def _ranked(worst: float, spread: float, observations: int = 3) -> "S.Candidate":
    """A candidate whose worst level is `worst`, measured with `spread` there."""
    candidate = S.Candidate(values={}, objectives={}, total=worst)
    candidate.by_level = {0.0: worst - 0.05, 6.0: worst}
    candidate.by_level_spread = {6.0: spread}
    candidate.by_level_observations = {0.0: observations, 6.0: observations}
    candidate.replicates = observations
    return candidate


def test_two_candidates_inside_the_backends_own_variation_are_not_ranked():
    """Something has to come first, but a reader choosing what to audition is
    entitled to know the gap is smaller than the evidence can resolve."""
    best, second = _ranked(0.500, 0.09), _ranked(0.530, 0.08)

    inside = S._indistinguishable([best, second], S.SHORTLIST_REPLICATES)
    outside = S._indistinguishable([best, second], 1)

    assert any("not evidence" in caveat for caveat in inside)
    assert any("0.030 apart" in caveat for caveat in inside)
    assert outside == [], "a backend that repeats itself has no such doubt"


def test_a_wobble_at_a_level_that_decides_nothing_does_not_blur_the_ranking():
    """Pooling every level's spread let a −6 dB wobble call two candidates a coin
    toss when both worst levels were measured with no spread at all."""
    best, second = _ranked(1.0, 0.0), _ranked(3.0, 0.0)
    for candidate in (best, second):
        candidate.by_level[-6.0] = 0.2
        candidate.by_level_spread[-6.0] = 0.5

    assert S._indistinguishable([best, second], S.SHORTLIST_REPLICATES) == []


def test_the_threshold_is_the_error_of_the_means_not_the_spread_of_renders():
    """Averaging three observations is most of the point of replicating them. A
    rule that compared the gap against a raw single-render spread called a
    three-sigma separation indistinguishable two times in five."""
    spread = 0.30                       # peak-to-peak of three renders
    sigma = spread / S._RANGE_TO_SIGMA[3]
    error = math.sqrt(2) * sigma / math.sqrt(3)
    resolution = S.INDISTINGUISHABLE_ERRORS * error

    inside = S._indistinguishable(
        [_ranked(0.50, spread), _ranked(0.50 + resolution * 0.8, spread)],
        S.SHORTLIST_REPLICATES,
    )
    outside = S._indistinguishable(
        [_ranked(0.50, spread), _ranked(0.50 + resolution * 1.5, spread)],
        S.SHORTLIST_REPLICATES,
    )

    assert inside and not outside
    assert error < spread, (
        "the point of the fix: the means resolve better than one render does"
    )


def test_a_level_scored_once_cannot_order_two_candidates_and_says_so():
    """The silent path was backwards: the pair with the least evidence behind its
    ordering got no warning at all, because no spread had been recorded to compare
    against."""
    best, second = _ranked(0.50, 0.09), _ranked(0.90, 0.08)
    best.by_level_spread.pop(6.0)
    best.by_level_observations[6.0] = 1

    caveats = S._indistinguishable([best, second], S.SHORTLIST_REPLICATES)

    assert any("scored once rather than repeatedly" in caveat
               for caveat in caveats), caveats
    assert any("Listen to both" in caveat for caveat in caveats)


def test_the_resolution_threshold_is_named_rather_than_implied():
    """A one-sigma line went quiet on a fifth of genuine ties. Whatever the number
    is, it has to be a decision someone can find and change."""
    assert S.INDISTINGUISHABLE_ERRORS == 2.0
    caveats = S._indistinguishable(
        [_ranked(0.50, 0.09), _ranked(0.51, 0.08)], S.SHORTLIST_REPLICATES,
    )

    assert any("standard errors" in caveat for caveat in caveats)


def test_a_level_that_loses_a_render_says_so_and_counts_what_it_got(
    space, seed, target,
):
    """Three asked for, two obtained, and the report has to say two — the field
    exists because a mean of three and a single render differ, so a field that
    says three and means one is worse than not having it."""
    from dataclasses import replace

    from match.renderer import RenderError

    class OneBadRender(SyntheticRenderer):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

        def render(self, di_samples, settings=None, **kwargs):
            self.calls += 1
            if self.calls == 2:
                raise RenderError("deliberate failure")
            return super().render(di_samples, settings, **kwargs)

    evaluator = S.Evaluator(OneBadRender(), target, di(), space, recipe=seed)
    candidate = evaluator.evaluate(seed)

    _, caveats = S.robustness_rerank(evaluator, [candidate])

    assert candidate.by_level_observations[0.0] < S.SHORTLIST_REPLICATES
    assert set(candidate.by_level) == {-6.0, 0.0, 6.0}, (
        "a level that lost one render of three is measured, not unknown"
    )
    assert any("thinner evidence" in caveat for caveat in caveats)


def test_the_budget_reserves_what_a_stateful_rerank_actually_spends(space, seed,
                                                                    target):
    """The reserve is a promise about the fixed costs, and replication made the
    re-rank four times what the promise said."""
    from dataclasses import replace

    class Stateful(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

    with Store() as store:
        store.start_run(Run(run_id="reserve"))
        result = S.search(Stateful(), target, di(), space, seed, budget=120,
                          shortlist=2, store=store, run_id="reserve",
                          rng=np.random.default_rng(0))

    assert result.renders <= 120, result.caveats
    assert all(candidate.by_level_observations.get(0.0) == S.SHORTLIST_REPLICATES
               for candidate in result.shortlist)


def test_the_rerank_says_when_it_changed_the_order(seed):
    """The whole value of the stage is in this caveat: without it a caller reads the
    reordered list and never learns that the reference-level winner lost.

    Constructed rather than rendered, which is why `_rerank_and_explain` is split out:
    getting a real search to produce a fragile winner on demand is not something a
    test can arrange.
    """
    fragile = S.Candidate(values=dict(seed), objectives={"total": 0.1}, total=0.1)
    fragile.by_level = {0.0: 0.1, -6.0: 9.0, 6.0: 0.2}
    steady = S.Candidate(values=dict(seed), objectives={"total": 0.5}, total=0.5)
    steady.by_level = {0.0: 0.5, -6.0: 0.5, 6.0: 0.5}
    reranked, caveats = S._rerank_and_explain([fragile, steady])

    assert reranked[0] is steady
    assert any("only works at one input level" in c for c in caveats), caveats


# --- the whole pass ---------------------------------------------------------


def test_a_search_improves_the_objective_and_accounts_for_its_budget(space, seed,
                                                                     target):
    """The end-to-end claim, with the arithmetic checked rather than trusted."""
    probe = di()
    with Store() as store:
        store.start_run(Run(run_id="r", budget=90))
        before = S.Evaluator(SyntheticRenderer(), target, probe, space,
                             recipe=seed).evaluate(seed).total
        result = S.search(SyntheticRenderer(), target, probe, space, seed,
                          budget=90, shortlist=2, store=store, run_id="r",
                          rng=np.random.default_rng(0))

        assert result.shortlist, result.caveats
        assert result.best.total < before, f"{before:.3f} -> {result.best.total:.3f}"
        assert result.searched and result.frozen is not None
        # The renders the search reports are the trials the store holds.
        assert store.summary("r")["trials"] == result.renders
        assert all(c.by_level for c in result.shortlist), "everything is re-ranked"


def test_a_budget_too_small_for_the_optimiser_says_so_rather_than_pretending(
        space, seed, target):
    """Screening has a fixed cost and the re-rank has another, and both are paid
    before CMA-ES gets what is left. A run that could not search has to say it."""
    result = S.search(SyntheticRenderer(), target, di(), space, seed,
                      budget=1, shortlist=1, rng=np.random.default_rng(0))

    assert any("optimiser never ran" in c for c in result.caveats), result.caveats
    assert any("Raise --budget" in c for c in result.caveats)
    assert result.shortlist, "the seed and the screen still give an answer"


def test_going_over_budget_is_reported_rather_than_hidden(space, seed, target):
    """The screen's cost is 2 per parameter and cannot be part-paid, so a budget
    below it is exceeded. Silently exceeding it would make every render count in
    every report a guess."""
    result = S.search(SyntheticRenderer(), target, di(), space, seed,
                      budget=4, shortlist=1, rng=np.random.default_rng(0))

    assert result.renders > 4
    assert any("against a budget of 4" in c for c in result.caveats), result.caveats


def test_a_zero_budget_is_refused_at_the_door(space, seed, target):
    with pytest.raises(S.SearchError):
        S.search(SyntheticRenderer(), target, di(), space, seed, budget=0)


def test_frozen_parameters_keep_their_seed_value_through_the_search(space, seed,
                                                                   target):
    """"Frozen" has to mean *held*, not merely unmentioned: a decode that filled the
    unsearched dimensions from a vector would move them all to whatever CMA-ES last
    sampled."""
    result = S.search(SyntheticRenderer(), target, di(), space, seed,
                      budget=80, shortlist=1, rng=np.random.default_rng(0))
    assert result.frozen, "some parameter should be frozen on this material"

    winner = result.best.values
    for path in result.frozen:
        module, _, key = path.rpartition("/")
        assert winner[(module, key)] == seed[(module, key)], path


def test_a_second_reference_is_not_served_the_first_ones_score(space, seed):
    """One store, one directory, two runs — which is the designed workflow, since
    `open_store` gives every `--out-dir` one `trials.sqlite3`. Keyed on the render
    address the second run got the first run's objectives against different audio,
    wrote zero trial rows, and reported a headline scored against the wrong
    recording."""
    probe = di()
    scorer = S.Evaluator(SyntheticRenderer(), printed(probe), probe, space)
    first_audio = refchain.render(probe, scorer._settings(
        {**seed, (f"{AMP}Amp", f"{AMP}Volume"): 80.0}))
    second_audio = refchain.render(probe, scorer._settings(
        {**seed, (f"{AMP}Amp", f"{AMP}Treble"): 15.0}))
    first = printed(first_audio)
    second = printed(second_audio)

    with Store() as store:
        store.start_run(Run(run_id="one"))
        store.start_run(Run(run_id="two"))
        a = S.Evaluator(SyntheticRenderer(), first, probe, space, store=store,
                        run_id="one", recipe=seed)
        b = S.Evaluator(SyntheticRenderer(), second, probe, space, store=store,
                        run_id="two", recipe=seed)
        truth = S.Evaluator(SyntheticRenderer(), second, probe, space, recipe=seed)

        a.evaluate(seed)
        scored = b.evaluate(seed)

        assert b.cache_hits == 0 and b.renders == 1
        assert scored.total == pytest.approx(truth.evaluate(seed).total)
        assert store.summary("two")["trials"] == 1, "a real trial, not a phantom hit"

        # And the same profile change is also a different score.
        paired = S.Evaluator(SyntheticRenderer(), second, probe, space, store=store,
                            run_id="two", recipe=seed, profile="paired-v1",
                            reference_audio=second_audio)
        paired.evaluate(seed)
        assert paired.cache_hits == 0

        # The waveform is part of a paired score even when the fingerprint object
        # is unchanged. Otherwise a caller correcting a mismatched DI/reamp pair in
        # the same out-dir would receive the old residual from cache.
        other_waveform = S.Evaluator(
            SyntheticRenderer(), second, probe, space, store=store,
            run_id="two", recipe=seed, profile="paired-v1",
            reference_audio=first_audio)
        other_waveform.evaluate(seed)
        assert other_waveform.cache_hits == 0

        # And so is a different *seed*, which is the third component of the key and the
        # one nothing checked. `prior_deviation` and `complexity` are distances from the
        # recipe, so the same parameters against the same reference under two seeds are
        # two different scores — which is exactly what happens when a second run in the
        # same --out-dir uses another template, or adds --no-invert.
        moved_seed = {**seed, (f"{AMP}Amp", f"{AMP}Bass"): 90.0}
        other_recipe = S.Evaluator(SyntheticRenderer(), first, probe, space,
                                   store=store, run_id="one", recipe=moved_seed)
        rescored = other_recipe.evaluate(seed)
        assert other_recipe.cache_hits == 0, (
            "the seed is part of what a score means, so it has to be part of the key"
        )
        assert rescored.total != pytest.approx(a.evaluate(seed).total), (
            "and the two scores differ, or there would be nothing to get wrong"
        )

        # While a genuine repeat of the same question is still free.
        before = a.renders
        a.evaluate(seed)
        assert a.renders == before


def test_the_same_search_again_is_the_same_search(space, seed, target):
    """Its scores come from the cache and still cost budget. When they were free, the
    second run of one command searched further and gave another preset."""
    with Store() as store:
        runs = []
        for run_id in ("first", "again"):
            store.start_run(Run(run_id=run_id))
            runs.append(S.search(SyntheticRenderer(), target, di(), space, seed,
                                 budget=98, shortlist=2, store=store, run_id=run_id,
                                 fallbacks=[seed], output_control="parameters/outputGain",
                                 rng=np.random.default_rng(0)))
    first, again = runs
    assert again.renders == 0 and again.cache_hits == first.renders + first.cache_hits
    assert [(c.values, c.total, c.by_level) for c in again.shortlist] == \
        [(c.values, c.total, c.by_level) for c in first.shortlist]
    # Nor does it claim that a budget it answered from the cache went unspent.
    unspent = ["budget was spent" in " ".join(run.caveats) for run in runs]
    assert unspent[0] == unspent[1]


def test_an_interrupted_search_resumes_into_the_same_answer(space, seed, target):
    class Stops(SyntheticRenderer):
        left = 60

        def _render(self, *args):
            self.left -= 1
            if self.left < 0:
                raise KeyboardInterrupt
            return super()._render(*args)

    def go(renderer, store, run_id):
        store.start_run(Run(run_id=run_id))
        return S.search(renderer, target, di(), space, seed, budget=98, shortlist=2,
                        store=store, run_id=run_id, rng=np.random.default_rng(0))

    with Store() as store, Store() as clean:
        with pytest.raises(KeyboardInterrupt):
            go(Stops(), store, "interrupted")
        resumed, whole = go(SyntheticRenderer(), store, "resumed"), go(SyntheticRenderer(), clean, "whole")
    assert resumed.renders == whole.renders - 60
    assert [(c.values, c.total) for c in resumed.shortlist] == [(c.values, c.total) for c in whole.shortlist]


def test_another_scorer_is_never_served_the_old_ones_scores(
        space, seed, target, monkeypatch, tmp_path):
    """Not a changed source, and not a changed profile under its old name."""
    import copy
    import shutil

    from analysis import compare

    root = pathlib.Path(S.__file__).resolve().parents[1]
    assert {path.relative_to(root).as_posix() for path in S.SCORING_SOURCES} >= {
        "analysis/compare.py", "analysis/features.py", "analysis/fingerprint.py",
        "analysis/io.py", "analysis/align.py", "match/search.py"}

    with Store() as store:
        store.start_run(Run(run_id="r"))

        def hits():
            evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space,
                                    store=store, run_id="r", recipe=seed)
            evaluator.evaluate(seed)
            return evaluator.cache_hits

        assert (hits(), hits()) == (0, 1)
        for changed in S.SCORING_SOURCES:
            copied = tmp_path / changed.name
            shutil.copy(changed, copied)
            copied.write_text(copied.read_text() + "\n# another scorer\n")
            with monkeypatch.context() as patched:
                patched.setattr(S, "SCORING_SOURCES", tuple(
                    copied if source == changed else source for source in S.SCORING_SOURCES))
                assert hits() == 0, changed
        profiles = copy.deepcopy(compare._profiles())
        profiles["unpaired-v1"]["weights"]["level"] = 0.5
        with monkeypatch.context() as patched:
            patched.setattr(compare, "_profiles", lambda: profiles)
            assert hits() == 0


def test_two_excerpts_of_one_file_have_different_score_keys(seed):
    """The file hash is the same; the measured samples are not."""
    import numpy as np

    source = io.from_samples(np.concatenate([
        fx.band_limited(seconds=2.0, high=1200, seed=3),
        fx.band_limited(seconds=2.0, low=2500, high=8000, seed=4),
    ]), SR)
    short = fingerprint(source, regime="probe", excerpt_s=1.0)
    long = fingerprint(source, regime="probe", excerpt_s=3.0)
    assert short.source["sha256"] == long.source["sha256"]
    assert S._scoring_key("render", short, "unpaired-v1", seed) != \
        S._scoring_key("render", long, "unpaired-v1", seed)


def test_a_seed_value_of_exactly_zero_is_not_read_as_absent(space, seed, target):
    """`_get(seed, d) or d.bounds()[0]` treated 0.0 as missing, because 0.0 is falsy,
    so a parameter sitting at zero started the optimiser at the *bottom* of its range.
    The bundled `Example_Clean_PR12.xml` has 35 continuous dimensions at exactly 0.0,
    including all nine EQ bands whose range is −12..+12 — so zero is the middle."""
    band = space.by_path(f"{AMP}EQ", f"{AMP}EQBand1")
    assert band.bounds() == (-12.0, 12.0), "zero has to be mid-range for this to bite"

    at_zero = dict(seed)
    at_zero[(f"{AMP}EQ", f"{AMP}EQBand1")] = 0.0
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=at_zero)
    evaluated, _ = S.refine(evaluator, at_zero, [band.path], 12,
                            rng=np.random.default_rng(0))

    assert evaluated, "one generation has to run"
    gains = [c.values[(f"{AMP}EQ", f"{AMP}EQBand1")] for c in evaluated]
    # Sampling starts at the mean, so the samples straddle zero rather than piling up
    # against −12. With the bug every one of them sat in the bottom of the range.
    assert min(gains) < 0.0 < max(gains), gains
    assert sum(gains) / len(gains) == pytest.approx(0.0, abs=4.0), gains


def test_the_budget_reserves_every_fixed_cost(space, seed, target):
    """The per-variant seed render was not reserved, so a run overspent by exactly the
    variant count — one with no switches enumerated, thirty-two with five."""
    for budget in (98, 60):
        result = S.search(SyntheticRenderer(), target, di(), space, seed,
                          budget=budget, shortlist=3,
                          rng=np.random.default_rng(0))
        assert result.renders <= budget, (
            f"budget {budget}: spent {result.renders}"
        )


def test_the_vector_the_caller_started_from_is_on_the_shortlist(space, seed):
    """`fallbacks=` is what stops a near-perfect template only getting worse: matching
    the bundled PR12 preset against a render of *itself* scored 0.069 for the template,
    0.593 after the inversion, and 0.408 after the search recovered what it could — and
    0.408 was the answer handed back. Nothing in the suite passed `fallbacks=` at all,
    so deleting the line that evaluates them survived every test including the CLI's.

    Constructed the same way the regression was: the target is a render of `seed`, so
    `seed` is the exact answer and the search cannot beat it. It only appears in the
    shortlist if it was put there.
    """
    probe = di()
    scorer = S.Evaluator(SyntheticRenderer(), printed(probe), probe, space)
    perfect = printed(refchain.render(probe, scorer._settings(seed)))

    result = S.search(SyntheticRenderer(), perfect, probe, space,
                      {**seed, (f"{AMP}Amp", f"{AMP}Volume"): 20.0},
                      budget=90, shortlist=1, fallbacks=[seed],
                      rng=np.random.default_rng(0))

    assert result.best is not None
    assert result.best.total < 0.05, (
        f"the exact answer was handed in as a fallback and the best was "
        f"{result.best.total:.4f}; it was not considered"
    )


def test_the_screens_probes_are_used_and_not_only_returned(space, seed, target):
    """A probe is a real parameter vector that was rendered and scored, and on the run
    §12c records one of them (0.525) beat everything CMA-ES found (0.694). `screen`
    returning them was tested; `search` putting them in the candidate pool was not, so
    `candidates = list(probes)` → `[]` re-binned a third of the budget undetectably.

    Made observable by putting the answer *at an extreme*: the target is a render of the
    seed with one control at the top of its range, so the screen's probe for that control
    is nearly the exact answer and CMA-ES starting from mid-range will not beat it. The
    budget is large enough to reach the optimiser, which is where the mutation lives —
    an earlier version of this test used a budget so small that the run took the
    "optimiser never ran" branch, which has its own copy of the line and passed.
    """
    probe = di()
    scorer = S.Evaluator(SyntheticRenderer(), printed(probe), probe, space)
    extreme = dict(seed)
    volume = space.by_path(f"{AMP}Amp", f"{AMP}Volume")
    extreme[(f"{AMP}Amp", f"{AMP}Volume")] = volume.bounds()[1]
    at_extreme = printed(refchain.render(probe, scorer._settings(extreme)))

    evaluator = S.Evaluator(SyntheticRenderer(), at_extreme, probe, space, recipe=seed)
    screened = S.screen(evaluator, seed)
    probe_totals = {round(c.total, 9) for c in screened.probes if c.objectives}
    assert len(probe_totals) > 5, "the screen has to have scored several vectors"

    result = S.search(SyntheticRenderer(), at_extreme, probe, space, seed,
                      budget=evaluator.renders + 40, shortlist=3,
                      rng=np.random.default_rng(0))

    assert result.unsearched is None, "this has to reach the optimiser to be a test"
    assert result.shortlist, "something has to come back"
    assert round(result.best.total, 9) in probe_totals, (
        f"the answer sits at a control's extreme, which the screen rendered and scored, "
        f"and the best returned was {result.best.total:.4f} — not one of the "
        f"{len(probe_totals)} probes already paid for"
    )


def test_every_vector_the_optimiser_asks_for_is_inside_the_declared_range():
    """The property the bounds handling actually has, asserted on the samples rather than
    on an internal.

    `refine` used to carry a measured table claiming that clipping the distribution's
    *mean* as well as the sample mattered a thousandfold, and removing the clip survived
    every test — because the clip was dead. The new mean is `weights @ selected` with
    positive weights summing to one over rows that were already clipped, so it is a
    convex combination of points in the box and cannot leave it. Reproducing the table
    gives identical digits either way, and with the optimum placed outside the box both
    variants pin the mean at exactly 0.000.

    Which leaves the real invariant: no vector handed to a renderer is out of range. That
    is what a plugin would reject, and it is checked here on the arithmetic itself so it
    holds for any weights a future change might use.
    """
    for mu in (1, 3, 8):
        raw = np.array([math.log(mu + 0.5) - math.log(i + 1) for i in range(mu)])
        weights = raw / raw.sum()
        assert (weights > 0).all(), "a negative weight would break the convexity"
        assert weights.sum() == pytest.approx(1.0)

        # Selected rows are always clipped samples, so the extremes are the corners.
        rng = np.random.default_rng(0)
        for _ in range(50):
            selected = np.clip(rng.standard_normal((mu, 6)) * 3.0, 0.0, 1.0)
            mean = weights @ selected
            assert mean.min() >= 0.0 and mean.max() <= 1.0, mean


def test_a_frozen_parameter_that_did_move_is_not_called_inert(space, seed, target):
    """The caveat said four parameters "moved the objective by less than 0.01" when
    their measured movements were 0.062, 0.062, 0.109 and 0.070 — every one well clear
    of the floor and cut by the quantile instead. The report repeated the claim in
    prose next to a table showing 0.109."""
    result = S.search(SyntheticRenderer(), target, di(), space, seed, budget=80,
                      shortlist=1, rng=np.random.default_rng(0))

    below = [p for p, v in result.frozen.items()
             if not np.isnan(v) and v < S.SENSITIVITY_FLOOR]
    weakest = [p for p, v in result.frozen.items()
               if not np.isnan(v) and v >= S.SENSITIVITY_FLOOR]

    for caveat in result.caveats:
        if "moved the objective by less than" in caveat:
            assert below, f"nothing was below the floor, but: {caveat}"
            assert caveat.startswith(f"{len(below)} of"), caveat
    if weakest:
        assert any("weakest" in c for c in result.caveats), (
            f"{len(weakest)} parameters were cut by the quantile with no caveat: "
            f"{result.caveats}"
        )


def test_the_optimiser_stops_when_its_step_is_finer_than_the_controls(space, seed,
                                                                     target):
    """A step floor was the first attempt and it guaranteed the waste it was meant to
    prevent: 1e-4 in unit space is 0.0024 dB against an EQ band's 0.25 dB quantum, so
    once the step reached the floor every render repeated one already made."""
    paths = [f"{AMP}EQ/{AMP}EQBand{i}" for i in range(1, 5)]
    dimensions = [S._dimension(space, path) for path in paths]
    step = S._quantisation_step(dimensions)
    assert 0.0 < step < 0.01, step

    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    evaluated, caveats = S.refine(evaluator, seed, paths, 400,
                                  rng=np.random.default_rng(0))
    if len(evaluated) < 400:
        assert any("finer than the smallest change" in c for c in caveats), caveats

    # And it does not stop *immediately*, which is what the assertion above allows on
    # its own: inverting the comparison to `step > quantisation_step` satisfies every
    # line of it — the caveat is there, the budget is under-spent — while ending the
    # search after one generation. Measured on this fixture: 53 renders of 120 and a
    # score three times worse. So the count of generations is the thing to pin.
    lambda_ = S.generation_size(len(paths))
    assert len(evaluated) > 2 * lambda_, (
        f"the optimiser ran {len(evaluated) // lambda_} generation(s) of "
        f"{lambda_} against a 400-render budget; a well-posed run does not stop there"
    )


def test_the_optimiser_gets_better_within_a_single_refine(space, seed, target):
    """Recombining the *worst* μ samples instead of the best passed every test in this
    file: the end-to-end winner is often one of the screen's probes, so nothing checked
    that CMA-ES itself improves. Measured, that mutation cost 0.144 → 0.463.

    Compared first generation against last rather than best-so-far, because best-so-far
    is monotone by construction and would pass with the selection reversed.
    """
    paths = [f"{AMP}Amp/{AMP}Volume", f"{AMP}Amp/{AMP}Treble", f"{AMP}Amp/{AMP}Bass"]
    lambda_ = S.generation_size(len(paths))
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    evaluated, _ = S.refine(evaluator, seed, paths, 8 * lambda_,
                            rng=np.random.default_rng(0))
    assert len(evaluated) >= 4 * lambda_, "not enough generations to compare"

    totals = [c.total for c in evaluated]
    first = min(totals[:lambda_])
    last = min(totals[-lambda_:])
    assert last < first, (
        f"the last generation's best was {last:.4f} against the first's {first:.4f} — "
        f"the distribution is not moving towards better samples"
    )


def test_the_screen_freezes_the_weakest_movers_and_not_the_strongest(space, seed,
                                                                    target):
    """`ordered[cut:]` reversed to `ordered[:len(ordered) - cut]` froze the two
    strongest movers, and every test passed — the caveat still said "the weakest 25%"
    and the report still printed the numbers under that heading. The invariant is an
    ordering between the two sets, and nothing asserted it."""
    s = S.screen(evaluator_for(space, target, seed), seed)
    frozen_measured = [v for p, v in s.frozen.items()
                       if not S._isnan(v) and p not in s.silences]
    searched_measured = [s.movement[p] for p in s.searched if p in s.movement]
    assert frozen_measured and searched_measured, "both sets have to be non-empty"

    assert min(searched_measured) >= max(frozen_measured) - 1e-12, (
        f"a frozen parameter moved the score by {max(frozen_measured):.4f} while a "
        f"searched one moved it by only {min(searched_measured):.4f}"
    )


def test_the_quantile_cut_is_the_documented_fraction():
    """The constant can be changed to 0.75 and only the caveat's wording follows, so
    the arithmetic is pinned here instead: the cut is a fraction of what cleared the
    floor, taken weakest-first."""
    above = {f"p{i}": 0.1 * (i + 1) for i in range(8)}
    ordered = sorted(above, key=lambda p: above[p])
    cut = int(len(ordered) * S.SENSITIVITY_QUANTILE)

    assert cut == 2, f"25% of 8 is 2, not {cut}"
    kept = ordered[cut:]
    assert kept == ["p2", "p3", "p4", "p5", "p6", "p7"]
    assert min(above[p] for p in kept) > max(above[p] for p in ordered[:cut])


def evaluator_for(space, target, seed):
    return S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)


def test_a_candidate_never_re_rendered_does_not_crash_the_reorder():
    """`worst_level` is None for it, and formatting that with `:.3f` raised — on
    exactly the constructed input this function was split out to make testable."""
    unmeasured = S.Candidate(values={}, objectives={"total": 0.2}, total=0.2)
    steady = S.Candidate(values={}, objectives={"total": 0.5}, total=0.5)
    steady.by_level = {0.0: 0.5, -6.0: 0.5, 6.0: 0.5}

    reranked, caveats = S._rerank_and_explain([unmeasured, steady])
    assert reranked[0] is steady, "a measured candidate outranks an unmeasured one"
    assert isinstance(caveats, list)


def test_a_bypassed_section_is_never_sent_to_the_backend(space, seed, target):
    """`_settings` filters through `active()`, and without it a render is charged for
    moving controls inside a bypassed section: 26 settings became 45, twelve of them
    delay parameters sent while `delayActive` was False."""
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space)
    off = dict(seed)
    off[("delay", "delayActive")] = False
    off[("delay", "delayTime")] = 400.0
    off[("delay", "delayMix")] = 70.0

    sent = evaluator._settings(off)
    assert "delay/delayActive" in sent, "the switch itself is still stated"
    assert "delay/delayTime" not in sent, sent
    assert "delay/delayMix" not in sent, sent

    on = dict(off)
    on[("delay", "delayActive")] = True
    with_delay = evaluator._settings(on)
    assert "delay/delayTime" in with_delay
    assert len(with_delay) > len(sent), "switching it on reaches more controls"


def test_a_control_the_backend_cannot_be_driven_with_is_not_screened(space, seed,
                                                                    target):
    """Screening it renders the backend's indifference rather than the control, and
    reports 0.0000 movement — a measurement of something that was never driven, which
    the screen's own docstring says it must not do."""
    renderer = SyntheticRenderer()
    supported = {"/".join(k) if isinstance(k, tuple) else k
                 for k in renderer.parameter_specs()}
    unmodelled = [d.path for d in space.active(seed)
                  if not d.switch and d.kind != "enum" and d.path not in supported]
    assert unmodelled, "the fixture is pointless if the backend models everything"

    evaluator = S.Evaluator(renderer, target, di(), space, recipe=seed)
    s = S.screen(evaluator, seed)
    searched, frozen, movement = s.searched, s.frozen, s.movement

    for path in unmodelled:
        assert path not in searched, path
        assert path not in frozen, f"{path} was reported as measured at 0.0"
        assert path not in movement, path


def test_decoding_a_sample_holds_every_parameter_it_did_not_search(space, seed):
    """"Frozen" has to mean *held*. Decoding from an empty dict instead left the
    unsearched dimensions absent, so a CMA-ES winner would have carried two values
    where the seed had ninety-two — and the end-to-end test could not see it, because
    the winner is usually a screen probe rather than a decoded vector."""
    paths = [f"{AMP}Amp/{AMP}Volume", f"{AMP}Amp/{AMP}Treble"]
    dimensions = [S._dimension(space, path) for path in paths]

    decoded = S._decode(space, dimensions, [1.0, 0.0], seed)

    assert len(decoded) == len(seed), "every key the seed had"
    assert decoded[(f"{AMP}Amp", f"{AMP}Volume")] == pytest.approx(100.0)
    assert decoded[(f"{AMP}Amp", f"{AMP}Treble")] == pytest.approx(0.0)
    # And everything else is exactly what it was.
    for key, value in seed.items():
        if key in {(d.module, d.key) for d in dimensions}:
            continue
        assert decoded[key] == value, key


def test_the_optimisers_first_step_is_the_documented_one(space, seed, target):
    """`INITIAL_SIGMA` is the width of the first generation, and both directions are
    wrong in a way no assertion caught: at 0.001 every sample lands on the seed and
    the search does nothing, at 5.0 they saturate against the bounds."""
    assert S.INITIAL_SIGMA == 0.15
    paths = [f"{AMP}Amp/{AMP}Volume"]
    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)

    def volumes(sigma):
        evaluated, _ = S.refine(evaluator, seed, paths, 12, sigma=sigma,
                                rng=np.random.default_rng(0))
        return [c.values[(f"{AMP}Amp", f"{AMP}Volume")] for c in evaluated]

    default = volumes(S.INITIAL_SIGMA)
    spread = max(default) - min(default)
    assert 5.0 < spread < 80.0, (
        f"the first generation has to explore without saturating: {sorted(default)}"
    )
    seeded = seed[(f"{AMP}Amp", f"{AMP}Volume")]
    assert min(default) < seeded < max(default), "and it straddles the seed"

    tiny = volumes(0.001)
    assert max(tiny) - min(tiny) < 1.0, f"0.001 explores nothing: {sorted(tiny)}"
    huge = volumes(5.0)
    assert sum(1 for v in huge if v in (0.0, 100.0)) > len(huge) // 2, (
        f"5.0 saturates against the bounds: {sorted(huge)}"
    )


def test_a_generation_that_all_failed_stops_rather_than_chasing_it(space, seed,
                                                                  target):
    """Moving the mean towards a failure is moving it towards nothing. Without the
    early stop a backend that fails every render spent 56 of a 60-render budget and
    emitted no caveat at all."""
    class Broken(SyntheticRenderer):
        def _render(self, di, settings):
            from match.renderer import RenderError

            raise RenderError("this backend is broken")

    evaluator = S.Evaluator(Broken(), target, di(), space, recipe=seed)
    evaluated, caveats = S.refine(evaluator, seed, [f"{AMP}Amp/{AMP}Volume"], 60,
                                  rng=np.random.default_rng(0))

    assert evaluator.renders < 20, (
        f"{evaluator.renders} renders spent on a backend that failed every one"
    )
    assert any("failed to render" in c for c in caveats), caveats


# --- the pool ---------------------------------------------------------------


def test_a_pool_scores_a_batch_exactly_as_the_one_at_a_time_path_does(
    space, seed, target,
):
    """The whole claim. A pool may only make the same run faster — if it changes
    a number, every measurement in this repository taken with it is a different
    experiment from the ones taken without."""
    from match.pool import RendererPool

    vectors = [dict(seed) for _ in range(6)]
    for index, values in enumerate(vectors):
        values[(f"{AMP}Amp", f"{AMP}Volume")] = 40.0 + index * 8.0

    serial = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    one_at_a_time = [serial.evaluate(values) for values in vectors]

    pooled = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    with RendererPool(SyntheticRenderer, workers=3) as pool:
        pooled.pool = pool
        batched = pooled.evaluate_many(vectors)

    assert [c.total for c in batched] == [c.total for c in one_at_a_time]
    assert [c.objectives for c in batched] == [c.objectives for c in one_at_a_time]
    assert pooled.renders == serial.renders


def test_a_pool_returns_results_in_the_order_it_was_given_them(space, seed, target):
    """Not the order they finish in. A population reordered by machine load is a
    search whose answer depends on how busy the machine was."""
    import time as _time
    from match.pool import RendererPool

    class Uneven(SyntheticRenderer):
        """Later jobs finish first."""

        def render(self, di_samples, settings=None, **kwargs):
            volume = (settings or {}).get(f"{AMP}Amp/{AMP}Volume", 0.0)
            _time.sleep(max(0.0, (90.0 - float(volume)) / 400.0))
            return super().render(di_samples, settings, **kwargs)

    vectors = [dict(seed) for _ in range(4)]
    for index, values in enumerate(vectors):
        values[(f"{AMP}Amp", f"{AMP}Volume")] = 30.0 + index * 20.0

    evaluator = S.Evaluator(Uneven(), target, di(), space, recipe=seed)
    with RendererPool(Uneven, workers=4) as pool:
        evaluator.pool = pool
        batched = evaluator.evaluate_many(vectors)

    assert [c.values[(f"{AMP}Amp", f"{AMP}Volume")] for c in batched] == [
        30.0, 50.0, 70.0, 90.0
    ]


def test_a_pool_that_is_not_the_evaluators_backend_is_refused(space, seed, target):
    """The guard has to read the object that renders. Every render in a batch comes
    from a pool member, while the cache key and the sample rate the audio is read
    at come from the evaluator's own renderer — so a reproducible evaluator holding
    a non-reproducible pool would score across instances *and* file the trials
    under the wrong backend."""
    from dataclasses import replace

    from match.pool import PoolError, RendererPool

    class Stateful(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    with RendererPool(Stateful, workers=2) as pool:
        evaluator.pool = pool
        with pytest.raises(S.SearchError, match="reproducible=false"):
            evaluator.evaluate_many([dict(seed), dict(seed)])

    class OtherVersion(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), plugin_version="9.9.9")

    evaluator = S.Evaluator(SyntheticRenderer(), target, di(), space, recipe=seed)
    with RendererPool(OtherVersion, workers=2) as pool:
        evaluator.pool = pool
        with pytest.raises(PoolError, match="not comparable|describes"):
            evaluator.evaluate_many([dict(seed), dict(seed)])


def test_a_closed_pool_cannot_hand_out_a_renderer():
    """`close()` used to empty `_members` and leave them in the free queue, so a
    later render succeeded — and on a real backend started a fresh plugin instance
    that nothing tracked and a second close could not stop."""
    from match.pool import PoolError, RendererPool

    pool = RendererPool(SyntheticRenderer, workers=2)
    pool.close()

    assert pool.workers == 0
    with pytest.raises(PoolError, match="closed"):
        pool.render_one(di(), {})


def test_an_interrupted_pool_build_closes_members_that_finish_late(monkeypatch):
    """Ctrl-C during plugin startup is the likely interrupt: Tone King can spend
    46 seconds appearing to do nothing. A builder finishing after `close()` used
    to append a live renderer to an abandoned pool that no second close could
    find."""
    import threading

    from match.pool import RendererPool

    release = threading.Event()
    all_done = threading.Event()
    made = []
    finished = []

    class Tracked(SyntheticRenderer):
        def __init__(self):
            super().__init__()
            self.closes = 0

        def close(self):
            self.closes += 1

    def factory():
        release.wait(timeout=2)
        member = Tracked()
        made.append(member)
        finished.append(1)
        if len(finished) == 2:
            all_done.set()
        return member

    real_join = threading.Thread.join
    interrupted = []

    def interrupt_first_join(thread, *args, **kwargs):
        if not interrupted:
            interrupted.append(1)
            raise KeyboardInterrupt("user interrupted plugin startup")
        return real_join(thread, *args, **kwargs)

    monkeypatch.setattr(threading.Thread, "join", interrupt_first_join)
    with pytest.raises(KeyboardInterrupt):
        RendererPool(factory, workers=2)
    release.set()
    assert all_done.wait(timeout=2), "both daemon builders should finish"
    assert len(made) == 2
    assert all(member.closes == 1 for member in made), (
        "a member that finishes after the interrupted constructor must close "
        "itself instead of registering in the abandoned pool"
    )


def test_a_worker_failure_reaches_the_caller_with_its_cause(space, seed, target):
    """Not as `KeyError` with the real exception lost to the threading excepthook."""
    from dataclasses import replace

    from match.pool import RendererPool

    class Reproducible(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=True)

    evaluator = S.Evaluator(Reproducible(), target, di(), space, recipe=seed)

    def explode(*args, **kwargs):
        raise MemoryError("deliberate, and not a render failure")

    with RendererPool(Reproducible, workers=2) as pool:
        evaluator.pool = pool
        evaluator._measure = explode
        with pytest.raises(MemoryError, match="deliberate"):
            evaluator.evaluate_many([dict(seed), dict(seed)])


def test_a_render_that_dies_outside_the_expected_errors_still_reaches_the_caller(
    space, seed, target,
):
    """A dead Swift server gives `BrokenPipeError` through the subprocess pipe,
    which is neither `RenderError` nor `ValueError`. Catching only those left the
    caller with `KeyError` and the cause in the threading excepthook — and the
    renders already spent uncounted."""
    from dataclasses import replace

    from match.pool import RendererPool

    class DiesMidBatch(SyntheticRenderer):
        calls = 0

        def metadata(self):
            return replace(super().metadata(), reproducible=True)

        def render(self, di_samples, settings=None, **kwargs):
            type(self).calls += 1
            if type(self).calls == 3:
                raise BrokenPipeError("the swift server went away mid-batch")
            return super().render(di_samples, settings, **kwargs)

    DiesMidBatch.calls = 0
    evaluator = S.Evaluator(DiesMidBatch(), target, di(), space, recipe=seed)
    vectors = [dict(seed) for _ in range(4)]
    for index, values in enumerate(vectors):
        values[(f"{AMP}Amp", f"{AMP}Volume")] = 40.0 + index * 10.0

    with RendererPool(DiesMidBatch, workers=2) as pool:
        evaluator.pool = pool
        with pytest.raises(BrokenPipeError, match="went away"):
            evaluator.evaluate_many(vectors)

    assert evaluator.renders == 3, (
        "three renders completed before the fourth died; all three were paid for"
    )


def test_a_render_that_scores_badly_is_still_charged(space, seed, target):
    """Charging from the scored results under-counted by one for every job that
    rendered and then failed to score — which is the shape the catch was added for,
    so the count was wrong in exactly the case it was meant to cover."""
    from dataclasses import replace

    from match.pool import RendererPool

    class Reproducible(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=True)

    evaluator = S.Evaluator(Reproducible(), target, di(), space, recipe=seed)
    vectors = [dict(seed) for _ in range(4)]
    for index, values in enumerate(vectors):
        values[(f"{AMP}Amp", f"{AMP}Volume")] = 40.0 + index * 10.0

    calls = []
    real = evaluator._measure

    def third_one_explodes(rendered, values, error):
        calls.append(1)
        if len(calls) == 3:
            raise MemoryError("scored badly, after the render was paid for")
        return real(rendered, values, error)

    with RendererPool(Reproducible, workers=2) as pool:
        evaluator.pool = pool
        evaluator._measure = third_one_explodes
        with pytest.raises(MemoryError):
            evaluator.evaluate_many(vectors)

    assert evaluator.renders == 4, (
        "every render completed and was paid for, whatever scoring then did"
    )


def test_a_pool_of_disagreeing_backends_is_refused():
    """Members must be the same backend. Two plugin versions in one pool would put
    two backends' numbers in one shortlist and rank them against each other."""
    from dataclasses import replace

    from match.pool import PoolError, RendererPool

    made = []

    class Drifting(SyntheticRenderer):
        def metadata(self):
            base = super().metadata()
            made.append(1)
            return replace(base, plugin_version=f"1.0.{len(made)}")

    with pytest.raises(PoolError, match="same backend"):
        RendererPool(Drifting, workers=2)


def test_one_refused_vector_does_not_take_the_batch_with_it(space, seed, target):
    from match.pool import RendererPool
    from match.renderer import RenderError

    class RefusesTheLoudest(SyntheticRenderer):
        def render(self, di_samples, settings=None, **kwargs):
            if float((settings or {}).get(f"{AMP}Amp/{AMP}Volume", 0.0)) > 80.0:
                raise RenderError("deliberate refusal")
            return super().render(di_samples, settings, **kwargs)

    vectors = [dict(seed) for _ in range(3)]
    for index, values in enumerate(vectors):
        values[(f"{AMP}Amp", f"{AMP}Volume")] = 40.0 + index * 30.0

    evaluator = S.Evaluator(RefusesTheLoudest(), target, di(), space, recipe=seed)
    with RendererPool(RefusesTheLoudest, workers=3) as pool:
        evaluator.pool = pool
        batched = evaluator.evaluate_many(vectors)

    assert batched[0].objectives and batched[1].objectives
    assert not batched[2].objectives
    assert "deliberate refusal" in batched[2].error
    assert evaluator.renders == 3, "a refused render still cost one"


def test_a_pool_is_refused_on_a_backend_that_does_not_repeat_itself(
    space, seed, target,
):
    """§12j as a guard rather than a docstring. Every caller of `evaluate_many`
    compares its results with each other or with a baseline, and a comparison
    spread across plugin instances picks up whatever offset separates them —
    measured on Tone King as 0.0027 within one instance against 0.0214 with the
    probes on a second instance and no concurrency at all."""
    from dataclasses import replace

    from match.pool import RendererPool

    class Stateful(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=0.2)

    evaluator = S.Evaluator(Stateful(), target, di(), space, recipe=seed)
    with RendererPool(Stateful, workers=2) as pool:
        evaluator.pool = pool
        with pytest.raises(S.SearchError, match="reproducible=false"):
            evaluator.evaluate_many([dict(seed), dict(seed)])
        # A batch too small to reach the pool is not a §12j violation: one render
        # has nothing to compare itself with.
        assert evaluator.evaluate_many([dict(seed)])[0].objectives
        assert evaluator.evaluate_many([]) == []
        # And the one-at-a-time path is unaffected: it renders once per call, so
        # there is no comparison to contaminate.
        assert evaluator.evaluate(seed).objectives


def test_a_borrow_lasts_the_whole_block_and_comes_back_after_it():
    """The lease §12j turns on: `render_one` returns its member per render, so two
    renders by one caller can land on different instances. A borrow held across a
    caller's block keeps everything that caller compares inside one instance."""
    from match.pool import PoolError, RendererPool

    with RendererPool(SyntheticRenderer, workers=2) as pool:
        with pool.borrow() as first:
            assert pool._free.qsize() == 1, "the borrowed member is not on offer"
            with pool.borrow() as second:
                assert second is not first, "two borrows cannot share a member"
                assert pool._free.qsize() == 0
        assert pool._free.qsize() == 2, "both come back when their blocks end"

        try:
            with pool.borrow():
                raise ValueError("deliberate")
        except ValueError:
            pass
        assert pool._free.qsize() == 2, "and a member comes back on an exception"

    pool_closed = RendererPool(SyntheticRenderer, workers=1)
    pool_closed.close()
    with pytest.raises(PoolError, match="closed"):
        with pool_closed.borrow():
            pass


def test_an_existing_renderer_counts_as_one_pool_member():
    """The benchmark CLI already creates one renderer to inspect the backend.
    A four-worker run must add three, not keep an idle fifth plugin alive."""
    from match.pool import RendererPool

    class Tracked(SyntheticRenderer):
        def __init__(self):
            super().__init__()
            self.closes = 0

        def close(self):
            self.closes += 1

    initial = Tracked()
    made = []

    def factory():
        member = Tracked()
        made.append(member)
        return member

    with RendererPool(factory, workers=4, initial=initial) as pool:
        assert pool.workers == 4
        assert len(made) == 3
        with pool.borrow() as member:
            assert member in pool._members

    assert initial.closes == 0, "the caller still owns the initial renderer"
    assert all(member.closes == 1 for member in made)
    initial.close()
    assert initial.closes == 1


# --- the output-level trim ------------------------------------------------------


OUTPUT = "parameters/outputGain"


def test_a_candidate_off_in_loudness_is_trimmed_by_the_gap(space, seed):
    """The target is the seed 6 dB louder at the output. A candidate at the seed is
    off by that much; the trim is the loudness gap, and the trimmed vector scores
    better, so it replaces the original."""
    probe = di()
    louder = dict(seed)
    louder[("parameters", "outputGain")] = 6.0
    scorer = S.Evaluator(SyntheticRenderer(), None, probe, space)
    target = printed(refchain.render(probe, scorer._settings(louder)))
    evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space)
    candidate = evaluator.evaluate(seed)
    assert candidate.lufs is not None

    trimmed, records = S.level_trim(evaluator, [candidate], space, OUTPUT)

    record = records[0]
    assert record["applied"] is True
    assert record["gap_db"] == pytest.approx(6.0, abs=0.3)
    assert record["after"] == pytest.approx(record["before"] + record["gap_db"], abs=0.1)
    assert trimmed[0].total < candidate.total
    assert trimmed[0].values[("parameters", "outputGain")] == pytest.approx(6.0, abs=0.3)
    assert record["values_before"] == candidate.values


def test_a_small_gap_is_left_alone_and_a_worse_trim_is_refused(space, seed, target,
                                                               monkeypatch):
    probe = di()
    evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space)
    candidate = evaluator.evaluate(seed)

    close = S.Candidate(values=dict(seed), objectives=dict(candidate.objectives),
                        total=candidate.total,
                        lufs=target.source["lufs_i"] - 0.2)
    kept, records = S.level_trim(evaluator, [close], space, OUTPUT)
    assert kept[0] is close and records[0]["applied"] is False

    far = S.Candidate(values=dict(seed), objectives=dict(candidate.objectives),
                      total=-1.0, lufs=target.source["lufs_i"] - 9.0)
    kept, records = S.level_trim(evaluator, [far], space, OUTPUT)
    assert kept[0] is far, "a trim that scores worse does not replace the original"
    assert records[0]["applied"] is False and records[0]["total_after"] is not None


def test_the_trim_replaces_every_spelling_of_the_key(space, seed):
    probe = di()
    louder = dict(seed)
    louder[("parameters", "outputGain")] = 9.0
    scorer = S.Evaluator(SyntheticRenderer(), None, probe, space)
    target = printed(refchain.render(probe, scorer._settings(louder)))
    evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space)
    spelled = {k: v for k, v in seed.items() if k != ("parameters", "outputGain")}
    spelled["parameters/outputGain"] = 0.0
    trimmed, records = S.level_trim(evaluator, [evaluator.evaluate(spelled)], space,
                                    OUTPUT)
    assert records[0]["applied"] is True
    assert "parameters/outputGain" not in trimmed[0].values


def test_the_search_reserves_and_reports_the_trim(space, seed, target):
    result = S.search(SyntheticRenderer(), target, di(), space, seed, budget=80,
                      shortlist=2, rng=np.random.default_rng(3),
                      output_control=OUTPUT)
    assert len(result.level_trims) == 2
    assert result.renders <= 80
    assert S.search(SyntheticRenderer(), target, di(), space, seed, budget=80,
                    shortlist=2, rng=np.random.default_rng(3)).level_trims == []


def test_a_cached_candidate_still_knows_its_loudness(space, seed):
    """Re-running into the same out-dir is what the interrupt note tells people to
    do, and every candidate then comes from the cache: without the stored
    fingerprint's loudness the trim would silently skip them all."""
    probe = di()
    louder = dict(seed)
    louder[("parameters", "outputGain")] = 6.0
    scorer = S.Evaluator(SyntheticRenderer(), None, probe, space)
    target = printed(refchain.render(probe, scorer._settings(louder)))
    with Store() as store:
        store.start_run(Run(run_id="r"))
        evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space,
                                store=store, run_id="r")
        first = evaluator.evaluate(seed)
        cached = evaluator.evaluate(seed)
        assert evaluator.cache_hits == 1
        assert cached.lufs == pytest.approx(first.lufs)
        assert evaluator.evaluate_many([seed])[0].lufs == pytest.approx(first.lufs)
        _, records = S.level_trim(evaluator, [cached], space, OUTPUT)
        assert records[0]["applied"] is True


def test_every_skipped_trim_says_why(space, seed, target):
    probe = di()
    evaluator = S.Evaluator(SyntheticRenderer(), target, probe, space)
    scored = evaluator.evaluate(seed)
    unmeasured = S.Candidate(values=dict(seed), objectives=dict(scored.objectives),
                             total=scored.total, lufs=None)
    unset = S.Candidate(values={k: v for k, v in seed.items()
                                if k != ("parameters", "outputGain")},
                        objectives=dict(scored.objectives), total=scored.total,
                        lufs=scored.lufs)
    _, records = S.level_trim(evaluator, [unmeasured, unset], space, OUTPUT)
    assert "no integrated loudness" in records[0]["reason"]
    assert "does not set" in records[1]["reason"]
    assert all(record["control"] == OUTPUT for record in records)


def test_a_search_refuses_an_output_control_the_space_lacks(space, seed, target):
    """Before spending anything: the check used to wait for the trim itself."""
    renderer = SyntheticRenderer()
    calls = []
    real = renderer.render
    renderer.render = lambda *args, **kwargs: calls.append(1) or real(*args, **kwargs)
    with pytest.raises(SP.SpaceError):
        S.search(renderer, target, di(), space, seed, budget=80,
                 output_control="parameters/noSuchGain")
    assert calls == []


def test_on_a_noisy_backend_a_trim_within_the_repeat_spread_is_kept(space, seed):
    """The search's best is the lowest of many noisy renders, so one fresh render
    of anything tends to lose to it. A trim whose level term improved is kept when
    its total is within the measured repeat spread — and refused outside it, on a
    render that failed, or on a backend that repeats itself."""
    from dataclasses import replace

    class Noisy(SyntheticRenderer):
        def metadata(self):
            return replace(super().metadata(), reproducible=False,
                           band_noise_db=1.0)

    probe = di()
    louder = dict(seed)
    louder[("parameters", "outputGain")] = 6.0
    scorer = S.Evaluator(SyntheticRenderer(), None, probe, space)
    target = printed(refchain.render(probe, scorer._settings(louder)))
    evaluator = S.Evaluator(Noisy(), target, probe, space)
    scored = evaluator.evaluate(seed)
    # Pretend the search's render drew lucky: its total sits below any fresh one
    # (the trimmed render here reproduces the target exactly and scores 0).
    lucky = S.Candidate(values=dict(seed), objectives=dict(scored.objectives),
                        total=-1.0, lufs=scored.lufs)

    kept, records = S.level_trim(evaluator, [lucky], space, OUTPUT, floor=10.0)
    assert records[0]["applied"] is True and records[0]["within_noise"] is True
    kept, records = S.level_trim(evaluator, [lucky], space, OUTPUT, floor=0.0)
    assert records[0]["applied"] is False and kept[0] is lucky

    repeatable = S.Evaluator(SyntheticRenderer(), target, probe, space)
    _, records = S.level_trim(repeatable, [lucky], space, OUTPUT, floor=10.0)
    assert records[0]["applied"] is False, "a repeatable backend needs a better score"

    def failing(*args, **kwargs):
        from match.renderer import RenderError

        raise RenderError("backend refused")

    evaluator.renderer.render = failing
    kept, records = S.level_trim(evaluator, [lucky], space, OUTPUT, floor=10.0)
    assert records[0]["applied"] is False and kept[0] is lucky
    assert "could not be scored" in records[0]["reason"]


# --- the passes: every other live control ------------------------------------


def short_di():
    return fx.plucks(seconds=1.6, gap=0.4, seed=13)


class WholePack(SyntheticRenderer):
    """Takes every control of the pack. Those the chain does not model do nothing."""

    def parameter_specs(self):
        from packs.loader import load_pack

        return load_pack("morgan").parameters

    def _render(self, di, settings):
        modelled = {"/".join(key) for key in refchain.PARAMETERS}
        return super()._render(di, {path: value for path, value in (settings or {}).items()
                                    if path in modelled})


def at(path):
    module, _, key = path.rpartition("/")
    return module, key


def paired(space, truth, di, renderer=None):
    """`(target, samples)`: `truth` played through the DI, as a paired reference."""
    scorer = S.Evaluator(renderer or SyntheticRenderer(), printed(di), di, space)
    audio = scorer.renderer.render(di, scorer._settings(truth)).audio
    return fingerprint(io.from_samples(audio, SR), regime="paired_di", excerpt_s=None), audio


def planned(space, start, truth, di, renderer=None, searched=(), room=10_000):
    """The passes at `start`, with nothing before them."""
    target, audio = paired(space, truth, di)
    evaluator = S.Evaluator(renderer or SyntheticRenderer(), target, di, space,
                            profile="paired-v2", recipe=start, reference_audio=audio)
    plan = S._Passes(evaluator, list(searched), {})
    plan.start(S.Candidate(values=dict(start)), limit=room)
    return plan


def scored(whole, a, b, drop=()):
    """A constructed candidate: one timbre term per passage."""
    def terms(value):
        return None if value is None else {
            "timbre": {"tilt": value, **({} if "mfcc" in drop else {"mfcc": 1.0})}}

    return S.Candidate(values={}, objectives={"total": whole}, total=whole, lufs=-20.0,
                       passages={"whole": terms(whole), "a": terms(a), "b": terms(b)})


def judging(measurable=("a", "b")):
    from types import SimpleNamespace

    return SimpleNamespace(
        profile="paired-v2", target=SimpleNamespace(source={"lufs_i": -20.0}),
        _halves={"parts": {name: (None, name in measurable or None, None)
                           for name in ("a", "b")}})


def test_a_change_is_kept_only_when_the_whole_and_both_halves_come_closer():
    before = scored(1.0, 1.0, 1.0)
    kept = S.judge_change(judging(), before, scored(0.8, 0.9, 0.9))
    assert kept["kept"] and kept["whole"] == pytest.approx(-0.2)

    split = S.judge_change(judging(), before, scored(0.8, 0.5, 1.1))
    assert not split["kept"] and split["half_b"] > 0 > split["half_a"]
    # The looser rule would have kept it: logged, never used.
    assert split["mean_of_halves"] < 0 and split["kept_on_mean"]
    assert "not on each half" in split["reason"]

    assert not S.judge_change(judging(), before, scored(1.1, 0.9, 0.9))["kept"]
    same = S.judge_change(judging(), before, scored(1.0, 1.0, 1.0))
    assert not same["kept"] and same["reason"] == "it made no measurable difference"


def test_a_half_only_the_candidate_cannot_be_measured_on_refuses_it():
    before, after = scored(1.0, 1.0, 1.0), scored(0.5, 0.5, None)
    refused = S.judge_change(judging(), before, after)
    assert not refused["kept"] and "could not be measured" in refused["reason"]
    assert refused["mean_of_halves"] is None
    # The reference has nothing there: that half judges nothing.
    assert S.judge_change(judging(("a",)), before, after)["kept"]
    # Only the setting before it had nothing there: no reason to refuse.
    assert S.judge_change(judging(), scored(1.0, 1.0, None), scored(0.5, 0.5, 0.5))["kept"]


def test_two_sides_are_compared_on_the_terms_both_have():
    """Without its `mfcc` term the candidate's own mean falls from 0.95 to 0.92 while
    the one term they share gets worse."""
    before, after = scored(0.95, 0.9, 0.9), scored(0.92, 0.92, 0.92, drop=("mfcc",))
    for passage in ("whole", "a", "b"):
        before.passages[passage]["timbre"]["tilt"] = 0.9
    record = S.judge_change(judging(), before, after)
    assert record["whole"] < 0 and record["half_a"] == pytest.approx(0.02)
    assert not record["kept"] and "term of the score dropped out" in record["reason"]
    # An echo on one side only is a term, not a missing measurement: finding it counts.
    without = {"ambience": {"delay_present": 1.0}}
    found = {"ambience": {"delay_time": 0.1, "delay_feedback": 0.1}}
    assert S._change_on_shared_terms("paired-v2", without, found) == pytest.approx(-1.0)
    assert S._change_on_shared_terms("paired-v2", {}, without) == pytest.approx(1.0)


def test_under_paired_v3_a_change_is_judged_with_no_echo_as_agreement():
    """The terms come from `compare` itself. With no echo on either side the keep rule
    sees ambience agree, so its change is the score's own; an echo that only the
    candidate has is a cost, and losing one is a gain."""
    from types import SimpleNamespace

    from analysis.compare import compare, scalar
    from analysis.fingerprint import Fingerprint

    def heard(tilt, echo=False, pulse=3.0):
        return Fingerprint(
            source={"channels": 1, "regime": "probe", "lufs_i": -20.0},
            spectrum={"tilt_db_per_decade": tilt},
            time_fx={"delay_ms": 300.0, "delay_confidence": 0.5 if echo else 0.0},
            modulation={"am_rate_hz": pulse, "am_depth": 0.3, "am_confidence": 0.8})

    def candidate(tilt, profile="paired-v3", **sound):
        vector = compare(heard(0.0), heard(tilt, **sound), profile=profile, residual_db=-11.0)
        terms = S._score_terms(vector)
        return S.Candidate(values={}, objectives={"total": scalar(vector)}, total=scalar(vector),
                           lufs=-20.0, passages={"whole": terms, "a": terms, "b": terms})

    rule = SimpleNamespace(**{**vars(judging()), "profile": "paired-v3"})
    before = candidate(6.0)
    assert before.passages["whole"]["ambience"] == {"delay_present": 0.0}

    closer = S.judge_change(rule, before, candidate(3.0, pulse=11.0))      # another pulse: no matter
    assert closer["kept"] and closer["whole"] < 0
    assert closer["half_a"] == closer["half_b"] == pytest.approx(closer["whole"])
    assert not S.judge_change(rule, before, candidate(9.0))["kept"]

    # The false echo is refused though ambience would have been a new, low term.
    echo = S.judge_change(rule, before, candidate(6.0, echo=True))
    assert not echo["kept"] and echo["whole"] > 0 and echo["half_a"] == pytest.approx(echo["whole"])
    assert echo["reason"] == "not closer on the whole excerpt"
    # A little closer in tone does not buy it; losing it is kept.
    assert not S.judge_change(rule, before, candidate(5.9, echo=True))["kept"]
    assert S.judge_change(rule, candidate(6.0, echo=True), before)["kept"]


class AfterDrive(SyntheticRenderer):
    """Changes the render whenever drive 1 is on, and asks for a silence check."""

    def __init__(self, change):
        super().__init__()
        self.change, self.check_renders = change, 0

    def _render(self, di, settings):
        audio = super()._render(di, settings)
        if not (settings or {}).get("drive1/drive1Active"):
            return audio
        audio = self.change(audio)
        self.check_renders += 0 if np.any(audio) else 2
        return audio


def cut_short(audio):
    audio = audio.copy()
    audio[len(audio) // 2:] = 0.0
    return audio


@pytest.mark.parametrize("change, result, reason", [
    (np.zeros_like, "silent", "silent"),
    (lambda audio: audio * 10 ** (-90 / 20), "too quiet", "too quiet"),
    (cut_short, "scored", ""),
])
def test_a_switch_that_silences_the_preset_is_a_refused_try(space, seed, change, result,
                                                             reason):
    """Not a stop, never kept, and named. The last one is a gate shutting for half the
    excerpt: that half cannot be measured, which must not switch off its check."""
    plan = planned(space, seed, seed, short_di(), AfterDrive(change))
    plan.switches()
    decision = next(d for d in plan.decisions if d["control"] == "drive1/drive1Active")
    assert not decision["kept"] and decision["result"] == result
    assert reason in decision["reason"]
    assert not plan.best.values[at("drive1/drive1Active")]
    row = plan.coverage(plan.best.values, {}, None)["drive1/drive1Active"]
    assert row["status"] == S.FLIPPED and not row["kept"]
    assert row.get("silent_at", []) == ([True] if result == "silent" else [])
    if result == "scored":
        measured = plan._score(plan._with(plan.best.values, S._dimension(
            space, "drive1/drive1Active"), True))
        assert measured.passages["b"] is None and measured.passages["a"] is not None
        assert "half" in S.judge_change(plan.evaluator, scored(9.0, 9.0, 9.0),
                                        measured)["reason"]


def test_a_plugin_fault_is_not_a_silent_setting(space, seed):
    from match.renderer import PluginFault

    def down(audio):
        raise PluginFault("the plugin never started to sound")

    with pytest.raises(PluginFault):
        planned(space, seed, seed, short_di(), AfterDrive(down)).switches()


def test_a_setting_silent_on_the_tone_alone_scores_like_any_other(space, seed, target):
    """The backend renders the DI anyway; what it had to check costs no budget."""
    class ToneSilent(SyntheticRenderer):
        check_renders = 0
        _tone_sounded = False

        def _render(self, *args):
            self.check_renders += 2
            return super()._render(*args)

    plain, quiet = (S.Evaluator(made, target, di(), space, recipe=seed)
                    for made in (SyntheticRenderer(), ToneSilent()))
    result = S.SearchResult()
    stage = S._stage_recorder(quiet, result)
    one, other = plain.evaluate(seed), quiet.evaluate(seed)
    stage("screen", other.total)
    assert one.total == other.total and not other.silent
    assert result.stages == [{"name": "screen", "renders": 1, "from_cache": 0,
                              "known_sounding": 2, "score": other.total}]


@pytest.mark.parametrize("time_ms", [90.0, 333.0, 700.0])
def test_the_echo_time_is_read_from_the_waveforms(space, seed, time_ms):
    """To the millisecond, with the tone off, and past an echo the candidate has."""
    truth = {**seed, at("delay/delayActive"): True, at("delay/delayTime"): time_ms,
             at("delay/delayMix"): 30.0}
    di = fx.plucks(seconds=2.5, gap=0.9, seed=13)
    _, reference = paired(space, truth, di)
    off = {**seed, at(f"{AMP}Amp/{AMP}Treble"): 60.0, at(f"{AMP}Amp/{AMP}Bass"): 40.0}
    wrong = {**truth, at("delay/delayTime"): 500.0}
    assert S.echo_times_ms(reference, paired(space, off, di)[1], SR)[0] == \
        pytest.approx(time_ms, abs=1.0)
    assert min(abs(found - time_ms) for found in S.echo_times_ms(
        reference, paired(space, wrong, di)[1], SR)) <= 1.0
    assert S.echo_times_ms(reference, np.zeros_like(reference), SR) == []


# One effect the target has and the start lacks, its own knobs wrong, everything else
# right: every effect the chain has.
EFFECTS = {
    "compressor/compressorActive": ({"compressorCompression": 80.0, "compressorLevel": 60.0},
                                    {"compressorCompression": 20.0, "compressorLevel": 20.0}),
    "drive1/drive1Active": ({"drive1Drive": 70.0, "drive1Level": 60.0, "drive1Tone": 70.0},
                            {"drive1Drive": 20.0, "drive1Level": 90.0, "drive1Tone": 20.0}),
    f"{AMP}Amp/{AMP}Bright": ({}, {}),
    "delay/delayActive": ({"delayTime": 310.0, "delayMix": 35.0, "delayFeedback": 30.0},
                          {"delayTime": 640.0, "delayMix": 20.0, "delayFeedback": 60.0}),
    "reverb/reverbActive": ({"reverbMix": 40.0, "reverbDecay": 2.5, "reverbPreDelay": 20.0},
                            {"reverbMix": 20.0, "reverbDecay": 20.0, "reverbPreDelay": 120.0}),
    "parameters/gateActive": ({"gateThreshold": -70.0}, {"gateThreshold": -20.0}),
}


@pytest.mark.parametrize("switch", list(EFFECTS))
def test_a_missing_effect_is_switched_on_and_its_knobs_tuned(space, seed, switch):
    right, wrong = EFFECTS[switch]
    module = at(switch)[0]
    truth = {**seed, at(switch): True, **{(module, k): v for k, v in right.items()}}
    start = {**truth, at(switch): False, **{(module, k): v for k, v in wrong.items()}}
    plan = planned(space, start, truth, di())
    before = plan.best.total
    plan.switches()
    row = plan.coverage(plan.best.values, {}, None)[switch]
    assert row["status"] == S.FLIPPED
    assert plan.best.values[at(switch)] is True and row["kept"]
    assert plan.best.total < 0.6 * before
    if wrong:
        assert any(plan.best.values[(module, key)] != value for key, value in wrong.items())
    if switch == S.ECHO_SWITCH:
        assert plan.best.values[at(S.ECHO_TIME)] == pytest.approx(310.0, abs=1.0)


ECHO_SYNC, ECHO_TEMPO = "delay/delaySync", "delay/delayTempo"


class SyncedDelay(WholePack):
    """Morgan X's delay as measured: its time acts only in Free. On DAW the host's 120
    BPM sets it (a quarter note here), on Tap the tempo knob does."""

    def _render(self, di, settings):
        settings = dict(settings or {})
        mode = settings.get(ECHO_SYNC, 0)
        if mode:
            tempo = 120.0 if mode == 1 else settings[ECHO_TEMPO]
            settings[S.ECHO_TIME] = 60000.0 / tempo
        return super()._render(di, settings)


@pytest.mark.parametrize("held, read, kept", [
    (310.0, None, True),            # the time was measured from the recording
    (310.0, [], True),              # and the waveforms show nothing
    (310.0, [777.0], True),         # or something else
    (640.0, None, True),            # a wrong time, and the echo is read
    (640.0, [], False),             # a wrong time and no echo: the line search
])
@pytest.mark.parametrize("state", ["off", "synced"])
def test_the_time_the_preset_holds_is_tried_when_the_delay_wakes(
        space, seed, monkeypatch, state, held, read, kept):
    """The calculated step writes a measured time and leaves the sync alone, where it
    does nothing. Waking the delay must try that time, not only what is read here."""
    truth = {**seed, at(S.ECHO_SWITCH): True, at(ECHO_SYNC): 0, at(S.ECHO_TIME): 310.0,
             at(S.ECHO_MIX): 35.0, at("delay/delayFeedback"): 30.0}
    start = {**truth, at(S.ECHO_TIME): held, at(ECHO_SYNC): 1,
             at(S.ECHO_SWITCH): state == "synced"}
    if read is not None:
        monkeypatch.setattr(S, "echo_times_ms", lambda *args, **kwargs: read)
    target, audio = paired(space, truth, di(), SyncedDelay())
    plan = S._Passes(S.Evaluator(SyncedDelay(), target, di(), space, profile="paired-v2",
                                 recipe=start, reference_audio=audio), [], {})
    plan.start(S.Candidate(values=dict(start)), limit=10_000)
    path = S.ECHO_SWITCH if state == "off" else ECHO_SYNC
    before = plan.best.total
    change = S._dimension(space, path)
    settings = plan.moves(start, change)[0]
    tries = [plan._try_change(change, value) for value in settings]
    decision = plan._decide("switches and options", change,
                            [(value, found[0]) for value, found in zip(settings, tries)])
    assert held in tries[0][1][S.ECHO_TIME]
    found = plan.best.values[at(S.ECHO_TIME)]
    print("WAKE", state, held, read, decision["kept"], decision["to"], found, before,
          plan.best.total, decision["reason"], plan.best.values[at(ECHO_SYNC)])
    assert decision["kept"] is kept
    if kept:
        assert found == pytest.approx(310.0, abs=1.0)
        assert plan.best.values[at(S.ECHO_SWITCH)] is True
        assert plan.best.values[at(ECHO_SYNC)] == 0


def test_a_flip_that_changes_no_sample_is_neither_kept_nor_refused(space, seed):
    """As the tremolo's sync and note value are on the plugin. The terms that price the
    settings may move all the same, and here they would have kept it."""
    start = {**seed, at("tremolo/tremoloActive"): True, at("tremolo/tremoloSync"): True}
    recipe = {**start, at("tremolo/tremoloSync"): False}
    target, audio = paired(space, {**start, at(f"{AMP}Amp/{AMP}Volume"): 80.0}, short_di())
    plan = S._Passes(S.Evaluator(WholePack(), target, short_di(), space, recipe=recipe,
                                 profile="paired-v2", reference_audio=audio), [], {})
    plan.start(S.Candidate(values=dict(start)), limit=10_000)
    for path, trials in (("tremolo/tremoloSync", 1), (S.TREMOLO_NOTE, 1)):
        plan._choices = lambda values: [S._dimension(space, path)]
        spent = plan.evaluator.spent
        assert plan._sweep("switches and options") is False
        # No line search on a knob it did not wake.
        assert plan.evaluator.spent - spent == trials
        decision = plan.decisions[-1]
        assert decision["control"] == path and decision["result"] == "no change"
        assert not decision["kept"] and decision["refused_by_the_halves"] == 0
        row = plan.rows[path]
        assert row["status"] == row["reason"] == "tried, no change in the sound"
        assert row["kept"] is None
    assert plan.moved == [] and plan.best.values == start


def test_a_delay_whose_best_mix_is_zero_was_tried_in_name_only(space, seed):
    """The reference is the start itself, so there is no echo to find."""
    plan = planned(space, seed, seed, short_di())
    plan.switches()
    row = plan.coverage(plan.best.values, {}, None)[S.ECHO_SWITCH]
    assert row["status"] == "switched on, echo time not found" and not row["kept"]
    assert "in name only" in row["reason"]


def test_what_is_tried_and_what_is_left_to_the_user_or_the_host(space, seed):
    start = {**seed, at("delay/delayActive"): True, at("delay/delaySync"): 1,
             at("tremolo/tremoloActive"): True, at("tremolo/tremoloSync"): True,
             at("cabParameters/leftCabActive"): True,
             at("cabParameters/rightCabActive"): False}
    plan = S._Passes(S.Evaluator(WholePack(), printed(short_di()), short_di(), space),
                     [], {})

    def moves(path, values=start):
        return plan.moves(values, S._dimension(space, path))[0]

    live = plan.live(start)
    assert moves("selectedAmp") == [] and moves("delay/delaySyncNote") == []
    # A synced time is dead: the mode is tried on Free, which wakes the time, and on
    # Tap, which wakes the tempo knob. The host's own tempo is not the search's.
    assert S.ECHO_TIME not in live and ECHO_TEMPO not in live
    assert moves(ECHO_SYNC) == [0, 2]
    freed, woken = plan._changed(start, S._dimension(space, ECHO_SYNC), 0, [321.4])
    assert [d.path for d in woken] == [S.ECHO_TIME]
    assert freed[at(S.ECHO_TIME)] == 321.0
    assert moves(ECHO_SYNC, freed) == [2]
    tapped, woken = plan._changed(start, S._dimension(space, ECHO_SYNC), 2, [321.4])
    assert [d.path for d in woken] == [ECHO_TEMPO]
    assert tapped[at(S.ECHO_TIME)] == start[at(S.ECHO_TIME)]
    # The tremolo's rate acts whatever its sync says: that switch wakes nothing.
    assert "tremolo/tremoloRate" in live
    assert moves("tremolo/tremoloSync") == [False]
    assert plan._changed(start, S._dimension(space, "tremolo/tremoloSync"), False, [])[1] == []
    assert len(moves(S.TREMOLO_NOTE)) == 1 and moves(S.TREMOLO_NOTE)[0] == 18
    # Ten microphones, less the one in use; the user's own file is not one of them.
    assert moves("cabParameters/leftMicType") == list(range(1, 10))
    # A mic acts through its own cab, and turning that cab on wakes it.
    assert "cabParameters/rightMicType" not in live
    _, woken = plan._changed(start, S._dimension(space, "cabParameters/rightCabActive"),
                             True, [])
    assert {"cabParameters/rightMicType", "cabParameters/rightCabPosition",
            "cabParameters/rightCabPhase"} <= {d.path for d in woken}
    # Morgan X has one stereo switch.
    assert "cabParameters/leftCabStereo" in live
    assert "cabParameters/rightCabStereo" not in {d.path for d in woken}

    # The plugin holds stereo on with the doubler, so then it is not one to try, and
    # turning the doubler off wakes it.
    doubled = {**start, at("parameters/doublerActive"): True,
               at("cabParameters/leftCabStereo"): False}
    stereo = S._dimension(space, "cabParameters/leftCabStereo")
    assert stereo.path not in plan.live(doubled)
    assert plan.coverage(start, {}, None)[ECHO_TEMPO]["reason"] == \
        "it acts only with delay/delaySync on Tap"
    row = plan.coverage(doubled, {}, None)[stereo.path]
    assert row["reason"] == stereo.set_by.why and row["final"] is True
    _, woken = plan._changed(doubled, S._dimension(space, "parameters/doublerActive"),
                             False, [])
    assert stereo.path in {d.path for d in woken}

    # Behind a section that is off, the reason says what the user can do about it.
    fx = "fxParameters/sectionActive"
    rows = plan.coverage({**start, at(fx): False, at(S.ECHO_SWITCH): False}, {}, None)
    for path in (S.ECHO_SWITCH, S.ECHO_MIX):
        assert f"{fx} is off" in rows[path]["reason"]
        assert f"turn {fx} on in the starting preset and run again" in rows[path]["reason"]
    rows = plan.coverage({**start, at(S.ECHO_SWITCH): False}, {}, None)
    assert "run again" not in rows[S.ECHO_MIX]["reason"]

    # A delay switched on out of a synced template starts off sync at the time read.
    off = {**start, at("delay/delayActive"): False}
    on, woken = plan._changed(off, S._dimension(space, S.ECHO_SWITCH), True, [250.0])
    assert on[at("delay/delaySync")] == 0 and on[at(S.ECHO_TIME)] == 250.0
    assert S.ECHO_TIME in {d.path for d in woken}


@pytest.fixture(scope="module")
def whole_run(space, seed):
    """One search with the passes over every control of the pack, its budget
    automatic, and the same command again from its store. The search before the
    passes is cut to one round: the test below holds its depth."""
    start = {**seed, at("cabParameters/leftCabActive"): True,
             at("compressor/compressorCompression"): 20.0}
    truth = {**start, at("compressor/compressorActive"): True,
             at("compressor/compressorCompression"): 85.0,
             at(f"{AMP}Amp/{AMP}Volume"): 70.0}
    target, audio = paired(space, truth, short_di())
    runs = []
    with Store() as store, mock.patch.object(S, "SEARCH_RENDERS", 1):
        for run_id in ("first", "again"):
            store.start_run(Run(run_id=run_id))
            runs.append(S.search(
                WholePack(), target, short_di(), space, start, budget=None,
                profile="paired-v2", reference_audio=audio, store=store, run_id=run_id,
                fallbacks=[start], output_control="parameters/outputGain",
                rng=np.random.default_rng(0), passes=True))
        silent = sum(bool(trial.silent) for trial in store.trials("first"))
    return start, runs, silent


def test_the_stages_add_up_and_stay_inside_the_budget(space, whole_run):
    start, (run, again), silent_trials = whole_run
    assert [stage["name"] for stage in run.stages] == [
        "screen", "optimiser", "switches and options", "weak knobs", "refinement",
        "output level", "re-rank"]
    assert sum(stage["renders"] for stage in run.stages) == run.renders + run.cache_hits
    assert run.renders + run.cache_hits <= run.budget == sum(run.budget_parts.values())
    scores = [stage["score"] for stage in run.stages[1:5]]
    assert scores == sorted(scores, reverse=True)
    assert [s["stop_after_pass"] for s in run.snapshots] == [0, 1, 2, 3]
    assert [s["score"] for s in run.snapshots] == scores

    need = S.passes_budget(WholePack(), space, start, trim=True, search_renders=1)
    assert need["automatic_least"] <= run.budget <= need["automatic_most"]
    # The same command again: every score from the cache, the halves and the echo
    # times with them, and the same answer. A silent setting is never cached.
    assert again.renders == silent_trials
    assert again.renders + again.cache_hits == run.renders + run.cache_hits
    assert again.decisions == run.decisions and again.coverage == run.coverage
    assert [(c.values, c.total) for c in again.shortlist] == \
        [(c.values, c.total) for c in run.shortlist]


def test_every_control_has_one_row_and_a_reason(space, whole_run):
    _, (run, _), _ = whole_run
    controls = {d.path for d in space.dimensions} | {
        path.lstrip("/") for path in space.excluded}
    assert set(run.coverage) == controls and len(controls) == 132
    assert all(row["reason"] and row["status"] for row in run.coverage.values())
    status = {path: row["status"] for path, row in run.coverage.items()}
    # Nothing live is left over: what was not tried is another amp's, asleep behind
    # a second switch, or somebody else's to choose.
    amp_owned = {p for p in controls if p.startswith(("pr12", "ac20"))}
    left = {p for p in controls - amp_owned if status[p] == S.NOT_TRIED}
    assert left == {
        "selectedAmp", "name", "version", "parameters/transpose",
        "cabParameters/leftChosenIRFilePath", "cabParameters/rightChosenIRFilePath",
        "cabParameters/leftRoomMicType", "cabParameters/rightRoomMicType",
        "cabParameters/rightCabStereo", "cabParameters/rightRoomMicLevel",
        "delay/delayTempo", "delay/delaySyncNote"}, left
    # The right cab is off, and its room microphone's switch with it.
    assert "more than one switch away" in run.coverage[
        "cabParameters/rightRoomMicLevel"]["reason"]
    assert "no control" in run.coverage["cabParameters/leftRoomMicType"]["reason"]
    assert "follows the other side" in run.coverage["cabParameters/rightCabStereo"]["reason"]
    # The chain has no microphones, so none of them changes a sample.
    assert status["cabParameters/leftMicType"] == S.SAME_SOUND
    assert len(run.coverage["cabParameters/leftMicType"]["tried"]) == 9
    assert status["cabParameters/rightMicType"] == S.TRIED_INSIDE
    # The pack says what every section covers.
    assert not any("note" in run.coverage[path] for path in controls
                   if path.endswith("/sectionActive"))
    unheard = {path for path, row in run.coverage.items() if not row["mono_judge_hears"]}
    assert unheard == {
        "cabParameters/leftCabPan", "cabParameters/rightCabPan",
        "cabParameters/leftCabStereo", "cabParameters/rightCabStereo",
        "delay/delayPingPong", "delay/delayWidth", "parameters/doublerSpread"}
    assert any("Pairs are not tried together" in caveat for caveat in run.caveats)
    # The search without the passes says these; with them they are not true.
    said = " ".join(run.caveats)
    assert "no switches or selectors were enumerated" not in said
    assert "left at the seed" not in said


def test_the_rows_are_about_the_final_settings_not_about_the_passes(space, seed):
    """The re-rank may choose a candidate from before a kept change."""
    switch = "drive1/drive1Active"
    right, wrong = EFFECTS[switch]
    knobs = {at(f"drive1/{key}"): value for key, value in wrong.items()}
    start = {**seed, at(switch): False, **knobs}
    truth = {**seed, at(switch): True, **{at(f"drive1/{k}"): v for k, v in right.items()}}
    plan = planned(space, start, truth, di())
    plan.switches()
    decision = next(d for d in plan.decisions if d["control"] == switch)
    assert decision["kept"]
    # The answer with the change, also after its output level was set.
    gain = "parameters/outputGain"
    for final in (plan.best.values, {**plan.best.values, at(gain): -3.25}):
        rows = plan.coverage(final, {}, gain)
        assert rows[switch]["kept"] and "kept_by_the_passes" not in rows[switch]
        assert rows[switch]["change"]["whole"] == decision["whole"]
    # An answer from before it, with the output level set.
    dropped = plan.coverage({**start, at(gain): -3.25}, {}, gain)
    assert dropped[switch]["kept"] is False and dropped[switch]["kept_by_the_passes"]
    assert dropped[switch]["final"] is False
    assert dropped[switch]["reason"].startswith("kept by the passes, not in the final preset")
    for path in ("drive1/drive1Drive", "drive1/drive1Level", "drive1/drive1Tone"):
        for table, kept in ((rows, True), (dropped, False)):
            row = table[path]
            assert row["status"] == S.TRIED_INSIDE and row["kept"] is kept
            # The score is the switch's, and said to be.
            assert row["change"] is None and row["inside"] == switch
            assert row["inside_change"]["whole"] == decision["whole"]
        assert dropped[path]["kept_by_the_passes"] and "not in the final" in dropped[path]["reason"]
        assert dropped[path]["final"] == start[at(path)]
    json.dumps([list(rows.values()), list(dropped.values())])


def test_a_later_change_that_was_dropped_leaves_the_earlier_one_in_its_row(space, seed):
    """Two kept changes of one knob, and an answer from between them."""
    knob = S._dimension(space, f"{AMP}Amp/{AMP}Treble")
    plan = S._Passes(S.Evaluator(SyntheticRenderer(), printed(short_di()), short_di(), space),
                     [], {})
    states = [{**seed, at(knob.path): value} for value in (20.0, 50.0, 80.0)]
    for before, after in zip(states, states[1:]):
        plan.kept.append(S.Candidate(values=after))
        plan._note(knob.path, S.LINE_SEARCHED,
                   {"kept": True, "reason": "closer", "tried": [], "to": after[at(knob.path)],
                    "whole": -0.1, "half_a": -0.1, "half_b": -0.1, "mean_of_halves": -0.1},
                   S.Candidate(values=before))
    got = [plan.coverage(state, {}, None)[knob.path] for state in states]
    assert [(row["kept"], row["from"], row["final"]) for row in got] == [
        (False, 50.0, 20.0), (True, 20.0, 50.0), (True, 50.0, 80.0)]
    assert got[0]["kept_by_the_passes"]


def test_timing_the_halves_renders_nothing_and_changes_no_score(space, seed):
    target, audio = paired(space, {**seed, at(f"{AMP}Amp/{AMP}Volume"): 70.0}, short_di())
    evaluator = S.Evaluator(SyntheticRenderer(), target, short_di(), space, recipe=seed,
                            profile="paired-v2", reference_audio=audio)
    assert evaluator.seconds_for_the_halves() is None
    first = evaluator.evaluate(seed)
    counted = (evaluator.renders, evaluator.spent, evaluator.alignment_attempts,
               evaluator.untrusted_alignments, evaluator.wall_ms)
    assert evaluator.seconds_for_the_halves() > 0
    assert counted == (evaluator.renders, evaluator.spent, evaluator.alignment_attempts,
                       evaluator.untrusted_alignments, evaluator.wall_ms)
    assert evaluator._halves is None and evaluator.evaluate(seed).total == first.total


def test_only_a_kept_change_can_be_recommended(whole_run):
    _, (run, _), _ = whole_run
    kept = {d["control"] for d in run.decisions if d["kept"]}
    assert kept and len(kept) < len(run.decisions)
    for candidate in run.shortlist:
        for decision in run.decisions:
            if decision["control"] in kept or decision["result"] != "scored":
                continue
            if S._dimension(SP.build("morgan"), decision["control"]).switch:
                assert candidate.values[at(decision["control"])] == decision["from"]


@pytest.mark.parametrize("on", [
    (), ("compressor", "reverb"), ("compressor", "drive1", "delay", "reverb")])
def test_the_search_before_the_passes_is_todays_at_300(space, seed, target, on):
    """To the render: the same settings in the same order, from three templates with
    18, 26 and 34 live knobs, and nothing today's search did not render."""
    start = {**seed, **{(module, f"{module}Active"): True for module in on}}

    class Reached(Exception):
        pass

    seen = {}

    def reached(plan, best, limit):
        seen.update(best=best, spent=plan.evaluator.spent, renders=plan.evaluator.renders)
        raise Reached

    with Store() as store:
        store.start_run(Run(run_id="today"))
        store.start_run(Run(run_id="passes"))
        today = S.search(SyntheticRenderer(), target, short_di(), space, start, budget=300,
                         store=store, run_id="today", fallbacks=[start],
                         output_control="parameters/outputGain",
                         rng=np.random.default_rng(5))
        with mock.patch.object(S._Passes, "start", reached), pytest.raises(Reached):
            S.search(SyntheticRenderer(), target, short_di(), space, start, budget=None,
                     store=store, run_id="passes", fallbacks=[start],
                     output_control="parameters/outputGain",
                     rng=np.random.default_rng(5), passes=True)
    assert len(today.searched) + len(today.frozen) == {0: 18, 2: 26, 4: 34}[len(on)]
    assert seen["renders"] == 0
    assert seen["spent"] == sum(s["renders"] for s in today.stages[:2])
    assert seen["best"].values == today.snapshots[0]["values"]
    assert seen["best"].total == today.snapshots[0]["score"]


def test_a_budget_that_cannot_cover_the_passes_is_refused_with_the_number(
        space, seed, target):
    rendered = []

    class Counts(SyntheticRenderer):
        def _render(self, *args):
            rendered.append(1)
            return super()._render(*args)

    need = S.passes_budget(Counts(), space, seed, fallbacks=0)
    assert not rendered, "the cost is known before anything renders"
    assert set(need["parts"]) == {"start point", "switches and options", "second sweep",
                                  "weak knobs", "refinement"}
    with pytest.raises(S.SearchError, match=str(need["explicit_most"])):
        S.search(Counts(), target, short_di(), space, seed, passes=True,
                 budget=need["explicit_least"] - 1)
    assert not rendered
    # Between the two the screen decides, and then the number is exact.
    with pytest.raises(S.SearchError) as refused:
        S.search(Counts(), target, short_di(), space, seed, passes=True,
                 budget=need["explicit_least"])
    exact = int(str(refused.value).split("that needs ")[1].split(":")[0])
    assert need["explicit_least"] < exact <= need["explicit_most"]


def test_an_unneeded_second_sweep_leaves_its_renders_to_the_refinement(
        space, seed, monkeypatch):
    plan = planned(space, seed, seed, short_di(), searched=[f"{AMP}Amp/{AMP}Volume"])
    costs = plan.costs(seed)
    plan.limit = plan.evaluator.spent + sum(costs.values()) - 1
    plan.switches()
    assert not plan.kept
    assert {d["pass"] for d in plan.decisions} == {"switches and options"}
    plan.weak_knobs()
    given = {}
    monkeypatch.setattr(S, "refine", lambda evaluator, start, knobs, budget, sigma, rng: (
        given.update(budget=budget, sigma=sigma) or ([], [])))
    plan.refine(None)
    assert given["budget"] == plan.left >= costs["second sweep"] + costs["refinement"]
    assert given["sigma"] == pytest.approx(S.INITIAL_SIGMA / 3)


def test_the_passes_stand_aside_where_they_mean_nothing(space, seed, target):
    """A backend that does not repeat itself, or enumerated switches: today's search,
    and a caveat that says what was not tried. Asked for nothing, no trace of them."""
    class Noisy(SyntheticRenderer):
        def metadata(self):
            from dataclasses import replace

            return replace(super().metadata(), reproducible=False)

    for renderer, switches in ((Noisy(), None),
                               (SyntheticRenderer(), [f"{AMP}Amp/{AMP}Bright"])):
        kwargs = dict(budget=60, shortlist=1, switches=switches)
        with_, without = (S.search(renderer, target, short_di(), space, seed, passes=on,
                                   **kwargs) for on in (True, False))
        assert with_.coverage == {} == without.coverage and not with_.decisions
        assert [c.values for c in with_.shortlist] == [c.values for c in without.shortlist]
        assert any("only the controls that moved the score most" in c
                   for c in with_.caveats)
        assert set(without.caveats) == {c for c in with_.caveats
                                        if "only the controls that moved" not in c}
