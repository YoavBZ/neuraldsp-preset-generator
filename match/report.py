"""One HTML file that says what a run did, and what not to believe about it.

Self-contained on purpose: inline SVG and inline CSS, no CDN, no JavaScript, no
`<img src>`. A report that needs the network to render is a report that stops
working the week the CDN changes, and this one has to be readable a year later
next to the store it was generated from.

There is one thing here worth stating outright, because it is the reason the file
exists rather than a print statement. **A number and a caveat carry equal weight.**
The objective is a weighted sum of proxies for hearing, chosen by hand, and it is
wrong in ways the caveats name — no measured EQ basis, a corner fitted to a
Butterworth the plugin may not use, a tremolo that cannot be told from an echo.
Presenting 0.394 without them would be presenting a measurement as a verdict, so
the caveats are at the top, in the reading order, not in a footnote.

No matplotlib. Every chart here is an axis, some polylines and some rectangles,
which is about forty lines of SVG generation against a plotting dependency and a
font stack — and `[analysis]` is already four packages.
"""

from __future__ import annotations

import html
import json
import math
import pathlib
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from match.renderer import canonical_settings

# Deliberately dull. This is read for its numbers, and a report that looks like a
# dashboard invites reading the big number and skipping the caveats.
STYLE = """
:root { color-scheme: light dark; }
body { font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui,
       sans-serif; max-width: 60rem; margin: 2rem auto; padding: 0 1.25rem; }
h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.15rem; margin-top: 2.25rem; border-bottom: 1px solid #8884;
     padding-bottom: 0.25rem; }
.sub { color: #6b7280; margin-top: 0; }
table { border-collapse: collapse; width: 100%; margin: 0.75rem 0; font-size: 0.92rem; }
th, td { text-align: left; padding: 0.3rem 0.6rem; border-bottom: 1px solid #8883; }
th { font-weight: 600; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
.caveats { background: #fff8e1; border-left: 4px solid #f59e0b; padding: 0.6rem 1rem;
           border-radius: 4px; }
@media (prefers-color-scheme: dark) {
  .caveats { background: #3b2f14; }
}
.caveats li { margin: 0.45rem 0; }
.headline { font-size: 2rem; font-variant-numeric: tabular-nums; }
.muted { color: #6b7280; }
figure { margin: 1rem 0; }
figcaption { color: #6b7280; font-size: 0.88rem; margin-top: 0.3rem; }
svg { max-width: 100%; height: auto; background: #ffffff08; border-radius: 4px; }
code { font-size: 0.9em; }
.pos { fill: #2563eb; } .neg { fill: #dc2626; }
/* A dimension the winner made worse than the starting point. Underline as well as
   colour, so it survives being printed and being read by somebody colour-blind. */
td.worse { color: #b91c1c; text-decoration: underline dotted; }
@media (prefers-color-scheme: dark) { td.worse { color: #f87171; } }
.unheard { color: #6b7280; font-size: 0.88em; }
"""


class ReportError(ValueError):
    """A report that cannot be written from what it was given."""


def render_report(
    *,
    run_id: str,
    target: Any,
    shortlist: Sequence[Any],
    caveats: Sequence[str] = (),
    seed: Optional[Mapping] = None,
    seed_objectives: Optional[Mapping[str, float]] = None,
    seed_observations: int = 1,
    seed_spread: Optional[float] = None,
    seed_objective_observations: Optional[Mapping[str, int]] = None,
    seed_objective_spreads: Optional[Mapping[str, Optional[float]]] = None,
    fingerprints: Optional[Mapping[int, Any]] = None,
    convergence: Sequence[Mapping[str, float]] = (),
    summary: Optional[Mapping[str, Any]] = None,
    frozen: Optional[Mapping[str, float]] = None,
    searched: Sequence[str] = (),
    movement: Optional[Mapping[str, float]] = None,
    floor: float = 0.01,
    silences: Optional[Mapping[str, float]] = None,
    unheard: Sequence[str] = (),
    profile: str = "unpaired-v1",
    reference: str = "the reference",
    coverage: Optional[Mapping[str, Mapping[str, Any]]] = None,
    stages: Sequence[Mapping[str, Any]] = (),
) -> str:
    """The whole report as one HTML string.

    `shortlist` is `match.search.Candidate`s in the order they should be read —
    already re-ranked. `fingerprints` maps a candidate's index to its `Fingerprint`
    so the spectrum overlay can be drawn; a candidate without one still appears in
    every table, because leaving it out would misreport the shortlist's length.

    `unheard` are paths written into the output spec that this backend cannot be driven
    with, so no score here reflects them. There is a caveat for it, and the caveat was
    contradicted by the shortlist table two sections below: on the bundled PR12
    template the caveat said twelve calculated values "have not been heard, only
    calculated" while the table listed three of those EQ bands under "changed from the
    starting point", unmarked, as though they were part of the match.
    """
    best = shortlist[0] if shortlist else None
    parts: List[str] = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width, initial-scale=1'>",
        f"<title>Tone match — {html.escape(run_id)}</title>",
        f"<style>{STYLE}</style></head><body>",
        f"<h1>Tone match — {html.escape(run_id)}</h1>",
        f"<p class='sub'>{html.escape(reference)} · loss profile "
        f"<code>{html.escape(profile)}</code> · "
        f"{time.strftime('%Y-%m-%d %H:%M')}</p>",
    ]

    parts.append(_headline(best, seed_objectives, seed_observations, seed_spread))
    parts.append(_caveats(caveats))
    parts.append(_reference_excerpt(target))
    parts.append(_shortlist(shortlist, seed, unheard))
    parts.append(_objectives_table(
        shortlist, seed_objectives, profile, seed_observations,
        seed_objective_observations, target))
    parts.append(_spectrum(target, fingerprints or {}, shortlist))
    parts.append(_band_bars(target, fingerprints or {}))
    parts.append(_envelopes(target, fingerprints or {}))
    parts.append(_convergence(convergence))
    parts.append(_screen(searched, frozen or {}, movement, floor, silences,
                         passed=bool(coverage)))
    parts.append(_coverage(coverage or {}))
    if coverage:
        parts.append(_stages(stages))
    parts.append(_accounting(summary))
    parts.append("</body></html>")
    return "\n".join(part for part in parts if part)


def write_report(path: str, **kwargs) -> str:
    """Write the report and return the path, creating the directory if needed."""
    import pathlib

    destination = pathlib.Path(path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render_report(**kwargs), encoding="utf-8")
    except OSError as e:
        raise ReportError(f"cannot write the report to {path}: {e}") from e
    return str(destination)


