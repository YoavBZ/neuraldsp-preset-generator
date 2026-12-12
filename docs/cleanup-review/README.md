# Cleanup handoff for the next agent

12 December 2026 · Branch base `3b34b6f4` (0.7.135)

This branch documents findings only. Start with the two renderer defects. The
[candidate list](candidates.csv) distinguishes files omitted in a temporary
experiment from files deliberately retained. No files have been removed here.

## Work order

1. Reproduce both defects with [the in-memory probe](render_probe.py). Add tests
   that fail on the current implementation before changing either renderer.
2. Make the release check cover runtime changes in `learn/`. Follow the existing
   versioning convention when shipping behavior changes.
3. Clean generated logs and the local handover separately from retiring experiments.
4. Retire the isolated experiments in small groups. Recheck consumers at the
   revision being changed. The two October DI groups reference one another.
5. Leave the parked work, reference data and renderer identities intact during
   this pass. See the [verification checklist](#5-verification-checklist).

## Review scope

I reviewed the [checkout at b04e27b1](https://github.com/YoavBZ/neuraldsp-preset-generator/tree/b04e27b13eb86c9d9cd8ce6d6150252ba35dfc3b) (0.7.129, 1,538 tracked files) and the [local origin/main at 13e051f1](https://github.com/YoavBZ/neuraldsp-preset-generator/tree/13e051f12e452d173535742ecfccf6514f466af8) (0.7.134, 1,792 files), 175 commits ahead. Paths and line numbers below refer to 13e051f1. The two later commits on the branch base changed setup, licensing and stock DI records. The affected renderer code and the candidate files are unchanged. The two renderer issues are specific to that newer code. The 47 files in the first cleanup trial are present in both revisions.

**Start with the renderer and a separate housekeeping change.** The largest self-contained code cleanup is the October research on recovering a dry guitar signal. Keep the decisions, the evidence needed for current claims and the rules protecting reserved data. Let Git history retain superseded implementations.

## 1. Duplication that changes behavior

### High · The song-file renderer skips its warm-up

[learn/morgan_edition.py, lines 229–242](https://github.com/YoavBZ/neuraldsp-preset-generator/blob/13e051f1/learn/morgan_edition.py#L229-L242) and [match/renderer_au.py, lines 617–636](https://github.com/YoavBZ/neuraldsp-preset-generator/blob/13e051f1/match/renderer_au.py#L617-L636) both track the last state and process on the same object. The subclass decides the parent will handle warm-up, then overwrites both fields before the parent checks them. The parent sees an unchanged state. The subclass also reads the parent’s Python source on every render to decide who handles warm-up.

I captured the commands written to an in-memory stream using the real Morgan pack and both implementations of `_exchange`. The table shows the requested warm-up in seconds. The contract is in `docs/masx-only-plan.md:32–42`.

| Renderer | First | Same settings | Changed amp | New process |
|---|---:|---:|---:|---:|
| Base renderer | 1 | 0 | 1 | 1 |
| Song-file X renderer | 0 | 0 | 0 | 0 |

The defect reaches the renderer used by `learn/cc_build.py:1652–1658` through `learn/knob_ceiling.py:439–456`. The existing test at `tests/test_morgan_edition.py:189–204` replaces the parent's exchange method, so it cannot detect this interaction. I verified command behavior only. The effect on audio, preset choices and prior measurements is unknown.

**Fix** by giving the base renderer sole ownership of warm-up, process state and timeout adjustment. Remove the source-text check and duplicate state key. Preserve the stricter rejection of right-only cab edits, the bounded cache and the first-render silence check. Test the real parent and child together with a fake stream. Check canary and preset parity before shipping a changed render path. Keep old measurements and pins identifiable.

### High · The original-edition override can mislabel X renders

`learn/morgan_edition.py:47–52,66–71,229–230` still allows `NDSP_MORGAN_EDITION=original`. It delegates the subtype to the current pack, which now declares MASX at `packs/morgan/manifest.json:13`. Both choices resolved to MASX in the probe. The original choice still recorded `original`. This is a provenance risk for new runs. It does not establish that past records were mislabelled.

Reject the obsolete override for new renders under the X-only decision. Keep support for reading older records. Test the reported edition against the selected Audio Unit. The included `render_probe.py` reproduces both findings from the root of the newer revision without starting an Audio Unit.

### Medium · The release check misses song-file changes

`learn/README.md:3` says the product never imports this code. In fact `scripts/model_preset.py:210,287,415` launches two modules and imports a third. `scripts/songfile_setup.py:760` and `scripts/route_canary.py:76–98` also import it. Even the older checkout runs `learn.product_path`.

`tests/test_plugin_manifest.py:163–166,228–230` excludes all of `learn/` from the version check. A change confined to `learn/product_rebuild.py` can therefore affect generated presets without triggering a version bump. Correct the README and include the actual runtime modules in the release check. Move shared runtime code into a clearly named package incrementally. A research-only change should stay outside the release gate.

## 2. First cleanup trial

| Group | Source lines | Related test lines | Why it is a candidate |
|---|---:|---:|---|
| Tone encoder and reranking | 1,112 | 0 | `learn/render_crossed.py`, `rerank.py`, `tone_encoder.py`. The real-recording screen failed. No outside Python caller found. See `docs/ROADMAP.md:1663–1669`. |
| Hand-designed distances without a dry input | 669 | 150 | `research/di_free_distance.py`. No method passed. Only its own test references the module. See `docs/di-free-distance-results.md:8`. |
| Set 3 development diagnostics | 1,593 | 1,489 | Four one-off menu, masking, ranking and pooling studies. Keep the adopted fallback in `learn/rebuilt_judge.py`, its tests, and the corrected findings in `docs/codex-continuation-review.md:44–65`. |
| October dry-input pilots and controls | 4,857 | 5,384 | Eleven scripts for the pairing pilot, metric comparison, alignment, clean-chain, timing, input-shift, phase and processing experiments. The review corrected the pairing claim and found the processing trial never returned audio. See `docs/codex-continuation-review.md:66–88`. |
| Their verification scripts | 7,159 | 0 | Twelve Python files under `docs/research/`, including a saved first attempt. Retire together with the controls because some check one another's source hashes. |
| **Total** | **15,390** | **7,023** | **31 source files and 16 test files** |

[Exact files and related tests](candidates.csv) · Filter the first column to **Omitted** for the trial. The 22,413 lines include comments and blank lines. This is a review list. Removing a study also removes the ability to rerun it from the current tree. Keep a short decision and commit reference, migrate any unique tests covering shared code, and reconcile documentation and hash references in the same change. Never reopen a reserved evaluation as a cleanup check.

**Generated files.** Untrack the 175 `logs/*.log` outputs (1,599,185 bytes) and ignore that pattern at the root. Preserve any log needed as evidence outside the working tree first. Seven filenames appear literally in the ledger, which also uses grouped names. Keep the 21 `logs/launch-*.zsh` scripts until relocated with their tests. The first trial without them failed at `tests/test_di_scope.py:166`. Several launchers hard-code one machine's paths.

**Local handover.** `handover.md:3–5` explicitly describes itself as local. It contains machine paths and obsolete instructions. Preserve a private copy, remove the tracked file and ignore `/handover.md`. This would leave past commits intact. Keep local settings backups and untracked pickle files out of these commits.

## 3. Keep separate from the first cleanup

- **Finished warm-start experiment.** `match/regressor.py` is consumed by `research/benchmark_warm_start.py` and its test. The tuning winner used zero regression. The project deliberately retained the benchmark for reproducibility (`docs/tone-matching-plan.md:1332–1366`). Move the implementation to research if retaining that command, and stop packaging the result JSON if it only serves as evidence. Update `pyproject.toml:53`, `tests/test_regressor.py:213–236` and `tests/test_masx_only.py:25` together. Keep `match/atlas.py` while the benchmark CLI and signal benchmark depend on it.
- **Parked experiments.** The newer delay detector and amp-selection experiment account for 5,271 source lines and 1,843 related test lines. The roadmap gives explicit reopening conditions at lines 168–177 and 197–204. Preserve the stop guarding the 28 unread songs and the pending amp comparison. The existing optional `--delay-reader` uses a different method in `learn/product_path.py:590–648`.
- **Two Swift servers.** Their differences are deliberate. The research version limits decoded audio to four entries and its source hash is part of the render identity. Consolidate the duplicate Python compilation helpers first (`learn/knob_ceiling.py:415–430` and `learn/morgan_edition.py:112–124`). A later server merge needs cache tests, deliberate identity handling and parity checks. See `tests/test_bounded_render_server.py:1–40`.
- **Shared data and old names.** Preserve the validation inputs and fixtures named in `docs/DOCS-INDEX.md:16–33`, the held-out use ledgers and the audit data read at `learn/verify_tracks.py:80,192`. `learn/product_rebuild.py:437–440` imports `scratch_search`. The retired Tone King pack identifies legacy presets. Morgan still uses `packs/calibration.py:233` despite the helper's “legacy” name.
- **Small cleanup.** Remove only the unused imports of `TYPED_VALUE_TAIL` in `format/parser.py:30` and `positive_float` in `scripts/match_preset.py:48`. Both definitions are used elsewhere.

## 4. Evidence and limits

I indexed Python imports, literal module names and file references in all 908 Python files at `13e051f1` and 682 at `b04e27b1`. The CSV lists the relevant subset. Its last column records direct Python references outside each group, including source pins. Empty cells mean no such references were identified. The starting set for the dependency scan was every module in format, packs, analysis, match and scripts. A link can be inside a rarely used function. A missing link can still be a CLI, dynamic import, shell call or external consumer. I cross-checked candidate groups against tests, documentation and recorded decisions. This was a repository-wide scan and targeted code review.

In an isolated copy of 13e051f1, I left out the 47 files above, the handover and generated logs. Pytest collected 9,193 tests. After retaining launchers, 620 focused tests passed initially. Three history-dependent checks passed with local Git history available and four Torch tests passed in the existing Torch environment. **627 distinct tests passed** across 27 test modules. Coverage included renderer commands, song-file setup and routing, preset output, Set 3 safeguards, fallback behavior and launchers. The full suite was not run. No training, real plugin rendering or reserved-data evaluation took place.

## 5. Verification checklist

### Renderer

Run the probe from the repository root with Python 3.10 or later. In a checkout
using the project's approved helper, use its `python-file` action with the
same relative path. Check which checkout the helper targets first.

```sh
python3 docs/cleanup-review/render_probe.py
```

The probe gives the renderer an in-memory stream and a fake reply. Read the
output directly. Its exit status only indicates whether the probe ran.
The X row also prints the release-specific render identity.

- [ ] Reproduce the base and X sequences above. After the fix, both should be
  `[1, 0, 1, 1]`. With a 10-second timeout and a one-second warm-up, expect
  timeouts of `[12, 10, 12, 12]`. Check the timeout in the test's fake reply.
- [ ] Confirm that the current `original` row pairs subtype `MASX` with the
  label `original`. Test explicit selection and the environment variable.
  If new original renders are rejected, update the probe to expect that
  rejection and check that reading old records still works.
- [ ] Exercise changed settings, a restarted process, an unchanged command,
  and the right-only cab edit. Keep the existing first-render silence guard.
- [ ] Add positive and negative version-check cases for a runtime module and
  a research-only file. Check the plugin and package versions together.
- [ ] Before release, compare the fixed render path with the recorded canary
  and document any drift. A command-level test cannot establish audio parity.

### Cleanup

- [ ] For each proposed group, search for module names, filenames, shell and
  CLI references, declared hashes and fixtures. Review tests for reusable
  behavior before removing any. Check links in both the index and study notes.
- [ ] Verify the launcher files remain available and their tests still pass.
  Keep the Set 3 use ledger, confirmation safeguards and activity-mask fallback.
- [ ] Run collection and focused tests in the checkout under review. The
  following arguments reproduce the original 27-module selection in zsh or bash.
  Where the approved helper targets that checkout, use its `pytest` action.
  Otherwise use that checkout's test environment.

```sh
pytest -n0 --collect-only -q
pytest -n0 -q -rs \
  tests/test_{morgan_edition,bounded_render_server,renderer_au,layout}.py \
  tests/test_{model_preset,model_preset_route,product_path,product_rebuild,product_records,songfile_setup}.py \
  tests/test_{rebuilt_judge,phase2_set3,set3,set3_confirmation,regressor,di_scope,di_fine_structure}.py \
  tests/test_{fx_t1p,amp_di_compare_r,c3s,c4_ear,amp_di_compare,a3_ear,full_controls_c3,full_controls_c2r,fx_t1,loudness_step}.py
```

- [ ] Include `tests/test_plugin_manifest.py` and `tests/test_masx_only.py` for
  changes to release rules, names or packaged data. Run the full suite after
  cleanup and report failures and skips. The 627 passes above are historical
  results for the simulation. Counts can change as main advances.
