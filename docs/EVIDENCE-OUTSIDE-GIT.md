# Large generated evidence kept outside git

Codex's 2026-10-08/09 continuation committed large generated evidence files (up to
198k lines each). To keep the repository light, the files below were moved, unchanged,
to `~/ndsp-presets/learn/codex-evidence/`, at the same relative paths. Scripts that
read them should be pointed there. No test reads them.

- docs/set3-rank-calibration.json.gz
- docs/di-timing-sensitivity-verification.json
- docs/set3-mask-diagnostic.json, docs/set3-mask-diagnostic-verification.json
- docs/set3-confirmation-evidence/verification-set3.json
- docs/set3-cross-amp-diagnostic.json
- docs/set3-development-diagnostic.json, docs/set3-development-diagnostic-verification.json
- docs/di-input-shift-control-verification.json.gz
- docs/di-alignment-control.json, docs/di-alignment-control-verification.json

## Run logs and the local handover (2026-12-12)

The repository tracked 175 generated run logs and 21 launcher scripts under `logs/`
(1.6 MB), and a local `handover.md`. They were untracked in the cleanup of
2026-12-12 and are ignored from then on. Unchanged copies are in
`~/ndsp-presets/learn/codex-evidence/repo-logs-2026-12-12/` (with `SHA256SUMS`) and
`~/ndsp-presets/handover/repo-tracked-handover-2026-12-12.md`; git history keeps them
too. The ledger names some logs by file; read them there. The launchers ran finished
one-off runs (A1–A3, C2r, C3*, C4, T1, T1p, LS, E1e) with this Mac's paths; their
text tests went with them.

## Archived JSON

On 2026-12-12, 91 generated JSON files (7,704,933 bytes) moved to
`~/ndsp-presets/learn/codex-evidence/docs-json-2026-12-12/`. Append the repository
path including `docs/` to that directory. The archive's `SHA256SUMS` lists every
path and digest. Both the original files and the copies passed the same check.

```sh
cd ~/ndsp-presets/learn/codex-evidence/docs-json-2026-12-12/
shasum -a 256 -c SHA256SUMS
```

Without the local archive, read the same bytes from git history. For example,
`git show 8246a12a:docs/amp-identifiability.json` prints the identification results.

| Original location under `docs/` | Files | Archived outputs |
| --- | ---: | --- |
| `data/matching/` | 27 | All matching dumps, including the Tone King recordings benchmark and the harmonic study that records its hash |
| `data/set2/` | 36 | All benchmark, pipeline, neutral specification and library analysis dumps in this subdirectory |
| `audits/arm-a-2026-10-16/` | 7 | Two screens, DAC reading and shift, capacity, step 2 and `levers-audit/r1_out.json` |
| `audits/bleed-2026-10-16/` | 4 | Both crosschecks, the noise check and `r123.json` |
| `audits/data-quality-2026-10-22/` | 2 | `pairs-sculptor.json` and `stage-f-impact.json` |
| `audits/judge-lag-2026-10-16/` | 6 | All `judge_lags_*.json` outputs |
| `audits/local-objective-2026-10-16/` | 2 | `per_cell_1b.json` and `per_cell_3.json` |
| Top level | 7 | `amp-identifiability.json`, `amp-reach-null.json`, `heavy-listening-score.json`, `k3-hub-fixes.json`, `kill-tests-pr12-verdict.json`, `no-di-rule-under-the-judge.json` and `song-only-shortlist.json` |

Some names are similar to live inputs. In particular, `stemfit.py` reads
`per_cell_None.json`, `learn/verify_tracks.py` reads `bleed-table.json`, and the
pipeline tests read `docs/match-pipeline-set2-sw50r.json`. These stay in git.
Historical commands still show the paths used at the time of each run.

All research and experiment records are to be removed from the repository once the
plugin is ready (user decision, 2026-10-09).
