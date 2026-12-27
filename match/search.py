"""Spend a render budget on the parameters that turn out to matter.

The inversions in `match/invert.py` have already set what can be calculated. What
is left is genuinely a search: how hard the amp is driven, which cabinet and mic,
how much compression, and the interactions between them — none of which map onto a
closed-form measurement. This module spends renders on that, and the shape of it is
dictated by one fact from §2, D3: **a render is the only expensive thing here.**
Everything else — a fingerprint, a comparison, a decode — is milliseconds. So the
design question is never "how do we compute this faster", it is always "how do we
learn the most per render".

Four stages, in order, each one narrowing what the next has to consider:

1. **Screen.** Render each candidate parameter at its low and high end and see
   whether the objective moves at all. A parameter that does not move it is frozen
   for the run. Two renders each plus one baseline, once — and it pays for itself
   immediately: Morgan declares 125 searchable dimensions of which **87 are
   continuous**, and CMA-ES over 88 dimensions needs thousands of samples to do
   anything at all. (The other 38 are switches and selectors, which stage 2 owns.)
2. **Enumerate.** Amp, cab, mic and effect on/off are discrete, and interpolating
   between mic 3 and mic 4 means nothing. They are an outer loop, never a
   coordinate.
3. **Refine.** CMA-ES over what is left, seeded from the recipe stack with an
   explicit prior term, so a search that finds two equally good answers prefers
   the one closer to what a person would have dialled.
4. **Re-rank.** Re-render the shortlist at ±6 dB of input level. A preset that
   matches at one input level and falls apart at another is not a match — the
   repository's own THD measurements show how strongly breakup depends on it.

With `search(passes=True)` three passes over every other live control run between 3
and 4; they are described where they start, below `robustness_rerank`.

`budget` is the caller's. Only `passes=True` with no budget works one out
(`passes_budget`). Every stage reports what it used so the arithmetic is checkable.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import pathlib
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from match.renderer import canonical_settings
from match.space import Dimension, Space, _held, unmodelled_sections
from match.store import Store, Trial

# How much of the objective's range a parameter has to move before it is worth
# searching over. Not a tolerance on the objective itself: the screen renders at a
# parameter's two extremes, and a control whose ends score within this of each other
# is frozen. That is not proof it cannot matter: an interior optimum is invisible to
# the ends (audit D-M18).
#
# A *floor* on the floor. On a backend that does not repeat itself the real limit is
# whatever that backend's own variation is, and `screen` raises this to match — see
# `_backend_floor`.
SENSITIVITY_FLOOR = 0.01
# How many times a *shortlisted* candidate is scored at each input level on a
# backend that does not repeat itself. Three rather than the screen's five: the
# screen measures a spread and wants the conservative end of it, while this
# estimates a candidate's score, where the third observation is worth much more
# than the fifth. It is deliberately not applied inside CMA-ES — multiplying every
# sampled point by three buys a third of a search — nor to the topology loop,
# which §12h names as the ranking still made on one render each.
SHORTLIST_REPLICATES = 3
# A non-reproducible backend gets five observations of the same scalar score.
# Their peak-to-peak spread is deliberately conservative; two observations can
# accidentally agree even when the process has meaningful state variation.
NONREPRODUCIBLE_SCREEN_SAMPLES = 5

# The fraction of surviving parameters to freeze anyway, weakest first. The plan
# says "freeze the bottom quantile", and the reason it is a quantile as well as a
# floor is that the floor is absolute while budget is relative: with 60 parameters
# above the floor and 300 renders there is no point pretending to search all 60.
SENSITIVITY_QUANTILE = 0.25

# CMA-ES's initial step, in normalised space. §M4 says 0.15-0.2; the lower end,
# because the seed is the recipe stack rather than a random point and a large first
# step throws that information away.
INITIAL_SIGMA = 0.15

# The prior's weight is NOT here. `prior_deviation` is a dimension of the objective
# vector, so how much it counts is a number in `analysis/loss_profiles.json` — 0.15
# under `unpaired-v1`, 0.1 under `paired-v1`. A constant here would be a parameter
# that does nothing: changing it would show no effect and no error.

# The input-level offsets the shortlist is re-rendered at, in dB.
ROBUSTNESS_OFFSETS_DB = (-6.0, 6.0)

# The minimum objective-space separation between two shortlist entries. Two presets
# differing by 0.005 of an objective are the same preset as far as anyone listening is
# concerned, and a shortlist of five of them wastes four listening comparisons. A
# constant rather than a `pareto()` argument, which nothing outside tests overrode:
# a parameter with one call site pretends to be tunable.
DISTINCT_OBJECTIVE = 0.02


def generation_size(parameters: int) -> int:
    """How many renders one round of CMA-ES costs, for `parameters` of them.

    Hansen's λ. Exposed because it is the *granularity of the whole search* and not
    an internal of `refine`: below one generation the optimiser cannot take a step at
    all, so a caller sizing a budget needs this number, and so does the caveat that
    tells a user what to raise `--budget` to.
    """
    return 4 + int(3 * math.log(max(1, parameters)))


class SearchError(ValueError):
    """A search that cannot be set up, or a budget that cannot be spent."""


@dataclass
class Candidate:
    """One parameter vector and what it scored."""

    values: Dict[str, Any]
    objectives: Dict[str, float] = field(default_factory=dict)
    total: float = float("inf")
    trial_id: Optional[int] = None
    # Populated by `robustness_rerank`: the same vector's score at each input level.
    # On a backend that repeats itself each entry is one render; on one that does
    # not it is the mean of `replicates` of them, and `by_level_spread` records how
    # far apart they were.
    by_level: Dict[float, float] = field(default_factory=dict)
    by_level_spread: Dict[float, float] = field(default_factory=dict)
    # How many observations each `by_level` entry actually averages, per level. Not
    # one number for the candidate: a level that lost a render to a failure averages
    # fewer, and it can be the very level that sets `worst_level`. Reporting the
    # figure that was *asked for* there would say three and mean one.
    by_level_observations: Dict[float, int] = field(default_factory=dict)
    # How many were asked for. `by_level_observations` is what was obtained.
    replicates: int = 1
    # The render's integrated loudness, from this render or, for a cache hit, from
    # the stored fingerprint. `level_trim` needs its sign, which the `level`
    # objective (an absolute difference) does not keep.
    lufs: Optional[float] = None
    # Why this vector scored nothing, when a backend refused it outright. The
    # store has always recorded this; the candidate did not carry it, so the one
    # place that reads a failure — the screen's baseline — could only guess
    # between a silent render and an unmeasurable one, and said both.
    error: Optional[str] = None
    # Exact zeros came back: a result about the setting, and not `error`. A plugin
    # that is down raises `PluginFault` instead and never becomes a candidate.
    silent: bool = False
    # What `Evaluator.evaluate(halves=True)` adds: the score's own terms on the whole
    # excerpt and on each half of it (`whole`, `a`, `b`; None for a half that could not
    # be measured), and the echo times the waveforms show (`echo_ms`).
    passages: Optional[Dict[str, Any]] = None

    @property
    def reference_score(self) -> float:
        """The reference-level score on the best evidence this run has.

        `total` is one render — the one the search made and the store recorded, and
        `match/verdict.py` cross-checks a summary against exactly that trial, which
        is why it is never overwritten. On a backend that does not repeat itself the
        re-rank then measures the same settings at the same level two more times,
        and the mean of the three is a better estimate of what these settings score.
        Everything a person reads should be that estimate; printing `total` beside a
        range built from means is how a headline ends up outside the range quoted
        under it.
        """
        return self.by_level.get(0.0, self.total)

    @property
    def worst_level(self) -> Optional[float]:
        """The worst score across the input levels this was re-rendered at.

        The number the shortlist is ordered by after re-ranking, and deliberately
        the worst rather than the mean: a preset that is excellent at one input
        level and unusable at another is not a good match that happens to vary.
        """
        return max(self.by_level.values()) if self.by_level else None

    def dominates(self, other: "Candidate", dimensions: Sequence[str],
                  tolerance: float = 1e-9) -> bool:
        """Pareto domination: no worse anywhere, and better somewhere.

        Compared per dimension rather than on the scalar, because the scalar is one
        weighting of many and the point of an archive is to keep the answers that a
        different weighting would prefer.
        """
        better_somewhere = False
        for name in dimensions:
            mine, theirs = self.objectives.get(name), other.objectives.get(name)
            if mine is None or theirs is None:
                continue      # a dimension neither side measured cannot order them
            if mine > theirs + tolerance:
                return False
            if mine < theirs - tolerance:
                better_somewhere = True
        return better_somewhere


@dataclass
class SearchResult:
    """The shortlist, and enough of the accounting to check the claim."""

    shortlist: List[Candidate] = field(default_factory=list)
    frozen: Dict[str, float] = field(default_factory=dict)
    searched: List[str] = field(default_factory=list)
    # How much each *searched* parameter moved the objective, which the screen
    # measured and then discarded on the way out: `frozen` carried its numbers and
    # `searched` was a bare list, so the report's most useful column was a dash for
    # every row that had been kept, and a reader could not check the freeze decision.
    movement: Dict[str, float] = field(default_factory=dict)
    # The floor the freeze decisions were actually made against, which is the constant
    # raised to the backend's own band noise — and which a report has to have if it is
    # to say *why* a row was frozen rather than guess from a constant.
    floor: float = SENSITIVITY_FLOOR
    floor_observations: int = 1
    # Paths where one end of the range silences the render, and the value that does it.
    # The report called these "too small to matter" while the caveat block, in the same
    # document, said they silence the signal entirely.
    silences: Dict[str, float] = field(default_factory=dict)
    renders: int = 0
    cache_hits: int = 0
    wall_ms: float = 0.0
    caveats: List[str] = field(default_factory=list)
    # The one caveat that invalidates the headline rather than qualifying it: the
    # optimiser never ran, so "0.853, 25% closer" describes the inversion and the
    # screen's own probes. Held separately so a caller can put it first — it arrived
    # ninth of eleven, below the note about palm-muted playing.
    unsearched: Optional[str] = None
    run_id: Optional[str] = None
    # One entry per shortlisted candidate `level_trim` looked at: what it changed,
    # and the vector as it was before, so a caller can score both.
    level_trims: List[Dict[str, Any]] = field(default_factory=list)
    # Where the budget went, in order: `name`, `renders` (what counts against the
    # budget, so scores from the cache too: they sum to `Evaluator.spent`),
    # `from_cache` of those, `known_sounding` (extra renders the backend made to show
    # that a silent setting is the setting and not the plugin; outside the budget),
    # and `score`, the best after it.
    stages: List[Dict[str, Any]] = field(default_factory=list)
    # The best settings before the first pass and after each one. Cumulative: they can
    # say "stop after pass n", never "leave pass 2 out".
    snapshots: List[Dict[str, Any]] = field(default_factory=list)
    # With `passes`: one row per control of the pack, by path, and one entry per
    # control tried in passes 1 and 2 with what its change did to the score.
    coverage: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    decisions: List[Dict[str, Any]] = field(default_factory=list)
    # The total the run worked to, and the parts of it reserved for each step.
    budget: int = 0
    budget_parts: Dict[str, int] = field(default_factory=dict)

    @property
    def best(self) -> Optional[Candidate]:
        """The recommended candidate, after the ±6 dB re-rank reordered them."""
        return self.shortlist[0] if self.shortlist else None


class Evaluator:
    """Render, fingerprint, compare, and remember — the unit of budget.

    Every stage below calls this and nothing else, which is what makes the render
    count in `SearchResult` the truth rather than an estimate: there is exactly one
    place a render can happen.
    """

    def __init__(self, renderer, target, probe_di, space: Space,
                 profile: str = "unpaired-v1",
                 store: Optional[Store] = None, run_id: Optional[str] = None,
                 recipe: Optional[Mapping] = None,
                 reference_audio=None) -> None:
        from analysis import require
        from analysis.compare import load_profile

        require("searching for a preset")
        self.renderer = renderer
        self.probe_di = probe_di
        self.space = space
        self.profile = profile
        self.store = store
        self.run_id = run_id
        self.recipe = dict(recipe or {})
        self.renders = 0
        self.cache_hits = 0
        self.wall_ms = 0.0
        self._supported = supported_keys(renderer)
        self.residual_enabled = float(
            load_profile(profile).get("weights", {}).get("residual", 0.0) or 0.0
        ) > 0.0
        self.alignment_attempts = 0
        self.untrusted_alignments = 0
        self.weakest_alignment: Optional[float] = None
        # Held while the three counters above are updated. `evaluate_many` scores
        # inside its worker threads, and a summary statistic that loses an
        # increment is a wrong number in a report even though no score depends
        # on it.
        self._counters = threading.Lock()
        # Set by a caller that has several renderers to spend. `evaluate` is
        # unaffected either way: one vector is one render.
        self.pool = None
        self._halves: Optional[Dict[str, Any]] = None
        self._last_scored = None
        self.set_reference(target, reference_audio)

    def set_reference(self, target, reference_audio=None) -> None:
        """Set both halves of the reference used by a score.

        A fingerprint is sufficient for every statistical objective. A profile
        that weights ``residual`` also needs the waveform the fingerprint
        deliberately discarded. Keeping the two together prevents the benchmark's
        shared evaluator from updating one target and accidentally subtracting the
        previous target's audio.
        """
        self.target = target
        self._halves = None
        self.reference_audio = reference_audio
        self.reference_audio_sha = (
            None if not self.residual_enabled or reference_audio is None
            else _hash(reference_audio)
        )
        if self.residual_enabled and reference_audio is None:
            raise SearchError(
                f"loss profile {self.profile!r} weights waveform residual, but no "
                "reference samples were supplied. Pass the reamped recording's "
                "samples as reference_audio; a fingerprint alone cannot measure it."
            )

    def split_halves(self, targets: Optional[Sequence[Any]] = None) -> List[str]:
        """Prepare the two halves a kept change is checked on (`evaluate(halves=True)`).

        Both sides are cut at the DI's midpoint. `targets` are the reference's two
        half fingerprints; without them they are measured from the reference samples.
        Returns the halves the reference can be measured on: a half with no
        measurable loudness judges nothing, and the caller has to say so.
        """
        import numpy as np
        from analysis import io
        from analysis.fingerprint import fingerprint

        middle = len(self.probe_di) // 2
        rate = self.renderer.metadata().sample_rate
        regime = (getattr(self.target, "source", {}) or {}).get("regime") or "probe"
        halves: Dict[str, Any] = {}
        for index, (name, cut) in enumerate((("a", slice(0, middle)),
                                             ("b", slice(middle, None)))):
            audio = (None if self.reference_audio is None
                     else np.asarray(self.reference_audio)[cut])
            if targets is not None:
                target = targets[index]
            elif audio is None or not np.any(audio):
                target = None
            else:
                target = fingerprint(io.from_samples(audio, rate), regime=regime,
                                     excerpt_s=None)
            if target is not None and (target.source or {}).get("lufs_i") is None:
                target = None
            halves[name] = (cut, target, audio)
        described = [None if target is None else target.to_dict()
                     for _, target, _ in halves.values()]
        self._halves = {
            "parts": halves,
            # What a stored half score was measured against. The key of the score
            # itself does not cover this: a run without halves shares its scores.
            "key": hashlib.sha256(json.dumps(
                [described, middle, None if self.reference_audio is None
                 else _hash(self.reference_audio)],
                sort_keys=True).encode("utf-8")).hexdigest(),
        }
        return [name for name, (_, target, _) in halves.items() if target is not None]

    # --- the one expensive call ---------------------------------------------

    @property
    def spent(self) -> int:
        """What counts against the budget: every score asked for, rendered or cached.

        A score from the cache costs no render, but it has to cost budget. Otherwise
        the same command run again in the same folder searches further than the first
        time and gives another preset.
        """
        return self.renders + self.cache_hits

    def evaluate(self, values: Mapping, di=None,
                 offset_db: float = 0.0, use_cache: bool = True,
                 halves: bool = False) -> Candidate:
        """Score one parameter vector. Counts against the budget (`spent`), cached or not.

        `halves` also measures each half of the same render (`split_halves` first),
        into `Candidate.passages`. A cached score without them is rendered again; that
        costs the same budget, so what a search does never depends on the cache.

        `di` and `offset_db` travel together and both are recorded: a trial is
        "these parameters through this signal", so the same vector at a different
        input level is a different trial. Storing the offset is what stops
        `Store.best` from picking a candidate that only looked good because the DI
        was quieter.
        """
        from match.renderer import PluginFault, RenderError, cache_key

        settings = self._settings(values)
        signal = self.probe_di if di is None else di
        metadata = self.renderer.metadata()
        di_sha = _hash(signal)
        key = cache_key(metadata, di_sha, settings)
        # What is being cached is a *score*, and a score is not addressed by the
        # render alone: it also depends on the reference, on how the objective is
        # weighted, and on the seed the prior terms measure from. Keyed on the render
        # address alone, a second run in the same directory was served the first
        # run's objectives against a different recording — no error, no trial row,
        # and a report whose headline scored a match against somebody else's audio.
        scoring_key = _scoring_key(
            key, self.target, self.profile, self.recipe, self.reference_audio_sha)

        # A cached score is valid only when the backend is a function of its inputs.
        # Reused Audio Unit instances explicitly are not: reading an earlier score
        # would mix one plugin instance's endpoint with another instance's baseline.
        if use_cache and metadata.reproducible and self.store is not None:
            hit = self.store.cached(scoring_key)
            stored = self._stored_passages(hit) if halves else None
            if hit is not None and (stored is not None or not halves):
                self.cache_hits += 1
                return Candidate(values=dict(values), passages=stored,
                                 objectives=dict(hit.objectives or {}),
                                 total=float((hit.objectives or {}).get(
                                     "total", float("inf"))),
                                 trial_id=hit.trial_id,
                                 lufs=_stored_lufs(hit))

        started = time.perf_counter()
        error = None
        rendered = None
        try:
            rendered = self.renderer.render(signal, settings, di_sha256=di_sha)
        except PluginFault:
            # Not about this vector, so not a trial: the run stops.
            raise
        except (RenderError, ValueError) as e:
            # A backend that cannot render one vector has not invalidated the run.
            # The trial is stored with its error so the failure rate is earned.
            error = f"{type(e).__name__}: {e}"
        elapsed = (time.perf_counter() - started) * 1000.0
        self.renders += 1
        self.wall_ms += elapsed

        objectives, printed, error, vector = self._measured(rendered, values, error)
        passages = (self._passages(rendered, values, vector)
                    if halves and objectives is not None else None)
        if objectives is not None:
            self._last_scored = (rendered, values, vector)

        trial_id = None
        if self.store is not None and self.run_id is not None:
            document = None if printed is None else printed.to_dict()
            if passages is not None:
                document["halves"] = {"key": self._halves["key"], **passages}
            trial = self.store.add_trial(self.run_id, Trial(
                params=dict(settings),
                cache_key=key,
                objective_key=scoring_key,
                di_sha=di_sha,
                di_offset_db=float(offset_db),
                render_sha=None if rendered is None else _hash(rendered.audio),
                peak=None if rendered is None else rendered.peak,
                silent=None if rendered is None else rendered.silent,
                wall_ms=round(elapsed, 2),
                objectives=objectives,
                fingerprint=document,
                error=error,
            ))
            trial_id = trial.trial_id

        return Candidate(values=dict(values), objectives=objectives or {},
                         total=float((objectives or {}).get("total", float("inf"))),
                         trial_id=trial_id, error=error, lufs=_lufs(printed),
                         silent=rendered is not None and bool(rendered.silent),
                         passages=passages)

    def seconds_for_the_halves(self, targets: Optional[Sequence[Any]] = None
                               ) -> Optional[float]:
        """What scoring the halves adds to a render, timed on the last one scored here.
        None when nothing was rendered. No render, no trial, and nothing a score uses."""
        if self._last_scored is None:
            return None
        self.split_halves(targets)
        took = []
        for _ in range(2):                          # the first one can include loading
            started = time.perf_counter()
            self._passages(*self._last_scored)
            took.append(time.perf_counter() - started)
        self._halves = None
        return min(took)

    def _stored_passages(self, hit) -> Optional[Dict[str, Any]]:
        """A cached trial's half scores, if it has them against these same halves."""
        stored = (getattr(hit, "fingerprint", None) or {}).get("halves") or {}
        if self._halves is None or stored.get("key") != self._halves["key"]:
            return None
        return {name: value for name, value in stored.items() if name != "key"}

    def _passages(self, rendered, values: Mapping, vector) -> Dict[str, Any]:
        """The score's terms on the whole excerpt and on each half of one render."""
        import numpy as np
        from analysis import io
        from analysis.fingerprint import fingerprint

        if self._halves is None:
            raise SearchError("evaluate(halves=True) needs split_halves() first")
        rate = self.renderer.metadata().sample_rate
        found: Dict[str, Any] = {"whole": _score_terms(vector),
                                 "sound": _hash(rendered.audio)}
        for name, (cut, target, reference) in self._halves["parts"].items():
            found[name] = None
            audio = np.asarray(rendered.audio)[cut]
            if target is None or not np.any(audio):
                continue
            printed = fingerprint(io.from_samples(audio, rate), regime="probe",
                                  excerpt_s=None)
            if printed.source.get("lufs_i") is None:
                continue                       # too quiet to have a loudness at all
            half, error = self._compared(target, reference, printed, audio, values,
                                         count=False)
            if error is None:
                found[name] = _score_terms(half)
        found["echo_ms"] = (
            echo_times_ms(self.reference_audio, rendered.audio, rate)
            if self.reference_audio is not None
            and (self._supported is None or ECHO_TIME in self._supported) else [])
        return found

    def record_rendered(self, values: Mapping, rendered, *, di=None,
                        offset_db: float = 0.0, wall_ms: float = 0.0) -> Candidate:
        """Score and store audio rendered once outside :meth:`evaluate`.

        A blind audition has to keep the exact waveform the listener receives. On a
        stateful backend, asking ``evaluate`` to render and then rendering again for
        the audio file would create two different observations. The exporter renders
        once, hands that result here, and the resulting trial is therefore both the
        measured candidate and the heard candidate.
        """
        if self.store is None or self.run_id is None:
            raise SearchError("record_rendered needs a store and run_id")
        from match.renderer import cache_key

        settings = self._settings(values)
        signal = self.probe_di if di is None else di
        di_sha = _hash(signal)
        render_key = cache_key(self.renderer.metadata(), di_sha, settings)
        scoring_key = _scoring_key(
            render_key, self.target, self.profile, self.recipe,
            self.reference_audio_sha,
        )
        objectives, printed, error = self._measure(rendered, values, None)
        self.renders += 1
        self.wall_ms += float(wall_ms)
        trial = self.store.add_trial(self.run_id, Trial(
            params=dict(settings), cache_key=render_key,
            objective_key=scoring_key, di_sha=di_sha,
            di_offset_db=float(offset_db), render_sha=_hash(rendered.audio),
            peak=rendered.peak, silent=rendered.silent,
            wall_ms=round(float(wall_ms), 2), objectives=objectives,
            fingerprint=None if printed is None else printed.to_dict(), error=error,
        ))
        return Candidate(
            values=dict(values), objectives=objectives or {},
            total=float((objectives or {}).get("total", float("inf"))),
            trial_id=trial.trial_id, error=error, lufs=_lufs(printed),
        )

    def evaluate_many(self, jobs: Sequence[Mapping], di=None,
                      offset_db: float = 0.0,
                      use_cache: bool = True) -> List[Candidate]:
        """Score several vectors, rendering them at once where a pool allows it.

        Returns candidates **in the order given**, whatever order they finish in.
        A search whose population came back reordered under load would be a search
        whose answer depended on how busy the machine was.

        The three stages that spend renders in bulk all ask for independent ones —
        the screen's two per parameter, a CMA-ES generation's λ samples, the
        re-rank's replicates — so this is where a pool pays. Without one it walks
        the list through `evaluate`, which is exactly what those stages did before
        and is still what a reproducible backend wants: a second renderer buys
        nothing when the first is a function of its inputs.

        Cache lookups, budget counting and store writes stay on the calling thread
        and in list order, so a run's trial ids and render count do not depend on
        thread scheduling either.
        """
        if self.pool is None or len(jobs) < 2:
            return [self.evaluate(values, di=di, offset_db=offset_db,
                                  use_cache=use_cache) for values in jobs]
        if not self.pool.metadata().reproducible:
            # A guard rather than a note in a docstring, because §12j is a rule
            # about what a measurement means and those get ignored when they are
            # only written down. Every caller of this method is comparing its
            # results with each other or with a baseline, and spreading a
            # comparison across plugin instances gives it whatever offset separates
            # them: measured on Tone King, `/leadAmpMidBite` moves 0.0027 within one
            # instance and 0.0214 with the probes on a second instance and no
            # concurrency at all — 187 times its own repeat spread.
            raise SearchError(
                f"this backend reports reproducible=false, so a pool of "
                f"{self.pool.workers} renderers cannot be used to score a batch: "
                f"the results would be compared with each other across plugin "
                f"instances, and §12j of docs/tone-matching-plan.md measures what "
                f"that does to the answer.\n"
                f"  Leave `Evaluator.pool` unset here. A pool is sound on this "
                f"backend where the work is independent rather than compared — one "
                f"instance per benchmark worker, with each target's comparisons "
                f"staying on the one its thread holds."
            )
        # The members must be the backend this evaluator says it is: the cache key
        # and the sample rate the audio is read at both come from `self.renderer`
        # while the audio comes from a member.
        self.pool.verify_matches(self.renderer)

        from match.renderer import PluginFault, RenderError, cache_key

        metadata = self.renderer.metadata()
        signal = self.probe_di if di is None else di
        di_sha = _hash(signal)

        prepared = []
        for values in jobs:
            settings = self._settings(values)
            key = cache_key(metadata, di_sha, settings)
            scoring_key = _scoring_key(key, self.target, self.profile, self.recipe,
                                       self.reference_audio_sha)
            hit = None
            if use_cache and metadata.reproducible and self.store is not None:
                hit = self.store.cached(scoring_key)
            prepared.append((values, settings, key, scoring_key, hit))

        pending = [index for index, row in enumerate(prepared) if row[4] is None]
        measured = {}
        # A worker that dies on something other than a render failure must not
        # surface as `KeyError` on the caller with the cause lost to the threading
        # excepthook. `evaluate` would have propagated it with its traceback.
        failures: Dict[int, BaseException] = {}
        spent: Dict[int, float] = {}

        def score(index: int) -> None:
            values, settings, _, _, _ = prepared[index]
            started = time.perf_counter()
            error = None
            rendered = None
            try:
                try:
                    rendered = self.pool.render_one(signal, settings, di_sha)
                except PluginFault:
                    raise                       # reaches the caller through `failures`
                except (RenderError, ValueError) as e:
                    error = f"{type(e).__name__}: {e}"
                elapsed = (time.perf_counter() - started) * 1000.0
                # Recorded here, not after scoring: the render is paid for whether
                # or not `_measure` then succeeds, and charging from `measured`
                # under-counted by one for every job that rendered and then failed
                # to score — which is the shape this catch was added for.
                with self._counters:
                    spent[index] = elapsed
                objectives, printed, error = self._measure(rendered, values, error)
            except BaseException as unexpected:      # noqa: BLE001 — re-raised below
                # Everything that is not "this vector would not render". A dead
                # Swift server gives `BrokenPipeError` through the subprocess pipe,
                # which is neither a `RenderError` nor a `ValueError`, and it used
                # to reach the caller as `KeyError` with the cause left in the
                # threading excepthook.
                failures[index] = unexpected
                return
            measured[index] = (rendered, objectives, printed, error, elapsed)

        threads = [threading.Thread(target=score, args=(index,), daemon=True)
                   for index in pending]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if failures:
            # Charge what was actually rendered before raising. `SearchResult`'s
            # render count is documented as the truth rather than an estimate, and
            # a batch that dies after four renders spent four.
            for index in sorted(spent):
                self.renders += 1
                self.wall_ms += spent[index]
            raise failures[min(failures)]

        results: List[Candidate] = []
        for index, (values, settings, key, scoring_key, hit) in enumerate(prepared):
            if hit is not None:
                self.cache_hits += 1
                results.append(Candidate(
                    values=dict(values),
                    objectives=dict(hit.objectives or {}),
                    total=float((hit.objectives or {}).get("total", float("inf"))),
                    trial_id=hit.trial_id, lufs=_stored_lufs(hit)))
                continue
            rendered, objectives, printed, error, elapsed = measured[index]
            self.renders += 1
            self.wall_ms += elapsed
            trial_id = None
            if self.store is not None and self.run_id is not None:
                trial = self.store.add_trial(self.run_id, Trial(
                    params=dict(settings),
                    cache_key=key,
                    objective_key=scoring_key,
                    di_sha=di_sha,
                    di_offset_db=float(offset_db),
                    render_sha=None if rendered is None else _hash(rendered.audio),
                    peak=None if rendered is None else rendered.peak,
                    silent=None if rendered is None else rendered.silent,
                    wall_ms=round(elapsed, 2),
                    objectives=objectives,
                    fingerprint=None if printed is None else printed.to_dict(),
                    error=error,
                ))
                trial_id = trial.trial_id
            results.append(Candidate(
                values=dict(values), objectives=objectives or {},
                total=float((objectives or {}).get("total", float("inf"))),
                trial_id=trial_id, error=error, lufs=_lufs(printed)))
        return results

    def _measure(self, rendered, values: Mapping, error):
        """Turn one render into an objective vector, or into a reason there is none.

        Split out of `evaluate` so `evaluate_many` can run it inside the worker
        thread that produced the render rather than serially afterwards. The two
        costs are the same order — §12j measures a fingerprint at 65.8 ms on one
        thread, and Morgan's 4.54 renders/s implies about 220 ms per render — so
        scoring serially would give back roughly a quarter of what the pool buys.

        The three alignment counters are the only shared state here, and they are
        summary statistics for a caveat rather than anything a score depends on —
        but a lost increment is still a wrong number in a report, so they take a
        lock.
        """
        return self._measured(rendered, values, error)[:3]

    def _measured(self, rendered, values: Mapping, error):
        """`_measure`, and the comparison the score was collapsed from."""
        from analysis import io
        from analysis.compare import scalar
        from analysis.fingerprint import fingerprint

        objectives: Optional[Dict[str, float]] = None
        printed = vector = None
        if rendered is not None and not rendered.silent:
            sample_rate = self.renderer.metadata().sample_rate
            printed = fingerprint(io.from_samples(rendered.audio, sample_rate),
                                  regime="probe", excerpt_s=None)
            vector, unmeasured = self._compared(
                self.target, self.reference_audio, printed, rendered.audio, values)
            error = unmeasured or error
            objectives = {name: float(value) for name, value in vector.values.items()
                          if value is not None}
            total = scalar(vector)
            if error is not None or total is None:
                # A required waveform term failed, or nothing the profile weights
                # was measurable on both sides. Either way there is no ordering to
                # be had; it must not become a zero or a silently renormalised score.
                objectives = None
            else:
                objectives["total"] = float(total)
        return objectives, printed, error, vector

    def _compared(self, target, reference_audio, printed, audio, values: Mapping,
                  count: bool = True):
        """One passage of a render against the same passage of the reference:
        `(comparison, None)`, or a reason why a required term is missing."""
        from analysis.compare import compare

        waveform_residual = error = None
        if self.residual_enabled:
            from analysis.align import align, residual_db

            reference, candidate, alignment = align(
                reference_audio, audio, self.renderer.metadata().sample_rate)
            if count:
                correlation = abs(float(alignment.correlation))
                with self._counters:
                    self.alignment_attempts += 1
                    self.weakest_alignment = (
                        correlation if self.weakest_alignment is None
                        else min(self.weakest_alignment, correlation)
                    )
                    if not alignment.trustworthy:
                        # ``align`` deliberately returns the unshifted signals here.
                        # The resulting residual is conservative about an unknown
                        # timing relationship instead of inventing one from noise.
                        self.untrusted_alignments += 1
            waveform_residual = residual_db(reference, candidate)
            if waveform_residual is None:
                error = (
                    "paired waveform residual is not measurable: the aligned "
                    "reference has no usable mono energy"
                )
        return compare(
            target, printed, profile=self.profile,
            prior_deviation=self._prior_deviation(values),
            complexity=self._complexity(values),
            residual_db=waveform_residual,
        ), error

    # --- what the renderer is actually given --------------------------------

    def _settings(self, values: Mapping) -> Dict[str, Any]:
        """The live dimensions this backend models, keyed the way it wants them.

        Filtered twice, and both filters matter. `Space.active()` drops what the
        current switch positions make unreachable, so a render is never charged for
        moving a control inside a bypassed section. `_supported` drops what the
        backend does not model at all: the synthetic chain covers 45 of Morgan's
        132 and *refuses* anything else, which is correct of it and would otherwise
        turn every trial into an error.
        """
        settings: Dict[str, Any] = {}
        for dimension in self.space.active(values):
            value = _get(values, dimension)
            if value is None:
                continue
            if self._supported is not None and dimension.path not in self._supported:
                continue
            settings[dimension.path] = value
        return settings

    # --- the two terms that are not properties of two recordings ------------

    def _prior_deviation(self, values: Mapping) -> Optional[float]:
        """RMS distance from the recipe seed, in normalised units.

        None without a seed, which is the honest answer: with nothing to deviate
        from there is no deviation, and reporting 0.0 would tell the objective that
        every candidate is exactly what a person would have dialled.
        """
        if not self.recipe:
            return None
        from match.space import _to_unit

        squares = []
        for dimension in self.space.dimensions:
            seed = _get(self.recipe, dimension)
            current = _get(values, dimension)
            if seed is None or current is None:
                continue
            squares.append((_to_unit(dimension, current)
                            - _to_unit(dimension, seed)) ** 2)
        if not squares:
            return None
        return math.sqrt(sum(squares) / len(squares))

    def _complexity(self, values: Mapping) -> Optional[float]:
        """How many controls this moved away from the seed, as a fraction.

        So the shortlist can prefer the simpler of two equals. Also None without a
        seed: "moved from nothing" is not a count.
        """
        if not self.recipe:
            return None
        from match.space import _to_unit

        moved = considered = 0
        for dimension in self.space.dimensions:
            seed = _get(self.recipe, dimension)
            current = _get(values, dimension)
            if seed is None or current is None:
                continue
            considered += 1
            if abs(_to_unit(dimension, current) - _to_unit(dimension, seed)) > 1e-6:
                moved += 1
        return (moved / considered) if considered else None


