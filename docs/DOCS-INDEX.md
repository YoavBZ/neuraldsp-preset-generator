# Docs index

Start with **[ROADMAP.md](ROADMAP.md)**: where the product is, what comes next, and the
decisions so far. It is the one living plan; what it superseded (the product steps' history,
and the song-to-preset model's as it stood on 2026-10-19) is in
[roadmap-history.md](roadmap-history.md). Everything else here is a record: what
was declared, what was measured, and the research behind it.

## How this folder is kept

- **Each experiment is a pair, plus its data.** `<topic>-plan.md` is written and
  committed before anything is computed; `<topic>-results.md` records what came out;
  `<topic>.json` is the script's output. Changes to a plan after it is declared are
  added as dated amendments, never silent edits. The only edits made in place are
  path updates when files move.
- **Declarations are frozen.**
  - [heldout-listening-sw50r.md](heldout-listening-sw50r.md) is pinned by hash in
    code and stays byte-identical.
  - [listening-validation-plan.md](listening-validation-plan.md) is read by code,
    which requires the single trial hash in it, so it isn't edited either.
  - Other plans keep their text and gain only dated status notes at the top, or a
    note in this index.
- **Some files keep their paths because code reads them:**
  - `validation-datasets.json`, `validation-sources-2.json`, `validation-lags.json`;
  - `amp-reach.json` and `reach-sets.json` (the shortlist measurement);
  - `kill-tests-judge-lags.json` (the kill tests' `--lags` input);
  - the test fixtures `m6-paired-target.json`, `match-pipeline-set2-sw50r.json`,
    `rt60-synthetic-evidence.json` and `topology-*.json`.
- **Others keep theirs because frozen or shipped files cite them:**
  - `recordings-benchmark-sw50r.json`, which the frozen held-out declaration cites
    (its Tone King sibling moved);
  - `toneking-control-grid.json`, cited by the Tone King manifest;
  - `validation-crop-rules.json` and the listening-validation results files.
- **Closed experiments.** See the [JSON archive](EVIDENCE-OUTSIDE-GIT.md#archived-json)
  for generated outputs, checksums and how to recover them from git history.
- **`docs/research/`** holds the literature research rounds, oldest first (the
  research *tooling* is the top-level `research/` folder).
- **Status words in a record** ("running", "pending", "next") are as of its date. The
  current state is in ROADMAP.
- **Crop rules:** rule 1 (the loudest 10 s) cut the crops every experiment through the
  shortlist measurement used. Rule 2 (where the DI plays most) is for crops cut from now
  on ([validation-datasets.md](validation-datasets.md)). The product's own excerpt rule
  is in [reading-a-reference.md](../reference/reading-a-reference.md).

[Retired experiments](retired-experiments.md) lists the finished studies whose scripts
are now available through Git history. Commands in their plans describe the original runs.

## By workstream

**The board: the one measure** (current, since 2026-11-29)
- [board-plan.md](board-plan.md) (declared 2026-11-29 for tasks T1 and T2, from the planner's plan after an
  independent review, PASS WITH AMENDMENTS, seven binding, all applied; code `learn/board.py`, tests
  `tests/test_board.py`; ledger `board` `phase_board`, then `phase_board_draw`, `_now`, `_ceil`, `_seal`,
  `_day1_key`, `_day1_outcome`; seals on the branch `board`, merged into main at the 2026-12-06 milestone,
  `phase_board_milestone_main`, and brdd-1's seals at the second, 2026-12-07, `phase_board_milestone_main_2`):
  about 20 clean/crunch songs with the guitar exposed, 12 self-built from stored units with a known true preset (4 spares) and R1's seven real songs (the user's yes; up
  to five downloads to come; Hotel California's two leads kept as two parts). An entry outputs one preset per song
  and is read blind by ear against the song, paired per song, ties allowed, songs as the clusters. Day one reads
  brd-ceil (the true-DI search preset, a ceiling) over brd-now (today's product output, the current best) on the
  self-built songs; `BRD_TABLE` (`BRD-void`, `BRD-inverted`, `BRD-not-heard`, `BRD-heard`) decides, brd-now the
  current best in every cell. The power table is recomputed in tested code. Day one read BRD-heard (2026-11-30).
  **T3, brd-model** (declared 2026-11-30, its own section of the same plan; ledger `phase_board_model`, then
  `phase_board_entry_brd-model`, `_real_excerpts`, `_seal_v2`, `_read_model-1`, `_read_model-1_outcome`): the existing
  settings model as it is, one preset a song, read once (`model-1`) against brd-now on board version 2 (the 12 built
  songs and the kept real songs, with re-chosen excerpts and LOUDAR carriers, `loudar-moises` or `loudar-xlance`);
  `BRDM_TABLE` (`BRDM-void`, `-above`, `-split`, `-unknown`, `-below`) on the "all" and real rows together, the
  page-2 trigger on the rows and the D5 note with numbers. Not run.
  **T4, brd-search** (declared 2026-12-01, its own section of the same plan; code `learn/board_search.py`, ledger
  `phase_board_search`, then `_screen_draw`, `_screen_records`, `_screen_outcome`, `_transfer`, `_transfer_outcome`,
  `_plan`, `phase_board_entry_brd-search`, `_read_brds-1`, `_read_brds-1_outcome`): a song-only search over every dry
  setting through stock dry guitars, scored by `ts-embed` with a real-label band; a no-ears screen on 20 new built
  songs (`BRDS_SCREEN_TABLE`, deciding on d = rho_own − rho_wrong), a transfer check (`BRDS_TRANSFER_TABLE`), then one
  read `brds-1` against brd-model (`BRDS_TABLE`, with the score's hold). The board run was not launched (the transfer
  check's effect adverse by the score).
  **T4b, brd-rebuild** (declared 2026-12-01, its own section of the same plan; code `learn/board_rebuild.py` and
  `learn/board_rebuild_run.py`, the read in `learn/board_page.py`; ledger `phase_board_rebuild`, then `_plan`, `_stop`,
  `phase_board_entry_brd-rebuild`, `_read_brdr-1`, `_read_brdr-1_outcome`): brd-ceil's search through a dry guitar
  rebuilt from the song's own X-LANCE stem by a stored C′ net (recipe `cprime-xlance`), from brd-model's preset, on
  the 15 built songs; a carrier gate at zero renders; one read `brdr-1` against brd-model (`BRDR_TABLE`, with the
  score's hold). Read 2026-12-01: BRDR-unknown (underpowered).
  **T4b, brdr-2** (declared 2026-12-01, its own section of the same plan; code `learn/board_rebuild2.py` and
  `learn/board_rebuild2_run.py`; ledger `phase_board_rebuild_page2`, then `_plan`, `_stop`, `_entry`,
  `phase_board_read_brdr-2`, `_outcome`): brd-rebuild's second deciding page, on the 20 screen songs and the 3 spares,
  with the carrier gate pinned to its zero-render preview; the deciding row is brdr-2 alone at 90%, and the pooled row at
  95% sits beside. Read 2026-12-01: BRDR-unknown.
  **T4d, brd-rebuild-2** (declared 2026-12-02, its own section of the same plan; code `learn/board_retrain.py`,
  `learn/stem_pairs.py`, `learn/direc_stem.py`, `learn/board_retrain_run.py`, `learn/board_retrain_read.py` and
  `learn/stem_pairs_chain.zsh`; ledger `phase_board_retrain`, then `_pairs`, `_nets`, `_preview`, `_plan`, `_stop`,
  `phase_board_entry_brd-rebuild-2`, `_read_brdt-1`, `_read_brdt-1_outcome`): the rebuild net fine-tuned from October
  fold 0 on X-LANCE stems of self-built mixes (recipe `stemfit-xlance`, nets `stemfit-no1` and `stemfit-no24`), then
  brd-rebuild's search on the 35 built songs; one three-letter read `brdt-1` against brd-model (`BRDT_TABLE`). Read
  2026-12-03: BRDT-unknown.
  **T4b, brdr-3** (declared 2026-12-03, its own section of the same plan; code `learn/board_rebuild3.py` and
  `learn/board_rebuild3_run.py`, with the shared steps of `learn/board_rebuild2_run.py`; ledger
  `phase_board_rebuild_page3` and its amendment `_amend`, then `_draw`, `_models`, `_preview`, `_plan`, `_stop`, `_entry`, `_read_brdr-3`,
  `_read_brdr-3_outcome`): brd-rebuild's confirmation page on 12 fresh clean songs. Their own draw, build, separation
  and model path are sealed, and a zero-render preview is the gate. It decides alone at 90%, with the pooled clean row
  of the four pages at 95% beside. Read 2026-12-05: BRDR-above (7 / 0 / 2 on 9 deciding songs), audited; current best for clean built songs only.
  **Real-song step, cardcheck-1** (declared 2026-12-05, its own section of the same plan; code
  `learn/board_cardcheck.py`, `learn/board_cardcheck_run.py` and `learn/board_cardcheck_page.py`; ledger
  `phase_board_cardcheck`, then `_songs`, `_screen`, `_read_cardcheck-1`, `_read_cardcheck-1_outcome`): is a real-song
  card through a C′ rebuilt DI fair to brd-rebuild? Real cards (Keep/Drop) and a known-truth check on 20 built songs
  carded the real way (agreement, a_m, a_r, lean; `BRDK_TABLE`), a score screen first. BRDK-flips by the score
  (2026-12-05). Then `learn/board_rebuild_real_run.py` (ledger `phase_board_rebuild_real_presets`): brd-rebuild's
  presets on the 5 real songs for the user's own A/B in the plugin.
  **Next tracks** (declared 2026-12-05, U0, its own section of the same plan; ledger `phase_board_rebuild_page4`,
  `phase_board_split`, `phase_board_realamp`, `phase_board_scorecheck`): brdr-4 (brd-rebuild on backings fold 2 never
  saw), brd-split (a new crunch entry, read brdp-1, `BRDP_TABLE`), brda-1 (real-amp songs with a true DI, each preset
  through the true DI in the real backing; `BRDA_TABLE` keyed by its read id), and brdq-1 (a DI-free measure,
  declared only, the user's yes first). The current best is per kind and class (`board.current_bests`); every render
  record, entry and page key carries `render_path`, and a read refuses mixed paths. The census (C1,
  `learn/board_realamp.py` and `learn/board_realamp_run.py`; sealed `phase_board_realamp_census`) counts the
  real-amp songs with the power at the count. C2 (the same two files; declared `phase_board_realamp_c2`): intake at
  the default tiers, the Songs (the amp track in its own session's backing, placed by `place_mix`), the Song-only
  scope page, the entries through each song's leak-free C′ fold, the cards (each preset through the true DI at the
  measured lag) and the read per class row. brd-split's space (B1, `learn/board_split.py`; its runs not built: the
  scope change of 2026-12-06); brdr-4's backing builder (A1, `learn/board_backing.py`) and page (A2,
  `learn/board_rebuild4.py`, `learn/board_rebuild4_run.py`; declared `phase_board_rebuild_page4_code`).
  **brd-dyn** (declared 2026-12-06, its own section of the same plan; code `learn/board_dyn.py`,
  `learn/board_dyn_check.py`, `learn/board_dyn_chain.zsh`; ledger `phase_board_dyn`, `_premise`,
  `_premise_outcome`): a level stage learned on a frozen C′ for crunch dynamics; reads brdd-1 and brdd-2
  (`BRDD1_TABLE`, `BRDD2_TABLE`, keyed by read id). Its premise check P1 (`DYNP_TABLE`) runs first and can drop the
  route before any training. The code review's amendments: `phase_board_dyn_amend`.
  The crunch page brdd-1 (`learn/board_dyn_page.py`, `learn/board_dyn_page_run.py`; `phase_board_dyn_page`):
  read and audited 2026-12-07, BRDD-above, narrowly (`phase_board_read_brdd-1_outcome`): heard above brd-model on the
  13 built crunch songs where brd-dyn's route ran, 8/3/2, share 0.73 [0.54, 0.92]; 5 of 18 fell back; not shown
  beyond this page (by session, fresh DI files, outside the selection set: not known).
  **The clean route** (declared 2026-12-06, its own section of the same plan; code `learn/product_rebuild.py`, the
  stage, and `learn/product_parity.py`, the parity check; tests `tests/test_product_rebuild.py` and
  `tests/test_product_parity.py`; ledger `phase_product_clean_route`, later `_parity_plan` and `_parity_outcome`,
  on the render path `phase_product_render_path`): brd-rebuild's chain for clean songs in the product, crunch on the
  model path, brd-model's preset on any declared failure; parity on brda-1's 8 fold-2 songs by content hash
  (`PCR_TABLE`). Parity `PCR-within`; in the product since 0.7.132 (`scripts/model_preset.py`, `scripts/route_canary.py`;
  tests `tests/test_model_preset_route.py`).
  **The crunch route** (declared 2026-12-07, its own section of the same plan; the stage's levelling by class in
  `learn/product_rebuild.py`, the parity check `learn/product_parity_crunch.py` through `learn/product_parity.py`'s
  source adapter; tests `tests/test_product_parity_crunch.py`; ledger `phase_product_crunch_route`, later
  `_parity_plan` and `_parity_outcome`): brd-dyn's chain for crunch songs, parity on brdd-1's 13 deciding songs with
  its 5 fallbacks as sealed and the gate row (PCG). Parity PCR-within with PCG-acts (audited, CONFIRMED WITH
  CORRECTIONS): equal by the score, 5 of 13 exact, 10 of 13 the same sound (null rule, not heard). In the product
  from 0.7.133 (crunch → the rebuild route; brd-model's gate on both classes, crunch's by ML's D3 by the score).
  **Any Mac** (declared 2026-12-09, its own section of the same plan; code `learn/product_trace.py`, the trace and the
  starved run's table; tests `tests/test_product_trace.py`; ledger `phase_product_anymac`): the song-file path on any
  Apple Silicon Mac with the same presets. B1's canary rendered under a scratch HOME; U0 traces every read of the
  chain on the two sealed parity songs; `PCF_TABLE` (with the leak cell) reads the starved run (U5). U1's sealed records: `learn/product_records.py` (tests
  `tests/test_product_records.py`; ledger `phase_product_anymac_records`), read by `full_controls_c3.hold_for`,
  `full_controls_c1b.mic_lists` and `direct_stems.recipe_x_refusal` only where the sources are absent.
  U2 and U3: the bundle, its manifest, scan and training sources (`learn/product_bundle.py`, tests
  `tests/test_product_bundle.py`) and the starved run's runner (`learn/product_parity_anymac.py`, tests
  `tests/test_product_parity_anymac.py`); ledger `phase_product_anymac_bundle`, later seals `phase_product_anymac_plan`
  and `_outcome`. U3's reader of S5's references (the stock adopted): ledger `phase_product_anymac_references`.
  U5's starved run: PCF-exact on S5's references (ledger `phase_product_anymac_outcome`; U6's to-do in the plan).
  **brd-stemfit-lufs** (declared 2026-12-07, its own section of the same plan; code `learn/board_stemfit.py`,
  `learn/board_stemfit_check.py`, `learn/board_stemfit_chain.zsh`; ledger `phase_board_stemfit_lufs`, `_plan`,
  `_stop`, `_outcome`, `_october_plan`): the retrained stemfit nets with LUFS-only carrier levelling on clean,
  against brd-rebuild; the score cell SFL first (`SFL_TABLE`), page brdf-1 only on SFL-candidate. Run and audited
  2026-12-07: SFL-none, "not shown", by the score (+0.238 [−0.028, +0.503] on 18); no page.
  **brd-fx** (T5, declared 2026-12-08, its own section of the same plan; code `learn/board_fx.py` (the declaration,
  the block, draw and size rules, the FXK, FXW, SET and brde-1 outcomes), `learn/board_fx_build.py` (the wet twins,
  the X tail check, the out-of-family twins), `learn/board_fx_run.py` (Phase 1: the forms, the product's stages, FXK,
  D1 beside, the dev searches after FXK-go, FXW), `learn/board_fx_set.py` (the setter and its thresholds),
  `learn/board_fx_page.py` (Phase 3: the page's draw, builds, product runs, setter, entries, cards, hold, page,
  read and outcome; ledger `phase_board_fx_page`), and
  brde-1's page with the alone aid in `learn/board_page.py`; `BRDE_TABLE` in `learn/board.py`; ledger
  `phase_board_fx` and its later keys). Zero renders at declaration.
  - **The page brde-1 (2026-12-09):** BRDE-thin, certain, with no sitting (`phase_board_read_brde-1_outcome`,
    audited). The setter set no effect on any of the 28 songs, so brd-fx equals brd-prod.
  - **Parked by the user:** "Park, plan a delay detector". The product is unchanged.
  **brd-open, the stock-DI swap** (declared 2026-12-09, its own section of the same plan; code
  `learn/product_stock.py` (the declaration, the SDS and SDL tables, the candidate cut and checks, the controls, the
  answers, B3, the searches, the cards, the outcome, S5's adoption (`adopt-check`, `adopt`, `adopt-runs`), and B4's
  stock-record helpers for other product-path runners);
  ledger `phase_product_stock` and its later keys). The four stock DI sections swapped for CC BY 4.0 audio, read
  against brd-prod by the score on the 26 sealed parity songs. Zero renders at declaration.

  **brd-delay** (declared 2026-12-09, its own section of the same plan; code `learn/board_delay.py` (the declaration,
  the DLT, DLS and size rules, B2's E1e filter, the operating point), `learn/echo_asym.py` (the time-order echo
  measure), `learn/board_delay_screen.py` (the feature table, Phase 1's report, Phase 3's one held-out read),
  `learn/board_delay_twins.py` (Phase 2's wet and dry twins, their leak test and report),
  `learn/board_delay_fit.py` (the classifier, the levels, the operating point and the freeze),
  `learn/board_delay_page.py` (the census and the page draw); `BRDL_TABLE` in `learn/board.py`; ledger
  `phase_board_delay` and its later keys). Zero renders at declaration. Parked before the held-out read on
  2026-12-09 (the user's call; `phase_board_delay_stopped`, BRDL-stopped; the 28 held-out songs unread).

  **brd-ampfit** (declared 2026-12-09, its own section of the same plan; code `learn/board_ampfit.py` (the
  declaration, the AFN, AFG, BRDN and BRDG tables, the pickers, B6's freeze, the class gate, the forced start,
  ampfit-n3's read, the grid's outcome), `learn/board_ampfit_run.py` (ampfit-n3 and the grid: plan, search, feat,
  cards, outcome), `learn/board_ampfit_gridpage.py` (B4's changed-amp page brdg-1); ledger `phase_board_ampfit` and
  its later keys). The amp picked by searching each amp through the song's own rebuilt carrier. Zero renders at
  declaration. Parked on 2026-12-09 after the grid read AFG-open (the user's B4 pick;
  `phase_board_ampfit_outcome`; no brdg-1 page).

  **brd-tame** (declared 2026-12-13, its own section of the same plan; code `learn/board_tame.py` (the declaration,
  the trim-back, the lock, the replay, the reduced diagnosis, `BRDU_TABLE`), `learn/board_tame_run.py` (Phase 2 on
  the released songs), `learn/board_tame_page.py` (brdu-1's letters, level match, cards, install); ledger
  `phase_board_tame` and its later keys). The product's answer trimmed back, and a search with the level knob and EQ
  bands locked, read by ear on the released songs. Zero renders at declaration. Song sets (`--set`): the 5 sealed songs (default) and `released-2`, 6 more (cards 6–11).
  Phase 1 (declared 2026-12-15, ledger `phase_board_tame_trim`; code `learn/board_tame_built.py`, TMK in
  `learn/board_tame.py`): the built-song check on brda-1 and brdd-1, read TMK per class through the true DI. Read
  2026-12-15 (`phase_board_tame_trim_outcome`): TMK-keeps on both classes, no cost shown by the score on the built
  songs; crunch keeps, narrowly. Phase 5 (0.7.140): the product runs brd-tame's steps on both rebuild routes
  (`learn/product_rebuild.tame`).

  **brd-one** (declared 2026-12-16, its own section of the same plan; code `learn/board_one.py` (the declaration, the
  tables CLP, OCL, PARTS, CARRY, BRDU2, DRV, SCUT and SEARCH, the class pick, brd-one's chain and its search seam) and
  `learn/board_one_check.py` (Phase 0's runner: the class pick and the sfl-october levelling check),
  `learn/board_one_srch.py` (the two search checks' runner, DRV and SCUT); ledger
  `phase_board_one` and its later keys). One route for every song, the class picked from the song, one levelling;
  read as brdu-2 against brd-model on the released songs. Zero renders at declaration. Result 2026-12-16 (by the
  score, audited): CLP-open, OCL-cost, levelling 'switch' (a delegated decision agent), so brd-one equals brd-tame and
  is no new board entry; the search checks (DRV-drops, SCUT-folds) set nothing (ledger `phase_board_one_check`,
  `phase_board_one_check_decision`, `phase_board_one_srch`).

  **brd-dial** (declared 2026-12-16, its own section of the same plan; code `learn/board_dial.py` (the declaration,
  the ship gate, Cen, the effect merge, the leak rule and the tables DBK, DHR, DRT, DCL, DFX, DKS and BRDI),
  `learn/dial_fans.py` (the census and its leak table; U3's fan builder: the sealed draw, renders with C3's loudness
  refusal, separations, features, checks), `learn/dial_fans_chain.zsh` (the fans' chain: smoke, fans, train),
  `learn/dial_net.py` (dial-p and dial-t, the gradient check), `learn/dial_read.py` (Phase 0's runner: the bank
  read with its positive control; U4: the pilot's fits, net pick, DHR read, DHR-capped's re-fit, the pilot outcome,
  batches and the freeze's three stages with the product's amp pick, each gated on the sealed result before it) and
  `learn/dial_drt.py` (DRT, the real-amp transfer read: draw, mixes, separations, features, read); ledger
  `phase_board_dial` and its later keys, `phase_board_dial_bank` (Phase 0: DBK-reads, audited),
  `phase_board_dial_pilot_amend` (U3, U4 and the audit's corrections C1–C4), `phase_board_dial_pilot` and
  `phase_board_dial_pilot_outcome` (the pilot: DHR-drive-grow, audited), `phase_board_dial_freeze_amend` (DRT, the
  freeze's amp pick, the growth's end, the pilot audit's calls) and `phase_board_dial_growth_end` (the user's route
  call: the freeze reads the pilot, both brdi-1 letters dry); `learn/board_dial_run.py` (the entry runner: the dial
  preset in the product's own stage, the control, DKS, the released runs) and `learn/board_dial_page.py` (the brdi-1
  and brdj-1 pages)). One network sets every control from the separated guitar; read as brdi-1 against the product on
  the released songs. 6,476 renders and 3,043 separations so far (the pilot); nothing heard yet.

  **brd-multi** (declared 2026-12-17, its own section of the same plan; code `learn/board_multi.py`; ledger
  `phase_board_multi`): the product's search from three starts, the best kept by its own score; MSB by the score on the
  built songs, brdj-1 by ear only if MSB earns it.

  **Tone King X groundwork** (T11, declared 2026-12-19, its own section of the same plan; code `learn/board_tk.py`,
  `learn/tk_render.py`, `learn/tk_route.py`, `learn/tk_fit.py`, `learn/board_tk_now.py`, `learn/board_tk_page.py`; ledger `phase_board_tk`, amended 2026-12-23 by
  `phase_board_tk_amend` and `phase_board_tk_amend_2`, and 2026-12-24 by `phase_board_tk_amend_3`, `phase_board_tk_amend_4`, `phase_board_tk_amend_5`, `phase_board_tk_amend_6` and `phase_board_tk_amend_7`): the entries brd-tk-now, brd-tk-tame and brd-tk-dial, the control table, the outcome tables,
  the guards and the interfaces; the draw and the recipe are sealed; A1's rerun read TKR-ok and A2 TKS-works; Phase B has the user's yes, its code is in, and it has not run. A row per control is in
  [full-controls-plan.md](full-controls-plan.md#tone-king-x-every-manifest-key-111-2026-12-19).

  **The carrier's place, read by the phase** (2026-12-30, the full-flow audit's finding R-1, its own section of the same
  plan; code `learn/carrier_placement.py`, tests `tests/test_carrier_placement.py`; ledger `phase_product_carrier_placement`):
  the check of where the rebuilt guitar sits refused 7 of 84 built songs wrongly; the new reading takes all 7 and loses none.
  Runs sealed under the old one ask for it by name. Product 0.7.147, on the user's yes.

  **Small faults from the full-flow audit** (2026-12-30, its own section of the same plan; ledger `phase_flow_audit_fixes`) and
  the song-file route's checks (`scripts/model_preset.py`, tests `tests/test_model_preset_stages.py` and
  `tests/test_silent_stock_render.py`): wrong or stale inputs stop with a reason. Product 0.7.149.

  **brd-clear, the stop test** (declared, run and audited 2026-12-30, its own section of the same plan; code `learn/board_clear.py`,
  `learn/clear_inputs.py`, `learn/clear_settle.py`, tests `tests/test_board_clear.py`, `tests/test_clear_inputs.py`,
  `tests/test_clear_settle.py`; ledger `phase_board_clear_rank`, `_twog`, `_record`, `_outcome`, `_outcome_audited`): does the
  product's search come closer when it plays through every guitar the stem holds? Not known, by the score, by session
  (`CLE-unknown`). It makes no preset for the board, and no training is asked for.

  **brd-lone, its first listening page** (declared 2027-01-01, its own section of the same plan; code `learn/lone_hear.py`, tests
  `tests/test_lone_hear.py`; ledger `phase_board_lone_hear`): can one fixed chain clean the other guitars out of the separated guitar? 6 songs
  by ear, zero renders; five cells decide what comes next. It makes no preset for the board.

**The plugin itself**
- [model-path.md](../reference/model-path.md): `generate`'s audio matching, the default for a clean or crunch Morgan
  part given an audio file of the song: both take the rebuild route (clean brd-rebuild, crunch brd-dyn with loudness-only levelling),
  any stop the model's preset with the route named; since 0.7.139 the rebuild route's output gain is set by the
  model's loudness step too (B1), with any clamp's shortfall on the route line; since 0.7.140 brd-tame's trim-back and
  level condition run before it. Current (0.7.142).
- [songfile-setup.md](../reference/songfile-setup.md): setting audio matching up on another Apple Silicon Mac
  (`scripts/songfile_setup.py`: status, plan, install, verify): the downloads with their sources, sizes and licences,
  U5's measured numbers, the platform limits and the X 1.0.0 pin. Current (0.7.142).
- [measuring-against-the-plugin.md](measuring-against-the-plugin.md): what the plugin
  does, measured. Current, and the reference the packs cite.
- [masx-only-plan.md](masx-only-plan.md): the product on the X editions only (0.7.131, 2026-12-05): Morgan renders,
  reads, writes and installs for Morgan Amps Suite X, Tone King moves to its X pack, the original Tone King's pack is
  retired. Phase 2 ran and was audited (`phase_masx_product_checks_outcome`): Morgan X at parity and bit-identical to
  learn's renderer, its EQ basis shipped; the listening page pre-rolls 1.5 s on X; Tone King X's baselines unconfirmed. Last section: the ML session's X
  recipe check on main (`check_recipe` on X against `phase_board_x_recipe`).

**Measuring closeness: the judge** (current)
- [measuring-closeness.md](measuring-closeness.md): what the judge is, and why it
  superseded the v1–v3 search objectives as the measure of closeness.
- [listening-validation-plan.md](listening-validation-plan.md) →
  [results](listening-validation-results.md): validated for clear clean-to-crunch PR12
  differences.
- [no-di-rule-under-the-judge-plan.md](no-di-rule-under-the-judge-plan.md) →
  [results](no-di-rule-under-the-judge-results.md): void, so the no-DI figures stay
  unconfirmed.
- [judge-spec.md](judge-spec.md): the properties any judge version must have, each tested
  (`tests/test_judge_spec*.py`); the current judge breaks five, v2 three.
- [judge-v3-plan.md](judge-v3-plan.md) → [results](judge-v3-results.md): judge v3, a
  floor from both sides in hearing's units; holds all 18 spec properties, keeps every
  standing comparison's sign, changes about half the picks. Adoption waits for listening.

**Validation data** (current)
- [validation-datasets.md](validation-datasets.md): the development and held-out sets,
  crop rules, lags.
- **Trusted data only (the user, 2026-10-22):** measurements, training, tests and listening
  pages use a reviewed trusted set, and dirty tracks are excluded, not flagged. The user's
  listening verdicts on the data-review pages (amp and mic tracks, suspected doubles, DIs) define
  the set; rule-based measures only name candidates for that review
  ([ROADMAP](ROADMAP.md), step 0; [ML plan](research/ml-plan-2026-10.md) §5). *Since 2026-10-23
  (the [trusted-data plan](trusted-data-strategy-plan.md)): a measured verification fail excludes
  and the ear decides the rest; T0 ran, and the user's ear finished it on 2026-10-25 (V-real 10
  parts in 7 bands; the training pool holds almost no clean or crunch playing).*
  - The data-quality audit ([record](data-quality-audit.md),
    zero renders): stems carry a median 45% of power above the matched render, and within each
    band the most contaminated third scores worse on the sound gate; doubles stay in the
    training backings; DIs are clean; labels are exact; bleed sits in the live-room amp and mic
    tracks.
  - The cleaning plan ([PR #273](https://github.com/YoavBZ/neuraldsp-preset-generator/pull/273)):
    it recommends rebuilding the affected examples without the offending backing tracks, rather
    than dropping them (about 4k renders, at most about 13.8k if the live-room tracks count).
    Reviewed (go, with changes); the user chose "the best approach"; implementation in progress.
    *Since 2026-10-23: its step 2 becomes the trusted-data plan's T2 SES arm.*

**Song-only shortlist** (measurement scripts retired, audition page retained)
- [song-only-shortlist-plan.md](song-only-shortlist-plan.md) →
  [results](song-only-shortlist-results.md): research not shown to beat the template or
  a random list; choosing by ear (a perfect one) helps.
- [listening-check-plan.md](listening-check-plan.md), with its fixed inputs
  `listening-check-inputs.json` → [results](listening-check-results.md): inconclusive
  (a void sitting); for some songs the listener could not find the guitar or compare
  tone across different notes.
- [generate-routing-plan.md](generate-routing-plan.md), with its part list and run map
  → [results](generate-routing-results.md): **routing costs** (clean parts sent to
  crunch by genre or song-level write-ups; `generate` now installs the neighbouring
  starting point too); research edits undecided.
- [generate-routing-recheck-plan.md](generate-routing-recheck-plan.md) →
  [results](generate-routing-recheck-results.md): **the new routing rule helps**
  (−0.081 against the old skill, in-sample).
- [starting-preset-listening-plan.md](starting-preset-listening-plan.md), with its
  part list → [results](starting-preset-listening-results.md): **heard** (17 of 21,
  in-sample, one listener).
- [clean-start-breakup-results.md](clean-start-breakup-results.md): on the open-chord
  riff, the SW50R and AC20 clean baselines break up but play clean turned down; the PR12
  ones are clean or borderline (one listener, not blind; a linearity measure agrees).
- [clean-start-volume-listening-plan.md](clean-start-volume-listening-plan.md) →
  [results](clean-start-volume-listening-results.md): on 13 real clean parts, the
  turned-down AC20 start was closer (9 of 12, weakly: 4 of 7 without bleed), SW50R's not (5 of
  11), PR12 mostly can't tell (blind trials, one listener).

**Song-to-preset research and amp choice** (active; individual methods noted below)
- [supervised-model-plan.md](supervised-model-plan.md).
- Kill tests: [kill-test-k3-plan.md](kill-test-k3-plan.md),
  [kill-test-results.md](kill-test-results.md),
  [kill-tests-pr12-plan.md](kill-tests-pr12-plan.md) →
  [results](kill-tests-pr12-results.md).
- [amp-identifiability-plan.md](amp-identifiability-plan.md) →
  [results](amp-identifiability-results.md).
- [amp-reach-plan.md](amp-reach-plan.md) → [results](amp-reach-results.md).
- [quick-checks-plan.md](quick-checks-plan.md) → [results](quick-checks-results.md).
- [preset-model-poc-plan.md](preset-model-poc-plan.md) →
  [results](preset-model-poc-results.md): a trained network on PR12. Not passed, but it
  reads part-specific information.
- [di-robustness-plan.md](di-robustness-plan.md) → [results](di-robustness-results.md):
  the judge through a wrong DI.
- [di-recovery-plan.md](di-recovery-plan.md) → [results](di-recovery-results.md):
  rebuilding the DI. Not passed on clean PR12;
  [set-3 results](di-recovery-set3-results.md): strong against the clean default; against
  a constant, a conditional pass on SW50R only.
- [set3-heldout-confirmation-plan.md](set3-heldout-confirmation-plan.md): approved
  one-time SW50R confirmation, with PR12 secondary (2026-10-08). Inputs were committed
  before held-out audio was read; the procedure remains frozen.
- [set3-heldout-confirmation-results.md](set3-heldout-confirmation-results.md): neither
  amp passes under either timing. Independent numerical/audio checks agree; this
  learned method does not ship. Full evidence is linked from the result.
- [driven-baseline-results.md](driven-baseline-results.md): a fixed driven factory preset
  per amp beats the clean template on every reserved crunch and high-gain part (SW50R,
  PR12), and loses on clean parts. `generate` now starts distorted Morgan parts from it.
  Fallback for judge refusals through a rebuilt DI: `learn/rebuilt_judge.py`.
- [set3-gap-split-plan.md](set3-gap-split-plan.md) → [results](set3-gap-split-results.md):
  where the rebuilt DI loses the preset choice. The rest of the waveform accounts for 87%
  of the gap, level 13%, the mask 0; matching the long-term spectrum hurts.
- [di-network-v2-plan.md](di-network-v2-plan.md) → [results](di-network-v2-results.md):
  neither longer training nor set 3's guitars moved the picks. Every DI network so far
  had its bottom levels dead (a shut GLU gate, 86% of the weights).
- [rebuilt-di-lowpass-plan.md](rebuilt-di-lowpass-plan.md) →
  [results](rebuilt-di-lowpass-results.md): cutting the rebuilt DI above 3 kHz misses
  the bar by 0.0009 (−0.049, 23 better and 5 worse); adopted by the user's decision.
- [di-network-v3-plan.md](di-network-v3-plan.md): repairing the network's bottom levels.
  Both pre-checks failed; training learns to ignore the bottom either way.
- [sim-real-gap-plan.md](sim-real-gap-plan.md) → [results](sim-real-gap-results.md):
  real rooms and mics are not the lever. The rebuild is less coherent with the true DI
  than its own input, so the training loss is.
- [Retired experiments](retired-experiments.md): the set-3 development diagnostics, the
  October DI-recovery pilots and lab controls with their verification scripts, the
  DI-free distances, the DI-free reranker and our tone encoder. Removed 2026-12-12;
  their corrected readings are in [codex-continuation-review.md](codex-continuation-review.md).
- [Direct preset-ranker proposal](research/direct-preset-ranker-proposal-2026-10-09.md):
  source-only alternative using real development stems and saved average-guitar
  labels. Not declared; metadata admission, complete guitar targets and target
  interpretation remain unresolved. Its proposed equal-weight compromise is not adopted.
- [Different-equipment development data audit](research/native-guitar-development-data-2026-10-09.md):
  EGFxSet is a conditional hardware-pedal feasibility candidate; pairing and
  recording quality remain unverified. ToneTwist external amp releases have
  unresolved upstream/repack rights. No audio downloaded or new study declared.
- [Transfer-method source follow-up](research/di-transfer-method-followup-2026-10-08.md):
  published recovery/search and augmentation choices, with explicit synthetic-data
  limits. Research hypotheses only; no new model or training run selected.
  No audio or model-asset access.
- [separator-upgrade-plan.md](separator-upgrade-plan.md) →
  [results](separator-upgrade-results.md): open separators (Mega-53, X-LANCE) and pan
  isolation against htdemucs_6s. About +1 dB SNR; not passed.
- [avg-measure-listening-plan.md](avg-measure-listening-plan.md) →
  [results](avg-measure-listening-results.md): the average-guitar measure, passed 23 of 24.
- [fixed-level-rescore-results.md](fixed-level-rescore-results.md): past choices re-scored
  under the fixed-level measure and band-clustered statistics. The 3 kHz cut helps
  (−0.07); the edge over a fixed preset (−0.14) is a forked development lead.
- [underdrive-trim-plan.md](underdrive-trim-plan.md) → [results](underdrive-trim-results.md):
  playing the rebuilt DI quieter halves the under-drive but doesn't improve picks; futile.
- [judge-v2-plan.md](judge-v2-plan.md) → [results](judge-v2-results.md): a fixed band set
  for the judge; half of its stronger result is a masking-floor artefact.
- [di-loss-plan.md](di-loss-plan.md): a waveform-keeping training loss; the pre-check failed
  (no gain in coherence, worse spectrum).
- [toneking-baseline-plan.md](toneking-baseline-plan.md) →
  [results](toneking-baseline-results.md): **adopted.** Fixed Tone King factory presets
  per gain class, made dry: Vintage Trem for clean (about 12% closer than the plugin's
  Default on held-out parts) and Squishy Lead for crunch (thin evidence, 3 bands).
- [set5-test-plan.md](set5-test-plan.md) → [results](set5-test-results.md): on fresh set-5
  bands the corrected network picks better than the old one (crunch, fragile); it only
  matches `generate`'s crunch start.
- [validation-set5.md](validation-set5.md): set 5, a fresh held-out set (7 new bands; first
  use by the set-5 test).
- [validation-set6.md](validation-set6.md): set 6, MedleyDB, held out and unused. MedleyDB
  names no DI, and no automatic DI-role rule held up (amendment 1). The user then labelled
  DIs by ear, and a validation round passed (amendment 2). That gives **5 parts**: 3 crunch
  in scope (Little Tybee, and Port St Willow ×2) and 2 high-gain report-only. No clean DI.
  35 of its 73 songs are in MUSDB18's train subset (HTDemucs's training data) and are
  marked. For a stem test, only Little Tybee is in scope.
- [residual-di-plan.md](residual-di-plan.md) → [results](residual-di-results.md): the MPS
  gradient bug (every DI network trained on a corrupted spectral gradient) is fixed. The
  corrected network picks better, marginally and on crunch only (the second seed
  didn't confirm it: under-powered). A residual pass-through network is futile.
- [knob-ceiling-plan.md](knob-ceiling-plan.md) → [results](knob-ceiling-results.md): the first
  measurement of *generating* settings rather than ranking the menu. By the judge, on
  development and with the true DI, a knob search beats the best menu preset by about 19%
  (14/14 bands), plus 8% from the EQ. The gain is part-specific, and a blind check (one
  listener) chose the search on 7 of 7 trials. Lower bounds.
- [cprime-folds-plan.md](cprime-folds-plan.md) → [results](cprime-folds-results.md) (ML plan
  step 1): C′ for folds 0, 1 and 3. All three pass the network check (audited).
- [knob-ceiling-2-plan.md](knob-ceiling-2-plan.md) → [results](knob-ceiling-2-results.md) (step
  2): pedals add a little, consistently; time effects are kept only when they clearly help;
  an effect left off on a dry record is correct.
- [label-table-plan.md](label-table-plan.md) → [results](label-table-results.md) (step 4):
  menus and stems for 59 clean and crunch development parts.
- [song-settings-plan.md](song-settings-plan.md) → [results](song-settings-results.md) (step 3):
  against the starting preset, the true-DI search gets −0.269, arm A (rebuilt-DI search)
  −0.078, and arm B (a settings model) +0.035. Audited; the audit artefacts are in
  [audits/song-settings-control-2026-10-15](audits/song-settings-control-2026-10-15/README.md).
- [arm-a-levers-plan.md](arm-a-levers-plan.md) → [results](arm-a-levers-results.md): arm A's
  current best is a 52-render search shrunk halfway to S (−0.083 [−0.135, −0.032]); the declared
  rule chose the unshrunk search, and the shrink is the user's judgement call. The rebuild has no
  usable local ranking near S. Artefacts are in
  [audits/arm-a-2026-10-16](audits/arm-a-2026-10-16/README.md).
- [arm-a-listening-plan.md](arm-a-listening-plan.md) → [results](arm-a-listening-results.md): one
  listener chose arm A's current best over S on 4 of 4 trials where a difference was heard.
- [ks-ceiling-extend-plan.md](ks-ceiling-extend-plan.md) → [results](ks-ceiling-extend-results.md):
  the true-DI search continued to a stop reaches −0.293 [−0.378, −0.207] against S (from −0.269),
  with 17,550 extra renders; arm A's share becomes 27%.
- [local-objective-plan.md](local-objective-plan.md) → [results](local-objective-results.md):
  what makes the song-only objective rank nearby settings. Experiment 1: the DI and stem errors
  partly cancel, single fixes undecided. 1b: a perfect separator feeding the rebuild and the
  reference closes about 44% of the gap. 1c: on the instrumental context, Mega-53 recovers about 43% of 1b's gain. 1d: the
  separator-robust C′ in the rebuild gives no gain (−0.127 [−0.256, +0.003] on the htdemucs stem,
  −0.051 [−0.166, +0.065] on Mega-53); C′ stays.
- [arm-a-mega53-plan.md](arm-a-mega53-plan.md) → [results](arm-a-mega53-results.md): arm A with
  Mega-53 against htdemucs. On fresh full mixes Mega-53 leans better, a tie (−0.017 [−0.039,
  +0.004]), so htdemucs stayed then (Mega-53 is the ML default since 2026-10-19). Arm A's recipe on fresh full mixes reads −0.028 [−0.064, +0.008]
  against S (−0.083 on the reused development parts). 30,102 renders.
  Amendment 2: a perfect DI alone gains nothing (+0.040 against H). Amendment 3: perfect separation
  (the amp track as target and rebuild source) gains −0.066 [−0.090, −0.042] over H, and the true DI
  on top a further −0.080 (ZT − S −0.174); 13,986 renders.
- [stereo-and-mix-check-plan.md](stereo-and-mix-check-plan.md) → [results](stereo-and-mix-check-results.md):
  Mega-53 becomes the ML default. Stereo: centred targets lose nothing to the mono fold, and on a
  panned model the target's own channel gains +1.6 dB while a blind estimate gains +0.3. Our mixes
  are unity sums, so the in-song guitar is the raw track; no session ships a master. Zero renders.
- [mix-previews-results.md](mix-previews-results.md): the released mixes of 10 songs and
  Sound On Sound's remix of Signs use the same takes as our multitracks (Signs is "partial" from
  repeated sections, not edits). All 17 stage F crops there are covered. Mega-53 on the real mix
  loses 0.62 dB SNR against the raw track (0.31 with a per-stem lag; single tracks are shifted, and
  some flipped, in the real mix). In SNR, mastering adds little. Zero renders.
- [separation-finetune-plan.md](separation-finetune-plan.md) → [Step 0 results](separation-step01-results.md): how to improve target-guitar
  separation. Zero-render ceilings first (the class ceiling and free test-time fixes), then an
  oracle class arm in arm A (about 7k renders) decides between fine-tuning Mega-53's class head
  and a conditioned one-guitar separator; MPS training needs the loss off the device. Training
  cancelled, then allowed again the same day (user, 2026-10-20): fine-tuning or adapting an
  existing separator on this Mac is fine; a newly trained separator and rented machines are not.
- [xlance-screen-plan.md](xlance-screen-plan.md) → [results](xlance-screen-results.md): X-LANCE
  against Mega-53 fast as the build's separator (zero renders). The full chain: same SNR, mel-range
  LSD −1.82 dB, 1.78× the CPU time (pass, over budget). Amendment 1, gtr_mss alone: same SNR,
  mel-range LSD −2.30 dB, 1.01× the CPU time. On MPS it ran at 0.988× Mega-53 (the direct
  model's pilot), and it became the full build's separator (amendment 2, 2026-10-21).
- [stereo-side-plan.md](stereo-side-plan.md) → [results](stereo-side-results.md): the pan side
  as a separation hint, on synthetic pans of stage F (zero renders). With the side known, keeping
  the target's channel of a stereo Mega-53 stem gains +1.50 dB at ±0.6 pan, and the MDX23C centre
  model gains +1.35 on a centred lead against hard-L/R rhythms. Neither reaches the +2 dB step (a
  gain to build on). Blind side picks follow the louder other guitars and lose; the ILD mask and
  Wiener don't help. Audited.
- [rebuild-gap-plan.md](rebuild-gap-plan.md) → [results](rebuild-gap-results.md): where C′'s
  rebuild loses ranking with a perfect stem. A structured short-time magnitude error, mostly above
  2 kHz; phase and rotation are minor. A fixed EQ (`dep_eq`, +0.133 [−0.009, +0.276]) and a
  ranking-trained rebuild (`rank`, +0.075 [−0.031, +0.182] against C′) lean better; `rank` seems to act as a
  learned long-term EQ (post hoc), and neither reduces the short-time treble error. 18,981 renders.
- [rebuild-tone-plan.md](rebuild-tone-plan.md) → [results](rebuild-tone-results.md): a C′
  fine-tune with an offset-removed 2–8 kHz short-time magnitude loss (`stm`), a leak-free long-term
  EQ and a second seed of `rank`. `stm` lowered its target error on every part, with no measurable gain in
  rendered ranking (+0.012 [−0.023, +0.047]; on top of the EQ −0.012); the leak-free EQ (+0.132 [−0.030,
  +0.294]) and `rank`'s second seed (+0.099 [−0.036, +0.233]) lean positive, undecided. Next
  proposed: an oracle dose probe of the short-time component. 8,280 renders. Audited.
- [dose-probe-plan.md](dose-probe-plan.md): an oracle dose probe on top of the leak-free EQ:
  25/50/100% of the true offset-removed short-time magnitude in 2–8 kHz, the full-band true
  magnitude (one resynthesis, or Griffin–Lim) and a time-shifted control, with the long-term
  balance held. Does the short-time magnitude carry the remaining half of the gap, and which E_st
  cut matters? → [results](dose-probe-results.md): the full-band field (one resynthesis, C′'s
  phase) recovers 0.74 [0.50, 0.86] of what the EQ leaves (+0.116 [+0.045, +0.187]); 2–8 kHz on
  E_st's mask only 0.25 (+0.039), below it; Griffin–Lim adds nothing; dose shape and control
  undecided. Option 2 only as a full-band head, ceiling `full100`, gated on a full-band error.
  7,448 renders. Audited.
- [audits/dose-stop-2026-10-18.md](audits/dose-stop-2026-10-18.md) → [audits/start-transient-2026-10-18.md](audits/start-transient-2026-10-18.md):
  why the dose probe stopped (a render after a change of plugin state starts louder for about 4 s),
  then eleven render scripts checked for it. No audited merged decision changes (arm B and
  DI-recovery scripts not yet audited); part C is exposed but
  probably harmless. Rule: a discarded priming render after any process start, amp or DI change.
- [multi-section-plan.md](multi-section-plan.md) → [results](multi-section-results.md): every
  10-s section where the guitar plays, not one crop. Step 1 (zero renders): 507 sections on 38
  development parts, about 13× the audio of one crop each. Step 2 (true DI, 19 parts, 10 bands):
  fitting three sections at once carries a little better to held-out sections than fitting one
  (−0.018 [−0.030, −0.005]) at more renders; at equal renders not shown; one section keeps about
  0.87 of its gain elsewhere in the track; the tone curve tracks where sections disagree, most on
  Cambridge. 21,647 renders. Audited.
- [cprime-sep-plan.md](cprime-sep-plan.md) → [results](cprime-sep-results.md): C′ fine-tuned on
  separator residuals; a small envelope gain, inside the noise on stems and as large on the amp
  track (zero renders).
- [clean-di-library-plan.md](clean-di-library-plan.md) → [results](clean-di-library-results.md): a
  screened library of the development DIs (237 DIs; hum, hiss, clipping, dropouts, bleed, DC and
  near-silence per 10-s section; zero renders; 134.7 clean minutes after amendment 3's hum rule),
  two blind listening checks of the screens, and part
  B, known-answer test songs rendered through chosen presets (declared; renders later).
- [known-answer-b1-plan.md](known-answer-b1-plan.md) → [results](known-answer-b1-results.md): part
  B's pilot B1, four known-answer songs (Heather Jane, Bourbon, Collide With Me, Still Flyin')
  rendered through drawn presets and mixed back, arm A's recipe scored against the exact truth. The
  pipeline is exact; arm A against S +0.001 [−0.523, +0.524] over 3 bands, undecided, the spread
  driven by Heather Jane; B2 proposed at the pool's cap (up to 4 fresh songs). 17,290 renders.
  Audited.
- [pretrain-set-plan.md](pretrain-set-plan.md) → [results](pretrain-set-results.md): part C, a
  labelled pre-training render set from the clean DI sections (Morgan, clean to crunch, record-like
  mixes built at training time), sized by a learning-curve pilot. On true mixes of held-out bands
  the knob error flattened between 20k and 40k (Δ +0.0012 [−0.0020, +0.0045]): STOP, no
  extension; the guitar alone and training-style mixes still improve. In-domain, not real-song.
  43,060 renders, 3.68 GB. Audited.
- [direct-existing-plan.md](direct-existing-plan.md) → [results](direct-existing-results.md): part C's
  existing 40k models scored on stage F without training (D − S +0.033 [−0.053, +0.119], a tie
  leaning worse), and the judge re-run through the raw DI (rebuilt-DI contrasts unchanged; on the
  known-answer songs the measure DI caps the exact truth at 0.55 of S). 852 renders. Audited.
- [direct-model-stems-plan.md](direct-model-stems-plan.md) → [gate 1 results](direct-model-stems-gate1-results.md), [pilot results](direct-model-stems-pilot-results.md), [steps 3–4 results](direct-model-stems-results.md): the direct model with realistic stems
- [data-cleaning-options.md](data-cleaning-options.md): cleaning the direct model's data under the user's rule (only trusted data, no dirty tracks; 2026-10-22): a review of the first proposal, options compared, and the declared plan (the user chose the rebuild route): a per-section take level of the target's own part in each backing track (−30 dB, injection-checked first), a paired R_in rebuild read on step 3's model, then a retrain on the rebuilt trusted pool; code `learn/data_cleaning.py`
- [ml-pipeline-review.md](ml-pipeline-review.md) (data: [ml-pipeline-review.json](ml-pipeline-review.json), checks `learn/pipeline_review.py`): the direct model (D_CC, D_F5) reviewed as 38 small steps, from choosing the DIs to the V-real readout (2026-10-30, at the user's request; zero renders, decides nothing). Each step has its code, a status (OK, Problem, Suspect, Unchecked), its evidence, a candidate fix and a test. Finds the model reads almost none of the sound even on its own held-out made-up songs (5 of 85 knobs, a few switches weakly), and that the training average it falls back on leans worse than S on V-real (+0.092, undecided); S was chosen on choice sets that hold 8 of V-real's 11 clips. It proposes tests P1–P7, cheapest first. Living: each step gains a dated line when its test runs.
- [ml-deep-review-2026-11.md](ml-deep-review-2026-11.md): an independent review of every fundamental part of the flow (scoring, reading skill, model, features, extraction, labels, evaluation; 2026-11-05, at the user's request; zero renders, independently audited, adopts nothing itself). Each finding says who verified it; it lists its own errors and the data it touched outside the limits.
- [efficientat-results.md](efficientat-results.md): by the score on the development sets, frozen EfficientAT adds 0.6% over mel statistics on GOAT and is undecided on BKS, tuning it on plugin rows changed nothing, and it failed as a judge; a post hoc three-way reader is a lead against masked FT (2026-11-06). By one listener's ear on 13 cards the search's labels are heard closer than the starting preset, and that reader's lead over masked FT does not survive correction (2026-11-07). By the knob read, reading more of a take sharpens answers slightly; by the score it is undecided, on a test too small to see the size the knobs suggest (2026-11-07).
- [efficientat-plan.md](efficientat-plan.md) (code `learn/eat_*.py`, ledger `efficientat`): the user-approved study of EfficientAT, a pretrained audio tagger, as frozen features, a judge term and, on a further yes, a fine-tuned body (2026-11-06), each tested in isolation.
- [judge-screen-results.md](judge-screen-results.md): five existing judges against one listener's ranks of whole presets on 36 development cards; none beats J0, v3 leans worse, and `J-f6` leans worse on the forced ranks, none is named for H4b's page (2026-11-08).
- [judge-screen-plan.md](judge-screen-plan.md) (code `learn/judge_screen.py`, ledger `judge-screen`): the screen of the judges we have on the stored blind pages of whole presets, CPU only, nothing fitted, with the rule for testing a named judge on H4b's fresh page (2026-11-08).
- [model-comparison-results.md](model-comparison-results.md): by the score, no model type is shown better than masked FT on the development sets, and two plain ridges are undecided against it; by knob, no hand-built input is shown better than mel statistics; J0 stays (2026-11-06).
- [model-comparison-plan.md](model-comparison-plan.md) (code `learn/bakeoff*.py`, ledger `model-comparison`): the user-approved comparison of model types, inputs and judge terms against masked FT on the development sets, after [the research report](research/model-features-judge-fit-2026-11.md) (2026-11-05); adopts nothing.
- [score-ear-plan.md](score-ear-plan.md) (code `learn/score_ear.py`, ledger `pipeline-fix`, `phase_n10b`, `phase_n11`, `phase_n12`): the score against the ear on every stored blind page, and a blind page on 9 other bands, songs some models may have seen. Results in the pipeline plan, F65 (stored pages) and F66 (the wide page, 2026-11-08).
- [heavy-cleanup-plan.md](heavy-cleanup-plan.md) ([retired code](retired-experiments.md), ledger `pipeline-fix`, `phase_h1` to `phase_h4_outcome`; closed 2026-11-09, F68: no retrained variant shown better than FTm): too-heavy recordings out of W's plugin rows and the test sets, on the line the keep-or-drop answers set; the dry-render pilot first (F67); Amendment 1 replaces the drive meter with a tone-free flatness and adds a plugin check page; H4 declared and read (F68). Results in the pipeline plan, F67 on.
- [pipeline-fix-plan.md](pipeline-fix-plan.md) (code `learn/pipeline_fix.py`, ledger `pipeline-fix`): the plan to fix and verify every finding of the pipeline review (2026-10-31, at the user's request). Re-evaluates the roadmap (yardstick first, then the training data, then where the tone is lost, then the fix, then scale), closes each non-OK step as Fixed, Ruled out, Limit, measured or User decision, and runs the review's tests: P5 (S re-picked without V-real), P6 (the class input), the doubles re-rendered with the target's full setting, P1 (memorise), P2's ladder of inputs (clean target, target in its backing, mix, stem) read by knob and by sound, on new settings and new songs, then P3 and P4 on V-real as measurements and D_fix. Folds in and supersedes the F20 draft (PR #345). Reviewed (12 required changes, all made). Phase 5 (findings F29–F38): backing variety at scale, the amp-track bleed check's flaw, the transfer read on reamped tracks, the readout re-centred on S, and 5B.2 (a true-DI search ceiling on reamped tracks, a real-amp centre, real rows in training on one and two stages of labels, preset-only draws, and a recording oracle that shows the per-track gap is the model's reading); 5C (F37), many recordings from GOAT's capture renders (pilot): a per-track reading learned in domain (better than the matched centre and the shuffled-label control), not shown on real reamps; a lag check across earlier reads found none affected; 5D (F38), a real-amp panel across 7 bands: the per-track reading not shown, a GOAT-label centre beats S across the bands. D_fix (F39): real rows at a quarter of each epoch cost the plugin read (FS and NS worse than P2b-wide24), so it is not built as is. Its amendment (F40): a third of the share still costs the plugin read; a tenth is not shown worse on it but loses the real-amp read (BKS reads about where P2a, a model without real rows, does), so no share in the joint recipe gives the gain without the cost. D_fix on V-real (F41, at the user's direction, the plugin read a cost beside): level with S on held-out real songs, clearly better than the same recipe without real rows (−0.192, 7 of 7 bands). FT (F42, plugin renders as pretraining, tuned on the real rows): better than D_fix on real reamps (−0.055), level with S, D_fix and a real-amp centre on held-out real songs; a scoring audit found no calculation error. F43: about 80% of FT's lead over S on real reamps is its drive. F44 (the judge against the ear, a blind page): the judge weighs treble well above the ear, drive above it and reverb below it; F45 (the same on headphones): the mismatch holds and grows, every large effect re-heard heard clearly or very; a revised judge with a term for time effects and less weight on steady treble, checked on a fresh blind page, comes before more recordings are scored. F46 (that revision's zero-render stage): 6 dB tone shelves mostly barely heard; neither candidate removes a within-preset mismatch, so neither is built. At the user's direction (no human in the product loop) J5, the judge plus a carry-over part for what time effects add, was checked on a fresh blind page (F47): on a chord DI the effects were barely heard and J5 ranked the page worse than J0 (−0.224 [−0.351, −0.063]; −0.135 [−0.259, +0.031] without the offline anchors), so it is not adopted and J0 stays. The user chose an effects route instead: a blind reader of reverb and delay on the separated stem; its first test (F48) finds the product's own measures read neither effect on chords, so the reader is learned (E1); the learned reader (F49) hears on/off on the stem a little and no knob's error beats a draw-aware prior, while a training-free peak picker finds the echo's time on the clean target, so E1c adds a learned lag head; it reads delay time on neither the stem nor the mix (F50): for these readers on the stored features the echo's time is lost when the backing is added. A long-window cepstrum (F51) reads delay time on the clean targets better than the picker; On rebuilt, re-separated stems it does not read (F52): the loss is the backing's. The user chose the main line and corrected the reading (2026-11-04): "level with S" is the score's, not the sound's; F53 writes up what the ear has heard so far, and L0 is a blind ear read of S, FT, D_fix and W on V-real's own performances. L0's outcome (F54, one listener, 10 parts): W heard below S, with the score; FT and D_fix not known by ear; S rated "not close" on 3 of 4 clean parts, FT and D_fix heard far closer on two of them (picked after the answers) where the score barely moves, and crunch leaning to S, with class, amp and S's setting not separable; among S, FT and D_fix agreement between ear and score is not shown, on a wide interval. L1a is declared: the first 50 captures, an ear gate, a blind check of search labels, then their centre against GOAT's. L1b, the second batch; N1 to N4 after the ML review; F55: masked FT reads tone better on GOAT, is closer there by the score by item and worse on BKS, and the learning curve is undecided. F56: masked FT by ear on L0's parts is not known by ear, level with FT on closeness and behind S by the score on 8 of 10 parts. F57: the capture labels by ear, heard closer than S on closeness with the rank share reaching one half, on 11 parts crossed by amp and class. N7 (F58): the mix read only on the cells where the guitar dominates, in the [tone probe](tone-info-probe.md): a small lead with a true map, stem maps no better than random cells, parked. F59 to F61: N6's read on a set no recipe was chosen on, the centre read, and [does the stem lean toward another guitar?](stem-lean-plan.md). F62 to F64, N9, N9b and N10: [training on the captures](capture-training-plan.md), undecided, mixed and undecided. Code `learn/capture_train.py`, `learn/reads_fresh.py`, `learn/capture_ridge.py`, `learn/tone_info_probe.py`, `learn/stem_lean.py`, `learn/capture_centres.py`, `learn/capture_labels.py`, `learn/capture_units.py`, `learn/capture_ear.py`, `learn/reads_capture.py`, `learn/ear_ftm.py`, `learn/night2.py`, `learn/fx_reader.py`, `learn/ear_vreal.py`, `learn/judge_ear.py`, `learn/judge_v4.py`, `learn/judge_v5.py`.
- [clean-crunch-pool-plan.md](clean-crunch-pool-plan.md): the training pool rebuilt around clean and crunch songs (heavy at most 20%; approved by the user 2026-10-28), with a per-example stem leak rule, a backing-only arm (D_F5bk) and the new pool's arm (D_CC), both read on V-real-11. Amendment 1 (PR #329) repaired the pool's data checks after an audit; amendment 2 (PR #332) records ear pages 13–15, the user's decisions (no bleed gate on background amp tracks, no hiss screen) and an alignment check on every DI. Code `learn/cc_pool.py`, `learn/cc_build.py`, `learn/cc_readout.py`; ledger `clean-crunch-pool-dcc`. D_F5bk read undecided; D_CC (294 sections from 33 target DIs in 9 bands; 50 DIs passed the checks) read +0.090 [−0.011, +0.191] against D_F5, undecided and leaning worse. Amendment 3 (PR #334) declares step 4's listening page; sent 2026-10-30 (ledger `amendment_3_outcome`). Its answers are recorded (ledger `amendment_3_answers`): no pair heard as clearly different, so the page does not place tau by ear. A zero-render scan found runaway delay targets in about 2% of both pools (D_CC 64 of 3,033, D_F5 87 of 4,189), to be excluded from the next build (declared in F20's re-plan). Amendment 4 declares D_CC's follow-ups (per-seed answers; pedals at S and D_CC's own constant, `cc_readout` followup-*) and Forkupines Sugar Faith ElecGtr8's DI read from a copy delayed by +129.83 ms (`cc_build` shift and align-shifted; it joins the next build only if the alignment check on the copy reads within 1 ms of 0). The follow-ups were read 2026-10-30 (ledger `amendment_4_outcome`): D_CC's loss against D_F5 is mostly its pooled answer's pedals (with its pedals at S it is about even with D_F5; both seeds' answers turn the drives off, not rendered), and D_CC trails its own pool's constant on V-real. Amendment 5 declares a drive-pedal page (`learn/cc_drive_page.py`: drive pedals on and off in step 4's mixes, an instant A/B player, step 4's loudest reverb and spring pairs as checks, each with a catch under its title); rendered, audited and sent 2026-10-30 (ledger `amendment_5_outcome`: 96 renders, 17 items). At the user's request, amendment 6 declares guitar-only versions of the drive page and step 4's page (`learn/cc_solo_pages.py`, zero renders: the stored renders alone, no backing; step 4's runaway item replaced); built, audited and sent 2026-10-30 (ledger `amendment_6_outcome`: 17 and 25 items). Their answers came the same day (ledger `amendment_6_answers`): the format works on the guitar alone (catches all right, 5 of 6 checks heard), and 25 of the 26 pairs near tau were not heard (one below tau was; tau is not placed); F20's re-plan comes next and declares how, if at all, they are used.
- [trusted-data-strategy-plan.md](trusted-data-strategy-plan.md) → [T0–T2 design](trusted-data-t0-design.md): self-built training mixes from verified DIs and a verified real test (V-real); the verification standard (mic delay, cab roll-off with the plan's 12 dB pass and an ear band, EQ'd copy, copy, same take, bleed, the DI checks including a processed-DI check calibrated on the user's ear: 30/35 in-sample, 26/35 leave-one-out), its calibration on 11 known amps re-derived from the target-vs-DI measurements (less the pairs whose DI the ear rejected), 2 known fails and constructed negatives, T0's lists, ear queue and re-reads, T1's paired stem-quality check and T2's 5k pilot; code `learn/verify_tracks.py`, `learn/trusted_data.py` (reviewed, fixes applied; approved by the user 2026-10-23; T0 ran 2026-10-23 and the ear finished it 2026-10-25, [outcome](trusted-data-t0-design.md#t0-outcome-2026-10-25); T1 ran and was audited 2026-10-25, no cleaning gain established, [T1 audited](trusted-data-t0-design.md#t1-audited-2026-10-25); the user's rule 1 the same day, active guitars that cannot be rendered as their own amp tracks after a bleed check: after the review's fixes no amp track passes, T2's pilot still reachable (5,154 candidates), T1 keeps no example, [rule 1](trusted-data-t0-design.md#rule-1-after-the-users-decision-2026-10-25); T1 waived and T2 started the same day, K empty, the realism check read inside T2 and the data gap by declared diagnostics, [T1 waived](trusted-data-t0-design.md#t1-waived-and-the-realism-check-moved-into-t2-2026-10-25); T2's additions built the same day, before any T2 result: the T2-side stem read, the density diagnostics and the SES-ALL arm the user approved, run after T2's chain by [the follow-up chain](trusted-data-t2-followup.sh), [as built](trusted-data-t0-design.md#t2s-additions-as-built-2026-10-25); T2 read 2026-10-26, audited: a tie (SYN − SES +0.019 [−0.001, +0.040]), SYN picked by recorded decision 4, neither arm beats S, decision 5 open, [T2 outcome](trusted-data-t0-design.md#t2-outcome-2026-10-26); parts 5 and 6 heard 2026-10-26: the window re-check recovers 2 targets, Signs ElecGtr6 pending its DI (targets 19 verified, 1 pending), 1 new training DI from 5 bands, [parts 5 and 6](trusted-data-t0-design.md#parts-5-and-6-heard-2026-10-26); parts 7a, 7b, 8 and 9 heard 2026-10-26: Signs ElecGtr6 verified (targets 20; T3's frozen V-real-11 unchanged), 50 of 89 metal DIs admitted, all high gain, 5 sessions too heavy, Strobe/MekaPhil's 13 DIs admitted (since 2026-10-27, 11 "unknown", out of the high-gain cap, and Timeless Part 2's 2 clean), the clean/crunch shortage nearly unchanged, [parts 7a, 7b, 8 and 9](trusted-data-t0-design.md#parts-7a-7b-8-and-9-heard-2026-10-26); T3's F5 read 2026-10-26, audited: the gate D_F5 − D_core5 +0.079 [−0.065, +0.224], not shown, driven by one part and time-effect heads that learn nothing; F20 waits for the user's yes, [F5 outcome](trusted-data-t0-design.md#f5-outcome-2026-10-26); the F5 follow-up declared 2026-10-26, its zero-render readability check read: 20 of D_F5's 116 heads read on FS5, [F5 follow-up](trusted-data-t0-design.md#f5-follow-up-readability-r0-and-the-unreadable-controls-at-s-r1-declared-2026-10-26); the 99-render re-read with the rest at S (R1, 2026-10-27, post hoc, audited) still reads +0.062 [−0.080, +0.204] against today's space, the delay left on in 29 of 66 directions the likely cause (not proven), and the user allowed it as a measurement only, not the method, [R1 outcome](trusted-data-t0-design.md#r1-outcome-2026-10-27-99-renders-post-hoc-and-descriptive-audited); a zero-render probe on 2026-10-27 finds the target render holds most of the tone and the mix hides it, with the stem recovering none (a linear probe reads 86 of 116 heads from the target render, 30 from the self-built mix, 20 from the stem), [tone-information probe](tone-info-probe.md); step (a), the mix as input, read 2026-10-27: not shown better, leans worse, the stem stays, [D_F5mix outcome](trusted-data-t0-design.md#d_f5mix-outcome-2026-10-27-165-renders-audited); step (c)'s audibility measurement read 2026-10-27 (23–59% of "on" effects below τ in the mix; the relabel waits for the user's ear pages), [audibility outcome](trusted-data-t0-design.md#audibility-outcome-2026-10-27-fresh-run-2686-renders-audited); step (b), the X-LANCE fine-tune, read 2026-10-28: the fine-tune mostly shrank its output instead of separating, not adopted, F20 keeps the stock stem, [D_F5ft outcome](trusted-data-t0-design.md#d_f5ft-outcome-2026-10-28-99-renders-audited); next, in the [ROADMAP](ROADMAP.md): (c)'s relabel after the ear pages, the [clean/crunch pool](clean-crunch-pool-plan.md) (steps 0–3), then F20's plan on that pool)
- [research/program-review-2026-10-23.md](research/program-review-2026-10-23.md): the review before the ear, two multi-agent reviews (the trusted-data change, then the roadmap, ML approach, algorithms, cleaning, training and testing): 102 findings, each checked by a skeptic, with what was fixed in code (the ear's import, the DI rules, the self-built mixes, T2's reading) and what is the user's to decide
  (declared, reviewed). Cheap checks on D_existing first (does the stem's quality move its answers;
  what the mismatch costs; 111 descriptive renders), then a 5k pilot of real Mega-53 stems against a
  mix-only model and the old recipe, then one test on stage F (D − S primary, about 321 renders).
  Amendment 2 (2026-10-21): the full build, step 3 and step 4 use X-LANCE gtr_mss stems; disk is
  no longer a block.
  **Gate 1 (2026-10-20, zero renders): GATE1 STEM**; the stem matters (Mega-53's stem costs +0.104
  of E against the training stem); the mix adds little behind a clean or separated stem, so a
  stem-only model is recommended. Audited.
  **Pilot (2026-10-21, no judged renders): PILOT STEM.** The stem-only model beats the old
  recipe (R_out −0.0127 [−0.0216, −0.0039]), but every pilot model is still worse than a
  per-class constant predictor. A learning curve (−0.017 per doubling on average; the seeds differ
  widely) projects the full model near the constant (PROBE CONTINUE). Not yet audited.
  **Amendments 5 and 6 (approved 2026-10-22, before any step 3 data):** step 3 reads each knob's
  mixture median, averaged over 3 seeds × 2 halves and pulled toward the per-class constant; the
  right cab's silent knobs leave E, and the E check is descriptive. A sound-based gate (D's preset
  against the constant's, rendered and judged against the true preset on R_in, about 5.9k renders)
  decides step 3, and step 4 runs only on GATE OK. Step 3's training follows the X-LANCE build.
  **Amendment 7 (2026-10-22, user):** the gate read GATE STOP (−0.1538 [−0.3360, +0.0284],
  power about 46%); step 4 runs anyway, unchanged, labelled "run under a user override of a GATE STOP".
  **Steps 3 and 4 (2026-10-22; step 4 run under a user override of a GATE STOP): STEP4 NOT
  SHOWN.** D − S on stage F −0.034 [−0.103, +0.034], 12 bands (clean leans better, crunch worse).
  The new model clearly beats the old one (D − D_existing −0.067 [−0.113, −0.021]) and is
  indistinguishable from arm A's search (D − H −0.006 [−0.062, +0.050]; not shown equivalence)
  at zero renders. 321 renders. Audited. Read on all parts, before the trusted-data rule.
- [separation-plan.md](separation-plan.md) (declared 2026-11-14, ledger `separation`): one guitar part from a real song. S0 is a known-truth stereo measuring stick, S1 tries existing tools (stereo input, the centre mask, Mega-53, an agreement ensemble, a second pass), and S2/S3 (targeted extraction, our own lead-versus-rest separator) follow on the evidence. S1 ran in two rounds (`learn/sep_s0.py`, `learn/sep_s1b.py`): `xlst_mdxc` best for a centred part, the own channel for a side part. Amendment 3 and S3 steer the pair to the named part (`learn/sep_s3.py`, `learn/sep_s3_train.py`; ledger `phase_s1_a3`, `phase_s3`, `phase_s3_review`, `phase_s1_a3b`, `phase_s1_a3_outcome`, `phase_s1_a3c`, `phase_s3d`). A3's `steer_xlmdxc` is ahead of the own channel for a side part by SI-SDR, the read not worse; S3's side parts are read against it. Amendment 3d: S3's checkpoint chosen with the read (`s3-keep`, `s3-pick`). S4 fine-tunes `steer_xlmdxc`'s MDX23C tail on X-LANCE's output (`learn/sep_s4_train.py`; ledger `phase_s4`), read by S3's rule (`s3-read --what s4`). Amendment 4: `s3ens`, S3's stem averaged with the comparator's (`s3-ens`; ledger `phase_s3e`); `s3-choose` picks among the candidates. S3 and `s3ens` read 2026-11-16 (ledger `phase_s3_outcome`, `phase_s3e_outcome`): S3 decided worse by the read on a centred part, level on a side part (a picker choice); `s3ens` undecided, not used. S4 read 2026-11-16 (ledger `phase_s4_outcome`): not used (centred, cleaner by SI-SDR, undecided, but the read a little worse in every band; off-centre undecided); `s3-choose` keeps `xlst_mdxc` for a centre hint and `steer_xlmdxc` for a side hint, S3 on the picker.
- [ladder-ear-plan.md](ladder-ear-plan.md) (declared 2026-11-17 after two review rounds; code `learn/ladder_ear.py`, ledger `preset-ladder` `phase_lear`, `phase_lear_draw`, `phase_lear_outcome`): the ladder's ear check, whether J0 agrees with the ear at today's gaps. A blind five-letter page on the ladder's held-out parts (S, Cen, the model on the stem, the re-centred answer, the label), 22 cards and 2 repeats, a second 22 held for one pooled sitting, a coded outcome table with a sign test on every (b) trigger and the power recomputed in tested code. → [results](ladder-ear-results.md): sat 2026-11-18 to 19, read once and audited 2026-11-19 (`phase_lear_outcome`): outcome (a), Cen over S and the label over Cen heard, the model on the stem not heard above Cen (above 0.62 ruled out); nothing under a 0.05 gap is backed (A4 at about chance); post hoc, Cen over S rests on crunch, so no clean Cen-start change.
- [learnable-targets-plan.md](learnable-targets-plan.md) (declared 2026-11-17 after two review rounds; code `learn/learnable_targets.py`, ledger `pipeline-fix` `phase_s5`, `phase_s5_targets`, `phase_r1_versions`): Steps 3 and 5 of the plan after the 2026-11-16 review, reached by the ladder's stop rule. Step 3: Cen is not shipped now; C-pick over R by ear on the exam page (the exam plan's second amendment) and a descriptive R1 versions check. Step 5: train on the near-best stored setting nearest each run's own label centre (nine target sets, `HEAD_RULE`, a coded outcome table with a training-noise rule); on the lean path only stage 0 (zero renders: targets, row counts, learnability readout) is built and run; the confirm, the fine-tune and the ladder read wait for a rise or the user's word. → [results](learnable-targets-results.md): run 2026-11-17 and audited (`phase_s5_targets_outcome`, `phase_r1_versions_outcome`): stage 0 reads S0-flat by the score (−0.0013 [−0.0105, +0.0075]; post hoc: underpowered for the dose, but it rules out a noise-only move), so Step 5 stops before any render; the line to the centre or the step as approved is the user's call. The R1 versions read "less between versions" by the median only, fragile (post hoc): side-picker versions move the answers more than songs do.
- [family-class-checks-plan.md](family-class-checks-plan.md) (declared 2026-11-20 on the user's approval, from the 2026-11-19 strategic review's Directions 2 and 3; code `learn/gear_family.py`, `learn/class_check.py`, ledger `pipeline-fix` `phase_family_check`, `preset-ladder` `phase_class_check`): two zero-render checks on stored files. The family check: does a capture's gear family, read from its pack name by a fixed rule, place its label nearer than Cen, holding out the creator, against a 2,000-fold tag shuffle (`GF_TABLE`: GF-go, GF-stop, GF-thin; the render read waits for the user). The class check: does a simple classifier trained on the amp track alone name clean or crunch from the ladder's stems clearly above 0.80, research's exam figure, on held-out folds and the real-amp clusters, with a guard against the lender's class-matched bleed (`CK_TABLE`: CK-reads, CK-stop, CK-between). → [results](family-class-checks-results.md): run 2026-11-20 and audited (`phase_family_check_outcome`, `phase_class_check_outcome`): GF-thin, the badge holds little of the settings' variation (at best about 2.5% on drive and tone and 7.5% on cab even with unlimited captures, post hoc), so parking Direction 2 is recommended, the user's call; CK-stop, the simple classifier reads 0.64 from the stem and its own clean-track ceiling is 0.76 on the held-out set (0.96 on real amps), so class stays with research, and a better reader is untested, not ruled out.
- [half-data-plan.md](half-data-plan.md) (declared 2026-11-19 on the user's go; Step 6 plan section 14; code `learn/half_data.py`, `pipeline_fix train-ft --c3r-half`, ledger `pipeline-fix` `phase_s6_half`, `preset-ladder` `phase_l6_half`): the learning-curve diagnostic. R-all's recipe on half the chains of each set, two models on complementary halves (R-half1, R-half2; code arms `a`, `b`), each matched to R-all's or R-rep's W states and fine-tune seeds, read on the ladder's stored stems, raw and re-centred. `D_TABLE` under the user's rule: a halving cost inside ±0.05 reads "not readable by the score"; only a decided cost past 0.05 (or a gap of 0.1) with both arms agreeing counts. R-half1 is read first and R-half2 runs only if an acting cell is still possible (`A_TABLE`). → [results](half-data-results.md): run 2026-11-19 and audited (`phase_s6_half_outcome`, `phase_l6_half_outcome`): A-stop by the score, R-half1 against R-all +0.025 [−0.003, +0.053], undecided; R-half2 not trained. Post hoc: the undecided reading is fragile (other reads decided worse, about +0.02 to +0.04); most of the raw cost is aim; a heard-size gain would need about two doublings of the recordings or more, beyond supply.
- [note-replay-plan.md](note-replay-plan.md) (declared 2026-11-20 after an independent review; Direction 1 of the 2026-11-19 strategic review; code `learn/note_replay.py`, ledger `preset-ladder` `phase_replay`, `phase_replay_draw`, `phase_replay_picks`, `phase_replay_picks_singles`, `phase_replay_outcome`): the note-matched replay. On 122 held-out ladder parts, 23 stored settings a part (Cen, S, the label, 20 step-1 trials by level) rendered through the true DI or `di_robustness`'s blurred DI and compared on the search half with the clean record or X-LANCE's stems; the pick scored on the held half against Cen (G) and against a blind pick (I, the honest number). `R_TABLE` under the user's rule; the single-blur rows run when the blurred DI fails or reads undecided; a pass leads to a from-scratch search through the degraded inputs before any product claim. → [results](note-replay-results.md): run 2026-11-20 and audited (`phase_replay_outcome`): R-alone by the score. I against a blind pick: blurred DI −0.190, stem alone −0.221 (both pass), stem of the full mix +0.171 (fails, worse than blind); both alone passes by the declared rule but is not shown a heard size over blind; both full mix fails. Continue only for target-alone or dominant windows (their song count owed); a from-scratch held-half search through the degraded inputs before any product claim; the rebuild's stage 1 waits for the user (PR #532 enforces it in the gate). Post hoc: the pass rests on BKS and GOAT, the panel is thin.
- [scratch-search-plan.md](scratch-search-plan.md) (declared 2026-11-21, Plan 1 of Direction 1 after R-alone, after an independent review (B1 to B5, N1 to N3 built in); code `learn/scratch_search.py`, ledger `preset-ladder` `phase_fs`, `phase_fs_draw`, `phase_fs_answers_<row>`, `phase_fs_outcome`): the from-scratch search. On 47 of the note-matched replay's parts, C2's label search from Cen through a degraded input on the search half only (the held half zeros in the search process): `fs-stem` (true DI, `xlnoG@-3`) first, then `fs-both`, `fs-blur` or `fs-control` by `OUTCOME_TABLE`; answers hashed before the held-half score; G (answer less Cen) and I (answer less 3 borrowed answers from other parts); B1's constant reading, B2's lever, a refusal stop of 3. → [results](scratch-search-results.md): row (b) run 2026-11-21 and audited (`phase_scratch_stem_outcome`): passes by the score, G −0.315 [−0.454, −0.177], I −0.462 [−0.579, −0.344] on the pool (BKS+GOAT G −0.264); the gain is the part's own (the row's centre level with Cen); BKS on the ear line (−0.160); post hoc, the answer +0.067 short of the in-sample label, and the pool reads undecided if one 3-part panel DI file drops (means unchanged). Row (c) `fs-both` (avg+mild blurred DI, `xlnoG@-3`) run 2026-11-21 and audited (`phase_scratch_both_outcome`): passes narrowly by the score, G −0.148 [−0.246, −0.050], I −0.376 [−0.452, −0.300] on the pool; BKS+GOAT undecided (G −0.087), clean undecided; carried by the panel (61% of the pool mean); post hoc, the blur costs +0.167 against (b), 8 of 47 parts at +0.10 or worse, no in-search signal (r 0.00). avg+mild is made from the true DI (note- and time-exact), so it is a best case. Cell **F-both**; the flagged song-time build is held pending the user, and before it a rebuilt dry guitar must at least match avg+mild; row (a) does not run. Section 10 (2026-11-22, ledger `phase_scratch_notes`, code `learn/scratch_notes.py`): the `fs-notes` row, the note rebuild's `tr-di` against the same stem through the same shared per-part code, read per part against row (c) (`D_notes`, `paired_reading`, `FN_TABLE`) with BKS+GOAT deciding on the user's exception for that row; a score check and a search check by render before it searches. Not run. Section 11 (2026-11-23, on the user's go, ledger `phase_scratch_tone`, code `learn/scratch_tone.py`): the tone split, which prices the measure step's ±15 dB clip (the scoring DI 2.7 dB off the average balance, 1.3 without the clip) by re-scoring rows (b) and (c)'s stored answers through a clip-free DI (`P_c`, `P_b`; `MC-c-*`, `MC-b-*`, one reading a row) and asks where row (c)'s loss is made (`C_fix`, `C_avg`, `C_planted`, `C_tilt`, `C_blur` with φ; `TN-*` on BKS+GOAT); 846 renders, no search, no shared code; the clip-free DI's side effects recorded per part by a zero-render fit (`PF/fs/tone/fit-v1.json`, hashed in the declaration); the search row `fs-tone` held. Run 2026-11-23 and audited (`phase_scratch_tone_split`, confirmed with corrections): `MC-c-moves` is Cen 0.110 worse through the clip-free DI with answer (c) level, `MC-b-moves` at its threshold with nothing resting on it, `TN-short` from `C_tilt` −0.030 alone; the clip moves the yardstick, not the presets; on clean the search bakes the dry guitar's balance into the preset (φ about 0.8). The user's decision (2026-11-23, in chat): rows (b) and (c) not redone; sections 11f (the gentle-fix CPU check, `phase_scratch_tone_gentle`, `GV_TABLE`, zero renders; run 2026-11-23 and audited, `phase_scratch_tone_gentle_outcome`: GV-caps, the lift above 8 kHz being the balance fix itself at fixed loudness, so nothing changes) and 11g (the clip-free re-score beside new rows, `phase_scratch_tone_beside`, reported only, not coded) declared. Section 12, "The `fs-codec` row" (2026-11-23, research track 2, ledger `phase_scratch_codec`, code `learn/scratch_codec.py` and `learn/codec_roundtrip.py`): the codec ceiling. The true DI after a latent codec's round trip (`rt-m2l`, LOUDAR's `m2l` fed 48 kHz; `rt-dac`, DAC at 8 kbps) drives a 50-evaluation search (`cp50`), scored as rows (b) and (c); `D_true` and `D_blur` paired against them on the full pool decide `FK_TABLE` (`FK-clear`, `FK-above` "not ruled out", `FK-shut` parks only after a confirming full row, `FK-undecided`); the measure step's bias toward the codec and the checkpoint's +0.026 compression are named. → [results](scratch-search-results.md#the-codec-ceiling-row-fs-codec-track-2-both-codecs-fk-clear): ran 2026-11-23 and audited (`phase_scratch_codec_outcome`): both codecs `FK-clear` by the score; `D_true` on the pool +0.023 [+0.010, +0.037] (`rt-m2l`, under 0.05, not readable) and +0.009 [−0.004, +0.023] (`rt-dac`); room kept 83% and 94%; a weak go only, blind to long-term tone colour, silent on generation, songs and the ear; next (recorded): declare LOUDAR's second test with BKS and the panel deciding. Section 13, "The `fs-loudar` row" (2026-11-23, ledger `phase_scratch_loudar`, code `learn/scratch_loudar.py` and `learn/loudar_run.py`): LOUDAR's second test. LOUDAR rebuilds a dry guitar from the stem's search half alone (`ld-stem`), with `di-cut` and `stem-in` as controls, read on BKS and the panel by `FL_TABLE` (`D_blur`, or `D_bar` when the cut costs; `FL-above` gated on G50) and `bottleneck` after a fail (`ld-rec`); a reproduction gate on the authors' examples and an 8-hour CPU cost stop come first; renders wait while `fs-notes` might still run (until its report exists, or its ear verdict on main is a fault). Ran 2026-11-24 (main read audited): `FL-undecided`, with `ld-rec` level with `ld-stem` ([results](scratch-search-results.md#loudars-second-test-row-fs-loudar-track-2-fl-undecided), ledger `phase_scratch_loudar_outcome`). Not run. Section 15, "The exact-notes test" (2026-11-24, on the user's Go 1, after two review rounds; ledger `phase_scratch_exact`, code `learn/scratch_exact.py`): on build 2's `tr-di` (the bank guitar, where replay is exact), each part's record is a projected target preset rendered through it, and four rows search against it and are scored through it at lag 0: `xn-bank` (the bank guitar), `xn-swap` (the real DI), `xn-reread` (Basic Pitch re-reads the bank guitar, build 2's rule) and `xn-list` (the exact note list rebuilt); D_swap, D*, D_list, the Fieller share D*/D_swap (`fieller_share`), the gate G1 and `XN_TABLE` (`XN-insensitive` to `XN-undecided`) on BKS+GOAT, all 47 beside; Phase A's floors first, stage 2 only on a holding G1. Ran 2026-11-25 (52,655 renders; G1 held; audited, PASS WITH FIXES): `XN-both`, D_swap +1.299, D* +0.873, the share D*/D_swap 0.672 [0.568, 0.773], reading proper +0.552 and re-derivation +0.321 both shown ([results](scratch-search-results.md#the-exact-notes-test-rows-xn-bank-xn-swap-xn-reread-xn-list-xn-both), ledger `phase_scratch_exact_outcome`).
- [scratch-readerr-plan.md](scratch-readerr-plan.md) (declared 2026-11-25 on the user's approval, after an independent review with nine binding amendments and the orchestrator's calls O1 to O8; code `learn/scratch_readerr.py`, runner `learn/readerr_run.py`, ledger `preset-ladder` `phase_scratch_readerr`, then `_frozen`, `_notes`, `_outcome`): the note-reading diagnosis on the exact-notes test's bench. Phase 1, zero renders and no model run: `trace` (the exact and as-played lists, four proofs), `anatomy` (every note in one class), `real-compare` (the same on Guitar-TECHS P1, P2 and the lists; P3 refused in code), `screen-check` (a beside line only) and `freeze` (the tracking figure, passing-only primary). Phase 2's pick, cross-set read, two-sided real-DI arm and `RX_TABLE` coded; its commands declared, not built. Not run.
  - Section 9 (2026-11-25, ledger `phase_scratch_readerr_p2`, after Phase 1's audited `RX-untracked`): the Phase 2 amendment. One oracle row decides first: `xr-matched` (the re-read without its extras, re-finds joined into their notes) against `xn-reread` (E) and `xn-list` (M), read by `XH_TABLE` (`XH-stop` to `XH-undecided`) with S1 for both; `xr-build` (four proofs), `xr-check`, `xr-search`, `xr-answers`, `xr-score`, `xr-read` coded; Phase 2a (`notes`, `score`, the shift vote) descriptive and next; downloads only after an `XH-both`, `XH-extras` or `XH-rest`. Not run.
  - → [results](scratch-readerr-results.md): the `xr-matched` row read **XH-both** by the score (2026-11-26, `phase_scratch_readerr_xr_outcome`, audited 2026-11-26 (independent, PASS WITH FIXES, wording applied)): E −0.275 [−0.406, −0.145], M +0.277 [+0.141, +0.412] on the 40; passing-only the same code; the extras make about half of reading proper on the bench on the full answer (0.43 without the refused part; beside, not decided).
  - Section 10 (2026-11-26, ledger `phase_scratch_readerr_p2b`, after the audited `XH-both`, review PASS WITH AMENDMENTS, eight binding): Phase 2b. `learn/readerr_tools.py` `tx-install` (two hashed pyenv 3.12.13 venvs; the two code archives unpacked, never built) and `tx-fetch` (three pinned checkpoints, `mt3.pth` never); the gate (pickle scan, denylist, guarded `weights_only=True` load, network and process refusals); `ymt3`, `kong-fl`, `kong-gaps` with their declared grids, each plain and `+bp`; the zero-render selection rule g = E·x + M·y with E, h and M read from the hashed `xr/rows.json` (qualifies at g ≤ −h with no misses, ends or onsets read worse and no real-DI harm), the RX inputs by the pick's kind, and the `xr-cand` row with `XP_TABLE` only on `RX-transcriber` or `RX-setting` and the user's word. Not run.
- [rederive-plan.md](rederive-plan.md) → [results](rederive-results.md) (stage 1 run 2026-11-25: goes on, audited 2026-11-25 (independent, PASS WITH FIXES, wording applied); stage 2 run 2026-11-26: XF-closed, audited 2026-11-26 (independent, PASS WITH FIXES, wording applied); the bridge run 2026-11-26: RF-worse, audited 2026-11-26 (independent, PASS WITH FIXES, wording applied); declared 2026-11-25 on the user's Go 4, after an independent review and its re-review, PASS WITH AMENDMENTS; code `learn/scratch_rederive.py`, later `learn/rederive_diag.py`, `learn/rederive_fit.py`, `learn/rederive_rows.py`; ledger `preset-ladder` `phase_scratch_rederive`, then `_ladder`, `_frozen`, `_answers_<row>`, `_bench_outcome`, `_outcome`): the rebuild's re-derivation of its four values (tuning, mutes, one sustain tilt, group levels) on the exact bench. `derive` and `compose` split `rebuild_redo` without changing it; three input forms built from the true values (`in-F` the finished bank guitar, `in-M` after the measure step only, which decides, `in-U` unfinished); a zero-render ladder of 16 value cells and 4 chain cells with three byte-for-byte proofs; a declared fit (12 candidates, repeat tolerances, cycles, a measured safety stop); rows `xf-now` (today's rule in `in-M`), `xf-fix`, the rung and null rows, and the bridge `fs-refit`; the bench table read in two stages (`XF-anomaly`, `XF-input` after `xf-now`; `XF-worse` to `XF-undecided` after `xf-fix`; `XF-other`) and the real table (`RF-anomaly` to `RF-other`). Not run.
- [scratch-voice-plan.md](scratch-voice-plan.md) (declared 2026-11-26 on the user's route call "price the sound gap first", after an independent review, PASS WITH AMENDMENTS, eight binding; code `learn/scratch_voice.py`, later `learn/voice_build.py`, `learn/voice_floors.py`; ledger `preset-ladder` `phase_scratch_voice`, then `_dry`, `_outcome`): the rebuild's gap at the real floor (T = ln(d_tr-di / d_true), row (b)'s answer, the held half) split along a declared chain of guitars built from the raw section through the part's finish (`vc-own` the true DI gated by our played notes, `vc-cut` notched at our onset groups, `vc-fin` the finish alone; `vc-env` beside) into S (real audio inside our note windows, an upper bound), N (our note activity, a lower bound), K (the cuts) and F (the finish), on one passing set; `XV_TABLE` (`XV-anomaly` to `XV-undecided`) on S and N with N+K beside (`cut-sensitive`) and S1; beside, the unclaimed-attack share, N's uncovered frames by cause and the spend gate (the unclaimed-groups control, 188 renders, or the user's waiver). Run 2026-11-26: XV-both (results below).
  - → [results](scratch-voice-results.md): the read is **XV-both** by the score (2026-11-26, `phase_scratch_voice_outcome`, audited 2026-11-26 (independent, Opus), CONFIRMED WITH CAVEATS): S +0.501 [+0.399, +0.603], N +0.135 [+0.064, +0.206] (fragile: undecided without its two largest parts), K +0.013 matches, F +0.172 [+0.114, +0.231] on the 40, summing to T +0.822 exactly; not cut-, refusal- or cause-order-sensitive; 478 renders, 0 refusals.
  - → [the unclaimed-groups control](scratch-voice-plan.md#the-unclaimed-groups-control-phase_scratch_voice_control) (declared 2026-11-28 on the user's route call "Control, then price routes", after an independent review, PASS WITH AMENDMENTS, eight binding; code `learn/voice_control.py`; ledger `preset-ladder` `phase_scratch_voice_control`, then `_control_dry`, `_control_outcome`): the unclaimed onset groups dropped from both `tr-di` (`tr-uc`) and `vc-own` (`vc-uc`); Ux = S − Sx = Ubx − Urx on the 40, `XC_TABLE`, `coverage-sensitive` pinned; about 148 renders. Built 2026-11-28 (zero renders, `phase_scratch_voice_control_dry`; 47 of 47 proofs; coverage-clean 26 of the 40); the floors and the read below.
  - → [control results](scratch-voice-results.md#the-unclaimed-groups-control-results-phase_scratch_voice_control_outcome): the read is **XC-stands** by the score (2026-11-28, `phase_scratch_voice_control_outcome`, audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS): Ux +0.044 [+0.017, +0.072] matches (a mean 0.006 under the line), Sx +0.456 [+0.363, +0.550] worse, Ubx −0.064, Urx −0.109 on the 40; coverage-clean 26 Ux +0.009, moved 14 Ux +0.121; undecided on clean and GOAT; `coverage_label` none, gate open; 140 renders, 0 refusals.
- [scratch-own-plan.md](scratch-own-plan.md) (declared 2026-11-28 on the user's go for this row, after an independent review, PASS WITH AMENDMENTS, eleven binding; code `learn/scratch_own.py`; ledger `preset-ladder` `phase_scratch_own`, then `_answers`, `_outcome`): the `vc-own` search row `fs-own`, build 2's search with one change, the dry guitar (`vc-own`, the true DI gated by our played notes, instead of `tr-di`), mirroring `fs-refit`'s code; D_own (against build 2) and C_own (against row (b)) on the 40; `XW_TABLE` (`XW-anomaly` to `XW-undecided`) with S1, the shrunk arm, LOUDAR, Fieller's share and the ranks beside; it runs only after the unclaimed-groups control's outcome, through the sound gap's spend gate. 13,431 renders. Run 2026-11-28: XW-part (results below).
  - → [results](scratch-own-results.md): the read is **XW-part**, shrunk-sensitive, by the score (2026-11-28, `phase_scratch_own_outcome`, audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS): D_own −0.191 [−0.261, −0.122] better, C_own +0.082 [+0.018, +0.146] undecided on the 40; Fieller's share of build 2's cost recovered 0.70 [0.52, 0.92]; 0 refusals. An oracle: nothing about the song-only path.
- [scratch-envelope-plan.md](scratch-envelope-plan.md) (declared 2026-11-28 on the user's choice "Spectral steps first (Recommended)", after an independent review, PASS WITH AMENDMENTS, six binding; code `learn/scratch_envelope.py`, `learn/envelope_build.py`, `learn/envelope_floors.py`; ledger `preset-ladder` `phase_scratch_envelope`, then `_dry`, `_outcome`): the spectral-envelope steps. `tr-di` before its finish is corrected toward `vc-own` per part (`vt-part`), per onset group (`vt-group`) or per 43-ms window (`vt-win`), with `vt-mag` and `vt-phase` beside, then finished; C_k (what step k closes) and R_k (what is left) against S on the 40; `XE_TABLE` (`XE-anomaly` to `XE-undecided`, with the `then` field); 20 declared bands, four proofs, the realised error recorded. An oracle from the true DI. 478 renders. Run 2026-11-28: XE-split (results below).
  - → [results](scratch-envelope-results.md): the read is **XE-split** by the score (2026-11-28, `phase_scratch_envelope_outcome`, audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS): C_group +0.144 [+0.111, +0.177] (29% of S) and C_win +0.215 [+0.168, +0.262] (43%) close, R_win +0.286 [+0.222, +0.350] is left; C_part matches; `then` null; 478 renders, 0 refusals. The magnitude swap (88%) carries the notes too, so it is not timbre. An oracle: nothing about the song-only path.
- [prior-probe-plan.md](prior-probe-plan.md) (declared 2026-11-28 on the user's route call, "Spectral steps first" plus the LOUDAR MPS timing probe in parallel, after an independent review, PASS WITH AMENDMENTS, six binding; code `learn/prior_probe.py`; ledger `preset-ladder` `phase_scratch_prior_probe`, then `_outcome`): the LOUDAR prior timing probe, pricing route 3's fine-tune on this Mac. LOUDAR's own `Trainer.train_step` and `update_ema` run unbound on a stub (training `diff_params` FM, `dit_M2L`, batch 2 at 526,080 samples, segments at −18 dB by LOUDAR's own rule, every file and function pinned); a CPU-against-MPS gradient check per tensor with float64 calibration, on shared latents and end to end, AdamW and the EMA from identical gradients, fallbacks (`foreach=False`, the clip norm on the CPU, the CPU encoder); 200 timed MPS steps from an idle block, 218,624 samples beside; `PP_TABLE` (`PP-anomaly`, `PP-cpu-only`, `PP-unstable`, `PP-mps-fallback`, `PP-mps`, first that holds); trusted DI hours per source with GOAT apart. Zero renders, no model written. Run 2026-11-28: PP-mps (results below).
  - → [results](prior-probe-results.md): the read is **PP-mps** (2026-11-28, `phase_scratch_prior_probe_outcome`, the orchestrator's own check under the lean-review rule): every MPS check held on LOUDAR's own path, no fallback, 0 non-finite steps; one idle run at 526,080 samples, 0.763 steps/s (1.31 s a step, 63.7 h for 175,000 steps), 1.644 steps/s at 218,624; encode 1.12 s of each long step (cached latents about 5.2 steps/s, arithmetic, not measured); CPU 0.22 steps/s; peak 2.1 GB RSS and 3.9 GB MPS in `time`; trusted DI hours: library 0.889, EGDB 1.791, EGFxSet 0.958 unscreened, GOAT apart 4.262. Limits: the clip's scaling path not compared per tensor on the check batch; an idle-count launcher follow-up.
- [prior-tune-plan.md](prior-tune-plan.md) (declared 2026-11-28 on the user's route pick "DI restoration (Recommended)" (route 3) and decisions D1, D2/D3 and D6, after an independent review (PASS WITH AMENDMENTS, seven binding), revision 2 and the re-review's five binding fixes; code `learn/prior_tune.py`, `learn/tuned_run.py`, `learn/prior_tune_run.zsh`; ledger `preset-ladder` `phase_scratch_tune`, then the seals `_set`, `_kept`, `_model` and `_outcome`, all on the route branch `route3-loudar`): route 3's training side. It fine-tunes LOUDAR's DI prior on the clean-DI library (less the metal and fresh bands), Strobe and MekaPhil after a section screen and GOAT by tuning (EGDB out of run 1 after its screens left one clean section in 240 files, `phase_scratch_tune_egdb_out`; GOAT's replay share 0.5, a dev lever). It trains on cached latents with LOUDAR's own step, checkpoints at 1k and doubling, and stops when the dev-band validation loss no longer falls. The kept checkpoints' two-seed J0 floors at row (b)'s answer are read against the released prior's (priced once, 92 renders). `PT_TABLE` (`PT-anomaly`, `PT-worse`, `PT-flat`, `PT-go`, first that holds) decides whether the fresh parts open. T5 runs LOUDAR with a pinned prior, byte-equal to stored `ld-stem` with the released weights. T6 (`learn/tune_devrow.py`, `phase_scratch_tune_devrow`) is the dev row: `ld-tuned`'s short row on `ld-stem`'s stem input (23 parts, about 1,311 renders), mirroring the stored `ld-stem` row exactly, run only after a better floor; D_dev against stored `ld-stem`. Both sides run the shared guard `learn/route_guard.py` (the reviewed declaration pinned in `phase_scratch_route_pin`, the pinned blobs, the sealed values unchanged). Not run.
- [scratch-fresh-plan.md](scratch-fresh-plan.md) (declared 2026-11-28 on the user's pick of route 3, after an independent review, PASS WITH AMENDMENTS, seven binding, a revision 2 and a re-review's five binding fixes; user decisions D1, D2/D3, D6; code `learn/fresh_world.py`, `learn/scratch_fresh.py`; ledger `preset-ladder` `phase_scratch_fresh`, seals committed to the route branch `route3-loudar`): route 3's evaluation side: the sealed fresh parts (pool files heard clean, then small library bands moved whole, then Strobe/MekaPhil; kinds `real` and `cap`; the export the training side refuses), the `FreshStored` look-alike with its two adapter proofs, the rows `fr-tuned`, `fr-rel`, `fr-true` on `fs-own`'s mechanics, `XD_TABLE` (`XD-anomaly` to `XD-undecided`) co-decided by direction over DI-file and band clusters, and the 16-card listening page with its ear table. Not run.
- [note-rebuild-plan.md](note-rebuild-plan.md) (declared 2026-11-20 for stage P, from the dry-guitar rebuild plan approved with changes by its independent review; code `learn/note_rebuild.py`, ledger `note-rebuild` `phase_nr_p`): a dry guitar rebuilt from the song's notes for Direction 1's song-time search, played back from EGFxSet's single clean DI notes. Stage P (zero renders): the exclusion list against the ladder's 480 parts and lent sessions, the note set's checks, GOAT's true notes (fine-aligned MIDI with the tab's strings) per unit, the re-synthesis and a timing probe. The tables for stages 1 to 3 are coded: the replay's two-number bar (pick against Cen and against a blind pick), `nr-plain`, `nr-level` and the diagnostic `nr-oracle` on true notes, the transcriber's rows in order, and a blind sitting with a blind-menu arm. Nothing beyond stage P runs before the note-matched replay's gate passes. Stage P run 2026-11-20 (NP-ready, 60 of the replay's 72 GOAT parts carry true notes); stage 1 declared (section 11, `learn/note_rebuild_s1.py`, `phase_nr_1`): the gate coded from the replay's own report, the carrying subset hashed before any render, the replay's GOAT-alone rows recomputed on exactly that subset, an ear check of clips first, on the regular card page (section 11e, `learn/note_rebuild_ear.py`). Stage 1 retired unissued 2026-11-22 on the user's answer (its renders set aside unread, `N1_TABLE` never issued). The redo declared (section 12, `learn/note_transcribe.py`, `learn/bp_run.py`, ledger `phase_nr_1_redo`): notes transcribed from the DI by Basic Pitch in its own hashed venv, one rebuilt guitar `tr-di` (a zero-render `tr-plain` beside) with let-ring, bends, a sustain tilt and sample variety, six content checks against the DI with thresholds frozen and calibrated on 27 development windows, a new 13-card ear page (`note-rebuild-ear-page-2`, `redo_verdict`), and the read as the from-scratch search's `fs-notes` row. Not run. Section 12k (`phase_nr_1_ear_old`): the old page's stored read (incomplete), the user's words beside it, and the expected-failure table for the rejected clips. Section 12l (`phase_nr_1_redo_known_amend`): the first install gate failed its known notes (F 0.535) because the test's notes rang past their ends; the test now cuts each note at its note-off and the gate reruns once, the failed run's JSON and raw events set aside first. Section 12m (`phase_nr_1_redo_calib_amend`, "measure first"): the note-versions read (true, as is, hand-cleaned and loudness-weighted notes against the DI by `floored_logmel`, after its instrument check), the flux attack detector with `onsets-found` as a report, a Guitar-TECHS truth report, the gate's bar reported; code `learn/note_truth.py`, `learn/note_attacks.py`, `learn/note_versions.py`. Steps 2 to 4 run 2026-11-23 (`phase_nr_1_redo_truth`): the truth listed and hashed; the ladder's one list 0.6% below the plain rebuild, the flagged-parts trigger and the hum guard's stop (chords ringing in from before each window) each gone on by the user's recorded go (`_go_ladder`, `_go_flags`, `_go_hum`), no rule changed. Step 5 (`phase_nr_1_redo_versions`): the note-versions read reads `NV-none` (the extras' cost not shown on the lists, an underpowered test; loudness closer, but its soft-note guard fails), confirmed with wording corrections by an independent audit; the user chose "Run as is" (`phase_nr_1_redo_go_versions`, no loudness). Step 7's first calibration stopped; its fix (`phase_nr_1_redo_calib_fix`, the user's go `phase_nr_1_redo_go_calib`): `chords-kept` on one timeline, `annotated-found` a report, a check the positive control fails made a report under the user's go naming it (`phase_nr_1_redo_go_guard`), `playing-covered` reported for this run, one rerun after the first record is set aside. Section 12n (`phase_nr_1_ear_kinds`, the delegated decision): the ear page's single-note item read from GOAT's annotation; let-ring filled by its nearest item, labelled not filled. Section 12o: steps 5 to 7 run (the transcription, the build, `stem-preview`, the hash PR: `phase_nr_1_redo_install`, `phase_nr_1_redo_notes`, `phase_scratch_notes_dry`). Section 12p (`phase_nr_1_redo_ear`, `phase_nr_1_redo_bad_di`): the ear page reads fault-content (the search does not open); the user's ruled-out DI and its exclusion, coded 2026-11-24 (`phase_nr_1_redo_item5_out`) for the redo and track 1. 12h's fix cap retired by the user (`phase_nr_1_redo_no_caps`): each build its own page and verdict. Section 12q (`phase_nr_1_redo_fixes`): the fixes F1 to F4 with their isolation check, and R1 to R5 (the bars as reports); code `learn/note_fixes.py`. Section 12r (`phase_nr_1_redo_fixes_ms`): F2-MuScriptor, F4 and F5 declared before any of their figures. Section 12s (`phase_nr_1_redo_b2`): build 2 (F1, ring-soft, no loudness) frozen and paged, F4 out, D report-only for extra-note fixes. Section 12t (`phase_nr_1_redo_fix_bend`): F6, bend chains, declared before any of its figures: a bend Basic Pitch splits into semitone notes stitched back into one bent note where the notes' pitch tracks meet, exempt from the clear rule; judged on made-up bend lists (`bend-lists`), with harm read on bend-free lists and Guitar-TECHS, `isolate-bend`'s declared pick rule and keep call, then E, build 3's page and the row's read against build 2 (`pair-builds --against`, `carry`).
- [note-transcriber-plan.md](note-transcriber-plan.md) (declared 2026-11-23 on the user's go, research track 1, after three review rounds; code `learn/note_tx.py`, `learn/tx_run.py`, ledger `note-transcriber` `phase_tx`, `phase_tx_go`): a better note transcriber for the note rebuild. MuScriptor medium (CC BY-NC weights, gated, its own venv, offline, a development tool only) beside Basic Pitch at zero renders, as four arms: `tx-bp`, `tx-ms` (loudness and bends borrowed from Basic Pitch), `tx-vote` (a note kept only when both find it), and beside them `tx-veto` (drops only the +12/+19/+24 ghost shape) and `tx-ms-free`. Stage a, the ten lists: `TXR-none` (a decided negative only) stops the track, else `lists-go` goes to the user with Basic Pitch's real-DI precision. Stage b, on the user's go: Guitar-TECHS P1/P2 truth windows and GOAT's 27 development windows; `TXR-vote`, `TXR-ms`, `TXR-ends` or `TXR-undecided`, with the `veto-holds` flag. The bridge reads the winner against "Measure first"'s stored `nv-*` distances. An input guard in code refuses anything outside that material. Not run. Section 14 (`phase_tx_size_amend`): MuScriptor large screened beside medium on the ten lists, its own gate (`gate --size large`, list kinds `list-large`, `list-large-free`), large picked only when `tx-ms`'s note F large − medium is clear of zero above (else medium kept, large open for the user), speed beside, no switch to small. Sections 15 to 17: large gated (4.91 s per input on MPS); the list screen lists-go on both sizes, the pick undecided (medium kept, large open); the user's go on stage b with large and their stance that accuracy is not given up for speed (`phase_tx_go_read`): large for every later MuScriptor stage unless measured worse, and the speed-only rules (the two-hour switch, `slow_ok`) retired.
- [window-count-plan.md](window-count-plan.md) (declared 2026-11-21 from Plan 2 of the draft plans after R-alone, W0 only, after an independent review with changes C1 to C5; code `learn/window_count.py`, ledger `preset-ladder` `phase_wc`): the truth count of guitar-alone windows. Per 10-s window, the requested part plays (60% of frames) and every other guitar (the replay's no-other-guitar rule: acoustic, the keyboard player's and doubles included) plays in no frame; 90%, same-part, three-disjoint and curve counts beside. On the locator's 36 songs outside every held set (84 parts) and set 6's 67 MedleyDB songs (124 electric stems, activation annotations OR raw envelopes), each alone and pooled, band-clustered; `W0_TABLE` W-wide / W-some / W-rare at the user's 0.5 and 0.2, descriptive. CPU only; exposure unknown; stage D dropped; W1 held. → [results](window-count-results.md): run 2026-11-21 and audited (`phase_wc_outcome`): W-some in each set and pooled, by truth. Locator 0.248 [0.099, 0.396], MedleyDB 0.560 [0.443, 0.676], pool 0.454 [0.359, 0.550] (t intervals); the sets differ (set-balanced 0.404, genre-matched 0.346); locator in scope 0.381, high-gain none, leads 0.109; where other guitars play an offering part gives a median 65 s alone pooled, 28 s on the locator (post hoc); most songs offer none, so removing the other guitars stays the key lever. Open: `pipeline_fix.t95` uses z above 30 df.
- [stem-finetune-plan.md](stem-finetune-plan.md) (declared 2026-11-17 for stages 0 and N after two review rounds; code `learn/stem_finetune.py`, `pipeline_fix train-ft --c3r-rep`, ledger `pipeline-fix` `phase_s6`, `phase_s6_noise`, `preset-ladder` `phase_l6_noise`): Step 6, fine-tune on the product's stems. All four outcome tables coded first (`S0_TABLE`, `N_TABLE`, `P_TABLE`, `S6_TABLE`, with the training-noise rule). Built now: stage 0 (controls, seed-to-seed gauge, zero renders) and stage N, the training-noise repeat (R-all's recipe with two new seeds, a same-seed replay, read on the ladder's stored stems). The pilot and the full run wait for the user; no decision from stage N before the separate ear check of the score. → [results](stem-finetune-results.md): run 2026-11-17 to 18 and audited (`phase_s6_noise_outcome`, `phase_l6_noise_outcome`): S0-ok, then N-quiet by the score (+0.003 [−0.004, +0.010]); Step 6 stops and hands back. Post hoc: per-set reads between separate trainings are not trustworthy at about 0.015; one repeat barely bounds the noise; the replay is bit for bit; four pooled seeds gained nothing.
- [preset-ladder-plan.md](preset-ladder-plan.md) (declared 2026-11-17 and revised after three review rounds the same day, ledger `preset-ladder`, `phase_l0` to `phase_lrc`; code `learn/preset_ladder.py`): Step 2 of the plan after the 2026-11-16 review, where the preset is lost between the guitar alone and the product's stem. C3r's 480 held-out real parts, each read by its own fold's R-all pair from a ladder of inputs (the clean track; the stored backed mix; the exposed backed mix, built with the target 3 dB under the other guitars and the backing together, then the other guitars removed, so the target sits about level with its backing; that mix at the product's level; X-LANCE on the mix without and with other guitars; a perfect separator; `xlst_mdxc`), every answer rendered through the unit's own DI and judged beside S, the label, the training labels' centre (Cen), the model's own mean answer (Aconst) and each input's own mean answer over the other parts (the same-input constant, the per-unit reading test). Each unit's other guitars and backing come from a D_CC lender of another session, placed in S0's centred stereo layout. Staged cheapest first, every stage's outcome rule coded and every later command gated on its controls: stage 0 zero renders, stage 1 (Q1: does R-all read per unit, or is it a constant?) about 8,640 renders; stages 2 and 3 declared before they run. Writes the all-labels constants Step 1 reads (`PF/ladder/centres.json`). → [results](preset-ladder-results.md): stages 0 and 1 ran 2026-11-17, audited (ledger `phase_l0_outcome`, `phase_l1_outcome`): by the score R-all reads something of each recording in the exposed backed mix (−0.075 against its own mean answer), but against the label centre it is −0.025, undecided; stage 2 ran 2026-11-17, audited (`phase_l2_outcome`): on X-LANCE's stem the model is worse than Cen by the rule (+0.061, fragile; a heard-size gain over Cen ruled out), so Cen goes to Step 3; the separator alone costs +0.053 (mostly crunch, part of it isolation), the level step nothing, the other guitars about +0.07 to +0.09 outside the panel (undecided on the pool); the ceilings open separator work but reach only about Cen; stage 3 held until the re-centred read, under a stop rule set before it; the re-centred answer (the model's answer less its own mean answer on the same input plus Cen, with deviation controls) declared 2026-11-17 at 10:00 on the user's go after two review rounds (plan section 15, `phase_lrc`), run the same day with 9,600 renders, audited (`phase_lrc_outcome`): on the stem not shown better than Cen (+0.008 [−0.042, +0.058], a gain beyond 0.042 ruled out) but better than the raw answer (−0.052, the joint table's "flagged"); on the exposed backed mix not shown better than Cen (−0.027, undecided, underpowered); the stop rule's third branch: Step 2 stops, Cen goes to Step 3, separator work and stage 3 go to the user with both readings.
- [full-controls-plan.md](full-controls-plan.md) (Amendment 2 of the every-control plan; code `learn/full_controls.py`, `learn/c1a_ear.py`, `learn/full_controls_c1b.py`, `learn/full_controls_c2.py` and `learn/full_controls_c2b.py`, ledger `pipeline-fix` `phase_c1a` to `phase_c1a_outcome`, `phase_c1a_ear`, `phase_c1b`, `phase_c1b_outcome`, `phase_c2`, `phase_c2_outcome`, `phase_c2b`, `phase_c3`, `phase_c3_outcome`, `phase_c3i`, `phase_c3i_outcome`, `phase_c3s`, `phase_c3s_outcome`, `phase_c3b_s2_outcome`, `phase_c3c`, `phase_c2r_outcome`, `phase_c3r_outcome`, `phase_c3c_outcome`, `phase_c4`, `phase_a1`, `phase_a1_outcome`, `phase_a2`, `phase_a2_outcome`, `phase_a3`, `phase_a3_page`, `phase_c4_outcome`, `phase_a3_outcome`, `phase_ls`, `phase_ls_outcome`, `phase_ls_amendment`, `phase_t0`, `phase_t0_outcome`, `phase_t1`, `phase_t1p`, `phase_t1_outcome`, `phase_t1p_outcome`, `phase_t1x`, `phase_t1x_outcome`, `phase_r1`, `phase_c3b`, `phase_c3b_outcome` and `phase_c3b_s2`; code also `learn/full_controls_c3.py`; C1a ran 2026-11-09, F69; C1b ran 2026-11-10, F70; C2 ran 2026-11-10 and 11, F71; C3 ran 2026-11-11, F72; C3i declared; C2b ran 2026-11-11, F73; C3b's stage 1 ran 2026-11-11, F74; its stage 2 declared; C3i ran 2026-11-11, F75; C3s declared; C3b's stage 2 ran 2026-11-11, F76; C3c declared; C2r and C3r ran 2026-11-11, F77, R-all adopted; C3s ran 2026-11-11, F78; C3c ran 2026-11-11, F79; learning the amp from audio stopped; C4 declared; A1 ran 2026-11-12, F80; A2 ran 2026-11-12, F81, the stock-DI amp pick confirmed by the score; A3, its ear check, ran; C4 and A3 answered 2026-11-12, F82 and F83: the adopted model stays, the stock-DI amp pick heard over R-all's own; LS, the loudness step, ran 2026-11-12, F84: matched to within 1 dB on 21 of 29; the effects route and T0 declared; T0 ran, F85: the clean guitar reads most effect knobs, the stem barely; T1, render-and-compare through the song's own masking, ran 2026-11-13, F86: at chance; T1x, F87: with the guitar exposed the stem keeps an audible delay about half the time, read directly; T0x, F88: at that exposure delay on/off and time read from the stem; D1, F89: the delay reader's rule, rare and not yet precise; A2s, F90: the amp pick transfers to the product's stem; R1, the real-song test by ear, declared): every control on the real rows. A coverage table of all 131 Morgan rows and Tone King, with routes and blockers, then C1a: the EQ, pedals, compressor and gate searched on top of the labels, on N12's units and BKS. C1b to C5 follow: the time effects and the rest, every training record, the retrain, the ear page, and the clean-up re-tested. Declared 2026-11-09; C1a run (F69), its ear page and C1b run (F70): undecided by the score against C1a, its effect keeps all false; the C1a ear page out; C2 declared 2026-11-10: every FT2 real training row at budget 200 with C1b's stages A and B, the effects off by source, the near-silent guard, C1a's 40 continued by replay; C2b (amp choice on GOAT: the stored labels' main stage on each unit's two other amps, at most 22,684 renders) declared 2026-11-10; C2 run (F71): all 520 labelled, by the score well past the stored labels, 90 too quiet for the output control alone (49 before C2).
- [every-control-plan.md](every-control-plan.md) → [stage 0 results](every-control-stage0-results.md):
  how and when each route covers every manifest control (approved 2026-10-22 for stages 0–1;
  every control is learned); code `learn/every_control.py`. Stage 0 (94 renders): amp choice
  pays against a blind pick, band-weighted −0.048, part-weighted −0.044 [−0.062, −0.026] (high
  priority); no screened control is invisible to the judge, cab phase moves it most; Tone King's
  renderer works. Stage 1 can now run (not yet run): the trusted amp-track list now exists (T0's
  lists after the ear, 2026-10-25; 7 panel parts). Amendment 2 (2026-10-26): stage 2D is the trusted-data plan's T3, with
  its label space (115 Morgan controls) declared; the T3 design is in
  [trusted-data-t0-design.md](trusted-data-t0-design.md#t3-declared-2026-10-26-nothing-run).
- [real-song-exam-plan.md](real-song-exam-plan.md) (declared 2026-11-17; code `learn/real_song_exam.py`, ledger `pipeline-fix` `phase_exam`, `phase_exam_inputs`, `phase_exam_answers`, `phase_exam_ear`): Step 1 of the 2026-11-16 review's plan, the shipped model path run once on V-real's released mixes and scored against the real amp tracks, against generate's research preset (blinded headless runs), S, Step 2's constants and the stored label, with a blind page; a baseline, nothing adopted. Run and audited 2026-11-17 ([results](real-song-exam-results.md), ledger `phase_exam_outcome`): M − R −0.019 [−0.126, +0.088], undecided by the score; the page published privately; its ear read (2026-11-18, audited) concludes nothing: the positive control, L over R, was not heard, so M over R reads "the page had no power here" and Step 3 reads S3-nopower.
- [real-mix-test-plan.md](real-mix-test-plan.md): arm A and the direct model on the released mixes
  of stage F's songs against their unity sums (same takes), about 5.8k renders. Approved and
  merged 2026-10-22 (#267); amendment 1 (user): the direct model joins regardless of step 3's
  gate. It runs on V-real's parts (the trusted-data plan, 2026-10-23).
- [record-match-listening-plan.md](record-match-listening-plan.md) → [results](record-match-listening-results.md):
  a blind check of the judge by ear on 5 guitar-exposed parts: the ear broadly agrees with the
  judge's order (Spearman mean 0.8), the ceiling C is heard closest in 4/5, H beats S in 4/5, D
  third. 775 renders. Audited.
- [shrink-snr-judge-v3-results.md](shrink-snr-judge-v3-results.md): two zero-render checks from
  stored data. The best shrink does not measurably depend on stem SNR (a rule by SNR gains −0.003
  [−0.013, +0.007] on held-out bands, nothing on realistic stems; the clear shrink cost is with the
  true DI and a perfect target). Judge v3, re-scored on the record-match clips, agrees with the ear
  a little less than the default judge (Spearman 0.64 against 0.80). Audited.
- [bleed-listening-plan.md](bleed-listening-plan.md) → [results](bleed-listening-results.md), with
  the [bleed audit](audits/bleed-2026-10-16/README.md): bleed only in the Telefunken live-room
  sessions, audible on the high parts; the cleaning isn't adopted, and every key result holds
  without bleed. *Superseded 2026-10-22: dirty tracks are excluded, not flagged (trusted data
  only).*
- [data-quality-audit.md](data-quality-audit.md) (the record of the 2026-10-22 audit; evidence in
  [audits/data-quality-2026-10-22](audits/data-quality-2026-10-22/)): zero-render audit. In a median
  training or V_sep stem, 45% of the mel power lies above the median-aligned render (other music
  plus mismatch); bleed sits in the Telefunken live-room tracks; no different-notes DI pairing was
  found. Its proposed level-matched retrain was not run: the trusted-data plan (T0–T2) superseded
  it. In `learn/verify_tracks.py`, A5 ports its `crop_match2.py`; A6 builds on the bleed audit it
  joined.
- [song-to-settings-diagnostics-plan.md](song-to-settings-diagnostics-plan.md) →
  [results](song-to-settings-diagnostics-results.md): arm B has signal on renders but hedges
  toward mid-range on records.
  [song-to-settings-soundspace-plan.md](song-to-settings-soundspace-plan.md) →
  [results](song-to-settings-soundspace-results.md): the sound-space retrain (B2) beats the old
  arm B on songs but isn't shown to beat S; arm B is paused.
- DI-recovery track:
  - [separator-screen-plan.md](separator-screen-plan.md) → [results](separator-screen-results.md):
    separation halves the margin but rarely flips it;
  - [rank-margin-ladder-plan.md](rank-margin-ladder-plan.md) →
    [results](rank-margin-ladder-results.md): C′'s error is fine structure, and the margin is
    only a screen;
  - [di-fine-structure-plan.md](di-fine-structure-plan.md) →
    [results so far](di-fine-structure-results.md): fixes gap fill and treble, but no steering
    gain shown.
- [render-order-audit.md](render-order-audit.md): reused Morgan renders carried the previous
  render at hiss level until `isolate`. No decision overturned; set 5's C′-over-C is fragile
  (inconclusive if the at-risk parts are dropped).
- [audit-2026-10-11.md](audit-2026-10-11.md): an adversarial audit of the ML negatives.
  No calculation errors; the sound translator and the DI-network route are undecided,
  not failed; the 3 kHz cut hurts on clean and is off there.
- [sound-desc-plan.md](sound-desc-plan.md) → [results](sound-desc-results.md): predict
  the sound, not the knobs. With the same notes a sound description picks crunch presets
  well. A translator trained on plugin renders is undecided on real records: level with
  the DI chooser counting each band once, pulled down by one song (see the audit).
- [crunch-baseline-plan.md](crunch-baseline-plan.md) → [results](crunch-baseline-results.md):
  crunch starting presets per amp, lighter than the driven ones, are adopted on weak
  evidence (7 parts, 3 bands). The ML chooser over them is not shown (−0.056).
  Since 0.7.129 `generate` sets each to the labels' centre (`start/crunch-<amp>`, built by
  `learn/cen_crunch_start.py`) on the ladder's score and ear reads ([ladder-ear-results.md](ladder-ear-results.md)).
- [heavy-listening-plan.md](heavy-listening-plan.md) → [results](heavy-listening-results.md):
  a reliable listener (3/3 hidden references, 3/3 repeats). Tonal against temporal:
  neither. Clear heavy pairs: 5 of 6 with the judge, inconclusive. 9 trials were
  unanswerable: low-tuned guitars' low notes broke up in both menu presets.
- [clean-baseline-plan.md](clean-baseline-plan.md) → [results](clean-baseline-results.md):
  **confirmed.** Fixed clean factory presets per amp, chosen on development, land about
  12% closer than the clean template on held-out clean parts. `generate` now starts
  clean Morgan parts from them, and the chooser is not shown to add to them on clean
  parts (exploratory).
- [songs-check-plan.md](songs-check-plan.md) → [results](songs-check-results.md): from a
  separated stem the chooser keeps 75% of its amp-track gain (−0.114 against the starting
  preset, development).
- [set4-confirmation-plan.md](set4-confirmation-plan.md) →
  [results](set4-confirmation-results.md): **confirmed** on fresh bands. The rebuilt-DI
  chooser is about 8% closer than `generate`'s starting preset on clean and crunch parts
  (clean carries it), and harmful on high-gain.
- [closeness-review-2026-10-10.md](closeness-review-2026-10-10.md): a deep, four-part review
  of how closeness is measured. The judge is treble-deaf on parts with a dominant low end;
  the measure's DI level is a recording artefact; the "unbeaten fixed preset" verdict
  depends on the judge's weighting; the pooled p-values were overconfident.
- [heavy-listening-plan.md](heavy-listening-plan.md): listening check H, declared: on
  heavy tones, does the ear follow the judge's tonal or temporal part, and does the
  judge hold on SW50R and AC20.
- [codex-continuation-review.md](codex-continuation-review.md): what holds and what
  doesn't in the Codex continuation (held-out confirmation, diagnostics, pilots). Read
  this before any Codex results doc. Large evidence files are kept outside git
  ([EVIDENCE-OUTSIDE-GIT.md](EVIDENCE-OUTSIDE-GIT.md)).
- [validation-set3.md](validation-set3.md): the heavier-tone set, declared.
- [set3-heldout-use-ledger.json](set3-heldout-use-ledger.json): completed reserved-set
  use, recorded without altering the frozen metadata snapshot; the split is spent.
- [validation-set4-plan.md](validation-set4-plan.md) → [validation-set4.md](validation-set4.md):
  fresh held-out confirmation set, unused. 9 new bands (4 via the Internet Archive,
  amendment 1), 35 parts, all held out.
- [validation-set5.md](validation-set5.md): fresh held-out set, unused. 7 new bands
  with kept parts (14 sessions tested), 31 parts, all held out. 26 clean or crunch parts
  are in scope; 5 high-gain parts are report-only.
- [validation-set6.md](validation-set6.md): MedleyDB, held out and unused. 73 songs
  tested. Amendment 1: no DI-role rule passed its development calibration. Amendment 2:
  DIs labelled by ear (validated 10/10) give 5 parts, 3 crunch in scope from 2 bands.
  35 songs are marked as in MUSDB18 (train).

**Listening tests**
- [declared-listening-runner.md](declared-listening-runner.md): how the retired runner executed declared blind tests.
- [listening-objective-scoring.md](listening-objective-scoring.md): predates the judge.
- [heldout-listening-sw50r.md](heldout-listening-sw50r.md): done, inconclusive. Five
  parts ran, where six were needed.
- [prospective-match-validation.md](prospective-match-validation.md): never run. It
  needs a DI the user records, which the product no longer asks for.

**The matching engine and its benchmarks** (historical)
- [tone-matching-plan.md](tone-matching-plan.md): M0–M7 and the set-2 benchmarks, scored
  with the superseded objectives. Section 12s (0.7.146) is current: `match` tries every live
  control; its read is MXC-ships by the declared rule, not shown closer (audited 2026-12-28,
  confirmed with corrections)
  (`research/benchmark_all_controls.py`, ledger `phase_match_all_controls`). Section 12t (0.7.148) is current: the tremolo is read
  against a render of the same DI (`analysis/tremolo.py`); both parts of its check on the plugin are in it, audited. Section 12u is
  current: the search's score without the playing's pulse (`paired-v3`, `analysis/loss_profiles-v4.json`), and the rule
  that says what 0.7.148 ships (ledger `phase_match_false_tremolo` for both). Read and audited 2026-12-30: MSP-level, not shown closer
  or further than 0.7.146; released 2026-12-30 (0.7.148, #772).
- [library-arm-analysis-plan.md](library-arm-analysis-plan.md): scored with v3, so
  unconfirmed.
- [ground-truth-audit-2026-10-03.md](ground-truth-audit-2026-10-03.md): the audit of
  every result to that date. The roadmap lists which of its defects are still open.
- [Archived](EVIDENCE-OUTSIDE-GIT.md#archived-json) `data/matching/`: M-series, Tone King, atlas, search-signal, RT60 and harmonic
  outputs.
- [Archived](EVIDENCE-OUTSIDE-GIT.md#archived-json) `data/set2/`: the second validation set's benchmark, pipeline, neutral-start and
  library-arm outputs.

**Research** (`docs/research/`)
1. [round-1-song-only-matching.md](research/round-1-song-only-matching.md): partly run
   under v3.
2. [round-2-full-plugin-estimation.md](research/round-2-full-plugin-estimation.md): not
   run.
3. [round-3-supervised-preset-model.md](research/round-3-supervised-preset-model.md):
   superseded by the supervised-model plan.
4. [round-4-audio-ml.md](research/round-4-audio-ml.md), with its four input reports in
   `research/round-4/`. Its §5 lists the experiments the roadmap draws on.
5. [round-5-guitar-models.md](research/round-5-guitar-models.md): guitar-specific networks, tools
   and separators; what to try next.
6. [ml-plan-2026-10.md](research/ml-plan-2026-10.md): **the current ML plan** (October 2026,
   after the knob ceiling): generating settings from a song. The user's decisions are made; its
   section 4 is the ML session's work order. The three research reports behind it, which are
   background and not instructions, are in
   [`research/ml-plan-2026-10-reports/`](research/ml-plan-2026-10-reports/README.md).
7. [guitar-separation-2026-10.md](research/guitar-separation-2026-10.md): which open separator
   gives the best electric-guitar stem on Apple silicon (October 2026, for ML plan step 3).
   Keep htdemucs_6s: the best published model (BS-RoFormer SW) has no known weights licence,
   and the 2026-10-08 test's challenger gained only about +0.5 dB paired. Proposes a re-scoring
   test with a paired, band-clustered bar and spectral guards. Research, not a declared plan.
8. [di-riffs-and-part-classifier-2026-10.md](research/di-riffs-and-part-classifier-2026-10.md):
   shippable clean electric-guitar DI riffs by style and register, and open tools to tell chords
   from single notes and a part's register (October 2026, for the product session's listening
   page). Cut new riffs from Guitar-TECHS (CC BY 4.0, about 295 DI minutes; its low and mid
   chord strums later proved to buzz, and those two riffs now come from EGFxSet single notes:
   [riff plan](riff-library-plan.md)); power chords and
   riffs above open position are the one uncovered gap. Basic Pitch (Apache-2.0) is the
   recommended engine; its thresholds are untested. Research, not a declared plan.
9. [di-recovery-2026-10.md](research/di-recovery-2026-10.md): how to get a guitar DI back from a
   song well enough to steer the knob search (October 2026, for ML plan step 3's arm A). The
   rebuild alone breaks the search; the evidence points to its dynamics, so test that before
   swapping separators, and judge rebuilds by whether the target ranks above the start, not by
   coherence. Four local experiments, ranked by value, cheapest test first. Research, not a
   declared plan.
10. [di-rebuild-fine-structure-2026-10.md](research/di-rebuild-fine-structure-2026-10.md):
    designing experiment 4, a successor to C′ that rebuilds a guitar DI's fine structure under
    about 5–10 ms (October 2026, after the rank-margin ladder). Keep the waveform U-Net and change
    its training objective (loss): short-window spectral, phase-derivative and peakiness terms,
    then a balanced adversarial loss. A zero-render capacity check comes first; if C′'s output
    stage can't draw the detail, a zero-initialised full-rate head is tried before the loss route
    is called failed. A DAC-latent route only if its zero-training ceiling check passes. Fold 3
    first, gated on the known-target control. Research, not a declared plan.
11. [song-to-settings-rethink-2026-10.md](research/song-to-settings-rethink-2026-10.md): why
    step 3's arm B (a direct song-to-settings model) failed and what to try instead (October
    2026). "Many settings sound alike" fits the literature but can't explain the failure alone,
    because arm B also failed its positive control on renders. Score its existing samples in
    sound space first (best-of-K against random and jittered baselines, a direct sound-alike
    test), then an isolated-DI retrain, then one branch chosen by those results. Research, not a
    declared plan.
12. [local-objective-2026-10.md](research/local-objective-2026-10.md): how to make the song-only
    objective rank settings correctly near the starting preset, after the arm A levers results
    (October 2026). The local comparison mixes four differences (DI, stem vs reference, lag,
    mask), so separate them first. Level into the drive is the leading, untested mechanism: the
    committed per-knob split shows the rebuild wanting more input gain than the record, but some
    tone knobs are inverted too. Effect-size experiments: zero-render checks, a 14-band local set with audio kept, DI level
    and drive calibration, and leave-one-band-out corrections. Research, not a declared plan.
13. [fresh-di-amp-multitracks-2026-10.md](research/fresh-di-amp-multitracks-2026-10.md): where to
    find more fresh songs with a guitar DI and the amp track of the same take (October 2026). After
    checking the repo, no source checked adds fresh non-metal clean-to-crunch pairs: the
    project's sets 1–5 and label table have already used Cambridge-MT's, set 6 is MedleyDB, and the
    other sources are renders, single notes or unverified. Ranked routes: rule on the held-out
    sets, a local scan of the Cambridge sessions this search could not reach, Weathervane
    (declined by the user 2026-10-20), wider scope, or recording new material. Research, not a
    declared plan.
14. [cambridge-local-check-2026-10.md](research/cambridge-local-check-2026-10.md): route 2 of
    the fresh-multitracks report, run from this Mac (October 2026). The site still blocks scripts,
    but a Hugging Face re-host and the publisher's direct archives gave track lists for 11 of the
    15 unreached sessions: none has an electric-guitar DI, so 0 new DI+amp pairs. Two DI-only
    sessions no set has used turned up, both with caveats: Perpetual Escape "Stop And Rise"
    (never seen, gain unknown) and Dunning Kruger "Sascha" (set 3 downloaded it and set its one
    DI aside as unpaired). Four sessions and everything added since about April 2025 remain
    unchecked. Research, not a declared plan.
15. [hf-detail-losses-2026-10.md](research/hf-detail-losses-2026-10.md): how to recover C′'s
    short-time treble magnitude detail, the error the rebuild-gap study found (October 2026).
    Vocoder and codec recipes (HiFi-GAN, BigVGAN, Vocos, DAC, EnCodec) restore treble texture with
    a small spectrogram discriminator, but their wins are listening wins, not ranking wins; phase
    is worthless for ranking, so the period discriminator is likely misaimed. Ranked: the planned
    offset-removed 2–8 kHz loss, a bounded per-bin log-gain on C′'s output, the upsampler, an
    MPS-safe magnitude-only discriminator, a PANN feature loss. Corrects the DI recovery report.
    Research, not a declared plan.
16. [single-guitar-separation-2026-10.md](research/single-guitar-separation-2026-10.md): how to
    extract one target guitar from a mix with several guitars (October 2026). No usable model is
    shown to separate lead from rhythm or one electric guitar from another; open separators select
    by class. Ranked: keep the target's side of Mega-53's stereo stem (arrangement `pan` or the
    user's ear), a level-difference mask, centre/wide models, Mega-53's electric/acoustic heads
    when the other guitar is acoustic, per-song solo-region adaptation, then fine-tuning on
    synthetic multi-guitar mixes. Flags the licence tension and proposes a zero-render stage-F pan
    screen. Corrects the October separation report. 2026-10-20 (user): ranks 5 and 6 allowed on
    this Mac only; rank 9 (a new separator) out. Research, not a declared plan.
17. [direct-model-constant-2026-10.md](research/direct-model-constant-2026-10.md): how the direct
    model can beat the per-class constant on knob error (October 2026). The researchers found no
    paper that estimates amp-sim knobs from a song or stem with known answers, or reports a constant
    baseline. Part of the pilot's gap is likely the readout: E is minimised by each knob's median,
    but D_stem reports its top mixture component's mean and early-stops on likelihood. Ranked:
    zero-render checks on the stored models (median readout, averaging seeds and halves, a pull
    toward the constant, kNN in the trunk, a per-knob identifiability table), then one retrain with
    a residual median head early-stopped on E, trees, binned heads, frozen AFx-Rep inside the stem
    stage, then pretraining routes. Lists two licence questions for the user. Research, not a
    declared plan.
18. [di-source-inventory-2026-10.md](research/di-source-inventory-2026-10.md): which clean guitar
    DIs could widen the direct model's training set (October 2026, zero compute). Nothing on disk
    adds a band without spending a test or a held-out set. The 277-section pool is 49% high-gain
    or metal, and its clean sections are one band. The Telefunken file listings (2026-10-23)
    confirm one new band with an electric DI and amp track, Jen Hartswick & Nick Cassarino, which
    becomes a test band first (the user's decision); Uglybraine, Melt and the five sessions with
    no DI box hold no guitar DI, and Braiden Sunshine's is probably acoustic. Then Strobe and
    MekaPhil (B2's parked songs, now allowed for training), EGDB and GOAT (licences confirmed),
    then stage F's 10 bands into training once enough new test bands exist. Costs at 77 renders
    per section. The Cambridge-MT scan (2026-10-23) found no new band with a confirmed DI + amp
    track on the hosts it could read. Later on 2026-10-23: Blue Manic "Acomatay" (5 DI + amp
    pairs) downloaded as a second reserved test band, EGDB's 240 DI clips downloaded, GOAT's
    access requested. The newer-host listing (2026-10-25, through the user's Chrome) finds 5 new
    in-scope DI bands: Ember Rev, Empty Signifier, Goran Levi, Mòpia and Sören (Empty Signifier and
    Mòpia scope by ear); all five are downloaded and are training bands (user, 2026-10-25; ledger
    `cambridge-new-training-bands-2026-10-25`), checked by T0's standard before they train. Heard 2026-10-26: 1 DI admitted (Empty Signifier ElecGtr2DI, high gain).
    Strobe and MekaPhil ×4 were taken in for training on 2026-10-26. They are DI only: 13 of 18 DIs pass D2/D3, and
    ear page part 9 is pending (heard 2026-10-26: all 13 admitted; since 2026-10-27 a DI-only DI with no style is
    "unknown", out of the high-gain cap, and Timeless Part 2's 2 DIs take their amp track's clean tone). Strobe "Gone" and "Nostalgic" were taken in the same day with no usable DI: no file is
    named as a DI, so their 7 guitar tracks are excluded.
    Research, not a declared plan.
19. [effect-detection-2026-10.md](research/effect-detection-2026-10.md): why the every-control model
    reads so few time effects and knobs, and what to change (October 2026). The tone probe already
    shows the mix, not the labels or the features, is the main loss; faint "on" labels explain only
    part of the delay. Adds: `gtr_mss` is in effect BS-Rofo-SW's frozen guitar output, trained on
    undisclosed data, so whether it drops tails is untested; a wet-target fine-tune recipe (MPS gate
    first); an audibility measure taken in the mix for step (c), with the rulings it needs from the
    user; Hinrichs 2022's synthetic-mix results; and why amp knobs read only modestly. Ranked: the
    wet-target fine-tune, audibility labels in the mix, an ideal-ratio-mask indicator (not a bound),
    a pooling check on D_F5mix, effective-drive and response-curve heads, then stereo. Research, not
    a declared plan.
20. [morgan-community-presets-2026-10.md](research/morgan-community-presets-2026-10.md): where real
    Morgan Amps Suite presets can be found to centre the training draws on (October 2026; nothing
    downloaded). The plugin's own banks (108 installed: 44 SW50R, 34 PR12, 30 AC20; Suite X says
    "more than 100", overlap unknown) are the only large source. Outside Neural DSP about 65 presets
    are known: one free 14-preset Gumroad pack (no licence stated), three paid or unclear packs of
    15 and 5 in an unread YouTube giveaway, plus unknown counts on PresetJunkie (behind a login),
    soundlearn and Discord. The forum, Reddit and GitHub hold no Morgan files; no Discord export was
    found (Neural DSP's Discord reportedly has "a few", behind an expired invite). Song tones: two
    factory presets named after songs and one artist tone, all installed; names in the unread
    sources could add more. Each source is mapped onto the licence and cost rule, and community packs
    must stay out of the factory folder. Research, not a declared plan.
21. [real-amp-chains-2026-11.md](research/real-amp-chains-2026-11.md): where to get 100+ distinct
    real amp chains with a matched DI for the real-amp centre (November 2026; nothing downloaded).
    Recorded DI + real-amp datasets add up to about 13 physical amps, only 3 mic'd (Guitar-TECHS,
    already held, one held out); band multitracks are nearly all in use or held out. Only NAM
    captures on TONE3000 reach thousands of distinct chains, and only its `amp-cab` packs can be
    real mic'd chains (the tag is the creator's, so filter to NAM packs that name a mic); each
    pack's licence appears to fit, but its site and API terms forbid bulk download, so the plan's
    "don't" line holds (refined wording given). Ranked: filtered `amp-cab` packs through a
    research-access request to TONE3000 (the user's call), then GOAT's renders (access requested; a
    capture plus a random Nolly cab IR, so no render is one real rig; its "8.5 TB" is a download
    statistic, not its size). The main catch for captures is input level. Research, not a declared
    plan.
22. [perceptual-measures-2026-11.md](research/perceptual-measures-2026-11.md): which open
    perceptual difference measures could rate two guitar renders as the ear does, after F44 and
    F45 (headphones) found the judge weighs treble above the ear and the effects below it
    (November 2026; nothing installed or run). The project's exploratory Zwicker loudness and
    CDPAM rows already put the treble steps top 3 (F45). No open measure has been tested against
    listeners on guitar setting changes, so the ranking is a prediction: HAAQI (pyclarity, MIT;
    read its sub-terms, may over-score input gain), PEAQ's separate outputs (GstPEAQ, the only
    open advanced version), and reverb cues (an impulse response estimated between the two
    renders, in just-noticeable differences, or the PREV model); whether embeddings (AFx-Rep,
    MERT, CLAP) weigh one kind of change against another as the ear does is untested. Corrects
    two claims in round 4's A-closeness (MoSQITo has no fluctuation strength; HAAQI's bands stop
    at 8 kHz) and narrows its sharpness term to recordings. Checks: ODAQ for the code, Osses's
    reverberance set and TONE3000's A2 ratings for the answer; F44's and F45's answers only
    screen, the test is a fresh blind page. Research, not a declared plan.
23. [blind-reverb-delay-2026-11.md](research/blind-reverb-delay-2026-11.md): proven tools that
    read a guitar's reverb (on/off, mix, decay) and delay (on/off, mix, time, feedback) blind
    from a song or a stem, the survey F50 deferred the masking renders for (November 2026;
    nothing downloaded or run). None exists: published results stop at single held notes in
    synthetic mixes (Hinrichs 2022), isolated tracks (RemFX) and reverb on a whole mix (CLAP);
    no method reports a feedback-specific error; encoder probes read reverb and delay knobs
    about equally poorly (RLAT). Nothing found replaces the deferred renders. Ranked shortlist
    of seven, with real costs (only the clean targets are stored as audio): a long-window
    cepstrum for delay time (no download; the first test, an arm beside E1c on the targets, then
    E0's 84 stored stems, paired against F49's picker), a cepstral-input arm on the stored
    log-mels (hours of approved training), AFx-Rep, Fx-Encoder++ and CLAP probes (downloads, the
    ML session's and user's call, plus rebuilt mixes and re-separated stems), the RemFX
    detector, and speech room estimators as a negative control. Effect removers and dereverb
    models need the user's separator ruling. Research, not a declared plan.
24. [proven-methods-preset-recovery-2026-11.md](research/proven-methods-preset-recovery-2026-11.md):
    which methods the field has proven for recovering effect settings from audio, for the ML
    models and scoring review session (November 2026; nothing downloaded or run). Five topics:
    matching through a non-differentiable plugin, blind drive estimation, few-label adaptation,
    listener-validated timbre measures, and reading one instrument in a mix. Nothing is proven
    on this problem. The closest real-recording study (Yu et al. 2025, vocals) rated plain
    regression lowest; MFCC nearest-neighbour retrieval tied a prior-regularised search, which
    was gradient-based (untested gradient-free). Ranked thirteen, each with its change to the
    flow, evidence size, licence, Mac cost and cheapest decisive test: first a light-touch
    real-amp adaptation (W/FT weight interpolation with no training; bias-, head- or
    first-block-only tuning in minutes) and frozen-trunk readouts shrunk to the centre, then
    drive recast as breakup plus effective drive at a fixed input level (a gain sweep of about
    130 renders), song-level pooling, source-informed mix reading and a two-part (linear plus
    nonlinear) score. Downloads and installs are the ML session's and the user's call. Corrects
    round 2's reading of Yu et al., round 3 on PNP and SynthRL, and the proxy rule. Research,
    not a declared plan.
25. [model-features-judge-fit-2026-11.md](research/model-features-judge-fit-2026-11.md): whether
    the model family, the input features and the judge fit the project, for the ML models and
    scoring review session (November 2026; nothing downloaded or run). The small CNN family is
    about right; the heads, the inputs' invariance and the judge are not. Ranked shortlists of
    five for network type (categorical knob heads on the 0.25 lattice conditioned on amp and
    switches first; a frozen EfficientAT screen), features (onset-split statistics and flatness
    for drive, a band-limited long-term spectrum for tone and cab; per-clip normalisation only
    on a drive branch) and judging (J0's tonal and a split-half term beside J0; a zero-render
    flip screen on the stored ear pages, confounded by amp and DI; one fitted weight at most; no
    song-only measure validated), each with evidence, licence, Mac cost, cheapest test and
    rule-out result. Selection: the winner's curse exceeds the effects chosen on, so BKS vetoes
    and a finalist needs about 27-45 bands. Corrects the methods report on encoders and level.
    Ends with a plan order. Research, not a declared plan.
26. [efficientat-pretrained-reuse-2026-11.md](research/efficientat-pretrained-reuse-2026-11.md):
    what EfficientAT's published comparisons teach and how pretrained audio CNNs are best reused
    on small regression tasks, for the ML models and scoring review session (November 2026;
    nothing downloaded or run). Its big gains (distillation, ImageNet start) need AudioSet's 2M
    clips and come only through the weights; what carries to 520 labels is the readout: pooled
    middle blocks beside a time-averaged mel. Frozen EfficientAT beats a mel summary on time
    structure, ties on static colour and loses to task-trained models; nothing published reads
    amp or effect settings with it, with style statistics or with tagger classes. Recommends
    testing it once, frozen, middle blocks beside the mel, with cab as the primary and the
    plugin-to-real transfer read (T1, against P-ridge) as the key test, a pass being a lead to
    confirm on an unchosen set; stored mels cannot feed it, so audio is rebuilt (zero renders),
    and its front end needs torchaudio (the user's call). Clarifies PR #394 on the mel
    concatenation and Combes, and corrects where the weights live. Research, not a declared
    plan.
27. [effects-estimation.md](research/effects-estimation.md): proven methods and tools for
    reading the time and modulation effects (reverb, delay, tremolo, spring, doubler, width,
    tempo sync) from a song or a separated stem, for the ML session (November 2026; nothing
    downloaded or run), mapped onto the effects route (R4 floor, T0, then R1 or R3). Builds on
    blind-reverb-delay-2026-11.md. No published method reports per-knob accuracy for one
    instrument's effect in a real song or stem; on solo guitar, detection is close to solved and
    tremolo is regressed under a backing by one group (Hinrichs). Separators train on wet stems
    and keep tails (about 75% of the wet energy survives in X-LANCE's stem), so T0's
    target-to-stem gap (F85: delay on/off 0.82 against 0.58) overstates what a separator
    fine-tune can recover; there is no published guitar fine-tune recipe, though CrowdioSet
    trains with wet targets. Its first test, candidates passed through the song's own backing
    and separator, was declared as T1 within R3 (`docs/full-controls-plan.md`); the report lists
    where T1 differs and proposes extra arms beside it. Unread knobs stay on R4. Doubler on/off
    can be tested in mono (F67), and whether T0's draws carry it is flagged; only spread, width,
    ping-pong and pan wait for stereo. Datasets: none pairs real songs with effect settings.
    Research, not a declared plan.
28. [lead-guitar-extraction-2026-11.md](research/lead-guitar-extraction-2026-11.md): how to pull
    one electric guitar part (the lead, without the rhythm guitars, keys or bleed) out of a
    commercial stereo song, for the ML session (November 2026; nothing downloaded or run). No
    open model, prompted or not, has been shown to pick one guitar out of several; all select by
    class. The default route separates the plain mono fold; the centre option (`stem_C`, the
    user's pick on 5 of 7 R1 songs, unscored then) masks the song before separating, which
    leaves two overlapping hard-panned takes about 7.4 dB down and strips most of the lead's
    stereo tail; no product-path option then gave the separator true stereo (`xlst_mdxc` does
    since 0.7.128). Builds on and updates the stereo-side screen (stereo-side-results.md): on
    Mega-53 stereo stems its best centred-lead
    result was the MDX23C centre model (+1.35 dB) and its unsmoothed coherence mask gave +0.35,
    none reaching +2 dB. Maps onto the separation plan (separation-plan.md), whose S1 already
    tests true stereo, the centre mask and that centre model on X-LANCE. Ranked tests: two
    zero-download S1 arms that mask after the stereo separation (psi^4 and a time-smoothed
    coherence gate), read on S0 and on the October LC contexts, since S0 puts all other guitars
    at one pan; an ear check on the R1 songs; a stronger learned centre model (204 MB); two
    untested open lead/rhythm checkpoints (337.1 and 109.8 MB, no licence or metric); a
    refinement net on frozen `gtr_mss`; a lead-vs-rest fine-tune pilot (about 12 h per fold per
    1,000 steps on the CPU, the only measured rate within the 20 GB memory cap, since MPS ran
    over it; level collapse is the main risk); SAM-Audio small last. Corrects
    round-5-guitar-models.md's "MVSep lead/rhythm 9.0–9.2" figure. Builds on
    single-guitar-separation-2026-10.md. Research, not a declared plan.