def build_summary(
    *,
    run_id: str,
    target: Any,
    shortlist: Sequence[Any],
    caveats: Sequence[str],
    seed: Mapping,
    seed_objectives: Mapping[str, float],
    seed_observations: int = 1,
    seed_spread: Optional[float] = None,
    seed_trial_score: Optional[float] = None,
    seed_trial_objectives: Optional[Mapping[str, float]] = None,
    seed_objective_observations: Optional[Mapping[str, int]] = None,
    seed_objective_spreads: Optional[Mapping[str, Optional[float]]] = None,
    fingerprints: Mapping[int, Any],
    inverted_seed: Optional[Mapping],
    inversion_detail: Optional[Mapping[str, Any]],
    unheard: Sequence[str],
    searched: Sequence[str],
    frozen: Mapping[str, float],
    movement: Mapping[str, float],
    floor: float,
    floor_observations: int,
    silences: Mapping[str, float],
    profile: str,
    reference: str,
    pack: str,
    renderer: Mapping[str, Any],
    budget: int,
    accounting: Mapping[str, Any],
    level_trims: Optional[Sequence[Mapping[str, Any]]] = None,
    elapsed_s: float,
    command_accounting: Mapping[str, Any],
    out_dir: str,
    template_source: Optional[Mapping[str, Any]] = None,
    search_seed: Optional[Mapping] = None,
    reference_pairing: Optional[Mapping[str, Any]] = None,
    guitar_check: Optional[Mapping[str, Any]] = None,
    passes: bool = False,
    budget_parts: Optional[Mapping[str, int]] = None,
    stages: Sequence[Mapping[str, Any]] = (),
    snapshots: Sequence[Mapping[str, Any]] = (),
    coverage: Optional[Mapping[str, Mapping[str, Any]]] = None,
    decisions: Sequence[Mapping[str, Any]] = (),
) -> Dict[str, Any]:
    """The compact, machine-readable counterpart to the HTML report.

    M6's skills need to surface the regime, inversion/search split, shortlist and
    caveats. Making an agent scrape those facts from an HTML file containing several
    thousand SVG points is both expensive and fragile, so every fact the skill needs
    is written once here from the same in-memory objects that produced the report.

    The reference fingerprint and each candidate's signed per-band delta make a
    learned note about a measured result rather than prose detached from the audio.
    Audio itself is not copied into the run directory.
    """
    from analysis.compare import band_delta

    silent_paths = {path.lstrip("/") for path in unheard}

    def changes(values: Mapping) -> List[Dict[str, Any]]:
        return [
            {
                "path": path,
                "from": was,
                "to": now,
                "heard": path.lstrip("/") not in silent_paths,
            }
            for path, was, now in _diff(seed, values)
        ]

    candidates = []
    for index, candidate in enumerate(shortlist):
        printed = fingerprints.get(index)
        candidates.append({
            "rank": index + 1,
            "trial_id": candidate.trial_id,
            # The trial the store recorded, which `match/verdict.py` cross-checks
            # against this file. `reference_level_score` is the same settings at the
            # same level on all the evidence the run has, and is what the report and
            # the CLI show.
            "score": float(candidate.total),
            "reference_level_score": float(candidate.reference_score),
            "worst_input_level_score": (
                None if candidate.worst_level is None else float(candidate.worst_level)
            ),
            "objectives": {
                key: float(value) for key, value in candidate.objectives.items()
            },
            "input_level_scores": {
                str(offset): float(value)
                for offset, value in candidate.by_level.items()
            },
            # What each of those scores is made of. A mean of three observations
            # and a single render are different kinds of number, and a reader
            # comparing two candidates 0.01 apart needs to know which one this is.
            "input_level_observations": {
                str(offset): int(count)
                for offset, count in candidate.by_level_observations.items()
            },
            "input_level_spread": {
                str(offset): float(value)
                for offset, value in candidate.by_level_spread.items()
            },
            "changes": changes(candidate.values),
            "fingerprint": printed.to_dict() if printed is not None else None,
            "fingerprint_delta": (
                band_delta(target, printed) if printed is not None else []
            ),
        })

    destination = pathlib.Path(out_dir)
    reference_entry = {
        "path": reference,
        "regime": target.regime,
        "regime_confidence": float(target.regime_confidence),
        "fingerprint": target.to_dict(),
    }
    excerpt = _excerpt_metadata(target)
    if excerpt is not None:
        reference_entry["excerpt"] = excerpt
    if reference_pairing is not None:
        reference_entry["pairing"] = dict(reference_pairing)

    return {
        "schema": "tone-match-summary-v1",
        "run_id": run_id,
        "pack": pack,
        "reference": reference_entry,
        "loss_profile": profile,
        "renderer": dict(renderer),
        "inversion": {
            "used": inverted_seed is not None,
            "changes": changes(inverted_seed) if inverted_seed is not None else [],
            "calculated_but_unheard": sorted(unheard),
            "detail": dict(inversion_detail or {}),
        },
        "search": {
            "budget": int(budget),
            # The prior and complexity objectives are relative to the post-inversion
            # seed, not the source template. A later audition must score under this
            # exact recipe or identical audio receives a different objective key.
            "starting_settings": json.loads(canonical_settings(
                seed if search_seed is None else search_seed
            )),
            "searched": list(searched),
            "frozen": {key: float(value) for key, value in frozen.items()},
            "movement": {key: float(value) for key, value in movement.items()},
            "sensitivity_floor": float(floor),
            "sensitivity_floor_observations": int(floor_observations),
            "silences": {key: float(value) for key, value in silences.items()},
            "accounting": dict(accounting),
            "elapsed_s": float(elapsed_s),
            # What the output-level trim did to each shortlisted candidate, without
            # the vectors themselves: empty unless a paired reamp was matched whole,
            # the only case `match_preset.py` trims.
            "level_trims": [{key: value for key, value in record.items()
                             if key != "values_before"}
                            for record in (level_trims or ())],
            # Without a DI: the template and each candidate through a synthetic
            # guitar, and which failed. None when a DI was given.
            "guitar_check": None if guitar_check is None else dict(guitar_check),
            # Whether every live control was tried after the search. The stages'
            # `renders` sum to accounting's renders and cache_hits, and `coverage` has
            # one row per control of the pack.
            "passes": bool(passes),
            "budget_parts": _plain(budget_parts or {}),
            "stages": _plain(list(stages)),
            # The best settings before the first pass and after each. The settings are
            # in the spec file named here.
            "snapshots": [
                {**{key: _plain(value) for key, value in item.items() if key != "values"},
                 "spec": str(destination / stage_spec(item))}
                for item in snapshots if passes],
            "coverage": _plain(coverage or {}),
            "decisions": _plain(list(decisions)),
        },
        "command_accounting": dict(command_accounting),
        "starting_point": {
            # V1 compatibility: the score/objectives fields identify one exact
            # render, just like shortlist.score and shortlist.objectives. Verdict
            # logging cross-checks that kind of measurement against a stored trial.
            "score": float(
                seed_objectives.get("total", float("inf"))
                if seed_trial_score is None else seed_trial_score
            ),
            "objectives": {
                key: float(value) for key, value in
                (seed_objectives if seed_trial_objectives is None
                 else seed_trial_objectives).items()
            },
            # The best estimate a report compares with the candidate's replicated
            # reference-level score. Kept separate from the exact-trial fields.
            "reference_level_score": float(
                seed_objectives.get("total", float("inf"))
            ),
            "reference_level_objectives": {
                key: float(value) for key, value in seed_objectives.items()
            },
            "observations": int(seed_observations),
            "spread": None if seed_spread is None else float(seed_spread),
            "objective_observations": {
                key: int(value) for key, value in
                (seed_objective_observations or {}).items()
            },
            "objective_spreads": {
                key: None if value is None else float(value)
                for key, value in (seed_objective_spreads or {}).items()
            },
            # The settings actually scored, after an explicit --amp selection.
            # Re-reading the source preset cannot reconstruct that in-memory state.
            "settings": json.loads(canonical_settings(seed)),
            "template": dict(template_source or {}),
        },
        "shortlist": candidates,
        "caveats": list(caveats),
        "outputs": {
            "report": str(destination / "report.html"),
            "specs": [
                str(destination / f"match-{i}.json")
                for i in range(1, len(candidates) + 1)
            ],
        },
    }


