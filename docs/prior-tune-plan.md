# Route 3's fine-tune of LOUDAR's DI prior: the training side (`phase_scratch_tune`)

Declared 2026-11-28 on the user's route pick "DI restoration (Recommended)" (route 3), end to end and song-only. The
planner's plan had an independent review (Opus, high): PASS WITH AMENDMENTS. Amendments 1 to 7 are binding. Revision
2 wins over revision 1, and the re-review's five binding fixes win over both. The user's decisions are D1 "Allow", D2
and D3 "Sample pages" and D6 "Go". D4 (shipping the weights) and D5 (the default) come later.

- Code: `learn/prior_tune.py` (units T0 to T4), `learn/tuned_run.py` (T5), `learn/tune_devrow.py` (T6) and the
  launcher `learn/prior_tune_run.zsh`.
- Tests: `tests/test_prior_tune.py`.
- Ledger: `preset-ladder` `phase_scratch_tune` and `phase_scratch_tune_devrow` (T6). Later come the seals
  `phase_scratch_tune_set`, `_kept`, `_dev_build`, `_dev_answers` and `_model`, and the read `_outcome`.
- Not run.

The fresh evaluation side is declared beside this one, on the same route branch: `learn/fresh_world.py` and
`learn/scratch_fresh.py`.

## Goal

Before any fresh part is opened, decide on the dev parts whether a fine-tuned LOUDAR prior rebuilds a better dry
guitar from the song's stem than the released prior does. The measure is the J0 floor at row (b)'s answer. If it does
(PT-go), the model is sealed and the fresh test may start. If it does not (PT-flat), the fresh parts stay untouched,
and the curves and the levers go back to the orchestrator.

## The route branch

The user's process change (2026-11-28) means fewer PRs and one branch, `route3-loudar` (`ROUTE_BRANCH`).

- **What the guards read.** Every command reads the ledger and the code identity from `origin/route3-loudar`, not
  from main.
- **The code check.** This checkout's `learn/prior_tune.py`, `learn/tuned_run.py`, `learn/prior_tune_run.zsh`,
  `learn/prior_probe.py` and `learn/loudar_run.py` must equal the branch's. The floors also hold the render modules
  they import to the branch's.
- **The keys check.** This checkout's `phase_scratch_tune*` keys must equal the branch's.
- **Seals.** Each seal is a commit pushed to the branch before the step it guards, with no separate PR: the training
  manifest, the kept checkpoints and the model. `set`, `train` and `read` print the exact JSON value of each seal
  (`_set`, `_kept`, `_outcome`, `_model`). `_outcome`'s `code` is a plain string such as `"PT-go"`, as
  `scratch_fresh.tune_gate` reads it; a test round-trips each value through its reader.
