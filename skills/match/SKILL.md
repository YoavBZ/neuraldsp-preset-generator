---
name: match
description: >-
  Match an existing Neural DSP preset to supplied reference audio by measuring
  the recording, calculating invertible controls, searching the rest, and
  presenting a shortlist before writing. Use when someone supplies or points to
  audio and asks to match, copy, recreate, approximate, or get closer to its
  guitar tone, including a DI/reamp pair, isolated or source-separated stem, or
  full mix. It searches only with a DI of the performance: from a song or stem
  alone no search has beaten the starting preset, so it keeps that preset. Use
  generate instead when there is no audio reference.
allowed-tools: Read, Glob, Grep, Bash, WebSearch, WebFetch
---

# Match a recording

Measure a recording, match a preset to it, and show the evidence before writing.
Read [preset-spec.md](../../reference/preset-spec.md) before applying the result.

**A match needs a DI of the performance.** With a song or stem alone, measure and
describe the reference (steps 1–2), then hand over the starting preset as it is
and stop: no search or calculation without a DI has been shown to end closer to
the recording than that preset (step 3).

## 1. Inspect the template and classify the reference

Run `show.py` on the template first. Detect the pack from its header and note the
live amp or channel, `tone_knowledge`, and `learned_notes` paths.

Choose the most conservative true reference regime:

- `paired_di` (confidence 1.0): the reference is a reamp of the exact
  `--probe-di` performance. Use `--loss-profile paired-v3` here, and only here; the
  command's own default is `unpaired-v3`. `paired-v2` stays for reproducing earlier runs.
- `isolated_stem` (0.85): an original multitrack guitar stem.
- `separated_stem` (0.55): guitar extracted from a mix by source separation.
- `mix` (0.35): a finished mix containing other instruments and mastering.
- `probe` (1.0): a controlled render of a known chain, for validation.

Do not call two different performances paired. If provenance is unclear, choose
the lower-confidence regime and say why. Prefer a short section with one stable
tone; `--excerpt` selects a window of that length from a longer file and records
its exact start and end, or the user can supply a clipped section. A long file
does not multiply render cost, but averaging clean, rhythm and lead sections
together produces a target that is none of them.

Fingerprint the reference before spending a render budget — any common audio
format, mp3 included:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/fingerprint.py" REFERENCE.wav \
  --regime mix --text
