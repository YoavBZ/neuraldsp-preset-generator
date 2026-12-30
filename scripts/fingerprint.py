"""Measure an audio file into a Fingerprint v1 document.

    python scripts/fingerprint.py reference.wav
    python scripts/fingerprint.py render.wav --regime probe --out fp.json
    python scripts/fingerprint.py song.wav --regime mix --text

The regime is how the guitar reaches the file, and it decides how much the
result is worth: `paired_di` is the same performance through the same notes,
`mix` is a guitar buried under a band and a master chain. It is recorded in the
fingerprint and reported with every number derived from it.

Needs the analysis extra:  pip install -e '.[analysis]'

No audio is copied, moved or written. The fingerprint stores the file's hash,
never its path or its contents.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from _cli import (add_excerpt_start_arg, die, guarded, nonnegative_float,
                  reject_excerpt_start_without_window, resolved_excerpt)


# `Fingerprint.caveats()`' own words -> what the text mode says instead: the reading's limits
# (`analysis/features._detect_delay`) belong beside a "no", or it reads as a fact about the song.
CAVEAT_WORDS = {
    "no delay repeat was detected above the noise":
        "no delay repeat stood out, which does not mean there is none: this reading can miss faint "
        "echoes, echoes under about 150 ms and ones that hardly fade. Go by the research",
}


def _format(value, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def print_text(fp) -> None:
    """A summary a person reads, rather than the document a program reads."""
    source = fp.source
    print(f"regime      {source.get('regime')}  (confidence {fp.regime_confidence:.2f})")
    print(f"source      {_format(source.get('duration_s'))} s, "
          f"{source.get('channels')} ch, {source.get('sample_rate')} Hz"
          + (f" (from {source.get('source_sample_rate')} Hz)"
             if source.get("source_sample_rate") != source.get("sample_rate") else ""))
    if "excerpt_start_s" in source and "excerpt_end_s" in source:
        print(f"excerpt     {_format(source.get('excerpt_start_s'), 6)}–"
              f"{_format(source.get('excerpt_end_s'), 6)} s of "
              f"{_format(source.get('source_duration_s'), 6)} s "
              f"({str(source.get('excerpt_policy')).replace('_', ' ')})")
    print(f"level       {_format(source.get('lufs_i'), 1)} LUFS, "
          f"true peak {_format(source.get('true_peak_dbtp'), 1)} dBTP")
    print(f"sha256      {source.get('sha256', '')[:16]}…")

    print("\nspectrum")
    print(f"  tilt        {_format(fp.spectrum.get('tilt_db_per_decade'))} dB/decade")
    print(f"  extent      {_format(fp.spectrum.get('lf_corner_hz'), 0)} Hz "
          f"to {_format(fp.spectrum.get('hf_corner_hz'), 0)} Hz (-6 dB)")
    centroid = fp.spectrum.get("centroid_hz") or {}
    print(f"  centroid    {_format(centroid.get('p50'), 0)} Hz "
          f"(p10 {_format(centroid.get('p10'), 0)}, p90 {_format(centroid.get('p90'), 0)})")
    centres = fp.spectrum.get("band_centres_hz") or []
    levels = fp.spectrum.get("band_db") or []
    interesting = [(c, v) for c, v in zip(centres, levels) if 60 <= c <= 16000]
    if interesting:
        peak = max(v for _, v in interesting)
        print("  bands       " + " ".join(
            f"{int(c) if c >= 1000 else c:g}:{v - peak:+.0f}" for c, v in interesting[::2]))

    print("\ndynamics")
    print(f"  crest       {_format(fp.dynamics.get('crest_db'))} dB")
    print(f"  attack      {_format(fp.dynamics.get('attack_ms'), 1)} ms, "
          f"decay {_format(fp.dynamics.get('decay_db_per_s'), 1)} dB/s")
    print(f"  range       {_format(fp.dynamics.get('lra_lu'), 1)} LU")

    print("\ntime and modulation")
    time_fx = fp.time_fx
    delay = time_fx.get("delay_ms")
    division = time_fx.get("delay_note_division")
    if delay is None:
        print("  delay       none stood out (see the caveat)")
    else:
        print(f"  delay       {_format(delay, 1)} ms"
              + (f" ({division} at {_format(time_fx.get('bpm_est'), 0)} BPM)" if division else "")
              + f"  confidence {_format(time_fx.get('delay_confidence'))}")
    print(f"  feedback    {_format(time_fx.get('delay_feedback_est'))}")
    rt60 = time_fx.get("rt60_s")
    rt60_score = float(time_fx.get("rt60_confidence") or 0.0)
    if rt60 is None:
        rt60_evidence = "not measured"
    elif rt60_score < 0.3:
        # A lone usable segment gets a fixed 0.20. That is not agreement
        # between slopes; disagreement among multiple segments can also score
        # below 0.3, so the display cannot name which one happened.
        rt60_evidence = f"weak release-fit evidence (score {rt60_score:.2f})"
    else:
        rt60_evidence = f"slope agreement {rt60_score:.2f}"
    print(f"  rt60        {_format(rt60)} s  {rt60_evidence}")
    # A dry guitar's playing reads as a pulse too, a clean sine included, so no reading here names a tremolo.
    pulse, depth = fp.modulation.get("am_rate_hz"), fp.modulation.get("am_depth")
    print("  tremolo     not measured (the clip is too short or silent)" if pulse is None and depth is None else
          "  tremolo     no steady pulse in the level" if pulse is None else
          f"  tremolo     the level pulses at {_format(pulse, 1)} Hz, depth {_format(depth)}: "
          "the playing does that too, so it is not proof of a tremolo")

    print("\nharmonic")
    print(f"  hnr         {_format(fp.harmonic.get('hnr_db'), 1)} dB")
    print(f"  odd/even    {_format(fp.harmonic.get('odd_even_ratio'))}, "
          f"fizz {_format(fp.harmonic.get('hf_residual_index'), 3)}")
    print(f"  confidence  {_format(fp.harmonic.get('confidence'))}")

    print("\nstereo")
    print(f"  width       {_format(fp.spatial.get('width'))}, "
          f"correlation {_format(fp.spatial.get('correlation'))}")

    caveats = fp.caveats()
    if caveats:
        print("\ncaveats")
        for note in caveats:
            print(f"  - {CAVEAT_WORDS.get(note, note)}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Measure audio into a Fingerprint v1 document.",
        epilog="Needs the analysis extra; run it once without to see the "
               "install command for this interpreter.",
    )
    ap.add_argument("audio", type=pathlib.Path)
    ap.add_argument("--regime", default="probe",
                    help="paired_di | isolated_stem | separated_stem | mix | probe")
    ap.add_argument("--excerpt", type=nonnegative_float, default=None, metavar="SECONDS",
                    help="measure a window of this length, chosen by broadband activity, "
                         "and record its exact bounds and how it was chosen "
                         "(default: 20; paired_di defaults to all; 0 for all)")
    add_excerpt_start_arg(ap)
    ap.add_argument("--out", type=pathlib.Path, help="write the JSON here instead of stdout")
    ap.add_argument("--text", action="store_true", help="print a summary instead of JSON")
    args = ap.parse_args()

    if not args.audio.exists():
        die(f"{args.audio} does not exist")
    if args.audio.is_dir():
        # `.exists()` is true for a directory, which then reached soundfile and
        # came back as an IsADirectoryError traceback.
        die(f"{args.audio} is a directory; pass an audio file")

    from analysis import AnalysisUnavailable
    from analysis.fingerprint import DEFAULT_EXCERPT_S, FingerprintError, fingerprint_file

    excerpt = resolved_excerpt(args.excerpt, args.regime, DEFAULT_EXCERPT_S)
    reject_excerpt_start_without_window(args.excerpt_start, excerpt)
    try:
        fp = fingerprint_file(args.audio, regime=args.regime, excerpt_s=excerpt,
                              excerpt_start_s=args.excerpt_start)
    except (AnalysisUnavailable, FingerprintError) as e:
        die(str(e))

    if args.out:
        args.out.write_text(fp.to_json() + "\n")
        print(f"wrote {args.out}", file=sys.stderr)
    elif args.text:
        print_text(fp)
    else:
        print(fp.to_json())


if __name__ == "__main__":
    guarded(main)