# --- stage 1: the sensitivity screen ----------------------------------------


@dataclass
class Screen:
    """What the sensitivity screen decided, and what it decided it on.

    A tuple of five before, which is why the sixth value — the floor the screen
    *actually used* — had nowhere to go. `screen` raises the floor to the backend's own
    band noise (`_backend_floor`), then threw that number away, so both readers
    classified against the `SENSITIVITY_FLOOR` constant instead. With a backend
    declaring 0.23 dB of band noise the effective floor is 0.0767, and a parameter cut
    by it at 0.0208 was reported as "the weakest 25% that did move it — a larger budget
    would search them". No budget will search it; the floor is not a budget.
    """

    searched: List[str] = field(default_factory=list)
    frozen: Dict[str, float] = field(default_factory=dict)
    probes: List["Candidate"] = field(default_factory=list)
    movement: Dict[str, float] = field(default_factory=dict)
    silences: Dict[str, float] = field(default_factory=dict)
    floor: float = SENSITIVITY_FLOOR
    repeat_failures: int = 0
    repeat_observations: int = 1


def _screenable(evaluator: Evaluator, seed: Mapping) -> List[Dimension]:
    return [d for d in evaluator.space.active(seed)
            if not d.switch and d.kind != "enum"
            and (evaluator._supported is None
                 or d.path in evaluator._supported)]