- **The shared guard** (`learn/route_guard.py`; the branch review's items 4 and 5). The reviewed declaration commit and
  the content sha256 of every guarded file of both sides are pinned in `phase_scratch_route_pin` (append-only). A
  later `phase_scratch_route_pin_<n>` may name new blobs only for a re-reviewed change, with the reviewer's verdict in
  it. `route_guard.check` refuses when a pin's commit is not an ancestor of `origin/route3-loudar`, a guarded file's
  blob on the branch is not the latest pin's, or a `phase_scratch_*` value on the branch differs from its baseline:
  its value at the pin commit, or, for a key added later (the seals), its value at the commit that first added it.
  The pin's blobs are taken at the pinned commit itself. A guarded run also refuses when a branch head an earlier
  run saw is no longer an ancestor of the current head (an amend or a force-push after the pin); every passing
  check appends the head it saw to the local append-only log `PF/fs/route3/seen-heads.log`, and a merge (of
  main, say) passes. `prior_tune.on_route` (and so `tuned_run` and `tune_devrow`) runs it. Until the pin is
  pushed, every guarded step refuses. The fixes are recorded in `phase_scratch_tune_review_fixes`.

## Design

### The sets (T1, zero renders)

Training never uses a fresh, dev or sealed band.

| Source | Rule |
|---|---|
| Clean-DI library | The prior probe's trusted sections (`section_reasons`). Less the catalogue-metal bands (Cnoc An Tursa, Death Of A Romantic, Hollow Ground, Renesans, Storm Of Particles). Less every band of the fresh draw. Less every DI file without a scope "keep" |
| Strobe and MekaPhil | T0's 13 admitted DI files, after the library's own section screen (`clean_di.screen_session`, then the manifest rule: clean and disjoint) and the scope question |
| EGDB | Out of run 1 (`phase_scratch_tune_egdb_out`). The library's screens on all 240 files left one clean section, so the trusted-data rule excludes it, as EGFxSet is excluded. No EGDB card is asked |
| GOAT | Replay against forgetting. Standard and drop D by tuning metadata only (D3). Less item_5, the fs draw's 24 items, and the items with no 5C window or near full scale. Sections by 5C's screen rule |
| EGFxSet | Out of run 1 (a lever) |

- **The library's classes.** The 16 library bands left after the probe's exclusions fall into revision 2's three
  lists: metal (5), never moved (Ale Lak, Dom McLennon, Doom Flamingo, Eggy) and small (7: Dark Ride, John Morgan
  Kimock, Starnes And Shah, Swatkins, The Long Wait, The Travelling Band, Timo And The Timezone). A band outside them
  refuses, because it means the library changed.
- **The fresh draw.** `set` reads `PF/fs/fresh/draw.json`, which `learn/fresh_world.py` writes and seals. It refuses
  if the draw is missing or carries no `bands` list, or unless draw.json's sha256 and its export's
  (`refused-for-training.json`) equal `phase_scratch_fresh_draw`'s on the route branch (the review's item 3). The
  export is read as a second check: it must name this draw.json and the same bands and DI files, its bands are
  refused too, and no manifest row may be a band, DI file, path or session it names (`fresh_world.training_refusal`).
  `set_seal` repeats the seal and export checks before every training step. That list must hold every band of the fresh side: the pool
  sessions and the small library bands moved whole. Every band in it, and every band of any of its parts, leaves
  training whole.
- **Scope answers for small bands.** The draw may carry a `scope` map ({library DI id: verdict}). It gives the scope
  answers of small-band files left in training, which the fresh side's page cards. A file with no keep is left out.
- **Always refused.** The static list is the metal bands, Silent Waves and Drowning, `capture_labels.HELD_BANDS` (dev:
  BKS and the panel; sealed: V-real, NS, the reserve) and `cc_pool`'s released and spent bands. These are copied
  into the module so `$LV` needs no project import, and a test holds each copy equal to its source.
- **The scope page (training side).** The scope question only: Keep, "too low or too metal", processed, not sure. Only
  Keep stays in. There is one card per DI file:
  - every unheard file of the four never-moved bands;
  - every Strobe and MekaPhil file with a clean section.

  EGDB asks no card (it is out of run 1). The page built 2026-11-28 has 24 cards: 14 library and 10 Strobe/MekaPhil.

  Stored ear verdicts are reused and nothing is re-heard. The small bands are carded by the fresh side. The page is
  `di_scope`'s regular layout.
- **EGDB out of run 1** (`phase_scratch_tune_egdb_out`, the orchestrator's technical call after `inventory`, 2026-11-28).
  The library's screens on all 240 files left one clean disjoint section (798 sections passed activity; 571 flagged
  hum and hiss, 130 hiss, 77 hum, 18 clipping). The trusted-data rule excludes what fails screening, so EGDB is out,
  as EGFxSet is. With one section it would have taken a third of every batch. D2's sample and its low-pitch measure
  stay coded and reported by `inventory` (the measure was not refined), but `set` adds no EGDB row and asks no EGDB
  card.
- **The manifest.** `set` writes every training section and the validation parts, each with the sha256 of its 48-kHz
  float32 samples. The validation sets are:
  - the 23 dev parts' true DI sections, never trained;
  - the fs draw's 24 GOAT parts, for forgetting;
  - a 48-crop seeded training sample.

  The manifest's sha256 and the fresh draw's go to the branch as `phase_scratch_tune_set` before any training step.
  `inventory` also reports the pool's hours, the fresh side's source, which never trains here.

### The cache and the equivalence check (T2, T3; `$LV`, MPS)

- **Crops.** Each 10-s section gives 4 crops of 218,624 samples, evenly spaced. Each validation part's 492,000 samples
  give 3. Each crop gets LOUDAR's own −18 dB gated RMS and is encoded once on MPS. The first batch is also encoded on
  the CPU and must agree within 1e-3. The latents are stored in chunk files.
