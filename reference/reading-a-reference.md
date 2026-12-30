# Reading a measured reference

Shared reference for the `generate` and `match` skills: how much a fingerprint is
worth, which parts of it to believe, and the two ways it is quietly wrong.

A fingerprint is always internally consistent. It will describe *something*
accurately. The failures are not noisy numbers — they are a confident,
well-formed description of the wrong thing.

## Measure the right twenty seconds

`--excerpt` does not find the guitar. It ranks windows by a **broadband**
activity gate, which answers "is there sound here" and nothing else. On a
mastered, continuously-playing track almost every frame passes, so almost every
window scores the same. The tool takes the middle one of the tied windows; it used
to take the earliest, which on a full song is the intro.

This is measured, not hypothetical. On a five-minute mastered ballad, 98% of
frames were active and 29,642 of about 30,255 candidate windows tied at the top,
so the "chosen" window was the bass intro. The guitar was four minutes later.

The middle is better but still a guess. Over 29 multitrack songs summed into rough
mixes, a 20-s window from the middle of the tie held a given guitar part for 53 of
83 parts (the earliest: 43), and held some guitar in 27 of the 29 songs (25).
Ranking by the guitar's bands did no better. So **on a full song, ask the user
where the guitar is clearly heard** (a time in the song) and measure there. The
tool reports a tie — `excerpt_policy: activity_tie`, with a caveat naming how many
windows tied — but the remedy is yours to apply:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/fingerprint.py" REFERENCE.wav \
  --regime mix --excerpt-start 264 --text