```

`mix` is a song; use `separated_stem` or `isolated_stem` for a stem (step 1's regimes
say which). Always pass `--regime`: the default, `probe`, skips the check that the
window holds a guitar.

**Then check the window actually holds the part, before spending anything on
it.** `--excerpt` ranks by broadband activity, which on a dense master ranks
nothing and returns the middle of the file; on full songs that missed a given
guitar part a third of the time or more. For a full song, ask the user for a time
where the guitar is clearly heard, and pass that same `--excerpt-start SECONDS` to
`fingerprint.py` and to `match_preset.py`, so the fit runs on the window you checked. A budget spent against the wrong
twenty seconds buys a careful fit to the wrong instrument, and every score in the
report will look normal. Re-measure with `--excerpt-start SECONDS` when you see
any of:

- `excerpt_policy: activity_tie` (`activity tie` in `--text` output) — several windows scored the same and this is
  the middle one of them, so confirm it holds the part
- a clamped or ignored `--excerpt-start` — the window you named was not the
  window measured
- a "does not look like a guitar" caveat — centroid under 200 Hz and a −6 dB
  extent under 450 Hz

[reading-a-reference.md](../../reference/reading-a-reference.md) has both checks,
what each regime's confidence buys, and which bands of a `mix` or `separated_stem`
measurement are the guitar rather than the rhythm section.

Report the regime, confidence, duration, channel count, level, spectral tilt and
roll-off, dynamics, delay measurements, the RT60 estimate (not a reverb
measurement on played material — say so), harmonic confidence, and every
caveat. The `pulse` line is the level's own rise and fall, often just the playing:
don't report it as a tremolo. The harmonic figures (odd/even, HNR, fizz) are measured on one steady
note, and between two performances they did no better than chance at
picking the setting; the default `unpaired-v3` profile does not score them, so do not read
distortion character from them. A missing measurement is not zero.

## 2. Choose topology from evidence

Measurement describes a recording; it does not identify an artist's rig. When the request
names a song or artist, research the recorded amp, cabinet, microphone and effects
with reliable sources. Use that evidence and the pack's `tone.md` to choose the
template, amp/channel and discrete topology before matching. Keep source links.

Set the rack reverb here, by the evidence. The inversion leaves Morgan's rack
reverb as the template has it for any recording, stem or reamp: the decay it can
measure on played guitar is mostly the notes' own sustain, and a rule reading it
switched the reverb on as often for targets without one as with one. Only a
`probe` reference, rendered through the noise-burst probe, sets it. So use a
template, or an edited copy of one, with `reverb/reverbActive` set the way the
evidence says. The match also tries that switch the other way (step 4), and keeps it
only if its own score falls: if it changed a switch the research is sure of, say so
and show both.

**With a DI, the match tries every live control by itself** (step 4), so don't use
`--enumerate` to have a switch tried. It turns that off, divides the budget among
complete inner searches, and leaves the controls a variant switches on at the
template's values (audit D-M17). It stays for experiments. The amp is the one choice
the match never makes: to compare two amps, run each as its own match.

## 3. Choose the renderer and probe

Use `--renderer swift` when macOS has the licensed Audio Unit installed. Its
numbers are facts about that plugin version. It renders Morgan Amps Suite X, with a
new plugin instance per render and 1.5 s of silence before the DI (cut off again), so
one setting always gives one score, on every amp and with every effect: no
`--process-policy` is needed. The effects section may be off, in the template or in a
try. Runs and paired references from before 0.7.145 used another renderer: the tool
refuses them or keeps them apart, and says what to rerun.

If the run stops because "the plugin never started to sound" or "the plugin or its
render server failed", that is the plugin's fault and says nothing about the template or
the recording. Pass the message on, and run it again once the plugin opens in a host. A
preset that is only silent does not stop a run.

For a recording (a stem or a mix) the inversion leaves the tremolo as the template has
it: it read ordinary playing as a tremolo on about half the development amp tracks
(audit D-M7). If research says the part has a tremolo, switch `tremolo/tremoloActive` on
in the template yourself and set its rate and depth by research; the match then tries
them from there.

For a reamp of the same DI (`paired_di`) the inversion compares it with the template's own
render, and sets a tremolo only if the reamp has a steady rise and fall that the render
lacks. Most real ones are missed, which is a loss: moderate ones (under about 6 dB), one that
goes round once to the beat (at a slow beat, or on a line of single notes at any beat), and a
deep one that chops the sound in short dips instead of a smooth wave. Never take "left" as
proof that there is none, and expect to switch one on yourself. Now and then slow or very even
playing can still be taken for a faint tremolo: say so if research names none. It also
switches the template's tremolo off when the reamp does not show it, even if the reamp has
another one of its own, faint or strong. If research or the user says the part has a tremolo, read what the run says about it,
and if it was missed, switch it on in the finished preset, not in the template: there the same
reading may switch it off again. An audible tremolo in the template costs one
render outside the budget.

The search still tries the tremolo's switch and knobs, and it can switch on a faint one that
the reamp does not have: look at the tremolo's rows in `search.coverage`, and if it ended on and
nothing names one, say so. `paired-v3` no longer scores the pulse of the level, which on played
parts is mostly the playing, so don't count on the search to keep or find a real one either.
In the test of this version the one target with a tremolo of audible size lost it, and the
starting preset's own was switched off. If the part has a tremolo, set it by hand afterwards,
in the finished preset. A run with a DI that is not a reamp of it (a stem or a mix,
`unpaired-v3`) keeps the old score, which still counts the pulse of the playing.

Use `--renderer synthetic` when the plugin is unavailable. It completes the full
workflow without the plugin, but its scores describe a Python approximation of
the topology, not Neural DSP's processing.

**Without a DI, do not search: the starting preset is the answer.**
`match_preset.py` refuses a recording reference without `--probe-di`. Measured on
43 development recordings per amp (SW50R, PR12, AC20 and Tone King's rhythm
channel), with loudness set aside and parts grouped by band
(`docs/tone-matching-plan.md`, "The real-guitar probe, from neutral settings and
from the shipped presets"):
- through the noise-burst probe, the calculated settings alone ended further
  from the recording than the shipped preset on 33–36 of 43 on every amp, and the
  search did not recover: it ended further on PR12 and AC20 and no closer on SW50R
  and Tone King;
- through clips of other players' real guitar, the search ended level with the
  shipped preset as it is (closer on 23–30 of 43, no amp significant), though it
  beat the noise-probe search on every amp.

These figures came from a score since retired as a measure of closeness. A re-check
with its replacement, the judge, was inconclusive: its positive control, a search with
the part's own DI, was closer in most bands but not significantly
([the re-check](../../docs/no-di-rule-under-the-judge-results.md)). So the figures are
unconfirmed. As a description, not a verdict, the median of each no-DI method there was
further from the recording than its start, the library search's too, though not
significantly. The rule stands, as the re-check's plan declares for an inconclusive
result.

So without a DI, choose the starting preset with the generate skill's research
about the song, and deliver it as it is, or follow the generate skill's step 5b:
ask whether the user wants to hear it beside three alternatives on the audition
page, and if so let them pick by ear. Use `fingerprint.py` on the reference
only to describe it and its caveats, not to change settings, and do not ask the
user to record a DI to make up for it. `--search-without-di` runs the old
noise-probe search, with its guitar check and level trim, for benchmarks; do not
offer its answer as better than the starting preset.

When the user does supply a DI, pass it as `--probe-di`, and present the answer
beside the starting preset, not as an improvement on it. With the DI of the very
take recorded, the search ended closer than its start on nearly every development
part, but by the retired score. Under the judge that result is unconfirmed: the
positive control of the re-check above, exactly this search, was closer in most
bands but not significantly. A DI of another performance, the user's own included,
is less proven still.

For `paired_di`, the exact DI is mandatory, and after the search the tool trims
the output gain to the reamp's loudness when the reference is measured whole
(each decision is under `search.level_trims` in `summary.json`); otherwise the
output level is left to the search. A residual-weighted paired run must
use the complete DI and reamp: omit `--excerpt` or pass `--excerpt 0`; a partial
statistical fingerprint cannot be combined with a full-performance waveform
residual.

For a controlled preset-recovery experiment, use `${CLAUDE_PLUGIN_ROOT}/scripts/render_paired_reference.py`
with `--preset`, `--probe-di`, `--out`, `--pack`, and `--renderer`. Pass its
`OUT.wav.paired.json` sidecar to `match_preset.py --paired-provenance` alongside
`--reference-mode paired_di` and the same DI. The sidecar records the actual render
inputs; a regime label alone is an assertion of pairing. A supplied WAV may still
be a synthetic noise probe: check its source record before using it for guitar
listening. Use a verified played DI for listening verdicts.

## 4. Match and read the compact summary

Use one output directory per run. If a run is interrupted, give the same command again:
it reuses the finished renders and ends where the whole run would have. Leave the
budget out: the tool works it out from the template, and prints it.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/match_preset.py" \
  --template TEMPLATE.xml \
  --reference REFERENCE.wav --reference-mode mix \
  --probe-di PROBE.wav --loss-profile unpaired-v3 \
  --pack morgan --amp sw50r --renderer synthetic \
  --shortlist 3 --out-dir RUN_DIR
```

