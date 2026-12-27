# Measuring against the plugin

This guide describes how to verify manifest facts against an installed Neural
DSP Audio Unit. Use it to establish parameter mappings, ranges, selector
members, switch directions, and audible behavior.

The committed results live in each pack:

- `manifest.json`: stored keys, kinds, units, ranges, selector members, and UI
  names
- `tone.md`: musical interpretation and usage guidance
- `recipes.json`: legal starting-point settings

Do not copy facts into those files from parameter names or a single preset.
Record the measurement in `range_source` or the parameter note.

## Requirements

- macOS
- the plugin installed, licensed, and able to open standalone
- Xcode command-line tools with a Swift compiler that matches the installed SDK
- Python 3.10 or newer

An unlicensed or unavailable Neural DSP Audio Unit normally fails to instantiate
with `-1`.

## Inspect the published Audio Unit parameters

An Audio Unit publishes control names, normalized bounds, display strings,
units, and discrete value labels. Inspect the component directly:

```bash
auval -v aumf NMAS NDSP
swiftc -swift-version 5 -O scripts/au_probe.swift -o /tmp/au_probe
/tmp/au_probe aumf NMAS NDSP params
```

An `auval` pass is weaker evidence than it looks: it checks for NaNs and
malformed output, not for non-silence. A plugin that renders exact zeros passes
it.

Morgan Amps Suite uses component `aumf NMAS NDSP`. Tone King Imperial MKII uses
`aumf TKI2 NDSP`. The pack's `audio_unit` object is the authoritative component
identifier.

Display strings are the plugin's own formatting, such as `-24.0 dB`, `40.0
BPM`, or `1/64T`. `scripts/audit_manifest.py` normalizes those before comparing
them with a manifest.

**A display is not a unit.** Both plugins show a pan as a position out of 50 —
`50 L` on Morgan, `L 50` on Tone King — but Morgan *stores* -50..50 and Tone
King stores -1..1. Reading the range off the display gave Tone King's pan a
range fifty times too large, and the cab recipes built on it hard-panned both
cabs while asking for a gentle spread. Every value still wrote, still
round-tripped, and still looked reasonable in the file.

Worse, when the audit flagged the resulting mismatch, the *checker* was changed
to parse `L 50` as -50 so that it would agree — the tool was bent to fit the
claim instead of the claim being questioned. `numeric()` now refuses a pan
display outright and the caller falls back to writing past each end and reading
back what the plugin kept, which measures the stored unit instead of inferring
it. Compare at float32 precision when you do: these parameters are 32-bit, so a
value written as `1.0` comes back as `0.99999994` and exact equality would
report a disagreement no edit could fix.

## Map stored keys to controls

The parameter list alone does not establish which preset key controls which
Audio Unit parameter. Establish that relationship by changing one stored key,
loading the state, and observing the published control that moves.

### XML-state plugins

Morgan's `jucePluginState` contains an editable XML document whose attribute
names match its preset keys. Run the reverse map:

```bash
/tmp/au_probe aumf NMAS NDSP revmap
```

Probe selected values when a key needs closer inspection:

```bash
/tmp/au_probe aumf NMAS NDSP values delay/delaySyncNote 0,1,2,3
/tmp/au_probe aumf NMAS NDSP values parameters/outputGain -99,0,99
```

Each result includes the moved control, the label displayed by the plugin, and
the value retained in plugin state. Values beyond a numeric range reveal the
plugin's clamped endpoints.

Morgan currently maps 123 preset keys to exactly one published control.

### Preset-state plugins

Tone King's `jucePluginState` is the same binary `PARAM` record format as its
presets. The Python format layer edits the record and the Swift helper performs
Audio Unit state I/O:

```bash
python3 scripts/probe_state.py --pack toneking --map
python3 scripts/probe_state.py --pack toneking --values ampReverb 0,0.5,1
```

Tone King currently maps 94 of 255 numeric state keys to exactly one control.
Those mappings cover 94 of its 96 published controls; the other two are the
host-only Preset Previous and Preset Next actions.

The map mode is adaptive. For each numeric key it tries up to four distinct
values, preferring values observed in installed presets, and reads both the
plugin-retained state and published controls after every attempt. Its statuses
have precise meanings:

- `mapped`: every effective write moves the same one published control
- `state_only`: the plugin retains an alternate value but no published control
  moves
- `rejected`: the plugin restores the baseline for every alternate
- `no_op`: none of the candidates differs effectively from the baseline
- `ambiguous`: effective writes move different or multiple controls
- `unsupported` / `inconclusive`: the experiment cannot establish a result

Tone King has 94 mapped keys, 158 state-only keys, and one rejected key
(`tempo`) in its saved-preset manifest. State-only and rejected keys are marked
read-only `internal`; they remain in the manifest so parsing and round-trip
inspection stay complete.

Tone King stores switches as binary doubles `0` and `1`. Morgan stores switch
values as the text strings `false` and `true`. The pack's `switch_encoding`
selects the correct writable representation.

### Interpret missing mappings conservatively

A single write that moves nothing proves little. Use adaptive candidates and
separate state retention from control movement. Only classify a key as
state-only when at least one alternate survives plugin readback while no
published parameter moves. Treat rejected, no-op, ambiguous, unsupported, and
inconclusive outcomes separately rather than collapsing them into “unmapped.”

Compare the mapped controls with the complete published parameter list before
declaring coverage. A selector or numeric control that remains unresolved stays
out of recipes until its write path and meaning are established.

## Verify ranges and selector members

Tone King Imperial MKII X sometimes crashes the probe (signal 11) in `values` mode, on
values that answer on the next run. On 2026-11-05 a wrapper that retried a crashed run
through `--binary` let the whole audit finish.

Run the pack audit:

```bash
python3 scripts/audit_manifest.py --pack morgan
python3 scripts/audit_manifest.py --pack toneking
```

The audit rebuilds the Swift helper, reads the parameter table, maps stored keys,
and checks declared facts. It exits nonzero when a declaration disagrees or
cannot be checked.

For numeric ranges, confirm both sources:

- the minimum and maximum display strings published by the mapped control
- values retained in state after writes below and above the declared endpoints

Compare the retained values at float32 precision on both paths — `probe_bounds`
and `BoundsChecker.check` measure the same quantity and must agree about what
"the same" means.

For selectors, use the mapped control's indexed `valueStrings`. The index order
is the stored integer-to-label mapping. Morgan's delay and tremolo note tables
are separate: both are ordered by note duration, but their index offsets differ.

A `switch` is a two-index selector: the plugin publishes both of its labels in
the same `valueStrings` array (`Inactive`/`Active`, `Off`/`On`). Declare them as
`members` and the audit checks them like any other selector. Without them a
switch asserts nothing and nothing about it is tested.

**Writing every index is weaker evidence than reading `valueStrings`.** Writing
the index a control already holds moves nothing and produces no label, so the
baseline member goes unread. `audit_manifest.py` reports those selectors as
partly verified with a count (`20 of 21 declared members produced a label`)
rather than as verified. It is not a failure — the members that answered did
agree — but it is not a completed check either, and it is the same blind spot
that hid three wrong `*EQHpf` maximums through a full audit. Close it by
probing the remainder from a different starting value.

An undeclared selector should remain untouched by recipes. Out-of-range enum
values can be remapped silently rather than rejected.

### A published bound is not always a published number

Tone King publishes every continuous control with raw `minValue`/`maxValue` of
`0`/`1`, whatever the parameter stores: `Delay Time L` publishes `0..1` and
displays `100.00 .. 1100.00`. The raw pair is the normalized control range and
says nothing about the stored unit — only `minString`/`maxString` do, subject to
the pan caveat above. Three of its controls (`delayHPF`, `delayLPF`,
`reverbPreDelay`) publish empty display strings, and reading `0..1` off their
raw bounds would have been a guess that happened to be right for two of them.

## Measure audible behavior

Parameter mapping identifies a control but does not establish what it does to
the sound. Render deterministic audio through the plugin:

```bash
swiftc -swift-version 5 -O scripts/au_render.swift -o /tmp/au_render
for level in 0.005 0.25; do
  /tmp/au_render aumf NMAS NDSP sw50rAmp/sw50rTrebleBoost false /tmp/off.wav $level
  /tmp/au_render aumf NMAS NDSP sw50rAmp/sw50rTrebleBoost true  /tmp/on.wav  $level
  python3 scripts/spectrum_diff.py /tmp/off.wav /tmp/on.wav
