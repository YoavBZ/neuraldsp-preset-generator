# The product on the X editions only (0.7.131)

Declared 2026-12-05. The product session's plan (planner Fable, high; v1 review FAIL with ten binding amendments,
all applied; v2 re-check PASS WITH AMENDMENTS, binding below), on the user's calls of 2026-12-05: the product moves to
Morgan Amps Suite X and Tone King Imperial MKII X; Tone King moves too; the public plugin is X only; match on Tone King
X refuses until it is measured. Ledger: `phase_masx_product_checks` (docs/dev-test-ledger.json).

**Status (2026-12-05):** Phases 0 to 2 done (Phase 2 audited, CONFIRMED WITH CORRECTIONS; results below and in
`phase_masx_product_checks_outcome`), U9 applied; Phase 3 done (below); Stop 2 next.

## Gate

1. **Board entry:** unblocks brd-now and brd-model. The user is uninstalling the original Morgan Amps Suite and Tone
   King; the product must render, read, write and install for the X editions.
2. **Product change:** Morgan reads, writes, renders and installs for `aumf MASX NDSP`. Tone King generate, edit and
   the listening page move to `toneking_x` (`NTKX`). Match on Tone King X refuses until measured.
3. **Cheapest:** one server, no second renderer, no drive-curve re-measure, no Tone King calibration port.
4. **Next:** every Phase 2 measurement has a declared fallback (below).
5. **End to end:** enabling work, with no deciding read of its own.

## What failed on X before this

- The crunch start: `error: cabParameters/leftCabStereo is not present in this template.` on X's factory files.
- The listening page could not read an X-layout file (`preset contains an undeclared control: value`); Tone King X
  files failed the same way (the tags, the only undeclared key).
- The model path's settings carry both per-side cab stereo switches; on main `check_recipe` refuses plugin 1.0.0.
- Match: `packs/morgan/eq_basis.json` recorded 1.1.1; X reports 1.0.0, so inversion refused.
- And under all of it: the X editions render exact zeros until the host's main run loop turns once after their first
  render (ML session, 2026-12-05; learn's bounded server primes them).

## Design

- **One server, one renderer.** `scripts/au_render_server.swift` carries learn's MAIN-LOOP-PRIME block byte for byte,
  for MASX and NTKX only. In `match/renderer_au.py`, `_exchange`, for every render command:
  - *fold:* when the live subtype is in the pack's `x_layout.audio_unit_subtypes`, `leftCabStereo` becomes `cabStereo`
    and `rightCabStereo` is dropped (a warning when it differs);
  - *warm-up:* with `calibration.change_warmup_s` (Morgan 1.0), a render whose state differs from the last in its
    process, or the first in a new one, first renders and discards that much of its own input. The state key and the
    timeout rule are learn's (`learn/morgan_edition.py` at 85fdbf41);
  - `_quality_identity` appends `;change_warmup_s=1` only when it is set; `basis_metadata()` reports `process=reuse`,
    so a fresh-policy match uses the basis measured on the reused process.
  - So every pack's renderer build identity changes: set2 records and stored runs before 0.7.131 no longer satisfy
    `same_renderer`. A retired pack's committed calibration keeps the build it was measured with.
- **Layout bridge.** `packs/layout.py` (pure) and an `x_layout` block in Morgan's manifest (`audio_unit_subtypes`,
  `merged`, `not_controls`); `toneking_x` has `not_controls: ["/value"]`. Morgan keeps the original's control names;
  `holder(...)` says which key a file keeps a control under, `canonical_items(...)` reads a file in the pack's names.
- **Writers.** `apply_spec` writes the left switch to X's `cabStereo` and checks the right one against it; it warns when
  a legacy-layout Morgan template is written with a cab stereo switch on (the shipped samples all have it off). The
  model path and the crunch-start builder take their starts from X's factory folder.
- **Tone King.** `toneking_x` is the live pack; `packs/toneking/` stays as the original's read-only record with a
  `retired` note (`show.py` prints it; edit asks for a re-save in X). Match refuses the retired pack on the plugin
  backend, and a pack with no signal paths with "not measured yet; generate and edit work". The listening page renders
  `toneking_x` through knob edits (`--pack morgan|toneking_x`), the original refused.

