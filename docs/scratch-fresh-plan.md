# Route 3's evaluation: the sealed fresh parts and the three rows (`phase_scratch_fresh`)

Declared 2026-11-28 on the user's pick of route 3 ("DI restoration (Recommended)"), before anything in it runs: no draw, no renders. The planner's route 3 plan passed an independent review (Opus, high) with seven binding amendments and two cuts (`fr-blur`, `fr-b2`). Revision 2 wins over revision 1, and the re-review's five binding fixes win over both. The user's decisions (2026-11-28): D1 "Allow (Recommended)", D2/D3 "Sample pages (Recommended)", D6 "Go (Recommended)"; D4 (shipping the weights) and D5 (the default flip) come later. This page is the evaluation side (units F0 to F2 and R0 to R1). The training side (`learn/prior_tune.py`, `learn/tuned_run.py`) declares its own keys. Code: `learn/fresh_world.py`, `learn/scratch_fresh.py`. Ledger `preset-ladder` `phase_scratch_fresh`, then `_draw`, `_units`, `_dry`, `_answers`, `_outcome`, `_page` and `_ear`.

## Goal

Decide, on sealed fresh parts and one short listening page, whether a search driven by a dry guitar that a fine-tuned LOUDAR rebuilds from the song's stem beats keeping the starting preset (Cen) by a heard size. If it does, the product step follows behind the flag.

## Seals and guards: the route branch

The user's process change (2026-11-28) means one declaration PR for route 3 and no separate hash PRs.
- **Seals are commits.** Each seal is a commit pushed to `origin/route3-loudar` (`ROUTE_BRANCH`) before the step it guards. That covers the draw, the units, the dry guitars, the answers, the outcome, the page and the ear.
- **Every guard reads the route branch.** Each command fetches `origin/route3-loudar` and first runs `route_guard.check` on its code files: the reviewed declaration must be pinned, the branch's blobs must be the pin's, and no sealed `phase_scratch_*` value may have moved. It then reads the branch's ledger. A command refuses when the branch lacks a key it needs, or when this checkout's code or `phase_scratch_fresh*` keys differ from the branch's.
- **The training side's go.** No LOUDAR run, search or score opens a fresh part until the branch holds two keys from `learn/prior_tune.py`: `phase_scratch_tune_outcome` reading `PT-go` (`code`), and the model sealed in `phase_scratch_tune_model` (`sha256`). A test holds the names equal to `prior_tune.KEY_OUTCOME` and `KEY_MODEL`.

## 1. The fresh parts (`learn/fresh_world.py`)

### The draw rule (F0)

The fresh set is built in this order, until it holds 31 DI-file clusters after the scope answers:
1. Every clean/crunch-pool file whose DI was heard clean, taking only clean, disjoint sections. The out bands are BKS (the dev set), The Maybe Next Years (NS), Fytakyte, every held band, V-real and untrusted bands.
2. The small library bands, in seeded order, each moved whole from training to test. A band qualifies with under 0.05 h after the probe's exclusions, not catalogue metal and not never-moved. The bands are Dark Ride, John Morgan Kimock, Starnes And Shah, Swatkins, The Long Wait, The Travelling Band and Timo And The Timezone.
3. Only if still short, Strobe's and MekaPhil's T0-admitted files, in seeded order. Their sections come from the training side's section screen (`prior_tune inventory`). A file the screen gives no clean section gives no part, and a file with no screen stops the draw.

Fixed lists:
- **Never moved:** Eggy, Dom McLennon, Doom Flamingo and Ale Lak.
- **Catalogue-metal bands:** out of both sides, with no card.
- **No minimum.** `power` prints what the realised count can read.

`inventory` recomputes every list from the stored files and stops when one differs from revision 2's counts: 18 pool files in 7 bands, 16 small-band files, 13 late files, and 27 captures. The pure lists reproduce all four on today's files (checked read-only at declaration).

### The scope cards