done
```

Use identical seeded input for both states. Repeat at widely separated input
levels: a spectral difference that persists across levels indicates filtering;
a difference that grows with level may be saturation. Ensure the amp that owns
the tested control is selected and active.

For a record-state plugin, create a disposable preset with `apply_spec.py` and
pass the resulting state directly:

```bash
/tmp/au_render aumf TKI2 NDSP --state /tmp/toneking-test.xml \
  /tmp/toneking-test.wav 0.005
```

Do not publish audible conclusions from a silent render. Confirm a nonzero peak
first; some Audio Units require host behavior that the minimal offline helper
does not provide.

Current Morgan measurements:

| Control change | Measured effect |
|---|---|
| `sw50rTrebleBoost` off → on | −5.5 dB at 60 Hz; +2.5 dB from 400 Hz to 4 kHz |
| `sw50rBright` off → on | +5 dB at 2.5 kHz; +8 dB at 6.3 kHz; lows unchanged |
| `ac20BassTreble` off → on | −15.6 dB at 60 Hz; about −1 dB at 6.3 kHz |
| `ac20Cut` 0 → 100% | +11 dB at 2.5 kHz; +19 dB at 6.3 kHz |
| `sw50rMid` 0 → 100% | about +7.5 dB broadband; another +2 dB at 1.6–2.5 kHz |
| `sw50rTreble` 0 → 100% | −3.4 dB at 59 Hz; +7.2 dB at 2.5 kHz |
| `*CabPosition` 0 → 1 | +1.4 dB in the low mids; −1.1 dB at 6.3 kHz |

These figures establish direction and rough magnitude for preset decisions.
They are not full transfer functions.

## Measure distortion

Use a sine wave and measure harmonics added by the plugin:

```bash
/tmp/au_render aumf NMAS NDSP pr12Amp/pr12Volume 0.6 /tmp/v60.wav 0.05 sine:222.65625
python3 scripts/spectrum_diff.py --thd 222.65625 /tmp/v60.wav
```

The test frequency must lie on an analysis-bin center. With a 4096-point window
at 48 kHz, bins are 11.71875 Hz apart. `spectrum_diff.py` rejects an off-center
fundamental and reports the nearest valid value.

Distortion depends on both the control position and input level. For PR12,
approximately 5% distortion occurs around 66% volume at the reference input and
around 28% when the input is three times stronger. Treat breakup positions as
input-dependent ranges, and check rendered peak level so output clipping is not
misidentified as plugin distortion.

The full Morgan surface is committed in `packs/morgan/drive_curve.json` and is
reproduced by this exact command:

```bash
.venv/bin/python scripts/measure_drive_curve.py --pack morgan
```

It measures AC20, PR12 and SW50R at 10–100% volume and input peaks 0.015, 0.05,
0.15 and 0.30. Each of its 120 points starts a fresh plugin process; one point
per amp is then repeated and must be byte-exact before the file is written. A
−6 dB output trim supplies headroom without changing the measured THD ratio. The
JSON records that trim, the plugin version, every output peak, and the exact
repeat hashes.

## What a render costs

Measuring one control takes two renders. Matching a preset against a recording
would take hundreds, so the cost of a render decides what is affordable.
`--timings` breaks one down and writes the phases to stderr as JSON:

```bash
/tmp/au_render aumf NMAS NDSP sw50rAmp/sw50rBright true /tmp/on.wav 0.25 --timings
```

| Phase | Morgan, 2 s of audio |
|---|---|
| process spawn and Swift runtime start | 55 ms |
| `AUAudioUnit.instantiate` | 1250 ms |
| build the edited state document | 2 ms |
| write `fullState` | 176 ms |
| settle | 205 ms |
| set formats, `allocateRenderResources` | 5–17 ms |
| generate the excitation | 0.4 ms |
| `renderBlock`, all 188 blocks | 306 ms |
| write and close the wav | 4 ms |
| **wall clock** | **2030 ms** |

The plugin spends 306 ms processing audio and the harness spends the other
1.7 seconds getting to the point where it can — 5.6 times the cost of the work
itself, and instantiating is 62% of a render on its own. Two renders per amp per
control is fine at this price. A search is not.

### The 200 ms settle is not needed

The `usleep(200000)` after writing state was a guess, and `--settle` measures
it. The same state rendered at 0, 5, 10, 25, 50, 100, 200 and 400 ms produces
**byte-identical output at every value** — for a switch, and for a mic change
that reloads an impulse response:

```bash
for ms in 0 5 10 25 50 100 200 400; do
  /tmp/au_render aumf NMAS NDSP sw50rAmp/sw50rBright true /tmp/s_$ms.wav 0.25 --settle $ms
  /tmp/au_render aumf NMAS NDSP cabParameters/leftMicType 5 /tmp/m_$ms.wav 0.25 --settle $ms