## Phases

- **Phase 0** (zero renders, 2026-12-05): `auval -v aumf MASX NDSP` and `auval -v aumf NTKX NDSP` both
  `AU VALIDATION SUCCEEDED` (Morgan Amps Suite X 1.0.0, Tone King Imperial MKII X 1.0.0).
  `au_probe aumf MASX NDSP values cabParameters/leftRoomMicType 0,1,2` kept 0, 1 and 2 (control R3, no labels), so
  `reference/selectors-and-timing.md` keeps its fenced command, on MASX.
- **Phase 1:** code (units U0 to U7 below).
- **Stop 1:** review after the flip, before any render. Then `match/renderer_au.py`, `scripts/au_render_server.swift`
  and `scripts/au_probe.swift` are frozen.
- **Phase 2** (rules coded and tested first: `research/masx_checks.py`, `tests/test_masx_checks.py`):

| Row | Renders | Rule (fallback) |
|---|---|---|
| `morgan-parity`: 3 dry clean baselines, the listening path, X against the original (a check-only triple override, rendering unwarmed as it always did), from 0.25 s on (amendment 1) | 6 | worse than −40 dB relative on any: stop and report |
| `bit-identity`: the product renderer against learn's `EditionRenderer` at 85fdbf41, built with the product's kwargs, from a separate worktree, same DI bytes; 2 presets × new process, changed state and same-state repeat | 12 | not bit-identical: stop and report |
| `warmup-tail`: one preset with its reverb on, warm-up alone against a 1 s silent pre-roll plus warm-up; reference: the same state after a same-state repeat in one process | 4 | first 0.5 s above −40 dB: the listening page takes a 1 s silent pre-roll on the X packs (if the pre-roll arm is above it too, that is reported as adopted without evidence) |
| `eq-basis`: `measure_eq_basis.py --pack morgan` | 69 | loads through `invert`; floor above 0.23 dB goes into `calibration`; if it does not load, no basis ships |
| `model-path`: resumed from an existing work folder | 12 | waits on the ML session's X recipe check; not run in this PR |
| `tk-first`: Tone King X's first render (auto-isolate reports) | 1 | silent after the retry: the listening page refuses Tone King X; generate and edit still ship |
| `tk-arms` (before `tk-parity`): none, 1 s warm-up, 1.5 s silent pre-roll; 2 baselines; onset and carry-over; reference as above | 16 | the cheapest arm with no leading zero run over 10 ms and the changed-state render within −40 dB in the first 0.5 s sets `change_warmup_s` and the page's pre-roll; none: the listening page refuses Tone King X |
| `tk-parity`: Tone King X (the chosen arm) against the original, 2 dry baselines, the original twice | 6 | level-matched third-octave mean difference, 80 Hz–8 kHz, within the original's own repeat spread: the baselines' evidence carries; else the skill says unconfirmed on X |
| `tk-repeat`: a fresh repeat | 2 | bit-exact sets `fresh_process_reproducible`; else `fresh_process_band_noise_db` is the largest band difference by `analysis.features.third_octave_bands` (measure_eq_basis's method), never below 1e-6 dB |
| `tk-chorus`: a sine, rate and depth swapped | 2 | the wobble follows the key named rate: the manifest stands; else report, and the recipes change in a follow-up |

- **Phase 3:** the crunch start from X's Hair Metal; the listening page with one Morgan and one Tone King X preset; a
  Morgan match smoke (`--budget 40`, about 45 renders); the user opens three presets (Morgan from a factory baseline;
  Morgan from the shipped sample with cab stereo on, looking at the switch; Tone King X). Declared now (amendment 6):
  if X loads the legacy cab-stereo-on file as off, the writer refuses cab stereo on for a legacy-layout Morgan
  template and names an X-layout template to use, and `canonical_items` reads legacy files as stereo off for X (a
  follow-up commit in this PR before Stop 2).
- **Stop 1 review (2026-12-05, PASS WITH AMENDMENTS), taken before any render:** the match seed reads an X template
  through `packs/layout.py`; `packs/layout.py` is hashed into the renderer build and frozen with Morgan's `x_layout`
  block; tk-repeat measures as above; the original renders unwarmed in morgan-parity; bit-identity adds a same-state
  render per process (118 renders declared, 12 waiting).
- **Amendment 1 (2026-12-05, the orchestrator's technical call after the first attempt stopped):** morgan-parity
  measures from 0.25 s on, ML's anchor window. The first attempt stopped at −21/−21/−26 dB whole-render, all of it in
  the original's cold-start onset (silent, then full level within about 0.2 s, where X, warmed, plays from the first
  sample); from 0.5 s on it was −44 to −52 dB. The rule is unchanged; the row re-runs from fresh renders
  (`phase_masx_product_checks_amendment_1`).
- **Amendment 2 (2026-12-05, the orchestrator's technical call after the U8 audit):** tk-arms' carry-over is the
  changed-state render against the same arm's first render in a new process (first 0.5 s), and every render's output
  in the DI's exact-zero lead-in must be at most −40 dB against steady. Amendment 1's same-state-after-reset reference
  starts 8–10 dB soft on X, so its MQ-arm-fails was an artefact. tk-arms re-ran from 16 fresh renders.
- **Stop 2:** review, then merge.

## Phase 2 results (2026-12-05; 140 renders; audited)

| Row | Outcome | What it sets |
|---|---|---|
| morgan-parity | MQ-parity-holds: from 0.25 s on −44.5 / −51.2 / −49.7 dB (whole render −21.2 / −20.7 / −25.8, the first attempt's stop) | nothing |
| bit-identity | MQ-same: 12 of 12 bit-identical to learn's `EditionRenderer` | nothing |
| warmup-tail | MQ-tail-unproven (the preset's reverb and delay do not repeat; on the DI's silent lead-in the warm-up's tail is −6.5 dB, −145 dB with a pre-roll) | the listening page pre-rolls 1.5 s on the X packs |
| eq-basis | MQ-basis-ships: loads, floor 0.188 dB | `packs/morgan/eq_basis.json` (1.0.0) |
| tk-first | MQ-tk-renders: peak 0.556 | nothing |
| tk-arms (amendment 2) | MQ-arm-preroll: none 27 ms of zeros; warm −8 dB in the lead-in; pre-roll passes (carry −62 / −71 dB, lead-in −126 to −163 dB) | Tone King X `change_warmup_s` 0; page pre-roll 1.5 s |
| tk-parity | MQ-tk-unconfirmed: 0.150 / 0.080 dB level-matched, at most 0.5 dB at 80–125 Hz (X lower); the bound, the original's own repeat, is about 0 | the skill and tone notes say unconfirmed on X |
| tk-repeat | MQ-repeat-exact | Tone King X `fresh_process_reproducible` true |
| tk-chorus | MQ-chorus-crossed, NOT SUPPORTED by the audit (the reader's floor); per channel rate 90 repeats about every 0.48 s, rate 20 about every 1.33 s: the labels hold | nothing; the manifest stands |
| model-path | waits on the ML session's X recipe check | — |

Corrections from the audit: amendment 1's reason was two start effects of similar size in the first 0.25 s (the
original's cold start, about 21 ms of zeros and full level by 60–100 ms; and X's warm-up tail), not the original's
alone; and warmed X renders do not start clean: they carry the warm-up's tail (removed by the page's pre-roll; kept,
alike for every candidate, in match and search renders).

## Phase 3 results (2026-12-05; 89 renders, from ef26eca6)

- The crunch start on X's Hair Metal (`dry/sw50r` + `start/crunch-sw50r`) wrote an X-layout file.
- The listening page rendered a Morgan X and a Tone King X preset with sound, no leading zeros and a silent lead-in
  (−147 / −137 dB) behind the 1.5 s pre-roll.
- The Morgan match smoke (`--budget 40`, 85 renders) inverted through the shipped measured basis with no refusal.
- **Opened in the apps (the orchestrator):** all three presets load. X loads the legacy-layout preset with cab stereo
  **on**, and re-saved from X it stores `cabStereo="true"`, so amendment 6's refusal does not apply; the writer keeps
  a reworded warning, and `canonical_items` reads legacy files as written.
- **New: the X editions' name rule.** A preset name must be 4 to 35 characters of letters, digits, spaces and
  `# % ( ) ~ ' - ^ _ $ ! { } @ &`; any other gets an "Invalid Preset Name(s)" dialog at start-up and the preset is not
  used (four of the user's existing presets trip it). Both X manifests declare it (`preset_name_rule`), and the
  writers store the nearest accepted name and rename a file going into a preset folder, and say so
  (`packs/preset_names.py`). Ledger: `phase_masx_product_checks_outcome_note_1`.
- Time effects: no shipped calibration or skill rule depends on delay, reverb or doubler sound.

## The v2 re-check's amendments (binding)

1. Bit-identity: `EditionRenderer` built directly with the product renderer's kwargs (isolate, amplitude, settle_ms,
   warmup_s, process_policy, pack); the same DI bytes; not `knob_ceiling.Renderer`; 85fdbf41 run from a separate
   worktree, never the main checkout.
2. Carry-over rows: the measure is the relative difference over the first 0.5 s in dB against the reference's RMS; the
   reference is the same state rendered after a same-state repeat in the same process. Tone King's fallback when no arm
   passes: the listening page refuses Tone King X (generate and edit still ship).
3. Tone King X against the original: the bound is the original's own repeat spread, measured in the same check (two
   more renders), not a fixed 1 dB. The onset and carry-over arms run first; parity uses the chosen arm.
4. Tone King X's fresh repeat: if not bit-exact, `fresh_process_band_noise_db` is the measured largest band difference.
5. The static test (`tests/test_masx_only.py`) exempts `packs/morgan/warm_start_benchmark_pr12.json` (the original's
   record); exemptions are an explicit file:line list. U1 also updates the `audio_unit` note in Tone King X's manifest.
6. Legacy stereo (above, Phase 3).

## Units

U0 cherry-pick a71065c0 (learn's bounded server prime, verbatim); U1 the bridge core and the bump; U2 the renderer and
servers; U3 the writers; U4 the readers and call sites; U5 the text; U6 these checks and the declaration; U7 the flip
(Morgan's triple MASX, `display_name`, `calibration.change_warmup_s` 1.0; the stale `packs/morgan/eq_basis.json`
removed; the static test). U8 runs Phase 2; U9 commits its results (Morgan's basis, the X manifests' calibration, the
page's pre-roll if a rule says so, docs and the ledger outcome).

## Dependencies and risks

- Both original plugins stay installed until this PR and the ML session's recipe check have landed.
- Interim learn state: learn's "original" edition reaches X and stops at `check_recipe` (loud).
- For the ML session after the merge: one conflict in `tests/test_bounded_render_server.py`; `EditionRenderer`'s
  quality string would carry the warm-up twice; its renderer build changes.
- The warm-up replays the render's own first second with no reset (the tail row covers it).

## The ML session's X recipe check on main (2026-12-05)

- `learn/direct_stems.check_recipe` now accepts Morgan Amps Suite X: a renderer on the `x` edition is checked against
  part C's recipe re-sealed for X (`recipe-x.json` in the data folder, sha256 2cdb7781…), and only while the ledger
  seals that sha256 (`board` → `phase_board_x_recipe`, citing `phase_board_x_parity`). The original edition keeps
  `recipe.json`. Ported from the branch `board` (6242abeb); the ledger's `board` entry on main holds only those two
  records and the branch's header fields, and the branch's full entry replaces it when `board` merges.
- Learn's default edition is X (`knob_ceiling.DEFAULT_EDITION`, as on `board`). This was the ML orchestrator's
  technical call, made after the user retired the original plugin on 2026-12-05. `cc_build.new_renderer` and the
  model path's render stage therefore pass the check with no environment variable. `NDSP_MORGAN_EDITION=original`
  still loads MASX (the manifest's triple), and the check refuses it against `recipe.json`'s 1.1.1.
- Checked live, zero renders: `knob_ceiling.Renderer()` and `Renderer("x")` pass; `Renderer("original")` refuses.
- Tests: `tests/test_x_recipe_check.py`.