For a reamp of the same DI, use `--reference-mode paired_di --loss-profile paired-v3`
instead, with `--paired-provenance` when there is a sidecar.

**What it tries.** First the search over the controls that move the score most. Then,
from the best settings found, each on its own:

1. every live switch the other way, and every option of the microphones and other
   selectors, with the knobs a change wakes tuned before it is judged;
2. every live knob the first search left out;
3. a last, finer search over everything that moved.

A change in 1 or 2 is kept only if the score falls on the whole excerpt and on each half
of it. Without a paired reamp no half of the reference matches a half of the DI, so each
half is held to the whole reference.

**What it does not try**, each printed with its reason: the amp (research chooses it),
transpose, the custom IR files and the Custom IR microphone option (the user's own
files), delay note values and the host-tempo sync, the room microphones' types (no
control in the plugin), Morgan X's second cab stereo switch (it follows the first), and
whatever sits behind two switches that are both off (if one is a section, the reason says
to turn it on in the starting preset and run again: pass that on). The tremolo's sync note is tried
only at its shortest and longest value. Pairs of changes are not tried together.

**The budget and the time.** On Morgan's factory presets it is 534 to 765 renders,
against 300 before. The tool prints the range and its parts before the search, then,
after its first renders, the exact number and the minutes left at the speed measured in
this run: pass that line on. With a 4 s DI a match takes about 6 to 9 minutes, about 4
more than the old search. An explicit `--budget` is a total, and with a DI a small one
(300, say) is refused with the number needed: `--passes off` gives the old search. When the user asks for a
quicker pass, use `--passes off` (300 renders, or your `--budget`): only the controls
that move the score most are then searched, and every other switch and microphone stays
as the template or the calculation left it.

