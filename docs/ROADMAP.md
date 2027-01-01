# Roadmap

The one living plan. Update it when a result lands or a decision changes; the detail
lives in the linked documents. Last updated 2026-12-13.

## The goal and the board (reset 2026-11-29)

- **The goal (the user, 2026-11-29):** song to preset. The song file in (no DI), one preset out with every setting
  (amp, pedals, EQ, cab, effects): the one that best fits the song's guitar. Any chooser will do: a neural network,
  another model or a deterministic song analysis. Starting presets are only an initial vector, never a goal.
- **The one measure is the board** ([plan](board-plan.md); ledger `board` `phase_board`): about 20 clean/crunch songs
  with the guitar exposed. Self-built songs have a known true preset, so they get the ear and the score; real songs
  get the ear. An **entry** is a method that outputs one preset per board song. It is read blind by ear against the
  song, paired per song, ties allowed, against the current best; effect sizes reported, no made-up bars. Component
  reads (floors, losses, oracle rows, gap splits) are diagnostics only.
- **Entries:**
  - **brd-now**, the product's output at 0.7.129: the first current best and the first entries' opponent.
  - **brd-ceil**, the true-DI search preset, on self-built songs only: a ceiling, never a product candidate.
  - Next: brd-model (the settings model as it is, T3), brd-search (song-direct search over every setting, T4),
    brd-fx (effects from the song, on the best entry, T5).
  - **T3, brd-model, declared 2026-11-30** ([plan section](board-plan.md#t3-brd-model-on-the-board-declared-2026-11-30);
    ledger `phase_board_model`, `BRDM_TABLE`): read once against brd-now on board version 2 (built and real songs).
    model-1 (audited): **BRDM-above** on 12 built songs (8 / 3 / 1); the 5 real cards all can't-judge.
  - **T4, brd-search** ([plan](board-plan.md#t4-brd-search-on-the-board-declared-2026-12-01)): stock-guitar search;
    not launched (the transfer effect adverse by the score).
  - **T4b, brd-rebuild** ([plan](board-plan.md#t4b-brd-rebuild-on-the-board-declared-2026-12-01)): brd-ceil's search
    through a dry guitar rebuilt from the song's X-LANCE stem by C′. **BRDR-unknown** on brdr-1 (7 / 1 / 3) and
    brdr-2 (11 / 2 / 5). The clean songs lean its way.
  - **T4d, brd-rebuild-2** ([plan](board-plan.md#t4d-brd-rebuild-2-on-the-board-declared-2026-12-02)): the rebuild net
    retrained on X-LANCE stems; **BRDT-unknown** on brdt-1 (14 / 1 / 14).
  - **T4b, brdr-3** ([plan](board-plan.md#t4b-brdr-3-a-confirmation-page-on-fresh-clean-songs-declared-2026-12-03)):
    the user's confirmation page on 12 fresh clean songs (confounds: sessions 7 / 5, folds 7 / 5, true presets mostly heard before): **BRDR-above** (7 / 0 / 2 on 9 deciding songs, by one answer), audited; brd-rebuild is the current best for clean built songs only; the win sits on one backing session; next the real-song step.
  - **Real-song step, cardcheck-1** ([plan](board-plan.md#real-song-step-cardcheck-1-the-card-check-declared-2026-12-05)):
    the card check before any real read of brd-rebuild (a C′ card plays what the search optimised): real cards
    Keep/Drop, and a known-truth check on 20 built songs (agreement, a_m, a_r, lean; `BRDK_TABLE`). Declared
    2026-12-05. **BRDK-flips by the score** (a_m 0 / 10, lean 0.95); the user agreed the C′ real card is unfair, so
    no real read through it counts; next brdr-4 and the crunch split search. brd-rebuild's real-song presets go
    to the user for an A/B in the plugin (not a board read).
- **Where it stands (2026-12-06):** day one heard brd-ceil above brd-now. Current best per class: clean
  **brd-rebuild** (brdr-3; brda-1 on 19 real-amp clean songs BRDA-above 16 / 3 / 0, audited); crunch **brd-model**
  (brd-dyn a candidate by the score, page brdd-1 running). The clean route is in `generate` (0.7.132, below).
- **Parked** (each needs a board-driven reason to reopen):
  - Route 3, the LOUDAR prior fine-tune: **PT-flat** (no kept checkpoint read better than the released prior; the
    fresh parts stay unspent; ledger `phase_scratch_tune_outcome`).
  - The DI rebuild, and gap and oracle studies.
  - Work centred on starting presets, and the user choosing among candidates (rejected by the user).
- **The board renders on Morgan Amps Suite X** (2026-12-05; the user retires the original plugin): X rendered
  silence until its engine got one turn of the host's main run loop, which learn's render server now gives it
  ([measuring](measuring-against-the-plugin.md#the-x-editions-need-the-main-run-loop-to-turn-once)). Learn renders
  X only and reads presets from its folder. The original edition survives as a historical label.
  The parity run now refuses before rendering because it required both editions.
  The comparison of X with every sealed entry is preserved
  (`learn/board_x_parity.py`; ledger `phase_board_x_parity`); sealed records keep render path "original". Part C's
  recipe is re-sealed for X (`phase_board_x_recipe`). Time effects (reverb, doubler, delay) are not at parity; no
  board preset uses them.
- **The clean route, declared 2026-12-06** ([plan section](board-plan.md#the-clean-route-brd-rebuild-into-the-product-declared-2026-12-06);
  ledger `phase_product_clean_route`): a clean song gets brd-rebuild's preset in the product, a crunch song
  brd-model's; any declared failure falls back to brd-model's preset with its reason. The stage is
  `learn/product_rebuild.py` (the board's code imported, not copied); the parity check `learn/product_parity.py`
  must reproduce brda-1's 8 sealed fold-2 presets (`PCR_TABLE`) before the product session wires it in. Parity read
  `PCR-within` (audited: 0 of 8 exact, every song within 0.0035 in ln J0; 2 are different presets equal by the score).
  **Shipped in 0.7.132** ([U3](board-plan.md#the-clean-route-brd-rebuild-into-the-product-declared-2026-12-06)):
  `generate` with a song file routes clean to the rebuild route and crunch to brd-model by default, fails closed to
  brd-model's preset with the route named, keeps brd-model's gate, and records a canary render per run. Its XMLs
  reproduce the heard clips on the 6 parity songs whose presets match (A7).
- **Next tracks, declared 2026-12-05** ([plan section](board-plan.md#next-tracks-2026-12-05)): brdr-4 (brd-rebuild,
  clean, other backings, fold 2), **brd-split** (a new crunch entry: brd-rebuild's search on brd-model's linear block;
  read brdp-1), **brda-1** (real-amp songs with a true DI: each preset through the true DI in the real backing,
  against the real amp track; the first real read with no circle), and brdq-1 (a DI-free measure, only on the user's
  yes). The current best is now per class: brd-rebuild for clean built songs, brd-model for crunch and real songs.
  First the census of usable real-amp songs (zero renders), then T-B's code, then T-A. No render until the Morgan
  Amps Suite X path is checked or the user names the path. The census is sealed (18 clean / 3 crunch at the default
  tiers); brda-1's code (C2: intake, the Songs, the scope page, the entries, the cards and the read) is written and
  tested, nothing run (`phase_board_realamp_c2`).
- **2026-12-06:** brd-split is not run (a crunch-route review found, by the score, neither half of it carries a gain
  on crunch; the user does not want heuristic composites). brdr-4's code is written and tested (the backing builder,
  the sessions and their scope page, the draw, the page); it waits for the orchestrator's go once brda-1's clean count
  is in hand. Nothing run.
- **brd-dyn, declared 2026-12-06** ([plan section](board-plan.md#brd-dyn-crunch-dynamics-the-premise-check-first-declared-2026-12-06)):
  the user's route 1 for crunch: a level stage learned on a frozen C′ so the rebuilt DI's crunch dynamics come out
  right, reads brdd-1 (crunch) and brdd-2 (clean). First the premise check P1 (two oracle rows on the 14 stored
  crunch songs, `DYNP_TABLE`), which can drop the route before any training; its code is written and tested, nothing
  run (`phase_board_dyn`; the code review's amendments in `phase_board_dyn_amend`, with the offered raw-DI row).
  By the score the deployable carrier (C′ levelled by the LUFS step only, crunch) held on 14 stored songs; the page
  brdd-1 on fresh crunch songs is coded (`phase_board_dyn_page`).
  **Read and audited 2026-12-07: BRDD-above, narrowly** (`phase_board_read_brdd-1_outcome`, CONFIRMED WITH
  CORRECTIONS). brd-dyn was heard above brd-model on the 13 built crunch songs where its route ran: 8/3/2, share
  0.73 [0.54, 0.92] at 90%, closeness +0.92. 5 of 18 fell back to brd-model's preset (counted as ties: 0.67 [0.53,
  0.81] on 18). Not shown beyond this page: clustered by backing session not known [0.47, 1.00]; fresh DI files 4/1/2,
  not known; outside the DI files that chose the LUFS step 0.63 [0.33, 0.92], not known; 11 of 13 on one player's DIs;
  3 sessions and 13 deciding against a plan of 24 (power 0.48 to 0.66); one card moves the bound to 0.50; the North To
  Alaska backing is unverified (the listener's note on a fallback card). The score beside: −0.179 [−0.308, −0.050];
  ear and score agree on 9 of 10. brd-model stays for released real songs (unjudged). Moving the product's crunch
  route is the user's call. The user said "Switch now" (2026-12-07): the crunch route's plan runs (the stage, then
  parity on brdd-1's 13 deciding songs, then the product); brdd-1's seals reached main at the second board
  milestone (`phase_board_milestone_main_2`).
- **brd-stemfit-lufs, declared 2026-12-07** ([plan section](board-plan.md#brd-stemfit-lufs-the-retrained-net-with-lufs-only-levelling-on-clean-the-score-cell-first-declared-2026-12-07)):
  does the retrained rebuild net give a better clean preset once the carrier rule's re-EQ is gone? First the score
  cell SFL by the score on 18 stored clean songs against brd-rebuild (`SFL_TABLE`, a mean-only gate at -0.10;
  predicted SFL-none, about 1 in 8). Page brdf-1 only on SFL-candidate, under its own amendment. **Run and audited
  2026-12-07: SFL-none, "not shown", by the score** (+0.238 [−0.028, +0.503] on 18; 6 better, 11 worse, 1 tie,
  concentrated in three songs; not shown better than brd-model either). No page, no sfl-october; clean keeps
  brd-rebuild as shipped (`phase_board_stemfit_lufs_outcome`).
- **The crunch route, declared 2026-12-07** ([plan section](board-plan.md#the-crunch-route-brd-dyn-into-the-product-declared-2026-12-07);
  ledger `phase_product_crunch_route`): the stage takes brd-dyn's LUFS-only levelling for crunch (clean unchanged);
  the parity check `learn/product_parity_crunch.py` must reproduce brdd-1's 13 deciding brd-dyn presets, its 5
  fallbacks as sealed, and read the gate row (PCG) before the product flips crunch's route. **Parity run and
  audited 2026-12-07: PCR-within, PCG-acts** (`phase_product_crunch_route_parity_outcome`, CONFIRMED WITH
  CORRECTIONS): equal by the score, 5 of 13 exact, 10 of 13 the same sound (null rule, not heard); mean ln J0 +0.0012
  [−0.0072, +0.0096] on half B, the largest song +0.054; the 5 fallbacks as sealed; 3,683 renders. The gate row's
  anchors hold; the swap to brd-model's gate acts on 3 songs, so crunch keeps the search's own gate (the user's D3
  default; by the score only, brd-model's gate is closer on 2 of them, not heard; superseded by ML's D3, below). U3 may ship the crunch route.
  **U3, the product (0.7.133, PR #682; not yet released):** crunch takes the rebuild route; ML's D3 (by the score,
  2026-12-07) then set crunch to brd-model's gate, as clean has. Phase B passed: 13 of 13 crunch XMLs null at the
  drift floor against their references, the 2 fallback writes give brd-model's settings, and one end-to-end run on a
  brdd-1 crunch song reproduced the parity's inputs and the sealed answer (282 s).
- **T5, brd-fx, declared 2026-12-08** ([plan section](board-plan.md#brd-fx-effects-set-from-the-song-declared-2026-12-08);
  ledger `phase_board_fx`; code `learn/board_fx.py`, `learn/board_fx_build.py`, `learn/board_fx_run.py`,
  `learn/board_fx_set.py`, brde-1's page in `learn/board_page.py`). brd-fx is the product's preset at 0.7.133 with
  reverb, delay and tremolo set from the song. It is read against brd-prod (the shipped preset, effects off) on the
  page brde-1 (`BRDE_TABLE`). Built wet twins (a factory block on a built song's dry truth: half as shipped, half at
  x0.5 on the amount, Q3) make the truth known.
  - The readability check FXK runs first and stops with no page if no effect is readable through the stem and the
    carrier (B1). Only then do the product's searches run; crunch dry forms reuse product-parity-crunch's sealed runs
    (B2).
  - The setter's thresholds are frozen on dev before the page is drawn on disjoint DI and factory files (B7).
  - Dev ran (6,787 renders): SET-lean by the score, in-sample; the setter is frozen (reverb, tremolo; delay never).
  - Phase 3 (`learn/board_fx_page.py`, ledger `phase_board_fx_page`): the user chose the page as declared
    (2026-12-09); a BRDE-thin result means park, or build more songs, with no re-analysis.
  - **brde-1: BRDE-thin, certain, with no sitting (2026-12-09, audited, `phase_board_read_brde-1_outcome`).**
    - The frozen setter turned no effect on for any of the 28 page songs, so brd-fx equals brd-prod and the page has
      0 two-letter songs.
    - It read 21 songs. The product fell back to brd-model on the other 7 (6 carrier checks, 1 rebuild).
    - The highest reverb score was +0.0008, against a threshold of +0.0031. The thresholds were set in-sample on dev.
    - Renders: 6,181 on the page and 13,579 for brd-fx in all.
  - **The user's call (2026-12-09): "Park, plan a delay detector".** brd-fx is parked. A delay detector will be
    planned separately. The product is unchanged (time effects off), and brd-prod keeps the built slots.
- **Any Mac, declared 2026-12-09** ([plan section](board-plan.md#any-mac-the-song-file-path-off-this-mac-declared-2026-12-09);
  ledger `phase_product_anymac`; code `learn/product_trace.py`). No board change: it ships product 0.7.133's entries to
  any Apple Silicon Mac, as the user chose; the delay detector is the next entry. The user's D2: swap the stock DIs to
  open-licence ones (its own plan); D6 (revised 2026-12-09): our nets ship for educational, non-commercial use,
  trained on non-commercial sources, with a takedown line; the sources need not each be named.
  - B1 (2 renders): Morgan Amps Suite X rendered under an empty scratch HOME, the canary the same as at release; no
    second account needed (D8).
  - U0: the traced runs on the two sealed parity songs list every file the chain reads, by class and by the plan's
    row; the starved run's table (`PCF_TABLE`, with B2's leak cell) is coded before U5.
  - U1 (zero renders, `phase_product_anymac_records`, `learn/product_records.py`): the sealed records (C2's trained
    union, GOAT's mic lists, X's recipe made portable, the factory starts' table) stand in for private sources only
    where they are absent. On this Mac each equals its computed value; under a scratch HOME the answers stage gives
    the sealed answers on both parity songs, and the menu rebuilt from X's factory folder equals this Mac's.
  - U2 and U3 (zero renders, `phase_product_anymac_bundle`, `learn/product_bundle.py`,
    `learn/product_parity_anymac.py`): the bundle staged privately (33 members, every pin holds, the scan clean, the
    same bytes twice, no coverage stop), the training sources of both nets named (D6), the stock slot refusing until
    the stock swap's adoption; the starved run's runner with its cards coded, not run. The stages self-check equals
    the sealed runs on both songs. Next: U4 (setup, the product session).
  - U3's reader of S5's references (zero renders, `phase_product_anymac_references`): once the stock swap is
    adopted, U3's `plan` takes S5's two real runs as the references, every field checked against the `_adopted` seal;
    its cards render as S5's did. Next: U5's starved run.
  - U5 (2026-12-12, `phase_product_anymac_outcome`, audited CONFIRMED WITH CORRECTIONS, wording only): **PCF-exact**
    on S5's references. Under `env -i` with a scratch HOME set up from the staged bundle and a `git archive` export,
    both songs give every stage hash and the written XML byte for byte equal to S5's real runs. There was no leak and
    no trace stop, and only the product environment ran. No card was due. 552 renders and 2 separations; about 4.5
    min a song, largest process about 1.2 GB. Next: U6 (release and docs) after the user's D9 (publish).
  - U6, docs and the status fix (0.7.141, after brd-tame; PR #719, its merge held for the user's D9): NOTICE (the nets'
    licence line, the riffs' CC BY credits, X-LANCE, no factory values), `reference/songfile-setup.md` (downloads,
    sources and sizes, U5's measured numbers, the X 1.0.0 pin, the licence table), the generate skill's ask before the
    first download (`status`, then `plan`, install only on a yes), and README's pointer. `status` now reads a ready
    install (its marker, its python running, the shipped lock) without a builder CPython on PATH, as U5's `env -i`
    run needed. U5's equivalence was shown at 0.7.136 (commit 8246a12a), before 0.7.139's output level and 0.7.140's
    trim-back; so before the merge one song (the clean U5 song) is set up from the 0.7.141 export under `env -i` and a
    fresh HOME and run once, against one normal local run at the same head (preset XML, route.json, search.json byte
    for byte; scratch only, no ledger row; the result is on PR #719). Still to do: the GitHub release itself (D9),
    and, as a separate follow-up on ML's runner side, `compare --input`, `--label` for reruns and a song sha256 check
    in the launcher.
  - D9 yes 2026-12-12; nets relicensed CC BY-NC 4.0 (the sealed D6 ledger row keeps the earlier wording).
  - Wording (0.7.142, 2026-12-16, the user's yes): user-facing text calls generate's audio-file mode "audio matching"
    (README, NOTICE, the generate skill, `reference/model-path.md`, `reference/songfile-setup.md`, and the two scripts'
    help and messages), told apart once from the `match` skill. No behaviour change, zero renders; no file, script,
    release tag or asset renamed (`songfile_*`, `songfile-data-1`, `songfile-stock-di-1` stay), the manifest untouched.
- **brd-delay, declared 2026-12-09** ([plan section](board-plan.md#brd-delay-a-delay-detector-from-the-song-declared-2026-12-09);
  ledger `phase_board_delay`; code `learn/board_delay.py`, `learn/echo_asym.py`, `learn/board_delay_screen.py`,
  `learn/board_delay_twins.py`, `learn/board_delay_fit.py`, `learn/board_delay_page.py`; `BRDL_TABLE` in
  `learn/board.py`). brd-delay is the product's preset with delay set from the song by a detector (a time-order echo
  measure, one-way quieter repeats in pitch bands, which survives tape drift where the cepstrum does not). It is read
  against brd-prod on the page brdl-1. The user said go (2026-12-09); an unreadable level takes the factory median.
  - Order: zero-render code (this declaration), then Phase 1's screen (a report), Phase 2's twins (wet and dry forms
    of one performance, 200 a batch, rendered on X, `DLT_TABLE`), the freeze, and one held-out read on the 28 unheard
    brde-1 songs (`DLS_TABLE`).
  - When the frozen detector fires on 8 or more held-out songs, they are brdl-1 (B5). Otherwise a fresh-song page
    follows only with merit and supply (`DLS-fresh`), or no board read (`DLS-stop`).
  - The code review passed with fixes (PR #695); the five binding fixes are in: the freeze covers every file the
    held-out read depends on, a data fault keeps the fault only, the E1e-to-twins transfer row, and one declared
    stock base per page.
  - **Parked before the held-out read (2026-12-09, the user's call; `phase_board_delay_stopped`, BRDL-stopped).**
    No board change: brd-prod keeps the built slots, and delay stays off as research sets it.
    - Phase 1's screen-a (`phase_board_delay_screen_a`) measured the source, not the delay.
    - Phase 2's first round (`phase_board_delay_twin_report`: 400 twins, 1,604 renders, 800 separations) read
      `DLT-freeze`.
    - Time was the part that fell short: within 10% on 125 of 400 twin stems at best.
    - The audit (CONFIRMED WITH CORRECTIONS) projects about 0.2 on-calls on the 28 held-out songs, so the 28 stay
      unread, and the held-out read refuses while the stop is sealed.
    - Reopen: a stem time reader at 60% or better within 10% on session-held-out factory-kind twins, or an ear
      check showing factory-level delays are heard.
- **brd-open, the stock-DI swap, declared 2026-12-09** ([plan section](board-plan.md#brd-open-the-stock-di-swap-declared-2026-12-09);
  ledger `phase_product_stock`; code `learn/product_stock.py`). The product's model path picks the amp through four
  stock DI sections from Cambridge-MT multitracks, which Any-Mac cannot ship (the user's D2 (c)). brd-open runs the
  product's routes on four CC BY 4.0 sections, against brd-prod, on the 26 sealed parity songs.
  - A data-only swap: the product's code does not change, and nothing writes the live files before S5's adoption.
  - Two candidate sets: open-m (cut from Guitar-TECHS P1/P2 direct inputs, nearest to each stock DI in use) and
    open-r (the shipped riffs). The one with fewer amp changes is chosen, never by score.
  - The SDS table reads it by the score: worse if the pooled or the changed-amp interval lies wholly above 0; "not
    readable by the score" inside ±0.05, never "equal". A parity entry: at best it reads level.
  - S0 to S3 are done. S2 chose open-r (8 amp changes on the 26, against open-m's 14). S3 (2026-12-12, 2,013
    renders, audited): SDS-level / SDL-ok, not readable by the score on 26 songs (+0.006 [−0.014, +0.026]); not
    shown worse. The 8 changed-amp songs: +0.019 [−0.055, +0.093], not readable either; clean leans worse (3/3, not
    decided); on them the preset plays a median 3.9 dB further below the factory start. Next: S5, the adoption,
    coded in 0.7.136 (`adopt-check`, `adopt`, `adopt-runs`; the restore line checks every file before any move) with
    the song-file manifest's last slots filled (the stock asset songfile-stock-di-1: open-r's riffs and s-table);
    the switch on this Mac runs after that PR's review and merge.
- **brd-ampfit, declared 2026-12-09** ([plan section](board-plan.md#brd-ampfit-the-amp-picked-on-the-songs-own-rebuilt-guitar-declared-2026-12-09);
  ledger `phase_board_ampfit`; code `learn/board_ampfit.py`, `learn/board_ampfit_run.py`,
  `learn/board_ampfit_gridpage.py`). brd-ampfit is the product's preset except the amp: each amp is searched through
  the song's own rebuilt carrier, and own-value keeps the best fit. It is read against the product at page time (the
  swap's entry once it adopts, else brd-prod); both opponents come from one grid.
  - U0 and U1 (zero renders) are done: the AFN, AFG, BRDN and BRDG tables with guards, the pickers (with the 50- and
    100-render checkpoints beside), B6's freeze, the grid runner and B4's changed-amp page brdg-1. At zero renders the
    forced start reproduces all 26 sealed picks and the 21 routed starts.
  - **Parked (2026-12-09, the user's B4 pick; `phase_board_ampfit_outcome`, AFG-open, audited CONFIRMED WITH
    CORRECTIONS).** No board change: brd-prod keeps every slot, and the product's amp pick stays the stock-DI pick.
    - The grid (11,273 renders) changed the amp on 4 built crunch songs only: by the score −0.035 [−0.151, +0.081]
      (90%, df 3). Over all 21 songs −0.007 [−0.022, +0.009]: not readable by the score.
    - Why parked: the rebuilt carrier ranks amps at chance (its best amp is the truth's best on 5 of 21 songs). Even
      the best amp by the truth is worth −0.068, and own-value realises about a tenth of it.
    - brdg-1 (4 songs, about 32 renders) was not drawn. The brd-open rows stay empty until the swap seals its amps.
    - Reopen only with a carrier that ranks amps better than chance. ampfit-n3 stays as declared, a record only.
- **brd-tame, declared 2026-12-13** ([plan section](board-plan.md#brd-tame-the-products-search-answer-trimmed-back-and-a-locked-search-on-the-released-songs-declared-2026-12-13);
  ledger `phase_board_tame`; code `learn/board_tame.py`, `learn/board_tame_run.py`, `learn/board_tame_page.py`).
  brd-tame is the product's search answer trimmed back within 0.05 in ln; brd-tame-lock a search with the level knob
  and the EQ bands locked. Both go on the 5 released songs and are read by ear in brdu-1 against brd-model.
  - Phase 0 (zero renders) is done: all 145 stored searches replay exactly and every cited check reproduces. Moves of
    several keys at once carry about none of the gain.
  - Phase 2 is done (1,852 renders): brd-tame within 0.05 of Product by the score on all 5 songs, ahead of brd-model
    by 0.165 to 0.315; brd-tame-lock worse than Product on every song where it ran (Hotel California fell back).
  - Next: brdu-1, one page of brd-tame against brd-model on the 5 released songs (survey3 retired unread,
    2026-12-13); more songs join as more cards on the same page.
  - More songs (song set `released-2`, 2026-12-13): 6 more released songs join brdu-1 as cards 6–11, brd-tame
    against brd-model on today's product runs; code takes `--set released-2`; sealed in `phase_board_tame_released_2`.
  - brdu-1 read level: 6/5/0 on 11 released songs (BRDU-not-known, audited 2026-12-15).
  - Phase 1, the built-song check (declared 2026-12-15, the user's yes; ledger `phase_board_tame_trim`; code
    `learn/board_tame_built.py`): brd-tame on brda-1's 19 clean and brdd-1's 13 crunch songs from their stored
    searches, against what the product ships today (the shipped form of the stored answer), through the true DI on
    half B, by the score (read TMK, per class; the stored answer is the reproduction control; a reference miss is
    dropped and counted). Keeps → the product's search route ships tamed (Phase 5); costs → the 0.025 rung, else the
    product stays as shipped; open → stop and report. About 4.0k renders.
  - Phase 1 read (2026-12-15, `phase_board_tame_trim_outcome`; audited CONFIRMED WITH CORRECTIONS, wording only;
    3,519 renders, no drops): TMK-keeps on both classes, so both ship at 0.05. No cost shown by the score on the built
    songs (nothing here is heard). Clean keeps: +0.020 [−0.006, +0.045] on 19 songs; by session and by the jackknife
    the same. Crunch keeps, narrowly: +0.001 [−0.086, +0.088] on 13 songs (by session on df 2; the jackknife not the
    same; about +0.024 of the mean is one level fallback to brd-model). The trim moves 7 of 13 crunch songs by more
    than 0.1 by the score, both ways, so the tamed crunch preset will sound different from today's on about half the
    songs. The released-song read is unchanged (brdu-1 6/5/0, not known).
  - Phase 5, the product (0.7.140): both rebuild routes run brd-tame's steps after the search: the trim-back at 0.05,
    the level condition, then the output-level step (always last). A preset that cannot reach brd-model's level gives
    brd-model's preset. No new route or flag; every fallback is brd-model's. See the plan section for the parity.
- **brd-one, declared 2026-12-16** ([plan section](board-plan.md#brd-one-one-route-for-every-song-the-class-picked-from-the-song-declared-2026-12-16);
  ledger `phase_board_one`; code `learn/board_one.py`, `learn/board_one_check.py`). One route for every song: the
  class is picked from the song and every song is levelled by the LUFS step. It is read as brdu-2, the user's ear on
  released songs against brd-model.
  - Phase 0 comes before any sitting:
    - the class pick on 43 stored windows, read per known class on the built songs (CLP, at least 14 of 19 clean and
      10 of 13 crunch);
    - the LUFS-only levelling on brda-1's 19 clean songs, through the true DI against the shipped preset (OCL; a cost
      goes to a decision agent, the user's delegation).
  - Beside, two search checks from the search review: a drive stage on 21 built crunch songs (DRV) and a cost cut on
    TMK's 32 built songs (SCUT). Each folds into brd-one's search only on its declared read; neither gates the sitting.
  - LVL is cut (the user: not needed).
  - The search checks' runner (`learn/board_one_srch.py`) is in its own code PR. Its renders run only after its review and merge, and never beside Phase 0's.
  - **Result (2026-12-16, by the score, audited): no new board entry.** Phase 0 read CLP-open (the class pick is no
    better than a coin, leaning against the known class) and OCL-cost (LUFS-only levelling costs clean, +0.095
    [+0.018, +0.171], resting largely on one backing session). A delegated decision agent, under the user's standing
    instruction, picked 'switch', so brd-one equals brd-tame (today's product): stop and report. The search checks read
    DRV-drops and SCUT-folds (crunch at a cost within TMK's tolerance, not stable with one song out); under 'switch'
    they set nothing, and the product keeps the full search. Next: brd-tame against brd-model on the user's new songs.
- **brd-dial, declared 2026-12-16** ([plan section](board-plan.md#brd-dial-one-network-sets-every-control-from-the-separated-guitar-declared-2026-12-16);
  ledger `phase_board_dial`; code `learn/board_dial.py`, `learn/dial_fans.py`, `learn/dial_net.py`,
  `learn/dial_read.py`). One network sets every control from the separated guitar; its output replaces brd-model's
  preset in the product's search, and the controls the search can't hear (effects, the drive class, pedal switches)
  stay as it set them. Read as brdi-1, by ear against the product on the user's released songs.
  - Phase 0 (zero renders, zero separations): the census and its leak table, then the bank read on the stem-pairs
    bank in 8 crossed cells (player group by label fold). DBK-reads needs a named drive head decided better than the
    class-given constant (the wider of the DI-file and label-clustered intervals); the class AUC alone never reads. A
    positive control (the guitar-alone render) must read class and a drive head.
  - On DBK-reads the pilot runs (the user's go, given 2026-12-16). Every later read (DHR, DRT, DCL, DFX, DKS, BRDI) is
    coded and tested now; a head ships only above Cen, the value written when it does not ship.
  - **Phase 0 read DBK-reads (2026-12-17, audited CONFIRMED WITH CORRECTIONS; ledger `phase_board_dial_bank`)**, by
    the score on plugin renders: one head, input gain, decided better than the class-given constant, −0.021
    [−0.039, −0.004] (clean only); it would not pass Holm at the freeze unless the pilot strengthens it, and it shows
    nothing about the class in the product, the pedal switches or the effects. It authorises the pilot only.
  - The pilot's amendment (ledger `phase_board_dial_pilot_amend`, zero renders): the fan builder (U3) and the pilot's
    read, batches and freeze (U4), with the audit's corrections: 5 seeds by a like-for-like projection (C1), the epoch
    cap 100 with capped fits as check rows (C2, DHR-capped on any non-shipping head over capped fits; re-fit at cap
    200, once), renders at or below −70 LUFS refused and the quiet rows reported beside (C3), label folds by capture
    (C4); and the PR review's fixes: Holm over every head read with (k + 1) / (n + 1) p on 20,000 resamples, the pilot
    gated on Phase 0's sealed outcome, a batch and the freeze gated on the pilot's sealed outcome and DRT's record.
    The draw is sealed before any render.
  - **The pilot read DHR-drive-grow (2026-12-17, audited CONFIRMED WITH CORRECTIONS; ledger `phase_board_dial_pilot`,
    outcome `phase_board_dial_pilot_outcome`)**, by the score on held-out plugin renders (3,000 fans, 6,476 renders,
    3,043 separations, 200 fits, none capped): a drive head is decided better than Cen, no effect switch ships, and the
    delay curve still rises, on thin ground (on-calls 0 → 2 → 29, threshold-free AUC 0.51 → 0.57). Holm keeps 18 heads
    (the class and 17 dry or drive heads, input gain among them); drive1's switch passes the gate but not Holm, so it
    does not ship. The class AUC is 0.80 (call accuracy 0.74, near DCL's bar). Nothing here is heard.
  - The freeze's amendment (ledger `phase_board_dial_freeze_amend`, zero renders): DRT coded (`learn/dial_drt.py`; the
    orchestrator's six technical decisions of 2026-12-17: all 40 BKS parts and seeded draws of 80 GOAT and 80 cap1
    parts held out by player group, DI file, label capture and backing, about 200 separations, 0 renders; it transfers
    when a pilot Holm-ship dry or drive head passes Holm on the real amps; a head decided worse than Cen there leaves
    the ship list; its report and its outcome are sealed apart, the audit between; a batch's spend waits on its
    outcome), the product's own stock-DI amp pick at the freeze (about 480 render calls; DFX and the brdi-1 on-rates on
    the picked amp), the freeze refused until the growth has ended, and the pilot audit's calls beside every read
    (each effect switch's AUC and on-calls, an 'effects flat' flag, the class counts as drawn and as rendered).
    Next: DRT, then the Phase 2 batches for the effect heads.
  - **DRT read DRT-transfers (2026-12-17, audited; ledger `phase_board_dial_realamp_outcome`).**
  - **The growth's end (ledger `phase_board_dial_growth_end`, zero renders; the user's route call, 2026-12-17).** On
    DHR-drive-grow the freeze reads the pilot: no Phase 2 batches. Both brdi-1 letters are dry, every effect is
    DFX-off-plugin and the 28 held-out effect songs stay unopened. brdi-1 runs on brdu-1's 11 released songs. The
    entry runner (`learn/board_dial_run.py`) puts the dial preset into the product's own stage after a control that
    must rebuild the sealed brd-tame presets byte for byte; DKS scores it on the built songs; the brdi-1 page is
    `learn/board_dial_page.py`. Next: the freeze (about 260 render calls), its seal with brd-multi's draw, DKS (about
    9.6k renders), then the released runs and brdi-1. Named next beyond it: a separate plan for the effect heads' net
    or loss.
  - **brdi-1 read BRDI-lean-keep (2027-01-01, audited; ledger `phase_board_read_brdi-1_outcome`): not known by ear.** On the
    11 released songs brd-dial was heard closer on 5 and the product on 6, share 0.455 [0.169, 0.740] at 90%. One card the
    other way would have read as a switch. The user keeps today's product (2027-01-01); brd-dial is not shipped. The
    listener rated the rebuilt guitar bad on 8 of 8 songs and heard other guitars left in the separation, which both
    entries share: the next Morgan entry works on that.
- **brd-lone, its first page declared 2027-01-01** ([plan section](board-plan.md#brd-lone-a-target-that-holds-only-the-songs-own-guitar-the-first-listening-page-declared-2027-01-01);
  ledger `phase_board_lone_hear`; code `learn/lone_hear.py`). Today's search, fed a separated guitar that one fixed chain cleans of
  the other guitars, and a dry guitar rebuilt from it. First a listening page of 6 songs (brdlo-0: 16 separations, zero renders), shown
  after the Tone King page is answered; it makes no preset, and it unblocks the entry or ends it.
- **brd-multi, declared 2026-12-17** ([plan section](board-plan.md#brd-multi-the-products-search-from-several-starts-declared-2026-12-17);
  ledger `phase_board_multi`; code `learn/board_multi.py`). The product's search from three starts (the dial preset,
  brd-model's preset, one seeded random start), the best kept by the product's own score, with the dial preset kept
  unless another start beats it by more than 0.05. Read by the score on the built songs (MSB), described for free
  inside brdi-1, and heard as brdj-1 only on MSB-gains or MSB-undecided. A level or not-known result keeps the single
  start (user decision 1). About 9.3k renders for the built random starts.
- **Tone King X groundwork (T11), declared 2026-12-19** ([plan section](board-plan.md#tone-king-x-groundwork-t11-declared-2026-12-19);
  ledger `phase_board_tk`; code `learn/board_tk.py`). The control table (111 keys), the outcome tables and the interfaces are
  fixed before anything runs, and revised after an independent review; zero renders. Amended 2026-12-23 (`phase_board_tk_amend`):
  the search check reads one mean over all its units, never a class at a time. Entries: **brd-tk-now** (today's Tone King output), **brd-tk-tame** (that
  preset, then brd-tame's search; the user's yes, 2026-12-24) and **brd-tk-dial** (no training before brdi-1 is read). The code
  is in (`learn/tk_render.py`, `learn/tk_route.py`, `learn/tk_fit.py`, `learn/board_tk_now.py`, `learn/board_tk_page.py`), and the
  census, draw, factory and recipe records are written and sealed. A second amendment of the same day (`phase_board_tk_amend_2`) shuts Phase B in code while the search check's
  song did not finish. A1's first run read TKR-fault (11 renders, 2026-12-24): X is silent
  after a channel change. Tone King now has a render server of its own and a new sealed recipe (`phase_board_tk_amend_3`). A1's
  rerun read TKR-ok (139 renders). A 20-render check found no control that arrives a render late. The search keeps 52 of 53
  controls (`phase_board_tk_amend_4`). The search check A2 read TKS-works (870 renders, by the score, three recordings on Rhythm; unheard).
  The fifth amendment (`phase_board_tk_amend_5`) sets Phase B: about 3.9k renders, the first song as its own check, 7 cards;
  the sixth (`phase_board_tk_amend_6`) says what a song that stops does. The code of all three units is in: the route's Phase B
  form, brd-tk-now's runner, and the songs' runner with the page. brd-tk-now's 11 presets are sealed
  (`phase_board_tk_now`, unheard). The cause of the silent renders is found: the server never told the plugin that it renders offline.
  The seventh amendment (`phase_board_tk_amend_7`) replaces the server and corrects the third. Next: the new recipe's seal, A1 once
  more on it (139 renders), the first song, then the rest. The deciding read is brdtk-1, by ear, after survey6. All 11
  songs are searched (`phase_board_tk_songs`), survey6 is answered, and brdtk-1's 7 cards are made and sealed
  (`phase_board_tk_released`, 56 renders); the install and the sitting are next. The fits on real recordings wait for the
  user's decision.
- **The rebuild route's output level (product 0.7.139; the brd-tame review's B1, the user's decision 2026-12-13).**
  The search never moves the output gain, so the rebuild route's presets kept brd-model's and played 4.7–45.6 dB
  quieter than brd-model's on the 5 released songs. The route now sets it by the adopted F84 rule brd-model already
  gets (S's loudness on the class's two stock DIs, 4 renders; since 0.7.140 the level step of
  `board_tame_run.trim_rung`, recorded by `learn/product_rebuild.output_record`), on the preset as
  written. Output gain only, clamped at ±24 dB; a shortfall is printed on the `Route:` line and recorded in
  route.json. No tone repair and no fallback (those stay in brd-tame). No board read changes: cards are levelled and
  the sheets are level-matched. The brd-model fallback is untouched. Since 0.7.140 the same step runs last in
  brd-tame's steps (above), which add the level condition and its fallback.
- **The rebuilt guitar's place, read by the phase (2026-12-30, the full-flow audit's finding R-1; product 0.7.147,
  released 2026-12-30 on the user's yes, #770).** The check that the rebuilt guitar sits in time with the separated one refused 7 of 84 built songs, all 7 wrongly, and
  the product then shipped brd-model's preset without its search. Its 1-ms level curve follows single swings of the wave,
  which drive followed by a low cut shifts. The new reading (`learn/carrier_placement.py`) compares the waves' phase: all 7
  pass, none is lost, and 5 ms shifts, other guitars, noise, the bare stem and the backing are refused. Runs sealed under the
  old reading ask for it by name. The 7 songs searched against brd-model's preset, by the score, unheard: −0.490 [−0.891,
  −0.089], 5 closer, 1 further, 1 tie, from 3 sessions; through the raw guitar not known. The tie keeps brd-model's preset: a
  searched preset that can't be matched in loudness was seen on 2 of 39 built songs (1 of the 32 of the trim check, 1 of the 7
  regained). Both halves, the check and `generate`'s plain words for a fallback, went out together
  ([board-plan.md](board-plan.md), "The carrier's place, read by the phase").
- **Wrong or stale inputs stop with a reason (product 0.7.149, the full-flow audit's small findings; no board entry and no change
  to a preset of a run that worked).** `generate` stops, where it used to give a preset, on almost no guitar in the 10 s it reads,
  a song file that changed since its work folder was made, a finished song run again without its part or start, and a silent
  test render; and, not known to have happened, on a preset value the plugin can't hold and an environment made from another lock.
  A part at the very start or end of a file now works. In `learn/`: score files refuse a score that is not a number above 0, new
  cards read the guitar's level a second time at the level they play at, and new training banks refuse a silent backing
  ([board-plan.md](board-plan.md#small-faults-from-the-full-flow-audit-2026-12-30-phase_flow_audit_fixes-zero-renders)).
- **brd-clear, the stop test (2026-12-30, audited: confirmed with corrections): not known (`CLE-unknown`). The board does not
  change.** The question: would a rebuilt guitar that holds every guitar left in the separated stem bring the search closer? It was
  tested at its ceiling, before any net is trained, with the true recordings of all the guitars. The audit's answer: "Not known:
  letting the search play through every real guitar in the song came out about 3% closer on 14 songs, anywhere from 12% closer to
  7% further, and level once the one song the product refused is counted, so there is no case for training that net now." By the
  score, by session, unheard: −0.032 [−0.127, +0.064] without the refused song, +0.007 [−0.103, +0.118] with the settings model's
  preset in its place. A gain above about 12% is ruled out, a smaller one is not. 8,439 renders of 9,000. Not mended: two faults
  of the trim-back in the product, its level repair and its refusal ([board-plan.md](board-plan.md), "brd-clear", "The result").
- **The trim-back's clean-up no longer changes a control that sounds (2026-12-31, product 0.7.150).** On
  a rare song, a room mic that the search had switched on could be written at the starting preset's setting instead of the
  one that was scored, so the preset did not sound as scored. By replay of stored runs, nothing heard: 7 of 189 stored trims had it
  (each a room mic 6 dB too loud), all in test runs with the song's true guitar or one corrected with it; it was not seen in a run
  with the product's own rebuilt guitar, nor in the 32 board presets. It no longer happens on any of them.
- Everything below is the record of how the work stood before the board.

## Where the product is

- **Input is a song.** The user gives a song (and a time where the guitar plays), never
  a DI of the performance.
- **The goal (user, 2026-10-14):** from a song and its research, generate the most
  accurate preset by setting every control the song needs. Choosing the closest
  factory preset is not the purpose; factory presets are starting points.
  *Every control (user, 2026-10-21):* every setting the plugin exposes (the pack
  manifests), not only input gain, the amp's knobs and the mics: the pedals, EQ, time
  effects, gate, room mics, pan, phase, output and the rest. The knob values of a
  switched-off feature all count as one setting.
- **`generate`** researches the song, sorts the part into clean, crunch or heavier
  (Tone King: clean or crunch only), starts from that class's dry factory preset, and
  sets the controls research documents (today mostly effects; amp, drive, EQ and cab
  kept unless research documents a different value for the part, since edits on top
  of the start were not shown to help; with the true DI, the ML session's search over the
  controls reaches −0.293 against S, step 0):
  - **Morgan clean:** Royally Ambient (PR12), Pedal Platform Clean (SW50R), Low-Watt
    Americana (AC20), about 12% closer than the template on held-out clean parts
    ([results](clean-baseline-results.md)).
  - **Morgan crunch:** Modern Metal (Pick Hard), Hair Metal, AC20 Mid-Gain Drive, about
    7% closer than the driven presets, weak evidence
    ([results](crunch-baseline-results.md)); since 0.7.129 (2026-11-19, the user's yes) each is set to the ladder's label
    centre, Cen (`start/crunch-<amp>`): better than S by the score and on 11 of 11 crunch cards by ear
    ([results](ladder-ear-results.md)); clean stays on its factory start.
  - **Morgan heavier (out of focus):** Wall Of Doom, Vintage Metal, Dirty Coil Rhythm
    ([results](driven-baseline-results.md)).
  - **Tone King:** Vintage Trem (clean, about 12% closer than the plugin's Default made
    dry) and Squishy Lead (crunch, thin evidence), both on the Rhythm channel
    ([results](toneking-baseline-results.md)).
  - Before the starting presets, on 25 mostly clean recordings: a researched preset was
    not shown to beat the template, and a researched four not shown to beat four random
    factory presets; the judge picking from four landed about 18% closer than the
    template ([results](song-only-shortlist-results.md)). Over the new starting
    presets, the class costs most and the research edits are undecided (product steps,
    [routing check](generate-routing-results.md)).
- **The listening page** (`scripts/audition.py`) is offered, not built by default: four
  presets through CC-BY riffs, with a one-file phone version. Whether a real ear
  picks better with it was tested once and came out inconclusive
  ([results](listening-check-results.md)).
  - Tone King X on the listening tools (0.7.144): `scripts/audition.py` and `scripts/render_listening_guitar.py` render it
    through `scripts/au_render_server_offline.swift`, a byte-for-byte copy of learn's offline server
    (`phase_board_tk_amend_7`). The shared server never tells the plugin that it renders offline; on learn's copy of it a
    Lead preset, or one with the effects section off, came out as exact silence. On learn's side 127 of the 128 factory
    presets were rendered (`Default.xml` was not), on the prototype of this server: all sound, bit-identical in a fresh and
    a reused process (nobody has listened to them). A render the plugin or its server fails is now reported as their
    fault, never as a silent preset. Morgan's renderer and all preset files are unchanged.
    The two tools themselves, 2026-12-25: 6 renders of 4 factory presets (Lead and Rhythm, effects section on and off) all
    sound from the first kept sample, and the two presets sent through both tools are bit-identical. Unheard.
- **`match`** without a DI describes the recording and keeps the starting preset: no
  song-only search has been shown to get closer
  ([re-check: void](no-di-rule-under-the-judge-results.md)). With the same take's DI it
  searches; its known defects are fixed or parked, and its search objective is untested
  by ear (product steps; history in [roadmap-history.md](roadmap-history.md#product-steps-16-as-they-stood-on-2026-10-14), step 5).
  - Morgan through the offline render server (0.7.145, the user's order of 2026-12-26; a repair, no board entry): a try with
    the effects section off used to leave every later render of the run silent. `match`, its benchmark, the paired reference
    and the EQ basis now share one renderer (`match/renderer_offline.py`) that opens a new plugin instance per render: the
    section off plays (12 of 12 factory presets), a setting repeats bit for bit, all 125 controls stay in the search space
    (a run screens only the live continuous ones; a switch moves only with `--enumerate`), and a plugin that never sounds
    stops the run instead of scoring it. The same command again gives the same result, and a changed scorer is never served
    old scores. An AC20 match can be auditioned. Records of the old renderer are refused or kept apart
    ([the measurements](measuring-against-the-plugin.md#match-on-the-offline-server-07145-measured-2026-12-26)). `generate` is
    unchanged. A valid state can be silent on the server's quiet test tone, which used to stop a run; `match`'s own copy of
    the server now renders the DI all the same and judges that. Checked on the plugin on 2026-12-27 (455 renders with the 53 for
    the cause): both such states play, 12 of 12 presets repeat between processes, Morgan's EQ basis is measured again (at most
    0.009 dB per dB from the old one), and a real `match` has no silent trial after its first section-off try, where 0.7.144
    has 30 of 30. That shows `match` no longer goes silent there (one SW50R run; a PR12 preset's screen; no AC20 `match` was
    run), not that it sounds closer.
  - Every live control tried (0.7.146, the user's order of 2026-12-26; no board entry: off the board, since a match needs a
    DI). With a DI, after the search as it was, each switch, each microphone option and each knob left out is tried on its
    own and kept only if the score falls on the whole excerpt and on both halves. The command prints what it tried, why it
    left the rest, its budget (534 to 765 renders on the factory presets, 300 before) and the minutes at the speed it
    measured; `--passes off` is the search of before. The pack now states what each switch covers, measured on Morgan X, and
    `apply_spec.py` writes cab stereo as the plugin sets it with the doubler. The declared
    read on Morgan X (2026-12-28, audited 2026-12-28, confirmed with corrections; six pairs, by the score, unheard,
    factory targets with a dry recording, not songs): **MXC-ships**
    by its rule, **not shown closer**: ln -0.155 [-0.395, +0.085], and -0.037 [-0.074, +0.0005] without the largest pair
    (worked out after the read); closer 5, tie 1, further 0; two of the five are under 0.02, too small for the score to tell.
    It spent about twice the renders, so more controls and more renders are not told apart; at equal renders, on the
    synthetic chain only, the declared comparison is undecided (+0.020 [-0.15, +0.19], 11 cases) and a later check on 25 other
    cases gave -0.137 [-0.253, -0.021]. A match takes about 4 minutes longer (6 to 9 against 3 to 4, 4 s DI). Released 2026-12-28 (#769)
    ([section 12s](tone-matching-plan.md#12s-every-live-control-tried-07146); ledger `phase_match_all_controls`).
    - Open, not a blocker: the passes can keep a cab pan for the search's stereo term, while the judge can't check it.
  - The false tremolo (0.7.148, the user's order of 2026-12-28; off the board, like the line above). The calculated step had
    switched on a tremolo the target lacks in 2 of the 6 pairs. It took the rhythm of the playing for one; it now compares the
    target with a render of the same DI. On stored plugin renders it writes a false one in 0 of 732 cases, 121 before. On the code
    review's new real playing it wrote 64 in 35,262 (8,189 before); the cause was found (tone, not loudness) and fixed, and the same cases now give 0. On 74
    real recordings nobody had read it writes 0 in 62,668 (11,979 before). That tests the fix lightly: the reading without it had one false recording there, and none in 74
    still allows up to 4% of recordings. The loss: it misses
    most real tremolos: many faint and moderate ones, many that pulse once to the beat, and the plugin's own at full depth where it is a short deep dip and not a smooth wave (3 of 3 in the check).
    Of the plugin's own it found 4 in 27 targets. The check on the plugin, part 1 (11 renders, audited): no false one on five targets; by the plan's rule the missed deep ones meant "stop and ask", and the
    product session then decided to ship the step with its "on" answer kept (its technical call). Part 2, one whole match of `pr12-1` (620 renders, audited): it ends without a tremolo, and
    further from the target by the score than 0.7.146's answer (ln +0.41, one run, unheard; why is not settled). So the step was held for the line below
    ([section 12t](tone-matching-plan.md#12t-the-tremolo-is-read-against-a-render-of-the-same-di-07148); ledger `phase_match_false_tremolo`).
    - Open: a tremolo that pulses once to the beat is often missed on a slow beat (0.75 s or more), and can be on a line of single notes at any beat.
    - **Open: the reading only knows a sine.** The plugin's own tremolo can be a short deep dip; that is shown on `ac20-1` only. The proper repair is to teach the reading the plugin's shape. It needs its own plan and the user's word.
    - Known limits: two faint false ones on made-up playing in the synthetic chain (fast even sixteenths; two notes in turn), and "off" can take away a tremolo the target has, faint or strong, when the template has another.
  - The score without the playing's pulse (the user's order of 2026-12-29; off the board too, a milestone with no board change). Two terms of the search's score compare the same faulty reading and pull the search toward the
    playing's pulse. The new profile `paired-v3` leaves them out; the match skill's paired command names it. The stored runs scored again (zero renders, recounted) could not say which score is
    better. **Read on whole matches, 2026-12-30: MSP-level** (audited, confirmed with corrections; 10,933 renders; by the score, unheard, known Morgan X presets, not songs). Step fix and score together are not shown closer or
    further than 0.7.146: mean ln -0.09, 90% [-0.30, +0.13]; 5 closer, 2 level, 5 further. An average cost of up to 0.13 is not ruled out. By the declared rule both ship: released 2026-12-30 (0.7.148, #772)
    ([section 12u](tone-matching-plan.md#12u-the-searchs-score-without-the-playings-pulse)).
    - **Open: a run with a DI that is not a reamp of it (a stem or a mix) still scores the playing's pulse,** and so does a paired run without the skill's `--loss-profile paired-v3` (the command's default is `unpaired-v3`).
      A known fault that a user can reach. No stored run with a known answer exists to read a repair on.
    - Open, by trigger, neither triggered by the read: **N**, a charge for a tremolo that the target lacks. Next if the new version ends with a false tremolo more often than 0.7.146, or on a pair where 0.7.146 has none.
      **K**, a term for a tremolo that the reading finds in the target. Next if on one of the two targets with a tremolo of their own (`ac20-2`, `pr12-4`) 0.7.146 ends with it at the right rate and the new version does not. Both rest on a reading that finds 4 of 27 real ones.
      K's trigger could not show anything: only `ac20-2`'s target has a tremolo of audible size, both versions miss it, and 0.7.146 had none at the right rate to lose. The new version's search can still switch on a faint one.
    - Note: the check's trough-to-peak figure (`dip_at`) is a size, not an exact depth. Don't quote it as exact or compare it across rates.
- **`edit`** changes a preset from a plain-English ask.
- **The X editions only (0.7.131, 2026-12-05; the user's call):** the product renders, reads, writes and installs for
  Morgan Amps Suite X and Tone King Imperial MKII X, the plugins the user keeps; the original Tone King's pack is a
  retired record, and match runs on Morgan only until Tone King X is measured. Phase 2 (140 renders, audited): Morgan X
  matches the original from 0.25 s on (−44 to −51 dB) and learn's renderer bit for bit, and its measured EQ basis
  ships; the listening page pre-rolls 1.5 s on both X packs; Tone King X's starting presets are unconfirmed on X
  ([plan and results](masx-only-plan.md)). Phase 3: the three presets load in X (legacy cab stereo kept on); X refuses some preset names, so the writers now keep to its rule. Next: Stop 2; the model path's
  row. The ML session's X recipe check is on main (2026-12-05): `check_recipe` accepts a renderer on learn's `x`
  edition against X's sealed recipe, and X is learn's default edition, so the model path's renders pass it.
- **`generate`'s model path (2026-11-13, behind a flag; Morgan only, on X since 0.7.131; its renders pass the X recipe
  check on learn's `x` edition):** on request, the adopted model sets the
  input gain, amp, mics, EQ, pedals, gate and output from the song file, with research's effects on top
  ([model-path.md](../reference/model-path.md); `scripts/model_preset.py` over `learn/product_path.py`). The ML
  session's blind real-song test decides whether it becomes the default. An optional delay reader (`--delay-reader`,
  2026-11-13) is that test's third arm only. Since 0.7.130 (2026-11-30) the model's input level falls back to a sealed
  record when its training inputs are no longer on the machine; it reproduces the shipped answers and picks exactly
  (9 of 9 stored runs each), so the path runs again after the 2026-11-23 cleanup.
- **Predicting a preset from the song** is active research, not yet the product's default
  (step 0). Since 2026-10-14 the aim is to generate settings, not rank presets. Two routes are
  active: arm A (a search through a DI rebuilt from the separated guitar) and a direct model
  (song to settings). Neither is yet shown better than the starting preset on fresh full mixes:
  arm A reads −0.028 [−0.064, +0.008] with htdemucs and −0.046 [−0.091, −0.000] with Mega-53
  ([results](arm-a-mega53-results.md)); the first, untuned direct model +0.033 [−0.053, +0.119]
  ([results](direct-existing-results.md)), and the direct model trained on realistic stems −0.034
  [−0.103, +0.034] (run under a user override of a GATE STOP;
  [results](direct-model-stems-results.md)). Better separation is the shared lever (step 0). The
  earlier menu-ranking route is in the [history](roadmap-history.md). Since 2026-10-22 only trusted
  data counts (the user); the trusted-data plan's checks and the user's ear now come first (step 0).
  *2026-10-27:* learning every control (T3's F5) was not shown to help, and a zero-render probe finds the
  separator loses most of the tone the mix hides; the next steps start with a mix-aware input (step 0,
  "Where it stands, 2026-10-29").
  *2026-10-30:* a step-by-step [pipeline review](ml-pipeline-review.md) (zero renders) finds that the model reads
  almost none of the sound, even on its own made-up songs. With so little read, it scores about as well as its
  training average, which leans worse than S on the real songs (undecided). Seven tests (P1–P7) are proposed to
  find the failing step (step 0). *2026-10-31:* a [fix plan](pipeline-fix-plan.md) runs them and fixes each finding,
  in place of F20's draft (step 0).
- **The judge** ([measuring-closeness.md](measuring-closeness.md)) is how closeness is
  measured. It needs the DI of the same take, and listening validated it only for clear
  differences between clean-to-crunch PR12 renders
  ([listening validation](listening-validation-results.md)). One listener heard the
  starting presets as closer than what they replaced, in-sample
  ([listening](starting-preset-listening-results.md)). On 5 guitar-exposed parts the ear broadly
  orders presets as the judge does ([record match](record-match-listening-results.md)); judge v3
  agrees a little less, so the default judge stays ([check](shrink-snr-judge-v3-results.md)).

## Scope (user decision, 2026-10-10)

**Heavy metal and high-gain tones are out of scope.** Metal players would use a
dedicated Neural DSP metal plugin, not Morgan Amps Suite or Tone King, and those plugins
aren't covered. The project focuses on clean, edge-of-breakup and crunch tones.
- Evaluation, gates and tuning use clean and crunch material; high-gain parts are
  report only, at most.
- Set 3 and set 4 are mostly heavy. Their clean and crunch parts stay useful; their
  high-gain parts don't drive decisions.
- **The driven baseline in `generate`** (Wall Of Doom, Vintage Metal, Dirty Coil Rhythm)
  was chosen on heavy set-3 material. Whether it suits crunch songs is open: the next
  candidate is a crunch starting preset chosen on crunch material, as the clean one was.
  *Done 2026-10-10 ([results](crunch-baseline-results.md)): adopted on weak evidence. The
  ML chooser over it is not shown.*

**Refined for training (user, 2026-10-26):** high-gain songs can definitely be used for
training, as long as too-heavy songs don't interfere with the model. The user doesn't play
heavy metal, so testing and perfecting stay clean/crunch-focused.
- Training sources are no longer dropped for being high gain. "Scope by ear" screens out only
  extreme cases.
- Readouts stay clean/crunch-weighted and per class, to watch for interference.
- The 2026-10-25 Cambridge scan's metal sessions outside the held-out sets become possible
  training candidates: 11 sessions from 6 bands (Arcadian Alone, Daimon B ×2, Dark Illusion ×2,
  Inhumanity Vortex, Peppermark ×3, Serapis ×2), plus DGX ×2 (hard rock/metal). V.M.GY is a
  set-3 held-out band, so it is not a candidate. The user said yes, and these 13 were downloaded
  on 2026-10-26. Their intake is PR #297: the held-out checks, T0's
  checks and the ear. *Heard 2026-10-26: 50 of 89 DIs admitted, all high gain; 5 sessions too heavy.*

## Next, in order

0. **Song-to-preset model** (the ML session; [plan](research/ml-plan-2026-10.md), approved by the
   user on 2026-10-14). Everything this section said before 2026-10-19, including the earlier
   menu-ranking work and its numbered steps, is kept unchanged in
   [roadmap-history.md](roadmap-history.md#step-0-the-song-to-preset-model-as-it-stood-on-2026-10-19).

   **The goal (the user's, 2026-10-14):** set every control so the preset sounds as close as
   possible to the song. With the true DI, a search over the controls reaches **−0.293 [−0.378,
   −0.207]** against the starting preset S ([ceiling](ks-ceiling-extend-results.md); a lower bound),
   so the plugin has the headroom. The question is how much of it a song alone can reach.
   *Coverage (2026-10-21):* both active routes set only `knob_ceiling.space` on Morgan: input
   gain, the amp's main knobs and switches (not its spring), and the mics with their cab
   placement. The rest, the amp choice included, stays at S, so neither covers the goal yet.
   The ML session's plan for how and when each route covers every control
   ([every-control plan](every-control-plan.md), PR #266) was **approved by the user on 2026-10-22
   for its first stages**; switched-off knobs are left out of losses, scores and fits. Stages 0
   (the full-space table, amp choice from stored cells, a screen of what the judge can hear, Tone
   King's search renderer) and 1 (a true-DI oracle for Morgan's unmeasured groups and Tone King's
   whole space, about 13k renders) are built. **Every control is learned (user, 2026-10-22):** no
   fixed rule stands in for a control the judge can't hear; the stage 0 screen only sets
   priorities. *Stage 0 done 2026-10-22 ([results](every-control-stage0-results.md), 94 renders):*
   amp choice pays against an amp chosen blind, band-weighted −0.048 (the plan's weighting) and
   part-weighted −0.044 [−0.062, −0.026] (22 of 24 parts, 13 of 14 bands; high priority); no
   screened control is invisible to the judge, and cab phase moves it most; Tone King's renderer
   repeats its stored scores. **Stage 1 runs on trusted parts only** (the user's decision) and can
   now run, not yet run: the trusted amp-track list now exists (T0's lists after the ear, 2026-10-25;
   7 panel parts). It needs that list, not the rebuild: it is a true-DI oracle on amp-track targets, with no backing
   or stem.

   **Where it stands (2026-10-31).** Not ready to ship; the detail is in the trusted-data items below.
   - **Pipeline fix plan (2026-10-31; [plan](pipeline-fix-plan.md), code `learn/pipeline_fix.py`, ledger
     `pipeline-fix`).** At the user's request every finding of the pipeline review below is to be fixed and verified,
     with none left open: each ends as Fixed, Ruled out, Limit, measured or User decision. It replaces F20's draft
     (PR #345) as the next step. Reviewed (12 required changes, all made).
     - **The order:** a fair yardstick (S's home advantage, Wickerman's duplicate input, render-order noise); the
       wrong training data fixed (DT doubles, runaway targets); where the tone is lost (P1, then P2's ladder of inputs:
       the clean target, the target in its backing, the mix, the stem, read by knob and by sound, on new settings and
       new songs); the located fix and one model with every fix (D_fix), chosen without V-real; then V-real, with P3's
       fallback to S as a measurement (the user's 2026-10-27 ruling stands) and P4 (real amp tracks as input). Scale
       (F20) only if the learning curves rise.
     - **Outcome (2026-10-31, audited; the plan's findings log F1–F28).** Each finding was fixed or tested on its
       own, relying only on parts already verified (the user's rule).
       - **The model can learn the tone.** Fed the clean guitar (a perfect separator), it sounds −0.241 [−0.318,
         −0.165] closer than S on 2 held-out songs, also when told a wrong amp. Knob error badly understates this, so
         every read is now by sound (F11, F19). By knob, a 5-fold new-song test reads every one of the 9 training bands
         better than the constant, by about 1 point of a knob's range (F28).
       - **Blocker 1, the mix:** any backing erases the skill. With only drums, bass and vocals it is even with S; the
         other guitars and the separator add no further loss (F15, F17). Eight backings per target, from other songs'
         stems (no new renders), recover 27% [13%, 42%] of it (F24).
       - **Blocker 2, real recordings:** fed V-real's real amp tracks (the guitar alone), the model is +0.153 [+0.039,
         +0.268] against S, and no transfer is detected: it is not shown better than its own training average (F20).
         Its penalty is mainly the core tone; the time effects are a small, undecided part (F26). The presets that suit these real parts sit at the training prior's edges about 3× as often as its own labels
         (F27).
       - **Fixed or verified alone:** the doubles (F16), early stopping (F18), the class input (F2), the by-sound read
         (F10).
       - **Ruled out as blockers:** the network (F5), the readout's pull (F12), the switch readout for a model that
         reads (F23, in distribution), and mastering for the guitar itself (F22).
       - **Not shown to help:** augmentation on the clean input (F21; song-fed untested), and more of the same data
         for the clean input's sound (F25: a 3.5× size increase bought about 0.04, undecided).
       - S's home advantage on V-real is small (F1). The near-chance rule from the F20 build's draft costs sound and is
         not recommended (F23).
       - **Community presets: approved by the user (2026-10-31)** as centres for the next build's draws, with a wide
         share kept and the effects dried, after a zero-render check that they sit nearer real tones (F27's rule).
         F31–F32 support it: the labels' centre suits real amps less than S does. Each download is asked for first;
         licences stay the user's to check. **Morgan Amps Suite X: approved, after 5B.2**, behind a bit-exact parity
         check of stored renders; held if it fails.
       - **Phase 5 (2026-10-31, after the user's "Continue"; F29–F31).**
         - Blocker 1: backings from 13 more songs (24 per target, zero renders) recover about half of the loss on
           the held-out songs, 0.50 [0.29, 0.73] over two seeds, against a quarter with 8; the model also overfits
           far less (F29). About half remains.
         - Blocker 2: the pool's recorded amp tracks could not be used: the stock bleed check fails nearly all of
           them, but it also fails reamped and software tracks (bleed-free, inferred from their chain) through its power
           sum, so it is unreliable on amp tracks (F30). Read instead on BKS's reamped tracks (real amps, 8
           performances, known playing), the model is +0.066 [+0.030, +0.102] against S, leaning better than its
           labels' constant (undecided by DI): part of the real-amp gap appears even with known playing (+0.07 here,
           +0.15 on V-real, unpaired). The labels' average ties S on plugin renders but falls +0.119 behind it here
           (F31).
         - Re-centred on S (F32, exploratory), the model's real-amp penalty is gone and its per-track readings lean
           better than S, by about 0.03 (undecided); the shared shift alone is not seen to help. A V-real read of this
           readout (5B.1c) was withdrawn before rendering: likely undecided on 7 bands; V-real is left for D_fix.
       - **5B.2 (2026-10-31 to 2026-11-01; F33–F36): labels that reach real-amp tones.**
         - The ceiling: a true-DI search on the same 40 reamped units finds a setting better than S on all 40, by
           0.35 on average (−0.349 [−0.437, −0.261] by DI, on the held half; 0.04 to 0.76 per unit), within input
           gain, the amp's controls and the mics, as the judge measures it. Those controls reach a large part of the
           real-amp gap.
         - A real-amp centre helps: S moved by the other performances' search labels wins −0.133 [−0.229, −0.037]
           (Rc, decided), 38% of the ceiling. Trained with those labels as real rows, the model reaches the
           same place (−0.120 against S, −0.186 against P2a), so F31's real-amp penalty is fixed by real labels; it
           is not shown to read further per track (against Rc +0.014 [−0.035, +0.062], undecided). Stage 2 (65 more
           units' labels) runs by the declared rule.
         - Arm P, the user's question (do the uniform random draws hurt?): not shown on real amps (against its size
           control −0.019, undecided; against P2a −0.012, becoming −0.004 once both are re-centred on S). Without
           them the model's heads are sharper near presets, but by sound it is not better than P2a, and it is worse
           on random settings. The training mix stays.
         - Stage 2 (F35): 65 more units' labels (3 refused by a lag check), 306 in all. The centre on both stages'
           labels beats S by −0.158 [−0.260, −0.057] by DI (52% of the ceiling; no longer decided by fold); the
           model retrained on them is still not shown to read further per track (+0.029 [−0.011, +0.068] against
           it, undecided), so arm R is not adopted over the centre. In setting space (a post-hoc look), a
           recording's own other labels sit nearer each unit's label than any centre does.
         - The recording oracle (F36): a setting averaged from the same recording's other windows beats the centre
           by −0.145 [−0.206, −0.083] (7 of 7 DIs, 36 of 36 units) and reaches 97% of the ceiling; a centre built
           from as many other recordings' labels does not (+0.006). So the per-track gap is not the labels'
           per-recording content but the model's reading of the track or the 10–11 recordings it learns from.
       - **5C (declared 2026-11-01, at the user's choice of more real recordings; reviewed and re-checked):** many
         recordings from GOAT (CC BY-NC, by request, granted): 264 clean/crunch capture renders of 139 real DIs, each
         a mostly distinct amp chain. The user hears every one first. The pilot searches their labels, retrains
         with them, and reads per-track reading against matched centres, first on held GOAT recordings, then on
         BKS's reamps, with a shuffled-label control. About 18,000 renders, 1.7 h of MPS.
         *Result (2026-11-01, F37):* trained on about 160 recordings per fold, the model learns a per-track reading in domain:
         on held GOAT recordings it beats the matched centre by −0.053 [−0.077, −0.029] and its shuffled-label
         control by −0.041 [−0.056, −0.026]. On BKS's real reamps it leans better (6–7 of 8 DIs) but is undecided.
         A lag check found no earlier read affected.
       - **5D, a real-amp test panel across 7 bands (2026-11-01/02, F38; a strong hint, underpowered):** the user
         heard 62 clips; 45 passed the ear, 44 were read, from 7 bands. The per-track reading is not shown on real
         amps (+0.035 against its matched centre; better on clean, worse on crunch). Descriptively, a centre from
         GOAT's many capture labels beats S across all 7 bands, −0.069 [−0.114, −0.025]; BKS's own centre is not
         shown to (−0.019, undecided).
       - **D_fix (2026-11-02, F39):** P2b-wide24's recipe plus every real-amp label as real rows in backings. With the
         real rows a quarter of each epoch, it reads the plugin test songs worse than P2b-wide24 (FS +0.062, NS
         +0.123 at the true amp), so by the declared map it is not built as is and V-real waits. On BKS's real amps
         it sits level with the real-amp centre (+0.036, undecided) and well ahead of S (−0.122); on P2d's stems it
         reads NS better than P2b-wide24 (−0.051) and than S, beside.
       - **D_fix with the real rows shown less often (2026-11-02, F40):** at a third of D_fix's share the plugin
         test songs still read worse than P2b-wide24 (FS +0.078, NS +0.088). At a tenth they are not shown worse (FS
         +0.042, NS +0.002, undecided, also at mismatched amps; FS leans worse at every amp), but BKS's real amps
         then read about where P2a, a model without real rows, does (+0.207 [+0.106, +0.307] against the real-amp
         centre, behind D_fix on every real row). By the declared map
         it is not built as is and V-real waits: in one shared model the real rows' gain and their cost to the
         plugin read move together.
       - **D_fix on held-out real songs (2026-11-02, F41):** the user pointed out the product always reads real
         amps, so the plugin read became a cost beside and D_fix was read on V-real. By the score it reads level with S (+0.036
         [−0.039, +0.110], undecided) and clearly better than the same recipe without real rows (−0.192 [−0.348,
         −0.037], 7 of 7 bands), which reads clearly worse than S (+0.228). With the real rows the model moves
         most of the way to the plugin's own start in point estimate, though up to +0.110 worse than S is not
         excluded; no lead is shown, and no per-track reading beyond a real-amp centre (D_fix − RcG +0.011).
       - **Fine-tuning from plugin pretraining (2026-11-02, F42):** at the user's suggestion (plugin renders are
         never the product's input, so use them as pretraining), FT tunes P2b-wide24 on D_fix's real rows alone,
         the epoch count chosen on held real rows. On real reamps it beats D_fix (BKS −0.055 [−0.084, −0.027], 7 of
         8 DIs; GOAT level) and leads S by −0.177; carried to V-real, by the score it reads level with S (+0.022 [−0.051,
         +0.095], undecided), with D_fix (−0.013, 5 of 7 bands, selection-contaminated) and with RcG. On every
         real set the models are not shown different from the real-amp centres; a scoring audit found no
         calculation error, S chosen partly on V-real (worth about 0.025), and per-recording headroom no model
         reads (a per-track factory pick using the true target and its DI beats S by −0.118 on 10 of V-real's
         parts, descriptive).
       - **Where FT's lead comes from, and the judge against the ear (2026-11-02/03, F43, F44):** about 80% of
         FT's lead over S on real reamps is its drive (BKS −0.143 of −0.177; tone −0.021, cab undecided). At the
         user's question whether the score weighs each kind of change as the ear does, a blind page of 26 pairs
         (one DI, S clean and S crunch, one group moved per pair) found it does not: the crunch amp's large treble step
         (2.79) and +10 dB of drive score high and are heard as the same or barely different, while large reverb
         (1.59–2.10) is heard clearly (14 inversions; treble well above the ear, drive above it; one listener, one
         single-note DI; descriptive). So how much of FT's lead is audible is not
         known, and no read has scored the effects (off in S and FT).
       - **On headphones (2026-11-03, F45):** the first page was heard on phone speakers; re-heard on headphones
         the mismatch holds and grows (21 distinct inversions against 14): every large reverb, delay and spring
         change re-heard (5 of 6) is heard clearly or very, crunch drive +10 dB clearly, while the treble steps and
         clean drive are heard as the same or barely; the treble steps are the pairs the judge (and two
         off-the-shelf measures) score highest.
       - **Calibration and a first revision (2026-11-03, F46):** on headphones, tone shelves of 6 dB were mostly
         barely heard (1 of 6 clearly), +12 dB very; neither revision tried (bands weighted by loudness; a part for
         what follows each note, which found no note end on this DI and is untested) removed any of the 8 clearest
         mismatches, so neither is built. The judge stays, with its limit stated: on single-control changes it
         ranks tone changes this listener barely hears above effects heard clearly, and the reads never scored
         effects (off in S and the models).
       - **The combined judge (2026-11-03, F47):** the product must reach the most accurate preset with no human
         in the loop (the user), so J5 was tried: the judge plus a carry-over part for what time effects add,
         fitted on the single-note pages and checked on a fresh blind page (a chord DI, AC20 clean and PR12
         crunch). On these chords the effects were barely heard; J5 ranked the page worse than J0 (−0.224 [−0.351,
         −0.063]; −0.135 [−0.259, +0.031] without the offline shelf anchors), so it is not adopted and J0 stays.
         J0's weighting of effects against tone does not hold across pages (it under-counts effects on the
         single-note DI and over-counts large clean effects against +6 dB high shelves here). Effects follow song
         research in the product for now; a robust effect part, read through stems, stays a research target.
         The user chose to stop there (2026-11-03).
       - **The effects route (2026-11-03, F48):** a blind reader of reverb and delay on the separated guitar stem.
         Its zero-render first test: on the chord DI the product's own measures read neither effect, even without
         a backing (the echo detector abstains on strummed chords; the reverb rule fires rarely, and more often
         without a reverb). The echo leaves a trace at the known lag; whether a reader finds it blind is untested.
         E1a (F49, zero renders, a reader learned on stored self-built mixes): on the separated stem it hears
         that reverb or delay is on, a little (AUC 0.61 for the stronger third, where the preset cannot give it
         away; the clean target 0.77–0.80, so the backing's masking costs most); no knob's error beats a prior
         that knows the preset draw (the mixes rank weakly), and even on the clean target it reads neither reverb
         decay nor delay time, though a peak picker with no training finds the echo's time there (44% within
         ±10%, against 7% for a guess; 14% on the stem). E1c (F50, zero renders): a learned lag head reads delay
         time neither on the stem nor on the mix (a few hits on the strongest delays), and the picker fails there
         too; on the clean target the head matches the picker's hits (its declared error is worse). For these
         readers on the stored features the echo's time is lost when the backing is added. Next: the cloud
         researcher's survey of proven blind effect estimators decides whether an existing tool is tested on
         rebuilt, re-separated stems (zero renders), or finer features are built; renders (E1b) only once a knob
         reads on the stem. The survey found no proven tool. Its cheapest idea, a long-window cepstrum (F51,
         zero renders): on the clean targets it reads delay time better than the picker (57% within ±10%, 84% on
         the strongest third) and tells delay on from off at 0.92 there. Next, E1e: the wide draws rebuilt and
         re-separated (zero renders), the cepstrum read on their stems. E1e (F52): on those stems it hits
         22% (the picker 14%) but its error stays worse than a guess's, so delay time does not read on the stem
         either; the loss is the backing's. The masking renders are proposed, not run: the user chooses between
         them and the main line. Effects follow song research in the product meanwhile.
       - **The user's decisions and correction (2026-11-04):** the main line, not the masking renders; neither the S
         fallback nor the near-chance rule; no scale for now. "Level with S" is the score's reading, not the sound's: the
         score parts from the ear (F44–F47), and real-song verdicts now carry a blind ear read beside J0. The ear so far
         (F53) has put presets above S on their own performance (record match: the search ceiling on 5 of 5 parts, older
         models on 4 of 5), but the current models only through a stand-in guitar, where the rankings sit near chance and
         which model leads changes by song; they are not shown level, or above, by ear.
       - **L0 declared (2026-11-04):** a blind ear read of S, FT, D_fix and W on V-real's 10 parts, each in its own
         performance beside the record (80 renders), then L1, the recordings, and L2, the fresh real-song test.
       - **L0's outcome (2026-11-04, F54, one listener, 10 parts):** W is heard below S (rank −1.79 [−2.57, −0.79]), and the
         score agrees. FT (−0.07 [−0.86, +0.71]) and D_fix (−0.43 [−1.00, +0.21]) are not known by ear, not level. S is
         "not close" on 3 of 4 clean parts. On two of them (picked after the answers, both the sw50r and one S setting) FT
         and D_fix are heard far closer while the score stays within 8% of S and mostly on S's side; crunch leans to S and
         no model is rated above it there. Class, amp and S's setting cannot be pulled apart on 10 parts. The ear-score
         agreement (+0.50 [+0.31, +0.67]) does not trigger the declared check, but W carries it: among S, FT and D_fix
         agreement is not shown (+0.04 [−0.29, +0.39]; wide, so weak agreement is not ruled out). Nothing here picks a model.
       - **L1a declared (2026-11-04):** the first 50 captures get a fixed level rule and an ear gate. Then a blind check, on 12 units crossed by
         amp and class, of whether J0's search labels sound closer than S and than another capture's label, before the rest of the labels. Then their
         centre against GOAT's at the same count. About 2,900 renders before the listener hears a label, about 8,800 to 9,300 if everything runs.
       - **Deep review of the ML flow (2026-11-05; [record](ml-deep-review-2026-11.md), zero renders, independently audited, adopts nothing itself):**
         J0 has no arithmetic error in its main path and no candidate beat it on both ear pages, but near real distances removing a 6 dB bell moves it only about
         −0.03 to −0.04, so "level with S" says little there. FT reads per track only weakly, most robustly on GOAT's cab (mic position and distance about equally); BKS's
         cab figure matches a no-audio table, because rigs recur across DIs. FT's fall in real-row loss was not evidence of reading: real rows label unsearched controls as S. The
         first search took 52 evaluations at a step stuck at 0.25. Models train on P2b and read stems (domain AUC 0.997), a lead says stems may lean toward
         another guitar, and L2 needs 18 bands for 80% power at a rank gap of 0.75, 38 at 0.5. The cloud researcher's [report](research/proven-methods-preset-recovery-2026-11.md) ranks 13 methods, each with a proposed cheapest test; none is run as designed, and the review already speaks against some.
       - **Model comparison (2026-11-05; [plan](model-comparison-plan.md), declared before any read, adopts nothing):** the review compared versions of one network, so the user asked for research on
         network types, features and judging, then a comparison. Masked FT against 16 smaller readers and inputs without renders, then training arms, then by the score on the development sets.
       - **Model comparison results (2026-11-06; [results](model-comparison-results.md), 6,700 renders, audited, adopts nothing):** on BKS and GOAT, by the score, no network type is shown better than
         masked FT: a plain ridge on mel statistics and one on W's frozen layer are undecided against it. No hand-built input is shown better than mel statistics by knob, and no judge term passes the screen, so J0 stays. A small CNN and binned
         outputs read worse in these runs, each with a handicap. Lowering the mic loss weight led on plain intervals in all three knob groups, at some cost to mics, and is undecided by the score. Pretrained encoders are untested and need the
         user's yes for a download.
       - **EfficientAT (2026-11-06; [plan](efficientat-plan.md), [results](efficientat-results.md), 6,700 renders, audited, adopts nothing):** the one model type the comparison left untested, on the user's yes. By the score, frozen EfficientAT beside mel adds 0.6% over mel at the same size on GOAT and is undecided on BKS, tuning it on plugin rows changed nothing, and it failed as a judge. Mel read with more PCs gains as much, with no network. By the score, a post hoc reader joining EfficientAT, mel and W's layer leans 1.7% closer than masked FT on GOAT, undecided by fold, within each player group and after correction. By ear (2026-11-07, 13 cards, one listener, audited): the search's labels ranked above the starting preset on 12, the post hoc reader above masked FT on 10, a lead that does not survive correction and was mostly rated equal, so a reader beating masked FT is not known by ear. L2 is the ML session's and the user's call. Reading more of a song (2026-11-07, audited, no training, no render): by the knob read, about +.03 in r on all three groups on GOAT, averaged over the single window compared, same direction on BKS, one declared row clear. By the score (918 renders, audited) it is undecided against one half, −0.0025 [−0.0085, +0.0035], on a test able to see about 0.9% where the knobs suggest about 0.4%, so a gain is neither shown nor ruled out. Not read by ear.
       - **The judges we have, on whole presets (S12, 2026-11-08; [plan](judge-screen-plan.md), [results](judge-screen-results.md), zero renders, CPU, audited):** on the user's pick after N12's brief, five existing judges (v2, v3, J5, `tonal`, EfficientAT's `J-f6`) read on the 36 development cards the ear ranked, nothing fitted. None orders them more like the ear than J0: v2 matches it on every heard pair, v3 leans worse, `J-f6` leans worse on the forced ranks, the rest are undecided, none above it. J0 agrees with 70 of the 80 differences the listener heard. No judge is named, so H4b's fresh page reads J0 alone, and J0 stays.
       - **The ML review and N1 to N3 (2026-11-05):** an independent review found real rows teach mostly S's constants on
         unsearched controls, so FT's training loss says little, FT's per-track reading is real but weak, and the search is coarse. Declared on trusted
         data: FT retrained on searched heads alone, a finer search tested on BKS, and a learning curve if time allows.
       - **The night's results (2026-11-05, F55, no ear yet):** FT retrained on searched heads alone (FTm) reads tone clearly better on GOAT's held chains (+0.137 [+0.065, +0.207]) and keeps
         FT's cab; by the score it is closer than FT there by item (−0.021 [−0.037, −0.005]; by fold −0.016 [−0.035, +0.003], reaching zero) and worse on BKS (+0.054 [+0.018, +0.090]), where songs repeat in training. Against its centre it is undecided on both sets. The learning
         curve is undecided, which says nothing against more rows. Search v2 was adopted by the declared rule, though much of its gain is smaller moves. All 296 capture units with a lag (197 captures) are labelled ahead of the ear, nothing read.
       - **FTm by ear (2026-11-05, F56, one listener, L0's 10 parts):** not known by ear: above S on 4 of 10 parts (0.40 [0.11, 0.69]), level with FT on closeness, and behind S by the score
         on 8 of 10 parts (−0.107 [−0.198, −0.021]; on t the pooled row reaches zero), the reverse of the development sets. It picks nothing. S and FT repeat L0's split on the same clips: the models lead on clean parts and off the ac20, S on crunch and on the ac20, still confounded.
         On this page the best rating on a part was close on 3 of 10 and very close on none, though ratings move between pages. The first capture batch passed both ear gates (49 of 50, then 2 of 4 firmly driven units), leaving 132 trusted labels, and the stage check goes on (held best − S −0.356 [−0.389, −0.323]).
         N5: through X-LANCE stems of mixes with no other guitars, neither FTm's reading nor its score shows a cost (stem − backed by the score, lower is closer, +0.013 [−0.008, +0.033] on BKS, +0.003 [−0.009, +0.015] on GOAT).
       - **The label check by ear (2026-11-05, F57, one listener, 11 parts of 12, amp and class crossed):** J0's search labels, through the true DI, against S and another capture's label. Closeness puts the labels above S (+1.45 [+0.91, +2.00] on a 0 to 3 scale; 9 parts above, 1 level, 1 below), never rated far, where S is far on 6 of 11. The declared rank share reaches one half (8 of 11, 0.73 [0.45, 0.91]), so by the map it is not known on the rank and the closeness row is the user's evidence on whether to go on. Above the placebo: closeness +0.73 [+0.18, +1.27], rank at the same edge. The ear and the score agree here, on a wide interval (Spearman +0.49 [+0.08, +0.76]; Fisher's z [−0.05, +0.81]). Crossed, neither of F56's splits shows for the labels (above S on 4 of 5 crunch parts, 3 of 4 on the ac20), which does not say what drove those splits: this is a search through the true DI on captures with S on a forced amp, not a model on a song. Two crunch units were heard as too distorted, neither firmly driven, so they leave the trusted set (130 labels) and a short scope check covers their neighbours before the centre read. Item 8, corrected by the listener when asked to re-hear it (post hoc, beside the declared reading): the rank share reads 9 of 11 [0.64, 1.00], crunch 5 of 5.
       - **N6 declared (2026-11-05, zero plugin renders):** every knob read of FTm so far is on the two sets its recipe was chosen on. So FTm, FT and W are read on the trusted capture units, a set no model trained on or was chosen on, through the fold model that also held out each DI, with drive on crunch the primary row and no bars. At this size an undecided row is the likely outcome even if FTm reads crunch as it reads GOAT. It is also the baseline for any model trained on captures, and it runs after the scope check.
       - **N7 (F58, 2026-11-05, zero renders):** can reading only the spots where the guitar dominates get past the backing? A linear probe on self-built mixes: a true map reads 35 of 116 settings against the plain mix's 30 (21 better, 8 worse), the separated guitar's maps 19, no better than random spots. At this margin and with this reader the audit caps it: clean guitar reads 38 on those spots and 42 to 43 on other spots with the same kind of band layout, against 71 on random spots and 87 under the backing, so the limit is how few bands those spots cover. No other margin was tried. No better map is declared; this is parked ([design and outcome](tone-info-probe.md#addition-the-mix-on-its-dominant-cells-declared-2026-11-05-before-it-is-computed)). It says nothing of sound or of a trained model.
       - **The scope page, N6, the centre read and N8 (2026-11-05, F59 to F61):** 9 of 22 cards went out as too distorted, leaving 121 trusted labels. On a set no recipe was chosen on, FTm follows the search labels: clean tone +0.354, clean cab +0.301, crunch cab +0.162, and the declared primary, drive on crunch, +0.159 [+0.035, +0.272], which rests on one knob (without ac20Power +0.071 [−0.023, +0.166]), with answers that explain 2.5% of the within-cell label variance and lose to the cell mean as they stand. It is the baseline for any model trained on captures. The capture centre is not shown better than GOAT's by the score, and beats S on the panel on clean units only, the other way on BKS's clean units; its distance from GOAT's centre is mostly cab, where search v2 moves little. It picks nothing. The panel has been read twice. The stem's lean toward another guitar is not shown on the amp head ([design](stem-lean-plan.md)), but a linear reader's drive and cab answers lean toward the other guitar, in the mix as much as on the stem, and post hoc toward the louder guitar, so no training on real stems is proposed. The review session's model comparison holds step 2 and step 3.
       - **N9, the first training on captures (F62, 2026-11-06, 32 runs):** FTm's recipe with and without the 121 trusted capture labels, read on held captures ([design](capture-training-plan.md)). Undecided: drive +0.018, tone −0.014, cab +0.024, each reaching zero, excluding a gain above about +0.08 and not excluding +0.05. This is capture rows replacing a third of the updates, not more rows on top. No knob gain shown, an undeclared lead only on the search's own mic labels, and the drive answers still sit on ac20Power and lose to the cell mean. The second batch is the test with more rows.
       - **N9b (F63, 2026-11-06, zero renders):** a mel ridge with and without capture rows on top: mixed, drive −0.056 [−0.093, −0.019], tone +0.038 [+0.001, +0.076], neither firm. About 40% of the drive cost is the capture rows' offset going into a pooled cell mean; centring it is a candidate to test, not a fix. The mixture mean is a lead on answer size only, on C-ctl. Averaging over more of a recording is the review session's idea, not tested here.
       - **The second capture batch's gates (2026-11-06):** the listener passed 49 of 147 (crunch 9 of 73, clean 40 of 74), the check for firmly driven units has no cards, and the stage check goes on, leaving 47 trusted units. It adds clean units and new players, not crunch.
       - **N10 (F64, 2026-11-06, zero renders):** the trained models on the second batch's 47 trusted units, in no model's real rows ([design](capture-training-plan.md)). Both capture-row pairs undecided, so no new training on captures from this read. Tone agrees weakly with search labels, for the networks on sw50r alone; the all-class drive read is set by two units. The review session's ear page decides what follows.
       - **N11 and N10b (F65, 2026-11-07, zero renders):** on 43 blind cards, J0's order follows the ear at about +0.5, large gaps agree most, a fixed order reaches about half of that, and between close models J0 and the ear agree about two pairs in three ([plan](score-ear-plan.md)). L1b's draw had let 15 of the second batch's 47 units through on DIs T0 did not verify; dropped, N10 stays undecided on the 32. N12 followed.
       - **N12 (F66, 2026-11-08, 250 renders, one listener):** a blind page built on 9 other bands' songs through captured amps, read on 8; 5 of 13 ranked cards (the 14th heard all the same) on songs in W's plugin rows. By ear every model sits above S (FTm 12, `M-pcs` 12, `EW-mix` 11 of 13, the label 13), clear after Holm on the 13 ranked cards, and FTm above `EW-mix` on 11, a description, not a declared test. By the score every model beats S on the 31 units, FTm by 11% [3, 19]. J0 follows the ear at +0.69, about as well as a fixed order, so what it adds, +0.02 [−0.23, +0.26], reaches zero, as declared likely. It parts from the ear mostly on small gaps, and 9 of its 15 disagreements fall on three clean cards (descriptive, post hoc): the brief for judge terms to the review session. FTm stays the main model ([plan](score-ear-plan.md)).
       - **Keep-or-drop page (2026-11-07, the user's yes; `learn/scope_page.py`, zero renders):** the drive measure cannot tell out from kept above about −3 dB, so it only picks who is asked: 124 labelled GOAT and BKS recordings at or over −2.91 dB that no page has asked about, heard blind, one tap each, only Keep stays in. The 5 labelled units already marked out leave with them. Nothing is excluded yet; the exclusion lists, what is left per amp and any retraining follow the answers, as a reviewed plan.
       - **The heavy clean-up, declared (2026-11-08, the user's yes; [plan](heavy-cleanup-plan.md)):** the keep-or-drop page covers only the real rows. W's plugin rows run more driven than the real recordings: on 293 rows with no time effect, spring or room, 59% sit at or past −2.91 dB against 45% of the real ones. The meter reads tails as drive, so a pilot renders 60 rows dry first (H1, 150 renders). Then rows past the line the answers set go out of W's rows, plus Ale Lak and Storm Of Particles (H2). The test sets are measured, and real recordings past the line go to a short blind page (H3). Retraining W and FTm on what is left (H4) is declared once the counts are known. Exclusions are opt-in lists; nothing is deleted.
       - **H1 (F67, 2026-11-08, 150 renders):** the dry path reproduces stored targets bit for bit and changes only what it should. The doubler (median +4.8 dB) and the room mic (+3.1 dB) move the measure most, and tremolo moves it by 1 dB or more on half its rows; reverb and delay move it little at the median (+0.1, +0.3 dB) but by 2 to 4 dB on one row each. m = 0.5 dB. H2 waits on the line from the keep-or-drop answers; the line's code was later [retired](retired-experiments.md) after H4.
       - **Keep-or-drop answered and the measure replaced (2026-11-08, Amendment 1, the user's word):** 19 of 316 real labelled recordings out, all crunch (GOAT pr12 crunch 9 of 35, sw50r 6 of 33, ac20 2 of 36, BKS 2 of 80). The declared line (+1.05 dB) doesn't fit: the drive meter reads rooms as drive (AUC 0.63). A tone-free spectral flatness of the amp's sound separates GOAT's answers at 0.85, but no line carries across sources. So a 50-card blind check page of W's stored examples (zero renders) sets the plugin line, with the doubler rows measured doubler off in H2.
       - **The check page and H4 declared (2026-11-08):** the plugin line is −4.33 dB, about half of W's rows, and undecided on its interval (the 36th to 75th percentile); 4 of 4 split pairs dropped the flatter card. The user chose to train both cuts and compare: three FT2 variants (full cut, gentle cut, real rows cleaned only) against FT2, by the score, then one blind page. The review session's judge screen found no existing judge better than J0, so the page reads J0 alone.
       - **The heavy clean-up, closed (F68, 2026-11-09):** three FT2 variants (full cut, gentle cut, real rows cleaned only) were trained (4 h 17 min) and read. By the score none is shown better than FT2: gentle reads 1.6% worse on GOAT by item, and real only is indistinguishable. By ear, on a blind page of 14 cards, none is shown above FT2 (7, 7 and 8 of 14), and all three beat S. The four models are near-identical to the listener, and no model was heard very close to the record on any card (the best was "close" on 4 of 14). FT2 stays, the clean-up ends by its stop rule, and work turns to the plugin-to-real gap and the score; that proposal goes to the user first.
       - **Every control on the real rows, declared (2026-11-09, the user's word: "We must learn and be able to predict every single control"; [plan](full-controls-plan.md)):** today's labels and FT2 set only input gain, the amp's knobs and switches, the mics and the cab placement. Coverage table C0 lists all 131 Morgan rows and Tone King, with routes and blockers.
         - **C1a (approved, about 10,000 renders):** the EQ, both pedals, the compressor and the gate, searched on top of the labels on N12's 31 units and BKS's 40, plus a 300-evaluation subset that sets C2's budget.
         - **C1a run (F69, 2026-11-09, 10,237 renders, audited):** by the score the held half beats the label by −0.205 on N12's captures (30 of 31, 9 of 9 bands); on BKS it reads −0.030, undecided (crunch −0.052 on 21 of 21). The gain needs the new controls (EQ and pedals about equally on N12); the gate is inert; choosing the amp beats a blind choice by −0.058. C2's budget is 200. BKS's number is the one to expect on training rows. By ear: a blind A/B page is pending (the user's yes).
         - **C1b run (F70, 2026-11-10, 8,391 renders, audited):** by the score −0.008 on BKS [−0.017, +0.001] and −0.004 on N12 against C1a, both undecided; on BKS most of it sits in the records whose mic changed; the rooms barely tested. All 3 effects it kept are false (N12's captures carry no delay or tremolo), so the keep rule is not fit for labels and C2 writes effects off by source. One BKS label failed through a near-silent output level.
         - **C2 run (F71, 2026-11-10 and 11, 131,545 renders, audited):** all 520 of FT2's real training rows labelled, none refused or fallen back. By the score, on the held half against the stored label: GOAT −0.208 (121 of 126 items), BKS stage 1 −0.108, stage 2 −0.129, C1a's 40 −0.056 (already searched to 100, 6 of them to 300). The compressor was turned on in 175, a sound-alike by the score. 72 labels ended more than 10 dB quieter, and 90 can't reach −12 dBFS through the output control's +24 dB (49 of the stored labels FTm trained on couldn't either), so the loudness step needs a second lever before any preset ships; the cab mics close only 11 of the 90. C3 trains on these labels.
         - **C3 declared and built (2026-11-10):** FTm's recipe retrained on C2's full labels with per-record masks, read by the score with one tag per family at S; each family kept unless shown worse. The effects family is held at S (no reader hears effects through a backing). It trains when C2 ends (about 1.2 to 2.3 h of MPS), then reads (about 8,400 renders).
         - **C1b (declared 2026-11-09, the user's "Yes", about 8,500 renders; 9,070 to 9,608 as built after its review):** on C1a's labels, the left cab, the room mics and the cab phase; the mics re-checked jointly with the amp EQ, from GOAT's short mic lists; then each time effect on its own in its own process, tremolo level and tape drive included, kept only past a 0.02 margin on fresh renders.
         - **C2 (declared 2026-11-10, reviewed; `learn/full_controls_c2.py`):** C1a's search at budget 200 and C1b's stages A and B on every FT2 real training row (GOAT's 214, BKS's 266, then C1a's 40 continued by an exact replay), no effect stage (the effect switches off by source), the near-silent guard of F70. At most about 135k renders, GOAT first (about 9 to 11 h). C2b, amp choice on GOAT, is declared as a follow-up.
         - **C3 run (F72, 2026-11-11, 71 min of MPS, 8,442 renders, audited):** by the score the adopted model (EQ, pedals and gate learned, the rest of the cab at S) reads level with FTm: BKS +0.001, GOAT +0.005, N12 −0.032, all undecided; 10% closer than S. The EQ gains −0.039 on GOAT and C3's core loses +0.034 there. By the declared rule it replaces FTm (C4 can reverse). C3i, FTm's mask on C2's labels, is declared to tell whether the labels or the wider objective cost the core (about 71 min and 1,400 renders).
         - **C2b run (F73, 2026-11-11, 22,684 renders, audited):** GOAT's 214 units searched on their two other amps with the stored recipe; choosing the amp by the search half reads −0.054 [−0.063, −0.044] against blind (119 of 130 items), the forced amp −0.001. On BKS the stored and C2's labels pick the same amp on only 51 of 102 units (near chance; pr12 rises from 18 to 48 with every control searched), and under C2's labels the amp choice is worth about 3%, not 6%; so C3b's amp-label recipe is the user's choice before it trains (four options; relabelling GOAT on C2's recipe would cost about 112k renders and gain about 0.009 on BKS, undecided).
         - **C3b declared (2026-11-11, the user's "Cheap test first"):** C3's recipe with the amp head trained on real rows, on stored-recipe amp labels for both sets (GOAT's C2b argmin, BKS's stored argmin), about 40 min of MPS beside C2r (C3's E, no inner runs); stage 1 at zero renders asks whether training adds over W's pick (C3b − W on the labels' held halves; W already reads −0.013 against blind on GOAT, the ceiling −0.054); only if it does, stage 2 (about 2,400 renders) reads the full answer against the adopted C3.
         - **A1 declared (2026-11-11, the user's "Definitely A"; about 6,120 renders):** the amp chosen by rendering each amp's answer through two stock library DIs and picking the one whose spectral shape is closest to the song's guitar in its backing (D_fix v0, no separator; corrected 2026-11-13); read against always-sw50r on the model's own per-amp renders; if it doesn't learn, three presets (one per amp) become the default route.
         - **A1 run (F80, 2026-11-12, 6,120 renders, audited):** by the score the stock-DI pick beats always-sw50r on GOAT (−0.017, decided), leans worse on BKS (+0.052), level pooled (+0.017); on the clean amp track −0.039 pooled. By its rule it "learns", weakly.
         - **A2 declared (2026-11-12, about 7,440 renders):** A1's pick, frozen, on R-all's answers, deciding on cap1 and the panel (fresh to A1), GOAT and BKS beside; learns → the product step with an ear page; otherwise three presets by default.
         - **A2 run (F81, 2026-11-12, 12,096 renders, audited):** by the score A1's pick on R-all beats always-sw50r on cap1 (−0.049, decided, 19 creators) and GOAT (−0.017), level on the panel and BKS, worse nowhere: "learns". Against R-all's own amp head −0.022 pooled. On the clean amp track −0.081 on cap1, so the backing costs about half (the input is the guitar in its backing, no separator; corrected 2026-11-13). The product reads an X-LANCE stem, which removes much of the backing, so the pick on the product's input is untested, possibly between −0.049 and −0.081 on cap1.
         - **A3 declared (2026-11-12, about 108 renders):** the ear check of A2's product step: on 18 items where the pick and R-all's head differ (5 panel DIs, 13 cap1 creators), R-all's preset on each of the three amps ranked blind against the record (ties allowed); the pick over the head decides; below goes to the user.
         - **A3 page out (2026-11-12, 108 renders):** the canary passed; build 2ed5fb7b1046, 20 items, with the user beside C4's.
         - **C4 and A3 answered (F82, F83, 2026-11-12, audited):** C4: the adopted model stays by ear (over FTm 0.61, over S 0.71, both undecided; level with FTm on new creators); FTm above S (0.71, p 0.019); 4 items skipped as single-note DIs. A3: the stock-DI amp pick heard over R-all's own pick (0.67, p 0.041), so it is the generate path's amp choice; against always-sw50r undecided. Next before shipping: the loudness step.
         - **LS declared (2026-11-12, the user's yes; 314 renders):** the loudness step. The generate path sets the output so the preset plays at S's loudness on the class's 2 stock DIs (the amp pick's renders), clamped to ±24 dB; checked on 29 units' own DIs (gap to S unmatched against matched, clamps, linearity), then a short un-levelled page. Dark Ride 29 stays a crunch stock DI (the user's call).
         - **LS run (F84, 2026-11-12, 314 renders, audited):** matched on the stock DIs, the presets sit a median 0.65 dB from S's loudness on the song's own DI (unmatched 8.2 dB); 27 of 29 within 2 dB; no clamp; the output is a pure gain on a 0.1 dB grid. Into the generate path by its rule. At equal loudness they peak about 2 dB above S (18 of 29 over 0 dBFS). A 12-item un-levelled page next.
         - **LS by ear (F84, 2026-11-13):** 12 pairs, matched heard the same 6, quieter 5, louder 1 (p 0.22, no bias): the step stands.
         - **The effects route and T0 declared (2026-11-12, the user's "everything must be adjusted"; zero renders):** after an independent review: R4 (research effects on the dry answer) as the floor, then T0 on E1e's 770 stored wide draws: can fixed effect-aware features match a recording to other performances' known settings (render-and-compare's core assumption), on the clean target and on the stem? Per parameter: both pass → R1 with renders; target only → a stem that keeps effects goes to the user; neither → stays on research. Reverb, delay and tremolo.
         - **T0 run (F85, 2026-11-12, zero renders, audited):** on the clean guitar the matching reads every effect's on/off (AUC 0.67-0.82) and most knobs (reverb mix, delay mix and time, tremolo depth and rate); on the stem only reverb and delay on/off, weakly (0.57, 0.58), no knob. The stem is the bottleneck again.
         - **T1 declared (2026-11-13, about 3,484 renders and 1,742 X-LANCE separations):** the cloud researcher's masking-channel test: each candidate delay time rendered through a stock DI, added to the song's own residual and re-separated, then compared stem to stem; on F52's 134 strong-third delay-ons; it passes if it beats F52's cepstrum and the prior.
         - **T1 and arm P run (F86, 2026-11-13, 4,524 renders, 2,262 separations, audited):** the masking-channel pick reads delay time at chance (11 of 134 within 10%; F52's cepstrum 38), arm P (each song's own DI) no better (3 of 40). Found after: the stems keep their delay on about a quarter (36 of 134; more with the guitar exposed, and in mastered mixes), and the correlation pick discards even that; candidates keep theirs through the channel. Next, T1x: the mixes with the guitar exposed (zero renders).
         - **T1x run (F87, 2026-11-13, zero renders, 268 separations, audited):** with the guitar exposed (−3 and 0 dB against the backing) the stems keep an audible delay about twice as often (27% → about 50% within 10%); T1's correlation pick stays near chance, a direct cepstral peak reads it, and (post hoc) beats the prior on log2 error, all or nothing and with no confidence gate yet. Delay time is read from the stem directly; render-and-compare adds nothing for it. On/off at exposure and real songs not yet shown.
         - **T0x run (F88, 2026-11-13, zero renders, 770 separations, audited):** T0's read at the product's exposure (the guitar 3 dB under): the stem recovers about half of delay's gap and passes delay on/off (AUC 0.69; dense 0.58, clean 0.82; at a 0.7 vote 9% of offs vs 32% of audible delays) and delay time; reverb mix and tremolo on/off weakly; reverb on/off only the rule's letter; delay mix and tremolo knobs need a better stem; reverb decay and delay feedback not read even clean. Delay is the first candidate effect reader; on/off thresholds and real songs next.
         - **D1 run (F89, 2026-11-13, zero renders, audited):** the delay reader's rule set on known truth: at 10% false-on it catches 24% of audible delays (34% at 20%), and their time within 10% about half the time (optimistic: its gate was noticed on these draws). Rare and not yet precise (61% of switched-on delays real at the draws' share, 32% at a quarter); a candidate for the real-song test by ear.
         - **A2s run (F90, 2026-11-13, zero renders, 386 separations, audited):** A2's amp pick on the songs' X-LANCE stems (the product's input) still learns: cap1 −0.054, GOAT −0.029, worse nowhere; at least as good as on the guitar in its backing. The model path is in the generate skill behind a flag (product #473); the real-song test is next.
         - **R1 declared (2026-11-13, at most 42 renders plus the model path's 84):** the real-song test by ear on the user's seven songs: generate's research preset, the model path, and the model path with the delay reader, ranked blind against each song's separated guitar (ties allowed), every arm through the class's two stock DIs at one level; descriptive, the default the user's call.
         - **Separation plan declared (2026-11-14, zero renders to start):** on the user's opening of separator work, since real songs are held back by the leaky stem. S0 builds a known-truth stereo measuring stick, S1 tries existing tools, and S2/S3 (targeted extraction, our own lead-versus-rest separator) follow on the evidence ([separation-plan.md](separation-plan.md)).
         - **S1 run, two rounds (2026-11-14 and 15, zero renders, audited by separate code):** by SI-SDR against today's mono stem on S0's 200 known-truth stereo items, the model's read beside. A centred part: X-LANCE on the stereo pair, then the MDX23C centre model (`xlst_mdxc`), +10.85 dB [+8.71, +12.31], read +0.067, the largest read gain on centred items; with separate rhythm takes on both sides +5.33 dB. A part on one side: its own channel, +7.16 dB [+6.05, +8.21]. The centre mask the picker offered (stem_C) hurts the model's read (−0.062 [−0.106, −0.024] centred) and loses −9.10 dB off-centre. Mega-53, the keys mask and a second pass don't help; the lead/rhythm models' best is +1.87 dB off-centre, under the own channel. The S2/S3 trigger doesn't fire by the score (best lo90 +8.71); S3 runs on the user's go ([separation-plan.md](separation-plan.md#s1-results)).
         - **S3 started (2026-11-15, MPS, up to 3 nights):** X-LANCE fine-tuned on mixes steered so the named part sits in the centre, three training bands, Adam Buckley validating, five bands held out. Beside it, A3 steers the existing tools the same way (zero training). The user's ear compares the winners on the seven R1 songs.
         - **A3 run (2026-11-15, zero renders, audited by separate code):** steering the pair to the named part, then X-LANCE on the stereo pair and the MDX23C centre model (`steer_xlmdxc`): a part on one side gains +12.73 dB [+10.51, +14.51] over today's mono stem; beside the rule, +5.05 dB [+2.58, +7.52] over its own channel, the best before (band-clustered), with the model's read not worse (+0.036, undecided). On a centred part it's `xlst_mdxc`, so one route serves both, given the side; the side was an oracle here, so without a person it needs a side detector. Steering before MDX23C alone hurts the read off-centre. Doubles lose (one copy kept; descriptive). The user's seven R1 songs have no guitar near either side, so steering doesn't change them. Amendment 3c: S3's side parts are read against `steer_xlmdxc` ([results](separation-plan.md#a3-results-steering-with-the-existing-tools)).
         - **Amendment 3d (2026-11-15, during S3's run, validation only):** S3's held-out read uses the checkpoint with the best model's read among those level by SI-SDR (less than 0.1 dB under the best), not the SI-SDR best alone. At step 6,000 the read dropped 0.017 at a level SI-SDR (−0.05 dB). Easier for S3 on the read; chosen on validation only. Descriptive, post hoc, item bootstrap on the one validation band: S3 still reads worse than `steer_xlmdxc` on centred and side parts. The step-6,000 narrowing (side −0.031 → −0.015) didn't hold: −0.032 at 7,000 and −0.018 at 8,000 ([plan](separation-plan.md#amendment-3d-2026-11-15-during-s3s-run-before-any-s3-read-ledger-phase_s3d)).
         - **S4 (declared 2026-11-15, during S3's run, ledger `phase_s4`):** the next candidate, on the MPS after S3 stops. It keeps `steer_xlmdxc` whole and fine-tunes only its tail, the MDX23C centre model, on frozen X-LANCE's output of S3's training draws. Step 0 is the comparator itself, so the curve measures the gain over it. The best checkpoint is chosen by the model's read on the non-double validation mixes. An unchanged model can't pass: if the pick is still step 0, or its validation read gain over step 0 isn't decided, S4 gets no held-out read. The held-out read uses S3's rule, plus for S4 a picker choice needs a decided read gain over the comparator. Between S3 and S4 per hint: a default beats a picker choice, and at one level the lower held-out read wins (the ear can overrule for centred parts) ([plan](separation-plan.md#s4-the-centre-model-fine-tuned-declared-2026-11-15-during-s3s-run-before-any-s3-or-s4-held-out-read-ledger-phase_s4)).
         - **Amendment 4 (2026-11-15, before any held-out read, ledger `phase_s3e`):** `s3ens`, S3's stem averaged with the comparator's (weight one half, not tuned), a zero-training candidate read with the others; it counts only with a decided read gain over the comparator. On the validation band (descriptive, post hoc) it's ahead of `steer_xlmdxc` on side parts by +2.51 dB and a read +0.014, both decided, and level on centred ones ([plan](separation-plan.md#amendment-4-s3ens-s3s-stem-averaged-with-the-comparators-2026-11-15-during-s3s-run-before-any-held-out-read-ledger-phase_s3e)).
         - **S3 and `s3ens` read (2026-11-16, zero renders, audited by separate code):** S3 trained 13,000 steps (about 26 h of MPS) and stopped on patience; Amendment 3d picked step 12,000. On the five held-out bands: on a centred part S3 is decided worse than `xlst_mdxc` by the model's read (−0.048 [−0.073, −0.022], all five bands down), close to the validation band's gap, so it isn't used there; on a side part it's level with `steer_xlmdxc` (+0.17 dB, read −0.005, both undecided), so by the rule it goes on the picker beside it. `s3ens` isn't used: off-centre it's the best point estimate (+1.27 dB, read +0.016, the read gain validation showed) but undecided over five bands; undecided, not failed. The product isn't changed (its default is still the mono stem). The trained choice waits for S4, now training ([results](separation-plan.md#s3-and-s3ens-results-read-2026-11-16)).
         - **S4 read and the trained choice (2026-11-16, zero renders, audited by separate code):** S4 fine-tuned `steer_xlmdxc`'s MDX23C tail for 7,000 steps (about 8 h of MPS) and stopped on patience; its gate passed barely (validation read gain +0.0065, lo90 +0.0006). Held out it isn't used: on a centred part it's cleaner by SI-SDR (+1.10 dB, undecided) but its read is a little worse in all five bands (−0.005 [−0.010, +0.001]); off-centre it's undecided (+1.55 dB, read +0.011, four of five bands up). So neither retrain improved the model's read on a centred part. The trained choice: a centre hint keeps `xlst_mdxc`; a side hint keeps `steer_xlmdxc`, with S3 on the picker. By the plan, no further trained candidate is read on these five bands without a new declaration that weighs a fresh held-out set; next, the user's ear on R1's songs decides the product's default. The product isn't changed ([results](separation-plan.md#s4-results-and-the-trained-choice-read-2026-11-16)).
         - **The preset ladder declared (2026-11-17, Step 2 of the plan after the 2026-11-16 review; [plan](preset-ladder-plan.md), ledger `preset-ladder`; revised after three review rounds the same day):** where the preset is lost on product-like input. C3r's 480 held-out real parts are read by their fold's R-all pair from a ladder of inputs: the clean track; the exposed backed mix (built with the target 3 dB under the other guitars and the backing together, then the other guitars removed, so the target sits about level with its backing); that mix at the product's level; X-LANCE on the mix without and with other guitars; a perfect separator; `xlst_mdxc`. Each answer is rendered through the unit's own DI and judged against S, the label and three constants: the training labels' centre, the model's own mean answer, and each input's own mean answer over the other parts (the per-unit reading test). Stage 0 (zero renders) and stage 1 (does R-all read per unit, or is it a constant? 4,320 answers, about 8,640 renders) run first, before Step 1, which takes the all-labels centre as an arm; stages 2 (the separator, the level step and the other guitars, about 800 separations) and 3 (`xlst_mdxc`, exposure, pooling) are sized by coded outcome rules. By the score only; the lender rows hold for the six lender sessions; nothing ships from it without an ear read.
         - **The preset ladder's stages 0 and 1 run (2026-11-17, 8,700 renders, zero separations, both audited; [results](preset-ladder-results.md)):** by the score, on the exposed backed mix (the guitar about level with its backing, other guitars removed, no separator) R-all's answers beat the mean of its own answers to other units by −0.075 [−0.123, −0.026]: it reads something of each recording (Q1's outcome 1). But that mean answer sits worse than the label centre (+0.049), so against the centre the model is −0.025 [−0.075, +0.025], undecided (decided on GOAT and cap1): level with a good fixed preset on this input, not shown better. The constant for Steps 1 and 3 stays Cen (`centres.json`). Stage 2 (the separator, the level step, the other guitars, and swap rows that size the per-unit reading free of the averaging question but not of set-level differences) is declared next, after its review.
         - **The preset ladder's re-centred answer declared (2026-11-17, on the user's go, after two review rounds; rendered only after stage 2's renders; [plan](preset-ladder-plan.md) section 15, ledger `phase_lrc`):** stage 1 found the model reads something of each recording but centres its answers worse than the label centre. This keeps the model's per-recording deviation and moves its centre onto the label centre: each control is the model's answer, less its own mean answer to other recordings on the same input, plus the centre; in the product that would be a fixed correction table, no labels needed. Read on the exposed backed mix and on X-LANCE's stem, with the knobs alone beside and two deviation controls (another recording's deviation on the centre), 9,600 renders, zero separations or training. Only the stem rows act, through one joint table: a win over the centre is proposed as the model path's readout in its own declaration; a win over the raw answer alone re-centres the flagged path; otherwise nothing changes. By the score only.
         - **The preset ladder's stage 2 run (2026-11-17, 800 separations, 12,480 renders, audited; [results](preset-ladder-results.md)):** by the score, on the product's own input (X-LANCE's stem of a full mix) the model's preset is not better than the label-centre preset Cen: by the declared rule it reads worse, +0.061 [+0.005, +0.117], fragile (undecided with BKS, GOAT or most single panel recordings left out), but a heard-size gain over Cen is ruled out in every cut. So Cen goes to Step 3 as the candidate start and the model path is not the default. The product's level step costs nothing; the separator costs +0.053 (fragile; mostly crunch, part of it the model meeting an isolated guitar it never trained on); the other guitars undecided on the declared pool (+0.032 [−0.012, +0.077]), very likely underpowered: about +0.07 to +0.09 outside the panel, mostly on clean songs. Removing the other guitars perfectly would recover −0.085 of the stem's loss, which opens separator work by the rule, but even a perfect input only brings today's model about level with Cen. The model reads each recording (its answer beats another recording's by −0.129 on the backed mix) around a misplaced centre. Stage 3 is held: the re-centred read decides, under a stop rule set before it (re-centred stem beats Cen: a candidate; only the re-centred mix does: separator work, judged by the preset score; neither: the ladder stops, Cen to Step 3, separator work and stage 3 put to the user with both readings, Steps 5 and 6 next).
         - **The preset ladder's re-centred answer run (2026-11-17, 9,600 renders, zero separations, audited; [results](preset-ladder-results.md)):** by the score, moving the model's centre onto the label centre while keeping its per-recording deviation doesn't make the model path beat the fixed label-centre preset Cen on the product's input: on X-LANCE's stem +0.008 [−0.042, +0.058], undecided, with a gain beyond 0.042 ruled out (a real negative; BKS and GOAT each read worse, the pool kept neutral by the panel's 5 recordings). It does improve the model's own answer there (−0.052 [−0.078, −0.027]; optimistic for a product table), the joint table's "flagged" cell: re-centring the flagged model path is its own reviewed change, not the default. On the exposed backed mix the re-centred answer is not shown better than Cen (−0.027 [−0.061, +0.007], undecided, underpowered). So the stop rule set before the read gives its third branch: Step 2 stops and Cen goes to Step 3; separator work (its ceiling after re-centring −0.035, heard size undecided) and stage 3's rows await the user's call with both readings. By the score the model reads something of each recording, but on the product's input that adds nothing over Cen; the reader is the limit, and the approved plan's Steps 5 and 6 are the next levers.
         - **Steps 3 and 5 declared (2026-11-17, after two review rounds of the plan; [plan](learnable-targets-plan.md), ledger `pipeline-fix` `phase_s5`, `phase_s5_targets`, `phase_r1_versions`):** Step 3 does not make Cen the starting presets now (Step 1 reads C-pick − S −0.001, undecided). It gives one confirming read by ear on the exam page the user has yet to sit, C-pick over R, declared as the mirror of the page's stored pair (the exam plan's second amendment, before any ear score), and a descriptive check of how far the model's answers move between the stored separator versions of each R1 song. Step 5 trains on targets the model can learn: per recording, among the stored settings the judge scores within 0.05 of the best, the one nearest the run's own label centre (nine target sets, so no centre holds the labels its run is read or validated on); no head loses a training row. On the lean path only its stage 0 is built (zero renders): the targets, the per-head row counts and a learnability readout (do R-all's answers already follow the new targets better than the labels?). The planner's preview reads that flat, so stage 0 most likely stops and puts a stronger dose (the line to the centre, under an hour of renders) to the user. The confirm, the fine-tune with a training-noise repeat, and the ladder read are declared with a coded outcome table, built only after a rise or the user's word. By the score only.
         - **Step 5's stage 0 and Step 3's R1 versions check run (2026-11-17, zero renders, about a minute of CPU, audited; [results](learnable-targets-results.md)):** by the score, the model's answers do not already lean towards the near-best stored settings nearest the label centre (−0.0013 [−0.0105, +0.0075]), so Step 5 stops before any render or training, as declared. The new targets move a little towards the centre (−14% distance, −13% spread); their held-half cost is +0.014 [−0.001, +0.030] on the deciding pool, undecided, and about 0.02 in BKS, GOAT and cap1 (post hoc). Post hoc, the read is underpowered for this small dose (about 22% power) but rules out a move that only removes noise, and the move behaves like a mild shrink, which this readout cannot see. Next is the user's call: render a quarter of the way from each label to the centre (1,330 renders, about 19 min, with its own gate declared first), or run the step as approved. The R1 check reads "answers move less between versions than between songs" by the median only, and that is fragile: post hoc, the four centre versions move the answers by about a third of the between-song spread (0.016 against 0.042), while the side-picker versions move them more than a different song does (0.063), so the model reads which separator output it gets.
         - **Step 6's stages 0 and N declared (2026-11-17, after two review rounds of the plan; [plan](stem-finetune-plan.md), ledger `pipeline-fix` `phase_s6`, `phase_s6_noise`, `preset-ladder` `phase_l6_noise`):** Step 6 would fine-tune the model on separated stems, the input the product feeds it. By the plan's own goal check it is not shown able to beat the fixed centre preset Cen, and its main read is likely undecided even if it works, so only its two cheap stages are declared now. Stage 0 re-checks the ladder's stored rows and measures how far the two seeds of each stored model pair answer apart (zero renders). Stage N trains R-all's recipe again with two new seeds (16 runs, plus a 2-run replay of one stored run; 126.3 run-minutes as R-all's logs show) and reads it on the ladder's stored stems (5,760 renders, about 82 min): how far two trainings of one recipe differ by the score. Every later model-against-model comparison needs that size. Both outcomes stop and go to the user, and by the user's word no decision is taken from it until a separate ear check of whether the score can be trusted at small differences. The pilot and the full run wait for the user's answer on whether Step 6 is worth running for the flagged model alone.
         - **Step 6's stages 0 and N run (2026-11-17 to 18; 18 trainings in 90.5 min and 5,760 renders in about 85 min, zero separations; audited; [results](stem-finetune-results.md)):** by the score, two trainings of the adopted model's recipe with different fine-tune seeds are not shown to differ on the product's stem input: +0.003 [−0.004, +0.010] on the deciding pool (N-quiet). Step 6 stops and hands back, as declared; the pilot waits for the user's answer on whether Step 6 is worth running, and no decision is taken before the separate ear check of the score. A replay of one stored run came out bit for bit. Post hoc: the seed alone gave decided per-set reads both ways (GOAT +0.015 worse, cap1 −0.0085 better), so per-set comparisons between separately trained models are not trustworthy at about that size, a doubt that extends to earlier such claims (none re-read). One repeat barely bounds the noise. The pretrained network's starting state moves the knob answers more than units differ (0.067 against 0.051–0.057), the fine-tune seed alone 0.016–0.021. Pooling four seeds gained nothing (+0.004).
         - **The learning-curve diagnostic declared (2026-11-19, on the user's go; [plan](half-data-plan.md), ledger `pipeline-fix` `phase_s6_half`, `preset-ladder` `phase_l6_half`):** would more distinct recordings make the model better? The adopted model's recipe is trained again on half the recordings of each set (two complementary halves, 32 trainings, about 161 min by stage N's measured rate) and read on the ladder's stored stems (7,680 renders, about 113 min). Each half starts from the same pretrained state and seed as one of the two full-data models already trained, so the comparison carries the data effect and only part of the training noise, and the rest is measured on both sides. By the user's rule no action rests on a gap under 0.05: a halving cost inside ±0.05 reads "not readable by the score". A counted cost would size the "more recordings" direction, with how many doublings would bring the model to about −0.06 against the centre preset. The first half-data model (R-half1) is trained and read first, the second (R-half2) only if R-half1's own comparison is decided worse; otherwise nothing could act and the read stops there (half the cost). It changes nothing in the product. The panel's Silent Waves parts (vocal bleed) are left out of the read.
         - **The learning-curve diagnostic run (2026-11-19; 16 trainings in 49.5 min and 3,840 renders in about an hour, zero separations; audited; [results](half-data-results.md)):** by the score, the model trained on half the recordings (R-half1) is not shown worse than the adopted model on the product's input: +0.025 [−0.003, +0.053], undecided, 'short' (upper end just passes 0.05). As declared the read stopped there, and the second half-data model was not trained. Post hoc, other reads of the same model are decided worse at about +0.02 to +0.04, and most of the raw cost (+0.060) is the answers' aim, which re-centring removes. So more recordings would help a little, but a gain big enough to hear would need about two doublings or more (roughly 900 to 1,400 more trusted chains; about 300 to 380 at the most favourable end), beyond the stated supply. The half-data model stopped training earlier than the adopted one (0.26 to 0.93 of its epochs), which if anything biases the cost up. Nothing in the product changes.
         - **The note-matched replay declared (2026-11-20, Direction 1's deciding test from the 2026-11-19 strategic review, on the user's approval, after an independent review of the plan; [plan](note-replay-plan.md), ledger `preset-ladder` `phase_replay`):** can searching by rendering and comparing with the record work through a worse reference or a worse dry guitar? On 122 held-out ladder parts, a menu of 23 stored settings a part is rendered through the true DI or a blurred copy of it, compared on the search half with the clean record or X-LANCE's stem, and the closest is scored on the held half. Each row is read twice: against Cen, and against a blind pick from the same menu (the honest number, since most stored settings are already good). A fail on the blurred DI says a dry guitar this degraded does not work; a fail or an undecided reading there first runs each blur alone. A pass is necessary, not sufficient: a from-scratch search through the degraded inputs comes before any product claim. About 22 min of separations and 1 h 26 min to 2 h 46 min of renders, no training. It changes nothing in the product. Not run.
         - **The note-matched replay run (2026-11-20; 6,144 renders, 244 separations, no training; audited; [results](note-replay-results.md)):** by the score, searching by rendering and comparing with the record still picks well through a blurred dry guitar and against X-LANCE's stem when the target is the only guitar (each keeps 72% to 83% of the true DI's gain over a blind pick; with both faults together it passes by the declared rule, keeping 51%, but is not shown a heard size over a blind pick), but on the stem of a full mix with other guitars it picks worse than a blind pick. Outcome R-alone: the route continues only for windows where the target is alone or dominant; how many songs offer them is still to be counted; a from-scratch search through these degraded inputs must beat the centre preset before any product claim. The pass rests on BKS and GOAT; on the real-band panel it is thin. The DI-rebuild work's stage 1 waits for the user, since the full-mix row with both faults fails (PR #532 makes its gate enforce this). It changes nothing in the product.
         - **The from-scratch search declared (2026-11-21, Plan 1 of Direction 1 after R-alone, on the user's agreement, after an independent review of the plan; [plan](scratch-search-plan.md), ledger `preset-ladder` `phase_fs`):** the test R-alone requires before any product claim. On 47 of the replay's held-out parts, the full label search (about 260 renders a part) starts from the centre preset and is steered only by a degraded input on one half of the part: first the true DI against X-LANCE's stem of the mix with no other guitar. Its answer is scored on the other half, which the search never sees, against the centre preset and against other recordings' answers from the same search (so a search that only drifts to a better fixed preset does not pass). Later rows (the blurred dry guitar, or the true-DI ceiling) follow coded cells, at most three rows, about 2 to 2.5 hours of renders each. It changes nothing in the product. Not run.
         - **The from-scratch search, row (b) run (2026-11-21; 12,351 search and 940 score renders, no training; audited; [results](scratch-search-results.md), ledger `phase_scratch_stem_outcome`):** with the true dry guitar and X-LANCE's stem of a mix with no other guitar, the search from the centre preset lands closer to the real record on notes it never heard, by the score: −0.315 [−0.454, −0.177] against Cen on the pool (BKS and GOAT alone −0.264), and −0.462 against other recordings' answers. The gain is each part's own: the same search's average answer reads level with Cen. Most of it is there after 50 evaluations. BKS sits on the line of what might be heard (−0.160) and the heavy band is weakest; post hoc, the answer stays +0.067 short of the stored label, which saw this half. Post hoc, dropping one of the panel's three DI files leaves the pool undecided with the means unchanged. It says nothing without the true DI, with other guitars, on released mixes or by ear. Next by the coded cells: row (c), the same search through a blurred dry guitar. It changes nothing in the product.
         - **The from-scratch search, row (c) run (2026-11-21; 12,317 search and 940 score renders, no training; audited; [results](scratch-search-results.md#row-c-fs-both-the-blurred-dry-guitar-against-the-stem), ledger `phase_scratch_both_outcome`):** the same search is now steered by a blurred copy of the true dry guitar (note-exact and time-exact, so a best case) against the same stem. By the score it still lands closer than Cen on notes it never heard: −0.148 [−0.246, −0.050] on the pool. That passes the declared rule, so the cell is **F-both**. The pass is narrow. The interval's top sits at the 0.05 edge. BKS and GOAT alone are undecided (−0.087), as is the clean class. BKS keeps only 5% of row (b)'s gain. The panel's 7 parts carry it, and post hoc, dropping any one of the panel's DI files reads the pool undecided. Post hoc, the blur costs +0.167 against row (b), with clean losing most. 8 of 47 parts land 0.10 or more worse than Cen, and nothing seen during the search flags them. The figure against other recordings' answers (−0.376) adds nothing beyond G. F-both licenses a song-time search behind a flag, for testing only. **That build is held, pending the user.** Before it, a rebuilt dry guitar must at least match avg+mild. The audit recommends first scoring the note rebuild's real dry guitar on these 47 rows the same way, with the shrunk answer as an arm, then a blind sitting that includes the losing parts. It changes nothing in the product.
         - **The family check and the class check declared (2026-11-20, on the user's approval; zero renders, CPU only; [plan](family-class-checks-plan.md), ledger `pipeline-fix` `phase_family_check`, `preset-ladder` `phase_class_check`):** the strategic review's two cheap levers. First, could the gear named for a song (a Fender, a Vox, a Marshall) give a better starting preset than the label centre? The 133 labelled captures are grouped by their pack names, and the read asks whether a capture's own group, leaving out its maker, sits nearer its settings than the centre does, against shuffled groups. It is likely underpowered (about three records behind each group). A pass leads only to a render read, and that waits for the user. Second, can the clean or crunch choice be heard from the separated stem? Research gets it wrong on 2 of 10 exam parts, at a cost of 0.14 to 0.41. A simple classifier trained on the amp track alone is tested on the stems of held-out recordings and must clear research's 0.80 with its whole interval, without reading higher than on the clean track (the backing that leaks into the stem matches the class). Nothing in the product changes.
         - **The family check and the class check run (2026-11-20; zero renders, about half a minute of CPU; audited; [results](family-class-checks-results.md)):** both stop the cheap levers for now. The gear named on a capture (a Fender, a Vox, a Marshall) barely predicts its settings: grouping by family is not shown nearer than the label centre, and the groups hold so little of the variation that, by the audit's post hoc read, even unlimited captures would give at most about 7.5% on the cab and 2.5% on drive and tone, about 0.02 by the score at most, under the user's 0.05 rule. Direction 2 (gear families) parked by the user, 2026-11-21; its 8-minute render read stays available but is not recommended. A simple clean-or-crunch classifier on the separated stem is right on 0.64 of held-out recordings, under research's 0.80, so class stays with research. The limit is its features or how the held-out set's classes are labelled, not the classifier (post hoc): even the clean amp track reads only 0.76 there, though 0.96 on real-amp recordings, where the stem reads about research's level. So a better class reader is untested, not ruled out. Nothing in the product changes.
         - **The dry-guitar rebuild from notes, stage P declared (2026-11-20, from the plan approved with changes by its independent review; [plan](note-rebuild-plan.md), ledger `note-rebuild` `phase_nr_p`):** Direction 1's song-time search needs a dry guitar that plays the song's notes; the old rebuild network is not used (the user's ruling). The note route goes first: GOAT's true notes, or later a transcriber's, played back from EGFxSet's single clean DI notes (a Strat, CC BY 4.0, on disk), with the riff library's lessons (hiss removal above 3 kHz, retuning, mutes, equal chord levels, the middle pickup). Stage P builds the exclusion list against the ladder's 480 parts and six lent sessions, checks the 690 notes, reads GOAT's tabs and fine-aligned MIDI per unit, and tests the re-synthesis: zero renders, downloads and training. Stages 1 to 3 are coded now and run only after the note-matched replay's gate reads pass, each under its own reviewed declaration; every stage must beat both Cen and a blind menu pick with the mean at −0.10 or beyond. Found while building: the panel's units are MedleyDB, which the proposed transcriber trained on, so stage 2 reads the panel beside; 15 of the ladder's 130 GOAT items have no fine-aligned MIDI and cannot carry the true-notes test.
         - **The dry-guitar rebuild from notes: stage P run, stage 1 declared (2026-11-20; zero renders; [plan](note-rebuild-plan.md) section 11, ledger `note-rebuild` `phase_nr_1`):** stage P passed its own checks (NP-ready): the exclusion list is complete, every note at the middle pickup passed, GOAT's true notes were read for 152 of 172 items with the note reader cross-checked against the tabs (132 of 142 items), and 60 of the note-matched replay's 72 GOAT parts carry true notes. Stage 1 plays those parts' true notes back as three dry guitars and reads them through the replay's own pick and score against Cen and a blind pick, on the replay's GOAT-alone rows recomputed on the same 60 parts. It runs only when the replay's audited report reads a continue code, after a short ear check of clips by the user; 4,320 to 8,280 renders. Found while declaring: GOAT's aligned MIDI runs about 30 ms late against the DI's attacks, so the oracle onset step now removes one offset per window before its ±50 ms snap.
         - **The dry-guitar rebuild from notes: stage 1 goes ahead (2026-11-21, the user's go; [plan](note-rebuild-plan.md) section 11d, ledger `note-rebuild` `phase_nr_1_both_go`):** asked on 2026-11-21 whether the rebuild's next stage should go ahead, since the replay's first test failed in the toughest case (a blurred guitar with other guitars in the mix), the user answered "Agree." to the suggested go. The 60 parts' dry guitars are built and pass the declared pre-checks; the renders come next, and the pick and score wait for the user's ear check of the clips, which moves to the regular card page on the user's word (each recording with its own play and answer buttons; same clips and reading).
         - **The dry-guitar rebuild's redo declared (2026-11-22, on the user's three answers, after an independent review and its re-review; [plan](note-rebuild-plan.md) section 12 and [the row](scratch-search-plan.md) section 10, ledger `note-rebuild` `phase_nr_1_redo`, `preset-ladder` `phase_scratch_notes`):** the user rejected stage 1's ear clips (notes were missing), so stage 1 is dropped unread: its renders are set aside, its table never issued, and no part has been read by the note route. The redo reads the notes from the DI itself with an open transcriber (Basic Pitch, in its own install, never in the product's environment), plays them back as one rebuilt guitar with let-ring, bends, per-window sustain and sample variety, and checks its content against the DI with six automatic checks before anyone listens. A new 13-card ear page asks whether it plays the same notes. Then the guitar drives the from-scratch search on the same 47 parts, scored exactly as rows (b) and (c), and is read per part against row (c)'s blurred DI, with BKS and GOAT deciding (the user's exception for this row) and the panel beside. By its own power the likely result is undecided or a crunch-only match; each outcome's recommendation is declared now. About 13,450 renders, no training. A pass ships nothing: the notes come from the true DI; the next test reads them from the stem. It changes nothing in the product. Not run.
         - **The redo's old ear page read (2026-11-22; [plan](note-rebuild-plan.md) section 12k, ledger `note-rebuild` `phase_nr_1_ear_old`):** the old page's stored answers read "incomplete" by the declared method (5 of 8 cards answered, no fault buttons on that page); the user's notes name missing notes, a missing bend, notes cut short and chords played as single notes. Recorded apart from stage 1's gate key, with the checks each of the 6 rejected dry guitars must fail written before any check runs on them. It changes nothing in the product.
         - **The redo's first install gate and its amendment (2026-11-22; [plan](note-rebuild-plan.md) section 12l, ledger `note-rebuild` `phase_nr_1_redo_known_amend`):** Basic Pitch installed from its hashed lock and ran repeatably on the CPU (1.64 s per 10-s window), but failed the known-notes bar (note F 0.535 against 0.90): it found 95% of the notes but also listed many extra ones. The test itself was faulty: its made-up note lists kept ringing past their declared ends. On the user's choice, the test now stops each note at its end and the gate runs once more; no transcriber setting changes. Expected before the rerun: it will probably still fall short on extra notes (faint harmonics, re-found ringing notes; projected F about 0.75 to 0.78), and the calibration's rise-precision bar is out of reach at every level, so both may come back to the user. It changes nothing in the product.
         - **The redo's second amendment declared: measure first (2026-11-22, on the user's decision, after three review rounds; [plan](note-rebuild-plan.md) section 12m, ledger `note-rebuild` `phase_nr_1_redo_calib_amend`):** the rerun showed the transcriber finds every note but adds faint harmonics and re-found notes, and the rebuild plays them as loud as real notes. Before building any clean-up rule, a zero-render read rebuilds the dry guitar from the true notes, from the transcriber's notes as they are, from them with the extras removed by hand, and with each note played at its detected loudness, and compares each with the real DI, on made-up lists, Guitar-TECHS drills and GOAT. If loudness lands near the hand-cleaned version it is adopted; if not, a rule comes under its own declaration. The attack check becomes a report on a better detector, the note test's bar becomes a reported figure, and the transcriber is reported against a real-DI truth. It changes nothing in the product. Not run.
         - **The tone split declared (2026-11-23, on the user's go "Run the quick check", after an independent review and its re-review; [plan](scratch-search-plan.md) section 11, ledger `preset-ladder` `phase_scratch_tone`):** the step that turns a DI into the scoring DI clips the correction it asks for at ±15 dB, so the scoring DI sits 2.7 dB off the average guitar's balance it is meant to carry (1.3 dB without the clip). The split puts the first price on this by the score. Rows (b) and (c)'s stored answers are scored again through a clip-free DI, and a code for each row says whether its stored number stands, is restated, or (row (b)) needs its search redone. It also asks where row (c)'s loss is made, by scoring row (c)'s answer through dry guitars that each carry one part of the blur. The clip-free DI is not a mild change (high-frequency boosts of about +21 dB, past the EQ's reach on 38 of 47 parts), so those parts are read apart. 846 renders, about 13 minutes, no search and no shared code. The search row that would set the dry guitar's tone is held: by the average-guitar yardstick a real rebuild has no fixed tone error for it to find. Whether to fix the clip is the user's decision after the result. It changes nothing in the product. Not run.
         - **The tone split run (2026-11-23; 846 renders, about 14 minutes, no training; audited, confirmed with corrections; [results](scratch-search-results.md#the-tone-split-the-measure-steps-clip-priced-track-4), ledger `phase_scratch_tone_split`):** by the score, removing the clip moves the yardstick, not the presets. Through the clip-free DI the centre preset scores 0.11 worse, while row (c)'s found preset scores the same. So rows (b) and (c) stand as they are, each consistent with the DI it was searched and scored on. Row (b)'s own reading sits at its threshold and nothing rests on it. Neither the average balance nor the planted tilt is shown to cost anything; the blur's cost is mostly its damage beyond tone. On clean the search builds the dry guitar's balance into the preset, so for the product the balance the measure step leaves matters there; no score here shows a product loss. **The user's decision (2026-11-23, in chat, "Ok"):** don't redo rows (b) and (c); test a gentler fix on CPU first, since the clip-free version lifts the highs by up to 13 dB (a hiss risk); and report a clip-free re-score beside new dry-guitar rows. Declared with it: the gentle-fix check (three variants that widen or centre the clip in band only, zero renders, `phase_scratch_tone_gentle`) and the clip-free side read for `fs-notes` and `fs-codec` (about 290 renders a row, each paired against the row measured the same way, reported only, `phase_scratch_tone_beside`). It changes nothing in the product. The gentle check not run.
         - **The gentle-fix check run (2026-11-23; zero renders, 66 s of CPU; audited, confirmed with corrections; [results](scratch-search-results.md#the-gentle-fix-check-plan-11f-gv-caps), ledger `phase_scratch_tone_gentle_outcome`):** none of three gentler ways of applying the measure step's balance (each changing only 80 Hz to 8 kHz) fixes the balance without lifting the highs, the lows and the noise floor by up to about 13 dB at the same loudness: **GV-caps**. The audit found that the lift is the balance fix itself, not a side effect: deeper cuts in the middle band take away the loud resonances, so at the same loudness everything else rises, and the highs land on the average guitar's balance where the coded DI fell 0.6 dB short. The balance fix's lift is inherent at fixed loudness; the coded clip avoided it only by leaving the balance off. The lift is uneven: median +1.3 dB, 18 of 47 parts above +3 dB, most on the panel and on clean parts. Matching loudness on the middle band alone gives the same lift. So nothing changes: the measure step stays as it is, rows (b) and (c) are not redone, and the clip-free side read keeps the clip-free DI. Two possible later steps are noted, not requested: a short listen to the worst lifted parts, and a question of how the balance should apply above 8 kHz and below 80 Hz. It changes nothing in the product.
         - **The redo's measure-first steps 2 to 4 run, with three user answers (2026-11-23; zero renders; [plan](note-rebuild-plan.md) section 12m, ledger `note-rebuild` `phase_nr_1_redo_truth`, `phase_nr_1_redo_go_ladder`, `phase_nr_1_redo_go_flags`, `phase_nr_1_redo_go_hum`):** the Guitar-TECHS truth was listed and hashed (79 of 238 windows consistent). The new attack detector fires about 2.4 times per real note, so even the true notes fail `onsets-found` on every real window; the user made its flagged-parts trigger a reported figure. The distance's instrument check passed 9 of 10 lists; the tenth falls at every step but ends 0.6% below the plain rebuild, and the user let the work go on with the real set reported only. Basic Pitch against the truth: recall 0.92 on P1 and 0.99 on P2 (P2 chords 0.955, so its trigger did not fire), precision 0.45 and 0.61. The hum guard stopped the report on chords ringing in from before each window, not hum; the user let it go on. No rule or threshold changed. Next: the note-versions read.
         - **The codec ceiling declared (2026-11-23, research track 2, on the user's go "Go as planned", after an independent review and its diff check; [the row](scratch-search-plan.md#12-the-fs-codec-row) section 12, ledger `preset-ladder` `phase_scratch_codec`):** before LOUDAR is downloaded or any latent DI rebuild is built, a cheap test of whether a dry guitar that has only passed through the codec still drives the search. The true DI goes through each codec and back: `rt-m2l`, the latent LOUDAR uses (an Apache-2.0 retrained Music2Latent, fed 48 kHz as LOUDAR feeds it), and `rt-dac`, DAC at 8 kbps. Each drives the from-scratch search on the same 47 parts for 50 evaluations, the checkpoint that separated the true DI from the blurred one most sharply, and is scored as rows (b) and (c) were. It is read per part against both rows on the full pool. A fail is a strong no-go, but only after a full row confirms it, and then the route is parked, not closed. A pass only says "not ruled out", since most of LOUDAR's loss is in its generation, which this test does not see. About 5,500 renders (about 50 minutes of slots) and two new CPU-only installs, no training. It changes nothing in the product. Not run.
         - **The codec ceiling run (2026-11-23; 5,478 renders, no training; audited; [results](scratch-search-results.md#the-codec-ceiling-row-fs-codec-track-2-both-codecs-fk-clear), ledger `phase_scratch_codec_outcome`):** both codecs read **FK-clear**. With the true DI passed through LOUDAR's latent (`rt-m2l`) or DAC at 8 kbps (`rt-dac`), the 50-evaluation search lands about as close as with the true DI itself, by the score. `rt-m2l` costs +0.023 [+0.010, +0.037]: decided, but under 0.05, so not readable by the score. `rt-dac` costs +0.009, level. Each keeps most of the gap between the blurred DI and the true DI (83% and 94%). So the codec alone rules out neither latent. A few parts lose 0.10 or more (5 and 3 of 47), but not the same parts for both codecs, which points to search noise. It is a weak go only. It says nothing about LOUDAR's generation (about three times the codec's error on LOUDAR's own test), about songs, about anything after 50 evaluations, or about the ear. It is also blind to long-term tone colour, which the measure step removes. Next on this track, recorded and not started: declare LOUDAR's second test, with BKS and the panel deciding (LOUDAR's prior trained on GOAT), the song's stem as input, one clip timed on the CPU first, and renders after `fs-notes`' row. It changes nothing in the product.
         - **LOUDAR's second test declared (2026-11-23, after an independent review, approve with changes; [the row](scratch-search-plan.md#13-the-fs-loudar-row) section 13, ledger `preset-ladder` `phase_scratch_loudar`):** the first row with no true DI anywhere in its input. LOUDAR, a published rebuild model, hears only the search half of the song's separated guitar and returns a dry guitar. That guitar drives the same 50-evaluation search and is scored as before, against the blurred true DI (row (c)) as the bar. BKS and the panel decide (23 parts); GOAT, which LOUDAR's prior trained on, is read beside. Two control rows separate LOUDAR's own effect: the true DI cut the same way, and the stem itself used as the dry guitar. If LOUDAR falls short, a run on the clean record names the bottleneck: the stem, the prior's coverage, or the generator. Before any of our audio, LOUDAR must first reproduce the authors' published guitar examples, and one clip is timed on the CPU. Everything must fit 8 wall hours at 4 threads, or the plan stops and asks. About 5,300 renders. They wait while `fs-notes` might still run: until its row is read, or its ear check records a fault. The code enforces this. A pass would still be on a stem from a mix with no other guitar. It changes nothing in the product. Not run.
         - **LOUDAR's second test run (2026-11-24; 6,680 render calls, no training; the main read audited; [results](scratch-search-results.md#loudars-second-test-row-fs-loudar-track-2-fl-undecided), ledger `phase_scratch_loudar_outcome`):** the row reads **FL-undecided**. LOUDAR's dry guitar, rebuilt from the song's stem alone, is not shown different from the blurred true DI, is clearly worse than the true DI (by 0.19), and is much better than the raw stem. Its search lands level with the starting preset, so by the score it is not yet useful for the product. Run on the clean record instead (`ld-rec`, no separation), it reads the same (audited): on these mixes, which have no other guitar, separation is not what limits LOUDAR; LOUDAR's own rebuild is the larger limit (clearly on BKS; the panel is too wide to say). The rebuild bundles timbre, timing and the prior's coverage. Nothing more runs on LOUDAR unless the user picks a next step.
         - **The exact-notes test declared (2026-11-24, on the user's Go 1, after two independent review rounds of the plan; [plan](scratch-search-plan.md#15-the-exact-notes-test-rows-xn-bank-xn-swap-xn-reread-xn-list-2026-11-24-ledger-phase_scratch_exact) section 15, ledger `preset-ladder` `phase_scratch_exact`):** the rebuilt dry guitar costs the search most of its gain on real songs, but that cost mixes two causes: the note reading and the replay from recorded notes. This test separates them on guitars where the replay is exact by construction: build 2's own rebuilt guitars. Each part gets a target tone (another song's found tone on the same amp, limited to the settings the search always adjusts), rendered through its rebuilt guitar as the record. The same search then runs four times, with the rebuilt guitar itself, the real DI, the rebuilt guitar's notes read again by Basic Pitch and rebuilt, and the exact notes rebuilt. Their differences price the whole mismatch, the reading, and the rebuild's own re-derivation, and the reading's share comes with an interval. BKS and GOAT decide, all 47 parts beside. A gate first checks that this world loses the gain as real songs do. About 52,000 renders, about 8 hours, run straight through unless the gate fails. No result changes the route on its own: the code goes to the user with what the exact world cannot show. It changes nothing in the product. Not run.
         - **The exact-notes test run (2026-11-25; 52,655 renders, no training; audited, PASS WITH FIXES; [results](scratch-search-results.md#the-exact-notes-test-rows-xn-bank-xn-swap-xn-reread-xn-list-xn-both), ledger `phase_scratch_exact_outcome`):** the code is **XN-both**: both causes cost, by the score. The gate held. In this world the real DI is not shown to keep any of the search's gain; real build 2 keeps none shown either (−0.034, interval −0.44 to +0.31), but the real interval is wide. Of the whole mismatch cost, a second reading of the notes and the rebuild's own re-derivation of levels, mutes and tone make about two thirds (0.67, interval 0.57 to 0.77), and both parts are shown; that reading is the larger part holds only post hoc. The rest, about a third, is what the real DI costs beyond a second reading and re-derivation. The plan reads it as the replay, but it also holds any gap between the original reading's errors and the re-read's, articulation and the input level. A post hoc split by ratios of the means (not declared, no intervals) is about 42% reading, 25% re-derivation (about 22% without one refused part) and 33% the rest; the rest is not separated from either of the other two. The sizes are this exact world's, which is sharper than real songs; only the share is on one scale, and even it is not bridged to real songs. The share also moves with how close the search gets to the record: 0.54 on the shrunk answer, 0.64 to 0.72 across the checkpoints. Robustness, beside: leaving out each cluster keeps XN-both (share 0.647 to 0.694), and dropping the refused part from every row keeps it (share 0.63). On that part the rebuild from the exact notes went quiet and read at the starting preset, as the product would. The route stays the user's call. It changes nothing in the product.
         - **The note-reading diagnosis declared (2026-11-25, on the user's approval, after an independent review with nine binding amendments; [plan](scratch-readerr-plan.md), ledger `preset-ladder` `phase_scratch_readerr`):** the exact-notes test showed that a second reading of the notes costs the search +0.552 by the score. This track finds out, without rendering, what in Basic Pitch's re-read costs it. Every note is sorted into one kind of error on the bench, the same sorting runs on real DIs, and the error figure that best follows the cost is frozen before any alternative is tried. Then Basic Pitch's own settings, a lead-in, a vote over shifted reads and the open guitar transcribers are compared by that figure, both on the bench and on real DIs, so a reader that is better on real guitars but worse on this bench still shows. A cheaper search to price a winner was checked and does not hold, so a winner is priced as one full row (about 13,000 renders). It changes nothing in the product. Not run.
         - **The note-reading diagnosis: Phase 1 run, Phase 2 declared (2026-11-25; zero renders so far; [plan](scratch-readerr-plan.md) section 9, ledger `phase_scratch_readerr_frozen`, `phase_scratch_readerr_p2`):** Phase 1 ran in under four minutes and its audit passed: no error figure is decided to follow the reading's cost across parts (`RX-untracked`), so the next step asks within each part instead. The first new row rebuilds each guitar from Basic Pitch's re-read with its extra notes taken out, keeping its own timing, and searches against the same record. If the preset then lands closer, the extras cost. A second difference, against the exact notes, shows whether the misses and the found notes' timing still cost. Each outcome names the next step, and downloads of other transcribers wait for one that shows a cost. About 13,000 renders. It changes nothing in the product. Not run.
         - **The note-reading diagnosis' deciding row read (2026-11-26; 12,784 renders, no training; audited 2026-11-26 (independent, PASS WITH FIXES, wording applied); [results](scratch-readerr-results.md), ledger `phase_scratch_readerr_xr_outcome`):** the code is **XH-both**, by the score. On the exact-notes bench, taking Basic Pitch's extra notes out of its re-read brings the search closer: about half of the reading's cost there on the full answer (0.43 without the refused part; beside, not decided). The misses and the found notes' timing, ends and bends still cost the other half. The read holds without the one refused part. It is an oracle (the extras are found by matching against the exact notes), and its joined notes ring longer than the exact ones, so it shows that the extras cost, not that a real rule can remove them. Next by the table: Phase 2 scores by note error, and the downloaded transcribers run, then to the user. It changes nothing in the product.
         - **The note-reading diagnosis: Phase 2b declared (2026-11-26; zero renders; after an independent review with eight binding amendments; [plan](scratch-readerr-plan.md) section 10, ledger `phase_scratch_readerr_p2b`):** the open guitar transcribers (YourMT3+ and the two Riley guitar models) are installed from hashed locks and pinned checkpoints, checked for unsafe contents and run offline, then read on the same bench as Basic Pitch's own settings. A fixed rule, set from the deciding row's own numbers before anything is installed, predicts how much closer each candidate would bring the search from how many extra notes it removes and how many notes it loses. Only a candidate whose predicted gain is large enough for a row to decide, without losing notes, worsening note timing or doing harm on real DIs, is proposed for one priced row (about 13,000 renders), and only with the user's word. If none qualifies there is no row and the question goes to the user. It changes nothing in the product. Not run.
         - **The note-reading diagnosis: the downloaded transcribers read (2026-11-26; zero renders; audited 2026-11-26 (independent, Opus); [results](scratch-readerr-results.md), ledger `phase_scratch_readerr_outcome`):** the code is **RX-undecided**, by the rule's prediction from the score. YourMT3+ and the two Riley guitar models passed the safety gate and were read on the bench and on real DIs. Each removes 82 to 95% of Basic Pitch's extra notes on the 40, but each also loses notes (miss_rate reads worse for every one), and no candidate's predicted gain reaches the bar a row could decide. The nearest is the Riley `kong-fl` model at onset 0.2 (−0.124 against −0.131 needed), and its gain sits in BKS. 19 candidates are better by the mean, none qualifies, so no priced row runs; the question goes to the user with each candidate's prediction. It changes nothing in the product.
         - **The rebuild's re-derivation declared (2026-11-25, on the user's Go 4 "improve the rebuild on the exact bench", after an independent review and its re-review, PASS WITH AMENDMENTS; [plan](rederive-plan.md), ledger `preset-ladder` `phase_scratch_rederive`):** when the rebuild is handed a guitar, it takes four values from it: the tuning, the mutes, one sustain tilt and the level of each group of notes. On the exact bench, handing it the finished bank guitar costs the search +0.32 by the score on the 40, but real songs hand it a guitar that has only been through the measure step, and part of that cost may come from the finished form alone. So the first row, `xf-now`, prices today's rule in the real-song form; only if that cost is shown does a fixed rule (`xf-fix`) run, and only a fixed rule that closes or shrinks the cost goes on to a real-song row (`fs-refit`). That row still takes every input from the true DI, so a win would not license the song-only path. Zero renders until the ladder (three byte-for-byte proofs on 47 parts) and the fit are reviewed; about 13,300 to 40,500 renders after that. It changes nothing in the product. Not run.
         - **The rebuild's re-derivation, stage 1 run (2026-11-25; 13,112 renders, no training; audited 2026-11-25 (independent, PASS WITH FIXES, wording applied); [results](rederive-results.md#stage-1-xf-now-todays-rule-in-the-real-song-input-form-2026-11-25-audited-2026-11-25-independent-pass-with-fixes-wording-applied), ledger `phase_scratch_rederive_answers_now`, `phase_scratch_rederive_stage1`):** handed the bank guitar in the form real songs give it (after the measure step only), today's rule still costs the search +0.25 by the score on the 40 (interval +0.11 to +0.40), so its cost is shown and stage 1 goes on. Handing it the finished guitar instead added about 0.07 more (+0.32 in all; undecided by the score's labels). The cost holds with any one cluster left out and without the two parts the plan was designed on; on the point estimates it sits mostly in clean (crunch undecided). The fixed rule (`xf-fix`) runs next, after the fit and an independent audit of this read. It changes nothing in the product.
         - **The rebuild's re-derivation, stage 2 run (2026-11-26; 13,497 renders, no training; audited 2026-11-26 (independent, PASS WITH FIXES, wording applied); [results](rederive-results.md#stage-2-xf-fix-the-frozen-rule-in-the-real-song-input-form-2026-11-26-audited-2026-11-26-independent-pass-with-fixes-wording-applied-xf-closed), ledger `phase_scratch_rederive_answers_fix`, `phase_scratch_rederive_bench_outcome`):** the code is **XF-closed**, by the score. The fitted rule (it re-derives the four values by matching the rebuild to the guitar after the measure step, repeating until the values settle, and keeps a detected mute only when the rebuild has none of its own nearby) cuts today's cost by 0.17 on the 40 (interval −0.30 to −0.05). What remains, +0.08 (interval −0.01 to +0.17), is no longer shown; a cost up to +0.17 is not ruled out. The gain holds with any one cluster left out and without the two parts the plan was designed on. It sits in the parts that get a sustain tilt (a split seen before the declaration); on all 47 parts it is undecided. Next, under the declared table, the real-song row (`fs-refit`) runs after the audit; it still takes every input from the true DI. It changes nothing in the product.
         - **The rebuild's re-derivation, the real-song bridge run (2026-11-26; 13,492 renders, no training; audited 2026-11-26 (independent, PASS WITH FIXES, wording applied); [results](rederive-results.md#the-bridge-fs-refit-on-real-songs-2026-11-26-audited-2026-11-26-independent-pass-with-fixes-wording-applied-rf-worse), ledger `phase_scratch_rederive_answers_refit`, `phase_scratch_rederive_outcome`):** the code is **RF-worse**, by the score. The fitted rule that closed the cost on the bench, applied to real songs (build 2's notes, every input still from the true DI), does not move build 2's row toward row (b). It shows no gain; the declared code is worse by a hair: +0.027 on the 40 (interval +0.001 to +0.054), which the score's labels call matching. The read is fragile: removing its largest part turns it undecided, and so does leaving out any of 10 of the 32 clusters; the cost sits in a few parts that get a sustain tilt (a split seen before the declaration). So the rule is not adopted. The rebuilt guitar stays well behind the true DI (+0.30). It changes nothing in the product.
         - **The sound gap priced at the real floor, declared (2026-11-26, on the user's route call "price the sound gap first", after an independent review with eight binding amendments; [plan](scratch-voice-plan.md), ledger `preset-ladder` `phase_scratch_voice`):** with every input taken from the true DI, the rebuilt guitar still puts row (b)'s answer +0.82 by the score behind the true DI. This test asks where that gap comes from, without any search. The true DI is cut down to the moments our notes sound, then notched at our note starts, then given only the rebuild's finish, and row (b)'s answer is rendered through each step. The steps price four parts: real audio inside our note windows (at most this much), our note activity (at least this much), the cuts, and the finish. If real audio closes a heard-size part, no synthesis or DI-restoration spend follows until a control that drops our unclaimed note starts has run, or the user waives it. If note activity costs, its frames are split by cause between note reading and the synthesis rules. 478 renders. It changes nothing in the product. The guitars are built (2026-11-26, zero renders, every build proof on all 47 parts, `phase_scratch_voice_dry`, rebuilt once after an end-of-section fault the review caught); the renders ran 2026-11-26 (below).
         - **The sound gap priced at the real floor, run (2026-11-26; 478 renders, no training; audited 2026-11-26 (independent, Opus), CONFIRMED WITH CAVEATS; [results](scratch-voice-results.md), ledger `phase_scratch_voice_outcome`):** the code is **XV-both**, by the score, at one preset. Of the +0.82 the rebuilt guitar costs against the true DI on the 40, real audio inside our note windows closes at most +0.50, about 61% (an upper bound: it also holds note errors the gate cannot see and any static tone a search would absorb). Our note activity costs at least +0.14, about 16%; that part is fragile, undecided without its two largest parts and on GOAT and clean, and most of its uncovered frames follow the synthesis rules' note ends, mostly after a mute, rather than note reading. The cuts cost nothing readable (+0.01), and the finish costs +0.17, about 21%. The level curve is not where the sound part lives. No search gain follows from a floor, and any synthesis or DI-restoration spend still waits for the declared control (188 renders) or the user's waiver. The next step is the user's route call. It changes nothing in the product.
         - **The unclaimed-groups control declared (2026-11-28, on the user's route call "Control, then price routes", after an independent review with eight binding amendments; [plan](scratch-voice-plan.md#the-unclaimed-groups-control-phase_scratch_voice_control), ledger `preset-ladder` `phase_scratch_voice_control`):** the onset groups our notes add where the true DI shows no attack are dropped from both the rebuilt guitar and the true-DI cut, and the two are rendered again at row (b)'s answer. The share of the sound part S (+0.50) that those groups hold, Ux, decides what the sound routes are priced against; the control's code opens the spend gate, which stays shut if the construction is off. About 148 renders (ceiling 196), no training. Built 2026-11-28 with zero renders (`phase_scratch_voice_control_dry`): every check held on all 47 parts, and 26 of the 40 lose no playing coverage from the drop. The floors and the read ran next (below).
         - **The unclaimed-groups control, run (2026-11-28; 140 renders, no training; audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS; [results](scratch-voice-results.md#the-unclaimed-groups-control-results-phase_scratch_voice_control_outcome), ledger `phase_scratch_voice_control_outcome`):** the code is **XC-stands**, by the score, at one preset. Our onset groups with no true-DI attack within ±20 ms (most likely extras; 40 of the 161 have a true rise within ±50 ms) hold only a small part of the sound part S: +0.04 of S's +0.50, about 9%, under heard size but not zero. That rests on a mean just under the line, and on clean tones and on GOAT the share is undecided, carried by one part. Without those groups, real audio inside our note windows still closes at most +0.46, a heard-size bound. So the sound routes are priced against S, which stays an upper bound, and the spend gate is open. It changes nothing in the product.
         - **The `vc-own` search row declared (2026-11-28, on the user's go for this row, after an independent review with eleven binding amendments; [plan](scratch-own-plan.md), ledger `preset-ladder` `phase_scratch_own`):** the floor read says real audio inside our note windows closes at most +0.50 of the rebuilt guitar's cost, by the score, with no search. This row asks what that audio buys when the search runs: it repeats build 2's search with only the dry guitar changed, to the true DI cut down to the moments our notes sound. Against build 2 it prices what real sound in our windows is worth to the search; against row (b) it prices what is left (our note activity, the cuts and the finish together). That is the most a note-driven rebuild could gain by search with today's notes. It is an oracle, so it says nothing about the song-only path. It runs only after the unclaimed-groups control's outcome lets it, and stops if the control's construction is off. About 13,400 renders. It changes nothing in the product. It ran 2026-11-28 (below).
         - **The `vc-own` search row, run (2026-11-28; 13,431 renders, no training; audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS; [results](scratch-own-results.md), ledger `phase_scratch_own_outcome`):** the code is **XW-part**, by the score, from one search with one seed. Given real audio inside our note windows, the search recovers about 70% of build 2's cost against the true DI (D_own −0.19 on the 40, better on 34 of the 40 parts). What is left against the true DI, +0.08, is undecided; it holds our note activity, the cuts and the finish together. The row now sits below row (c) on the score, short of the heard-size bar. On the shrunk arm the code is XW-closed, so the read is shrunk-sensitive. The panel shows nothing. It is an oracle (the true DI's audio, gated by notes read from the true DI), so it says nothing about the song-only path, and it is not shown to sit above LOUDAR. Next, the user picks the sound route; under XW-part the spectral-envelope steps are unlocked, on their own declaration. It changes nothing in the product.
         - **The spectral-envelope steps declared (2026-11-28, on the user's choice "Spectral steps first (Recommended)", after an independent review with six binding amendments; [plan](scratch-envelope-plan.md), ledger `preset-ladder` `phase_scratch_envelope`):** real audio inside our note windows closes up to +0.50 of the rebuilt guitar's cost at the floor, by the score. These steps ask how finely the bank guitar's tone must be corrected toward that real audio to close it: once per part, once per note group, or every 43 ms inside a note. Each step is a fully declared EQ from the true DI, finished as before and rendered once at row (b)'s answer; what each step closes and what it leaves are read against S on the 40. A per-note answer points to route 1's kind (a better-matched bank, pickup or per-note EQ), a within-note answer to route 2, neither to note content or the stem. It is an oracle, so it says nothing about how to get that tone from the song. 478 renders. It changes nothing in the product. It ran 2026-11-28 (below).
         - **The spectral-envelope steps, run (2026-11-28; 478 renders, no training; audited 2026-11-28 (independent, Opus), CONFIRMED WITH CAVEATS; [results](scratch-envelope-results.md), ledger `phase_scratch_envelope_outcome`):** the code is **XE-split**, by the score. Correcting the bank guitar's tone toward the real audio once per note group closes about 29% of the gap, and once every 43 ms about 43%; one correction per part closes nothing, as expected. The rest is finer than third-octave bands at 43 ms; that does not show it is the notes. Swapping in the real audio's spectrum closes about 88%, but at that resolution the spectrum also carries the notes, so this is not a timbre figure. Every figure is an oracle from the true DI at one preset, nothing heard. Next, the user picks the route. It changes nothing in the product.
         - **The LOUDAR prior timing probe declared (2026-11-28, on the user's route call "Spectral steps first" plus this probe in parallel, after an independent review with six binding amendments; [plan](prior-probe-plan.md), ledger `preset-ladder` `phase_scratch_prior_probe`):** route 3 would fine-tune LOUDAR's DI prior on our trusted DIs, and nobody has measured what that costs on this Mac. The probe runs LOUDAR's own training step, unedited, for 200 steps on the Mac's GPU at the real segment length, after checking that the GPU's gradients match the CPU's on that path; known GPU faults have broken training here before. It reports steps per second (and so hours per 1,000 steps and for the released model's 175,000), memory, and one code saying whether the GPU can be trusted, needs a declared workaround, is unstable, or cannot be used. It also totals the trusted DI hours per source, with GOAT (the prior's own training data) apart. Zero renders, and no model is kept. It decides no route: the fine-tune needs its own declaration and go. It changes nothing in the product. It ran 2026-11-28 (below).
         - **The LOUDAR prior timing probe, run (2026-11-28; zero renders, no model kept; checked by the orchestrator under the lean-review rule; [results](prior-probe-results.md), ledger `phase_scratch_prior_probe_outcome`):** the code is **PP-mps**: the Mac's GPU can be trusted on LOUDAR's training path as it stands, with no workaround, and all its steps stayed finite. In one idle run a training step at the real segment length takes 1.31 s, so 1,000 steps take about 22 minutes and the released model's 175,000 steps would take about 64 hours. Most of each step is the encoder; if the fine-tune stored its encoded segments once, the rest would run several times faster (an estimate, not measured). The CPU is about 3.5 times slower than the GPU. Memory is no constraint (about 4 GB on the GPU). There are under 1 hour of screened, trusted DI sections in our library, about 2.7 hours of unscreened DIs elsewhere, and about 4.3 hours of GOAT, the prior's own training data. One limit: the gradient-clip step was compared closely only where it did not cut in, though it agreed wherever it did. It prices route 3's fine-tune; the user picks the route. It changes nothing in the product.
         - **Route 3's fine-tune declared, the training side (2026-11-28, on the user's pick "DI restoration (Recommended)" and decisions D1, D2/D3 and D6, after an independent review, a revision and a re-review; [plan](prior-tune-plan.md), ledger `preset-ladder` `phase_scratch_tune`, on the route branch `route3-loudar`):** route 3 rebuilds a dry guitar from the song's stem with LOUDAR, a published model that has only seen GOAT's guitars. This step teaches LOUDAR's guitar model our trusted dry guitars: the library (without the metal bands and without any band kept for the fresh test), two more sessions after a screen, and GOAT so it does not forget. EGDB, a public set of dry guitars, came out after its noise screens left almost nothing clean. Training stops when it no longer improves on held-out dev guitars. The best version is then compared with the published model on the 23 dev parts, by the score, at a fixed preset. If no version beats the published one, the fresh test parts stay unopened and the levers come back. If one does, it runs one short search row on the dev parts, built exactly like the stored row it is compared with, before it is frozen for the fresh test. It changes nothing in the product. Not run.
         - **Route 3's test declared, the evaluation side (2026-11-28, on the user's pick "DI restoration (Recommended)", after an independent review with seven binding amendments, a revision and five binding fixes; [plan](scratch-fresh-plan.md), ledger `preset-ladder` `phase_scratch_fresh`):** route 3 fine-tunes LOUDAR's DI prior on our trusted DIs, and this side decides whether it pays. It builds a sealed set of fresh test songs that no model has trained on: the clean/crunch pool's released sessions heard clean, then small library bands moved out of training, about 31 DI files. On each, the search starts from the starting preset and is driven by a dry guitar rebuilt from the song's separated stem, once by the fine-tuned LOUDAR and once by the released one, beside the true DI as the control. The score decides by DI file and by band together, and a short blind listening page (16 cards) confirms or not. By the stored spreads it can show a true gain of about 0.20 at band level, a stand-in figure. About 42,000 renders, run only after the fine-tune passes its own gate. It changes nothing in the product. Not run.
         - **A better note transcriber declared, research track 1 (2026-11-23, on the user's go, after three review rounds of the plan; [plan](note-transcriber-plan.md), ledger `note-transcriber` `phase_tx`, `phase_tx_go`):** on the made-up lists Basic Pitch finds every note but adds about 40% extra ones. This track asks whether a second, unlike transcriber (MuScriptor medium, open weights under a non-commercial licence) can drop the extras without losing real notes. Four note lists are compared at zero renders: Basic Pitch alone, MuScriptor alone, a vote (a note is kept only when both find it) and a veto that drops only the harmonic-ghost shape. The ten lists come first and can stop the track. The real DIs (Guitar-TECHS P1 and P2, GOAT's 27 development windows) are read only on the user's go, once Basic Pitch's precision on real DIs is known. A guard in code keeps MuScriptor off everything else, songs and stems included. MuScriptor can never ship (its terms bind its output), so a win is a development yardstick; a bridge then reads the winner against "Measure first"'s stored distances. It changes nothing in the product. Not run.
         - **The note transcriber installed and gated (2026-11-23; zero renders; [plan](note-transcriber-plan.md) section 13, ledger `note-transcriber` `phase_tx_install`):** MuScriptor medium installed from its hashed lock and ran repeatably on both MPS and the CPU, at 1.97 s per gate input of up to 12.25 s on MPS (10.51 s on the CPU), so the real-DI stage would take minutes and the medium model stays. As declared, the ten made-up lists were transcribed and hashed. None has been scored: the screen waits for the large model's amendment, so both sizes are judged together. It changes nothing in the product.
         - **The note transcriber's large model added to the screen (2026-11-23, on the user's ask; [plan](note-transcriber-plan.md) section 14, ledger `note-transcriber` `phase_tx_size_amend`):** MuScriptor's large model, which its makers call their most accurate, gets its own gate and is transcribed on the same ten made-up lists as the medium model. The size is picked by which one gets the lists' notes more right; speed is reported beside it, and a pick too slow for the two-hour budget goes to the user instead of falling back to a smaller model. Nothing has been scored yet: both sizes are scored together, once. It changes nothing in the product. Not run.
         - **The note transcriber's large model gated (2026-11-23; zero renders; [plan](note-transcriber-plan.md) section 15, ledger `note-transcriber` `phase_tx_install_large`):** MuScriptor large ran repeatably on MPS and the CPU at 4.91 s per gate input on MPS (medium 1.97 s), so the real-DI stage would take about 11 minutes with large, inside the two-hour budget. Its ten made-up lists were transcribed and hashed. Neither size has been scored yet; both are scored together next. It changes nothing in the product.
         - **The note transcriber's list screen run (2026-11-23; zero renders; [plan](note-transcriber-plan.md) section 16, ledger `note-transcriber` `phase_tx_lists`):** on the ten made-up lists, keeping a Basic Pitch note only when MuScriptor also finds it (the vote) removes almost all extra notes (precision 0.60 to 0.98) but loses some real ones (recall 1.00 to 0.92, more in chords), which breaks the declared recall guard. Dropping only the harmonic-ghost shape (the veto) keeps the real notes and lifts precision to 0.74. The screen reads go, not stop; since the vote already misses the recall guard on the lists, the real-DI stage can only read undecided, with or without the veto holding (the vote and veto keep Basic Pitch's note ends). MuScriptor's large model is not shown more accurate than medium by the declared measure (+0.010 [−0.019, +0.040]), though its note ends are better (+0.183 [+0.040, +0.326]), so medium is kept and large stays the user's option. On real DIs Basic Pitch's precision is only 0.45 to 0.61, worse than on the lists. Next: an independent audit, then the user's go on the real-DI stage. It changes nothing in the product.
         - **The user's go on the real-DI stage (2026-11-23; [plan](note-transcriber-plan.md) section 17, ledger `note-transcriber` `phase_tx_go_read`):** after the audit confirmed the screen, the user chose the large model: "I don't see any justification to give up on accuracy for speed in this scale." Large is now the size for every later MuScriptor stage unless it is measured worse, and no rule downgrades the model for speed alone; speed is still reported. The real-DI stage runs next. It changes nothing in the product.
         - **The note transcriber's real-DI stage: the truth report and a side figure (2026-11-23; [plan](note-transcriber-plan.md) section 18, ledger `note-transcriber` `phase_tx_inside_amend`):** the first real-DI run stopped on the truth report's hum check before writing anything. The user had already judged that exact file sound for the redo, so the stage now reads it the same way (the orchestrator's call; no rule changed). The read also reports, beside each figure, a version counting only notes that start inside the clip, because chords ringing in from before it inflate every list's extras alike; it decides nothing. It changes nothing in the product. Not run.
         - **The note transcriber's real-DI notes made (2026-11-24; zero renders; [plan](note-transcriber-plan.md) section 19, ledger `note-transcriber` `phase_tx_notes`):** MuScriptor large transcribed the 79 Guitar-TECHS drill windows and the 27 GOAT windows in 15 minutes, and the notes were hashed before anything is read. One GOAT DI the user marked bad (item_5) is among them; its notes are kept but will be left out when the stage is read, under the redo's exclusion. The read waits for that exclusion. It changes nothing in the product.
         - **The note transcriber's made-up bars converted (2026-11-24, the decision agent's calls under the user's no-made-up-bars rule; [plan](note-transcriber-plan.md) section 20, ledger `note-transcriber` `phase_tx_bars_amend`):** the 0.05 recall allowance, the one-window slack on the checks and the 5% lookup trigger are gone. Recall now only has to be not shown worse, with the sizes printed, and the checks are reported window by window. The large model is now the default size. Re-reading the stored list screen under the new rules changes nothing: the vote still loses real notes and the veto still keeps them. It changes nothing in the product. Not run.
         - **The note transcriber's real-DI read (2026-11-24; zero renders; [plan](note-transcriber-plan.md) section 21, ledger `note-transcriber` `phase_tx_read`):** on the Guitar-TECHS drills, keeping a Basic Pitch note only when MuScriptor large also finds it (the vote) lifts precision from 0.51 to 0.93, but loses many real notes (recall 0.95 to 0.82, and about half the chord notes). Dropping only the harmonic-ghost shape (the veto) keeps every real note and lifts precision a little, to 0.59. The read is undecided, with the veto as the candidate for the user and for the rebuild's next fix; there is no bridge. An independent audit confirmed every figure. It is by note counts only, nothing by ear. It changes nothing in the product.
         - **The redo's note-versions read: `NV-none` (2026-11-23; zero renders; [plan](note-rebuild-plan.md) section 12m, ledger `note-rebuild` `phase_nr_1_redo_versions`):** the dry guitar rebuilt from true, as-is, hand-cleaned and loudness-weighted notes, each compared with the DI by a dry-domain distance (not the judge). On the 10 made-up lists the extra notes' cost is not shown, which means too noisy to say, not no effect: the test is underpowered, the distance's own check passed only on the user's go, and the hand-cleaned version cuts held notes short (a fairer version shows a clear cost, as a side figure). The code is `NV-none`: run as is, with the listening page as the guard. Loudness moves the rebuild closer to the DI, but Basic Pitch no longer re-finds its turned-down notes (3 to 5 dB down on their string), so its guard fails. The independent audit confirmed the read with wording corrections. The user chose "Run as is"; the next fix target (merge re-found held notes, gate spurious bends) waits for the 47-part row to show the rebuild limits the search.
         - **The redo's calibration stopped, and two of its checks fixed (2026-11-23; zero renders; [plan](note-rebuild-plan.md) section 12m, ledger `note-rebuild` `phase_nr_1_redo_calib_fix`, `phase_nr_1_redo_go_calib`):** the automatic checks stopped the run before anything was built. One compared notes on two different timelines, so even the real DI failed it; on one timeline the real DI passes on 11 of 27 clips instead of 8. The other could not admit any clip, and no fair version of it can, so it becomes a report. The working check caught the held-note fault the user chose to defer; by the user's go it is reported, not a stop. A check that the real DI or the average guitar still fails becomes a report too, on the user's second go ("Proceed, listening page guards"), so the 13-card listening page is the only guard before the row. The calibration runs once more after review.
         - **The redo's ear items' kinds amended (2026-11-23; the delegated decision; zero renders; [plan](note-rebuild-plan.md) section 12n, ledger `note-rebuild` `phase_nr_1_ear_kinds`):** the calibration's rerun passed, with every content check reported. Then the ear page's item picker found no single-note and no let-ring item: the transcriber marks nearly every note bent and cuts held notes short. The single-note item is now read from GOAT's annotation. No item meets the let-ring bar, so its card takes the nearest item, labelled as not filled. The 13 cards stay.
         - **The redo's transcription and build (2026-11-23; zero renders; [plan](note-rebuild-plan.md) section 12o, ledger `note-rebuild` `phase_nr_1_redo_install`, `phase_nr_1_redo_notes`, `preset-ladder` `phase_scratch_notes_dry`):** the 47 parts and the 8 ear items are transcribed and rebuilt as dry guitars, with nothing refused, since every automatic check is now a report. The reports are poor: the note-matching check fails every part, and on about two thirds of them the rebuild falls silent too often while the guitar plays. That is why the user's 13-card listening page is the guard. The build is hashed; the clips and the page come next.
         - **The redo's ear page heard: notes split and added (2026-11-23; [plan](note-rebuild-plan.md) section 12p, ledger `note-rebuild` `phase_nr_1_redo_ear`, `phase_nr_1_redo_bad_di`):** the user heard 13 cards. On 7 the rebuilt guitar plays different notes: bends, hammer-ons, pull-offs and a slide each split into separate notes, chords harder, a few extra high notes. The search row stops before it starts; one declared fix is allowed, and the notes match the fix target already recorded (merge re-found held notes, gate spurious bends). The user also ruled one development DI out ("Bad DI, don't use it"); it is in none of the row's parts, and its exclusion from every later read is drafted for review.
         - **The ruled-out DI leaves every later read (2026-11-24; zero renders; [plan](note-rebuild-plan.md) section 12p, ledger `note-rebuild` `phase_nr_1_redo_item5_out`):** the exclusion is coded for the redo and for the note transcriber track alike. The records already made stay as they are, and later reads use 26 development clips instead of 27, with every bar's meaning stated. The note transcriber's read waits for this.
         - **No fix cap (2026-11-24, the user's word; [plan](note-rebuild-plan.md) 12h, ledger `note-rebuild` `phase_nr_1_redo_no_caps`):** "No made up or random thresholds/limits". The one-fix limit and its stop are gone. Each fixed rebuild gets its own listening page and verdict, and the work goes as far as the fixes take it.
         - **The rebuild's fixes declared, with the bars turned into reports (2026-11-24; zero renders; [plan](note-rebuild-plan.md) 12q, ledger `note-rebuild` `phase_nr_1_redo_fixes`):** the transcriber's bends read a third of a semitone sharp on every note, so the rebuilt guitar has been about 27 cents sharp all along. Removing that baseline brings it closer to the real DI; the first tries at joining split notes and glides move it farther, so they are not kept as defined. The automatic checks become reports, and the ear verdict becomes a label beside the search.
         - **Three fixes that use the second transcriber, declared before their distances are read (2026-11-24; zero renders; [plan](note-rebuild-plan.md) 12r, ledger `note-rebuild` `phase_nr_1_redo_fixes_ms`):** joining a split note only where the second transcriber hears no new attack, dropping harmonic ghosts, and a hybrid that keeps only the notes both transcribers hear except in dense passages. Each is measured alone before anything is combined.
         - **Build 2 frozen and on the second page (2026-11-24; [plan](note-rebuild-plan.md) 12s, ledger `note-rebuild` `phase_nr_1_redo_b2`):** the tuning fix goes into a second rebuild, and the user hears it on a new page. On the held-out ear items it is closer to the real guitar. Loudness weighting was dropped: it added nothing there. The fix for high ghost notes waits, because it also removed real power-chord octaves. The dry-guitar distance cannot judge extra notes on real DIs, so for those the user's ear and note counts decide.
         - **Bend chains declared (2026-11-24; zero renders until build 3's clips; [plan](note-rebuild-plan.md) 12t, ledger `note-rebuild` `phase_nr_1_redo_fix_bend`):** on build 2's page the user heard a bend played with a second note come back flattened and split into separate notes. The transcriber hears a bent string as a run of semitone notes, and the rebuild re-plucks each one. The fix stitches such a run back into one bent note where the notes' pitches meet, and stops a nearby note from cancelling that bend. Made-up bend lists decide it; bend-free lists and real chord and scale recordings check it does no harm. If it is kept, a third rebuild goes to a listening page and then to the search, read against build 2. Nothing of it merges before build 1's search has started.
         - **Bend chains frozen for build 3 (2026-11-24; zero renders; [plan](note-rebuild-plan.md) 12t, ledger `note-rebuild` `phase_nr_1_redo_fix_bend_frozen`):** on the made-up bend lists the transcriber splits every bend, and the stitch removes most of the wrong notes (5.1 fewer per list, 90% interval 2.4 to 7.7) without harming bend-free lists or real chord and scale recordings. It goes into the third rebuild. Whether a nearby note should still be allowed to cancel a stitched bend is not settled by these measures, so the listening page also hears a version that keeps those bends, and the user's ear decides.
         - **Build 3 searched (2026-11-25; 6,976 renders; [plan](note-rebuild-plan.md) 12t Phase 7, ledger `preset-ladder` `phase_scratch_notes_answers_b3`):** build 3 changes the rebuilt guitar on 26 of 47 parts. Those 26 were searched again, and the other 21 reuse build 2's search unchanged. No part refused. Its score against build 2 comes next, read while build 3's listening page is still unanswered.
         - **Build 3 read against build 2 (2026-11-25; 940 renders; [plan](note-rebuild-plan.md) 12t Phase 7, ledger `preset-ladder` `phase_scratch_notes_read_b3`, `phase_scratch_notes_pair_b3`):** by the score, the bend fix leaves the search's answers level with build 2's, and the shrunk preset reads slightly farther. On all parts the difference is +0.019 [−0.000, +0.039], level and not readable by the score, as expected beforehand. On the 26 parts it changed it is +0.031 [−0.001, +0.063]. The shrunk preset leans slightly toward build 2, at +0.052 [+0.024, +0.080] on the changed parts, which is undecided. Whether the fix stays rests on build 3's listening page, which is still unanswered.
         - **The window count W0 declared (2026-11-21, from Plan 2 of the draft plans after R-alone, approved for W0 only with changes by an independent review, on the user's answers; CPU only, zero renders; [plan](window-count-plan.md), ledger `preset-ladder` `phase_wc`):** how often does a song offer a 10-s window where the requested guitar part plays and no other guitar does (strictly: none in any frame, acoustic guitars and doubles counted as other guitars)? Counted by truth on the part locator's 36 songs outside every held set and on 67 MedleyDB songs (set 6, its use declared; the held bands left out of both sets, here the panel's MedleyDB bands), each alone and pooled, by band. The user's lines: most songs (W-wide, lower end at 0.5 or above), few (W-rare, upper end at 0.2 or below), or a share (W-some). Descriptive: it cannot stop the route (about 31% of the locator's songs have one guitar part), and multitracks of small bands probably overstate what released records offer. Exposure is not counted (no mix-level stems on disk), the dose stage is dropped, and the detector that would find such windows from the mix is held for its own review. It changes nothing in the product. Not run.
         - **The window count W0 run (2026-11-21; 77 s of CPU, zero renders; audited; [results](window-count-results.md)):** by truth, about a third to a half of songs offer a 10-s window where the requested guitar plays and no other guitar does: 0.454 [0.359, 0.550] pooled (W-some), but the two sets differ: the development multitracks 0.248 [0.099, 0.396], MedleyDB 0.560 [0.443, 0.676]; with each set weighing half 0.404. The gap comes partly from how many songs have a single guitar (0.11 to 0.15 of the 0.31), and partly because the development multitracks' multi-guitar songs read lower (0.115 against 0.352, post hoc). In scope (clean or crunch) the development multitracks read 0.381; heavy parts in multi-guitar songs none; leads 0.109. Where other guitars play, an offering part gives one to three 10-s sections on the development multitracks (median 28 s alone) and several in MedleyDB (median 103 s; pooled 65 s), post hoc. By the readings beside, about 35–45% of songs offer a window, so most do not; removing the other guitars stays the key lever. The scoped route is a branch beside today's path, not the main path; finding such windows from the mix (W1) waits for the user's go and its own review. Raw multitracks probably overstate what released records offer. It changes nothing in the product.
         - **The real-song exam declared (2026-11-17, Step 1 of the 2026-11-16 review's plan; at most about 1,240 renders; [plan](real-song-exam-plan.md), ledger `phase_exam`):** the shipped model path run once on V-real's released mixes, its one preset scored through each part's own DI against the real amp track. Primary M − R (the model path against generate's research preset, from a blinded headless run), with S, Step 2's constants, the stored label and the path's stages beside, and a blind page. A declared baseline: nothing is adopted from it; V-real is read once more.
         - **The real-song exam run (2026-11-17, 1,052 plugin renders (526 kept), 41 separations, 10 research runs, audited; [results](real-song-exam-results.md)):** by the score, the shipped model path ties research on V-real's released mixes: M − R −0.019 [−0.126, +0.088], undecided (half-width 0.107, 7 bands), so no product change and this is the baseline for later candidates. Research here left every preset at its dry start (R is S on R's amp on 8 of 10 units), so M − R mostly compares the model with a factory preset: M's settings read +0.062 worse than S on M's amp (undecided), its amp pick reads no better than a random amp but is undecided (M − M3's mean −0.005 [−0.066, +0.056], anything from about the oracle's gain to a small loss; it neither confirms nor overturns F81/F83, and the amp pick does not change), and the stored labels stay far ahead (L − S −0.192, 7 of 7 bands; M − L +0.231, not declared). (M − S)/(L − S) −0.21 [−0.78, +0.29] rules out the model recovering more than about 30% of the headroom. The blind page is built and published privately to the user, with L over R declared first as its positive control; the ear read follows the sitting.
         - **The real-song exam's ear read (sat 2026-11-17, scored once 2026-11-18, audited; [results](real-song-exam-results.md#the-ear-read-sat-2026-11-17-scored-once-2026-11-18-audited)):** the positive control was not heard (L over R 0.607 [0.321, 0.857], one listener, 9 units), so M over R (0.679 [0.464, 0.893]) reads "not known by ear: the page had no power here", not "no difference", and C-pick over R (0.714 [0.464, 0.964]) puts Step 3 at S3-nopower: nothing concluded, nothing ships. The page played guitar only beside the true amp track, so song context is ruled out; it can't separate too little power (post hoc: a true 75% L preference clears only about 38% of the time), a noisy listen (repeats agree on 7 of 12 pairs) and a J0 advantage for L that is partly inaudible. Not a failure of the score, and not a reason to drop the ear route; the next ear check needs more units, repeats and a control sized to clear.
         - **The ladder's ear check declared (2026-11-17, after two review rounds; [plan](ladder-ear-plan.md), ledger `preset-ladder` `phase_lear`):** does the score J0 agree with the ear at the gaps today's decisions rest on? On the ladder's held-out parts, guitar only, five blind presets a card against the recorded guitar: S, the label-centre preset Cen, the model's answer on the product's stem, the re-centred answer and the search label, ties allowed. 22 cards in 22 clusters over GOAT, BKS, the panel and cap1, clean and mild crunch, with a second set (21 cards) rendered and held for one pooled second sitting if the first can't tell. A coded outcome: (a) the ear hears Cen over S and the label over Cen and not the model above Cen, so the three reads at gaps of about 0.1 and over stand (not those under 0.05); (b) the ear inverts a decided row, or firmly hears the model above Cen; (c) not known. 570 renders, one sitting of about 20 to 30 minutes, after the exam page.
         - **The ladder's ear check run (2026-11-18 to 19, 570 renders, one sitting of 24 items, audited; [results](ladder-ear-results.md)):** by ear the score's large-gap reads hold, outcome (a). On 21 held-out cards, guitar only against the recorded guitar, the label-centre preset Cen was heard closer than the stock start S (14 of 21, 0.71 [0.55, 0.88]), the search labels closer than Cen (0.83), and the model's preset on the product's stem not better than Cen (0.45, not known; a preference above 0.62 ruled out). The score orders the pairs the listener heard as different the listener's way 86% of the time (labels out), and it adds over a fixed order of preset types. But under a score gap of 0.05 the ear ties most pairs and agrees with the score only at about chance, so the next decisions (Steps 5 and 6, the separator ceiling) aren't backed by this page. Post hoc, Cen over S rests on crunch (11 of 11; clean 3 for Cen, 5 for S), so Cen as a start is supported for crunch, not for clean. One card's recording had vocal bleed and is excluded; effects stay outside the read.
         - **C4 declared (2026-11-11, about 216 renders):** the adopted model (R-all, held as C3-cabS), FTm and S, ranked blind against the record (ties allowed) on batch 3's 18 trusted units, after their lag pass; the adopted model over FTm decides; below FTm or S goes to the user (PR #422's conflict rule).
         - **C3c run (F79, 2026-11-11, 37 min of MPS, zero renders, audited):** the amp head on the amp that suits C3's answer doesn't beat always-sw50r (+0.031, undecided); a cost-target probe on the input the model reads finds nothing (an earlier run on the clean amp track read −0.018 on GOAT, a flaw). By the declared stop rule, learning the amp from the audio stops on that input, the guitar in its backing (corrected 2026-11-13: no separator); untested on the product's X-LANCE stem. The library-DI comparison and three presets go to the user.
         - **C2r and C3r run (F77, 2026-11-11, 36,948 + 3,840 renders, 2 h 9 min of MPS, audited):** C2r's labels beat their starts (cap1 −0.179, n12 −0.356, panel −0.073 undecided; 14 of 26 library DI files dropped by the user's DI check). C3r: R-all − R-ctl −0.059 [−0.078, −0.040] on the deciding pool, decided on every deciding set; part of it R-ctl's early stop (its E was chosen on sets it never trains on; where the arms' E match, about −0.04); R-all − C3 level. By the declared rule R-all replaces C3 as the adopted model; C4 can reverse it.
         - **C3s run (F78, 2026-11-11, 81 min of MPS, 2,810 renders, audited):** the split loss improves the core by −0.019 (decided) but the adopted configuration by −0.008 (undecided); not adopted, the next retrain's candidate.
         - **C3b stage 2 run (F76, 2026-11-11, 5,640 renders, audited):** by the score C3b's full answer is level with C3's (−0.009 pooled; settings alone +0.001), just worse on BKS clean (+0.015), so it went to the user, who kept C3's pick. With the model's own settings, choosing the amp per recording on its search half beats always-sw50r by −0.093 on both GOAT and BKS and both classes; the stored labels' amp reads worse than the sw50r (+0.033).
         - **C3c declared (2026-11-11, the user's "Yes, try it"; about 40 min of MPS, zero renders):** C3's recipe with the amp head trained on the amp that suits C3's own answer (stage 2's per-amp renders, GOAT 214 and BKS 40); its pick read on C3's own renders; "learns" if it beats always-sw50r. The review session investigates the amp choice more widely on the user's ask.
         - **C3i run (F75, 2026-11-11, 72 min of MPS, 1,408 renders, audited):** by the score both causes cost C3's core: C2's core labels alone +0.028 [+0.016, +0.040] worse than FTm's on GOAT (BKS −0.010, undecided), C3's wider objective +0.007 [+0.001, +0.013] pooled; reading "both". The adopted C3 stands.
         - **C3s declared (2026-11-11, about 72 min of MPS and 2,800 renders, after C3r's training):** C3i's one (b) follow-up, C3's recipe with the core's share of the loss restored (the core's terms exactly C3i's, the added controls' own term beside); C3s-cabS − C3-cabS decides, adopted for later steps only if shown better and worse nowhere.
         - **C3b stage 1 run (F74, 2026-11-11, 39 min of MPS, zero renders, audited):** by the score the trained amp pick beats W's by −0.027 [−0.042, −0.011] pooled ("learns") and reads −0.047 against blind. But it picks the sw50r on 218 of 254 units, and always picking the sw50r reads the same (+0.002, undecided): it learned the labels' commonest amp, not each recording's; its other picks read worse than the sw50r. W's own head is near a coin toss. On the labels, picking per recording is worth −0.025 on GOAT's clean units (shown) and nothing on crunch; on C3's own BKS answers it is worth about −0.09 on both classes and the stored labels don't point to it (their amp reads worse than the sw50r), so the next amp route is weighed on stage 2's rows.
         - **C3b stage 2 declared (2026-11-11, 5,640 renders, after the C3i read):** C3b's full answer (its pick and settings) against the adopted C3's (W's pick, C3-cabS's settings), on all three amps on BKS and GOAT; split into the pick alone and the settings alone; adopted only if neither the full answer nor its settings is shown worse, with clean read apart (to the user if clean is worse); C3-cabS's GOAT renders first as a canary; beside, the per-recording headroom on the models' own answers and whether the labels point to it. Launched 17:43.
         - **C2b (declared 2026-11-10; `learn/full_controls_c2b.py`):** amp choice on GOAT. The stored labels' own `K.space` main stage on each labelled unit's two other amps (428 records, at most 22,684 renders, after C3's read); the unit's amp is the argmin over its three like-for-like labels; read at zero renders against a blind choice. No training: the amp head on real rows is C3b's.
         - **C3 to C5:** FT2 retrained with per-record masks (the effect switches' treatment declared first); a blind page with ties allowed; and the heavy clean-up re-tested on the full model. Since 2026-11-10 renders and training launch without waiting for the user's approval; the user is told what runs.
       - **The centre read's code is merged (2026-11-05),** waiting on the scope page; the capture training is an undeclared draft in the [plan](pipeline-fix-plan.md).
       - **Next (2026-11-03, after L0):** the approved real-amp recordings, scored with J0, and, as the user chose, the per-recording reading, with FT's
         recipe as the base (chosen on read 2, BKS −0.055; on V-real FT is not shown different from D_fix): many more real-amp labelled recordings (captures on verified DIs, as GOAT) and a fresh,
         larger real-song test (V-real-11 is ±0.07 and now read for two candidates). Domain work and community
         presets stay open.
       - **TONE3000 downloads: approved by the user (2026-11-01)**, after the [real-amp
         research](research/real-amp-chains-2026-11.md). TONE3000's own terms still apply: the site Terms forbid
         scripted or systematic download of large quantities, and any download of a substantial portion; the API
         Terms forbid bulk download, scraping, mirroring or caching the catalogue. So downloads go through routes
         they allow: research access TONE3000 grants on request, or downloads a person makes by hand, at a normal
         browsing pace and well short of a substantial portion of the catalogue (the terms set no number; the user
         checks the limit). The account and any request to TONE3000 are the user's. Downloaded `.nam` files stay out
         of git: the repo is public and redistribution is forbidden (the T3K licence allows publishing renders). The
         report's first choice (not yet a plan): `amp-cab` NAM packs whose description names a mic; if too few store
         their input level, the level is fixed by a declared rule.
       - **TONE3000 first batch (2026-11-04):** the user chose the official API for this batch ("Go with API, use the
         official tones API"), in place of hand downloads. That route sits outside the two above, and the terms question
         on it is the user's: the API Terms forbid bulk download, scraping, mirroring or caching the catalogue, and
         keeping the files may count as that cache. The fetch took only 50 named captures from 31 packs, with a
         publishable key that the user is deleting. Any later batch needs the user's yes on this route again and a new
         key. The files sit outside the repo. All 50 are T3K-licensed `amp-cab` picks at 48 kHz (3 files store
         `gear_type` `amp`, though their packs name a mic), and all load and play: 47 A2 and 3 A1 Standard, 39 with a
         stored input level. Open for L1's declaration: the stored loudness and gain do not match the NAM calculation
         together on any of these files (loudness off by a median 4.6 dB), though they do on the NAM engine's A2 and
         WaveNet example models, so they are not used; and the DI's reference level, where 12 dBu (the first default)
         leans hot but is undecided, and 5 files store negative levels.
   - **Pipeline review (2026-10-30, zero renders; [record](ml-pipeline-review.md), checks `learn/pipeline_review.py`).**
     At the user's request, the direct model's whole process is listed as 38 small steps. Each step has its code, a
     status, its evidence, a fix and a test.
     - **The failure chain, each link measured:**
       - On held-out sections of its own training songs, D_F5 reads 5 of 85 knobs (about chance), 14 of 28
         switches weakly (AUC at most 0.67) and the amp slightly (step 29).
       - With so little read, the readout scores about as well as the training average, or worse: the pull, and
         the 0.5 switch cut that flips pedals (steps 26–27).
       - That average leans worse than S on V-real: +0.092 [−0.029, +0.213], undecided, 9 of 11 parts worse,
         recomputed (step 37).
       - So "never beats S" is what steps 29, 26–27 and 36 together predict.
     - **Leading suspects for step 29:**
       - The stem holds every guitar in the mix: the target a median 6.2 dB under, alone in 78 of 3,033 examples.
         On V-real, Wickerman ElecGtr2 and ElecGtr3 give byte-identical inputs (steps 16, 32).
       - Very little training: 430–1,204 steps (step 22).
       - Labels for inaudible and stereo-only controls (steps 8, 11).
       - DT doubles rendered with different drive switches (34–35%; step 12).
     - **New measurement caveats:**
       - S was chosen with the same judge on choice sets that hold 8 of V-real's 11 clips, including all 6 crunch
         clips; both start rules are re-derived exactly from stored distances (step 36).
       - On V-real-10's own parts the true-DI search reaches −0.137 shrunk and −0.192 at its best, not the −0.293
         measured on other parts (step 38).
     - **Proposed** (*2026-10-31: run under the [pipeline fix plan](pipeline-fix-plan.md); P7 dropped, its question
       answered by fixing the doubles*):
       - P5: re-pick S without V-real's clips;
       - P6: flip the class input;
       - P7: drive AUC with and without doubles;
       - P1: a memorise check;
       - P2: a model on the clean target renders, then one harder input at a time, read by knob and by sound;
       - P3: fall back to S instead of the average;
       - P4: real amp tracks as input.
   - **The clean/crunch pool is built and its first model read (2026-10-30)** ([plan](clean-crunch-pool-plan.md)):
     - The pool: 294 song sections from 33 target DIs in 9 bands (50 DIs passed the checks; 93 clean, 201 crunch;
       heavy 2%), after the data-checks audit (amendment 1, PR #329) and the user's decisions and ear pages 13–15
       (amendment 2, PR #332). D_F5bk (the
       backing fix alone, 2026-10-29) read undecided.
     - D_CC, trained on it, reads +0.090 [−0.011, +0.191] against D_F5 on V-real-11 (positive is worse; 1 band
       better, 6 worse): undecided, leaning worse. Clean +0.015, crunch +0.120. Part-weighted (descriptive) +0.090
       [+0.006, +0.175], 9 of 11 parts worse, which supports "leaning worse". It also trails D_core5, S and D_F5's
       constant (descriptive). Audited: no bug. Most of the loss (post hoc, descriptive): both drives off in all 14
       pr12-crunch directions, where D_F5 had drive2 on in 12, and one part (femme ElecGtr5) gives +0.363.
     - D_CC's follow-ups read (2026-10-30, audited; ledger `amendment_4_outcome`, 165 renders): both seeds'
       answers turn those drives off (answers only, not rendered; not the early-stopped seed alone). The sound rows
       are of D_CC's pooled answer: with its pedals at S, D_CC gains −0.076 [−0.142, −0.011]
       (all 7 bands) and is about even with D_F5 (pedals at S both: +0.015 [−0.028, +0.057], undecided), so the
       loss is mostly its pedal answers: drive2 sits near chance (probability 0.42–0.50; on in 52.7% of the
       labels) and a 0.5 readout turns it off. D_CC is worse than its own pool's constant, +0.103 [+0.051, +0.155]
       in all 7 bands (descriptive): on V-real the model does not yet beat a constant.
     - Confounds: fewer examples than D_F5 (2,699 + 334 against 3,467 + 722), a small early-stopping set, and
       recorded amp-track stand-ins in 44% of the examples.
     - Step 4's page sent (2026-10-30, audited): 25 items on clean/crunch mixes, 266 renders. 13 of the 25 items
       come from one song. Its answers came the same day (audited; ledger `amendment_3_answers`): no pair heard as
       clearly different, the four anchors included, so the page does not place tau by ear. A drive-pedal page
       with an instant A/B switch (ledger `amendment_5`) was rendered, audited and sent 2026-10-30
       (`amendment_5_outcome`: 96 renders, 17 items, about 8 min; its in-mix answers are not being asked for, the
       guitar-only answers replace them); its checks, step 4's loudest
       reverb and spring pairs, take the place of the replay of three items, which the author dropped (reported to
       the user 2026-10-30); step 4's item 4 (900215, the runaway delay) is not re-used, being a dirty (runaway)
       example. Its delay anchor is a runaway delay (a steady whine), and a zero-render scan found such targets in
       about 2% of both pools (D_CC 64 of 3,033, D_F5 87 of 4,189); excluded from the next build (F20's runaway
       check, to be declared and reviewed in the re-plan).
     - The user then asked for the guitar alone (2026-10-30: "The mixes make it harder to distinguish, please only
       the guitars if possible", then "Same for the previous effects listening page"): guitar-only versions of the
       drive page (17 items) and step 4's page (25 items, its runaway item 4 replaced by the loudest non-runaway
       delay pair, 803054) are declared (ledger `amendment_6`, zero renders, `learn/cc_solo_pages.py`); the drive
       page's in-mix version is not needed now. Both were built, audited and sent the same day
       (`clean-crunch-pool-dcc` `amendment_6_outcome`). Their answers came the same day (audited;
       `amendment_6_answers`): catches 8 of 8 right and 5 of 6 checks heard, so the format works on the guitar
       alone; 25 of the 26 pairs near tau were mostly not heard (the one heard is a tremolo below tau); mostly only
       the loudest pairs are. The listener noted that items with several effects are "harder to answer" (33 of 34
       pairs have another effect on in both clips, by design: the context the labels need).
     - *Superseded 2026-10-31 by the [pipeline fix plan](pipeline-fix-plan.md), which folds F20's draft in.* Next: F20's re-plan on this pool, for the user's yes, with two new questions: how near-chance switches are
       read out, and the model beating its constant. Forkupines Sugar Faith ElecGtr8's DI, 129.83 ms ahead of its
       amp track, joins that build from a delayed copy if the alignment check on the copy reads about 0 ms
       (`amendment_4` (c); it runs within that build, since it changes the verdicts). The size-matched top-up
       (about 1,470 more examples, about 6.7k renders, about 3 h) stays unplanned.
   - **Learning every control is not yet shown to help.** T3's F5 gate, D_F5 (every control learned) − D_core5 (today's 25
     controls), reads +0.079 [−0.065, +0.224] on V-real-11 (7 bands): not shown. The user said yes to F20 (2026-10-27);
     (b) read 2026-10-28 (the stock stem stays F20's input). F20 is re-planned on the clean/crunch
     pool; step 4, the D_CC follow-ups and the guitar-only pages' answers (`amendment_6_answers`) are in, and the
     re-plan comes next, for the user's yes.
   - **R1 (post hoc, descriptive, audited):** D_F5 with its 96 unreadable heads written at S still reads +0.062
     [−0.080, +0.204] against D_core5 (4 of 7 bands better; crunch −0.013). The delay, the one time effect still read
     (AUC 0.557, lower bound 0.505), stays on in 29 of 66 directions, and Colour Me Red ElecGtr03 drives the result
     again: +0.846 against D_core5 (+0.949 against D_F5 with time effects at S, the better evidence that delay is the cause). "Delay is the cause" is the best fit, not proven: no render isolates it. The user allowed R1 as
     a measurement only; writing S for unreadable controls is not adopted as the method.
   - **Where the tone is lost** ([tone probe](tone-info-probe.md), zero renders): a linear probe reads 86 of 116
     heads from the target render, 30 from the self-built mix and 20 from the X-LANCE stem. The separator does not
     recover what the mix masks: a 66-head gap. Level does not explain it, and finer features or the DI add nothing.
   - **Data:** the clean/crunch shortage is nearly unchanged (an F20 pool about 96.2–96.3% high gain with "unknown"
     left out, 96.6–96.7% counting it as high gain).

   **Next, in order (2026-10-27; cheapest decisive first).** Replaces the earlier lists below for what comes next.
   - (a0) **A zero-cost check first:** the tone probe's linear probe on the mix plus the stem (minutes, no training,
     no renders), to see whether the stem adds anything to the mix. *Done 2026-10-27 (#309, post hoc, reviewed): the
     mix plus the stem reads 24 of 116 against the mix alone's 30 (the stem 20); it reads 3 heads the mix does not,
     about chance, and the mix is reliably better on 11 heads against 3. So (a)'s model is fed the mix
     ([addition](tone-info-probe.md#addition-mix-plus-stem-f-declared-2026-10-27-post-hoc-before-it-is-computed)).*
   - (a) **A mix-aware input.** Train the every-control model on the mix's features (the stem adds nothing to a
     linear reader, per (a0)) instead of the stem alone. No new training renders: F5's stored mixes, targets and labels. Read first on FS5's
     readability (R0's rule, zero renders; D_F5 reads 20 of 116), then on V-real (about 99 renders per arm, as R1) only
     if it helps. Declared and reviewed before it runs. Training is about F5's size (its 4 runs took 37 min of MPS), so it
     needs the user's yes (training longer than minutes). *Declared 2026-10-27
     ([D_F5mix](trusted-data-t0-design.md#d_f5mix-the-every-control-model-fed-the-mix-roadmap-step-a-declared-2026-10-27-nothing-run),
     ledger amendment 3; revised after its review). D_F5mix against a D_F5-noaug arm
     (the stem unaugmented, so only the input differs); 4 runs, about 30–55 min of MPS; zero renders to the FS5 read,
     then 165 on V-real (no stop rule). It reads the frozen V-real-11 under a drift check instead of T0's lists hash.
     The pilot's prior leans against the mix (D_mix − D_stem +0.022, reliably worse).* *Ran 2026-10-27 after the
     user's yes ([outcome](trusted-data-t0-design.md#d_f5mix-outcome-2026-10-27-165-renders-audited), audited): the
     mix input is not shown better and leans worse, D_F5mix − D_F5-noaug +0.059 [−0.012, +0.130] (crunch +0.091). On
     FS5 it reads 22 of 116 heads (the stem 20), the delay's knobs among the 7 it reads better (the stem 13). On real
     songs it rarely turns the second drive pedal on (4 of 66 directions against 19), the best fit for the lean, not
     proven. The stem stays; (b) is read as planned. The free pooling check: D_F5mix reads 4 of 19 time-effect heads,
     the linear probe 5 from the mix.*
   - (b) **Fine-tune X-LANCE gtr_mss** on our self-built mixes against their known target renders (stored; no new
     renders to train). Allowed under the user's rule ("no new separators; fine-tuning OK"). The user said yes
     (2026-10-27); declared and in review before it runs. Rough cost, to be sized in its declaration: up to about 11 h of MPS for
     the fine-tune (a bound borrowed from the separation plan's Mega-53 head fine-tune, so rough for X-LANCE), about
     4–6 h to re-separate F5's about 4.2k examples and FS5 (T2's separations ran about 6k in 5–8 h), and about 40 min
     to retrain D. Read like (a): FS5 first, then V-real (no stop rule). *Approved by the user 2026-10-27 ("Yes for
     all"); declared the same day
     ([D_F5ft](trusted-data-t0-design.md#d_f5ft-the-every-control-model-fed-the-fine-tuned-stem-roadmap-step-b-declared-2026-10-27-nothing-run),
     ledger amendment 4); (a) has run, which it is read against. Following the [effect-detection
     research](research/effect-detection-2026-10.md): trained on the stored wet target renders as they sit in each
     rebuilt mix (zero renders), mono duplicated; the MPS gate first, with the STFTs, then the loss, then everything
     moved to the CPU as fallbacks. Cross-fitted by band (2 + 2; F5 and FS5 are 4 songs), so every stem D trains on or
     is read on comes from a model that never trained on its song; FS5 and V-real never train or choose. Stops on
     its validation curve (within-song: held-out sections of its own bands; no 0.1 dB gain for 1,000 steps) or at
     the approved 5.5 h per fold. Then about 4,200 re-separations (about 3–5 h), D_F5ft
     (D_F5-noaug with the new stem, 2 runs), and the readout: the stems' SNR, R0 on FS5, the tone probe on the new
     stems, and V-real (99 renders, no stop rule), D_F5ft − D_F5-noaug primary. About 5–16 h in all.* *Ran
     2026-10-27 10:06 to 2026-10-28 00:38 (the gate fix, PR #316, first). The gate chose the CPU: MPS failed the gradient check; MPS with
     the STFTs on the CPU passed it but peaked at 21.3 GB at the training batch, over the 20 GB cap; on the CPU 43 s a
     step (peak 18.9 GB), so each fold ran to its approved 457 steps. Validation (within-song, SNR to the wet target): fold 0 −8.24 dB stock → −0.57 dB, fold 1
     −2.81 → −0.45 dB, both best at step 250 and slightly worse by 457 (−0.86, −1.04), so step 250 is kept.* *Outcome
     ([D_F5ft outcome](trusted-data-t0-design.md#d_f5ft-outcome-2026-10-28-99-renders-audited), audited): primary
     D_F5ft − D_F5-noaug +0.078 [−0.025, +0.181] on V-real, not shown, leans worse. The audit found that the
     fine-tune learned to turn its output down rather than to separate: a silent output scores 0 dB on that SNR, both
     folds' best stayed below it, and the new stems sit about 12 dB under the target guitar (median −33 LUFS), so the
     +5.2 dB over the stock stem on FS5 is not a separation gain; on V-real the new stems are worse than stock in SI-SDR
     in 9 of 11 parts. The tone probe reads 22 heads from them (stock 20, mix 30). One D seed kept its epoch-0 weights; it does
     not explain the result. The fine-tuned stem is not adopted; F20 keeps the stock stem. The route is not judged: one
     short CPU run, under an L1 loss that likely rewards shrinking (best fit, not proven). Fixes, each needing a declaration and the user's yes: a
     scale-invariant loss, a target the mix identifies, MPS under the cap for many more steps.*
   - (c) **Audibility-aware labels for the time effects.** The probe's audibility split: from the stem, the delay's
     AUC rises from 0.62 to 0.73 on its loudest third, while reverb, tremolo and the springs stay weak even at their
     loudest. So a time effect's label should reflect how audible it is, not only its switch. Measuring audibility
     takes renders (below); a retrain to read it (about F5's size, so it needs the user's yes too). *Research delivered 2026-10-27
     ([effect detection](research/effect-detection-2026-10.md), #311; not a plan): masking by the backing, not faint
     labels, is the main loss. Audibility is measured in the mix, A_e = |log(J(r_off, m) / J(r_on, m))| against the
     stored mix, so it is not zero renders: about 1,000 for an FS5 test (up to 200 "on" examples per effect rendered
     off), thousands for all of F5. Its ranking puts (b) first; a free check rides on (a): D_F5mix's time-effect row
     against the probe's mix row (5 of 19). How the label is used needs the user's ruling (open decisions below).*
     *The measurement, approved by the user 2026-10-27 ("Yes for all") and declared the same day
     ([design](trusted-data-t0-design.md#audibility-in-the-mix-the-measurement-roadmap-step-c-declared-2026-10-27-nothing-run),
     ledger amendment 5). A_e for up to 200 "on" FS5 examples per effect (824 effect-off renders on 483
     examples, plus 36 repeats and 36 priming: 896), the tone probe's switches re-read by A_e thirds and against τ,
     and a blind listening page to check τ (0.005 log) by ear. Descriptive: the relabel and its retrain wait for the
     user's three rulings and get their own declaration.* *Ran 2026-10-27 09:44–09:57 (896 renders); the audit found
     A_e contaminated by the plugin, not the code: Morgan's tremolo, tape delay and rack reverb run on across renders
     in one process, so r_off and the stored r_on sat at different points of their cycles (2 of 36 repeats matched; the
     floor's median 0.0017 and 90th percentile 0.0156 straddle τ). The page is not sent. Re-declared before any re-render
     ([fix](trusted-data-t0-design.md#the-first-run-and-the-fresh-process-fix-2026-10-27-after-the-first-run-before-any-re-render),
     ledger `amendment_5_fix`): every render in its own new process (a priming render with the example's own
     setting, then the one kept), r_on' and m' fresh, an exact repeat per group, all pairs redone: 2,686 renders
     (about 40–70 min with the process starts). The repeat checks r_on' only; that r_off's other running
     effects sit at the same phase assumes switching one effect off resets none of the others (it holds by render
     count; untested). **A caution for earlier results:** V-real renders several presets in one process
     per group, so a comparison with a time effect on in both answers carries phase noise from render order (noise,
     not bias); flagged, not fixed.* *Fresh run 2026-10-27 10:38–11:24 (2,686 renders, all 36 repeats bit-exact;
     [outcome](trusted-data-t0-design.md#audibility-outcome-2026-10-27-fresh-run-2686-renders-audited), audited):
     23–59% of "on" effects sit below τ in the mix (delay 0.40, reverb 0.42, tremolo 0.23, PR12 spring 0.33, SW50R
     spring 0.59). The delay reads better from the mix as A_e rises (0.57 → 0.71), but so does the target without
     backing, so effect size and masking are mixed; tremolo reads weakly at every level. A_e measures how much the
     effect moves the judge's render-to-mix score, not audibility as such (it is negative for 25–49% of pairs, a judge
     property). The doubler also runs on across renders. The ear page went to the user; the relabel waits for their
     answers and the three rulings.* *The user found that page's pairs too dense to hear (2026-10-27): FS5's mixes sit
     in 4 dense rock songs, the guitar usually 5–19 dB under the rest. A second page, zero renders (PR #319,
     reviewed): the same selection over the 53 measured pairs whose guitar is exposed (at most 6 dB under the rest,
     no vocals, at most 2 other guitars), its own key; sent the same day; a third page on clean/crunch mixes (pool
     step 4) sent 2026-10-30. Its answers (2026-10-30, ledger `amendment_3_answers`): no pair heard as clearly
     different, not even the four loudest; the page's own checks did not come out, so tau is not placed by ear
     (nothing suggests switches below it are audible, but the anchors were not heard either, so the sitting cannot
     show this); the relabel's reader is still unwritten. A fourth page, drive pedals on and off in the same
     clean/crunch mixes (ledger `clean-crunch-pool-dcc` `amendment_5`, declared 2026-10-30), plays each pair in a
     player that switches between A and B at once and re-checks step 4's loudest reverb and spring pairs there, each
     beside a catch under its title (sent 2026-10-30, 17 items; `amendment_5_outcome`; its in-mix answers are not being asked for, the guitar-only
     answers below replace them). Heard
     means "They differ". A check heard there is consistent with step 4's
     format hiding differences, not proof of it: only the checks carry those titles, it is the listener's second
     hearing of those clips, and the listener may know which items are checks. The user then asked for the guitar
     alone (2026-10-30): guitar-only versions of the drive page and of step 4's page (`amendment_6`, zero renders,
     the same items; step 4's runaway item 4 replaced) show whether each switch is audible on the guitar alone,
     each clip levelled apart: roughly an upper bound on its audibility in a song, except where the switch changes
     the guitar's balance in the mix (levelling removes it). Read against step 4's in-mix answers, masking is
     confounded with the old sequential player and a repeat hearing; only the drive page's in-mix answers (same
     player, not asked for now) would isolate it. They cannot show whether a switch is heard in a song, nor tau (the
     items were picked by in-mix A_e). Both were built, audited and sent 2026-10-30 (`clean-crunch-pool-dcc` `amendment_6_outcome`: 17 and
     25 items, the guitar alone in every clip). Their answers (2026-10-30, audited; `amendment_6_answers`): catches
     8 of 8 "same", 5 of the 6 distinct checks and anchors heard (not 802682's sw50r spring); 25 of the 26 pairs near
     tau not heard (21 same, 4 maybe; the one heard is 802350's tremolo, A_e 0.0039); all 8 spring pairs same. The
     heard pairs are the top solo-J pairs in each part, though no single solo-J cut works across effects and the edge
     over A_e rests on one item (802350). So on the guitar alone the format works; most heard pairs sit well above
     tau and one below it was heard, so, as declared, this does not place tau. F20's re-plan declares how, if at
     all, these answers are used for the audibility weight. Caveats: part 1
     was answered fast (8 of 16 answers under one 10-s loop after the previous one), repeats across the parts, small
     n. Answers on the dense page still count: an
     effect not heard there is masked there. The user's direction the same day (below) points the rulings toward an audibility weight; its exact
     form is declared and reviewed before the relabel.*
   - **Clean/crunch-led pool** ([plan](clean-crunch-pool-plan.md), approved 2026-10-28): steps 0–3 done (D_F5bk and
     D_CC read, both undecided; D_CC leans worse). Step 4's answers came 2026-10-30 (tau not placed by ear). The two
     cheap D_CC follow-ups were read 2026-10-30 (`amendment_4_outcome`: the loss is mostly the pooled answer's pedals,
     and both seeds' answers turn the drives off, not rendered; D_CC trails its own constant). The drive-pedal page
     (`amendment_5`, sent 2026-10-30: 96 renders, 17 items with an instant A/B switch; its checks take the place of
     the replay of three items, which the author dropped; step 4's runaway item 4 is not re-used) is followed, at the
     user's request, by guitar-only versions of it and of step 4's page (`amendment_6`, zero renders; sent
     2026-10-30; answered the same day, `amendment_6_answers`: the format works on the guitar alone, and pairs near
     tau are mostly not heard). Next: F20's re-plan, for the user's yes, with the ElecGtr8 shift run within its build.
   - (d) **F20:** re-planned on the clean/crunch pool. Step 4, the D_CC follow-ups and the guitar-only pages' answers (`amendment_6_answers`) are in; the re-plan comes next, for the user's yes, and declares how, if at all, those answers are used for (c)'s audibility weight. Before that: the user said yes (2026-10-27); its plan is declared after (b) reads (read 2026-10-28: the stock stem stays its input). Its value now rests on (a)/(b) and on the new data. Its declared
     fixes: redraw near-silent draws (up to 5 tries; about 16% more target renders at F5's rate); an audio runaway
     check on targets (a self-oscillating delay, about 2% of both pools), refused and redrawn (to be declared and
     reviewed in the re-plan); keep each
     core/full pair on one separation device; the switch readout and prior (since 2026-10-27 the plain readout is
     the method; an at-S read only beside it; D_CC's follow-ups add how near-chance switches are read out, since a
     0.5 readout turned D_CC's bare-majority drives off); the model beating its own constant (D_CC trails its own,
     D_F5 about equals its own); the ElecGtr8 shift and its alignment check (`amendment_4` (c)), run within the build; "unknown" DIs at most 25% of draws. Its plan must also settle
     V-real-11 against V-real-12 (keeping V-real-11 needs a code change) and rebuild the DI inventory and pool. About
     51k renders (T3's plan: about 58k renders and 32–42 h wall in all, most of it F20's).
   - Not blocked by these: every-control stage 1 (can run, not run), the real-mix test and T4 (below).

   **Open decisions for the user (2026-10-27):**
   - *Settled 2026-10-27 ("Yes for all"): F20 runs, and the training time for (a), (b) and (c)'s measurement and
     retrain is approved, each once declared and reviewed.*
   - Before T4: the decision test's data and ship rule; whether arm A gets every-control coverage; whether the
     stored C′ and step 3's D keep running under a recorded exception to the trusted rule.
   - Reopening arm B, at the decision test.
   - For (c), how an audibility measure may change the labels ([research](research/effect-detection-2026-10.md#measure-audibility-in-the-mix-not-by-the-knob)):
     counting an effect inaudible on its own as off (extends the switched-off rule, touches every-control amendment 1); weight 0
     for an effect masked in the mix (changes "the switch itself is always scored"); masking idle knobs, measured
     per knob (Tone King's tremolo speed was audible at depth 0). *The user's direction (2026-10-27, in chat):
     different presets that sound similar are "definitely possible and acceptable"; an effect that can almost not be
     heard is "almost not important"; the user would also consider adjusting the effects from the song research after the preset is generated.
     Read as: an effect's label counts in proportion to how audible it is in the mix, down to near zero when masked
     (a sliding weight unless the user prefers a hard cut; τ from the ear pages). The relabel's declaration states
     the exact form and is reviewed before it runs.*
   - Follow-ups from that direction, not yet planned: training scored by sound rather than knob by knob (V-real
     already scores by sound, so a sound-alike preset already counts as right there); and a hybrid in which the
     model sets amp, drive and EQ and the time effects come from `generate`'s song research (product session).

   **Trusted data only (the user, 2026-10-22): "use only what we can trust, no dirty tracks".**
   Measurements, training, tests and listening pages use a reviewed trusted set. Dirty tracks are
   excluded, not flagged. This supersedes the 2026-10-17 bleed decision (high-bleed parts flagged,
   a no-high-bleed row beside all parts). **The user's listening verdicts define the trusted
   set,** on the data-review pages (amp and mic tracks, suspected doubles, DIs). Rule-based
   measures (the audit's checks, #273's original-take level and bleed flags) only name candidates
   for that review ([ML plan](research/ml-plan-2026-10.md) §5). *Amended 2026-10-23 by the
   trusted-data plan (below): a measured verification fail excludes, and the ear decides the rest.*
   - **The data-quality audit** ([record](data-quality-audit.md),
     zero renders; its proposed level-matched retrain was not run, the trusted-data plan
     superseded it; in `learn/verify_tracks.py`, A5 ports its `crop_match2.py` and A6 builds on
     the bleed audit it joined):
     - separated stems carry a median 45% of their power above the matched render (other music
       plus mismatch); within each band, the most contaminated third scores worse on step 3's
       sound gate, +0.103 [+0.055, +0.156];
     - doubles of the same riff stay in the training backings, and the stored leak check misses
       them;
     - the DIs are clean, and the labels are exact renders (*2026-10-23:* "clean" meant no hum or
       clipping; sitting 1 later heard 17 of 35 crop DIs as processed, and Eggy's three DIs are out);
     - bleed sits in the live-room amp and mic tracks (Telefunken). Trial 47 (Sculptor's Request
       GTR 1) is bleed, not a wrong DI.
   - **The cleaning plan** ([PR #273](https://github.com/YoavBZ/neuraldsp-preset-generator/pull/273)):
     its recommendation is to rebuild the affected training examples without the offending backing
     tracks, rather than drop them. Dropping would cost a quarter to a half of D's margin over the
     constant from size alone. The plan was reviewed (go, with changes) and the user chose "the
     best approach"; its implementation was in progress (2026-10-22; superseded below). Order: zero-render checks; a paired R_in
     rebuild read (no training); then the pool rebuild and 2 training seeds (about 2.5 GPU h). The
     rebuild is about 4k renders and 3.6k separations, and at most about 13.8k renders and 13.4k
     separations if the live-room tracks count.
     *Since 2026-10-23:* step 0 ran, the guitar doubles were rebuilt (no training) and a
     bleed-injection test ran ([result](data-cleaning-options.md#the-bleed-injection-test-result-2026-10-23-audited));
     the user keeps only clean examples for now ([decision](data-cleaning-options.md#the-users-decision-2026-10-23)).
     Under the trusted-data plan, step 2 becomes T2's SES arm.
   - **The trusted-data plan** ([plan](trusted-data-strategy-plan.md), PR #280;
     [T0–T2 design](trusted-data-t0-design.md)), approved by the user on 2026-10-23 with its recorded
     decisions. Training and development use self-built mixes from verified DIs; V-real (stage F's
     parts that pass the checks and the ear) is the final development test; the user's ear on real
     songs is the last check. It amends three approved plans (set by the ML session; the user may
     overrule): the cleaning plan's step 2 becomes T2's SES arm, every-control stage 2D becomes T3
     (read on K and V-real; *K is empty since 2026-10-25, so T3's K read is open*, [design](trusted-data-t0-design.md#t1-waived-and-the-realism-check-moved-into-t2-2026-10-25)), and the real-mix test runs
     on V-real's parts.
     - **T0 ran on 2026-10-23** (before the ear; `verify_tracks`: calibration OK, then targets, DIs, the stem scan,
       lists and the re-read; renders only for calibration's 8 cab-off negatives, plus 6 priming).
       After two ear-queue fixes (silent windows, DI-only repeats; PR #284) and the review's rules
       (PR #286, run 2026-10-24 on this machine), the lists read before the ear: targets 0 verified, 18 pending the
       ear, 41 excluded; DIs 0 verified, 50 pending the ear, 9 excluded (every DI is heard first);
       V-real 11 parts pending the ear; no stems usable until their spot-check was heard. The user
       had the listening pages `trusted-data-ear` parts 1–4 (`learn/build_ear_page.py`, rebuilt
       2026-10-24 to the live queue, nothing to skip; the earlier parts 1–6 are kept in `old-v1/`):
       202 cards, about 55 min. Part 3 holds the 6 unheard measure DIs of V-real and knob ceiling 2's
       parts; part 4 is the stem spot-check (19 backing-track clips). K and T2 waited for the ear. The plan's review-label fix ("2 amp mics summed" where
       only the main mic plays) is in `learn/build_data_review.py`, but the built data-review pages
       are not rebuilt.
     - **The ear on T0's queue: done** ([outcome](trusted-data-t0-design.md#t0-outcome-2026-10-25)).
       The user heard all 202 cards on parts 1–4 (exports 2026-10-24 and 25), read in one `lists`
       run with the sitting-1 export; nothing was superseded, cleared or skipped. Answers: targets
       35 clean amp, 1 bleed; pairs 34 amp, 1 processed; DI windows 99 clean, 13 processed; stems
       14 clean, 5 with a guitar. The lists now read:
       - targets 17 verified, 42 excluded; DIs 46 verified, 13 excluded;
         *window re-check 2026-10-25:* 3 excluded targets failed A5/A6 only because their crop window caught
         the DI silent; on 3–5 other windows each they have no measured fail (5/5, 3/3, 5/5); 13 stay out (DI
         hum, an A1 fail on 1 of 5 windows, real faults). The 3 join only after the user's ear (re-check page
         ready) and after T2's chain ends (*it ended 2026-10-26; they await the ear*)
         ([rule](trusted-data-t0-design.md#t0-window-re-check-2026-10-25)). *Heard 2026-10-26: all 3
         passed, and 2 are verified (It Was My Fault ElecGtr1, Nosso Mundo ElecGtr03). Signs ElecGtr6
         stays pending until its DI is heard as a DI (part 8, 3 cards), so targets are 19 verified,
         1 pending, 39 excluded. Each uses only its re-check windows, and none joins V-real, knob
         ceiling 2 or the level prior
         ([outcome](trusted-data-t0-design.md#parts-5-and-6-heard-2026-10-26)).* *Part 8 heard 2026-10-26:
         its DI is clean on all 3 windows, so Signs ElecGtr6 is verified on all 5 windows; targets 20
         verified, 0 pending, 39 excluded. T3's frozen V-real-11 is unchanged; a future plan would see
         V-real-12 ([outcome](trusted-data-t0-design.md#parts-7a-7b-8-and-9-heard-2026-10-26)).*
       - V-real 10 parts in 7 bands (3 clean parts in 2 bands, 7 crunch; 3 of the 10 from one song,
         Wickerman); knob ceiling 2's 7 parts in 7 bands verified;
       - K 17 DIs in 3 bands, but T1's K uses Adam Buckley and Dark Ride only (Cnoc An Tursa not
         admitted; Kimock and Swatkins now excluded by the ear: all 4 of their DIs were heard
         processed, Hikikomori, New One, Honey, Lost & Alive);
       - training 27 DIs in 8 bands, 181 usable sections, of which only 1 is clean-class and 1 crunch
         (61% high gain, the rest unclassed);
       - stems 166 usable in 14 sessions (Split Brow's click track barred, PR #289); the 5 sessions heard with a guitar are held (Eggy Farthest
         Step and Fragments, Hikikomori, Honey, Lost & Alive).

       Let's Dance ElecGtr4 (the user, 2026-10-24): the leak is in the DI (quiet high notes), and the
       target was too distorted to judge. The target is excluded and the DI counts as not clean
       (`verified.json` still shows it heard clean in sitting 1; nothing downstream uses it). That
       leak sat at about −33 dB, so A6's −30 dB line is no guarantee. **The main finding:** the
       training pool holds almost no clean or crunch playing (1 + 1 of 181 sections), against the
       clean/crunch scope. Clean-style DIs must come from new sources (EGDB, downloaded, needs its
       DI checks and a borrowed backing; GOAT, access requested; Jen Hartswick & Nick Cassarino is
       reserved for test), an open user decision before T3 (*decided 2026-10-26: Strobe and MekaPhil*). The audit's caveats are in the
       [outcome](trusted-data-t0-design.md#t0-outcome-2026-10-25): Eggy Bloomlight's 14 stems are
       unused (no Eggy DI is verified), Renesans' stems must be settled before T2 uses its
       backings, one thin DI, leaked drums on some amp tracks, and the level prior.
     - **The review before the ear (2026-10-23;
       [record](research/program-review-2026-10-23.md)):** two multi-agent reviews (11 reviewers,
       each finding checked by a skeptic) of the trusted-data change and of the whole program.
       Fixed in code, nothing rendered: the ear's import (`lists` forgot earlier exports and ran
       without the sitting-1 export, so importing part by part would have dropped answers and
       re-admitted DIs heard processed); 'unsure' on a sampled DI counted as clean; a clean answer
       cleared a flagged window it only half covered; a DI with unheard flagged windows read
       verified; and in T1/T2, other guitars 3 dB low against the stems, same-part doubles back in
       SYN with their own tone, a refused example blocking all training, stale renders reused after
       a re-plan, and a T2 reading printed from incomplete renders. The next `lists` run recomputes
       the counts above under the fixed rules (more DIs may read pending). The rest is in the open
       decisions below.
     - **Fresh test bands, reserved** in the [ledger](dev-test-ledger.json): Jen Hartswick & Nick
       Cassarino (Telefunken, 4 songs; read once at T4, in V-real) and Blue Manic "Acomatay"
       (Cambridge, 5 DI + amp pairs; outside this plan's V-real and T4). EGDB's 240 DI clips are
       downloaded; they train only once they pass the DI checks (and, for T3, only with a borrowed
       backing the user accepts). GOAT's access was requested by the user.
     - **Metal and hard-rock training sessions (2026-10-26, user):** 13 Cambridge-MT sessions in 7 bands
       (Arcadian Alone, Daimon B ×2, Dark Illusion ×2, Inhumanity Vortex, Peppermark ×3, Serapis ×2, DGX ×2)
       are training sessions (ledger `cambridge-new-training-bands-2026-10-26`). The user: high gain may
       train, as long as too-heavy parts stay out; tests stay clean to crunch. Same intake as below: role
       first, then T0's checks and the ear (a tone card per amp track: clean, crunch, high gain or too heavy).
       V.M.GY was not downloaded (set-3 held out). T0's checks (2026-10-26; guitar tracks only, so no A6):
       D3 passes all 89 electric DIs, D2 passes 78. Most D2 fails are hum not confirmed on the rests, a
       possible miscalibration on dense low riffs (left unchanged). A5 looks miscalibrated for high gain.
       The ear pages (parts 7a and 7b, 44 cards each: 1 window per DI, 78 DI and 10 tone cards) are pending;
       `lists` reads them (`metal_verdicts`). *Heard 2026-10-26: **50 of 89 DIs admitted, every one high gain**
       (Peppermark 34, DGX 11 by the DI-only rule, Arcadian Alone 3, Dark Illusion 2). 5 sessions were heard too
       heavy and dropped whole: Daimon B "Broken Again", Dark Illusion "Evil Bones", Inhumanity Vortex, and Serapis
       ×2 (30 DIs). No tone was heard clean or crunch. Part 9 (Strobe/MekaPhil) was heard the same day: all 13 DIs
       clean and admitted, but every style question was left blank (style can't be judged from a DI). Since
       2026-10-27 (PR #306) their 11 DI-only DIs with no song tone are "unknown", out of the high-gain cap, and
       Timeless Part 2's 2 take its amp track's clean tone (applied by the `lists` re-run, 2026-10-27 01:17): the
       admitted intake DIs are 51 high gain, 11 unknown and 2 clean. The clean/crunch shortage is nearly unchanged:
       an F20 pool's sections would be about 96.2–96.3% high gain with "unknown" left out, or 96.6–96.7% counting
       "unknown" as high gain (the worst case), against 96% of today's 181; the non-high-gain sections go from 7 to
       about 15–20 ([outcome](trusted-data-t0-design.md#parts-7a-7b-8-and-9-heard-2026-10-26)).*
     - **New training bands (2026-10-25, user):** five Cambridge-MT sessions (Ember Rev, Empty
       Signifier, Goran Levi, Mòpia, Sören; 9 electric DIs, 7 with an amp or mic track) are training
       bands (ledger `cambridge-new-training-bands-2026-10-25`), aimed at the pool's missing clean and
       crunch playing. They train only after T0's checks and the ear (the inventory marks them pending
       until a verified list admits them). T0's checks (2026-10-25): D2 passes 4 of 9 (Empty Signifier
       ElecGtr2DI, Goran Levi, Mòpia ×2). Ember Rev is out for clipping, Empty Signifier ElecGtr1DI for
       hum, and Sören for gating or edits. Goran Levi's amp track is a processed copy, not a miked amp.
       Mòpia is a scope worry: D4 flags both DIs and the amp tracks read heavily driven. The user's ear
       page (part6, 16 cards) is pending. *Heard 2026-10-26: **1 new training DI from 5 bands.** Empty
       Signifier 20_ElecGtr2DI was heard clean and is admitted. Its amp track is high gain, so it
       does not ease the clean/crunch shortage. Mòpia's two DIs and Goran Levi's were heard processed
       ([outcome](trusted-data-t0-design.md#parts-5-and-6-heard-2026-10-26)).*

   **Where it stood (2026-10-19; the current state is "Where it stands, 2026-10-29" above).** Not ready to ship. Fresh full mixes (stage F, 21 parts in 12
   bands) are the yardstick; figures are against S, band-weighted, with 90% intervals.
   - **Arm A** (a search through a DI rebuilt from the separated guitar, scored against that stem)
     ([results](arm-a-mega53-results.md), amendments 2 and 3):

     | Arm | What it uses | Against S |
     |---|---|---|
     | H | the htdemucs stem, rebuilt DI | −0.028 [−0.064, +0.008] |
     | M | the Mega-53 stem, rebuilt DI | −0.046 [−0.091, −0.000] |
     | XO | the true DI, the htdemucs stem as target | +0.012 [−0.088, +0.112] |
     | YT | perfect separation: the amp track as target and rebuild source | −0.094 [−0.131, −0.057] |
     | ZT | the true DI and the true target | −0.174 [−0.232, −0.115] |

     - **The lever is separation first, then the rebuild.** Perfect separation gains −0.066
       [−0.090, −0.042] over H (11 of 12 bands). A perfect DI gains nothing while the target is a
       stem (XO), and a further −0.080 [−0.113, −0.047] once the target is clean (ZT − YT).
     - **The halfway shrink hurts when the inputs are good** (ZT's unshrunk best −0.047 [−0.070,
       −0.025] against its shrunk output; YT a tie). On today's stems it still helps, and the
       best shrink does not measurably depend on stem SNR ([zero-render check (a)](shrink-snr-judge-v3-results.md)).
   - **The direct model** (song to settings; [results](direct-existing-results.md)). Its first,
     untuned version ties S: **+0.033 [−0.053, +0.119]**. This is **not a verdict on the
     approach** (the user, 2026-10-19). It reads two inputs, the separated stem and the mix. It
     was trained on perfect stems and tested on htdemucs stems, a likely mismatch. It stays an
     active route.
   - **Listening** ([results](record-match-listening-results.md)): on 5 guitar-exposed parts the
     ear broadly agrees with the judge (Spearman mean 0.8, positive in 5 of 5), and the ceiling is
     heard as closest (4 of 5). Judge v3 agrees a little less on the same clips (0.64; [check
     (b)](shrink-snr-judge-v3-results.md)), so the default judge stays.
   - **Separation.** The user heard Mega-53 as much better on the separation samples. It also
     separates the electric guitar from a (likely) acoustic one. Both separators sometimes include
     another electric guitar ([stereo and mix check](stereo-and-mix-check-results.md)).
     **Mega-53 is now the ML default separator** (htdemucs stays selectable; the direct model's
     full build uses X-LANCE gtr_mss since 2026-10-21), and unlicensed
     open-source weights are allowed (the user, 2026-10-19; widened on 2026-10-20 to anything
     unlicensed, non-commercial or gated, see ML plan §5).
   - **Our mixes are not real mixes** ([stereo and mix check](stereo-and-mix-check-results.md)).
     The development "full mixes" are the raw tracks summed at unity, and no session has a mix or
     master. [Released mixes](mix-previews-results.md) of 10 songs and a remix of Signs (same
     takes) measure that gap: Mega-53 on the real mix loses 0.62 dB SNR against the raw track on 17
     stage F parts, half of it from per-track lag (polarity flips cost nothing in a gain-fitted
     SNR). In SNR, mastering adds little. Scores on real songs need to be lag-invariant. Stereo: with the target centred, as in
     all our sums, the mono fold loses nothing.

   **The direction: two active routes, arm A and the direct model, with better separation as the
   shared lever.** *(2026-10-23 review: no step works on separation now; it is mapped and parked at a
   +0.30 dB fine-tune cap, and the order runs trusted training data first. The items parked "until
   after the earlier steps 1–2" wait on steps that are parked too, and B2's songs went to training.)*
   *(2026-10-27: the tone probe puts separation back in front. The stem recovers none of the tone the mix hides, so
   a mix-aware input and an X-LANCE fine-tune are next, (a) and (b) above.)*
   The rebuild work (the [dose probe](dose-probe-results.md)'s full-band head) waits
   until the target is clean enough for a better rebuild to pay (XO, ZT − YT).

   **The [trusted-data plan](trusted-data-strategy-plan.md)'s order (2026-10-23), with what ran.** What comes next
   is in "Next, in order (2026-10-27)" above; items still open here are dated.
   - (a) **The user's ear on T0's queue: done 2026-10-25.** All 202 cards on `trusted-data-ear`
     parts 1–4 were heard and read in one `lists` run with the sitting-1 export (the lists are
     above, the steps in the [design](trusted-data-t0-design.md#t0-outcome-2026-10-25)).
   - (b) **T1, stem quality** (no training): build K from R_in's stored truth renders and separate
     it; read K − V_sep stem SNR, paired on the same examples and draws, with V-real's stem SNR
     beside it. The design estimates about 0.8–1.5k renders for the other guitars and about 370
     separations; the plan budgets about 3.5–5.5k renders and 1.7k separations for T0–T1. The read
     is descriptive: K cleaner than V_sep is the cleaning gain the plan expects, not a realism
     verdict, and no realism lever is coded or approved, so T1 changes nothing in T2 by itself.
     *Ran 2026-10-25 on 812 examples from Adam Buckley and Dark Ride; audited
     ([T1 audited](trusted-data-t0-design.md#t1-audited-2026-10-25)).* It read +1.63 dB on a 1-df band interval
     (section-clustered [−0.31, +3.56]); 63 examples whose other guitars could not be rendered carried about +1.2 dB,
     and near-silent renders were lifted by up to +43 dB. **No cleaning gain is established and no realism lever
     follows.** Fixed in code: a section where a session guitar plays but cannot be rendered is left out of every
     arm, a near-silent render (below −50 LUFS) refuses its example, and under 3 bands the section-clustered interval
     is primary. That rule left out all 812 T1 examples and cut T2's candidates to 3,955 in 3 bands. **The user's
     decision (2026-10-25):** an active guitar that cannot be rendered is the session's own amp track(s) after an
     automatic bleed check (under −30 dB, A6's line; no listening), else the example is left out
     ([rule 1](trusted-data-t0-design.md#rule-1-after-the-users-decision-2026-10-25): bleed read once per session from
     non-guitar tracks only; a source the estimator cannot be trusted on fails the track; more active guitars than
     the cap of 4 leave the example out). After the independent review's fixes every amp track has at least one source
     the estimator cannot resolve at −30 dB (sparse vocals, synths, effects, toms), so none is used. Dry run: T1 keeps
     0 of 812; T2 keeps 5,154 candidates in 4 bands outside early stopping (Rebuild The Evil and The Long Wait drop
     out; 109 Ale Lak candidates over the cap), so the 5k pilot is still reachable, narrowly.
     *Superseded 2026-10-25 (next sentence):* **T1 must be re-planned and re-run before T2,** because K's mixes
     change: `amp-bleed` (about 20 min CPU per session) and `plan`, zero renders; as it stands the plan holds no
     example; the user was to decide whether T1 is waived or the check changes. **T1 waived, not passed
     (2026-10-25):** this follows from the user's answer to whether T2 should run on 4 bands without amp tracks, "I
     prefer reliable data and additional/longer runs than data that can't be fully trusted". K is empty under the
     reviewed rules, and T1 gates nothing; its question moves into T2 (below; [design](trusted-data-t0-design.md#t1-waived-and-the-realism-check-moved-into-t2-2026-10-25)). With K empty, T2 reads no E on
     K (`e-on-k` has nothing to read; the T2 chain treats its failure as non-fatal), and K and the T3/T4 sound gate stay
     open until a better leakage measure, or another route, brings K back.
   - (c) **T2, the 5k pilot. *Ran 2026-10-25 to 26: a tie, SYN picked (outcome at the end of this item)*.** Started 2026-10-25 at 17:54 under PR #290's rules: 5,154 candidates in 4 bands
     (Ale Lak, Death Of A Romantic, Hollow Ground, Storm Of Particles), a pilot of 5,000, early stopping 308 in 4
     sections, no amp tracks; 5,308 target renders, 10,099 other-guitar renders plus priming, 5,308 separations.
     SES (the stored stems; the cleaning plan's step 2) against SYN
     (self-built backings of the same examples, labels and draws), 2 seeds each; primary SYN − SES
     on V-real. A tie picks the self-built set (the user, 2026-10-23). If SES reads better beyond a
     tie, the realism levers still on (mix EQ and reverb) are tried at 5k before T3 (they are not
     coded yet). Controlled bleed and studio amp tracks for the other guitars are off under the
     recorded decisions (set by the ML session). SYN-E is dropped from T2 until a clean-class DI
     source (EGDB or GOAT) passes the DI checks (user, 2026-10-24). *Power (restated 2026-10-23):* V-real has 7 bands, not the plan's 10, so a paired
     arm contrast reads about ±0.036 log d (90%), before seed noise; a tie cannot rule out a
     realism loss about the size of D's whole margin over S (−0.034). The report prints per-class,
     F-song and without-MUSDB18 rows (V-real is 2 clean bands and 5 crunch), and reads
     'incomplete' until every direction is judged and no answer was refused. *Added 2026-10-24
     (user):* the song-blind per-class constant (the step 3 gate's constant on T2's training labels)
     is one more V-real arm, about 60 renders at V-real's 10 parts (about 210 for SES, SYN and the constant with 30
     shared priming renders), read beside the primary as SES − constant, SYN −
     constant and constant − S: does a model read the song, or only the constant's pull?
     **The realism check, inside T2** (the ML session's proposal, approved after review, 2026-10-25;
     [design](trusted-data-t0-design.md#t1-waived-and-the-realism-check-moved-into-t2-2026-10-25)): the primary SYN − SES on V-real is the decisive realism test. Beside it, a T2-side stem read (zero renders,
     descriptive; *built 2026-10-25, [as built](trusted-data-t0-design.md#t2s-additions-as-built-2026-10-25)*): SYN's stems against SES's on T2's examples, with T2's target
     render as the truth for both. At best a ceiling check, since above 0 cannot tell cleaner from unrealistically easy.
     `report` now labels T1's old 812-example read superseded. *Known gap:* sections with an active guitar
     that has no usable DI or amp track are left out, so dense multi-guitar arrangements are under-represented. SYN
     short of SES on V-real is a realism signal, not a gap signal (both arms train on the same examples). The gap is
     read by two zero-cost diagnostics declared now: V-real by the number of playing guitars, for SES − S and SYN − S
     (split declared at 5 or more playing: 6 V-real parts in 3 bands dense, 4 in 4 sparse); and active-guitar counts of
     kept against left-out examples (*read 2026-10-25:* left out mean 3.82 playing guitars against 2.90 kept, at least
     4 in 81% against 18%; 2,308 of the 3,260 left out are Rebuild The Evil, all at 4; V-real is denser still, 9 of 10
     parts at 4 or more). A third, *approved by the user 2026-10-25* ("Approved if you suggest following this
     approach"), is **SES-ALL**: SES's recipe, seeds and early-stopping set on a 5k draw (seed 20261104, stratified by
     band) from the 8,414 T2 candidates outside early stopping, the left-out sections included, read as SES-ALL − SES
     on V-real. N is kept equal to SES's (the build's interpretation, confirmed by the ML session), so it reads what
     the left-out sections are worth at equal size; their share is about 39% either way (1,946 of the 5,000). The
     draw spans 6 bands; its left-out examples come from 5. Extra cost: 2 runs of about 1.5 h, about 60 V-real renders plus 30 priming, no separations. It runs after
     T2's chain ([follow-up chain](trusted-data-t2-followup.sh)), adding to T2's records without re-making them. Caveat:
     the left-out data are mostly one band, so SES-ALL − SES also carries two more bands, not density alone
     ([as built](trusted-data-t0-design.md#t2s-additions-as-built-2026-10-25)). The read, the diagnostics and the `report` fix are built (2026-10-25) and independently
     reviewed before T2's results are seen. A leakage measure that resolves sparse sources (which would recover them, T1, Rebuild The Evil and The
     Long Wait) is built after T2 if these show the gap matters, or when T3 or T4 needs K. *After T2 (2026-10-26): not shown to matter: (a) is null and SES-ALL is descriptive; the sparse-source leakage measure waits until T3/T4 need K.* Before Renesans enters any
     stage: `session_guitar_parts` skips GTR 2 Amp as GTR 1's `own` (a latent bug the review of #290 found; it does
     not touch T2's four bands).
     **T2's outcome (2026-10-26, audited: every row recomputed from the V-real groups;
     [outcome](trusted-data-t0-design.md#t2-outcome-2026-10-26)).** Log ratios, lower is better, 7 bands:
     - **Primary SYN − SES on V-real +0.019 [−0.001, +0.040]: a tie** (|point| < 0.03, and the interval holds 0), so
       SYN is picked by recorded decision 4. Not "equal": SYN leans worse (5 of 7 bands lean to SES; every
       leave-one-band-out mean +0.013 to +0.026), and the upper bound exceeds D's margin over S.
     - SES − constant −0.031 [−0.068, +0.005], SYN − constant −0.012 [−0.045, +0.021]; against S, SES +0.012, SYN
       +0.031, constant +0.043. Neither arm beats S or clearly beats the constant. Each arm's pull was fitted on the shared
       278-example early-stopping set, built in its own arm's mix (median b SES 0.79, SYN 0.44), so the contrast includes it; seed noise is not in the interval.
     - Data and training clean: 334 near-silent refusals applied to every arm; all 4 runs on the same 4,696 training and
       278 early-stopping examples (5,000 + 308 drawn; 304 + 30 near-silent refused = 334); training healthy (best epochs SES 21 of 26 and 23 of 28, SYN 20 of 25 and 29 of 34).
     - SES-ALL − SES −0.026 [−0.070, +0.018], descriptive and not a density test: it adds 2 bands SES never saw,
       shares only 2,966 examples with SES, has its own pull and rests on one band (without Zeno −0.009). It reads
       "a broader draw leans better". SES-ALL − S −0.014, the first T2 arm to lean past S; its interval holds 0.
     - Diagnostic (a): dense against sparse shows nothing and is confounded with band. The stem read: SYN's stems
       are not cleaner than SES's (−0.80 dB [−1.12, −0.47] section-clustered; band-clustered holds 0), so SYN is
       not shown to be unrealistically easy (a ceiling check only).
     - **Decision 5: T3 goes ahead (user, 2026-10-26).** Pending inputs at the time: the window re-check's 3
       recovered parts and the new bands' 4 DIs ([PR #294](https://github.com/YoavBZ/neuraldsp-preset-generator/pull/294), ear page `part6-new-bands`) await the user's ear (PR #293, PR #294); the clean/crunch shortage
       stays the clearest gap. *Heard 2026-10-26: 2 targets recovered, Signs ElecGtr6 pending its DI (part 8), 1 new training DI (high gain).
       The clean/crunch shortage is unchanged.* *Parts 7a, 7b, 8 and 9 heard 2026-10-26: Signs ElecGtr6 verified (not in
       T3's frozen V-real-11); 50 metal DIs admitted, all high gain; Strobe/MekaPhil's 13 DIs admitted: 11 "unknown"
       (out of the high-gain cap) and Timeless Part 2's 2 clean (PR #306); the shortage is nearly unchanged.*
   - (d) **T3, decided after T2:** one rebuild that is also every-control stage 2D, on self-built
     mixes with full-space labels and any approved new DIs, read on K and V-real (*K empty since 2026-10-25: its
     read is open until K comes back*). Its downloads are
     asked for then. *Approved by the user 2026-10-26 (decision 5); plan declared the same day, F5 run and read the
     same day ([T3](trusted-data-t0-design.md#t3-declared-2026-10-26-nothing-run), every-control
     [amendment 2](every-control-plan.md#amendment-2-2026-10-26-stage-2d-is-t3-and-its-label-space)):* 115 Morgan
     controls learned (today 25). Two steps: **F5**, T2's examples re-rendered with full-space labels against a
     today's-space model on the same examples and fit set (the gate: what every control is worth); then **F20**, 20k
     examples with high-gain sources capped at 50%. Primary D_F20 − S on V-real (the 10 plus It Was My Fault ElecGtr1,
     and Signs ElecGtr6 if part 8 clears its DI; frozen before any T3 read: *V-real-11 at F5's plan, without Signs*), per class beside; an interference check
     (adding high-gain sources, D_F20 − D_noHG). The pull is shared, fitted on 12 sections instead of 4, and read with
     and without. Output gain is set by loudness matching, not predicted (confirmed by the user 2026-10-26). About 58k renders, 22k separations,
     5–6 h MPS, 32–42 h wall. The metal intake's DIs (13 sessions, 7 bands, downloaded 2026-10-26) join
     F20 as they pass the checks and the ear, under the caps. F5 starts with a zero-render dry run that prints the real
     pool. Clean and crunch sources for F20: Strobe and MekaPhil ×4 (approved 2026-10-26; ledger
     `cambridge-new-training-bands-2026-10-26b`) are DI only. 13 of their 18 DIs pass D2/D3; ear page part 9 (14
     cards) is pending. *Heard 2026-10-26: all 13 admitted; every style question left blank.* Each DI card also asks
     the playing style. Only a clean/crunch-style answer makes a DI-only DI not high gain. A raw DI cannot show the
     style, so the user decided on 2026-10-27: a DI-only DI with no style or song tone is **"unknown"**, its own
     group, left out of the high-gain cap and capped at 25% of F20's draws (decided; a design default the user may
     overrule) (DGX keeps high gain). Where a song has an
     amp track, its tone sets the class: only "Timeless (Part 2)", whose `ElecGtr2` part 9 heard alone as clean, so
     its 2 DIs become clean at the next `lists` run. The other songs are DI only and stay "unknown". Strobe "Gone" and "Nostalgic" (kept 2026-10-26;
     ledger `cambridge-new-training-bands-2026-10-26c`) give no usable DI: no file is named as a DI, so their 7 guitar
     tracks are excluded. F5 needs none of them.
     **F5's outcome (2026-10-26, audited: every row recomputed;
     [outcome](trusted-data-t0-design.md#f5-outcome-2026-10-26)).** Log ratios, lower is better, 7 bands, V-real-11:
     - **The gate, D_F5 − D_core5: +0.079 [−0.065, +0.224]: not shown** (2 bands better, 5 worse; per seed +0.082
       and +0.091, without the pull +0.087). By the declared rule F5 stops and reports; **F20 runs only with the
       user's yes.** D_F5 − S +0.088, D_core5 − S +0.009, D_F5 − constant −0.004; D_core5 − D_SYN −0.020 on
       V-real-10 (it reproduces T2).
     - **Why:** one part (Colour Me Red ElecGtr03, +1.015) drives it, through the time effects and spring (that
       family +0.087; every other family within ±0.002; with it at S the gate is −0.0075 [−0.069, +0.054], a post-hoc re-read, not declared; interval holds 0). The
       time-effect heads learn nothing (FS5 switch AUCs 0.49–0.56; compressor and drive about 0.58–0.59), so the readout turns reverb on in 54 of 66
       directions where S has it off. A rough probe finds reverb and delay mostly gone after separation; the factory
       draws are wet (reverb 74%, delay 63%); where the judge punishes the tails is likely one sparse part, where tails fill the gaps (one part; its sparseness not measured). The amp head is
       near chance (FS5 accuracy 0.39).
     - Integrity checks passed (control check, positive control 50 of 50, same examples and FS5 for both arms,
       V-real-11 frozen before any read, healthy training). Caveats: 785 of 4,974 full twins dropped as near-silent
       (mostly wide draws with quiet cab mics); 28% of full twins separated on another device than their core twin.
       6,246 renders.
     - **Next, the user's decision (2026-10-26; R0 and R1 since ran, below).** The ML session proposed a zero-render per-control readability check on FS5,
       then about 70 renders of D_F5 with its unreadable controls at S against D_core5, then F20's decision (its
       main value is new data: metal, Strobe/MekaPhil and the new bands' DIs, then pending the ear). Fixes for F20:
       redraw near-silent draws, keep each pair on one device, reconsider the switch readout and prior.
       *Approved by the user 2026-10-26 and declared the same day, before any of it ran
       ([F5 follow-up](trusted-data-t0-design.md#f5-follow-up-readability-r0-and-the-unreadable-controls-at-s-r1-declared-2026-10-26)):
       R0 reads each of D_F5's heads on FS5 against the constant (zero renders); R1 renders D_F5 with every
       unreadable head at S against D_core5 (99 renders), post hoc and descriptive. Whether writing S for an
       unreadable control fits amendment 1 is the user's call. F20's three fixes are declared in the plan.
       R0 read the same day: 20 of 116 heads read better than chance (5 of 85 knobs, 14 of 28 switches, the amp
       choice, no mic); time effects only the delay's switch, springs none. R1 ran 2026-10-27 (below).*
       *A zero-render tone-information probe (2026-10-27, [design and outcome](tone-info-probe.md)): the target
       render holds most of the tone (a linear probe reads 86 of 116 heads); the mix hides most of it from a linear
       reader (30); the X-LANCE stem gets none of it back and is slightly worse (20, as D_F5). The fixable loss is the
       separator failing to recover what the mix masks, a 66-head gap. Level does not explain it (the target with its
       level removed reads 91), and a finer representation or the DI adds nothing. Next: a model fed the mix, or mix
       plus stem, first; then fine-tuning X-LANCE on the self-built mixes against their known targets. Faint "on"
       labels explain part of the delay's weakness (stem AUC 0.62 → 0.73 on its loudest third), not the reverb's,
       tremolo's or springs'. Post hoc, mix plus stem reads 24, no more than the mix alone (30), to a linear reader
       ([addition](tone-info-probe.md#addition-mix-plus-stem-f-declared-2026-10-27-post-hoc-before-it-is-computed)).*
     - **R1's outcome (2026-10-27, 99 renders; post hoc and descriptive; audited, every row recomputed;
       [R1 outcome](trusted-data-t0-design.md#r1-outcome-2026-10-27-99-renders-post-hoc-and-descriptive-audited)).**
       D_F5:R (D_F5 with every unreadable head at S) − D_core5 **+0.062 [−0.080, +0.204]**, 4 bands better and 3
       worse; crunch −0.013. D_F5:R − S +0.071, D_F5:R − constant −0.022, and D_F5:R − D_F5 with time effects and
       spring at S +0.070. The delay's switch, counted readable at AUC 0.557 (lower bound 0.505), stays on in 29 of
       66 directions, and Colour Me Red ElecGtr03 again drives the result: +0.846 against D_core5 (+0.949 against D_F5 with time effects at S, the better evidence that delay is the cause). "Delay is the cause" is the best
       fit, not proven: no render isolates it. **The user's ruling (2026-10-27, the amendment 1 question):** R1 is
       allowed as a measurement only; writing S for unreadable controls is not adopted as the method.
   - **Every-control stage 1** runs on the trusted panel's parts and can now run, now that the ear
     has cleared their amp tracks (knob ceiling 2's panel: 7 parts in 7 bands, verified 2026-10-25). It needs no rebuild, so it need not
     wait for T1, T2 or T3 ((b)–(d) of the 2026-10-23 order above); they share the renderer.
   - **The real-mix test** ([plan](real-mix-test-plan.md), #267) runs on V-real's parts.
   - **T4:** V-real (with Jen Hartswick & Nick Cassarino), K (*empty since 2026-10-25; open*), then the ear. V-real picks T2's winner
     and is read again here, so T4 is not independent. Then the fresh-song decision test (item 5
     below).

   **Next, in order (2026-10-22 evening; superseded 2026-10-23 by the trusted-data plan's order
   above, kept for the record):**
   - (a) **The data review** by the user: the verdicts define the trusted set.
   - (b) After (a): **cleaning steps 0–1, then the rebuild** (PR #273, above), on the trusted set.
   - (c) After (a): **every-control stage 1** on trusted parts only. It needs the trusted amp-track
     list, not the rebuild, so it need not wait for (b); the two share the renderer.
   - (d) **The real-mix test** ([plan](real-mix-test-plan.md), approved and merged, #267), after
     the cleaning. It runs arm A and the direct model (the user's amendment 1, 2026-10-22).
   - (e) **The coverage stage 2 build:** every-control labels, clean backings and new DIs together
     (an amendment to the every-control plan first).
   - Then the fresh-song decision test (item 5 below).
   - *Proposed, not yet approved, so not in the order:* a DI-source inventory for more bands. Why:
     the 277 sections and 9 bands limit both training and test power, and part C's curve flattened
     with more renders of the same DIs. New DIs reach (e) only if the user approves it.

   **The earlier work order (from 2026-10-19), with its status:**
   1. **Better target-guitar separation** ([plan](separation-finetune-plan.md), reviewed):
      zero-render ceilings on stage F first (how much the other guitars cost; Wiener and blend
      fixes), then an oracle class-stem arm (about 7k renders) decides whether fine-tuning Mega-53's
      head can pay (YG − M ≤ −0.032) or a conditioned one-guitar separator is the route (a user
      decision: data, disk, a product question). Steps after the first need about 2 GB of disk
      freed. *2026-10-20 (user, revised the same day): fine-tuning or adapting an existing separator
      is fine, but not designing and training a new one, and there are no rented machines, so
      training runs on this Mac, and any run longer than minutes (e.g. Step 2's ≤ 11 h fine-tune)
      needs the user's approval. Step 0 is done; Steps 1–3 are open again, Step 1 can resume; a
      newly trained conditioned separator (trained route B) stays out. Released checkpoints and DSP
      splits remain. The [pan screen](stereo-side-results.md) ran: a known side is worth about
      +1.4 dB (target's channel at ±0.6 +1.50; centre model on a centred lead +1.35), short of
      +2 dB; blind picks lose. The [coherence mask](stereo-side-results.md#amendment-1-the-inter-channel-coherence-mask-2026-10-20)
      adds only +0.35.*
      *Reading, 2026-10-20: separation is mostly mapped. A class fine-tune of Mega-53 is capped at
      +0.30 dB (Step 0), so Steps 1–2 are parked by choice, not barred (Step 2's ≤ 11 h would need
      approval). What is
      left is small or a product question: the pan side from the arrangement or the user's ear
      (about +1.4 dB), the centre model on centred leads, X-LANCE gtr_mss as one more separator
      row. Moises is outside every workflow (user).*
   2. **Train the direct model on realistic separated stems,** and check how much it relies on the
      stem against the mix ([plan](direct-model-stems-plan.md), declared and reviewed 2026-10-19):
      zero-render checks of the stem mismatch on the existing model first, then a 5k pilot (≈2.4 h
      of training, approved and run; real Mega-53 stems, a mix-only model, the old recipe), then
      one stage F test, D − S primary. Step 3's 5–7.4 h of training is approved (the user,
      2026-10-20); disk is no longer a block.
      *Gate 1 done 2026-10-20 ([results](direct-model-stems-gate1-results.md)):* the stem matters
      (GATE1 STEM); the mix adds little behind a clean or separated stem, so the next model should
      read the separated target stem alone (a pilot-arm change for the user to approve).
      *Pilot done 2026-10-21 ([results](direct-model-stems-pilot-results.md)):* `PILOT STEM`.
      The stem-only model beats the old recipe (R_out −0.0127 [−0.0216, −0.0039]), and its
      augmentations help. But every pilot model is still worse than a per-class constant
      predictor (D_stem +0.0128 [−0.0013, +0.0269] on R_in). More data helps (−0.017 per
      doubling on average; the seeds differ, about −0.028 and −0.006), so the probe reads
      `PROBE CONTINUE`. Even so, the full model is projected to land near the constant (−0.020
      log-linear, likely optimistic given part C's flattening; −0.004 capped). *(2026-10-23 review:
      read the same way, the full 20k model gave +0.012 [−0.021, +0.045] against the constant on
      R_in, the pilot's +0.0128: flat from 5k to 20k, with the separator change as the caveat. So
      −0.017 per doubling should not size new plans; more distinct DIs and sections is the lever
      the evidence supports.)*
      *Amendment 2 in force 2026-10-21 (user):* the full build, step 3 and step 4 use X-LANCE
      gtr_mss stems (0.988× Mega-53 on MPS). The pilot, V_sep and the rest are separated anew, about
      19–22 h on one MPS and one CPU worker. D0 is unchanged, and Mega-53 stays the fallback. Then
      step 3's training (approved by the user on 2026-10-20).
      *Amendments 5 and 6, approved 2026-10-22 (user; PRs #263, #264), before any step 3 data:*
      step 3 reads each knob's mixture median, averaged over 3 seeds × 2 halves, then pulled toward
      the per-class constant (the pull fitted on the early-stopping set). The right cab's knobs
      leave E when that cab is off. On the pilot's early-stopping examples this reads −0.0107
      [−0.0186, −0.0027] against the constant, where the old readout read +0.0106 (in-band, not a
      forecast). The E check is now descriptive. **A sound-based gate decides step 3:** on R_in
      (1,407 examples, 4 bands), does D's preset render closer to the true preset than the
      constant's (about 5.9k renders)? Step 4 runs only on `GATE OK`.
      *Amendment 7 (2026-10-22, user):* the gate read GATE STOP (log d D − constant −0.1538
      [−0.3360, +0.0284], 4 bands; power about 46%; D − D0 −0.1266 [−0.1864, −0.0669]). Step 4
      runs anyway, unchanged, labelled "run under a user override of a GATE STOP". *(2026-10-23
      review: on the trusted rows, Dark Ride and Adam Buckley's unflagged examples, the gate reads
      about −0.016 on 2 bands, with no interval; about 93% of the −0.154 came from Kimock and
      Swatkins, now out of K. So no trusted evidence yet shows D beats the per-class constant.)*
      *Steps 3 and 4 done 2026-10-22 ([results](direct-model-stems-results.md)):* the X-LANCE
      build (V_sep 1,720, pilot 5,995, rest 15,309 examples, 0 refused), step 3's training (6
      runs) and the readout (masked E, D − constant: R_in −0.0159 [−0.0363, +0.0046], V_dev
      −0.0143 [−0.0223, −0.0063]; descriptive); the gate read STOP. **Step 4, run under a user
      override of a GATE STOP: `STEP4 NOT SHOWN`,** D − S −0.034 [−0.103, +0.034] (12 bands, 5
      better; power about 21% for that effect). The new model clearly beats the old one (D −
      D_existing −0.067 [−0.113, −0.021]) and is indistinguishable from arm A's search (D − H
      −0.006 [−0.062, +0.050]; not shown equivalence) with no renders; clean leans better than S, crunch worse.
      *(2026-10-23 review: D − D0 is −0.006 [−0.032, +0.019] on stage F, so training on separated
      stems did not move real-mix accuracy; the −0.067 is mostly the readout, the stem and the pool,
      not yet split. The 21% and 46% are observed power, which adds nothing to the interval; the
      interval says step 4 rules out a gain beyond −0.103 and a loss beyond +0.034. The song-blind
      per-class constant was never scored on stage F, so how much of D − S is the constant's pull is
      unknown; T2 now scores it on V-real, the user's decision of 2026-10-24.)*
      *Since (2026-10-22 evening):* every control (#266) and the real-mix test (#267) are approved
      and merged, and the order is above. These figures were read on all parts, before the
      trusted-data rule; they get a trusted re-read on V-real's parts now that the ear has answered (the
      trusted-data plan; stage F's no-high-bleed row read −0.023).
   3. **Two zero-render checks.** *Done 2026-10-19 ([results](shrink-snr-judge-v3-results.md)):*
      the best shrink does not measurably depend on stem SNR (a rule by SNR gains −0.003 [−0.013,
      +0.007] on held-out bands; nothing on realistic stems), and judge v3 agrees with the ear a
      little less than the default judge (Spearman 0.64 against 0.80; one pair worse in four of
      five trials, sign test p 0.125, so weak).
   4. **Real-mix previews:** downloaded 2026-10-20 ([results](mix-previews-results.md); 10 songs
      and a Signs remix). The real-mix gap is measured (about 0.6 dB of stem SNR, half from lag).
      *The real-mix test plan is approved and merged (#267, 2026-10-22); since 2026-10-23 it runs on
      V-real's parts (the order above).*
   5. **Then a fresh-song decision test** of the two routes on unseen parts (stage F is shrunk to
      V-real, and V-real's parts are reused). If one clearly beats S there, build the product around
      it. *(2026-10-23 review: no data is named for it yet. V-real is development data, read about
      ten times, and at 7 bands a route needs about −0.14 (D) or −0.10 (arm A) to show with 80%
      power; so V-real and T4 cannot decide the route. Where the decision test's data comes from,
      and its ship rule, are open decisions below.)*

   **How results are read (the user's rules):**
   - no arbitrary pass/fail bars: every comparison is an effect size with a 90% band-clustered
     interval, and any improvement is built on; under-powered is not failed;
   - the best estimate is chosen, with the cheaper option on a tie;
   - controls explain a result, they don't veto it;
   - a weak component (the separator, the rebuild) is a research target, not a reason to drop the
     route;
   - the listener's answers are trusted; layout confounds are caveats;
   - an effect left off is a correct answer on a dry record;
   - only trusted data (2026-10-22): dirty tracks are excluded, not flagged, and the user's
     listening decides what is trusted.

   **Kept:** metal out of scope, arm B (the older settings model) paused. *Superseded 2026-10-22:*
   bleed handling (no cleaning; the no-high-bleed row beside all parts) gave way to the
   trusted-data rule. **Parked until after the earlier steps 1–2:** known-answer B2
   (proposed, up to 4 fresh songs, about 14k renders), multi-section step 3 (held-out sections as arm
   A's scoring unit), and the dose probe's zero-render follow-ups (all in the
   [history](roadmap-history.md#step-0-the-song-to-preset-model-as-it-stood-on-2026-10-19)).
   **Open user decisions, as they were taken** (updated 2026-10-23 after the [review](research/program-review-2026-10-23.md);
   the ML session's recommendation first). *The decisions still open are listed under "Where it stands,
   2026-10-27" above.*
   - *Decided 2026-10-24 (user, all as recommended):* the two conflicts' measured fails stand; the
     stem spot-check joins this sitting; every DI is heard before it counts; the song-blind constant
     is a V-real arm at T2 (relayed by the cloud review, then confirmed by the user in the ML session).
   - *Decided 2026-10-24 (user, as the ML session suggested):* Cnoc An Tursa is not admitted to K; at
     most a side check, never in a deciding number. SYN-E is dropped from T2 until a clean-class DI
     source (EGDB or GOAT) passes the DI checks.
   - *Before T2:* read T2's tie from the interval (a tie when it holds 0) rather than
     |point| < 0.03. *Moot for T2 (2026-10-26): both rules read its primary as a tie.*
   - *After T2 (2026-10-26):* decision 5, whether T3 goes ahead on T2's tie. *Decided 2026-10-26 (user): T3 goes
     ahead.*
   - *After F5 (2026-10-26):* whether F20 runs on F5's gate (+0.079, not shown), and first whether the readability
     check and the ~70-render re-read run ([F5 outcome](trusted-data-t0-design.md#f5-outcome-2026-10-26)).
     *The check and the re-read approved 2026-10-26 (R0, R1).* Open: whether writing S's value for a control the
     model can't read fits amendment 1 ("no fixed rule stands in for an unheard control"); it also sets F20's readout.
     *Decided 2026-10-27 (user): R1 is a measurement only; writing S is not adopted as the method. F20 itself is
     still open (the short list under "Where it stands, 2026-10-29").*
   - *Settled by the ear (2026-10-25):* K's bands. T1's K is Adam Buckley and Dark Ride; Kimock's
     and Swatkins' 4 DIs were all heard processed, so they cannot rejoin. (Cnoc An Tursa: decided
     2026-10-24, not admitted.)
   - *Before T3:* where clean-class training DIs come from (after the ear the pool holds 1
     clean-class and 1 crunch section of 181; V-real has 2 clean bands): EGDB on a borrowed backing
     (downloaded; its DI checks first), GOAT (access requested), Jen Hartswick & Nick Cassarino as
     training instead of test, Strobe and MekaPhil now, or none. *Strobe and MekaPhil taken in 2026-10-26
     (part 9's ear pending); Strobe "Gone" and "Nostalgic" the same day, with no usable DI. Part 9 heard
     2026-10-26: 13 DIs admitted; since 2026-10-27, 11 are "unknown" (out of the high-gain cap) and Timeless Part 2's
     2 are clean.*
   - *Before T4:* the decision test's data and ship rule (keep the fresh bands out of pooled V-real
     readings; possibly bring step 7 forward with a declared verification phase); whether arm A
     gets every-control coverage (stage 2A, which dropped out after GATE STOP) or routes are
     compared on today's space; whether the stored C′ and step 3's D keep running under a recorded
     exception to the trusted rule.
   - Reopening arm B (its shuffled-input control first), at the decision test. *(Tone King's
     true-DI oracle, once the ML plan's step 2, is now every-control stage 1, approved
     2026-10-22.)*
   **After the decision test:** the ML plan's step 5 (optimiser comparison), step 6, and step 7,
   the pooled held-out test.

   **Renders:** about 370k to 2026-10-19 (250k to 2026-10-17, then multi-section 21.6k, rebuild-tone
   8.3k, B1 17.3k, dose probe 7.4k, part C 43.1k, oracle-DI 7.0k, perfect separation 14.0k,
   direct-existing 0.9k, record-match 0.8k); each later result reports its own. No fixed limit
   (2026-10-16): each step's plan declares when to stop rendering from its own evidence and reports
   what it used.

   **How the Mac is shared (the MPS GPU, 8 CPU cores, 32 GB):** one GPU job at a time; at most 3
   render processes machine-wide, with `isolate`, grouped by amp; one discarded priming render after
   any process start, amp change or DI change; separation only when the renderer is idle or light.
   Plans are reviewed by an independent agent before compute; the cloud researcher takes literature
   questions and the task executor monitors and downloads.

**Product steps** (the history of steps 1–6 is in [roadmap-history.md](roadmap-history.md)):

- **Done, 2026-10-12 to 10-14:** routing fixed and re-checked
  ([routing](generate-routing-results.md), [re-check](generate-routing-recheck-results.md));
  a second starting point when the part isn't clean or the class is a guess; the starting
  presets heard by ear ([listening](starting-preset-listening-results.md)); fixes from
  two real end-to-end runs (no default effects, don't guess the part's window, research
  the part, not the song, disclose pedal stand-ins), and two more runs where the second
  start caught a wrong guess ([end-to-end runs](e2e-runs-2026-10-13.md); the old
  "another end-to-end run" item); the DI-path
  defects D-M1 (product side), D-M7, D-M8's start and D-M13 (the carried-over render),
  and D-M17/D-M18's texts; `generate` framed as building the whole preset.
- **Done, 2026-10-17: the arrangement prior.** For a real song, `generate`'s research
  also writes every guitar, the sections each plays, and known sound changes, each with
  sources and a confidence ([format](../reference/arrangement.md),
  `scripts/arrangement.py`). It was the user's idea, and it feeds the ML session's
  planned per-section fitting: one average preset is hurt where guitars or sounds
  change. That session aligns the section names to the audio and checks every claim.
- **Done, 2026-10-21: the clean starts checked on the open-chord riff.** The SW50R and
  AC20 clean baselines break up; the PR12 template is clean and the PR12 baseline
  borderline (one listener, not blind; a linearity measure agrees). `generate` step 4
  records it. Turned down (`sw50rVolume` 15, `ac20Volume` 10) both play clean, so for a
  part documented as fully clean `generate` set those volumes; by ear on 13 real clean parts
  (2026-10-22, [results](clean-start-volume-listening-results.md)) only AC20's held (9 of 12; 4 of 7 without bleed),
  so SW50R's was reverted and PR12 stays (mostly "can't tell"). The
  faint crackle on chord decays is most likely the PR12 baseline's own slight breakup
  (one listener, by ear) ([results](clean-start-breakup-results.md)).
- **Done, 2026-10-31: the X editions.** Morgan Amps Suite X and Tone King Imperial MKII X
  install beside the originals, and both load the presets these tools write as legacy
  presets (the user checked both plugins). Morgan X's presets hold the same controls at
  the same stored values. The changes are three cab flags that replace the two
  per-side stereo switches, and browser tags. They are now read as the `morgan` pack: sections come from
  the file's tree (`format/valuetree.py`), because X leaves out the empty markers that
  the old reading relied on. Generated presets go to both User folders when X is there
  ([installing](../reference/installing.md)), when made from an original template; one made
  from an X template stays X's format and goes to X only. Not done: Tone King X's own presets use a
  new layout (104 entries against 259, renamed controls) that no pack read until the entry below; renders stay
  on the original plugins.
- **Done, 2026-11-05: Tone King X's presets.** A new pack, `toneking_x`, reads and edits them:
  Morgan-style text values in named sections. All 97 published controls were mapped against the
  running plugin, the audit agrees apart from two labelling points (X drops the mic list's E33/H30
  and shows the low-pass top as OFF), and 111 factory presets held by both editions gave the
  conversions. The recipes carry over in X's units, so `generate` works with only X
  installed. `--strip-irs` now also clears X's own custom-IR flags. One file written in X's layout
  was opened in the plugin (2026-11-06): no error, and what the screen showed matched, with Rhythm
  Volume and delay mix judged by knob position only. Not done: `match` and the listening page still
  render the original only. Starting presets were measured on the original; on the two baselines every amp
  control matches. Two oddities are disclosed in the pack's tone notes: Output Gain has no fixed
  conversion, and factory presets hold chorus depth and rate crossed although each key moves its
  own named control in both plugins. The chorus recipes follow the labels.
- **Setting controls has real headroom** ([knob ceiling](knob-ceiling-results.md),
  2026-10-14): with the take's true DI, on development, a knob search got about 22%
  closer by the judge than `generate`'s starting preset (−0.253) and 19% closer than
  the best factory preset (−0.205, every band). The settings were specific to the part
  (which cannot rule out the search fitting the judge on each recording; listening
  guards against that), and in a second blind sitting one listener preferred a searched
  setting over the best factory preset on 7 of 7 trials, chosen mostly where the gains
  were largest. Lower bounds, true DI, one take.
- **Next: `generate` sets more controls from the song,** if and once the ML session's
  decision point (step 0) shows a way to get such settings without a DI
  ([plan](research/ml-plan-2026-10.md), decision 5 put the `generate` change after
  step 3's readout). As of 2026-10-22 neither ML route is ready to ship: on fresh full mixes
  arm A reads −0.028 [−0.064, +0.008] against S (htdemucs) and the direct model −0.034 [−0.103,
  +0.034]. The ML session's next steps (since 2026-10-27, a mix-aware input first) are in
  step 0. Until then `generate` sets what research documents. *The two render checks are done
  (2026-10-14, one development part, PR12):* fresh-process renders with isolation repeat exactly
  (maximum difference 0.0); the isolation fade-in (the same for every candidate) moved the match
  loss by about 0.003 weighted, mostly its dynamics term (0.012: attack and loudness range;
  timbre 0.0002), at the template's default settings. Its effect on a ranking is not
  measured: the shift is a distance to an unfaded target, so it can differ by candidate.
- **Parked, with reasons:**
  - **Riffs in the part's style and register:** *built 2026-10-15; registers and the rebuilt
    chords checked by ear 2026-10-17* for chords and single lines in three registers ([plan](riff-library-plan.md)).
    The low and mid chords were rebuilt from EGFxSet's single Strat notes after the
    Guitar-TECHS strums proved to carry clicks and fret buzz; registers were confirmed;
    `generate` picks at most two by the part. Still missing: power chords and arpeggios (no
    shippable source), and automatic chord and register detection (no open tool proven on
    stems; Basic Pitch would need a pip install and an ear-labelled check).
  - **The song's own part on the listening page:** the rebuilt DI is not good enough by
    ear yet.
  - **The part locator:** underpowered on development data (7 targets in 6 bands against
    a floor of 15 in 10; [results](part-locator-results.md)); `generate` asks for a time
    instead.
  - **Clean first when the class is a guess:** exploratory, in-sample and post hoc on the
    re-check runs (31 of 34 parts called a guess; [follow-up](generate-routing-recheck-results.md)).
    Overall undecided (+0.044, 90% −0.034 to +0.118), but it clearly costs crunch parts
    (+0.19, 0.08 to 0.30) for a small, undecided gain on clean ones (−0.05, −0.10 to
    +0.01). Not adopted.
  - **DI-path leftovers:** screening each enumerated variant, a midpoint probe, the
    tremolo rate step, `paired_di` tremolo, and the search objective (ML).
  - **Earlier research steps** (a DI-free distance, the derived-DI route, the judge's
    coverage): done or ML's; see the history file. Any search scored by the judge needs
    a positive control first.

## Parked

- **Predicting settings from a recording: reopened 2026-10-06, now step 0 above.** The
  history follows ([supervised-model-plan.md](supervised-model-plan.md)).
  - The kill tests did not pass on SW50R or clean PR12
    ([K1–K3](kill-test-results.md), [PR12](kill-tests-pr12-results.md)).
  - No cheap fix rescued recognition on real tracks ([quick checks](quick-checks-results.md)).
  - Reopen only if step 2 finds features that carry over from renders to real
    recordings. If it is ever built, its amp output is a set of acceptable amps.
  - **Reopened as a proof of concept, 2026-10-06**
    ([plan](preset-model-poc-plan.md) → [results](preset-model-poc-results.md)).
    - **What ran:** a network trained on 18,843 PR12 renders of sampled settings.
    - **Result:** not passed. It was 3.6% closer than template+R by band median, against
      the 10% bar.
    - **What it shows:** it is the first song-only method here to read part-specific
      information on clean PR12 (closer than its shuffled control on 21–22 of 28 parts).
    - **The catch:** its gain over the template rests on two parts.
    - **Next:** learn the sound rather than the knobs, train on separated stems, and
      move to heavier tones.
  - **Rebuilding the DI, 2026-10-07**
    ([plan](di-recovery-plan.md) → [results on clean PR12](di-recovery-results.md)).
    - **What ran:** a network rebuilds the guitar's DI from the recording, and the judge
      picks a menu preset through it.
    - **Result on clean PR12:** not passed. Picks were 8.5% closer than template+R (20 of
      25 parts), 52–60% of the menu oracle's gain, and short of the declared margins over
      the no-training stand-in.
    - **Follow-up, 2026-10-08:** heavier-tone development and reserved confirmation
      are complete ([confirmation](set3-heldout-confirmation-results.md)). Neither
      tested amp passes confirmation; wider search is deferred pending a development
      positive control (step 0).
    - **DI-free reranker, 2026-10-07** ([retired](retired-experiments.md)): ranking the menu
      by log-mel or PANNs CNN14 distance to renders through other folds' DIs did not pass.
      Neither beats `flatref` paired; `net` stays the best chooser.
    - **Tone encoder, 2026-10-08** ([retired](retired-experiments.md)): a
      contrastive encoder trained on 16,800 crossed renders identifies presets across
      players (74.5% vs 14%), but as a reranker on real recordings it is worse than
      template+R. Not passed.

## Decisions

| Date | Decision | Record |
|---|---|---|
| 2026-10-02 | Song only: the user never records a DI | — |
| 2026-10-03 | Without a DI, keep the starting preset (figures later marked unconfirmed) | #107, [no-DI re-check](no-di-rule-under-the-judge-results.md) |
| 2026-10-03 | The judge replaces the v3 score as the measure of closeness | [measuring-closeness.md](measuring-closeness.md) |
| 2026-10-04 | Crop rule 2 (where the DI plays most) for new crops | [validation-datasets.md](validation-datasets.md) |
| 2026-10-04/05 | Kill tests not passed; model work parked | [kill tests](kill-test-results.md), [PR12](kill-tests-pr12-results.md), [quick checks](quick-checks-results.md) |
| 2026-10-05 | Amp choice is a set of acceptable amps; AC20 reaches fewer of these clean parts | [amp reach](amp-reach-results.md), [quick checks](quick-checks-results.md) |
| 2026-10-05 | Research not shown to beat the template or chance at picking presets; choosing among four helps with a perfect ear | [song-only shortlist](song-only-shortlist-results.md) |
| 2026-10-05 | `generate` offers four presets on a listening page; riffs from Guitar-TECHS P1 (CC BY 4.0) ship in `samples/riffs/` | `skills/generate/SKILL.md` step 5b |
| 2026-10-06 | Song-to-preset is judged on the product's question: does an average guitar, playing the recording's notes, through the preset sound like the record (the take's DI re-equalised to an average guitar's balance, then the judge). The judge's own question, recreating the original rig on its own guitar, is reported beside it. A short listening check confirms the measure first. | [DI robustness](di-robustness-results.md) |
| 2026-10-06 | The audition page stays an option, not generate's main path (check inconclusive) | [listening-check-results.md](listening-check-results.md) |
| 2026-10-07 | The average-guitar measure is confirmed by listening (23 of 24 disagreement trials, 6/6 repeats, 6/6 swap) | [listening results](avg-measure-listening-results.md) |
| 2026-10-07 | Rebuilt-DI preset choice not passed on clean PR12 (8.5% vs 10%); continue to heavier tones and a search beyond the menu | [results](di-recovery-results.md) |
| 2026-10-07 | Open source only: no cloud APIs, commercial tools, or unlicensed or gated weights; published methods are reimplemented | [round 5](research/round-5-guitar-models.md) |
| 2026-10-07 | No hand-made DI-free distance reproduces the judge's choices; next are learned ones | [retired](retired-experiments.md) |
| 2026-10-08 | Rebuilding the DI works on heavier tones against the clean default and the stand-in. Against a constant driven preset: SW50R a conditional pass, PR12 not passed, AC20 failed. The constant's definition is to be declared before the held-out confirmation | [set-3 results](di-recovery-set3-results.md) |
| 2026-10-08 | Reserved confirmation not passed on SW50R or PR12 under either declared timing. Independent numerical/audio checks agree. This learned method does not ship; diagnose on development data and use fresh reserved data for future confirmation | [confirmation results](set3-heldout-confirmation-results.md) |
| 2026-10-08 | Known-DI development selection shows menu headroom on all three amps. Diagnose the rebuilt chooser's refusal on a fixed panel before more training; neither this diagnostic nor a proxy rescue is confirmation | [retired](retired-experiments.md), [review](codex-continuation-review.md) |
| 2026-10-09 | Codex continuation reviewed: held-out failure confirmed; ranking works with the true DI, the loss is in the rebuilt DI; native-pilot "failure" was a mis-specified test; research stays in the repo until the plugin is ready | [review](codex-continuation-review.md) |
| 2026-10-12 | `generate` asks before building the listening page; the user can decline (user decision) | `skills/generate/SKILL.md` step 5b |
| 2026-10-12 | A mix's top-end roll-off is a reason to check, not to darken (one song, mixed evidence) | `reference/reading-a-reference.md`, #167 |
| 2026-10-12 | `generate` installs a second starting point when the part is not clean (measured), and routes by the part's documented sound, not the song's genre (a rule, not yet re-checked) | `generate-routing-results.md` |
| 2026-10-12 | The new routing rule is kept: it routes better than the old skill on the same parts (in-sample) | `generate-routing-recheck-results.md` |
| 2026-10-12 | DI path: Tone King renders pre-rolled (D-M1), no tremolo from a recording (D-M7), no low EQ from a mix (D-M8 start), screen and `--enumerate` texts (D-M17, D-M18); the rest parked | [roadmap-history.md](roadmap-history.md#product-steps-16-as-they-stood-on-2026-10-14), step 5; #168–#171 |
| 2026-10-13 | The starting presets are heard as closer than what they replaced, and the clean start over the crunch start on clean parts (in-sample, one listener); step 4 says so | `starting-preset-listening-results.md` |
| 2026-10-14 | Clean first when the class is a guess: not adopted (exploratory; costs crunch parts) | `generate-routing-recheck-results.md`, follow-up |
| 2026-10-14 | ML plan decisions: train C′ for every fold; 200k render limit with knob ceiling counted; approve the three-way comparison; lift the "33" rule with a development ledger; Five-guitar and Optuna yes, GOAT not now; held-out results the render bug touched kept with a note (not re-rendered), no reserve; optimiser comparison after the readout | [ML plan](research/ml-plan-2026-10.md), section 3 |
| 2026-10-15 | Arms A and C count as failed (arm A's control), but the route is kept: the DI rebuild is the bottleneck, and a DI-recovery track opens | `song-settings-plan.md`, recorded outcome; [DI recovery](research/di-recovery-2026-10.md) |
| 2026-10-15 | Time effects are kept only when the gain is clear; "off" on a dry record counts as correct; the listener's picks are trusted despite the letter layout | `knob-ceiling-2-results.md` |
| 2026-10-15 | Mega-53 weights re-downloaded for the separator screen (MIT repo, release v1.0.21; no separate weights licence, as accepted for the 2026-10-08 test) | `~/ndsp-presets/tools/msst/provenance.json` |
| 2026-10-16 | No arbitrary pass/fail bars: report effect sizes with intervals, choose the best estimate, learn from any improvement (A, B, C) | memory and plans from this date |
| 2026-10-16 | Arm A's current best: a 52-render rebuilt-DI search shrunk halfway to S (−0.083 [−0.135, −0.032]); the shrink is the user's judgement call, the declared rule chose the unshrunk search | [arm A levers](arm-a-levers-results.md) |
| 2026-10-16 | Arm B: diagnostics done; sound-space retraining (B1, B2) approved, scored on step 3's songs too | [diagnostics](song-to-settings-diagnostics-results.md), [plan](song-to-settings-soundspace-plan.md) |
| 2026-10-16 | ML plan decision 2 revised: no fixed render limit; each step stops rendering by a declared, evidence-based stopping rule (search curve flattened, learning curve no longer improving, interval narrow enough) and reports renders used | [ML plan](research/ml-plan-2026-10.md), section 3 |
| 2026-10-16 | Arm B paused: the sound-space retrain beats the old arm B on songs but isn't shown to beat S; arm C not run | [sound-space results](song-to-settings-soundspace-results.md) |
| 2026-10-16 | Local objective: DI-only work against the htdemucs stem (and the DAC-9 add-on) dropped; improve the separator and the rebuild together | [results](local-objective-results.md) |
| 2026-10-17 | Bleed cleaning not adopted; high-bleed parts stay flagged and results report the no-high-bleed row beside all parts. *Superseded 2026-10-22: dirty tracks are excluded, not flagged (the trusted-data rule)* | [bleed listening](bleed-listening-results.md) |
| 2026-10-17 | The true-DI search to a stop (−0.293) replaces −0.269 as the ceiling reference; step 3's readings stand | [K_S extension](ks-ceiling-extend-results.md) |
| 2026-10-17 | htdemucs stays the separator: Mega-53 leans better on fresh full mixes, a tie (−0.017 [−0.039, +0.004]) | [arm A with Mega-53](arm-a-mega53-results.md) |
| 2026-10-17 | Arm A not ready to claim: −0.028 [−0.064, +0.008] against S on fresh full mixes. Fresh full mixes are the only yardstick for progress; next a rebuild change on short-time treble magnitude, then one fresh-song decision test of arm A (else arm B or a hybrid) | [arm A with Mega-53](arm-a-mega53-results.md), [rebuild gap](rebuild-gap-results.md) |
| 2026-10-17 | `chords` and `chords-mid` rebuilt from EGFxSet single notes (retuned, denoised above 3 kHz, down-up strum, even chords); Guitar-TECHS strums dropped for clicks and fret buzz | [riff plan](riff-library-plan.md), "Rebuilt" |
| 2026-10-18 | A screened DI library: 134.7 clean minutes from 237 development DIs after the hum rule's amendment 3 (159 before; the rest check may no longer refute a mains fundamental, which keeps 18 DIs' hum, Guitar-TECHS almost all hum: one P2 section stays clean); hum notch not adopted; two blind listening pages pending; known-answer test songs (part B) declared, B1 about 22k renders after the overnight runs | [clean DI library](clean-di-library-results.md) |
| earlier | Closed: response atlas, warm-start regressor, noise and synthetic probes | [tone-matching-plan.md](tone-matching-plan.md) |
| 2026-10-18 | The short-time treble loss (`stm`) lowered its error (−0.63 dB on the amp tracks) with no measurable ranking gain (+0.012 [−0.023, +0.047]); the long-term levers (leak-free EQ +0.132, `rank` second seed +0.099) lean positive, undecided; next an oracle dose probe of the short-time component before a per-bin log-gain head | [rebuild tone](rebuild-tone-results.md) |
| 2026-10-18 | Self-rendered sets declared and reviewed: B1, four known-answer songs (about 17.4k renders), then part C, a pre-training render set sized by a learning curve (40k pilot, one extension if it still improves); queued to run after the overnight runs, part C after the hum-screen amendment | [B1 plan](known-answer-b1-plan.md), [part C plan](pretrain-set-plan.md) |
| 2026-10-18 | Known-answer pilot B1: the exact-record pipeline works; arm A against S +0.001 [−0.523, +0.524] over 3 bands, undecided (Heather Jane +0.36, the other three −0.17 to −0.20); B2 proposed at the pool's cap, up to 4 fresh DI-only songs (about 14k renders) | [B1 results](known-answer-b1-results.md) |
| 2026-10-18 | Oracle dose probe (hedged): on top of the leak-free EQ, the full-band true short-time magnitude (C′'s phase, one resynthesis) recovers 0.74 [0.50, 0.86] of the remainder (+0.116 [+0.045, +0.187]); 2–8 kHz on E_st's mask only 0.25 (+0.039), below it; control undecided. Option 2 (per-bin log-gain head) only as a full-band field, ceiling `full100`, with a full-band gate metric instead of E_st | [dose probe](dose-probe-results.md) |
| 2026-10-18 | Oracle-DI arm on stage F (hedged): arm A searching through the true DI against the htdemucs full-mix stem reads +0.012 [−0.088, +0.112] vs S and +0.040 [−0.043, +0.123] vs H, so a perfect rebuild gives no measurable gain in the product setting; the stem objective, not the rebuild, limits arm A on full mixes | [arm A Mega-53, amendment 2](arm-a-mega53-results.md#amendment-2-the-oracle-di-arm-on-stage-f-2026-10-18) |
| 2026-10-19 | Part C, the pre-training render set: 43k renders; on true mixes of held-out bands the knob error flattened between 20k and 40k (Δ +0.0012 [−0.0020, +0.0045]), STOP, no extension; the guitar alone and training-style mixes still improve (post hoc). In-domain, not real-song; next a real-song test of a model trained on it; direct prediction proposed as the main route (user's decision) | [part C results](pretrain-set-results.md) |
| 2026-10-19 | Part C's existing 40k models on stage F (no training): D − S +0.033 [−0.053, +0.119], a tie leaning worse (unseen bands +0.010); the raw-DI judge leaves rebuilt-DI contrasts unchanged (H − S change +0.003), but on known-answer songs the measure DI caps the exact truth at 0.55 of S (raw: about 0) | [direct-existing results](direct-existing-results.md) |
| 2026-10-19 | Record-match listening check (5 parts, one listener, blind): the ear broadly orders S, H, D and the ceiling C as the judge does (Spearman mean 0.8, > 0 in 5/5; 0.6 without C); C heard closest in 4/5, even where only 10–15% below S; H above S in 4/5 on these high-SNR parts; D third on average | [record-match results](record-match-listening-results.md) |
| 2026-10-19 | Perfect separation on stage F (amendment 3): arm A with the amp track as target and rebuild source reads −0.094 [−0.131, −0.057] against S (−0.066 over H); the true DI on top −0.174. The lever is separation, then the rebuild; the halfway shrink hurts when inputs are good | [arm A Mega-53, amendment 3](arm-a-mega53-results.md#amendment-3-perfect-separation-on-stage-f-2026-10-19) |
| 2026-10-19 | Mega-53 is the ML default separator (htdemucs selectable), after the user heard it as much better on the separation samples; unlicensed open-source weights are allowed (user), which relaxes the 2026-10-07 rule for weights | [stereo and mix check](stereo-and-mix-check-results.md) |
| 2026-10-19 | Our development "full mixes" are unity sums of raw tracks and no session has a mix; real-mix previews (Cambridge Full Preview MP3s, Unmastered Mix WAVs) to be downloaded by the user | [stereo and mix check](stereo-and-mix-check-results.md) |
| 2026-10-19 | The direct model's tie with S is not a verdict on the approach (user): it was trained on perfect stems and tested on htdemucs stems. Two active routes, arm A and the direct model, with better separation as the shared lever; next a Mega-53 fine-tune on our multitracks, then the direct model on realistic stems | [direct-existing results](direct-existing-results.md), step 0 |
| 2026-10-19 | Zero-render checks: the best shrink does not measurably depend on stem SNR (held-out −0.003 [−0.013, +0.007]), so shrink 0.5 stays on separated stems; judge v3 agrees with the ear less than the default judge (Spearman 0.64 against 0.80, 5 parts), so the default judge stays | [checks](shrink-snr-judge-v3-results.md) |
| 2026-10-20 | Licence and cost rule (user): the project is non-commercial and open source, so anything open, non-commercial, unlicensed or gated behind an access request is fine (weights, code, tools, data); unclear licence terms go to the user to check; nothing may force other users to pay (beyond the Neural DSP plugin and Claude Code), free cloud APIs are fine, and tools the user pays for personally (e.g. Moises) are fine in development, and other paid tools need the user's yes. This replaces the 2026-10-07 "open source only" rule. ML plan §5 updated | [ML plan](research/ml-plan-2026-10.md), section 5 |
| 2026-10-20 | No separator training of any kind (fine-tune, per-song adaptation, new separator) and no rented machines (user: "way to specific and requires researches I'd like to avoid"). The separation-finetune plan's fine-tune step and trained routes are cancelled | [separation-finetune plan](separation-finetune-plan.md), [ML plan](research/ml-plan-2026-10.md), section 5 |
| 2026-10-20 | Separator rule revised (user, same day): fine-tuning or adapting an existing separator and feature extraction are fine; only designing and training a new separator, or a major modelling effort, is out (user: 'just not a major effort of modeling and training a new separator'); still no rented machines, so training runs on this Mac. Licences checked and accepted: SAM-Audio, Stable Audio Open VAE, X-LANCE/BS-RoFormer SW. Moises is for testing and sampling only, not training. Uploading Cambridge-MT or Telefunken audio to Moises, even for testing, is not yet ruled on; ask first. Models trained on Cambridge-MT or Telefunken audio may ship. Weathervane: no | [separation-finetune plan](separation-finetune-plan.md), [ML plan](research/ml-plan-2026-10.md), section 5 |
| 2026-10-20 | Training time (user): training that takes minutes is fine; any longer run (e.g. a C′ fold, about 6.5 h) needs the user's approval first; no week-long efforts. Applies to all models. Moises is not part of any workflow, testing included; it is used only when the user decides to, and uploading Cambridge-MT or Telefunken audio to it is then allowed | [ML plan](research/ml-plan-2026-10.md), section 5, [separation-finetune plan](separation-finetune-plan.md) |
| 2026-10-20 | Separation Step 0 (zero renders, audited): the other guitars, about 5.5 dB louder than the target (I +5.52 [+3.70, +7.24]), limit separation; a perfect class separator beats Mega-53 by only +0.30 dB SNR (band median, 12/12 bands); the four free test-time fixes all have negative point estimates, none survives Holm, so Step 3 has no candidate; YT − M −0.048 [−0.071, −0.026]. Step 1 (YG) stopped after 2,666 recorded renders by the no-training decision, with no reading | [separation results](separation-step01-results.md) |
| 2026-10-20 | Direct model gate 1 (zero renders): stem quality moves D_existing's answers far beyond the leak-draw null (+0.104 [+0.090, +0.120]) and Mega-53's stem costs +0.104 of E against the training stem (0.167 → 0.270), so GATE1 STEM: the separator route continues. The model leans on the stem (share 0.70); behind a clean or real separated stem the mix adds little or nothing (post hoc), so a stem-only model is recommended (user's decision) | [gate 1 results](direct-model-stems-gate1-results.md) |
| 2026-10-20 | Pan side as a separation hint (zero renders, synthetic pans of stage F, audited): with the side known, Mega-53's stereo stem gains +1.50 [+0.78, +2.33] (target's channel, ±0.6) and +1.35 [+0.31, +2.49] (MDX23C centre model, centred lead against hard-L/R rhythms) over its mid; ILD mask +0.6 to +0.8, Wiener on top no help (LSD +7 to +8); no gated cell reaches +2 dB, a gain to build on. Blind side picks follow the louder other guitars (right 5/19, 4/19, 0/19) and lose. The side must come from the arrangement or the user's ear; a product question | [pan screen](stereo-side-results.md) |
| 2026-10-20 | Coherence mask (stereo-side amendment 1; zero renders, audited): per-bin inter-channel phase coherence on Mega-53's stereo stem gains only +0.35 [+0.15, +0.59] on a centred lead against hard-L/R rhythms (+0.56 even on the class-perfect stem), below the ILD mask (+0.76) and the centre model (+1.35); with the ILD mask +0.69. It barely changes tone. Not pursued | [pan screen](stereo-side-results.md#amendment-1-the-inter-channel-coherence-mask-2026-10-20) |
| 2026-10-21 | X-LANCE screen (zero renders, CPU, audited): on the 164 audit mixes the denoise → gtr_mss chain ties Mega-53 fast on SNR (+0.14 [−0.11, +0.39]) and is better on mel-range LSD (−1.82 [−3.09, −0.54]) at 1.78× the CPU time: PASS, OVER BUDGET. [Amendment 1](xlance-screen-plan.md#amendment-1-gtr_mss-alone-on-the-audit-mixes-2026-10-21) (reviewed), gtr_mss alone: SNR +0.14 [−0.11, +0.39], mel-range LSD −2.30 [−3.00, −1.59], 1.01× CPU: passes the CPU legs, pending MPS timing after the pilot frees the GPU. Stage F failures shared by both (She's Gone, Colour Me Red ×2), so Mega-53 stays the fallback and the rest build stays on Mega-53 until the MPS check | [X-LANCE screen](xlance-screen-results.md) |
| 2026-10-21 | Direct model pilot (no judged renders): PILOT STEM. The stem-only D_stem beats the old recipe D0 on R_out (−0.0127 [−0.0216, −0.0039]) and D_mix (R_in +0.0223 for D_mix), and its augmentations help (−0.0115). But all pilot models are worse than a per-class constant predictor (D_stem +0.0128 [−0.0013, +0.0269], R_in). Amendment 4's learning curve: −0.017 per doubling on average (seeds about −0.028 and −0.006), projected −0.020 [−0.047, +0.007] at 20,311, likely optimistic given part C's flattening (capped −0.004; the seeds split), so PROBE CONTINUE, with step 3's MODEL STOP a real risk. Parity passed under post-hoc amendment 3; X-LANCE gtr_mss 0.988× on MPS (switch awaits the user) | [pilot results](direct-model-stems-pilot-results.md) |
| 2026-10-21 | Direct model amendment 2 in force (user): X-LANCE gtr_mss replaces Mega-53 fast for the full build (the rest, plus a re-separation of the pilot and V_sep, about 19–22 h), step 3's D_stem and R_in, and step 4's stems (D and D0 alike). R_out stays htdemucs, and the pilot's STEM verdict (read on Mega-53) carries. Mega-53 stays the fallback; stage F's three X-LANCE failure parts are listed in step 4's report | [plan, amendment 2](direct-model-stems-plan.md#amendment-2-in-force-2026-10-21) |
| 2026-10-21 | Every control (user): the generated preset must cover every setting the plugin exposes (the pack manifests), including the pedals (compressor, both drives), EQ, time effects (doubler and spring included), noise gate, room mics, pan, phase, output gain, the amp choice and every other manifest control; not only input gain, the amp's knobs and the mics. Exceptions come from the manifests, not from this decision (e.g. the room mic types have no control in the plugin's UI). The knob values of a switched-off feature all count as one setting (an off pedal at level min or max is the same setting), so training losses and knob scores must not count them as different; how is for the ML session to propose. Plans already declared (part C's E, the direct model's step 3) keep their definitions until amended. Both active routes set only `knob_ceiling.space` today, on Morgan only; the ML session is to propose how and when each covers every control | [ML plan](research/ml-plan-2026-10.md), sections 1, 4 (step 3) and 5 |
| 2026-10-21 | For a part documented as fully clean, `generate` turns the SW50R and AC20 clean starts down (`sw50rVolume` 15, `ac20Volume` 10): heard clean on the chord riff; closeness to records untested (user agreed) | [results](clean-start-breakup-results.md) |
| 2026-10-22 | Direct model, step 3 (user; amendments 5 and 6, declared before any step 3 data): the answer is each knob's mixture median, averaged over 3 seeds × 2 halves and pulled toward the per-class constant (b fitted on the early-stopping set); the right cab's silent knobs leave E; the E check is descriptive (it replaces MODEL OK/STOP). A sound-based gate decides step 3: D's preset against the constant's, each rendered and judged against the true preset on R_in (about 5.9k renders); step 4 runs only on GATE OK. Coverage of every control (2026-10-21) is the next planning item for both routes, proposed after step 3's result | [plan, amendments 5 and 6](direct-model-stems-plan.md#amendment-5-2026-10-21-the-readout-e-rewards) |
| 2026-10-22 | Direct model amendment 7 (user): the sound gate read GATE STOP (log d D − constant −0.1538 [−0.3360, +0.0284], 4 bands; audited correct, power about 46%; D − D0 −0.1266 [−0.1864, −0.0669]). Adopt any improvement, underpowered is not failed: step 4 runs anyway with its design, rule and early stops unchanged, every output labelled "run under a user override of a GATE STOP" | [plan, amendment 7](direct-model-stems-plan.md#amendment-7-2026-10-22-step-4-runs-despite-gate-stop-user-override) |
| 2026-10-22 | Direct model steps 3 and 4 (step 4 run under a user override of a GATE STOP): STEP4 NOT SHOWN. D − S on stage F −0.034 [−0.103, +0.034] (12 bands, 5 better, 7 worse; clean −0.071, crunch +0.016; power about 21% for that effect). D − D_existing −0.067 [−0.113, −0.021] (16/21 parts, mostly crunch); D − H −0.006 [−0.062, +0.050], D − M +0.011 [−0.040, +0.062]: indistinguishable from arm A's search (about 55 renders per direction) at zero renders, not shown equivalence; D − D0 −0.006. 321 renders, all checks passed. Next as the user decides: every control (#266), real mixes (#267), more bands | [results](direct-model-stems-results.md) |
| 2026-10-22 | By ear on 13 clean development parts (blind, one listener): keep AC20's turned-down clean start (9 of 12; 4 of 7 without bleed), revert SW50R's (5 of 11), no PR12 change (10 of 13 can't tell) | [results](clean-start-volume-listening-results.md) |
| 2026-10-22 | Every control, first stages (user): the coverage plan's stages 0 and 1 go ahead; a switched-off feature's knobs are left out of every loss, score and fit, with neutral values only where a value must be written (a saved preset, a search's canonical form). Whether a declared rule counts as setting a control the judge can't hear stays open; stage 0's screen informs it | [plan](every-control-plan.md) |
| 2026-10-22 | Every control is learned (user): no fixed rule stands in for a control the judge can't hear; the stage 0 screen only sets search and training priorities; switched-off knobs stay ignored. A data-quality audit starts (the user suspects the datasets need cleaning); stage 0 can run, stage 1's long runs wait for its first findings | [plan, amendment 1](every-control-plan.md#amendment-1-2026-10-22-every-control-is-learned) |
| 2026-10-22 | Real-mix test plan approved and merged (user): arm A on each part's released mix against its unity sum (same takes), about 5.8k renders; the direct model joins too (user, amendment 1: it first read "only on `GATE OK`"). It runs after the cleaning. *Since 2026-10-23: on V-real's parts (set by the ML session; the user may overrule)* | [plan](real-mix-test-plan.md), #267 |
| 2026-10-22 | Trusted data only (user): "use only what we can trust, no dirty tracks". Measurements, training, tests and listening pages use a reviewed trusted set; dirty tracks are excluded, not flagged. The user's listening is the authority for trust: the verdicts on the data-review page (amp and mic tracks, suspected doubles, DIs) define the set; rule-based measures only name candidates for that review. Supersedes the 2026-10-17 bleed decision | [ML plan](research/ml-plan-2026-10.md), section 5 |
| 2026-10-22 | Data-quality audit (zero renders): separated stems carry a median 45% of power above the matched render, and within each band the most contaminated third scores worse on the sound gate (+0.103 [+0.055, +0.156]); doubles stay in the training backings and the stored leak check misses them; DIs are clean; labels are exact renders; bleed sits in the live-room amp and mic tracks (trial 47, Sculptor's Request GTR 1: bleed, not a wrong DI) | [audit](data-quality-audit.md) |
| 2026-10-22 | Cleaning: #273 recommends rebuilding the affected examples without the offending backing tracks, not dropping them (dropping would cost a quarter to a half of D's margin from size alone). Reviewed (go, with changes); the user chose "the best approach"; implementation in progress. Zero-render checks, then a paired R_in rebuild read (no training), then the pool rebuild (about 4k renders and 3.6k separations; at most about 13.8k and 13.4k if the live-room tracks count) and 2 training seeds (about 2.5 GPU h) | [PR #273](https://github.com/YoavBZ/neuraldsp-preset-generator/pull/273), in progress |
| 2026-10-22 | Every control, stage 0 (94 renders): amp choice against a blind pick, band-weighted −0.048 (declared), part-weighted −0.044 [−0.062, −0.026] (22/24 parts, 13/14 bands; high priority); no screened control invisible to the judge, cab phase largest; Tone King's renderer repeats its stored scores. Stage 1 waits for the trusted amp-track list from the user's review (not the rebuild) and runs on trusted parts only | [results](every-control-stage0-results.md) |
| 2026-10-22 | Data cleaning for the direct model (user): use only what we can trust, no dirty tracks; go with the rebuild route after review (an independent review: go with changes, all applied). Untrusted backing tracks (another take of the target's part, confirmed by pitch, or a session-level take of the part at or above −30 dB of its own track) leave each section's backing; examples are rebuilt, not dropped. Step 0 (zero renders, injection-checked) and step 1 (a paired R_in rebuild read on step 3's model, zero renders) are built; step 2 retrains D_stem on the rebuilt trusted pool | [plan](data-cleaning-options.md) |
| 2026-10-23 | Cleaning (user): "Let's only keep clean ones for now"; examples with any flagged take or bleed stay out of training and the trusted test set; the rebuilt guitar doubles count as clean; Kimock and Swatkins stay out of the trusted R_in for now; not-loud bleed returns only if data size forces it | [decision](data-cleaning-options.md#the-users-decision-2026-10-23) |
| 2026-10-23 | Trusted-data plan approved (user: "Sounds good"): self-built mixes for training and development, V-real as the final development test, the ear last; every measured verification fail is excluded (amends ML plan §5); T0–T2 run (about 16–23k renders, 8.8k separations, about 2 h of training), T3 decided after T2; a tie at T2 picks the self-built set. Set by the ML session, the user may overrule: Kimock and Swatkins stay out of K, stage F shrinks to V-real, other guitars are DI renders only, controlled bleed is off, and the plan's amendments apply (the cleaning plan's step 2 becomes T2's SES arm, every-control stage 2D becomes T3, read on K and V-real, and the real-mix test runs on V-real's parts) | [plan](trusted-data-strategy-plan.md#recorded-decisions-user-2026-10-23), #280 |
| 2026-10-23 | Trusted data, T0–T2 code (reviewed and re-reviewed, fixes applied; nothing run): the verification standard (A2 keeps the plan's 12 dB pass, 3.3–12 dB to the ear; 11 known amps re-derived from the target-vs-DI measurements, less the pairs whose DI the ear rejected), a processed-DI check on the user's sitting-1 DI verdicts (30/35 in-sample, 26/35 leave-one-out; never decides an unheard DI alone), T0's lists, ear queue and re-reads, T1 and T2. A zero-render dry run: Eggy's DIs heard processed (SYN-E cannot run), V-real 11 parts in 7 bands pending the ear, an ear queue of 195 items before K and T2 can run. *T0 ran later the same day (step 0)* | [design](trusted-data-t0-design.md) |
| 2026-10-23 | New sources (user): Blue Manic "Acomatay" (Cambridge-MT, 5 DI + amp pairs, 20.2 min of DI) downloaded as a reserved test band (ledger `cambridge-new-test-band-bluemanic`; the user's test-first rule for new Telefunken DI + amp bands, applied by the ML session); EGDB's 240 DI clips (107.5 min) downloaded for training only, and only once its DIs pass the DI checks; GOAT's access requested on Zenodo by the user. Downloads through the user's browser at their request (user: never use Chrome without explicit approval) | [inventory](research/di-source-inventory-2026-10.md) |
| 2026-10-23 | The review before the ear (requested by the user; set by the ML session, no user decision in it): two multi-agent reviews, of the trusted-data change and of the whole program (11 reviewers, each finding checked by a skeptic: 73 confirmed, 23 plausible, 6 refuted). Fixed in code before the ear, zero renders: the ear's import keeps earlier exports and needs the sitting-1 export; an "unsure" answer no longer clears a DI; a DI waits while a flagged window is unheard; other guitars no longer sit 3 dB low against the stems; same-part doubles take the target's settings in SYN and K; a refused T2 example no longer blocks training; a re-plan cannot reuse stale renders; the T2 reading waits for complete renders; every-control readings decide on the declared band-weighted interval. Restated: T2's power at 7 bands (about ±0.036); the step 3 gate on trusted rows (about −0.016, 2 bands); the flat 5k-to-20k curve. The open decisions above list what is the user's | [record](research/program-review-2026-10-23.md) |
| 2026-10-24 | The review's four decisions before the ear (user, each as the ML session recommended): Quicksand ElecGtr2 and Today's The Day ElecGtr07 stay excluded on their measured fails (sitting 1 judged their DI clips, not these targets); the plan's by-ear stem spot-check joins this sitting (one backing-track clip per scanned session, the passing stem nearest the floor; a session's stems are used once it is heard clean, and a guitar heard holds them all); every DI is heard before it counts (a window heard clean, or its pair heard as an amp take); the song-blind per-class constant is one more V-real arm at T2 (about 66 renders per arm; about 231 with SES, SYN and 33 priming), read beside the primary | [design](trusted-data-t0-design.md#the-users-decisions-2026-10-24) |
| 2026-10-24 | PR #286 verified on this machine (its 10-step checklist; all passed) and fixed after an independent review: on one ear-page card the latest touch across all exports stands, and a card never touched in a browser holds no answer (an export from another browser could have erased answers); a target's measure DI is heard first too (6 `di_unheard` cards, part 6); stems fold once by channel count; notes on retired cards are kept; `check --retire` never retires an answered card. The ear pages are parts 1–6, 202 live cards (rebuilt to 4 parts in the row below) | [design](trusted-data-t0-design.md) |
| 2026-10-24 | User decisions (ML session): Cnoc An Tursa stays out of K (a side check at most); SYN-E dropped from T2 until a clean-class DI source passes the checks. The ear pages were rebuilt to the 202 live cards (4 parts, nothing to skip; old pages kept in `old-v1/`); Blue Manic's mix preview downloaded | [design](trusted-data-t0-design.md) |
| 2026-10-25 | New sources (user): five Cambridge-MT sessions downloaded and recorded as **training** bands before any audio was opened (ledger `cambridge-new-training-bands-2026-10-25`; `clean_di.TRAINING_DOWNLOADS`): Ember Rev, Empty Signifier, Goran Levi, Mòpia, Sören, 9 electric DIs. T0's checks: D2 passes 4 of 9 (Ember Rev clipped, Empty Signifier ElecGtr1DI hum, Sören gated or edited); Goran Levi's amp track is a processed copy, not a miked amp; Mòpia is a scope worry (D4 flags both DIs). The user's ear page (part6, 16 cards) is pending | [inventory](research/di-source-inventory-2026-10.md#cambridge-mt-newer-host-listing-2026-10-25) |
| 2026-10-25 | T0's ear done (the user heard all 202 cards; one `lists` run with the sitting-1 export): targets 17 verified, 42 excluded; DIs 46 verified, 13 excluded; V-real 10 parts in 7 bands (3 clean parts in 2 bands); knob ceiling 2's 7 parts verified; T1's K is Adam Buckley and Dark Ride (Kimock's and Swatkins' 4 DIs all heard processed); training 27 DIs in 8 bands, 181 sections, only 1 clean-class and 1 crunch; stems 167 usable in 14 sessions, 5 sessions held. Let's Dance ElecGtr4 (user, 2026-10-24): the leak is in the DI, the target is excluded and the DI is not clean. Open before T3 (user): clean-style DIs from new sources. T1 started the same day | [outcome](trusted-data-t0-design.md#t0-outcome-2026-10-25) |
| 2026-10-25 | Backings and spot-checks never use click, metronome or talkback tracks (`NON_MUSICAL` in `verify_tracks`, PR #289): Split Brow's BAND CLICK had passed the stem scan; usable stems 167 → 166, nothing else moved | [design](trusted-data-t0-design.md) |
| 2026-10-25 | T1 audited: K − V_sep +1.63 dB rested on a 1-df band interval (section-clustered [−0.31, +3.56]); 63 examples missing other guitars carried about +1.2 dB (without them +0.42, [−0.89, +1.72]), and near-silent renders were lifted up to +43 dB. No cleaning gain established; no realism lever follows. Fixed (zero renders): an active guitar that cannot be rendered leaves its example out of every arm, a render below −50 LUFS refuses its example, under 3 bands the section-clustered interval is primary. Re-read: the rule leaves out all 812 (parts with no DI play everywhere); on parts with a DI only, 452 read +1.67 [−0.15, +3.49]. T2 under the rule: 3,955 candidates in 3 bands; a user decision before T1 or T2 runs again | [design](trusted-data-t0-design.md#t1-audited-2026-10-25) |
| 2026-10-25 | User decision (in chat, "Sounds good, go ahead" to the ML session's option 1): in self-built mixes an active guitar that cannot be rendered is the session's own recorded amp track(s), at the session's balance, after an automatic leakage check (other-instrument bleed under −30 dB by the cleaning plan's take estimator, read once per session from non-guitar tracks only; a source it cannot be trusted on fails the track; no listening), else the example is left out; examples with more active guitars than the cap of 4 are left out too; only K's and SYN's backings change. After the independent review's fixes, dry run: every amp track fails as unmeasurable; T1 keeps 0 of 812; T2 keeps 5,154 candidates in 4 bands outside early stopping (pilot reachable, narrowly). T1 must be re-planned and re-run before T2 (K's mixes change); as it stands it holds no example | [design](trusted-data-t0-design.md#rule-1-after-the-users-decision-2026-10-25) |
| 2026-10-25 | User (in chat), asked whether T2 should run on 4 bands without amp tracks after the reviewed bleed check (PR #290) cleared none of the 23: "I prefer reliable data and additional/longer runs than data that can't be fully trusted". T2 started at 17:54 on 5,154 candidates in 4 bands (pilot 5,000, no amp tracks; Rebuild The Evil and The Long Wait drop out). Following from that answer, T1's re-run is waived, not passed: K is empty under the reviewed rules, so T2 reads no E on K, and K and the T3/T4 sound gate stay open. The ML session's proposal, approved after review: the realism question is read inside T2 (primary SYN − SES on V-real, plus a zero-render T2-side stem read, a ceiling check at best); the data gap (left-out dense sections) is read by two zero-cost diagnostics declared now, and an SES arm with the dense sections is pending the user's OK; a leakage measure that resolves sparse sources is built after T2 if they show the gap matters, or when T3/T4 needs K | [design](trusted-data-t0-design.md#t1-waived-and-the-realism-check-moved-into-t2-2026-10-25) |
| 2026-10-25 | Option (c) approved by the user (in chat, "Approved if you suggest following this approach", after the ML session suggested it): the SES-ALL arm, SES's recipe, seeds (20261042, 20261043) and early-stopping set on a 5k draw (seed 20261104, stratified by band) from every T2 candidate before rule 1 and the cap, read as SES-ALL − SES on V-real; 2 runs of about 1.5 h, about 60 V-real renders plus 30 priming, no separations; run after T2's chain, adding to its records. Built the same day before any T2 result, with the T2-side stem read (section-clustered primary; a ceiling check, never a realism certificate), diagnostic (a) (V-real split at 5 or more playing guitars, a median split of the parts' counts) and the `report` fix (T1's 812-example read labelled superseded). Diagnostic (b), read: left-out candidates are denser (mean 3.82 playing guitars against 2.90 kept), mostly Rebuild The Evil | [design](trusted-data-t0-design.md#t2s-additions-as-built-2026-10-25) |
| 2026-10-26 | New sources (user): 13 Cambridge-MT metal and hard-rock sessions (7 bands) recorded as **training** sessions before any audio was extracted (ledger `cambridge-new-training-bands-2026-10-26`; `clean_di.TRAINING_DOWNLOADS`, pending until a verified list admits a DI). High gain may train; parts heard as too heavy stay out; tests stay clean to crunch. Acoustic DIs and MIDI renders are not DI rows (`INTAKE_NOT_DI`) | [inventory](research/di-source-inventory-2026-10.md#metal-and-hard-rock-training-intake-2026-10-26) |
| 2026-10-26 | T2 read (audited; every row recomputed from the V-real groups). Primary SYN − SES on V-real +0.019 [−0.001, +0.040], 7 bands: a tie, so SYN is picked by recorded decision 4; SYN leans worse (5 of 7 bands; leave-one-band-out +0.013 to +0.026). SES − constant −0.031, SYN − constant −0.012; against S, SES +0.012, SYN +0.031: neither arm beats S or clearly beats the constant. Follow-up, descriptive: SES-ALL − SES −0.026 [−0.070, +0.018], a broader draw (2 more bands, one band carries it), not a density test; diagnostic (a) shows nothing; the stem read finds SYN's stems not cleaner than SES's (a ceiling check only). Decision 5, T3 on a tie, is open for the user | [design](trusted-data-t0-design.md#t2-outcome-2026-10-26) |
| 2026-10-26 | Parts 5 and 6 heard (user), read by `verify_tracks lists` (code, no hand edits). Window re-check: all 22 cards clean amp. It Was My Fault ElecGtr1 and Nosso Mundo ElecGtr03 are recovered, each on its re-check windows only, with its crop re-cut to a heard window. Signs ElecGtr6 stays pending: those cards never judged its DI, so part 8 (3 DI cards) asks. Targets are now 19 verified, 1 pending, 39 excluded. Signs ElecGtr6 checked: not a copy of its DI. The other three stay excluded; their answers are informative only. New bands: **1 new training DI from 5 bands** (Empty Signifier 20_ElecGtr2DI, heard clean, a high-gain part; its DI-and-amp pairing was never heard); Mòpia ×2 and Goran Levi heard processed. V-real (10) and knob ceiling 2 (7) unchanged | [outcome](trusted-data-t0-design.md#parts-5-and-6-heard-2026-10-26) |
| 2026-10-26 | Scope refined for training (user): high-gain songs can train, as long as too-heavy songs don't interfere; testing and perfecting stay clean/crunch-focused. High gain no longer drops a training source ("scope by ear" screens out only extreme cases); readouts stay clean/crunch-weighted and per class. The 2026-10-25 scan's metal sessions outside the held-out sets, 11 sessions from 6 bands (V.M.GY is set-3 held out), plus DGX ×2, become possible training candidates. With the user's yes, these 13 were downloaded on 2026-10-26 and are under intake on branch `ml/metal-intake` | [scope](#scope-user-decision-2026-10-10) |
| 2026-10-26 | Decision 5 (user): T3 goes ahead on T2's tie. T3's plan declared the same day, before any T3 data (every-control amendment 2 and the T3 design; ledger `trusted-data-t3`; pending review, nothing run): 115 Morgan controls learned, switched-off knobs masked out of loss, scores and fits; F5 (T2's examples with full-space labels against a today's-space model on the same examples, the gate) then F20 (20k, high-gain sources at most 50%); primary D_F20 − S on V-real (up to 12 parts), band-weighted, 90% band-clustered, per class; a shared, larger fit set and no-pull rows fix T2's pull caveat; about 58k renders, 22k separations, 5–6 h MPS. Open: clean and crunch sources for F20 | [design](trusted-data-t0-design.md#t3-declared-2026-10-26-nothing-run) |
| 2026-10-26 | T3's F5 read (audited; every row recomputed). The gate D_F5 − D_core5 +0.079 [−0.065, +0.224], 2 bands better and 5 worse: not shown, so F5 stops and F20 runs only with the user's yes. One part (Colour Me Red ElecGtr03, +1.015) drives it through the time effects and spring, whose heads learn nothing (FS5 switch AUCs 0.49–0.56; reverb read on in 54 of 66 directions); with that family at S the gate is −0.0075 (a post-hoc re-read, not declared; interval holds 0). D_F5 − S +0.088, D_core5 − S +0.009, D_F5 − constant −0.004; the amp head is near chance. Integrity checks passed; 785 of 4,974 full twins dropped as near-silent; 6,246 renders. Output gain is set by loudness matching, not predicted (user). Proposed next: a zero-render readability check, about 70 renders with unreadable controls at S, then F20's decision | [outcome](trusted-data-t0-design.md#f5-outcome-2026-10-26) |
| 2026-10-26 | F5 follow-up approved (user) and declared before any of it ran (ledger `trusted-data-t3` amendment 1): R0, each D_F5 head's readability on FS5 against the constant (AUC, E, accuracy; readable when its 90% interval excludes chance; zero renders); R1, D_F5 with every unreadable head at S against D_core5 on V-real-11 (99 renders), post hoc and descriptive; F20's fixes declared (redraw near-silent draws, one device per pair, unreadable heads at S instead of their prior). Writing S for an unreadable control may conflict with amendment 1: the user's call. R0 read: 20 of 116 heads readable on FS5 (5 of 85 knobs, 14 of 28 switches, the amp choice, no mic) | [design](trusted-data-t0-design.md#f5-follow-up-readability-r0-and-the-unreadable-controls-at-s-r1-declared-2026-10-26) |
| 2026-10-26 | Parts 7a, 7b, 8 and 9 heard (user), read by `verify_tracks lists` with every export (code, no hand edits; `t0/` backed up first; the runs waited for T3's R1, whose plan holds the lists' hash). Part 8: Signs ElecGtr6's measure DI heard clean on all 3 windows, so Signs is verified on all 5 re-check windows; targets 20 verified, 0 pending, 39 excluded. T3's frozen membership stays V-real-11; a future plan would see V-real-12. Metal intake: tone cards 5 too heavy (Daimon B "Broken Again", Dark Illusion "Evil Bones", Inhumanity Vortex "Cybermod", Serapis ×2: all 30 of their DIs out) and 5 high gain; DI cards 76 clean, 1 processed, 1 unsure (both in too-heavy sessions). **50 of 89 metal DIs admitted, every one high gain** (DGX's 11 by the DI-only rule). Part 9: all 13 Strobe/MekaPhil DIs heard clean and admitted; every style question left blank (the user: style can't be judged from a DI), so they counted as high gain under the merged rule (changed 2026-10-27, PR #306: 11 "unknown", out of the high-gain cap; Timeless Part 2's 2 clean). Intake 64 admitted, 52 excluded, 0 pending. An F20 pool would be about 96.2–96.3% high gain with "unknown" left out, or 96.6–96.7% with "unknown" counted as high gain (the worst case), against 96% of today's 181 sections; the clean/crunch shortage is nearly unchanged. DI inventory not rebuilt (no training draw is planned) | [outcome](trusted-data-t0-design.md#parts-7a-7b-8-and-9-heard-2026-10-26) |
| 2026-10-27 | Part 9's DI-only DIs with no style or song tone are "unknown" (user): their own T3 gain group, left out of the high-gain cap's sums, and at most 25% of F20's draws (a design constant the user may overrule). `plan` prints the high-gain share both ways. A song's amp track heard alone sets its DI-only DIs' class: Timeless Part 2's 2 DIs become clean at the next `lists` run. The other Strobe/MekaPhil songs are DI only. DGX and the metal sessions keep high gain. A per-song mix page was built and dropped as a worse repeat | [design](trusted-data-t0-design.md#part-9s-di-only-dis-unknown-or-the-songs-tone-2026-10-27) |
| 2026-10-27 | `lists` re-run after PR #306 (01:17, code, no hand edits): Timeless Part 2's 2 DIs read clean from its amp track's tone. The admitted intake DIs are 51 high gain, 11 unknown and 2 clean; T0's targets, DIs, V-real and stems unchanged | [design](trusted-data-t0-design.md#part-9s-di-only-dis-unknown-or-the-songs-tone-2026-10-27) |
| 2026-10-27 | R1 read (post hoc, descriptive; audited, every row recomputed; 99 renders): D_F5 with its 96 unreadable heads at S − D_core5 +0.062 [−0.080, +0.204], 4/3 bands, crunch −0.013; against S +0.071, against the constant −0.022, against D_F5 with time effects and spring at S +0.070. The delay's switch (AUC 0.557, lower bound 0.505) stays on in 29 of 66 directions and Colour Me Red ElecGtr03 drives it again, +0.846 against D_core5 (+0.949 against D_F5 with time effects at S, the better evidence that delay is the cause); "delay is the cause" is the best fit, not proven. The user (the amendment 1 question): R1 is a measurement only; writing S for unreadable controls is not adopted as the method | [R1 outcome](trusted-data-t0-design.md#r1-outcome-2026-10-27-99-renders-post-hoc-and-descriptive-audited) |
| 2026-10-27 | Tone-information probe (approved by the user; declared first; zero renders; ledger `trusted-data-t3` amendment 2): a linear probe reads 86 of 116 heads from the target render, 30 from the self-built mix, 20 from the X-LANCE stem. The separator does not recover what the mix masks (a 66-head gap); level, finer features and the DI explain none of it. Faint labels explain part of the delay's weakness only | [probe](tone-info-probe.md) |
| 2026-10-27 | Plan brought up to date: next, in order, (a0) a zero-cost linear probe on mix plus stem, (a) a mix-aware input (no new training renders), (b) an X-LANCE fine-tune on the self-built mixes (pending the user's yes), (c) audibility-aware time-effect labels, (d) F20 (waits for the user's yes); the open decisions in one list | [step 0](#next-in-order) |
| 2026-10-27 | The user said yes to all four next steps (in chat, "Yes for all"): (a) D_F5mix, (b) the X-LANCE fine-tune, (c) the audibility measurement, (d) F20. (a) ran the same day and was audited: the mix input is not shown better and leans worse (D_F5mix − D_F5-noaug +0.059 [−0.012, +0.130]), best fit, not proven: the second drive pedal's switch on real songs; the stem stays. (b) and (c) are declared and reviewed before they run; (c)'s relabelling waits for the user's three rulings; F20's plan waits for (b) | [outcome](trusted-data-t0-design.md#d_f5mix-outcome-2026-10-27-165-renders-audited) |
| 2026-10-27 | Audibility measurement (ROADMAP (c)), the fresh run audited: 23–59% of "on" effects sit below τ in the mix; delay reads better from the mix as A_e rises, mixed with effect size; tremolo reads weakly at every level; A_e measures the judge's render-to-mix sensitivity, not audibility as such; the doubler also runs on across renders (joins the V-real caution). The ear page went to the user; nothing relabelled | [outcome](trusted-data-t0-design.md#audibility-outcome-2026-10-27-fresh-run-2686-renders-audited) |
| 2026-10-27 | The user's direction (in chat): sound-alike presets are acceptable; barely audible effects barely matter; effects might later be adjusted from the song research. Read as a sliding audibility weight for (c)'s relabel (declared and reviewed before it runs). A second ear page with exposed-guitar pairs was added beside the dense one (zero renders, PR #319) | [(c)](#next-in-order) |
| 2026-10-28 | X-LANCE fine-tune (ROADMAP (b)) outcome, audited: D_F5ft − D_F5-noaug +0.078 [−0.025, +0.181] on V-real, not shown, leans worse; the fine-tune mostly shrank its output (F5 median about 12 dB under the target guitar, −14 to −6 dB in three bands; Ale Lak's stems louder than the target but still worse than silence), so its +5.2 dB over the stock stem is not separation; tone probe 22 against the stock stem's 20 (per head the stock stem is reliably better on 5, the fine-tuned on 3). Not adopted; F20 keeps the stock stem; the route is not judged | [outcome](trusted-data-t0-design.md#d_f5ft-outcome-2026-10-28-99-renders-audited) |
| 2026-10-28 | Clean/crunch-led pool (user: "Yes for all", after an independent review and a re-check): the trusted pool (T2/F5/FS5) is 4 heavy bands with no clean or crunch song, because stage F's 12 bands are kept out of the pool (7 are V-real), the other usable bands' DIs were heard processed or fail D2, and cleaning, rule 1 and the cap removed the rest. Decisions: A Adam Buckley trains (leaves K); B release sets 1–2's held-out Cambridge sessions, set 3's Dunning Kruger and Silona, and set 5's Hazael and Peter White into training (never tests again); C re-download set 5's backings; D heavy at most 20%, no high-gain sections (Death Of A Romantic and Hollow Ground out); E the ear sittings; F step 3's training. The leak rule becomes per example, replaced guitars only, session-level readings. V-real-11 stays the test. F20 re-planned after step 3 | [plan](clean-crunch-pool-plan.md) |
| 2026-10-29 | D_F5bk outcome, audited (clean/crunch pool step 3, the backing fix alone: F5's examples remixed under the per-example leak rule after the ear heard no guitar in its 5 backings): D_F5bk − D_F5 −0.008 [−0.076, +0.061] on V-real-11, 4 of 7 bands better, undecided; femme +0.157 and let-s-dance −0.162 cancel, the other 5 bands within ±0.03; co-primary (time effects and spring at S) −0.018 [−0.088, +0.051]; still behind S (+0.080). The per-example leak rule was already the pool's recipe (step 1); D_CC is the arm left | [ledger](dev-test-ledger.json) `trusted-data-t3` `amendment_6_outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-29 | The pool's data checks audited (the user's doubt, an independent audit, reviewed fixes in amendment 1, PR #329): the amp-bleed check had passed 0 of 79 amp tracks (three logic bugs in its verdict), D4 overrode heard-clean DIs, step 0's D2 rejected whole DIs for one window, part A's hiss screen flagged about 270 sections. Amendment 1 fixed the bleed verdict, D4 and D2: 89 sections with the bleed check on, 161 (51 clean) with it off, against 38 before. The ear backed the audit: part 14, 22 of 23 rejected items clean; part 15, 15 of 17 D2-rejected DIs clean. User decisions: other instruments' bleed does not rule out a background amp track (target-guitar checks stay); hiss no longer screens sections; both go into amendment 2 | [plan](clean-crunch-pool-plan.md), [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` |
| 2026-10-28 | Clean/crunch pool progress (zero renders): step 0's intake checks (80 DI rows in 21 sessions; most fail D2), set 5's backings re-downloaded, step 1's per-example leak rule merged (PR #323), step 2's groundwork merged after an independent review and re-check (PR #324): the 19 released sessions pass `refuse_held_out` under their band and are barred from every later test (`refuse_test`, `set3/set5.parts` by default); one pool entry point bars V-real's 7 bands; set-5 parts whose amp tracks are another part's (BKS "Too Much" 4a, "Bulldozer" 6a) are dropped; Fytakyte "Too Much" is spent for testing and never trains. Ear page part 11 (120 cards) sent | [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | D_CC outcome, audited (clean/crunch pool step 3: 294 sections from 33 target DIs in 9 bands, 50 DIs passed the checks; 17,661 pool renders, 3,034 separations plus 1 redo, 165 V-real renders): D_CC − D_F5 +0.090 [−0.011, +0.191] on V-real-11, 1 band better and 6 worse, undecided and leaning worse (clean +0.015, crunch +0.120); part-weighted (descriptive) +0.090 [+0.006, +0.175], 9 of 11 parts worse; co-primary +0.094 [−0.014, +0.201]; also behind D_core5 (+0.169), S (+0.177) and D_F5's constant (+0.085) (descriptive). No bug; the loss is mostly (post hoc, descriptive) both drives off in all 14 pr12-crunch directions and one part (femme ElecGtr5, +0.363). Confounds: 2,699 + 334 examples against D_F5's 3,467 + 722, a seed whose best epoch was 9 of 14, amp-track stand-ins in 44%. Next: step 4's listening page; per-seed answers, pedals at S with D_CC's own constant, and a size-matched top-up wait for the user | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | Step 4's listening page, audited and sent (clean/crunch pool; ROADMAP (c)'s ear check of tau on clean/crunch mixes): 71 pairs measured with the fresh-process recipe (266 renders, 30 of 30 repeats bit-exact); below tau delay 10 of 22, reverb 8 of 24, tremolo 1 of 10, pr12 spring 7 of 9, sw50r spring 1 of 6; the page holds 25 items (22 pairs, 3 catches), build a04ae2e282a3. Caveats: 13 items from one song, 4 songs in 3 bands. Nothing decided; the answers wait for a declared reader | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_3_outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | Step 4's answers, audited (read under amendment_3's declared reading, descriptive): 21 same, 4 maybe, none different; all four anchors same, one of 3 catches maybe. The page checked out (all 50 clips rebuilt). Its own checks did not come out, so tau is not placed by ear; nothing suggests switches below tau are audible (the anchors were not heard either, so the sitting cannot show this); the relabel's reader is still unwritten. The delay anchor is a runaway delay (a steady whine, its stored target too); a zero-render scan finds runaway delay targets (mostly feedback 0.75 or more) in about 2% of both pools (D_CC 64 of 3,033 kept: training 58 of 2,699, FS_CC 6 of 334; D_F5 87 of 4,189: F5 70 of 3,467, FS5 17 of 722); one delay-off target per pool is flagged (801570, 356). Excluding them is the author's reading of the trusted-data rule (the labels are correct settings, the audio is not a usable target) and thins high-feedback delay draws; they are refused and redrawn in the next build (F20, to be declared and reviewed in the re-plan); D_CC and D_F5 stand as read, with that caveat. The user is asked to replay items 4, 13 and 17 | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_3_answers`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The user said yes (in chat, "Yes for all") to D_CC's two cheap follow-ups and to the ElecGtr8 shift; declared before any run (ledger `amendment_4`, code `cc_readout` followup-*, `cc_build` shift), they run once reviewed: (a) each seed's own answer on V-real-11 (zero renders; drive switches, inputGain and amp head per seed against D_F5's stored per-seed answers); (b) D_CC with its pedals at S and D_CC's own constant (165 renders; four descriptive rows); (c) Forkupines Sugar Faith ElecGtr8's DI read from a copy delayed by 129.83 ms, in the next build only and only if the alignment check on the copy reads about 0 ms. The size-matched top-up stays unplanned | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_4`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The user said yes (in chat, "Yes for all") to a drive-pedal listening page. Declared before any render (ledger `amendment_5`, `learn/cc_drive_page.py`): step 4's qualifying examples less the runaway-flagged (43), drive pedal 1 on in 12 and drive pedal 2 in 12 (24 pairs, 19 examples, 5 bands; 11 of the 24 pairs from one song, The Travelling Band's "Quicksand"); step 4's r_on' reused for 14, each checked by a bit-exact repeat; 96 new renders. A new player loops both mixes and switches between A and B at once; at most 21 items (about 10.5 min): at most 14 pedal pairs, 3 catches, step 4's loudest reverb and sw50r spring pairs as checks, and a catch under each check's title. Heard means "They differ" ("Maybe" reported beside). A check heard here but not on step 4's page is consistent with the old format hiding differences, not proof (only the checks carry those titles, it is a second hearing, the listener may know them). The author dropped the separate replay of items 4, 13 and 17 (reported to the user 2026-10-30); item 4 (900215) is a dirty (runaway) example and is not re-used. Descriptive; decides nothing | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_5`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | D_CC's follow-ups read, audited (ledger `amendment_4`; zero renders for (a), 165 renders for (b)): both seeds' answers turn the pr12-crunch drives off (answers only, not rendered; drive2 on in 2 and 0 of 14 directions; D_F5 12), so seed 20261043 alone is not the cause; drive2 is on in 52.7% of D_CC's pr12-crunch labels and its probability there is 0.42–0.50, so a 0.5 readout turns it off. The sound rows are of the pooled answer: D_CC with its pedals at S − D_CC −0.076 [−0.142, −0.011], all 7 bands better (V-real-10 −0.072); pedals at S in both, D_CC − D_F5 +0.015 [−0.028, +0.057] (undecided): the loss is mostly the pedal answers (with the Wall Of Death band left out, all of it: −0.045 against +0.044). D_CC − its own constant +0.103 [+0.051, +0.155], all 7 bands worse; D_CC's constant − D_F5's −0.018 [−0.057, +0.021] (descriptive). For F20's re-plan: the readout of near-chance switches and beating the constant. The ElecGtr8 shift (c) runs within the next build | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_4_outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The drive-pedal page, rendered, audited and sent (ledger `amendment_5`): 96 renders (48 priming), 19 of 19 repeats bit-exact, none refused; median A_e drive pedal 1 0.081, drive pedal 2 0.093, one pair per pedal below tau. 17 items, about 8 min (10 pedal pairs, 3 catches, step 4's loudest reverb and sw50r spring pairs as checks, a catch under each check's title). Caveats: 10 of 17 items from one song ("Quicksand"); in drive pedal 2's loudest pair the guitar sits 5.9 dB lower with the pedal off; the pairs near tau are not physically small. Answers pending; F20's re-plan waits on them | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_5_outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The user (in chat): "The mixes make it harder to distinguish, please only the guitars if possible", then "Same for the previous effects listening page". Guitar-only pages declared before any is built (ledger `amendment_6`, `learn/cc_solo_pages.py`, zero renders): part 1, the drive page's 17 items; part 2, step 4's 25 items with its runaway item 4 (900215) replaced by the loudest non-runaway delay pair (803054, A_e 0.447, its reverb on too); each clip the stored render alone (no backing, other guitars, stand-ins or mastering) at −23 LUFS, in the A/B player, new ids, order and A/B draw. The guitar plays in 96–100% of each on clip and 87–100% of each off clip; the solo clips differ more than the mixes did for 12 of 12 part-1 pairs and 21 of 22 part-2 pairs (drive pairs −2.7 to −14.4 dB, step 4's pairs −5.9 to −29.0 dB); the AAC coding error sits 12.4 dB under 801921's reverb pair difference. Heard means "They differ". The answers roughly bound audibility in a song from above, except where the switch changes the guitar's balance in the mix (levelling removes it); against step 4's in-mix answers masking is confounded with the old sequential player and a repeat hearing; they cannot show whether a switch is heard in a song, nor tau. The drive page's in-mix version is not needed now; F20's re-plan waits on these answers. Descriptive; decides nothing | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_6`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The guitar-only pages, built, audited and sent (zero renders): part 1, the drive page's 17 items; part 2, step 4's 25 items with 803054 in place of the runaway 900215. All 84 clips rebuilt from the hash-checked stored renders, the guitar alone in each, every clip at −23.00 LUFS, catches byte-identical, the in-mix pages and keys unchanged; smallest AAC margin 23.1 dB (part 1) and 12.4 dB (part 2, 801921's reverb pair). Caveats: back-to-back items on one excerpt in part 2; 800877 (its pair and its catch) and 802682's sw50r spring pair in both parts (800877 with the same A/B order); levelling removes the switch's level drop (801895 5.9 dB). Answers pending; F20's re-plan waits on them | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_6_outcome`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-30 | The guitar-only pages' answers, audited: catches 8 of 8 "same"; 5 of the 6 distinct checks and anchors heard (not 802682's sw50r spring: its long-term spectrum differs by about 1.1 dB, the heard 803054's by 1.2 dB, so that does not explain the miss); 25 of the 26 pairs near tau not heard (21 same, 4 maybe; the exception 802350's tremolo, A_e 0.0039, solo J 2.30); all 8 near-tau drive pairs and all 8 spring pairs same. The heard pairs are the top solo-J pairs in each part (AUC 1.00; A_e 1.00 and 0.81), but the edge over A_e rests on one item (802350) and no single solo-J cut works across effects. The listener's note: items with several effects are harder ("13 baseline is 12 with tremolo on so its delay is barely noticeable, if any"); 33 of 34 pairs have another effect on in both clips, by design (one effect switched in the full setting, the context the labels need; an isolated-effect page is not planned). Caveats: part 1 answered fast (8 of 16 under one 10-s loop), repeats across the parts, small n. Readings: the format works on the guitar alone; most heard pairs sit well above tau and one below it was heard (802350's tremolo, A_e 0.0039); as declared, this does not place tau. F20's re-plan comes next, for the user's yes, and declares how, if at all, these answers are used. Decides nothing | [ledger](dev-test-ledger.json) `clean-crunch-pool-dcc` `amendment_6_answers`, [plan](clean-crunch-pool-plan.md) |
| 2026-10-31 | The pipeline fix plan run (the user: fix and verify every finding of the pipeline review, each on its own, relying only on parts already verified). Reviewed four times, results audited three times. The model learns the tone from the clean guitar: −0.241 [−0.318, −0.165] against S by sound on 2 held-out songs, also told a wrong amp; by knob every one of 9 bands in a 5-fold new-song test. Two blockers located: any backing erases the skill (the other guitars and the separator add no further loss; more backing variety recovers 27% [13%, 42%]); on V-real's real amp tracks no transfer is detected (+0.153 [+0.039, +0.268] against S, mainly the core tone; real parts' presets sit at the training prior's edges about 3× as often as its labels). Fixed or verified alone: the doubles, early stopping, the class input, the by-sound read. Ruled out as blockers: the network, the pull, the switch readout for a model that reads, mastering for the guitar. About 9,010 renders, about 4 h of MPS. Community presets: recommended as draw centres for the next build, pending the user's yes. Phase 5 (the two blockers' fixes) waits on the user | [plan](pipeline-fix-plan.md) findings log F1–F28, [ledger](dev-test-ledger.json) `pipeline-fix` |
| 2026-10-31 | Pipeline fix phase 5 (the user's "Continue"). Blocker 1: backings from 13 more songs recover about half of the backing's loss on the held-out songs (0.50 [0.29, 0.73], two seeds; 8 backings recovered a quarter). Blocker 2: the stock amp-track bleed check fails bleed-free reamped tracks through its power sum, so the pool's recorded amp tracks were not used; on BKS's reamped tracks (real amps, known playing) the clean-input model is +0.066 [+0.030, +0.102] against S, so part of the real-amp gap is there even with known playing. Re-centred on S, the model's real-amp penalty is gone and its per-track readings lean better (−0.029, undecided). About 2,160 renders, 20 min of MPS. Next: 5B.2, labels that reach real-amp tones | [plan](pipeline-fix-plan.md) F29–F31, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_5a*`, `phase_5b1*` |
| 2026-10-31 | The user approved community presets as draw centres for the next build (after a zero-render placement check; each download asked first; licences the user's) and the Morgan Amps Suite X update after 5B.2, behind a bit-exact parity check | [plan](pipeline-fix-plan.md) phase 5 |
| 2026-10-31 | Morgan Amps Suite X and Tone King Imperial MKII X (user-installed, both checked by the user to load the presets these tools write): generated presets also go to the X User folders; Morgan X presets are read as the `morgan` pack, with sections from the file's tree; Tone King X's own layout is not read yet | [installing](../reference/installing.md), 0.7.120 |
| 2026-11-01 | Pipeline fix 5B.2, audited (labels that reach real-amp tones; the user's question on random draws). On BKS's 40 reamped units a true-DI search finds a setting better than S on all 40, by 0.35 on average (−0.349 [−0.437, −0.261] by DI). S moved by the other performances' search labels wins −0.133 [−0.229, −0.037]; the model trained with those labels as real rows reaches the same place (−0.120 against S, −0.186 against P2a) but reads nothing further per track (+0.014 [−0.035, +0.062] against the shift, undecided), so stage 2 (65 more units) runs. Dropping the uniform random draws is not shown to help on real amps (−0.019, undecided); the training mix stays. 9,720 renders, about 2 h of MPS. Next: stage 2, then D_fix with a real-amp centre as a readout candidate | [plan](pipeline-fix-plan.md) F33–F34, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_5b2*` |
| 2026-11-01 | Pipeline fix 5B.2 stage 2, audited. 65 more reamped units searched (10,725 renders); a lag check refused 3 before their labels were used. On 306 labels the real-amp centre beats S by −0.158 [−0.260, −0.057] by DI; the model retrained on them is not shown to read further per track (+0.029 [−0.011, +0.068] against the centre, undecided), so 5B.2's declared steps end with the centre as the candidate. The labels of a recording's own other windows sit nearer each unit's label (0.193) than the centre (0.263; setting space, post hoc), so the recording oracle (RigO with a count-matched control, 432 renders) is declared to tell whether the next fix goes to the model or the labels. 11,445 renders, 1.5 h of MPS | [plan](pipeline-fix-plan.md) F35, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_5b2*` |
| 2026-11-01 | Pipeline fix 5B.2 recording oracle, audited. A setting averaged from the same recording's other windows (no shared audio) beats the real-amp centre by −0.145 [−0.206, −0.083] by DI (7 of 7 DIs, 36 of 36 units) and reaches 97% of the true-DI search ceiling; a centre from as many other recordings' labels does not (+0.006). So the search labels hold the recording's chain (with its performance and guitar), and the per-track gap is the model's reading or the number of recordings it learns from (the model retrained on them: +0.042 against the centre). 432 renders. Next: a plan for the model's reading of the track, for the user to approve | [plan](pipeline-fix-plan.md) F36, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_5b2_rigo*` |
| 2026-11-01 | Pipeline fix 5C declared (the user chose more real recordings). No open source has 100+ real amp chains with their DI (two research passes, PR #353); GOAT, granted on request and downloaded (11.6 GB, md5 checked), gives 264 clean/crunch capture renders of 139 DIs after the pool's screens. Reviewed twice before any render: matched centres, an in-domain read first, a shuffled-label control, a one-window lag rule, the user's ear on every recording first | [plan](pipeline-fix-plan.md) 5C, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_5c` |
| 2026-11-01 | The user approved downloading from TONE3000 ("Downloading from TONE3000 is approved, you are allowed to freely download tones from there"), after the real-amp research. TONE3000's own terms still apply: the site Terms (2025-03-12) forbid scripted or systematic download of large quantities, and any download of a substantial portion; the API Terms (2026-07-07) forbid bulk download, scraping, mirroring or caching the catalogue. So downloads go through routes they allow: research access TONE3000 grants on request, or downloads a person makes by hand, at a normal browsing pace and well short of a substantial portion (no number set; the user checks the limit). The account and any request to TONE3000 are the user's; downloaded files stay out of git. The report's first choice: `amp-cab` NAM packs whose description names a mic | [research](research/real-amp-chains-2026-11.md), [ML plan](research/ml-plan-2026-10.md) §7 |
| 2026-11-02 | Pipeline fix D_fix, audited. The recipe plus every real-amp label as real rows in backings (10 trainings, 3,740 renders): with the real rows a quarter of each epoch it reads the plugin test songs worse than P2b-wide24 (FS +0.062 [+0.009, +0.115], NS +0.123 [+0.074, +0.171]), so it is not built as is and V-real waits; on BKS's real amps it is level with the real-amp centre (+0.036, undecided) and ahead of S (−0.122 [−0.222, −0.021]); on the stems it reads NS better than P2b-wide24 (−0.051). Next: the real rows at a third and a tenth of the share | [plan](pipeline-fix-plan.md) F39, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_dfix*` |
| 2026-11-02 | Pipeline fix D_fix's amendment, audited: the real rows shown less often (12 trainings, 3,280 renders). At a third of the share the plugin test songs still read worse than P2b-wide24 (FS +0.078 [+0.025, +0.131], NS +0.088 [+0.029, +0.148]); at a tenth they are not shown worse, but BKS's real amps read about where P2a, a model without real rows, does (+0.207 [+0.106, +0.307] against Rcs2). Not built as is; V-real waits; no share in the joint recipe gives the real-amp gain without the plugin cost. Next: the user's choice (domain work, more real chains, or real-amp reading kept out of the mix model) | [plan](pipeline-fix-plan.md) F40, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_dfix_share*` |
| 2026-11-02 | Pipeline fix D_fix on V-real, audited (the user: the product always reads real amps, so the plugin read became a cost beside; declared and reviewed before the read; 660 renders). On held-out real songs D_fix reads level with S (+0.036 [−0.039, +0.110], undecided) and clearly better than P2b-wide24, the same recipe without real rows (−0.192 [−0.348, −0.037], 7 of 7 bands), which reads clearly worse than S (+0.228). Level with a real-amp centre (+0.011). Next proposed: domain work (a per-row plugin/real input); the user's choice stays open | [plan](pipeline-fix-plan.md) F41, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_dfix_vreal*` |
| 2026-11-02 | Pipeline fix FT, audited (the user: plugin renders as pretraining; declared and reviewed, the cap-300 fallback taken as declared; 1,512 renders). FT − D_fix on real reamps −0.055 [−0.084, −0.027] (BKS, 7 of 8 DIs; GOAT level), carried to V-real: FT − S +0.022 [−0.051, +0.095] undecided, FT − D_fix −0.013 (selection-contaminated), level with RcG. A scoring audit found no calculation error. Next proposed: per-recording reading on many more real-amp recordings and a fresh real-song test; the user's choice | [plan](pipeline-fix-plan.md) F42, [ledger](dev-test-ledger.json) `pipeline-fix` `phase_ft*` |
| 2026-11-02 | Pipeline fix F43, FT's score by control group (declared and reviewed; 2,880 renders): on real reamps drive carries about 80% of FT's lead over S (add-drive − S −0.143 [−0.206, −0.079], 8 of 8 DIs), tone a little (−0.021), cab undecided; the parts add up | [plan](pipeline-fix-plan.md) F43, [ledger](dev-test-ledger.json) `phase_ft_groups*` |
| 2026-11-03 | Pipeline fix F44, the judge against the ear (the user asked whether drive and reverb weigh as they sound; declared, amended before any answer, reviewed; 60 renders, 26 blind pairs): the judge weighs treble well above the ear, drive above it and reverb below it (14 inversions; Spearman 0.43; descriptive). Next proposed: a revised judge checked on a fresh blind page before more recordings are scored | [plan](pipeline-fix-plan.md) F44, [ledger](dev-test-ledger.json) `phase_judge_ear*` |
| 2026-11-03 | Pipeline fix F45, the headphone recheck (the first page was heard on phone speakers; declared and reviewed; 0 renders, 13 items): the mis-weighting holds and grows (21 distinct inversions against 14); every large effect re-heard (5 of 6) heard clearly or very, the treble steps and clean drive same or barely. The judge revision goes ahead | [plan](pipeline-fix-plan.md) F45, [ledger](dev-test-ledger.json) `phase_judge_ear_recheck*` |
| 2026-11-03 | Pipeline fix F46, the judge revision's zero-render stage (declared and reviewed): tone shelves of 6 dB mostly barely heard on headphones (1 of 6 clearly; +12 dB very); neither candidate (loudness-weighted bands; a decay part, untested on this DI) removes any of the 8 within-preset mismatches, so neither is built and the decisive page is not run. The judge stays with its limit stated; next is the user's choice | [plan](pipeline-fix-plan.md) F46, [ledger](dev-test-ledger.json) `phase_judge_ear_v4*` |
| 2026-11-03 | Pipeline fix F47, the combined judge J5 on a fresh blind page (declared, frozen and reviewed before any render; 28 kept renders, 30 items, headphones): J5 − J0 −0.224 [−0.351, −0.063] (plugin controls alone −0.135 [−0.259, +0.031]), undecided by the rule and not adopted. On this chord DI the effects were barely heard. Beside: C misreads real references (product check); through X-LANCE stems the wet signal mostly survives but the stem's error dominates the judge (separator check). J0 stays; a second page or a stop is the user's choice. Next: the real-amp recordings and a fresh real-song test | [plan](pipeline-fix-plan.md) F47, [ledger](dev-test-ledger.json) `phase_judge_v5*` |
| 2026-11-03 | Pipeline fix F48, the effects route's first test (zero renders, exploratory; declared and reviewed): the product's blind measures on the separator check's stems. The echo detector reports no delay on any of the 36 delay stems or the 6 delay renders without backing (strummed chords comb its band); the reverb rule fires on 3 of 36 X-LANCE reverb stems and 10 of 48 without. The echo leaves a trace at the known lag (2–3× dry at mix 0.40, no backing); whether a reader finds it blind is untested. The reader learns both. Next: E1 | [plan](pipeline-fix-plan.md) F48, [ledger](dev-test-ledger.json) `phase_fx_reader*` |
| 2026-11-03 | Pipeline fix F49, the effects route's learned reader E1a (zero renders; declared and reviewed): leave one song out on D_CC's 2,640 stored examples. On the wide draws, where the preset cannot give the switch away, the stem reads reverb and delay on/off at AUC 0.61 for the stronger third (clean target 0.77–0.80; stem against mix undecided). The rule's knob half passed only against a prior blind to the draw; against the draw-aware prior no stem knob's error is better, and the target reads neither decay nor time, though a training-free peak picker finds the echo's time on the target (44% within ±10%; 14% on the stem). E1b not declared. Next: E1c, a learned lag head on the stem | [plan](pipeline-fix-plan.md) F49, [ledger](dev-test-ledger.json) `phase_fx_reader_e1a*`, `phase_fx_reader_e1c` |
| 2026-11-03 | Pipeline fix F50, the effects route's E1c (zero renders; declared and reviewed): a learned lag head on the envelope autocorrelation. Delay time does not read on the stem or the mix (head 10.7% and 9.5% within ±10% against 7.2% for the draw-aware prior, errors worse; Spearman about 0), nor does the training-free picker there; on the clean target the head matches the picker's hits (46% against 43.5%). For these readers on the stored features the time is lost when the backing is added (separation recovers a few hits). E1b not declared; next waits on a survey of proven blind effect estimators | [plan](pipeline-fix-plan.md) F50, [ledger](dev-test-ledger.json) `phase_fx_reader_e1c*` |
| 2026-11-03 | Pipeline fix F51, E1d (zero renders, no training; from the cloud researcher's survey, which found no proven blind estimator): a long-window real cepstrum reads delay time on the clean targets, 57.2% within ±10% on the wide delay-ons against the picker's 43.5% (+0.137 [+0.086, +0.166]), 84% on the strongest third, peak-height AUC 0.92 there; on the faintest third its error is worse than the prior's. E0's stems mostly tested their chord DI, on which it fails even without a backing. Amended: E1e, the wide draws rebuilt and re-separated, before the masking renders | [plan](pipeline-fix-plan.md) F51, [ledger](dev-test-ledger.json) `phase_fx_reader_e1d*`, `phase_fx_reader_e1e` |
| 2026-11-03 | Pipeline fix F52, E1e (zero renders): the 770 wide draws rebuilt exactly and re-separated; the cepstrum hits the delay time on 22% of the stems' wide delay-ons (the picker 14%, a guess 7%) but its error is worse than a guess's (+0.309 [+0.210, +0.383] log2) and its peak height does not flag the hits: delay time does not read on the stem or the mix. The loss is the backing's. Masking renders proposed, not run; the user's choice against the main line | [plan](pipeline-fix-plan.md) F52, [ledger](dev-test-ledger.json) `phase_fx_reader_e1e*` |
| 2026-11-04 | The user chose the main line, neither fallback rule and no scale for now, and corrected the reading: "level with S" is the score's, not the sound's. F53 (zero renders): the two real-song pages of 2026-11-02 written up beside record match; the ear has put presets above S on their own performance, but no current model has been heard that way, and the stand-in rankings sit near chance (7 of 8 with some model above S, 5.7 expected). L0 declared and reviewed: a blind ear read of S, FT, D_fix and W on V-real's 10 parts | [plan](pipeline-fix-plan.md) |
| 2026-11-04 | L1's first capture batch in place, zero plugin renders: 50 named TONE3000 captures from 31 packs, by the official API, the user's choice for this batch (a later batch needs their yes again). All 50 load and play at 48 kHz; 39 store an input level. L1 is not declared yet and waits on L0's answers | [research](research/real-amp-chains-2026-11.md) |
| 2026-11-04 | L0's outcome (F54, 80 renders, one listener, 10 parts): W heard below S, and the score agrees; FT and D_fix not known by ear. S is rated "not close" on 3 of 4 clean parts; FT and D_fix are heard far closer on two of them (picked after the answers) where the score barely moves, and crunch leans to S. Class, amp and S's setting cannot be pulled apart. The ear-score check is not triggered, but W carries the agreement: among the other three, agreement is not shown, and the interval is wide | [plan](pipeline-fix-plan.md) |
| 2026-11-04 | L1a declared: the first 50 captures, an ear gate, a blind check of search labels against S and a placebo before the rest of the labels, then their centre against GOAT's at the same count | [plan](pipeline-fix-plan.md) |
| 2026-11-05 | The night's runs (F55, N1 to N4, L1a and L1b labels ahead of the ear): masked FT reads tone better on GOAT, is closer there by the score by item and worse on BKS, and the learning curve is undecided. 150 more captures fetched on the user's yes | [plan](pipeline-fix-plan.md) |
| 2026-11-05 | FTm by ear (F56): not known by ear, level with FT on closeness, behind S by the score on L0's parts; picks nothing. First capture batch through both ear gates, 132 trusted labels, label page with the listener | [plan](pipeline-fix-plan.md) |
| 2026-11-05 | The label check by ear (F57): labels heard closer than S on closeness (+1.45 [+0.91, +2.00]), rank share reaching one half (8 of 11), neither of F56's splits shows for the labels; 2 units out of scope, 130 trusted labels, a scope check declared | [plan](pipeline-fix-plan.md) |
| 2026-11-05 | Tone King X gets its own pack, `toneking_x`, for reading and editing: 97 published controls mapped against the running plugin, 111 shared factory presets gave the conversions, recipes carried over in X's units so `generate` works with only X installed, `--strip-irs` clears X's flags. Renders stay on the original; output in X's layout not yet opened in the plugin | [installing](../reference/installing.md), [tone notes](../packs/toneking_x/tone.md) |
| 2026-11-05 | Reading only the guitar's dominant spots (N7, F58): a true map 35 of 116 against the mix's 30, stem maps no better than random spots; at this margin clean values on those spots read 38 because they cover too few bands, so the idea is parked with no better map declared. Item 8 corrected by the listener, a post hoc row (9 of 11 [0.64, 1.00]). | [plan](pipeline-fix-plan.md) |
| 2026-11-05 | Scope page, N6, centre read, N8 (F59 to F61): 121 trusted labels; FTm follows labels on a fresh set, weakly, its drive on crunch resting on one knob; the capture centre picks nothing; a linear reader leans toward the louder guitar (post hoc), in the mix as much as on the stem. 2,016 renders; the panel's second read. | [plan](pipeline-fix-plan.md) |
| 2026-11-06 | First training on captures (N9, F62): undecided, no knob gain shown from the capture rows, excluding a gain above about +0.08 in r; the second batch is the test with more rows. | [plan](pipeline-fix-plan.md) |
| 2026-11-06 | One preset written in Tone King X's layout opened in the X plugin: no error, and what the screen showed matched, with Rhythm Volume and delay mix judged by knob position only. Updates the 2026-11-05 row's "not yet opened" | [installing](../reference/installing.md) |
| 2026-11-06 | A ridge with and without capture rows (N9b, F63): mixed, neither leg firm; centring the capture rows' offset is a candidate to test. | [plan](pipeline-fix-plan.md) |
| 2026-11-06 | Second capture batch: 47 trusted units, crunch thin (minimum fired, revised). The models on them (N10, F64): undecided, no new training on captures from this read. | [plan](pipeline-fix-plan.md) |
| 2026-11-07 | The score against the ear on stored pages (N11, F65): about +0.5, large gaps agree most, J0 stays. The second batch's trusted set is 32 units after T0's DI verdicts (N10b), the decision unchanged. | [plan](score-ear-plan.md) |
| 2026-11-07 | Too-heavy recordings: the user said yes to a blind keep-or-drop page of 124 recordings (`learn/scope_page.py`); nothing is excluded until the answers are in and a plan is reviewed. | [`learn/scope_page.py`](../learn/scope_page.py) |
| 2026-11-08 | N12 (F66): on 8 other bands by ear every model sits above S (11 to 13 of 13 ranked cards) and FTm above `EW-mix` on 11, a description; J0 adds nothing shown over a fixed order there, and parts from the ear mostly on small gaps between models. FTm stays. | [plan](score-ear-plan.md) |
| 2026-11-08 | The heavy clean-up declared (the user's yes): W's plugin rows and the test sets screened on the keep-or-drop line, a dry-render pilot first; retraining declared later. | [plan](heavy-cleanup-plan.md) |
| 2026-11-08 | Keep-or-drop answered (19 of 316 real recordings out); the drive meter doesn't fit the answers, so a tone-free flatness and a plugin check page set the line (Amendment 1). | [plan](heavy-cleanup-plan.md) |
| 2026-11-09 | The heavy clean-up closed (F68): no retrained variant is shown better than FT2 by the score or by ear; FT2 stays, and the stop rule ends the clean-up. | [plan](heavy-cleanup-plan.md) |
| 2026-11-08 | The check page sets an undecided plugin line; H4 declared: three FT2 variants on cleaned rows against FT2, by the score and one blind page. | [plan](heavy-cleanup-plan.md) |
| 2026-11-17 | The real-song exam declared (Step 1 of the review's plan, on the user's go of 2026-11-16): the shipped model path on V-real's released mixes, by the score and a blind page; a baseline, nothing adopted | [plan](real-song-exam-plan.md) |
| 2026-11-17 | The real-song exam read, audited: the model path ties research by the score (M − R −0.019 [−0.126, +0.088], undecided); no product change, the flag stays; the baseline for later candidates; its amp pick at chance by the point estimate (undecided; F81/F83 stand), the labels' headroom (−0.192) mostly unrecovered; the page's ear read pending | [results](real-song-exam-results.md) |
