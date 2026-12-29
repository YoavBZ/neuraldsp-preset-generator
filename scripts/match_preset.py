"""Match a reference recording with a preset, and say what not to believe.

    python scripts/match_preset.py \\
      --template samples/Example_Clean_PR12.xml \\
      --reference ~/audio/song-excerpt.wav --reference-mode mix \\
      --probe-di data/di/probe.wav \\
      --loss-profile unpaired-v3 --shortlist 3 \\
      --renderer synthetic \\
      --out-dir "$NDSP_PRESET_DATA/runs/hotel-california-001"

Four things happen, in this order, and each one is reported separately because
they fail in different ways:

1. The reference is **measured** into a fingerprint. `--reference-mode` says how
   the guitar reaches the file, and it is not a formality: `mix` means a guitar
   under a band and a master chain, and the fingerprint records that so nothing
   downstream treats a mastered spectrum as an amp's.
2. What can be **calculated** is calculated — the EQ curve, the filter corners,
   the delay, the level. `match/invert.py` does this against a first render of the
   template, and it takes those dimensions out of the search.
3. What is left is **searched**: the controls that matter most first, then, with a DI,
   every other live switch, microphone and knob, one at a time (`--passes`).
4. A **report** is written: one self-contained HTML file, with the caveats above
   the charts rather than under them.

The output is a spec `apply_spec.py` consumes, not a preset file. That is
deliberate: the winner is written by the same validated path as a hand-authored
preset, so a search cannot produce bytes a person could not have.

Needs the analysis and match extras:  pip install -e '.[analysis,match]'
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import pathlib
import shlex
import sys
import time
from typing import Any, Dict, List, Optional

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from _cli import (add_excerpt_start_arg, die, enumerated as _enumerated, guarded,
                  on_interrupt, nonnegative_float, positive_int,
                  print_enumerable as _print_enumerable, probe_di as _probe,
                  reject_excerpt_start_without_window, renderer_paths,
                  resolved_excerpt)

# The regimes `analysis.fingerprint` accepts, and only those: a choice argparse allows
# and `fingerprint()` refuses would pass the flag and then die with "unknown regime".
# `tests/test_match_cli.py` asserts this list against the fingerprint's so it cannot
# drift again; it is not imported from there because `build_parser()` runs before the
# missing-extra check and must not need numpy to print `--help`.
REGIMES = ("paired_di", "isolated_stem", "separated_stem", "mix", "probe")
RENDERERS = ("synthetic", "swift")

# Below this there is not enough signal for a playing-invariant statistic to mean
# anything: one note and a gap is not a distribution of onsets.
MINIMUM_REFERENCE_S = 1.0

# Without a DI, every search measured so far ended no closer to a recording than
# the preset it started from, and through the noise probe further from it
# (docs/tone-matching-plan.md, "The real-guitar probe, from neutral settings and
# from the shipped presets"), measured with a score since retired; a re-check with the
# judge was inconclusive (docs/no-di-rule-under-the-judge-results.md). A `probe`
# reference is a render through that same probe, so it still searches.
NO_DI_REFUSAL = (
    "without a DI nothing here has been shown to beat the starting preset: on 43 "
    "recordings per amp (SW50R, PR12, AC20, Tone King), the noise probe's calculated "
    "settings ended further from the recording than the template as it is and its "
    "search no closer (further on PR12 and AC20), and a search through real guitar "
    "clips ended level with it "
    "(docs/tone-matching-plan.md, \"The real-guitar probe, from neutral settings and "
"from the shipped presets\"). Those figures came from a score since retired as a "
    "measure of closeness; a re-check with its replacement, the judge, was "
    "inconclusive, so they are unconfirmed (docs/no-di-rule-under-the-judge-results.md). "
    "So the template is the answer: use it as it is.\n"
    "  Give --probe-di with a DI of this performance to match it, or pass "
    "--search-without-di to search through the noise probe anyway (not shown to do "
    "better than not searching).")

# `fingerprint` floors a silent band at -300 dB rather than returning None, so this is
# how silence is recognised rather than matched.
SILENCE_FLOOR_DB = -120.0


class _ReplicatedStart:
    """Both the exact first trial and the aggregate a person should compare."""

    def __init__(self, *, estimate: Any, trial: Any, observations: int,
                 spread: Optional[float],
                 objective_observations: Dict[str, int],
                 objective_spreads: Dict[str, Optional[float]]):
        self.estimate = estimate
        self.trial = trial
        self.observations = int(observations)
        self.spread = spread
        self.objective_observations = dict(objective_observations)
        self.objective_spreads = dict(objective_spreads)


def build_parser() -> argparse.ArgumentParser:
    # The whole docstring, not its first line. `RawDescriptionHelpFormatter` was set
    # and then handed one line to preserve the layout of, so the worked invocation,
    # the four stages and "the output is a spec, not a preset file" were all written
    # down and none of them reached anybody running `--help`.
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--template", type=pathlib.Path, required=True,
                    help="the preset to start from; its values are the search's prior")
    ap.add_argument("--reference", type=pathlib.Path, required=True,
                    help="the audio to match")
    ap.add_argument("--reference-mode", default="mix", choices=REGIMES,
                    help="how the guitar reaches the reference file (default: mix). "
                         "This is not a formality — it sets how much the match is "
                         "worth, and is recorded in the fingerprint so nothing "
                         "downstream reads a mastered spectrum as an amp's. "
                         "paired_di: the reference and its own DI (worth 1.0); "
                         "isolated_stem: a solo guitar track from the session, no "
                         "band (0.85); separated_stem: a guitar track pulled out of a "
                         "mix by source separation, so it carries the separator's "
                         "artefacts too (0.55); mix: a finished mix, so the spectrum "
                         "includes the band and whatever the master chain did (0.35); "
                         "probe: a render of a known chain, which is what the "
                         "benchmarks use (1.0)")
    ap.add_argument("--probe-di", type=pathlib.Path,
                    help="the DI every candidate is rendered through. Without one a "
                         "recording reference is refused (keep the template), unless "
                         "--search-without-di is given or the reference is a "
                         "`probe` render; those use a synthetic decaying "
                         "noise-burst sequence, and the report says so")
    ap.add_argument("--paired-provenance", type=pathlib.Path,
                    help="paired-di-reference-1 sidecar proving that --reference "
                         "was rendered from this exact --probe-di")
    ap.add_argument("--pack", default=None,
                    help="which plugin pack (default: the one the template's header "
                         "names, as show.py and apply_spec.py detect it)")
    ap.add_argument("--amp", default=None,
                    help="signal path to invert, e.g. sw50r or lead (default: read "
                         "the template's amp/channel selector)")
    ap.add_argument("--loss-profile", default="unpaired-v3",
                    help="how the objective dimensions are weighted "
                         "(unpaired-v3; paired-v3 for a reamp of the same "
                         "DI; paired-v2, which also compares the level's pulse, "
                         "mostly the playing's own; unpaired-v2, which also "
                         "compares a harmonic character that follows the passage "
                         "more than the amp, and the -v1 profiles, which also "
                         "compare an RT60 that does not measure reverb on played "
                         "material, remain for reproducing earlier runs)")
    # "about 60" was the wrong shape of answer: it is a number the user cannot check
    # and, on Morgan with 18 searchable parameters, one that leaves the optimiser
    # unable to take a single step. The arithmetic is short, so give the arithmetic.
    ap.add_argument("--passes", choices=("on", "off"), default=None,
                    help="after the search, try every other live control: flip each "
                         "switch, try each microphone, search each knob left alone, "
                         "and keep a change only if it is closer on the whole "
                         "excerpt and on each half of it (default: on with a "
                         "--probe-di on a renderer that repeats itself, which Morgan "
                         "does; off without a DI or with --enumerate). off is the "
                         "search alone")
    ap.add_argument("--budget", type=positive_int, default=None, metavar="RENDERS",
                    help="renders to spend. Default: with --passes on, the 300 the "
                         "search alone would get plus what trying every other control "
                         "costs, worked out from the template and printed; a number "
                         "given here is the total, and is refused with the number "
                         "needed if it cannot cover them. With --passes off, 300. "
                         "Some of it is fixed cost "
                         "that cannot be part-paid: 2 per searchable parameter plus 1 "
                         "for the screen, 1 for the template as it arrived, 2 per "
                         "--shortlist entry for the ±6 dB re-rank, and then the "
                         "optimiser needs at least one whole round (~12) on top. A "
                         "backend that does not repeat itself costs more: 4 more on "
                         "the screen and 8 rather than 2 per --shortlist entry, "
                         "because each score is the mean of 3 renders. On "
                         "Morgan that is about 70 before anything is searched, and a "
                         "run that could not afford a round says so and names the "
                         "number to raise this to")
    ap.add_argument("--budget-per-topology", action="store_true",
                    help="when --enumerate creates V topology variants, multiply "
                         "the total allowance to V × --budget so each keeps roughly "
                         "one-topology search depth. Shared screen/re-rank costs are "
                         "still charged once. Without this flag all variants share "
                         "one --budget")
    ap.add_argument("--shortlist", type=positive_int, default=3,
                    help="how many candidates to return (default: 3)")
    ap.add_argument("--renderer", default="synthetic", choices=RENDERERS,
                    help="which backend renders a candidate (default: synthetic)")
    ap.add_argument("--process-policy", choices=("reuse", "fresh"), default="reuse",
                    help="with --renderer swift: one render process for the run, or a "
                         "new one per render (default: reuse). Morgan does not need "
                         "fresh: every render gets a new plugin instance either way, "
                         "and fresh only takes longer")
    ap.add_argument("--enumerate", dest="enumerated", action="append", default=[],
                    metavar="PATH",
                    help="try every position of this switch or selector, each with "
                         "its own inner search — the cabinet, the microphone, the "
                         "amp, an effect on or off. Repeatable, and a product: two "
                         "two-state switches is four searches sharing the budget. "
                         "Without it every discrete control stays where the template "
                         "had it, which is what the run's caveat says. A variant "
                         "only searches the controls the template already had "
                         "active: what a switch turns on (a delay's time, another "
                         "amp's tone stack) keeps the template's values, so set "
                         "those in the template and run it as its own match "
                         "instead. Use --list-enumerable to see the paths")
    ap.add_argument("--list-enumerable", action="store_true",
                    help="print the switches and selectors --enumerate accepts for "
                         "this pack and amp, with how many positions each has, and "
                         "exit")
    ap.add_argument("--excerpt", type=nonnegative_float, default=None,
                    metavar="SECONDS",
                    help="measure a window of this length, chosen by broadband activity; "
                         "the exact start, end and selection policy are recorded "
                         "(default: 20, except paired_di uses all; 0 for all)")
    add_excerpt_start_arg(ap)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True,
                    help="where the store, the spec and the report are written")
    ap.add_argument("--run-id", default=None,
                    help="names this run in the store (default: the directory name "
                         "plus a timestamp)")
    ap.add_argument("--seed", type=int, default=0,
                    help="the optimiser's random seed, so a run repeats (default: 0)")
    ap.add_argument("--no-invert", action="store_true",
                    help="skip the calculated step and search from the template alone. "
                         "For measuring what the search contributes on its own")
    ap.add_argument("--search-without-di", action="store_true",
                    help="with no --probe-di, search through the noise-burst probe "
                         "anyway. Measured on 43 recordings per amp, with a score since "
                         "retired (unconfirmed by the judge), its calculated settings "
                         "ended further from the recording than the starting preset "
                         "as it is and its search no closer, so without this flag a "
                         "no-DI match against a recording refuses and says to keep "
                         "the template; it remains for benchmarks")
    return ap


SEARCH_ONLY_BUDGET = 300


def _passes_wanted(args) -> bool:
    """Whether this run is to try every live control, before the renderer is known."""
    if args.passes != "on":
        return args.passes is None and args.probe_di is not None and not args.enumerated
    if args.probe_di is None:
        die("--passes on needs a DI: what one switch does cannot be judged through the "
            "noise probe.\n  Give --probe-di, or drop --passes on.")
    if args.enumerated:
        die("--passes on tries every switch and microphone itself, one at a time, so it "
            "cannot be combined with --enumerate. Drop one of them.")
    return True


def main() -> None:
    args = build_parser().parse_args()
    command_started_at = time.monotonic()

    from analysis import require

    require("matching a preset")
    if args.search_without_di and args.probe_di is not None:
        die("--search-without-di is for a run with no --probe-di; drop one of them")
    if args.probe_di is None and args.reference_mode == "paired_di":
        die("--reference-mode paired_di needs the reference's own DI: pass it as "
            "--probe-di")
    if (args.probe_di is None and args.reference_mode != "probe"
            and not args.search_without_di and not args.list_enumerable):
        die(NO_DI_REFUSAL)
    passes_wanted = not args.list_enumerable and _passes_wanted(args)

    import numpy as np

    from analysis import io
    from analysis.compare import list_profiles, load_profile, unpaired_counterpart
    from analysis.fingerprint import fingerprint
    from match import invert, report, search
    from match import space as space_module
    from match.renderer import canonical_settings
    from match.store import Run, open_store

    if args.loss_profile not in list_profiles():
        die(f"unknown loss profile {args.loss_profile!r}. "
            f"Available: {', '.join(list_profiles())}")
    profile = load_profile(args.loss_profile)  # fail here rather than 200 renders in
    residual_weighted = float(
        profile.get("weights", {}).get("residual", 0.0) or 0.0
    ) > 0.0
    if residual_weighted and args.reference_mode != "paired_di":
        die(f"loss profile {args.loss_profile!r} weights a sample-for-sample "
            "waveform residual, but --reference-mode is "
            f"{args.reference_mode!r}. That term is only meaningful when "
            "--reference is a reamp of the exact --probe-di performance.\n"
            "  Use --reference-mode paired_di with that pair, or use "
            f"--loss-profile {unpaired_counterpart(args.loss_profile)} "
            "for a different performance.")
    excerpt_s = resolved_excerpt(args.excerpt, args.reference_mode)
    if residual_weighted and excerpt_s is not None:
        die("a paired waveform residual must compare the complete reamp and DI; "
            "--excerpt would mix excerpt-level features with a full-performance "
            "waveform score.\n  Omit --excerpt or pass --excerpt 0.")
    if residual_weighted and args.excerpt_start is not None:
        die("a paired waveform residual must compare the complete reamp and DI; "
            "--excerpt-start would score a window of one against all of the "
            "other.\n  Drop --excerpt-start for a paired run.")
    reject_excerpt_start_without_window(args.excerpt_start, excerpt_s)

    if args.pack is None:
        args.pack = _pack_of(args.template)
    _require_signal_paths(args.pack)

    signal_path_arg = None
    pairing_document = None
    if args.paired_provenance is not None:
        from match.pairing import read_pairing
        if args.reference_mode != "paired_di" or args.probe_di is None:
            die("--paired-provenance requires --reference-mode paired_di and --probe-di")
        pairing_document = read_pairing(args.paired_provenance)
    if args.amp is not None:
        try:
            signal_path_arg = invert.resolve_signal_path(args.pack, args.amp)
        except invert.InversionError as error:
            die(str(error))
    space = space_module.build(args.pack, amp=signal_path_arg)
    # Validate and load a real run's template before opening a renderer. Besides
    # avoiding needless Audio Unit startup, this preserves the more specific error
    # when a Morgan preset is accidentally paired with the Tone King pack.
    seed = template_name = None
    if not args.list_enumerable:
        seed, template_name = _seed_from_template(args.template, space, args.pack)
    if args.process_policy != "reuse" and args.renderer != "swift":
        die("--process-policy applies to the plugin renderer only; the synthetic "
            "chain has no instance to reuse.\n  Drop --process-policy, or use "
            "--renderer swift.")
    renderer = _renderer(args.renderer, args.pack, process_policy=args.process_policy)
    supported = renderer_paths(renderer)
    if supported is not None and not any(
        dimension.path in supported for dimension in space.dimensions
    ):
        close = getattr(renderer, "close", None)
        if close is not None:
            close()
        suggestion = (
            " Use --renderer swift for Tone King."
            if args.renderer != "swift" else ""
        )
        die(
            f"the {args.renderer} renderer supports no searchable controls for "
            f"pack {args.pack}; a match would render the same settings repeatedly."
            f"{suggestion}"
        )
    if args.list_enumerable:
        _print_enumerable(space, args.pack, signal_path_arg, supported=supported)
        close = getattr(renderer, "close", None)
        if close is not None:
            close()
        return
    # Asked for and possible: `search` refuses to compare single changes on a backend
    # that does not repeat itself, and says so in a caveat.
    passes = passes_wanted and bool(renderer.metadata().reproducible)
    if args.passes == "on" and not passes:
        close = getattr(renderer, "close", None)
        if close is not None:
            close()
        die(f"--passes on needs a renderer that gives the same sound for the same "
            f"settings, and {args.renderer} does not for pack {args.pack}: one change "
            f"could not be told from the renderer's own variation.\n"
            f"  Drop --passes on to run the search alone.")
    if args.budget is None and not passes:
        args.budget = SEARCH_ONLY_BUDGET
    switches, selectors = _enumerated(
        space, args.enumerated, None, args.shortlist, supported=supported,
        replicates=search.shortlist_replicates(renderer.metadata()))
    assert seed is not None and template_name is not None
    if signal_path_arg is not None:
        # ``--amp`` selects the path being matched, not merely the basis used after
        # the first render. Apply it before the template score and inversion probe
        # so both audio and calibration describe the same path.
        seed = invert.apply_to(
            seed,
            invert.signal_path_selection(args.pack, signal_path_arg),
            space,
        )
    template_values = dict(seed)
    template_path = args.template.expanduser().resolve()
    template_source = {
        "path": str(template_path),
        "sha256": hashlib.sha256(template_path.read_bytes()).hexdigest(),
    }
    effective_template = {
        "source": template_source,
        "settings": json.loads(canonical_settings(template_values)),
    }
    variant_count = len(search.topologies(
        space, seed, switches=switches, selectors=selectors))
    # None with the passes and no --budget: the total is worked out by the search.
    budget = (args.budget * variant_count
              if args.budget_per_topology and args.budget is not None else args.budget)

    reference = io.load(str(args.reference))
    target = fingerprint(reference, regime=args.reference_mode,
                         excerpt_s=excerpt_s,
                         excerpt_start_s=args.excerpt_start)
    unmeasurable = _unmeasurable(target, reference)
    if unmeasurable:
        die(unmeasurable)
    probe_di, probe_note = _probe(args.probe_di)

    pairing = _paired_reference(
        args, reference.samples, probe_di, renderer.metadata(), pairing_document,
    )

    run_id = args.run_id or f"{args.out_dir.name}-{time.strftime('%Y%m%d-%H%M%S')}"
    store = open_store(str(args.out_dir))
    metadata = renderer.metadata()
    outdated = _outdated_runs(store, metadata, args.pack)
    # Every render commits before the next one starts. Deterministic backends can
    # safely reuse those scores; a stateful backend records them for diagnosis but
    # must render again because another process/instance need not produce that score.
    if metadata.reproducible:
        interrupt_note = (
            f"Run the same command again: completed renders are served from the cache "
            f"and count against --budget as they did, so it ends where this run would "
            f"have — you lose the time since the last render, not the run."
        )
    else:
        interrupt_note = (
            "This renderer reports reproducible=false, so a resumed command must "
            "render again; the recorded trials remain available for diagnosis only."
        )
    on_interrupt(
        f"{args.out_dir / 'trials.sqlite3'} has every render made so far. "
        f"{interrupt_note}"
    )
    store.start_run(Run(
        run_id=run_id, pack=args.pack,
        template=str(template_path),
        reference_sha=target.source.get("sha256"), regime=args.reference_mode,
        loss_profile=args.loss_profile, budget=budget,
        renderer_id=metadata.renderer_id, plugin_version=metadata.plugin_version,
        notes=json.dumps({
            "schema": "tone-match-run-notes-v1",
            "probe_note": probe_note,
            "renderer": metadata.as_dict(),
            "effective_template": effective_template,
            "paired_reference": pairing,
        }, sort_keys=True, separators=(",", ":")),
    ))

    caveats = [probe_note] if probe_note else []
    if outdated:
        caveats.append(outdated)
    if args.reference_mode == "paired_di" and pairing is None:
        caveats.append(
            "paired_di was asserted without a paired-di-reference-1 sidecar, so "
            "the run cannot prove that the reference was rendered from this exact "
            "DI; blind export requires --allow-unpaired"
        )
    if args.budget_per_topology and variant_count > 1:
        caveats.append(
            f"--budget {args.budget} was multiplied by {variant_count} enumerated "
            f"topologies, so the total render allowance is {budget}; shared fixed "
            "costs are charged once, so per-topology search depth is approximate. "
            "Without --budget-per-topology they would share one budget"
        )
    # What the *measurement of the reference* could not establish. `Fingerprint.caveats()`
    # docstring is "everything a report has to say out loud about this measurement", and
    # `fingerprint.py` and `compare_audio.py` both call it — this script, the one that
    # spends an hour of renders on the answer, reimplemented one of its five clauses by
    # hand and dropped the other four. So a reference with no sustained note (distortion
    # character unmeasured), an uncertain reverb decay, or an undetected delay said so
    # under `compare_audio.py` and said nothing here.
    caveats.extend(target.caveats())
    if args.reference_mode == "mix":
        caveats.append(
            "the reference is a mix, so the spectrum includes the rest of the band "
            "and whatever the master chain did. Anything the guitar shares a band "
            "with — the snare, a synth pad — is being matched too"
        )
    if not metadata.reproducible:
        caveats.append(
            f"this backend does not repeat itself exactly: identical-state "
            f"observations have differed by up to {metadata.band_noise_db:.2f} dB in "
            f"one third-octave band. That maximum is provenance, not a scalar "
            f"candidate-score floor: the sensitivity screen repeats its own seed in "
            f"objective units, and a measured EQ basis uses its frequency-aligned "
            f"repeat spread"
        )

    # Renders made outside `search`, so the printed total is every render this command
    # caused rather than only the budgeted ones.
    extra: list = []
    evaluator = search.Evaluator(renderer, target, probe_di, space,
                                 profile=args.loss_profile, recipe=seed,
                                 reference_audio=(reference.samples
                                                  if residual_weighted else None))
    start_requested = search.shortlist_replicates(metadata)
    start_result = _replicated_start(evaluator, seed, start_requested)
    if start_result is None:
        die("the template rendered nothing comparable — a silent render, or no "
            "dimension this loss profile weights could be measured on both sides.\n"
            "  Check the reference is long enough to measure and that the renderer "
            "produces audio.")
    start = start_result.estimate
    start_observations = start_result.observations
    start_spread = start_result.spread
    if start_observations < start_requested:
        caveats.append(
            f"the starting template score averages {start_observations} of the "
            f"{start_requested} observations this backend calls for, because one "
            "or more renders produced no comparable objective; the before-and-after "
            "comparison starts from thinner evidence than requested"
        )

    dropped: list = []
    inversion_detail = None
    tremolo_renders = 0
    if args.no_invert:
        caveats.append("--no-invert was given, so nothing was calculated and the "
                       "search started from the template alone")
        calculated = None
        inverted_values = None
    else:
        settings = evaluator._settings(seed)
        printed, rendered = _render_and_measure(renderer, probe_di, settings, extra)
        amp = (signal_path_arg or space.amp_prefix(seed)
               or invert.selected_signal_path(args.pack, seed))
        if amp is None:
            # Two different problems, and one message told the wrong story for both.
            # `--pack toneking` with a Morgan template said "the template does not say
            # which amp is selected" about a template that says PR12, then advised
            # `--amp sw50r`, which is a Morgan amp and produces a second error.
            named, from_pack = _template_amp(args.template)
            if named is not None:
                belongs = (f" — it is a {from_pack} preset" if from_pack
                           and from_pack != args.pack else "")
                die(f"the template selects {named}, which is not an amp in pack "
                    f"{args.pack!r}{belongs}.\n"
                    f"  Pass --pack {from_pack or '<the plugin it is from>'}, or give "
                    f"a template from {args.pack!r}.")
            die("the template does not say which amp or channel is selected, and "
                "no --amp was given, so there is no way to tell which signal "
                "path's controls to invert.\n"
                "  Pass --amp with one of the pack's signal paths, or use a "
                "template whose selector is mapped by the pack.")
        calculated = invert.invert(target, printed, amp=amp, pack_id=args.pack,
                                   renderer=renderer, current_settings=seed,
                                   shared_di=_shared_di(reference, target, rendered,
                                                        probe_di, settings))
        tremolo_renders = invert.extra_renders(calculated)
        extra.extend([1] * tremolo_renders)
        inversion_detail = dict(calculated.detail)
        seed = invert.apply_to(seed, calculated.as_settings(), space)
        inverted_values = dict(seed)
        caveats.extend(calculated.caveats)
        # Values this backend cannot be driven with still reach the output spec, and
        # nothing said so. With the docstring's own PR12 template and the synthetic
        # renderer, 12 of the 16 calculated values — the entire nine-band EQ fit and
        # both its corners — were unsupported: filtered out of every render, so no
        # score in the report reflects them, and written into the spec regardless.
        dropped = calculated.dropped_for(renderer.parameter_specs())
        if dropped:
            caveats.append(
                f"{len(dropped)} of the calculated values are for controls this "
                f"backend does not model, so they were written into the spec but no "
                f"score here reflects them — they have not been heard, only "
                f"calculated: {', '.join(dropped[:5])}"
                + (f" and {len(dropped) - 5} more" if len(dropped) > 5 else "")
            )

    # The output level is trimmed to the reference only for a paired reamp
    # measured whole, where the DI is the reference's own performance and both
    # loudnesses cover the same notes. Through another passage or the noise probe a
    # loudness matched through the probe does not carry over, and an excerpt of the
    # reference is not the whole DI the candidates render
    # (docs/tone-matching-plan.md, "Trimming the output level after a search").
    level_path = (signal_path_arg or space.amp_prefix(seed)
                  or invert.selected_signal_path(args.pack, seed))
    level_control = (invert.output_gain_control(args.pack, level_path)
                     if level_path is not None else None)
    output_control = (level_control
                      if (args.probe_di is not None and args.reference_mode == "paired_di"
                          and excerpt_s is None and args.excerpt_start is None)
                      else None)
    # Without a DI the output level is set through a guitar after the search instead.
    output_control_for_level = level_control if args.probe_di is None else None

    # Validate the budget against the seed the screen will really see.  The
    # inversion can switch whole sections on and select a different amp, so doing
    # this against the template above overstated or understated the fixed cost.
    switches, selectors = _enumerated(
        space, args.enumerated, budget, args.shortlist,
        supported=supported, seed=seed,
        replicates=search.shortlist_replicates(metadata),
        budget_scale=(variant_count if args.budget_per_topology else 1),
        trim=output_control is not None)
    paired = args.reference_mode == "paired_di"
    if passes:
        need = search.passes_budget(renderer, space, seed, shortlist=args.shortlist,
                                    fallbacks=1, trim=output_control is not None,
                                    search_renders=search.SEARCH_RENDERS)
        print("\n".join(_budget_lines(need, budget)), flush=True)
    outside_to_come = args.shortlist

    def announce(plan) -> None:
        print("\n".join(_pace_lines(plan, outside_to_come)), flush=True)

    search_started_at = time.monotonic()
    result = search.search(renderer, target, probe_di, space, seed,
                           budget=budget, profile=args.loss_profile,
                           shortlist=args.shortlist, store=store, run_id=run_id,
                           fallbacks=[template_values],
                           switches=switches, selectors=selectors,
                           rng=np.random.default_rng(args.seed),
                           # A paired reamp's samples also give the passes its two
                           # halves and its echo times, whatever the profile weights.
                           reference_audio=(reference.samples if residual_weighted
                                            or (passes and paired) else None),
                           output_control=output_control,
                           passes=passes_wanted,
                           # Another performance has no half that matches a half of
                           # this DI, so each half is held to the whole reference.
                           half_targets=(None if paired or not passes
                                         else (target, target)),
                           on_budget=announce if passes else None)
    search_elapsed_s = time.monotonic() - search_started_at
    budget = result.budget
    caveats.extend(result.caveats)

    if not result.shortlist:
        die("no candidate produced a comparable render, so there is nothing to "
            f"write. See {args.out_dir / 'trials.sqlite3'} for what was tried.")

    # Without a DI every candidate was heard through the noise probe, and on four
    # of twenty amp recordings the search's answer then passed almost nothing of a
    # real guitar (docs/tone-matching-plan.md, "Without a DI, a match can silence
    # the guitar"). Hear the shortlist through a guitar before recommending any of
    # it — and before judging the recommendation against the template below.
    guitar_check = None
    if args.probe_di is None:
        guitar_check = _guitar_check(renderer, evaluator, template_values,
                                     result.shortlist)
        result.shortlist[:] = _passing_first(result.shortlist, guitar_check)

    # Nothing checked this, and on a near-perfect template it is the whole story: the
    # bundled PR12 preset matched against a render of itself scored 0.069, and the
    # pipeline handed back 0.408 while the report announced "-488% closer".
    if result.best.reference_score >= start.total:
        caveats.insert(0, _no_better(
            result.best.reference_score, start.total, budget,
            found_observations=result.best.by_level_observations.get(0.0, 1),
            started_observations=start_observations,
        ))

    # The caveat that says the headline was not searched for goes first, not ninth. A
    # reader who stops after two caveats must not stop above the one that says the
    # number they are reading came from the inversion and the screen's own probes.
    if result.unsearched and result.unsearched in caveats:
        caveats.insert(0, caveats.pop(caveats.index(result.unsearched)))

    # The level the search set through the noise probe does not carry over to a
    # guitar (docs/tone-matching-plan.md, "Setting a no-DI match's level through a
    # guitar"), so set each passing candidate's output gain through the synthetic
    # guitar the check just heard it through. After the judgment above, which is
    # about the search's own scores; each trimmed vector is scored again as its own
    # trial, so the spec, the summary and the trial store describe one preset.
    if guitar_check is not None and output_control_for_level is not None:
        # Scored into the run's own store, as the search's trials are, so a verdict
        # can bind to the trimmed preset.
        trim_scorer = search.Evaluator(renderer, target, probe_di, space,
                                       profile=args.loss_profile, store=store,
                                       run_id=run_id, recipe=seed,
                                       reference_audio=(reference.samples
                                                        if residual_weighted else None))
        result.shortlist[:] = _guitar_level_trim(
            renderer, trim_scorer, space, result.shortlist, guitar_check,
            (target.source or {}).get("lufs_i"), output_control_for_level)
        guitar_check["level_trim"]["scoring_renders"] = trim_scorer.renders
        guitar_check["renders"] += trim_scorer.renders
        # The judgment above used the search's own scores; the headline reports
        # the trimmed preset's. If the trim's probe-measured level term pushed that
        # past the template's, say so rather than print a negative "closer".
        if (result.best.reference_score >= start.total
                and not any(c.startswith("nothing beat the preset you started from")
                            for c in caveats)):
            caveats.insert(0, (
                f"after its level was set through a synthetic guitar, match-1 scored "
                f"{result.best.reference_score:.3f} against the starting preset's "
                f"{start.total:.3f}: the score's level term is measured through the "
                "noise probe, which that trim deliberately does not follow, and "
                "before the trim the search's best candidate did beat the starting "
                "preset. Judge it by ear against the starting preset"))

    if inverted_values is not None:
        # The calculated step came first; a row says so whatever was done afterwards.
        for path, _, _ in report._diff(template_values, inverted_values):
            row = result.coverage.get(path.lstrip("/"))
            if row is not None:
                row["calculated"] = True
    if guitar_check is not None:
        caveats[0:0] = _guitar_check_caveats(guitar_check)
        caveats.extend(_guitar_level_caveat(guitar_check))

    from packs.loader import load_pack

    caveats.extend(report.load_checks(
        load_pack(args.pack), _write_specs(args.out_dir, result, space, template_name)))
    _write_stage_specs(args.out_dir, result.snapshots if passes else (), space,
                       template_name)
    prints = {index: _render_fingerprint(renderer, probe_di,
                                         evaluator._settings(candidate.values), extra)
              for index, candidate in enumerate(result.shortlist)}
    # `seed` is the *post*-inversion vector and `start` the *pre*-inversion score, and
    # handing both to the report gave "the starting point" two meanings in one
    # document: the headline improved from the template while the shortlist's diff
    # column measured against the inverted seed, so a run that changed 16 controls
    # showed one. Both are the template now, which is what a reader means by it.
    shown = [dataclasses.replace(candidate, values=report.as_written(space, candidate.values))
             for candidate in result.shortlist]
    accounting = report.summarise(store, run_id, result)
    convergence = report.convergence_from(store, run_id)
    report_path = report.write_report(
        str(args.out_dir / "report.html"), run_id=run_id, target=target,
        shortlist=shown, caveats=caveats, seed=template_values,
        seed_objectives=start.objectives, fingerprints=prints,
        convergence=convergence, summary=accounting,
        frozen=result.frozen, searched=result.searched,
        movement=result.movement, floor=result.floor, silences=result.silences,
        unheard=dropped,
        profile=args.loss_profile,
        reference=str(args.reference.expanduser().resolve()),
        seed_observations=start_observations, seed_spread=start_spread,
        seed_objective_observations=start_result.objective_observations,
        seed_objective_spreads=start_result.objective_spreads,
        coverage=result.coverage, stages=result.stages,
    )
    outside = evaluator.renders + len(extra)
    outside_sources = {
        "template": evaluator.renders,
        "inversion_probe": 0 if args.no_invert else 1,
        "template_without_tremolo": tremolo_renders,
        "report_candidates": len(result.shortlist),
        "guitar_check": 0 if guitar_check is None else guitar_check["renders"],
    }
    outside += outside_sources["guitar_check"]
    checks = getattr(renderer, "check_renders", 0)
    command_elapsed_s = time.monotonic() - command_started_at
    command_accounting = {
        "total_renders": result.renders + outside,
        "budgeted_renders": result.renders,
        "outside_budget_renders": outside,
        "outside_budget_by_source": outside_sources,
        # On top of the total: renders that showed a silent setting to be the setting and not the plugin.
        "silence_check_renders": checks,
        "elapsed_s": command_elapsed_s,
    }
    summary_path = report.write_summary(
        str(args.out_dir / "summary.json"), run_id=run_id, target=target,
        shortlist=shown, caveats=caveats, seed=template_values,
        seed_objectives=start.objectives, fingerprints=prints,
        seed_observations=start_observations, seed_spread=start_spread,
        seed_trial_score=start_result.trial.total,
        seed_trial_objectives=start_result.trial.objectives,
        seed_objective_observations=start_result.objective_observations,
        seed_objective_spreads=start_result.objective_spreads,
        inverted_seed=inverted_values, inversion_detail=inversion_detail,
        unheard=dropped,
        searched=result.searched, frozen=result.frozen,
        movement=result.movement, floor=result.floor,
        floor_observations=result.floor_observations,
        silences=result.silences,
        profile=args.loss_profile,
        reference=str(args.reference.expanduser().resolve()), pack=args.pack,
        renderer=metadata.as_dict(), budget=budget, accounting=accounting,
        level_trims=result.level_trims,
        elapsed_s=search_elapsed_s, command_accounting=command_accounting,
        out_dir=str(args.out_dir), template_source=template_source,
        search_seed=seed, reference_pairing=pairing, guitar_check=guitar_check,
        passes=passes, budget_parts=result.budget_parts, stages=result.stages,
        snapshots=result.snapshots, coverage=result.coverage,
        decisions=result.decisions,
    )
    store.close()

    best = result.shortlist[0]
    print(f"run {run_id}")
    # Wall clock, not `result.wall_ms`, which is render time only — it said "4s" for a
    # run that took 16, and it is the number a person multiplies to decide whether
    # --budget 300 is worth starting before lunch. The render share is still shown,
    # because the gap between them is what says whether more budget or a faster
    # backend is the thing that would help.
    # Every render this command caused, not only the budgeted ones. `result.renders`
    # counts what the search spent; the template's own render, an optional inversion
    # probe and one per shortlisted candidate for the report happen outside it.
    print(f"  {result.renders + outside} renders in {command_elapsed_s:.0f}s "
          f"({result.wall_ms / 1000:.0f}s of it inside the search)"
          + (f", plus {result.cache_hits} answered from the cache (they count against the "
             f"budget too)" if result.cache_hits else ""))
    outside_sources = "the template, "
    if not args.no_invert:
        outside_sources += "the inversion's probe and "
    if tremolo_renders:
        outside_sources += "the template with its tremolo off and "
    outside_sources += "one per shortlisted candidate for the report"
    if guitar_check is not None:
        outside_sources += (f", and {guitar_check['renders']} for the guitar check "
                            "(the template and each candidate, then two for each "
                            "level trim: its check and its score)")
    print(f"  {result.renders} of them against the {budget}-render budget; "
          f"{outside} outside it — {outside_sources}")
    if checks:
        print(f"  {checks} more, not in these counts, checked that a setting without sound is silent "
              "and the plugin is not down")
    worst = ""
    # The reference-level estimate rather than the one render the search made: on a
    # stateful backend "it holds up" was decided by comparing a mean against a single
    # observation of the same settings, and could say so while the mean was worse.
    reached = best.reference_score
    if best.worst_level is not None and best.worst_level > reached + 5e-4:
        worst = f", {best.worst_level:.3f} at worst across ±6 dB of input level"
    elif best.worst_level is not None:
        worst = ", and it holds up across ±6 dB of input level"
    averaged = best.by_level_observations.get(0.0, 1)
    if averaged > 1 or start_observations > 1:
        worst += (f" (candidate mean of {averaged} renders; starting score mean "
                  f"of {start_observations})")
    print(f"  distance to the reference {start.total:.3f} -> {reached:.3f}{worst}")
    excerpt = target.source
    if "excerpt_start_s" in excerpt and "excerpt_end_s" in excerpt:
        print(f"  reference excerpt {excerpt['excerpt_start_s']:.6f}–"
              f"{excerpt['excerpt_end_s']:.6f} s of "
              f"{excerpt['source_duration_s']:.6f} s "
              f"({excerpt['excerpt_policy'].replace('_', ' ')})")
    print(f"  {len(result.searched)} parameters searched, "
          f"{len(result.frozen)} frozen by the screen"
          + (", then every live control tried" if passes else ""))
    for stage in result.stages if passes else ():
        print(f"    {stage['name']}: {stage['renders']} renders"
              + ("" if stage["score"] is None else f", best {stage['score']:.3f}"))
    print(f"  spec:   {args.out_dir / 'match-1.json'}")
    print(f"  report: {report_path}")
    print(f"  summary: {summary_path}")
    if passes:
        print(f"  the settings after each stage: "
              f"{', '.join(report.stage_spec(s) for s in result.snapshots)}")
        print()
        print("\n".join(report.coverage_lines(result.coverage)))
    print("\nto hear it:")
    # Quoted, like the audition hint below: a preset in the plugin's own User
    # folder has spaces in its path, and the unquoted line failed when pasted.
    print(f"  python3 scripts/apply_spec.py --template "
          f"{shlex.quote(str(args.template))} \\")
    print(f"    --spec {shlex.quote(str(args.out_dir / 'match-1.json'))} \\")
    print(f"    --out {shlex.quote(str(args.out_dir / 'match-1.xml'))}")
    if (args.probe_di is not None and args.reference_mode == "paired_di"
            and pairing is not None):
        print("\nto audition it blind against the starting template:")
        print("  python3 scripts/export_match_audition.py \\")
        print(f"    --run-dir {shlex.quote(str(args.out_dir))} --candidate 1 \\")
        print(f"    --probe-di {shlex.quote(str(args.probe_di))} \\")
        print(f"    --renderer {args.renderer}")
    if caveats:
        print(f"\n{len(caveats)} caveats — read them before trusting the number "
              f"above:")
        for text in caveats:
            print(f"  - {text}")


# --- the pieces -------------------------------------------------------------


def _unmeasurable(target, audio) -> Optional[str]:
    """Why this reference cannot be matched, if it cannot be.

    Nothing checked the reference side, and the asymmetry showed: `Evaluator` is
    careful about `rendered.silent` while three seconds of digital silence went all
    the way through to a report headed "2.096 … 42% closer". `fingerprint` returns
    sentinel floors for silence — every band at −300 dB, every percentile at −240 —
    rather than `None`, so `timbre` and `dynamics` were "measured" against nothing and
    the whole run matched a number to a floor.

    The house rule is that a measurement that could not be made says so. Here it has
    to be checked before the run rather than after it: matching against silence is not
    a caveat, it is an hour of renders for an answer that means nothing.
    """
    source = (getattr(target, "source", {}) or {})
    seconds = source.get("duration_s")
    if seconds is None:
        seconds = getattr(audio, "duration_s", 0.0)
        if callable(seconds):
            seconds = seconds()
    if float(seconds) < MINIMUM_REFERENCE_S:
        selected = "selected reference excerpt" if (
            source.get("source_duration_s") is not None
            and float(source["source_duration_s"]) > float(seconds)
        ) else "reference"
        return (f"the {selected} is {float(seconds):.2f} s long, and nothing "
                f"playing-invariant can be measured from less than "
                f"{MINIMUM_REFERENCE_S:.0f} s.\n"
                f"  Give it a longer excerpt — a few seconds of the actual part is "
                f"enough, and --excerpt trims a long file.")
    bands = (getattr(target, "spectrum", {}) or {}).get("band_db") or []
    if bands and max(bands) < SILENCE_FLOOR_DB:
        return (f"the reference measures below {SILENCE_FLOOR_DB:.0f} dB in every "
                f"band, which means it is silent.\n"
                f"  Check the file plays, and that it is the guitar rather than an "
                f"empty channel of the session.")
    if (getattr(target, "source", {}) or {}).get("lufs_i") is None:
        return ("the reference has no measurable loudness, so there is nothing to "
                "match its level against.\n"
                "  It is probably too short or effectively silent; a few seconds of "
                "the actual part is enough.")
    return None


def _replicated_start(evaluator, values, requested: int):
    """The template score on the same evidence used for the published winner.

    A stateful backend makes one score a sample. The shortlist already averages
    three observations before a person reads it; doing less for the template makes
    the before-and-after verdict depend on which side drew the lucky render.
    Failed observations do not erase comparable ones, matching the benchmark's
    final-score contract.
    """
    from match.search import Candidate

    samples = []
    for _ in range(max(1, int(requested))):
        scored = evaluator.evaluate(values)
        if scored.objectives:
            samples.append(scored)
    if not samples:
        return None

    names = set().union(*(sample.objectives for sample in samples))
    values_by_objective = {
        name: [sample.objectives[name] for sample in samples
               if name in sample.objectives]
        for name in names
    }
    objectives = {
        name: sum(values) / len(values)
        for name, values in values_by_objective.items()
    }
    objective_observations = {
        name: len(values) for name, values in values_by_objective.items()
    }
    objective_spreads = {
        name: (max(values) - min(values) if len(values) > 1 else None)
        for name, values in values_by_objective.items()
    }
    totals = [sample.total for sample in samples]
    total = sum(totals) / len(totals)
    objectives["total"] = total
    candidate = Candidate(
        values=dict(values), objectives=objectives, total=total,
        trial_id=samples[0].trial_id)
    spread = max(totals) - min(totals) if len(totals) > 1 else None
    return _ReplicatedStart(
        estimate=candidate,
        trial=samples[0],
        observations=len(samples),
        spread=spread,
        objective_observations=objective_observations,
        objective_spreads=objective_spreads,
    )


GUITAR_CHECK_LUFS = -24.0      # a played DI's level, between the DIs measured so far
GUITAR_CHECK_DROP_DB = 20.0    # quieter than the template by this much fails


def _guitar_check(renderer, evaluator, template_values, shortlist) -> Dict:
    """Does each shortlisted answer still pass a guitar?

    A no-DI search hears every candidate through a noise probe far louder than a
    guitar DI, and it can take a gain stage almost to zero and make the level up
    elsewhere: through a real guitar four such answers of twenty played 24 and 41
    dB under the preset they started from or had no measurable loudness, while
    every answer that passed its own DI played within 18 dB of it
    (docs/tone-matching-plan.md, "Without a DI, a match can silence the guitar";
    SW50R, one template, in-sample). So render the template and each candidate
    through the synthetic strummed guitar at a DI's loudness, and fail a candidate
    with no measurable loudness there or GUITAR_CHECK_DROP_DB under the template.
    A render that errors is recorded and judged neither way.
    """
    from analysis import io
    from analysis.probes import synthetic_guitar
    from match.renderer import PluginFault, RenderError

    signal = synthetic_guitar(seconds=6.0, seed=13, target_lufs=GUITAR_CHECK_LUFS)

    def lufs(values):
        """(loudness or None, error or None)."""
        try:
            rendered = renderer.render(signal, evaluator._settings(values))
        except PluginFault:
            raise
        except (RenderError, ValueError) as error:
            return None, str(error)
        if getattr(rendered, "silent", False):
            return None, None
        return io.loudness_lufs(io.from_samples(rendered.audio,
                                                rendered.metadata.sample_rate)), None

    template, template_error = lufs(template_values)
    rows = []
    for rank, candidate in enumerate(shortlist, start=1):
        level, error = lufs(candidate.values)
        drop = None if level is None or template is None else level - template
        judged = template is not None and error is None
        row = {"search_rank": rank,
               "lufs": None if level is None else round(level, 2),
               "vs_template_db": None if drop is None else round(drop, 2),
               "passes": (None if not judged else
                          level is not None and drop > -GUITAR_CHECK_DROP_DB)}
        if error is not None:
            row["error"] = error
        rows.append(row)
    check = {"signal": {"kind": "analysis.probes.synthetic_guitar", "seconds": 6.0,
                        "seed": 13, "lufs": GUITAR_CHECK_LUFS},
             "fails_below_template_db": GUITAR_CHECK_DROP_DB,
             "template_lufs": None if template is None else round(template, 2),
             "candidates": rows, "renders": 1 + len(shortlist)}
    if template_error is not None:
        check["template_error"] = template_error
    # Where each row ends up once failures move to the end: its match-N file.
    order = _passing_first(list(range(1, len(rows) + 1)), check)
    for row in rows:
        row["match"] = order.index(row["search_rank"]) + 1
    return check


GUITAR_LEVEL_LANDING_DB = 1.0   # a trim that lands further off than this is reported


def _guitar_level_trim(renderer, evaluator, space, shortlist, check,
                       target_lufs, control) -> list:
    """Each passing candidate's output gain, set so it plays at the reference's
    loudness through the guitar check's synthetic guitar.

    Without a DI the search matched loudness through a noise probe, which does not
    carry over to a guitar: the answers that pass the guitar check played 7.0 to
    22.1 LU over their recordings through their own DIs, and set this way the same
    answers would have played 2.2 to 9.3 over, the rest being how a real DI differs
    from the synthetic one (docs/tone-matching-plan.md, "Setting a no-DI match's
    level through a guitar"). The output gain is a gain after the amp, so the
    loudness gap is the change it needs.

    Each trim is checked twice: once through the synthetic guitar, where one that
    lands more than GUITAR_LEVEL_LANDING_DB off is reported; then scored through
    the evaluator as a trial of its own, so the spec, the summary and the trial
    store describe the same preset. That score's `level` term is measured through
    the noise probe, which this trim deliberately does not follow.
    `check["level_trim"]` records every step. Failed or unjudged candidates, and
    any the evaluator could not score, are left as they were.

    A trimmed render that is silent or has no measurable loudness keeps the
    candidate's values, but the candidate fails the guitar check after all and
    moves behind those that pass, ahead of any the check failed before the trim
    (each group keeps its order): its gain stages sit at a cliff. The one such
    answer in 129 development matches played through its own DI at a peak of
    1.4e-4, although it had passed the check as searched (docs/tone-matching-plan.md,
    "The no-DI starting point").
    """
    from analysis import io
    from analysis.probes import synthetic_guitar
    from match.renderer import PluginFault, RenderError
    from match.search import _dimension, _get
    from match.space import _spellings

    records = []
    check["level_trim"] = {"control": control, "target_lufs": target_lufs,
                           "landing_tolerance_db": GUITAR_LEVEL_LANDING_DB,
                           "records": records}
    if target_lufs is None:
        check["level_trim"]["reason"] = "the reference has no integrated loudness"
        return list(shortlist)
    signal = synthetic_guitar(**{k: check["signal"][k] for k in ("seconds", "seed")},
                              target_lufs=check["signal"]["lufs"])
    dimension = _dimension(space, control)
    low, high = dimension.bounds()
    key = (dimension.module, dimension.key)
    rows = {row["match"]: row for row in check["candidates"]}
    trimmed = []
    for match, candidate in enumerate(shortlist, start=1):
        row = rows[match]
        record = {"match": match, "applied": False}
        records.append(record)
        current = _get(candidate.values, dimension)
        if row["passes"] is not True or row["lufs"] is None or current is None:
            record["reason"] = ("it failed the guitar check" if row["passes"] is False
                                else "the guitar check could not judge it"
                                if row["passes"] is None or row["lufs"] is None
                                else f"it does not set {control}")
            trimmed.append(candidate)
            continue
        gap = float(target_lufs) - float(row["lufs"])
        value = dimension.quantise(min(max(float(current) + gap, float(low)), float(high)))
        values = {k: v for k, v in candidate.values.items()
                  if k != key and k not in set(_spellings(key))}
        values[key] = value
        record.update(gap_db=round(gap, 2), before=float(current), after=float(value),
                      clamped=abs(float(current) + gap - float(value)) > 0.5)
        check["renders"] += 1
        try:
            rendered = renderer.render(signal, evaluator._settings(values))
            after = (None if getattr(rendered, "silent", False) else
                     io.loudness_lufs(io.from_samples(rendered.audio,
                                                      rendered.metadata.sample_rate)))
        except PluginFault:
            raise
        except (RenderError, ValueError) as error:
            record["reason"] = f"the checking render failed: {error}"
            trimmed.append(candidate)
            continue
        if after is None:
            record["reason"] = "the trimmed candidate had no measurable loudness"
            row.update(passes=False, failed_by="level_trim",
                       trim_gap_db=round(gap, 2))
            trimmed.append(candidate)
            continue
        record.update(lufs_after=round(after, 2),
                      residual_db=round(after - float(target_lufs), 2))
        scored = evaluator.evaluate(values)
        if not scored.objectives:
            record["reason"] = f"the trimmed candidate could not be scored: {scored.error}"
            trimmed.append(candidate)
            continue
        record.update(applied=True, trial_before=candidate.trial_id,
                      trial_after=scored.trial_id, total_before=round(candidate.total, 4),
                      total_after=round(scored.total, 4))
        trimmed.append(scored)
    if any(row.get("failed_by") == "level_trim" for row in rows.values()):
        # Failures go behind the candidates that pass, as `_passing_first` put the
        # check's own; every match number moves with its candidate.
        order = ([m for m in sorted(rows) if rows[m]["passes"] is not False]
                 + [m for m in sorted(rows) if rows[m]["passes"] is False])
        renumber = {old: new for new, old in enumerate(order, start=1)}
        trimmed = [trimmed[old - 1] for old in order]
        for row in check["candidates"]:
            row["match"] = renumber[row["match"]]
        for record in records:
            record["match"] = renumber[record["match"]]
        records.sort(key=lambda record: record["match"])
    return trimmed


def _guitar_level_caveat(check) -> List[str]:
    trim = check.get("level_trim") or {}
    records = trim.get("records", [])
    applied = [r for r in records if r["applied"]]
    kept = [r for r in records if not r["applied"]]
    if not applied and not kept:
        return []
    caveats = []
    silenced = [row for row in check["candidates"] if row.get("failed_by") == "level_trim"]
    if applied:
        clamped = [r["match"] for r in applied if r["clamped"]]
        missed = [r for r in applied if not r["clamped"]
                  and abs(r["residual_db"]) > trim["landing_tolerance_db"]]
        caveats.append(
            f"without a DI, the output gain ({trim['control']}) of "
            + ", ".join(f"match-{r['match']}" for r in applied)
            + " was set so each plays at the reference's loudness through a synthetic "
              "guitar at a DI's level, not through the noise probe the search heard; "
              "with a real guitar expect it to play a few dB loud (a median of 4 LU, "
              "3 under to 11 over, on 43 SW50R amp recordings), and on a full mix it "
              "matches the whole mix's loudness, not the guitar's. Their scores are of "
              "the trimmed presets, with a level term measured through the noise "
              "probe; the ±6 dB figures and the shortlist's order are from before the "
              "trim" + (", except that a candidate the trim silenced moved to the end"
                        if silenced else "")
            + ", and the trims are the last points of the convergence chart"
            + (f". On {', '.join(f'match-{m}' for m in clamped)} the control ran out "
               "of range, so the level is not reached" if clamped else "")
            + ("" if not missed else
               ". " + ", ".join(f"match-{r['match']} landed {r['residual_db']:+.1f} dB "
                                 "from the target" for r in missed)
               + ", so a stage after the output gain is not linear there"))
    if kept:
        caveats.append("the output gain of "
                       + ", ".join(f"match-{r['match']} ({r['reason']})" for r in kept)
                       + " was left as the search set it through the noise probe")
    return caveats


def _passing_first(shortlist, check) -> list:
    """The shortlist with every candidate that failed moved behind those that did not."""
    failed = {row["search_rank"] for row in check["candidates"] if row["passes"] is False}
    return ([c for rank, c in enumerate(shortlist, 1) if rank not in failed]
            + [c for rank, c in enumerate(shortlist, 1) if rank in failed])


def _guitar_check_caveats(check) -> List[str]:
    rows = check["candidates"]
    caveats = []
    errors = [row for row in rows if row.get("error")]
    if errors or check.get("template_error"):
        caveats.append("the guitar check could not render "
                       + ("the preset you started from" if check.get("template_error")
                          else ", ".join(f"match-{row['match']}" for row in errors))
                       + ", so it judged nothing there — confirm the answer plays "
                         "with your own guitar")
    if check["template_lufs"] is None and not check.get("template_error"):
        caveats.append("the guitar check could not run: the preset you started from "
                       "has no measurable loudness through a synthetic guitar, so "
                       "nothing was compared with it — confirm the answer plays with "
                       "your own guitar")
    failed = [row for row in rows if row["passes"] is False]
    if not failed:
        return caveats

    def how(row):
        if row.get("failed_by") == "level_trim":
            return (f"lost all measurable loudness when its output gain moved "
                    f"{row['trim_gap_db']:+.1f} dB to set its level")
        return ("had no measurable loudness" if row["lufs"] is None else
                f"was {-row['vs_template_db']:.0f} dB under the preset you started from")
    listed = "; ".join(f"match-{row['match']} (the search's choice "
                       f"{row['search_rank']}) {how(row)}" for row in failed)
    judged = [row for row in rows if row["passes"] is not None]
    if len(failed) == len(judged):
        caveats.insert(0, f"every shortlisted candidate failed the guitar check — "
                          f"{listed} — through a synthetic guitar at a DI's level. "
                          "Without a DI the search can turn a gain stage almost off; "
                          "do not use these without hearing them with your own "
                          "guitar, and prefer the preset you started from")
    else:
        caveats.insert(0, f"{len(failed)} of {len(rows)} shortlisted candidates failed "
                          f"the guitar check and were moved to the end — {listed} — "
                          "through a synthetic guitar at a DI's level: without a DI "
                          "the search can turn a gain stage almost off. match-1 is "
                          "the best candidate that did not fail")
    return caveats


def _no_better(found: float, started: float, budget: int,
               found_observations: int = 1,
               started_observations: int = 1) -> str:
    """The caveat for a run that did not improve on what it was given.

    Decided on the same number the rest of the run reports — the candidate's
    reference-level estimate. Deciding on the single search render while the summary
    line printed the replicated mean let one run say "nothing beat the preset you
    started from" beside a line showing it had, which is worse than either number
    alone.

    Both sides use the best evidence the backend calls for. If a failed render left
    one side thinner, the caveat says so instead of presenting unequal sample counts
    as the same kind of estimate.
    """
    against = (
        f" The candidate averages {found_observations} observations and the "
        f"template {started_observations}, so the comparison rests on unequal "
        f"evidence." if found_observations != started_observations else ""
    )
    return (f"nothing beat the preset you started from: it scored {started:.3f} and "
            f"the best candidate {found:.3f}, so the spec below is not an "
            f"improvement. Either the template is already close and the search is "
            f"moving inside its own noise, or {budget} renders was not enough to "
            f"recover from what the calculated step did. Keep your template."
            + against)


def _paired_reference(args, reference_samples, probe_samples, metadata, document=None):
    """Validate and compact one paired-di-reference-1 sidecar."""
    path = args.paired_provenance
    if path is None:
        return None
    if args.reference_mode != "paired_di":
        die("--paired-provenance is meaningful only with --reference-mode paired_di")
    if args.probe_di is None:
        die("--paired-provenance requires the exact --probe-di it records")
    provenance = path.expanduser().resolve()
    from match.pairing import read_pairing, same_renderer, validate_pairing
    if document is None:
        document = read_pairing(provenance)
    validate_pairing(document)

    from match.renderer import _hash_audio

    reference_path = args.reference.expanduser().resolve()
    probe_path = args.probe_di.expanduser().resolve()
    recorded_reference = document.get("reference") or {}
    recorded_probe = document.get("probe_di") or {}
    if pathlib.Path(str(recorded_reference.get("path", ""))).resolve() != reference_path:
        die("--reference is not the file named by --paired-provenance")
    if pathlib.Path(str(recorded_probe.get("path", ""))).resolve() != probe_path:
        die("--probe-di is not the file named by --paired-provenance")
    reference_sha = hashlib.sha256(reference_path.read_bytes()).hexdigest()
    probe_sha = hashlib.sha256(probe_path.read_bytes()).hexdigest()
    if recorded_reference.get("sha256") != reference_sha:
        die("--reference no longer matches its paired provenance")
    if recorded_probe.get("sha256") != probe_sha:
        die("--probe-di no longer matches its paired provenance")
    if recorded_reference.get("audio_sha256") != _hash_audio(reference_samples):
        die("decoded --reference audio no longer matches its paired provenance")
    if recorded_probe.get("audio_sha256") != _hash_audio(probe_samples):
        die("decoded --probe-di audio no longer matches its paired provenance")
    if document.get("pack") != args.pack:
        die("--paired-provenance was rendered with a different plugin pack")
    recorded_renderer = document.get("renderer") or {}
    if not same_renderer(recorded_renderer, metadata.as_dict()):
        from match.preroll import predates_isolate, predates_preroll
        from match.renderer_offline import PREDATES_OFFLINE, predates_offline

        if predates_offline(recorded_renderer, metadata.as_dict()):
            die(f"--paired-provenance was rendered {PREDATES_OFFLINE}. Render the paired "
                "reference again with scripts/render_paired_reference.py")
        if predates_isolate(recorded_renderer, metadata.as_dict()):
            die("--paired-provenance was rendered before Morgan renders started "
                "isolating each state write (a reused process carried the previous "
                "render into the next); the plugin did not change. Render the paired "
                "reference again")
        if predates_preroll(recorded_renderer, metadata.as_dict()):
            die("--paired-provenance was rendered before Tone King renders started "
                "with a silent pre-roll (its opening was muted); render the paired "
                "reference again")
        die("the current renderer/plugin build differs from --paired-provenance")
    return {
        "schema": "paired-di-reference-1",
        "path": str(provenance),
        "sha256": hashlib.sha256(provenance.read_bytes()).hexdigest(),
        "preset": document.get("preset"),
        "probe_di": recorded_probe,
        "reference": recorded_reference,
        "renderer": recorded_renderer,
    }


def _outdated_runs(store, metadata, pack_id: str) -> Optional[str]:
    """What to say about this folder's runs from Morgan's old renderer, or None.

    Their scores are never served: the renderer's build is in every cache key."""
    from match.renderer_offline import PREDATES_OFFLINE, predates_offline

    names = []
    for run in store.runs():
        if run.pack not in (None, pack_id):     # another plugin, whatever its version says
            continue
        try:
            recorded = json.loads(run.notes or "null")
        except json.JSONDecodeError:            # an early run's notes are plain text
            recorded = None
        recorded = recorded.get("renderer") if isinstance(recorded, dict) else None
        recorded = recorded or {"renderer_id": run.renderer_id,
                                "plugin_version": run.plugin_version}
        if predates_offline(recorded, metadata.as_dict()):
            names.append(run.run_id)
    if not names:
        return None
    return (f"this folder also holds runs scored {PREDATES_OFFLINE}: {', '.join(names)}. "
            "None of their scores is used here, and they do not compare with this run's; "
            "rerun a match to compare it")


def _renderer(name: str, pack_id: str = "morgan", process_policy: str = "reuse"):
    """The backend by name: the installed Audio Unit (`swift`) or the synthetic chain."""
    if name == "synthetic":
        from match.renderer_synth import SyntheticRenderer

        return SyntheticRenderer()
    if name == "swift":
        from match.renderer import RenderError
        from match.renderer_offline import match_renderer
        from packs.loader import load_pack

        retired = load_pack(pack_id).retired
        if retired:
            die(f"{load_pack(pack_id).display_name} is retired: nothing renders it any more, "
                f"so it cannot be matched against the plugin.\n  {retired['note']}")

        renderer = match_renderer(pack_id, process_policy)
        try:
            # Instantiating here rather than at the first render: the plugin is
            # the one thing that can be missing, unlicensed or a different
            # version, and finding that out after the reference has been measured
            # wastes the part of the run a person is waiting through.
            renderer.metadata()
        except RenderError as e:
            renderer.close()
            die(f"{e}\n"
                f"  This backend needs macOS with the plugin licensed and "
                f"installed, and swiftc from the Xcode command line tools.")
        if pack_id == "toneking":
            # A fresh Tone King process is muted for its first ~0.4-0.9 s (audit
            # D-M1), which would cut the opening of every scoring render.
            from match.preroll import PrerolledRenderer

            return PrerolledRenderer(renderer)
        return renderer
    die(f"unknown renderer {name!r}: use swift for the real plugin, or synthetic, "
        f"a Python approximation of the chain's topology")


def _require_signal_paths(pack_id: str) -> None:
    """Stop before anything renders on a pack read and edited, but never measured."""
    from packs.calibration import CalibrationError, signal_paths
    from packs.loader import load_pack

    pack = load_pack(pack_id)
    try:
        signal_paths(pack)
    except CalibrationError as e:
        # A declaration that is there and wrong says so; a pack with none is unmeasured,
        # whatever else its calibration holds (Tone King X's warm-up, say).
        if (pack.calibration or {}).get("signal_paths") is not None or pack.amp_modules:
            die(str(e))
        die(f"{pack.display_name} is not measured yet: match needs its signal paths, "
            f"which nobody has measured on this plugin.\n"
            f"  generate and edit work on it; match does not, for now.")


def _pack_of(template: pathlib.Path) -> str:
    """The pack a template's own header names.

    Read from the header, as show.py and apply_spec.py do, so a Tone King template
    needs no `--pack toneking`. A file that names no known pack falls back to Morgan, so `_seed_from_template`
    refuses it with the sentence written for that case.
    """
    from format.parser import parse_file
    from format.structured import build as build_preset
    from packs.loader import detect_pack

    detected = detect_pack(build_preset(parse_file(str(template.expanduser()))).file_header)
    return detected.pack_id if detected is not None else "morgan"


def _seed_from_template(path: pathlib.Path, space, pack_id: str):
    """The template's values as the search's starting point and its prior.

    Read through `format.structured` and translated to human values, so the seed
    is what the preset actually says rather than what a recipe would have set. A
    parameter the template has and the space does not is skipped; the space's
    exclusions are deliberate and re-admitting them here would undo them.

    A file that is not a preset for this pack is refused here rather than tolerated.
    `parse_file` reads anything and `build_preset` yields zero parameters, so
    tolerated, `--template pyproject.toml` would search from an empty seed, spend the
    whole budget, write a report with a distance in it, and then print an
    `apply_spec.py` command that refuses the very file it had been given.
    """
    from format.parser import parse_file
    from format.structured import build as build_preset
    from format.translate import from_binary
    from packs.loader import detect_pack, list_packs, load_pack

    pack = load_pack(pack_id)
    preset = build_preset(parse_file(str(path)))
    detected = detect_pack(preset.file_header)
    if detected is None:
        die(f"{path} does not look like a plugin preset: it identifies itself as "
            f"{preset.file_header!r}, which is not a pack this tool knows.\n"
            f"  Known packs: {', '.join(list_packs()) or 'none'}.\n"
            f"  --template takes a preset to start from, exported from the plugin.")
    if detected.pack_id != pack_id:
        named, from_pack = _template_amp(path)
        selection = f" and selects {named}" if named is not None else ""
        die(
            f"{path} is a {detected.pack_id} preset{selection}, not a preset for "
            f"pack {pack_id!r}.\n"
            f"  Pass --pack {from_pack or detected.pack_id}, or give a template "
            f"from {pack_id!r}."
        )
    from packs import layout

    # In the pack's control names whichever edition's layout the file is in: an X
    # template's one `cabStereo` reads as both per-side switches (packs/layout.py),
    # so the seed scored is the state apply_spec writes back.
    stored = dict(layout.canonical_items(pack, [
        (layout.path_of(*key), parameter.value) for key, parameter in preset.by_path.items()]))
    values = {}
    for dimension in space.dimensions:
        value = stored.get(layout.path_of(dimension.module, dimension.key))
        if value is None:
            continue
        # ParamSpec.path omits the leading slash for top-level controls, while
        # Pack.parameters uses `/key` as its canonical key. Morgan hid this bug:
        # most of its controls are module-scoped and selectedAmp has a fallback
        # below. Tone King's whole writable surface is top-level, so its template
        # seed was empty and every run rendered the plugin's boot state instead.
        canonical = (f"{dimension.module}/{dimension.key}"
                     if dimension.module else f"/{dimension.key}")
        spec = pack.parameters.get(canonical)
        if spec is None:
            continue
        try:
            values[(dimension.module, dimension.key)] = from_binary(
                spec.kind, value, spec.unit)
        except (ValueError, TypeError):
            # A value the translation layer will not read is a value this run must
            # not invent one for. Left out, so `active()` treats it as unstated.
            continue
    selected = preset.by_path.get(("", "selectedAmp"))
    if selected is not None:
        values[("", "selectedAmp")] = selected.value
    return values, preset.preset_name or path.stem


def _template_amp(template: pathlib.Path):
    """The amp this template selects and the pack it belongs to, for the message.

    Named rather than numbered: the raw value is a stored index, and telling somebody
    their template "selects '1'" is telling them nothing. The template's own file
    header says which plugin wrote it, so the message can say "it is a morgan preset"
    rather than leaving them to work out why their amp is not there.
    """
    from format.parser import parse_file
    from format.structured import build as build_preset
    from packs.loader import detect_pack

    preset = build_preset(parse_file(str(template)))
    parameter = preset.by_path.get(("", "selectedAmp"))
    if parameter is None:
        return None, None
    own = detect_pack(preset.file_header)
    if own is not None:
        spec = own.parameters.get("/selectedAmp")
        members = (spec.members if spec else None) or {}
        name = members.get(str(parameter.value))
        if name:
            return f"{name!r}", own.pack_id
        return f"amp {parameter.value!r}", own.pack_id
    return f"amp {parameter.value!r}", None


def _render_fingerprint(renderer, di, settings, counter=None):
    """What `settings` measure as, through `di`."""
    return _render_and_measure(renderer, di, settings, counter)[0]


def _render_and_measure(renderer, di, settings, counter=None):
    """(fingerprint, render), counting the render if the caller tracks render counts.

    These renders sit outside the search's budget and outside its accounting: the
    template's own render, the optional inversion probe, and one per shortlisted candidate
    for the report's overlays. The documented run reported 293 renders and performed 298. On
    the synthetic chain that is 5 spare seconds; on the M5 backend it is 5 real plugin
    renders that appear in no number anybody reads.
    """
    from analysis import io
    from analysis.fingerprint import fingerprint

    rendered = renderer.render(di, settings)
    if counter is not None:
        counter.append(1)
    return fingerprint(io.from_samples(rendered.audio, rendered.metadata.sample_rate),
                       regime="probe", excerpt_s=None), rendered


def _shared_di(reference, target, rendered, di, settings):
    """The three recordings the tremolo is read from, at the render's rate, with the
    excerpt the reference was measured on so that all three are cut to it."""
    from analysis import io
    from match.invert import SharedDI

    rate = rendered.metadata.sample_rate
    return SharedDI(
        target=io.resample(reference.samples, reference.sample_rate, rate),
        render=rendered.audio, di=di, sample_rate=rate, settings=settings,
        start_s=target.source.get("excerpt_start_s"),
        end_s=target.source.get("excerpt_end_s"))


def _budget_lines(need, given: Optional[int]) -> List[str]:
    """What trying every live control costs, before the search renders anything."""
    parts = ", ".join(f"{cost} {name}" for name, cost in need["parts"].items())
    if given is None:
        least, most = need["automatic_least"], need["automatic_most"]
        total = (f"budget {least} to {most} renders: {need['search']} for the search, and "
                 f"up to")
    else:
        total = (f"--budget {given}; from these settings {need['explicit_most']} is "
                 f"always enough. Of it up to")
    return ["trying every live control after the search (--passes off for the search alone)",
            f"  {total} {parts}",
            "  how many knobs are left after the search is known once the screen has rendered"]


def _pace_lines(plan, outside: int) -> List[str]:
    """The exact total, and the time left at the pace this run's screen measured."""
    left = plan["budget"] - plan["spent"] + outside
    parts = ", ".join(f"{cost} {name}" for name, cost in plan["parts"].items() if cost)
    lines = [f"budget {plan['budget']} renders: {parts}"]
    if not plan["renders"]:
        lines.append(f"  up to {left} to go; the screen came from the cache, so this run "
                     "has not measured how long a render takes")
        return lines
    pace = plan["seconds"] / plan["renders"]
    more = plan["half_seconds"] or 0.0
    minutes = (left * pace + plan["with_halves"] * more) / 60.0
    lines.append(f"  up to {left} to go, "
                 + ("less than a minute" if minutes < 1 else f"about {minutes:.0f} min"
                    if minutes >= 10 else f"about {minutes:.1f} min")
                 + f" at the {pace:.2f} s a render this run's screen took"
                 + (f", and {more:.2f} s more for up to {plan['with_halves']} scored on "
                    "each half too" if more else ""))
    return lines


def _write_stage_specs(out_dir: pathlib.Path, snapshots, space, template_name: str) -> None:
    """The best settings before the first pass and after each, as specs. An earlier
    run's are removed, as `_write_specs` does."""
    from match.report import stage_spec

    written = set()
    for snapshot in snapshots:
        spec = space.to_spec(snapshot["values"],
                             name=f"{template_name} after {snapshot['stage']}")
        destination = out_dir / stage_spec(snapshot)
        destination.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        written.add(destination)
    for stale in out_dir.glob("stage-[0-9].json"):
        if stale not in written:
            stale.unlink()


def _write_specs(out_dir: pathlib.Path, result, space, template_name: str) -> List[Dict]:
    """One spec per shortlisted candidate, numbered in the order to try them.

    Any higher-numbered spec from an earlier run in this directory is removed. A
    second run with a shorter `--shortlist` left the previous run's `match-2.json` and
    `match-3.json` sitting beside the new `match-1.json` and the new report, with
    nothing in either file saying which run it came from — so applying the runner-up
    gave you the *previous* search's runner-up. This tool's own error message for an
    `--out-dir` that is a file advises "one per run"; it should not then quietly break
    when a directory is reused.
    """
    written, specs = set(), []
    for index, candidate in enumerate(result.shortlist, start=1):
        spec = space.to_spec(candidate.values, name=f"{template_name} match {index}")
        specs.append(spec)
        destination = out_dir / f"match-{index}.json"
        destination.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        written.add(destination)
    for stale in sorted(out_dir.glob("match-*.json")):
        if stale not in written:
            stale.unlink()
    return specs


if __name__ == "__main__":
    guarded(main)