The cards ask the scope question only: is the DI too low or played metal-style? The answers are Keep, "Drop: too low or too metal" and Not sure, and only Keep stays in. Stored ear verdicts are reused, so nothing is re-heard. DI files already heard Keep on the DI scope page are not asked again. The page (`page`) reuses `scope_page`'s regular layout, as the DI scope page did.

The two sides split the cards, so no file is asked twice:
- **This side** cards the pool and small-band files.
- **The training side** (`learn/prior_tune.py page`) cards Strobe's and MekaPhil's files, with the kept bands' and EGDB's. `draw` reads its answers (`PF/fs/tune/scope/scope.json`) for the late files only, when step 3 is reached.

### The units

- **Parts.** One part a DI file. A second part (another clean section) goes to files with two or more, in seeded order, up to 47 parts. Amps rotate over the files from a seeded offset (BKS's rule), and the search half is seeded per part.
- **Kinds.**
  - `real`: the file's own amp track passes T0's A1–A6 by measurement on the part's section, at zero renders. Anything that would go to the ear counts as not passed, and A6 is the amp-bleed check (`trusted_data.measure_amp_bleed`).
  - `cap`: any other file takes a seeded capture from batch 3's 27 captures heard "amp" (outside cap1 and n12). Each capture serves at most 2 parts (fix 3) and never two parts of one DI file. The capture classes balance clean against crunch: there are 24 clean captures and 3 crunch.
  - The kind is a sensitivity label (`kind-sensitive`).
- **Class.** `measure_class` (`classify` on `gainmeasure`, the raw record against its DI, with the lead cut) of the record. `units` recomputes it.
  - A `real` part whose class changes is refused.
  - A `cap` part keeps the class it was drawn for, its capture's batch-3 class (`phase_scratch_fresh_cap_class`, 2026-11-29). Its measured class sits beside. This is fair because Cen, the lender and the partners were drawn on that class, and every row is paired on the same part.
  - The capture worker measured 42 of 47 records as drawn. The class-sensitive read, beside and never deciding, gives the code on the agreeing parts only.
- **Cen.** The all-labels centre, `ladder/centres.json` `cen[amp][class]`. There is no `start_ref`: the start reference is `scratch_notes.start_reference`'s, as for `fs-own`.
- **Partners.** Among the fresh parts only (`scratch_search.with_partners`). A part's identities are its DI file and its capture, so parts sharing a capture never lend to each other.
- **Lender.** An example the ladder lent (`lends.json`'s units) of the part's class, from any band but the part's own: the plan's rule (`phase_scratch_fresh_draw_rules`, 2026-11-29). No catalogue-metal band lends (`phase_scratch_fresh_lender_metal`): the user's scope is clean/crunch, so a heavy backing under a crunch part is out of scope.
  - A lender may be a fresh band, because it contributes only the noG mix's backing: no other guitar, and never a DI.
  - Today's lent examples are almost all fresh bands, so barring them, as first declared, left no clean lender.
  - `preset_ladder.lender_mix` builds the mix at −3 with no other guitar, and X-LANCE separates its mid (`xlnoG@-3`), the same construction as the 47.
- **Crunch on one amp** (`phase_scratch_fresh_draw_rules`).
  - Batch 3 holds only 3 crunch captures, so there are at most 6 crunch parts. Spread over three amps, none finds the 3 same-amp, same-class partners the borrowed answer needs.
  - So every crunch `cap` part takes one seeded amp (`CRUNCH_AMP_SEED`). This costs crunch its amp variety.
  - Crunch's count and its own power are reported beside (`crunch_beside`), never deciding.
- **Cards.** 16, one a DI file and at most 2 a band. Class and kind are in proportion (largest remainder), seeded, and fixed in the sealed draw.

### The export the training side refuses

`learn/prior_tune.py` reads `PF/fs/fresh/draw.json` itself (`FRESH_DRAW_SUB`) before building its training manifest. It requires the top-level `bands` list (`FRESH_DRAW_FIELDS`) and takes the optional `scope` answers. `draw.json` carries these top-level lists:

```
"bands":    [every band with a fresh file, and every moved band whole],
"di_files": ["source/Session_Full/file.wav", ...],
"sessions": ["source/Session_Full", ...],
"scope":    {di: verdict}          (the scope answers the draw read)
```

- **The export file.** The same lists, with the paths, are written beside it as `PF/fs/fresh/refused-for-training.json`: `{plan, ledger, draw_sha256, bands, di_files, paths, sessions}`.
- **The pure reader.** `fresh_world.training_refusal(band=, di=, path=, export=)` gives a reason or None. Any band, any DI file of a fresh session, or any path refuses.
- **The seal.** `draw.json`'s sha256 (`sha256`) and the export's (`export_sha256`) go into `phase_scratch_fresh_draw`, committed with the training manifest's hash, before any training step.

### The look-alike and the adapter proofs (F2)

The shared search steps read C3r's stored state. `fresh_world.FreshStored` holds the same shape (`units[(set, unit, amp)]["prt"]` and `cen_judge(k)` → {A, B}), so `run_part` and `score_row_part` run unchanged on fresh units. Cen's held-half judges are written apart (`cen-judge.json`), and the search never opens them.

Three proofs run before any fresh search, and every search waits for all three:
- **Stored mode**, on the first BKS and the first GOAT part of the 47. Through the look-alike, `run_part` with row (c)'s inputs and 10 evaluations must equal row (c)'s stored curve. `score_row_part` on row (c)'s answers must equal its stored score file.
- **Fresh mode**, on the same two parts. Lag and class are recomputed from scratch, with Cen from `centres.json` beside and no `start_ref`. It passes when three things hold:
  - the recomputed lag equals the stored one;
  - the recomputed class equals the stored one where that class came from the same classify call;
  - the stored Cen's search-half distance repeats its stored value within 0.005, and the partners are drawn among the fresh parts only.
- **Capture path (`cap`)** (the branch review, item 3). No cap1 unit sits on the first GOAT check part's own item, so the proof takes the first cap1 read unit, a capture on a GOAT DI section with C3r's stored lag, class and Cen judges.
  - It is rebuilt as a `cap` part through `records`' plan format (`check --mode cap-plan`), the nam worker (`nam-records checks/cap/plan.json checks/cap/out`) and `units`' lag, class and Cen (`check --mode cap`).
  - Its lag, class and the stored Cen's search-half distance must repeat the stored values.
  - The render's sha256 against the stored record sits beside.

**One class call.** Every class is measured by `measure_class`: `classify` on `gainmeasure`, the raw record against its DI, with the lead cut. That is the call 5C's GOAT sections and the capture walk made, so it gates the GOAT and capture proofs. BKS's stored class is the D_CC recipe's, not that call, so it is read beside and never gates.

The commands, in order:
1. `prior_tune inventory` (the training side) runs first: its section screen gives the late files' sections (`strobe_meka.sections`). `inventory` refuses it missing, dry or unscreened.
2. `inventory` (zero renders, CPU) → `inventory.json`.
3. `page` → the scope cards; after the sitting, `scope-answers --store FILE`.
4. `draw` (zero renders) → `draw.json` and the export; commit the seal `phase_scratch_fresh_draw`. `bands` stays the list the training side reads, and `band_count` feeds the band-level power print. The draw refuses `lends.json` units without `cls`, `section`, `lend` and `band`.
5. `records`, then the nam-venv worker `nam-records` → the `cap` parts' records. The worker reports how many records class as drawn (`class_agreement`); the rest refuse at `units`, so that loss is counted.
6. `units` (renders: S on three amps for the lag, Cen once; about 8 a part) → `units.json` and `cen-judge.json`.
7. `sep` (msst-venv, never beside a render) → `stems.json`; commit the seal `phase_scratch_fresh_units` (`sha256`, `stems_sha256`).
8. `check --mode stored`, `check --mode fresh`, then `check --mode cap-plan`, the nam worker and `check --mode cap` (renders).

## 2. The rows (`learn/scratch_fresh.py`)

| Row | Dry guitar | Role |
|---|---|---|
| `fr-tuned` | the fine-tuned LOUDAR from the stem's search half, measured and placed | the candidate |
| `fr-rel` | the released LOUDAR from the same clip, same setting, seed slot 0 | the paired comparator |
| `fr-true` | the true DI | the control and ceiling |

- **The search is `fs-own`'s** (`scratch_own`), with unchanged shared code: `start_reference`, then `search_row_part` with `dry_sha256`; `answer_parts`, `deciding_stop`, `score_row_part`. The reference is `xlnoG@-3` blanked outside the search half. A fake-world test holds that the fresh rows hand the shared steps exactly what `fs-own` hands them. Only the guitar, its sha256, the row's name, the paths, the deciding set's name and the look-alike differ.
- **The LOUDAR rows.**
  - `prep` writes each stem's search half to `in/fr-stem/` in `loudar_run`'s format.
  - `tuned_run.py run` writes both rows from that input: `out/fr-rel/` with `--prior released`, and `out/fr-tuned/` with the sealed model.
  - `guitars` measures and places both, as `ld-stem` was built. fr-rel's run record must carry the released checkpoint's sha256 (`checkpoint.sha256`) and fr-tuned's the model sealed in `phase_scratch_tune_model`, both at seed slot 0 on one setting.
  - `build.json`'s sha256 goes into `phase_scratch_fresh_dry` before any search.
- **S1.** A technical refusal reruns once, then reads at Cen; the passing-only read sits beside.

## 3. The numbers and `XD_TABLE`

Per part, paired, on the answer arm:
- **G_tuned** = G(`fr-tuned`), the answer against Cen.
- **D_rel** = G(`fr-tuned`) − G(`fr-rel`).
- **G_true** = G(`fr-true`).
- **G_tuned − G_true**, the audit hold.

Each figure is read under two clusterings, by DI file and by band (`pipeline_fix.clustered`, the 90% cluster t interval), through `scratch_notes.paired_reading`.

**Co-deciding by direction (fix 1).** A figure reads "better" or "matches" only when both clusterings read it. It reads "worse" when either does. A missing interval under either clustering is no reading.

The first row that holds:

| # | Code | When | Then |
|---|---|---|---|
| 1 | XD-anomaly | A check fails, a figure has no usable interval under either clustering, or G_true reads worse under either | Stop; audit; nothing said before the audit |
| 2 | XD-no-room | G_true does not read better under both clusterings | To the user; the test has no room and says nothing about the route. Any G_tuned or D_rel worse reading is carried and audited as XD-worse is (fix 5) |
| 3 | XD-worse | G_tuned or D_rel reads worse under either clustering | Stop; audit; to the user |
| 4 | XD-wins | G_tuned and D_rel read better | The listening table, then the product step |
| 5 | XD-prior-level | G_tuned reads better | The route works; the fine-tune is not shown to matter; the user picks the weights |
| 6 | XD-relative | D_rel reads better | Iterate the fine-tune; the product is unchanged |
| 7 | XD-level | −G_tuned reads matches | To the user: a heard-size gain is ruled out, by the score; the route as built does not pay |
| 8 | XD-undecided | Anything else | To the user with the intervals; undecided is not failed |

- **The audit hold.** If G_tuned − G_true reads better under either clustering, the read is audited first. With no fault found, the code comes from the table.
- **Labels, which never change the code:**
  - `band-sensitive`: the DI-file read alone gives another code.
  - `kind-sensitive`: a kind left out gives another code. A kind is left out only when 6 DI files remain.
  - `shrunk-sensitive`: the shrunk arm's code differs.
  - `refusal-sensitive`: the passing-only code differs.
- **Beside:** cp50, clean, crunch, each band left out, each capture left out (fix 3), and the share of the true DI's gain kept.

**Power (fix 2).** The SDs come from stored per-part rows, by the 47's clusters:

| Figure | Stored analogue | Clusters | SD |
|---|---|---|---|
| G_tuned | `ld-stem` G50 on BKS+panel | 11 | 0.270 |
| D_rel | `ld-rec` − `ld-stem` on BKS+panel | 11 | 0.115 |
| G_true | row (b), answer arm | 35 | 0.186 |

- **Reproduced.** All three reproduce at declaration (read-only), and `inventory` stops if they do not.
- **Band level binds.** Under co-deciding, the band-level read limits the test. With the DI-file SD as a stand-in, 14 bands read a true −0.15 "better" 0.62 of the time and a true −0.20 0.84 of the time.
- **The SD is a stand-in, and mildly optimistic.** The real band SD is unknown and likely larger. The stored rows had mostly 2-part clusters, while about half the draw's clusters will have one part.
- **D_rel's 0.93 at 12 clusters is the floor case**, since that stored pair shares one prior.
- **Plainly:** the test decides a true gain of about −0.20 at band level, and that figure is a stand-in. `draw` prints the table at the realised DI-file and band counts.

## 4. The listening page and the ear table

- **Cards.** The 16 sealed cards, the held half, guitar only. Each card holds the record and four blind presets (Cen, `fr-tuned`, `fr-rel`, `fr-true`) through the true DI, levelled alike (`ear_vreal.level_group`); identical presets share a letter.
- **Layout.** `ladder_ear`'s regular layout: synced instant switching between the record and the presets, ranks with ties, and answers saved in the page. Each card has a seeded blind order.
- **Timing.** The page is built after the answers (128 renders). The user sits before being told the score.
- **The ear figures.** An exact one-sided sign test at 0.05, ties dropped. The page is valid when `fr-true` is heard above Cen by the same test; tuned against released sits beside.

| Ear, tuned against Cen | With the score's code | Final |
|---|---|---|
| (page not valid) | any | No ear verdict and no product change; to the user |
| Heard worse | any | No product change, and a judge audit on those cards |
| Heard better | XD-wins or XD-prior-level | Confirmed; the product step (behind the flag) |
| Heard better | any other | A lead, to the user; no product change |
| Not heard better | any | No product change |

## Spend

About 42k renders: three rows near 40k, the page 128, and units and proofs under 500. LOUDAR on the fresh parts takes about 92 min of CPU. This is the user's D6.

## Technical calls made in the declaration (for the orchestrator)

- **Lender pool:** the ladder's lent examples (`lends.json`), filtered to other bands. This avoids re-measuring D_CC's candidates. "No fresh band" was dropped on 2026-11-29: see the lender line above.
- **Scope answers in the draw** (2026-11-29):
  - The draw reads this page's answers and the DI scope page's stored verdicts for files this page did not card (heard Keep there), plus the training side's answers for the late files.
  - Build 54f287e91ad6's 9 "Drop: too low or too metal" answers are recorded as **processed**, by a declared table keyed by card id with the user's words and date (`SCOPE_CORRECTIONS`). That page had no processed button.
  - Processed DIs are untrusted on both sides. They are listed in `draw.json` and the export as `untrusted_di_files`, and `training_refusal` refuses them.
  - Later pages offer "Drop: processed", in di_scope's order.
- **Late files** take their sections from the training side's section screen (`PF/fs/tune/inventory.json`), so the two sides use one screen. Without it, `inventory` stops rather than guessing sections.
- **The capture-path proof** uses the first cap1 unit, because the first GOAT check part has no capture with stored values.
- **The fixes are recorded** in `phase_scratch_fresh_review_fixes`. The declaration's own key is never edited, because `route_guard` holds sealed values fixed.
- **Capture records:**
  - A capture is never used on two parts of one DI file.
  - The record is the DI section through the capture at the walk's level rule (`capture_units.level_gain_db`), in nam-venv.
  - A part whose measured class differs from its drawn class is refused.
- **`kind-sensitive`** compares the code with each kind left out, read only when 6 DI files remain.
- **The audit triggers fire under either clustering:** the audit hold, G_true worse, and the carried worse readings.
- **The scope page** carries every pool and small-band candidate not already heard Keep, and the late files' answers come from the training side's page. `unsure` counts as dropped, as on the DI scope page.
- **Both LOUDAR rows run through `tuned_run.py`**, the released prior with `--prior released`, so the paired difference holds only the prior.
