# Retired experiments

Code, tests and records of finished experiments that the decisions below closed. They were
removed from the tree to keep it focused on the product and the active and parked research.
Each is in git history: check out the named commit to read or rerun one
(`git show 8246a12a:PATH`, or `git checkout 8246a12a -- PATH`). Parked work (it has a
reopening condition in [ROADMAP.md](ROADMAP.md)) is kept in the tree, not here.

Last commit with every file listed here: **8246a12a** (main, 0.7.136, 2026-12-12).
Removed in the repository cleanup of 2026-12-12.

| Group | What it tested | Verdict that closed it | Removed |
|---|---|---|---|
| DI-free reranking and our tone encoder (2026-10-07/08) | Ranking the menu without a DI: log-mel and PANNs CNN14 (`learn/rerank.py`), and a contrastive tone encoder trained on crossed renders (`learn/tone_encoder.py`, `learn/render_crossed.py`) | Not passed on clean PR12; the encoder identifies tones across players (74.5% vs 14%) but reranks real recordings worse than the judge ([ROADMAP.md](ROADMAP.md), "Earlier research steps") | code; `rerank-plan.md`, `tone-encoder-plan.md` |
| Hand-made DI-free distances (2026-10-07) | Distances on the song alone against the judge's choices (`research/di_free_distance.py`) | No hand-made distance picks presets clearly better than a song-blind constant; they track tone only when the notes match | code, test; plan, results, `di-free-distance.json` |
| Set-3 development diagnostics (2026-10-08/09) | Known-DI menu headroom, activity-mask proxies, prior/score rank calibration, cross-amp pooling (`learn/set3_diagnostic.py`, `set3_mask_diagnostic.py`, `set3_rank_calibration.py`, `set3_cross_amp_diagnostic.py`) | Corrected readings in [codex-continuation-review.md](codex-continuation-review.md): ranking works with the true DI, the loss is in the rebuilt DI; the reference-proxy fallback was adopted and lives on in `learn/rebuilt_judge.py` (kept, tested) | code, tests; plans, results, verification JSON |
| October DI-recovery pilots and lab controls (2026-10-08/09, Codex) | Native-transfer pilot v1/v2 and its metric probe, Morgan clean-chain controls (control, flatref), timing, input-shift, phase and alignment controls, the broader processing control, the AU startup utility (`learn/di_*_control.py`, `di_domain_pilot.py`, `run_di_domain_pilot*.py`, `di_morgan_*.py`, `di_timing_sensitivity.py`) | [codex-continuation-review.md](codex-continuation-review.md): pilot v2's pairing calibration was mis-specified (native transfer untested); the controls were sound but uninformative; the processing control was void (it never ran); the startup utility duplicated the renderer | code, tests; plans, results, provenance, inputs and verification JSON, reviews, the training-domain audit |
| Closed one-off study scripts (2026-10/11) | Leaf scripts no code, test or launcher reached: the POC model's scoring and oracle (`learn/evaluate.py`, `diagnose.py`, `oracle.py`, with `forward.py` and `transfer.py` that only the oracle used), the DI-robustness re-scoring (`avg_yardstick.py`), Phase 2 on clean PR12 (`phase2.py`), the DI-network v2 test (`v2_eval.py`), the DI-loss coherence check (`coherence_check.py`), the sim-real gap (`sim_real_gap.py`), the render compressor for deleted Phase 2 renders (`compress_renders.py`), judge v3's record-match check (`record_match_v3.py`), 5D's ear page (`panel_ear_page.py`), N5 (`night3.py`), per-track reads (`reads_v3s.py`), the no-DI re-score (`research/rescore_no_di.py`) and the listening check's power simulation (`research/listening_check_power.py`) | Each study's result is recorded in its results document and the ROADMAP; none feeds a board entry or the product | code only (their plans and results stay) |
| M7 response atlas and warm-start regressor (2026-09/10) | Stored amp responses at sampled settings as a lookup, an achievability check and a search start (`match/atlas.py`, `research/build_response_atlas.py`, `query_response_atlas.py`, `compare_response_atlases.py`, `benchmark_match.py --atlas`), and a ridge regressor from fingerprint to settings (`match/regressor.py`, `research/benchmark_warm_start.py`) | Every use failed its measurement ([tone-matching-plan.md](tone-matching-plan.md), M7-1 and M7-2); the atlases were removed earlier (55490f9). The fixed tone topology they sampled is kept in `match/topology.py` for the signal and recording benchmarks | code, tests; `warm_start_benchmark_pr12.json`, the atlas benchmark JSONs |
| In-process plugin hosting spike (2026-09) | Rendering the original plugins through `pedalboard`'s JUCE host instead of the Swift server (`research/spike_pedalboard.py`) | Never driven from a generated preset (impossible for Morgan by that path) and never adopted; it targeted the retired original editions. Its measurements are kept in [measuring-against-the-plugin.md](measuring-against-the-plugin.md) | code, test |
| Their independent verification scripts | Fresh re-derivations of each October study (`docs/research/*-independent*.py`, the processing study's saved first attempt) | Retired with the studies they verify; some checked one another's source hashes | scripts, archives, transcripts |

The rules these studies set that still hold are elsewhere: the reserved set-3 split is spent
and guarded (`learn/set3.py`, `learn/set3_confirmation.py`,
[set3-heldout-confirmation-results.md](set3-heldout-confirmation-results.md)); reporting
by mean log ratio and wins/losses/ties beside any median (codex-continuation-review.md,
"What this changes"); AU work runs outside a sandbox that cannot list components.
The frozen set-3 confirmation manifest (`docs/set3-confirmation-inputs.json`) still names
some removed files by hash. It already refused before this cleanup (46 of its 159 pinned
files had changed), which is its purpose now that the split is spent.