When the user named a time, add the `--excerpt-start SECONDS` you fingerprinted with;
otherwise the match measures its own automatic window, which may be another one.

Match is Morgan's only, for now: Tone King X is not measured yet, and the original Tone
King is retired (`match_preset.py` refuses both). Say so; generate and edit work on it.

`--amp` names the signal path being matched: a Morgan amp (`sw50r`), with the
plugin's own display label accepted too. It is applied to the template before the
first render, so the path it names is the one measured, inverted and searched. Omit
it and the template's selector decides. Use `--no-invert` only to measure what the
search alone does from the template. Morgan X's EQ basis was measured on X 1.0.0
(2026-12-27, through this renderer); a fresh-policy match uses it too.

Read `RUN_DIR/summary.json`, not the SVG-heavy HTML, to prepare the response. Also
give the user `RUN_DIR/report.html` for the full plots. Surface all of the following:

- reference regime and confidence;
- exact measured reference start and end from `reference.excerpt`;
- renderer, plugin version, and reproducibility;
- what became of every control, from `search.coverage` (one row per control: `status`,
  `reason`, `tried`, `kept`, `final`): the switches, options and knobs that were tried
  and kept, those tried and not kept, and those not tried with the reason. Say "tried,
  no change in the sound" as that, not as a refusal. The final shortlist is picked at
  three input levels, so a change the passes kept can be missing from it: its row then
  says "kept by the passes, not in the final preset". `search.stages` says where the renders went and `stage-0.json` to `stage-3.json`
  hold the settings after each stage. With `--passes off`, say instead which controls
  were calculated, which were searched and which the sensitivity screen froze;
- every shortlisted score, worst ±6 dB score, named objective vector, and
  plain-language differences between candidates. These scores are the search's own
  objective (`unpaired-v3`, or `paired-v3` on a paired run). Under
  `paired-v3`, when no echo was read in the reference, an ambience of 0 means that none
  was read on either side, not that the reverb and delay match. The judge replaced the
  v3 objective as the measure of closeness
  ([measuring-closeness.md](../../docs/measuring-closeness.md)), and no search's own
  objective is evidence of closeness: report them as what the search optimised. Quote
  `reference_level_score`, not `score`, and check `input_level_observations` for
  the level you are quoting, since a score that averages three renders and a score
  from one are different kinds of number. The run says outright when two candidates
  are closer together than their scores can resolve; pass that on rather than
  presenting the order as a finding;
- every caveat, especially low harmonic confidence,
  separation artefacts, absent measured EQ data, unverified pack paths, and the one
  asking the user to check the cab's stereo switch after loading;
- the cab pans: look at them in the report and mention any that moved from the template,
  since the final score can't hear them.