done
shasum -a 256 /tmp/s_*.wav   # one hash for all eight
shasum -a 256 /tmp/m_*.wav   # one hash for all eight, different from the above
```

Writing `fullState` costs 176 ms and evidently does the work synchronously. The
default stays at 200 ms, because every measurement above was made with it and
0.2 s is nothing in a one-shot run; anything rendering in bulk should pass
`--settle 0`. Measured on Morgan's XML state path only.

## Render many parameter sets from one instance

`scripts/au_render_server.swift` pays the instantiate once. It allocates once,
then reads render commands as JSON lines on stdin and answers with the peak and
its own timings:

```bash
swiftc -swift-version 5 -O scripts/au_render_server.swift -o /tmp/au_render_server
printf '%s\n' \
  '{"out":"/tmp/a.wav","edits":[{"module":"sw50rAmp","key":"sw50rBright","value":"true"}],"selectAmp":2,"gateOff":true,"amplitude":0.25}' \
  '{"quit":true}' | /tmp/au_render_server aumf NMAS NDSP
```

| | renders/s | per render |
|---|---|---|
| `au_render`, one process per render | 0.50 | 2030 ms |
| `au_render_server`, 20 renders in one process | 2.67 | 375 ms |
| `au_render_server`, steady state after the first | 3.4 | 291 ms |
| four servers in parallel (6 performance cores) | 8.8 | — |

Every command re-edits the state the plugin had at startup, so a sequence of
renders does not depend on the order it was asked for. `edits` writes attributes
in the live XML state; `state` replaces the whole blob, which is what a
record-state plugin needs.

Both harnesses also take `--input` / `"input"`, a 48 kHz mono or stereo file
rendered in place of the generated excitation, with the amplitude argument
applied to it as a linear gain. Measuring a control still wants noise or a sine
— a recording only excites the frequencies it happens to contain — but a preset
can only be judged against a guitar.

### A second render in one instance is not the first

For Morgan, renders from a **fresh process are exactly reproducible**: two
processes, same arguments, byte-identical WAV files. Tone King 1.0.3 disproves
that as a host-wide rule: its fresh-process repeats differ too. Repeatability is
therefore pack- and process-policy-specific, and each committed drive surface
records its own repeat hashes and measured difference.

Renders after the first **in the same instance are not**. Five identical
commands to one server produce five different files, differing from each other
by about −17 dB relative to the signal, correlated at 0.99, with no time offset
between them. None of the obvious explanations survives:

| Tried | Result |
|---|---|
| `reset()` before each render | no change |
| `deallocateRenderResources` and allocate again | no change |
| writing state to a deallocated instance, as the one-shot does (`"isolate"`) | no change |
| rendering and discarding 0.5, 1, 2, 4, 8 s first (`"warmup"`) | −17 to −26 dB, not converging |
| silence in instead of noise | silence out, so nothing is being *added* |

It is the plugin, not the harness: `pedalboard` renders Morgan with the same
−17.4 dB spread across repeats with `reset=True`. The variation is
signal-dependent internal state that only a new instance clears.

What it costs in practice is small, because these are broadband waveform
differences and not tonal ones. Across five repeats, third-octave band levels
move by at most:

| | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| one process per render | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| one instance, repeated | 0.20 | 0.08 | 0.23 | 0.18 | 0.10 | 0.23 | 0.19 | 0.16 | 0.20 |
| one instance, `"isolate"` | 0.02 | 0.08 | 0.16 | 0.07 | 0.06 | 0.06 | 0.03 | 0.00 | 0.00 |

against 1–5 dB for the control changes tabulated above. So: **measure published
facts one process per render**, where the answer is exact and repeatable, and
use the server where hundreds of renders matter more than the last 0.2 dB.
Anything reading a difference smaller than about 0.5 dB out of a reused instance
is reading its own noise.

## Hosting the plugin in-process (retired spike)

A `pedalboard` (JUCE host) spike, `research/spike_pedalboard.py`, rendered the
original plugins in-process: 232 ms per 2 s render against the Swift server's
291 ms, with parameters named and typed. Fed the same noise and default state, the
two hosts differed by **0.12 dB at worst in any third-octave band**; the waveforms
correlated at 0.991 once a **57-sample (1.19 ms)** offset was removed, so a render
is portable between backends but a sample-aligned comparison is not. It was never
driven from a generated preset (Morgan's state is an XML document, its presets
the `morgan\0` record format, and nothing converts between them) and never
adopted. It targeted the retired original editions and was removed on 2026-12-12
with the `host` extra; it is at commit 8246a12a.

## Tone King needs its render resources cycled before it makes sound

Tone King Imperial MKII renders **exact zeros on its first allocation of render
resources**, and renders normally once they have been deallocated and
reallocated. Morgan never needs this. The cycle works either side of the state
write — `isolate` cycles around it, `realloc` after it — so the state write is
not what makes the difference:

```bash
swiftc -swift-version 5 -O scripts/au_render_server.swift -o /tmp/au_render_server
python3 - <<'EOF'
import json, subprocess
import numpy as np, soundfile as sf
from tests import fixtures_audio as fx
sf.write('/tmp/tkdi.wav',
         np.asarray(fx.plucks(seconds=2.0, gap=0.9, seed=13), dtype=np.float32)[:, None],
         48000, subtype='FLOAT')
