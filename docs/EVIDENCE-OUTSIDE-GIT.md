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

All research and experiment records are to be removed from the repository once the
plugin is ready (user decision, 2026-10-09).