def screen(evaluator: Evaluator, seed: Mapping,
           floor: float = SENSITIVITY_FLOOR,
           quantile: float = SENSITIVITY_QUANTILE,
           only: Optional[Sequence[str]] = None) -> Screen:
    """Which parameters move the objective, and by how much.

    Two renders per parameter — its low end and its high end, everything else at the
    seed — so the cost is known before it is spent: 2N + 1 on a reproducible
    backend, and 2N + 5 on one that is not, where the four extra renders measure
    the seed's own scalar spread. Returns a `Screen`: the paths worth searching,
    the ones frozen with the movement that decided each, **every probe worth
    reusing** — the baseline and both extremes of every candidate, but not the
    repeat observations, which are the seed again and offer the shortlist
    nothing — the movement of every parameter, searched or frozen, so a report can
    show the decision rather than assert it, and the floor those decisions were
    actually made against.

    The probes matter. They are renders that were paid for and compared, and a
    parameter at an extreme is a legitimate parameter vector: measured on a target
    differing in volume, treble and bass, one screen probe scored 0.525 while the
    whole CMA-ES stage found nothing better than 0.694. Discarding them was throwing
    away a fifth of the budget and, on that run, the best answer in it.

    The extremes are the probe because they are cheap, not because they are
    sufficient. They show how far a control moves the objective between its two
    ends, which misses an interior optimum: a control whose ends score alike can
    still matter in between. In known-answer sweeps this froze the only wrong
    control in 34 of 96 cases (audit D-M18); a midpoint probe is the parked fix.

    Two things it deliberately does not do. It does not screen switches: turning an
    effect off changes what is reachable rather than shifting a value, so the
    topology loop owns them. And it does not screen a parameter the backend cannot
    be driven with, because that render measures the backend's silence rather than
    the control.
    """
    floor = float(floor)
    candidates = _screenable(evaluator, seed)
    if only is not None:
        wanted = set(only)
        candidates = [d for d in candidates if d.path in wanted]
    if not candidates:
        raise SearchError(
            "nothing to screen: no continuous dimension of this space is both live "
            "under the seed values and supported by this backend.\n"
            "  Check that the seed switches the effects on, and that the renderer's "
            "parameter_specs() covers the pack's parameters."
        )

    probes: List[Candidate] = []
    silences: Dict[str, float] = {}
    reproducible = bool(evaluator.renderer.metadata().reproducible)
    # A reused plugin instance is not a function of its inputs. Several actual seed
    # renders measure the scalar objective's own peak-to-peak spread; a cached score
    # from an earlier process cannot answer that question. Reproducible backends keep
    # the old one-render path.
    baseline = evaluator.evaluate(seed, use_cache=reproducible)
    probes.append(baseline)
    if not baseline.objectives:
        why = (f"the backend refused it — {baseline.error}" if baseline.error
               else "a silent render, or no dimension the loss profile weights")
        raise SearchError(
            f"the seed vector produced nothing to compare against: {why}.\n"
            f"  Every movement below is measured against this, so the screen cannot "
            f"proceed without it."
        )
    repeats = [baseline]
    if not reproducible:
        repeats.extend(
            evaluator.evaluate(seed, use_cache=False)
            for _ in range(NONREPRODUCIBLE_SCREEN_SAMPLES - 1)
        )
    repeat_failures = sum(not candidate.objectives for candidate in repeats)
    floor = max(floor, _backend_floor(
        evaluator, repeats, expected=NONREPRODUCIBLE_SCREEN_SAMPLES,
    ))

    # Deliberately one render at a time, even where a pool exists. The screen
    # measures each probe *against the baseline*, and on a backend that is not a
    # function of its inputs a probe rendered by one plugin instance compared with
    # a baseline rendered by another is not the same measurement. Measured on Tone
    # King: `/leadAmpMidBite` moves 0.0027 when both come from one instance and
    # 0.0214 with the probes on a second instance and no concurrency at all. It is
    # frozen either way — the quartile cut takes it — but the extra control above
    # the floor changes the cut's denominator and promotes a different one. §12j.
    movement: Dict[str, float] = {}
    for dimension in candidates:
        low, high = dimension.bounds()
        scores = []
        silenced = []
        for value in (low, high):
            probe = dict(seed)
            probe[(dimension.module, dimension.key)] = dimension.quantise(value)
            scored = evaluator.evaluate(probe)
            probes.append(scored)
            if scored.objectives:
                scores.append(scored.total)
            else:
                silenced.append(value)
        if len(scores) == 1 and silenced:
            # One end silenced the render and the other did not, which is a *measured*
            # fact about the control rather than a failure to measure it: a noise gate
            # at its threshold mutes the signal, by design. Treated as "unknown" this
            # produced the same caveat on every run of the tool, two renders spent on
            # a structural certainty — and the caveat block is where the real warnings
            # are, so padding it teaches people to skip it.
            #
            # The movement is the end that *did* render, measured against the baseline.
            # This line said `= 0.0`, and a report then printed `0.0000` under "distance
            # moved" for a control that had moved it by 0.0413 — four times the floor.
            # Measured on Morgan: `parameters/gateThreshold`'s live end scored 0.8438
            # against a baseline of 0.8025. A fabricated measurement, about the one
            # control the caveat block calls the commonest way a preset sounds broken.
            #
            # It stays frozen, and that is now said in `silences` rather than implied by
            # a zero that no floor could clear. The screen reads a control by its two
            # extremes (which miss an interior optimum, D-M18); when one extreme cannot
            # be scored at all there is not even that reading, so handing the control to an
            # optimiser means handing it a region where half the renders come back
            # silent. Frozen on the honest ground that it could not be screened, with
            # its real movement on the record.
            movement[dimension.path] = abs(scores[0] - baseline.total)
            silences[dimension.path] = float(silenced[0])
            continue
        # A parameter whose extremes both failed to render is *unknown*, not inert.
        # Freezing it is still the right call — nothing was learned about it — but
        # the movement is recorded as NaN so a report does not claim it was measured.
        movement[dimension.path] = (max(scores) - min(scores) if len(scores) == 2
                                    else float("nan"))

    # A path where one extreme silenced the render is out of the search regardless of
    # what its live end measured — see the comment above. Excluded here, explicitly,
    # rather than by recording a movement of zero and relying on the floor to do it.
    measured = {path: value for path, value in movement.items()
                if not _isnan(value) and path not in silences}
    above = {path: value for path, value in measured.items() if value >= floor}
    # Then the quantile, weakest first, over what cleared the floor.
    ordered = sorted(above, key=lambda path: above[path])
    cut = int(len(ordered) * float(quantile))
    searched = ordered[cut:]
    frozen = {path: value for path, value in movement.items()
              if path not in set(searched)}
    # Strongest first, which is the order a caller wants to read and the order
    # CMA-ES benefits from when its budget runs out mid-population.
    searched.sort(key=lambda path: above[path], reverse=True)
    return Screen(searched=searched, frozen=frozen, probes=probes,
                  movement=movement, silences=silences, floor=floor,
                  repeat_failures=repeat_failures,
                  repeat_observations=len(repeats))


# --- stage 2: topology ------------------------------------------------------


def topologies(space: Space, seed: Mapping,
               switches: Optional[Sequence[str]] = None,
               selectors: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
    """The discrete choices, as whole vectors to try rather than coordinates.

    Amp, cab, mic and effect on/off are enumerated because interpolating between
    mic 3 and mic 4 means nothing — the numbers are labels, and a gradient over
    labels is a gradient over the order somebody happened to list them in.

    Exhaustive over the *given* switches and selectors, and the caller is expected
    to give few: this is a product, so five two-state switches is 32 topologies and
    each one costs a whole inner search. Passing nothing returns the seed alone,
    which is the honest default — guessing which of Morgan's 32 switches are worth
    enumerating is not something this can know.
    """
    variants: List[Dict[str, Any]] = [dict(seed)]
    for path in switches or ():
        dimension = _dimension(space, path)
        if not dimension.switch:
            raise SearchError(
                f"{path} is kind {dimension.kind!r}, not a switch. Pass it as a "
                f"selector if it has members, or leave it to the continuous search."
            )
        grown = []
        for base in variants:
            for state in (False, True):
                variant = dict(base)
                variant[(dimension.module, dimension.key)] = state
                grown.append(variant)
        variants = grown

    for path in selectors or ():
        dimension = _dimension(space, path)
        members = sorted((dimension.members or {}), key=int)
        if not members:
            raise SearchError(
                f"{path} declares no members, so there is nothing to enumerate. "
                f"The space excludes such selectors for the same reason: a stored "
                f"integer the plugin never displays cannot be chosen on purpose."
            )
        grown = []
        for base in variants:
            for stored in members:
                variant = dict(base)
                variant[(dimension.module, dimension.key)] = int(stored)
                grown.append(variant)
        variants = grown
    return variants


# --- stage 3: CMA-ES --------------------------------------------------------


def refine(evaluator: Evaluator, seed: Mapping, searched: Sequence[str],
           budget: int, sigma: float = INITIAL_SIGMA,
           rng=None) -> Tuple[List[Candidate], List[str]]:
    """CMA-ES over the screened parameters, seeded from the recipe stack.

    Returns every candidate it evaluated, plus caveats. The implementation is the
    standard (μ/μ_w, λ)-CMA-ES with the usual constants — no PyTorch, no `cma`
    dependency (§2, D4), just numpy — because the thing being optimised is 10 to 40
    dimensions of bounded continuous parameters, which is squarely what CMA-ES was
    designed for and does not need a framework.

    Bounds are handled by clipping the evaluated **sample**, and that is sufficient: the
    new mean is `weights @ selected`, the weights are positive and sum to one, and every
    row of `selected` was clipped into [0, 1] — so the mean is a convex combination of
    points in the box and is therefore in the box. It cannot leave, and no separate
    guard on it can do anything. Measured: on a sphere at unit 0.02 (n=8, σ=0.15, 600
    evaluations, four seeds) clipping the mean or not agrees to every digit printed,
    and with the optimum placed *outside* the box at unit −0.30 both pin the mean at
    exactly 0.000.
    """
    import numpy as np

    if not searched:
        return [], ["the screen froze every parameter, so there was nothing to "
                    "refine — the inversion's answer stands"]
    if budget <= 0:
        return [], [f"no budget was left for the optimiser after screening "
                    f"{len(searched)} parameters, so the seed stands"]

    rng = np.random.default_rng(0) if rng is None else rng
    dimensions = [_dimension(evaluator.space, path) for path in searched]
    n = len(dimensions)

    from match.space import _to_unit

    # `or d.bounds()[0]` here read a seed value of exactly **0.0** as absent, because
    # 0.0 is falsy — so a searched parameter sitting at zero started the optimiser at
    # the *bottom* of its range instead. That is not a corner case: the bundled
    # `Example_Clean_PR12.xml` has 35 continuous dimensions at exactly 0.0, including
    # all nine EQ bands (−12..+12 dB, so 0.0 is the middle) and `inputGain`. It also
    # made `None` and `0.0` indistinguishable, which is the very confusion
    # `Space.encode` was rewritten to refuse.
    def start_at(dimension: Dimension) -> float:
        value = _get(seed, dimension)
        if value is None:
            return _to_unit(dimension, dimension.bounds()[0])
        return _to_unit(dimension, value)

    mean = np.array([start_at(d) for d in dimensions], dtype=np.float64)

    # The textbook defaults (Hansen). Written out rather than tuned, so that a
    # future change to them is visible as a change.
    lambda_ = generation_size(n)
    mu = lambda_ // 2
    raw = np.array([math.log(mu + 0.5) - math.log(i + 1) for i in range(mu)])
    weights = raw / raw.sum()
    mu_eff = 1.0 / float(np.sum(weights ** 2))
    c_c = (4 + mu_eff / n) / (n + 4 + 2 * mu_eff / n)
    c_s = (mu_eff + 2) / (n + mu_eff + 5)
    c_1 = 2 / ((n + 1.3) ** 2 + mu_eff)
    c_mu = min(1 - c_1, 2 * (mu_eff - 2 + 1 / mu_eff) / ((n + 2) ** 2 + mu_eff))
    damps = 1 + 2 * max(0.0, math.sqrt((mu_eff - 1) / (n + 1)) - 1) + c_s
    chi_n = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n ** 2))

    path_c = np.zeros(n)
    path_s = np.zeros(n)
    covariance = np.eye(n)
    step = float(sigma)

    evaluated: List[Candidate] = []
    caveats: List[str] = []
    generations = 0
    while len(evaluated) + lambda_ <= budget:
        try:
            eigenvalues, eigenvectors = np.linalg.eigh(covariance)
        except np.linalg.LinAlgError:
            caveats.append(
                f"the search lost its bearings after {generations} rounds and "
                f"stopped early — the best of the {len(evaluated)} settings it had "
                f"tried by then is what you have. Running it again with a different "
                f"--seed usually gets further."
            )
            break
        eigenvalues = np.maximum(eigenvalues, 1e-20)
        root = eigenvectors @ np.diag(np.sqrt(eigenvalues))

        offsets = rng.standard_normal((lambda_, n))
        samples = np.clip(mean + step * (offsets @ root.T), 0.0, 1.0)
        scored = []
        for sample in samples:
            candidate = evaluator.evaluate(_decode(evaluator.space, dimensions,
                                                   sample, seed))
            evaluated.append(candidate)
            scored.append((candidate.total, sample))

        scored.sort(key=lambda pair: pair[0])
        if not math.isfinite(scored[0][0]):
            caveats.append(
                f"every candidate in generation {generations + 1} failed to render "
                f"or produced nothing to compare, so the optimiser stopped rather "
                f"than moving its mean towards a failure"
            )
            break

        selected = np.array([pair[1] for pair in scored[:mu]])
        previous = mean.copy()
        # No clip. A convex combination of clipped samples is inside the box already —
        # see the docstring — so `np.clip` here was dead, and dead code that looks like
        # a safety guard is worse than none: it invites the reader to believe a bound is
        # being enforced somewhere it is not needed and to stop looking for where it is.
        mean = weights @ selected

        # The two evolution paths, and the step-size and covariance updates they
        # drive. Standard CMA-ES.
        inverse_root = eigenvectors @ np.diag(1 / np.sqrt(eigenvalues)) @ eigenvectors.T
        displacement = (mean - previous) / step
        path_s = ((1 - c_s) * path_s
                  + math.sqrt(c_s * (2 - c_s) * mu_eff) * (inverse_root @ displacement))
        h_sigma = (np.linalg.norm(path_s)
                   / math.sqrt(1 - (1 - c_s) ** (2 * (generations + 1)))
                   / chi_n) < (1.4 + 2 / (n + 1))
        path_c = ((1 - c_c) * path_c
                  + (math.sqrt(c_c * (2 - c_c) * mu_eff) * displacement if h_sigma
                     else 0.0))
        spread = (selected - previous) / step
        covariance = ((1 - c_1 - c_mu) * covariance
                      + c_1 * (np.outer(path_c, path_c)
                               + (0.0 if h_sigma else c_c * (2 - c_c)) * covariance)
                      + c_mu * (spread.T @ (weights[:, None] * spread)))
        covariance = (covariance + covariance.T) / 2.0
        step *= math.exp((c_s / damps) * (np.linalg.norm(path_s) / chi_n - 1))
        generations += 1

        # Stop rather than floor the step: below the finest stored change, every
        # further render repeats one already made (1e-4 in unit space is 0.0024 dB
        # against an EQ band's 0.25 dB quantum), and a floor would spend the rest
        # of the budget on those duplicates.
        if step < _quantisation_step(dimensions):
            caveats.append(
                f"the optimiser stopped after {generations} generations and "
                f"{len(evaluated)} renders: its step had become finer than the "
                f"smallest change these controls can store, so every further render "
                f"would have repeated one already made"
            )
            break

    # No "it never ran" caveat here. `search` owns that message, because it is the only
    # caller that knows what the fixed costs were and can therefore name the number to
    # raise `--budget` to.
    return evaluated, caveats