def run(**extra):
    cmd = dict(out='/tmp/tko.wav', input='/tmp/tkdi.wav', amplitude=1.0); cmd.update(extra)
    p = subprocess.run(['/tmp/au_render_server', 'aumf', 'TKI2', 'NDSP', '--settle', '0'],
                       input=json.dumps(cmd) + '\n{"quit":true}\n',
                       capture_output=True, text=True)
    return [json.loads(l) for l in p.stdout.strip().splitlines() if l.startswith('{')][-1]['peak']
print('plain  ', run())
print('realloc', run(realloc=True))
print('isolate', run(isolate=True))
EOF
```

```
plain   0.0
realloc 0.1525246
isolate 0.1525423
```

`match/renderer_au.py` turns this on by itself: a first render that comes back
silent restarts the server with the resources cycled and tries again. Retrying
inside the same instance stays silent, so the restart is load-bearing. The cost
is one render of about 46 s while the plugin loads its impulse responses, then
370 ms per render — Morgan's cost.

```bash
swiftc -swift-version 5 -O scripts/au_silence_check.swift -o /tmp/silence
/tmp/silence aumf NMAS NDSP     # Morgan    -> peak = 0.5546125
/tmp/silence aumf TKI2 NDSP     # Tone King -> peak = 0.0
```

Both numbers are correct, and the script is deliberately separate from the render
harness so the harness cannot be the variable: it sets no state, edits no
document, touches no parameter. It instantiates, allocates once and renders,
which is exactly the silent path — so it is evidence about that path and never
was evidence about the plugin. It also prints bypass and latency, both 0 for both
plugins, which removes the two properties that would otherwise be the obvious
explanation.

**Do not read silence as a measurement.** A control that appears to do nothing
on a silent render has not been shown to do nothing.

## The X editions need the main run loop to turn once

Morgan Amps Suite X (`aumf MASX NDSP`, 1.0.0) and Tone King Imperial MKII X
(`aumf NTKX NDSP`, 1.0.0) render **exact zeros** through every host here — the
Swift server, `au_silence_check.swift`, and `pedalboard` — and the cause is the
host, not the licence (measured 2026-12-05). The engine starts only when the
process's main run loop turns **after** the plugin's first render call. The
Swift server blocks its main thread on stdin and `pedalboard` never runs the
loop, so neither ever turns it. Evidence:

- Silent renders cost ~9 ms of DSP for 2 s of audio; once the engine runs the
  same render costs ~150 ms. The plugin is skipping its processing, not muting
  its output.
- Turning the main run loop for 50 ms *before* the first render does not help.
  One rendered block followed by a turn of 5 ms or more does, every time. In
  `pedalboard`, three renders came back at peak 0.0; one
  `CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.05, false)` call later the next
  render peaked at 0.913.
- After that one turn nothing else needs it: renders after state writes, amp,
  mic and cab-stereo changes and the `isolate` reallocation were bit-identical
  with and without a further turn.
- Bypass is 0, latency 1.08 ms, and channel capabilities are stereo/mono like
  the original's, so none of those is the explanation. The original Tone King's
  silence (above) is a different fault: a run-loop turn does not fix it.

`learn/au_render_server_bounded.swift` does this turn for the two X subtypes
only (its MAIN-LOOP-PRIME block): one block of silence, then the main run loop
for 50 ms, before the first command. The original plugins skip the block, so
their renders are unchanged (checked bit-identical on Morgan through the
board's render path). Learn renders through X only
(`learn/morgan_edition.py`: `knob_ceiling.Renderer` and every learn renderer
built on `EditionRenderer`; `NDSP_MORGAN_EDITION=original` is refused since
2026-12-12, because the pack declares MASX and that choice rendered X under the
original's label), and stops if X's first render is exact silence. Since 0.7.131 the shipped `scripts/au_render_server.swift` carries the
same block byte for byte, so the product's `AudioUnitRenderer` renders X too,
and the product writes presets that load in X (docs/masx-only-plan.md).

Learn reads presets from Morgan Amps Suite X's folder. Its 108 factory presets
have the original's names; read through learn's reader (an X file's `cabStereo`
read back as both per-side switches), 106 are identical to the original's and
two artist presets have cab stereo off where the original had both sides on.

X keeps the original's state document with one difference that matters for
rendering: the per-side `leftCabStereo` and `rightCabStereo` switches are one
`cabStereo`. X drops the per-side keys when handed an original-layout state (all
four combinations came back `cabStereo="false"`), so the learn renderer sets
`cabStereo` from the left switch. Through the board's mono render on the
original, (left true, right false) rendered bit-identical to (true, true) and
(false, true) the same as (false, false); X with `cabStereo="true"` matched the
(true, false) preset at -50 dB (one preset, 2026-12-05).

### Tone King stays on the original, and retires with it

Learn's Tone King renderers (`learn/every_control.ToneKingRenderer`,
`learn/tk_baseline`) drive the original Tone King Imperial MKII, whose state and
presets are binary PARAM records. Tone King X keeps XML in the `toneking_x`
pack's layout, with chorus depth and rate stored crossed, so moving them is a
translation, not a repoint. No board entry renders Tone King, so they are not
ported (2026-12-05): once the original Tone King is uninstalled they stop with
a message saying so (`morgan_edition.require_original_tone_king`). Port them
when a board entry needs Tone King. The bounded server already primes NTKX.

### Parity with the original (2026-12-05)

Through the board's own render path (`learn.board.render_preset`: a fresh
process, one priming render, `isolate`, 0.25 s trimmed, mono), for brd-model's
15 presets on the self-built songs with their true DIs:

- The original through the changed server stayed bit-identical to the old
  server (2 of 2 checked), and reproduced every sealed J0 exactly (15 of 15).
- X against the original: lag 0; level -0.007 dB mean (-0.057 to +0.007 LUFS);
  difference -52.4 dB relative mean (-42.6 to -59.1); third-octave bands 0.02 dB
  mean absolute, 0.18 dB at most; J0 of X's render scored against the
  original's 0.009 mean (0.005 to 0.015). Every per-song J0 moved by 0.0075 or
  less, and the entry's mean ln against Cen moved by 0.0001 on each half.
- The true presets re-rendered on X against the stored truths: -51.0 dB
  relative mean, J0 0.010 mean (13 songs; the two with unequal cab stereo
  sides, rendered with the left-switch rule: -50.0 and -52.4 dB, J0 0.011 and
  0.010).

By the score these are below what the score can read (0.05). Fresh processes
were bit-exact on both editions, with and without time effects.

**The time effects are not at parity.** With one effect turned on in three of
those presets (the board's 6 s preroll): tremolo stayed at parity (J0 at most
0.015); delay moved J0 by 0.03 to 0.09; reverb by 0.05 to 1.21; the doubler by
0.008 to 3.95 (for one preset the difference was as loud as the render itself,
+0.7 dB relative).
Both editions repeat bit-exact, so this is X's DSP, not noise. No board preset
has a time effect on, so none of the board's numbers above is affected; anything
that turns them on (effects work, the product's presets) has to be measured on X.

Two process properties carry over and one changes. Fresh processes are
bit-exact on X, as on the original, so the board's fresh-and-primed render is
reproducible. A reused instance does not repeat itself on X either, but the
carry-over after a state change lasts longer: on a 4 s section, a second preset
in the same process differed from its fresh-and-primed render by -16.5 dB in
the first 0.5 s, -41 dB in the next 0.5 s and -71 dB in the next, against
-53 dB then the floor on the original. So on X a render whose state differs
from the one before it in its process first renders and discards 1 s of its own
input (`X_CHANGE_WARMUP_S`); a repeat of the same state, like the board's kept
render after its priming render, is not warmed. Measured on the board's 10 s
sections, 0.25 s trimmed, three pairs of brd-model presets: the first 0.5 s went
from -20 to -33 dB without the warmup to -70 to -77 dB with it (the original,
unwarmed: -74 to -88 dB), and every later 0.5 s sat at the original's floor.
J0 did not move either way: its halves start at 1.0 s.

### The product on X: the reference and the warm-up's tail (0.7.131 Phase 2, 2026-12-05)

`match/renderer_au.py` warms every render whose state changed (or the first in a new
process) with Morgan's `calibration.change_warmup_s`, 1 s: the server renders and
discards that much of the render's **own input**, then starts the input again with
**no reset**. At the time learn's `EditionRenderer` did the same, and the product's
renders matched it bit for bit (12 of 12; ledger `phase_masx_product_checks_outcome`);
since 2026-12-07 learn's renders are not warmed (next section). Two things
follow, both measured in that phase:

- **A same-state repeat after `reset()` is not a clean reference on X.** Rendered
  again in the same reused process, a preset's second render starts 8 to 10 dB soft
  in its first 50 ms. Measured against it, every start looked like carry-over (−12 to
  −16 dB in the first 0.5 s, even for a first render with nothing before it to carry).
  Carry-over checks on X compare against the same preset's first render in a **new**
  process, pre-rolled: Tone King X then carried nothing (−62 to −71 dB over the first
  0.5 s).
- **Warmed renders start with the warm-up's tail.** In the DI's exact-zero first 20 ms,
  a warmed render put out about −8 dB (Tone King X, −4 to −8) and −6.5 dB (Morgan X,
  a preset with reverb and delay on) relative to its steady level; a silent pre-roll
  before the DI removes it (−126 to −163 dB). The listening page therefore renders
  1.5 s of silence first on both X packs (1.5 s, not 1 s: the warm-up runs in whole
  512-frame blocks, 48,128 frames for 1 s, so a 1 s pre-roll would let the DI's
  opening into it). Match and search renders, in a reused process, keep the tail: it
  is there in every candidate's render alike, so it does not change which candidate
  is closer, but it is part of every score's audio.

Two more readings from the same phase: the original Morgan, unwarmed in a fresh
process, starts with about 21 ms of exact zeros and reaches full level by 60 to
100 ms (so X and the original are compared from 0.25 s on, as the board's parity
was); and Tone King X, unwarmed, opens with about 27 ms of exact zeros.

### Learn's X renders are not warmed (2026-12-12)

From the board milestone that merged 0.7.131 into learn (#673, 2026-12-07) until
2026-12-12, learn's `EditionRenderer` and `match/renderer_au.py` both tracked the
last state. The child decided the parent would warm, then overwrote the shared
state before the parent compared it, so **no learn render on X was warmed**,
while the renderer's identity and the X recipe (`board_x_parity`) recorded
`change_warmup_s=1`. That covers the shipped generate route's searches and the
canary pinned at its release (`scripts/route_canary.py`). Records from that period
are not wrong about their audio, only about that field; none is edited.

The cleanup kept the audio and removed the duplicate: the parent alone owns the
warm-up, and `EditionRenderer` sets the value it reads to 0 unless a caller asks
for the pack's (`match/renderer_au.py` and `learn/knob_ceiling.py` keep their bytes:
a calibration build and the parked effects freeze pin them). The canary reproduces its release pin (`b6e1edc42aaa`). Turning the
warm-up on for learn would change the product's audited render path. Measured
on the canary preset and riff (Morgan X, isolate=True, a fresh process; segments
0-0.25, 0.25-0.5, 0.5-1, 1-2 and 2-10 s), a render after a knob change against:

| Render after a change | The board's kept render (fresh, primed, unwarmed) | A warmed first render in a fresh process |
|---|---|---|
| Unwarmed (learn, as shipped) | -22.6, -48.3, -79.1, -78.8, -78.7 dB | -16.9, -24.6, -33.4, -46.9, -72.5 dB |
| Warmed 1 s | -4.5, -32.0, -33.0, -41.4, -42.9 dB | -59.2, -64.5, -69.2, -74.9, -74.0 dB |

So the warm-up makes a changed-state render repeat a warmed fresh render, but
moves it away from the board's kept-render convention, which J0 and every sealed
reference use; unwarmed, it is at that convention's floor from 0.5 s (J0's halves
start at 1.0 s). After an amp change alone, with nothing else changed, the
unwarmed render matched the kept render at -134 dB throughout. Whether learn
should warm is a product change with its own parity read, not a cleanup.

### Match on the offline server (0.7.145, measured 2026-12-26)

Until 0.7.145, `match` rendered Morgan X in one reused plugin instance of
`scripts/au_render_server.swift`. That server never tells the plugin that it renders
offline. When a state switches the effects section off (`fxParameters/sectionActive`),
the plugin mutes itself until its main thread has finished the change, which never
happens there. So the first try with the section off was silent, and so was every
later render of the run, whatever its settings.

`match` now renders Morgan through a server that says it renders offline and opens a new
plugin instance for every render (`match/renderer_offline.py`). It was written for Tone
King X (`scripts/au_render_server_offline.swift`); `match` uses its own copy,
`scripts/au_render_server_match.swift`, with the one difference described below. The
figures here were measured on the first, whose steps the copy repeats. On 12 factory presets, four per amp, with a 4 s DI (299 renders, the predictions
written first):

| Check | Result |
|---|---|
| Section off, offline server | plays, 12 of 12 |
| Section off, the reused server | silent at the first one, and at every later render (23 of 23) |
| Offline server, the same presets in another order | bit-identical, 24 of 24 (two processes, with 1 s of warm-up) |
| Offline server, the same preset twice running, no warm-up | bit-identical, 12 of 12 |
| Against a fresh process of the reused server, same lead-in, effects off | -70 to -136 dB, 12 of 12 |
| 4 s of silence before the DI against 1.5 s, effects off | the same for 7 of 12; the other 5 move by -35 to -50 dB |
| 3 s of silence before the DI against 1.5 s, gate at 0 dB, effects off (2026-12-27, the match server) | -18.6 dB on a PR12 preset, -23.8 dB on an AC20 one: at a shut gate the lead-in matters more. It is fixed, so scores still repeat |
| Those 5 with the amp's own spring reverb at 0 | identical, identical, -350, -245 and -81 dB (the prediction was -200 or better; the last missed it) |
| Those 5 as stored, 6.5 s before the DI against 4 s | -34.5 to -50 dB, the same size as 4 s against 1.5 s: a longer lead-in does not settle it |
| The section switch | equals delay and rack reverb off; tremolo and doubler are not in it |
| Seconds a render | offline 0.67 as `match` uses it (60 renders); reused 0.74 (the 13 of 36 that sounded; the silent ones are quicker); a fresh process each 2.04 |

The two rows on those 5 presets are printed output, copied down afterwards; their
script saved only peaks.

What `match` does with this:

- **1.5 s of silence comes before every DI** and is cut off again, so the start-up of a
  render never reaches the DI. On Tone King X a render of that server opens with 1,280
  exact zeros; on Morgan they were not counted. The length changes the PR12's and
  SW50R's spring reverb (probably a modulator that starts with the render; not shown), so
  it is part of the render's identity.
- **No warm-up on a changed state.** A new instance carries nothing over, and a warm-up
  only on a change would make a repeated setting differ from its own first render.
- **`reproducible=True`, band noise 0.** The screen, the shortlist and the starting
  score need one render each instead of three to five. Three things follow: the screen
  freezes a control at a movement under 0.01, always, and no longer at the measured
  spread; the level trim is kept only when it scores better, with no allowance for noise;
  and the EQ fit has no noise floor, so very small corrections get written.
- **The same command again gives the same result.** Its scores come from the folder's
  store and count against the budget as renders do, so an interrupted run ends where the
  whole run would have. A stored score is used only by the scorer that made it: the
  scoring code and the profile's contents are in its key.
- **The build identity hashes** the server's source (not the compiled server, whose bytes
  differ by compiler and Mac), the Python that drives a render, and the edits the plugin
  is sent for a grid over every writable control. So a changed table in the pack's
  manifest is another build, and a reworded note is not.
- **A failure of the plugin or its server stops the run** (exit 2, no score): it never
  sounds, or answers with a short or unreadable file. A silent setting does not.
- **A state that is silent on the server's quiet tone is judged by the DI** (next section).
- **The search space is unchanged**: 125 controls. A run screens only the continuous ones
  that are live under its template, and a switch such as the effects section moves only
  with `--enumerate`.

#### A state that is silent on the quiet tone

Before each render the server plays a -60 dBFS tone until the plugin sounds. The Tone
King X server calls a plugin that gives exact zeros for 94 blocks "not ready" and renders
nothing. On Morgan a valid state can do that, whatever makes it do so, and the first such
state stopped the run. Measured on 2026-12-26 (53 renders, one factory preset per amp):

| Gate on, threshold 0 dB | On the tone |
|---|---|
| PR12, effects section off (as stored) | silent. It sounds with the gate off, the effects section on, the pedal section off, or +24 dB of input gain |
| AC20, effects section on (as stored) | sounds after 14 blocks; silent with the effects section off |
| SW50R, effects section on (as stored) | sounds after 1 block, with the effects section off too |

The gate has to be on, but that is not enough. The AC20's effects section makes a sound of
its own (-244 dBFS with a silent DI), which hides the shut gate. A first rule, that a gate
threshold above the tone's level is what silences it, was written before the sweep and
**rejected** by it: the PR12 sounded at -58, -50, -40 and -30 dB. Why the SW50R and the
PR12 without pedals sound is not known. Where such a preset did render at 0 dB, the played
DI came through at -3 to 0 dBFS, so silence on the tone does not mean a silent setting. A
screen tries that end whenever the gate is on, as it is in 102 of the 107 factory presets.

So `match`'s server renders the DI in that case too, after the same allocation, and says
that the tone gave no sound. If the DI sounds, it is a normal render. If it gives exact
zeros, the renderer makes two more renders, once per setting and DI: a state known to sound,
then the setting again. If the known state sounds and the setting is silent again, it is
scored as silent. If the known state gives no sound, the plugin is down; if the setting now
sounds, the first plugin instance was bad. Both stop the run, and the second render's sound
is never used. These renders are not in the budget's count; `match` prints them on a line
of their own.

Checked on the plugin on 2026-12-27 (402 renders, the predictions and what decides
shipping written first):

| Check | Renders | Result |
|---|---|---|
| The two states above that are silent on the tone, through the DI | 4 | both sound (peaks -2.6 and -3.4 dBFS) and start within 5 ms of the DI. With 3 s of silence before the DI instead of 1.5 s: the same start to 2 samples, each half second within 0.9 dB |
| 13 other extreme settings, and the state known to sound | 14 | bit-identical to the first server's renders, 13 of 13; the known state sounds |
| 12 factory presets in two processes and two orders, no warm-up | 24 | bit-identical, 12 of 12 |
| Morgan's EQ basis | 69 | five repeats identical; at most 0.009 dB per dB from the old basis |
| A `match` screen from that PR12 preset | 86 | ends with a result. The gate's 0 dB end is silent on the tone and gets a score; no failed trial, one silent one (drive 1's level at 0) |
| A `match` with `--enumerate fxParameters/sectionActive` | 97 | none of the 30 trials from the first section-off try on is silent or failed |
| The same on 0.7.144 | 108 | all 30 silent, 17 of them with the section on again |

Not seen on the plugin: a setting silent on the tone and with the DI too, so the two extra
renders and the two faults they can raise have been tested on a stand-in only. The two
matches show that `match` no longer goes silent. They do not show that it sounds closer:
their budgets and references differ.

The listening tools still render Morgan as they did (`scripts/_listening_renderer.py`),
and so does `generate`. Nobody has listened to these renders.

### Cab stereo follows the doubler (measured 2026-12-27)

A preset state can say "doubler on, cab stereo off". Written once into Morgan X or Tone King
X, it plays with cab stereo **on**.

**The rule.** A state write that changes the doubler and leaves cab stereo as the plugin held
it sets cab stereo to the doubler's new value. Every other write leaves it as sent. A new
instance starts with both off, so there "doubler on, stereo off" always comes out on.

| Held before (doubler, stereo) | Sent | Stereo afterwards |
|---|---|---|
| off, off | on, off | **on** |
| on, on | off, on | **off** |
| the other 14 combinations | | as sent |

All 16 were read back from the plugin's own state, on both plugins, without a render. A change
of the amp (Morgan), a mic, a cab switch, a pan or a room did not move the switch. The value
flips during the write; the allocation, the quiet tone and the DI after it change nothing.

**In the sound.** 29 renders of a 4 s DI, the two mics panned apart, predictions written first.
The last column is the difference in dB under the second render, in stereo and in the mono fold.

| Plugin, server | Compared | Difference |
|---|---|---|
| Morgan X, control | off against on, doubler on, each written twice | -10.2 / -10.4 dB |
| Morgan X, `match`'s server | doubler on: off written once, against on | bit-identical |
| Morgan X, `match`'s server | doubler off: off against on | -10.6 / -10.7 dB |
| Morgan X, learn's reused server | doubler on: off as the first render of a process, against on as the first of another | bit-identical |
| Tone King X, control | off against on, doubler on, each written twice | -4.3 / -4.5 dB |
| Tone King X, its offline server | doubler on: off written once, against on | bit-identical |
| Tone King X, its offline server | doubler off: off against on | -9.1 / -10.7 dB |

The reused server gives a different answer later in the same process. The same "doubler on,
stereo off" state plays off when repeated, and on again after a state with the doubler off. Its
doubler runs on between renders, so those later ones were told apart by their third-octave
levels per channel: 0.0 to 0.3 dB from the matching reference, 2.7 to 3.0 dB from the other. A
first version of the rule missed one render; the version above was then right on ten new ones.

**Not shown:** why the plugin does it. A guess: its doubler switch sets cab stereo when it moves,
and a stereo value that did not change is not applied after it.

**Factory presets.** 88 of Morgan X's 102 read (5 left out by name) and all 127 of Tone King X's
store cab stereo off. In all 229 it equals the doubler, so none of them stores the state that
goes wrong. In 2 of each plugin's off ones both cabs are on with the mics panned apart.

**What `match` does with this (Morgan only).** The pack says it, as `set_by` rows of
`search_conditions`:

- Doubler on: cab stereo is not a free control. It is dormant, and a spec carries it on, which is
  what the plugin plays. The reason given: the plugin turns stereo on with the doubler; off with
  the doubler on can't be loaded from a preset.
- Doubler off: cab stereo is live.

**What `apply_spec.py` does with this (both X editions).** `generate` and `edit` write presets
through it. The pack says it, in `set_by_plugin`, and `packs/set_by_plugin.py` does it:

| The spec | Written |
|---|---|
| changes the doubler, says nothing of cab stereo | cab stereo takes the doubler's new value, and the list of changes says so |
| asks for the doubler on and stereo off | stereo on, with a warning that a preset can't load that combination |
| asks for stereo on, the doubler is off in the result | as asked, with a note to check the switch after loading |
| asks for stereo off alone, on a template with the doubler on | as asked, with a warning that it will play on |
| leaves the doubler as the template has it | nothing extra |

Checked without a render over 108 Morgan X and 128 Tone King X factory presets: with a spec that
leaves the doubler alone, sets it to what it already was, or (Morgan) sets only cab stereo, every
file is byte for byte what the writer gave before. The dry recipes turn the doubler off, so on the
14 Morgan presets with it on they now turn cab stereo off too. `generate`'s crunch starts set cab
stereo themselves after the dry recipe, and come out byte for byte as before.

**Limits.**

- Tested with the doubler on and off in our render hosts, not in the plugin's own preset browser.
- Records from before 2026-12-05 came from the original plugin, which was not tested.
- Learn will hold any later render with the doubler on to cab stereo on.
- The writer treats a template in the original's layout the same way. How X loads such a file with
  the doubler changed was not measured.

**A risk that stays.** By the rule measured in our render hosts, not checked in the plugin's own
preset browser: a preset with the doubler off and cab stereo on, loaded straight after one with
the doubler on, may come up with cab stereo off. Whoever loads such a preset should check the
cab's stereo switch.

## Method limits

- Audio Unit metadata covers only published controls.
- Controls with no display strings require state writes, UI inspection, or
  audio measurement.
- Spectral results depend on the excitation, operating point, and nonlinear
  state of the model.
- The state-mapping method requires a decoded, editable state representation.
  `audit_manifest.py` reports `CANNOT VERIFY` when neither its XML mapper nor
  record-state mapper supports the state format.
- Plugin-dependent audits are deliberate local checks, not CI tests.
  `tests/test_audit_manifest.py` covers the comparison logic that does not need
  an installed plugin.

## Evidence rules

- A mapped key/control relationship is established by a state write that moves
  exactly one control.
- A numeric range needs a mapped control and endpoint evidence at **both** ends.
  A control sitting at one end by default cannot supply evidence for that end by
  write-and-read: nothing moves and the state keeps the out-of-range number.
  `reverbPreDelay` is the worked example — it stays undeclared for that reason.
  It is not the only control sitting at an end of its range, though: `ampReverb`,
  `wahPosition` and `chorusMix` do too, and writing past that end is retained
  verbatim there as well. Their ranges stand because the plugin publishes a
  display string for them as a second source. One unmeasurable end is only fatal
  when nothing else covers it.
- A selector table needs the mapped control's indexed labels or an equivalent
  write-and-read experiment covering **every** declared member.
- Audible direction needs deterministic rendering at more than one input level.
- An unresolved value stays undeclared, read-only, or marked `needs_review`.

`packs/loader.py` still rejects arithmetically impossible values through
`UNIT_FLOOR`, such as negative frequency or zero tempo, without treating those
generic constraints as plugin-specific ranges.