A lower score says the search's objective preferred a candidate, not that it is
closer. **This version is not shown closer.** On 12 known Morgan X presets it was not shown
closer or further than 0.7.146, by the score and unheard: mean ln -0.09, 90% [-0.30, +0.13];
5 closer, 2 level, 5 further. An average cost of up to 0.13, about 14%, is not ruled out. So
don't call it closer, more accurate or "no worse". In 0.7.146's own read, trying every control
was not shown to end closer than the search alone either: on six known targets, by the score and
unheard, ln -0.155 [-0.395, +0.085], and -0.037
[-0.074, +0.0005] without the largest pair (worked out after the read). It used about
twice the renders, so more controls and more renders are not told apart. At equal renders there is only the synthetic chain: the
declared comparison is undecided (+0.020 [-0.15, +0.19], 11 cases); a later check on 25
other cases gave -0.137 [-0.253, -0.021], 17 closer and 8 further. Don't quote -0.155 as
the usual gain. The blind listen in step 6 is the verdict, so ask the user to audition the
shortlist.

## 5. Preview, then write

The winner is a spec, not a preset. Always dry-run it and show the complete change
list before writing:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/apply_spec.py" \
  --template TEMPLATE.xml --spec RUN_DIR/match-1.json \
  --out MATCHED.xml --dry-run
```

Only drop `--dry-run` after approval. Do not overwrite the template. Preserve its
custom IR unless the user explicitly asks for portability; stripping an IR changes
the matched topology. Verify the written preset with `show.py`, then follow
[installing.md](../../reference/installing.md).

## 6. Audition at equal loudness, then record the result

Do not use raw, unequal-level renders to decide which tone is closer. Preserve them
for the separate question of whether the preset's output level is right. For a
`paired_di` run with validated `--paired-provenance`, export one blind mobile-friendly file directly from the
completed run. It renders the starting template and selected candidate through the
exact probe DI, then delegates static LUFS matching, randomisation and the
Reference → A → B montage to `build_rab_audition.py`:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/export_match_audition.py" \
  --run-dir RUN_DIR --candidate 1 --probe-di PROBE_DI.wav
```

The tool verifies the effective starting settings (including an in-memory `--amp`
selection), candidate trial, exact reference excerpt and renderer/plugin build. It
refuses changed source files and source/output aliases even with `--force`, writes
untouched template/candidate renders under its private raw directory, and writes the
fresh candidate render as its own scored trial under the search's exact post-inversion
recipe. That last step matters on a stateful plugin: the heard waveform, not an
earlier observation of the same settings, receives the verdict. The complete audition
trial is hashed into the blind key, which stays separate. Do not open it until the
listener answers: which is closer to the reference, A, B, or indistinguishable?
Do not ask for preference; closeness is the target of this workflow.

Overall loudness should not affect the closeness answer here. If output level needs
judgment, play the untouched raw renders afterward and record that separately.

After the user listens, record the blind label rather than manually opening and
translating the key. The logger verifies the audition file's SHA-256, resolves the
label only after the answer is supplied, then revalidates the run, trial, summary,
spec, settings, renderer and excerpt before attaching the database verdict and
learned note. Record only the closer blind label:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/log_blind_verdict.py" \
  --key RUN_DIR/audition-candidate-1/audition.flac.key.json \
  --choice A --listener LISTENER \
  --comment "the low mids are still too thick"
```

`--choice` is the closer blind label: `A`, `B`, or `indistinguishable`. Older
records may carry a preference answer; do not ask for or infer one. Pass the same `--data-dir`
used for the preset library when one was used.
Other regimes, including `probe`, do not prove that the reference and DI are the
same performance; export them only with an explicit `--allow-unpaired` limitation.
The appended note includes:

- reference SHA-256, regime and confidence;
- renderer, plugin version, loss profile, starting score and chosen objective vector;
- the chosen candidate's parameter changes, and up to five bands of its
  `fingerprint_delta` — the largest deviations among the bands within 50 dB of the
  target's own peak, so a band buried in the noise floor cannot outrank an audible
  one. The full array stays in the run's `summary.json`, because this file is read
  whole by the generate and edit skills;
- which candidate was closer, plus any specific mismatch in the comment, such
  as "delay is right but the low mids are too thick".

Keep the entry concise. Never copy the user's audio into the plugin or commit the
local run database, report, summary, generated preset, or learned notes.