# --- the Pareto archive ------------------------------------------------------


def pareto(candidates: Sequence[Candidate], dimensions: Sequence[str],
           limit: int = 5) -> List[Candidate]:
    """The non-dominated candidates, thinned to perceptually distinct ones.

    Thinned by `DISTINCT_OBJECTIVE`.
    """
    distinct = DISTINCT_OBJECTIVE
    usable = [c for c in candidates if c.objectives and math.isfinite(c.total)]
    front = [c for c in usable
             if not any(other.dominates(c, dimensions) for other in usable)]
    front.sort(key=lambda c: c.total)

    kept: List[Candidate] = []
    for candidate in front:
        if all(_separation(candidate, other, dimensions) >= distinct for other in kept):
            kept.append(candidate)
        if len(kept) >= limit:
            break
    return kept


# --- stage 3b: output level ---------------------------------------------------


# Below this the loudness is already as close as a render's own variation allows,
# and one more render buys nothing.
LEVEL_TRIM_MIN_DB = 0.5


def level_trim(evaluator: Evaluator, shortlist: Sequence[Candidate], space: Space,
               control: str, floor: float = 0.0,
               ) -> Tuple[List[Candidate], List[Dict[str, Any]]]:
    """Set each shortlisted candidate's output gain to close its loudness gap.

    `level` carries little weight in the loss, so a search can finish with the tone
    right and the output several dB off — measured, up to 19 dB with the exact DI.
    The output gain is a gain after the amp: the gap in integrated loudness between
    the reference and the candidate's render is the change it needs, which is what
    `invert.output_level` computes before the search. One render per candidate
    checks it. The trimmed vector replaces the original when it scores better — or,
    on a backend that does not repeat itself, when its `level` term improved and
    its total is no worse than the original by more than `floor`, the screen's
    measured repeat spread: the original's total is the lowest of many noisy
    renders, so one fresh render of anything tends to lose to it.
    """
    target_lufs = (getattr(evaluator.target, "source", {}) or {}).get("lufs_i")
    reproducible = bool(evaluator.renderer.metadata().reproducible)
    dimension = _dimension(space, control)
    low, high = dimension.bounds()
    trimmed: List[Candidate] = []
    records: List[Dict[str, Any]] = []
    for candidate in shortlist:
        record: Dict[str, Any] = {"control": control, "applied": False,
                                  "trial_before": candidate.trial_id,
                                  "total_before": round(candidate.total, 4)}
        current = _get(candidate.values, dimension)
        reason = ("the reference has no integrated loudness" if target_lufs is None
                  else "the candidate was not scored" if not candidate.objectives
                  else "the candidate's render has no integrated loudness"
                  if candidate.lufs is None
                  else f"the candidate does not set {control}" if current is None
                  else None)
        if reason is not None:
            record["reason"] = reason
            trimmed.append(candidate)
            records.append(record)
            continue
        gap = float(target_lufs) - float(candidate.lufs)
        wanted = min(max(float(current) + gap, float(low)), float(high))
        value = dimension.quantise(wanted)
        record.update(gap_db=round(gap, 2), before=float(current), after=float(value),
                      values_before=dict(candidate.values))
        if abs(gap) < LEVEL_TRIM_MIN_DB:
            record["reason"] = f"already within {LEVEL_TRIM_MIN_DB} dB"
        elif value == current:
            record["reason"] = f"{control} is already at its limit"
        if "reason" in record:
            trimmed.append(candidate)
            records.append(record)
            continue
        from match.space import _spellings

        key = (dimension.module, dimension.key)
        values = {k: v for k, v in candidate.values.items()
                  if k != key and k not in set(_spellings(key))}
        values[key] = value
        scored = evaluator.evaluate(values)
        record["total_after"] = (round(scored.total, 4) if scored.objectives
                                 else None)
        record["trial_after"] = scored.trial_id
        better = bool(scored.objectives) and scored.total < candidate.total
        level_better = (bool(scored.objectives)
                        and scored.objectives.get("level", float("inf"))
                        < candidate.objectives.get("level", float("inf")))
        within_noise = (not reproducible and level_better
                        and scored.total <= candidate.total + float(floor))
        if better or within_noise:
            record["applied"] = True
            if not better:
                record["within_noise"] = True
            trimmed.append(scored)
        else:
            record["reason"] = (
                f"the trimmed render could not be scored: {scored.error}"
                if not scored.objectives else
                "the trimmed render did not score better")
            trimmed.append(candidate)
        records.append(record)
    return trimmed, records


# --- stage 4: robustness -----------------------------------------------------


def robustness_rerank(evaluator: Evaluator, shortlist: Sequence[Candidate],
                      offsets_db: Sequence[float] = ROBUSTNESS_OFFSETS_DB,
                      ) -> Tuple[List[Candidate], List[str]]:
    """Re-render the shortlist at other input levels and order by the worst score.

    A preset that matches at one input level and falls apart at another is not a
    match. This is not a hypothetical: the repository's own THD measurements show
    breakup depending strongly on input level, and every candidate above was scored
    at exactly one.

    Ordered by the *worst* level rather than the mean, and the ranking a caller
    reads is the one that survived this rather than the one that was handed in.

    Worst across levels, **mean across replicates**, and the difference between
    those two words is the whole of §12h. A preset that falls apart when the amp
    is hit harder is fragile, and that fragility belongs to the preset: the worst
    level is the honest summary of it. The variation between two renders of the
    *same* settings at the *same* level belongs to the backend instead, and taking
    the worst of those would rank presets by which one drew the unluckiest render.
    So each level is measured `SHORTLIST_REPLICATES` times on a backend that does
    not repeat itself, averaged, and the spread recorded beside it.
    """
    import numpy as np

    if not shortlist:
        return [], []

    caveats: List[str] = []
    unmeasured: List[float] = []
    thin: List[float] = []
    replicates = _shortlist_replicates(evaluator)
    # How much of the spread is the `level` term — i.e. the loudness change this stage
    # caused by turning the input up and down — rather than the tone change it exists to
    # detect. Measured per candidate as (change in the weighted level term) / (change in
    # the total), because on the synthetic chain it turned out to be 84% to 100% of it,
    # 97% on average.
    level_share: List[float] = []
    levels = [0.0] + [float(offset) for offset in offsets_db]
    for candidate in shortlist:
        candidate.replicates = replicates
        for offset in levels:
            # The search already scored this vector at the reference level, and that
            # render is an observation of exactly these settings — so it counts as
            # one, and only the balance is bought here.
            observations = [candidate.total] if offset == 0.0 else []
            scaled = None if offset == 0.0 else (
                np.asarray(evaluator.probe_di, dtype=np.float64)
                * (10.0 ** (offset / 20.0)))
            while len(observations) < replicates:
                scored = evaluator.evaluate(candidate.values, di=scaled,
                                            offset_db=offset)
                if not scored.objectives:
                    # A render that failed or came back silent at a shifted level is
                    # not a robustness measurement. Recording `inf` made the candidate
                    # sink to the bottom of the shortlist *as though it had been
                    # measured and found fragile*, which is the standing rule this
                    # repository breaks least often: silence is not evidence about a
                    # control.
                    break
                observations.append(scored.total)
                if offset != 0.0:
                    share = _level_share(evaluator, candidate, scored)
                    if share is not None:
                        level_share.append(share)
            if not observations:
                unmeasured.append(offset)
                continue
            if len(observations) < replicates:
                # Measured, just on thinner evidence than asked for. Saying this
                # level is unknown would be false, and saying nothing would present
                # one observation as though it were three.
                thin.append(offset)
            candidate.by_level[offset] = float(np.mean(observations))
            candidate.by_level_observations[offset] = len(observations)
            if len(observations) > 1:
                candidate.by_level_spread[offset] = float(
                    max(observations) - min(observations))
    if unmeasured:
        levels_text = ", ".join(f"{offset:+.0f} dB" for offset
                                in sorted(set(unmeasured)))
        caveats.append(
            f"one or more candidates could not be re-rendered at {levels_text} of "
            f"input level, so their robustness across playing levels is unknown "
            f"rather than poor — the shortlist below is ordered on the levels that "
            f"did measure"
        )
    if thin:
        levels_text = ", ".join(f"{offset:+.0f} dB" for offset in sorted(set(thin)))
        caveats.append(
            f"at {levels_text} of input level some candidate was scored on fewer "
            f"than the {replicates} observations this backend's variation calls "
            f"for, because a render failed; those levels are measured on thinner "
            f"evidence than the rest"
        )

    if replicates > 1:
        # The reference-level winner is now decided on the replicated mean, so the
        # order handed to the explanation below has to be that one. Left alone, the
        # "best at the reference level" the caveat names would be whichever candidate
        # CMA-ES happened to score best on a single render.
        shortlist = sorted(shortlist, key=lambda c: c.by_level.get(0.0, c.total))
    reranked, ordering_caveats = _rerank_and_explain(shortlist)
    caveats.extend(ordering_caveats)
    caveats.extend(_indistinguishable(reranked, replicates))
    # What the spread is made of, when it is mostly not tone. The docstring above says
    # this stage exists because "breakup depends strongly on input level" — a claim
    # about *timbre* — and measured on the synthetic chain the `level` term accounted
    # for 84% to 100% of the movement — 97% on average — while `timbre` shifted by 0.0001
    # to 0.003. So "0.280
    # at worst, and it holds up" was largely a statement about output loudness, and the
    # loudness was a consequence of the stage turning the input up. Named rather than
    # dropped from the score: a preset whose compression holds its output level steady
    # across playing levels genuinely is more robust, and that belongs in the number.
    if level_share and (sum(level_share) / len(level_share)) > 0.5:
        share = 100.0 * sum(level_share) / len(level_share)
        caveats.append(
            f"about {share:.0f}% of the change in score across ±6 dB is the output "
            f"getting louder or quieter rather than the tone changing — turning the "
            f"input up makes the render louder, and the level term counts that. The "
            f"±6 dB figures are a weaker statement about breakup than they look."
        )
    return reranked, caveats


def shortlist_replicates(metadata) -> int:
    """How many observations each shortlist score should average.

    One on a backend that is a function of its inputs, where a second render is a
    copy of the first and buys nothing. `SHORTLIST_REPLICATES` on one that is not,
    where a single render is a sample and ranking on samples is how a run comes to
    publish an ordering it cannot support.

    Takes metadata rather than an evaluator because the CLI has to reserve this
    cost before it builds one: `scripts/_cli.enumerated` gates a run on whether the
    budget can afford its fixed costs, and it was quoting the reproducible figure.
    """
    return 1 if metadata.reproducible else SHORTLIST_REPLICATES


def _shortlist_replicates(evaluator: Evaluator) -> int:
    return shortlist_replicates(evaluator.renderer.metadata())


# Expected range of n samples from a unit normal — the control-chart d2 constants.
# A peak-to-peak of three observations is not a standard deviation, and dividing by
# the right number is the difference between a threshold that means something and a
# number that looks like statistics.
_RANGE_TO_SIGMA = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704,
                   8: 2.847, 9: 2.970, 10: 3.078}

# How many standard errors apart two candidates have to be before the run stops
# saying it cannot tell them apart. Two, and the asymmetry is the reason: the caveat
# only ever advises listening to both, which costs a reader one audition, while
# staying silent lets a published order pass for a finding. Measured over 20k
# simulated pairs at R = 3, a one-sigma line went quiet on 21% of genuine ties and on
# 58% of pairs whose printed order was wrong one time in twenty; at two it warns on
# 96% of ties, and still goes quiet on 92% of three-sigma separations.
INDISTINGUISHABLE_ERRORS = 2.0


def _indistinguishable(reranked: Sequence[Candidate],
                       replicates: int) -> List[str]:
    """Say when the top two are inside the uncertainty of their own means.

    The ordering is still reported — something has to come first — but a reader
    deciding which preset to audition is entitled to know when the gap is smaller
    than the evidence can resolve.

    Compared like with like, which took two corrections. The gap is between two
    *means* of `replicates` renders, so the threshold is the standard error of those
    means and not the raw spread of single renders: averaging three observations is
    most of the point, and a rule that ignored the ``√n`` still called a three-sigma
    separation indistinguishable two times in five. And the spread used is the one at
    each candidate's *own worst level* — the score the ranking is made on — because
    pooling every level let a wobble at −6 dB, which decides nothing, declare two
    candidates 0.38 apart at their worst levels to be a coin toss.
    """
    if replicates < 2 or len(reranked) < 2:
        return []
    best, second = reranked[0], reranked[1]
    errors = []
    spreads = []
    unresolvable = []
    for candidate in (best, second):
        worst = candidate.worst_level
        if worst is None or not math.isfinite(worst):
            return []
        level = next((offset for offset, score in candidate.by_level.items()
                      if score == worst), None)
        spread = candidate.by_level_spread.get(level) if level is not None else None
        observations = candidate.by_level_observations.get(level, replicates)
        divisor = _RANGE_TO_SIGMA.get(observations)
        if spread is None or divisor is None:
            # The level this candidate is ranked on was measured once, or with more
            # observations than there is a constant for. Either way the resolution
            # cannot be estimated — and returning nothing here gave the *least*
            # measured case the *least* warning, which is backwards.
            unresolvable.append(level)
            continue
        spreads.append(float(spread))
        errors.append((float(spread) / divisor) / math.sqrt(observations))
    if unresolvable:
        levels_text = ", ".join(f"{offset:+.0f} dB" for offset in sorted(
            {offset for offset in unresolvable if offset is not None}))
        where = f" at {levels_text}" if levels_text else ""
        return [
            f"the level that decides the order between the first two candidates"
            f"{where} was scored once rather than repeatedly, so on this backend "
            f"there is no way to say whether they differ. Listen to both"
        ]
    resolution = INDISTINGUISHABLE_ERRORS * math.sqrt(
        sum(error ** 2 for error in errors))
    gap = float(second.worst_level) - float(best.worst_level)
    if gap > resolution:
        return []
    return [
        f"the first two candidates are {gap:.3f} apart at the levels they are "
        f"ranked on, inside the {resolution:.3f} those two scores can resolve "
        f"({INDISTINGUISHABLE_ERRORS:g} standard errors) — each is a mean of "
        f"{replicates} renders that themselves moved by up to {max(spreads):.3f}. "
        f"The order between these two is not evidence; listen to both"
    ]


def _level_share(evaluator: Evaluator, candidate: Candidate,
                 offset_scored: Candidate) -> Optional[float]:
    """The fraction of a candidate's score change at an offset that is the level term.

    `None` when there is nothing to take a fraction of — either dimension missing, or
    a total that did not move — rather than a 0.0 that would drag the mean down and
    read as "the level term is not involved".
    """
    from analysis.compare import load_profile

    weights = load_profile(evaluator.profile).get("weights", {})
    weight = float(weights.get("level", 0.0))
    if not weight:
        return None
    before = (candidate.objectives or {}).get("level")
    after = (offset_scored.objectives or {}).get("level")
    if before is None or after is None:
        return None
    total_change = abs(offset_scored.total - candidate.total)
    if total_change < 1e-9:
        return None
    return min(1.0, weight * abs(after - before) / total_change)