- **Records.** `cache.json` records each crop's source, origin, band and DI-file tags, section, offset, audio sha256
  and latent sha256.
- **Where the audio comes from.** `$LV` has no scipy, so the main `.venv` streams the sealed sections to it through a
  pipe (`stream`). Each section's sha256 is checked on both sides. No audio is written to disk.
- **`equiv`.** LOUDAR's own step (the encoder on MPS, from audio) and the cached step (the stored latents of the same
  two crops, `transform_fwd` the identity) run with the same weights and seed. Before that, `val_loss` reads 6 dev
  crops twice: the losses must be identical and finite, and the Recorder's `sample_time_training` restored after each
  read (the review's item 7). The latents must agree within 1e-3, the
  loss within 1e-4 and every gradient within 1e-3. Then 200 cached steps run from the released weights with the
  tune's schedule; all must be finite, and the cached rate is measured.

### The training (T4; `$LV`, MPS)

- **Objective.** LOUDAR's own `FM.loss_fn`, through `Trainer.train_step` and `update_ema` (the prior probe's source
  pins), run unbound on a stub. `transform_fwd` is the identity on the instance, fed the cached latents.
- **Scope.** The prior only. The operator and sampler stay at the gate's chosen setting (`released`) with `ld-stem`'s
  seeds.
- **Start and schedule.** The released EMA weights, loaded by the safe loader, and a fresh AdamW at the released
  settings except the learning rate. The rate is 3e-5 after a 500-step linear warm-up. Batch 2, clip 1. EMA by
  `update_ema` on its rate branch at 0.999.
- **Batches.** A source by the mix, then a DI file uniformly, then a crop uniformly. The mix is GOAT's replay share
  `GOAT_SHARE` = 0.5 and the library (with Strobe and MekaPhil) the rest, equal by source as the plan's thirds were.
  GOAT replay is about 2.3 h against about 0.67 h of new data, so the ratio is a dev lever. Batches are seeded by step, so a resume draws the same ones.