def stage_spec(snapshot: Mapping[str, Any]) -> str:
    """The run folder's file for one of the search's snapshots."""
    return f"stage-{snapshot['stop_after_pass']}.json"


def write_summary(path: str, **kwargs) -> str:
    """Write a tone-match summary and return its path."""
    destination = pathlib.Path(path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(build_summary(**kwargs), indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as e:
        raise ReportError(f"cannot write the summary to {path}: {e}") from e
    return str(destination)


# --- sections ---------------------------------------------------------------


def _excerpt_metadata(target: Any) -> Optional[Dict[str, Any]]:
    """Compact provenance for the exact reference samples that were measured."""
    source = getattr(target, "source", {}) or {}
    required = ("excerpt_start_s", "excerpt_end_s", "source_duration_s",
                "excerpt_policy")
    if any(key not in source for key in required):
        return None
    start = float(source["excerpt_start_s"])
    end = float(source["excerpt_end_s"])
    return {
        "start_s": start,
        "end_s": end,
        # Derived from frame-accurate bounds rather than source.duration_s, whose
        # historical four-decimal display rounding can move a short clip by a frame.
        "duration_s": round(end - start, 6),
        "source_duration_s": float(source["source_duration_s"]),
        "requested_s": (
            None if source.get("excerpt_requested_s") is None
            else float(source["excerpt_requested_s"])
        ),
        "policy": str(source["excerpt_policy"]),
    }


def _reference_excerpt(target: Any) -> str:
    excerpt = _excerpt_metadata(target)
    if excerpt is None:
        return ""
    start = excerpt["start_s"]
    end = excerpt["end_s"]
    source_duration = excerpt["source_duration_s"]
    policy = excerpt["policy"]
    # Every policy needs its own sentence. This was a two-way branch whose `else`
    # said "the full source", which silently became wrong the moment a third
    # policy existed: a run windowed to 264–284 s reported those bounds and then
    # called them the full source in the same sentence. An unknown policy now
    # names itself rather than claiming to be something it is not.
    explanation = {
        "most_continuously_active":
            "the most continuously active window requested by --excerpt",
        "activity_tie":
            "the middle one of several equally-ranked windows of the length "
            "requested by --excerpt — they scored the same, so this one was not "
            "distinguished. It may not hold the part being matched; "
            "--excerpt-start selects a section deliberately",
        "explicit_window":
            "the window named by --excerpt-start",
        "explicit_window_clamped":
            "NOT the window named by --excerpt-start — that start left no room "
            "for the requested length, so it was moved back to fit",
        "explicit_window_ignored_short_source":
            "the full source: --excerpt-start could not be honoured because the "
            "source is shorter than the requested excerpt",
        "full_source":
            "the full source",
    }.get(policy, f"a window selected by policy {policy!r}")
    return (
        "<h2>Reference excerpt</h2>"
        f"<p>Measured <code>{start:.6f}–{end:.6f} s</code> from a "
        f"<code>{source_duration:.6f} s</code> source: "
        f"{html.escape(explanation)}.</p>"
    )


def _headline(best, seed_objectives: Optional[Mapping[str, float]],
              seed_observations: int = 1,
              seed_spread: Optional[float] = None) -> str:
    """The one number, with what it was before it, and no interpretation.

    Deliberately not a grade. There is no measured threshold that says 0.39 is
    "good" — the scales in the loss profile are tunable data, so the same match
    scores differently under a different profile and a letter grade would be
    inventing a calibration nobody has done.
    """
    if best is None:
        return ("<h2>Result</h2><p>No candidate produced a comparable render, so "
                "there is nothing to report. Every trial either failed or came "
                "back silent — see the accounting at the foot of this page.</p>")
    before = (seed_objectives or {}).get("total")
    change = ""
    # The reference-level estimate, not the single render the search happened to
    # make: on a backend that does not repeat itself those differ, and "33% closer"
    # computed off one unlucky render is a number nobody can reproduce.
    reference = best.reference_score
    if before is not None and before > 0:
        change = (f" <span class='muted'>from {before:.3f}, "
                  f"{100.0 * (1.0 - reference / before):.0f}% closer</span>")
    # Both numbers at the same size. The big one was the reference-level score while
    # the shortlist was *ordered* by the worst-case score, which sat below it in small
    # grey text — so two of the three numbers a reader has to reconcile were not the one
    # set in 2rem, and the one that was is not the one the ranking used.
    headline = f"{reference:.3f}"
    worst = ""
    if best.worst_level is not None and best.by_level:
        if best.worst_level > reference + 5e-4:
            headline = (f"{reference:.3f} <span class='muted'>at the reference "
                        f"level</span> · {best.worst_level:.3f} "
                        f"<span class='muted'>at worst</span>")
        observations = best.by_level_observations.get(0.0, 1)
        averaged = (f" Each figure is the mean of {observations} renders of the "
                    f"same settings, because this backend does not repeat itself."
                    if observations > 1 else "")
        worst = (f"<p class='muted'>Across ±6 dB of input level the same settings "
                 f"score between {min(best.by_level.values()):.3f} and "
                 f"{best.worst_level:.3f}. The shortlist below is ordered by the "
                 f"worse end of that.{averaged}</p>")
    starting = ""
    if seed_observations > 1:
        spread = ("" if seed_spread is None else
                  f"; their peak-to-peak spread was {seed_spread:.3f}")
        starting = (f"<p class='muted'>The starting score is the mean of "
                    f"{seed_observations} renders of the same template{spread}.</p>")
    return (f"<h2>Result</h2><p class='headline'>{headline}</p>"
            f"<p>Weighted distance to the reference, lower is closer.{change}</p>"
            f"{starting}{worst}")


def _caveats(caveats: Sequence[str]) -> str:
    """Above the charts, because they are what the charts do not show."""
    if not caveats:
        return ("<h2>What to distrust</h2><p>Nothing was flagged, which is unusual "
                "enough to be worth a second look at the run itself.</p>")
    items = "".join(f"<li>{html.escape(text)}</li>" for text in caveats)
    return (f"<h2>What to distrust</h2><div class='caveats'><ul>{items}</ul></div>"
            f"<p class='muted'>These are not disclaimers. Each one names a place "
            f"where a number above rests on an assumption rather than a "
            f"measurement.</p>")


def _shortlist(shortlist: Sequence[Any], seed: Optional[Mapping],
               unheard: Sequence[str] = ()) -> str:
    """Each candidate and what it changed, so the diff is the deliverable.

    A change this backend could not be driven with is marked as such. It is still a
    change — it is written into the spec, so it will reach the plugin — but no number in
    this document was measured with it applied, and listing it unmarked next to the
    changes that were heard says the opposite of the caveat above.
    """
    if not shortlist:
        return ""
    silent_paths = {path.lstrip("/") for path in unheard}
    rows = []
    for index, candidate in enumerate(shortlist, start=1):
        moved = _diff(seed, candidate.values)
        worst = ("—" if candidate.worst_level is None
                 else f"{candidate.worst_level:.3f}")
        listing = ("<span class='muted'>nothing moved from the seed</span>"
                   if not moved else
                   "<br>".join(f"<code>{html.escape(path)}</code> "
                               f"{html.escape(_show(was))} → "
                               f"{html.escape(_show(now))}"
                               + (" <span class='unheard'>(calculated, not "
                                  "heard)</span>"
                                  if path.lstrip("/") in silent_paths else "")
                               for path, was, now in moved[:12]))
        more = (f"<br><span class='muted'>and {len(moved) - 12} more</span>"
                if len(moved) > 12 else "")
        rows.append(
            f"<tr><td class='n'>{index}</td>"
            f"<td class='n'>{candidate.reference_score:.3f}</td>"
            f"<td class='n'>{worst}</td><td>{listing}{more}</td></tr>"
        )
    note = ""
    if silent_paths:
        note = ("<p class='muted'>Rows marked <span class='unheard'>(calculated, not "
                "heard)</span> were worked out from the reference and written into the "
                "spec, but this backend cannot be driven with them — so no score on "
                "this page was measured with them applied.</p>")
    return (
        "<h2>Shortlist</h2>"
        "<p>Ordered by the worst score across ±6 dB of input level, which is not "
        "always the same order as the score at the reference level.</p>"
        "<table><tr><th class='n'>#</th><th class='n'>score</th>"
        "<th class='n'>worst ±6 dB</th><th>changed from the starting point</th></tr>"
        + "".join(rows) + "</table>" + note
    )


def _objectives_table(shortlist: Sequence[Any],
                      seed_objectives: Optional[Mapping[str, float]],
                      profile: str = "unpaired-v1",
                      seed_observations: int = 1,
                      seed_objective_observations: Optional[Mapping[str, int]] = None,
                      target: Any = None) -> str:
    """Every dimension for every candidate, never collapsed.

    §2's D6 and §6.2 both insist on this: the scalar is one weighting, and a
    candidate that wins on it while losing badly on `ambience` is a different
    proposition from one that wins evenly. A dimension neither side could measure
    shows as `—` rather than as zero.

    The weights are a row of the table. Without them the table put `dynamics 3.440`
    next to `timbre 0.755` with no hint that dynamics counts 0.4 and timbre 1.0, so the
    headline above — a weighted sum — could not be checked against the only breakdown
    the report offers. It also turned the note about a guaranteed-zero dimension into a
    hedge ("a little kinder") where the arithmetic was available: `spatial` is 0.2 of a
    2.4 total, which is 8%, and a reader with the weights can see that for themselves.
    """
    if not shortlist:
        return ""
    from analysis.compare import DIMENSIONS, compare, load_profile

    present = [name for name in DIMENSIONS
               if any(name in c.objectives for c in shortlist)
               or name in (seed_objectives or {})]
    if not present:
        return ""
    weights = load_profile(profile).get("weights", {})
    header = "".join(f"<th class='n'>{html.escape(_dimension_label(name))}</th>"
                     for name in present)
    rows = [
        "<tr class='muted'><td>weight</td>"
        + "".join(f"<td class='n'>{_num(weights.get(n))}</td>" for n in present)
        + "</tr>"
    ]
    if seed_objectives:
        # `prior_deviation` and `complexity` are distances from whatever the scoring
        # evaluator was told the recipe was — and for this row that is the template
        # itself, so they are trivially 0.000, while the candidates' are measured from
        # the *inverted* seed. Two different origins in one column. Blanked rather than
        # printed, because 0.000 against 0.077 reads as "the starting point moved
        # fewer controls", which is not a comparison anybody made.
        incomparable = {"prior_deviation", "complexity"}
        cells = "".join(
            "<td class='n'>—</td>" if n in incomparable
            else f"<td class='n'>{_num(seed_objectives.get(n))}</td>"
            for n in present)
        rows.append(f"<tr><td>starting point</td>{cells}</tr>")
    for index, candidate in enumerate(shortlist, start=1):
        cells = "".join(_objective_cell(candidate.objectives.get(n),
                                        (seed_objectives or {}).get(n), n)
                        for n in present)
        rows.append(f"<tr><td>#{index}</td>{cells}</tr>")

    note = ""
    # C: on a stateful backend the headline is a mean of several renders while these
    # cells are the one render the search scored. The table is here so the headline
    # can be checked against it, so when it cannot be, the table has to say so rather
    # than let a reader conclude the weighted sum does not add up.
    replicated = getattr(shortlist[0], "by_level_observations", {}).get(0.0, 1)
    if replicated > 1 or seed_observations > 1:
        candidate_note = (
            f"Candidate dimensions come from the single render the search scored, "
            f"while the candidate headline above is the mean of {replicated} "
            f"renders of the same settings."
            if replicated > 1 else
            "Candidate dimensions and headline come from one render."
        )
        counts = set((seed_objective_observations or {}).values())
        if seed_observations > 1 and len(counts) > 1:
            start_note = (
                " Starting-row dimensions average only the renders in which that "
                "dimension was measurable; their per-objective counts are recorded "
                "in summary.json."
            )
        else:
            start_note = (
                f" The starting row is the mean of {seed_observations} renders."
                if seed_observations > 1 else ""
            )
        note += (f"<p class='muted'>{candidate_note}{start_note} On a "
                 f"backend that does not repeat itself the weighted candidate row "
                 f"will not reproduce its headline exactly, and the difference is "
                 f"the backend rather than an error in either.</p>")
    worse = _regressions(shortlist[0], seed_objectives, present)
    if worse:
        # The headline is a weighted sum, so it can improve while the two dimensions a
        # player notices first get worse. Measured on a real run: "25% closer", with
        # timbre 0.755 → 0.906 and level 0.763 → 1.830, because dynamics and ambience
        # improved more. Nothing marked those cells and nothing said this in words.
        named = ", ".join(f"<strong>{html.escape(_dimension_label(n))}</strong>"
                          for n in worse)
        note += (f"<p class='muted'>Marked cells are further from the reference than "
                 f"the starting point was: {named}. The total still improved because "
                 f"the other dimensions improved by more — which is what a weighted "
                 f"sum does, and worth hearing for yourself before trusting it.</p>")
    flattering = _always_zero(shortlist, present)
    if flattering:
        # A dimension that is exactly zero on every candidate is not being matched
        # well, it is not distinguishing anything — and because `scalar` renormalises
        # over the dimensions it *can* measure, it still counts, pulling the headline
        # down. On the synthetic renderer `spatial` does this on every run: both sides
        # are dual-mono, so its weight contributes a guaranteed zero to every score.
        named = ", ".join(_dimension_label(name) for name in flattering)
        live = sum(float(weights.get(n, 0.0)) for n in present) or 1.0
        share = 100.0 * sum(float(weights.get(n, 0.0)) for n in flattering) / live
        note += (f"<p class='muted'><strong>{named}</strong> reads 0.000 for every "
                 f"candidate, which is a real measurement rather than a gap — but it "
                 f"means the dimension separates nothing here, most often because "
                 f"neither recording carries the information. It still counts, and by "
                 f"the weights above it is {share:.0f}% of the total, so the headline "
                 f"is {share:.0f}% a guaranteed zero.</p>")
    shown = [c.objectives.get("ambience") for c in shortlist]
    shown.append((seed_objectives or {}).get("ambience"))
    if (target is not None and any(v is not None and abs(v) < 5e-4 for v in shown)
            and compare(target, target, profile=profile).detail["ambience"]
            == {"delay_present": 0.0}):
        # Only a profile that counts "no echo on either side" as agreement gives the
        # target that term against itself, and only a target with no echo gets it.
        note += ("<p class='muted'><strong>ambience</strong>: 0 here means that no echo "
                 "was read on either side, not that the reverb and delay match.</p>")
    return (f"<h2>Objectives, per dimension</h2>"
            f"<table><tr><th></th>{header}</tr>{''.join(rows)}</table>"
            f"<p class='muted'>A dash is a dimension neither recording supported "
            f"measuring, not a zero. The last two columns measure distance from the "
            f"starting point rather than from the reference, so lower there is more "
            f"conservative rather than more accurate.</p>{note}")


def _objective_cell(value: Optional[float], before: Optional[float],
                    name: str) -> str:
    """One cell, marked when it is further from the reference than the start was."""
    if (name not in ("prior_deviation", "complexity") and value is not None
            and before is not None and value > before + 5e-4):
        return (f"<td class='n worse' title='was {before:.3f}'>"
                f"{_num(value)}</td>")
    return f"<td class='n'>{_num(value)}</td>"


def _regressions(best, seed_objectives: Optional[Mapping[str, float]],
                 present: Sequence[str]) -> List[str]:
    """Dimensions where the recommended candidate is worse than the starting point."""
    if not seed_objectives:
        return []
    worse = []
    for name in present:
        if name in ("prior_deviation", "complexity"):
            continue
        now, was = best.objectives.get(name), seed_objectives.get(name)
        if now is not None and was is not None and now > was + 5e-4:
            worse.append(name)
    return worse


# What each objective dimension is called where a person reads it. The raw keys are
# the schema's, and `prior_deviation` and `complexity` as column headings sent a reader
# to the caption to find out they are not distances to the reference at all.
DIMENSION_LABELS = {
    "prior_deviation": "from the start",
    "complexity": "controls moved",
    "residual": "waveform",
}


def _dimension_label(name: str) -> str:
    return DIMENSION_LABELS.get(name, name)


def _always_zero(shortlist: Sequence[Any], present: Sequence[str]) -> List[str]:
    """Dimensions that are exactly 0.000 for every candidate, and weighted anyway."""
    flat = []
    for name in present:
        if name in ("prior_deviation", "complexity"):
            continue      # zero here means "unchanged", which is meaningful
        values = [c.objectives.get(name) for c in shortlist]
        if values and all(v is not None and abs(v) < 5e-4 for v in values):
            flat.append(name)
    return flat


def _spectrum(target, fingerprints: Mapping[int, Any],
              shortlist: Sequence[Any]) -> str:
    """Long-term average spectrum: the reference against each candidate."""
    reference = _bands(target)
    if not reference:
        return ""
    series = [("reference", reference, "#111")]
    palette = ("#2563eb", "#059669", "#c026d3", "#ea580c", "#0891b2")
    for index in range(len(shortlist)):
        bands = _bands(fingerprints.get(index))
        if bands:
            series.append((f"#{index + 1}", bands, palette[index % len(palette)]))
    if len(series) == 1:
        return ""
    return _figure(
        _line_chart(series, y_label="dB", x_log=True),
        "Long-term average spectrum, third-octave. Level is not removed, so a "
        "vertical offset between two curves is a loudness difference and a "
        "difference in <em>shape</em> is what the equaliser is for.",
        "Spectrum",
    )


def _band_bars(target, fingerprints: Mapping[int, Any]) -> str:
    """Signed band difference for the best candidate: what is left to fix."""
    best = fingerprints.get(0)
    if best is None:
        return ""
    from analysis.compare import band_delta

    rows = band_delta(target, best)
    if not rows:
        return ""
    values = [(float(row["centre_hz"]), float(row["delta_db"])) for row in rows]
    return _figure(
        _bar_chart(values),
        "Where the best candidate still differs from the reference, in dB per "
        "third-octave band, mean removed. Blue is where the reference has more "
        "and red is where it has less — so a blue bar is a band the preset is "
        "short of.",
        "What is left",
    )


def _envelopes(target, fingerprints: Mapping[int, Any]) -> str:
    """Attack and decay, as the numbers rather than a waveform.

    An envelope overlay of two *different performances* would be a picture of two
    different performances, which is why the unpaired regime weights dynamics down
    in the first place. What survives being compared across performances is the
    statistics, so those are what is shown.
    """
    best = fingerprints.get(0)
    if best is None:
        return ""
    fields = [
        ("crest_db", "crest factor", "dB"),
        ("attack_ms", "median attack", "ms"),
        ("decay_db_per_s", "decay rate", "dB/s"),
        ("lra_lu", "loudness range", "LU"),
        ("rms_spread_db", "level spread", "dB"),
    ]
    rows = []
    for key, label, unit in fields:
        mine = (getattr(target, "dynamics", {}) or {}).get(key)
        theirs = (getattr(best, "dynamics", {}) or {}).get(key)
        if mine is None and theirs is None:
            continue
        rows.append(f"<tr><td>{html.escape(label)}</td>"
                    f"<td class='n'>{_num(mine, 2)}</td>"
                    f"<td class='n'>{_num(theirs, 2)}</td>"
                    f"<td class='muted'>{html.escape(unit)}</td></tr>")
    if not rows:
        return ""
    return ("<h2>Dynamics</h2><table><tr><th></th><th class='n'>reference</th>"
            "<th class='n'>best candidate</th><th></th></tr>"
            + "".join(rows) + "</table>"
            "<p class='muted'>Shown as statistics rather than as an envelope "
            "overlay: against a different performance an envelope picture is a "
            "picture of the performance, which is why the unpaired profile weights "
            "these down.</p>")


def _convergence(convergence: Sequence[Mapping[str, float]]) -> str:
    """Best-so-far per dimension, so a flat trace is visible as a flat trace."""
    if len(convergence) < 2:
        return ""
    from analysis.compare import DIMENSIONS

    names = [n for n in ("total",) + tuple(DIMENSIONS)
             if any(n in point for point in convergence)]
    palette = ("#111", "#2563eb", "#059669", "#c026d3", "#ea580c", "#0891b2",
               "#7c3aed", "#b45309", "#0d9488", "#be123c")
    series = []
    for index, name in enumerate(names):
        running = float("inf")
        points = []
        for step, point in enumerate(convergence):
            value = point.get(name)
            if value is not None:
                running = min(running, float(value))
            if math.isfinite(running):
                points.append((float(step + 1), running))
        if len(points) > 1:
            series.append((name, points, palette[index % len(palette)]))
    if not series:
        return ""
    return _figure(
        _line_chart(series, y_label="distance", x_log=False),
        "Best-so-far per dimension against render count. A trace that goes flat "
        "early is a dimension the search stopped being able to improve — which is "
        "either the answer or the limit of what these controls can do, and the "
        "chart does not distinguish them.",
        "Convergence",
    )


def _screen(searched: Sequence[str], frozen: Mapping[str, float],
            movement: Optional[Mapping[str, float]] = None,
            floor: float = 0.01,
            silences: Optional[Mapping[str, float]] = None,
            passed: bool = False) -> str:
    """What the sensitivity screen decided, and on what evidence.

    The movement is shown for the *searched* parameters as well as the frozen ones. It
    was measured for all of them and only the frozen ones were reported, so the column
    a reader would use to check the freeze decision was a dash on every row that had
    been kept — and the same dash meant "measured, not kept" here and "could not be
    measured" in the objectives table.

    `floor` is the floor the screen *actually used*, which is the constant raised to the
    backend's own band noise; and `silences` names the parameters one end of whose range
    mutes the render. Both arrived late, and their absence produced the same document
    contradicting itself: the caveat block said "one end of parameters/gateThreshold
    silences the signal entirely" while this table, four sections down, said
    `frozen — too small to matter`. `search()` grew a separate branch for the muting
    case and the report kept the two-way `if moved < 0.01`.
    """
    if not searched and not frozen:
        return ""
    from match.search import SENSITIVITY_QUANTILE

    movement = dict(movement or {})
    silences = dict(silences or {})
    rows = []
    for path in searched:
        shown = _num(movement.get(path), 4) if path in movement else "—"
        rows.append(f"<tr><td><code>{html.escape(path)}</code></td>"
                    f"<td>searched</td><td class='n'>{shown}</td></tr>")
    for path, moved in sorted(frozen.items(), key=lambda kv: -_safe(kv[1])):
        if path in silences:
            # The number is real — it is the end that did render — but the *reason* is
            # not its size, and this is the control a guitarist most needs to know was
            # left alone.
            shown = "—" if not math.isfinite(_safe(moved)) else f"{moved:.4f}"
            why = f"one end silences the signal (at {silences[path]:g})"
        elif not math.isfinite(_safe(moved)):
            shown, why = "not measured", "could not be rendered"
        else:
            shown = f"{moved:.4f}"
            why = ("its two ends barely differ" if moved < floor
                   else "weakest of those that did")
        rows.append(f"<tr><td><code>{html.escape(path)}</code></td>"
                    f"<td>frozen — {html.escape(why)}</td>"
                    f"<td class='n'>{shown}</td></tr>")
    threshold = (f" The threshold here was {floor:g}, raised from the default to this "
                 f"backend's own render-to-render variation." if floor > 0.01 else
                 f" The threshold here was {floor:g}.")
    if passed:
        # What follows was written for a run where a frozen control was never tried.
        return ("<h2>Sensitivity screen</h2>"
                "<p>Each parameter was rendered at both ends of its range with "
                "everything else at the starting point, and the number is how far apart "
                "the two ends scored against the reference. It decides only what the "
                "optimiser searched first: what it froze was tried afterwards, and the "
                f"next table says what came of it.{threshold}</p>"
                "<table><tr><th>parameter</th><th>decision</th>"
                "<th class='n'>distance moved</th></tr>"
                + "".join(rows) + "</table>")
    return ("<h2>Sensitivity screen</h2>"
            "<p>Each parameter was rendered at both ends of its range with "
            "everything else at the starting point, and the number is how far apart "
            "the two ends scored against the reference. Only the ends are tried, so "
            "a frozen parameter can still matter somewhere in between, <em>on this "
            "material</em>: in tests where one control was set wrong on purpose, "
            "the screen froze that control about a third of the time (though no "
            "harm to the final result was shown). The weakest "
            f"{int(100 * SENSITIVITY_QUANTILE)}% of those that did move it are "
            "frozen whatever the budget. If research says a frozen parameter "
            f"matters, set it in the template.{threshold}</p>"
            "<table><tr><th>parameter</th><th>decision</th>"
            "<th class='n'>distance moved</th></tr>"
            + "".join(rows) + "</table>")


# --- every control ----------------------------------------------------------


def outcome(row: Mapping[str, Any]) -> str:
    """What became of the change, in a few words, true of the written preset.

    A change its pass kept can still be missing from it: the ±6 dB re-rank may choose a
    candidate from before it. A knob tuned inside another change is named with that
    change, and the score is that change's."""
    from match.search import DROPPED

    if row.get("kept") is None:
        return ""
    said = ("kept" if row["kept"] else
            DROPPED if row.get("kept_by_the_passes") else "not kept")
    if row.get("inside"):
        whole = (row.get("inside_change") or {}).get("whole")
        said += f", with {row['inside']}" + ("" if whole is None else f" ({whole:+.4f})")
    return said


def _answer(row: Mapping[str, Any]) -> str:
    return row.get("final_name") or _show(row.get("final"))


def _split_coverage(coverage: Mapping[str, Mapping[str, Any]]):
    """The rows of what was tried, and the paths of what was not by reason."""
    tried, untried = [], {}
    for path, row in coverage.items():
        if row["status"] == "not tried":
            untried.setdefault(row["reason"], []).append(path)
        else:
            tried.append((path, row))
    return tried, untried


def _unjudged(coverage: Mapping[str, Mapping[str, Any]]) -> List[str]:
    return [path for path, row in coverage.items() if not row.get("mono_judge_hears", True)]


def _calculated(coverage: Mapping[str, Mapping[str, Any]]) -> List[str]:
    return [path for path, row in coverage.items() if row.get("calculated")]


def _count(coverage: Mapping[str, Mapping[str, Any]]) -> str:
    counts: Dict[str, int] = {}
    for row in coverage.values():
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return ", ".join(f"{number} {status}" for status, number in counts.items())


def _moved_by(row: Mapping[str, Any]) -> str:
    whole = (row.get("change") or {}).get("whole")
    return "" if whole is None else f"{whole:+.4f}"


def coverage_lines(coverage: Mapping[str, Mapping[str, Any]]) -> List[str]:
    """Every control once, for the terminal: a line for each that was tried, and the
    rest listed under the reason they were not."""
    import textwrap

    if not coverage:
        return []
    tried, untried = _split_coverage(coverage)
    lines = [f"every control ({len(coverage)}): {_count(coverage)}"]
    cells = [(path, row["status"], _moved_by(row), outcome(row), _answer(row))
             for path, row in tried]
    head = ("control", "what was done", "score", "", "answer")
    widths = [max(len(line[column]) for line in (*cells, head)) for column in range(4)]
    for line in (head, *cells):
        lines.append("  " + "  ".join(
            [text.ljust(width) for text, width in zip(line, widths)] + [line[4]]).rstrip())
    def listed(paths: Sequence[str]) -> List[str]:
        return textwrap.wrap(", ".join(paths), width=96, initial_indent="      ",
                             subsequent_indent="      ", break_long_words=False,
                             break_on_hyphens=False)

    if untried:
        lines.append(f"not tried ({sum(map(len, untried.values()))}), and why:")
        for reason, paths in untried.items():
            lines.append(f"  - {reason}:")
            lines.extend(listed(paths))
    calculated = _calculated(coverage)
    if calculated:
        lines.append(f"of all these, {len(calculated)} were first set by calculation:")
        lines.extend(listed(calculated))
    return lines


def _coverage(coverage: Mapping[str, Mapping[str, Any]]) -> str:
    """One row per control of the pack, and why the untried ones were not tried."""
    if not coverage:
        return ""
    tried, untried = _split_coverage(coverage)
    rows = []
    for path, row in tried:
        why = "; ".join(filter(None, (row["reason"], row.get("note"))))
        rows.append(f"<tr><td><code>{html.escape(path)}</code></td>"
                    f"<td>{html.escape(row['status'])}</td>"
                    f"<td class='n'>{html.escape(_moved_by(row))}</td>"
                    f"<td>{html.escape(outcome(row))}</td>"
                    f"<td>{html.escape(_answer(row))}</td>"
                    f"<td class='muted'>{html.escape(why)}</td></tr>")
    skipped = "".join(
        f"<tr><td>{html.escape(reason)}</td><td>"
        + ", ".join(f"<code>{html.escape(path)}</code>" for path in paths) + "</td></tr>"
        for reason, paths in untried.items())
    unheard, calculated = _unjudged(coverage), _calculated(coverage)
    return ("<h2>Every control</h2>"
            f"<p>{len(coverage)} controls: {html.escape(_count(coverage))}. The score "
            "column is what the control's own change did to the distance when it was "
            "tried; lower is closer. A control tuned while a switch was tried has no score "
            "of its own: the switch is named beside it, with the switch's score. A change was kept only if the distance fell on the "
            "whole excerpt and on each half of it. The answer column is the value in "
            "match-1.</p>"
            "<table><tr><th>control</th><th>what was done</th><th class='n'>score</th>"
            "<th></th><th>answer</th><th>why</th></tr>" + "".join(rows) + "</table>"
            + (f"<h3>Not tried</h3><table><tr><th>why</th><th>controls</th></tr>{skipped}"
               "</table>" if skipped else "")
            + ("<p class='muted'>First set by calculation, before the search: "
               + ", ".join(f"<code>{html.escape(path)}</code>" for path in calculated)
               + ".</p>" if calculated else "")
            + ("<p class='muted'>A closeness judge that folds the sound to mono cannot "
               "hear, or barely hears, what these do: "
               + ", ".join(f"<code>{html.escape(path)}</code>" for path in unheard)
               + ".</p>" if unheard else ""))


def _stages(stages: Sequence[Mapping[str, Any]]) -> str:
    if not stages:
        return ""
    rows = "".join(
        f"<tr><td>{html.escape(stage['name'])}</td><td class='n'>{stage['renders']}</td>"
        f"<td class='n'>{stage['from_cache']}</td>"
        f"<td class='n'>{stage['known_sounding']}</td>"
        f"<td class='n'>{_num(stage['score'])}</td></tr>" for stage in stages)
    return ("<h2>Where the renders went</h2>"
            "<table><tr><th>stage</th><th class='n'>budget spent</th>"
            "<th class='n'>of it from the cache</th>"
            "<th class='n'>silence checks, on top</th>"
            "<th class='n'>best distance after it</th></tr>" + rows + "</table>")


def load_checks(pack: Any, specs: Sequence[Mapping[str, Any]]) -> List[str]:
    """What to check after loading the written answers: the pack's own sentence, where a
    switch is off and a control the plugin moves with it is on. Read from the specs: a
    spec can say on where the search's values say off (`Space.to_spec`)."""
    from match.space import _truthy

    said = []
    for switch, rule in pack.set_by_plugin.items():
        named = []
        for index, spec in enumerate(specs, start=1):
            written = {f"{p['module']}/{p['key']}": p["value"] for p in spec["parameters"]}
            if (switch in written and not _truthy(written[switch])
                    and any(_truthy(written.get(control)) for control in rule["controls"])):
                named.append(f"match-{index}")
        if named:
            check = rule["check"]
            said.append(f"{check[0].upper()}{check[1:]} ({', '.join(named)}).")
    return said


def as_written(space: Any, values: Mapping) -> Dict[Any, Any]:
    """The values a preset of these will hold: with what the plugin sets itself."""
    from match.space import _held, _spellings

    written = dict(values)
    for dimension in space.dimensions:
        if _held(dimension, values):
            key = (dimension.module, dimension.key)
            for spelling in _spellings(key):
                written.pop(spelling, None)
            written[key] = dimension.set_by.value
    return written


def _plain(value: Any) -> Any:
    """For JSON: no numpy scalars, and None for a number that is not finite."""
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _accounting(summary: Optional[Mapping[str, Any]]) -> str:
    """The render count, the failures, and the wall time — separately.

    Never merged, per §M4's exit criterion. A run that hit its budget by failing a
    third of its renders is not the same run as one that spent all of them.
    """
    if not summary:
        return ""
    order = ("trials", "failures", "errors", "silent", "failure_rate", "wall_ms",
             "renders", "cache_hits")
    rows = []
    for key in order:
        if key not in summary:
            continue
        value = summary[key]
        shown = f"{value:.3f}" if isinstance(value, float) else str(value)
        rows.append(f"<tr><td>{html.escape(key.replace('_', ' '))}</td>"
                    f"<td class='n'>{html.escape(shown)}</td></tr>")
    extra = [k for k in summary if k not in order and k != "run_id"]
    for key in sorted(extra):
        rows.append(f"<tr><td>{html.escape(str(key))}</td>"
                    f"<td class='n'>{html.escape(str(summary[key]))}</td></tr>")
    return ("<h2>Accounting</h2><table>" + "".join(rows) + "</table>"
            "<p class='muted'>Failures count errors and silent renders together, "
            "because both mean no usable measurement came back; they are also "
            "listed apart, because the causes are different.</p>")


# --- charts, in SVG ---------------------------------------------------------

WIDTH, HEIGHT = 860, 300
PAD_LEFT, PAD_RIGHT, PAD_TOP, PAD_BOTTOM = 52, 90, 16, 34


def _figure(svg: str, caption: str, title: str) -> str:
    return (f"<h2>{html.escape(title)}</h2><figure>{svg}"
            f"<figcaption>{caption}</figcaption></figure>")


def _line_chart(series: Sequence[Tuple[str, Sequence[Tuple[float, float]], str]],
                y_label: str = "", x_log: bool = False) -> str:
    """Polylines with an axis. No dependency, no font metrics, no layout engine."""
    points = [point for _, data, _ in series for point in data]
    if not points:
        return ""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    if x_log:
        x_min, x_max = max(x_min, 1e-6), max(x_max, 1e-6)
    if y_max - y_min < 1e-9:
        y_min, y_max = y_min - 1.0, y_max + 1.0
    span = y_max - y_min
    y_min, y_max = y_min - 0.06 * span, y_max + 0.06 * span

    def to_x(value: float) -> float:
        if x_log:
            low, high = math.log10(x_min), math.log10(x_max)
            fraction = 0.0 if high <= low else (math.log10(max(value, 1e-6)) - low) / (high - low)
        else:
            fraction = 0.0 if x_max <= x_min else (value - x_min) / (x_max - x_min)
        return PAD_LEFT + fraction * (WIDTH - PAD_LEFT - PAD_RIGHT)

    def to_y(value: float) -> float:
        fraction = (value - y_min) / (y_max - y_min)
        return HEIGHT - PAD_BOTTOM - fraction * (HEIGHT - PAD_TOP - PAD_BOTTOM)

    body = [_axes(to_x, to_y, x_min, x_max, y_min, y_max, x_log, y_label)]
    for index, (label, data, colour) in enumerate(series):
        path = " ".join(f"{to_x(x):.1f},{to_y(y):.1f}" for x, y in data)
        body.append(f"<polyline fill='none' stroke='{colour}' stroke-width='1.8' "
                    f"points='{path}'/>")
        legend_y = PAD_TOP + 14 + index * 16
        body.append(f"<line x1='{WIDTH - PAD_RIGHT + 8}' y1='{legend_y - 4}' "
                    f"x2='{WIDTH - PAD_RIGHT + 26}' y2='{legend_y - 4}' "
                    f"stroke='{colour}' stroke-width='2.4'/>")
        body.append(f"<text x='{WIDTH - PAD_RIGHT + 30}' y='{legend_y}' "
                    f"font-size='11' fill='currentColor'>{html.escape(label)}</text>")
    return (f"<svg viewBox='0 0 {WIDTH} {HEIGHT}' role='img' width='{WIDTH}' "
            f"height='{HEIGHT}'>{''.join(body)}</svg>")


def _bar_chart(values: Sequence[Tuple[float, float]]) -> str:
    """Signed bars from a zero line, one per band."""
    if not values:
        return ""
    magnitude = max(abs(value) for _, value in values) or 1.0
    y_min, y_max = -magnitude * 1.15, magnitude * 1.15
    width = (WIDTH - PAD_LEFT - PAD_RIGHT) / max(1, len(values))

    def to_y(value: float) -> float:
        fraction = (value - y_min) / (y_max - y_min)
        return HEIGHT - PAD_BOTTOM - fraction * (HEIGHT - PAD_TOP - PAD_BOTTOM)

    zero = to_y(0.0)
    body = [f"<line x1='{PAD_LEFT}' y1='{zero:.1f}' x2='{WIDTH - PAD_RIGHT}' "
            f"y2='{zero:.1f}' stroke='#8888' stroke-width='1'/>"]
    for index, (centre, value) in enumerate(values):
        x = PAD_LEFT + index * width
        top = min(zero, to_y(value))
        height = abs(to_y(value) - zero)
        body.append(f"<rect x='{x:.1f}' y='{top:.1f}' width='{max(width - 1.5, 1):.1f}' "
                    f"height='{height:.1f}' class='{'pos' if value > 0 else 'neg'}'>"
                    f"<title>{centre:.0f} Hz: {value:+.2f} dB</title></rect>")
        if index % max(1, len(values) // 10) == 0:
            body.append(f"<text x='{x:.1f}' y='{HEIGHT - PAD_BOTTOM + 14}' "
                        f"font-size='10' fill='currentColor'>{_hz(centre)}</text>")
    for tick in (y_min * 0.85, 0.0, y_max * 0.85):
        body.append(f"<text x='{PAD_LEFT - 8}' y='{to_y(tick) + 4:.1f}' "
                    f"font-size='10' text-anchor='end' fill='currentColor'>"
                    f"{tick:+.1f}</text>")
    return (f"<svg viewBox='0 0 {WIDTH} {HEIGHT}' role='img' width='{WIDTH}' "
            f"height='{HEIGHT}'>{''.join(body)}</svg>")


def _axes(to_x, to_y, x_min, x_max, y_min, y_max, x_log: bool,
          y_label: str) -> str:
    body = [
        f"<line x1='{PAD_LEFT}' y1='{PAD_TOP}' x2='{PAD_LEFT}' "
        f"y2='{HEIGHT - PAD_BOTTOM}' stroke='#8888'/>",
        f"<line x1='{PAD_LEFT}' y1='{HEIGHT - PAD_BOTTOM}' "
        f"x2='{WIDTH - PAD_RIGHT}' y2='{HEIGHT - PAD_BOTTOM}' stroke='#8888'/>",
    ]
    for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        value = y_min + fraction * (y_max - y_min)
        y = to_y(value)
        body.append(f"<line x1='{PAD_LEFT}' y1='{y:.1f}' x2='{WIDTH - PAD_RIGHT}' "
                    f"y2='{y:.1f}' stroke='#8882' stroke-dasharray='2 3'/>")
        body.append(f"<text x='{PAD_LEFT - 8}' y='{y + 4:.1f}' font-size='10' "
                    f"text-anchor='end' fill='currentColor'>{value:.1f}</text>")
    ticks = ([50.0, 100.0, 250.0, 500.0, 1000.0, 2500.0, 5000.0, 10000.0]
             if x_log else
             [x_min + f * (x_max - x_min) for f in (0.0, 0.25, 0.5, 0.75, 1.0)])
    for value in ticks:
        if not x_min <= value <= x_max:
            continue
        body.append(f"<text x='{to_x(value):.1f}' y='{HEIGHT - PAD_BOTTOM + 14}' "
                    f"font-size='10' text-anchor='middle' fill='currentColor'>"
                    f"{_hz(value) if x_log else f'{value:.0f}'}</text>")
    if y_label:
        body.append(f"<text x='{PAD_LEFT - 40}' y='{PAD_TOP + 10}' font-size='10' "
                    f"fill='currentColor'>{html.escape(y_label)}</text>")
    return "".join(body)


# --- small helpers ----------------------------------------------------------


def _bands(printed) -> List[Tuple[float, float]]:
    if printed is None:
        return []
    spectrum = getattr(printed, "spectrum", {}) or {}
    centres = spectrum.get("band_centres_hz") or []
    levels = spectrum.get("band_db") or []
    return [(float(c), float(d)) for c, d in zip(centres, levels) if d is not None]


def _diff(seed: Optional[Mapping], values: Mapping) -> List[Tuple[str, Any, Any]]:
    """What a candidate changed, as (path, was, now), skipping what it did not.

    A quantised knob may differ from the seed by 1e-16 through the normalised
    round trip, which is not a change anyone made — so a numeric difference under
    the display precision is not reported as one.
    """
    if not seed:
        return []
    from match.space import _get as read

    changed = []
    for key, now in values.items():
        path = key if isinstance(key, str) else "/".join(str(part) for part in key)
        module, _, name = path.rpartition("/")
        was = read(seed, (module, name))
        if was is None:
            continue
        if isinstance(now, bool) or isinstance(was, bool):
            if bool(now) != bool(was):
                changed.append((path, was, now))
            continue
        try:
            if abs(float(now) - float(was)) > 0.005:
                changed.append((path, was, now))
        except (TypeError, ValueError):
            if now != was:
                changed.append((path, was, now))
    changed.sort(key=lambda row: row[0])
    return changed


def _show(value: Any) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _num(value: Optional[float], places: int = 3) -> str:
    if value is None:
        return "—"
    try:
        return f"{float(value):.{places}f}"
    except (TypeError, ValueError):
        return html.escape(str(value))


def _hz(value: float) -> str:
    return f"{value / 1000:g}k" if value >= 1000 else f"{value:.0f}"


def _safe(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def summarise(store, run_id: str, result=None) -> Dict[str, Any]:
    """The store's own counts, plus the search's if there is one.

    Kept here rather than in `store.py` because it merges two sources: the store
    knows how many trials it holds, and only the search knows how many of those
    were cache hits, since there is no column that records one.
    """
    summary = dict(store.summary(run_id))
    if result is not None:
        summary["renders"] = result.renders
        summary["cache_hits"] = result.cache_hits
    return summary


def convergence_from(store, run_id: str) -> List[Dict[str, float]]:
    """Every trial's objectives in order, for the convergence chart.

    Read from the store rather than accumulated in memory, because the objectives are a
    column and reading them back is what makes the chart checkable against the same rows
    a person can query by hand.

    Restricted to the reference input level. Without that filter the trace mixed in the
    robustness re-rank's own renders of the shortlist at ±6 dB, and a quieter DI drives
    the amp less hard: on one run the chart's best-so-far ended at 0.171 while the
    headline directly above it read 0.444, and the whole 2.5× gap was the quieter DI.
    That is the same defect `Store.best` was fixed for, left open in the one reader the
    pipeline actually calls.

    Not a parameter. It was `offset_db: Optional[float] = 0.0` with a docstring arguing
    at length for the default, and no caller ever passed anything else — so the argument
    offered a choice between the right answer and the bug that had just been fixed.
    """
    trace = []
    for trial in store.trials(run_id):
        if abs(trial.di_offset_db) > 1e-9:
            continue
        if trial.objectives:
            trace.append({k: float(v) for k, v in trial.objectives.items()})
    return trace