def _rerank_and_explain(shortlist: Sequence[Candidate],
                        ) -> Tuple[List[Candidate], List[str]]:
    """Order by the worst level, and say so when that changed the answer.

    Split from the rendering so it can be tested on constructed `by_level` values.
    The whole worth of the stage is in the first caveat: without it a caller reads
    the reordered list and never learns that the reference-level winner lost.
    """
    reranked = sorted(shortlist, key=lambda c: (c.worst_level if c.worst_level
                                                is not None else float("inf")))
    caveats: List[str] = []
    was, now = shortlist[0], reranked[0] if reranked else None
    # Both levels have to be known before the reorder can be described. A candidate
    # that was never re-rendered has `worst_level` of None, and formatting that with
    # `:.3f` raised a TypeError — on precisely the constructed input this function was
    # split out to make testable.
    if (now is not None and now is not was
            and was.worst_level is not None and now.worst_level is not None):
        caveats.append(
            f"the best match at the reference input level "
            f"({was.reference_score:.3f}) is not "
            f"the best across ±6 dB of it ({was.worst_level:.3f} at worst, against "
            f"{now.worst_level:.3f}), so the shortlist is ordered by the worse "
            f"case. A preset that only works at one input level is a preset that "
            f"will not survive being played."
        )
    spreads = [c.worst_level - min(c.by_level.values()) for c in reranked
               if c.by_level and math.isfinite(c.worst_level)]
    if spreads and max(spreads) > 0.25:
        caveats.append(
            f"the shortlist's scores move by up to {max(spreads):.2f} across ±6 dB "
            f"of input level, so how hard you hit the amp matters as much as these "
            f"settings do — check the match at your own playing level"
        )
    return reranked, caveats


# --- the passes: every other live control, one at a time ---------------------
#
# The screen and the optimiser search the strong knobs and nothing else. With
# `search(passes=True)` three passes follow, from the best point found so far:
#
# 1. every switch is flipped and every mic option tried, with whatever that wakes
#    tuned first; a second sweep only if the first kept something;
# 2. every knob the optimiser did not search gets a line search;
# 3. the optimiser runs again with a small step, over its own knobs and every knob
#    the first two moved.
#
# In 1 and 2 a change is kept only if the score falls on the whole excerpt and on
# each half of it (`judge_change`): one excerpt fits a wrong setting easily, and the
# halves come out of the same render. Pass 3 is the optimiser, on the whole excerpt.

# With no budget given, the search before the passes is the one this many renders buy
# without them, and the passes' own cost is added.
SEARCH_RENDERS = 300
# Both ends, the middle, and one step to the low point of the curve through them.
LINE_RENDERS = 4
REFINEMENT_SIGMA = INITIAL_SIGMA / 3
REFINEMENT_ROUNDS = 3

ECHO_SWITCH, ECHO_TIME, ECHO_MIX = "delay/delayActive", "delay/delayTime", "delay/delayMix"
# What acts when is the pack's to say (its `search_conditions`), never this module's.
ECHO_NOTE = "delay/delaySyncNote"
# Tried at its two ends only: the pack's note says it changed nothing on the plugin.
TREMOLO_NOTE = "tremolo/tremoloSyncNote"
# Options of a selector that are not the search's to choose.
NOT_OFFERED = {"Custom IR": "a file on the user's disk",
               "DAW": "it follows the host's tempo, which a render does not have"}

# Signal-chain order, by the start of a control's path. An amp's own modules carry
# its name, so they are placed by their ending.
CHAIN = ("parameters/inputGain", "parameters/gate", "pedalParameters/", "compressor/",
         "drive1/", "drive2/", "tremolo/", "ampParameters/", "Amp/", "eqParameters/",
         "EQ/", "cabParameters/section", "cabParameters/left", "cabParameters/right",
         "fxParameters/", "delay/", "reverb/", "parameters/doubler",
         "parameters/outputGain")

SEARCHED = "searched"
LINE_SEARCHED = "line-searched"
FLIPPED = "flipped"
OPTIONS_TRIED = "options tried"
TRIED_INSIDE = "tried inside another change"
SAME_SOUND = "tried, no change in the sound"
DROPPED = "kept by the passes, not in the final preset"
ECHO_NOT_FOUND = "switched on, echo time not found"
NOT_TRIED = "not tried"

# The judge of the read (`analysis/aligned.py`) folds both sides to mono, so what
# these do is lost on it, wholly or mostly. The search's own `spatial` term hears them.
MONO_JUDGE_MISSES = ("CabPan", "CabStereo", "delayPingPong", "delayWidth",
                     "doublerSpread")

PAIRS_NOT_TRIED = (
    "the switches, microphones and remaining knobs were tried one at a time, each at "
    "the best settings found by then. Pairs "
    "are not tried together: not both microphones at once, nor a microphone with its "
    "position")


def judge_change(evaluator: Evaluator, before: Candidate,
                 after: Candidate) -> Dict[str, Any]:
    """Whether `after` replaces `before`, and by how much the score moved.

    Kept only if the score falls on the whole excerpt and on each half of it. The two
    sides are compared on the terms both have: a term that drops out of one side
    re-weights the rest, which is not a change in the sound. A half on which only
    `after` cannot be measured refuses it (a gate that shuts for half the excerpt
    must not switch off its own check); a half on which the reference cannot be
    measured judges nothing.

    `mean_of_halves` and `kept_on_mean` are the looser rule, logged and not used.
    """
    record: Dict[str, Any] = {"whole": None, "half_a": None, "half_b": None,
                              "mean_of_halves": None, "kept_on_mean": False,
                              "kept": False, "result": "scored"}
    if not after.objectives:
        record["result"] = "silent" if after.silent else "failed"
        record["reason"] = ("this setting is silent" if after.silent else
                            f"it could not be scored: {after.error or 'no measurable term'}")
        return record
    if not _measured_loudness(evaluator, after):
        record["result"] = "too quiet"
        record["reason"] = "the render is too quiet to have a loudness"
        return record
    record["whole"] = after.total - before.total
    if not before.objectives:
        raise SearchError("a change can only be judged against a scored starting point")
    if _same_sound(before, after):
        # The terms that price the settings themselves may still have moved.
        record["result"], record["reason"] = "no change", SAME_SOUND
        return record
    now, then = after.passages or {}, before.passages or {}
    parts = (evaluator._halves or {}).get("parts") or {}
    on_shared_terms = _change_on_shared_terms(evaluator.profile, then.get("whole"),
                                              now.get("whole"))
    lower = [record["whole"] < -NO_CHANGE,
             on_shared_terms is None or on_shared_terms < -NO_CHANGE]
    unmeasured = []
    changes = []
    for name in ("a", "b"):
        if name not in parts or parts[name][1] is None:
            continue
        if now.get(name) is None:
            unmeasured.append(name)
            continue
        change = _change_on_shared_terms(evaluator.profile, then.get(name), now[name])
        if change is None:
            continue                 # only the setting before it could not be measured
        record[f"half_{name}"] = change
        changes.append(change)
    if changes and not unmeasured:
        record["mean_of_halves"] = sum(changes) / len(changes)
        record["kept_on_mean"] = all(lower) and record["mean_of_halves"] < -NO_CHANGE
    record["kept"] = (all(lower) and not unmeasured
                      and all(change < -NO_CHANGE for change in changes))
    if record["kept"]:
        record["reason"] = "closer on the whole excerpt and on each half that could be measured"
    elif then.get("whole") is not None and all(
            then.get(name) == now.get(name) for name in ("a", "b")) and all(
            then["whole"].get(name) == now["whole"].get(name)
            for name in now["whole"] if name not in ("prior_deviation", "complexity")):
        record["reason"] = "it made no measurable difference"
    elif not lower[0]:
        record["reason"] = "not closer on the whole excerpt"
    elif not lower[1]:
        record["reason"] = "closer only because a term of the score dropped out"
    elif unmeasured:
        record["reason"] = "one half of the excerpt could not be measured with it"
    else:
        record["reason"] = "closer on the whole excerpt but not on each half"
    return record


# Below this a change in the score is arithmetic, not sound.
NO_CHANGE = 1e-9


def _same_sound(before: Candidate, after: Candidate) -> bool:
    """Whether two renders are the same samples."""
    sound = (after.passages or {}).get("sound")
    return sound is not None and sound == (before.passages or {}).get("sound")


def _measured_loudness(evaluator: Evaluator, candidate: Candidate) -> bool:
    """False for a scored render too quiet to have a loudness when the reference has
    one: its `level` term dropped out, which is the one term that would refuse it."""
    target = (getattr(evaluator.target, "source", {}) or {}).get("lufs_i")
    return bool(candidate.objectives) and (target is None or candidate.lufs is not None)


def _score_terms(vector) -> Dict[str, Dict[str, float]]:
    """A comparison's terms by dimension, for `_change_on_shared_terms`."""
    terms = {name: {key: float(value) for key, value in found.items()}
             for name, found in vector.detail.items() if found}
    for name, value in vector.values.items():
        if value is not None and name not in vector.detail:
            terms[name] = {name: float(value)}
    return terms


def _change_on_shared_terms(profile: str, before: Optional[Mapping],
                            after: Optional[Mapping]) -> Optional[float]:
    """after - before, scored the way `analysis.compare.scalar` does, on the terms
    both sides have. None when they share none the profile weights."""
    from analysis.compare import load_profile

    if before is None or after is None:
        return None
    total = used = 0.0
    for name, weight in load_profile(profile)["weights"].items():
        then, now = dict(before.get(name) or {}), dict(after.get(name) or {})
        if "delay_present" in then or "delay_present" in now:
            # Not a missing measurement: the term says that one side has an echo and
            # the other has none, and is left out when they agree.
            then.setdefault("delay_present", 0.0)
            now.setdefault("delay_present", 0.0)
        shared = sorted(set(then) & set(now))
        if float(weight) <= 0 or not shared:
            continue
        total += float(weight) * sum(now[k] - then[k] for k in shared) / len(shared)
        used += float(weight)
    return total / used if used else None