```

**Before using any numbers, check the excerpt plausibly contains a guitar.** One
cheap test on two measurements, reported in `--text`:

| | flagged when both hold |
|---|---|
| spectral centroid | below 200 Hz |
| −6 dB extent | tops out below 450 Hz |

A flag means *find a different window*, not *this is a dark tone*: on 57 real
guitar amp tracks one was flagged, against 50 of 52 bass tracks from the same
sessions, and on 20-s windows of full mixes it flagged 1 of 958 windows with the
guitar present. It detects windows dominated by a bass. It caught only 22 of 73 mix
windows with no guitar in them, since drums lift the spectrum, so **no flag does
not mean the guitar is there**: listen to the window, or check that the guitar's
stem is loud in it. A separated guitar stem's bleed windows (a bass intro heard
through the stem) measured just above the thresholds, at 255 Hz and 406 Hz, and
passed.

`--excerpt-start` is reported honestly when it could not be honoured, too. A
start with no room for the requested length is clamped and says so
(`explicit_window_clamped`); a source shorter than the window says that instead
(`explicit_window_ignored_short_source`). Neither is passed off as the window you
named — check the policy, not just the bounds.

Prefer a section with **one stable tone**. Averaging a clean verse, a crunch
chorus and a lead break together produces a target that is none of them.

## What each regime is worth

`REGIMES` in `analysis/fingerprint.py` carries the confidence; it is not
decoration, and it should change how hard you push a value.

| regime | confidence | what you are actually measuring |
|---|---|---|
| `paired_di` | 1.00 | a reamp of the exact DI you have. Sample-for-sample evidence |
| `isolated_stem` | 0.85 | an original multitrack guitar track |
| `separated_stem` | 0.55 | source separation's guess at the guitar |
| `mix` | 0.35 | the guitar plus everything else, through a master chain |
| `probe` | 1.00 | a controlled render of a known chain, for validation |

Choose the most conservative regime the provenance actually supports. Two
recordings of the same song are not `paired_di`; two takes of the same part are
not either.

## Where a stem lies, and where a mix lies

The single most useful thing to know about an unisolated reference, and it comes
from comparing both kinds of the same master band by band:

> **A separated stem is trustworthy in the midrange and lies at both extremes.**
> It strips low end and rolls off the top.
> **A full mix is the opposite: its extremes are the rhythm section and the
> cymbals, not the guitar.**
> Where the two agree, believe it. Where they disagree, believe neither and fall
> back on what the amp and cab actually do.

Measured on one track, stem against mix, as deviation from each source's own peak:

| band | stem | mix | reading |
|---|---|---|---|
| 1.6–2.5 kHz | −2 | −5 | peak is **real**, both agree |
| 1 kHz | −6 | −9 | dip is **real**, both agree |
| 4 kHz | −9 | −10 | sits below the peak in both |
| 250 Hz | −42 | −5 | separation artifact; there is no hole |
| 6.3 kHz | −31 | −17 | the stem understated the top by ~10 dB |
| 63–160 Hz | −41 | −6 | bass and kick in the mix; **neither is usable** |

Practical consequences:

- **Never take amp bass or a high-pass from a mix.** Below roughly 250 Hz you are
  looking at the bass guitar and the kick. Given a DI and a mix, the match's
  calculation used to set the amp EQ's 65 Hz band (`EQBand1`) to about +12 dB on
  most development mixes, and the search kept most of it (the ground-truth audit's
  D-M8). It now leaves the bands below 250 Hz alone for a mix or a separated stem,
  but the search can still move them: check the low EQ bands and the high-pass in
  the chosen spec, and put them back.
- **A mix's high end is inflated** by cymbals and air, so a mix that is still dark at
  4–6 kHz suggests a dark guitar. But a mastered mix's top end is also shaped by the
  master and the recording chain, so treat it as a reason to check the research, not
  as a reason to darken the preset; keep the step-4 baseline's top end (generate
  skill), or the template's when there is no baseline, unless an isolated stem or
  the research says otherwise. One case (2026-10-11/12, one song, one listener): a
  lead darkened to match a mix that fell away above 3 kHz (−9 dB at 4 kHz, −17 at
  6.3 kHz; Bright off, Treble 65, a 7 kHz low-pass, plus more mid and drive), A,
  lost to B, the starting preset left as it was. B was closer to the record by ear
  each time both played the song's own part, rebuilt from the song as a DI (three
  listening sessions, seven rebuild versions; the presets were labelled A and B
  each time, and only in the last were the rebuilds unlabelled). The extra mid and
  drive changed too, so this does not isolate the top end. And through a real DI
  riff in the part's register the darkened one won, and the rebuilt DI may itself
  carry the mix's roll-off, so a darkened preset may have rolled it off twice.
  Mixed evidence, not a rule.
- **A mix's measurements are not the guitar's drive.** They measure every instrument
  at once: on the development excerpts of the routing check, a mix's
  harmonic-to-noise ratio and fizz did not tell clean parts from crunch ones, and
  agents that read the mix's density or loudness as drive misrouted. Decide the gain
  class from what documents the part
  ([generate-routing-results.md](../docs/generate-routing-results.md)).
- **On a stem, distrust the low end and the time effects.** A search fitting a
  stem will spend its budget on frequencies the separator removed, and will
  switch delay and reverb off because the tail was stripped.
- The midrange is what both agree on, and it is where the tone lives.

## Measurement describes; it neither identifies a rig nor sets values

A fingerprint tells you where this recording sits. It does not tell you what amp
made it, and no amount of confidence changes that. Choose the topology — amp,
channel, drive stage, time effects — from research into how the part was
recorded, and the values from that research and the pack's `tone.md`. Without a
DI, do not let the measurement move values: settings calculated from a recording
ended further from it than the starting preset as it is on all four amps, 43
recordings each (`docs/tone-matching-plan.md`, "The real-guitar probe, from
neutral settings and from the shipped presets"; measured with a score since retired,
and unconfirmed by the re-check with the judge,
`docs/no-di-rule-under-the-judge-results.md`; the judge is the project's measure of
closeness, which compares the recording with a render through that same take's DI,
validated by listening only for clear differences between clean-to-crunch PR12
renders, `docs/measuring-closeness.md`). Use the measurement to describe the tone and
to sanity-check the research.

Corollary: a measured number that disagrees with a documented rig is usually the
arrangement, not a discovery. A 4.5 s reverb tail measured off a ballad with a
string section is the string section.

## Confidence is not a number to average

Every optional field carries its own confidence, and a missing measurement is not
zero. `delay_ms` at confidence 0.18 beside "no delay repeat stood out" is **not**
weak evidence of a 97 ms delay; it is no evidence of any delay. Nor is it evidence
of none: the reading can miss faint and short echoes, so don't tell the user that the
part has no delay. A pulse on the `tremolo` line is no evidence either way: a dry
guitar's playing pulses too. Take both effects from the research. Read the caveats
as part of the measurement, not as a footer.

See also [preset-spec.md](preset-spec.md) for writing the values this produces.
