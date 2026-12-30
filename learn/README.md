# learn/: choosing a preset from a song

Research code, part of which the product runs. The song-file `generate` route
(`scripts/model_preset.py`) launches `learn.product_path` and `learn.product_rebuild` and
imports `learn.knob_ceiling`; `scripts/songfile_setup.py` and `scripts/route_canary.py`
import learn modules too. Through their imports that is about 180 of learn's modules and
a few of `research/`. `tests/test_plugin_manifest.py` (`runtime_research_files`) lists
them, and a change to any of them needs a version bump like any shipped file. A module no
shipped code reaches is research only. The plans and results are in `docs/`; the living
summary is `docs/ROADMAP.md`, and the current measure is the board (`docs/board-plan.md`).

## What runs where

| Area | Modules | Notes |
|---|---|---|
| The product's song-file route | `product_path.py` (separation, the settings model, its render and pick), `product_rebuild.py` (clean and crunch: X-LANCE stem → rebuilt DI → aligned J0 search), `carrier_placement.py` (whether the rebuilt DI sits in time with the stem), `product_records.py`, `product_stock.py`, `product_trace.py`, `product_bundle.py` | Run by `scripts/model_preset.py`; parity checks in `product_parity*.py` |
| Rendering | `morgan_edition.py` (Morgan Amps Suite X, edits in X's layout), `knob_ceiling.py` (`Renderer`), `cc_build.new_renderer`, `au_render_server_bounded.swift` | X only since 2026-12-05; see `docs/measuring-against-the-plugin.md` |
| The board | `board.py` and `board_*.py` | Entries, pages, reads and seals; ledger `docs/dev-test-ledger.json` |
| Parked | `board_delay*.py`, `echo_asym.py`, `board_ampfit*.py` | Kept with their reopening conditions in the ROADMAP; the delay stop guards 28 unread songs |
| Held-out guards | `set3.py`, `set3_confirmation.py`, `set4.py`–`set6.py`, `clean_di.refuse_held_out` | Set 3's reserved split is spent; its frozen manifest refuses any rerun |

Finished experiments whose code was removed are listed in
[docs/retired-experiments.md](../docs/retired-experiments.md), with the commit that has them.

## Pinned bytes and duplicates (deliberate)

- **Two render servers.** `scripts/au_render_server.swift` (the product's) and
  `learn/au_render_server_bounded.swift` (four decoded files at most) differ on purpose;
  the bounded source's hash is part of learn's render identity. Merging them needs cache
  tests, deliberate identity handling and a parity check, not a text diff.
- **Byte pins.** `match/renderer_au.py` is pinned by the calibration build identity
  (`tests/test_calibration_schema.py`) and `learn/knob_ceiling.py` by brd-fx's freeze
  (`learn/board_fx_set.py`'s frozen file list). Route 3's fresh-world pin (`learn/fresh_world.py`
  `PINNED`) covers `clean_di.py`, `scratch_search.py` and others the same way. Editing
  any, even a comment, moves the pin. That is why `knob_ceiling` and `morgan_edition`
  each compile the bounded server, and why some stale comments stay (the retired
  original edition; `clean_di.py`'s link to the retired October pilot plan).
- **Names that look stale but are live.** `product_rebuild.py` imports `scratch_search`;
  Morgan still uses `packs/calibration.py`'s "legacy" helper; the retired Tone King pack
  identifies old presets; `verify_tracks.py` reads the audit data under the data root.

## Retiring code

Search module names, file names, shell and CLI references, declared hashes and fixtures
first; move any test of shared behaviour before deleting; add a row to
[retired-experiments.md](../docs/retired-experiments.md) with the closing decision and
the last commit; never rerun a reserved evaluation as a check.

## Where things live (local only, never committed)

Under `~/ndsp-presets/` (the data root): renders, caches, trained nets, stems, pages and
run logs. Songs and their files never go in git (public repository). Copies of the run
logs once tracked under `logs/` are in `~/ndsp-presets/learn/codex-evidence/` (see
`docs/EVIDENCE-OUTSIDE-GIT.md`).

## Environments

- The main checkout's `.venv`: rendering, the judge, pytest.
- `~/ndsp-presets/tools/demucs-venv` (torch, MPS): training and model inference. Run it
  read-only; don't install into it.
- `~/ndsp-presets/tools/msst-venv`: X-LANCE separation.

## Operational traps (measured)

- **Launch long jobs with `zsh -c 'setopt no_bg_nice; nohup … &'`.** zsh's BG_NICE made
  MPS training about 4× slower.
- **Never run two MPS training processes at once.** The second one diverges. Test on
  CPU with `DIREC_DEVICE=cpu`.
- **On MPS, `clip_grad_norm_` gives NaN, and LSTMs diverge.** `direc.py` clips by hand,
  recovers after scattered or persistent non-finite steps, and stage scripts retry.
- **A rebuilt DI is aligned with its recording,** so the judge takes `lag=-52`.
- **Reused render processes cost about 0 licence-daemon ports.** About 10 per new
  process. Watch the daemon with `learn.render_job.daemon()`.