- **Checkpoints.** At 1,000, 2,000, 4,000 and doubling. Each checkpoint gets:
  - the EMA weights, saved under `ck/`;
  - the validation loss on the three sets, at fixed draws (4 fixed (t, noise) pairs a crop, drawn on the CPU from
    the crop's own seed);
  - one fixed batch on MPS against the CPU at the probe's tolerances, with its float64 reference;
  - the disk rule;
  - the resume state.
- **MPS safety.**
  - torch 2.10.0, with `PYTORCH_ENABLE_MPS_FALLBACK` unset, and one MPS job at a time.
  - The launcher (`nohup`, `caffeinate -i -w <pid>`, nice 0, both PIDs recorded).
  - A non-finite stop on the loss, the clip norm and the parameters at every step.
- **Disk.** The guard is 31 GB, checked before each checkpoint. Training keeps one resume state (1.08 GB) and at most
  3 EMA checkpoints (0.27 GB each). Only the best so far and the latest are kept.

**The stop rule** (amendment 2; revision 2, section 3):

- Each checkpoint's dev-band loss is paired per segment against the checkpoint before. The 1,000-step checkpoint is
  paired against the released prior.
- Training goes on while the paired 90% t interval lies below zero. It stops at the first doubling that does not fall.
- The GOAT items (forgetting) and the training sample are read beside, and so is a DI-file clustering. The re-review
  noted that pairing per segment biases toward training longer, which is the safe side.

**Kept checkpoints:** the lowest mean dev-band loss (ties to fewer steps) and the last trained. Their sha256 go to the
branch as `phase_scratch_tune_kept`.

### The floors (T4; renders)

- **The guitars.** LOUDAR (`tuned_run`) runs with each kept checkpoint on the 23 dev stems (`in/ld-stem`) at seed slots
  0 and 1, the seeds of `ld-stem` and `ld-stem-b`. Each clip is measured and placed exactly as `ld-stem` was built.
- **The render.** Row (b)'s stored answer is rendered through each guitar in a fresh primed process (2 renders).
- **The score.** J0 on the search half (the clip's own half) against the clean record, with the true DI as the judge's
  DI.
- **The value.** ln d per part, the mean of the two slots. The read's records key clusters and parts by their
  12-hex tags (`floor_difference`), so `read.json` holds no DI path or band name.
- **Against the released prior.** Each kept checkpoint is read against the released prior's floor, paired per part
  (the true DI's distance cancels) and clustered by DI file. "Decidedly lower" is `paired_reading` "better".
- **The released prior's floors** (fix 4). `ld-stem`'s and `ld-stem-b`'s stored guitars are priced once, as a declared
  step: 46 floors, 92 renders (a priming render and the kept one each). A build proof runs first: two dev parts' stored
  clips, measured and placed here, must equal `rt/ld-stem`'s sha256.
- **Cost per kept checkpoint.** 46 LOUDAR clips (about 45 minutes of CPU) and 92 renders.
- **The chosen checkpoint.** Among the kept checkpoints whose floor reads better, the lower mean. Ties go to fewer
  steps: `chosen()` treats two kept checkpoints whose mean floor differences lie within 0.05 of each other (not
  readable by the score) as tied, and takes the one with fewer steps (the review's item E).

### The dev row (T6, `learn/tune_devrow.py`; ledger `phase_scratch_tune_devrow`)

- **When.** Only while the read waits for it: `phase_scratch_tune_kept` is sealed, there is no anomaly, and the
  chosen checkpoint's floor reads better (`dev_row_refusal`).
- **What.** `ld-tuned`'s short row at `ld-rec`'s size: the 23 dev parts, 51 searches each, 2 start and 4 score renders
  a part, about 1,311 renders. It runs on `ld-stem`'s input: the stored stem clips, the gate's setting, seed slot 0.
- **The dry guitar** (`build`). The chosen checkpoint's slot-0 screen clips, measured and placed exactly as `ld-stem`
  was built. The inputs' sha256 must equal `in/ld-stem`'s (in.json). The screen run's prior must be the sealed kept
  checkpoint, its setting the gate's, and its seeds `loudar_run.seeds(0, j)`. The build's sha256 goes to the branch
  as `phase_scratch_tune_dev_build` before `start`.
- **It mirrors the stored `ld-stem` row exactly.** `start`, `search`, `answers` and `score` are `scratch_loudar`'s
  commands for `ld-stem`, with the same shared steps, guards, draw, references, mic lists, renderer and checkpoint.
  Only the dry guitar, its sha256, the name, the ledger line and the paths differ. A fake-world test holds this.
- **The seal before scoring.** The answers' sha256 goes to the branch as `phase_scratch_tune_dev_answers` before
  `score`.
- **The read.** D_dev = G50(`ld-tuned`) − G50(`ld-stem`) per part, stem against stem. Both are read intent-to-treat (a
  refused part at Cen), as `read_body` reads them, and pooled on BKS+panel by `scratch_loudar.bp_rows`. The label is
  `paired_reading`; the passing-only read goes beside. It is written to `PF/fs/tune/dev-row/read.json` as `D_dev`,
  and `prior_tune read` takes it.

### The codes

`PT_TABLE`, the first that holds:

| Code | When | Then |
|---|---|---|
| PT-anomaly | A pin, hash, file rule, gradient check (MPS against the CPU) or the non-finite stop fails | Stop, audit |
| PT-worse | The dev row's D_dev reads worse | Stop, to the user |
| PT-flat | No kept checkpoint's floor reads better than the released prior's | Hand back with the curves and levers; the fresh parts stay untouched |
| PT-go | Otherwise: the chosen checkpoint's floor reads better and D_dev does not read worse | Seal `phase_scratch_tune_model`; open the fresh parts |

- PT-flat needs no dev row.
- **T5 is required.** `floor_state` counts a missing or failed `t5-check.json` (`tuned_run check`) as an anomaly, so
  the read is PT-anomaly without it. The first run's audit found T5 had not run before the read; it ran after
  (2026-11-29).
- With a better floor and no dev row yet, the read waits and writes nothing.
- PT-go's record holds the floor difference, D_dev and the projected D_rel at 0.23 to 0.44 of the floor difference
  (amendment 3).
- **Levers after PT-flat**, each a recorded dev iteration:
  - learning rate 1e-4;
  - the GOAT replay share (the sampling mix);
  - EGFxSet;
  - mild augmentation;
  - the operator's paper setting.

### T5: LOUDAR with a pinned prior (`learn/tuned_run.py`)

- **The build.** `loudar_run.build` line for line, with the EMA weights from `--prior`. The clip path is
  `loudar_run.run_clip` itself, with `loudar_run.seeds`. The sampler path's 8 LOUDAR files are pinned by the sha256
  the stored `ld-stem` run records hold.
- **A fine-tuned prior.** Its sha256 must be sealed on the route branch:
  - in `phase_scratch_tune_kept`, for the dev sets only;
  - or in `phase_scratch_tune_model`, for any set.
- **Loading it.** Its pickle globals must be torch's own. It loads weights-only, `state["ema"]` alone, strictly into
  the network.
- **`check`** (T5's acceptance). With the released weights, the first two BKS dev clips must be byte-equal to the
  stored `ld-stem` outputs.

### The file rule

- The prior probe's `open` audit hook runs in every `$LV` command.
- Writes go only under `PF/fs/tune/`. Weights go only under `PF/fs/tune/ck/`, and `torch.save` refuses elsewhere.
- `tuned_run` writes only under its `--out`.
- The tune folder holds only:
  - JSON;
  - latents and screen clips (`.npy`);
  - checkpoints (`.pt` under `ck/`);
  - the scope page;
  - the launcher's logs.

## Phases

| # | Phase | Where | Verify before the next |
|---|---|---|---|
| 1 | Declaration on the route branch, with the fresh side's | — | Independent review; the tests and the ledger test pass |
| 2 | `inventory`, `page`, the sitting, `answers`; the fresh draw; `set`; seal `_set` | main `.venv` | The counts; no fresh, dev or sealed band; the seal on the branch |
| 3 | `tuned check` (T5), `cache`, `equiv` | `$LV` | T5 byte-equal; equiv passes |
| 4 | `train` to the stop rule; seal `_kept` | `$LV`, MPS | A stop by the rule; a cross-check at every checkpoint |
| 5 | `floors --released`; `screen` and `floors` on each kept; `read` | `$LV` CPU, renders | A PT code (or waiting for the dev row) |
| 6 | On a better floor: the dev row (T6: `tune_devrow build`, seal `_dev_build`, `start`, `search`, `answers`, seal `_dev_answers`, `score`, `read`), then `prior_tune read` again; on PT-go seal `_model` | renders | The code |

## Commands

    $MAIN -m learn.prior_tune inventory [--dry]
    $MAIN -m learn.prior_tune page
    $MAIN -m learn.prior_tune answers --store FILE
    $MAIN -m learn.prior_tune set
    learn/prior_tune_run.zsh tuned check
    learn/prior_tune_run.zsh cache
    learn/prior_tune_run.zsh equiv
    learn/prior_tune_run.zsh train [--to N]
    learn/prior_tune_run.zsh screen --ck N
    $MAIN -m learn.prior_tune floors --released --shard k/3
    $MAIN -m learn.prior_tune floors --ck N --shard k/3
    $MAIN -m learn.prior_tune read
    $MAIN -m learn.tune_devrow build | start --shard k/3 | search --shard k/3 | answers | score --shard k/3 | read

- **Dry run.** `inventory --dry` runs no screen and writes nothing.
- **Render limits.** The floors take at most 3 shards (render slots).

## Dependencies and risks

- **The fresh draw first.** `set` waits for `learn/fresh_world.py`'s draw and its `bands` list.
- **Memorisation, not coverage.** GOAT's −0.166 may come from having seen the same recordings. The dev floors catch a
  flat result before the fresh spend.
- **The floors are on the search half.** LOUDAR's clip covers only the search half, so the floor is read there. That is
  the same half for both priors.
- **Floors overstate search gains** (amendment 3). That is why PT-go carries D_dev and the projected D_rel.
- **The cached rate** is still arithmetic. `equiv` measures it.
- **Terms (D4).**
  - The fine-tuned weights derive from GOAT-trained weights (CC BY-NC) and add Cambridge-MT and Telefunken DIs (EGDB is out of run 1),
    whose terms were not verified for distribution.
  - Local research use only; nothing ships.

## Done test

The route branch holds:

- `phase_scratch_tune_set`;
- `phase_scratch_tune_kept`;
- the read's PT code with its curves and floors;
- on PT-go, `phase_scratch_tune_model`.

No fresh part was opened before the model's seal.
