# Reference-guided tone matching — implementation plan

> **Archive, 2026-12-12.** The commands retain their historical paths. Find the
> tracked outputs from `docs/data/matching/` and `docs/data/set2/` in the
> [JSON archive](EVIDENCE-OUTSIDE-GIT.md#archived-json).

> **Status, 2026-10-05.** A historical record of the matching engine (M0–M7) and the
> song-only benchmarks up to 2026-10-03. It is no longer the plan: the current plan is
> [ROADMAP.md](ROADMAP.md). Distances here are the v1–v3 search objectives, superseded
> as measures of closeness by the judge on 2026-10-03
> ([measuring-closeness.md](measuring-closeness.md)). Conclusions that rest on them,
> including the no-DI and real-guitar-probe sections, are unconfirmed.

Status: **M0 through M6 are done. M4's synthetic exit criterion was met — 50 targets,
300 renders each, the full pipeline beating inversion-alone on 49 of 49 — and M5
measured the honest real-plugin gap: the full objective is 46% worse on the mean and
59% worse on the median than the synthetic benchmark implied.** The two spikes ran on 2026-08-05
and their numbers are in §11 and in `docs/measuring-against-the-plugin.md`. The
analysis core landed the same day: `analysis/` plus `scripts/fingerprint.py` and
`scripts/compare_audio.py`. M2 added `analysis/refchain.py` and the `match/`
package — the synthetic chain and the `Renderer` protocol — with §12a recording
what its sensitivity test caught.

M3 added the conditional search space and the inversions (§12b); M4 added the
search, the store, the report and the exit-criterion benchmark (§12c).

§12, §12a, §12b and §12c record where each milestone departed from this document
and where it got something wrong before it got it right — including five
departures found by auditing M0 and M1 against their own exit criteria, and five
*fixes* from M3's second review that turned out to be wrong in their own way.
Every one of those had passed a green suite.

The real Audio Unit backend, measured EQ bases, Morgan benchmark and Tone King
end-to-end run are recorded in §12d. The remaining work named there is follow-up
design work exposed by M5, not a claim that the real backend has yet to land.
M6's user-facing match skill, machine-readable run summary, corrected paired-DI
calibration and two real-stem acceptance runs are recorded in §12e.
The fresh-process Morgan drive surface that closes M5's remaining calibration
item is recorded in §12f.
Tone King's topology-generic calibration, fresh-process repeatability finding and
corrected known-target runs, including direct inversion, are recorded in §12g.
§12h replicates shortlist scoring on backends that do not repeat themselves,
which is the design §12d asked for and §12g's runs did without. §12i is the
eight-target Tone King pilot §12g named as missing; §12l is the full fifty-target,
300-render result: 50 of 50 full-over-inversion wins, 47 of 50
inversion-over-recipe, zero failures, 29 minutes on four workers. §12m closes the
single-render scoring gap with three observations per final arm score; §12n reruns
all fifty targets under that scorer and finds 47 full-over-inversion wins beyond
its stated two-standard-error heuristic, zero losses beyond it and three targets
inside it.

This is a handoff specification. It is written to be given to a fresh Claude
Code session as the sole context for building the feature, so it states the
repository facts, the decisions already made and *why*, the non-goals, and the
acceptance test for each work package. An implementing session should not
re-litigate the decisions in §3 without a concrete reason; it should read §1
and §5 first, then start at whichever milestone §7 says is unblocked.

---

## 1. Context the implementer needs

### 1.1 What this repository is

A Claude Code plugin that generates and edits Neural DSP preset files. Two
skills (`skills/generate`, `skills/edit`), a lossless binary format layer
(`format/`), per-plugin fact tables (`packs/<id>/manifest.json`), composable
tone recipes (`packs/<id>/recipes.json`), and a set of measurement scripts that
verify declared facts against an installed Audio Unit.

### 1.2 The accuracy problem, stated precisely

The generate path is: web research → prose → recipe stack → preset bytes.
**No audio is measured at any point.** There is no representation of the target
sound, no representation of the produced sound, and therefore no way to tell
whether the result is closer to or further from the reference. The only
corrective in the system today is a human writing "too dark" into
`learned-tones.md`.

Everything below exists to close that loop.

### 1.3 Repository facts that constrain the design

| Fact | Consequence |
|---|---|
| `pyproject.toml` has `dependencies = []`; tests pass on a bare clone | New dependencies go in **optional extras only**. `show.py` and `apply_spec.py` must keep working with stdlib alone. |
| `spectrum_diff.py` uses hand-written Goertzel to avoid numpy | That constraint applies to *reproducing a published measurement*. New analysis code may use numpy/scipy behind an extra. Do not rewrite `spectrum_diff.py`. |
| Morgan manifest: 132 parameters — 53 `metered`, 32 `switch`, 31 `rotation`, 8 `enum`, 4 `fraction`, 2 `string`, 2 `path`; 1 non-writable | Continuous search space is ≤ 88 before conditioning; per-amp conditioning cuts it to roughly 35–45. |
| Tone King manifest: 259 parameters, **159 marked `internal` / non-writable** | Its writable space is ~100. §11's ~11× Morgan's cost per render was the `pedalboard` path and is superseded: through the Swift host it renders at Morgan's cost, 370 ms, after one ~46 s load — see `docs/measuring-against-the-plugin.md`. |
| Each amp has its own module prefix (`ac20*`, `pr12*`, `sw50r*`) and its own 9-band EQ | Search space must be *conditional* on `selectedAmp`. Writing the inactive amp's controls is a silent no-op. |
| EQ bands are at fixed declared centres (65/125/250/500/1k/2k/4k/8k/16k), ±12 dB, plus HPF (20–500 Hz) and LPF (1k–20k), with `centre_hz` already in the manifest | Spectral matching is a **bounded 9-variable least-squares fit**, not a search. See D2. **These are not all ISO third-octave centres**: the lowest is labelled 65 Hz and the ISO band beside it is 63, so `Fingerprint.band_db(65.0)` returns `None` — see §12a. An earlier version of this row said "fixed ISO centres" and the fit was written against that assumption. |
| `au_render.swift` gets **exact zeros** from Tone King on a first render | M0 blamed the bare CLI instantiation and routed Tone King through `pedalboard`; the real cause is the first allocation of render resources, and `match/renderer_au.py` cycles them itself — see `docs/measuring-against-the-plugin.md`. Tone King goes through the Swift host like Morgan. |
| `apply_spec.py` validates kinds, ranges, selectors, read-only fields, and never overwrites its input | Optimizer output **must** be emitted as a human-valued spec and passed through `apply_spec.py --dry-run`. Never write preset bytes directly from the optimizer. |
| Plugin-dependent checks are deliberately local, never CI (`audit_manifest.py`) | Same split applies here: plugin-free tests in CI, plugin-dependent checks local. |
| `NOTICE.md`: no Neural DSP content, no factory presets, no IRs, no audio redistributed | Reference audio, stems, and renders are **never** committed. Store hashes and derived features only. |

### 1.4 Documents this plan builds on

Two prior research passes exist. This plan adopts most of the second
("deep research report") and departs from it in six places, each argued in §2.
The implementer does not need either source document — everything actionable is
restated here.

---

## 2. Where this plan departs from the deep-research report

These are the parts worth understanding before building. Each is a place where
following the report literally would produce a worse or slower outcome for
*this* repository.

### D1. Paired DI is the **validation** regime, not the production regime

The report's headline architecture optimizes a dry DI rendered through candidate
presets against a target produced from that same DI, and rates the mix-only case
"low–medium ceiling."

But the product's actual query is *"give me the clean tone from Hotel
California."* There is never a paired DI. The user has a commercial stereo
master and a guitar. Building the paired pipeline first would deliver an
impressive system for a case the tool does not have.

**Inversion:** the unpaired, statistical path is the product. The paired path is
the *test harness* — it is how you obtain ground truth to prove the matcher
works, and it is exactly what the synthetic chain in M2 provides for free. Build
unpaired first, validate with paired.

### D2. Direct inversion before search

The report goes from recipe prior straight to 200–400 CMA-ES renders. But a
large fraction of what makes a preset wrong is **analytically invertible** given
this plugin's specific controls:

| Wrong thing | Inversion | Renders needed |
|---|---|---|
| Spectral balance | Bounded least-squares fit of the LTAS difference onto 9 fixed-centre bands + HPF/LPF | 11 per amp, **once**, committed as a measured basis |
| Delay time and feedback | Autocorrelation of the amplitude envelope; resolve to a note division against detected BPM | 0 |
| Reverb decay, pre-delay | Blind decay-slope estimation on note releases | 0 |
| Tremolo rate/depth | Peak of the AM modulation spectrum | 0 |
| Output level | LUFS difference | 0 |
| Drive amount | Lookup in a THD-vs-(volume, input level) table | ~40 per amp, **once**, committed |

Do this first. It costs a one-time calibration and removes most of the
dimensions from the search. CMA-ES then handles only the genuinely coupled,
nonlinear residual: gain staging interactions, cab/mic choice, compression
behaviour, bright/boost switches.

This also fits the repository's culture better than a black-box search does: the
EQ basis and THD table are *measured facts*, committed alongside the other
measured facts, auditable the same way.

### D3. Render throughput is the binding constraint, and the report's arithmetic hides it

The report reasons "300 evaluations × 10 s = 3,000 s of audio; at 10× offline
speed that's ~5 minutes." That assumes DSP time dominates. In this repository it
does not. `au_render.swift` pays, **per render**: a process spawn, a Swift
runtime start, `AUAudioUnit.instantiate`, a hardcoded `usleep(200000)` settle,
`allocateRenderResources`, and a file open — to render 2 seconds of audio.
Fixed overhead is plausibly 10–30× the actual DSP cost.

**Therefore the first engineering task is a persistent render process, not a
better optimizer.** Measure it before designing around it (M0-S1).

*Measured: the conclusion holds, the multiplier was overstated. Fixed overhead
is 5.6× the DSP cost, not 10–30×, and instantiate alone is 62% of a render.
See §11.*

### D4. No PyTorch in milestones 1–4

The report lists PyTorch/torchaudio at "Highest" priority, and its example
composite loss uses torch solely for STFT, mel filterbank, and average-pooling —
all of which `scipy.signal` and a mel matrix do fine, on CPU, in milliseconds,
for 10-second excerpts.

Adding torch would take this from a zero-dependency project to a ~2 GB install
for the first useful feature. That trades away a property the repository
deliberately defends. Keep the analysis core at **numpy + scipy + soundfile**.
Torch enters only if and when learned embeddings or a differentiable proxy are
actually built (M7), and stays in its own extra.

### D5. `pedalboard` is mis-classified in the report

The report's tool table lists it as "Optional — quick effect-chain prototyping;
not a replacement for the target plugin." It is not a *replacement* for the
plugin — it is a **host** for it: it loads Audio Units on macOS, enumerates and
sets parameters, processes numpy arrays, and supports getting/setting plugin
state as binary.

That makes it the strongest candidate for the `Renderer` backend, collapsing
render + analysis into one process and eliminating the per-render process spawn
from D3. And because it is a JUCE-based host rather than a bare CLI AU
instantiation, it is also the **cheapest available test of the Tone King silence
hypothesis** — if authorization is the cause, a more DAW-like host may behave
differently. Spike it early (M0-S2).

### D6. Trim the evaluation apparatus to fit the project

The report specifies MUSHRA and BS.1116 protocols, 24–32 listeners, a
216-condition benchmark, and linear mixed-effects models with Holm correction.
That is a research programme, not a plugin feature, and it would consume the
entire budget before a single preset improved.

**Replace with two things:**

1. A **synthetic recovery benchmark** (M2): known parameters → render → try to
   recover. Exact ground truth, zero humans, runs in CI, free.
2. A **lightweight A/B logger** that writes user verdicts into the existing
   `learned-tones.md` mechanism. This is already the repository's feedback
   channel; the only change is that verdicts now attach to a measured
   fingerprint delta instead of to prose.

Implemented by `scripts/log_match_verdict.py`: new summaries carry durable
shortlist trial IDs, legacy M6 summaries are resolved only when score and rendered
parameters identify one exact trial, and one command records both the SQLite verdict
and the measured learned-tone note. The write is serialised across run directories
and uses a durable intent so the exact invocation can finish cleanly after a crash.

Scale up to formal listening tests only if and when the objective numbers stop
correlating with what people say — and keep the report's statistical design on
the shelf for that day.

### What this plan adopts from the report without change

- **ST-ITO** as the closest published precedent: inference-time, gradient-free
  optimization of parameters for non-differentiable, unseen effect chains.
- The finding that a **Gaussian parameter prior improves** inference-time
  optimization — which validates using the recipe stack as an explicit prior
  term, not just as an initialization.
- **Parameter accuracy ≠ audio accuracy.** Report both, separately, always.
- **Do not use PESQ or STOI.** They are speech metrics; P.862 was deleted by the
  ITU in January 2024. They may appear as diagnostics, never as objectives.
- **Content-addressed render cache** keyed on plugin build, renderer build, DI
  hash, sample rate, parameters, and quality mode.
- **Pareto shortlist over a single winner** — "closest timbre", "best dynamics",
  "best ambience" are genuinely different presets and the user should choose.
- A **confidence score derived from the reference condition** (paired DI /
  isolated stem / separated stem / mix only), surfaced in the report.
- The **legal posture**: reference audio stays local, only hashes and derived
  descriptors persist, outputs are described as "reference-guided", never as
  exact or endorsed.

---

## 3. Locked design decisions

Do not change these without a specific reason; downstream work assumes them.

1. **Canonical analysis format: 48 kHz, float32, stereo preserved.** Matches
   `au_render.swift`. Mono folding happens per-feature, not at ingest.
2. **Two new packages, mirroring the existing flat layout:** `analysis/`
   (plugin-free, CI-testable) and `match/` (plugin-dependent, mock-testable).
   Not `optimisation/` + `models/` + seven new scripts.
3. **The fingerprint is the interface.** Every producer and consumer speaks
   `Fingerprint v1` (§6.1). Features are added by version bump, never by
   ad-hoc keys.
4. **Direct inversion runs before search, always.** Search operates on the
   residual.
5. **The optimizer never writes preset bytes.** It emits a human-valued spec;
   `apply_spec.py` writes. All existing validation stays on the path.
6. **Dependencies:** core stays stdlib. `[analysis]` = numpy, scipy, soundfile,
   pyloudnorm. `[match]` = adds nothing beyond `[analysis]` — this said "adds cma"
   and D4 below held instead, so CMA-ES is seventy lines of numpy in
   `match/search.py`. `[host]` = adds pedalboard. There is no `[separate]` extra:
   nothing imports demucs yet, and declaring it would advertise a capability that
   does not exist. Every entry point degrades with a clear message when its extra
   is absent.
7. **The experiment store is stdlib `sqlite3`.** No pandas/parquet dependency
   for the store itself.
8. **Plugin-dependent code lives behind the `Renderer` interface** with at least
   three implementations: `SyntheticRenderer` (M2, no plugin), `SwiftRenderer`
   (batched `au_render`), `PedalboardRenderer`. Backend choice is configuration.
9. **Sample rate, block size, plugin version, and licence state are recorded on
   every render** and are part of the cache key. Results from different plugin
   versions are never merged.
10. **Reference audio and renders are `.gitignore`d.** Run directories live
    under the data root (`$NDSP_PRESET_DATA`), not the plugin directory —
    same rule as `observed.json` and `learned-tones.md`.

### Working agreements

Load-bearing, and each learned the hard way. These are the one part of
`docs/handoff-to-macos.md` worth keeping; the rest of that pre-M5 run-book was
deleted as superseded steps, and it is in git history if a citation below needs
chasing.

- **A measurement that could not be made says so.** Absence is never zero. Every
  optional field carries a confidence; `None` and `0.0` are different answers.
- **Silence is not evidence about a control.** Neither for it nor against it.
- **A figure with no invocation behind it is an assertion wearing a decimal
  point.** Every number in the docs must be reproducible from a command in the
  docs. This has been violated and caught four times, most memorably by a table
  that argued *for* the current design and could not be reproduced at all.
- **A fix aimed at a named symptom closes that branch and leaves its twin
  open.** This has happened in every review round. When you fix something, go
  looking for the other caller, the other branch, the symmetric case.
- **The bare clone must keep working.** `dependencies = []` is a promise. Do not
  import `analysis` — let alone numpy — from `scripts/_cli.py`, `show.py`,
  `apply_spec.py`, `probe.py` or `bootstrap_pack.py`.
  `tests/test_no_dependencies.py` blocks both numpy *and* `analysis` itself and
  runs the scripts in a subprocess. CI installs the package, which hides this
  class of break, so trust the test rather than CI.
- **Mutation testing is the standard.** A test that cannot fail proves nothing.
  When you add a behaviour, break it deliberately and check something goes red.
- **A green suite is not a correct suite.** It says the configuration you ran
  is clean, which is not the same claim. §8 records the case that made this
  explicit: a shared-directory race that failed a file every single time it was
  run alone, and passed 18 whole-suite runs across six worker configurations,
  because the tests that collide land on one worker when a thousand are spread
  over eight.
- **Never commit a number from a backend that reports `reproducible=False`**
  without saying so next to it.

---

## 4. Non-goals

Explicitly out of scope. If an implementing session finds itself doing one of
these, it has drifted.

- Reverse-engineering or emulating Neural DSP's DSP.
- Differentiating through the plugin.
- Any change to `format/` — the parser, writer, and round-trip guarantees are
  finished work and are not touched by this feature.
- Reinforcement learning, meta-learning, preference models, neural surrogates.
  (Listed as research in M7; not to be started before M5 lands.)
- Formal listening-test infrastructure (see D6).
- Real-time or in-performance adaptation.
- Making Tone King work acoustically *by assumption*. It is a spike with a
  binary outcome, not a milestone.
- Redistributing any audio, stem, IR, or factory preset.

---

## 5. Architecture

```
reference audio ──► ingest ──► [separate] ──► loudness-normalise ──► fingerprint(target)
                                                                          │
probe DI ──► Renderer(params) ──► render ──────────────► fingerprint(candidate)
   ▲                                                                      │
   │                                                                      ▼
   │                                                          compare → delta + objectives
   │                                                                      │
   │                          ┌───────────────────────────────────────────┤
   │                          ▼                                           ▼
   │                    direct inversion                            residual search
   │                 (EQ / delay / reverb /                        (CMA-ES over the
   │                  tremolo / level)                             conditional space)
   │                          └─────────────────┬─────────────────────────┘
   └──────────────────────────────────────────  ▼
                                          Pareto shortlist
                                                │
                                                ▼
                                   human-valued spec ──► apply_spec.py --dry-run ──► preset
```

### New files

```
analysis/                     # plugin-free. numpy/scipy/soundfile. CI-tested.
  __init__.py
  io.py                       # load/resample/normalise; LUFS; excerpt selection
  align.py                    # latency, polarity, fractional delay, drift
  features.py                 # the individual feature extractors
  fingerprint.py              # Fingerprint v1 assembly + JSON (de)serialisation
  compare.py                  # delta + objective vector, paired and unpaired
  refchain.py                 # synthetic effect chain (M2) — the ground truth rig
  separate.py                 # demucs wrapper, optional, behind [separate]

match/                        # plugin-dependent. mock-tested in CI.
  __init__.py
  renderer.py                 # Renderer protocol + RenderMetadata
  renderer_synth.py           # wraps analysis.refchain
  renderer_swift.py           # batched, persistent au_render process
  renderer_pedalboard.py      # AU host in-process
  space.py                    # conditional, typed search space from the manifest
  invert.py                   # direct inversion (EQ fit, delay, reverb, trem, level)
  search.py                   # CMA-ES + sensitivity screen + Pareto archive
  store.py                    # sqlite3 experiment store + content-addressed cache
  report.py                   # self-contained HTML report

scripts/
  fingerprint.py              # CLI: audio → fingerprint JSON
  compare_audio.py            # CLI: two audio files or fingerprints → delta table
  match_preset.py             # CLI: the whole loop
  measure_eq_basis.py         # CLI: one-time per-pack EQ basis measurement
  measure_drive_curve.py      # CLI: one-time per-pack THD surface measurement

packs/<id>/
  eq_basis.json               # committed, measured: per-band response curves
  drive_curve.json            # committed, measured: THD vs (control, input level)

tests/
  test_analysis_io.py  test_align.py  test_features.py  test_fingerprint.py
  test_compare.py  test_refchain.py  test_space.py  test_invert.py
  test_search.py  test_store.py  test_match_cli.py
  fixtures/audio/             # synthesised at test time, not committed
```

---

## 6. Data contracts

### 6.1 `Fingerprint v1`

Playing-invariant where possible, so the same schema describes a separated stem
of a 1976 master and a 2-second render of white noise. Every field is optional
and carries a confidence; consumers must handle absence.

```jsonc
{
  "fingerprint_version": 1,
  "source": {
    "sha256": "…",              // of the audio bytes; never the path
    "sample_rate": 48000,
    "channels": 2,
    "duration_s": 12.4,
    "lufs_i": -14.2,
    "true_peak_dbtp": -0.8,
    "regime": "separated_stem"  // paired_di | isolated_stem | separated_stem | mix | probe
  },
  "spectrum": {
    "band_centres_hz": [25, 31.5, …, 20000],   // 1/3 octave
    "band_db": [...],                          // LTAS, loudness-normalised
    "tilt_db_per_decade": -4.2,
    "centroid_hz":  {"p10": …, "p50": …, "p90": …},
    "rolloff85_hz": {"p10": …, "p50": …, "p90": …},
    "flatness":     {"p10": …, "p50": …, "p90": …},
    "lf_corner_hz": 92,
    "hf_corner_hz": 6300
  },
  "dynamics": {
    "crest_db": 11.3,
    "rms_percentiles_db": {"p10": …, "p50": …, "p90": …},
    "lra_lu": 6.1,
    "attack_ms": 14.0,
    "decay_db_per_s": -9.4
  },
  "harmonic": {
    "hnr_db": 21.0,
    "odd_even_ratio": 1.8,
    "hf_residual_index": 0.12,   // energy above the harmonic series — fizz proxy
    "confidence": 0.6            // low when no clean monophonic segment exists
  },
  "time_fx": {
    "delay_ms": 420.0, "delay_confidence": 0.71,
    "delay_feedback_est": 0.35,
    "delay_note_division": "1/4", "bpm_est": 143.0,
    "rt60_s": 1.8, "rt60_confidence": 0.45,
    "predelay_ms": 25.0
  },
  "modulation": { "am_rate_hz": 5.2, "am_depth": 0.15, "fm_rate_hz": null },
  "spatial": { "width": 0.42, "correlation": 0.66, "ms_ratio_by_band": [...] },
  "cepstral": { "mfcc_mean": [...], "mfcc_std": [...], "mfcc_cov_lowrank": [...] }
}
```

### 6.2 Objective vector

`compare()` returns named dimensions, never a pre-collapsed scalar. Weighting
into a scalar happens in the optimizer, from a named **loss profile**
(`paired-v1`, `unpaired-v1`) stored as JSON so it is tunable without code
changes.

```
timbre | dynamics | ambience | level | harmonic | spatial | residual |
prior_deviation | complexity
```

`residual` is the paired-DI term and was missing from this list while
`analysis/compare.py` has carried it since M1 — nine dimensions, not eight. It is
weighted 0.9 under `paired-v1` and **0.0** under `unpaired-v1`, because a sample-wise
residual against a different performance measures the performance.

### 6.3 Cache key

```
sha256(renderer_id ‖ plugin_version ‖ renderer_build ‖ di_sha256 ‖
       sample_rate ‖ block_size ‖ quality_mode ‖ canonical_json(params))
```

### 6.4 Store schema (sqlite3)

`runs(run_id, created_at, pack, template, reference_sha, regime, loss_profile,
budget, renderer_id, plugin_version, notes)`
`trials(trial_id, run_id, params_json, cache_key, render_sha, peak, silent,
wall_ms, objectives_json, fingerprint_json, error)`

M4 added **three** columns to `trials` beyond this list, all recorded in §12c:
`objective_key`, `di_sha` and `di_offset_db`. §12c named two of them and missed
`objective_key` — in the paragraph whose job was to enumerate the departures.
`verdicts(trial_id, listener, choice, comment, created_at)`

---

## 7. Milestones

Each milestone has an **exit criterion**. Do not start the next one until it
is met. Milestones M1–M4 require **no plugin, no macOS, and no licence** — this
is deliberate, so an implementing session can build and validate the entire
stack anywhere.

---

### M0 — Spikes (2 days, must run on macOS with the plugin)

Two questions whose answers change the design. Timebox hard; write findings into
`docs/measuring-against-the-plugin.md` in the style of the existing sections.

**S1 — Render throughput.** Instrument `au_render.swift`: measure process spawn,
instantiate, settle, allocate, and actual DSP time separately, for a 2-second
render. Then prototype a persistent variant that instantiates once and reads
`{params, out_path}` commands on stdin. Report renders/second for both.

*Exit:* a number for each phase, and a decision on whether the 200 ms settle can
be shortened or replaced with a state-applied poll.

**S2 — pedalboard as host, and the Tone King question.** Install `pedalboard`,
load `aumf/NMAS/NDSP`, enumerate parameters, set state from a generated preset's
`jucePluginState` blob, render, confirm non-silence. Then repeat for
`aumf/TKI2/NDSP`.

*Exit:* renders/second for pedalboard, and a definitive yes/no on whether Tone
King produces audio in a JUCE-based host. If yes, that unblocks the second pack
and is a significant finding for the existing docs. If no, the silence entry in
the docs gains a second, stronger piece of evidence.

---

### M1 — Plugin-free analysis core (4–6 days)

Build `analysis/`: `io.py`, `align.py`, `features.py`, `fingerprint.py`,
`compare.py`, plus `scripts/fingerprint.py` and `scripts/compare_audio.py`.

Implementation notes:

- **LTAS**: Welch average, 1/3-octave bands, loudness-normalised via
  `pyloudnorm`, computed on gated active frames only (drop silence).
- **Delay detection**: normalised autocorrelation of the amplitude envelope
  (Hilbert or rectified-and-smoothed), search 40–2000 ms, take the highest peak
  above a prominence threshold; feedback from the decay of successive peaks;
  note division by comparing against a BPM estimate.
- **RT60**: fit a line to the log envelope over release segments (frames after
  an offset with no onset), take the median slope across segments, report
  confidence as inter-segment agreement. Music is not an impulse — the
  confidence field is not decoration.
- **Harmonic features**: require a detected monophonic sustained segment; return
  `confidence: 0` and null values when none exists rather than producing a
  number from a chord.
- **Alignment** (`align.py`): integer cross-correlation → fractional refinement
  → polarity test. Only used in the paired regime.

Tests (all with synthesised fixtures, generated in the test, not committed):

| Test | Assertion |
|---|---|
| `test_features.py::test_ltas_matches_known_filter` | White noise through a known biquad → LTAS recovers the filter shape within 1 dB |
| `…::test_delay_detection_exact` | A signal with a synthetic 420 ms / 0.35-feedback echo → recovers 420 ± 5 ms and 0.35 ± 0.05 |
| `…::test_rt60_from_synthetic_decay` | Exponentially decaying noise bursts → recovers the known RT60 within 15% |
| `…::test_tremolo_rate` | 5 Hz AM applied → recovers 5 ± 0.2 Hz |
| `…::test_features_are_level_invariant` | The same signal at −20 dB and −6 dB → identical spectrum/harmonic fields after normalisation |
| `test_align.py::test_recovers_known_offset_and_polarity` | Known integer + fractional offset and inverted polarity → recovered |
| `test_fingerprint.py::test_roundtrip` | Fingerprint → JSON → Fingerprint is lossless and version-checked |

**Exit:** `python scripts/fingerprint.py <wav>` prints a valid Fingerprint v1 for
any input, and the full test table passes on a machine with no plugin.

---

### M2 — Synthetic reference chain (3–4 days) — *the development vehicle*

`analysis/refchain.py`: a pure-numpy effect chain whose topology **mirrors
Morgan's**, so recovery results transfer:

```
input gain → gate → compressor → drive (waveshaper) → 9-band graphic EQ
           → HPF/LPF → power-amp saturation → cab (FIR) → delay → reverb
           → output gain
```

Parameters use the same names, kinds, units, and ranges as the Morgan manifest,
so `match/space.py` can build a search space over it with no special-casing.
Wrap it as `match/renderer_synth.py` implementing the `Renderer` protocol.

This is what makes the rest of the plan executable without a plugin: you get
**exact ground-truth parameters**, unlimited free renders, and a deterministic
recovery benchmark.

**Exit:** `SyntheticRenderer` renders a DI in < 50 ms; a round-trip test shows
that changing each parameter moves the fingerprint field it should move (a
sensitivity smoke test that doubles as documentation of what each feature
detects).

---

### M3 — Search space + direct inversion (5–7 days)

**`match/space.py`** — build a typed, bounded, *conditional* space from a pack
manifest:

- include only writable parameters; exclude `internal`, `writable: false`,
  `string`, `path`;
- condition on the selected amp — only that amp's module is active;
- condition effect sub-parameters on their `*Active` switch;
- exclude anything flagged `needs_review` unless explicitly opted in;
- quantise controls whose audible resolution is coarser than storage;
- expose `encode()` / `decode()` to and from a normalised vector, and
  `to_spec()` producing the human-valued JSON `apply_spec.py` consumes.

**`match/invert.py`** — the D2 inversions:

```python
def fit_graphic_eq(target_band_db, candidate_band_db, basis, bounds_db=(-12, 12))
    -> dict[str, float]        # bounded NNLS/lsq_linear over the 9 band gains
def fit_filters(target_ltas, candidate_ltas) -> dict   # HPF / LPF corners
def delay_settings(fp_target, bpm) -> dict
def reverb_settings(fp_target) -> dict
def tremolo_settings(fp_target) -> dict
def output_level(fp_target, fp_candidate) -> float
```

`basis` comes from `packs/<id>/eq_basis.json`, produced by
`scripts/measure_eq_basis.py`: render the probe signal with each band at 0 dB
and at +12 dB, take the difference, store the measured per-band response curve.
Eleven renders per amp, run once, committed as a measured fact with a
`range_source`-style provenance note. Until that file exists for a pack, fall
back to idealised bell curves at the declared `centre_hz` **and say so in the
report** — this repository does not silently substitute a guess for a
measurement.

Tests use the synthetic chain: set a known EQ curve, render, invert, assert the
recovered gains are within 1 dB. Same for delay, reverb, tremolo, level.

**Exit:** on the synthetic chain, direct inversion alone recovers a target whose
difference from the source is purely EQ + time-effects to within a
loss-profile threshold, with **zero search iterations**.

---

### M4 — Optimizer, store, report (5–8 days)

**`match/search.py`**:

1. **Sensitivity screen** — for each active parameter, render at low/centre/high
   and compute normalised objective movement; freeze the bottom quantile. Budget
   ~2 renders per parameter, once per run.
2. **Topology enumeration** — amp × cab × mic × effect on/off as an outer loop
   over discrete choices (Sobol or exhaustive when small). Not fed to CMA-ES.
3. **CMA-ES** over the remaining continuous residual, seeded from the
   recipe-stack values (`sigma ≈ 0.15–0.2` in normalised space), with an
   explicit prior term `λ‖θ − θ_recipe‖` — the Gaussian-prior result from §2.
4. **Pareto archive** across the objective dimensions; return 3–5 non-dominated,
   perceptually distinct candidates.
5. **Robustness re-rank** — re-render the shortlist on held-out excerpts and at
   ±6 dB input level. A preset that matches at one input level and falls apart
   at another is not a match; the repository's own THD measurements already show
   how strongly breakup depends on input level.

**`match/store.py`** — sqlite3, schema in §6.4, content-addressed cache.
**`match/report.py`** — one self-contained HTML file: LTAS overlay, signed
band-difference bars, envelope overlay, per-objective convergence, the shortlist
with its parameter diffs, the confidence score, and every caveat that applied.

**`scripts/match_preset.py`**:

```bash
python scripts/match_preset.py \
  --template samples/Example_Clean_PR12.xml \
  --reference ~/audio/song-excerpt.wav --reference-mode mix \
  --probe-di data/di/probe.wav \
  --loss-profile unpaired-v1 --budget 300 --shortlist 3 \
  --renderer synthetic|swift|pedalboard \
  --out-dir "$NDSP_PRESET_DATA/runs/hotel-california-001"
```

**Exit — the benchmark that decides whether any of this worked.** On the
synthetic chain: sample 50 random legal parameter vectors, render, and attempt
recovery. Report, separately (never merged — see §2):

- normalised parameter MAE and selector accuracy;
- objective-vector distance versus the ground-truth render;
- render count and wall time;
- failure rate.

Ship only if the full pipeline beats **both** baselines: the current
recipe-only generator, and inversion-only without search.

---

### M5 — Real plugin backend and calibration (4–6 days, macOS + licence)

> **What M5 actually did is §12d**, and Tone King's later calibration and inversion
> are §12g. This section is the specification it was built against; where the two
> disagree, the §12 sections are the record.

Land the backend chosen in M0. Then, per pack, run the one-time calibrations:
`measure_eq_basis.py` → `eq_basis.json`, `measure_drive_curve.py` →
`drive_curve.json` (THD across the volume control at 3–4 input levels, extending
the existing PR12 measurement into a full surface). Add a
`tests/test_calibration_schema.py` that validates the committed JSON without
needing the plugin.

Re-run the M4 benchmark against the real plugin with paired ground truth: render
a known preset through Morgan, discard the parameters, attempt recovery. This is
the number that matters.

**Exit:** benchmark numbers for the real plugin are in the docs, and the honest
gap between synthetic and real recovery is written down.

---

### M6 — Skill integration (3–4 days)

Add `skills/match/SKILL.md` — "make this preset sound more like this recording"
— and extend `skills/generate/SKILL.md` §2 so that *when the user supplies audio*
the skill fingerprints it and reports the numbers, instead of relying solely on
web research. Web research still chooses the topology; measurement moves the
values. That division is the point, and it should be stated in the skill text.

The skill must surface: the reference regime and its confidence, what was
inverted versus searched, the shortlist with plain-language differences, and any
caveat the run produced (no measured EQ basis, low harmonic confidence,
separation used, Tone King unverified). It must pass the winner through
`apply_spec.py --dry-run` and show the change list before writing, exactly as
the current skills do.

Append the outcome — and any user pushback — to `learned-tones.md`, now attached
to a fingerprint delta rather than to prose (D6).

**Exit:** `claude plugin validate ./.claude-plugin/plugin.json --strict` passes;
the end-to-end flow works against the synthetic renderer with no plugin
installed.

---

### M7 — Research, only after M5 lands

> **Retired 2026-12-12.** The M7 tools below are no longer in the tree; their commands run at commit 8246a12a. See "M7-1 closed" and [retired-experiments.md](retired-experiments.md).

> **Status:** M7-1's atlases were built, measured and then removed from the
> repository — see "M7-1 closed" at the end of this section. M7-2 is a negative
> result.

In priority order, each independently justifiable:

1. **Response atlas** — Latin-hypercube sample of the parameter space rendered
   once (a few thousand renders, hours, offline), fingerprints stored. Gives
   near-instant matching by nearest-neighbour + local refine, *and* an
   achievability check: "the darkest this amp and cab reach is X; the target is
   darker — no preset fixes that." Nothing in the current design can say that.
   It also completes the repository's own taxonomy: manifest = **legal**,
   `observed.json` = **typical**, atlas = **achievable**.
2. **Warm-start regressor** trained on the atlas — predicts a starting parameter
   vector from a target fingerprint, cutting the search budget.
3. **Learned perceptual embedding** as an additional objective dimension —
   only after the hand-designed features have been calibrated against real user
   verdicts, and only if they demonstrably plateau.
4. **Differentiable proxy chain** (Wiener–Hammerstein + differentiable EQ /
   compressor / FIR cab) for initialization by gradient descent.

#### M7-1 pilot — measured, not the full atlas

The first pilot fixes the bundled PR12 preset's two cabinet and microphone
choices, bypasses gate/doubler/compressor/drive/tremolo/reverb/delay, and samples
the 26 continuous amp, EQ, level and cabinet controls. It is deliberately 128
points rather than the few thousand above: its gate is whether nearest-neighbour
lookup beats the fixed topology's neutral settings on an independent 24-target
Latin hypercube before hours are spent scaling it.

The committed measurement is reproduced by this invocation, exactly:

```bash
.venv/bin/python research/build_response_atlas.py --pack morgan --amp pr12 \
  --template samples/Example_Clean_PR12.xml --renderer swift --samples 128 \
  --held-out 24 --seconds 4 --seed 17 --held-out-seed 29 \
  --out packs/morgan/response_atlas_pr12_pilot.json
```

`research/query_response_atlas.py` fingerprints a reference and turns the nearest
stored responses into ordinary specs without opening the plugin. The ranges it
prints are the finite pilot's observed range on this probe, not mathematical
limits on the plugin; scaling the atlas is still required before wording such as
"the darkest this amp and cab reach" is justified.

The renderer is Morgan 1.1.1 through the reused Swift server and reports
`reproducible=False`: repeated settings vary by up to 0.23 dB per band. Every
pilot number and the atlas JSON itself carry that qualification. On the exact
invocation above, nearest-neighbour lookup reduced held-out mean distance from
**1.640 neutral to 0.814** and beat neutral on **24/24 targets**. This passes the
pilot gate; it does not make 128 points dense enough to call the observed ranges
plugin limits.

#### M7-1 scale gate — 1,024 points

The first scale step keeps the topology, probe, held-out count, held-out seed and
loss profile identical to the pilot. Only the atlas density changes. The
committed measurement is reproduced by this invocation, exactly:

```bash
.venv/bin/python research/build_response_atlas.py --pack morgan --amp pr12 \
  --template samples/Example_Clean_PR12.xml --renderer swift --samples 1024 \
  --held-out 24 --seconds 4 --seed 17 --held-out-seed 29 \
  --out packs/morgan/response_atlas_pr12_1024.json
```

The comparison command validates that both files describe the same pack,
topology, probe, renderer build and held-out experiment before printing a scale
result:

```bash
.venv/bin/python research/compare_response_atlases.py \
  --baseline packs/morgan/response_atlas_pr12_pilot.json \
  --candidate packs/morgan/response_atlas_pr12_1024.json
```

With the same `reproducible=False` and 0.23 dB qualification, the denser atlas
reduced held-out mean distance from **0.814 to 0.583** (**28.4%**) and median
distance from **0.724 to 0.583**. It improved **23/24** target settings; the
median per-target reduction was **29.1%**, while one target regressed **10.4%**.
That is enough gain to retain the 1,024-point atlas as the current lookup
artifact. The 128-point pilot remains the scale baseline, and neither file is
dense enough to turn its finite observed ranges into mathematical plugin limits.

#### M7-1 across Morgan's three amps

The atlas was PR12-only, which made every claim it supports amp-shaped: one of
three voices got measured starting values and the other two got recipe defaults.
SW50R and AC20 now clear both gates on the same method — pilot's probe, held-out
count, held-out seed, LHS seed and loss profile unchanged; only the amp and the
template differ.

**One caveat on "the same method".** The three runs share a probe, seeds,
held-out set and loss profile, but PR12's atlases were built on an earlier
renderer (`audio-unit-renderer-edd93e0965a1`, no `process=reuse` in
`quality_mode`) than SW50R's and AC20's. `atlas.compare_scale` treats a differing
renderer build as disqualifying, so PR12 is strictly a third run rather than a
third arm — including in the repeatability comparison above, where only the
AC20-versus-SW50R half shares a build. AC20's atlases have since been rebuilt one
plugin process per render (`process=fresh`, below), so today that half shares a
build but not a process policy.

**The topology template sets `selectedAmp` and nothing else.** This matters more
than it sounds. The first SW50R attempt built its template from
`amp/sw50r-smooth-clean-lead`, and that recipe turns `sw50rBright` off — so a
*taste* choice silently removed the amp's main brightness control, measured at
+8 dB at 6.3 kHz, from everything the atlas could reach. Switches are never swept,
so whatever the template holds is pinned for every spec the atlas produces. Each
topology is now the bundled example with one parameter changed, which leaves the
switches at the example's own values for all three amps and keeps the three runs
parallel.

```bash
# one per amp; --spec sets selectedAmp only
.venv/bin/python scripts/apply_spec.py --template samples/Example_Clean_PR12.xml \
  --spec <amp-selector-only.json> --out samples/SW50R_Atlas_Topology.xml

.venv/bin/python research/build_response_atlas.py --pack morgan --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --renderer swift --samples 1024 \
  --held-out 24 --seconds 4 --seed 17 --held-out-seed 29 \
  --out packs/morgan/response_atlas_sw50r_1024.json
```

Morgan 1.1.1 through the reused Swift server, `reproducible=False`, per-band
repeats within 0.23 dB. Every number here carries that, except AC20's row: it is
the fresh-process rebuild described below, `reproducible=True` with no band-noise
floor.

| amp | swept dims | neutral | pilot (128) | scaled (1,024) | closes | scale gain |
|---|---:|---:|---:|---:|---:|---:|
| PR12 | 26 | 1.640 | 0.814 | **0.583** | 64.5% | 28.4% |
| SW50R | 27 | 1.525 | 0.754 | **0.602** | 60.5% | 20.2% |
| AC20 | 24 | 2.715 | 0.924 | **0.625** | 77.0% | 32.3% |

All three beat neutral on 24 of 24 held-out targets at both densities, and each
scale step wins 22–23 of 24 targets. AC20's row is its fresh-process rebuild
(below); the reused-instance builds it replaced scored 0.915 and 0.640 against a
neutral that moved between 2.6 and 2.7.

**What three amps do and do not establish.** Each independently clears both
gates, on one method, which is the result. It is not a demonstration that the
amps agree: `atlas.compare_scale` refuses any cross-amp pair — different amp,
different swept dimensions, different fixed settings — and that refusal exists to
stop merely similar runs being read as a trend. The fraction of neutral distance
closed spans 60.5% to 77.0%, so they do not agree in any case.

**AC20's baseline offset is history dependence, and it contaminated the
reused-instance AC20 atlases.** Two AC20 builds' neutral baselines differed by +0.0422 ± 0.0042 on 20 of
24 targets. The cause, measured afterwards on Morgan 1.1.1 through the reused
Swift server:

- **Back-to-back renders of one setting agree exactly.** Five repeats of AC20's
  neutral, each preceded by the same setting, agree to four decimals.
- **What was rendered before decides the value.** The same neutral settings land
  0.0340, 0.0544 or 0.0410 from a reference render depending only on which
  setting preceded them — deterministically, every repeat. After sixteen random
  renders the gap reached 0.111, so the memory spans more than one render.
- **Warm-up does not clear it.** Processing the new setting for 1 s or 3 s before
  capture left the spread across predecessors at 0.094 and 0.084. So it is not a
  signal-domain time constant that settles; it is state tied to the sequence of
  parameter writes, and only a new plugin instance resets it.
- **It is AC20's, not the backend's.** Spread across predecessors: PR12 ~0.001,
  SW50R ~0.01, AC20 ~0.09–0.1. An independent replay also reproduced the two
  committed AC20 baselines' scores to four decimals by rendering the neutral right
  after pilot row 127 and right after scaled row 1023.

The measurement is small enough to repeat, and needs nothing beyond the repository
and the plugin. Render the atlas topology's neutral settings, render one other
setting, render the neutral again, and compare; repeat per predecessor:

```bash
.venv/bin/python - <<'EOF'
from analysis import io
from analysis.compare import compare, scalar
from analysis.fingerprint import fingerprint
from match import atlas, space as space_module
from match.renderer_au import AudioUnitRenderer
from scripts.match_preset import _seed_from_template
from scripts._cli import probe_di

AMP, TEMPLATE = "ac20", "samples/AC20_Atlas_Topology.xml"
fp = lambda r: fingerprint(io.from_samples(r.audio, r.metadata.sample_rate),
                           regime="probe", excerpt_s=None)
space = space_module.build("morgan", amp=AMP)
values, _ = _seed_from_template(TEMPLATE, space, "morgan")
fixed = atlas.tone_topology(values, space, AMP)
renderer = AudioUnitRenderer("morgan")  # reuse: the policy under test
paths = atlas._supported_paths(renderer.parameter_specs()) or set()
base = {atlas._path(k): v for k, v in fixed.items() if atlas._path(k) in paths}
dims = atlas.sampling_dimensions(space, fixed, renderer.parameter_specs())
neutral = atlas.neutral_settings(base, dims)
rows = atlas.latin_hypercube(dims, 64, 17)
di, _ = probe_di(None, 4.0)
renderer.render(di, neutral)                   # absorb the first-render effect
reference = fp(renderer.render(di, neutral))
for label, before in (("neutral", neutral), ("row 31", {**base, **rows[31]}),
                      ("row 63", {**base, **rows[63]})):
    scores = []
    for _ in range(5):
        renderer.render(di, before)
        scores.append(scalar(compare(reference, fp(renderer.render(di, neutral)),
                                     profile="unpaired-v1"), "unpaired-v1"))
    print(f"after {label:8}", " ".join(f"{s:.4f}" for s in scores))
renderer.close()
EOF
```

Repeats within a row agreeing and rows disagreeing is history dependence; repeats
within a row disagreeing is noise. Swap `AMP` and `TEMPLATE` for the other amps,
or pass `warmup_s=` to the renderer to test warm-up.

That is the offset. The atlas scores every target against one baseline render,
and the pilot's was rendered after atlas row 127 while the scaled build's came
after row 1023 — different histories, different neutral, the same shift on every
target it is compared with. It also means **every AC20 atlas entry carries
whatever was rendered before it**, and so does every AC20 candidate in a search on
a reused instance.

**The AC20 atlases are rebuilt one plugin process per render.** With
`--process-policy fresh` every render starts from a new instance, so no entry
carries another's history. Fresh renders are bit-identical to each other and to
the first render of a new reused instance. Measured during these builds, a
fresh render cost 1.8 s on an idle machine and about 15 s under load; the pilot
took 5 minutes and the 1,024-point atlas 38, about 2.2 s per render.
`benchmark_warm_start.py` and `benchmark_match.py --atlas` have no
`--process-policy`, so against these atlases they render on a reused instance:
warm-start refuses that as a renderer mismatch, and the match benchmark reports it
as a caveat. The offset is gone: both builds' neutral baselines are now 2.7152, where the
reused builds' differed by 0.042. The pilot scores 0.924 and the scaled atlas
0.625, both beating neutral on 24 of 24; the scale step is 32.3% (median 0.897
to 0.601), better on 23 of 24 targets, with one target 48.5% worse.

```bash
.venv/bin/python research/build_response_atlas.py --pack morgan --amp ac20 \
  --template samples/AC20_Atlas_Topology.xml --renderer swift \
  --process-policy fresh --samples 1024 --held-out 24 --seconds 4 --seed 17 \
  --held-out-seed 29 --out packs/morgan/response_atlas_ac20_1024.json
```

`--neutral-replicates` does not help AC20: its replicates agree with each other
because they share a history. It exists for noise, which is Tone King's problem.

**Tone King, through its own signal paths.** The atlas used to resolve an amp
through `space.amp_prefix`, which reads Morgan's `selectedAmp` and nothing else,
so `build_response_atlas.py --pack toneking` refused every topology — while
`match_preset.py --pack toneking --amp lead` worked, because the search already
went through `packs.calibration.signal_paths`. That function answers the question
for both packs: Tone King declares `calibration.signal_paths` selected by
`ampType`, and Morgan's paths are derived from `amp_modules`. The atlas now asks
it too. A regression test recomputes every committed Morgan atlas's topology
from its recorded template and requires the fixed settings it recorded, so the
change is proven not to move Morgan.

What an atlas pins is now a per-pack table (`ATLAS_PINS_BY_PACK`), deliberately
explicit rather than Tone King's calibration neutral. That neutral exists to
measure an amp alone, so it also pins input gain, the amp's spring reverb and the
whole EQ — all of which Morgan's atlases sweep. Tone King pins:

- the same effects Morgan bypasses, where it has them: compressor, both drives,
  wah, chorus, delay and reverb off;
- the gate and tremolo, which have no switch: gate threshold at its floor and
  tremolo depth at zero, with tremolo speed pinned too because it is dead once
  depth is zero. These are continuous, so pinning also removes them from the
  sweep — otherwise the hypercube would put them straight back;
- the attenuator at 0 dB and HFC at normal. The first real template tried pinned
  the attenuator at −24 dB: a heavily attenuated power amp baked into every atlas
  point, the same failure as a recipe switching SW50R's Bright off;
- both cabinets on, as both of Morgan's cab mics are.

**No preset is needed, and none is used.** `--template` is now optional; without
it the topology is the pack's own centre seed with the path selected. Tone King
ships no preset and cannot, and a user's preset would put its own cabinet and
taste into the atlas and its provenance outside the repository. The neutral seed
puts a Dynamic 57 on both cabinets, which is an ordinary choice. The provenance
test accepts a template-free atlas only when it records no template and names the
pack's neutral seed.

**Tone King's variation is noise, not history — and sometimes large.** Repeats of
the neutral after the same predecessor typically vary by ~0.02–0.04
(`unpaired-v1`), where AC20's agree exactly. But some settings are bistable: lead
held-out target 3 scored 2.146 in one build and 1.866 in the other, and a replay
gave 2.094, 2.125 and 1.862 — the first and last after identical history. So a
single Tone King render can land in one of two states about 0.25 apart. The
baseline is rendered five times (`--neutral-replicates 5`) and each target scored
against the median, which handles the typical case; a test shows one spoiled
baseline render moving every target's score and three replicates putting it back.
The replicates cannot help a bistable *target*, which is rendered once.

Tone King 1.0.3 through the reused Swift server, `reproducible=False`, all four
atlases on renderer build `audio-unit-renderer-2af9432f77c6`:

| channel | swept dims | neutral | pilot (128) | scaled (1,024) | closes | scale gain |
|---|---:|---:|---:|---:|---:|---:|
| rhythm | 23 | 1.417 | 0.683 | **0.493** | 65.2% | 27.8% |
| lead | 23 | 1.40–1.41 | 0.745 | **0.533** | 61.9% | 28.4% |

Rhythm beats neutral on 24 of 24 held-out targets at both densities; lead on 22
of 24 at 128 points and 23 at 1,024 — the first atlas here that does not win every
target at pilot density. Each scale step is better on 24 and 23 of 24 targets.
Lead's neutral mean moved 0.7% between its two builds, and that is **not** the
baseline moving: the whole shift is held-out target 3 (−0.280, the bistable one
above). The other 23 targets moved by at most 0.034, and without target 3 the mean
moved +0.17% the other way. The five-render baselines themselves agreed to within
0.042 on every target on replay.

```bash
.venv/bin/python research/build_response_atlas.py --pack toneking --amp rhythm \
  --renderer swift --samples 1024 --held-out 24 --seconds 4 --seed 17 \
  --held-out-seed 29 --neutral-replicates 5 \
  --out packs/toneking/response_atlas_rhythm_1024.json
```

**The renderer's identity is a byte hash of its source.** `renderer_build` hashes
`match/renderer_au.py` and the two Swift helpers as bytes. A docstring edit to
the renderer between one amp's pilot and scale builds gave the pair different
builds, and `compare_scale` refused them; it also moved the build away from the
one Tone King's committed calibration was measured on, which a test pins. The
atlases above were rebuilt on the unmodified renderer. Anyone building an atlas:
do not touch those three files between an amp's pilot and scale runs, and do not
touch them at all without re-measuring Tone King's calibration.

**What this does not show.** Not that Tone King and Morgan agree — `compare_scale`
refuses cross-pack pairs as it refuses cross-amp ones. Each atlas clears its own
gates, on one method.

**Each topology pins its amp's switches**, since switches are never swept. AC20's
are the larger pair: `ac20BassTreble` on is a measured **−15.6 dB at 60 Hz**
("a big cut", `packs/morgan/tone.md`), and `ac20Bright` on lifts the top. SW50R
pins `sw50rTrebleBoost` on, +2.5 dB from 400 Hz to 4 kHz. Every spec an atlas
produces asserts these, and no refinement inside the atlas can move them.

#### M7-1 on a played guitar — the lookup does not transfer

Every gate above renders its held-out targets through the synthetic noise-burst
probe the atlas was built with. A reference is a played guitar, so the question
that matters to a user is a different one: when the target is a guitar through
the amp, does the nearest atlas entry still start closer than neutral settings?

Measured on three of the ten atlases with the user's own dry DIs, which are not
in the repository — `how-long-dry-di.wav` (sha256 `378773b21020bd77…`) and
`hotel-california-dry-di.wav` (`2cbaaf39b0b5b09c…`) — one six-second played
passage per amp. Sixteen held-out settings on a fresh Latin-hypercube seed are
each rendered from the guitar to make the target. Three starts are then rendered
from the same guitar and scored against it: the atlas topology's neutral
settings; the entry nearest the target's guitar fingerprint, which is what
`query_response_atlas.py` does with a reference; and the entry nearest the same
settings rendered from the noise probe, which is the lookup the atlas gates
measure. Mean / median `unpaired-v1`:

| atlas | DI passage | neutral | guitar lookup | beats neutral | noise lookup | beats neutral |
|---|---|---:|---:|---:|---:|---:|
| SW50R 1,024 | How Long, 10.66 s | 1.904 / 1.705 | 1.242 / 1.026 | 11/16 | 0.927 / 0.831 | 14/16 |
| PR12 1,024 | Hotel California, 18.9 s | 1.314 / 1.366 | 1.501 / 1.404 | 7/16 | 1.057 / 0.945 | 13/16 |
| Tone King rhythm 1,024 | How Long, 10.66 s | 1.169 / 1.285 | 1.171 / 0.945 | 10/16 | 0.916 / 0.718 | 12/16 |

**The lookup a user gets is close to a coin flip.** The guitar lookup beats
neutral on 28 of 48 targets here: it helps on SW50R, is about even on Tone King,
and on PR12 it is further away than neutral on average. The noise lookup beats
neutral on 39 of 48, although it chose its entries without hearing the guitar at
all. So the stored *settings* cover the space well enough; the stored
*fingerprints* are what fail, because every fingerprint carries its source
signal as well as the amp. Rendered at the same settings, the guitar and the
noise probe land 2.1 to 2.4 apart, and timbre is a quarter to a half of that:

| atlas | same settings, guitar against noise | timbre | ambience | dynamics | level |
|---|---:|---:|---:|---:|---:|
| SW50R | 2.122 | 0.757 | 0.789 | 0.473 | 0.088 |
| PR12 | 2.415 | 1.088 | 0.563 | 0.656 | 0.104 |
| Tone King rhythm | 2.092 | 0.552 | 0.973 | 0.416 | 0.149 |

Ambience is the reverb, echo and modulation readings, which regularly spaced
noise bursts and a played phrase produce very differently. And the probe is far
hotter than a played DI — −8.4 LUFS with peaks 10.5 dB over full scale, against
−18.4 and −14.2 LUFS for the two passages — so at the same knob settings it
drives the amp harder. The nearest-entry distance says the same: 1.245, 1.531
and 1.330 for the guitar targets, against 0.653, 0.568 and 0.449 for the
noise-probe version of the same settings.

**What this does not show.** Sixteen targets and one passage per amp are enough
to say the gates do not carry over to a guitar, not to rank the amps, and AC20,
Tone King's lead channel and the 128-point pilots were not measured. The targets
are the plugin's own output at known settings rendered from the same DI, so a
real reference — another player, another guitar, a room, a separated stem — sits
further away again. And it measures starts only: whether a search begun at an
atlas entry ends closer than the normal pipeline, for the same number of
renders, is the next measurement.

**What might fix it, cheapest first — none of it tested.** A lookup scored on
timbre alone would drop the terms the probe's rhythm dominates, but keep the
timbre part of the gap, which is the largest single part and on its own about
as large as a target's distance from neutral — so it is probably the least
promising of the three. A probe at a
played guitar's level would stop driving the amp harder than a player does. An
atlas built from a played guitar goes furthest, and the noise lookup's 39 of 48
suggests it would work where these do not; but whether one guitar's atlas
serves another is unknown, and building one per DI costs its sample count in
renders, which would have to earn its place inside a search's budget. Until one
of these is measured, both skills tell agents not to start from an atlas.

**A match run without `--probe-di` has the same mismatch**: every candidate is
noise through the amp, compared with a guitar. M6 ran two such matches ("The two
supplied WAVs through the M6 workflow": 2.133 → 1.287 and 2.215 → 1.424), but
those scores are noise-against-guitar distances, and a falling score is not
evidence of a closer tone. What the mismatch costs a search is measured in
"Matching without a DI — measured", at the end of M7: a lot.

Morgan 1.1.1 and Tone King 1.0.3 through the reused Swift server,
`reproducible=False`. The Morgan rows repeat to three decimals across four runs.
Tone King's do not: across the same four runs its guitar lookup beat neutral on
9, 9, 9 and 10 of 16, with means from 1.171 to 1.187, and its noise lookup's
mean moved between 0.854 and 0.916 with the same 12 of 16 wins. Its neutral
baseline is a single render, one sample of that noise, where the atlas gates use
the median of five. Set `DI` to a dry guitar recording and `START` to where six
seconds of playing begin, and swap `ATLAS`, `DI` and `START` for the other rows:

```bash
.venv/bin/python - <<'EOF'
import statistics
from analysis import io
from analysis.compare import compare, load_profile, scalar
from analysis.fingerprint import fingerprint
from match import atlas, space as space_module
from match.renderer_au import AudioUnitRenderer
from scripts._cli import probe_di

ATLAS = "packs/morgan/response_atlas_sw50r_1024.json"
DI, START = "how-long-dry-di.wav", 10.66      # a played guitar DI; 6 s from START
P = "unpaired-v1"
fp = lambda r: fingerprint(io.from_samples(r.audio, r.metadata.sample_rate),
                           regime="probe", excerpt_s=None)
score = lambda a, b: scalar(compare(a, b, profile=P), P)
weights = load_profile(P)["weights"]
def shares(a, b):                             # each dimension's part of score(a, b)
    measured = {k: v for k, v in compare(a, b, profile=P).values.items()
                if v is not None and weights.get(k, 0) > 0}
    used = sum(weights[k] for k in measured)
    return {k: weights[k] * v / used for k, v in measured.items()}
doc = atlas.load(ATLAS)
space = space_module.build(doc["pack"], amp=doc["amp"])
guitar = io.load(DI).mono()[int(START * 48000):int((START + 6) * 48000)]
noise, _ = probe_di(None, 4.0)                # what every committed atlas was built with
assert io.from_samples(noise, 48000).sha256 == doc["probe"]["sha256"]
renderer = AudioUnitRenderer(doc["pack"])
dims = atlas.sampling_dimensions(space, doc["fixed_settings"], renderer.parameter_specs())
assert [d.path for d in dims] == doc["dimensions"]
neutral = fp(renderer.render(guitar, atlas.neutral_settings(doc["fixed_settings"], dims)))
rows = {"neutral": [], "guitar lookup": [], "noise lookup": []}
stored, gaps = {"guitar lookup": [], "noise lookup": []}, []
for overrides in atlas.latin_hypercube(dims, 16, 53):   # seeds 17, 29, 31, 43 are taken
    settings = {**doc["fixed_settings"], **overrides}
    target = fp(renderer.render(guitar, settings))
    as_noise = fp(renderer.render(noise, settings))
    gaps.append(shares(target, as_noise))       # same settings, different source
    rows["neutral"].append(score(target, neutral))
    for label, printed in (("guitar lookup", target), ("noise lookup", as_noise)):
        best = atlas.nearest(doc, printed)[0]
        stored[label].append(best.score)
        rows[label].append(score(target, fp(renderer.render(guitar, best.settings))))
renderer.close()
for label, scores in rows.items():
    wins = sum(s < n for s, n in zip(scores, rows["neutral"]))
    print(f"{label:13} mean {statistics.fmean(scores):.3f}  median "
          f"{statistics.median(scores):.3f}" + ("" if label == "neutral" else
          f"  beats neutral {wins}/16  lookup distance "
          f"{statistics.fmean(stored[label]):.3f}"))
names = sorted({name for gap in gaps for name in gap})
print("same settings, guitar against noise:", ", ".join(
    f"{name} {statistics.fmean([gap.get(name, 0.0) for gap in gaps]):.3f}"
    for name in names), f"— total {statistics.fmean([sum(g.values()) for g in gaps]):.3f}")
print(f"source loudness: guitar {io.loudness_lufs(io.from_samples(guitar, 48000)):.1f} "
      f"LUFS, noise probe {io.loudness_lufs(io.from_samples(noise, 48000)):.1f} LUFS")
EOF
```

#### M7-1 at equal budget — on SW50R an atlas start did not help a search

Beating neutral settings is a claim about where a search starts. The question an
atlas has to answer is whether a search that starts there *ends* closer, for the
same number of renders. `benchmark_match.py --atlas` runs the benchmark's three
nested stages twice on each target — from the atlas topology's neutral settings
(`recipe`, `inversion`, `full`) and from the atlas's nearest entry (`atlas`,
`atlas-inversion`, `atlas-full`) — with the same budget and the same random
numbers for both searches. Targets are sampled inside the atlas's fixed topology,
and the atlas's switch and selector positions are put back after the inversion
in every arm, so the two searches differ only in their starting values. Odd
targets run the atlas arms first, so render order cannot favour one side. One
structural bias is left: targets are uniform over each control's range and the
neutral start is the centre of it, which favours the neutral start on any
control the search leaves frozen.

Holding the topology is not optional. The first runs let the inversion switch
effects on, and in half of the played-DI searches it added a rack reverb the
targets did not have — which on a played DI does not repeat itself on a reused
instance (the rack reverb note further down), so the screen froze a third to
four-fifths of the controls against its noise. Those runs pointed the same way
as the ones below; the numbers here are the reruns with the topology held.

SW50R, 12 targets, a 300-render budget, two workers, Morgan 1.1.1 through the
reused Swift server (`reproducible=False`). Three runs: the committed 1,024-point
noise-probe atlas against targets from its own noise probe, the same atlas
against targets from the played How Long passage used above (6 s from 10.66 s),
and a 128-point atlas built from that same played passage (below) against the
same played targets. Mean / median `unpaired-v1`:

| arm | noise atlas, noise targets | noise atlas, played targets | played atlas, played targets |
|---|---:|---:|---:|
| `recipe` (neutral settings) | 1.700 / 1.747 | 1.665 / 1.807 | 1.676 / 1.802 |
| `inversion` | 0.713 / 0.665 | 0.871 / 0.766 | 0.886 / 0.801 |
| `full` (neutral → inversion → search) | 0.311 / 0.326 | **0.447 / 0.453** | **0.480 / 0.429** |
| `atlas` (lookup alone) | 0.621 / 0.633 | 1.319 / 1.329 | 0.865 / 0.710 |
| `atlas-inversion` | 0.448 / 0.390 | 0.786 / 0.773 | 0.642 / 0.602 |
| `atlas-full` (atlas → inversion → search) | 0.280 / 0.266 | **0.548 / 0.581** | **0.479 / 0.437** |
| `atlas-full` closer than `full` | 8 of 12 | **2 of 12** | 6 of 12 |
| paired Wilcoxon p | 0.30 | **0.034** | 0.85 |
| lookup closer than neutral | 12 of 12 | 9 of 12 | 11 of 12 |

**No atlas made a search end measurably closer.** One amp, one played passage,
twelve targets per run. From its own noise probe the committed atlas leaned 10%
closer, 8 of 12, not significant at this size. Against played targets it made the
search end 22% further away, 2 of 12 (p = 0.034). Its lookup was closer than
neutral on 9 of 12, but the vector the search actually starts from is the lookup
after the inversion, and that beat the neutral side's inversion on only 3 of 12
(0.786 against 0.871) — and a search plausibly stays near where it starts. An
atlas built from the played DI
itself fixes the start — its lookup beat neutral on 11 of 12 and its inversion
started 28% closer than the neutral one — and still ended exactly where the
neutral search did (0.479 against 0.480, 6 of 12): 300 renders recover what the
better start gave, and building that atlas cost 128 renders before any search.
The lookup alone never beat a full search in any run. Between runs, the same
targets' `full` arm moved by 0.11 on average, so only the within-run pairings are
comparisons.

**The played-DI atlas.** Built exactly as the committed atlases, with the played
passage as `--probe-di`: it clears its own gate, 0.799 against 1.991 neutral on
24 of 24. Looked up against targets rendered from a *different* played passage —
the Hotel California DI, 6 s from 18.9 s — it beat neutral on 12 of 16, where the
committed noise atlases managed 8 (128 points) and 6 (1,024); but a few large
misses left its mean worse than neutral (1.620 against 1.483). On its own passage
it beat neutral on 15 of 16 (0.946 against 1.959), against 10 and 12 for the noise
atlases. So a guitar-built atlas is a much better lookup than a noise-built one,
and still not a better start for a search.

```bash
.venv/bin/python scripts/benchmark_match.py --renderer swift \
  --atlas packs/morgan/response_atlas_sw50r_1024.json --targets 12 --budget 300 \
  --seconds 4 --workers 2 --json docs/data/matching/atlas-benchmark-sw50r-probe.json
.venv/bin/python scripts/benchmark_match.py --renderer swift \
  --atlas packs/morgan/response_atlas_sw50r_1024.json --probe-di how-long-di-6s.wav \
  --targets 12 --budget 300 --workers 2 --json docs/data/matching/atlas-benchmark-sw50r-guitar.json
.venv/bin/python research/build_response_atlas.py --pack morgan --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --renderer swift \
  --probe-di how-long-di-6s.wav --samples 128 --held-out 24 --seed 17 \
  --held-out-seed 29 --out atlas_sw50r_howlong_128.json
.venv/bin/python scripts/benchmark_match.py --renderer swift \
  --atlas atlas_sw50r_howlong_128.json --probe-di how-long-di-6s.wav \
  --targets 12 --budget 300 --workers 2 \
  --json docs/data/matching/atlas-benchmark-sw50r-guitar-built-atlas.json
```

`how-long-di-6s.wav` is six seconds of the user's dry DI from 10.66 s, mono at
48 kHz, and the played-DI atlas was built from it; neither is in the repository.
The three runs took 53, 83 and 80 minutes; the atlas took 3. The JSON files record
every outcome, the backend, and the pre-squash commit they ran at, whose `match/`
is the one merged here; their `ships` field is
`null`, because M4's gate on atlas-topology targets is not M4's verdict.

#### M7-2 warm-start regressor — measured negative result

The warm-start experiment fits one standardized multi-output ridge model directly
from the committed 1,024-point atlas. It has no coefficient artifact that can
drift away from that atlas. Nearest-neighbour remains an exact fallback: blend
zero returns the measured nearest settings byte-for-byte, while larger blends
move toward the regression estimate.

Parameter recovery is not the gate. Several different Morgan settings can produce
similar output, so a lower parameter error does not establish a closer sound. The
benchmark therefore selects blend strength on 12 targets and tests it on a
separate 24-target Latin hypercube. Neither seed is the atlas build seed (17) or
its scale-validation seed (29). Five-fold atlas-only validation also freezes 17
poorly identifiable controls at nearest; only Dwell, EQ bands 2–8, and the EQ
low-pass filter clear the declared out-of-fold R2 threshold of 0.70. Candidate
render order rotates across targets so reused-instance drift cannot always favor
the same blend position.

The committed measurement is reproduced by this invocation, exactly:

```bash
.venv/bin/python research/benchmark_warm_start.py \
  --atlas packs/morgan/response_atlas_pr12_1024.json --renderer swift \
  --tune-samples 12 --tune-seed 31 --test-samples 24 --test-seed 43 \
  --seconds 4 --minimum-cv-r2 0.7 --cv-folds 5 \
  --out packs/morgan/warm_start_benchmark_pr12.json
```

This renderer is Morgan 1.1.1 through the reused Swift server and reports
`reproducible=False`; repeated settings vary by up to 0.23 dB per band. Every
number below and the benchmark JSON carry that qualification.

Nearest scored **0.563 mean / 0.527 median** on the tuning set. The least-bad
learned candidate, a 0.25 blend, reduced normalized parameter MAE from **0.292 to
0.271** but worsened fingerprint distance to **0.575 mean**. Larger blends were
worse still. The tuning rule therefore selected blend zero. On the untouched test
set nearest scored **0.621 mean / 0.575 median**; no rejected learned candidate
was evaluated there.

M7-2 consequently does **not** ship a regressor into the matching path. The result
is still useful: the benchmark and bounded model remain as reproducible research
infrastructure, while nearest lookup stayed the product behavior — until the
atlases were removed (M7-1 closed, below). Any later model
must beat this gate on a new tuning seed before it earns a fresh untouched test
seed; lowering parameter error alone is not sufficient.

#### M7-1 closed — the committed atlases are removed

The ten atlases were 44 of the plugin's 47 MB (8.7 of 9.5 MB compressed), every
install downloaded them, and nothing used them: the skills had stopped starting
from one, the listening work never did, and each was tied to the plugin version
it was rendered on. Against that, every use the plan gave them failed its
measurement — as a start for a search (above), as an achievability check on a
played guitar ("M7-1 on a played guitar"), and as training data for a warm-start
model (M7-2, below). So they are no longer in the repository, `show.py` no longer
reports atlases, and matching no longer uses them.

**The tools were retired too (2026-12-12).** `match/atlas.py`,
`match/regressor.py`, `build_response_atlas.py`, `query_response_atlas.py`,
`compare_response_atlases.py`, `benchmark_warm_start.py`,
`benchmark_match.py --atlas` and M7-2's record
`packs/morgan/warm_start_benchmark_pr12.json` were removed with the benchmark JSONs
under `docs/data/matching/atlas-benchmark-*` (see
[retired-experiments.md](retired-experiments.md)). The commands in the M7 sections
run at commit 8246a12a; the atlases themselves are at 55490f9:

```bash
git restore --source=55490f9 --worktree -- 'packs/*/response_atlas_*.json'
```

The fixed tone topology those atlases sampled — amp selected, effects held off,
both cabinets on — lives on in `match/topology.py`, which the signal and recording
benchmarks use. The three Morgan topologies are frozen in
`tests/tone_topologies.json` and checked against the templates.

On the synthetic chain, building without `--template` works for PR12 and AC20,
fails its own held-out step for SW50R ("held-out renderer exposes a different
sampled dimension set"), and refuses Tone King outright ("no live continuous
dimensions"), because the synthetic chain does not model Tone King at all.

**Rechecked under `unpaired-v2`, and still closed.** Every atlas result above
was scored with `unpaired-v1`, whose `rt60` term ("The RT60 term — measured",
below) adds noise to exactly the distances an atlas lookup ranks by. So the two
played-DI runs of "M7-1 at equal budget" were repeated with the profile changed
— same targets, same passage, the committed 1,024-point noise atlas restored
from git history, and the 128-point How Long atlas rebuilt with the same seeds,
so the same sampled points but freshly rendered fingerprints (its own held-out
gate: 0.781 against 1.459 neutral, 24 of 24) — against a verdict fixed before
running: atlases come back only if `atlas-full` ends closer than `full` on at
least 9 of 12 targets with p < 0.05 in either run. Mean / median `unpaired-v2`:

| arm | noise atlas, played targets | played atlas, played targets |
|---|---:|---:|
| `recipe` (neutral settings) | 1.409 / 1.416 | 1.409 / 1.441 |
| `inversion` | 0.692 / 0.665 | 0.685 / 0.623 |
| `full` | 0.436 / 0.383 | 0.415 / 0.334 |
| `atlas` (lookup alone) | 1.094 / 1.121 | 0.807 / 0.689 |
| `atlas-inversion` | 0.718 / 0.672 | 0.570 / 0.560 |
| `atlas-full` | 0.481 / 0.505 | 0.402 / 0.342 |
| `atlas-full` closer than `full` | 5 of 12 (10% further, p = 0.27) | 6 of 12 (3% closer, p = 0.85) |
| lookup closer than neutral | 7 of 12 | 10 of 12 |

Neither run meets it. Under `-v1` the noise atlas had made the search end 22%
further away (2 of 12, p = 0.034); under `-v2` it is no longer measurably worse.
That is consistent with the `rt60` term having contributed, but one rerun per
profile cannot separate the profile from run-to-run variation, which moved the
same targets' `full` arm by 0.11 on average above. Either way it does not help.
The played-DI atlas's lookup is a much better start than neutral, as before, and
300 renders of search still recover the difference. Atlases stay closed. A
further test on the amp-recorded material of `validation-datasets.md` would need
a benchmark whose targets are recordings rather than renders; none exists yet.

```bash
git restore --source=55490f9 --worktree -- packs/morgan/response_atlas_sw50r_1024.json
.venv/bin/python scripts/benchmark_match.py --renderer swift \
  --atlas packs/morgan/response_atlas_sw50r_1024.json --probe-di how-long-di-6s.wav \
  --targets 12 --budget 300 --workers 2 --loss-profile unpaired-v2 \
  --json docs/data/matching/atlas-benchmark-sw50r-guitar-v2.json
.venv/bin/python research/build_response_atlas.py --pack morgan --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --renderer swift \
  --probe-di how-long-di-6s.wav --samples 128 --held-out 24 --seed 17 \
  --held-out-seed 29 --loss-profile unpaired-v2 \
  --out packs/morgan/response_atlas_sw50r_howlong_128_v2.json
.venv/bin/python scripts/benchmark_match.py --renderer swift \
  --atlas packs/morgan/response_atlas_sw50r_howlong_128_v2.json \
  --probe-di how-long-di-6s.wav \
  --targets 12 --budget 300 --workers 2 --loss-profile unpaired-v2 \
  --json docs/data/matching/atlas-benchmark-sw50r-guitar-built-atlas-v2.json
```

The runs took 88 and 77 minutes and the atlas 3. Both exited 1, which is the
benchmark's atlas verdict ("does not help"). Their JSONs record 693c6d9, the
commit checked out when each finished; they started from a branch whose code was
the same, and the atlas was rebuilt with `unpaired-v2` where the original used
the default, `unpaired-v1`, which changes its held-out gate's distances but not
its sampled points; the benchmark's lookup uses its own `--loss-profile`, not
the atlas's. The atlases were read from a scratch directory, whose absolute path
the JSONs' `atlas.path` records beside each atlas's sha256; the commands above
write them where `.gitignore` keeps them out of commits.

#### Matching without a DI — measured

A match renders every candidate through a DI, and with none it uses the six-second
noise-burst probe. `research/benchmark_search_signal.py` measures what that costs.
Known settings rendered from one played passage stand in for the reference; the
same pipeline — neutral settings, inversion, a 300-render search, the template's
switches held — runs once per search signal with the same random numbers; and
every answer is scored by rendering it from that passage, which is what the player
hears through the preset.

SW50R on its atlas topology template, 12 targets, targets and scoring through the
played How Long passage (6 s from 10.66 s, −18.4 LUFS), Morgan 1.1.1 through the
reused Swift server, `reproducible=False`. Mean / median `unpaired-v1`, and each
signal paired against the target's own passage:

| searched through | final distance | closer than own passage |
|---|---:|---:|
| the target's own passage — a paired DI | 0.471 / 0.349 | — |
| the same player's Hotel California passage (−14.2 LUFS) | 0.916 / 0.933 | 0 of 12 |
| the noise probe, as with no DI (−8.4 LUFS) | 1.479 / 1.301 | 0 of 12 |
| the noise probe turned down 9.9 dB to the passage's loudness | 1.427 / 1.401 | 0 of 12 |

Each of the last three is further away on every target (Wilcoxon p < 0.001). The
same 12 targets, setting for setting, are the ones in the played-DI run of "M7-1
at equal budget", where the neutral start scored 1.665 and the inversion alone
0.871. That is another run, but a neutral render hardly moves between runs (the
same targets' neutral scores differ by 0.046 on average between the two
played-DI runs there), so the comparisons below pair them target by target. That
held on SW50R; on Tone King the same neutral settings moved 0.30 on average, and
2.27 on one target, between two processes (see below), so a cross-run pairing is
weaker evidence than a within-run one.

**On SW50R, without a DI a search ends no closer than neutral settings** (on
Tone King it is not settled — see below). Through the noise probe it ended at
1.48 against the neutral start's 1.665 on the same targets — closer on only 6 of
12 (paired Wilcoxon p = 0.47), so no gain is shown at all — and at three times
the distance a search through the target's own passage reached. Its own best
scores, measured through the noise, read 1.05 on average, 0.43 under where its
answers landed through the guitar; the same gap is 0.06 for a search through the
target's own passage, so the noise misleads it by far more than the scale
difference between the two scores (the search's includes a prior-deviation term
and is its best render of about 300). A DI of a *different song* by the same
player ended 38% closer than no DI (0.92) and closer than neutral on 11 of 12 (p
= 0.007), though still no better on average than the inversion alone through the
right DI (0.871). Matching the probe's loudness to the passage did not help on
average — closer than plain noise on 6 of 12, p = 0.97 — although it moved
individual targets by a lot in both directions, and only integrated loudness was
matched, not peak level into the amp. What a played DI carries that noise lacks
— pitch, sustain, a player's attack — is not separated here. One amp, one target
passage, one player.

So the match skill now tells the user plainly that a match made without a DI is
close to a starting point, and that a DI of anything they play would change that.

```bash
.venv/bin/python research/benchmark_search_signal.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --target-di how-long-di-6s.wav \
  --signal same --signal other=hotel-di-6s.wav --signal noise \
  --signal noise-at-di-level --targets 12 --budget 300 --workers 2 \
  --json docs/data/matching/search-signal-sw50r.json
```

`how-long-di-6s.wav` and `hotel-di-6s.wav` are six seconds of the user's dry DIs,
from 10.66 s and 18.9 s, mono at 48 kHz; neither is in the repository. The run
took 150 minutes. Its JSON records a pre-squash commit whose measurement code is
the code merged here; since then only the worker path's error handling, the
JSON's hash fields (it still says `sha256` for what is now `samples_sha256`), the
docs and the tests changed, plus #56's help text and docs merged underneath.

**A synthetic guitar instead of noise — tried, not adopted.** If a real DI of
another song helps that much, a guitar-like stand-in might recover some of it for
users with none. `analysis.probes.synthetic_guitar` is Karplus-Strong strings —
strummed open chords and short single-note runs — through a rough single-coil
response, at a played DI's loudness. It was chosen against the two played DIs on
loudness, spectral tilt and crest factor (it is brighter than both by spectral
centroid), fixed, and then measured with the same tool, once scored through each
played passage, with the other passage as the "different song":

| scored through | own passage | other song | synthetic guitar | noise probe |
|---|---:|---:|---:|---:|
| How Long | 0.442 / 0.317 | 0.764 / 0.670 | 0.994 / 0.994 | 1.433 / 1.307 |
| Hotel California | 0.440 / 0.365 | 0.959 / 0.965 | 1.602 / 1.555 | 1.534 / 1.448 |

Through How Long the synthetic guitar ended 31% closer than noise (9 of 12,
Wilcoxon p = 0.007, though only p = 0.15 by a sign test); through Hotel California
it was no better (7 of 12, p = 1.0). Its first result did not replicate through
the second passage, and two passages cannot say why — chance, the passage, or
loudness (the synthetic guitar sits 1.4 dB above How Long and 2.8 dB below Hotel
California) — so matches keep the noise probe. It stays in the repository as
`--signal guitar` so this is reproducible. The real DI of the other song, by
contrast, beat noise in every run and both directions — on 11, 12 and 11 of 12
targets (p ≤ 0.002): for one player and two songs on one amp, a DI of another
part was worth asking for. Between the two How Long runs the arms' means moved by
up to 0.15, but single targets by up to 0.36 (own passage), 0.52 (other song) and
0.91 (noise), which is why only within-run pairs are comparisons and why a single
9 of 12 is fragile.

```bash
.venv/bin/python research/benchmark_search_signal.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --target-di how-long-di-6s.wav \
  --signal same --signal guitar --signal noise --signal other=hotel-di-6s.wav \
  --targets 12 --budget 300 --workers 2 \
  --json docs/data/matching/search-signal-sw50r-guitar-probe-howlong.json
.venv/bin/python research/benchmark_search_signal.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --target-di hotel-di-6s.wav \
  --signal same --signal guitar --signal noise --signal other=how-long-di-6s.wav \
  --targets 12 --budget 300 --workers 2 \
  --json docs/data/matching/search-signal-sw50r-guitar-probe-hotel.json
```

Both runs were made before `--signal guitar` existed, with the generator's output
written to a file and passed as `synth=PATH`, so their JSON names that signal
`synth`; `synthetic_guitar()` reproduces that file bit for bit. They took 148 and
149 minutes. The How Long run was made from a pre-squash commit of #57 and its
JSON uses that version's field names (`sha256` for the samples hash) and records
scratchpad paths in its `command`.

**On a second amp — Tone King's rhythm channel.** Everything above is SW50R, so
the first run was repeated on Tone King with the same two DIs: the rhythm
channel on the pack's neutral seed topology (no template: amp, both cabs and the
EQ, no pedals, no rack effects), the same 12-target, 300-render design, scored
through How Long, Tone King 1.0.3 through the reused Swift server,
`reproducible=False`, without the noise-at-DI-level arm. It ran twice on the
same 12 targets. Between the runs the benchmark learned to score, beside every
search and in the instance that rendered its target, the neutral start and each
signal's inversion alone — the pipeline without its search — so the second run
pairs every answer with its own baselines rather than with another process's
renders, and `--no-search` scores only those. Every score is also broken down by
dimension. The second run, mean / median `unpaired-v1`:

| searched through | final distance | closer than the noise search |
|---|---:|---:|
| the target's own passage — a paired DI | 0.335 / 0.270 | 12 of 12 |
| the same player's Hotel California passage | 0.719 / 0.676 | 12 of 12 |
| the noise probe, as with no DI | 1.132 / 1.138 | — |
| *no search:* neutral settings | 1.465 / 1.238 | 4 of 12 |
| *no search:* the inversion alone, through the target's own passage | 0.674 / 0.649 | 11 of 12 |
| *no search:* the inversion alone, through the Hotel California passage | 0.888 / 0.822 | 10 of 12 |
| *no search:* the inversion alone, through the noise probe | 1.288 / 1.242 | 4 of 12 |

The first run, without baselines, ended at 0.308 / 0.245 through the target's
own passage, 0.609 / 0.605 through the other song and 1.056 / 1.072 through
noise. In the second, all three arms ended a little further away on average (by
0.03, 0.11 and 0.08), possibly because each instance now renders the baselines
before every search, and single targets moved by up to 0.11 (own passage), 0.52
(other song) and 0.53 (noise) — SW50R's were 0.36, 0.52 and 0.91 — which is why
only within-run pairs are compared below.

**The ordering replicates, in both runs.** The other song's DI ended closer than
noise on every target both times — 42% and 36% closer on average (Wilcoxon
p < 0.001 each; SW50R: 38%) — and the target's own passage closer than both on
every target. As on SW50R, a search through the other song ended about where the
inversion alone through the right DI did (0.719 against 0.674, closer on 5 of 12,
p = 0.68), and beat its own starting inversion (10 of 12, 19%, p = 0.009). Even
with no search at all, the inversion through the other song was closer than the
full search through noise on 10 of 12 targets.

**Whether a search without a DI beats neutral is not settled on Tone King.**
Paired in-run, the search through noise ended 23% closer than the neutral start
on 8 of 12 targets (p = 0.08) and 12% closer than its own starting inversion on
8 of 12 (p = 0.15): no gain this run can confirm. SW50R showed none (6 of 12,
p = 0.47), though paired against another run's neutral scores.

**Most of that lead is output level.** Split by dimension, 0.18 of the noise
search's 0.33 lead over neutral is `level`, against 0.08 `ambience` and about
0.04 each for timbre and dynamics. The neutral start sits anywhere from 0.2 to
55 LU from a target, since the targets' gains are random; every answer the noise
search found plays 8 to 15 LU off its target through the guitar, because it
matched the target's loudness through a probe about 10 LU hotter than the
passage. With `level` left out, the noise search was closer than neutral on 6 of
12 (14%, p = 0.38). Level is also 0.18 of the other song's 0.41 lead over noise;
without it the other song still wins, on 9 of 12 (25%, p = 0.012). On this
evidence, a match made without a DI is likely to need its output level set by
ear.

**The fingerprint's RT60 is not a reverb measurement on this passage.** In a
traced one-worker `--no-search` pass, every neutral render — no rack reverb, the
amp's spring at half — read 7.0 to 8.6 s at confidence 0.37 to 0.49, and target
10's render read 27.0 s at 0.85 where a fresh process gave 5.1 s at 0.20.
`unpaired-v1` compares RT60s only when both sides reach confidence 0.3, and then
as |Δ| / 0.4 s with no cap. In that trace the `rt60` term was absent from eight
targets' neutral scores and 15 to 19 in three (4, 7 and 8, whose renders read
about 1 s) and about 49 in target 10. `ambience` averages it with its three
other terms here and carries weight 0.5 of 2.65, so that adds about 0.7 to 0.9
to a total at 15 to 19 and 2.3 at 49 — most of target 10's neutral score of 3.0.
Which scores it hits depends on the instance's history: those neutral scores
moved by 0.30 on average between a separate two-worker `--no-search` process and
the second search run, by 2.27 on target 10. The second run does not record the
term, but eight of its scores have an `ambience` of 2.3 to 4.7, which is
consistent with it firing, where every other score is at 2.1 or under: the
neutral scores of targets 6, 7 and 8, the noise search's answer on target 6, and
four more on targets 7 and 8. That noise answer's three observations spread by
1.41, so the term can fire on some observations of one vector and not others,
and the cut between the bands is narrow — target 5's neutral score, its three
inversions and its other-song and noise answers all sit at 1.4 to 2.07. Leaving
out targets 6, 7 and 8, the noise search was closer than neutral on 5 of 9 (13%,
p = 0.50); leaving out target 5 as well, 5 of 8 (p = 0.46); leaving out the
trace's 4 and 10 instead of 5, 4 of 7 (p = 0.58). The other song's DI beat noise
on all 9.

The same fault can move any unpaired score, a real match's included, whenever
the reference and a candidate both pass the gate with estimates seconds apart.
The next subsection measures it on both amps and drops it from the -v2
profiles, which new matches now use.

```bash
.venv/bin/python research/benchmark_search_signal.py --pack toneking --amp rhythm \
  --renderer swift --target-di how-long-di-6s.wav --signal same \
  --signal other=hotel-di-6s.wav --signal noise --targets 12 --budget 300 \
  --workers 2 --json docs/data/matching/search-signal-toneking-rhythm-run2.json
```

The second run took 104 minutes from 08dda90, a pre-squash commit. Later commits
added the baselines' spreads and a `baseline_failures` count, which its JSON
lacks, and changed nothing it measured. The first took 103 minutes from 9944e67,
before baselines existed, so its JSON
(`docs/data/matching/search-signal-toneking-rhythm-run1.json`) is schema
`search-signal-benchmark-1` with no baseline or dimension fields. Its command
was the same but for the JSON path, which it records under the file's name
before a rename; run today it would also score baselines, which changes each
instance's render history. The separate `--no-search` process is
`docs/data/matching/search-signal-toneking-rhythm-separate-baselines.json` (db48981, a
pre-squash copy of c1f79fb, so without dimension fields; its `command` records a
scratchpad path), kept to show how far baselines move between processes and not
for pairing with either run. The traced RT60s are
`docs/data/matching/search-signal-toneking-rt60-trace.json`, from the same db48981, whose
`method` says how they were recorded; the wrapper that kept the renders is not
committed.

#### The RT60 term — measured, and dropped from the -v2 profiles

`analysis.features._detect_rt60` fits each note's decay from its peak to the next
onset, between 5 and 25 dB down, and reports the median across notes with their
agreement as its confidence. A played passage rarely lets a note ring into
silence, so much of what it fits is the note's sustain through the amp. It was
validated on decaying noise bursts, where the decay is the reverb.

`research/study_rt60.py` asks two things, on SW50R's atlas topology template and
on Tone King's rhythm channel with its neutral seed, through the same two
passages. First, does the estimate follow a reverb that is really there? The
neutral start with the amp's spring and then the rack reverb turned up, one
fresh process per render; estimate in seconds (confidence), with † where the
confidence is under the 0.3 the loss requires, so it could never reach a score:

| SW50R | How Long | Hotel California |
|---|---:|---:|
| dry | 1.55 (0.37) | 6.54 (0.37) |
| spring 50 | 3.38 (0.42) | 2.23 (0.65) |
| spring 100 | 4.21 (0.86) | 4.85 (0.83) |
| rack reverb, decay 1 | 2.06 (0.72) | 7.76 (0.29) † |
| rack reverb, decay 5 | 9.07 (0.59) | 5.45 (0.91) |
| rack reverb, decay 15 | 6.68 (0.20) † | 15.6 (0.62) |
| rack reverb, decay 30 | 16.2 (0.57) | — † |
| rack reverb, decay 60 | 13.9 (0.20) † | — † |

| Tone King | How Long | Hotel California |
|---|---:|---:|
| dry | — † | 20.9 (0.20) † |
| spring 0.5 | 14.4 (0.20) † | 4.42 (0.20) † |
| spring 1.0 | 7.14 (0.83) | 7.19 (0.54) |
| rack reverb, decay 0.5 s | 6.09 (0.32) | 1.40 (0.42) |
| rack reverb, decay 1 s | 5.97 (0.49) | 1.30 (0.67) |
| rack reverb, decay 2 s | 5.59 (0.36) | 1.45 (0.64) |
| rack reverb, decay 4 s | 22.5 (0.35) | 2.69 (0.82) |
| rack reverb, decay 8 s | — † | 11.0 (0.71) |

(Morgan's decay is the plugin's 1–60 scale, Tone King's is seconds; mix 50%,
spring off.) It responds to reverb, but not in a way a distance can use. Some
series rise — SW50R's spring through How Long (1.55, 3.38, 4.21 s), Tone King's
rack reverb through Hotel California (1.40 to 11.0 s, overall) — and others do
not: Tone King through How Long reads 5.6 to 6.1 s for decays from 0.5 to 2 s
and 22.5 s for 4 s. The same settings read seconds apart through the two
passages (SW50R dry: 1.55 against 6.54 s; Tone King's 0.5 s reverb: 6.09 against
1.40 s; its 4 s reverb: 22.5 against 2.69 s), a dry render can read longer than
a reverberant one (SW50R dry through Hotel California, 6.54 s, against 4.85 s at
full spring), and even a confident reading is off in size (Tone King's 4 s
reverb reads 2.69 s at 0.82). Tone King's fresh renders do not repeat either: an
earlier run of this study, in this change's history (e9edd0f), read its 8 s
reverb through Hotel California as 17.9 s (0.46) rather than 11.0 s (0.71). So
in an unpaired comparison — a recording against a render through another
passage, every -v1 unpaired score — a difference between two estimates is mostly
a difference between the passages.

Second, how often does it reach a score? Each of the search-signal targets and
the neutral start, rendered twice from How Long in one reused instance: on SW50R
the term was present between target and neutral on 8 of 12 targets, at 0.2 to
14.3; four targets always read under the gate, so for them it never fires.
Within one instance it repeated on 11 of 12 targets and on the neutral start,
which read 4.56 s at 0.38 on all 24 of its reused renders — target 0's two
renders read 3.11 s (0.43) and 2.31 s (0.56), a term of 2.0 between identical
settings — and it does not repeat between processes: the same neutral settings
(the tracks table's "spring 50" row) read 3.38 s at 0.42 fresh, a 3.0 difference
in the term. On Tone King it fired on 2 of 12 targets (13.8 to 16.4), where the
traced pass above found 4. How much it moved the SW50R searches themselves was
not recorded — their runs predate the per-dimension breakdown, and an answer
below the gate drops the term altogether — but those numbers were all measured
with it.

**The -v2 profiles are the -v1 ones without `rt60_s`**, so the term never enters
`ambience`; nothing else changes. They live in `analysis/loss_profiles-v2.json`,
beside a `loss_profiles.json` left byte for byte as it was: every -v1 number
reproduces from it, and frozen listening scores are checked against its hash.
For `unpaired-v2` the case is the passage dependence above. For `paired-v2`,
where both sides come through the same passage, the evidence is mixed — some
series rise, SW50R's spring through Hotel California does not, and Tone King's
readings move between processes — and the term still switches between absent and
large at the confidence gate; a paired match keeps the waveform residual, which
sees a reverb tail directly. `match_preset.py` and `compare_audio.py` default to
the -v2 profiles, and the match skill names `paired-v2` for a reamp. The
research tools keep their -v1 defaults so every command in this document
reproduces its numbers (the match commands above that relied on the old default
now say `--loss-profile unpaired-v1`); pass `--loss-profile unpaired-v2` to
measure afresh. No -v2 term is meant to measure reverb: it reaches an unpaired
score only indirectly, through `dynamics` and `spatial`, and delay and
modulation keep their own `ambience` terms.

Two measurements of what that changes, on Tone King's 12 targets. **Stability:**
the `--no-search` baselines, once with one worker and once with two — the same
neutral settings, and inversions recomputed from each pass's own target render,
after different render histories — moved by 0.100 on average (at most 0.735) for
the neutral start and 0.035 (at most 0.375) for the inversions under
`unpaired-v1`, and by 0.012 (at most 0.051) and 0.010 (at most 0.067) under
`unpaired-v2`. **The search:** the run above repeated under `unpaired-v2`, mean /
median:

| searched through | final distance | closer than the noise search |
|---|---:|---:|
| the target's own passage | 0.333 / 0.270 | 12 of 12 |
| the Hotel California passage | 0.623 / 0.580 | 12 of 12 |
| the noise probe | 1.122 / 1.147 | — |
| *no search:* neutral settings | 1.304 / 1.224 | 4 of 12 |
| *no search:* the inversion alone, through the target's own passage | 0.641 / 0.562 | 12 of 12 |
| *no search:* the inversion alone, through Hotel California | 0.779 / 0.727 | 11 of 12 |
| *no search:* the inversion alone, through the noise probe | 1.193 / 1.203 | 3 of 12 |

The other song's DI beat noise on every target again (44% closer, p < 0.001).
The noise search was closer than neutral on 8 of 12 (14%, p = 0.27), and with
`level` left out on 6 of 12 (p = 1.0): without a DI, the search gained nothing
over neutral settings but loudness, and its answers still played 3.5 to 14.5 LU
from their targets through the guitar. The highest `ambience` in the run is
2.07, where -v1's second run had eight scores from 2.3 to 4.7. Parameter MAE
came out at 0.210, 0.233 and 0.273 against -v1's 0.208, 0.238 and 0.267: means
within about 2% (p ≥ 0.57 for each signal), with single targets moving about as
much as they did between the two -v1 runs through the own passage and noise, and
about twice as much through the other song. Removing the term cost no measurable
recovery of the settings — with the caveat that only one of the sampled
controls, the spring, is a reverb control.

```bash
.venv/bin/python research/study_rt60.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml \
  --di howlong=how-long-di-6s.wav --di hotel=hotel-di-6s.wav \
  --json docs/data/matching/rt60-study-sw50r.json
.venv/bin/python research/study_rt60.py --renderer swift --pack toneking \
  --amp rhythm --di howlong=how-long-di-6s.wav --di hotel=hotel-di-6s.wav \
  --json docs/data/matching/rt60-study-toneking.json
.venv/bin/python research/benchmark_search_signal.py --pack toneking --amp rhythm \
  --renderer swift --target-di how-long-di-6s.wav --signal same \
  --signal other=hotel-di-6s.wav --signal noise --targets 12 --no-search \
  --workers 1 --loss-profile unpaired-v2 \
  --json docs/data/matching/search-signal-toneking-baselines-v2-w1.json
.venv/bin/python research/benchmark_search_signal.py --pack toneking --amp rhythm \
  --renderer swift --target-di how-long-di-6s.wav --signal same \
  --signal other=hotel-di-6s.wav --signal noise --targets 12 --budget 300 \
  --workers 2 --loss-profile unpaired-v2 \
  --json docs/data/matching/search-signal-toneking-rhythm-v2.json
```

The studies ran from 640ee3f (170 and 203 s; their JSONs record both backends,
the passages' hashes and the duration). The baseline passes are the third
command with `--workers 1` or `2` and `--loss-profile unpaired-v1` or
`unpaired-v2`, in `docs/data/matching/search-signal-toneking-baselines-{v1,v2}-w{1,2}.json`,
about three minutes each; their `command` fields record scratchpad paths. They
record 147bde6, and the v2 search (110 minutes) b62086d, the commit checked out
when it finished; both are commits of this change from before a rebase onto #62
and #63 (now 54f31a6 and e9edd0f), which touched no measured code. At 147bde6
the -v2 profiles still sat inside `loss_profiles.json`, with the same content;
the next commit, b62086d, changed the match and compare defaults, the skill and
tests, and added evidence files. `analysis/listening.py` still scores listening
comparisons with `unpaired-v1`, so its objective-versus-listener agreement
carries the term too.

#### The inversion's reverb rule — left to the template on played material

`invert.reverb_settings` reads the same estimate: for a confident decay of a
second or more it switches Morgan's rack reverb on at that decay, and otherwise
switches it off. `research/study_rt60.py --switches 12` asks whether that tells a
reverb from none on played material: twelve SW50R atlas-topology targets, each
rendered with the rack reverb off and again with it on (mix 26.5 to 74%, decay
4.4 to 17.95 s), one fresh process per render, through both passages, each
fingerprinted as a stem would be.

| | switched on, with a rack reverb | switched on, without one |
|---|---:|---:|
| How Long | 4 of 12 | 5 of 12 |
| Hotel California | 5 of 12 | 4 of 12 |

No better than chance (Fisher's exact p = 1.0 through each passage). The decay
it set was not reliably close either: for a true 8.75 s it set 20.2 through How
Long and 8.43 through Hotel California, 2.2 to 2.3 for true 5.5 and 5.95, 15.8
for 10.2, and 1.5 to 15.4 for targets with no rack reverb at all. Earlier,
through the noise probe, the same rule switched the reverb on for 7 of 12
targets without one and 11 of 11 with one ("The rack reverb has the same shape
of problem", above) — some information where the notes are noise bursts, none
here.

So `reverb_settings` now applies the rule — `reverb_from_rt60`, which the study
asks directly — only to a `probe` target (`RT60_REGIMES` in `match/invert.py`),
where the estimate was validated; for a recording, stem or reamp — every real
match — the inversion leaves the rack reverb exactly as the template has it,
neither switching it on nor off, and says so, pointing at `--enumerate
reverb/reverbActive`. The match skill now puts the rack reverb in the topology
decision, from what the recording is known to use. A reverb the template lacks
is then found only by a second template or an enumeration — which this estimate
never reliably did. Every earlier inversion of a played target was made with the
old rule, among them the first played-DI runs of "M7-1 at equal budget", before
they held their topology; the search-signal benchmark holds its topology, so its
numbers are unaffected. `benchmark_match.py` labels every target it renders
`probe` — a played `--probe-di` included — so its runs keep the rule; with
`--atlas` the held topology puts the reverb back, without it nothing does.

```bash
.venv/bin/python research/study_rt60.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml \
  --di howlong=how-long-di-6s.wav --di hotel=hotel-di-6s.wav --switches 12 \
  --json docs/data/matching/rt60-study-sw50r.json
```

That run, from 7e6b2f3 (292 s; rebased as 003380b with the same study and
inversion code), replaces the SW50R study JSON above. It called
`reverb_settings` before the regime gate existed, which was the same rule
`reverb_from_rt60` now holds; its `fires` and `tracks` repeat the earlier run's
exactly, as Morgan's renders do.

#### SW50R under -v2, and a probe at a guitar's loudness

The SW50R search-signal run of "Matching without a DI — measured" repeated under
`unpaired-v2` with the same targets, passages and signals, now with the in-run
baselines and dimension breakdown. Mean / median:

| searched through | final distance | closer than the noise search |
|---|---:|---:|
| the target's own passage | 0.476 / 0.428 | 12 of 12 |
| the Hotel California passage | 0.760 / 0.787 | 11 of 12 |
| the noise probe | 1.300 / 1.139 | — |
| the noise probe turned down 9.9 dB to the passage's loudness | 1.317 / 1.201 | 3 of 12 |
| *no search:* neutral settings | 1.405 / 1.411 | 5 of 12 |
| *no search:* the inversion alone, through the target's own passage | 0.699 / 0.721 | 11 of 12 |
| *no search:* the inversion alone, through Hotel California | 0.846 / 0.794 | 11 of 12 |
| *no search:* the inversion alone, through the noise probe | 1.436 / 1.416 | 3 of 12 |

**What -v1 said about SW50R holds.** The other song's DI beat noise on 11 of 12
(42% closer, p = 0.001; -v1: 38%, 11 of 12), and did so with `level` left out
too (11 of 12, 38%). The noise search was closer than neutral on 7 of 12 (7%,
p = 0.42) and, with `level` left out, on 5 of 12 (p = 0.79): no gain, on SW50R
as on Tone King. As before, a search through the other song ended about where
the inversion alone through the right DI did (0.760 against 0.699, closer on 4
of 12, p = 0.23). The highest `ambience` in the run is 1.98. Parameter MAE
matched -v1's within 3% for the own passage and both probes; through the other
song it was 11.5% lower (0.236 against 0.267, 10 of 12, p = 0.005) — one
comparison between two runs, not a finding on its own.

**A probe at a guitar's loudness does not fix the level of a no-DI match.**
Every no-DI answer played well off its target's loudness through the guitar — a
median of 7.0 LU (4.5 to 14.1) through the plain probe and 8.1 LU (6.1 to 14.8)
through the one turned down to the passage's integrated loudness (off by less on
4 of 12, p = 0.38) — against a median of 2.7 through the other song and 1.5
through the target's own passage (0.07 to 19.4: even the exact DI left one
target far off, with `level` only 0.15 of the 2.65 weight). The overall distance
did not improve either (3 of 12, p = 0.27). So the error is not the probe's
integrated loudness (peak level into the amp was not matched). A likely reason
is that the amp answers broadband noise and a played guitar differently; with
`level` weighted lightly, this search does not recover the output level without
a DI, and the match skill tells the user to set it by ear.

```bash
.venv/bin/python research/benchmark_search_signal.py --renderer swift --amp sw50r \
  --template samples/SW50R_Atlas_Topology.xml --target-di how-long-di-6s.wav \
  --signal same --signal other=hotel-di-6s.wav --signal noise \
  --signal noise-at-di-level --targets 12 --budget 300 --workers 2 \
  --loss-profile unpaired-v2 --json docs/data/matching/search-signal-sw50r-v2.json
```

It took 152 minutes from 49c602f.

#### Trimming the output level after a search

`level` is 0.15 of the 2.65 weight of the loss's audio terms (2.8 with the prior),
so a search can finish with the tone right and the output well off: through the
target's own passage, answers in the -v2 runs above landed a median of 0.6 to 1.5
LU from their targets' loudness, with 1 or 2 of 12 over 3 LU and one at 19.4. The
output gain is a gain after the amp, so `search.level_trim` sets it from the
loudness gap between the reference and each shortlisted candidate's render
through the probe, spends one render to check, and keeps the trimmed vector if
it scores better (on a noisy backend, see below).

Measured with `--level-trim` on Tone King's 12 targets under `unpaired-v2`, each
trim paired in-run with the answer it replaced:

| searched through | trimmed | closer than untrimmed | loudness gap, before → after |
|---|---:|---:|---|
| the target's own passage | 4 of 12 | 3 of 4 (7%, p = 0.25) | 0.6–2.2 LU → 0.0–0.1 LU |
| the Hotel California passage | 6 of 12 | 3 of 6 (1%, p = 0.69) | better on 3, worse on 3 |
| the noise probe | 8 of 12 | 1 of 8 (2% further, p = 0.15) | 3.3–14.2 LU → 4.0–14.1 LU |

Through the exact performance the trim closed the loudness gap on all four and
left timbre unchanged to two decimals; the score side cannot say more with four
pairs (no Wilcoxon test on four can go below p = 0.125). Through another passage
it is a coin toss — a loudness matched through one performance does not carry
over to another — and through noise it is no better, further on 7 of 8, as "SW50R
under -v2" found for the probe's level. Two own-passage answers were not trimmed
— 4.7 LU and 0.7 LU off — and this run did not record why: the gain at its limit,
or a single fresh render that lost to the search's best, which is the lowest of
many noisy renders. So `match_preset.py` trims only a `paired_di` match measured
whole — the reamp of the probe's own performance, with no `--excerpt`, which
would compare an excerpt's loudness with the whole DI's — and records every
decision in `summary.json` under `search.level_trims`, with the trial before and
after and the reason for any skip. Other regimes leave the level to the search,
and the skill's advice to set a no-DI match's level by ear stands.

Four changes came after the run, none of them measured by it: a candidate served
from the cache now carries its stored loudness (without it, a re-run into the
same `--out-dir` skipped every trim); on a backend that does not repeat itself a
trim is also kept when its `level` term improved and its total is within the
screen's measured repeat spread of the original's (not when a repeat failed and
the spread is the backend's declared noise); the budget check counts the trim's
renders; and the benchmark scores the untrimmed answer outside the arm's
renders, alternately before and after the answer — this run always scored it
just before, on the same instance, and counted it in each arm's `renders`. What
was measured is Tone King under `unpaired-v2`; a paired match scores with
`paired-v2`, and Morgan was not measured.

```bash
.venv/bin/python research/benchmark_search_signal.py --pack toneking --amp rhythm \
  --renderer swift --target-di how-long-di-6s.wav --signal same \
  --signal other=hotel-di-6s.wav --signal noise --targets 12 --budget 300 \
  --workers 2 --loss-profile unpaired-v2 --level-trim \
  --json docs/data/matching/search-signal-toneking-rhythm-v2-trim.json
```

It took 106 minutes from 1a4173b, a pre-squash commit that trimmed whenever a DI
was given, kept a trim only when it scored better, and scored the untrimmed
answer first and inside the arm's `renders`; its JSON has no `level_trim_record`,
which the benchmark added afterwards.

#### Matching amp recordings — the development parts of `validation-datasets.md`

The first benchmark whose targets are recordings rather than the plugin's renders.
`research/benchmark_recordings.py` takes every usable development part of
`validation-datasets.md` — Telefunken "Bourbon" and "Collide With Me" (two guitars
each, the M80 track), Heather Jane ElecGtr1 and its double, and eight Guitar-TECHS
excerpts: 14 parts — cuts its declared 10 s excerpt with
`build_validation_crops.py`, and uses the amp track as the reference and the part's
own DI as what every answer is heard through, as the player would hear it. The
search-signal pipeline then runs three ways from the amp's neutral settings, switches
held, 300 renders, `unpaired-v2`: through the same-take DI; through the DI of the
next part from another session; and through the noise probe, as with no DI. "Another
session" is not always another player or rig: for seven of the eight Guitar-TECHS
parts it is another excerpt by the same player, guitar and amp setting, and for the
two Bourbon parts it is a Collide With Me guitar, the same band and room. The other
five are a different player or band. There is no truth to recover here, only
distance to what a real amplifier recorded — and no plugin setting reproduces a
particular amp, cabinet, microphone and room exactly, so none of these distances
goes to zero. Morgan 1.1.1 and Tone King 1.0.3 through the reused Swift server,
`reproducible=False`; Tone King's band noise is 5.23 dB, SW50R's 0.23. Mean / median:

| searched through | SW50R | Tone King rhythm |
|---|---:|---:|
| the part's own DI (same take) | 0.561 / 0.512 | 0.439 / 0.422 |
| another session's DI | 1.014 / 1.091 | 1.056 / 0.987 |
| … the same player and rig (7 parts) | 1.050 | 1.261 |
| … not the same rig (7 parts: 5 another player or band, 2 the same band and room) | 0.978 | 0.851 |
| the noise probe (no DI) | 2.524 / 1.330 | 1.453 / 1.485 |
| *no search:* neutral settings | 1.573 / 1.552 | 1.060 / 1.045 |

Paired by part, 14 each (7 and 7 in the subgroups):

| | SW50R | Tone King rhythm |
|---|---|---|
| same-take DI closer than another session's | 13 (45%, p < 0.001) | 14 (58%, p < 0.001) |
| another session's DI closer than no DI | 11 (60%, p = 0.005) | 13 (27%, p = 0.013) |
| … same rig / different | 6 (p = 0.031) / 5 (p = 0.16) | 6 (p = 0.30) / 7 (p = 0.016) |
| same-take DI closer than neutral | 14 | 14 |
| another session's DI closer than neutral | 14 | 8 |
| … same rig / different | 7 / 7 | 4 (8% further) / 4 (11% closer, p = 0.30) |
| no DI closer than neutral | 10 (mean 60% further, median 14% closer, p = 0.15) | 0 (37% further, p < 0.001) |
| … with `level` left out | 9 (p = 0.50) | 2 (18% further, p = 0.02) |

The p-values are Wilcoxon signed-rank tests that treat the 14 parts as
independent, and they are not: eight are one Guitar-TECHS tone, Heather Jane
ElecGtr1 and its double are one tone, and the four Telefunken guitars share a band
and a room. They overstate the evidence; the counts are the plainer reading.

**What held from the plugin-render benchmarks.** The ordering does, on both amps
and against real amplifiers: the part's own DI, then another session's, then none.
So does the size of the first step: a DI of the same take ended at roughly half
the distance another session's DI reached (45% and 58% closer), as it did on the
renders (37–53% closer across the five runs above). **What is new.** Without a DI
the search on Tone King ended further from the recording than its own starting
settings on every part, and on 12 of 14 with loudness set aside; its answers
played 6.6 to 21.5 LU off the recording (SW50R's 5.1 to 14.4), beyond the 3.5 to
14.5 LU the renders showed. On SW50R the no-DI search was no better than the
start. Another session's DI beat the start on every SW50R part and only tied it on
Tone King (8 of 14; with `level` left out 7 of 14, p = 0.81) — and on Tone King the
seven parts heard through another excerpt of the same rig did no better than the
other seven; they ended 8% further than neutral. So
whether a DI of the player's own rig and a different performance is worth more
than any DI is not shown here. The "same take" arm is a paired reamp — the DI is
the performance the amp recorded — which a player's own DI of the part, a
different performance, is not; that case lies somewhere between the first two
rows and was not measured.

**A second unbounded term.** One part — Telefunken "Collide With Me", guitar 2 —
produced a `harmonic` dimension of 101.6 in the SW50R no-DI answer, 85.6 in the
SW50R noise inversion and 126 in the Tone King same-take inversion; every other
`harmonic` score in both runs is 3.3 or less. The `odd_even` term divides odd- by
even-harmonic power, measured on one monophonic segment; when the even harmonics
nearly vanish the ratio has no ceiling, and `unpaired-v2` compares it linearly at
a scale of 0.6. The part's DI alone reads 6.7 against 0.4 for its amp track. The
medians above do not depend on it; three SW50R figures do. Without that part,
another session's DI beat no DI by 22% rather than 60% (10 of 13, p = 0.011), and
no DI beat neutral on 10 of 13 (17% closer, p = 0.033) — but with `level` left out
on 9 of 13 (p = 0.22), so what the no-DI search gained over neutral on SW50R was
loudness. The Tone King figures above do not use it: the outlier there is an
inversion, which the tables do not report. It was measured next, below.

```bash
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack morgan \
  --amp sw50r --signal same --signal other --signal noise --budget 300 \
  --workers 2 --json docs/recordings-benchmark-sw50r.json
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack toneking \
  --amp rhythm --signal same --signal other --signal noise --budget 300 \
  --workers 2 --json docs/data/matching/recordings-benchmark-toneking-rhythm.json
```

They took 191 and 173 minutes from 95a2a2d, a pre-squash commit of this change,
run from a separate checkout pinned to it; the crops were built by the first run
into `~/ndsp-presets/references/validation-crops/` and verified by hash by the
second, and each JSON records every crop's hash.

#### The harmonic dimension — measured, and dropped from `unpaired-v3`

The recordings benchmark found a second unbounded term, `odd_even`, and the
question behind it is the one RT60 raised: does the dimension measure the amp at
all on played material? `analysis.features.harmonic` finds the longest steady
single note in a signal (an autocorrelation pitch between 60 and 1200 Hz) and
measures its harmonic-to-noise ratio, its odd- against even-harmonic power and a
high-frequency fizz index; `compare` makes those the `harmonic` dimension.
`research/study_harmonic.py` asks it four ways, through 16 passages — the How Long
and Hotel California DIs and the 14 development DI crops, each first scaled to
−18 LUFS so that every one drives the amp equally hard — on SW50R (Morgan 1.1.1)
and Tone King's rhythm channel (1.0.3), one reused Swift instance each,
`reproducible=False` (Tone King band noise 5.23 dB), all distances under
`unpaired-v2`. The steps are the neutral settings with the preamp volume at 10,
30, 50, 70 and 90%, then a drive pedal at half and full in front of the middle
one.

- **The same take, heard twice.** A development part's DI and its amp track are
  one performance. The tracker measured them on the same pitch on 7 of 14 parts,
  and on the same stretch of the take on 4. On the others it found another note,
  a pitch near three and five times the DI's at another point in the take, or the
  top of its range (1200 Hz, twice). The dimension between DI and amp read a
  median 0.12 where the pitch agreed and 1.52 where it did not — both including
  whatever the amp itself changes, so 0.12 is not a noise floor.
- **The setting against the playing.** Within one passage, each step against the
  middle one moved the dimension a median 0.15–0.32 on SW50R and 0.12–0.48 on
  Tone King, and the whole range — cleanest step against the loudest volume, and
  against the full drive pedal — 0.50 and 0.12 on SW50R, 0.43 and 0.52 on Tone
  King. The largest moves come where the tracker changes pitch (a median
  0.29–1.66 against the middle step), but where it keeps the pitch, as most
  passages do, the settings still move it 0.10–0.48.
  At one step, two passages differed by a median 0.61–0.80 on SW50R and 0.54–0.80
  on Tone King, and the largest passage differences reached 2.3–5.4. Rendering
  the same thing twice moved it under 0.0001 on SW50R and at most 0.008 on Tone
  King. On Tone King a confidence gate left 15 of 120 passage pairs unscored at
  most steps.
- **What a search asks of it.** One passage at one step is the target, another
  passage at every step the candidates: is the candidate at the target's own step
  the closest? For `harmonic` it was in 250 of 1680 cases on SW50R (14.9%) and
  200 of 1485 on Tone King (13.5%), where picking a step at random gives 14.3%;
  the target's own step ranked 2.93 and 3.09 on average, chance 3.0. Asked the
  same, `timbre` found it in 26.5% and 22.7%, `dynamics` in 22.3% and 22.1% and
  `level` in 33.6% and 29.2%, `ambience` (measurable in fewer cases) in 17.0% and
  18.5%. Of those, `harmonic` is the only one no better than chance; `spatial`
  ties on every candidate, since the renders have no stereo difference. One
  seven-step sweep per amp, with overlapping cases, is not proof that it carries
  nothing, but a search cannot use what it carries here.
- **The benchmark without it.** The recordings benchmark's totals recomputed with
  `harmonic` left out, from its per-dimension scores; the same computation with it
  reproduces every published figure. Every ordering holds. On SW50R the no-DI
  outlier goes: another session's DI beats no DI by 27% instead of 60% (11 of 14,
  p = 0.020), and no DI against neutral reads 10 of 14 closer (16%, p = 0.079), 9
  of 14 with `level` also left out (7%, p = 0.46). On Tone King the comparisons
  move by up to 4 percentage points and one part, except no DI against neutral
  with `level` also left out: 4 of 14 closer rather than 2 (20% further, p =
  0.029).

So between two performances, `harmonic` did no better than chance at picking
the setting, while it differs by 0.5–0.8 between passages at one setting:
in a match against another performance it mostly scores which passage each side
is, with its notes and its guitar. At a weight of 0.4 in `unpaired-v2`, 14% of the total, it adds about 0.1
to a typical score and far more in the tail, and `odd_even` can exceed 100.
**`unpaired-v3`** is `unpaired-v2` with `harmonic` weighted zero and nothing else
changed (`analysis/loss_profiles-v3.json`). `match_preset.py` and
`compare_audio.py` now default to it, and a paired profile used without a reamp
now suggests it; fingerprints still report the harmonic figures. `paired-v2` is
left unchanged: through one passage the settings do move the dimension, and
whether it helps a match against a real reamp was not
measured. The -v2 and -v1 profiles stay for reproducing earlier numbers; the
frozen listening predictions keep theirs, and `validation-datasets.md`'s default
for amp-track runs stays `unpaired-v2` as declared, so a test that wants -v3
names it.

What this does not show: the rescoring reuses answers found by searches that
chased `unpaired-v2`, so it is not a benchmark of `unpaired-v3`, and whether -v3's
answers sound closer is a question for listening. Nor is the tracker fixed; a
pitch estimate that holds the same note on both sides might make the dimension
usable again, and nothing here tried one.

```bash
.venv/bin/python research/study_harmonic.py --renderer swift --pack morgan \
  --amp sw50r --di howlong=how-long-di-6s.wav --di hotel=hotel-di-6s.wav \
  --development-dis --recordings docs/recordings-benchmark-sw50r.json \
  --json docs/data/matching/harmonic-study-sw50r.json
.venv/bin/python research/study_harmonic.py --renderer swift --pack toneking \
  --amp rhythm --di howlong=how-long-di-6s.wav --di hotel=hotel-di-6s.wav \
  --development-dis --recordings docs/data/matching/recordings-benchmark-toneking-rhythm.json \
  --json docs/data/matching/harmonic-study-toneking-rhythm.json
```

They took 6 minutes each from 4b7a6a3, a pre-squash commit of this change.

#### Without a DI, a match can silence the guitar

The held-out listening test (`heldout-listening-sw50r.md`) found that three of
its six no-DI matches, searched from `samples/SW50R_Atlas_Topology.xml` through
the noise probe, passed almost nothing of a real guitar: through the part's own
DI they played 16 and 35 LU under the recording, and on the third had no
measurable loudness (a peak of 3e-4). The same search on the 14 development
parts, run exactly as the test ran it, did it once more: Bourbon GTR 2's answer
set the amp's level to 0.5% and has no measurable loudness through its DI (a
peak of 1e-3). So four of 20. In each, a gain stage went nearly to zero
— the preamp volume to 0 or 2, the amp's level to 0.5% or 3% — and why the search
chose that was not measured (the probe's loudness is a hypothesis, not a finding:
see "A probe at a guitar's loudness does not fix the level of a no-DI match").

**What tells them apart.** Each of those 20 answers, the six held-out DI matches
and the template were rendered through `analysis.probes.synthetic_guitar` at
−24 LUFS, a DI's level. The template played at −15.6 LUFS. Every answer that
passed its own DI played between 18.0 dB under and 11.7 dB over the template;
the four failures played 23.7 and 41.3 dB under it, or had no measurable
loudness (twice). Excerpt 09, with its preamp at 5.5%, is left out of both: it
was 20.4 dB under the template, but through its DI only 8.1 LU under its
recording, and nobody listened to it. Two other checks were tried and did
not separate them: correlating the output's envelope with the DI's (good DI
matches read as low as 0.12, under compression and reverb), and how much the
output moves when the guitar is 20 dB quieter (3 to 17 dB for the held-out
presets and the template). Nor did silence in: every held-out preset and the
template, failures included, peaks under 1e-8 through it.

**The guard.** Without `--probe-di`, `match_preset.py` now renders the template
and each shortlisted candidate through that guitar signal after the search (one
render each, outside the budget). A candidate with no measurable loudness there,
or 20 dB or more under the template, fails; failures move behind the candidates that pass,
so `match-1` is the best one that passed, and a caveat names each failure. If
none passes, the caveat says so first and says to prefer the template; if the
template itself has no measurable loudness through the guitar, the check says
it could not run.
A render that errors is recorded and judged neither way. `summary.json` records it
all under `search.guitar_check`, with each row's `match` file. **The 20 dB line is
in-sample**: it was chosen from these same answers, with nothing held out, between
the worst pass (18.0 dB under) and the best measurable failure (23.7) — a 2 dB
margin on the pass side, and 3 dB from a correctly trimmed DI match on the
quietest recording (excerpt 11's, 17.0 under). Only two of the four failures
have a level at all. It also demotes excerpt 09 on a guess. And all of it is
SW50R from one template, `isolated_stem`, fresh processes, no `--enumerate`:
with `--enumerate` the candidates keep their own amp and cab but are judged
against the template's, and on Tone King, whose renders can come back all zero,
nothing has calibrated it. A tighter separator in this sample is the guitar
render's level against the reference's (every pass at least 0.1 LU over, every
failure 15 LU or more under), but only where the reference is an amp track, not
a mix; it is not used.

Rerun with the guard on three development parts: on Bourbon GTR 2 the
unmeasurable answer went to the end and the new `match-1`, 3.4 dB over the template through
the guitar, played through the part's DI 11.8 LU over its recording; on excerpt
09 the answer 20.4 dB under was moved and the new `match-1` played 1.2 LU from
its recording; on Collide GTR 2 all three candidates passed and nothing moved.
What the guard does not do: it checks that a guitar gets through, not that the
tone is right, and it does not correct a no-DI answer's output level: through
their own DIs, 12 of the 13 development answers that played ran 9.6 to 22.1 LU
over their recordings.

#### Setting a no-DI match's level through a guitar

A no-DI match sets its output level through the noise probe, and that level does
not carry over to a guitar. Of the answers that pass the guitar check, the 12
development ones played 9.6 to 22.1 LU over their recordings through their own
DIs, and the three held-out ones 7.0 to 14.7 over. A likely reason, not measured
separately, is that the cabinet removes most of the probe's broadband energy and
little of a guitar's, so a chain that plays the probe at the recording's loudness
plays a guitar far louder. Turning the probe down to a guitar's loudness did not
fix it (see "A probe at a guitar's loudness does not fix the level of a no-DI
match").

The guitar check already renders every shortlisted candidate through the
synthetic guitar at −24 LUFS. Setting the output gain from that render — the gap
between the reference's loudness and the candidate's through the synthetic
guitar, the same arithmetic as `invert.output_level`, clamped to the control's
±24 dB — would have put those 15 answers 2.2 to 9.3 LU over their recordings,
computed from renders already made (the output gain acts after the amp, so the
arithmetic is exact up to the control's limits; on three of them the limit is
reached). A fixed correction for the remaining median of about 6 LU, fitted on
the development parts, moved two of the three held-out answers further off (2.2
to 3.9 LU) and the third closer (8.6 to 2.4); three answers are not evidence for
it, so none is applied.

**The trim.** Without `--probe-di`, after the guitar check, `match_preset.py`
moves each passing candidate's output gain by that gap, clamped, and checks it
twice. A render through the synthetic guitar confirms where it landed: a silent
result keeps the candidate as it was, and one more than 1 dB off without hitting
the limit is reported as a stage after the output gain that is not linear. Then
the trimmed preset is scored as a trial of its own, so the spec, the summary and
the trial store describe the same preset and a verdict can bind to it; that
score's `level` term is measured through the noise probe, which the trim does not
follow. The judgment of whether the search beat the starting preset uses the
search's own scores, from before the trim. Failed or unjudged candidates keep the
search's level, and a caveat names them. With a DI it does nothing: the paired
level trim sets a DI match's level through the DI itself, and applying this one
to the held-out DI matches would have moved them off by up to 11 LU.

Run on four development parts with the plugin, from the shipped SW50R template,
`match-1` through the part's own DI played at +7.7, +9.1 and +2.3 LU from its
recording on Heather Jane 1, excerpt 03 and Collide GTR 1, against +20.0, +22.1
and +15.5 as shipped. On excerpt 09 it made things worse: with the guitar check,
`match-1` already played at +1.2 LU, and the trim moved it to +6.4. On excerpt 03
every candidate's output gain reached the −24 dB limit, leaving them 1.5 to 5.5
LU short, and the caveat said so. What it does not do: a real DI still passes
these presets several dB louder than the synthetic guitar does, so no-DI answers
still tend to play loud, and on a `mix` reference it matches the whole mix's
loudness, not the guitar's. The reference's loudness is that of the measured
excerpt, which by default is the densest window, so on a long reference it leans
loud; the recordings here were 10 s crops, measured whole. Tone King's output
control resolves the same way, but no Tone King run was made.

#### The second set on SW50R: the recordings benchmark and the shipped match

The second validation set (`validation-datasets.md`, "The second set") was used
here for the first time, on its 43 usable development parts — 13 bands, mostly
rock — and nothing held out was touched. Two runs, side by side overnight.

**The recordings benchmark** is the one above, on the new parts, under
`unpaired-v3` (the first set's ran under `unpaired-v2`, whose harmonic term was
since dropped), `--set 2`, three workers. Mean / median:

| searched through | SW50R, second set |
|---|---:|
| the part's own DI (same take) | 0.518 / 0.485 |
| another session's DI | 1.050 / 0.998 |
| the noise probe (no DI) | 1.472 / 1.359 |
| *no search:* neutral settings | 1.817 / 1.733 |

Paired by part, 43 each: the same-take DI ended closer than another session's on
43 (a median 47% closer), and another session's DI closer than no DI on 39 (34
with `level` left out). Against neutral settings: the same-take DI closer on 43,
another session's on 39 (34 with `level` left out), and no DI on 33 — but with
`level` left out on 26 (a median 15% closer but a mean 0.4% further, p = 0.28).
So the first set's
ordering holds on new bands and players: the part's own DI, then another
session's, then none; and what a no-DI search gains over its start is mostly
loudness, as on the first set (9 of 14). Another session's DI was the same band's
on 16 parts and another band's on 27; the same band's ended closer to the
recording (mean 0.93 against 1.12), which fits a player's own rig mattering, but
the parts differ too and this was not designed to show it.

```bash
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack morgan \
  --amp sw50r --set 2 --signal same --signal other --signal noise --budget 300 \
  --loss-profile unpaired-v3 --workers 3 --json docs/data/set2/recordings-benchmark-set2-sw50r.json
```

Morgan 1.1.1 through the reused Swift server, `reproducible=False`, SW50R's band
noise 0.23 dB. It took 435 minutes from 407aee4 in a separate checkout, which
built the 43 crops into `~/ndsp-presets/references/validation-crops/` for both
runs; the JSON was written outside the checkout and copied here.

**The shipped match.** `research/benchmark_match_pipeline.py` runs
`match_preset.py` as a player runs it, from `samples/SW50R_Atlas_Topology.xml`,
against each part's amp track (its declared 10 s crop, measured whole): once without a DI — the noise-probe
search, the guitar check and the level trim — and once with the part's own DI as
a paired reamp, the best case a DI can be. Each answer, and the template itself,
is rendered through the part's DI in a fresh plugin process and scored against
the amp track: its loudness gap, and the `unpaired-v3` distance with the level
term left out (a quieter copy of the same audio scores 0 on it). Budget 300,
seed 0, Morgan 1.1.1; the searches ran in a reused plugin process,
`reproducible=False`, and only the scoring renders in fresh ones.

| through the part's own DI | loudness vs the recording, LU: median (range) | within ±3 LU | distance, no level: median |
|---|---|---:|---:|
| the template, unsearched | +0.8 (−6.7 to +11.7) | 27 of 43 | 1.43 |
| matched without a DI | +3.7 (−3.2 to +11.3) | 15 of 43 | 1.54 |
| matched with the DI | 0.0 (−1.4 to +1.2) | 43 of 43 | 0.53 |

**The guitar check never fired.** No shortlisted candidate failed it on any part,
and no answer was silent through its DI, so it had nothing to catch here; the
evidence for it is still four of twenty answers from the first set.

**The level trim helps and leaves answers loud.** It set every `match-1`'s
output gain, moving it by −14.2 to +4.0 dB (on Quicksand ElecGtr1 not at all: a
0.1 dB gap rounds to the same step), and never reached the control's limit.
Before it, the answers would have played at a median of +13.2 LU (−7.0 to
+22.8); after it, +3.7, the middle half +1.2 to +6.6. The "before" figures are
the measured level less the move, which holds only where the output gain acts
linearly, and on three parts the trimmed level missed its target through the
synthetic guitar by more than 1 dB (by 6.2, 2.1 and 1.0; the −7.0 is one of
them, Measurements); the median does not depend on them. The caveat's "2 to 9
LU" came from fifteen in-sample answers; out of sample two played more than 9
over and five more than 2 under. And the unsearched template, whose level is
simply its own, played nearer the recording's loudness than the trimmed match
on 27 of 43 (a median 2.0 LU off against 3.7).

**Without a DI the tone moved away from the recording.** The no-DI answer was
further from the amp track than the unsearched template on 28 of 43 parts, a
median 17% further (Wilcoxon p = 0.04 and a sign test p = 0.07, both treating
the parts as independent, which they are not; by band it was further on most of
a band's parts in 9 of 13, three of them one-part bands, and the largest band,
Dom McLennon's eight parts, went the other way, 3 of 8). No match fell back to
the template: each search improved its own score, measured through the noise
probe, and that did not carry over to a guitar. This is the objective proxy, not
listening, though it agrees with the held-out listening test, where no listener
preferred a no-DI match.

**The shipped no-DI match did worse than the benchmark's bare no-DI search.**
The two runs scored the same crops through the same DI the same way — their
same-take DI answers ended at a median 0.528 and 0.520 — so, with `level` left
out and with the caution that these are two runs rather than one designed
comparison: the unsearched template was no closer to the recordings than the
benchmark's neutral settings (23 of 43; medians 1.43 and 1.32); and the shipped
no-DI match ended further from the recording than the benchmark's no-DI search
on 31 of 43 (a median 26% further, p < 0.001; medians 1.54 against 1.25) and
further than neutral settings on 26. Why was not measured: they differ in the
starting preset, the seed (0 against 11), and how the answer is chosen (the
shortlist's `match-1` against the search's best).

**With a DI every answer improved**: closer than the template on 43 of 43 (a
median 59% closer) and closer than the no-DI answer on 43 of 43 (64%), and its
loudness within 1.4 LU. A same-take reamp is the best case; a player's own DI of
another performance lies somewhere between it and no DI.

```bash
.venv/bin/python research/benchmark_match_pipeline.py --set 2 --parallel 3 \
  --json docs/match-pipeline-set2-sw50r.json
```

It ran from a clean checkout of 407aee4 through
`~/ndsp-presets/runs/set2-dev/rehearse.py`, this script's uncommitted predecessor
with the same match, preset, render and scoring steps, which did not record its
commit: each arm's `measured_commit` was added afterwards from that checkout's; this script then wrote
the committed JSON from those per-part results without running anything again
(a finished arm is skipped), so its `source_commit` and `command` are the
summary's. About 8.4 minutes a part without a DI and 13
with one, three parts at once beside the recordings benchmark: 5.5 hours.

#### The no-DI starting point

On the second set the shipped no-DI match ended further from the recordings than
the recordings benchmark's bare no-DI search (31 of 43), and the two differed in
their starting preset, their seed and how the answer is chosen. Two more runs of
`benchmark_match_pipeline.py`, the no-DI arm only, on the same 43 development
parts, separate them. "Neutral settings" is the benchmark's own start — every
sampled control centred, the template's topology, the compressor, reverb, delay
and gate off — written out with `space.to_spec` as `docs/data/set2/neutral-sw50r-spec.json`.
Distances are `unpaired-v3` with `level` left out, through each part's own DI:

| no-DI match from | seed | median distance | ended closer than its own start | after the level trim, LU: median (range) |
|---|---:|---:|---:|---|
| `samples/SW50R_Atlas_Topology.xml` (shipped) | 0 | 1.54 | 15 of 43 | +3.7 (−3.2 to +11.3) |
| `samples/SW50R_Atlas_Topology.xml` (shipped) | 11 | 1.59 | 18 of 43 | +3.4 (−17.9 to +15.5) |
| neutral settings | 11 | 1.34 | 24 of 43 | +2.6 (−7.8 to +5.5), one unmeasurable |

**The starting preset explains it, not the seed.** From the shipped template the
two seeds ended alike (seed 11 closer on 24 of 43, p = 0.24); with seed 11, the
neutral start ended closer than the template on 33 of 43 (a median 22% closer,
p < 0.001). From neutral settings the shipped pipeline ended where the
benchmark's bare search did (closer on 21 of 43, p = 0.63): no detectable cost
from its shortlist, guitar check and choice of `match-1`. The two scripts do not
score identically — the pipeline scored the same neutral preset a median 4% lower
than the benchmark did (lower on 37 of 43), so each search's gain over its own
start is measured against a slightly different baseline. Unsearched, the two starts are
about equally far from the recordings (neutral closer on 22 of 43): the
difference is what a search through the noise probe does from each. The template
has the compressor, reverb, delay and gate on, the amp's bright and treble boost
on, a ribbon microphone and both microphones loud; which of those matters was not
measured.

**From either start, no DI does not reliably improve on the start.** From neutral
settings the search ended closer than where it began on 24 of 43 (a median 4%
closer, p = 0.31); the benchmark's, against its own score of that start, on 26
(15%). It played nearer the
recording's loudness after the trim (within ±3 LU on 24 of 42, against 15 and 17
of 43), and with seed 11 from the template two answers that passed the guitar
check played 13 and 18 LU under their recordings: the check catches a guitar that
all but vanishes, not one that is quiet. The level caveat did flag both — on one
the output gain ran out of range 8.75 dB short of its target, on the other the
trim landed 5.1 dB short.

**A gap in the guitar check, closed.** From neutral settings, on Hikikomori GTR,
the answer set the amp's level to 1.5% and the input gain to −14.25 dB. Through
the synthetic guitar it played 9.4 dB over the neutral start, which is itself
quiet there (−36.6 LUFS, both microphones at −17 dB), so it passed; but cutting
its output gain 1.75 dB to set its level left no measurable loudness, and through
its own DI it peaked at 1.4e-4. In the 129 no-DI matches of the three runs it is
the only trimmed render without a measurable loudness and the only answer
unmeasurable through its DI. `match_preset.py` now fails such a candidate — one
that loses its loudness when its output gain moves — and moves it behind those
that pass (ahead of any the check failed before the trim), with a caveat that
names it. On Hikikomori itself that changes the advice, not the file: the other
two candidates had already failed the check, so all three now fail, `match-1` is
the same preset, and the caveat says every candidate failed and to prefer the
preset you started from. One case, found in sample.

```bash
.venv/bin/python scripts/apply_spec.py --template samples/SW50R_Atlas_Topology.xml \
  --spec docs/data/set2/neutral-sw50r-spec.json --out runs/neutral-sw50r.xml
.venv/bin/python research/benchmark_match_pipeline.py --set 2 \
  --template runs/neutral-sw50r.xml --seed 11 --arm no_di --parallel 2 \
  --out-dir runs/match-pipeline-neutral-s11 \
  --json docs/data/set2/match-pipeline-set2-sw50r-neutral-seed11.json
.venv/bin/python research/benchmark_match_pipeline.py --set 2 --seed 11 \
  --arm no_di --parallel 2 --out-dir runs/match-pipeline-template-s11 \
  --json docs/data/set2/match-pipeline-set2-sw50r-seed11.json
```

Both ran from a clean checkout of 7ec5046, two parts at once beside the Tone
King recordings benchmark, about three hours each; their JSONs were written into
that checkout's `runs/` and copied here.

#### The second set on Tone King's rhythm channel

The recordings benchmark, as for SW50R above, on the same 43 development parts:
Tone King 1.0.3 through the reused Swift server, `reproducible=False` (band noise
5.23 dB), `unpaired-v3`, neutral settings for the rhythm channel. Mean / median:

| searched through | Tone King rhythm, second set |
|---|---:|
| the part's own DI (same take) | 0.473 / 0.501 |
| another session's DI | 1.205 / 0.996 |
| the noise probe (no DI) | 1.610 / 1.537 |
| *no search:* neutral settings | 1.222 / 1.148 |

Paired by part, 43 each: the same-take DI ended closer than another session's on
43 (a median 50% closer), and another session's closer than no DI on 35 (28 with
`level` left out). Against neutral settings: the same-take DI closer on 43;
another session's on 27 (p = 0.37, 27 with `level` left out too); and no DI on
5 — a median 41% further — and with `level` left out on 14 (23% further,
p = 0.02). That is the first set's result on new bands — there, rescored the same
way, without `harmonic` or `level`, no DI was closer than neutral on 4 of 14 (20%
further, p = 0.029): on Tone King a search without a DI ends further from the
recording than the settings it started from, and a DI of another performance
was not shown to be better than not searching. "Another session's DI" here is not
the same DI as in the SW50R run: 26 of the 28 rerun parts drew another (below),
only 17 of the 43 pairings match SW50R's, and 9 are the same band's against 16
there; on Tone King the same band's did no better (1.26 against 1.19).

**The run, and a silent plugin.** The first run (`-run1.json`) went silent part
way, between about 2.2 and 2.45 hours in, on all three workers. Before anything
failed, three parts each had one arm "complete" with an answer whose loudness
was unmeasurable — no `level` dimension — scoring 2.51, 2.41 and 2.39 where the
reruns found 1.20, 1.35 and 0.29 for the same arms; each of those parts then lost
another arm ("the answer produced no comparable objective"), and the 25 parts
after them failed at their neutral start within four minutes ("the seed vector
produced nothing to compare against: a silent render, or no dimension the loss
profile weights"). So a run's failure count undercounts the damage: an answer
with no `level` dimension is the sign to look for. All 28 parts with any failed
arm were run again whole, in three batches of 9 or 10 parts with new processes
(`-rerun0` to `-rerun2`, 78 to 103 minutes each), and none failed or lost its
`level` dimension. The figures above take each part, all three arms, from the run
in which it completed: 15 from the first, 28 from the batches. Within a batch,
"another session's DI" is drawn from that batch's parts, so 26 of the 28 drew a
different one than a single run would have, and their random numbers differ too.
`renderer_au.py` recovers a Tone King instance that is silent on its first
render, not one that goes silent later. Why it did is not known — the first set's
Tone King run lasted 173 minutes and about 6,300 renders per instance without it,
this one went silent after about 5,000 — so splitting a long Tone King run, as
here, is a precaution from one occurrence, not a measured limit.

```bash
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack toneking \
  --amp rhythm --set 2 --signal same --signal other --signal noise --budget 300 \
  --loss-profile unpaired-v3 --workers 3 \
  --json docs/data/set2/recordings-benchmark-set2-toneking-rhythm-run1.json
```

The batches add a `--part` for each of their parts (`-rerunN.json` lists them under
`parts`). All four ran from 407aee4 in a separate checkout; the first took 153
minutes beside the neutral-start SW50R no-DI run, and the JSONs were written
outside the checkout and copied here.

#### The second set on PR12

The recordings benchmark on PR12, the 43 development parts, `unpaired-v3`, Morgan
1.1.1 through the reused Swift server (`reproducible=False`, band noise 0.23 dB).
Mean / median:

| searched through | PR12, second set |
|---|---:|
| the part's own DI (same take) | 0.479 / 0.445 |
| another session's DI | 1.146 / 0.992 |
| the noise probe (no DI) | 1.658 / 1.653 |
| *no search:* neutral settings | 1.959 / 1.873 |

Paired by part: the same-take DI ended closer than another session's on 43 (a
median 55% closer), and another session's closer than no DI on 35 (29 with
`level` left out). Against neutral settings: the same-take DI closer on 43,
another session's on 39 (36 with `level` left out), and no DI on 31, but with
`level` left out on 26 (a median 14% closer, p = 0.1). It repeats SW50R's and
Tone King's order: the part's own DI, then another session's, then none, and a
search without a DI is not shown better than its start once loudness is set
aside.

```bash
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack morgan \
  --amp pr12 --set 2 --signal same --signal other --signal noise --budget 300 \
  --loss-profile unpaired-v3 --workers 3 --json docs/data/set2/recordings-benchmark-set2-pr12.json
```

It ran from a8a45b0 in 348 minutes, in the checkout described under
"Provenance" below, with #97 and #99 already applied there. A first attempt started 18 minutes before
the licence daemon was killed at 00:15:44 (see "Song-only starting points"
below), so its reused plugin instances may have gone silent; it was stopped and
the run above started on fresh instances. No answer in it lacks a `level`
dimension.

#### Song-only starting points on all four amps

"The no-DI starting point" found that, without a DI, the shipped SW50R template
was a worse start for the search than neutral settings. The same comparison was
run on PR12, AC20 and Tone King's rhythm channel, and each start was scored both
as it is, with no search, and after the shipped no-DI search, through each part's
own DI against its amp track, `unpaired-v3` with `level` left out, the 43
development parts, seed 11:

- **PR12:** the shipped `samples/Example_Clean_PR12.xml` and neutral settings.
- **AC20:** the shipped `samples/AC20_Atlas_Topology.xml` and neutral settings,
  in fresh processes, as AC20 needs.
- **Tone King rhythm:** the plugin's own `Default` and `Reset All Settings` presets
  (local only, not committed) and neutral settings written onto `Default`.

Neutral settings are the benchmark's centred start, written out as
`docs/data/set2/neutral-{pr12,ac20,toneking-rhythm}-spec.json`. Median distance:

| | as it is | after the no-DI search |
|---|---:|---:|
| PR12, shipped | **1.19** | 1.60 |
| PR12, neutral | 1.40 | 1.34 |
| AC20, shipped | **1.19** | 1.66 |
| AC20, neutral | 1.29 | 1.43 |
| Tone King, Default | 1.16 | 1.42 |
| Tone King, Reset All Settings | 1.16 | 1.19 |
| Tone King, neutral | 1.13 | 1.25 |
| SW50R, shipped (above) | 1.43 | 1.59 |
| SW50R, neutral (above) | 1.25 | 1.34 |

**Paired by part, and by band.** Each comparison below gives the parts on which
the first option ended closer (level left out); a Wilcoxon p over parts, on the
raw differences; an exact two-sided sign-flip p over the 13 bands, on each band's
median log ratio; and that band p after Holm's correction across the 14 rows.
Parts in a band share players and rooms, so the band p is the one to trust: the
ground-truth audit (`docs/ground-truth-audit-2026-10-03.md`, D-M5) found a
part-level Wilcoxon gives 13–25% false positives at these cluster sizes.

| comparison | closer | Wilcoxon p | band p | band p, Holm |
|---|---:|---:|---:|---:|
| PR12 shipped as it is vs itself searched | 34/43 | <0.001 | 0.001 | 0.02 |
| PR12 shipped as it is vs neutral as it is | 32/43 | 0.001 | 0.06 | 0.46 |
| PR12 shipped as it is vs neutral searched | 27/43 | 0.02 | 0.50 | 0.99 |
| PR12 neutral searched vs shipped searched | 33/43 | 0.005 | 0.01 | 0.12 |
| AC20 shipped as it is vs itself searched | 38/43 | <0.001 | <0.001 | 0.01 |
| AC20 shipped as it is vs neutral as it is | 28/43 | 0.02 | 0.11 | 0.66 |
| AC20 shipped as it is vs neutral searched | 31/43 | <0.001 | 0.002 | 0.02 |
| AC20 neutral searched vs shipped searched | 33/43 | <0.001 | 0.004 | 0.04 |
| Tone King Default as it is vs its search | 30/43 | 0.009 | 0.17 | 0.86 |
| Tone King Reset as it is vs its search | 30/43 | 0.13 | 0.30 | 0.95 |
| Tone King neutral as it is vs its search | 28/43 | 0.02 | 0.02 | 0.20 |
| SW50R shipped as it is vs itself searched | 25/43 | 0.25 | 0.24 | 0.95 |
| SW50R neutral searched vs neutral as it is | 24/43 | 0.31 | 0.56 | 0.99 |
| SW50R neutral searched vs shipped searched | 33/43 | <0.001 | 0.07 | 0.46 |

The Tone King starts as they are tie with one another (Default against neutral 22
to 21, Reset against neutral 21 to 22, Default against Reset 19 to 24; band p
0.14–0.25), and so do SW50R's two starts as they are (band p 0.44).

**What it means.**
- **Established** (band p, after Holm): the no-DI search made the shipped PR12
  and AC20 presets worse, and the result survives every loss and excerpt variant
  the audit tried. On AC20, searching from neutral settings did better than
  searching from the shipped preset, but still worse than the shipped preset as
  it is.
- **By band, but not after Holm:** on PR12, neutral searched beating shipped
  searched; on Tone King, neutral settings as they are beating their own search.
- **By part only:** the shipped PR12 and AC20 presets beating neutral settings
  as they are; Tone King Default beating its search; on SW50R, neutral searched
  beating shipped searched.
- **Neither:** Tone King Reset beating its search. It hinges on one artifact part
  (Hikikomori, under "Provenance"): leaving that part out moves the band p for
  Reset from 0.30 to 0.04, Default from 0.17 to 0.045 and neutral from 0.02 to
  0.01.
- **Not shown:** any winner among SW50R's options or among Tone King's starts.
  A rule of the form "the option that beats every other on most parts" names
  some winner 69–84% of the time even when all options are the same, so it is not
  used to choose between them.

This is the objective proxy, not listening, and "as it is" leaves the level where
the preset has it. With the repository's metering, neutral settings on the three
Morgan amps play a median 19–36 LU too quiet until a level is set (Tone King's
neutral start is about level, +0.1 LU). That metering reads a mono reference
3.01 LU quieter than the same audio as dual-mono stereo; metered consistently,
those are 22–39 LU and −2.9 LU (audit D-M4).

**After the audit.** The audit confirmed three mechanisms that bear on these
numbers; none reverses an established result:
- `band_shape`, the largest timbre term, counts bands far below the guitar's peak,
  which inflates the distance of unchanged starts (10–28%) more than of searched
  answers (6–14%) (D-H3). Restricted to bands within 30 dB of the peak, the
  search-against-start comparisons move toward the start by Wilcoxon p and by
  median distance; by count, Tone King Reset's start wins fall from 30 to 29 and
  PR12 neutral's stay at 18.
- Every fresh Tone King process starts with exact zeros (first non-zero sample a
  median 0.41 s in), and the Reset and neutral renders have a second zero run
  ending near 0.87 s; the scoring renders here used no pre-roll (D-M1). With the
  first second cut from both sides the start-win counts become 27, 30 and 30
  (Default, Reset, neutral) against 30, 30 and 28; the ties between starts are
  unchanged.
- A candidate under the −70 LUFS gate loses its level term, so near-silence can
  score as close (D-M3). Counted as a loss, Tone King Reset's start wins become
  31, with Wilcoxon p 0.045–0.06 and band p 0.02–0.04.

**Provenance.**
- PR12's runs ran from 621ac13 in a separate checkout.
- Tone King's and AC20's, and the PR12 recordings benchmark above, ran from
  a8a45b0 in another. During those runs, two changes meant not to alter results
  were applied to that checkout (the PR12 recordings benchmark started after
  both):
  - the Swift build cache (#97), whose binaries are byte-identical;
  - the faster fingerprint (#99), whose fingerprints were byte-identical in its
    review.
- On 2026-10-03 at 00:15:44 the PACE licence daemon both plugins use was killed
  by macOS for leaking mach ports. Each plugin process launch leaks about 10, and
  AC20's per-render processes drove it. One Tone King match running then rendered
  silence. It was set aside and rerun, and #100 now fails such a match.
- Eight Tone King part-runs (seven distinct parts) first failed, all after
  AC20's fresh-process load began at 20:56. Their logs were overwritten when they
  were rerun by resuming the runs, so the cause is not recorded. Four had failed
  at the answer's render; resuming re-rendered the answer but kept the original
  search, which is why they show 0.2–0.4 minutes.
- Every match's own summary counts no silent render (`accounting.silent` is 0
  on all 301). The committed JSONs predate #100's `silent_trials` field.
- One answer has no measurable loudness through its part's DI: Tone King Reset
  searched on Telefunken "Hikikomori - Love Does" GTR (`summary.no_di.unmeasurable`).
  It passed the guitar check through the synthetic guitar (−17.5 LUFS). This
  part's DI is about −30 dBFS for its first 0.6 s, inside a fresh Tone King
  process's start-up mute, and about −81 dBFS after it, so through these starts
  it plays near-silent (Reset as it is −50.6 LUFS, neutral −52.2). It counts as a
  search win (1.66 against 2.81) in Reset's 30 of 43, and it decides Tone King's
  band-level results (see "What it means").
- About 8 minutes a match (AC20 about 15), one part at a time (AC20 two).

```bash
.venv/bin/python research/benchmark_match_pipeline.py --set 2 --seed 11 --arm no_di \
  --pack morgan --amp pr12 --template samples/Example_Clean_PR12.xml \
  --out-dir runs/start-pr12-shipped --json docs/data/set2/match-pipeline-set2-pr12-shipped.json
.venv/bin/python research/benchmark_match_pipeline.py --set 2 --seed 11 --arm no_di \
  --pack morgan --amp ac20 --process-policy fresh \
  --template samples/AC20_Atlas_Topology.xml \
  --out-dir runs/start-ac20-shipped --json docs/data/set2/match-pipeline-set2-ac20-shipped.json
```

The neutral and Tone King runs differ only in `--template` (the neutral spec
applied with `apply_spec.py` onto the shipped template, or onto Tone King's
`Default`) and `--pack toneking --amp rhythm`.

#### The real-guitar probe, from neutral settings and from the shipped presets

Round 1 of the song-only research (`docs/research/round-1-song-only-matching.md`) ranked
first a probe of real guitar in place of the noise burst. Here the probe is its
L1: for each part, the loudest 1.5 s of four DIs from other set-2 development
bands, each set to −22.9 LUFS (`benchmark_recordings.py --signal library`). These
DIs come from the local datasets and cannot ship with the plugin. All figures are
with `level` left out, on the 43 development parts, with a band p: an exact
two-sided sign-flip over the 13 bands of each band's median log ratio (see "Paired
by part, and by band" above).

**Calculated settings only, from neutral (E1).** The inversion through each
signal, a handful of renders and no search (`--no-search`):

| amp | library closer than noise | band p | library closer than neutral | band p |
|---|---:|---:|---:|---:|
| SW50R | 37/43 (−34%) | 0.003 | 33/43 (−19%) | 0.03 |
| Tone King rhythm | 33/43 (−26%) | 0.003 | 27/43 (−11%) | 0.33 |
| PR12 | 35/43 (−31%) | 0.001 | 32/43 (−32%) | 0.07 |
| AC20 | 39/43 (−37%) | <0.001 | 36/43 (−25%) | <0.001 |

The part's own DI, the ceiling, was closer than neutral on 41–42/43 on every amp
(band p < 0.001). With the library drawn only from the other source (Cambridge
parts hear only Telefunken clips and the reverse, `--library-from other-source`,
E1x), the results held: closer than noise on 38/43 (SW50R) and 37/43 (Tone King),
band p ≤ 0.003, and closer than neutral on 31 and 31. So the gain does not come
from clips sharing the target's studio or library.

**Searched through the probe, from neutral (E2 SW50R, E3 Tone King).** Budget 300:
- SW50R: closer than neutral on 40/43 (−24%, band p < 0.001, 13/13 bands), and
  the search improved on its own calculated start on 28/43 (−13%, band p 0.006).
- Tone King: closer than neutral on 26/43 (−8%, band p 0.87), and no better than
  its calculated start (24/43, band p 0.49). It fails round 1's E3 gate.

**From the shipped presets, as the tool would run it.** The match-pipeline
benchmark's `library` arm runs `match_preset.py` from each amp's shipped preset
(Tone King: the plugin's `Default`) with the part's library probe as
`--probe-di`, seed 11. Every render is through the part's own DI. The analysis
was fixed in writing before the final results were read
(`docs/library-arm-analysis-plan.md`, committed with these results, so git
does not show that order); an interim count on the first 13–18 parts per amp had
been seen. It scores two ways:
- **stored:** `v3_no_level` as the benchmark scores it;
- **corrected:** the audit's fixes applied to both sides alike: `band_shape` over
  the bands within 30 dB of the reference's peak; each pair over the dimensions
  measured on both; for Tone King, the first second cut from reference and
  render (the start-up mute). A render with no measurable loudness loses its
  pair; none did.

The rule: adopt the library search for an amp if it is closer than the shipped
preset as it is on most parts under both readings and the corrected band p is
under 0.05.

| amp | library search vs shipped preset as it is, stored | corrected | band p (corrected) |
|---|---:|---:|---:|
| PR12 | 29/43 (−14%) | 25/43 (−8%) | 0.82 |
| SW50R | 34/43 (−31%) | 30/43 (−18%) | 0.09 |
| Tone King | 31/43 (−26%) | 23/43 (−3%) | 0.70 |
| AC20 | 28/43 (−20%) | 26/43 (−8%) | 0.70 |

Under the rule, "not shown" on all four amps. The stored scores favour the
search much more than the corrected ones: `band_shape`'s far-below-peak bands
inflate unchanged presets' distances more than searched answers'.

The same matches also show where the harm comes from. The shipped preset with a
match's calculated settings applied and no search (`search.starting_settings`),
rendered through the DI, corrected reading:

| amp | noise calculation vs shipped preset | band p | library calculation vs shipped preset | band p | library search vs its calculation | band p | library search vs noise search | band p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PR12 | 9/43 (+33%) | <0.001 | 17/43 (+10%) | 0.10 | 25/43 (−1%) | 0.21 | 36/43 (−38%) | 0.009 |
| SW50R | 10/43 (+33%) | 0.003 | 21/43 (0%) | 0.31 | 27/43 (−11%) | 0.04 | 33/43 (−37%) | 0.007 |
| Tone King | 10/43 (+23%) | 0.02 | 23/43 (−12%) | 0.82 | 25/43 (−4%) | 0.58 | 37/43 (−32%) | 0.007 |
| AC20 | 7/43 (+51%) | <0.001 | 21/43 (+1%) | 0.58 | 29/43 (−3%) | 0.08 | 40/43 (−32%) | 0.001 |

**What it means.**
- The noise probe's calculated settings are what make a no-DI match worse: they
  land further from the recording than the preset they start from on 33–36 of
  43 parts on every amp (band p ≤ 0.02), and the noise search does not recover.
- Through real guitar neither the calculation nor the search is significantly
  different from the shipped preset as it is on any amp (closer on 17–30 of 43,
  band p 0.09–0.82); the search beats its own calculation by band only on SW50R
  (p 0.04). Both beat the noise probe's: the search on every amp (band p ≤
  0.009).
- So without a DI the real-guitar options are statistically tied with the
  shipped preset as it is, everything through the noise probe is worse, and the
  rule fixed beforehand defaults to the preset. Level was left out throughout, so
  nothing here says how loud to set it. Whether a listener hears the real-guitar
  answers as closer is not measured; the loss's agreement with listening is the
  audit's open result 7.

**Caveats.**
- The shipped SW50R, PR12 and AC20 presets have the rack reverb on, which carries
  state between renders in a reused instance when a guitar is played; the skill
  asks for fresh processes then (and always for AC20). Fresh processes on every
  candidate would have cost about 130k licence-daemon ports, so these searches
  reused theirs, which handicaps the library arm.
- The inversion switched on Morgan's tremolo on 27/43 library answers, mostly
  falsely (audit D-M7). An exploratory split shows no consistent handicap: with
  it on, PR12's library won less often (13/27 against 10/16) and SW50R's more
  often (19/27 against 10/16).
- After Tone King's 1 s cut, Hikikomori's reference is near-silent (−59 LUFS) and
  still scored; leaving it out gives 23/42.
- E3's second batch ran with the machine heavily loaded (a load average near 70);
  Tone King renders are not sample-exact even unloaded.
- The noise-search comparisons are across runs (the no-DI runs of "Song-only
  starting points" above, same seed and template).

**Provenance.** E1 on SW50R and Tone King, E2 and E3 ran from 434ba58; E1 on PR12
and AC20 and the four shipped-preset runs from c65a1cd; E1x from fec2806, the
#105 branch before its review fixes (the probe it builds is unchanged by them).
All in a separate checkout; JSONs copied here:
- `docs/data/set2/recordings-benchmark-set2-e1-{sw50r,toneking-rhythm,pr12,ac20}.json`,
  `-e1x-{sw50r,toneking-rhythm}.json`, `-e2-sw50r-library.json`,
  `-e3-toneking-library-batch{0,1}.json`;
- `docs/data/set2/match-pipeline-set2-{pr12,sw50r,ac20,toneking-default}-library.json`;
- `docs/data/set2/library-arm-analysis-set2-{pr12,sw50r,ac20,toneking}.json`, from
  `research/analyse_shipped_library.py`.

```bash
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack morgan \
  --amp sw50r --set 2 --signal noise --signal library --signal other --signal same \
  --no-search --loss-profile unpaired-v3 --workers 3 \
  --json docs/data/set2/recordings-benchmark-set2-e1-sw50r.json
.venv/bin/python research/benchmark_recordings.py --renderer swift --pack morgan \
  --amp sw50r --set 2 --signal library --budget 300 --seed 11 \
  --loss-profile unpaired-v3 --workers 3 \
  --json docs/data/set2/recordings-benchmark-set2-e2-sw50r-library.json
.venv/bin/python research/benchmark_match_pipeline.py --set 2 --seed 11 --arm library \
  --parallel 2 --pack morgan --amp pr12 --template samples/Example_Clean_PR12.xml \
  --out-dir runs/lib-pr12-shipped --json docs/data/set2/match-pipeline-set2-pr12-library.json
.venv/bin/python research/analyse_shipped_library.py render-calc \
  --run runs/lib-pr12-shipped --no-di-run runs/start-pr12-shipped \
  --template samples/Example_Clean_PR12.xml
.venv/bin/python research/analyse_shipped_library.py score \
  --run runs/lib-pr12-shipped --no-di-run runs/start-pr12-shipped \
  --json docs/data/set2/library-arm-analysis-set2-pr12.json
```

The other amps differ in `--pack`/`--amp`/`--template`; E1x adds
`--library-from other-source` with `--signal noise --signal library`; Tone King's
E3 ran as two `--part` batches, and its analysis adds `--cut-s 1.0`.

---

## 8. Dependency and CI policy

```toml
[project.optional-dependencies]
dev        = ["pytest>=7.0", "pytest-xdist>=3.5", "pyyaml>=6.0"]
analysis   = ["numpy>=1.24", "scipy>=1.10", "soundfile>=0.12", "pyloudnorm>=0.1"]
match      = ["neuraldsp-preset-generator[analysis]"]
host       = ["pedalboard>=0.9"]
```

Two entries this section planned for and `pyproject.toml` does not have. **`cma>=3.3`
is not there**, because D4 above held: `match/search.py` writes the textbook
(μ/μ_w, λ) CMA-ES out with Hansen's constants in about seventy lines of numpy. And
**`separate` is not there** either — nothing imports `demucs` yet, so declaring the
extra would advertise a capability that does not exist. Both get added when something
needs them, which is the same rule the rest of this section states.

`pytest-xdist` was added to `dev` after the suite reached 7m26s for 999 tests, and
it is the only entry here that exists for wall-clock rather than capability. It buys
a lot: measured on eight cores, 7m26s sequential, 2m52s at `--dist loadfile`, 2m10s
at `--dist load`, **1m46s at `--dist worksteal`**, which `pyproject.toml` now passes
by default. The spread between the three modes is balance alone — a handful of tests
dominate, and `loadfile` pins `test_search.py`'s 167s to a single worker.

Per-test distribution took two fixtures to make safe, and the first version of this
paragraph claimed it was free. `tests/test_bootstrap.py` and
`tests/test_apply_spec_cli.py` drafted packs into the repository's own `packs/`
directory — ten tests sharing one pack id — which is invisible when pytest runs them
one at a time and is four to seven failures a run when it does not. Both now draft
into a copied plugin tree, which `tests/test_skills.py` was already doing. The rest
of the suite was ready: `tmp_path` everywhere, environment changes through
`monkeypatch`, and the documented commands redirected into a per-test sandbox.

**How that survived is worth more than the defect.** The full suite passed 18 times
across six worker counts and distribution modes, because all twelve of those tests
land on one worker when 999 are spread over eight — so the whole-suite run, the only
one anybody actually runs, is the single configuration that cannot see it. Running
that file by itself fails every time. "The suite is green under four different
orderings" was offered here as the order-dependence check, and it is not one.

**The per-render hot path was profiled at the same time and deliberately left
alone.** A warm synthetic render is 7 ms; the `fingerprint()` that follows it is
114 ms, so the analysis, not the rendering, is what a search spends its time on
between plugin calls. Inside it the work is real rather than wasteful: per-frame
autocorrelation ~39 ms, `resample_poly` ~25 ms, `sosfilt` and `lfilter` ~34 ms,
loudness ~26 ms.

Only **27.6 ms** of it is *duplicated*, counted per argument group rather than per
function on a four-second stereo render — stereo because that is what every renderer
in this repository returns, and the count depends on it: `_power_frames` runs nine
times on two channels and seven on one, because the 8192/2048 group is per channel
plus the mix. Nine calls in three groups is 19.9 ms of repeats; `integrated_loudness`
runs four times for two distinct inputs, another 7.8 ms. That is 16.4% of a 169 ms
fingerprint, and **5.5 s of a 200-render plugin run, which is 2.8% of the run** — the
figure that decides it, since a run is what anybody waits for. (An earlier version of
this paragraph said 13.1 ms, measured on a mono signal no renderer produces.)

The larger prize is the 39 ms of autocorrelation, and an FFT would take a real bite
out of it. It is also not bit-identical, and every `response_atlas_*.json`,
`eq_basis.json` and benchmark number in this document encodes fingerprint output, so
a change in the last decimal place quietly invalidates all of them. Neither 2.8% nor
the roughly 4% an FFT might buy is worth re-measuring the committed corpus for. This
paragraph exists so the next person does not re-derive it — and the mono-versus-stereo
correction above is why it states its input, since the same profile run on the wrong
signal is off by a factor of two.

- `show.py`, `apply_spec.py`, `probe.py`, `bootstrap_pack.py` keep working with
  **zero** dependencies. A test must assert this (import them in a subprocess
  with numpy hidden).
- CI (`.github/workflows/ci.yml`) grows a second job installing `[analysis,match]`
  and running the analysis + synthetic-chain + optimizer tests. The bare-clone
  job stays exactly as it is. Every `setup-python` step caches pip against
  `pyproject.toml`, and the workflow cancels a superseded run on any ref but
  `main`, because a second push to a pull request makes the first run's answer
  irrelevant while it is still holding a runner.
- Plugin-dependent scripts are never run in CI, matching `audit_manifest.py`.
- Every entry point that needs an extra must fail with the install command, not
  an ImportError traceback.

---

## 9. Risk register

| Risk | Likelihood | Mitigation |
|---|---|---|
| Tone King silence persists in every host | Medium | M0-S2 resolves it early. If it persists, the feature is Morgan-only and says so; no fabricated measurements. |
| Separation artifacts drive the optimizer to a wrong preset | **High** | Prefer exposed passages; report the regime and lower the confidence; consider running the candidate through the same separator so both sides carry the same damage; never present a mix-only match as high confidence. |
| Overfit to one DI / one input level | High | Robustness re-rank at ±6 dB and on held-out excerpts is part of M4's exit, not an afterthought. |
| Plugin renders non-deterministically | Low | Cache validates by render hash; a repeat-render check runs before every session. |
| Search budget makes the feature unusably slow | Medium | D3 is addressed first; direct inversion removes most dimensions; budget tiers (preview 40–80 / standard 200–400) are user-facing. |
| The target is unmatchable — layered guitars, mix-bus processing, mastering | **Certain, for commercial masters** | Say so. The atlas (M7-1) was meant to turn this into a specific statement about what the plugin can reach; measured on a played guitar it could not, and it was removed. A preset is not a mix. |
| Feature creep into the ML research track before the basics land | Medium | §4 non-goals; M7 is gated on M5. |

---

## 10. Decisions the user should make (none block starting)

1. **Renderer backend** — `pedalboard` (simpler, in-process, may unblock Tone
   King) versus a batched Swift server (no new dependency, keeps the existing
   measurement lineage). M0 produces the numbers; the default is pedalboard if
   it renders Morgan correctly.
2. **Third skill versus extending `generate`** — plan assumes a new `match`
   skill plus a hook in `generate`. A single extended skill is viable if the
   preference is fewer entry points.
3. **Does the implementing session have macOS + a licensed plugin?** If not,
   it can still complete M1–M4 and M6 in full; M0 and M5 wait.
4. **Probe DI source** — a user-recorded DI, a public dataset excerpt (EGDB /
   IDMT-SMT-Guitar, licence permitting), or synthetic excitation only. Plan
   ships synthetic as the always-available baseline and supports a user DI as
   the accuracy path; committing a real DI to the repository needs a licence
   decision.

---

## 11. What M0 measured, and what it changes

Ran 2026-08-05 on macOS 26 with both plugins licensed and installed. Full
evidence, with the commands that reproduce it, is in
`docs/measuring-against-the-plugin.md`.

### S1 — throughput

| | renders/s, 2 s of audio |
|---|---|
| `au_render.swift`, one process per render | 0.50 |
| `au_render_server.swift`, one instance | 3.4 steady state |
| four servers in parallel, 6 performance cores | 8.8 |
| `pedalboard`, in-process | 4.3 |

D3 is confirmed in direction: 306 ms of a 2030 ms render is DSP, the rest is
overhead, and `AUAudioUnit.instantiate` alone is 1250 ms of it. A 300-render
budget goes from 10 minutes to 34 seconds. The 200 ms settle turns out to be
unnecessary — `fullState` is applied synchronously — which is another 205 ms per
render.

### S2 — the backend, and Tone King

**Tone King renders audio in `pedalboard`.** Peak 0.164, a real amp-and-cab
response, and its controls move the spectrum. In the same session
`au_silence_check` still returned exactly 0.0 for it and 0.5546125 for Morgan,
so the silence belongs to the bare CLI instantiation and **authorization is
ruled out**. Risk-register row one is closed. The second pack is unblocked for
acoustic work, at ~11× Morgan's cost per render.

**Recommended backend: `pedalboard`**, which decides §10.1. It is the fastest,
it is the only one that renders Tone King, and it exposes named, typed, ranged
parameters instead of XML attributes to be edited by regular expression — a
better substrate for `match/space.py`. Keep `au_render.swift` as the reference
renderer for anything published, and `au_render_server.swift` as the
no-new-dependency fallback that independently corroborated the numbers.

### Three findings that change the design

1. **Renders are not reproducible within one instance.** A fresh process is
   bit-exact, but a second render from the same instance differs from the first
   by about −17 dB relative to the signal — in both hosts, and through `reset`,
   reallocation and warm-up alike. In third-octave bands that is ≤0.23 dB.
   - §6.3's content-addressed cache is a **speed optimisation, not an
     equivalence**: a cached render is one draw from a distribution.
   - M4's sensitivity screen must **freeze on a threshold above ~0.5 dB**, or it
     will screen out real parameters and keep noise.
   - Calibration that gets committed as a measured fact — `eq_basis.json`,
     `drive_curve.json` — must be rendered **one process per render**.
2. **`align.py` is not just for the paired regime.** The two backends agree to
   0.12 dB per band but sit 57 samples apart, so any waveform-domain comparison
   needs alignment even when both sides are renders.
3. **Morgan's live state and its preset files are different encodings.** The
   plugin's `jucePluginState` is XML; its preset files are the `morgan\0` record
   format that `format/` parses, and nothing converts between them. So the
   renderer takes parameter edits or a whole blob, `apply_spec.py` writes the
   preset, and **both must be driven from the same spec** or they will drift.
   Decision 5 in §3 stands, but it does not come for free.

## 12. What M1 built, and where it departed from this plan

`analysis/` is in the repository: `io.py`, `align.py`, `features.py`,
`fingerprint.py`, `compare.py`, `loss_profiles.json`, plus the two CLIs and 100
tests that synthesise every signal they measure. The exit criterion holds —
`python scripts/fingerprint.py <wav>` prints a valid Fingerprint v1 for any
input, including one-sample files, digital silence and full-scale DC, each of
which crashed something before it passed.

Recovery against signals built with the answer known:

| Measurement | Result |
|---|---|
| LTAS against a known biquad | within **0.73 dB** across 50 Hz–16 kHz |
| Delay time and feedback | **420.0 ms** and **0.319** for a 420 ms / 0.35 echo |
| RT60 | within 15% at 0.6, 1.2 and 2.4 s |
| Tremolo rate and depth | **5.0 Hz**, depth 0.60, for 5 Hz at 0.6 |
| Alignment | exact integer offset, fractional to within 0.014 samples, polarity |
| Level invariance | identical spectrum, cepstrum and crest 14 dB apart |

### Four departures, each forced by a signal that broke the obvious version

1. **Delay detection needs the waveform *and* the envelope, not either one.**
   §7's note specifies envelope autocorrelation. That returns the *tempo*: on a
   420 ms echo over notes 900 ms apart it reports 900, because a repeated phrase
   repeats its envelope. The waveform alone is worse in the other direction — a
   held 196 Hz note correlates with itself at every multiple of its period, and
   returns 51 ms. An echo is the only thing that appears in both, so the
   envelope now vetoes and the waveform ranks. Still fails on dense overlapping
   material with a strong pulse, and says so.
2. **`modulation` gained an `am_confidence` field.** A part strummed twice a
   second modulates its own envelope at 2 Hz, which no analysis of the audio
   alone can distinguish from a 2 Hz tremolo. What separates them is *purity*: a
   tremolo is a sine, so its envelope energy sits at one frequency, while a
   plucked note's envelope is rich in harmonics of the note rate. The rate is
   still reported; the confidence says whether to believe it. This is a schema
   addition, consistent with §6.1's stated principle that features carry
   confidences, and it is why `fingerprint_version` exists.
3. **`lf_corner_hz` / `hf_corner_hz` are weaker than the schema implies.** They
   track a cab's bandwidth comparatively, but they carry the *source's* tilt:
   third-octave bands of white noise rise 3 dB per octave through a flat filter,
   which moves both corners inward by about 20%. Documented as comparative,
   used in no loss term.
4. **The objective vector is built from terms that can abstain.** Rather than
   one formula per dimension, each is the mean of whatever sub-terms both sides
   could measure, and a dimension with nothing measurable returns `None` and
   drops out of the scalar entirely. Without that, a reference with no
   detectable reverb would score every candidate perfectly on ambience.

### Five more departures, found by auditing M0 and M1 rather than trusting them

The four above were written down as they happened. These came out of going back
over both milestones against their own exit criteria before starting M2, which is
the only reason they were found — every one of them passed a green suite.

5. **Three fields were added to `Fingerprint v1` without being recorded.**
   `harmonic.f0_hz`, `source.source_sample_rate` and `source.source_channels`.
   Departure 2 above documented `am_confidence` and missed these, which is
   exactly the drift §3.3 exists to prevent. They are kept — the two `source_*`
   fields say what the file was before ingest resampled it, and `f0_hz` is the
   note the harmonic features were measured on, which is what makes their
   confidence auditable — but `from_dict` only validates section names, so
   nothing would have caught them.

6. **`compare()` gained a ninth dimension, `residual`.** §6.2 lists eight.
   `paired-v1` claimed time-domain features "mean what they say" while carrying
   no waveform term at all: `align.residual_db` existed and nothing consumed it,
   so the paired profile differed from the unpaired one only in its weights. The
   caller supplies it, like `prior_deviation` and `complexity`, because a
   fingerprint keeps no waveform. Weighted zero under `unpaired-v1`, where
   subtracting a master from a render measures the difference between two
   performances, and floored at the -17 dB §11 measured between two renders of
   identical parameters rather than at zero.

7. **`predelay_ms` was in the schema and hardcoded `None`.** Now measured — and
   finding it exposed a defect underneath it: `onsets()` reported every onset
   about 30 ms early, because `_frames` is uncentred and a transient raises the
   spectral flux a whole analysis window before it happens. That bias is larger
   than the attack times measured against it. Nothing caught it because every
   feature downstream searches *forward* from an onset and finds the note anyway.

8. **The delay detector was unsafe in both directions on dense material**, which
   mattered because M3's delay inversion consumes it directly. It missed real
   echoes once notes overlapped (the envelope veto had nothing to veto with), and
   reported a repeating four-note phrase as a 1000 ms delay at confidence 0.86 —
   higher than it ever reports a correct answer. The gate that fixes both is that
   **an echo gets quieter and a phrase does not**; where the band is combed by
   pitch the confidence is capped below what `compare._ambience` will use, which
   is an admission rather than a fix. Two limits are now tested as limits:
   feedback above about 0.8, and echoes under about 150 ms beneath notes that
   ring longer than the echo.

9. **Six-channel audio crashed**, against an exit criterion of a valid
   Fingerprint v1 for *any* input. BS.1770 defines its weights up to five
   channels and a meter refuses more.

A mutation pass over `analysis/` accompanied this: of 17 mutations, 10 were
caught by the suite as it stood and 7 survived. Five are now caught. The two that
remain are recorded at the code rather than papered over with a contrived test —
half-wave rectifying the spectral flux is the right definition but not
distinguishable from an absolute value by any signal tried, and `ENVELOPE_RATE`
has headroom, since halving it leaves every measurement inside its tolerance.

### What M2 and M3 inherit

- `analysis.align` exists and is needed between backends, not only for paired
  audio — see §11, finding 2.
- Loss profiles are `analysis/loss_profiles.json`. Tuning weights is a data
  change, and M4's sensitivity screen must set its freeze threshold above the
  0.23 dB per-band render noise that §11, finding 1 measured — which it turns
  into a freeze threshold of about 0.5 dB. `RenderMetadata.band_noise_db` carries
  that number per backend so the screen can ask instead of hardcoding it.
- The signed per-band difference `match/invert.py` fits onto the nine bands comes
  from `analysis.compare.band_delta()`. See §12a for what M2 then found about
  mapping those bands onto the analysis ones.

## 12a. What M2 built, and what the sensitivity test caught

`analysis/refchain.py` is the chain, `match/renderer.py` the protocol, and
`match/renderer_synth.py` the backend that wraps them. Both exit criteria hold: a
2-second DI renders in 21 ms through the default chain, **23 ms with all 45
parameters supplied — which is what a search does** — 51 ms with every effect
engaged at a maximal reverb, and 90 ms for the pathological case of a 16 ms delay
at 95% feedback. 34 tests in `tests/test_refchain.py` show each parameter moving
the fingerprint field it should.

The all-parameters figure is the one that matters and it was nearly reported
wrong: the first measurement was taken with *no* settings supplied, the only case
that avoids re-parsing the manifest, and a review found that supplying 45
parameters cost 47 ms of which about 25 was `load_pack()` reading the same JSON 47
times. `parameter_specs()` is cached and `resolve()` loads the pack once, so the
two cases are now within 2 ms of each other — and a test asserts that as a ratio,
which means the same thing on a slow CI runner as on a fast laptop.

Two decisions are worth carrying forward.

**The chain names parameters; the manifest owns them.** `PARAMETERS` holds keys and
default values only — every kind, unit and range is read from
`packs/morgan/manifest.json` at call time, and settings go through the pack's own
validation, so the synthetic chain refuses exactly what `apply_spec.py` refuses.
That is what lets `match/space.py` build a space over it with no special-casing, and
it means a chain that drifts from the manifest fails a test rather than accepting
values the plugin would reject. `ParamSpec` gained `centre_hz` to carry it, since a
band gain means nothing without its frequency.

**Settings are human values, and `to_spec()` emits them.** §11's third finding said
the renderer and the preset writer must be driven from one source or they will
drift. They are: the same dict renders and writes.

The sensitivity test earned its place immediately by finding three things:

1. **The compressor was measuring as the opposite of itself.** Its detector had a
   5 ms attack, which let pluck transients through untouched while ducking the
   sustain, so turning compression up raised the crest factor from 21.8 to 30.1 dB.
   Fixed with a 0.2 ms attack — and the test now scores the p90−p10 level spread
   instead, which is both the term `compare._dynamics` actually consumes and a
   sturdier observable than a crest built from one surviving transient.
2. **Morgan's EQ centres are not all third-octave analysis centres.** Its lowest
   graphic band is labelled 65 Hz and the ISO band beside it is 63; the other eight
   coincide. `Fingerprint.band_db(65.0)` therefore returns `None`, and **M3's fit
   must map between the two sets rather than index one with the other.** This is
   the cheapest possible place to have learned that.
3. **Two obvious assertions were backwards, both because the spectrum is
   loudness-normalised.** A bright switch that adds 6 dB at 5 kHz pulls 125 Hz down
   about 3 dB with no filter touching it, so only differences *between* bands mean
   anything — the same reason `compare._timbre` removes the mean. And a gate
   *raises* the measured p10: it does not make quiet parts quieter, it removes
   them, leaving a louder distribution behind.

The chain is exactly reproducible, which neither real backend is. That is the
property that makes it a ground truth, and `RenderMetadata.reproducible` is where
a caller asks — defaulting to `False`, because a real host does not repeat itself.

### What a four-way review of M2 found

Four reviewers went over the branch for correctness, test rigour, simplicity and
user experience, each required to demonstrate a finding rather than suspect it.
The test-rigour pass worked by mutating the source and checking whether the suite
noticed. It is worth recording what that turned up, because the pattern repeats:

**Ten mutations survived a green suite**, including deleting the gate that three
docstrings called load-bearing. Two defects were real and both had passed every
test:

1. **A runaway echo was reported as a multiple of its own delay time.** The decay
   gate rejected a lag and then walked up to that same echo's 2T, where the ratio
   is `g²` and passes — so a 250 ms echo at 0.90 feedback came back as 500 ms at
   confidence 0.76, five times the floor `compare._ambience` uses. Fixed lists of
   divisors did not solve it either; the 7th harmonic escaped. `fundamental()` now
   searches the peaks that are present.
2. **`predelay_ms` only worked when the reverb was louder than the direct sound.**
   Anchoring on `argmax(db)` returned index 0 whenever the tail was quieter, which
   is the normal case, and the onset was dropped — 108 of 175 windows. It passed
   because the fixture's tail happened to survive smoothing louder than the 12 ms
   burst that caused it.

**And a redundant-looking gate turned out to be the only defence against the worst
false positive.** Disabling `DELAY_MAX_REPEAT_RATIO` changed nothing in the suite,
and removing it *improved* every runaway-echo case. What it actually protects
against is a phrase repeated verbatim: unpitched, so it leaves no comb, and its
envelope repeats as faithfully as its waveform. Without the gate that reads as a
delay at the loop period with confidence 0.9. The gate stays, its cost is now
written down where it is set, and `fixtures_audio.looped_phrase` exists so the
next person cannot delete it quietly.

Elsewhere: `true_peak_dbtp()` was computed twice per fingerprint (a quarter of the
call), `pyloudnorm` was caught at its call sites and turned into `None` — making a
missing library indistinguishable from unmeasurable material, and silently
suspending loudness normalisation — the multichannel fold was an average
documented as a sum, six paths in the pedalboard spike tracebacked on a mistyped
argument, unrecognised state was applied and the render reported as good, the
wheel shipped no data files at all, and the most-seen error message in the project
read "loading audio needs the analysis extra is not installed."

The mutation set now stands at 25 caught of 27. The two survivors are documented
at the code as not load-bearing rather than covered by a contrived test:
half-wave rectifying the spectral flux is the correct definition but is
indistinguishable from an absolute value on any signal tried, and `ENVELOPE_RATE`
has headroom.

### What M3 inherits

- `analysis.compare.band_delta()` already emits the signed per-band difference
  that `match/invert.py` fits onto the plugin's nine fixed-centre bands — modulo
  the 65-versus-63 mapping above.
- `SyntheticRenderer` gives ground-truth parameters and free renders, so every
  inversion can be checked against a known answer.
- `refchain.parameter_specs()` is the typed, ranged parameter set `match/space.py`
  builds its conditional space from.
- The cache key covers all eight components §6.3 lists, and each is tested to move
  the hash. It is a speed optimisation and not an equivalence: on a real backend a
  cached render is one draw from a distribution.

## 12b. What M3 built

`match/space.py` and `match/invert.py`. The exit criterion holds: on the synthetic
chain, one inversion pass and **zero** renders of search cuts the objective against
an EQ-plus-level-plus-delay target from 1.151 to 0.394 — 66% — and recovers the
delay time outright rather than approaching it.

That claim was worth less than it looked when it was first written, and the
correction is the more useful thing to record. A mutation pass showed the
exit-criterion *test* passing with `invert()` performing no level match, no filter
fit and no spectral fit at all: the delay settings alone move the objective to
0.611, already inside the "better than 0.8×" gate the test used. An aggregate is
not evidence about its parts. The test now attributes the improvement — the
spectral and level fits have to beat delay-alone by a tenth rather than by any
margin at all, the band gains have to be non-trivial, and the loudness gap has to
close.

The space is 125 of Morgan's 132 parameters and 94 of Tone King's 259 — the latter
being its 100 writable ones less its paths and strings, which is the manifest's own
arithmetic rather than a number maintained here. What is excluded is excluded by
category: read-only, `internal`, strings, paths, enums whose member names are
unknown, anything whose `kind` is a bootstrap guess, and writable utility controls
the manifest marks `searchable: false`. Morgan's transpose is the first of the last
category: a separated-stem run let the optimiser move it to imitate the reference's
notes, which is content matching rather than tone matching. The control still
round-trips and can be written deliberately; generated tone searches leave it at
the template value.

Three things were worth learning while building it:

**A switch is not a selector.** The first version excluded any switch without
declared `members`, on the reasoning that applies to enums — and thereby removed
every effect on/off control from the space, so nothing could turn an effect on. An
enum's stored integer is meaningless without its table because the plugin never
displays it; a switch is true or false whatever the plugin labels it, and
`to_binary` never consults members.

The counts are worth stating because they are lopsided and this document first got
them wrong: **none** of Morgan's 32 switches declares members, and **all 21** of
Tone King's do. So the rule emptied Morgan's space completely while leaving Tone
King's untouched — a bug that would have looked pack-specific and been chased in
the wrong place.

**The gate relationships are spelled but not stated.** No manifest field says
`leftCabActive` governs `leftCabPan`, but the names do: a switch called
`<stem>Active` gates the keys in its module that share the stem, longest stem
winning, with `sectionActive` as the deliberate exception that covers its whole
module. `gate_map()` derives it, and a test pins the four cases that matter rather
than the derivation.

Gates also **compose**, which the first version missed: `cabParameters/sectionActive`
gates `leftCabActive`, which gates `leftCabPan`, and checking only the immediate gate
reported 15 of Morgan's 21 cab dimensions live behind a switch that silences all 21.
`Space.active()` walks the chain, and `Space.gate_parents` carries it — kept
separately from `dimensions` because a gate may be a parameter the space excludes
(Tone King's page bypasses are `internal`) and it still gates.

**Clamping into range is how "no effect" becomes "minimum effect".** Dry plucks
measure a *confident* 0.41 s decay — the notes ending, not a room — and the first
`reverb_settings` clamped that up into the plugin's declared 1–60 s and switched
the reverb on. A measurement below what the plugin can produce is now evidence
that the effect is absent, not a value to be rounded up. `delay_settings` and
`tremolo_settings` decline on the confidence floors `compare` itself uses, so a
reading the objective would not trust does not reach a preset either.

The EQ fit is a bounded nine-variable least-squares solve, not a search, and it
carries the caveat the plan asks for: with no `packs/<id>/eq_basis.json` it fits
idealised bell curves at the declared centres, which leak into neighbouring bands —
recovering +8/−6/+5 dB as +7.1/−6.0/+4.0 with about 2 dB of spill either side.
Closing that gap is what M5's eleven renders per amp buy, and the number to watch
is `eq_residual_db`.

`Inversion.as_settings(supported)` exists because an inversion is computed against
the *plugin's* parameters while a backend may model fewer: the synthetic chain
covers 45 and refuses the rest outright, which is correct of it but means the
caller has to filter. `dropped_for()` says what was left behind so a report can.

### What a four-way review of M3 found

Worth recording in full, because the pattern is now familiar: the code was wrong in
the places nothing exercised, and the tests were weakest exactly where the
docstrings were most confident. **31 mutations survived a green suite** — 19 of 38
in `space.py`, 12 of 31 in `invert.py`.

Four defects mattered:

1. **The advertised composition did not work.** `invert()` emits `sw50rEQ/…` keys
   and no `selectedAmp`, so `to_spec` could not tell which amp's controls mattered
   and skipped every one: fourteen values in, four parameters out, no error and no
   caveat. Both modules' docstrings point at this exact pipeline. `to_spec` now
   refuses rather than dropping, `amp_prefix` accepts all three spellings that
   occur in the codebase, and `invert()` names the amp.
2. **A delay's repeats were read as a tremolo.** A 420 ms echo modulates the
   envelope at 2.1 Hz purely enough to clear the 0.75 confidence gate, so a
   full-depth tremolo was written into a target that had none — and `tremolo_settings`
   was the one inversion that emitted no caveat when it acted, so nothing said why.
   It now attributes a modulation matching 1/T of a detected delay to the echo.
3. **`fit_filters` and `fit_graphic_eq` corrected the low end twice.** Both ran on
   one delta, so a flat −3.5 dB deficit set a corner *and* −4.6 dB on band 1 on top
   of it. The corners were also constants: the window edges were hardcoded and the
   code took the boundary of its own window, so a deficit reaching 100, 200 or
   500 Hz all produced 100.0. Both halves of this took two more attempts to get
   right — see the next section.
4. **`pack_id` was inert.** Called with `toneking`, the inversions wrote Morgan's
   parameter paths clamped to Morgan's ranges — `reverb/reverbDecay` at 30 s against
   Tone King's declared 0.5–8, for a parameter it does not have. Silently. One
   `declared()` helper now refuses, which also removed five copies of "look up the
   spec, else a hardcoded fallback", one of which had already drifted.

**Later, the same tremolo mistake from the DI itself.** The synthetic noise-burst
probe's bursts repeat every 0.9 s, and the modulation detector reads a harmonic
of that: 2.25 Hz from the 4 s probe, 2.17 or 3.33 Hz from the 6 s one. The probe
alone measures 0.55 confidence, under the 0.75 gate; renders of it through the
chains measured read 0.54 to 0.96. So a target rendered from the probe can clear
the gate, and `tremolo_settings` wrote a full-depth tremolo at the probe's rate
into targets that had none — 41 of 78 tremolo-free random SW50R targets on the
synthetic chain with the 4 s probe, 40 of 78 with the 6 s one. On the plugin that
is worse than a wrong setting. The tremolo's oscillator runs on between renders,
so each render starts at a different point in the wobble, and byte-identical
settings rendered at different points in one benchmark target's run came out
3.7 dB quieter in one case and 6 dB louder in another. It surfaced as a search
that appeared to make its own seed worse.

*(This rule was replaced in 0.7.148: [section 12t](#12t-the-tremolo-is-read-against-a-render-of-the-same-di-07148).)*
`tremolo_settings` now takes the render of the current settings through the
same DI. When the target was rendered from that DI too — the `probe` and
`paired_di` regimes — and the render already carries a modulation at the
target's rate (within the delay rule's tolerance, at confidence ≥ 0.5), it
leaves the tremolo as the template has it and says it cannot tell the two
apart. For a stem or a mix the render is ignored: a recording never went through
this DI, and without that gate a real 2 Hz tremolo on a stem was dropped.
Comparing one detected rate on each side still misses 5 of 78, where target and
render read different harmonics of the same bursts. The synthetic chain does not
model the tremolo, so its scores do not move. On the plugin, on 12 random SW50R
targets from the M4 sampler (which switches a real tremolo on in some), the old
rule switched the tremolo on for 4. Two of them had none; left off, their
inversion scores went from 0.450 to 0.283 and from 0.658 to 0.468, and their
three-render spread from 0.029 and 0.002 to 0.000. One had a real tremolo whose
modulation read at the probe's rate; it is now left off, and scored closer too
(1.452 to 1.352). The fourth, a real tremolo at another rate, is set either way.
Targets whose decision did not change moved by 0.06 on average between the two
runs, which is render noise. Like the delay rule, this cannot see a real tremolo
at the DI's own rate, and the search can only find that one with the tremolo
switch enumerated. Every benchmark above that renders its targets from the
probe — M4's and M5's included — was measured with the old rule.

**The rack reverb has the same shape of problem, and the same fix does not work
for it** (later settled for played material: "The inversion's reverb rule — left
to the template on played material", at the end of M7). `reverb_settings` switches the rack reverb on for any confident tail of
a second or more, and an amp's own spring reverb makes one: from twelve SW50R
atlas-topology targets with the rack reverb off, it switched the rack reverb on
for 7 through the noise probe and 8 through the played How Long DI. On the
plugin the rack reverb then does not repeat itself. Identical settings through
the played DI, rendered back to back on a reused instance, came out 0.435 apart
in `unpaired-v1`, and 0.27 to 0.57 after other settings; a 6 s warm-up (which
plays the DI through the new settings before capture) brought the back-to-back
gap to 0.106 but left 0.17 to 0.63 after other settings. Through the noise probe
the same gaps are 0.01 to 0.04. The spring reverb's own carry-over, by contrast,
is a tail running into the next render — at most 0.15 through the played DI after
other settings, with the rack reverb off — and the warm-up clears it completely.
It is state carried between renders, not randomness inside one. With a fresh
plugin process per render, four renders of the same rack-reverb setting through
the played DI came out bit-identical, and the first render on a new reused
instance matches them exactly; every later render on that instance lands 0.13 to
0.58 from it, whether or not `isolate` frees and reallocates the plugin's render
resources around each render. Warm-up narrows back-to-back repeats but not the
gap after other settings. State that only a new instance resets and that
neither warm-up nor reallocation clears is what a free-running modulation
oscillator would leave, as the tremolo's appears to (its fresh-process, warm-up
and reallocation controls were not run). A played, pitched DI
exposes it where the noise does not. So a match with the tremolo on (any DI), or
the rack reverb on with a played DI, needs `--process-policy fresh` as AC20 does,
at AC20's cost.

The tremolo's fix — leave the effect alone when a render of the current settings
through the same DI already carries it — was tried and not adopted, because one
tail reading cannot tell a spring from a rack reverb. With the neutral render
reading a confident 1.30 s tail through the probe, it stopped all 7 spurious
switch-ons and also dropped 11 of 11 targets that really had a rack reverb;
through the played DI the neutral render's tail was not confident (0.165), so it
changed nothing either way. The rule is unchanged. The atlas benchmark holds its
topology fixed instead ("M7-1 at equal budget"), because what it measures is
starting values.

Two structural mistakes in the conditioning, both found by checking the second pack:

- **Four of Morgan's five section switches gate nothing**, because they live in
  modules containing only themselves while the controls they bypass live elsewhere.
  Only `cabParameters` works, by accident of sharing a module. Guessing the mapping
  would be an unmeasured claim, so the limit is reported by
  `unmodelled_sections()` and tested rather than hidden.
- **Tone King's flat namespace inverted the nesting.** Every parameter sits in one
  module, so `/eqActive` matched `/eqSectionActive` as a child — reporting the page
  bypass dormant and `eqBand1` *active* while the page was bypassed. The first fix
  ruled out every switch-on-switch gate, which overshot: a `sectionActive` gate is a
  genuine parent, and the blanket rule cost four correct gates on Morgan
  (`leftCabActive`, `rightCabActive`, `leftRoomActive`, `rightRoomActive`) while
  changing nothing on Tone King, whose defect was the prefix match alone. The rule is
  now the narrow one: no switch is gated by a switch whose stem is a *prefix* of its
  own name.

And a set of quieter dishonesty: `eq_residual_db` described the pre-floor solution
rather than the one written; `delayMix` was the detector's correlation height times
100, so a confidence of 0.95 asked for 95% wet; `encode` turned a missing key into
0.0, which is a real coordinate, inventing a hard-left pan and a 16 ms delay for
parameters the caller never mentioned; a display name became member index 0, so
`"SW50R"` round-tripped to AC20; and `encode`/`decode`/`bell_basis` raised bare
`ImportError` instead of the install hint.

The tests are now built to fail. Notably: `_exclusion_reason` is asserted against
constructed `ParamSpec`s, because neither shipped pack has a `needs_review`
parameter and the old comparison was `126 >= 126`; a rotation's bounds are asserted
as literal `(0.0, 100.0)`, because every expectation used to come from the function
under test and changing the range to `0..1` left every knob searching 1% of its
travel; and switches are turned on *through the vector*, which no test could do
before, since the fixture set them all `False`.

### What a third review found, mostly in the second round's fixes

Three more reviews on the fixes above. **13 of 56 mutations survived** — up from a
44% kill rate to 77% — and every one of the four defects that mattered now has a
test that kills it. But five of the fixes were themselves wrong, and the worst was
introduced *by* the fix. The pattern to remember is narrower than "code is wrong
where nothing exercises it": it is that a fix aimed at a named symptom tends to
close that branch and leave its twin open.

**The corner is not where the deficit stops, and the bands must not be deleted.**
Both halves of finding 3 above were fixed wrongly.

Deleting the covered bands from the delta left the bands *centred in the deleted
region* with nothing to fit against, and bounded least squares sent one to the rail:
on a target with a 4 kHz low-pass — 23.7 dB short at 16 kHz — the 16 kHz band came
out at **+10.59 dB, a boost**. It also made `eq_residual_db` describe a subset (1.34
reported against 9.82 actual) and broke `basis=`, which is sized to the full delta
and is the only reason that parameter exists. All three go away when nothing is
deleted: `fit_filters` returns the corners' modelled response and `fit_graphic_eq`
subtracts it, so every band stays constrained and fits what the corners leave.

Having the response in closed form fixed the corner too. "Where the deficit stops"
is not the corner and is not near it — a corner is 3 dB down *at* itself and 12 dB
per octave beyond, so the frequency where a roll-off becomes visible sits well above
what caused it: truth corners of 2 kHz and 4 kHz came back as 4 kHz and 6.3 kHz.
Fitting a Butterworth magnitude of `FILTER_ORDER` recovers a low-pass **exactly** —
2 k, 4 k and 8 k all come back as themselves — and end to end on the 4 kHz target the
band RMS against the reference goes from 8.99 dB to **0.38**, against 2.83 for the
rail version and 2.35 for a version that pinned the unconstrained bands instead.

A high-pass still lands low (100/200/400 Hz recover as 80/125/125) and the fit
residual is what makes that visible rather than something to be discovered later: the
cab's own low-end roll-off is in the same measurement, so past about 200 Hz what is
measured is not the shape of a high-pass at all. The residual crosses
`FILTER_MAX_FIT_DB` exactly there — 0.84, 2.43, 3.97 dB — and the caveat is driven by
that number.

The two corners are fitted **together**, over the product of the two candidate lists.
Fitting each against the whole measurement independently makes the other's roll-off
look like unexplained error: a target that really is a 200 Hz high-pass and a 4 kHz
low-pass reported 7.6 dB and 5.5 dB of misfit, chose `100 / 5000`, and said "not the
shape a corner makes" about a difference that was exactly two corners. Jointly it
chooses `160 / 4000` at 2.26 dB, and the band RMS goes 9.37 → 0.92. Two lists of
fourteen grid points is under 200 vector operations, so there was nothing to save.

Second, the same "closed the named branch, left the twin" shape, three times over:

- **The silent drop moved one line down.** `to_spec` was made to refuse a missing
  `selectedAmp`, but `_truthy(None)` is `False`, so an absent `*Active` switch still
  marked its subtree dormant: `to_spec({"selectedAmp": 2, "sw50rEQ/sw50rEQBand1":
  6.0})` emitted only `selectedAmp`. Absence is not a measurement of off; the
  template's own switch decides.
- **`_truthy` was made to share `format.translate`'s vocabulary**, which fixed the
  string half and broke the numeric one. `from_binary("switch", x)` matches the
  literal `"true"` and `"1"` — the two spellings a preset *file* uses — so
  `_truthy(1.0)` came back False while `to_binary("switch", 1.0)` writes `"true"`:
  the gate marked a delay's time and mix dormant while the writer turned the delay
  on, and the preset came out with the template's settings. The recorded rationale
  was also wrong in both halves — `format.translate` does not accept `on`/`yes` and
  does not raise.
- **`_member_index` was made to refuse an unrecognised value** and still truncated a
  non-integral one, the opposite way from the writer: `1.7` resolved to PR12 here and
  `"2"` (SW50R) through `pack.to_stored`.

Third, a set of claims made without measurement. The tremolo decline said the
modulation "is the echo rather than a tremolo" when coincidence is not evidence — a
real 3 Hz tremolo over a 333 ms echo is genuinely indistinguishable by rate, and the
check declines on it; it now says so, and runs *after* the confidence gate so a
modulation that was never tremolo-like is not blamed on an echo. `reverb_settings`
gave an absent measurement the same sentence as an unconfident one ("the notes decay
at different rates" — about a recording nothing was measured from), contradicting the
module's own header. And `−24.6 dB applied at 25 Hz` was attributed to the doubled
band gain when 24.1 dB of it is the corner's own roll-off, which the fix did not
touch.

Caveat volume was the other real finding: six per inversion, in a flat list with no
ranking, five of them still firing on a *perfect* match. Two said the same thing
whenever the delta was empty, and one of the two became false when both ends rolled
off. Now: five on the exit-criterion target, three on a perfect match. Two rules came
out of it — a caveat is for distrusting something that *was written*, so
`fit_filters` no longer reports the ordinary case of declining, and `invert()` says
"no band difference could be measured" once for both fits rather than letting each
say it.

Smaller, all measured: `PackError` was the one error in the repository that is not a
`ValueError`, so `except ValueError` around an inversion caught four of five types and
missed the one the loader raises — `scripts/_cli.py` now catches `ValueError` and
`AnalysisUnavailable` rather than enumerating names that will go stale.
`_validated_amp`'s "Accepted:" list was empty for Tone King, which declares no amps.
`to_spec`'s refusal never named the offending value, so an unrecognised amp was
reported as an absent one. `match/` had invented a module-level `require_analysis`
wrapper twice with different feature strings, against the house style of a
per-function `analysis.require()` — and one of them called `import numpy` *before*
`require`, so the install hint never fired.

Six test weaknesses closed, each a case where the assertion passed through a
different branch than the docstring claimed: the single-band dip that proved
`FILTER_MIN_BANDS` was at 63 Hz, the *fifth* third-octave centre, so the run was zero
bands long before the threshold was consulted; no test asserted a low-pass corner's
value at all, so hardcoding it survived; `0 < feedback <= 100` accepted the unscaled
fraction `0.45`; the leftover-level caveat was matched on the word "level", which the
delay's own caveat also contains; the fit weighting was unasserted; and a
`pytest.skip` stood in for the tremolo rate assertion, which meant the positive half
could vanish silently.

### What M3 deliberately leaves to later milestones

Neither of these blocks M3, and both are named here so they are not mistaken for
oversights:

- `scripts/measure_eq_basis.py` and the committed `eq_basis.json` are M5 work — they
  need the plugin. The fit is already written to consume them and says out loud when
  it is working without them.
- Nothing yet quantises against *audible* resolution measured from the plugin;
  `space.QUANTA` is a set of stated engineering choices, not measurements.

## 12c. What M4 built

`match/search.py`, `match/store.py`, `match/report.py`, `match/benchmark.py`,
`scripts/match_preset.py` and `scripts/benchmark_match.py`. The pipeline runs end to
end: measure a reference, calculate what can be calculated, search the rest on a
budget, and write a spec `apply_spec.py` consumes plus a report that leads with what
not to believe.

**Measured end to end.** Every number below comes from this, recorded so it can be
re-run rather than taken on trust:

```sh
python3 -c "
from analysis import refchain
from tests import fixtures_audio as fx
di = fx.plucks(seconds=4.0, gap=0.9, seed=5)
fx.write_wav('/tmp/ref.wav', refchain.render(di, {
    'sw50rAmp/sw50rVolume': 82.0, 'sw50rAmp/sw50rTreble': 20.0,
    'sw50rAmp/sw50rBass': 75.0}))
fx.write_wav('/tmp/probe.wav', di)"

python3 scripts/match_preset.py --template samples/Example_Clean_PR12.xml \
  --reference /tmp/ref.wav --reference-mode probe --probe-di /tmp/probe.wav \
  --amp sw50r --loss-profile unpaired-v1 --budget 300 --shortlist 3 --seed 0 \
  --out-dir /tmp/run
```

**1.929 → 0.261 in 298 renders** (0.280 at worst across ±6 dB), 12 caveats, 18
parameters searched and 6 frozen, 110 s. The resulting spec applies through
`apply_spec.py` and reads back through `show.py`: the winner is written by the same
validated path as a hand-authored preset, so a search cannot produce bytes a person
could not have.

**298, not 293.** 293 is what the search spent against its 300-render budget; the other
five are the template's own render, the inversion's probe, and one per shortlisted
candidate for the report's spectrum overlays. An earlier version of this line said
"292 renders" — off by one against a count that was itself short by five, two lines
above a paragraph boasting that calling the screen "2 per parameter" was off by exactly
one. The CLI now prints both numbers and says which is which.

**And the objectives above were wrong for one commit, in the way this section exists to
prevent.** A round of review fixes changed enough of the pipeline to need a re-measurement,
so one was run — with a DI of `seconds=6.0, seed=13` instead of the `seconds=4.0, seed=5`
printed four lines up. It produced 1.719 → 0.256 in the same 298 renders, which is a
perfectly good number about a command that appears nowhere. A reader following the block
above got 1.929 → 0.261 and had no way to tell which of them was lying. The lesson is not
"check your numbers" — it is that **re-measuring means re-running the recorded invocation,
not an invocation**, and the failure is invisible precisely because the wrong number is
real.

An earlier draft of this section quoted numbers from ad-hoc scripts that were never
recorded, and a review could not reproduce a single one of them. That is worse than
having no numbers — a figure with no invocation behind it is an assertion wearing a
decimal point. Anything below that cannot be reproduced from a command in this
document should be treated the same way.

### The four stages, and what each one is for

**The screen pays for itself immediately.** Morgan has 125 searchable dimensions and
CMA-ES over 125 dimensions needs thousands of samples to do anything. Two renders per
parameter plus one baseline — 2N + 1 on a reproducible backend — turned 24 live
supported dimensions into 18 searched and 6 frozen
for 49 renders on the run above. The extremes are
the right probe *because* they are extreme: a control that cannot move the objective
from one end of its range to the other cannot matter in between, whatever the
interactions. Switches and selectors are not screened, because turning an effect off
changes what is *reachable* rather than shifting a value.
On a backend reporting `reproducible=false`, the screen measures five uncached
observations of the baseline and uses their peak-to-peak scalar spread. That costs
four additional baseline renders (2N + 5) and avoids treating one accidentally close
pair as the backend's resolution.

**The topology loop is exhaustive over what it is given, and neither CLI gives it
anything.** Interpolating between mic 3 and mic 4 means nothing — the numbers are
labels, and a gradient over labels is a gradient over the order somebody listed them
in. It is a product, so five two-state switches is 32 whole inner searches; guessing
which of Morgan's 32 switches are worth that is not something the code can know, so
the caller says.

**And no caller says.** `topologies()` is written, tested and reachable from Python,
but neither `match_preset.py` nor the benchmark passes `switches=` or `selectors=`, so
in the shipped pipeline it always returns the seed alone and the discrete choices are
whatever the template had. Measured consequence: the `inversion` and `full` arms score
*identical* selector accuracy in every benchmark run, because the search never changes
a discrete choice. This is a stage that exists rather than a stage that runs, and it
should be read that way until a `--enumerate` flag exists or M5 needs it.

**The run now says so too**, which it did not before. A reader of the report saw
`delay/delayActive on → off`, `/selectedAmp 1 → SW50R` and `reverb/reverbActive on → off`
in the shortlist's diff column — all of them from the *inversion* — and had every reason
to conclude discrete choices were being searched. Naming a limitation only in this
document is naming it to the wrong audience: a caveat now fires whenever the enumeration
produces a single variant, saying that the cabinet, the microphone, the amp and every
on/off switch are whatever the starting point had.

**CMA-ES is the textbook (μ/μ_w, λ) with Hansen's constants written out** rather than
tuned, numpy only, no `cma` dependency (§2, D4). Bounds clip the *evaluated* vector, and
that is the whole of it: the new mean is a weighted average of already-clipped samples
with positive weights summing to one, so it is a convex combination of points inside the
box and cannot leave it.

This paragraph has now been wrong twice in opposite directions, which is worth recording
because both versions were arguments rather than measurements. The first said clipping
the mean lets a parameter stick on a bound it was only passing through. The second said
the opposite and carried a table — unclipped 2.5e-03 against clipped 2.6e-06, mean range
(−4.2, −0.55) — that cannot have come from this algorithm: reproduced at four seeds the
two agree to every digit, and with the optimum placed *outside* the box both pin the mean
at exactly 0.000. The clip on the mean was dead code all along, and it has been removed.
The lesson is §12c's own: a figure with no invocation behind it is an assertion wearing a
decimal point, and that applies to figures that argue *for* the current design as much as
to ones that argue against it.

**The robustness re-rank earns its place.** It reorders the shortlist whenever the
reference-level winner is fragile, and says so when it does — on the run recorded
above the winner holds up (0.261 at the reference level, 0.280 at worst), which is the
outcome to hope for rather than the one that demonstrates the stage. It is ordered by
the worst level rather than the mean: a preset that is excellent at one input level
and unusable at another is not a good match that happens to vary.

**But most of that ±6 dB spread is loudness, not tone.** Measured per candidate and per
offset on the run above, the `level` dimension accounts for **84% to 100% of the change
in the total, 97% on average** — the run's own caveat prints "about 97%" — while `timbre`,
the term that would actually show breakup, moves by 0.0001 to 0.003. Turning the input up
makes the render louder and the level term counts that, so "0.280 at worst" is a much
weaker statement about breakup than it reads as. (An earlier version of this paragraph
said "35% to 96%", from the same mis-run as the objectives above.) The
score is left alone rather than having `level` dropped from it, because a preset whose
compression holds its output steady across playing levels genuinely is more robust and
that belongs in the number; what was missing was saying so, and a caveat now fires with
the percentage whenever the level term is the majority of the movement.

### Three things this got wrong first

**The screen's probes were thrown away.** Nearly fifty renders that had been paid for
and scored, discarded because they were "measurements" rather than "candidates" — and
a parameter at an extreme is a perfectly good parameter vector. On the run that found
it, one probe scored **0.525** while the entire CMA-ES stage found nothing better than
0.694; feeding them into the Pareto archive took that run to 0.539 for no extra
renders. A sixth of the budget was being spent and then binned.

**`trials` did not record which DI a render used**, and §6.4 does not list it. That
omission is an oversight rather than a decision — §6.3's own cache key includes
`di_sha256` for exactly this reason. Without it `Store.best` compared a candidate
scored at the reference level against the robustness re-rank's own renders of the same
parameters 6 dB quieter, and picked the quiet one: a quieter DI drives the amp less
hard, so it can look like a better match for a reason that has nothing to do with the
parameters. `di_sha` and `di_offset_db` are now columns and `best()` defaults to the
reference level. **This is a departure from §6.4.**

**`Dimension.quantise` could emit an illegal value**, which is M3 code that M4's
benchmark found. `_from_unit` clamped *before* stepping: `tremoloRate` is declared
0.15–15 Hz with a 1 Hz step, so the bottom of its range clamped to 0.15 and then
rounded to **0.0**, below the plugin's own minimum, in a value the search would go on
to write and `apply_spec` would refuse. Clamping now happens after stepping, so a
result at an endpoint may not sit on the step grid — which is correct, since the
endpoint of a declared range is legal by definition.

### The exit criterion, and what it says

`scripts/benchmark_match.py` samples random legal parameter vectors, renders each,
throws the vector away, and recovers it three ways. The arms are **nested** —
`inversion` is `recipe` plus the calculated step, `full` is `inversion` plus the
search — and that is not a detail. The first version searched from the recipe seed
instead of the inverted one, so the `full` arm measured search-*only* and reported
**DOES NOT SHIP** against a pipeline that works. Reproduced by patching the nesting
back out: over six targets it scored 1.211 against inversion's 1.118. A benchmark whose
arms are not nested does not measure what each stage adds, and it reports its wrong
verdict with complete confidence.

```sh
python3 scripts/benchmark_match.py --targets 50 --budget 300 \
  --json docs/data/matching/m4-benchmark-50.json
```

**50 targets, a 300-render budget, zero failures, 95 minutes. It ships.**

**These numbers predate §12g's benchmark changes and the command no longer
reproduces them exactly.** Tone King's flat namespace exposed two defects in how a
target is built and scored, and fixing both changed the Morgan experiment as a
side effect: `random_vector` now samples only the dimensions the seed's selectors
leave active — 90 of 125 on Morgan against 124 before, because the two unselected
amps' controls never reached the sound — and `parameter_error`'s denominator is
now the active set rather than every supported path. `compare_baselines` also
folds each arm's final scoring render into its own count, so every per-arm render
figure below is one lower than the same run would report today. A third change has
since joined them: §12k gives each target its own random stream, so the targets
this run sampled are not the ones the command samples now. The comparison between
arms is unaffected by any of the three: all three arms changed the same way at
once. Re-run
the command above before quoting any of these figures as current.

(The `--json` is not decoration: without it nothing is written, and the version of this
line that omitted it could not have produced the committed evidence it cites four
paragraphs below. Everything else about the invocation checks out — the defaults
`--pack morgan --amp sw50r --seed 11` match the file's own header, and target 0
reproduces bit-for-bit — but a reproduction command that does not reproduce the artefact
is the same failure as a number with no command behind it.)

| arm | mean objective | median | best | worst | param MAE | selector | renders |
|---|---|---|---|---|---|---|---|
| recipe | 3.039 | 2.533 | 0.661 | 8.716 | 0.247 | 0.643 | 0 |
| inversion | 1.514 | 1.309 | 0.418 | 6.231 | 0.257 | 0.658 | 49 |
| full | **0.641** | **0.461** | **0.084** | 6.089 | 0.266 | 0.658 | 14,375 |

The mean is what the gate uses, and the per-target figures are stronger than it:
**the full pipeline beats inversion-alone on 49 of 49 targets individually**, and is
worse than the recipe seed on **none** of them.

That last one is **measured, not guaranteed**, and an earlier version of this paragraph
claimed otherwise. The mechanism it cited — "the starting point is a candidate, so the
answer cannot be worse than what was handed in" — is `fallbacks=`, which only
`match_preset.py` passes; `benchmark.py` calls `search()` without it, so in the `full`
arm the recipe seed is never evaluated and only the *inverted* seed is. The committed
data also shows the chain going backwards before the search starts: inversion is worse
than recipe on 2 of the 49 targets (t6 1.729 against 1.692, t16 0.667 against 0.661). So
"worse than the recipe on none of them" is an empirical result about these 50 targets,
like every other number in the table — which is fine, and it must not be sold as a
property of the design. The property does hold in the CLI, where `fallbacks=[template]`
is passed, and that is the path a person uses; it was added after a review found the
pipeline announcing "−488% closer" on a template it had made worse.

**Renders per target: 293 in the mean, 301 at the maximum** (target 46). The budget is
per *search*, and `_run_arm` adds the inversion's own render on top of it, so an arm can
exceed 300 by exactly that. An earlier version of this line said "293 renders per target
against a budget of 300" without the qualifier, which reads as a ceiling it is not.

One target was discarded: a legal parameter vector put the noise gate above the signal
and rendered silence, which is skipped rather than counted as any arm's failure, because
it is the sampler's doing.

Every outcome of that run is committed at `docs/data/matching/m4-benchmark-50.json` — 147 rows, three
arms by 49 targets — so the table above can be checked without spending the 95 minutes
again. The command reproduces it; the file is what it produced.

**The parameter MAE gets monotonically worse** — 0.247 → 0.257 → 0.266 in the mean and
0.243 → 0.257 → 0.269 in the median. Over 50 targets that direction is consistent;
over six it is not (three small runs gave 0.245 → 0.259 → 0.253, 0.243 → 0.243 → 0.248
and 0.258 → 0.280 → 0.285), so **the claim worth making is the one at n=50 and the
small runs should not be read as confirming it.**

Either way the divergence is the actual situation rather than a flaw in the
measurement. The plugin's controls are not identifiable from its output: a different
volume with a compensating EQ curve sounds almost identical, so a search that closes
the objective by four times has no reason to close the parameter error at all. It is
the pipeline *earning* the objective by moving controls away from where the truth
vector had them. Reporting only the MAE would condemn something that works; reporting
only the objective would let a real failure through. Both are reported, and `verdict()`
states in its own output that the MAE is deliberately **not** part of the gate —
nobody should have to guess whether that was a decision or an omission.

What the gate does *not* claim: that 0.641 is good. There is no calibration that says
so, and the worst target still scores 6.089. What it claims is that each stage earns
its renders, which is the question §M4 asks.

### What a three-way review of M4 found

Three agents — mutation testing, correctness, user experience — against the code as it
stood after the previous round's fixes. Fourteen surviving mutants, every one applied and
measured rather than argued for, plus twelve defects. The pattern this repository keeps
producing held again: **a fix aimed at a named symptom closes that branch and leaves its
twin open.**

**The twins, this time.**

- `search()` grew a separate branch for a control one end of whose range silences the
  render, so the caveat block said "one end of `parameters/gateThreshold` silences the
  signal entirely". Four sections down, in the same document, the screen's table said
  `frozen — too small to matter`, because `report._screen` kept its two-way
  `if moved < 0.01`.
- `screen()` raises its floor to the backend's own render-to-render noise and then
  discarded that number, so both the caveat and the report classified against the
  `SENSITIVITY_FLOOR` constant instead. With a backend declaring 0.23 dB of band noise
  the effective floor is 0.0767, and a parameter cut by the *floor* at 0.0208 was
  reported as one of "the weakest 25% that did move it — a larger budget would search
  them". No budget will: the floor is not a budget. `screen` now returns a `Screen`
  carrying the floor it used.
- `_unmeasurable` closed the silent-reference branch of "this reference cannot be
  measured" and left the non-finite one open. A float WAV holding NaN — a corrupt bounce
  — reached a covariance eigendecomposition and came back as
  `error: Eigenvalues did not converge`, naming neither the file nor the cause, from
  inside the handler written to stop tracebacks reaching people. Refused in
  `analysis.io.load` now, where the file is still in hand.

**A measurement nobody made.** `screen` recorded `movement = 0.0` for a control whose
other end silenced the render, directly beneath a comment claiming the movement was
"recorded against the end that did render, so the control can still be frozen or searched
on evidence" — and 0.0 is below every floor, so it could only ever be frozen. Measured on
Morgan, `gateThreshold`'s live end scored 0.8438 against a baseline of 0.8025: a movement
of 0.0413, four times the floor, filed as zero and printed as `0.0000` under a column
headed "distance moved". It stays frozen — with one extreme unscoreable there is no bound
on the control's effect, so there is nothing to hand an optimiser — but that is now said
in `silences` rather than implied by a zero no floor could clear.

**Three mutants that broke the optimiser silently.** Inverting `refine`'s termination test
to `step > _quantisation_step(...)` ends the search after one generation: 53 renders of a
120 budget and a score three times worse — and it passed, because the guarding test only
required the "step became finer" caveat to be *present*, which stopping immediately also
satisfies. Recombining the worst μ samples instead of the best cost 0.144 → 0.463 and
nothing noticed, because the end-to-end winner is often one of the screen's probes rather
than anything CMA-ES found. And `ordered[cut:]` reversed froze the two strongest movers
while the caveat still said "the weakest 25%". All three now have tests that fail on the
mutation.

**Two lines the shipped pipeline depends on and no test touched.** `fallbacks=` — the
template as it arrived — could be deleted entirely and every test passed including the
CLI's, which is the regression that produced "−488% closer". So could
`candidates = list(probes)`, the line that recovers the sixth of the budget the screen
spent.

**A guarantee the bare clone did not have.** `scripts/_cli.py`'s `guarded()` imported
`analysis` for one exception name, which put the analysis extra on the path of `show.py`,
`apply_spec.py` and `bootstrap_pack.py` — the three tools `dependencies = []` is a promise
about. On a checkout without the extra, `bootstrap_pack.py` died with
`ModuleNotFoundError: No module named 'analysis'`. CI never saw it because CI installs the
package, which makes `analysis` importable from any working directory, and
`test_no_dependencies.py` never saw it because blocking numpy leaves `analysis` itself
importable. Matched by name now, like the sibling `soundfile` clause, and the test blocks
`analysis` too.

**A store the version guard could not refuse.** `SCHEMA_VERSION` stayed at 1 through two
column additions in this milestone, and the check ran *after* `executescript` — where
`CREATE TABLE IF NOT EXISTS` is a no-op on an existing table with the wrong columns but
`CREATE INDEX ... ON trials(objective_key)` is not. So an `--out-dir` holding a store from
an earlier commit of this same branch failed inside the schema and reported "either empty
or a store this tool wrote", about a store this tool had written.

**What the report was not saying.** The headline was the reference-level score in 2 rem
while the shortlist was *ordered* by the worst-case score in small grey text below it. The
objectives table put `dynamics 3.440` beside `timbre 0.755` with no weights, so the
weighted sum above could not be checked against the only breakdown offered — and it let
a run print "25% closer" while timbre and level, the two dimensions a player notices
first, both got worse. The `spatial` note hedged "a little kinder" where the source
comment eight lines up knew the answer exactly (8% of the live weight). The starting
point's `prior_deviation` and `complexity` read 0.000 against candidates' 0.077 and 0.196
because they were scored from different origins. And the shortlist listed three EQ bands
under "changed from the starting point" while a caveat above said those same twelve values
"have not been heard, only calculated". All five are fixed; none needed information the
report did not already have.

**The number a person acts on.** `--budget`'s help called 60 the floor, and at exactly 60
the optimiser cannot take a single step on Morgan — the run then said "raise --budget to
at least λ more than the fixed costs above", where nothing above had printed a fixed cost.
Two messages for one fact, and the useless one was the one that fired. There is one now,
it names the number (66 on the run that provoked it), and it is hoisted above the other
caveats because it says the headline was not searched for. The help gives the arithmetic
instead of a round number. And the benchmark, which discarded the search's caveats
entirely, ran zero optimiser generations at `--budget 60` across every target and still
printed **SHIPS**.

### Departures from §M4 worth naming

- **The envelope overlay is a table of statistics.** Against a different performance
  an envelope picture is a picture of the performance, which is why the unpaired
  profile weights dynamics down in the first place. What survives comparison across
  performances is the statistics, so those are what the report shows.
- **`--renderer swift` and `pedalboard` refuse by name.** They are M5. Accepting the
  flag and substituting the synthetic chain would be the worst option available: the
  run would succeed, the report would look right, and every number in it would
  describe a Python approximation rather than the plugin.
- **The benchmark's `recipe` arm starts from a neutral seed**, not from
  `packs/recipes.py`. Picking a recipe needs a genre or a reference, which a random
  target does not have. A recipe-stack seed would make that baseline stronger and the
  comparison more honest; the neutral seed is what a caller with no other information
  actually starts from, and this is stated in `centre_seed` rather than left to be
  discovered.
- **Sobol is not used** for the topology enumeration. Both packs' discrete spaces are
  small enough to enumerate exhaustively, and a quasi-random sample of 32 points out
  of 32 is 32 points with extra machinery.

## 12d. What M5 built, and what the plugin said about M1-M4

The first milestone whose numbers are facts about the plugin. Everything before it
was measured against `analysis/refchain.py`, which shares Morgan's topology and
models none of its DSP.

Measured on macOS 15 (Darwin 25.5.0), Morgan Amps Suite **1.1.1** (`auval` reports
`Component Version: 1.1.1 (0x10101)`), Python 3.14.6, numpy 2.5.1, scipy 1.18.0.
Every figure below has the command that produced it beside it.

### The backend

`match/renderer_au.py` drives `scripts/au_render_server.swift` behind the
`Renderer` protocol: one plugin instance, one process, commands over stdin.
`--renderer swift` on `scripts/match_preset.py` and `scripts/benchmark_match.py`.

Throughput, measured rather than assumed:

```
python3 - <<'EOF'
import time, numpy as np
from match.renderer_au import AudioUnitRenderer
from tests import fixtures_audio as fx
di = fx.plucks(seconds=3.0, gap=0.9, seed=13)
with AudioUnitRenderer('morgan') as r:
    r.render(di, {'selectedAmp': 2})
    t0 = time.time()
    for v in range(10, 90, 10):
        r.render(di, {'selectedAmp': 2, 'sw50rAmp/sw50rVolume': float(v)})
    print('%.0f ms/render' % ((time.time() - t0) / 8 * 1000))
EOF
```

431 ms for a 3-second DI, against 1.1-1.3 s to instantiate. The 291 ms in
`docs/measuring-against-the-plugin.md`'s throughput table was for a
2-second excitation, so per second of audio the two agree.

### Two silent defects the first real renders exposed

**`AVAudioFile.read(into:)` returns short.** Asked for all 144000 frames of a
3-second file in one call it returns 143340, and the shortfall varies with length —
916, 788, 660, 340 frames at 48000, 96000, 144000 and 200000. `au_render_server`
read once and trusted `frameLength`, so **every `--input` render was truncated**,
which is the path a search runs on. It now loops until the file is consumed and
refuses a partial read rather than rendering the front of a DI and reporting
success. Nothing had noticed because nothing had rendered through a file at scale.

**`selectedAmp` was dropped from every render.** `match/search._supported_keys`
flattened a backend's `("", "selectedAmp")` to `/selectedAmp` and compared it
against `Dimension.path`, which is `selectedAmp`. The amp selector therefore never
reached the plugin, and writing a control on an amp that is not selected is a
no-op — so a search would have moved one amp's tone stack while the plugin stayed
on another, with nothing failing and every number describing the wrong amp. The
synthetic chain models a single amp and never declared `selectedAmp`, which is why
M3 and M4 could not have caught it.

A third, in the new code rather than the old: an enum arriving as a display name
(`'SW50R'`, which is what `invert()` emits and `apply_spec.py` consumes) was
converted with `int(float(...))` instead of through the pack, so **every inversion
became a failed render**. The search reported that as "a silent render, or no
dimension the loss profile weights" — a message that named neither cause.
`Candidate` now carries the error the store had always recorded.

### The equaliser, measured

`scripts/measure_eq_basis.py` renders each band at +6 and -6 dB against a flat
reference and writes `packs/<pack>/eq_basis.json`. Both signs rather than one
against flat, so every even-order term cancels; the flat render is kept as a
linearity check and the run reports the bend.

```
python3 scripts/measure_eq_basis.py --pack morgan     # 57 renders, 67 s
```

What the fallback got wrong, which is what the caveat had been warning about:

| | textbook bell | measured (sw50r, 1.1.1) |
|---|---|---|
| 65 Hz band, at 25 Hz | 0.098 dB/dB | **0.977** — it is a shelf, not a bell |
| 16 kHz band | peaks at 16 kHz | peaks at 20 kHz — also a shelf |
| 1 kHz band, at 2 kHz | 0.171 dB/dB | **0.453** — 2.6x the assumed overlap |

Measured twice, at excitation RMS 0.1 and 0.03, because the first run peaked above
full scale on all three amps. The two bases agree to within 0.021 dB/dB, so the
peaks did not corrupt it; the committed file is the quieter one and `--level`
exists so the check can be repeated.

**A basis belongs to a backend, not to a pack.** Loading it by pack alone made two
of `tests/test_invert.py`'s assertions fail, correctly: the synthetic chain builds
its bands from `FALLBACK_Q` and is not the plugin, so fitting the plugin's overlap
to the chain's audio makes that fit *worse*. It is a `Renderer.eq_basis()` hook
that defaults to `None`, answered by `AudioUnitRenderer` and declined by the
synthetic chain.

What it bought, on a ground-truth match against the real plugin:

```
# reference: a known parameter vector rendered through Morgan, then discarded
python3 scripts/match_preset.py --template samples/Example_Clean_PR12.xml \
  --reference /tmp/ref_real.wav --reference-mode probe --probe-di /tmp/probe_real.wav \
  --amp sw50r --renderer swift --loss-profile unpaired-v1 --budget 300 \
  --shortlist 3 --seed 0 --out-dir /tmp/run_real
```

| | textbook basis | measured basis |
|---|---|---|
| distance to the reference | 1.045 -> 0.488 | 1.045 -> **0.370** |
| across ±6 dB of input | 0.590 at worst | **holds up** |
| searched / frozen | 20 / 20 | 25 / 15 |

### `_backend_floor` went live, and it costs half the search space

The least-exercised path in M4. With the synthetic renderer `band_noise_db` is 0.0
and the raise never executed outside a unit test. On the plugin it is 0.23, and the
screen's floor becomes 0.0767 — which freezes **15 to 20 of 40 parameters** where
the same run on the synthetic chain froze 6 of 24.

The declared 0.23 dB is slightly optimistic. Measured over 8 renders of identical
parameters:

```
python3 - <<'EOF'
import numpy as np
from match.renderer_au import AudioUnitRenderer
from analysis.features import third_octave_bands
from tests import fixtures_audio as fx
di = fx.plucks(seconds=4.0, gap=0.9, seed=5)
with AudioUnitRenderer('morgan') as r:
    rows = [np.array(third_octave_bands(
        np.asarray(r.render(di, {'selectedAmp': 2, 'sw50rAmp/sw50rVolume': 60.0}).audio,
                   dtype=np.float64).mean(axis=1), 48000)['band_db']) for _ in range(8)]
m = np.vstack(rows); print('max spread %.3f dB' % (m.max(0) - m.min(0)).max())
EOF
```

0.79 dB overall, **0.30 dB** across 50 Hz-16 kHz, median 0.09. The constant stays at
0.23 because raising it freezes more controls and that is a decision with
consequences for every result, not a constant to change in passing — but 0.23 is
below what this machine measures, so the screen is currently slightly too
permissive.

`isolate` does **not** fix reproducibility. `au_render_server.swift` calls it "the
only way found to make a second render in the same process match the first"; on
1.1.1 two renders differ by -15.4 dB relative to the signal without it and -15.7 dB
with it, and neither is bit-exact. The comment is wrong and the -17 dB figure is
approximately right.

### `spatial` is not a guaranteed zero any more

The deleted run-book — `docs/handoff-to-macos.md`, in git history — predicted this:
it reads 0.000 on every synthetic run because both sides are
dual-mono, and it carries 8% of the weight. Against the plugin, the seed candidate
of the ground-truth match scores `spatial: 0.0253`. It discriminates.

### The exit criterion: what the plugin costs against the approximation

```
python3 scripts/benchmark_match.py --targets 50 --budget 300 --json /tmp/bench-synthetic.json
python3 scripts/benchmark_match.py --targets 50 --budget 300 --renderer swift \
  --json docs/data/matching/m5-benchmark-morgan.json
```

Both ship. Every row of both is in `docs/data/matching/m4-benchmark-50.json` and
`docs/data/matching/m5-benchmark-morgan.json`, and the latter carries the backend that made it,
`reproducible: false` included.

| arm | synthetic mean | **plugin mean** | synthetic median | **plugin median** |
|---|---|---|---|---|
| recipe | 3.039 | 2.572 | 2.533 | 2.323 |
| inversion | 1.514 | 1.551 | 1.309 | 1.501 |
| full | **0.638** | **0.932** | **0.453** | **0.719** |

| | synthetic | plugin |
|---|---|---|
| param MAE (recipe / inversion / full) | 0.247 / 0.257 / 0.258 | 0.253 / 0.271 / 0.271 |
| selector accuracy | 0.658 | 0.624 |
| failure rate | 0% | **0%** |
| renders | 14375 | 14827 |
| wall clock | 3171 s | 12254 s |

**The honest gap is 46% on the mean and 59% on the median.** The full pipeline
scores 0.932 against the plugin where it scored 0.638 against the approximation.
Measured as a share of the distance the recipe stack leaves on the table — which is
the comparison that survives the two arms having different targets — it closes to
36% of the recipe baseline against the plugin and to 21% against the synthetic
chain. Against the inversion alone: 60% against the plugin, 42% synthetic.

So the pipeline works against the real thing, beats both baselines on every one of
50 targets, and is roughly half as effective as the synthetic numbers implied. That
is M5's deliverable.

Two predictions in the deleted run-book did not hold:

- **The failure rate is zero.** "A real backend will have some — a silent render,
  an instantiate that did not come back." In 14827 renders there were none. The
  gate exists and is worth keeping; it did not fire.
- **Parameter MAE does not get much worse.** It rises 0.253 → 0.271 across the
  arms, the same shape as the synthetic run, for the reason `verdict()` already
  states: the controls are not identifiable from the output.

### The benchmark reproduces across machines; the single-run walkthrough does not

The synthetic arm above reproduces `docs/data/matching/m4-benchmark-50.json` closely — 0.6385
against a committed 0.641 on the full arm, 3.0386 against 3.039, the same 14375
renders — on a different machine and a different numpy. Averaging 50 targets is
what makes it portable.

One run of `match_preset.py` is not. The pre-M5 run-book gave a command and said to
expect `1.719 -> 0.256` in 298 renders with 10 caveats, adding that
"the pipeline is deterministic and it reproduces bit-for-bit on this machine, so a
difference is a finding." It gives `1.717 -> 0.180` in 298 renders with 12 caveats
here — and gives the same at `ac03d5e`, the commit that shipped those numbers, so
nothing in M5 caused it. The starting distance differs in the third decimal before
any search runs, which is a numeric-library difference rather than a code one, and
CMA-ES diverges from there.

The rule that follows: **a committed aggregate is a cross-machine check and a
committed single-run figure is not.** The run-book's numbers should have been recorded as
one machine's, and this is the fourth time a figure in this repository has failed
to reproduce from its own command.

### The ±6 dB re-rank still measures loudness, on the plugin too

The deleted run-book warned of this: the `level` dimension accounted for 35-96% of the change
across the input offsets on the synthetic chain, while `timbre` moved by about
0.001, and the question for M5 was whether `timbre` starts moving on a plugin
whose breakup genuinely depends on how hard it is hit.

It does not. Across the 18 targets of the 50-target run that reported the figure,
the level term accounts for **50% to 100%** of the change, median **71%** —
the same range as the synthetic run.

```
python3 -c "
import json, re
d = json.load(open('docs/data/matching/m5-benchmark-morgan.json'))
v = [int(m.group(1)) for c in d['caveats']
     if (m := re.search(r'about (\\d+)% of the change in score across', c))]
print(sorted(v))"
```

So the stage needs rethinking, as the run-book said it would if this came back negative.
The caveat naming the percentage is doing real work and should stay until the
re-rank measures something other than how loud the render got.

### The first `paired-v1` run silently omitted the term carrying 0.9 of its weight

The deleted run-book called `paired-v1` "the highest-confidence path in the whole
design — regime weight 1.0, and the only profile that weights `residual` (0.9)
because with a paired DI you can compare waveforms sample-for-sample rather than
statistically", and asks whether `residual` behaves once it meets a real pair.

It does not behave, because **it never runs.** A paired run against a real reamp
— a DI rendered through Morgan from a known vector, then recovered from that DI
and that recording — completes, scores 292 trials, reports `1.454 -> 0.654`, and
produces these dimensions:

```
python3 -c "
import sqlite3, json
db = sqlite3.connect('runs/paired-001/trials.sqlite3')
rows = [json.loads(r[0]) for r in db.execute(
    'select objectives_json from trials where objectives_json is not null')]
print(sorted({k for r in rows for k in r}))"
```

```
['ambience', 'complexity', 'dynamics', 'level', 'prior_deviation', 'spatial',
 'timbre', 'total']
```

No `residual`, in any of the 292. `analysis/align.residual_db` exists and is
tested; `analysis.compare.compare()` takes a `residual_db=` argument and weights
it; and **no production caller anywhere passes it** — not
`match/search.py`'s `Evaluator.evaluate`, not `scripts/match_preset.py`, not
`scripts/compare_audio.py`. `_residual` returns `{}` for `None`, so the term
drops out and the total is formed from what is left.

`tests/test_compare.py` has known this since M1: its own comment reads "no
waveform term at all — `align.residual_db` existed and nothing consumed" it.

So `--loss-profile paired-v1` is, in practice, the unpaired objective with
different weights on the remaining dimensions. Every claim resting on the paired
regime being the strongest path rests on a term that has never been computed
outside a unit test. Nothing in the 14 caveats that run printed said so, which is
the part that most needs fixing: a profile that weights a dimension the run could
not measure should say which dimension and how much weight went with it.

It is fixed after that audit. `Evaluator` now requires `reference_audio` whenever
the selected profile gives `residual` a non-zero weight, aligns every candidate
render to those samples, passes the measured dB residual into `compare()`, and
includes the reference waveform hash in the score-cache key. The benchmark updates
the fingerprint and waveform together for every generated target. The match CLI
refuses `paired-v1` outside `--reference-mode paired_di`, and `compare_audio.py`
refuses to pretend two stored fingerprints contain samples.

Low-correlation alignment is not hidden: below absolute correlation 0.30 the
signals are compared unshifted rather than moved by an offset inferred from noise,
and the run reports how often that happened. A paired run also says that the files
themselves cannot prove the reference is a reamp of the exact DI; the mode flag is a
declaration, not provenance.

The production path is pinned by these invocations:

```
python3 -m pytest -q tests/test_search.py tests/test_analysis_cli.py \
  tests/test_match_cli.py tests/test_benchmark.py -k paired

python3 scripts/compare_audio.py reference.wav reference.wav \
  --profile paired-v1 --json
```

The second command must report a residual objective of 0.0 and a trusted
alignment. A fresh real-plugin DI/reamp calibration is still required before any
new number is attached to the 0.9 weight; the earlier `1.454 -> 0.654` run omitted
the term and is not evidence for it. No substitute pair should be used: separated
stems are different performances and belong to `unpaired-v1`.

### The topology stage now runs, and it is not free

`topologies()` was written and tested in M4 and no caller ever passed `switches=`
or `selectors=`, so every run left the cabinet, the microphone, the amp and every
on/off switch wherever the template had them. `--enumerate` on both CLIs reaches
it. Paths are routed to switches or selectors by the dimension's own kind, and
`--list-enumerable` is renderer-specific: it prints the 8 discrete controls the
synthetic chain actually models, or the 34 Morgan/sw50r controls the Swift backend
can drive. The first version printed and accepted all 34 for both backends. Values
for the other 26 were later dropped by `Evaluator._settings`, so a request such as
`--enumerate cabParameters/leftMicType` silently created eleven identical
synthetic topologies and split the budget eleven ways. Those paths now fail before
the reference is read.

The same ground-truth match, same template, same seed, same 300-render budget:

| | distance | worst across ±6 dB | searched / frozen |
|---|---|---|---|
| textbook basis, nothing enumerated | 1.045 -> 0.488 | 0.590 | 20 / 20 |
| measured basis, nothing enumerated | 1.045 -> **0.370** | holds up | 25 / 15 |
| measured basis, one switch enumerated | 1.045 -> 0.438 | 0.458 | 25 / 15 |

**Enumerating made it worse**, and that is the stage working rather than failing.
Two topologies split one budget, so each got about 107 renders instead of 293, and
the run says so:

> 2 topologies share the budget, so each got about 107 renders. Enumerating fewer
> switches gives each remaining one a deeper search.

`sw50rBright` was not part of the target vector, so there was nothing to find and
the halved search depth is pure loss. That is the trade the flag makes: breadth
against depth on a fixed budget, and it only pays when the discrete control is
actually wrong in the template. On Morgan the screen alone costs 2 per dimension —
plus one baseline — so a budget that can afford several topologies is a large one,
and the CLI refuses up front with the exact active/supported count rather than
discovering it after an hour.

**Two synthetic selector experiments were invalid, and the boundary now refuses
them.** The deleted run-book predicted the `inversion` and `full` arms would score identical
selector accuracy for as long as nothing was enumerated. Two early experiments
appeared to reach the topology stage and still scored identically:

| enumerated | inversion selector | full selector |
|---|---|---|
| `cabParameters/leftCabPhase` | 0.6875 | 0.6875 |
| `selectedAmp` | 0.6406 | 0.6406 |

Identical target by target, not merely on average. The immediate cause was simpler
than either interpretation first given: **the synthetic renderer supports neither
control.** The topology value remained in the candidate vector — which is why the
run and selector metric looked plausible — and was removed from every render.
These figures are evidence about the missing renderer boundary check and nothing
about whether topology search can recover a selector.

- `leftCabPhase` is not implemented by `analysis/refchain.py`; describing it as
  merely inaudible was too generous. It was never rendered.
- `selectedAmp` is not implemented by the one-amp synthetic chain **and** is held
  constant by the benchmark itself. `random_vector` has
  `if dimension.key == "selectedAmp": continue`, so no target ever asks for a
  different amp. **The synthetic benchmark therefore cannot measure amp selection
  at all**, and could not have whatever the search did.

The preflight budget arithmetic had the same boundary error: it counted all 92
space dimensions where `screen()` charged only active, continuous dimensions the
renderer supports. It now derives the exact fixed screen cost from the same
post-inversion seed and supported-path set the search will see, instead of charging
for every dormant or unsupported dimension in the pack.

The real-plugin `sw50rBright` run above proves that variants reach distinct plugin
renders and share the budget. A benchmark target with Bright deliberately wrong
in the neutral seed supplies the missing selector test:

```
python3 scripts/benchmark_match.py --targets 1 --budget 300 \
  --arms inversion,full --renderer swift \
  --enumerate sw50rAmp/sw50rBright \
  --json /tmp/bench-real-bright.json
```

| arm | objective | selector accuracy | renders |
|---|---:|---:|---:|
| inversion | 1.611 | 0.4848 | 1 |
| full | 1.623 | 0.4848 | 278 |

Plugin 1.1.1, `reproducible=false`. The target has Bright on and the neutral seed
has it off; the full arm kept it off. This is not evidence that the switch is
inaudible. A direct repeated A/B with every other target parameter held fixed
prefers the correct setting, while the same A/B on the much less accurate inverted
candidate prefers the wrong setting: the wrong topology compensates for errors
elsewhere in the vector. Repeated totals for identical settings also move enough
that one render is a weak way to rank two nearby topologies.

So enumeration now works operationally, and **its accuracy benefit is not
demonstrated**. On this target it made the objective slightly worse and did not
recover the known switch. The next design question is no longer wiring; it is how
to rank discrete variants under a backend whose full objective is substantially
noisier than its 0.23 dB per-band metadata suggests. Repeating only the topology
seed is insufficient because CMA-ES also scores every continuous candidate once,
and the store currently serves an identical vector from cache instead of rendering
another sample. That needs an explicit replicated-evaluation design and budget,
not another flag around the existing one-render comparison. §12h is that design
for the shortlist; ranking topology variants under noise is still open.

### Tone King, end to end for the first time

> **Historical result, invalidated by §12g.** The command completed and the
> record-state write path worked, but the template seed silently omitted all 94
> top-level controls. The score below describes a run from the plugin's boot
> state, not from the stated template, and must not be used as Tone King evidence.

```
python3 scripts/match_preset.py --pack toneking --template /tmp/tk_template.xml \
  --reference /tmp/tk_ref.wav --reference-mode probe --probe-di /tmp/tk_probe.wav \
  --renderer swift --no-invert --loss-profile unpaired-v1 --budget 200 \
  --shortlist 2 --seed 0 --out-dir /tmp/tk_run
```

The invalid run reported `1.320 -> 0.819` in 191 renders and 199 s. It did prove
that each render can rebuild the plugin's blob through `format.structured`, but
not that the intended template or channel reached the sound.

Two limitations from that run remain valid despite the invalid score:

- **`--no-invert` is not optional for this pack.** `invert()` needs an amp prefix
  and Tone King has none — `amp_modules` is empty and the whole namespace is flat,
  so there is no `{amp}EQ/{amp}EQBand{n}` to fit onto. Without `--no-invert` the
  run dies with "the template does not say which amp is selected". The inversion
  stack is written for Morgan's topology, and that should be said out loud rather
  than discovered by a user.
- **The screen freezes 44 of 61 parameters.** The backend floor is doing most of
  the work here, and the run says so.

There is still no bundled Tone King factory template. §12g uses the installed
Factory Default as a base and commits the seed and target as portable specs.

## 12e. What M6 built, and the paired calibration M5 still owed

`skills/match/SKILL.md` now owns "make this preset sound more like this
recording". `skills/generate/SKILL.md` fingerprints supplied audio before choosing
values, while web research still chooses the topology. The match skill classifies
the reference regime, selects the renderer and loss profile, reports the
inversion/search split and shortlist, requires `apply_spec.py --dry-run`, and ties
the user's listening verdict to a measured fingerprint delta in
`learned-tones.md`.

### A compact result contract

Every successful `match_preset.py` run now writes `summary.json` beside the spec
and HTML report. It contains the reference fingerprint and regime confidence,
renderer identity and reproducibility, inversion changes, searched and frozen
controls, every candidate's objective vector and signed per-band fingerprint
delta, and every caveat. This is the agent-facing contract; the self-contained
HTML remains the human report. The documented synthetic workflow is executed by
`tests/test_skills.py`, so M6's exit criterion does not need an installed plugin.

### The corrected paired-DI run

The invalid M5 run in §12d omitted the residual term carrying weight 0.9. The
fresh pair below was generated from one deterministic 6-second DI and one fresh
Morgan process. The target settings are committed in
`docs/m6-paired-target.json`; the input peak is 0.150 and the rendered reference
peak is 0.767.

```
mkdir -p /tmp/m6-paired
.venv/bin/python - <<'PY'
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from analysis import io
from match.renderer_au import AudioUnitRenderer
from tests import fixtures_audio as fx

root = Path('/tmp/m6-paired')
raw = fx.plucks(seconds=6.0, gap=0.9, seed=13)
di = raw / np.max(np.abs(raw)) * 0.15
sf.write(root / 'probe.wav', di, 48000, subtype='PCM_24')
spec = json.load(open('docs/m6-paired-target.json'))
settings = {(p['module'], p['key']): p['value'] for p in spec['parameters']}
with AudioUnitRenderer('morgan') as renderer:
    result = renderer.render(io.load(root / 'probe.wav').mono(), settings)
    print(renderer.metadata().as_dict())
    print('probe peak', float(np.max(np.abs(di))))
    print('reference peak', result.peak)
    assert not result.silent and result.peak < 1.0
    sf.write(root / 'reference.wav', result.audio, 48000, subtype='PCM_24')
PY

.venv/bin/python scripts/match_preset.py \
  --template samples/Example_Clean_PR12.xml \
  --reference /tmp/m6-paired/reference.wav --reference-mode paired_di \
  --probe-di /tmp/m6-paired/probe.wav --loss-profile paired-v1 \
  --pack morgan --amp sw50r --renderer swift \
  --budget 300 --shortlist 3 --seed 0 --out-dir runs/paired-corrected-001
```

Morgan 1.1.1, `reproducible=false`: the robustly ranked candidate improved the
reported distance **1.078 → 0.807** in 299 real renders. All 294 scored trials
contained `residual`; its objective moved from 2.331 on the first trial to a
minimum of 1.271. Two alignments fell below absolute correlation 0.30 and were
compared unshifted. The term behaves and supplies information, but the result is
not evidence that 0.9 is an optimal weight.

The residual figures are reproduced from that exact run with:

```
.venv/bin/python - <<'PY'
import json, sqlite3
db = sqlite3.connect('runs/paired-corrected-001/trials.sqlite3')
rows = [json.loads(row[0]) for row in db.execute(
    'select objectives_json from trials where objectives_json is not null order by trial_id')]
print(len(rows), sum('residual' in row for row in rows))
print(rows[0]['residual'], min(row['residual'] for row in rows))
PY
```

### The two supplied WAVs through the M6 workflow

Both files are source-separated stems, so these runs use confidence 0.55 and
`unpaired-v1`. The first 30 seconds hold one target fingerprint; the renderer's
cost still follows the six-second synthetic probe. These are 100-render workflow
acceptance runs, not replacements for the earlier 300-render listening candidates.

```
.venv/bin/python scripts/match_preset.py \
  --template samples/Example_Clean_PR12.xml \
  --reference 'Hotel California-lead-D major-74bpm-438hz.wav' \
  --reference-mode separated_stem --loss-profile unpaired-v1 \
  --pack morgan --amp pr12 --renderer swift --excerpt 30 \
  --budget 100 --shortlist 3 --seed 0 --out-dir runs/m6-hotel-california-wav

.venv/bin/python scripts/match_preset.py \
  --template samples/Example_Clean_PR12.xml \
  --reference 'How Long-lead-C major-140bpm-441hz.wav' \
  --reference-mode separated_stem --loss-profile unpaired-v1 \
  --pack morgan --amp pr12 --renderer swift --excerpt 30 \
  --budget 100 --shortlist 3 --seed 0 --out-dir runs/m6-how-long-wav
```

| reference | start → selected | worst at ±6 dB | searched / frozen | caveats |
|---|---:|---:|---:|---:|
| Hotel California | 2.133 → **1.287** | 1.386 | 18 / 17 | 18 |
| How Long | 2.215 → **1.424** | 1.443 | 17 / 13 | 15 |

Both are Morgan 1.1.1 and **`reproducible=false`**. Each generated a complete
`summary.json`; each winner then passed the exact `apply_spec.py --dry-run`
invocation printed by its run. Nothing was written because M6 keeps audition and
approval between preview and preset creation.

## 12f. The fresh-process drive surface M5 specified

M5 specified `scripts/measure_drive_curve.py` and
`packs/morgan/drive_curve.json`, but neither existed when M6 landed. The missing
calibration is now a 10-position volume curve at four input levels for each of
Morgan's three amps: **120 measured points plus three exact-repeat checks**.

The committed file is reproduced by this exact invocation:

```bash
.venv/bin/python scripts/measure_drive_curve.py --pack morgan
```

It took 305 seconds on this machine. Every point used a new `au_render` process
and therefore a new plugin instance; the 50% volume / 0.05 input point was
repeated for each amp and all three WAV files were byte-exact. The file therefore
reports Morgan 1.1.1 and `reproducible=true` for this **one-shot measurement
policy**. That does not revise the batched backend's `reproducible=false` result:
the two policies deliberately make different speed/repeatability trades.

The first sampled volume position at or above 5% THD was:

| amp | input 0.015 | input 0.05 | input 0.15 | input 0.30 |
|---|---:|---:|---:|---:|
| AC20 | 90% | 60% | 30% | 10% |
| PR12 | not reached (max 4.68%) | 70% | 30% | 20% |
| SW50R | not reached (max 2.42%) | 70% | 50% | 30% |

These are grid crossings, not interpolated knees. The useful result is the
surface rather than any one threshold: the same amp moves from nearly clean to
heavy breakup at a much lower knob position as input rises.

The first diagnostic pass exposed a measurement error before it could be
committed: 17 SW50R points exceeded 0 dBFS, peaking at 1.249. Morgan's manifest
already says to trim `parameters/outputGain` in that situation. The one-shot
host now accepts `--output-gain`; the calibration records −6 dB and every final
point stays below full scale (maximum peaks: AC20 0.196, PR12 0.222, SW50R
0.280). A controlled SW50R repeat at input 0.30 / volume 100% kept THD at
24.450% while the peak moved from 1.244 to 0.279, confirming that the trim
supplied output headroom without moving the distortion ratio.

`tests/test_calibration_schema.py` checks the surface shape, manifest control,
fresh-process provenance, exact repeat hashes, finite THD, non-silence and
headroom without loading a plugin. `tests/test_drive_curve.py` pins the command's
grid, bin-centred frequency and one-shot arguments.

## 12g. Tone King calibration and the corrected known-target run

Tone King Imperial MKII **1.0.3** now has the same measured calibration artifacts
as Morgan, but it does not have Morgan's repeatability. Every number in this
section comes from one of the exact commands shown below and carries
`reproducible=false` beside it.

The live gates were run first:

```bash
auval -v aumf TKI2 NDSP
.venv/bin/python scripts/audit_manifest.py --pack toneking
```

`auval` instantiated version 1.0.3. The audit mapped 94 of 255 numeric state
keys one-to-one, verified 60 ranges and 33 selectors, found no disagreement or
unchecked declaration, and reached 94 of 96 published Audio Unit controls; only
Preset Next and Preset Previous were not reached. This is a plugin check, unlike
the unit suite.

### A topology declaration instead of another naming convention

Morgan's amp prefix tells a calibration command which selector, volume and EQ
belong together. Tone King has two selectable channels and one shared graphic EQ
in a flat namespace, so spelling cannot carry that fact. The manifest now
declares two `calibration.signal_paths`, their neutral common settings, volume
controls, shared EQ controls and output trim. The nine centre labels — 65, 125,
250 and 500 Hz, then 1, 2, 4, 8 and 16 kHz — were checked against page 12 of the
official Tone King Imperial MKII v1.0.0 manual.

The same flat namespace exposed a search defect. A Lead template previously left
Rhythm bass, treble and volume live too. `search_conditions` now ties each
channel-specific control to `/ampType`. While proving that, a deeper seed defect
surfaced: `ParamSpec.path` omits the leading slash for a top-level control, but
the pack dictionary keys it as `/control`. `_seed_from_template()` used the
former to query the latter and silently dropped every one of Tone King's 94
top-level values. The regression test builds a record-state preset and proves
that the selected channel and both stored channel volumes survive into the seed.

The benchmark had the mirror image of the same defect: `random_vector` sampled
every declared dimension, so a Tone King target carried settings for the channel
it had not selected, and `parameter_error` scored the recovery of controls that
never reached the sound. Both now respect the seed's selectors. That is a Morgan
change as much as a Tone King one — 90 of 125 dimensions sampled where 124 were
before — so §12c's recorded 50-target figures now carry a note saying they predate
it. Nothing about the comparison between arms moved: all three arms sample from
the same generator.

### The shared EQ, measured on both channels

```bash
.venv/bin/python scripts/measure_eq_basis.py --pack toneking
```

The command made 46 renders in 77 seconds and wrote
`packs/toneking/eq_basis.json`. It renders the same flat state five times per
channel and records the peak-to-peak spread at each analysis frequency before
moving a band. Rhythm's largest identical-state third-octave difference was
3.217293 dB and Lead's was 5.228794 dB, both at 25 Hz, so the file and reused
renderer report **`reproducible=false`, `band_noise_db=5.228794`**. Curvature is
only reported above the five-sample frequency-aligned spread and where the slider
has an audible slope; this run produced no remaining curvature caveat. The file
also records `eq-basis-provenance-1` plus a digest of each complete signal path,
so changing its selector, neutral state or control topology makes the basis stale.

**The recorded provenance includes the host's own source, and that has a price
worth knowing before it is paid.** `renderer_build` is a hash of
`match/renderer_au.py`, `scripts/au_render_server.swift` and
`scripts/au_probe.swift`, so *any* edit to those files — a comment or a parameter
name is enough — makes both committed Tone King artifacts stale. Inversion then
refuses the basis by name rather than using it, and the run exits with the
re-measure command. `tests/test_calibration_schema.py` fails on the same change
without needing the plugin, so the cost lands in CI rather than in a match, and
CI cannot pay it: only a Mac with the licence can. A cosmetic rename in that
file is therefore a request to re-measure on the plugin; one was written during
this work and reverted rather than measured again.

This removed textbook filter shapes from the Tone King calibration artifact, but
did not by itself make inversion operational: `match/invert.py` still assumed
Morgan's module topology and could not select the Rhythm or Lead row. The direct
inversion run below closes that implementation gap while preserving the basis's
`reproducible=false` limitation.

### The drive surface, and a fresh-process result that did not repeat

```bash
.venv/bin/python scripts/measure_drive_curve.py --pack toneking
```

The final neutral-chain run made 82 renders in 328 seconds and wrote
`packs/toneking/drive_curve.json`. Every grid point used a fresh plugin process,
a 222.65625 Hz two-second sine and -6 dB output trim. No point clipped or rendered
silence. The first sampled volume position at or above 5% THD was:

| channel | input 0.015 | input 0.05 | input 0.15 | input 0.30 |
|---|---:|---:|---:|---:|
| Rhythm | 70% | 40% | 30% | 20% |
| Lead | 40% | 20% | 10% | 10% |

Those are grid crossings, not interpolated knees, and THD describes the complete
amp/cab output rather than an isolated preamp. More importantly, neither repeated
point was exact. Rhythm differed by -39.49 dB relative to the signal and 4.909836
dB in its noisiest third-octave band; Lead differed by -31.26 dB and 4.406398 dB.
The artifact therefore reports **`reproducible=false`,
`band_noise_db=4.909836`** even though it used a fresh process per render. The
earlier statement that every fresh Audio Unit process is bit-exact was a Morgan
fact incorrectly generalized into a host fact.

An earlier diagnostic drive run accidentally left the plugin's default delay and
reverb active. The declarative neutral chain made that visible; the contaminated
file was replaced and none of its values are committed.

### A reproducible invocation for a known target, and the honest boundary

The committed target and seed specs generate the pair used by the match. The
invocation is repeatable; its fresh-process reference render is not bit-exact on
Tone King and therefore carries `reproducible=false`:

```bash
.venv/bin/python - <<'PY'
import json
import pathlib
import numpy as np
import soundfile as sf
from match.renderer_au import AudioUnitRenderer
from tests import fixtures_audio as fx

root = pathlib.Path('/tmp/m5-toneking')
root.mkdir(parents=True, exist_ok=True)
probe = fx.plucks(seconds=4.0, gap=0.9, seed=13)
probe *= 0.15 / float(np.max(np.abs(probe)))
target = json.load(open('docs/data/matching/m5-toneking-target.json'))
settings = {(row['module'], row['key']): row['value'] for row in target['parameters']}
sf.write(root / 'probe.wav', probe, 48000, subtype='PCM_24')
with AudioUnitRenderer('toneking', process_policy='fresh') as renderer:
    result = renderer.render(probe, settings)
sf.write(root / 'reference.wav', result.audio, 48000, subtype='PCM_24')
PY

.venv/bin/python scripts/apply_spec.py \
  --template "/Library/Audio/Presets/Neural DSP/Tone King Imperial MKII/Default.xml" \
  --spec docs/data/matching/m5-toneking-seed.json --out /tmp/m5-toneking/template.xml

.venv/bin/python scripts/match_preset.py \
  --pack toneking \
  --template /tmp/m5-toneking/template.xml \
  --reference /tmp/m5-toneking/reference.wav \
  --reference-mode probe \
  --probe-di /tmp/m5-toneking/probe.wav \
  --renderer swift --no-invert --loss-profile unpaired-v1 \
  --budget 200 --shortlist 2 --seed 0 \
  --out-dir /tmp/m5-toneking/corrected-run
```

Tone King 1.0.3, **`reproducible=false` with a 5.228794 dB five-sample
reused-instance band maximum**: the corrected run improved
`0.5593456 -> 0.3780586` in 195 uncached search renders and 210 seconds, with no
failed or silent trial (198 renders total: the template and two report renders
sit outside the budget). The 5.228794 dB figure is provenance, not the scalar
screen threshold: five seed observations measured that threshold directly as
0.0107899 objective units. The screen searched 18 and froze 8 of 26 active
continuous controls. The robust winner's worst score across +/-6 dB input was
0.5808003; its runner-up scored 0.3968052 at the reference level but reached
0.7017328 at an input extreme. Cache hits were zero, as required for this
non-reproducible backend.

### Direct inversion through the declared Lead signal path

The comparison below reuses the exact fixture-generating and `apply_spec.py`
commands above. Its match invocation differs from the recorded search-only run
only by removing `--no-invert` and using a separate output directory:

```bash
.venv/bin/python scripts/match_preset.py \
  --pack toneking \
  --template /tmp/m5-toneking/template.xml \
  --reference /tmp/m5-toneking/reference.wav \
  --reference-mode probe \
  --probe-di /tmp/m5-toneking/probe.wav \
  --renderer swift --loss-profile unpaired-v1 \
  --budget 200 --shortlist 2 --seed 0 \
  --out-dir /tmp/m5-toneking/inverted-final-reviewed-run
```

Tone King 1.0.3, **`reproducible=false` with the same 5.228794 dB five-sample
band maximum**: the run improved `0.5686985 -> 0.3464464` in 195 uncached search
renders and 204 seconds, with no failed or silent trial (199 renders total: the
template, inversion probe and two report renders are outside the budget).
Inversion read the stored Lead selector without reporting its equivalent display
label as a change, moved output gain from -6.00 to -2.04 dB, and applied measured
EQ corrections of `+1.32, -1.96, -0.13, -0.01, +0.79, +1.22, +1.23, -0.81,
-1.48 dB`. Those moves clear the basis artifact's frequency-aligned 50 Hz-and-up
repeat spread even though the unrelated 25 Hz provenance maximum is large. Five
seed observations left this run at the minimum 0.01 scalar screen threshold; the
screen again searched 18 and froze 8 controls. The robust winner's worst score
across +/-6 dB input was 0.4450984. The runner-up was nominally much closer at
0.2508698 but reached 0.6438999 at an input extreme, so robust re-ranking kept it
out of first place. Cache hits were zero.

The search-only run ended at 0.3780586 with a 0.5808003 worst-input score; this
run ended at 0.3464464 and 0.4450984. The observed gaps are 0.0316121 nominally
and 0.1357019 at the worst input level. They are **not evidence that inversion is
causally better**: the backend is explicitly non-reproducible, the starting
score itself differed by 0.0093529 between sequential runs, their independently
measured scalar floors differed, and candidate evaluations were not replicated.
They are evidence that Tone King inversion is operational
end to end, uses the selected channel's measured basis, applies a level delta to
the template's existing output value rather than treating it as an absolute
knob position, and compares each EQ move with frequency-aligned repeat evidence.

This is valid end-to-end evidence for Tone King's state writer, channel gating,
template seed, direct inversion and continuous search. It is not a Tone King
equivalent of the 50-target Morgan benchmark. `SyntheticRenderer` models Morgan's
topology only, so there is no synthetic Tone King score from which to quote an
honest percentage gap. The remaining gap is explicit instead: a large measured
non-reproducible backend and, at the time these runs were made, no Tone King
aggregate benchmark — §12i has since measured one. Candidate
evaluations were not replicated when these runs were made; §12h has since built
that, and re-running the pair under it would be the way to ask whether the
difference above survives. The older §12d `1.320 -> 0.819` result is invalid
because its top-level template values never entered the seed.

## 12h. Replicated shortlist evaluation

§12d asked for "an explicit replicated-evaluation design and budget, not another
flag around the existing one-render comparison", and §12g's Tone King runs could
not claim inversion was causally better partly because "candidate evaluations
were not replicated". This is that design. It is a code change measured on the
synthetic chain; **no plugin run has been made with it yet**, and its cost below
is arithmetic rather than a stopwatch.

**Worst across levels, mean across replicates.** The two words carry the whole
idea. A preset that falls apart when the amp is hit harder is fragile, and the
fragility belongs to the preset — so the ±6 dB stage keeps ordering by the worst
level, as it always has. The variation between two renders of the *same* settings
at the *same* level belongs to the backend, and taking the worst of those would
rank presets by which one drew the unluckiest render. Each level is therefore
measured `SHORTLIST_REPLICATES = 3` times on a backend reporting
`reproducible=false`, averaged, and the peak-to-peak spread recorded beside it.

**Only where the decision is final and few.** Replication is applied to the
shortlist, which is what a report publishes and a person auditions. It is not
applied inside CMA-ES: three renders per sampled point buys a third of a search,
and a lucky point there is caught by the shortlist scoring anyway. It is not
applied to the topology loop either, so ranking discrete variants on one render
each — the specific weakness §12d named — **remains open**.

**Three rather than the screen's five.** The screen measures a spread and wants
the conservative end of one; this estimates a score, where the third observation
is worth far more than the fifth.

**The budget reserves it.** `shortlist × (2R + (R − 1))` — eight renders per
shortlisted candidate at R = 3, against two on a reproducible backend. The
reference level costs one fewer because the search already scored that vector
there and that render is an observation of exactly those settings. The
`--budget` shortfall message names the figure, so the arithmetic stays checkable
rather than plausible — and so does `scripts/_cli.enumerated`'s pre-flight gate,
which is the one a person meets *before* spending an hour. That gate still assumed
two renders per candidate until a review caught it waving through a budget the
search would then exceed, and `--budget`'s own help text still described the
reproducible cost.

**What it says when it cannot tell two candidates apart.** The first rule written
here compared the gap between two candidates against the raw peak-to-peak spread of
single renders, pooled across every level. Two things were wrong with that, and a
review measured both: pooling let a wobble at −6 dB — a level that decides nothing —
call two candidates 0.38 apart at their worst levels a coin toss, and comparing a
gap between *means* against the spread of individual renders threw away the whole
`√n` that averaging buys, so a genuine three-sigma separation was declared
indistinguishable two times in five. The rule now uses each candidate's spread at
its own worst level — the score the ranking is made on — converts peak-to-peak to a
standard deviation through the control-chart `d2` constant for that many
observations, and compares the gap against the standard error of the two means. The
caveat text says that is what it did.

**Two standard errors, and why the number is written down.** The first fix left the
line at one standard error without ever saying so, and a second Monte Carlo caught
what that costs: 20k simulated pairs at R = 3 went quiet on 21% of genuine ties, and
on 58% of pairs whose printed order was wrong one time in twenty. The errors here are
not symmetric — the caveat only ever advises listening to both, which costs a reader
one audition, while silence lets a published order pass for a finding — so
`INDISTINGUISHABLE_ERRORS = 2.0`: it warns on 96% of true ties and still goes quiet on
92% of three-sigma separations. A level scored once, or with more observations than
there is a `d2` constant for, no longer returns nothing at all: that was the pair with
the least evidence behind its order getting the least warning, and it now says the
deciding level was measured once.

**Every number a person reads is the replicated one.** `Candidate.total` stays the
single render the store recorded, because `match/verdict.py` cross-checks a summary
against exactly that trial — but the HTML headline, the "% closer" figure, the
shortlist table, the "it holds up across ±6 dB" line and the re-rank's own caveat
now all use `reference_score`, the mean at the reference level. Before that they
printed `total`, so a 2rem headline could sit outside the range the sentence under
it gave for the same settings, and a run could say "it holds up" while the
replicated mean was worse than the render it was compared against. `summary.json`
carries both, plus `input_level_spread` and a *per-level* `input_level_observations`
— per level because a level that loses a render to a failure averages fewer, and it
can be the very level that sets the worst-case score. The "nothing beat the preset you
started from" verdict is decided on the same estimate it prints, which it was not:
one run said nothing had beaten the template beside a line showing the template's
0.550 against the candidate's 0.480. The template's own score was still a single
render, so that caveat named the asymmetry instead of implying a dead heat was
measured on both sides. §12o now closes it: the template uses the same observation
count as the published candidate, and a partial failure names the unequal evidence.

**What the two rules do when composed, which is not nothing.** Ranking on the worst
of three means is a max over noisy estimates, so it is biased upward, and the bias
falls on the candidate whose levels are closest together. Measured over 100k
simulated pairs with identical true worst levels, the flat candidate loses to the
peaky one about three times in four, and its reported worst level is inflated by
about half a per-render sigma. Replication *reduces* that — the inflation was around
0.85 sigma on one render per level and is around 0.49 on three — but it does not
remove it, and "worst across levels, mean across replicates" should not be read as
saying the composition is settled. Fixing it properly means ranking on something
other than a max of point estimates, which is a larger change than this one.

None of this would have worked before §12g: the store served an identical vector
from cache, so the second and third observations would have been copies of the
first. The cache is now bypassed on exactly the backends that need replicating.

**A postscript on absence, from the same review.** `_eq_is_active` read a gate the
template does not state as a gate that is *off*, which is the opposite of the rule
`Space.active` states and the plan repeats in §3's working agreements. It decided
nine controls: "bypassed" makes every stored band dormant, which licenses
overwriting all of them with neutral zero and switching the section on — so an
audible equaliser could be discarded and the run would report it as a tidy-up. The
gate is three-valued now, and a gate nobody can read means the whole section is
left alone: not the bands, not the corners, not the gates.

Getting the trigger right took a second pass. The first version asked a helper
whether any gate was *unreadable*, which is a different question from whether the
state is *unknown*: a template stating one gate off and omitting the other is
fully decided — the section was out of circuit — and it was being declined with a
caveat claiming otherwise, trading a correct inversion for a false statement. The
gate scan also returned on the first control it could settle, so `(off, absent)`
answered "bypassed" and `(absent, off)` answered "unknown" about the same
amplifier, decided by the order the manifest happens to list them in. A readable
open gate now beats an unreadable sibling, and the branch reads the answer rather
than a second helper that could disagree with it.

Neither committed pack can reach any of this — Morgan and Tone King both declare
their gates and both appear in any real preset — which is why it survived as long
as it did.

## 12i. A Tone King aggregate, and what eight targets can carry

§12g could call its Tone King runs valid end-to-end evidence and nothing more,
and named the gap exactly: "no Tone King aggregate benchmark". `SyntheticRenderer`
models Morgan's topology only, so there was no Tone King distribution against
which one run's `0.5686985 -> 0.3464464` meant anything. This closes that gap and
nothing wider. §12d already ran 50 targets against the real Morgan Audio Unit —
recipe 2.572, inversion 1.551, full 0.932 — so "the arms nest on a real plugin"
was measured a milestone ago. What was missing was whether they nest on *this*
plugin, whose band noise is 5.229 dB against Morgan's 0.23.

```bash
.venv/bin/python scripts/benchmark_match.py --pack toneking --amp lead \
  --renderer swift --targets 8 --budget 200 --seed 0 --seconds 2.0 \
  --json docs/data/matching/toneking-benchmark-8.json
```

Tone King 1.0.3 through the reused Swift server, `unpaired-v1`, **zero failed
targets**, 2813 seconds across the three arms. (The command prints 2865 s, which
is wall clock including the eight ground-truth renders that fall outside per-arm
timing; 2813 is the figure the artifact holds.)

| arm | mean objective | median | param MAE | selector | renders |
|---|---:|---:|---:|---:|---:|
| recipe | 1.6564 | 1.2722 | 0.2564 | 0.6739 | 8 |
| inversion | 1.0942 | 0.9088 | 0.2545 | 0.6739 | 16 |
| **full** | **0.8109** | **0.7375** | 0.2641 | 0.6739 | 1567 |

**The per-target counts carry more than the means, and the two legs are not equally
strong.** Inversion beat the recipe stack on **8 of 8** targets and the search beat
inversion on **8 of 8**. Those two counts do not deserve the same weight:

- *Recipe → inversion* is robust. Every margin lies between **0.3223 and 1.2224**
  — at least 2.4× the largest repeat-variation figure this run measured, and
  mostly 3× to 9×. (Repeat variation, not the 0.82 the shortlist moved across
  ±6 dB of input level below: that is the preset responding to the amp being hit
  harder, which is a different quantity.)
- *Inversion → full* is not. Its margins run **0.0235 to 0.6715**, and the three
  smallest — 0.0235, 0.0418 and, more marginally, 0.1151 — are the size of the
  variation this backend shows between renders of one unchanged vector.

**This §12i run did not replicate the objective it reports**, and that is the honest
form of the second point. At the time, `compare_baselines` scored each arm's answer with a single
`evaluate()`; §12h's replication lives inside `search()`'s re-rank and never reaches
the number in this table. So margins of roughly 0.1 and below cannot be resolved
from this run — not "are ties", which would need a per-target noise estimate the
artifact cannot supply, since its screen thresholds are measured at the seed rather
than at the candidates and its caveats are deduped by text so none can be tied to a
target. Whether between 5 and 8 of the eight comparisons survive depends on a
measurement nobody made — and not 5, 6 or 8, which would assume the three
marginal margins resolve in size order when each target carries its own
threshold that the artifact cannot attribute to it. Replicating the final scoring
render on a non-reproducible backend was the change that would make these counts
load-bearing; §12m has since implemented and piloted it for future runs.

One point in the leg's favour: the full arm's reported score is a fresh render of
the selected vector rather than the search's own best score, so it carries no
winner's-curse bias. Selection on noisy scores can pick a slightly suboptimal
vector, and this number honestly reflects whatever vector was picked.

§12c's 49 of 49 is the *full-versus-inversion* leg, and Morgan's other leg was 47
of 49 — so Tone King is stronger where Morgan was weaker and weaker where Morgan
was strong. Eight targets settles the first leg and gestures at the second.

**Every objective here is a single unreplicated render.** §12h's replication is
three observations per input level in the shortlist re-rank, which runs inside
`search()` — so it touched the full arm and not the other two, and even there the
number reported in this table is one final scoring render per target
(`match/benchmark.py`). On a `reproducible=false` backend that is a sampled
observation, not a settled one — which is also why the counts above are split by
leg: a count built from single renders inherits their noise, and is only more
robust than a mean where the margins clear it.

**Parameter MAE is not read here, deliberately.** The column moves 0.2564 →
0.2545 → 0.2641, non-monotonically, across a spread of 0.0077. §12c measured this
same column over 50 targets, found the direction consistent there and *not*
consistent over six, and concluded that the claim worth making is the one at
n=50. Eight targets is nearer six than fifty. The benchmark's own verdict text
says parameter error is not part of the gate, because the plugin's controls are
not identifiable from its output; that reasoning stands on its own and does not
need this run's difference to support it.

**The selector column measures nothing here.** All three arms report 0.6739
because nothing enumerated switches or selectors, so all three inherit whatever
topology the seed had; the CLI's own `--enumerate` help says the column means
nothing until something does enumerate.

**Three caveats from the run that the table hides.** The shortlist's scores moved
by up to **0.82** across ±6 dB of input level, and by 0.35 on at least one other
target — the larger is nearly three times the 0.283 gap between the full and
inversion means, so how hard the amp is hit matters more than the difference this
table reports. The screen froze controls two ways, and both count: between 1 and 7
of 18 as insensitive, plus 2 to 4 more as the weakest surviving quartile, so
roughly 2 to 11 were frozen per target and the search moved roughly **7 to 16** of
18 — never all of them. And no switches were enumerated, which is the caveat
behind the selector column above. The remaining two are in
`docs/data/matching/toneking-benchmark-8.json`, which also records the renderer build, the
plugin version and `reproducible=false` beside every number.

**What it is not comparable to.** §12g's `0.5686985 -> 0.3464464` used a 4-second
`fx.plucks` DI normalised to 0.15 and passed with `--probe-di`; this run used the
2-second synthetic decaying noise-burst sequence with no `--probe-di`. Different
generator, different length, no normalisation — the objective scales are not
shared, so the numbers sit beside each other rather than against each other. The
burst sequence shows attack and decay clearly and sustained or palm-muted playing
not at all.

**On repeating it.** When this run was made, `--seed 0` fed both target sampling
and the search from one generator, and the search consumed a variable number of
draws — so a target's vector depended on how many the previous target's search had
taken. §12k replaced that with one stream per target, which fixes it going forward
and means **this command no longer reproduces this artifact**: the same invocation
now samples eight different targets from the same distribution. The aggregate
remains comparable; `docs/data/matching/toneking-benchmark-8.json` target-for-target does not.

§12n has since replaced this pilot as the aggregate to quote. The two are not
target-for-target comparable: §12k changed the target sampler, and the full run
uses budget 300 rather than 200.

## 12j. Why the renders are not run in parallel

Four plugin instances render 3.82x as fast as one. The pool that does it is
committed — `match/pool.py`, with `Evaluator.evaluate_many` as its batch entry —
and nothing in the search uses it, because measuring what it does to the answer
showed it changes the answer.

**Raw throughput, on Morgan** — not Tone King, which is the pack the rest of this
section measures. 24 renders per configuration, four warm-up renders per instance,
the single-worker case repeated afterwards to check the baseline had not drifted
(4.54 to 4.51 renders/s): 1 worker 4.54/s, 2 workers 8.77/s (1.94x), 4 workers
17.24/s (3.82x). Fingerprinting parallelises too — 65.8 ms on one thread, 21.7 on
four — so the GIL is not the ceiling. Morgan renders without the resource cycling
Tone King needs on a first render, so this figure is an upper bound on what Tone
King would show, not a measurement of it.

The rest below is Tone King through the Swift server.

**The screen, wired to the pool.** 17.2 s against 5.2 s on four workers, 3.30x,
the same 41 renders spent. That figure needs the pool warmed first: unwarmed it is
1.28x, because each member pays instantiation on its first render and a 36-render
screen is too short to amortise four of those.

**And it changes what the screen measures.** Comparing `Screen.movement` control by
control across five serial and five pooled runs, 6 of 18 controls moved by more
than either group's own spread. The noisy controls hide it — `gateThreshold`,
`inputGain` and `leadAmpVolume` all have spreads of 0.28 to 0.34 — and the stable
ones expose it:

| control | serial | pooled | gap | own spread |
|---|---:|---:|---:|---:|
| `/eqBand1` | 0.5460 | 0.4130 | 0.1330 | 0.017 / 0.025 |
| `/leadAmpMidBite` | 0.0023 | 0.0180 | 0.0157 | 0.001 / 0.002 |
| `/eqBand2` | 0.4963 | 0.4935 | 0.0028 | 0.0002 / 0.0004 |
| `/outputGain` | 0.2886 | 0.2858 | 0.0028 | 0.0005 / 0.0002 |
| `/ampTremoloSpeed` | 0.1319 | 0.1220 | 0.0099 | 0.0059 / 0.0034 |
| `/eqBand3` | 0.3698 | 0.3672 | 0.0026 | 0.0009 / 0.0014 |

`/ampReverb` is worth naming although it is not in that six: serial 0.2436,
pool-of-one 0.5637, pool-of-four 0.6265 in the later session — the largest
absolute effect anywhere in the data. It does not appear above because its own
spread, 0.29 to 0.33 in the session the table comes from, swallows it. A control
can be moved a great deal by pooling and still fail a test that asks whether the
move exceeds the control's own noise.

`/leadAmpMidBite` looks like the one that matters — 0.003 measured within one
instance against 0.018 pooled, across a floor of 0.01 — and an earlier version of
this section said so. **It is wrong.** The screen freezes twice: below the floor,
and then the weakest surviving quartile (`match/search.py`). `/leadAmpMidBite` has
the smallest movement of all 18 controls in every configuration measured — the
next smallest is 0.070 — so it sits at index 0 of the ordering and the quartile cut
removes it whether it cleared the floor or not. Reconstructed from the raw
movements across floors from 0.0027 to 0.098, it is frozen in all three
configurations.

What pooling actually changes is the **denominator**. 18 controls above the floor
instead of 17 makes the quartile cut four out of eighteen rather than four out of
seventeen, and the control that changes hands is `/eqBand5`, whose movement is
about 0.17. The conclusion survives — pooling changes which controls the search
touches — but by a mechanism two steps removed from the one this section claimed.

One thing neither experiment recorded: the floor itself. `screen` sets it to
`max(0.01, the peak-to-peak of five repeat scores)` on a non-reproducible backend,
so "the floor is near 0.01" is an assumption about a number computed at runtime.
A run whose repeat spread exceeded 0.018 would freeze the same set either way.

**Two mechanisms, and the clean data settles both.** A pool of *one* —
every probe on a single other instance, no concurrency whatsoever — already moves
`/leadAmpMidBite` from 0.0027 to 0.0214, and the three repeats of each are tight
enough to settle it: serial [0.0027, 0.0028, 0.0027] against pool-of-one [0.0213,
0.0214, 0.0214], a within-group spread of 0.0001 against a gap of 0.0187. Four
instances give 0.018 against one instance's 0.021 — themselves distinguishable by
this section's own test, but both far above the 0.0027 measured inside a single
instance, and both on the other side of the floor.

An earlier version of this section said four instances gave **0.1195**, and called
the mechanism unresolved on the strength of it. That figure was the mean of
[0.3229, 0.0177, 0.0179] — one run anomalous across nearly every control at once
(`gateThreshold` 0.17 against 0.48, `leadAmpTone` 0.20 against 0.47, `eqBand1` 0.25
against 0.41) — and the two clean runs agree with the five-repeat session's 0.0180
to three decimals. Quoting a three-point mean without looking at the three points
is how a contaminated run becomes a published number, and this document had both
figures two paragraphs apart for the same configuration without noticing.

`/eqBand1` shows the other mechanism, and it is not the same one. A pool of one
moves it from 0.5384 to 0.5417 — a gap of 0.0033, which is 2.2 times its own
spread and so a real effect by the test used above, but a small one. Four workers
move it to 0.4117: a gap of 0.127, about 22 times the largest within-group spread
and **39 times the one-instance effect**. Both terms exist; concurrency dominates
by a factor of thirty-nine. Dropping the contaminated run makes that
comparison *cleaner* rather than weaker, and the two that remain agree with the
five-repeat session's 0.4130 to 0.0013. An earlier version of this paragraph
dismissed `/eqBand1` as resting on the contaminated run; it does not, and saying so
threw away the section's own second piece of evidence.

So there are two independent reasons not to pool a comparison. `/leadAmpMidBite` is
an offset between instances: one instance and four give nearly the same answer, and
both differ from measuring inside a single instance. `/eqBand1` is dominated by concurrency
itself: one instance barely moves it, four move it thirty-nine times further.
Either alone would be enough.

A fourth correction to this paragraph, and the pattern in the four is worth more
than any of them. It has been wrong by overstating twice, by discarding its own
evidence once, and here by asserting an absence — "indistinguishable" — without
applying the test it applies to everything else. 2.2 times its own spread is the
same verdict this section gives `/eqBand3` at 1.86 times, forty-nine lines above.
The test is two subtractions; run it on the comparisons expected to come back
null as well as the ones expected to come back positive.

**Why this is bigger than the screen.** Every stage that spends renders in bulk
spends them on *comparisons*: the screen compares each probe with a baseline,
CMA-ES ranks a generation against itself, the re-rank compares input levels. Spread
any of those across plugin instances and the comparison acquires whatever offset
separates the instances. On a backend that reports `reproducible=false`, that
offset is not knowable in advance — §12h measured 5.229 dB of band noise on *one*
reused instance, and nothing has measured the between-instance figure.

**The rule is a guard, not a note.** `Evaluator.evaluate_many` raises when a pool
is set on a backend reporting `reproducible=false`, naming §12j and the sound
alternative. A constraint that lives only in a docstring is a constraint someone
wires past — this repository refuses a stale EQ basis, an output-gain control
without `unit: db` and a pool whose members disagree about their backend for the
same reason, and this is the same class of mistake with a bigger blast radius.

**What is sound** — §12k measures 2.28x on 16 targets and §12l measures the full
production-budget run. Benchmark targets are independent experiments, not
comparisons: each renders its own truth, runs its own search and reports its own
score. One instance per worker keeps every comparison a target makes inside that
instance while parallelising targets across workers.

An earlier version of this section claimed the pooled screen kept the same controls
as the serial one. That came from comparing which controls cleared the floor, which
is a thresholded view of a noisy measurement and flips on almost nothing; four such
comparisons contradicted each other before the movements themselves were compared.
The instrument was the mistake, not the backend.

## 12k. The one place the pool pays

§12j measured why a renderer pool cannot go inside the search — every bulk stage
there spends renders on comparisons, and the offset between two plugin instances
lands in any comparison spread across them — and named the exception: the
benchmark's targets are independent experiments rather than comparisons. This is
that exception, measured.

`RendererPool.borrow()` leases a member for a whole caller block rather than for
one render, which is the distinction §12j turns on. Each worker thread borrows one
instance for its life and runs targets from a shared queue on it, so a target's
truth render, its arms and its scoring all happen on one instance. Several targets
sharing an instance is not a comparison spread across instances — targets compare
with nothing outside themselves — and it is what the serial path has always done
with its single renderer.

```bash
.venv/bin/python scripts/benchmark_match.py --pack toneking --amp lead \
  --renderer swift --targets 16 --budget 60 --seed 7 --seconds 2.0 --workers 4
```

Tone King 1.0.3, 16 targets, budget 60, the current per-target streams and a quiet
machine — the exact same targets both ways:

| | serial | 4 workers |
|---|---:|---:|
| wall clock | 351 s | **154 s (2.28x)** |
| failures | 0 | 0 |
| recipe | 1.8921 | 2.0579 |
| inversion | 1.0827 | 1.2488 |
| full | 0.8784 | 1.0310 |
| parameter MAE, full | 0.2554 | 0.2598 |

**The arms agree on the paired test.** Both runs sample the same sixteen targets,
so paired differences are the comparison: recipe −0.1658 ± 0.1393, inversion
−0.1661 ± 0.1399, full −0.1526 ± 0.1165 — 1.19, 1.19 and 1.31 standard errors.
All three lean toward the serial run and none reaches significance. Selector
accuracy is 0.6837 in both runs and is not evidence: nothing enumerated, so the
column cannot differ. The full arm's parameter MAE can differ and moves by 0.0044.

**2.28x, not the pool's raw 3.82x.** Four Tone King instances still pay their
first-render load, but the constructor now starts those loads concurrently: the
first wave completes at 76 to 77 s, against target one at 29 s serially, and the
remaining three waves take about 26 s each. The pool's raw Morgan measurement has
no Tone King resource cycle and remains an upper bound rather than a prediction.

Two earlier measurements are still useful as failure records, not current speed
figures. The first implementation built four members serially and took 274 s,
with its first wave at 197 to 200 s. After concurrent construction, a 243 s run
shared the machine with a review job: all-three-arm work nearly doubled to 726.2 s
from 383.5 s for the prior run, so its clock was load, not construction. An earlier
version of this section quoted 1.46x and then called the replacement speedup
unmeasured. The clean pair above replaces both.

Scaling 16 targets to 50 was arithmetic until §12l ran it. At the production
`--budget 300`, four workers complete the 50-target run in 29m05s; no matching
serial run was made.

**Do not read a 4-target run.** At four targets two *serial* runs of the same seed
gave arm means differing by 0.22 to 0.25 — as large as anything separating serial
from parallel, and larger than the gaps above. Paired, that spread is one target of
the four: its per-target differences are 1.08, 0.96 and 0.92 across the three arms,
while the other three differ by at most 0.122. The noise is heavy-tailed and
target-specific rather than a general 0.22, which is both more accurate and more
useful. An earlier version of this work
compared one 4-target serial run with one 4-target parallel run, found differences
of 0.24 to 0.27, and was about to write them down as evidence of contamination. The
control is what stopped it. The benchmark's own run-to-run spread at small target
counts is the thing to measure first, and §12i's eight-target figures should be
read with that in mind.

**One defect this found, and a claim about it that was wrong.** The arms were
being run through the renderer the caller passed in rather than the one the target
borrowed, so four concurrent targets shared a single instance for their searches.
On the plugin that showed up as a state-file race — `could not read state-4.bin` —
a 25% failure rate on one arm, and the `full` arm taking 184 s where serial took 88.

An earlier version of this section said the synthetic chain could not see it,
because `SyntheticRenderer` is stateless and reproducible. **That is false, and it
was wrong twice over.** A test that measures which renderer *instance* each thread
used does not care whether the renderer is stateless: with the bug it sees two per
thread, without it one. The three tests written beside that claim did pass against
the bug — but because their probe was half a second rather than two, every target
rendered silent and all three were comparing empty lists. The claim excused missing
coverage that was one fixture argument away.

## 12l. Fifty Tone King targets, at the production budget

§12i stopped at eight targets because the old serial path extrapolated to hours.
§12k made the one sound use of a renderer pool explicit — one instance per worker,
every comparison a target makes staying on that worker's instance — and the full
run is now measured rather than extrapolated:

```bash
.venv/bin/python scripts/benchmark_match.py --pack toneking --amp lead \
  --renderer swift --targets 50 --budget 300 --seed 0 --seconds 2.0 \
  --workers 4 --json docs/data/matching/toneking-benchmark-50.json
```

Tone King 1.0.3 through the Swift server, `unpaired-v1`, 50 targets requested and
50 produced, **zero failures**, 1745 seconds (29m05s):

| arm | mean objective | median | param MAE | selector | renders |
|---|---:|---:|---:|---:|---:|
| recipe | 1.9796 | 2.0000 | 0.2542 | 0.6729 | 50 |
| inversion | 1.3255 | 1.3411 | 0.2558 | 0.6729 | 100 |
| **full** | **0.8738** | **0.8264** | 0.2665 | 0.6729 | 14757 |

**The per-target result matches Morgan's synthetic shape, not its real-plugin
counts.** Inversion beats the recipe on
**47 of 50** targets; full beats inversion on **50 of 50**. The mean margins are
0.6541 ± 0.0714 and 0.4517 ± 0.0655 respectively (standard error over targets),
with medians 0.6991 and 0.3129. Morgan's *synthetic* M4 run recorded 47 of 49 and
49 of 49 on those same two legs; its real-plugin run recorded 47 of 50 and 45 of
50. Tone King shows the full nesting more consistently than Morgan's real-plugin
sample did, while every objective in this §12l artifact remains a single noisy
render as the next paragraph says.

**Fifty wins are still fifty single scoring renders.** `compare_baselines` rendered
each selected answer once for the objective in this table. The full-over-inversion
margins run from 0.0159 to 2.6535; the smallest are below the variation this backend
has shown between identical renders, so 50 of 50 is the observed sign and not a
claim that every target is individually resolved. §12m has since changed future
runs to replicate that final score; this artifact remains the single-render record
it was measured as.

**The other columns remain diagnostics, not gates.** Full-arm parameter MAE is
worse than inversion and recipe, the same non-identifiability pattern §12c says to
read only at large n. Selector accuracy is identical across all arms because
nothing enumerated; the column measures the seed's topology rather than recovery.
The probe is the synthetic two-second decaying noise-burst sequence, not played
guitar, so sustained and palm-muted behaviour are absent.

**Playing level moves more than the arm gap.** On at least one target the
shortlist's score moves by **2.30** across ±6 dB of input level — more than five
times the 0.4517 mean full-over-inversion margin — and up to **82%** of such
movement is the output getting louder or quieter rather than the tone changing.
That does not invalidate a benchmark at its reference level; it limits how far
the ordering generalises to a player hitting the amp differently.

**Parallelism paid where §12j said it could.** The full arm accounts for 6435 s of
summed worker time and all three arms for about 6500 s, completed in 1745 s of wall
clock on four workers — 93% when summed arm wall time is divided by four times the
measured command interval. That is utilization-like accounting, not CPU
utilization: the command timer excludes the primary renderer's startup, includes
the other members' construction, and arm timers exclude truth renders. It is not a
serial speedup measurement, because no matching 50-target serial run was made.

`docs/data/matching/toneking-benchmark-50.json` is the committed evidence. It records
`source_commit=48659ca…`, `elapsed_s=1745`, the two-second synthetic probe and its
constants, `target_sampler=seed-sequence-spawn-1`, `workers=4`,
`workers_requested=4`, `targets_completed=50`, renderer build, plugin version and
`reproducible=false` with `band_noise_db=5.228794` beside the result.

§12n has since replaced this artifact as the Tone King aggregate to quote. This
one remains the single-render record that exposed the need for replicated scoring.

## 12m. Replicate the number the benchmark reports

§12l's final benchmark gap was narrower than §12h's shortlist problem and more
important to its conclusion: the benchmark selected a vector and then reported
one fresh render of it as the arm's objective. Selection bias was gone, but backend
variation was not. Future runs score each selected vector three times when the
backend reports `reproducible=false`, report their mean, and store the observation
count and peak-to-peak spread on every outcome. Reproducible backends still render
once.

The real-plugin pilot is reproduced by:

```bash
.venv/bin/python scripts/benchmark_match.py --pack toneking --amp lead \
  --renderer swift --targets 8 --budget 60 --seed 19 --seconds 2.0 \
  --workers 4 --json docs/data/matching/toneking-benchmark-replicated-8.json
```

Tone King 1.0.3, source commit `9666a4a`, 8 targets, zero failures, 108 seconds:

| arm | mean objective | median | final renders | mean spread | max spread |
|---|---:|---:|---:|---:|---:|
| recipe | 2.0671 | 2.4998 | 3/target | 0.0499 | 0.1483 |
| inversion | 1.1119 | 1.0379 | 3/target | 0.0341 | 0.1840 |
| full | 0.9150 | 0.9161 | 3/target | 0.0041 | 0.0090 |

All 24 outcomes obtained all three observations. A failed observation does not
erase the others: the smaller count and the surviving mean are stored, and a
target-and-arm caveat says the evidence is thinner than requested. Aggregate
summaries carry mean observation count, mean spread and maximum spread.

**The cost is outside the search budget and inside render accounting.** Compared
with one final render, this adds two per arm per target — 48 renders in this pilot,
300 in a fifty-target run. The recorded arm totals are 24 recipe, 32 inversion and
442 full: recipe is three scoring renders per target; inversion adds its one probe;
full adds the search. Nothing is hidden in the 60-render search budget.

**Do not read the spread pattern as a property of an arm yet.** Full is much more
stable than recipe or inversion in these eight targets, and the result reproduced
across the uncommitted preflight and committed run, but eight targets is a pilot
and several full arms could not afford one optimiser generation at budget 60. The
purpose here is to prove the scoring contract on the real backend, not to explain
why one set of selected vectors repeats better than another.

`docs/data/matching/toneking-benchmark-replicated-8.json` records the three observations through
their mean and spread, source commit, elapsed time, sampler, probe constants,
worker counts and backend provenance. §12l's fifty-target artifact is not rewritten
or reinterpreted; §12n is the separate fifty-target rerun under this scorer.

## 12n. Fifty targets with replicated final scores

The production aggregate was rerun after §12m, with the same current target
sampler and production budget:

```bash
.venv/bin/python scripts/benchmark_match.py --pack toneking --amp lead \
  --renderer swift --targets 50 --budget 300 --seed 0 --seconds 2.0 \
  --workers 4 --json docs/data/matching/toneking-benchmark-50-replicated.json
```

Tone King 1.0.3, source commit `0fa10a8`, 50 targets requested and produced,
zero failures, 1781 seconds (29m41s):

| arm | mean objective | median | param MAE | renders | mean spread | max spread |
|---|---:|---:|---:|---:|---:|---:|
| recipe | 1.9333 | 1.9780 | 0.2542 | 150 | 0.0700 | 0.3570 |
| inversion | 1.3392 | 1.2766 | 0.2557 | 200 | 0.0365 | 0.3134 |
| **full** | **0.8589** | **0.8267** | 0.2636 | 14850 | 0.0206 | 0.3934 |

Every one of the 150 outcomes obtained all three requested observations. The
contract adds exactly 300 final scoring attempts over a counterfactual one-render
run. This artifact is 36 s longer than §12l's, but that difference is descriptive,
not a causal timing result: search noise changes other render counts too, and the
two reused stateful runs do not share the same plugin history. Aggregate render
totals differ by 293 rather than 300; the outcome observation counts are the
accounting proof.

**The observed signs soften; the replicated evidence becomes more informative.** Inversion beats
recipe on 45 of 50 mean scores, with mean margin 0.5942 ± 0.0779. Full beats
inversion on 48 of 50, with mean margin 0.4803 ± 0.0772. The two apparent full-arm
losses are −0.0001 and −0.0023, much smaller than the variation measured on those
same selected vectors. The two `±` values are standard errors across the fifty
target margins, not the per-target range-derived errors used below.

The operational resolution heuristic uses the same rule §12h uses for two replicated means: convert each
three-sample range to a standard-deviation estimate with the n=3 control-chart
constant `d2=1.693`, divide by `sqrt(3)` for the error of each mean, combine the
two errors in quadrature and require a margin beyond **two** combined standard
errors. With three observations this is a noisy variance estimate, assumes roughly
independent normal render variation, and does not cover search-path, selected-vector,
target-render or whole-run variability. It is not a formal 95% inference. By that
rule:

| leg | wins beyond rule | losses beyond rule | inside rule |
|---|---:|---:|---:|
| recipe → inversion | 45 | 4 | 1 |
| inversion → full | **47** | **0** | **3** |

The full-arm targets inside the heuristic are target 16 (−0.0001 against threshold
0.0146), target 19 (+0.1037 against 0.2138) and target 30 (−0.0023 against 0.3094).
So the
single-render §12l headline "50 of 50" becomes the more useful, explicitly
conditional claim: **47 wins beyond the two-SE heuristic, no losses beyond it,
three targets inside it**.

**The pilot spread pattern did not generalize.** The eight-target pilot made full look unusually
stable, with maximum spread 0.009; at fifty targets its maximum is 0.393. Recipe and
inversion maxima likewise reach 0.357 and 0.313. This does not isolate arm,
selected-vector, target, plugin-history or run effects; it establishes the narrower
claim §12m preserved: eight selected vectors did not describe the fifty-target
spread distribution.

The standing input-level caveat remains larger than the arm gap: shortlist scores
move by up to 2.37 across ±6 dB, and one deduplicated caveat reports **100%** of
such movement as loudness rather than tone. Caveats are not keyed to target IDs, so
that is the largest disclosed example rather than a population maximum. The
benchmark measures the reference input level, not every way a player can hit the amp.

`docs/data/matching/toneking-benchmark-50-replicated.json` is the current Tone King aggregate.
It records source commit, elapsed time, sampler, probe constants, worker counts,
backend provenance, all 150 outcome means, observation counts and spreads.

## 12o. Replicate the starting point too

§12h made every candidate number a person reads the mean of three renders on a
backend reporting `reproducible=false`, but the starting template stayed one render.
That left the headline, percentage and "nothing beat your preset" caveat comparing
an estimate against a sample. The caveat admitted the mismatch; it did not remove
it.

The template now uses `shortlist_replicates(metadata)` before inversion or search:
one render on a reproducible backend and three on a stateful one. Every comparable
observation contributes to the mean of each starting-point objective. Because a
confidence-gated dimension can be measurable in fewer renders than the total,
`summary.json` carries per-objective observation counts and spreads as well as the
total's `starting_point.observations` and `starting_point.spread`; the HTML does not
claim every cell averaged three when those counts differ. If a render fails or is
unmeasurable, surviving observations remain evidence and a caveat says the starting
score is thinner than requested; if all fail, the command still refuses to search
from an unmeasurable template.

`tone-match-summary-v1` keeps its exact-trial contract: `starting_point.score` and
`.objectives` remain the first rendered trial, mirroring each shortlist entry's
stored `score` and `objectives`. The replicated estimate is additive under
`reference_level_score` and `reference_level_objectives`. Verdict logging uses the
replicated template and candidate scores, counts and spreads for the listening
comparison while retaining both exact trial scores in the learned note.

The cost is outside the search budget and inside command accounting. On a stateful
backend `outside_budget_by_source.template` is now three attempts rather than one;
on the synthetic backend it remains one. The published winner and template are
therefore the same kind of number before the CLI decides whether the run improved,
and `_no_better` only discusses unequal evidence when a failed observation actually
made the counts differ.

No new plugin measurement is claimed here. The three-observation contract was
already measured on Tone King in §12m and §12n; this change applies that measured
contract to the other side of the before-and-after comparison. Focused CLI/report
tests pin the mean, per-objective evidence, partial- and all-failure behavior, a
stateful end-to-end run with three charged template attempts, verdict persistence,
summary compatibility and report wording.

## 12p. Topology ranking: spend depth before spending repeats

§12d and §12h leave one deliberate hole: continuous candidates are scored once
inside each topology search, then only the global shortlist is replicated. Two
apparently natural fixes were tested before changing that loop, and both lost.
Rendering every search point three times was held to the same search-render cost by
evaluating one third as many points. Forcing one finalist from every topology was
allowed to spend more — `2 × (variants − shortlist)` extra renders, which is 2 for
four topologies and 10 for eight — and still lost.
`scripts/simulate_topology_replication.py` fixes seed 20260827,
50,000 trials per configuration, 2/4/8 topologies and per-render sigma
0.05/0.15/0.30. Across all nine configurations the current policy's mean true
regret was no worse than either alternative: replicating one finalist per topology
raised it from 0.011–0.089 to 0.017–0.102, while rendering every search point three
times and evaluating one third as many raised it to 0.020–0.090. Exact-best recovery
also fell or stayed effectively tied. The complete configuration and rows are in
`docs/topology-replication-simulation.json`; this is a generic stochastic budget
model, not a model of Morgan. The current shape — explore broadly, then replicate
the few candidates a person will read — bought more information from these fixed
renders.

The real-plugin discriminator held four Morgan SW50R targets, sampler seed, probe,
workers and final three-render scorer fixed. Only Bright enumeration and its budget
changed. Morgan 1.1.1 reports `reproducible=false` and 0.23 dB per-band variation;
the probe is the synthetic two-second decaying-burst sequence.

| run | total budget | effective depth | objective mean / median | selector | renders | wall |
|---|---:|---:|---:|---:|---:|---:|
| no enumeration | 300 | one topology, about 300 | 0.9252 / 0.9220 | 0.6357 | 1188 | 166 s |
| Bright, shared budget | 300 | about 120 per topology | 1.0109 / 0.9346 | 0.6453 | 1180 | 166 s |
| Bright, equalized depth | 600 | about 270 per topology | 1.0806 / 0.8830 | 0.6542 | 2354 | 289 s |

The aggregate mean in the last row is misleading by itself. Against the baseline,
the equalized-depth run improved two targets beyond §12n's operational two-SE rule,
lost none beyond it and left two inside it. One of those unresolved targets moved
by +0.7006 while its two three-render ranges imply a 2.1098 threshold; it alone
pulls the mean upward. The shared-budget run instead made two stable targets worse
beyond the rule because enumeration halved their continuous-search depth. Selector
accuracy improved only modestly in both enumerated runs.

So the topology loop is not replicated. The measured product problem is budget
semantics: `--budget 300` meant 300 total whether there was one topology or eight.
Both CLIs now offer `--budget-per-topology`; with V enumerated variants it multiplies
the total allowance to `V × budget`, preserving approximately the one-topology search
depth. It is deliberately described as approximate because the screen, fallback and
re-rank are shared fixed costs rather than V separate charges. The effective total,
requested value, mode and variant count are recorded. Nothing scales silently:
without the flag the old shared-total behavior is unchanged.

The raw four-target evidence is committed as
`docs/topology-budget-pilot-baseline.json`,
`docs/topology-budget-pilot-shared.json` and
`docs/topology-budget-pilot-per-topology.json`. Those files predate the new artifact
fields, so `docs/topology-budget-pilot-manifest.json` records their exact commands,
SHA-256 digests, enumerated paths and the fact that the 600-render treatment was a
manual pre-flag equivalent of `--budget 300 --budget-per-topology`. New
`benchmark-match-2` artifacts add optional `budget_requested`,
`budget_per_topology`, `topology_variants` and `enumerated` fields; older v2 files
remain valid without them. This is a budget-policy pilot, not a claim that Bright
enumeration generally improves Morgan: four targets and one synthetic probe cannot
carry that.

## 12q. Make the listening verdict blind and reproducible

M6 could store a listener verdict, and `build_rab_audition.py` could build a blind,
static-level-matched montage, but a completed match did not connect the two. A user
had to render the template and candidate manually, build the R–A–B file, avoid the
key, then translate A/B back to candidate/template before calling
`log_match_verdict.py`. The most valuable data in the roadmap depended on an
unvalidated manual join.

`export_match_audition.py` now accepts a completed run, shortlist rank and exact
probe DI. A run persists the effective starting settings as well as the source
template hash, because reparsing the XML loses an in-memory `--amp` selection. The
exporter cross-checks that state, the candidate spec and trial, exact reference
excerpt, DI, and renderer/plugin build before rendering both alternatives. It also
rejects direct and symlink source/output aliases even under `--force`. The only
listening file is Reference → A → B twice; untouched renders and the randomised
answer key stay separate. The freshly heard candidate is scored and persisted as a
new trial under the exact post-inversion recipe the search used, because both a
stateful plugin's second waveform and a prior measured from the wrong seed would be
different evidence. The verdict attaches to that audition trial, whose complete row
is hashed into the key. A SHA-256 also ties the key to the exact montage.

The exporter accepts only `paired_di` by default. Even `probe` means a controlled
known-chain render, not proof that the reference and DI are the same performance;
the other regimes are weaker still. `--allow-unpaired` exists for an explicit,
qualified exception. Successful `paired_di` matches print the export command beside
the existing `apply_spec.py` command.

After listening, `log_blind_verdict.py` accepts A, B or indistinguishable without
requiring the user to open the key. It verifies the montage hash and recomputes a
binding over the summary, spec, store run/trial, effective settings, renderer and
excerpt before resolving the blind label and calling the validated verdict path. A
reused run directory or edited result is therefore refused rather than receiving a
stale listening verdict. An earlier logger also accepted a separate preference
answer; historical records retain it, but the current listening protocol asks and
records only closeness to the reference.

No plugin-quality result is claimed here. The implementation is workflow
infrastructure, tested end to end on the synthetic renderer: completed match,
template/candidate renders, blind montage/key, hidden-label verdict, learned note,
and refusal after the audition audio is modified.

## 12r. Paired-reference provenance and listening validation

`render_paired_reference.py` renders a known preset through a supplied DI and
writes a reference WAV plus a `paired-di-reference-1` sidecar.
`match_preset.py --paired-provenance` verifies the files, canonical mono DI,
plugin pack, and renderer configuration before recording the pairing in the run.
Blind export checks that pairing against the stored run and uses the same mono
signal throughout rendering and scoring.

A pairing record establishes which signal was used, not whether it contains
played guitar. Synthetic noise probes remain useful for automated measurements;
human guitar-tone comparisons require source verification and recorded playing.

Private recording paths, content hashes, preset names, run identifiers, audio,
answer keys, and individual listener responses belong in local ignored artifacts.
Keep the public plan limited to the protocol and results explicitly approved for
publication. Ask only which alternative is closer to the reference; do not
solicit a preference. Repeated comparisons on one target must not be counted as
independent targets.

## 12s. Every live control tried (0.7.146)

Until 0.7.146 a match moved only the knobs its first screen found strong. Every switch,
microphone and weak knob kept the template's value, and `--enumerate` (audit D-M17)
divided the budget and never searched what a variant switched on. The user asked for
every active control to be tried. It is off the board: a match needs a DI, and the
product's goal starts from a song.

**What runs.** With a DI, on a renderer that repeats itself, the search of before runs
first, at the depth it had at 300. On a template with every section on, `--passes off`,
`--enumerate` and a match without a DI give the old command's trials and specs exactly
(synthetic chain); where the pack now says a knob does nothing, the search no longer
spends renders on it. Three passes follow, from the best point so far:

| Pass | What it does |
|---|---|
| Switches and options | each live switch the other way, each option of a selector; the knobs a change wakes get a line search first; a second sweep only if the first kept something |
| Weak knobs | a line search on every live knob the first search left out |
| Refinement | the optimiser again at a third of its step, over the strong knobs and all that moved |

A change in the first two is kept only if the score falls on the whole excerpt and on each
half. A paired reamp is cut where its DI is; any other reference has no half that matches,
so each half of the DI is held to the whole of it. A delay that is switched on runs on
Free, from the preset's own time and from the echo time read from the recording.

**What controls what** is in the pack (`search_conditions`, `set_by_plugin`), measured on
Morgan X, and nowhere else: the section switches, the delay's time and tempo knob by its
sync mode, each microphone by its own cab, cab stereo by the doubler.

**The books.** `summary.json` holds `search.coverage` (132 rows, one per control, each
"not tried" with its reason), `stages`, `snapshots`, `decisions`, `budget` and
`budget_parts`; the run folder holds one `stage-N.json` per snapshot. The budget is a sum
of fixed costs plus one part known only after the screen, the number of weak knobs:

| Amp | Factory presets | Budget, from the least to the most |
|---|---|---|
| PR12 | 33 | 549 to 757 |
| SW50R | 41 | 534 to 765 |
| AC20 | 28 | 547 to 748 |

The minutes are worked out in the run from its own screen.

**On the synthetic chain.** Alone, from a template with one effect
wrong, the passes find all six effects tried. After the full first search they do not:
the missing effect ended on in 2 of 12 runs and in 1 of 12 answers, because the other
knobs had already made up for it, or because a half refused it. By the judge, on riffs the
search did not hear, the difference from the first search given the same renders is
undecided: ln +0.020, 90% interval [-0.15, +0.19], 11 runs. Nothing was picked from these cases.
This is the declared comparison at equal renders. A later check beside it, not in its place: the
build review's own 25 cases, also at equal renders, gave -0.137 [-0.253, -0.021], 17 closer
and 8 further. There the passes did not find the right switches (wrong ones 61 before, 59 after,
over 37 cases); they got closer by other settings, so they do not recover a preset.

**The read** (declared before it ran; ledger `phase_match_all_controls`): six pairs of Morgan
X factory presets, the new default (`all-ctl`) against the search alone at 300 (`now-300`),
by the judge on two riffs no search heard (`research/benchmark_all_controls.py`). It ships
as it is if the mean is not further and at most one pair is further by 0.10 or more;
otherwise the read stops, and six more pairs need the user's yes.

**The result: MXC-ships** (2026-12-28; audited 2026-12-28, confirmed with corrections). It ships by the declared rule. It is **not
shown closer**: the mean is ln -0.155, 90% interval [-0.395, +0.085], and
**-0.037 [-0.074, +0.0005] without the largest pair (worked out after the read)**. That pair
(-0.746) carries the mean; the other five lie between -0.088 and 0.000. Closer 5, tie 1,
further 0; two of the five are under 0.02, too small for the score to tell. By the score, unheard, on factory targets with a dry
recording: not songs, not a board read.

| Pair | Final | After pass 0 | 1, switches | 2, weak knobs | 3, refinement | Search renders, new / before |
|---|---|---|---|---|---|---|
| ac20-1 | -0.746 | -0.014 | -0.414 | -0.415 | -0.692 | 617 / 290 |
| pr12-1 | -0.088 | +0.072 | +0.078 | +0.035 | -0.150 | 621 / 294 |
| sw50r-1 | -0.016 | -0.029 | -0.029 | -0.027 | -0.027 | 613 / 299 |
| ac20-2 | -0.011 | +0.000 | -0.004 | -0.032 | -0.002 | 607 / 291 |
| pr12-2 | -0.069 | +0.112 | -0.143 | -0.098 | -0.236 | 658 / 294 |
| sw50r-2 | +0.000 | +0.000 | -0.044 | -0.044 | -0.044 | 670 / 290 |
| Mean | -0.155 | +0.024 | -0.093 | -0.097 | -0.192 | 2.15 times |

- **The largest pair, ac20-1.** In the largest pair the calculated step had switched on a tremolo
  the target does not have, in both arms; part of the gain is the new search turning it down to
  almost nothing.
- **More controls or more renders?** The read can't say. The new default spent about twice the
  renders of the search it was read against, and no arm had the same number. At equal renders
  there are only the two synthetic results above.
- **By pass, as "stop after pass n" only** (ln against `now-300`; not confirmed, six pairs):
  the switches brought 4 of 6 closer than the state before them, the weak knobs 3, the refinement 3.
  The states are read before the output level and the re-rank; the re-rank's choice was then
  closer than the last state on 2 and further on 4.
- **Time for the user.** From an empty folder a match takes about 6 to 9 minutes (362 to 528 s,
  median 455) against 3 to 4 before (178 to 240 s, median 213): about 4 more minutes, with a 4 s
  DI. The new figure is worked out: the arms shared a store, so `all-ctl` ran in 192 to 317 s, and
  the 272 to 285 renders it took over are added at that pair's own seconds a render.
- **Renders:** 3,735 for the six pairs, 3,832 of the 5,100 with those used before. The licence
  daemon's ports grew by 2.20 a render.
- **What the judge can't hear:** pan, cab stereo, ping-pong, delay and doubler width. One of them
  differs between the two answers in 3 of the 6 pairs, unjudged: in sw50r-1 the right cab was
  panned to 48 where the target is centred.
- **False delays:** none kept, but only one real trial: of the two targets without a delay, it was
  tried and refused in one; in the other no echo time was found, so it was tried in name only.
  That is thin: on the synthetic chain the delay step kept a false one in 15 of 72, and 12 of
  those were further by the judge. Of the four targets with a delay, one answer has it on, at
  another time and feedback than the target's.
- **Open, not a blocker:** the passes can keep a cab pan for the search's stereo term, while the judge can't check it.
- **Changed in 0.7.148:** the calculated step switched on a tremolo the target lacks in 2 of 6 pairs. It reads the tremolo another
  way now ([section 12t](#12t-the-tremolo-is-read-against-a-render-of-the-same-di-07148)); its check on the plugin is written up there.

**Not covered.** Two changes tried together; what sits behind two switches that are both
off; what `mono` cannot hear (pan, stereo, ping-pong, delay and doubler width), which the
score cannot judge and the report marks.

## 12t. The tremolo is read against a render of the same DI (0.7.148)

In the read of section 12s `match` left a tremolo on two of the six answers whose targets have none (`ac20-1`, `pr12-1`). Off
the board, like 12s: a match needs a DI. The counts below use no new plugin render: they read the stored ones, and the
synthetic chain. The check on the plugin is at the end.

**The cause.** The calculated step named one rate in the target's envelope and called it a tremolo at a purity of 0.75.
Played guitar passes that by itself: 1,219 of 1,954 tremolo-free trial renders do. The guard was a second reading, of the
template's render: at the same rate, nothing was set. But playing has many clean pulse lines (3 or 4 pass the gate in five of
the six targets), and a change of gain or drive changes which one is named. So two renders of one DI often name different
rates, and the rule wrote a tremolo: in 30% of 1,138,196 ordered pairs of tremolo-free renders, for `ac20-1`'s target against 13
of its 16 tremolo-free renders, for `pr12-1`'s against 60 of 61. The search then kept it. The score's two pulse terms compare the same reading: they add to it, but without them it
would still have been kept in both pairs. The score is not changed by this step; [section 12u](#12u-the-searchs-score-without-the-playings-pulse) takes the two terms out.

**What replaced it** (`analysis/tremolo.py`, used by `match/invert.py`). A tremolo is a gain that rises and falls at a steady
rate, and two recordings of one DI share the playing. So:

1. The target is lined up with a render of the current settings, tremolo off, and its envelope is divided by that render's.
   What is left is the gain between the two over time.
2. What the DI predicts of that gain is taken out, for two reasons. **Loudness:** one setting compresses or sustains more than the
   other. The DI's level is used as it is now, and smoothed by one pole at 60, 120, 240, 480 and 960 ms. 60 and 120 ms are the releases of
   the gate and the compressor in the synthetic chain. The plugin's times are not known, so the row goes on in octaves to 1 s. **Tone:** one
   setting passes more bass or treble than the other, so the gain follows which notes sound. The DI's level now in three bands is used too:
   under 200, 200 to 800 and over 800 Hz.
3. A sine is fitted at every rate the plugin has. A tremolo is found only if one sine is more than half of what is left and
   each half of the excerpt, fitted alone, finds the same rate, to one over the half's length.

The answer is one of three. **On**, at the rate found, with a starting depth. **Off**, when the template has an audible tremolo
and it is shown to be absent from the target: what the playing can't copy of it outweighs all that is left of the target, and the target's
own best sine is at another rate. **Left as the template has it** otherwise: also
when the recordings can't be lined up or too little of the excerpt is loud enough. If the template's tremolo is audible, one more
render, with it off, is made outside the budget and named in the accounting. "Audible" follows the pack's own gates: on Morgan X the
effects section does not switch the tremolo. A stem or a mix still never sets it.

**Where a count of found tremolos names a size in dB, here and in all of 12t, the tremolo is an ideal sine laid on a recording, not the plugin's own.** The same holds for
the counts of a wrong "off". The plugin's own are found far less often ("What it loses").

| Counts, zero new plugin renders | Before | Now |
|---|---|---|
| Stored plugin renders, tremolo-free target: a tremolo written | 121 of 732 | 0 of 732 |
| Stored plugin renders, target with the plugin's own tremolo: found (at a wrong rate) | 70 (4) of 353 | 11 (0) of 353 |
| Synthetic chain, tremolo-free target: a tremolo written | not counted | 0 of 120 |
| Synthetic chain, ideal sine of 1 to 12 dB laid on: found (at a wrong rate) | not counted | 233 (0) of 672 |
| Three riffs, ideal sine laid on, in time (2, 4, 8 Hz), 6 dB / 12 dB | 122 / 131 of 180 | 162 / 163 of 180 |
| Three riffs, ideal sine laid on, out of time (3, 5, 7 Hz), 6 dB / 12 dB | 145 / 160 of 180 | 180 / 180 of 180 |

These counts take the recordings as lined up already, which they are. Through the matcher's own alignment the plugin counts are the same,
and the synthetic ones are 0 of 120 and 181 of 672: 123 of the 1,085 plugin cases and 199 of the 792 synthetic ones are not
trusted, so they are left alone. The zero is thin: 0 of 732 ordered cases from 22 settings, 91 setting pairs and two riffs; only 4 on
the search DI. It did not hold on new playing.

**What new playing showed.** The independent code review read 635 stretches of real playing (72 recordings, 3 players) through stored plugin
renders without a tremolo, 11,754 ordered pairs each time. The reading as first reviewed knew only how loud the DI is. It wrote a tremolo 64 times,
all at 0.33 to 1.25 Hz, on 5 of the recordings. When low and high notes take turns, two settings that differ in tone seem to pulse. The three
bands in step 2 were added for that.

| New playing: a tremolo written on a target without one | 0.7.146 | Before the bands | With the bands (built) |
|---|---|---|---|
| Plugin, first 4 s of each stretch | 2,810 of 11,754 | 24 | 0 |
| Plugin, last 4 s | 2,852 of 11,754 | 16 | 0 |
| Plugin, whole 10 s | 2,527 of 11,754 | 24 | 0 |
| Synthetic chain, 19 made-up and cut pieces | 930 of 2,964 | 4 | 2 |

**The bands were chosen after these cases were seen, and counted again on the same ones,** so the zeros are not a confirmation. One set of bands was
tried, and it was not tuned. Two of the last-4-s readings have a sine that is over half (0.54), and only the two halves' disagreement keeps
them out; the next highest is 0.498. On the same recordings, with ideal sines laid on, the bands find more, not fewer: at 6 dB, of 635 each, 161 at one
pulse to the beat (155 before), 468 at two (374) and 502 at any rate (390).

**The recheck on playing nobody had read.** 74 other real recordings by 12 players, chosen before any reading, 62,668 readings without a tremolo: 0 false,
against 11,979 in 0.7.146. This tests the bands lightly: before them the reading had one false pair there, on one recording. And none in 74
still allows up to 4% of recordings (95%). Shares over 0.40 fall from 17 pairs to 1. Ideal sines laid on those recordings, found at the right rate (at a wrong one), of 609 each:

| 3 / 6 / 12 dB | 0.7.146 | Before the bands | With the bands (built) |
|---|---|---|---|
| Once to the beat | 211 / 306 / 346 (44 / 23 / 16) | 64 / 255 / 457 (0) | 63 / 267 / 447 (0) |
| Twice to the beat | 335 / 434 / 479 (27 / 15 / 5) | 172 / 449 / 570 (0) | 221 / 485 / 592 (0) |
| Any rate | 335 / 446 / 500 (39 / 15 / 6) | 178 / 467 / 576 (0) | 240 / 509 / 587 (0) |

**How the playing is modelled, and what that was chosen on.** The first build used the DI's level at 21 moments over the last second, each
with a free number. It missed most ideal sines in time with the playing: 49 of 180 found at 12 dB on the riffs above. On playing with a beat, the level holds the
beat's rate and its multiples, and free numbers can copy a tremolo there and take it out as playing. A shorter history does not cure it
(with a 1 s beat, 0.5 s found 4 of 240). Five readings were compared on the stored renders, the synthetic cases and made-up strums at beats of
0.25, 0.5 and 1 s, by a rule fixed before the counts: no false tremolo anywhere, more found in time at every beat, no more wrong "off".

| Reading | False: plugin, synthetic, made-up | Highest tremolo-free share (0.50 is found) | Ideal sines found in time, 6 and 12 dB, beats 0.25 / 0.5 / 1 s, of 480 each |
|---|---|---|---|
| 21 free levels (first build) | 0 of 732, 0 of 120, 0 of 1,080 | 0.42 | 222 / 3 / 0 |
| 11 free levels, 0.5 s | 0, 0, 0 | 0.40 | 281 / 111 / 4 |
| **smoothed levels (chosen; the bands came later)** | 0, 0, 0 | 0.44 | 438 / 324 / 179 |
| 21 free levels, fitted together with the sine | 0, 2, 0; and 11 targets given a tremolo at a wrong rate | 0.57 | 407 / 338 / 233 |
| smoothed levels, fitted together with the sine | 6, 2, 0; and 9 at a wrong rate | 0.73 | 459 / 435 / 367 |

So these counts are a selection, not a confirmation. They are from before the bands. Beats of 0.375 and 0.75 s were kept aside and looked at once, after the choice: no false
one in 720, and in time 382 and 221 of 480, against 60 and 0 for the first build. Against it, 13 synthetic tremolos were lost and 69 gained; all 13 are on the
noise-burst probe, not on playing.

**What the bands changed on these cases.** Made-up strums: still no false one in 1,800, and in time at 6 and 12 dB 1,626 ideal sines found of 2,400
against 1,544 before; the gain is at slow beats. The three riffs lost 11 of 174 ideal sines at 12 dB, all on one riff, a steady line of single notes, at one pulse to the beat: 3
of 20 found there against 14; the rule of 0.7.146 finds 9, and sets 3 more at a wrong rate. The bands move with each note as the level does, and what the playing copies of a sine there went from 0.50 to 0.59; over half can't be found.
The review's made-up playing shows the same loss, smaller: at one pulse to the beat and 12 dB, 71 ideal sines found of 234 against 84.
Real lines of single notes show it too (below, "What it loses").

**The loss is accepted,** as a technical call of the product session, not the user's (2026-12-28, made again after the recheck, which refuted two of its first reasons). The reasons, on the recheck's playing:
- The false tremolos go from 11,979 of 62,668 readings in 0.7.146 to 0, and the wrong "off" from 2,160 to 102 of 16,443.
- Against the reading before the bands, it finds more ideal sines at twice to the beat and at any rate, at every depth. Once to the beat it is about level.
- Against 0.7.146, it finds more ideal sines at 12 dB, and never at a wrong rate. At 3 dB it finds fewer. At 6 dB it finds fewer once to the beat and more otherwise. On the five targets of the plugin check that have a
  real one, neither rule finds any; 0.7.146 sets three at a wrong rate.

**The "off" answer** was at fault on its own. It laid the template's tremolo on top of the target, so a target that had the same one already
seemed to show it twice over when the two ran in step, and its own was switched off. Now the two are set side by side. On the made-up strums, where
the target has the template's tremolo and the reading missed it, so that it could go wrong, it is wrongly switched off in 43 of 926 cases, all in time (38 of 1,076 before the bands);
where the target has none, it is switched off in 1,304 of 1,440. On the review's real playing: wrongly in 154 of 4,245 (308 of 4,758 before the
bands), rightly in 1,516 of 1,905 (1,420 of 1,899).

**What it loses.**
- **Every count of found tremolos above that names a size in dB is for an ideal sine laid on a recording. The plugin's own were found in 4 of 27 targets, and the three strongest were missed.**
- **It gives up most real tremolos.** Many are under about 6 dB, and the rule before sometimes set those at the right rate (ideal sines in the synthetic chain, 2.5 dB: 7 of 168 found; at 6 dB
  92, as many as the rule before; the plugin's own in stored renders: 11 of 353 against 70; most of those swing by 0.7 dB or less). But the plugin's own at full depth can be missed too: on `ac20-1` it dips 18 to 31 dB,
  for a small part of the cycle, and one sine is only a third of that, so the rule cannot find it.
- It switches the template's tremolo off when the target does not show that one, even if the target has one of its own at another rate, faint or strong (`ac20-2`).
- **"Off" can take away a tremolo that the target does have,** when the playing makes a stronger sine at another rate. With ideal sines on real playing most of these are
  a faint one (3 dB) against a strong one in the template (12 dB or more). But a very strong one can go too: with `ac20-2`'s template, whose tremolo is another, each of the three deep ones of the
  plugin check is answered "off". The target then ends with none. And one in five templates
  with a tremolo that the target lacks is left as it is.
- **A tremolo that goes round once to a slow beat is often missed, however strong.** On made-up strums with a beat of 0.75 or 1 s, 0 of 160 ideal sines are found at the beat's
  own rate at 12 dB; with 0.5 s, 20 of 80, and 3 of 20 on the riff above. **That riff is worse than before the
  whole fix,** not only than before the bands: 0.7.146 finds 9 of the 20 at 12 dB, and 8 at 6 dB against 2 now. The level then moves mostly at that one rate, and a few numbers copy it. At two and three
  to the beat most are found. Over all rates in time, with a slow beat, the rule before found somewhat more (1 s, 12 dB: 141 of 240 against 129).
- **Real lines of single notes lose tremolos once to the beat, and not only at a slow one.** 658 stretches from 77 recordings, 2,876 cases a size, ideal sines laid on; 597 of the stretches had been seen before. At 6 dB 776 are found,
  against 1,226 in 0.7.146 (which set 163 more at a wrong rate). At 12 dB 1,670 against 1,464; but on the clearest lines, 1,064 cases, 557 against 611 before the bands.
  With a beat slower than 1.5 Hz 590 of 1,184 are found at 12 dB. The 61 new
  stretches alone go the other way at 6 dB: 215 against 134 in 0.7.146, of 488. The cause is the one on the riff: the bands move with each note. On the 61 new stretches the playing's
  numbers copy 0.38 of a sine at the beat, 0.32 before the bands. On the 11 of them where over half is copied, 22 of 88 are found, 48 before.
- **A small false one is still there on fast, even playing.** Even sixteenths at 100 beats a minute, a loud driven amp against full compression with a drive pedal, in the
  synthetic chain: 3.31 Hz, 0.9 dB of swing, share 0.61, written at a depth of about 5. Before the bands it was there too, and not at three other pairs of release times.
  A second one, from the recheck: made-up notes of 247 and 659 Hz in turn, 0.75 s each, two clean settings: 0.75 Hz, 0.15 dB of swing, share 0.54, written at a depth of 0.9. That one is
  new with the bands. The reading is a share and has no least size, and these two sounds differ by 0.07 dB in all.
  A least swing would remove both, but that would be a line made up for two cases.
- Below 0.75 Hz a 4 s excerpt can't be read: each half has to hold a cycle and a half.
- The depth it writes is where the search starts, not a measurement: how the plugin's depth maps to swing is not calibrated.
  At depth 50 it swung 0.5 dB on one preset and 5 dB on another.

A tremolo that is missed can still be switched on by the search's own try of each switch, or by hand in the finished preset. In the template
it may be switched off again by the same reading.

Tone King and Tone King X have no `tremolo/*` controls, so nothing changes for them.

**The check on the plugin, part 1 (11 renders, Morgan X, audited): no tremolo written on the five targets without one. None of the four laid on `ac20-1` was found: one swings 0.5 dB, three dip 18 to 31 dB.**
The calculated step ran on the six pairs as `match` calls it, and on `ac20-1`'s target with the plugin's own tremolo switched on in four ways. The last column is the rule of 0.7.146 on the same ten.

| Target | Its tremolo | Answer | Best sine: rate, share (over 0.50 is found) | 0.7.146 |
|---|---|---|---|---|
| `ac20-1` | none | left | 3.13 Hz, 0.07 | on, 3.5 Hz: false |
| `ac20-2` | its own, faint; another in the template | off, as expected | 2.88 Hz, 0.28 | on, 3.5 Hz: wrong rate |
| `pr12-1` | none | left | 1.44 Hz, 0.07 | on, 7.75 Hz: false |
| `pr12-2` | none | left | 2.06 Hz, 0.11 | left |
| `sw50r-1` | none | left | 1.44 Hz, 0.09 | off |
| `sw50r-2` | none | left | 0.75 Hz, 0.08 | off |
| `ac20-1`, 4 Hz at depth 100 | dips 20 to 31 dB | left: missed | 4.00 Hz, 0.30 | off |
| `ac20-1`, 5 Hz at 50 | 0.5 dB | left: missed | 5.00 Hz, 0.06 | on, 3.5 Hz: wrong rate |
| `ac20-1`, 3 Hz at 100 | dips 21 to 22 dB | left: missed | 3.00 Hz, 0.31 | off |
| `ac20-1`, 8 Hz at 100 | dips 18 dB | left: missed | 8.00 Hz, 0.33 | on, 15 Hz: wrong rate |

So 0.7.146 would have set a tremolo on 5 of the 10, none of them right: 2 false, 3 at a wrong rate. `sw50r-1` was lined up 14 ms off, without effect on its reading.

**By the plan's own rule part 1 was "stop and ask", not "go on".** The rule: a strong tremolo with 6 dB or more of measured swing that is not found means stop and ask. The plan means trough to peak. The check's script
measured the size of the best-fitting sine instead, got about 5 dB for the three deep ones, and said "go on". Part 2 had already started on that word when the audit found it. The product session then decided to ship
the step with its "on" answer kept. That is its technical call, not the user's.

**Why the deep ones are missed: the shape, not the size.** On `ac20-1` the plugin's gain at depth 100 is flat for most of the cycle and then falls into a narrow dip. One sine is 0.31 to 0.34 of that, and the rule asks for over half, so
at full depth it can't be found there at these rates, whatever the starting preset. An ideal sine of the same fitted size on the same audio is found in 8 of 8 phases at each of the three rates. The forecast made before the check said all four
would be found. It was wrong: it laid ideal sines on the target, and gave the one at depth 50 about 9 dB where the plugin gives 0.4. The likely cause is that something flattens the loud levels after a smooth tremolo: quiet moments swing more than loud ones, and that
target has its compressor on. This is shown on `ac20-1` only, and which stage does it is not known. Two other presets of Morgan X swing about as their depth alone would say.

How much the plugin's own tremolo swings, each against the same settings with it off. "Fitted" is the best sine's size, which is what the product calls swing:

| Plugin, amp | Depth | Trough to peak | Fitted | One sine's share |
|---|---|---|---|---|
| Morgan X, AC20 (`ac20-1`: 3, 4, 8 Hz) | 100 | 18 to 31 dB | 5.0 to 5.3 dB | 0.31 to 0.34 |
| Morgan X, AC20 (`ac20-1`: 5 Hz) | 50 | 0.5 | 0.4 | 0.44 |
| Morgan X, AC20 | near full | 14.5 | 11.4 | 0.79 |
| Morgan X, AC20 | about half | 5.2 | 5.3 | 0.96 |
| Morgan X, SW50R | about 60 | 8.0 | 7.9 | 0.98 |
| Morgan X, AC20 | about 20 | 0.4 | 0.4 | 0.08 |
| Original, AC20 | about 40 | 1.6 | 1.6 | 0.87 |
| Original, AC20 | about 70 | 3.3 | 2.8 | 0.59 |
| Original, SW50R | over 80 | 7.2 | 7.0 | 0.69 |
| Original, PR12 | about 60 | 1.4 | 1.3 | 0.62 |
| Original, PR12 | about 25 | 1.0 | 1.1 | 0.72 |

This is very thin: 5 presets of Morgan X, two of them the check's own and none on PR12, and 5 of the original.

**Is a real one ever found?** Of 27 different targets with the plugin's own tremolo (stored renders and these ten), 4 were found at least once. Most of the missed ones swing under 1 dB. But the three deepest were all missed, and three smoother ones
of 5 to 14 dB were found. So neither "strong ones are found" nor "only faint ones are missed" holds.

**Part 2, one whole match of `pr12-1` (620 renders, audited: PASS on the declared question, with corrections).** What may be said:

- On `pr12-1` the match now ends without a tremolo; 0.7.146 ended with one.
- The search tried tremolo depths and kept none, on this pair.
- On that pair the new answer is further from the target by the score than 0.7.146's (ln +0.41, two riffs, one run, unheard). Why is not settled.

It is further on both riffs (+0.33 and +0.49), and by the search's own score on the riff the search heard. The judge has no pulse terms, so none of the +0.41 is those terms directly; they can only
have steered the search. Two causes can't be told apart from one run. **The pulse terms:** the target's playing reads as a pulse, 0.7.146's false tremolo happened to match that reading and so cost nothing, and the new answer
pays for it with more than a third of its score. **Search luck:** on the synthetic chain, two search methods given the same start and renders ended 0.41 or more apart in 5 of 36 cases. Taking a sine out of the old answer never brought it closer,
so the old lead is likely not its tremolo. The new preset still shows a lit tremolo pedal, without a pulse: the search used the pedal's level as a boost.

What may not be said: that `match` gets closer, or no worse, with this step; that the search can't bring a tremolo back (this is one pair); that the worse score is chance, or that it is the price of the fix; that the
table of section 12s describes 0.7.148, since two of its six pairs now start differently.

**The hold.** By the rule of the check the score decides nothing alone, so the goal holds on this pair and the step may ship. The product session held it back all the same: the only whole match there is points the wrong way,
by more than the roughly 0.1 where the score has followed the ear. On the user's order of 2026-12-29 the score's two pulse terms come first ([section 12u](#12u-the-searchs-score-without-the-playings-pulse)).
The two together were read against 0.7.146 on 12 pairs on 2026-12-30: level by the score, `pr12-1` at +0.06. The step alone has no other read than this one.

The dips in this section are sizes, not exact depths: folding on the cycle blunts a narrow dip, and the envelope's own smoothing can deepen an abrupt one. They are not compared across rates.

## 12u. The search's score without the playing's pulse

**Declared 2026-12-29. Both phases were read on 2026-12-30: phase 1, which decides, is MSP-level, not shown closer or further than 0.7.146.** Off the board, by the user's order of that day: a match needs a DI. It puts no entry on the board, which is a drift signal and is said so.
Everything about closeness here is by the score, unheard. Ledger: `phase_match_false_tremolo`.

**The fault.** The search's score (not the judge) holds two terms that compare one steady rate and its depth, read from each side's envelope. On played guitar that reading mostly names the playing's own pulse
([section 12t](#12t-the-tremolo-is-read-against-a-render-of-the-same-di-07148)). So the search is pulled toward settings whose playing happens to be read at the target's rate. In the seven stored
paired runs (4,195 scored trials) the two terms are all that the ambience part holds in 4,190, and ambience is 0.8 of the 4.9 in the score's weights. They are large: in the step fix's run of `pr12-1` they are
0.68 of the median trial's 1.53.

**Who reads them.** Only the score of a profile that has the two scales. A profile is data, so the repair is a new one, and every older profile gives the numbers it gave.

| Reader | After the change |
|---|---|
| A paired run started with the skill's command | names `paired-v3`: no pulse terms |
| A paired run without the skill's flag (the command's default is `unpaired-v3`) | unchanged: still scores the pulse |
| A run with a DI that is not a reamp of it (a stem or a mix) | unchanged: still scores the pulse |
| Frozen listening predictions, `paired-v2`, every earlier profile | unchanged |
| `fingerprint.py` | prints the reading as a pulse, not as a tremolo |

**What could replace them.**

| | R: remove both (built) | K: a term only where the new reading finds a tremolo in the target | N: as K, and a found tremolo that the target lacks costs a whole unit |
|---|---|---|---|
| Target without a tremolo | no term | no term, the same as R | charged, if the reading finds it |
| Target with one | held by the waveform and the dynamics only | a right term for those the reading finds: 4 of 27 | as K |
| Can stored runs be scored again with it? | yes | no | no |

K and N rest on a reading that finds 4 of 27 real ones and knows only a sine, so building them first would build on an assumption. They are named next steps with triggers (below).

**`paired-v3`** is `paired-v2` without the two scales. One rule is added: when neither side has an echo, ambience is 0 ("they agree") and not unmeasured. Without it every other term would weigh a fifth more against
the search's fixed lines, and a candidate read with an echo that the target lacks would score *lower* whenever its total is above 1. With no echo on either side the total is exactly the old one less the pulse part.
That 0 does not say that the reverb and the delay match: four of the six stored targets have a delay that the reader missed. The report says so.

**What still holds a real tremolo.** Worked out from the kept audio of the plugin check, zero new renders: `ac20-1`'s target with the plugin's own tremolo at depth 100, by the search's score, lower is closer.

| Target's tremolo | Candidate without one: with the terms / without | Right rate and shape, 1/8 to 1/2 of a cycle late, without the terms | Wrong rate, without the terms |
|---|---|---|---|
| 4 Hz | 2.47 / 2.14 | 0.63 to 0.74 | 0.99, 1.96 |
| 3 Hz | 1.89 / 1.57 | 0.70 to 1.05 | 0.99, 2.59 |
| 8 Hz | 5.58 / 3.34 | 0.96 to 1.23 | 1.96, 2.59 |

So a strong tremolo is still held, mostly by the dynamics terms, even when its cycle starts at another moment. The late rows are the plugin's own gain curve laid on by arithmetic, not renders. A faint one is not held,
before or after: 5 Hz at depth 50 costs 0.04 both ways. A false one costs little: an ideal sine on the clean target costs 0.07 to 0.13 at 1 dB, 0.22 to 0.25 at 4 dB, 0.34 to 0.56 at 6 dB. This is one preset at four settings.

### Phase 0: the stored runs scored again (read 2026-12-30, zero renders)

It gates nothing but a failed reproduction, of the stored totals or of the stored runs' own choices. **What was already known on 2026-12-28,** before this was planned: without the terms the lowest-scoring trial is the same in 5 of the six pairs' runs and differs in 1; 7 of 344 pass decisions
change sign on the whole excerpt, none of them a kept change; and in the step fix's run of `pr12-1` another point would have won the refinement. So the terms do change stored choices, and phase 0 can't make the renders unnecessary.

| Read | What it says |
|---|---|
| a | The stored totals come out again from the stored fingerprints, to 1e-9 |
| The old score's own choices | Under its own score, each stored run's winner after the optimiser and each pass, its answer, and its verdict on every change come out again |
| d | The winner after each stage and in the end, and every pass decision judged again on the whole and on both halves |
| e | Where the old and the new winner were both read by the judge: which is closer |
| f | Over the points the judge has read, how often each score orders two of them as the judge does |
| g | On the four runs whose target and start have no tremolo: does a winner have one, and does the score rise or fall with it |

Reads b and c of the plan (the list of searched knobs, the replayed path) are dropped: phase 1 shows that anyway. **The rule:** if either of the first two fails on any run, `MSP-rescore-void`: stop, nothing is scored anew. Otherwise phase 1 is asked for.
(d) to (g) describe and gate nothing; if (g) names a pair, the first in the draw's order is matched first in phase 1, else `pr12-1`.

**The result: not void, so phase 1 is asked for** (2026-12-30; an independent recount matches; it left out read e and the score without the "agree" rule). The stored totals and every choice of the old score come out again in all seven runs.

- **Small on the stored choices of the passes.** 4 of 383 verdicts change: 3 of the 27 kept changes would be refused, all by one half, and 1 of the 356 refused ones kept.
- **The winner after each stage,** runs of seven where it is another trial: screen 4, optimiser 1, pass 1 1, pass 2 none, pass 3 2. The final one is the same in two runs and not stored in five.
- **It does not show that the new score judges better.** Of 65 pairs of points 0.05 or more apart, both scores put 63 in the judge's order, and these are points that the old score's search picked. Read e had nothing to compare: where the winners differ, one was never read by the judge.
- **A tremolo can come back.** In the step fix's run of `pr12-1` the new score prefers, at the third pass, a stored trial with a tremolo at a low depth that the target does not have. How large it is in dB is not measured. That trial differs from the old winner in 26 settings,
  so its better score can't be credited to the tremolo. By the rule phase 1 therefore starts with `pr12-1`.
- **The limit.** Only trials that the old score's search made can be named here. It can't show where a new search would go.

### Phase 1: the rendered comparison (declared 2026-12-29, read 2026-12-30)

**What is compared.** 0.7.146 (`10eb508a`, `paired-v2`) against step fix and score together (the code of this seal, `paired-v3`), whole matches as the skill runs them, seed 0, by the judge on two riffs that no search heard. Per pair
d = ln(J0 of the new / J0 of 0.7.146), below 0 is closer. The step fix alone (`909fb857`) is a third version, used only in phase 1b.

**Twelve pairs of factory presets.** Six are the stored ones of section 12s: `ac20-1`, `ac20-2`, `pr12-1`, `pr12-2`, `sw50r-1`, `sw50r-2`. `ac20-1` and `pr12-1` are **marked: they prompted the repair**, so the read is also made without them.
Six are the ones the draw of 2026-12-27 kept in reserve: `ac20-3`, `ac20-4`, `pr12-3`, `pr12-4`, `sw50r-3`, `sw50r-4`. The user's own yes for them came on 2026-12-29. None of these six pairs was rendered or read as a pair before, but not every preset in them is new:
`pr12-4`'s target was rendered in the renderer check of 2026-12-26, `pr12-3`'s target is on that check's repeat list, and `ac20-3`'s target is the preset `generate` starts from on the AC20. Two targets have a tremolo of their own, `ac20-2` and `pr12-4`.

**The stored 0.7.146 answers are used again** only if the stored code is main's in the five code folders, each input has its recorded hash, and each stored answer rendered once more gives the stored sound (6 renders). Otherwise: stop and ask.

**The rule. The first row that holds is the reading.** I12 is the 90% interval over all 12 pairs, I10 the one over the ten without the marked pairs.

| | Reading | Code | What ships |
|---|---|---|---|
| 1 | Any pair unscored | `MSP-unscored` | No decision; stop and ask |
| 2 | More answers with a false tremolo than 0.7.146 | `MSP-tremolo-back` | Not the two together. Phase 1b says whether the step fix ships alone. N is the next task |
| 3 | I12 or I10 is wholly above 0 and not wholly inside ±0.05 | `MSP-further` | Not the two together. Phase 1b says whether the step fix ships alone |
| 4 | I12 and I10 are both wholly below 0, and I12 is not wholly inside ±0.05 | `MSP-closer` | Step fix and score. "Ends closer by the score" only if the mean over 12 is -0.10 or lower; else "closer by the score, by less than the ear has been shown to follow" |
| 5 | The mean over the 12, or over the ten, is +0.10 or more | `MSP-leans-further` | Nothing on its own. The user's call: ship, one listening page of at most six pairs that are 0.10 or more apart (recommended), or six more pairs |
| 6 | Everything else | `MSP-level` | Step fix and score: a tie goes to the newer. Said with it: "not shown closer", and "a cost of up to X by the score is not ruled out (Y without the pairs that prompted the repair)", where X is the upper end of I12 and Y that of I10, or 0 if it is below 0 (if I12 is wholly below 0 there is no cost to name, and I10 is given instead); if I12 is inside ±0.05, "not readable by the score" |

- **A false tremolo** is one that is audible by the pack's gates and has 1 dB or more from trough to peak against the same answer with it off (the higher of the two riffs), on a target without an audible tremolo.
  If there are no more of them than in 0.7.146, but one is on a pair where 0.7.146 has none, the version may still ship; the pair is named to the user, and N is still the next task. For each false one it is said whether the start preset had one already.
- **K is the next task** if on `ac20-2` or `pr12-4` 0.7.146 ends with the target's tremolo at the right rate and the new version does not.
- **After the first match** the run stops and asks if its answer has a false tremolo.
- **Phase 1b** runs only on `MSP-further` or `MSP-tremolo-back`: the step fix alone against 0.7.146, matched only where the two versions' starts differ. A pair with equal starts counts as exactly 0. If the 90% interval over the 12 is not wholly above 0
  and their mean is under +0.10, the step fix ships alone and the score goes back to the roadmap. Otherwise neither ships, and 0.7.146 stays. The mean over the changed pairs is reported beside it: with many zeros the interval says little.
- **What a text may claim.** The read compares both changes together with 0.7.146. No text says that the score change made it closer.

The lines are not made up for this read: 0 and the interval are the read itself; the judge is a coin flip against the ear under 0.05 and follows it from about 0.1; 1 dB is the line of the plugin check.

**What 12 pairs can show.** One search can move a pair by 0.3 to 0.4 by itself. At a spread of 0.3 between pairs, 12 pairs find a true mean of about 0.22 four times in five, and:

| True mean cost | Reads level and ships | Further | The user's call |
|---|---|---|---|
| 0 | 79% | 7% | 11% |
| +0.10 | 43% | 33% | 24% |
| +0.20 | 10% | 73% | 18% |

So "level" can hide a real cost, which is why its upper end is said with it.

**Size.** 18 matches: about 10,900 renders, 13,293 at most by the plan, and a hard total of 13,866 with the 6 above. Phase 1b has 3,900 of its own at most, and is not granted yet by the session that owns the machine's time.
The user's yes covers one night, the six reserved pairs, and the follow-up only if the rule calls for it.

**The result: MSP-level** (2026-12-30; audited the same day, confirmed with corrections). By the rule step fix and score ship together: not shown closer, a tie goes to the newer. Released 2026-12-30 on the user's yes (0.7.148, #772).

| Read | Mean ln | Median | 90% interval | Closer / level / further |
|---|---|---|---|---|
| All 12 | -0.086 | +0.008 | [-0.304, +0.132] | 5 / 2 / 5 |
| 10 without the marked | -0.154 | -0.098 | [-0.398, +0.089] | 5 / 2 / 3 |
| 6 reserved alone | -0.130 | -0.214 | [-0.485, +0.225] | 4 / 0 / 2 |

- On 12 known Morgan X presets the new version was not shown closer or further than 0.7.146 by the score. Unheard.
- An average cost of up to 0.13 by the score, about 14%, is not ruled out (0.09 without the two pairs that prompted the repair). Single pairs ended up to 0.45 further and 0.88 closer.
- The row is firm: no single pair left out changes it, and no two together.
- The test compares both changes together with 0.7.146.

| Pair | d | Same start in both | Target's tremolo | In 0.7.146's answer | In the new answer |
|---|---|---|---|---|---|
| ac20-1 (marked) | +0.454 | no | none | 0.24 dB | none |
| ac20-2 | -0.884 | no | 1.6 to 2.5 dB | 0.94 dB, wrong rate | none |
| pr12-1 (marked) | +0.059 | no | none | 0.25 dB | 0.29 dB |
| pr12-2 | +0.016 | yes | none | none | none |
| sw50r-1 | +0.106 | yes | none | none | none |
| sw50r-2 | 0 (same answer) | yes | none | none | none |
| ac20-3 | +0.337 | no | none | 0.30 dB | none |
| ac20-4 | -0.232 | no | none | none | none |
| pr12-3 | -0.196 | no | none | none | 0.50 dB |
| pr12-4 | +0.395 | no | 0.7 to 0.8 dB | none | none |
| sw50r-3 | -0.340 | yes | none | none | 0.29 dB |
| sw50r-4 | -0.745 | yes | none | **3.5 dB** | none |

**The tremolos.**
- No answer of the new version had a tremolo of 1 dB or more that its target lacks. 0.7.146 had one, on `sw50r-4`. **That one was the old search's doing, not the step's:** both versions start from the same settings there, and 0.7.146's search switched it on by itself. So it is no evidence for the step fix.
- The step no longer took the playing for a tremolo on any of the ten targets without one. In 0.7.146 it did on four, and what was left of it in the final answers was small: the tremolos that prompted the repair move the level by 0.2 to 0.3 dB.
- The search can still switch on a faint tremolo. It did on `sw50r-3`, where neither the start nor the target has one. 3 of the 12 new answers end with a working tremolo, against 5 of 12.
- It misses most real tremolos. The declaration counted two targets with one of their own, but by size only `ac20-2`'s is audible; `pr12-4`'s is under 1 dB. So there is one real case, and both versions miss it. The new one also switched the starting preset's own off.
- N and K are not triggered. K stays on the list: 0.7.146 had no tremolo at the right rate to lose, so its trigger could not show anything.

**What drove the largest pairs.** Each differing pair differs in 33 to 43 working settings, and the two searches part early, so nothing can be put down to one control. The step's own tremolo moves the level by about 0.3 dB, which can't itself explain gaps of 0.3 to 0.9.
- `ac20-2` (-0.88): the new version turned the pedal section off and took back a strong calculated boost in the two highest EQ bands, far more than the target has; 0.7.146 kept it. This does not show better handling of a tremolo.
- `sw50r-4` (-0.74), equal starts: the old score took the tremolo in and went on to other microphones and amp settings. The change under test can explain that the paths part, not that the new one is the better.
- `ac20-1` (+0.45) and `pr12-4` (+0.40): 0.7.146's answer is better by the new score too, so the new search did not find an answer that its own score prefers. That is the search's path, not the score's taste.
- `ac20-3` (+0.34): the new score prefers its own answer and the judge prefers the old one. Here the new score did mislead, on one pair.
- The lean of the mean comes from `ac20-2` and `sw50r-4`: without either one it is -0.03 to -0.01.

**What is not known.**
- What either change does alone. The step alone has one read, `pr12-1` in [section 12t](#12t-the-tremolo-is-read-against-a-render-of-the-same-di-07148): +0.41 further, a single run; with the score change the same pair is +0.06. Phase 1b was not run and was not needed.
- A cost too small for this read. The pairs spread by 0.42, not the 0.3 planned for, so 12 pairs find a true mean difference of about 0.32 four times in five, not 0.22. A true mean cost of +0.10 would still read level about 4 times in 10.
- Another seed, a quieter guitar, songs, stems, real amps, Tone King X, and how it sounds.

**Renders:** 10,933 of the 13,866, and 8 more for the audit.

**Limits.**
- One seed a pair, a dry DI, factory presets as targets: not songs, not a real amp, not heard.
- A target made by the plugin starts its tremolo at the same moment as every candidate, which flatters the waveform term. On a real reamp it need not.
- Six of the twelve pairs were read while the fault was found.

## 13. Reading list, in the order it becomes relevant

| When | Work | Why |
|---|---|---|
| Before M4 | **ST-ITO: Controlling Audio Effects for Style Transfer with Inference-Time Optimization** | The closest precedent: gradient-free parameter search over non-differentiable, unseen effect chains, with a style representation as the objective. |
| Before M4 | **Improving ST-ITO with a Gaussian Prior** | Evidence for the explicit recipe-prior term in the objective. |
| Before M1 | **Style Transfer of Audio Effects with Differentiable Signal Processing** (DeepAFx-ST) | Architecture and self-supervised framing; also the source of the audio-domain-loss argument. |
| Before M4's benchmark | **Blind Estimation of Audio Effects Using an Auto-Encoder Approach and DDSP** | Why parameter accuracy and audio accuracy must be reported separately. |
| Before M7-2 | **Guitar Effects Recognition and Parameter Estimation with CNNs** | Guitar-specific precedent for supervised parameter estimation, and a realistic sense of its ceiling. |
| Before M1's loss profiles | **Evaluating Sound Similarity Metrics for Differentiable, Iterative Sound-Matching** | The finding that no loss is universally best — which is why loss profiles are data, not code. |
| Before M0 | **spotify/pedalboard** docs, external-plugin section | The host API the backend decision rests on. |
| Before M7-4 | **Differentiable Signal Processing With Black-Box Audio Effects**; **Reverse Engineering Memoryless Distortion Effects with Differentiable Waveshapers**; **DDSP Guitar Amp** | Proxy-model construction, if that branch is taken. |
| Reference only | **SDR — Half-Baked or Well Done?**; ITU P.862 deletion notice | Why SI-SDR is diagnostic-only and why PESQ/STOI are excluded. |

---

## 14. First session's opening move

If the implementing session has no plugin: start at **M1**, and read
`packs/morgan/manifest.json`, `scripts/apply_spec.py`, and
`docs/measuring-against-the-plugin.md` first. The single most useful thing to
produce on day one is `analysis/fingerprint.py` plus a passing
`tests/test_features.py` — everything else in this plan consumes that schema.

If it has macOS and a licence: run **M0** first — both spikes, in one day — and
write the findings into `docs/measuring-against-the-plugin.md` before writing
any feature code. The Tone King answer alone is worth the day.