def echo_times_ms(reference, candidate, sample_rate: int, low_ms: float = 16.0,
                  high_ms: float = 1500.0, count: int = 2) -> List[float]:
    """Where the reference has an echo the candidate lacks, from the waveforms alone.

    Both are the same performance, so dividing one spectrum by the other leaves the
    impulse response between them: the tone difference sits at the start, and an echo
    is a peak standing clear of what is around it, as a reverb's tail or a resonance
    does not. An echo time has no slope to search by ends and a middle, so this reads
    it without a render. The clearest peak first; the second matters when the
    candidate has an echo of its own, which leaves a peak at that time too. It always
    names times, echo or not: whether to believe one is `judge_change`'s business.
    """
    import numpy as np

    def mono(audio):
        audio = np.asarray(audio, dtype=np.float64)
        return audio.mean(axis=1) if audio.ndim > 1 else audio

    a, b = mono(reference), mono(candidate)
    frames = min(len(a), len(b))
    first, last = int(low_ms * sample_rate / 1000), int(high_ms * sample_rate / 1000)
    last = min(last, frames - 1)
    if last <= first or not np.any(a[:frames]) or not np.any(b[:frames]):
        return []
    size = 1 << math.ceil(math.log2(2 * frames))
    A, B = np.fft.rfft(a[:frames], size), np.fft.rfft(b[:frames], size)
    frequency = np.fft.rfftfreq(size, 1.0 / sample_rate)
    band = (frequency > 150.0) & (frequency < 5000.0)      # where a guitar has energy
    power = np.abs(B) ** 2
    floor = 1e-3 * float(power[band].mean())
    if floor <= 0.0:
        return []
    response = np.abs(np.fft.irfft(
        np.where(band, A * np.conj(B) / (power + floor), 0.0), size))
    response = np.roll(response, -int(np.argmax(response)))      # from the direct sound

    def smooth(values, half):
        padded = np.concatenate(([0.0], np.cumsum(np.concatenate(
            (np.zeros(half), values, np.zeros(half))))))
        width = 2 * half + 1
        return (padded[width:] - padded[:-width]) / width

    level = np.sqrt(smooth(response[:last + sample_rate // 20] ** 2, sample_rate // 1000))
    clear = level / (smooth(level, 3 * sample_rate // 100) + 1e-30)
    clear = clear[:last + 1].copy()
    clear[:first] = 0.0
    near, apart = 3 * sample_rate // 1000, 8 * sample_rate // 1000
    found: List[float] = []
    while len(found) < count and clear.any():
        peak = int(np.argmax(clear))
        start = max(first, peak - near)
        exact = start + int(np.argmax(response[start:peak + near]))
        found.append(1000.0 * exact / sample_rate)
        clear[max(0, peak - apart):peak + apart] = 0.0
    return found


class _Passes:
    """The three passes over one `Evaluator`, and what became of every control."""

    def __init__(self, evaluator: Evaluator, searched: Sequence[str],
                 silences: Mapping[str, float], half_targets=None) -> None:
        from packs.loader import load_pack

        self.evaluator = evaluator
        self.space = evaluator.space
        self.searched = list(searched)
        self.silences = dict(silences)
        self.unmodelled = unmodelled_sections(load_pack(self.space.pack_id))
        self.half_targets = half_targets
        self.measured_halves: List[str] = []
        self.best: Optional[Candidate] = None
        self.limit = 0
        self.kept: List[Candidate] = []
        self.moved: List[str] = []
        self.decisions: List[Dict[str, Any]] = []
        self.rows: Dict[str, Dict[str, Any]] = {}
        self.noted: Dict[str, List[Dict[str, Any]]] = {}    # every row a control had
        self.refined: List[Candidate] = []
        self.skipped: List[str] = []

    # --- what is live, and what may be tried ---------------------------------

    def _is(self, values: Mapping, path: str, wanted) -> bool:
        """Whether a switch or selector holds `wanted`. True where the space or the
        values do not have it: then there is nothing that says otherwise."""
        try:
            dimension = _dimension(self.space, path)
        except ValueError:
            return True
        value = _get(values, dimension)
        return value is None or self._stored(dimension, value) == self._stored(
            dimension, wanted)

    def _stored(self, dimension: Dimension, value):
        from match.space import _member_index, _truthy

        if dimension.switch:
            return _truthy(value)
        members = sorted(dimension.members or {}, key=int)
        return int(members[_member_index(dimension, members, value)])

    def live(self, values: Mapping) -> Dict[str, Dimension]:
        supported = self.evaluator._supported
        return {d.path: d for d in self.space.active(values)
                if (supported is None or d.path in supported)
                and _get(values, d) is not None}

    def moves(self, values: Mapping, dimension: Dimension) -> Tuple[List[Any], str]:
        """The other settings of a switch or selector to try, or why there are none."""
        path = dimension.path
        if path == "selectedAmp":
            return [], ("research chooses the amp: another one is another search, with "
                        "its own tone stack and EQ")
        if path == ECHO_NOTE:
            return [], ("a note value only divides a tempo: the time in ms is tuned "
                        "instead, or on Tap the tempo knob")
        now = self._stored(dimension, _get(values, dimension))
        if dimension.switch:
            return [not now], ""
        stored = sorted(dimension.members or {}, key=int)
        if path == TREMOLO_NOTE:
            stored = [stored[0], stored[-1]]       # the shortest and the longest
        return [int(member) for member in stored
                if int(member) != now
                and dimension.members[member] not in NOT_OFFERED], ""

    def _with(self, values: Mapping, dimension: Dimension, value) -> Dict[Any, Any]:
        """`values` with one control set, whatever spelling it was under."""
        from match.space import _spellings

        key = (dimension.module, dimension.key)
        changed = {k: v for k, v in values.items() if k not in _spellings(key)}
        changed[key] = value
        return changed

    def _changed(self, values: Mapping, dimension: Dimension, value,
                 echo: Sequence[float]) -> Tuple[Dict[Any, Any], List[Dimension]]:
        """The vector after one change, and the controls it wakes, chain order.

        A delay it wakes runs on Free, the one mode its time acts in: a time measured
        from the recording does nothing in a preset synced to a tempo. It starts at the
        echo time the waveforms show, if they show one.
        """
        before = self.live(values)
        after = self._with(values, dimension, value)
        waking = set(self.live(after)) - set(before)
        if waking & {ECHO_TIME, ECHO_MIX}:
            if echo:
                after = self._at_echo(after, echo[0])
            after = self._own_time(after)
        woken = [d for path, d in self.live(after).items()
                 if path not in before and path != dimension.path]
        return after, sorted(woken, key=_chain_order)

    def _own_time(self, values: Mapping) -> Dict[Any, Any]:
        """`values` with the delay's selector on a member its time acts on, if the pack
        ties the time to one and it is on another."""
        condition = _dimension(self.space, ECHO_TIME).selector_condition
        if condition is None:
            return dict(values)
        selector = self.space.by_path(*condition.selector)
        now, wanted = _get(values, selector), _members_named(selector, condition)
        if now is None or self._stored(selector, now) in wanted:
            return dict(values)
        return self._with(values, selector, wanted[0])

    def _at_echo(self, values: Mapping, echo_ms: float) -> Dict[Any, Any]:
        knob = _dimension(self.space, ECHO_TIME)
        return self._with(values, knob, knob.quantise(knob.clamp(echo_ms)))

    # --- what it costs -------------------------------------------------------

    def _change_cost(self, values: Mapping, dimension: Dimension) -> int:
        """The most renders trying this control can take."""
        cost = 0
        for value in self.moves(values, dimension)[0]:
            # With and without an echo time: which one it is, only the renders tell.
            after, woken = self._changed(values, dimension, value, ())
            cost += 1 + sum(LINE_RENDERS if d.continuous
                            else len(self.moves(after, d)[0]) for d in woken)
            # Two times, each with its own mix: one render more than two line searches.
            cost += {ECHO_TIME, ECHO_MIX} <= {d.path for d in woken}
        return cost

    def _choices(self, values: Mapping) -> List[Dimension]:
        return sorted((d for d in self.live(values).values() if not d.continuous),
                      key=_chain_order)

    def _sweep_cost(self, values: Mapping) -> int:
        return sum(self._change_cost(values, d) for d in self._choices(values))

    def _weak(self, values: Mapping) -> List[Dimension]:
        """The live knobs nothing has searched yet."""
        done = set(self.searched) | set(self.moved)
        return sorted((d for path, d in self.live(values).items()
                       if d.continuous and path not in done), key=_chain_order)

    def _line_cost(self, dimension: Dimension) -> int:
        return LINE_RENDERS - (dimension.path in self.silences)

    def costs(self, values: Mapping) -> Dict[str, int]:
        """The most each pass can take from these settings, reserved like the screen."""
        sweep = self._sweep_cost(values)
        knobs = sum(d.continuous for d in self.live(values).values())
        return {
            "start point": 1,
            "switches and options": sweep,
            "second sweep": sweep,
            "weak knobs": sum(self._line_cost(d) for d in self._weak(values)),
            "refinement": REFINEMENT_ROUNDS * generation_size(knobs),
        }

    @property
    def left(self) -> int:
        return self.limit - self.evaluator.spent

    # --- the moves -----------------------------------------------------------

    def _score(self, values: Mapping) -> Candidate:
        return self.evaluator.evaluate(values, halves=True)

    def _closer(self, before: Candidate, after: Candidate) -> bool:
        """The whole excerpt only: how what a change wakes is tuned before the
        change as a whole is judged."""
        if not _measured_loudness(self.evaluator, after):
            return False
        return (not _measured_loudness(self.evaluator, before)
                or after.total < before.total - NO_CHANGE)

    def _line(self, base: Candidate, dimension: Dimension) -> List[Tuple[float, Candidate]]:
        """Both ends, the middle, and the low point of the curve through the best
        three. At most `LINE_RENDERS`; a value already known is not rendered again."""
        from match.space import _from_unit, _to_unit

        start = float(_get(base.values, dimension))
        known = {start: base}
        tried: List[Tuple[float, Candidate]] = []

        def add(unit: float) -> None:
            value = dimension.quantise(_from_unit(dimension, unit))
            if value in known or value == self.silences.get(dimension.path):
                return
            known[value] = self._score(self._with(base.values, dimension, value))
            tried.append((value, known[value]))

        for unit in (0.0, 0.5, 1.0):
            add(unit)
        points = sorted((_to_unit(dimension, value), candidate.total)
                        for value, candidate in known.items()
                        if _measured_loudness(self.evaluator, candidate))
        if len(points) >= 3:
            low = min(range(len(points)), key=lambda i: points[i][1])
            low = min(max(low, 1), len(points) - 2)
            add(_lowest_point(points[low - 1:low + 2]))
        return tried

    def _try_change(self, dimension: Dimension,
                    value) -> Tuple[Candidate, Dict[str, List[Any]], bool]:
        """One switch or option, with what it wakes tuned first: every knob by a line
        search, every switch and selector by its own moves, once, no deeper.

        The closest of them, what was tried on what it woke, and whether any of it
        changed a sample."""
        base = self.best
        echo = (base.passages or {}).get("echo_ms") or []
        values, woken = self._changed(base.values, dimension, value, echo)
        current = self._score(values)
        heard = not _same_sound(base, current)
        tried: Dict[str, List[Any]] = {}

        def tune(current: Candidate, knob: Dimension) -> Candidate:
            nonlocal heard
            tried.setdefault(knob.path, [_get(values, knob)])
            for setting, candidate in self._line(current, knob):
                tried[knob.path].append(setting)
                heard = heard or not _same_sound(base, candidate)
                if self._closer(current, candidate):
                    current = candidate
            return current

        if echo and any(d.path == ECHO_TIME for d in woken):
            # Read, not searched: its ends and middle fit the excerpt better than the
            # right time as often as not, and then the halves refuse the delay.
            time_knob = _dimension(self.space, ECHO_TIME)
            mix = [d for d in woken if d.path == ECHO_MIX]
            woken = [d for d in woken if d.path not in (ECHO_TIME, ECHO_MIX)]
            tried[ECHO_TIME] = [_get(values, time_knob)]
            for knob in mix:
                current = tune(current, knob)
            # The time the preset holds may be one measured from the recording. And a
            # delay that was already on leaves a peak at its own time as well. Each
            # gets its own mix: at a wrong mix the right time can score worse.
            others = [_get(base.values, time_knob)]
            if self._is(base.values, ECHO_SWITCH, True):
                others += echo[1:]
            for other in others:
                at_other = self._at_echo(values, other)
                if _get(at_other, time_knob) in tried[ECHO_TIME]:
                    continue
                candidate = self._score(at_other)
                heard = heard or not _same_sound(base, candidate)
                tried[ECHO_TIME].append(_get(at_other, time_knob))
                for knob in mix:
                    candidate = tune(candidate, knob)
                if self._closer(current, candidate):
                    current = candidate
        for knob in (d for d in woken if d.continuous):
            current = tune(current, knob)
        for choice in (d for d in woken if not d.continuous):
            settings = self.moves(current.values, choice)[0]
            if not settings and _get(values, choice) == _get(base.values, choice):
                continue                     # woken, and there is nothing to try on it
            tried[choice.path] = [_get(values, choice)]
            for setting in settings:
                tried[choice.path].append(setting)
                candidate = self._score(self._with(current.values, choice, setting))
                heard = heard or not _same_sound(base, candidate)
                if self._closer(current, candidate):
                    current = candidate
        return current, tried, heard

    def _decide(self, stage: str, dimension: Dimension,
                candidates: List[Tuple[Any, Candidate]]) -> Dict[str, Any]:
        """Keep the closest candidate the rule allows, and log one decision."""
        base = self.best
        ranked = sorted(candidates, key=lambda item: item[1].total)   # stable
        judged = [(setting, candidate, judge_change(self.evaluator, base, candidate))
                  for setting, candidate in ranked]
        chosen = next((item for item in judged if item[2]["kept"]), None) or next(
            (item for item in judged if item[2]["result"] != "no change"), judged[0])
        setting, candidate, record = chosen
        decision = {
            "pass": stage, "control": dimension.path,
            "from": _get(base.values, dimension), "to": setting,
            "also": {path: _get(candidate.values, d) for path, d in
                     sorted(self._differences(base.values, candidate.values).items())
                     if path != dimension.path},
            **record,
            "refused_by_the_halves": sum(
                item[2]["whole"] is not None and item[2]["whole"] < -NO_CHANGE
                and item[2]["result"] == "scored" and not item[2]["kept"]
                for item in judged),
            "tried": [{"value": value, "score": _finite(c.total),
                       "result": r["result"]} for value, c, r in judged],
        }
        self.decisions.append(decision)
        if record["kept"]:
            self.best = candidate
            self.kept.append(candidate)
        return decision

    def _differences(self, before: Mapping, after: Mapping) -> Dict[str, Dimension]:
        return {d.path: d for d in self.space.dimensions
                if _get(before, d) != _get(after, d)}

    # --- the three passes ----------------------------------------------------

    def start(self, best: Candidate, limit: int) -> None:
        """Measure the start on both halves. `limit`: the `spent` to stop at."""
        self.measured_halves = self.evaluator.split_halves(self.half_targets)
        self.limit = limit
        self.best = self._score(best.values)

    def switches(self) -> None:
        """Pass 1. The second sweep takes only what the knobs still to come leave."""
        if self._sweep("switches and options"):
            self._sweep("switches and options, second sweep")

    def _sweep(self, stage: str) -> bool:
        kept = False
        for path in [d.path for d in self._choices(self.best.values)]:
            dimension = self.live(self.best.values).get(path)
            if dimension is None:
                continue                      # a change kept in this sweep shut it off
            settings, _ = self.moves(self.best.values, dimension)
            if not settings:
                continue
            weak = sum(self._line_cost(d) for d in self._weak(self.best.values))
            if self._change_cost(self.best.values, dimension) > self.left - weak:
                self.skipped.append(f"{path} ({stage})")
                continue
            base, tried, results, heard = self.best, {}, [], False
            for setting in settings:
                candidate, inside, changed = self._try_change(dimension, setting)
                heard = heard or changed
                results.append((setting, candidate))
                for inner, values in inside.items():
                    tried.setdefault(inner, []).extend(values)
            decision = self._decide(stage, dimension, results)
            if decision["result"] == "no change" and heard:
                decision["reason"] = ("nothing it switches on came closer than leaving "
                                      "the sound as it was")
            self._note(path, FLIPPED if dimension.switch else OPTIONS_TRIED,
                       decision, base)
            if (path == ECHO_SWITCH and decision["to"] is True and ECHO_MIX in tried
                    and not _get(results[0][1].values, _dimension(self.space, ECHO_MIX))):
                self.rows[path]["status"] = ECHO_NOT_FOUND
                self.rows[path]["reason"] = (
                    "with the delay on, the closest mix was 0: the echo time was not "
                    "found, so the delay was tried in name only")
            for inner, values in tried.items():
                self._note(inner, TRIED_INSIDE, decision, base, inside=path,
                           tried=values)
            if decision["kept"]:
                kept = True
                self.moved.extend(
                    p for p in (*tried, *decision["also"])
                    if p not in self.moved and _dimension(self.space, p).continuous)
        return kept

    def weak_knobs(self) -> None:
        """Pass 2."""
        for dimension in self._weak(self.best.values):
            if self._line_cost(dimension) > self.left:
                self.skipped.append(f"{dimension.path} (weak knobs)")
                continue
            base = self.best
            results = self._line(base, dimension)
            if not results:
                continue
            decision = self._decide("weak knobs", dimension, results)
            self._note(dimension.path, LINE_SEARCHED, decision, base)
            if decision["kept"]:
                self.moved.append(dimension.path)

    def refine(self, rng) -> Tuple[List[Candidate], List[str]]:
        """Pass 3: everything that is left, over the strong knobs and the moved ones."""
        live = self.live(self.best.values)
        knobs = [path for path in dict.fromkeys(self.searched + self.moved)
                 if path in live]
        if not knobs:
            return [], []
        found, caveats = refine(self.evaluator, self.best.values, knobs, self.left,
                                sigma=REFINEMENT_SIGMA, rng=rng)
        self.refined = found
        closest = min((c for c in found if _measured_loudness(self.evaluator, c)),
                      key=lambda c: c.total, default=None)
        if closest is not None and closest.total < self.best.total:
            self.best = closest
        return found, caveats

    # --- the record ----------------------------------------------------------

    def _note(self, path: str, status: str, decision: Mapping, base: Candidate,
              inside: Optional[str] = None, tried: Optional[List[Any]] = None) -> None:
        """A control's row. A try of its own replaces one inside another change, and
        a later sweep replaces an earlier one unless the earlier one was kept."""
        row = self.rows.get(path)
        if row is not None and inside is not None and row["status"] != TRIED_INSIDE:
            return
        if (row is not None and row["kept"] and not decision["kept"]
                and (inside is not None or row["status"] != TRIED_INSIDE)):
            return
        dimension = _dimension(self.space, path)
        change = {name: decision[name] for name in
                  ("whole", "half_a", "half_b", "mean_of_halves")}
        same = inside is None and decision["reason"] == SAME_SOUND
        silent = [item["value"] for item in decision["tried"]
                  if item["result"] == "silent"] if inside is None else []
        self.rows[path] = {
            "status": SAME_SOUND if same else status,
            "reason": (decision["reason"] if inside is None else
                       f"tuned while {inside} was tried at {decision['to']}: "
                       + ("kept" if decision["kept"] else "that change was not kept")),
            "tried": (tried if tried is not None
                      else [item["value"] for item in decision["tried"]]),
            "from": _get(base.values, dimension),
            # A knob a change woke has no score of its own: the change's is the change's.
            **({"change": change} if inside is None else
               {"change": None, "inside": inside, "inside_to": decision["to"],
                "inside_change": change}),
            "kept": None if same else bool(decision["kept"]),
            "kept_changes": len(self.kept),
            **({"silent_at": silent} if silent else {}),
        }
        self.noted.setdefault(path, []).append(self.rows[path])

    def _held_by(self, final: Mapping, output_control: Optional[str]) -> int:
        """How many of the kept changes, in order, the final settings were built on. The
        re-rank may choose a candidate from before some of them, or all."""
        def same(candidate: Candidate) -> bool:
            return all(_get(candidate.values, d) == _get(final, d)
                       for d in self.space.dimensions if d.path != output_control)

        if any(same(candidate) for candidate in self.refined):
            return len(self.kept)
        return next((count for count in range(len(self.kept), 0, -1)
                     if same(self.kept[count - 1])), 0)

    def _row(self, path: str, final: Mapping, held: int) -> Dict[str, Any]:
        """The control's row as it is true of the final settings: `kept` is about them,
        and `kept_by_the_passes` says of a change that it was kept and then dropped."""
        def there(row: Mapping) -> bool:
            if row["kept_changes"] > held:
                return False
            if "inside" not in row:
                return _get(final, _dimension(self.space, path)) != row["from"]
            parent = _dimension(self.space, row["inside"])
            return (self._stored(parent, _get(final, parent))
                    == self._stored(parent, row["inside_to"]))

        row = dict(self.rows[path])
        if row["kept"] and not there(row):
            earlier = [r for r in self.noted[path] if r["kept"] and there(r)]
            if earlier:
                row = dict(earlier[-1])
            else:
                why = ("the re-rank at three input levels chose a candidate without it"
                       if row["kept_changes"] > held else "a later step moved it back")
                row.update(kept=False, kept_by_the_passes=True, reason=(
                    (f"tuned while {row['inside']} was tried at {row['inside_to']}: "
                     if "inside" in row else "") + f"{DROPPED}; {why}"))
        del row["kept_changes"]
        return row

    def coverage(self, final: Mapping, screened: Mapping[str, float],
                 output_control: Optional[str]) -> Dict[str, Dict[str, Any]]:
        """One row per control of the pack, whatever became of it."""
        rows: Dict[str, Dict[str, Any]] = {}
        held = self._held_by(final, output_control)
        for dimension in self.space.dimensions:
            path = dimension.path
            if path in self.searched:
                row = {"status": SEARCHED, "tried": [], "kept": None, "change": None,
                       "reason": "the optimiser searched it"}
            elif path in self.rows:
                row = self._row(path, final, held)
            else:
                row = {"status": NOT_TRIED, "tried": [], "kept": False, "change": None,
                       "reason": self._why_not(final, dimension)}
            if path in screened and not _isnan(screened[path]):
                row["screen_movement"] = screened[path]
            if path in self.silences:
                row["silent_at"] = sorted({self.silences[path], *row.get("silent_at", ())})
            if path == output_control:
                row["note"] = ("its last value is the one that brings the preset to the "
                               "reference's loudness")
            elif path in self.unmodelled:
                row["note"] = ("which controls it covers is not known to the search, so "
                               "what it switches on was not tuned with it")
            left_out = [f"{name} is not tried: {NOT_OFFERED[name]}"
                        for name in (dimension.members or {}).values() if name in NOT_OFFERED]
            if path == TREMOLO_NOTE:
                left_out.append("only its shortest and longest values are tried")
            if left_out and row["status"] != NOT_TRIED:
                row["note"] = "; ".join(left_out)
            # What the preset will hold: a control the plugin sets itself is written so.
            row["final"] = (dimension.set_by.value if _held(dimension, final)
                            else _get(final, dimension))
            if dimension.members and row["final"] is not None:
                row["final_name"] = dimension.members[
                    str(self._stored(dimension, row["final"]))]
            row["mono_judge_hears"] = not path.endswith(MONO_JUDGE_MISSES)
            rows[path] = row
        for path, why in self.space.excluded.items():
            path = path.lstrip("/")
            rows[path] = {"status": NOT_TRIED, "tried": [], "kept": False, "change": None,
                          "reason": _why_excluded(path, why), "final": None,
                          "mono_judge_hears": True}
        return rows

    def _section_off(self, dimension: Dimension, values: Mapping) -> Optional[str]:
        """The section switch up this control's chain that is off, if one is."""
        gate, seen = dimension.gate, set()
        while gate is not None and gate not in seen:
            seen.add(gate)
            switch = self.space.by_path(*gate)
            if gate[1] == "sectionActive" and _get(values, switch) is not None \
                    and not self._stored(switch, _get(values, switch)):
                return switch.path
            gate = self.space.gate_parents.get(gate)
        return None

    def _why_not(self, values: Mapping, dimension: Dimension) -> str:
        path = dimension.path
        supported = self.evaluator._supported
        if (dimension.gate_amp is not None
                and dimension.gate_amp != self.space.amp_prefix(values)):
            return f"it belongs to an amp that is not selected ({dimension.gate_amp})"
        if supported is not None and path not in supported:
            return "this renderer does not model it"
        if _get(values, dimension) is None:
            return "the starting preset does not set it"
        if path in ("selectedAmp", ECHO_NOTE):
            return self.moves(values, dimension)[1]
        if dimension.follower:
            return "not a control of its own: the plugin's one switch follows the other side"
        if _held(dimension, values):
            return dimension.set_by.why
        off = self.space._gated_off(dimension, values)
        if off is not None:
            section = self._section_off(dimension, values)
            if section is not None:
                return (f"{section} is off, and it is more than one switch away from the "
                        f"starting preset: to have it tried, turn {section} on in the "
                        f"starting preset and run again")
            return (f"{off} is off, and it is more than one switch away from the "
                    f"starting preset: what a switch wakes is tuned, what that wakes "
                    f"in turn is not")
        condition = dimension.selector_condition
        if path not in {d.path for d in self.space.active(values)} and condition:
            selector = self.space.by_path(*condition.selector)
            wanted = " or ".join(selector.members[str(member)]
                                 for member in _members_named(selector, condition))
            return f"it acts only with {selector.path} on {wanted}"
        if any(item.startswith(f"{path} (") for item in self.skipped):
            return "the budget ran out before it"
        return "a change kept later switched it on, after its pass had ended"


def _members_named(selector: Dimension, condition) -> List[int]:
    """A condition's members as stored. It lists each by its name too."""
    return sorted(int(m) for m in condition.members if m in (selector.members or {}))


def _chain_order(dimension: Dimension) -> int:
    path = dimension.path
    for index, start in enumerate(CHAIN):
        if (start in path if start in ("Amp/", "EQ/") else path.startswith(start)):
            return index
    return len(CHAIN)


def _lowest_point(points: Sequence[Tuple[float, float]]) -> float:
    """Where the parabola through three (position, score) points is lowest, kept
    between the outer two; halfway to the better neighbour if it has no low point."""
    (x0, y0), (x1, y1), (x2, y2) = points
    left, right = (y1 - y0) / (x1 - x0), (y2 - y1) / (x2 - x1)
    curvature = (right - left) / (x2 - x0)
    if curvature <= 1e-12:
        return (x0 + x1) / 2.0 if y0 <= y2 else (x1 + x2) / 2.0
    return min(max((x0 + x1) / 2.0 - left / (2.0 * curvature), x0), x2)


def _finite(value: float) -> Optional[float]:
    return float(value) if math.isfinite(value) else None


def _why_excluded(path: str, why: str) -> str:
    """The space's own reason, said about the sound where there is more to say."""
    if path.endswith("IRFilePath"):
        return "a file on the user's disk"
    if path == "parameters/transpose":
        return "it changes the notes, not the tone"
    if path in ("name", "version"):
        return "not a sound setting"
    return why


# --- the whole pass ----------------------------------------------------------


def passes_budget(renderer, space: Space, seed: Mapping, shortlist: int = 3,
                  fallbacks: int = 1, trim: bool = False,
                  search_renders: int = SEARCH_RENDERS) -> Dict[str, Any]:
    """What `search(passes=True)` takes from these settings, before anything renders.

    `parts` is the most each pass can take. How many knobs are left for the second
    one is known only once the screen has rendered, so the totals are a range:
    `automatic_least` to `automatic_most` for `budget=None` (the search of
    `search_renders` without the passes, plus the passes), and `explicit_least` to
    `explicit_most` for the smallest budget that can be given: under the first none
    is enough, and the second always is.
    """
    evaluator = Evaluator.__new__(Evaluator)
    evaluator.space, evaluator._supported = space, supported_keys(renderer)
    plan = _Passes(evaluator, [], {})
    parts = plan.costs(seed)
    knobs = len(_screenable(evaluator, seed))
    # The screen drops at least the weakest quarter of whatever it can measure.
    fewest = (LINE_RENDERS - 1) * int(knobs * SENSITIVITY_QUANTILE)
    most = sum(parts.values())
    least = most - parts["weak knobs"] + min(fewest, parts["weak knobs"])
    fixed = 2 * knobs + 1 + 1 + int(fallbacks) + shortlist * 2 + (shortlist if trim else 0)
    return {
        "search": search_renders, "parts": parts,
        "automatic_least": search_renders + least,
        "automatic_most": max(search_renders, fixed + generation_size(knobs)) + most,
        "explicit_least": fixed + least + generation_size(1),
        "explicit_most": fixed + most + generation_size(knobs),
    }


def search(renderer, target, probe_di, space: Space, seed: Mapping,
           budget: Optional[int] = SEARCH_RENDERS, profile: str = "unpaired-v1",
           fallbacks: Optional[Sequence[Mapping]] = None,
           shortlist: int = 3, store: Optional[Store] = None,
           run_id: Optional[str] = None,
           switches: Optional[Sequence[str]] = None,
           selectors: Optional[Sequence[str]] = None,
           rng=None, reference_audio=None,
           output_control: Optional[str] = None,
           passes: bool = False,
           half_targets: Optional[Sequence[Any]] = None,
           on_budget: Optional[Callable[[Dict[str, Any]], None]] = None) -> SearchResult:
    """Screen, enumerate, refine, re-rank — the four stages in order.

    With `passes`, every live switch, mic option and remaining knob is then tried from
    the best point, before the trim and the re-rank (see "the passes" above). They need
    a backend that repeats itself and no `switches` or `selectors`; otherwise the search
    is the one without them, and a caveat says so. `half_targets` are the reference's
    fingerprints on the two halves of the excerpt, measured from `reference_audio` when
    not given. `budget=None` is for a run with passes: the search is then exactly the
    one 300 renders buy without them, plus what the passes cost. A budget given is a
    total, and is refused with the number needed when it cannot cover them.

    `on_budget` is called once, after the screen, when the total is known and will be
    spent: `budget`, `parts`, `spent`, and the screen's `renders` (not from the cache)
    and `seconds`, which are this run's own pace. The screen scores a render once; the
    passes score up to `with_halves` of theirs on each half too, which takes
    `half_seconds` more, measured on one of the screen's renders.

    With `output_control` — the signal path's output gain — the shortlist's output
    level is trimmed to the reference's loudness before the re-rank (`level_trim`),
    one render per shortlisted candidate, reserved like the other fixed costs.

    `seed` is the recipe stack plus whatever `invert()` calculated, and it is both
    the starting point and the prior: `prior_deviation` measures distance from it,
    so a candidate that scores the same by moving less wins.

    `fallbacks` are vectors that must be considered even though the search would not
    reach them — in practice the *template as it arrived*, before the inversion
    touched it. Without it a near-perfect template could only get worse: matching the
    bundled PR12 preset against a render of itself scored 0.069 for the template,
    0.593 after the inversion, and 0.408 after the search recovered what it could,
    and the answer handed back was 0.408. The thing you started with has to be on the
    shortlist, or "improvement" is measured from whatever the previous stage did to
    it rather than from where you began.

    The budget is spent in a fixed order, every stage reports what it took, and the
    fixed costs are reserved before the optimiser is offered anything:

    - the screen: **2N + 1** renders for N candidate parameters on a reproducible
      backend, or **2N + 5** when a non-reproducible backend needs five uncached
      observations of the baseline's scalar-objective variation
    - the topology loop: **one render per variant**, for the variant's own seed. This
      was not reserved, so a run overspent by exactly the variant count — one render
      with no switches enumerated, thirty-two with five
    - the re-rank: 2 per shortlisted candidate on a reproducible backend, and
      **3 observations of each of the three levels** on one that is not — 8 per
      candidate, because the search's own reference-level render counts as the
      first of the three there

    Whatever is left goes to CMA-ES, split across the variants. A run that ends up
    over or materially under budget says so; the accounting is meant to be checkable
    rather than plausible.
    """
    from analysis import require

    require("searching for a preset")
    import numpy as np

    asked_for_passes = bool(passes)
    passes = (asked_for_passes and bool(renderer.metadata().reproducible)
              and not switches and not selectors)
    automatic = budget is None
    if automatic and not passes:
        budget = SEARCH_RENDERS
    if not automatic and budget <= 0:
        raise SearchError(f"budget must be at least 1 render, not {budget}")
    if output_control is not None:
        _dimension(space, output_control)   # refuse now, not after the budget

    evaluator = Evaluator(renderer, target, probe_di, space, profile=profile,
                          store=store, run_id=run_id, recipe=seed,
                          reference_audio=reference_audio)
    result = SearchResult(run_id=run_id)
    if passes and not automatic:
        need = passes_budget(renderer, space, seed, shortlist=shortlist,
                             fallbacks=len(fallbacks or ()),
                             trim=output_control is not None)
        if budget < need["explicit_least"]:
            raise SearchError(_too_small(budget, need["explicit_most"], need["parts"]))
    stage = _stage_recorder(evaluator, result)

    screen_started = time.perf_counter()
    screened = screen(evaluator, seed)
    screen_seconds = time.perf_counter() - screen_started
    stage("screen", min((c.total for c in screened.probes), default=math.inf))
    searched, frozen = screened.searched, screened.frozen
    probes, movement, silences = screened.probes, screened.movement, screened.silences
    result.frozen = frozen
    result.searched = list(searched)
    result.movement = {path: movement[path] for path in searched if path in movement}
    result.floor = screened.floor
    result.floor_observations = screened.repeat_observations
    result.silences = dict(silences)
    if screened.repeat_failures:
        result.caveats.append(
            f"{screened.repeat_failures} of "
            f"{NONREPRODUCIBLE_SCREEN_SAMPLES} identical-state observations could "
            "not be scored, so the sensitivity floor conservatively used the "
            "larger of the observed scalar spread and the renderer's metadata "
            "fallback"
        )
    if frozen and not passes:
        # Frozen for three different reasons, and saying "below the floor" about all
        # of them was false: a caveat claimed four parameters "moved the objective by
        # less than 0.01" when their measured movements were 0.062, 0.062, 0.109 and
        # 0.070 — every one of them well clear of the floor and cut by the quantile
        # instead. The report's table showed 0.109 next to the claim.
        #
        # `screened.floor`, not `SENSITIVITY_FLOOR`: the screen raises its floor to the
        # backend's own band noise, and classifying against the constant put a
        # parameter cut by the *floor* into the "weakest 25%, a larger budget would
        # search them" sentence. No budget will search it.
        floor = screened.floor
        inert = [p for p, v in frozen.items() if not _isnan(v) and v < floor]
        weakest = [p for p, v in frozen.items() if not _isnan(v) and v >= floor]
        unknown = [p for p, v in frozen.items() if _isnan(v)]
        total = len(frozen) + len(searched)
        # A control that mutes the signal at one end gets its own sentence wherever it
        # ends up, because "one end of this silences the signal" is the fact a person
        # acts on and neither of the other two sentences carries it.
        muting = [p for p in silences if p in frozen]
        inert = [p for p in inert if p not in silences]
        weakest = [p for p in weakest if p not in silences]
        if inert:
            # "moved the objective" was the one piece of jargon that reached the
            # terminal. `report._screen` had already found the plain wording for the
            # same number and this had not borrowed it.
            result.caveats.append(
                f"{len(inert)} of {total} parameters scored within {floor:g} of "
                f"each other at the two ends of their range on this material, so "
                f"they were left at the seed. Only the ends were tried, so one may "
                f"still matter in between, or on different material; set it in the "
                f"template if research says it does."
            )
        if muting:
            named = ", ".join(f"{p} at {silences[p]:g}" for p in sorted(muting))
            result.caveats.append(
                f"one end of {named} silences the signal entirely, so it was left at "
                f"the seed. That is what the control is for rather than a problem — "
                f"but it means the search never tried the loud end either, and a "
                f"noise gate set too high is the commonest way a preset sounds broken."
            )
        if weakest:
            result.caveats.append(
                f"{len(weakest)} of {total} parameters did change the distance to the "
                f"reference but were the weakest "
                f"{int(100 * SENSITIVITY_QUANTILE)}% that did, so "
                f"they were left at the seed to spend the budget on the rest — the "
                f"most any of them moved it was "
                f"{max(frozen[p] for p in weakest):.3f}. The cut is a fixed "
                f"share, so a larger budget would not search them either; set any "
                f"of them in the template if research says it matters."
            )
        unknown = [p for p in unknown if p not in silences]
        if unknown:
            plural = "s" if len(unknown) > 1 else ""
            result.caveats.append(
                f"{len(unknown)} parameter{plural} could not be screened at all — "
                f"the render failed or came back silent at one or both extremes — so "
                f"{'they were' if plural else 'it was'} left at the seed without "
                f"being measured: {', '.join(sorted(unknown)[:4])}"
            )

    variants = topologies(space, seed, switches=switches, selectors=selectors)
    if asked_for_passes and not passes:
        result.caveats.append(
            "only the controls that moved the score most were searched: trying every "
            "other switch, option and knob needs "
            + ("a run without enumerated controls" if switches or selectors else
               "a renderer that gives the same sound for the same settings"))
    if len(variants) == 1 and not passes:
        # Enumeration only happens when asked for — `match_preset.py --enumerate` —
        # and the report's diff column shows switch changes anyway, from the
        # *inversion*, so without this it reads as though discrete choices were
        # searched.
        result.caveats.append(
            "no switches or selectors were enumerated, so every on/off, the cabinet, "
            "the microphone and the amp are whatever the starting point had — only "
            "continuous controls were searched. To compare a different cab, mic or "
            "switch position, run again with --enumerate for that control "
            "(--list-enumerable shows which ones), or edit the template."
        )
    spent = evaluator.spent
    # Every fixed cost, reserved: the screen has already been paid, the topology loop
    # will render each variant's own seed, the re-rank will render each shortlisted
    # candidate at two more input levels, and each fallback is one render. On a
    # backend that does not repeat itself every one of those level scores is the mean
    # of `SHORTLIST_REPLICATES` renders, and the reference level — already scored once
    # by the search — buys the balance. Reserved rather than discovered: a stage that
    # spends more than the arithmetic says is the defect §12c's topology loop was.
    replicates = _shortlist_replicates(evaluator)
    rerank_cost = shortlist * (2 * replicates + (replicates - 1))
    trim_cost = shortlist if output_control is not None else 0
    reserved = len(variants) + rerank_cost + trim_cost + len(fallbacks or ())
    plan = pass_costs = None
    if passes:
        plan = _Passes(evaluator, searched, silences, half_targets)
        pass_costs = plan.costs(seed)
        if automatic:
            # The search before the passes is the one without them, to the render.
            budget = sum(pass_costs.values()) + max(
                SEARCH_RENDERS, spent + reserved
                + (generation_size(len(searched)) if searched else 1))
        reserved += sum(pass_costs.values())
    remaining = budget - spent - reserved
    # One whole generation is the granularity of the search, not one render: CMA-ES
    # samples λ points before it learns anything. A budget leaving 6 renders against a
    # λ of 12 bought exactly as much search as a budget leaving none, and took the
    # branch that told the user so only in the second case.
    generation = generation_size(len(searched)) if searched else 1
    result.budget = int(budget)
    result.budget_parts = {"screen": spent, "optimiser": max(0, remaining),
                           "start and variants": len(variants) + len(fallbacks or ()),
                           **(pass_costs or {}), "output level": trim_cost,
                           "re-rank": rerank_cost}
    if passes and remaining < generation:
        raise SearchError(_too_small(budget, spent + reserved + generation, pass_costs))
    if on_budget is not None:
        on_budget({"budget": result.budget, "parts": dict(result.budget_parts),
                   "spent": spent, "renders": evaluator.renders,
                   "seconds": screen_seconds,
                   "with_halves": sum(cost for name, cost in (pass_costs or {}).items()
                                      if name != "refinement"),
                   "half_seconds": (evaluator.seconds_for_the_halves(half_targets)
                                    if passes else None)})
    if remaining < generation:
        needed = spent + reserved + generation
        result.unsearched = (
            f"the optimiser never ran, so nothing below was searched — the seed and "
            f"the inversion stand. Of the {budget}-render budget, {spent + reserved} "
            f"goes to costs that cannot be part-paid: {spent} to screen "
            f"{len(searched) + len(frozen)} parameters, {len(variants)} for the "
            f"starting point of each topology, {rerank_cost} for the ±6 dB re-rank"
            + (f" at {replicates} observations each" if replicates > 1 else "")
            + (f", {trim_cost} to trim the output level" if trim_cost else "")
            + (f" and {len(fallbacks or ())} for the template as it arrived"
               if fallbacks else "")
            + f". That leaves {max(0, remaining)} against the {generation} that one "
            f"round of search costs with {len(searched)} parameters to move. "
            f"Raise --budget to at least {needed}."
        )
        result.caveats.append(result.unsearched)
        candidates = list(probes) + [evaluator.evaluate(variant)
                                     for variant in variants]
        candidates.extend(evaluator.evaluate(dict(v)) for v in fallbacks or ())
    else:
        per_variant = max(1, remaining // len(variants))
        if len(variants) > 1:
            result.caveats.append(
                f"{len(variants)} topologies share the budget, so each got about "
                f"{per_variant} render{'' if per_variant == 1 else 's'}. This is the "
                f"measured allocation after shared fixed costs; change the total "
                f"budget or topology count to change it."
            )
        # The screen's own probes are candidates: each one is a real parameter
        # vector that was rendered and scored, and one of them may be the answer.
        candidates = list(probes)
        # And so is whatever the caller started from, before anything was done to it.
        candidates.extend(evaluator.evaluate(dict(v)) for v in fallbacks or ())
        for variant in variants:
            # The variant itself first: it is what the prior is measured from, and
            # a topology whose seed already beats every sample is worth keeping.
            candidates.append(evaluator.evaluate(variant))
            evaluated, caveats = refine(evaluator, variant, searched, per_variant,
                                        rng=rng)
            candidates.extend(evaluated)
            # Once each, not once per variant. Every variant runs the same optimiser
            # over the same parameters with the same budget, so they hit the same
            # termination and produce the same sentence: three enumerated switches gave
            # eight identical copies of it, Morgan's five would give thirty-two. This is
            # the module whose whole argument is that the caveat block stays worth
            # reading, and padding it teaches people to skip it.
            result.caveats.extend(c for c in caveats if c not in result.caveats)

    best = min((c for c in candidates if c.objectives), key=lambda c: c.total,
               default=None)
    stage("optimiser", math.inf if best is None else best.total)

    def snapshot(number: int, name: str, candidate: Candidate) -> None:
        result.snapshots.append({"stop_after_pass": number, "stage": name,
                                 "values": dict(candidate.values),
                                 "score": candidate.total, "renders": evaluator.spent})

    if best is not None:
        snapshot(0, "optimiser", best)
    if passes and best is not None:
        plan.start(best, limit=budget - rerank_cost - trim_cost)
        plan.switches()
        stage("switches and options", plan.best.total)
        snapshot(1, "switches and options", plan.best)
        plan.weak_knobs()
        stage("weak knobs", plan.best.total)
        snapshot(2, "weak knobs", plan.best)
        # Its own stream when the caller gave none: `refine` would otherwise draw the
        # first search's samples again.
        refined, caveats = plan.refine(np.random.default_rng(1) if rng is None else rng)
        stage("refinement", plan.best.total)
        snapshot(3, "refinement", plan.best)
        # Of passes 1 and 2 only what the rule kept may be recommended.
        candidates.extend(plan.kept)
        candidates.extend(refined)
        result.caveats.extend(c for c in caveats if c not in result.caveats)
        result.decisions = plan.decisions
        result.caveats.append(PAIRS_NOT_TRIED)
        if not plan.measured_halves:
            result.caveats.append(
                "the reference could not be measured on either half of the excerpt, so "
                "a changed switch or knob was kept on the whole excerpt alone, which "
                "one short excerpt can mislead")
        elif len(plan.measured_halves) == 1:
            result.caveats.append(
                "the reference could be measured on only one half of the excerpt, so a "
                "changed switch or knob was checked on the whole and on that half")
        if plan.skipped:
            result.caveats.append(
                f"the renders ran out before {len(plan.skipped)} tries: "
                f"{', '.join(plan.skipped[:6])}"
                + (f" and {len(plan.skipped) - 6} more" if len(plan.skipped) > 6 else ""))

    from analysis.compare import DIMENSIONS

    front = pareto(candidates, DIMENSIONS, limit=shortlist)
    if not front:
        result.caveats.append(
            "no candidate produced a comparable render, so there is no shortlist. "
            "Check the renderer: every trial either failed or came back silent."
        )
    if output_control is not None and front:
        # The measured repeat spread only: when a repeat failed, the floor falls back
        # to the backend's declared noise, which is loose enough to keep a worse trim.
        front, result.level_trims = level_trim(
            evaluator, front, space, output_control,
            floor=0.0 if screened.repeat_failures else result.floor)
        applied = [r for r in result.level_trims if r.get("applied")]
        if applied:
            gaps = ", ".join(f"{r['after'] - r['before']:+.2f}" for r in applied)
            result.caveats.append(
                f"the output level of {len(applied)} of {len(front)} shortlisted "
                f"candidates was trimmed after the search to match the reference's "
                f"loudness through this DI ({gaps} dB)")
    if output_control is not None:
        stage("output level", min((c.total for c in front), default=math.inf))
    reranked, rerank_caveats = robustness_rerank(evaluator, front)
    result.shortlist = reranked
    stage("re-rank", result.best.total if result.best else math.inf)
    if passes:
        result.coverage = plan.coverage(
            result.best.values if result.best else seed, movement, output_control)
    result.caveats.extend(rerank_caveats)
    result.renders = evaluator.renders
    result.cache_hits = evaluator.cache_hits
    result.wall_ms = round(evaluator.wall_ms, 1)
    if evaluator.residual_enabled:
        result.caveats.append(
            "the paired waveform residual was measured from the reference samples "
            "after aligning every candidate render; unlike the fingerprint terms, "
            "it is a sample-for-sample comparison. It is meaningful only when the "
            "reference really is a reamp of the exact probe-DI performance; the "
            "samples themselves cannot prove that provenance"
        )
        if evaluator.untrusted_alignments:
            result.caveats.append(
                f"{evaluator.untrusted_alignments} of "
                f"{evaluator.alignment_attempts} paired comparisons had absolute "
                "correlation below 0.30, so their waveforms were compared unshifted "
                "rather than applying an offset inferred from noise"
            )
    cached = (f" ({result.cache_hits} of them answered from the cache)"
              if result.cache_hits else "")
    if evaluator.spent > budget:
        screen_fixed = "2 per parameter plus one baseline"
        if not evaluator.renderer.metadata().reproducible:
            screen_fixed += (
                f" plus {NONREPRODUCIBLE_SCREEN_SAMPLES - 1} repeats used to "
                "measure backend variation"
            )
        result.caveats.append(
            f"the search took {evaluator.spent} renders{cached} against a budget of "
            f"{budget}. The screen costs {screen_fixed} and "
            f"cannot be part-paid, so a budget below {spent + reserved} is exceeded "
            f"rather than trimmed"
        )
    elif budget - evaluator.spent > max(10, budget // 5):
        # The other direction, which nothing reported: CMA-ES only spends whole
        # generations, so a budget that does not divide by λ leaves a remainder, and
        # a run that quietly used 70% of what it was given should say so rather than
        # let a caller conclude the budget was the constraint.
        result.caveats.append(
            f"only {evaluator.spent} of the {budget}-render budget was spent{cached}: the "
            f"optimiser samples a whole generation at a time, so the remainder is "
            f"not enough for another one. A budget nearer a multiple of its "
            f"generation size would use more of it."
        )
    return result


# --- helpers ----------------------------------------------------------------


def _stage_recorder(evaluator: Evaluator, result: SearchResult):
    """`record(name, score)`: one entry in `result.stages` for what was spent since."""
    def counts():
        return (evaluator.spent, evaluator.cache_hits,
                int(getattr(evaluator.renderer, "check_renders", 0)))

    last = [counts()]

    def record(name: str, score: float) -> None:
        now = counts()
        spent, cached, checks = (after - before for after, before in zip(now, last[0]))
        last[0] = now
        result.stages.append({"name": name, "renders": spent, "from_cache": cached,
                              "known_sounding": checks, "score": _finite(score)})
    return record


def _too_small(budget: int, needed: int, parts: Mapping[str, int]) -> str:
    listed = ", ".join(f"{cost} for {name}" for name, cost in parts.items())
    return (
        f"a budget of {budget} cannot cover a search that tries every live control. "
        f"From these settings that needs {needed}: the search itself, and {listed}.\n"
        f"  Give {needed} or more, or leave the budget out. Nothing is dropped to fit."
    )


def _lufs(printed) -> Optional[float]:
    value = None if printed is None else (printed.source or {}).get("lufs_i")
    return None if value is None else float(value)


def _stored_lufs(trial) -> Optional[float]:
    """The loudness a cached trial's stored fingerprint recorded, if it has one."""
    printed = getattr(trial, "fingerprint", None) or {}
    value = (printed.get("source") or {}).get("lufs_i")
    return None if value is None else float(value)


def _dimension(space: Space, path: str) -> Dimension:
    module, _, key = path.rpartition("/")
    return space.by_path(module, key)


def _get(values: Mapping, dimension: Dimension):
    from match.space import _get as read

    return read(values, (dimension.module, dimension.key))


def _backend_floor(evaluator: Evaluator,
                   repeated: Optional[Sequence[Candidate]] = None,
                   expected: int = NONREPRODUCIBLE_SCREEN_SAMPLES) -> float:
    """The screen's measured scalar-objective repeat spread.

    ``screen`` supplies five uncached evaluations for a non-reproducible backend.
    Their peak-to-peak scalar spread is already in the same units as the movement
    being screened, unlike a third-octave dB maximum divided by one loss scale.

    The metadata derivation remains only as a fallback when either repeat render
    could not be scored. It is conservative and keeps a broken repeat from silently
    lowering the floor to zero.
    """
    candidates = list(repeated or ())
    totals = [float(candidate.total) for candidate in candidates
              if candidate.objectives]
    observed = max(totals) - min(totals) if len(totals) >= 2 else 0.0
    metadata = evaluator.renderer.metadata()
    noise = float(getattr(metadata, "band_noise_db", 0.0) or 0.0)
    if len(candidates) >= expected and len(totals) == len(candidates):
        return observed
    if noise <= 0.0:
        return observed
    from analysis.compare import load_profile

    scale = float(load_profile(evaluator.profile)["scales"].get("band_db") or 3.0)
    fallback = noise / scale if scale > 0 else 0.0
    return max(observed, fallback)


def _quantisation_step(dimensions: Sequence[Dimension]) -> float:
    """The finest step worth taking, in normalised units.

    A quantum is declared in the control's own unit — 0.25 dB on an EQ band, 1 Hz on a
    corner — so the smallest *normalised* step that still changes a stored value is
    the quantum over the range. The narrowest one across the searched dimensions is
    the limit for the search as a whole, halved, so the optimiser stops one step
    after it stops being able to move anything rather than one step before.
    """
    steps = []
    for dimension in dimensions:
        low, high = dimension.bounds()
        if dimension.quantum and high > low:
            steps.append(float(dimension.quantum) / (high - low))
    return (min(steps) / 2.0) if steps else 1e-6


def _decode(space: Space, dimensions: Sequence[Dimension], vector,
            seed: Mapping) -> Dict[Any, Any]:
    """One CMA-ES sample as human values, over the seed.

    Only the searched dimensions are replaced. Everything else keeps its seed value,
    which is what makes the frozen parameters frozen rather than merely unmentioned.
    """
    from match.space import _from_unit

    values = dict(seed)
    for dimension, unit in zip(dimensions, vector):
        values[(dimension.module, dimension.key)] = _from_unit(dimension, float(unit))
    return values


def _separation(one: Candidate, other: Candidate,
                dimensions: Sequence[str]) -> float:
    """Largest per-dimension gap between two candidates' objectives.

    The largest rather than the Euclidean distance, because two presets that differ
    audibly in *one* respect are two presets, and averaging that difference across
    nine dimensions is how it disappears.
    """
    gaps = [abs(one.objectives[name] - other.objectives[name])
            for name in dimensions
            if name in one.objectives and name in other.objectives]
    return max(gaps) if gaps else 0.0


def supported_keys(renderer) -> Optional[set]:
    """The paths this backend can be driven with, or None if it accepts anything.

    Spelled the way `Dimension.path` and `ParamSpec.path` both spell it, which for
    a top-level parameter means no leading slash. A backend keys its specs
    `(module, key)`, and joining `("", "selectedAmp")` gives `/selectedAmp` while
    the dimension it has to match is `selectedAmp` — so unnormalised, the key
    could never match.

    That is not cosmetic. `_settings` drops a dimension the backend does not
    claim to support, so `selectedAmp` would be dropped from every render on any
    backend that declares it: the search would move an amp's tone stack while the
    plugin stayed on whatever amp it booted with, and writing a control on an
    unselected amp is a silent no-op. Nothing would have failed, and every number
    would have been about the wrong amp. The synthetic chain models one amp and
    does not declare `selectedAmp`, so only a real backend exercises this.
    """
    try:
        specs = renderer.parameter_specs()
    except NotImplementedError:
        return None
    keys = set()
    for key in specs:
        path = key if isinstance(key, str) else "/".join(str(part) for part in key)
        keys.add(path[1:] if path.startswith("/") else path)
    return keys


# Compatibility for callers and tests written before CLI preflight needed this
# normalisation too. There remains one implementation, especially for top-level
# keys where a leading slash changes whether the parameter is ever rendered.
_supported_keys = supported_keys


# What turns a render into a score. The profile is not here: a score depends on the
# one it was given, whose contents are in the key beside this.
_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCORING_SOURCES = tuple(_ROOT / name for name in (
    "analysis/__init__.py", "analysis/align.py", "analysis/compare.py",
    "analysis/features.py", "analysis/fingerprint.py", "analysis/io.py",
    "match/search.py", "match/space.py", "packs/timing.py",
))


@functools.lru_cache(maxsize=None)
def _sources_digest(sources: Tuple[pathlib.Path, ...]) -> str:
    """Once a process: a file edited during a run does not change the code that runs."""
    digest = hashlib.sha256()
    for source in sources:
        digest.update(source.name.encode("utf-8") + b"\0" + source.read_bytes() + b"\0")
    return digest.hexdigest()


def _scoring_key(render_key: str, target, profile: str, recipe: Mapping,
                 reference_audio_sha: Optional[str] = None) -> str:
    """The content address for a *score*, which is finer than the render's.

    Two renders of the same parameters through the same DI are the same audio, so
    §6.3's key addresses them together — correctly. But the number the search caches
    is not the audio, it is the distance to a reference under a weighting, and that
    also depends on which reference, which loss profile, and which seed the prior
    terms measure from. A residual-weighted score additionally depends on the
    reference samples, not only the fingerprint. Keying the cache on the render
    alone was enough to serve one run's objectives to a later run against a
    different recording.

    The whole target fingerprint is digested. The file hash alone is insufficient:
    two excerpts of one file are different targets, and naming one optional field
    here already failed when the provenance schema used different field names.

    And the scorer itself: `SCORING_SOURCES` and the profile's contents, not only its
    name. Without them a rerun after an update was served the old scorer's scores
    beside a starting point the new one had scored.
    """
    from analysis.compare import load_profile

    target_document = (target.to_dict() if callable(getattr(target, "to_dict", None))
                       else target)
    target_digest = hashlib.sha256(json.dumps(
        target_document, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    material = "␟".join([
        str(render_key),
        target_digest,
        str(profile),
        json.dumps(load_profile(profile), sort_keys=True),
        _sources_digest(SCORING_SOURCES),
        canonical_settings(recipe),
        str(reference_audio_sha),
    ])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _hash(audio) -> str:
    import numpy as np

    array = np.ascontiguousarray(np.asarray(audio, dtype=np.float32))
    return hashlib.sha256(array.tobytes()).hexdigest()


def _isnan(value: float) -> bool:
    return isinstance(value, float) and math.isnan(value)
