# Every control on the real rows: labels, training and measurement for the whole plugin (C0 to C5)

**Amendment 2 of the [every-control plan](every-control-plan.md).**

## Status

- **Declared** 2026-11-09, before any render, on the user's word: "go, but make sure that everything will eventually be measured and trained on. We must learn and be able to predict every single control." That repeats their coverage rule of 2026-10-21 and 2026-10-22, "every control is learned".
- **Amended the same day after its independent review.** The review found missing controls, a wrong start, a wrong ablation and too low a budget, and asked for a stop rule that converges. All of it is folded in below.
- **The user's go for C1a:** "Go", at about 10,000 renders, with the gate included.
- **The user's word on ranking pages:** several presets may share a rank, instead of a "can't tell" answer.
- **Every later step** with renders beyond C1a's, or with training, went to the user with its cost before it ran, until 2026-11-10. Then the user said: "next time, I prefer you to leverage the night and render or train whatever is needed instead of waiting for my approval. At max, I can stop the ongoing process if needed." From C2 on, a declared and reviewed step launches without a wait, and the user is told what runs.
- **C1a ran** on 2026-11-09 (10,237 renders, audited; [F69](pipeline-fix-plan.md)): by the score −0.205 on N12 and −0.030 on BKS (undecided; crunch −0.052), against the label. The user said yes to C1b (2026-11-09, at about 8,500 renders; the built C1b counts 9,070–9,608 after its review) and to a blind A/B page of C1a against the label; both are declared before they render.
- **C1b ran** on 2026-11-10 (8,391 renders, audited; [F70](pipeline-fix-plan.md)): by the score −0.008 on BKS and −0.004 on N12 against C1a, both undecided; on BKS most of it sits in the records whose mic changed. Its 3 kept effects are all false (N12's captures), so its keep rule is not used for labels. The C1a page is out with the user.
- **C2 ran** on 2026-11-10 and 11 (131,545 renders, audited; [F71](pipeline-fix-plan.md)): all 520 labels written, none refused or fallen back. By the score, on the held half against the stored label: GOAT −0.208, BKS stage 1 −0.108, stage 2 −0.129, C1a's 40 −0.056. 72 labels ended more than 10 dB quieter, and 90 can't reach −12 dBFS through the output control alone (49 of the stored labels couldn't). C3 trains on them (from 2026-11-11 06:25).
- **C2b ran** on 2026-11-11 (22,684 renders, audited; [F73](pipeline-fix-plan.md)): GOAT's amp choice by its labels reads −0.054 against a blind pick (119 of 130 items); its forced amp reads as blind. On BKS the amp a label picks moves with the recipe: the stored labels and C2's agree on 51 of 102 units, near chance (40). Under C2's labels the amp choice is worth about 3%, not 6%. C3b's amp-label recipe goes to the user first.
- **C3 ran** on 2026-11-11 (71 min of MPS, 8,442 renders, audited; [F72](pipeline-fix-plan.md)): by the score the adopted model (EQ, pedals and gate learned, the rest of the cab at S) is level with FTm on BKS, GOAT and N12, all undecided, and 10% closer than S. The EQ gains −0.039 on GOAT, and C3's core loses +0.034 there, so C3i, the declared isolation, is declared below. By the declared rule the adopted model replaces FTm; C4 can reverse it.
- **C3b ran** on 2026-11-11 (39 min of MPS, zero renders, audited; [F74](pipeline-fix-plan.md)): the amp head trained on real rows on the stored recipe's amp labels. By the score its pick beats W's by −0.027 [−0.042, −0.011] pooled, stage 1's "learns". But it picks the sw50r on 218 of 254 read units, and always picking the sw50r reads the same: it learned the labels' commonest amp, not each recording's. Stage 2, its full answer against the adopted C3's on all three amps (5,640 renders), is declared below.
- **C3i ran** on 2026-11-11 (72 min of MPS, 1,408 renders, audited; [F75](pipeline-fix-plan.md)): by the score both causes cost C3's core. C2's core labels alone read +0.028 [+0.016, +0.040] worse than FTm's on GOAT (BKS −0.010, undecided), and C3's wider objective adds +0.007 [+0.001, +0.013] pooled. The declared reading is "both", so C3s, the one (b) follow-up, is declared below. The adopted C3 stands.
- **C3b stage 2 ran** on 2026-11-11 (5,640 renders, audited; [F76](pipeline-fix-plan.md)): by the score C3b's full answer is level with C3's (−0.009 pooled), just worse on BKS clean, so it went to the user, who kept C3's pick. With the model's own settings, choosing the amp per recording is worth −0.093 on both sets and both classes, and the stored labels don't point to it. C3c, the amp head on the amp that suits C3's own answer, is declared below on the user's "Yes, try it".
- **C2r and C3r ran** on 2026-11-11 (36,948 + 3,840 renders, 2 h 9 min of MPS, audited; [F77](pipeline-fix-plan.md)): C2r's labels beat their starts on cap1 (−0.179) and n12 (−0.356), the panel undecided (−0.073). R-all − R-ctl −0.059 [−0.078, −0.040] on the deciding pool, decided on BKS, GOAT and the panel, part of it R-ctl's early stop (where E matches, about −0.04); R-all − C3 level (BKS −0.008, GOAT −0.013, undecided). By the declared rule R-all's all-labels model replaces C3; C4 can reverse it.
- **C3s ran** on 2026-11-11 (81 min of MPS, 2,810 renders, audited; [F78](pipeline-fix-plan.md)): the split loss improves the core (C3s-core − C3-core −0.019, − C3i −0.011, both decided), but the adopted configuration only by −0.008, undecided, so C3's recipe stands; the split loss is the next retrain's candidate.
- **C3c ran** on 2026-11-11 (37 min of MPS, zero renders, audited; [F79](pipeline-fix-plan.md)): by the score its pick doesn't beat always-sw50r (+0.031, undecided), though it beats a prior-only head. A zero-render cost-target probe on the input the model reads (the guitar in its backing, no separator; corrected 2026-11-13) finds nothing either, so by the declared stop rule learning the amp from the audio stops on that input. It is untested on the product's X-LANCE stem. The other routes go to the user.
- **A1 ran** on 2026-11-12 (6,120 renders, audited; [F80](pipeline-fix-plan.md)): the stock-DI amp pick reads "learns" by its rule on GOAT alone (−0.017 against always-sw50r), leaning worse on BKS (+0.052), level pooled; on the clean amp track −0.039 pooled. A2, its confirmation on R-all and fresh units, is declared below.
- **A2 ran** on 2026-11-12 (12,096 renders, audited; [F81](pipeline-fix-plan.md)): A1's pick, frozen, on R-all's answers reads "learns" by its rule. By the score it beats always-sw50r on cap1 (−0.049, decided on 19 creators) and GOAT (−0.017), level on the panel and BKS, worse nowhere; −0.022 pooled against R-all's own amp head. A3, its ear check, is declared below.
- **A3's page is out** (2026-11-12, 108 renders in about 1½ min; the canary passed, every clip's judge equal to A2's or C3r's; build 2ed5fb7b1046, 20 items). It waits for the user beside C4's.
- **C4 and A3 were answered** on 2026-11-12 ([F82, F83](pipeline-fix-plan.md)).
  - **C4:** the adopted model isn't heard below FTm or S, so it stays. It leans above FTm (0.61, undecided); on new creators the two are level (0.45). FTm is heard above S (0.71, p 0.019). The listener skipped 4 items as single-note DIs.
  - **A3:** the stock-DI amp pick is heard closer than R-all's own amp pick (0.67, p 0.041, "above"), so it is the amp choice for the generate path. Against always-sw50r it's undecided (0.57).
  - **Before the model ships:** the loudness step, LS, declared below on the user's yes (2026-11-12). The user also kept Dark Ride 29 as a crunch stock DI: on cap1 the pick reads as well on the half where it holds one note (crunch −0.062 against −0.036 on the other; GOAT's crunch is near zero on both), and no clean crunch replacement is in the pool.
- **LS ran** on 2026-11-12 (314 renders, audited; [F84](pipeline-fix-plan.md)). Matched to S's loudness on the 2 stock DIs, the presets sit a median 0.65 dB off S on the song's own DI (unmatched 8.2 dB): 21 of 29 within 1 dB, 27 within 2 dB, no clamp. By the rule the step goes into the generate path. At equal loudness they peak about 2 dB above S, and 18 of 29 go over 0 dBFS. The short page is next.
- **LS by ear** (2026-11-13; [F84](pipeline-fix-plan.md)): of 12 pairs, the matched preset was heard about as loud as S on 6, quieter on 5 and louder on 1. No bias is shown (p 0.22), so the step stands.
- **T0 ran** on 2026-11-12 (zero renders, audited; [F85](pipeline-fix-plan.md)). On the clean guitar, matching to other performances' known settings reads every effect's on/off and most knobs. On the stem only reverb and delay on/off survive, weakly (AUC 0.57 and 0.58). By the rule six parameters go to R3 (a stem that keeps effects, the user's call). Reverb and delay on/off pass R1's letter but are too weak to act on (no vote threshold separates them), so R3 is their lever too. Reverb decay and delay feedback stay on R4.
- **T1 is declared below:** the cloud researcher's masking-channel test, which puts each candidate through the song's own backing and separator. It could get past the stem's loss without fine-tuning the separator.
- **T1 and its arm P ran** on 2026-11-13 (4,524 renders, 2,262 separations, audited; [F86](pipeline-fix-plan.md)). Render-and-compare through the song's own masking doesn't read delay time: 11 of 134 within 10%, about chance, against F52's 38, and arm P with each song's own DI does no better (3 of 40). Diagnosed afterwards, there are two causes: the stems keep their delay on only about a quarter (36 of 134), more when the guitar is exposed and in mastered mixes, and T1's correlation pick throws even that away. The candidates keep their echo through the channel. Next, T1x: the same mixes with the guitar exposed.
- **T1x ran** on 2026-11-13 (zero renders, 268 separations, audited; [F87](pipeline-fix-plan.md)). With the guitar exposed, the stems keep their delay about twice as often (27% as drawn, about 50% at −3 and 0 dB), while T1's correlation pick stays near chance. So delay time is read from the stem directly, as F52, and render-and-compare adds nothing for it. Post hoc, at those levels the direct reading also beats the prior on log2 error, but all or nothing (the misses are far off) and with no confidence gate yet.
- **T0x ran** on 2026-11-13 (zero renders, 770 separations, audited; [F88](pipeline-fix-plan.md)). At the product's exposure the separated stem recovers about half of delay's dense-to-clean gap and passes delay on/off (AUC 0.69; precise at a 0.7 vote: 9% of offs on against 32% of audible delays) and delay time, with reverb mix and tremolo on/off weakly. Reverb on/off passes only the rule's letter, unchanged by exposure. Delay mix and the tremolo knobs need a better stem, and reverb decay and delay feedback aren't read even clean. On/off still needs a threshold set on known truth. The first candidate effect reader is delay.
- **D1 ran** on 2026-11-13 (zero renders, audited; [F89](pipeline-fix-plan.md)). The delay reader's rule, set on known truth: at a 10% false-on target it catches 24% of audible delays and sets their time within 10% about half the time. It's rare and not yet precise: 61% of the delays it switches on are real at the draws' share, and 32% if a quarter of songs carry one. The real-song test by ear is next, and the acceptable wrong-echo rate is the user's call.
- **A2s ran** on 2026-11-13 (zero renders, 386 separations, audited; [F90](pipeline-fix-plan.md)). On the songs' X-LANCE stems, the product's input, A2's frozen amp pick still "learns": cap1 −0.054, GOAT −0.029, worse nowhere. It's level with A2's backed-mix pick on cap1 and better on GOAT. The generate skill's model path (product PR #473, behind a flag) uses it. The real-song test is next.
- **R1 declared** on 2026-11-13, on the user's "Yes for all" and their seven songs ("All these fit. Cut It Out has the highest gain but it's not metal"). It's the real-song test by ear: generate's research preset, the model path, and the model path with the delay reader, ranked blind against each song's separated guitar. It's descriptive: seven songs, one listener. The default is the user's call.
- **C1a by ear (2026-11-10):** heard closer than the label, 0.68 [0.54, 0.82], p 0.020 on 14 cards (N12 0.79; BKS 0.57, undecided). By the declared rule that is "above", so C2 stands on C1a's recipe ([F69](pipeline-fix-plan.md)).
- **V-real read for the exam (2026-11-17).** On the user's go of 2026-11-16 to follow the independent review's plan, V-real is read once more, for the real-song exam (Step 1; [plan](real-song-exam-plan.md), ledger `phase_exam`): the shipped model path on its released mixes, by the score and a blind page. Nothing is chosen on it. Whether V-real is from now on recorded as the real-song development yardstick rather than the one final exam is open for the user.
- **Every trusted real row, by rotation (2026-11-10).** The user asked why only GOAT and BKS train, then said "Go for 3" to training and testing on every usable track by rotation. C2r and C3r are declared below, before any render or training; V-real and the reserve stay sealed.
- **Bookkeeping.** Ledger `pipeline-fix`, `phase_c1a`, `phase_c1a_a1` (Amendment 1), `phase_c1a_outcome`, `phase_c1a_ear` (C1a by ear), `phase_c1b`, `phase_c1b_outcome`, `phase_c2`, `phase_c2_outcome`, `phase_c3`, `phase_c3_outcome`, `phase_c3i`, `phase_c3i_outcome`, `phase_c3s`, `phase_c3s_outcome`, `phase_c3b_s2_outcome`, `phase_c3c`, `phase_c2r_outcome`, `phase_c3r_outcome`, `phase_c3c_outcome`, `phase_c3b`, `phase_c3b_outcome`, `phase_c3b_s2`, `phase_c2b`, `phase_c2b_outcome`, `phase_l1c`, `phase_c2r`, `phase_c2r_a1`, `phase_c2r_a2`, `phase_c3r`, `phase_c4`, `phase_a1`, `phase_a1_outcome`, `phase_a2`, `phase_a2_outcome`, `phase_a3`, `phase_a3_page`, `phase_c4_outcome`, `phase_a3_outcome`, `phase_ls` and `phase_ls_amendment`, `phase_ls_outcome`, `phase_ls_ear_outcome`, `phase_t0`, `phase_t0_amendment`, `phase_t0_outcome`, `phase_t1`, `phase_t1p`, `phase_t1_outcome`, `phase_t1p_outcome`, `phase_t1x`, `phase_t1x_outcome`, `phase_t0x`, `phase_t0x_outcome`, `phase_d1`, `phase_d1_outcome`, `phase_a2s`, `phase_a2s_outcome`. Code: `learn/full_controls.py` (C1a), `learn/c1a_ear.py` (C1a by ear), `learn/full_controls_c1b.py` (C1b), `learn/full_controls_c2.py` (C2), `learn/full_controls_c3.py` with `pipeline_fix train-ft --c3` (C3) `learn/full_controls_c2b.py` (C2b), `learn/c4_ear.py` (C4), `learn/amp_di_compare.py` (A1), `learn/amp_di_compare_r.py` (A2) `learn/a3_ear.py` (A3) `learn/loudness_step.py` and `learn/ls_ear.py` (LS) and `learn/fx_t0.py` (T0) and `learn/fx_t1.py` and `learn/fx_t1p.py` (T1) and `learn/fx_t1x.py` (T1x) and `learn/fx_t0x.py` (T0x) and `learn/fx_d1.py` (D1), `learn/product_path.py` (the model path) and `learn/amp_di_compare_s.py` (A2s), tests `tests/test_full_controls.py`, `tests/test_c1a_ear.py`, `tests/test_full_controls_c1b.py`, `tests/test_full_controls_c2.py`, `tests/test_full_controls_c3.py` and `tests/test_full_controls_c2b.py`. Results go in [pipeline-fix-plan.md](pipeline-fix-plan.md), F69 on.

**The every-control plan's stage 1 never ran.** It is a true-DI oracle for the groups with no number, about 13–14k renders. It was approved on 2026-10-22 and waited for a trusted data list. Then the work moved to the trusted data and the pipeline fix. This amendment carries its goal onto today's route (FT2 and its real rows). It folds stage 1's never-measured groups in as C1b.

## Why
- **The goal** is the most accurate preset over all settings, from a song alone.
- **What the labels set.** Today's labels (J0's search through the true DI, `knob_ceiling.space`) set the input gain, each amp's own knobs and switches, the two mics, and the cab placement: position, distance, the right cab and its level.
- **What FT2 learns.** Only those. It holds every other control at S, on purpose: on real rows, unsearched heads taught S's constants (F55).
- **This is not the first model of every control.** T3's D_F5 and D_CC set all 115 Morgan controls from plugin renders. F5 was not shown better on real songs, and its time-effect heads learned nothing ([T3 design](trusted-data-t0-design.md)).
- **How C3 differs:** it learns the new controls from search labels on real rows, recorded through captured and real amps, not from plugin renders alone. That is the route on which FT2 beat S.
- **G1** (2026-11-09, zero renders) split FT2's gap to the label over drive, tone and cab. It can't see controls that the label never set.
- **What the earlier ceilings measured on other development data,** with the true DI and no model:
  - **The EQ on top of the knobs:** −0.079 [−0.117, −0.040], 14 of 14 bands ([knob ceiling](knob-ceiling-results.md)).
  - **The pedals with a wider input gain:** −0.023 [−0.033, −0.013], about half from the pedals and mostly on crunch ([knob ceiling 2](knob-ceiling-2-results.md)).
  - **Time effects:** −0.010 [−0.022, +0.002]. They are wet on 14 of 48 cells. Where the judge's gain was clear, the listener heard wet as closer on 3 of 3.
  - **Amp choice:** −0.044 [−0.062, −0.026] (every-control stage 0b).
  - **Visibility:** every screened control moves the judge (stage 0c).

## C0: coverage

Morgan's 131 rows are `every_control.table("morgan")`. Tone King's 100 rows are `every_control.table("toneking")`. Today: labelled on real rows (L), trained in FT2 (T), measured (M).

| Family (rows) | L | T | M | Route | Blocker |
|---|---|---|---|---|---|
| Input gain, amp knobs and switches, mic types, cab position and distance, right cab on and level (25) | yes | yes | F43, G1 | today | none |
| Amp choice, `selectedAmp` (1) | BKS: the argmin over its three labels (stored and C2). GOAT: C2b's argmin over three like-for-like `K.space` labels (F73) | C3b: on the stored recipe's labels, both sets (F74). C3 and FT2 mask it on real rows | stage 0b, −0.044; C1a −0.058; C2b −0.054 on GOAT; C3b's pick −0.047 against blind, but always the sw50r reads the same (F74) | C3c (declared below): the amp head on the amp that suits C3's own answer, read at zero renders | picking per recording is worth −0.093 on the model's own answers, on both sets and classes (F76), and the stored labels point away from it. C3b not adopted (the user, 2026-11-11) |
| Amp EQ: on, 9 bands, high- and low-pass, ×3 amps (36) | C1a; C2 on every FT2 row | C3 | knob ceiling (d); C1a (F69) | C1a, C2 | none |
| Pedals: compressor 5, drive 1 4, drive 2 5 (14) | C1a; C2 on every FT2 row | C3 | knob ceiling 2; C1a (F69) | C1a, C2 | none |
| Gate: on, threshold (2) | C1a; C2 on every FT2 row | C3 | C1a: inert (F69) | C1a, C2 | none |
| Time effects: reverb, delay, tremolo, with tremolo level and tape drive (17) | the switches off by source in C2 (not searched, not a learned label); the knobs masked | not in C3: masked on real rows and held at S in every answer (C3 in detail) | knob ceiling 2; C1b: the 0.02 keep rule let false effects through (3 of 31 N12 records, 3 of 114 searches), not fit for labels (F70) | delay: the board route brd-delay (declared 2026-12-09: a detector of delay on/off, time and level from the song, read on brdl-1; [board-plan.md](board-plan.md#brd-delay-a-delay-detector-from-the-song-declared-2026-12-09)); before it, in order: (1) at zero renders, each effect switch's loss on NS against its marginal; (2) a reader that hears effects through a backing on rows whose truth is known; (3) only then real wet rows: Morgan's effects, amp and cab sections off, rendered onto dry real targets (check the chain order first) | no reader hears effects through a backing: W, trained on exact plugin labels, reads NS at about the marginal (switches 0.612 against 0.617), and F48 to F52 found none |
| The amp's spring: pr12 Reverb and Dwell, sw50r Reverb (3) | `springOn` off by source in C2; the knobs masked | as the time effects | knob ceiling 2; C1b: as the time effects (F70) | as the time effects | as the time effects |
| Room mics: on, level, per side (4) | C1b; C2 stage A | C3 | C1b: barely tested (one-cab records tried the left room on at −6 dB once; levels searched only where a room went on, 1 record) (F70) | a real test of the rooms; still open | stage A's budget: 16 evaluations over 7 controls |
| Left cab on and level (2) | C1b; C2 stage A | C3 | C1b: mostly balance (34 of 38 two-cab records moved it, 4 to +6 dB; 3 N12 records turned it off) (F70) | C1b, C2, with both cabs on | none |
| Cab phase, left and right (2) | C1b and C2: the right cab's phase, both cabs on | C3 | screen: J0 hears it up to 0.296; C1b: flipped on 0 of 38 two-cab records (F70) | C1b stage A; one switch carries the relative phase a mono judge hears, the left held | the left switch's own meaning is stereo: with the stereo row |
| Stereo: doubler on and spread; cab pan and stereo per side; delay width and ping-pong (8) | the doubler off by source in C2 (the sources are mono); the rest no | no | screen only | needs a stereo term from the song's stereo image | J0 is mono; no stereo target yet |
| Mic types outside GOAT's short lists | no | no | never: C1b and C2 re-test the short lists only | widen the lists, or a full mic-alternative stage (C2 does not widen them) | budget |
| Combinations of time effects (two or more on) | no | no | never | a second effect searched on top of a kept one, once a keep rule passes on a source with known effects | budget, the keep margin's comparisons multiplying, and the time effects' blocker above |
| Tempo sync: delay sync, tempo and sync note; tremolo sync and sync note (5) | no | no | none | written free, as ms and Hz; tempo-locked delay needs the song's tempo from beat tracking | no beat tracker in the pipeline |
| Section switches: amp, EQ, pedal, cab, effects (5) | no | no | none | held on; each section's own switches carry the same sounds | none: a reparametrisation |
| Output gain (1) | no | no | invisible: the judge removes level | the loudness match | the output's range: with it at +24 dB, 90 of C2's 520 labels still peak below −12 dBFS, and 49 of the stored labels FTm trained on (F71). Raising the cab mics closes 11 of the 90, so the match needs the amp's volume (which changes the tone) or a reported shortfall, with its own yardstick, declared before any preset ships |
| Room mic types (2) | no | no | none | no UI control in the plugin | none: not exposed |
| Custom IR paths, left and right (2) | no | no | none | empty means the internal cab; learning them means shipping an open IR set | **the user's decision** |
| Transpose, preset name (2) | no | no | none | pitch, not tone; a name | none |
| **Tone King: all 94 controls** (100 rows) | no | no | stage 0d's renderer smoke only | its own oracle and labels, as knob ceiling 2 deferred | a renderer that can search; switches stored as "0" and "1" |

### Tone King X: every manifest key (111), 2026-12-19

Tone King Imperial MKII X (pack `toneking_x`) replaces the original in the product; the Tone King row above counts the
original's controls. Generated by `python -m learn.board_tk coverage` (a test holds the two equal). Today no control is
labelled, trained or measured on X. The plan: [board-plan.md](board-plan.md#tone-king-x-groundwork-t11-declared-2026-12-19).

| Control | Place | Rule now | Route to being learned | Blocker |
|---|---|---|---|---|
| `parameters/inputGain` | step 1 | every_control's Tone King range | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/ampAttenuation` | step 1 | no Morgan twin. The attenuation's 6 ordered levels are one categorical dim (every_control's form), tried by coord_search at each new step size | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/hfComp` | step 1 | no Morgan twin. The attenuation's 6 ordered levels are one categorical dim (every_control's form), tried by coord_search at each new step size | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/rhythmVolume` | step 1 | searched when the channel is Rhythm; on Lead held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/rhythmTreble` | step 1 | searched when the channel is Rhythm; on Lead held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/rhythmBass` | step 1 | searched when the channel is Rhythm; on Lead held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/rhythmChannelAttenuationBypass` | step 1 | searched when the channel is Rhythm; on Lead held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/leadVolume` | step 1 | searched when the channel is Lead; on Rhythm held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/leadTone` | step 1 | searched when the channel is Lead; on Rhythm held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `ampParameters/leadMidBite` | step 1 | searched when the channel is Lead; on Rhythm held at the start's (silent) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftCabPosition` | step 1 | the left pair only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftCabDistance` | step 1 | the left pair only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightCabPosition` | step 1 | the left pair only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightCabDistance` | step 1 | the left pair only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightCabMicLevel` | step 1 | as Morgan's; the switch only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightCabActive` | step 1 | as Morgan's; the switch only when the start has the left cab on | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand1` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand2` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand3` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand4` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand5` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand6` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand7` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand8` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQBand9` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQHpf` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `toneKingEQ/toneKingEQLpf` | step 1 | searched in step 1 and again in step 2B, as Morgan's | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `compressor/compressorActive` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `compressor/compressorCompression` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `compressor/compressorVolume` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `compressor/compressorBlend` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `compressor/compressorSpeed` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive1/drive1Active` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive1/drive1Drive` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive1/drive1Level` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive1/drive1Bass` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive1/drive1Treble` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive2/drive2Active` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive2/drive2Drive` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive2/drive2Level` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive2/drive2Bass` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `drive2/drive2Treble` | step 1 | as Morgan's pedals | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `parameters/gateActive` | step 1 | as Morgan's: searched, then the written preset keeps the given preset's gate (board_tame.product_fixed, product_rebuild.GATE_FROM) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `parameters/gateThreshold` | step 1 | as Morgan's: searched, then the written preset keeps the given preset's gate (board_tame.product_fixed, product_rebuild.GATE_FROM) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftCabActive` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftCabMicLevel` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftRoomActive` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftRoomMicLevel` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightRoomActive` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightRoomMicLevel` | step 2 | step 2A; with the right cab off the left room pair only | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/rightCabPhase` | step 2 | step 2A, right cab on; it sounds only with both cabs on (inert otherwise) | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read |
| `cabParameters/leftMicType` | step 2 | step 2B, each cab that is on, over MIC_RULE's short list | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read; the mics outside the short list are never tried |
| `cabParameters/rightMicType` | step 2 | step 2B, each cab that is on, over MIC_RULE's short list | searched (A2, then brd-tk-tame); labels from the fits | A1's render check; the fits are held until brdi-1 is read; the mics outside the short list are never tried |
| `ampParameters/ampChannel` | held | the start's | the fits run each unit on both channels (the channel cell) | the rebuilt carrier ranks amps at chance; the fits are held |
| `eqParameters/sectionActive` | held | on; a start with it off goes flat first (eq_start) | its bands carry its sounds | none: a reparametrisation |
| `ampParameters/sectionActive` | held | on; a section the start has off comes on with its features off (SECTION_MEMBERS) | each feature's own switch carries its sounds | none: a reparametrisation |
| `cabParameters/sectionActive` | held | on; a section the start has off comes on with its features off (SECTION_MEMBERS) | each feature's own switch carries its sounds | none: a reparametrisation |
| `preFXParameters/sectionActive` | held | on; a section the start has off comes on with its features off (SECTION_MEMBERS) | each feature's own switch carries its sounds | none: a reparametrisation |
| `wahParameters/sectionActive` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `wah/wahAutoWah` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `wah/wahPosition` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `wah/wahSensitivity` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `wah/wahAttack` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `wah/wahRelease` | held | section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned without it | research's values, merged back after the trim-back | no wah reader from a song yet |
| `ampParameters/reverb` | held | level and depth 0 in the search, speed at the start's; research's values merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `ampParameters/tremoloDepth` | held | level and depth 0 in the search, speed at the start's; research's values merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `ampParameters/tremoloSpeed` | held | level and depth 0 in the search, speed at the start's; research's values merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `postFXParameters/sectionActive` | held | the start's, every effect in it off in the search; research's merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `chorus/chorusActive` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `chorus/chorusRate` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `chorus/chorusDepth` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `chorus/chorusMix` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayActive` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayMix` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayFeedback` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayHighPass` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayLowPass` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayMode` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delaySync` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayNoteL` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayNoteR` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayTempo` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayTimeL` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `delay/delayTimeR` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbActive` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbMix` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbDecay` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbPreDelay` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbLowCut` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `reverb/reverbHighCut` | held | off in the search; research's block merged back | research's values, merged back after the trim-back | effects are not readable from a song yet (brd-fx, brd-delay) |
| `parameters/doublerActive` | held | off in the search; research's merged back | research's values, merged back after the trim-back | the judge is mono; no stereo target |
| `parameters/doublerSpread` | held | off in the search; research's merged back | research's values, merged back after the trim-back | the judge is mono; no stereo target |
| `cabParameters/leftCabPan` | held | the start's | a stereo term from the song's image | the judge folds to mono |
| `cabParameters/rightCabPan` | held | the start's | a stereo term from the song's image | the judge folds to mono |
| `cabParameters/leftCabPhase` | held | the start's | a stereo term from the song's image | the judge folds to mono |
| `parameters/outputGain` | held | the level step, last: the given preset's level on the class's stock DIs | the level step | the judge removes level |
| `parameters/transpose` | held | no shift; a given preset with a shift is refused ('transpose') | none: pitch, not tone | none |
| `/name` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `/version` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `/selectedAmp` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `cabParameters/cabStereo` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `cabParameters/leftChosenIRFilePath` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `cabParameters/rightChosenIRFilePath` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `cabParameters/leftIsCustomIR` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `cabParameters/rightIsCustomIR` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `toneKingEQ/toneKingEQActive` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `parameters/doublerSpreadLocked` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `parameters/gateLocked` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `parameters/inputLocked` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `parameters/outputLocked` | never | bookkeeping, a file path, or not writable | none | not a tone control |
| `parameters/transposeLocked` | never | bookkeeping, a file path, or not writable | none | not a tone control |

**No row leaves the table.** A small measured gain sets a family's priority, never whether it is learned. A family with no working route stays open, with its route and blocker named.

## The steps
- **C1a** (approved; this plan in full below): the EQ, pedals, compressor and gate on top of the label. On N12's 31 units and BKS's 40, as labels and a measurement.
- **C1b** (declared before it runs; the user's go): the time effects, the spring, the room mics and the left cab, on C1a's records.
  - Each effect is searched on its own, rendered in a fresh process, with a keep margin declared first (knob ceiling 2's stage 2).
  - Stage B re-tests GOAT's short mic lists (`night2.mic_lists`, the same lists N12's v2 labels came from), now with an EQ re-tune beside each mic, since the EQ can compensate for a wrong mic.
  - The mics outside those lists stay open in C0. The route is to widen the lists in C2, or to run a full mic-alternative stage.
- **C2** (declared in detail below): C1a's search at budget 200 and C1b's stages A and B on every FT2 real training row, with no effect stage. That is GOAT's 214 (`goat_labels`) and BKS's 306 (`real_labels(2)`: all three forced amps of every unit), of which C1a's 40 come last, continued.
  - **Cost:** at most about 129k renders, plus about 6.1k for C1a's 40.
  - **C1a's BKS records are continued, not searched again.** Each is replayed from its stored trials (`coord_search` only truncates at its budget) at zero renders, and only the evaluations past 100 are rendered. The replay was checked exact on all 40 at zero renders. The 6 that ran to 300 already hold their 200 incumbent.
- **C2b** (declared in detail below): amp choice on GOAT. `K.space`'s main stage, exactly as GOAT's stored labels were searched, on each labelled unit's two other amps; the unit's amp is the argmin over the three. At most 22,684 renders, run after C3's read. No training: the amp head on real rows is C3b's.
- **C3** (the user's go, training): FT2 retrained on the full labels.
  - **Masks.** Each record trains only the heads its own search covered: `searched_heads` generalised to a per-record space. For C2 records that is `searched_keys`: C1a's space plus stages A and B, never an effect knob. `EQActive` is masked: it is forced on. Unmasking unsearched heads would repeat F55.
  - **The effect switches** (C2's `known_keys`, off by source) are trained as C3 declares before it trains: masked on real rows, or unmasked with a read on audio that has effects (C0).
  - **A C1a or C2 label that fell back** (stored as `None`) falls back to its source label, with the source's `K.space` mask. A C2 record refused at its start, or for an inexact replay, does the same.
  - **The read is H4's,** with one row beside: C3 with the new controls at S, because C1a also re-tunes the core knobs.
  - **Adoption, per family:** "C3 less C3 with that family at S" is at or below 0 by the score, and C4 does not reverse it. A family not adopted is written at S in the product and stays open, with its next route and blocker named.
- **C2r and C3r** (the user's go, 2026-11-10, "Go for 3"; declared in detail below): every trusted real row by rotation. C2r labels batch 1's 121, N12's 31 and the panel's 18 clean units with C2's recipe (at most about 42,800 renders, after C2b). C3r trains C3's recipe on all 690 rows by 4 folds, with no shared DI file, creator or panel band across a fold, against a control without the new rows, and reads both by the score on every set. V-real and the reserve stay sealed; batch 3 stays C4's.
- **C4:** a blind page of full-control presets against FT2 and S. Declared in detail below: the adopted model (R-all), FTm and S, ranked against the record on batch 3's 18 trusted units.
  - Ranks allow ties: several presets may share a rank, and a tie counts as no preference. Repeats of the decision pairs.
  - Effect pages are guitar-only with instant switching.
  - It uses cards nobody has heard (below).
- **C5** (the user's question, 2026-11-09; declared before it runs; the user's go): the heavy clean-up re-tested on the full-control model, below.
- **When the sequence ends.** It returns to the user when every row of C0 has an adopted route or a named open one, with its blocker.

## C1a in detail
- **Records:**
  - **N12's 31 units:** `score_ear.wide_units()`, each with its `captures2/search` record. The search and held halves are as stored.
  - **BKS's 40 stage-1 units** (`pipeline_fix.stage_units`, stage 1), one record each. The record is the amp whose stored label has the lowest `best.judge[search]`. That is the search's own choice, made on the search half, and the first real amp label.
  - **real_out:** the 2 BKS units in H4's real_out (`pipeline_fix.h4_exclusions()`) are searched and reported apart. BKS is one band, so its clusters are its DIs.
  - **N12's labels are measurement only.** They never become C2 or C3 training rows: N12 is FT2's, H4a's and H4b's read set.
  - **Not touched:** V-real, NS, the panel, the reserve (`HELD_BANDS` apart from BKS), and GOAT (it is C2's).
- **The unheard-card pool for C4 and C5.** This is N12's 31 units less every unit already heard on N12's page and H4b's (`ear-wide/plan.json`, `ear-wide/h4b/plan.json`). That leaves **7 units**, or 9 if N12's unplayed spares count: Ale Lak 2, Storm Of Particles 2, Dark Ride, The Travelling Band (clean), and Rebuild The Evil (crunch). Counted 2026-11-09 at zero renders.
  - **Since then, none is left (2026-11-10).** C1a's ear page played all 7 (C1a by ear), so they are now on a ranking page. C4's unheard source is batch 3 alone (L1c, below), and C5's unheard pool is empty until a new source is declared for it.
  - **No top-up source exists yet.** It was checked at zero renders:
    - batch 2's 32nd trusted unit has no finite held judge;
    - its other 115 units failed the gate;
    - batch 1's units trained N9's and N10's arms;
    - GOAT and BKS are training rows;
    - V-real and the panel are held out.
  - **C4 needs a new source before it is built,** such as a third capture batch, on the user's yes.
  - **The source (2026-11-10):** the user said yes to a third capture batch, and 44 captures were fetched for C4. Their units and ear gate are L1c, [below](#l1c-in-detail-batch-3s-units-and-ear-gate-declared-2026-11-10-before-any-render-ledger-phase_l1c).
- **Start:** the record's stored label, with one declared change. Every S already has its amp EQ and the EQ and pedal sections on, so `knob_ceiling2.stage1_start` changes only inert keys: the knobs of pedals that are off, set to neutral.
  - **The declared change:** the start has the gate on at the factory threshold, as `every_control.group_plan("gate")` does. A label with the gate off gets it on at −80 dB, as the factory presets do: 102 of 107 have the gate on, 74 at exactly −80, median −80. A label with the gate on keeps its threshold.
  - So the search tries the threshold of a gate that is on, and the switch beside it, not a flip to a near-inert gate.
  - **The check:** the first evaluation's search-half value must equal `best.judge[search]` within 0.005 in log. That also verifies that the gate on at −80 dB is inert on the record. Its render sha is recorded beside `best.render_sha256`. A miss stops the shard.
- **Space:** `knob_ceiling2.stage1_space`'s controls, about 37 to 42 an amp. The core knobs have input gain at FT2's head range, −20 to +12 dB, not −24. Then the amp EQ, drive 1, drive 2 and the compressor, plus the gate: `gateActive` as a switch and `gateThreshold` from −96 to 0 dB.
  - The mic types are held at the label's.
  - **The factory threshold** is the median threshold of the factory menu's presets with the gate on, read from the preset files at zero renders (`full_controls.factory_gate_median`). The draw refuses if none has the gate on.
    - **Used: −80 dB.** 102 of the 107 factory presets have the gate on, with a median of −80.0, the same as the table's neutral. `c1a-draw` re-reads it and refuses on a mismatch.
  - **Canonical form:** `canon_pedals`, then the gate's: an off gate's threshold stays at −80 dB. A move that changes nothing audible costs no render.
- **Search:** `knob_ceiling.coord_search` from the start, with `canon`, seed 20261123, which no other run uses.
  - **Budget:** 100 evaluations on every record.
  - **The calibration subset:** a seeded subset of 12 records, 6 from each set, drawn by `c1a-draw` with seed 20261124, runs on to 300. The search is deterministic and the budget only truncates it, so the subset's first 100 evaluations are its 100-budget run.
  - **Checkpoints:** incumbents at 50, 100, 150, 200 and 300 evaluations, with both halves' judge from the in-process render.
  - **Declared now: C2's budget** is the first checkpoint at which the median, over the subset's records, of each record's ratio gain(n) / gain(300) on the search half reaches 0.9. The gain is ln(d_start / d_incumbent). Records with no gain at 300 are left out.
- **Harness:** `pipeline_fix.search_units`'s and `cmd_real_search`'s render path.
  - The audio: `song_bank.measure` of the section's DI, `pretrain_set`'s trim, `real_amp_track` for the reference, and the record's stored lag.
  - The renderer: `cc_build.new_renderer`, with edits in `sorted_x`'s order.
  - Each record runs in its own renderer process, primed once with its own start. At most 3 render processes, by `local_objective`'s cap. The disk guard is 31 GB.
  - `fallback_reason` is applied to each new label: a silence floor on the render's peak, or a refused search-half objective. It is not a test of high peaks. A fallback label is stored as `None`.
- **Recorded per record:**
  - **The record itself:** every evaluation's setting and both halves' judge, the checkpoints, and the in-process best.
  - **Fresh renders** (each in a new process with one priming render, as `audibility_measure.fresh_render`):
    - the 100-budget best;
    - the 300-budget best on the subset;
    - four ablations of the 100-budget best: pedals reset to the start's, amp EQ reset to the label's, both reset, and the gate reset to the start's. That is the gate on at its start threshold, or, for Amendment 1's gate-off starts, the gate off.
  - All of them are judged on both halves.
  - **Reuse:** an ablation whose canonical setting equals the best's reuses the best's fresh render, and the 300 best does too when it equals the 100 best. Each is marked `same_as_best`.
  - **Also stored:** the start's settings (`start_settings`), and `measurement_only: true` on N12's records.
- **The label is stored in today's record schema** (`unit`, `amp`, `select`, `search`, `held`, `lag`, `s_judge`, `curve`, `best`, `label`). It goes in parallel directories, `captures2/search-c1a/` and `real/search-c1a/`, with each record's searched-key list for C3's per-record masks.
- **Rows** (held half, ln ratio, per set, all and by class; clustered by DI for BKS and by band for N12; 90% cluster-jackknife t intervals, df = clusters − 1, record-weighted; beside each, the band-weighted reading from `pipeline_fix.clustered` with its per-cluster breakdown; the threshold-move count, the start row and the median gains added 2026-11-09, before any C1a result is read):
  - **The primary:** C1a's fresh 100-budget best against the stored label.
  - **Beside:**
    - Each ablation against the best.
    - Each pedal's state changed from the label's, counted, and, for each pedal on in the best, its knobs moved from the label's.
    - The amp EQ moved from S's curve, counted.
    - The gate's state changed from the start's, counted, and the threshold moves with the gate on (the threshold moved from the start's, −80 in C1a, with the gate on in the best), counted, over the main records with real_out beside.
    - The start against the label, on the held half, at zero renders: the start's first trial against the stored label.
    - The label against S, for scale.
    - The subset's checkpoint curves, from the stored checkpoint judges: on the search half (which sets C2's budget) and on the held half beside it, with the median gain at each checkpoint on both halves beside the median ratio, so records that lose are not hidden.
    - The subset's held-half rows per set: ln(fresh 300 best / fresh 100 best) and ln(fresh 300 best / label).
    - BKS's amp choice, chosen on the search half and read on the held half: the chosen amp's log held judge less the mean over the three amps, as stage 0b read it.
    - real_out apart.
- **What it leads to:** the labels and the budget for C2, and the size that orders C1b and C2. There is no bar.
- **Cost, an upper bound:** 71 records × (1 priming + 100 + 5 fresh renders × 2) ≈ 7,900 renders. The subset adds 12 × (200 + 2) ≈ 2,400. That is about 10,300 in all, about 2.5 h at H4a's measured rate. The reuse above can only lower it. No training.

### C1a, Amendment 1 (2026-11-09): a start miss is tried with the gate as in the label, else refused

- **When it was declared.** After shard 2 stopped on one record's start check, and before any C1a result is read.
  - The record: `cap/1xiluf3lhnm#ac20`. The gate-on start scored 2.9622 against the stored label's 2.9774, an ln gap of 0.0051.
  - So the gate at −80 dB may act there: the gate-on start scored about 0.5% better.
  - Shards 0 and 1 kept running, and their records are kept as written.
- **The rule, on a start miss:**
  1. One more start is rendered, in its own process with one priming render, as the start is: the same start with the gate as in the label (off, its threshold canonical at −80).
  2. **If it matches the stored label within 0.005,** the gate alone caused the miss. The record runs from this gate-off start, flagged `start_gate: "off_after_miss"`.
     - Both start values go in `first_start_miss`, with the gate-off render's sha and whether it is bit-identical to the label's.
     - The gate stays searchable: its flip tries the gate on at −80, which may act there. Step 2's search tests it, and the threshold moves if that helps.
     - If that run's own first evaluation then misses, the record is refused, with that value as well.
  3. **Otherwise** the record is written refused (`start_gate: "refused"`), with both values, and the shard continues. A shard never stops on a start miss.
- **The gate rows have two meanings, stated before any read.**
  - On a gate-on start, the gate ablation resets to the gate on at −80, and a flip means turning it off.
  - On a gate-off start, it resets to the gate off, and a flip means turning it on.
  - So `c1a-report` gives the rows over gate-on starts beside the pooled rows, and lists each gate-off start apart: its unit, primary, gate ablation, and what the best did with the gate.
- **C2 inherits this rule** for every record it searches.
- **Resume.** Records already written, refused ones included, are skipped.
- **Counts.** The shard's last line and the report count each kind: on, off after a miss, refused. Records written before the amendment carry no flag and count as on.
- **Cost.** A gate-only miss adds 4 renders (the missed start's process and the second start). A refused record costs 4 renders, or 6 when the gate-off run itself misses.

### C1a by ear (declared 2026-11-09, after C1a's score read and before any render for it; ledger `phase_c1a_ear`)

- **Why.** C1a's result is J0's alone (F69). No real-song verdict stands on the score alone, so this page reads it by ear.
- **The user's yes (2026-11-09).** "Yes" to "a short blind A/B page, about 14 items, comparing the current label with the C1a preset … costs about 30 renders. Ties are allowed."
  - The count was wrong: every item needs two fresh renders, each with its priming render. The page costs **56 renders** (14 items × 2 candidates × 2); the user was told the corrected count (2026-11-09) before any render. The repeats reuse their clips.
- **Items, 14 first hearings and 2 repeats.**
  - **N12's 7 never-heard units, all of them.** Each is outside N12's cards and spares, and was never played on a preset page (N12's or H4b's; the record-only capture-ear-2 page aside).
    - `cap/1w1lkv30jfn#ac20` and `cap/a9j26sllzrq_a2#ac20` (Storm Of Particles).
    - `cap/9nbhb9zvawu#ac20` and `cap/piou1nfi5cm_a2#ac20` (Ale Lak).
    - `cap/3iqknlf6u0x_a2#sw50r` (The Travelling Band) and `cap/rtxifphieu#sw50r` (Dark Ride).
    - `cap/wji8wcrx9yf#sw50r` (Rebuild The Evil, crunch).
    - The other six are clean. The unplayed spares are none: N12 played both of its spares.
  - **7 of BKS's searched records outside real_out, at most one a DI.** Seed 20261125: 7 of the 8 DIs, then one record each. That gives 4 crunch and 3 clean.
  - **2 repeats of the decision pair,** one from each set, seeded (20261126). Each sits at least 4 items after its first hearing, with the letters swapped.
- **Each item.**
  - The record's held half is the reference.
  - Two candidates, the letters shuffled per item, with the label on A for half the first hearings:
    - the stored label (`best.settings` of the source record);
    - C1a's best (its 100-evaluation `label`).
  - **Rendering.** Both are rendered fresh through the record's DI, in their own process with one priming render, on `full_controls`' `fresh()` path: `AM.fresh_render`, the 0.25 s trim, isolate=True, at most 3 render processes.
  - **Check.** Each render's held-half judge must match the stored one within 0.005 (ln): the source's `best.judge[held]` for the label, and C1a's `fresh.best.judge[held]` for C1a. A miss stops the shard and goes to the user; no partial page is built.
  - **The clips** are the held half's judge window at the record's lag (`score_ear.h4_window`). They are levelled as a group, as earlier pages are.
- **Answers.**
  - Per item, A and B each get a rank: 1 is closer, 2 is further. Both may hold the same rank, which is a tie; that is the user's rule, with no "can't tell" button.
  - Closeness ratings and confidence are optional.
  - Stored in the artifact's `answers/<build>` document.
- **The read, declared.**
  - **The primary:** the share of first hearings where C1a is ranked above the label, a tie counted as a half. It uses a jackknife t clustered by N12's band and BKS's DI, one-sided against one half (`score_ear.jackknife_t`). No bar: the share and its interval are the result.
  - **Beside:**
    - the same by set and by class, and BKS's row again clustered by song: its 7 DIs come from 2 songs (5 Bulldozer, 2 TooMuch);
    - the repeats' agreement (the same preference on both hearings);
    - J0 against the ear: on the items not tied by ear, how often J0's held-half sign, ln(d_C1a / d_label) from these renders, agrees;
    - the mean closeness gap where both were rated.
  - Each row also carries the share's 90% jackknife interval (`score_ear.interval`).
  - **The page is read** if at least 10 of the 14 first hearings are answered.
- **The decision rule, declared before any render.** It reads the primary row:
  - **C1a heard below the label:** a share under 0.5 with the mirrored one-sided p (1 − p) below 0.05. C2's targets then go to the user before C2.
  - **C1a heard above the label:** a one-sided p below 0.05. This supports C2 on C1a's recipe.
  - **Otherwise undecided:** C2 goes ahead on F69, by the score, and the ear read is recorded as underpowered, not failed.
- **Power.** With 14 cards in these clusters, the chance of an "above" read:

  | True share | Power |
  |---|---|
  | 0.6, no ties | about 15% |
  | 0.7, no ties | about 39% |
  | 0.8, no ties | about 72% |
  | 0.9, no ties | about 96% |
  | 0.75, with ties | about 79% |
  | N12 at 80–90% for C1a, BKS near ties or a coin flip | 37–48% |

  F69's BKS gain is small, and near-ties are likely there. **An undecided read is the likeliest outcome**, and it says nothing against C1a.
- **What it leads to.** It is a description; nothing is adopted from it alone beyond the rule above.
- **Code:** `learn/c1a_ear.py` (`c1a-ear-draw`, `c1a-ear-render`, `c1a-ear-page`, `c1a-ear-read`). Tests: `tests/test_c1a_ear.py`.

## C1b in detail (declared 2026-11-09, before any C1b render)

- **Status.** Declared on the user's "Yes" to C1b at about 8,500 renders.
  - It comes after C1a's results were read: by C1a's report, C1a's best against the stored label on the held half was −0.205 [−0.319, −0.091] on N12 and −0.030 [−0.073, +0.014] on BKS, and C2's budget was set at 200.
  - Nothing of C1b has been rendered.
  - Ledger `pipeline-fix` `phase_c1b`. Code: `learn/full_controls_c1b.py` (`c1b-draw`, `c1b-search`, `c1b-report`), tests `tests/test_full_controls_c1b.py`.
- **Records.** C1a's 71 records, read from `c1a/records.json` and C1a's outputs. The sets, clusters and real_out apart are as in C1a, and N12's records stay measurement only. A C1a record that was refused or fell back is left out and named; C1a had none.
- **Start.** Each record's C1a `label`; `label_300` is not used. It must be dry: a start with a time effect, the spring or the doubler on stops the shard. C1a's labels are dry, since every S is.
  - C1b's canonical form changes only inert keys, checked at zero renders on all 71: a room's level goes to neutral while the room is off; an off effect's knobs go to its declared on values, with the sync free; the spring's pseudo-switch is set from its level.
  - **The start check:** the first evaluation must be within 0.005 of C1a's stored best (`best.judge[search]`).
  - **On a miss,** in Amendment 1's manner:
    - A second start, the C1a label as stored with no canonical form, runs in its own process with priming.
    - If it matches, the record runs from it with no canonical form anywhere, flagged `start_kind: "raw_after_miss"`.
    - Otherwise the record is written refused, with both values, and the shard continues.
- **Order: A, then B, then the effects last.** The request listed the effects first. They go last for three reasons:
  - **Carry-over.** Morgan's time effects run on across renders in one process. So the dry stages share one process, as C1a did, and only the effect stage needs a process per effect.
  - **Precedent.** Knob ceiling 2 searched the tone first and the effects on top.
  - **A kept effect would otherwise sit under every later evaluation.**
- **Stage A, the rest of the cab.**
  - **With both cabs on:** the left cab's switch and level (−40 to +6 dB); each room mic's switch and level (−40 to +6 dB); and the right cab's phase switch. One phase switch carries the relative phase that a mono judge hears; J0 hears it up to 0.296 (stage 0c). The left switch stays as stored.
  - **With the right cab off:** the left room's switch and level alone. The left cab must stay on, and its level is then only the output level.
  - The room mic types stay as stored: they have no UI control.
  - A room switched on starts at the table's neutral −6 dB, an acting level.
  - `knob_ceiling.coord_search`, budget 16, seed 20261125, in the dry process, primed with the start.
- **Stage B, the mic re-check jointly with the EQ.** The mic type of each cab that is on, and the amp EQ (9 bands, both filters), searched together by `knob_ceiling.knob_search`. Budget 48, seed 20261126, in the same dry process.
  - **The mic alternatives are GOAT's label-derived short lists** (`night2.mic_lists`, 3 to 4 a side, with the current mic). These are the same lists N12's v2 labels came from, so stage B re-tests them, now with an EQ re-tune. Each record stores the lists it used.
  - **The budget's shares are 25%, 50% and 15%:**
    - **Main stage, 12 evaluations,** over the EQ. They never try a mic, because the first sweep over the 11 EQ dims doesn't finish.
    - **Alternatives, 24 evaluations.** Each short-list mic is set on the incumbent and followed by a quick re-tune of the EQ's 3 key dims (steps 0.25 and 0.125). With both cabs on, that is 5 to 8 alternatives at 3 or 4 evaluations each. With one cab, it is 3 or 4 alternatives at 6 to 8 each.
    - **Restarts, 6 evaluations:** two of 3 each, from the best alternatives. The rest goes to a final pass.
- **Stage C, each time effect on its own,** on top of B's best, as knob ceiling 2's stage 2: reverb, delay, tremolo, and the amp's spring (pr12: level and dwell; sw50r: level).
  - **Its knobs:** knob ceiling 2's, plus the two it left out. Those are tremolo level and delay tape drive, each continuous 0 to 1 as `every_control._dim` defines them, with declared on values for an off effect of 0.5 and 0.
  - **The search:** each effect is switched on at its declared on values, and its knobs are searched by plain `knob_ceiling.coord_search`, so ±0.25 is tried on every knob first, and delay time and tremolo rate reach their range. At 3.5 evaluations a knob: reverb 18, delay 21, tremolo 10, and the spring 7 or 4. Seed 20261127 on.
  - **Each effect runs in its own renderer process,** primed with its own start, so no other effect's tail carries in.
  - **The keep decision is on fresh renders.** Within an effect's process its own tail carries over between candidates. So an effect whose in-process best beats B's in-process best by the margin is rendered fresh, in its own process with priming, and compared with B's best rendered fresh. It is kept if ln(wet / dry) ≤ −0.02 on the search half.
  - **At most one effect a record:** the best of those kept. Combinations stay open in C0.
  - **The sync is written free** (`knob_ceiling2.FREE_SYNC`). Tempo-locked delay stays open in C0.
- **The keep margin, 0.02 search-half log, declared before use.**
  - Knob ceiling 2 declared that a margin above its 0.005 must be set before the next use. There, two near-ties passed 0.005 by a hair while the listener split, and the 3 clear-gain trials the listener confirmed were far past 0.02.
  - Four effects compete on the search half, so the best of four noisy candidates is biased low.
  - 0.02 is four times the start tolerance, about 2% in distance.
- **Budgets,** grounded in C1a's calibration and knob ceiling 2.
  - On C1a's 37 to 42 dims, 100 evaluations (about 2.5 a dim) reached a median 70% of the 300-evaluation gain, and 150 (about 3.7 a dim) reached 84%.
  - C1b gives about 2.3 a dim to stage A on two cabs (8 on one), 3.7 to stage B (whose EQ C1a already searched), and 3.5 a knob to each effect. Knob ceiling 2 gave 24 an effect, about 4.8 a knob for reverb.
  - So C1b's labels, like C1a's, are a lower bound.
- **Fresh renders and ablations,** each in its own process with one priming render:
  - B's best: the dry baseline, and the effects-reset ablation.
  - Each effect that passes in process.
  - The final with stage A's controls (the left cab, the room mics and the phase) reset to the C1a label's. Resetting the phase with them costs no extra render.
  - The final with the mics and amp EQ reset to the C1a label's.
  - An ablation equal to the final or to B's best reuses its render.
- **Recorded:**
  - the trace; each stage's in-process best;
  - each effect's in-process best, renders, settings and fresh render; the effect kept;
  - stage A's and stage B's settings; mic changes; the start kind;
  - the searched keys for C3's masks: `searched_keys` is the union of C1a's and C1b's, and `c1b_searched_keys` holds C1b's alone;
  - `label`, the plugin settings of the final, with `fallback_reason` applied.
- **Rows.** Held half, ln ratio, per set, all and by class. Record-weighted jackknife t intervals, with the band-weighted reading (`pipeline_fix.clustered`) and its per-cluster breakdown beside.
  - **The primary:** C1b's final, rendered fresh, against C1a's fresh best.
  - **Per stage:** each ablation against the final.
  - **Counts:** the wet effects kept, per effect; mic changes; and what stage A changed: the left cab turned off, rooms turned on, the phase flipped.
  - **C1a's flags, carried:** output-level drift (the final's peak more than 10 dB below the start's), counted; non-finite ablations, named, not dropped.
  - **Records left out of the primary,** named with why: a fallback label, or a non-finite final or C1a best. The fallbacks are listed by unit.
  - real_out apart.
- **Still open in C0 after C1b,** with their blockers: the stereo controls (J0 is mono), the left cab's own phase (stereo), tempo sync (no beat tracker), combinations of effects (budget and multiple comparisons), the custom IR paths (the user's decision), and Tone King (a searchable renderer).
- **Cost.**
  - **Per record:** the dry process takes at most 65 renders. The effects take Σ(1 + budget): pr12 60, sw50r 57, ac20 52. Then B's best fresh 2, two ablations 2 each, and 2 for each effect that passes.
  - **In all: 9,070 renders if no effect passes, at most 9,608 if every one did.** That is 7% to 13% above the about 8,500 the user approved, after the review added tremolo level and tape drive (+426). No training.
  - **The miss path adds renders:**
    - A canonical miss costs its process's priming and first evaluation (2), and the raw start then reruns the dry process (up to 65).
    - A refused record costs 4 in all.
- **What it leads to.** C1a and C1b's recipe for C2, and the order of C1b's groups. There is no bar.

## C2 in detail (declared 2026-11-10, after C1b's report and before any C2 render; ledger `phase_c2`)

- **Status.** Declared after C1b ran (8,391 renders, no start misses, nothing refused), and amended after its independent review and C1b's audit (F70, PR #430). Under the user's rule of 2026-11-10 it launches once its review passes, and the user is told. C1a's blind page is out with the user. If that page reads C1a *below* the label (its declared rule), C2 stops at the next record and goes to the user.
- **What C2 is.** Labels, not a measurement: every searched control for every FT2 real training row, so C3 can train each head on a searched value or mask it.
- **Records, 520,** each a stored label with its DI, target, select, halves and lag as stored:
  - **GOAT, 214:** `goat_labels()`, one forced amp a unit, as stored. The 19 stored records without a label stay out, named: 16 refused by the one-window lag rule, 2 with no lag, 1 fallback (silent).
  - **BKS stage 1, 80, and stage 2, 186:** `real_labels(2)` (306 rows: all three forced amps of every unit, the lag rule applied) less C1a's 40. Three stage-2 units are not FT2 rows and stay out, named, 9 records: TooMuch `16_ElecGtr1aDI@205`, and Bulldozer `36_ElecGtr7aDI@200` and `@205` (`lag_refused`).
  - **C1a's 40 BKS records, last, continued to 200:** their stored evaluations are replayed at zero renders, each call's setting checked against the stored one. `coord_search`'s budget only truncates its sequence, so the continuation is the 200-evaluation run; the replay was checked exact on all 40 at the draw. After one start-check render, the evaluations past 100 are rendered; the 6 that ran to 300 already hold their 200 incumbent. Then stages A and B and the fresh final, as for every record. A record of this block that is refused (an inexact replay, or a start non-finite on either half) keeps its C1b record as C3's input.
  - real_out units are flagged as in C1a (17 GOAT, 4 BKS stage 1, 2 of C1a's). N12 stays out: it is measurement only. Each record's cluster is its DI: GOAT's item, BKS's DI.
- **The recipe, per record, in order:**
  1. **C1a's search,** as declared and amended (Amendment 1's start-miss path included): the start from the stored label with the gate on at −80 dB, the start check within 0.005, `c1a_space`, seed 20261123, at **budget 200.** That is the budget C1a's calibration set: the first checkpoint whose median reached 90% of the 300 gain. No ablations. **Step 1's result is saved before step 2,** so a stop loses at most step 2's 65 renders.
  2. **C1b's stages A and B,** as declared: the rest of the cab, then the mic types with the amp EQ (GOAT's short lists; C2 does not widen them), budgets 16 and 48, seeds 20261125 and 20261126. Their start check is against step 1's in-process best; on a miss the raw label, as C1b; if that misses too, step 1's best stands with step 1's mask. No ablations.
  3. **No effect stage.** The three time-effect switches, the spring's switch (`pr12Amp/springOn`, `sw50rAmp/springOn`, FT2's head names) and `doublerActive` are recorded **off by source** in `known_keys`. That is a fact about the sources, not a learned label. The effect knobs stay masked.
     - **The sources are dry.** GOAT's targets are capture renders, which carry no time effect, and every source is mono, so no doubler. BKS's being dry is **assumed** from its being real reamps; C1b's keeping no effect on BKS's 40 does not show it, since the keep rule is untested.
     - **On a dry source the search only adds false keeps.** On N12, also captures, C1b kept 3 effects on 31 records, where the truth is off: 2 of them scored worse on the held half (+0.076, +0.043) and one better (−0.028). The pooled effects-reset row is −0.003, undecided (F70).
     - **C3 must declare before it trains** either (a) the effect switches masked on real rows, learned from W's plugin rows only, or (b) unmasked, with a read on audio that has effects. The C0 rows say what is still open.
- **The near-silent guard (F70, PR #430).** In C1b, a BKS pr12 label at −59.6 dBFS (pr12 Volume 0, inherited from the stored label) left a −59.9 dBFS final that J0 refused on the held half. 5 of the 6 near-silent labels C1b's audit found share pr12 Volume 0.
  - **The start** is unusable only if its first evaluation is non-finite on either half. There is no peak margin for the start. Such a record is refused and the shard continues. At zero renders, none of the 520 stored starts is non-finite, so no refusal is expected.
  - **A later stage's best** (a replayed one included) is unusable if it is non-finite on either half, or if it peaks below min(−57 dBFS, the start's peak), less 0.05 dB. The 0.05 dB is a tolerance: fresh and in-process peaks of one setting differ by up to 0.0038 dB in C1a. −57 is 3 dB above J0's silence floor (−60 dBFS, `arm_a_mega53.SILENT_DBFS`). So a search may not go quieter than −57 dBFS, or than its start when the start is already quieter. C1b's failed record (start −59.6, final −59.9) falls back under this.
  - **Amendment (2026-11-10, after the code review): a constrained best.** Each stage's best is the best among its evaluations whose peak passes the bound, not the overall best, which would then be rejected. This applies to step 1 and to step 2's stages A and B; every non-replayed evaluation has its peak. For C1a's block, a replayed best passes on its halves alone. If it fails the peak check at step 2's first evaluation, step 1's best becomes the best passing evaluation among those with a known peak (101 to 200), else the start, and step 2 runs from it. Why: both of C1a's near-silent bests went quieter than their start, and an N12 search drove pr12 Volume to 0 within 100 evaluations, so under the overall best those records would spend their renders and end with no label.
  - **An unusable final (its fresh render) falls back to the previous stage's best,** with `fallback_reason`. The final is read on its fresh render, and step 1's best on step 2's first evaluation, which renders it in a fresh process. A replayed best, whose peak was not stored, is read on its halves at step 1 and on its peak at step 2's first evaluation and the final's fresh render, against the same bound.
  - **If step 1's best is unusable,** the label is `None`, step 2 is skipped, and C3 falls back to the source label.
  - **The 12 near-silent labels are searched.** 12 of the 520 stored labels peak below −57 dBFS, all pr12 with Volume 0. Their bound is their own start's peak.
  - **Labels between −57 and −49 dBFS stand:** J0 removes level, so they score normally. Below −50 dBFS a label is flagged `quiet` and counted, nothing more. 14 stored labels peak between −57 and −50.
  - The read names every record whose final has no finite score.
- **A systematic-miss guard.** A shard stops when 5 of its first 10 records are refused at the start. It reads the written records, so after a restart it does not fire again on records it has already passed.
- **Fresh renders:** each record's final once, in its own process with priming.
- **Recorded,** as C1a and C1b record: the trace, each step's best, the start kind, the continuation's replay, what changed, the peaks (the start's, step 1's best, its fresh render, the final's fresh render), `searched_keys` (C1a's space plus stages A and B only, not C1b's `searched_union`, which adds every effect knob: F55 again), `known_keys` (the spring under FT2's head name, `full_space.spring_dim`: `pr12Amp/springOn`, `sw50rAmp/springOn`, recorded for C3, which masks it and holds it at S), each stage's constrained and unconstrained best, `c1b_record` for C1a's block (C3's input on a fallback there), and `label` (the final's settings, with the guard's fallback applied).
- **The read (zero renders past the fresh final).** Held half, ln(the label's fresh render / the start's first evaluation), per block and class. Beside it: against the stored label, against S, and step 1's in-process held gain at the 100 and 200 checkpoints. Record-weighted jackknife intervals, with the band-weighted reading beside, clustered by DI (GOAT by item). Counts, over every record, label `None` included: start kinds, refusals, replay mismatches, continuation start-check misses (left out of the 200-checkpoint row), constrained bests, peak failures at step 2, fallbacks, quiet, drift, mic changes, left cab off, rooms on, pedals on, gate threshold moved; real_out apart. There is no bar: C2's output is C3's input.
- **Order.** GOAT first, then BKS stage 1, then BKS stage 2, then C1a's 40. Within a block, records go by key, round robin over 3 shards. A shard skips records already written, and resumes a saved step 1 at step 2.
- **Cost.** At most 268 renders a record (step 1 201, steps A and B 65, the fresh final 2): about 129k for the 480, GOAT about 57k. C1a's 40 add about 6.1k (34 × 169 + 6 × 67). In all at most about 135k. At C1a's and C1b's measured 5,400 to 6,300 renders an hour on 3 processes, GOAT takes 9 to 11 h and the whole 21 to 25 h. No training.
- **C2b, the follow-up for amp choice on GOAT,** is declared in detail below. GOAT has one forced amp a unit, so its rows get no amp-choice label from C2.
- **What it leads to.** C3, declared before it trains.

## C3 in detail (declared 2026-11-10, while C2 runs and before any C3 training; ledger `phase_c3`)

- **Status.** Declared while C2 renders, and amended after its independent review: the seven changes it required and four of its optional ones are folded in below. It trains when C2's last record is written, since C2's labels are its input. Under the user's rule of 2026-11-10 it then launches without a wait once its code review has passed, and the user is told.
- **Built** (2026-11-10, before any training): `learn/full_controls_c3.py` (`c3-check`, `c3-gate`, `c3-recheck`, `c3-n12`, `c3-amp`, `c3-adopt`), `pipeline_fix train-ft --c3`, the per-control hold as `hold_outside_space`'s `hold` argument, and C3's tags in `real-predict`, `goat-predict`, the reports and N12's `score_ear h4-*`. Launchers `logs/launch-c3-train.zsh` (it waits for C2's end, its last line "done" or all 520 outputs and its report, so a resumed C2 needs `c2-report` by hand; it writes the gate spread and the check, then trains) and `logs/launch-c3-read.zsh` (it waits for the training). Each rotates its own old log on a relaunch, so the read never acts on a stale FAILED line. The adoption record also carries C3 − FTm, C3 − S and C3 core − FTm pooled, and whether C3 core is shown worse than FTm, which calls for the isolation run. Tests `tests/test_full_controls_c3.py`.
  - **Zero-render checks on what exists** (C2 at 15 of 520): the training refuses ("C2 is not complete"). On 98 stored FTm answers, C3 core's hold equals `hold_outside_space`, and no tag leaves an untrained key off S. The masks hold 40 to 50 keys a record (K.space 12 to 17 plus C2's), and C2's union is 46 to 51 keys an amp: EQ 11, pedals 14, gate 2 and cab rest 7, plus `K.space`.
  - **The gate's labels so far** (`c3-gate`): the search turns the gate off often, so its switch label is no finding. C1a's BKS labels have it on in 27 of 40, with the threshold moved from −80 dB on 24 of the 27, spread from −96 to −32 dB (median −56). On N12 it is on in 17 of 31, moved on 11. On C2's first 15 GOAT labels it is on in 4. The launcher writes the full spread before training.
- **Its own runs.** Every C3 run has its own base name (`C3-…`), never FTm's, since `cmd_train_ft` skips a name that exists. Each run records the sha256 of C2's records and outputs, and refuses until all 520 are written.
- **What C3 is.** FTm's recipe, retrained on C2's full labels with per-record masks, then read by the score as H4a read FTm. One tag per family, with that family at S, lets each family be adopted on its own.
- **Rows.** FTm's own rows: GOAT's 214 (`goat_labels`) and BKS's 306 (`real_labels(2)`).
  - **Each takes C2's `label`.**
  - **A record with no C2 label** (C2 fell back or refused it) takes its source:
    - the stored label for GOAT and BKS;
    - C1b's record for C1a's block, masked by C1a's space ∪ C1b's stage A and B keys, never by C1b's `searched_keys`: those list every effect knob (F70).
    - C1b's failed record (`22_ElecGtr2aDI@290 #24`, F70) takes its stored label.
  - **Nothing else changes:** no new rows, no N12 rows, and real_out as in FTm (every row; C5 holds the exclusions).
- **Masks, per record.**
  - **A record on a C2 label:** `K.space`'s keys ∪ C2's `searched_keys`.
    - Every C2 start is a label whose search covered `K.space`, so `K.space` is labelled on every record. That includes the mics: held at the source's searched value, or moved in C2's stage B.
    - This also covers C2's fallback records, whose `searched_keys` hold no mic types.
  - **A record on its stored source label:** `K.space` only, as in FTm.
  - **Masked everywhere:** `EQActive` (forced on), and `encode`'s sounding mask on top: EQ bands with the EQ off, pedal knobs with the pedal off, and room level with the room off.
  - **The amp head** stays at −100 on real rows, as in FTm.
- **The time effects, the spring and the doubler are masked on real rows and held at S in every C3 answer.**
  - **The binding blocker is the reader, not the rows.** W trained on exact plugin labels for every effect, and still reads new songs at about the marginal: its switches score 0.612 against 0.617 on NS. F48 to F52 found no reader that hears effects through a backing.
  - So adding plugin rows to FT would not help. Real wet rows would pay only once a reader passes on rows whose truth is known.
  - Training these heads on dry real rows would teach "off", S's value. Masked, they keep W's weights, which would switch an effect on about half the time if read. So they are held at S.
  - No read set has an effect on, so no read could show a gain either way.
  - **This family stays open in C0, with its order.** First, at zero renders, each effect switch's loss on NS against its marginal. Then a reader that passes on rows whose truth is known. Only then real wet rows: Morgan's effects, amp and cab sections off, rendered onto dry real targets, after checking the chain order.
- **The gate.** Every C2 start turns the gate on at −80 dB, and the switch is inert there (F69), so its label is the start's convention, not a finding.
  - The switch is masked on real rows and held on in the answer.
  - The threshold is trained wherever the gate is on.
  - Before training, the threshold labels' spread is reported at zero renders. C1a moved the threshold on 22 of 38 BKS records with no held-half gain.
- **The recipe is FTm's, unchanged** except in three places: the label source, the masks and the answer's hold.
  - **W:** P2b-wide24's NS-best state per seed.
  - **Training:** `train-ft --masked --ft-cap 300`, with FTm's 8 inner fold-and-seed runs, 8 FT_k fold runs and the all-labels pair. Seeds 20261042 and 20261043. As in FTm, each FT_k takes its own (fold, seed) inner run's E, and only the all-labels pair takes the median of the eight.
  - **Per-head held losses** are logged every epoch (`head_losses`, at zero cost). C3's objective differs from FTm's: the knob NLL averages over about 2.5× more dims, the mixture is shaped mostly by the EQ's 11 dims, and the switch loss is pooled wider.
  - **The answer's hold works per control, not per family.** `answer_settings` writes every head that can sound on the amp, and `at_S` resets whole `FAMILIES`. But three families hold heads that are masked on every real row: the left cab's phase, both pans and both stereo switches in "cab rest"; the doubler in "gate and doubler"; and `EQActive` in "EQ". Read through FT's moved trunk, those W heads would write untrained values.
    - **So C3's answer writes from the heads only `K.space` ∪ the union of C2's `searched_keys` for that amp.** It holds `EQActive` on and the gate on, and everything else at S. Each tag then sets a subset of the trained keys to S.
    - **At the six call sites,** `hold_outside_space` takes this hold as an argument. The default stays `K.space`, so every stored read reproduces.
    - **Tests:** the all-new-at-S tag must equal `hold_outside_space`'s output, and no untrained key may differ from S.
- **The read: by the score, as H4a.** BKS (40 units × 3 amps, by DI fold), GOAT (its units on their own amp, by item fold) and N12 (pooled; measurement only). Each answer comes from the search half and is judged on the held half. Its tags:
  - **C3:** every trained key as answered.
  - **C3 core:** every trained key outside `K.space` at S. This is a product comparison against FTm, not an isolation. It mixes three things: C2's shift in the core labels, core knobs tuned for partners the tag sets to S, and the changed objective. FTm's mask on C2's labels, the true isolation, is trained only if C3 core reads worse than FTm.
  - **One tag per family at S,** over the trained keys: the amp EQ, the pedals, the gate's threshold, and cab rest (the left cab, the rooms and the right cab's phase). That is 4 tags.
  - **The adopted configuration,** as its own tag when it is none of the six (at most about 1,400 renders more).
  - **FTm:** H4a's stored scores as the comparator. A few FTm answers on BKS and GOAT are re-rendered as hash checks, as H4a did on N12; FTm is re-rendered in full only if they don't match.
  - **Cost:** 6 tags × about 1,400 renders ≈ 8,400 renders, about 2 h on 3 processes at H4a's measured rate.
- **Rows read, per set and pooled.**
  - C3 − FTm, and C3 − S.
  - C3 core − FTm.
  - N12 against its C1b labels, at zero renders.
  - For each family: C3 − (C3 with that family at S).
  - Intervals: band-weighted means and record-weighted jackknife intervals, as in H4a.
- **Adoption, per family: kept unless shown worse,** as the user's rule asks. A small gain sets priority, never inclusion.
  - **Shown worse** means: C3 − (C3 with that family at S) has its 90% interval wholly above 0 on BKS, on GOAT, or pooled.
  - **Pooled** means the two sets weighted equally: the mean of the two set means, with its interval from the two sets' jackknife variances. GOAT has 126 items and BKS 8 DIs, and F55's mask split the two (GOAT −0.023, BKS +0.039), so each set is also reported apart.
  - An undecided family is kept. The families expected to be inert, the gate and the rooms, will probably read undecided.
  - C4's ear page can reverse it, through PR #422's conflict rule.
  - A family not adopted is written at S in the product, and stays open in C0 with its next route and blocker.
  - **The rooms stay open in C0 whatever "cab rest" reads.** Their labels were barely searched (F70), so they learn S's "off".
- **When C3 replaces FTm.** The adopted configuration replaces FTm unless it is shown worse than FTm, by the same test as a family. C4 can reverse that, through PR #422's conflict rule. C5 runs only if it replaces FTm.
  - **No bar on size:** an adopted family's effect size is reported. A small gain sets its priority for the next labels, never whether it is learned.
- **Amp choice** is not trained in C3: GOAT has no amp label until C2b runs.
  - On BKS, C3's per-amp renders give a zero-render read of the amp pick against a blind choice. This is W's amp head on C3's body, since `loss_fn`'s `keep` masks the head on real rows, and it is labelled that way.
  - Training the amp head on real rows comes after C2b, as C3b, at about the same training cost.
- **Stop rule.** C3 is one retrain and one read, with no tuning loop on the read sets: they choose adoption only. After it, every C0 row is adopted, written at S with its blocker, or open with its next route. Then C4 hears the adopted families.
- **Cost.** Training is about 1.2 to 2.3 h of MPS: H4's real-only arm ran this recipe in 73.5 min, and FTm measured 135.7 min, unless E grows. The read is about 8,400 renders, plus up to 1,400 for the adopted tag. No new data.
## C3i in detail: the isolation of C3's core (declared 2026-11-11, after C3's read and before any C3i training; ledger `phase_c3i`)

- **Why.** C3's own declaration calls for it: "FTm's mask on C2's labels, the true isolation, is trained only if C3 core reads worse than FTm." C3 core reads +0.034 [+0.021, +0.046] worse than FTm on GOAT and +0.016 [+0.000, +0.032] pooled (F72), so it is due.
- **The question.** Why does C3's core lose to FTm's on GOAT, when the EQ gains −0.039 there?
  - **(a) The labels.** C2 searched the core jointly with the EQ and the pedals, so its core values may fit only alongside them.
  - **(b) The objective.** C3's loss spans about 2.5× more dims, and the EQ's 11 dims shape its mixture, so the core heads may learn less well.
- **What C3i is.** FTm's recipe exactly: `train-ft --masked --ft-cap 300`, W, 8 inner runs, 8 FT_k and the all-labels pair, seeds 20261042 and 20261043. Only the labels change, to C3's: every C2 label, with C3's source rule for a record without one (none in C2). The mask is FTm's: `K.space` only. Everything else is as FTm's, under its own names (`C3i-ftm-…`).
  - It records C2's sha256 and refuses on another C2 state, as C3 does.
  - Its answer holds as FTm's does: `K.space` from the heads, everything else at S. So it writes the same keys as C3 core, and like C3 core it is a core-only model.
- **The read, as H4a:** one tag, `C3i`, on BKS, GOAT and N12 (measurement only), about 1,400 renders (each answer primed and kept).
  - **The rows:** C3i − FTm, C3 core − C3i and C3i − S on BKS, GOAT and pooled, with C3's intervals and pooling. N12 reads C3i − FTm and C3i − S.
  - **Beside, at zero renders:** C3i's and C3's per-head held losses on the `K.space` keys, epoch by epoch. That is a direct look at cause (b), reported and not deciding.
- **What each outcome means, declared before the training.**
  - **The test is C3's.** A row is *worse* when its 90% interval is wholly above 0 on BKS, on GOAT or pooled, and *better* when wholly below 0 on one of them. Otherwise it is undecided. A row worse on one set and better on another is *split*.
  - The two deciding rows sum exactly to C3 core − FTm (+0.034 on GOAT), so mixed outcomes are expected:

    | C3i − FTm | C3 core − C3i | Reading | Next |
    |---|---|---|---|
    | worse | undecided | (a) the labels: C2's core values are worse alone | the adopted C3 stands; nothing in the objective to fix |
    | worse | better | (a), and the wider objective helps the core | the adopted C3 stands |
    | worse | worse | both | sizes reported; the (b) follow-up as below |
    | undecided | worse | (b) the objective | the (b) follow-up |
    | better | worse | (b), and C2's core labels are better alone | the (b) follow-up |
    | undecided or better | undecided or better | neither shown | the adopted C3 stands |
    | split, on either row | | per set, as that set reads | no follow-up on a split |

  - **The (b) follow-up is one variant,** declared separately before it trains: C3's recipe with the core heads' share of the loss restored to FTm's. Its aim is C3i's core with the EQ's gain on top. No second variant follows from this read.
  - Either way C3i is a diagnostic, not a product candidate. It replaces nothing.
- **Stop rule.** One training and one read, with no tuning on the read sets.
- **Cost.** Training about 71 minutes of wall clock on MPS (124 run-minutes), as C3 measured. The read is about 1,400 renders.
- **When.** It trains as soon as its code is reviewed, on the otherwise idle MPS, while C2b or C2r render on 3 CPU processes. It launches with `setopt no_bg_nice`, and no other MPS job starts while it runs.
  - **The stop.** The measure is the 3 render shards' summed renders per minute. The window is the 60 minutes before the training against its first 20 minutes. If the rate drops by more than 20%, the executor stops the training by its recorded PIDs, and it reruns after C3r's training. Otherwise it runs to the end.
  - **The read** waits for a free render slot: after C2r, before C3r's read.

## R1 in detail: the real-song test by ear (declared 2026-11-13, on the user's "Yes for all" and their seven songs; before any arm's preset or render; ledger `phase_r1`)

- **Why.** Everything since F80 was read by the score, on synthetic or known-truth units. The product's question is whether the model path makes a better preset than generate's research on real songs, with no DI and no ground truth. Only an ear can read that. A2s (F90) confirmed the amp pick on the product's input by the score; D1 (F89) gave the delay reader an operating point on synthetic songs. R1 is both their out-of-sample check.
- **Songs** (the user's, 2026-11-13; on disk, none in any training or read set):
  - Hotel California (the 4:20–5:00 excerpt on disk, the solo);
  - Still Got The Blues;
  - Cut It Out (the highest gain, "not metal", the user);
  - Autumn Leaves (Clapton);
  - How Long;
  - Long Road Out of Eden;
  - Frail Grasp on the Big Picture.
- **The window.** One per song, by the model path's own rule (`product_path separate` without a start: the 10 s where the X-LANCE stem sits loudest against the mix, on a 5-s hop). It runs once, before any preset is made, and is recorded in `r1/<song>/window.json`. Every arm uses that start. No window is re-chosen after it's heard.
- **Amendment 1, the window guard** (2026-11-13, before any R1 render; ledger `phase_r1_a1`). The product session flagged frail-grasp's window as the track's last 11 s. Measured from the stored stems, with no clip heard, three of the first six windows hold no steady guitar in half A, the half the model and the pick read:
  - frail-grasp: the track ends at 4 s, and the lowest 0.5 s is 14.5 dB under the half;
  - still-got-the-blues: the guitar enters at about 4 s (17.5 dB);
  - autumn-leaves: 31.3 dB.
  The exposure rule picks fades, endings and late entries because the stem stands out against the mix there. The guard: every 0.5 s of the stem's half A sits within 12 dB of the half's own level, and the most exposed window that passes is taken. If none passes, it falls back to the plain rule and says so. It goes into `product_path separate`, so the product's fallback carries it too.
  - The guard only removes candidates, so a window that passes stays as it was: cut-it-out (−1.1 dB), how-long (−2.1) and long-road-out-of-eden (−5.2) keep their windows and arms.
  - The failing songs are separated again with the guard. Their old windows and any arms are moved aside, and research is redone for the new part. Hotel California is checked when its window lands.
- **Amendment 2, the part-first selector** (2026-11-13, on the user's "Go ahead", before any R1 render, no clip heard; ledger `phase_r1_a2`). The user suspected the window choice could be much better. The product session showed them its weak points:
  - the exposure rule rewards the band dropping out: 4 of the first 7 picks were a start, an end or an entry;
  - the winner's margin was under 1 dB, and 0.1 dB on cut-it-out;
  - it ignores the part.
  Amendment 1's guard (a bar set after seeing the seven: any bar from 7 to 14 dB splits them the same way, the review) fixed the edges but not the choice. The selector, in `product_path separate`:
  - **Part first.** The span comes from the user, or from research's main guitar part with its time range. With no part named, the whole song.
  - **Candidates:** 10-s windows on a 1-s hop inside the span, each 2 s clear of the track's start and end.
  - **Kept** when the stem holds through the whole window (every 0.5 s within 12 dB of the window's level) and sits within 12 dB of the mix.
  - **Typical, not extreme:** the medoid of the kept windows' level-free mel profiles (the mean mel power spectrum in dB, less its mean). If none is kept, the steady ones are used, then all, and `window.json` says which.
  - The span is separated once to choose. The chosen window is then separated on its own, as every earlier read did, so the model's input stays the same kind.
  - A product caveat (the review): a sparse clean part with rests of 0.5 s or more can fail the hold, moving the pick to a denser passage. A part given by research, or a `--start`, is the override.
  - **Not built:** pooling several windows into the model's answer. That changes the model's input, so it's measured by the score on known-truth units before any use.
  - **For R1:** research gives each song's part span (`research.json` "part_s", with its source). All seven windows are re-picked inside their parts. Every window that moves gets its arms redone, and earlier windows and arms are moved aside.
- **Amendment 3, the part-matched DIs** (2026-11-13, on the user's "Go"; ledger `phase_r1_a3`). The user heard the first page and said it couldn't compare: "most selected parts are solos/riffs and the A/B/C are chords. Also low and high notes sound different, so the listening page must be as representative as possible." No answers were stored or read, and that page is set aside unread. The presets don't change; only the DI they play does.
  - **The match** (`learn/r1_di.py`): the same pitch tracker (pYIN, 80–1,500 Hz, so a stem's bass bleed reads as unvoiced) runs on each song's stem half A (the page's clip) and on every 4.5-s segment, on a 0.5-s hop and at least 80% active, of the trusted pool's DI files: C3r's read units (GOAT, cap1, BKS, n12 and the panel).
  - **Distance:** the voiced pitch's median in semitones, plus half of each tail's difference (10th and 90th percentiles), plus 8 per unit of voiced share (texture: single notes read high, chords low), plus 2 per octave of onset rate (density).
  - **The pick:** the two nearest segments on distinct DI files, each rendered from 1.0 s before it, so it lands on the page's half A.
  - **What's measured** (on the stems, before any DI is matched): the voiced share is 0.65–0.93 on five songs (single-note lines) and 0.28–0.39 on long-road and frail-grasp (chordal or mixed). The medians run from MIDI 43 to 74, almost three octaves.
  - **After its review** (three changes, declared before any match is used):
    - **Distinct performances:** the two DIs differ by source performance (`di`), not by file, since cap1's files cut GOAT's items and the capture units cut library DIs.
    - **The domain gap, calibrated** (zero renders): pYIN on a separated, driven stem isn't like for like with a clean DI. On E1e's 770 items, each stem's half A is set against its own DI over the same span, by class. Each feature's median offset (stem − DI) and its robust spread (1.4826 × MAD, floored at 0.5 st on pitch, 0.05 on voiced share and 0.15 on log2 onsets) come from those pairs. The match moves each song's features into the DI domain by its class's offsets and sums the gaps in units of spread. This replaces the fixed weights, so a feature the stem reads badly weighs little. The effects-off subset is recorded beside.
    - **The DI check** (the user's scope rule): each song's four nearest candidates go to a quick by-ear check, Keep or Drop (too low, too metal or processed), as on the earlier DI check. Sources the earlier check already kept skip it. The two nearest kept candidates per song are played.
    - **On timing:** a first, unanswered version of the page was heard before this amendment.
  - **What stays:** every arm, window, level, preroll and page rule. The model path's own amp pick still uses A1's stock DIs; part-matched DIs for the pick are a separate, measured change.
  - **The limit:** the playing matches in texture, register and pace, but not note for note. A DI rebuilt from the song's own stem would match exactly, and that rebuild isn't good enough yet.
- **Amendment 4, the user's parts and versions** (2026-11-14, before any arm is redone; ledger `phase_r1_a4`). The user found the separation leaky: other rhythm guitars and other sounds sit in many stems. They asked the product session for a picker, which plays each song's separated guitar in seven versions: the plain stem, from both channels; the left, right and side (L−R)/2 stems; and the centre-only stem. With it they chose each song's part, window and version: "Still many leaks though." The centre version won 5 of 7 songs.
  - **The input:** `product_path separate --version stem|stem_L|stem_R|stem_S|stem_C`. Only the separator reads that version's mono mix (`sep_mix`). The model's mix and its gain reference stay the full (L+R)/2 window, as V-real read 3 validated (the review: a centre or one-channel mix is quieter, so the stem would otherwise enter the model louder than the rule puts it). `window.json` records the mix's, the separated mix's and the stem's LUFS. The page's "Song" plays the full mix. The centre version is the picker's own (`r1/tools/sep_centre.py`, copied as `centre_mix`): psi^4 · max(cos Δφ, 0) on (L+R)/2, in 30-s chunks with 2-s crossfades, on the whole song, then cut to the window. It reproduces the user's centre mix sample for sample. The default stays exactly `load_mono`.
  - **The windows** (the user's best picks): an exact 10-s pick is a given start; a longer pick is a part for the selector.
    - autumn-leaves: start 263.0, stem
    - cut-it-out: part 26.7–59.3, stem
    - frail-grasp: part 157.7–181.0, stem_C (the solo break, not research's riff, so R is redone for the solo)
    - hotel-california: start 0.0, stem_C
    - how-long: start 0.0, stem_C
    - long-road-out-of-eden: start 344.9, stem_C
    - still-got-the-blues: part 149.9–178.1, stem_C
  - **Everything downstream follows:** the product redoes R, M and D on these windows and versions. The matched DIs are re-matched to the new stems, and any new candidate source gets a DI check round of its own. Sources kept in earlier rounds stay kept. The page's reference is the chosen version's stem.
  - **The read and its scope** (the review): each song's version is recorded. On 5 of 7 songs R1 tests the model path on a version the user picked, while the product reads the plain stem. So "the model ahead" there supports the path plus a version step, and only the 2 plain songs read the product as it runs. The plain and masked songs are reported apart, since the model never trained on a masked stem. Page v2 was heard and left unanswered.
- **Amendment 5, the matched DIs picked by ear** (2026-11-14, on the user's choice; ledger `phase_r1_a5`). On the user's windows the pitch tracker misreads two centre-only stems: Frail Grasp's solo reads voiced 0.22 at MIDI 41, and Long Road's 0.11 at 45. That is low and mostly unpitched, which is implausible for a solo. Asked, the user chose "I pick by ear" over trusting the automatic match.
  - **The page** (`learn/r1_di_ear.py`): each song plays its guitar (the chosen version's stem) and its full mix, beside six candidate DIs on distinct performances:
    - the three nearest by Amendment 3's calibrated distance;
    - three single-note lines (voiced share at least 0.85) near MIDI 55, 64 and 72, each the nearest in pace, as a hedge where the pitch is misread.
  - **The marks:** the user marks up to two that play most like the part, or "None fits". A DI the user picks counts as kept, which replaces the DI check.
  - **R1's page:** a song gets one card per DI picked, and a song with none picked leaves the page, said in the read. The page is read with at least 85% of its first hearings (12 of 14 as before). The rule's bar, after the review's null rates for a false "model ahead" (3% at 7 songs with all but two ahead; 7–9% at 6 and 16–19% at 5 with the same bar): all but two ahead at 7 songs, all but one at 5 or 6 (1.5–5%), behind on at most one. Below 5 kept songs the read is descriptive, with no verdict either way. The page plays the same 4.5-s half A spans the arms will play, and asks for a fit only if the DI is also fine by the user's DI rule.
- **The research** (the product session; one per song, shared by every arm): generate's steps 1 and 2 for the part at that window. They give its class (clean or crunch) and its effects spec, recorded in `r1/<song>/research.json` with their sources.
- **The arms** (the product session writes them, as the skill would; `r1/<song>/arms/`):
  - **R:** generate's default. Research sets every control.
  - **M:** generate's model path (`model_preset.py --start`, the research's class), with research's effects through `apply_spec`. The model sets the amp, gain, EQ, pedals, gate, mics and output.
  - **D:** M with `--delay-reader`. Research's delay mix and feedback are used when it describes the delay, else the declared 0.30 and 0.30. When the reader stays off, D's preset is M's and plays M's render: one letter holds identical audio. Its ranks against M check the ear's noise and aren't read for the delay. R1 runs on that unconfirmed 0.30 and 0.30 default wherever research gives no mix or feedback, and says so.
- **The audio** (ML; `learn/r1_ear.py`):
  - **Arms:** each arm's preset is read whole (`research/render_preset_panel.preset_edits`, no rule set) and rendered fresh with a priming render, time effects included, through the class's two stock DIs (A1's). It's trimmed as the model path's own renders are.
  - **Renders:** at most 7 × 3 × 2 = 42 kept, plus the model path's own 12 per song (84, by the product).
  - **Reference:** the window's X-LANCE stem, which is what the model read. The window's mix plays beside it as context, unranked.
  - **What plays** (the review): every clip is half A, 1.0–5.5 s. For the arms, that's the half of each trimmed render the amp pick read (the crunch stock DI holds a single note in half B). For the reference, it's the window's own half A, the half the model read. They loop at about 4.5 s.
  - **The priming tail** (the review): this is the first ear test with time effects on, and the priming render runs in the same process as the kept one with no preroll. So `r1-tail` runs first, on six renders. A long-tailed probe (the clean pr12 start with delay mix 0.6, feedback 0.7, 450 ms and reverb mix 0.5) is rendered through the clean stock DI as planned and with 6 s of silent preroll, and the priming render's tail is rendered alone. If the tail reaches the kept render's half A at an audible level (the planned and padded renders differ by less than 40 dB, or the tail alone is above −60 LUFS there), every R1 render takes a 6-s silent preroll, cut off (`PRE_S`). That is set and recorded before `r1-render`. *Ran 2026-11-13 (6 renders, `r1/tail.json`):* the priming tail alone is silent (−70 LUFS in every second), but planned and padded differ by only 2.5 dB in half A (−12 dB in the first 0.5 s). So the trigger was the delay and reverb's modulation phase moving with the offset, not a tail: Morgan's carried state isn't an echo. By the rule's letter the preroll is on, 6 s for every R1 render. It's harmless and puts every render at the same state. `r1-tail` writes the decision into `tail.json`, and `r1-render` reads it and refuses without it.
  - **Levels:** every clip is brought to −23 LUFS (`ear_vreal.level_group`), so level doesn't decide. The model path's output gain is the product's and isn't heard here.
- **The page:**
  - C4's player and cards, with instant switching.
  - 14 cards (7 songs × 2 stock DIs) plus 2 repeats (seed 20261141; 20261131 was T0's), the letters shuffled per card, no names.
  - Ranks 1 to 3, ties allowed.
- **The read** (descriptive; the song is the unit):
  - **Primary, M against R:** each card scores +1, −1 or 0 (M above, below, tied). A song is ahead, behind or level by its two cards' sum. Reported: the songs ahead, behind and level, and the cards' share, ties as half.
  - **The delay reader:** on/off and time for every song. D against M on the songs it switched on. Where research described the song's delay, the two are set side by side.
  - **Beside:** first places per arm, by class, and the repeats' agreement.
  - **Minimum:** read with at least 12 of the 14 first hearings answered.
- **The rule** (proposals to the user, who decides the default):
  - **The model ahead:** M is ahead of R on at least 5 of the 7 songs and behind on at most 1. Proposed: the model path becomes generate's default for clean and crunch parts, on the user's yes.
  - **Research ahead:** the mirror. The model path stays behind its flag, and the songs where it lost are read for why (the amp, the drive or the EQ), before any new step.
  - **Otherwise level:** the model path stays behind its flag, and the reads continue.
  - **The delay reader:** if D is never ranked below M where it switched on, it stays the candidate for the third arm of the next real-song set. Below on most of them: it's off until its precision improves. With none switched on: undecided.
- **What the rule can tell** (the review's calculation, 7 songs × 2 cards): with no true difference, "the model ahead" comes up about 3% of the time, so a pass means something. It needs M clearly preferred: at 55% card wins (20% ties) it passes about a quarter of the time, at 65% about 6 in 10. "Level" is the likely result, and a level page isn't a failure: the model path stays behind its flag and the reads continue.
- **Hotel California's window** is the 4:20–5:00 excerpt on disk, the solo: a lead part.
- **What it can't say:**
  - Seven songs and one listener: a lean, not a measurement.
  - Every arm plays a stock DI, not the song's performance, so the listener compares tone across different playing. This is the product's own condition (no DI from the user).
  - R and M share research's effects, so M against R reads the model's controls and the amp; D against M reads the reader.
- **Stop rule.** One page, one sitting. No song, window, arm or level is changed after a clip is heard.

## The model path, and A2s in detail (declared 2026-11-13, on the user's "Yes for all"; A2s zero renders; ledger `phase_a2s`)

- **The model path** (`learn/product_path.py`): one copy for the generate skill's model flag and for the real-song test. The product session builds the flag, the CLI, the preset writer and the effects on top. Its four stages, each in the environment it needs:
  - **separate:** the song's 10-s window by X-LANCE `gtr_mss`. With no start time given, it's the window where the stem sits loudest against the mix.
  - **answers:** the adopted model on each amp from half A, at V-real read 3's level (the mix brought to −12.25 LUFS, the stem by the same gain).
  - **render:** each amp's answer through the class's two stock DIs, fresh and primed (12 renders).
  - **pick:** the amp by the floored features' cosine, then the loudness match (F84).
  - **delay** (optional, added 2026-11-13 for the real-song test's third arm; main venv, zero renders): D1's candidate reader (F89) on the window's stem. Its own delay features are matched to E1e's clean targets of the picked amp (15 neighbours). The delay is on when 70% of them have one (D1's rule on all seven bands' leave-band-out votes, at most 10% false-on). Its time comes from the stem's cepstral peak when the two halves agree within 10%, else from the neighbours' median. The reader reads on/off and time only. Mix and feedback come from the song research when it describes the delay, else a declared conservative default (mix 0.30, feedback 0.30; the user's taste to confirm). The source is recorded per song. The review: the wide draws are uniform per knob, so their medians aren't a musical prior. The delays the reader switches on draw even stronger (median mix 0.71, feedback 0.57), a loud echo that would bias the ear test's delay arm. It writes `delay.json` with the Morgan settings (sync off) for the product to apply. On the smoke clip it stays off (vote 0.47).
  - A smoke run on one clip worked end to end.
  - **A product note** (the review): the most exposed window can be a solo or a lead fill. The generate skill passes the part's start when the user names one, and uses exposure only as the fallback.
- **Why A2s.** The 2026-11-13 correction: A2 read the pick against the song's guitar in its backing (D_fix variant 0, no separator), but the product reads an X-LANCE stem. A2s re-runs A2's frozen pick on the product's input with known answers, before the real-song test (the review's recommendation).
- **The build** (msst-venv, MPS; zero renders):
  - Each of A2's units' variant-0 mix is rebuilt from its stored recipe (the lender, guitar gain, backing, vocals, gains and mastering draw).
  - The rebuild must reproduce the stored half features exactly, or the build stops. A dry check passed on every set, BKS included.
  - Each mix is separated by X-LANCE, and its input taken by the product path's rule.
  - About 388 separations.
- **The read** (TORCH_PY, zero renders): A2's frozen pick on the new input, with the held-out fold model's floored body features, by cosine to A2's stored stock-DI render mels. Then A2's rows, on A2's and C3r's judges.
  - **Primary:** "DI-compare (on the stem) − always sw50r".
  - **Beside:** A2's pick on the backed mix, and the stem's pick less the backed mix's pick, paired.
- **What it isolates** (the review): A2s holds A2's answers fixed, as predicted from the backed mix, so it tests the pick's input, not the product end to end. "Learns" means the pick transfers to the stem given these answers. Answers made from the stem are the model's own question (N5b), and the real-song test reads both. The built count is reported per set, BKS's own-section backings included.
- **The rule, A2's:** "learns" if better on cap1, the panel or their pool and worse on none of those, GOAT or BKS. Otherwise worse, split or undecided.
  - **Learns:** the pick holds on the product's input. The real-song test reads it by ear.
  - **Worse or split:** the pick doesn't transfer to the stem, and the real-song test plays three amps instead of the pick.
  - **Undecided:** not confirmed. The real-song test reads both.
- **Stop rule.** One build, one read. The pick, the floor, the level and the rows are A2's and the product path's, fixed.

## D1 in detail: the delay reader's operating rule (declared 2026-11-13, after F88; zero renders; ledger `phase_d1`)

- **Why.** F88 found delay is the first effect whose on/off and time read from the separated stem at the product's exposure. But a half vote switches it on for 30% of delay-offs, and the direct time reader is all or nothing. Before any real-song test, the reader needs its rule set on known truth.
- **The rule, chosen leaving each band out and read on that band** (T0x's stored stems at −3 dB; zero renders):
  - **On/off:** the neighbours' delay on-share (T0x's matching) against a threshold. The threshold is the lowest of 0.50, 0.55, … 0.95 whose false-on rate on the other bands' delay-offs is at most 10%.
    - The other bands' votes that set it are recomputed with the held-out band out of their library too (leave two bands out; the review), so the choice is out-of-band. The operating curve at 5%, 10% and 20% false-on is printed beside. How often a wrong echo is acceptable is the user's call.
  - **The time, when on:** the stem's own cepstral peak if its two halves agree within 10% (F88's recorded gate), else the neighbours' median time.
    - The time read is in-sample for its gate: the gate was noticed on these same 770 (F88), so its numbers are optimistic. The real-song test is its out-of-sample check. Always-the-peak and always-the-neighbours are read beside.
  - **Delay mix and feedback** stay at the draw-aware prior (F88: not read).
- **The read:**
  - on/off: the false-on rate on delay-offs and on items with every effect off, and the share switched on among all delay-ons and audible ones (the strong third);
  - time, on the delay-ons it switches on: within 10% against the prior's, and the log2 error less the prior's, with the band interval and the Forkupines and BKS checks.
- **What it gives:** a candidate delay reader with a measured operating point, synthetic and at one level, for R1's real-song test. No decision on the product is made here. That test, by ear on real songs, is the user's.
- **Stop rule.** One read. The threshold grid, the 10% target, the gate and the fallback are fixed above.

## T0x in detail: T0 at the product's exposure (declared 2026-11-13, after F87; zero renders; ledger `phase_t0x`)

- **Why.** F87 found the stems keep an audible delay about twice as often with the guitar exposed. T0 ([F85](pipeline-fix-plan.md)) read every effect at the draws' dense levels, where the stem barely carried anything. T0x asks the same of all three effects at the product's exposure.
- **The build:** E1e's 770 wide draws rebuilt by D_CC's own recipe, as T1x's, with only the guitar-to-backing ratio set to −3 dB (T1x's lower level), then separated by X-LANCE (770 separations, MPS, no renders). The recipe check (the drawn ratio rebuilds E1e's stored mix) stops the build on any miss. T0's 13 features are taken from the new stem and the new mix.
- **The read:** T0's declared read, unchanged, on the new stem and mix arms:
  - the same library (the other bands' same-amp clean targets), matching, strong third, draw-aware prior, band bootstrap, large-band checks, negative control and rule;
  - the target arm is T0's own, since the clean target doesn't change.
  - **Beside:** the direct delay-time reader (the stem's own cepstral peak) on every delay-on and on the strong third: within 10%, and the log2 error less the prior's, with the band checks.
  - **Recorded for later, declared reads** (F87's next steps; the review), with no decision made on them here:
    - the cepstral peak's height and prominence on all 770, for the confidence gate (height on hits against misses) and for the direct reader's on/off (height, delay-on against delay-off);
    - each half's peak, and whether the halves agree within 10%.
- **What it means, by T0's rule per parameter:**
  - **A stem pass makes a candidate reader.** It's still synthetic and at one declared level, and its on/off needs a threshold set on known truth before R1's real-song test.
  - **Target-only** is R3's upside at the product's exposure.
  - **Neither** stays on the prior.
  - **The level:** a pass holds at −3 dB only. The draws' top third starts at −6.9 dB, where the stems kept 43% (T1x found −3 and 0 dB alike).
- **Stop rule.** One build, one read. Nothing tuned.

## T1x in detail: the same mixes with the guitar exposed (declared 2026-11-13, after F86; zero renders; ledger `phase_t1x`)

- **Why.** F86 found two causes for T1's failure: the stems keep their delay on only about a quarter (36 of 134), and T1's correlation pick throws even that away. The draws put the guitar a median 9 dB under the backing, denser than the product's scope, and the most exposed third kept it most (19 of 44). T1x asks whether, at the product's exposure, the stems keep the echo, and whether the comparison then finds it.
- **The levels:** −3 dB and 0 dB, guitar against backing.
  - The review asked for levels measured on real songs. The real sets with separable backings are sealed (V-real, MedleyDB), and the panel's sessions aren't stored, so the levels are declared, not measured. They are the clean and crunch scope's "guitar exposed". Measuring a real set's level is a later step.
- **The build:** T1's 134 mixes rebuilt by D_CC's own recipe (`trusted_data.self_built_mix`: the stored target, other guitars, the section's stems, the drawn leak, loudness and mastering), with only the ratio changed. Each is separated by X-LANCE on MPS: 268 separations, no renders.
  - **A recipe check first:** the rebuild at the drawn ratio must equal E1e's stored mix, or the build stops.
- **The read** (`t1x-read`, CPU):
  - **primary:** the stems' own cepstral peak at the true delay (within 10%), at each level against as drawn, paired, with 2,000 band resamples;
  - **beside:** T1's correlation pick and a peak-position pick of T1's clean candidates (arm B's stored cepstra) against the new stems, with no extra separations; each pick less the stems' own peak, paired; and the stems' own peak split by mastering at each level.
- **What each outcome means, declared now:**
  - **"The pick reaches the stems' rate"** (the review) means T1's correlation pick less the stems' own peak, at that level, paired, with its interval not wholly below 0. It's decided on T1's correlation pick. The peak-position pick is the stem's own peak on the grid, so it reaches the stems' rate almost by construction. If only that pick reaches, the comparison collapses to reading the stem directly (F52's route), and render-and-compare adds nothing for delay time.
  - **The stems keep more at exposure** (the paired interval wholly above 0), **and the correlation pick reaches the stems' rate:** render-and-compare is worth re-running at the product's exposure (arm A through the channel, about 1,742 separations a level).
  - **The stems keep more, but the correlation pick stays below them:** the comparison is the first fix, not the stem. If only the peak-position pick reaches, delay time is read from the stem directly, as F52.
  - **The stems don't keep more:** the stem is the bottleneck even when the guitar is exposed (R3, to the user).
- **Stop rule.** One build, one read. The levels and the picks are fixed above.

## T1 in detail: render-and-compare through the song's own masking (declared 2026-11-13, after T0's read; before any T1 render; ledger `phase_t1`)

- **Why.** T0 ([F85](pipeline-fix-plan.md)) found that matching to other performances' known settings reads most effect knobs on the clean guitar, but almost nothing on the separated stem. The backing masks the tails. The cloud researcher's report (`docs/research/effects-estimation.md`, PR #460) ranks one move first: put each candidate through the *same* masking as the song, by adding it to the song's own residual (mix less stem) and re-separating. Then candidate and song lose the same parts of the effect. No published method does this. The proposal is the researcher's, and T1 is its first test.
- **How it differs from T0 and F49–F52:**
  - Those compared the stem with clean audio (T0's library, F49's learned readers, F51's cepstrum).
  - T1 compares a stem with stems: each candidate passes through the song's backing and the same separator.
  - It also renders candidates through a stock DI on the item's own preset, as the product would, with only the delay time varied.
- **The items:** F52's strong third, the wide delay-ons kept by E1e's rebuild whose delay mix is in their top third (134 expected). Each has its stored mix and stem, so the residual is mix less stem.
- **The candidates:**
  - Each item's true preset (its stored settings) with the delay time at 13 log-spaced points from 66 to 733 ms (ratio about 1.22, so each point is its own ±10% cell of the 60–800 ms draw).
  - Rendered through a stock DI of the item's class: A1's first (The Travelling Band 16 for clean, Ale Lak 09 for crunch), or the class's second if the first comes from the item's own song. The 4 crunch items that land on Dark Ride 29, whose second half holds one note, are read apart too.
  - **The item's own preset** (the review): the draw checks that D_CC's full twin (`trusted_data_t3.full_twin`, with D_CC's gate cap) gives each item's stored settings, and takes its select from it. It stops on any mismatch (0 of 134 at a dry check).
  - Each render is fresh and primed, trimmed as every read.
- **The arms:**
  - **Arm A (primary):** each candidate is loudness-matched to the song's stem, added to the residual and re-separated by X-LANCE (`gtr_mss`, MPS). The pick is the candidate whose stem's cepstrum, over 60–800 ms, correlates best with the song stem's.
  - **Arm B:** the same candidates, clean, against the song's stem, with no re-separation. A − B credits the channel.
  - **Arm C (free, zero renders):** the stem's cepstrum less α times the residual's (α from 0 to 2, fitted leaving the band out), on all the kept wide delay-ons.
  - **The comparators:** F52's primary arm (the stem's cepstrum less the other songs' mean delay-off stem cepstrum, recomputed per item; 28.4% within 10% on this third), and the draw-aware prior (the other bands' median).
- **The read** (`t1-read`): within ±10% of the set time, and the log2 error, per arm. Arm A is paired against F52 and against the prior, with 90% intervals from 2,000 resamples of the 7 bands.
- **The rule, declared now** (the report's pass bar):
  - **Passes:** arm A beats F52 on within-10% (interval wholly above 0), *and* its log2 error beats the prior's (interval wholly below 0). F52 failed this second half. Both points must also stay on the passing side with Forkupines left out and with BKS left out, about 3.8 effective bands (the review).
  - **First, a check:** the recomputed F52 arm must hit 38 of 134 (28.4%), or the read stops.
  - **Beside:** the grid's ceiling (the share a perfect cell pick puts within 10%).
  - **On a pass:** the product form is next, the report's recommendation 3: two stock DIs per class with an invariance check, then tremolo rate and delay mix on grids.
  - **On a fail:** delay time stays on the prior on stems, and the effect knobs wait for stereo or real-song evidence. On/off stays with T0's R1 reading.
- **The caveats, stated:**
  - the residual still holds about a quarter of the true wet energy, as a real song's does;
  - the candidates skip the song's seeded mastering;
  - every other knob is set true, so this is an upper bound on context, though not on content, since the DI is generic.
- **Arm P, the positive control** (declared 2026-11-13 while T1 runs, before its read; ledger `phase_t1p`; the report's suggestion, which the review called the useful upper bound). T1's arm A on 40 of the 134 items (seed 20261135), with each item's *own* DI section in place of the stock DI. The candidates then match the song in content as well as in masking.
  - Read after T1's own read, descriptively, with no pass rule: within 10% and the log2 error for A_P, B_P, and T1's A, B, F52 and prior on the same items. A_P − A is what the generic DI costs, and A_P − B_P is the channel with the content matched.
  - **A_P is expected to succeed:** at the right grid point the candidate is nearly the song's own guitar. So a pass checks the pipeline, not feasibility.
  - **What each outcome means, declared now** (the review; "passes" means beating the prior on log2 error and F52 on hits, as T1's bar):
    - **A_P fails:** the channel and the pick fail even with the song's own content. T1's verdict isn't trusted either way, and the cause is found first.
    - **A_P passes and A fails:** the stock DI's content is the bottleneck. The next step is two stock DIs or a closer DI, sized by A_P − A.
    - **Both pass:** A_P − A sizes the generic DI's cost.
  - It costs 40 × 13 × 2 = 1,040 renders and 520 X-LANCE separations, after T1's separations (one MPS job).
  - Code `learn/fx_t1p.py`, `logs/launch-t1p.zsh`. The launcher waits for T1's "done" and doesn't run if T1 failed.
- **The cost:** 134 × 13 = 1,742 candidates, 3,484 renders with the priming renders, on 3 processes. 1,742 X-LANCE separations on MPS (one MPS job), which overlap the renders: each item separates as its candidates land. No training, no download.
- **Stop rule.** One render pass, one separation pass, one read. The grid, the stock DIs, the correlation pick and the pass bar are fixed above. Nothing is tuned.
- **When.** Tonight, under the user's rule of 2026-11-10 and their "continue with what's possible overnight", once its review passes.

## The effects route and T0 in detail (declared 2026-11-12, after the effects review; zero renders; ledger `phase_t0`)

- **Why.** The user (2026-11-12): "we simply can't leave the effects off or similar to the starting preset - everything must be adjusted and eventually be as accurate as possible." Every adopted model holds the time effects, the spring and the doubler at S (off), and A3's listener heard a record's reverb that no preset had. The user asked that the route be reviewed. The review is the ML review session's (`logs/effects-route-review.md` in its worktree); the cloud researcher's literature report is pending and will be folded in before any route with renders is declared.
- **The route, in the review's order.**
  - **R4, the floor and the comparator:** the song research's effects on top of the model's dry answer. That is the generate skill's fallback since F47. Every later effects read is against it as well as against off.
  - **T0, below:** a zero-render test of render-and-compare's core assumption, before anything is built.
  - **R1, render-and-compare with effect-aware features,** declared only for the parameters T0 passes on the stem. The model's own features don't qualify: it trained with every effect masked.
  - **R3, a stem that keeps the effects** (fine-tuning the separator), only where T0 passes on the clean target but not the stem. It goes to the user with the measured gap.
  - **R2, a learned effect head,** last.
- **How T0 differs from F49–F52.** Those read the effect's knobs straight from the stem, with learned readers or the cepstrum, against a prior. T0 tests matching instead. A recording is matched to *other performances* with known settings by fixed effect-aware features, which is what render-and-compare through stock DIs would do. Each parameter is read on the clean target first, so "the method fails" and "the stem loses it" come apart.
- **The set:** E1e's 770 wide draws (8 songs in 7 bands). Each has its clean target, the rebuilt mix and the re-separated stem, all on disk, with exact labels. Reverb is on in 387, delay in 402 and tremolo in 392, drawn independently. Every tremolo is free-running. The items are E1a's wide ids only, so the NS songs stay sealed. Nothing is rendered or trained.
- **The features, fixed now** (`fx_t0.features`; checked on synthetic playing, never on the set):
  - **reverb:** the steepest 150 ms decays in 3 bands (100–400 Hz, 400–1,600 Hz, 1,600–6,400 Hz), how far the gaps fall in each band, and the energy 200–500 ms after onsets against 0–100 ms;
  - **delay:** F51's long-window cepstral peak (lag and height), and the envelope autocorrelation's highest local peak at 60–800 ms;
  - **tremolo:** the note-normalised envelope's modulation peak at 0.8–12 Hz (rate and prominence).
- **The matching** (render-and-compare's stand-in), leave-one-band-out (after the review: BKS's two songs share a band and near-identical performances):
  - **The query:** each item's target (the oracle arm), stem (the product arm) or mix (beside).
  - **The library:** the 15 nearest clean targets from the other bands *and the same amp*. Render-and-compare holds the preset and the amp fixed.
  - **The features:** each effect's own, standardised on that library: reverb 7, delay 4, tremolo 2. The joint 13-feature match is read beside.
  - **The prediction:** the neighbours' on-share for on/off, and their median knob among those with the effect on.
- **The read** (`t0-read`):
  - per effect, on/off AUC, on all items and on the strong third (the top third of the effect's mix or depth among its ons, against every off);
  - per knob on the strong third, the error less the draw-aware prior's (the other songs' median):
    - reverb: mix, decay (log2);
    - delay: mix, time (log2, with the share within 10%), feedback;
    - tremolo: depth, rate (log2);
  - 90% intervals by resampling bands (2,000, seed 20261131), with the band-weighted value beside;
  - **the negative control:** the set's own items with every effect off (all bands, on the target and the stem), counting how many each effect's neighbours would switch on. E0's 12 dry X-LANCE stems (one chord DI) are beside only.
- **The rule, per parameter** (the review's):
  - **passes on an arm:** on/off if the strong third's AUC interval sits above 0.5; a knob if its error less the prior's sits below 0. In both cases the point estimate must stay on that side with Forkupines left out and with BKS left out, the two largest bands. About 3.6 effective clusters, so the band bootstrap alone under-covers (the review);
  - **not shown at zero renders** (the target doesn't pass): the parameter stays on R4 with the blocker named in C0. Its next route is a paired, rendered oracle, not a closed door: T0 is more pessimistic than R1 can be;
  - **target passes, stem fails:** the stem is the bottleneck. R3 goes to the user with the target-to-stem gap as its measured upside;
  - **both pass:** R1 is declared for it, with stock-DI renders and the negative control's false-on rate stated.
- **What this read can't see,** stated: stereo (the sources are mono), the doubler's spread (*corrected 2026-11-13:* the draws do carry the doubler, on in 376 of 770; see F85), tempo-synced delay (the draws are free-running), the spring (as reverb), and the wide draws' density against the product's songs.
- **Stop rule.** One features pass, one read. The features, k and the thresholds are fixed above. Nothing is tuned on the read.

## LS in detail: the loudness step (declared 2026-11-12, on the user's yes; before any LS render; ledger `phase_ls`)

- **Why.** The model holds the output control at the factory start's (S's) value, but its other controls (amp gain and volume, EQ, mics, pedals) move the level. J0 removes level, so nothing pulls it back.
  - On C4's 18 units, by RMS on the held-half clips, the adopted model's preset plays a median 4.6 dB quieter than S on the same DI, from 13 dB quieter to 11 dB louder. Matching S's level needs −1.8 to +18.9 dB of output, inside the control's range on all 18 (a zero-render measurement on the stored clips).
  - The C0 output row asks for this step before any preset ships. Asked whether the output should be set so each preset plays at S's level, the user agreed (2026-11-12).
- **The step, for the generate path:**
  - The chosen amp's preset is rendered through the class's 2 stock DIs. The amp pick already makes these renders, so the step adds none.
  - The output gain becomes the preset's own plus S's mean loudness (integrated LUFS) on those DIs, less the preset's.
  - It's clamped to the control's range (−24 to +24 dB), by `full_space.output_gain_fit`'s post-gain rule. A clamp is reported as a shortfall.
  - S's loudness per amp and class on the stock DIs is a fixed table, rendered once.
- **The check, on each unit's own DI** (the guitar the song was played on, which the product never has):
  - **The items:** C4's 18 units less every unit on the 3 DI sections the listener flagged as single-note (Dark Ride 30 and 31, Starnes & Shah 08: the 4 skipped and 3 more on the same sections, since LS renders the whole section; the review). These carry the adopted model's answer on the forced amp. Then A3's 18 items, with R-all's answer on the stock-DI pick's amp, the amp the generate path plays. 29 in all.
  - **The renders:** S's table, 3 amps × 2 classes × 2 stock DIs. Then per item: the answer through its class's 2 stock DIs, and S, the unmatched answer and the matched answer through the unit's own DI. Each is fresh and primed, trimmed as every read. 24 + 29 × 10 = 314 renders. A shard stops at its first item if the output control doesn't move the level dB for dB.
  - **The read** (`ls-report`, zero renders):
    - the gap to S's loudness on the own DI, unmatched against matched (median, 90th percentile, max), signed and by class, amp and set;
    - the share of items within 1 dB and within 2 dB, and each item's own-DI error beside its spread across the 2 stock DIs (the review: the rule is near-certain to pass, so these carry the read);
    - S's table, printed;
    - the clamps and their shortfalls;
    - the peaks over 0 dBFS;
    - the linearity check: the matched level less the unmatched must equal the gain change to 0.05 dB, as the output control is a pure gain at the end of the chain.
- **The rule.**
  - **The matched gap's median below the unmatched one's, and linearity holding:** the step goes into the generate path, and the spread is reported as found.
  - **Linearity failing, or the gap not closing:** the step goes back to the user with the numbers.
- **Then by ear, built from the stored clips at zero renders:** a short page of 12 items drawn from the 29 (seeded), each with S and the matched preset at their own levels (not level-matched). The question: is B louder than A, about the same, or quieter?
  - A sign test on louder against quieter (two-sided, 0.10). A shown bias goes to the user, with the target (S's level) or the measure (LUFS) in question. Otherwise the step stands.
  - *After its review:* the letters are balanced, with the matched preset A on 6 of 12. The page is read with 8 or more answered. Each pair's LUFS and peak gap on the played clips are stored. Beside the declared test: the same test on the items whose clips sit within 1 dB, and direction agreement on the rest.
  - The page's code comes in its own PR, reviewed before it's built.
- **Amendment 1 (2026-11-12, after the first run's stop, before any read):** the plugin keeps the output gain in 0.1 dB steps.
  - **What happened:** the first run stopped on its linearity rule on 3 items. Their level moved by 9.300, 11.400 and 8.000 dB for asked changes of 9.370, 11.466 and 7.935 dB.
  - **Why:** rounding both the start's gain and the matched gain to the nearest 0.1 dB predicts all three exactly. The 16 items the first run had passed fit the grid to 5e-6 dB, against up to 0.039 dB unrounded (the review): 19 of 19. So the control is a pure gain on a 0.1 dB grid.
  - **The change:** the step writes the gain on that grid, and the check compares the level's move with the move between the two played (rounded) gains, still to 0.05 dB.
  - **The rerun:** the first run's item records were moved aside, and every item renders again. That's 290 renders; S's table (24) stands. The read, rule and items are unchanged.
- **A limit, named:** every DI here plays at a fixed input level (−22.9 LUFS). A guitar at another level drives the amp differently, so the match holds at that input level only.
- **Stop rule.** One render pass, one read and one page. The target is S's level, fixed now. Nothing is tuned.

## A3 in detail: the stock-DI amp pick by ear (declared 2026-11-12, after A2's read; before any A3 render; ledger `phase_a3`)

- **Why.** A2 read "learns" by its declared rule ([F81](pipeline-fix-plan.md)). Its next step is the product step: the pick goes into the generate path on R-all, with a blind ear check of its amp against W's (R-all's own amp head, the pick the adopted model ships with) before it ships. A3 is that ear check.
- **How it differs from C4:** C4 plays three models on one amp. A3 plays one model (R-all) on three amps, so only the amp changes.
- **The items.**
  - **Where they come from:** A2's deciding units (cap1 and the panel), on the directions where the pick and W choose different amps: 173 directions on 23 clusters (18 cap1 creators, 5 panel DI files). A2 read these units by the score, and that read is what A3 checks. None was heard on any page.
  - **The draw** (`a3-draw`, seed 20261129): one item per cluster. Every panel DI file comes first (real amps), then cap1 creators in a seeded order, up to 18. Within a cluster, one direction is drawn at random.
  - Each item is a unit's search half: the presets come from that half's input, and the clips play the held half.
- **The presets:** R-all's stored answer on each of the three amps (A2's `answers.json`, its sha256 checked). So every item has the pick's amp, W's amp and the third amp, and no model runs.
- **The renders:** each preset through the unit's own DI, fresh and primed, judged on both halves at the unit's lag (J0 beside). The held half's window is kept, as C4's. 18 × 3 × 2 = 108 renders.
  - **A canary before the page** (the review): each item's judge on each amp and half must equal A2's or C3r's stored judge for the same unit, amp and search half (same answer, DI and code). The page is refused if any differs, so every clip is what A2 scored.
- **The page:** C4's player and layout. Each item has the Record (the unit's amp track: the capture's render for cap1, the real amp for the panel), then A, B and C.
  - The listener ranks A, B and C from 1 (closest) to 3, ties allowed. Closeness and confidence are optional.
  - The letters are a seeded permutation per item (seed 20261130). Two items come back at least 4 items later, with the letters rotated.
  - 20 items, in one part. The page names no unit, DI, creator or amp (`leaks`), and the answers are kept in the page's store. Its title is neutral ("Tone Ranking Check"), so it doesn't tell the listener what differs.
- **The read** (`a3-read`), declared now, on first hearings:
  - **Primary: the pick over W.** It's the share of cards (above 1, a tie 0.5, below 0), with C1a's jackknife-t by cluster (each item is its own cluster) and its one-sided rule at 0.05: "above", "below" or "undecided".
  - **Beside:**
    - the pick over always-sw50r, on the items where the pick isn't the sw50r;
    - W over always-sw50r, where W isn't the sw50r;
    - each pair by class and by set;
    - how often J0's sign agrees;
    - how often the pick's amp and W's are ranked first alone;
    - the repeats' agreement.
  - **The page is read only with 12 or more of the 18 first hearings answered.**
- **The rule (PR #422's: the score's adoption is the default).**
  - **The pick over W "above" or "undecided":** the pick stays the declared amp choice for the generate path on R-all.
  - **"Below" on the primary, or on the pick over always-sw50r:** the ear says worse where the score says better, so it goes to the user.
- **Power:** about C4's (18 first hearings): P(above) is about 0.2 to 0.3 at a true share of 0.60 and about 0.6 at 0.70. Even an ear that tracked J0 exactly would sit near J0's own share on the pool (0.61 on cap1, 0.52 on the panel, about 0.59 on the draw; the review), so P(above) is about 0.2. "Undecided" is expected, and an undecided page is not the ear confirming the score. What A3 mainly catches is a clear preference for W: P(below) is 0.62 to 0.78 at a share of 0.30.
- *Corrected 2026-11-13:* the product step's song side is the song's X-LANCE stem (the model's real-song input, V-real read 3), not D_fix variant 0, which is the guitar in its backing with no separator. The pick hasn't yet been read on the stem; the real-song test reads it.
- **The product step itself, declared now and built with the model's product integration:** for a song, R-all's answer on each amp is rendered through the 2 stock DIs of the song's class (12 renders with the priming renders). The class is the one the generate path already gives the model, from its song research. A1 and A2 used each unit's true class, so a wrong class is unmeasured: it changes both the model's answer and the stock DIs. The floored features of R-all's own model on those renders and on the song's separated guitar give the pick: the amp whose renders sit closest by cosine. The model itself ships only after C4 and the loudness step.
- **Stop rule.** One render pass, one page, one read. Nothing tuned.
- **When.** Tonight, under the user's rule of 2026-11-10 and their "continue with the plan overnight", once its review passes. The page goes to the user beside C4's.

## A2 in detail: A1's confirmation on the adopted model (declared 2026-11-12, after A1's read; before any A2 render; ledger `phase_a2`)

- *Corrected 2026-11-13 (the product session's catch):* D_fix variant 0, the model's real-unit input in every read from F72 on, is the unit's guitar track mixed with a backing (levelled by a lending example, sometimes mastered) with no separator (`cmd_build_dfix_real`), as P2b's training input is. Where this finding says "separated stem", "separated guitar" or "the separation", read "the guitar inside its backing" and "the backing's masking". The comparison with the clean amp track measures the backing, not a separator. On real songs the model reads an X-LANCE stem instead (V-real read 3, F41; N5b: no stem cost shown by the score), and the real-song test reads the amp pick there.

- **Why.** A1 read "learns" by its declared rule, but only on GOAT (−0.017), leaning worse on BKS (+0.052) and level pooled ([F80](pipeline-fix-plan.md)). Its rule's next step is a product step on the adopted model with an ear check. Before that, A2 confirms the frozen pick on the adopted model (R-all), and on units no A1 choice was made on.
- **What's frozen from A1:** its stock DIs (A1's `plan.json`), the floored embedding pick (−90 dB, cosine over the two stock DIs), and its rows (`amp_di_compare.unit_rows`).
- **What changes:** the model is R-all. Its out-of-fold answers (each unit by the C3r FT_k that held it out, both seeds, C3r's read's hold) are taken on all three amps, and its own fold models give the features. The gain is R-all's input loudness.
- **The units:** C3r's read units outside n12 (n12's units are the stock DIs' source).
  - **Deciding:** cap1 (121 units, by creator) and the panel (12, by DI), which A1 never read. Their pool is the two sets weighted equally, as C3's `pooled`.
  - **Beside:** GOAT (215) and BKS (40), the sets A1 decided on.
  - **No unit sits on a stock DI's file or its multitrack** (checked, 0 of 388 by DI file and by session; the code refuses one). The deciding sets render first.
- **The renders:**
  - each unit's answer on the two amps other than its own, through its own DI, judged on both halves (`a2-judge`): 348 units × 2 × 2 × 2 = 2,784. Each unit's own amp, and BKS's three, are C3r's read's, and A2's answer for them must equal C3r's (checked);
  - each amp's answer through A1's stock DIs (`a2-render`): 388 × 12 = 4,656;
  - 7,440 in all, about 1.5 to 2 hours on 3 processes.
  - *Corrected after the run:* the stock-DI count left out the search halves. It is 388 × 24 = 9,312, so 12,096 in all (2 h 49 min). The method is unchanged.
- **The rule, C3's test on "DI-compare − always sw50r"** on R-all's own per-amp renders:
  - *learns:* better on cap1, the panel or their pool, and worse on none of cap1, the panel, their pool, GOAT or BKS;
  - otherwise *worse*, *split* or *undecided*.
- **Power** (the review's simulation, GOAT's clusters as the template, the deciding sets only, before the GOAT and BKS veto): P(learns) is 0.06 to 0.09 with no effect, 0.30 to 0.49 at A1's −0.017, and 0.69 to 0.90 at −0.035. BKS's veto lowers it further. So *worse* or *split* means the pick doesn't hold; *undecided* means not confirmed at this size, not shown to fail.
- **Beside:** R-all's own amp head (its `amp_p`, the shipped pick on the adopted model) in place of W, at zero renders.
- **What it leads to.**
  - **Learns:** the product step is declared next. The pick goes into the generate path on R-all, with a blind ear page of its amp against W's (or always-sw50r), before it ships.
  - **Worse or split:** the pick doesn't hold. Three presets (one per amp) go to the user as the default amp route, and a cleaner stem is named as the precondition for any later pick: on the clean track A1 read −0.039.
  - **Undecided:** not confirmed at this size. Three presets are the default meanwhile, and the route goes to the user with the power stated.
- **Stop rule.** One render pass and one read; nothing tuned.
- **When.** Tonight, under the user's rule of 2026-11-10 and their "continue with the plan overnight", once its review passes.

## A1 in detail: the amp chosen by a stock-DI comparison (declared 2026-11-11, on the user's "Definitely A … go ahead"; before any A1 render; ledger `phase_a1`)

- *Corrected 2026-11-13 (the product session's catch):* D_fix variant 0, the model's real-unit input in every read from F72 on, is the unit's guitar track mixed with a backing (levelled by a lending example, sometimes mastered) with no separator (`cmd_build_dfix_real`), as P2b's training input is. Where this finding says "separated stem", "separated guitar" or "the separation", read "the guitar inside its backing" and "the backing's masking". The comparison with the clean amp track measures the backing, not a separator. On real songs the model reads an X-LANCE stem instead (V-real read 3, F41; N5b: no stem cost shown by the score), and the real-song test reads the amp pick there.

- **Why.** Picking the amp per recording is worth −0.093 by the score on the model's own answers (F76), but nothing reads it from the song's guitar in its backing (corrected 2026-11-13: D_fix v0, no separator; F74, F79: learning the amp from the audio stopped). Asked to choose between this, three presets, or leaving it, the user said "Definitely A", then, after its explanation (one model, not three: the model's preset for each amp, played through a generic guitar recording, compared with the song's separated guitar), "Worth a try, go ahead".
- **How it differs from what failed:** no head predicts the amp. Each amp's answer is rendered and compared with the song, so the choice uses the presets' own sound.
- **The method, fixed before any render.**
  - **The stock DIs:** 2 per class, on distinct DI files, seeded (20261128), from C3r's n12 units: the library DIs the user's DI check kept. A unit's class picks its two.
  - **The renders:** each unit's answer for each amp and search half (C3-cabS's, the model C3b stage 2 rendered on all three amps), through each of its class's stock DIs, fresh and primed, trimmed. Each render's log-mel shape is kept, and (after the review) its model-input mel on each half at the model's input gain (`step4_half`, uint8 and LUFS), about 260 MB, so a second statistic can be read without new renders.
  - A stock DI whose file is a read unit's own DI file is refused (none is: the 12 kept library DIs are Cambridge sessions).
  - **The shape:** the model input's log-mel (`song_aug.logmel`, quantised as the inputs are), each band's mean over time, less the mean over bands, so level drops out.
  - **The pick:** per direction, the amp whose renders' shapes sit closest (L2, averaged over the two stock DIs) to the shape of the song's guitar in its backing on that search half (corrected 2026-11-13: no separator), which is the model's own input (D_fix variant 0, `dfix_backed`). Ties go to the first amp.
  - Beside, at zero renders: the same pick against the clean amp track's shape (at the model's input gain), which the product never has. It tells how much the separation costs. Also beside: the shape on the 60 Hz to 8 kHz bands alone, from the stored mels.
  - **The review's warning, recorded before any read:** on a zero-render analog (does a statistic recognise a recording's own tone on its other half, against other units'?), the declared shape reaches AUC 0.59 on GOAT and 0.52 on BKS from the stem, against 0.95 and 0.87 from the clean track. The model's own embedding reaches 0.79. So an undecided row for the declared shape is expected, and is not a verdict on the route.
- **Amendment 1 (declared 2026-11-12, after the renders started and before any read; the review's Required 2): the embedding pick is the primary.**
  - **The pick:** per direction, the pooled body features (`net.body`, its time mean and std, flattened) of the C3 fold model that held the unit out, both seeds averaged: GOAT by its item fold, BKS by C3-cabS's unit-to-model record. The target is the separated stem's input on the search half (D_fix variant 0, `model_input`). Each render's stored mel on the same half goes through `model_input` too. The amp whose renders sit closest by cosine distance, averaged over the 2 stock DIs, is picked (`a1-embed`, CPU, zero renders).
  - **Beside:** the same pick on the clean amp track at the model's input gain; the declared shape pick ("DI-compare by shape", its clean-track and 60 Hz to 8 kHz versions); W; the ceiling.
  - **A common floor, after its review (before any read):** every input to the embedding (the stem's, the clean track's and each render's mel) is floored at −90 dB (`np.maximum(u8, 44)`) before `model_input`. Above 8 kHz the renders' mels sit at the −112 dB floor far more often than the stem's (pr12 46%, sw50r 49%, ac20 25%, stems 3% on the first 18 units), which gave the pick a channel favouring the ac20; at −90 dB the amps level out (83%, 87%, 81%). The choice used only those floor shares: no distance, pick or judge was looked at. In the review's zero-render analog the floor costs nothing (AUC 0.801 against 0.793). The floored embedding is the primary, and the unfloored one is beside.
  - **Every pick row's spread over the amps is recorded** (the bias check).
  - **The rule is unchanged,** now on the floored embedding pick's "DI-compare − always sw50r". Two statistics are read, and the write-up says so.
  - **Checked at zero renders on the first 2 rendered units:** the features, distances and picks compute (`logs/launch-a1-read.zsh` runs `a1-embed`, then `a1-rows`, after the renders' "done").
- **The units:** GOAT's 215 read units and BKS's 40, both search halves: 255 × 2 halves × 3 amps × 2 stock DIs × 2 = 6,120 renders, about 70 minutes on 3 processes.
- **The read** (`a1-rows`, zero renders), valued on the held half of C3-cabS's own per-amp renders (C3b stage 2's), as C3c's:
  - **Primary: "DI-compare − always sw50r"** (the best constant), by DI on BKS and by item on GOAT, pooled with C3's weights, also by class.
  - Beside: DI-compare − W (the shipped pick), W − always sw50r, the clean-track variant, and the search half's own argmin − always sw50r (the ceiling, −0.093).
- **The rule, C3's test on the primary:** *learns* (better somewhere, worse nowhere), or its direction.
  - **Learns:** a product step is declared next. It is the same pick with the adopted model (R-all), and a blind ear check of its amp against W's, before it ships.
  - **Otherwise:** route B, three presets (one per amp) for the user to pick by ear, goes to the user as the default amp route.
- **Stop rule.** One render pass and one zero-render read. The shape, the distance and the stock DIs are fixed above, with no tuning on the read.
- **When.** Tonight, under the user's rule of 2026-11-10 and their "continue with the plan overnight", once its review passes.
## C4 in detail: the adopted model by ear, on batch 3 (declared 2026-11-11, after C3r's adoption and before any C4 render; ledger `phase_c4`)

- **Why.** "Score level is not sound level": every adoption since C3 was by the score (J0), and each says C4 can reverse it. The adopted model is now R-all's all-labels pair, held as C3-cabS (F77, `adopted-model.json`). C4 is the blind ear check of it, on units that no model trained on, that no read chose anything on, and that were heard on no ranking page.
- **The units:** L1c's 18 trusted batch 3 units (16 clean, 2 crunch, on 10 DI files), each on its forced amp (sw50r 9, pr12 6, ac20 3). Batch 3 stays C4's source only: never training rows, and no other choice is made on it.
  - **Their lags first:** batch 3 had no lag pass. The stored labels' lag pass runs on the 18 alone (`capture_labels --batch 3 search --lags-only`: S on each amp, the judge lag, no label), about 108 renders. The one-window lag rule applies, and a unit it refuses leaves C4, counted.
  - **Their read inputs:** `build-dfix-real --captures --capture-batch 3`, D_fix variant 0 as for every capture unit (pool backings lent by class; the guitar in its backing, no separator, corrected 2026-11-13), CPU and zero renders. They're read inputs only.
- **The three presets,** each from the unit's search half's input, on its forced amp:
  - **the adopted model:** R-all's all-labels pair (`C3r-all`, both seeds pooled), held as C3-cabS, its sha256 checked against `adopted-model.json`;
  - **FTm:** FTm's all-labels pair (`P2b-ftm`), with its own hold (`K.space`), the model C3 replaced;
  - **S:** the class's factory start.
  - The amp pick isn't heard: every preset plays the unit's forced amp, so C4 doesn't hear the shipped amp pick (W's). Learning the amp from the audio stopped (F79); the amp route is the user's.
- **The renders:** each preset fresh, in its own primed process, judged on both halves at the unit's lag (J0 beside); the held half's window kept, as C1a's page. 18 × 3 × 2 = 108 renders. With the lag pass, about 216 in all.
- **The page:** C1a's player, with three letters. Each item has the Record (the capture's own render of the DI), A, B and C, looping in sync with an instant switch, all level-matched.
  - The listener ranks A, B and C from 1 (closest to the Record) to 3; ties are allowed, including all three. Closeness and confidence are optional.
  - Letters are a seeded permutation per item. Two items come back at least 4 items later, with the letters rotated.
  - 20 items, in one part. The page names no unit, DI, capture or preset (`leaks`), and answers are kept in the page's store.
- **The read** (`c4-read`), declared now:
  - **The pairs, from first hearings:** the adopted model over FTm (primary), the adopted model over S, and FTm over S. Each is a share of cards (above 1, a tie 0.5, below 0) with C1a's jackknife-t by DI file (10 clusters), by class beside, and how often J0's sign agrees.
  - **The verdict per pair:** C1a's one-sided rule at 0.05: "above", "below" (the mirrored test) or "undecided".
  - **The page is read only with 12 or more of the 18 first hearings answered.** The repeats' agreement is reported.
  - **The creator split, as C3r's plan committed** (added after the review): each item is flagged for whether its creator makes any of R-all's training rows (6 of batch 3's 22 creators do), and whether its DI file does. Every pair's row is also read apart by the creator flag, with counts. The rule stays on all 18. The edge favours the adopted model only: FTm and S never trained on a capture.
  - **Power** (the review's simulation, 18 first hearings on 10 DI files): P(above) is about 0.12 at a true share of 0.55, 0.22 to 0.26 at 0.60, 0.37 to 0.41 at 0.65, 0.55 to 0.60 at 0.70, and 0.73 to 0.80 at 0.75. "Below" is caught only near a 0.30 share. So the primary is likely undecided, which keeps the model; an undecided primary is not the ear confirming the score. The adopted model over S has about 0.5 to 0.7 power if the ear's share is near C1a's 0.68.
  - The lag rule's refused units are recorded in `plan.json`.
- **What each outcome leads to.**
  - **The adopted model above or undecided against FTm:** it stays adopted.
  - **Below FTm, or below S:** the ear says worse where the score says level or better. By PR #422's conflict rule this goes to the user, with the adopted model staying until they decide.
  - The pairs' effect sizes are reported either way. No bar on size.
- **Stop rule.** One page, one read. No re-hearing to change a verdict.
- **Cost.** About 216 renders and a few minutes of CPU. The user's listening: 20 items of about 4 seconds each.
- **When.** Tonight, once its review passes, so the page is ready for the user in the morning. Under the user's rule of 2026-11-10 it launches without a wait.

## C3c in detail: the amp head on the amp that suits C3's own answer (declared 2026-11-11, after C3b stage 2's read and the user's "Yes, try it"; before any C3c training; ledger `phase_c3c`)

- **Why.** C3b stage 2 ([F76](pipeline-fix-plan.md)) found that with the model's own settings, choosing each recording's amp on its search half beats always-sw50r by −0.093 on the held half, on both sets and both classes. The stored search labels don't point to that amp, and the user chose to keep W's pick for now.
- **The user's go (2026-11-11):** "Yes, try it", on this explanation: C3b learned the amp a full search fits best; C3c learns the amp the model's own settings sound closest with.
- **The labels.** Per unit: the amp whose render of C3-cabS's out-of-fold answer reads closest on the unit's search half (the stored labels' search half), by its own judge on that half. It is C3b stage 2's per-amp renders (`answer_amp_labels`).
  - GOAT's 214 units (one read unit has no stored search half) and BKS's 40: ac20 98, pr12 85, sw50r 71.
  - BKS's other 62 training units have no per-amp renders, so their rows keep −100 (`amp_label_rows(..., allow_missing=True)`).
  - Each label comes from the C3 FT_k that held its unit out, so no unit's label uses a model trained on it.
- **The training.** C3b's recipe with these labels: C3's labels, masks and W; 8 FT_k, each for C3's own inner run's E; the all-labels pair at their median, 57; no inner run of its own. Seeds 20261042 and 20261043, its own names (`C3c-ftm-…`), the labels' sha256 recorded. About 40 minutes of MPS, as C3b.
- **The read, at zero renders** (`c3c-rows`). C3c's answers (real-predict, goat-predict on the CPU) give its pick on each read unit, from the FT_k that held the unit out, per search half.
  - Each pick is valued on the held half of **C3-cabS's own per-amp renders**, the settings fixed. So it asks whether the head picks the amp that suits C3's answer, without its own settings in the way.
  - **The rows:** C3c's pick, W's pick, always-sw50r and the search half's own argmin (the fair ceiling), each against blind; C3c − W and C3c − always sw50r, also by class. BKS by DI, GOAT by item, pooled with C3's equal weights.
  - Beside: C3c's picks by amp, and how often they hit the search half's argmin, against chance.
  - **Added after its review, beside:** C3c − always ac20 and C3c − the class's label-majority amp. The labels' majority is the ac20, the worst constant (best in 40% of directions, worst in 43%), so a prior-only head would read worse than the sw50r. These rows tell "learned its prior" from "harmful". Also beside: the AUC of C3c's amp probabilities against each direction's own argmin.
  - **A guard:** each C3c FT_k holds out exactly C3's units for the same fold (both seeds) and records these labels' sha256, or the read refuses.
  - **The review's expectation:** "learns" has about a 15 to 25% chance. Its zero-render probes found the input's mel summary reaching AUC 0.61 to 0.65 and a quarter of the headroom on GOAT, worse on BKS, and nothing in C3's embedding.
- **The declared reading, on "C3c − always sw50r"** (beyond the best constant: does the head read anything from the audio?). By C3's test:
  - *learns:* better on BKS, GOAT or pooled, and worse on none;
  - *worse*, *split* or *undecided* otherwise.
  - C3c − W is reported beside.
- **What each reading leads to.**
  - **Learns:** a stage 2 is declared before any render, reading C3c's full answer (its pick and its settings) against the adopted C3's on all three amps, as C3b's stage 2 did.
  - **Otherwise:** the head can't read the answer's best amp from the audio with these labels. Then, as the review's investigation recommends, one zero-render cost-target probe (a regression on the per-amp ln gaps, falling back to the best constant). If that doesn't beat the best constant on GOAT and stay level on BKS, learning the amp from the audio stops, and two other routes go to the user, explained: comparing each amp's answer rendered on a library DI with the song's stem at inference (a new approach, about 2,600 renders to test), or offering three presets, one per amp, to pick by ear. Rendering more units on all three amps (the user's idea, about 2,500 to 5,500 renders) is worth doing only once a head shows a signal.
  - **The read adopts nothing.**
- **Stop rule.** One training and one zero-render read, with no tuning on the read sets.
- **When.** The training (`logs/launch-c3c-train.zsh`) runs on MPS now, beside C3s's read renders, under Amendment 2's stop check. Before each pair it waits while any other train-ft runs. The read (`logs/launch-c3c-read.zsh`) follows its "done", with CPU predicts only and no renders. Under the user's rule of 2026-11-10, it launches once its review passes, and the user is told.

## C3s in detail: C3i's (b) follow-up, the core's share of the loss restored (declared 2026-11-11, after C3i's read and before any C3s training; ledger `phase_c3s`)

- **Why.** C3i read "both" ([F75](pipeline-fix-plan.md)): of C3 core's +0.034 against FTm on GOAT, +0.028 is C2's labels and +0.006 the wider objective; pooled the objective costs +0.007 [+0.001, +0.013]. C3i's declaration names one (b) follow-up: "C3's recipe with the core heads' share of the loss restored to FTm's", declared separately before it trains. This is it. No second variant follows.
- **What C3s is.** C3's recipe exactly (C2's labels, C3's per-record masks, W, 8 inner runs, 8 FT_k and the all-labels pair, seeds 20261042 and 20261043), under its own names (`C3s-ftm-…`), with one change: the loss (`full_space.loss_split`).
  - **C3's loss** puts every trained control of a real row into one joint mixture NLL, divided by the row's number of trained dims, and one switch BCE averaged over every trained switch. The core (`K.space`, FTm's heads) is 9 to 11 of a real row's 32 to 36 continuous dims, about 0.28 (C3 trains about 3.5 times FTm's dims), so its share of each term is diluted by the controls C3 adds.
  - **C3s's loss** is two parts.
    - **The core part** is `loss_fn` on the core's dims only: on every real row, FTm's mask (`searched_heads`). On the same rows this is C3i's loss exactly: on all 1,040 C2 unit, amp and class combinations, C3's keys hold every `K.space` key (checked at declaration, and by the review), and the two mic heads are both core.
    - **The added controls' own term,** beside it: the joint NLL over each real row's other trained dims, divided by their count and averaged over the rows that have any, and their own switch BCE. Its gradient on the core's means is exactly 0 (the review's check).
    - **What "restored" means here.** FT trains on real rows only, so a plugin row's every-dim mask applies only to the losses the runs watch. Each real row's added term weighs the same as its core term. So the core's weight is C3i's, absolutely, but its share of the total is about half, against about 0.28 in C3.
    - **Where the gap sits** (F75): 4 core heads carry it, each with a close relative among the added controls (the sw50r's treble and EQ, the right cab's level and distance and C1b's mics, rooms and cab). Beside the read, at zero renders, C3s's held losses on those 4 heads are reported against C3's and C3i's.
  - The inner runs track this loss on their held fold, so C3s has its own inner runs and its own E.
- **The read, as C3i's:** two tags on BKS, GOAT and N12, about 2,800 renders (each answer primed and kept).
  - **`C3s-cabS`**, held as the adopted C3-cabS (EQ, pedals and gate learned, the rest of the cab at S).
  - **`C3s-core`**, held as C3-core (the core learned, everything else at S).
  - **The rows:** C3s-cabS − C3-cabS, C3s-core − C3i, C3s-core − C3-core and C3s-cabS − S, on BKS, GOAT and pooled, with C3's intervals and pooling. N12 reads its rows beside.
- **What each outcome means, declared before the training.** C3's test: a row is worse when its 90% interval is wholly above 0 on BKS, GOAT or pooled, better when wholly below 0 on one of them, split when both.
  - **C3s-cabS − C3-cabS decides.** Shown better and worse nowhere: the split loss becomes C3's recipe for later steps (the next retrain after C3r, and C4's candidate), written to `c3/decision-c3s.json`. Otherwise C3's recipe stands, and the effect sizes are reported.
  - **The two core rows are diagnostics.** C3s-core − C3i reads whether restoring the share brings the core back to C3i's (undecided or better means it did). C3s-core − C3-core reads the objective's effect on C3's labels, which C3i put at +0.007.
  - **What it changes now:** nothing in C3b's stage 2, `c3/decision.json` or C3r, which run as declared.
- **Stop rule.** One training and one read, with no tuning on the read sets.
- **Cost.** Training about 72 minutes of MPS wall clock, as C3i measured (18 runs). The read is about 2,800 renders, about 30 minutes on 3 processes.
- **When.**
  - **The training** (`logs/launch-c3s-train.zsh`) waits for C3r's training launcher to exit, by its PID, and for no other train-ft to run: one MPS job at a time. It runs beside the CPU renders of C3b's stage 2 or C3r's read, under Amendment 2's stop check.
  - **The read** (`logs/launch-c3s-read.zsh`) waits for C3s's training "done" and for C3r's read launcher and C3b stage 2's to exit, by their PIDs, so its renders take free slots.
  - Under the user's rule of 2026-11-10, it launches once its review passes, and the user is told.

## C3b in detail: the amp head on real rows, stage 1 (declared 2026-11-11, after C2b's read and before any C3b training; ledger `phase_c3b`)

- **Why.** The model picks the amp, then sets its controls, and its amp head has never trained on a real row. FT masks it there (−100), so C3's pick is W's plugin-trained head on C3's body. That pick reads −0.027 [−0.070, +0.016] against blind on BKS, undecided (F72).
- **The user's choice (2026-11-11): "Cheap test first".** The labels come from the stored recipe on both sets, so they are like for like with each other at zero renders:
  - **GOAT:** C2b's argmin, 214 units (F73).
  - **BKS:** the argmin over each unit's three stored 52-evaluation labels, 102 units. It uses the same usable rule: a label, finite halves, a best peak at or above −57 dBFS.
  - Not C2's labels: F73 showed the two recipes' choices agree only by chance. The thorough relabel of GOAT's other amps on C2's recipe (about 112k renders) waits on this stage's answer.
- **The training.** C3's recipe exactly: labels, masks, W, 8 FT_k and the all-labels pair, seeds 20261042 and 20261043.
  - **No inner run of its own** (after the review). Each FT_k trains for C3's own inner run's E for its fold and seed (48 to 74), and the all-labels pair for their median, 57. Held rows carry the amp label too, so C3b's own E would include the amp's loss and could differ from C3's; taking C3's keeps the recipe the same. The held rows' amp loss is logged per head, beside.
  - Only the amp head changes: every real row, training or held, takes its unit's amp label in the amp head's slot in place of −100. A BKS unit's three rows share one label, and a GOAT unit's single row has its own. The loss already counts any label of 0 or more.
  - Its own names (`C3b-ftm-…`).
  - Each run records C2's sha256 and the amp labels' sha256, and an FT_k refuses inner runs made on other amp labels.
  - **It trains on MPS beside C2r's 5 render shards,** which are in C2r's cap1 block now.
    - **The stop.** The measure is Amendment 2's per-shard estimator: each shard's renders over the time between its finished records, summed. The executor compares the hour before the training with its first 20 minutes, once every shard has finished 2 or more records within them. A drop of more than 20% stops it by its recorded PIDs, launcher first, and it reruns after C3r's training.
    - **One MPS job at a time.** Before each pair, the launcher waits while any other train-ft runs. C3r's training starts when C2r ends. The guard can't stop a pair already running, so if C3r's training starts mid-pair, the two overlap for up to one pair.
- **Stage 1, at zero renders: does the head learn the amp label?**
  - C3b's answers (real-predict and goat-predict, CPU) give its amp probabilities on each read unit. That is BKS's 40 by DI fold and GOAT's 214 by item fold, each from the FT_k that held the unit out.
  - **The pick** is the argmax of the probabilities from the input on the labels' search half.
  - **Its value** is `amp_value` on the labels' held halves: ln(the picked amp's label's held judge) less the mean over the unit's usable labels. That is C2b's yardstick, clustered by DI or item.
  - **A pick of an amp with no usable label** is scored as the worst usable amp, and counted. It is not dropped. Every row reads the same units.
  - **The rows:**
    - C3b's pick − blind;
    - W's pick (C3-cabS's probabilities) − blind;
    - C3b − W;
    - the labels' own argmin − blind, which is the ceiling.
    - Each is judged on BKS, GOAT and pooled with C3's equal weights.
    - **Measured before the training, at zero renders** (the review's count, recounted):
    - W's pick against blind: GOAT −0.013 [−0.025, −0.002] (214 units, 2 picks scored as the worst), already better; BKS −0.027 [−0.077, +0.024] (40 units, 2 scored as the worst).
    - The ceiling, the labels' own argmin: GOAT −0.054, BKS's read units −0.063.
    - So the head's headroom over W is about 0.03 to 0.04 by the score.
  - **The declared reading, by C3's test on C3b − W** (what training adds over W's pick; after the review, which found W already passes against blind):
    - *learns*: better on BKS, on GOAT or pooled, and worse on none;
    - *worse*;
    - *split*;
    - *undecided*.
    - C3b − blind is reported beside.
- **What each reading leads to.**
  - **Learns:** stage 2 is declared next, before any render. It reads C3b's full answer (its own pick and its settings) against the adopted C3's on all three amps, at about 2,400 renders. Its adoption follows C3's rule, "kept unless shown worse". The thorough relabel can then be weighed on its measured gain.
  - **Anything else:** C3b stops at stage 1 and the amp head stays W's. The amp row stays open in C0, with its next route (more amp labels, or the thorough relabel) and its blocker.
  - **Stage 1 adopts nothing:** it changes no product setting.
- **Stop rule.** One training and one zero-render read, with no tuning on the read sets.
- **Cost.** Training about 40 minutes of MPS wall clock: 8 FT_k and the all-labels pair, two at a time, with no inner runs. Stage 1 needs zero renders and a few minutes of CPU.

## C3b stage 2 in detail: C3b's full answer against the adopted C3's (declared 2026-11-11, after stage 1's read and before any stage 2 render; ledger `phase_c3b_s2`)

*Amended the same day, before any render, after its independent review: the pick and the settings read apart, with adoption needing neither shown worse; a fair ceiling in place of the held half's best; every deciding row by class; and C3-cabS's GOAT renders first, as a canary.*

- **Why.** Stage 1 read "learns" by its declared rule ([F74](pipeline-fix-plan.md)): C3b − W −0.027 [−0.042, −0.011] pooled, on the labels' yardstick.
  - Stage 2 reads the same question on the models' own answers: is C3b's full answer (its pick, with its settings for that amp) worse than the adopted C3's (W's pick, with C3-cabS's settings for that amp)?
  - The audit found C3b picks the sw50r nearly always, and no better than always picking it. So stage 2 also reads always-sw50r on both models, from the same renders.
- **The renders.** C3b's answers and the adopted C3's (C3-cabS), on all three amps and both search halves, each in its own primed process as C3's read renders them (isolate, priming render, the 0.25 s trim).
  - **BKS (40 units, 8 DIs):** `real-render --names C3b`. C3-cabS's per-amp judge files are C3's read's (F72). 40 × 3 amps × 2 halves × 2 = 480 renders.
  - **GOAT (215 read units):** C3's read rendered only each unit's forced amp.
    - Stage 2 adds `--amps3` to `goat-predict` and `goat-render`. It writes answers for all three amps to `goat/answers-amps3/<tag>.json` and renders them to `goat/judge-amps3/<tag>/`. The existing files are untouched, and only C3b and C3-cabS are accepted.
    - Both models: 2 × 215 × 3 × 2 × 2 = 5,160 renders.
  - **Total 5,640 renders,** about 55 to 65 minutes at the measured 5,400 to 6,300 an hour on 3 processes. The C3b declaration said about 2,400; it had not counted GOAT's other two amps.
  - **The check, run first as a canary.** It costs the 860 renders that re-render C3-cabS's forced amp on GOAT.
    - C3-cabS's GOAT renders run first. Then `c3b-s2-check` compares its forced-amp answers and amp probabilities in `answers-amps3` with the stored GOAT ones, and its renders with C3's read's (render sha256, both halves), on all 215 units.
    - Any mismatch means the plugin or the environment changed since F72, so BKS's C3-cabS renders could not stand beside C3b's new ones. The launcher stops before C3b renders, and it goes to the user. Re-rendering BKS's C3-cabS (240 renders) would make BKS like for like again.
  - **N12 isn't read.** Its answers are on one amp a unit, and C3's rule reads BKS and GOAT.
- **The picks.** Each model's head on each search half's input (`head_pick`, as stage 1): C3b's from its answers, W's from C3-cabS's.
- **The primary row, "C3b − C3".** Per unit and search half, on the held half: ln(C3b's judge at C3b's pick / C3-cabS's judge at W's pick).
  - Clustered by DI on BKS and by item on GOAT, pooled with C3's equal weights.
  - A direction with no pick or a non-finite judge on any amp, on either half, is dropped, and counted.
- **It splits exactly into two rows** (the review: on C3's own BKS settings the pick alone is worth about −0.021, enough to hide about 2% worse settings):
  - **the pick alone,** "C3 at C3b's pick − C3": ln(C3-cabS at C3b's pick / C3-cabS at W's pick);
  - **the settings alone,** "C3b − C3 at C3b's pick": ln(C3b / C3-cabS, both at C3b's pick), the amp the product would use.
- **By class.** The primary, the settings row and always-sw50r on each model are also read on clean and crunch apart. The head sends the sw50r to clean recordings too, where F74 found the sw50r only ties the ac20.
- **The rule: C3's, on two rows.** A row is shown worse when its 90% interval is wholly above 0 on BKS, GOAT or pooled; a split counts as shown worse.
  - **C3b replaces C3-cabS** as the adopted model only if neither the primary nor the settings row is shown worse.
  - **The primary shown worse:** C3-cabS stays.
  - **To the user instead,** with the numbers: the settings row shown worse while the primary is not, or the primary or settings row shown worse on clean while the pooled rule adopts.
  - The primary's reading is reported as better, worse, split or undecided, with the outcome (adopt, keep or user).
- **Beside, from the same renders:**
  - **Picks against blind,** on each model's own renders (`amp_value` over the three amps): C3b's pick, W's pick, always the sw50r, and each model's own search-half argmin valued on the held half (the fair ceiling). The held half's own best is slightly optimistic, −0.016 [−0.036, +0.004] beyond the fair one on C3's BKS renders, where the two halves pick the same best amp in 66 of 80 directions; it is not reported.
  - **The per-recording headroom on the product's own answers** (the re-check), on each model and by class: "search-half argmin − always sw50r", and "the labels' argmin amp − always sw50r", with C3b's stored-recipe amp labels (BKS 40, GOAT 214). Together they read how much picking per recording is worth with the models' own settings, and whether the labels point to it. The next amp route is weighed on them.
    - **Measured on BKS before the renders,** on C3-cabS's own per-amp renders (8 DIs): search-half argmin − always sw50r −0.093 [−0.132, −0.053], clean −0.059 [−0.097, −0.022], crunch −0.126 [−0.203, −0.049], all shown. The labels' argmin amp − always sw50r +0.055 [+0.002, +0.109], shown worse, and +0.112 [+0.018, +0.205] on clean. The label's amp is the held half's best in 31 of 80 directions, about chance.
    - So on BKS the amp matters about 9% with the model's own settings, against about 1% on the labels, and the stored labels don't point to it. GOAT's 215 units say whether that holds.
  - **Always the sw50r against each answer:** C3 at the sw50r − C3, C3b at the sw50r − C3b, and C3 at the sw50r − C3b. The last asks whether the gain is the amp alone or also C3b's settings.
  - **The settings, amp by amp:** C3b − C3 at each amp, and their mean.
  - The picks by amp, and the directions where the two models pick the same amp.
- **What it leads to.**
  - **Adopt:** C3b becomes the adopted model, written to `c3/decision-c3b.json`, and its amp head becomes the product's pick.
    - **What that adopts:** a learned constant, the labels' majority amp. By the score that is about 2 to 3% better than W's near coin toss, mostly on crunch. On clean the per-recording choice is worth about 2.5% (F74) and stays unlearned.
    - C0's amp row then reads "trained; learns the majority amp, not per recording". Its next route is weighed on the headroom rows above, on the product's own answers, not on the labels' yardstick.
    - **Who reads `decision-c3b.json`:** C4's blind page, which carries the adopted model, so the ear hears a sw50r-heavy product, and C4 can reverse it; and any later step that ships the adopted model. `decision.json` still names C3-cabS for C3r.
  - **Keep:** C3-cabS stays adopted, with W's pick.
    - A fixed sw50r is not a learned control. If "C3 at the sw50r − C3" reads better, it goes to the user with the numbers, and nothing is adopted from it.
  - **User:** the numbers go to the user; `decision-c3b.json` names C3-cabS until they decide.
  - **Either way, C3r is unchanged:** it trains and reads as declared, against `c3/decision.json`. Folding the amp labels into C3r's recipe is declared after both reads.
- **Order.**
  - The launcher (`logs/launch-c3b-s2.zsh`) waits for the C3i read's launcher to exit, by its PID: its renders hold the 3 slots until then.
  - Its steps: both GOAT predicts, C3-cabS's GOAT renders, the canary, C3b's BKS renders, C3b's GOAT renders, the report.
  - It runs before C3r's read, which waits on C3r's training (2.3 to 4.6 h).
  - The predicts run on the CPU, not MPS, so they don't touch C3r's training. At most 3 render processes, with `_wait_cap` guarding.
  - Under the user's rule of 2026-11-10, it launches once its review passes, and the user is told.
- **Stop rule.** One render pass and one zero-render report, with no tuning on the read sets.

## C2b in detail (declared 2026-11-10, before any C2b render; ledger `phase_c2b`)

- **Status.** Declared while C2 renders, and amended after its independent review, which confirmed the like-for-like recipe and that the earlier callers run unchanged. It renders after C3's read, the last job queued on the render slots.
  - **The launcher** waits for C3's read launcher to exit, by its PID. Its outcome doesn't matter (done, failed or otherwise): once it has exited the render slots are free, and `_wait_cap` guards the cap. `c2b.log` records which way it ended.
  - Under the user's rule of 2026-11-10 it launches without a wait once its review has passed, and the user is told.
- **Why.** Amp choice is a control: the model picks which of the three amps to load. FT2's amp head is masked on real rows. BKS gives an amp label for every unit, since all three forced amps of each BKS unit are searched. GOAT's 214 units each have one forced amp, so the amp head would learn its real-row choice from BKS's 8 DIs and 2 songs alone.
- **Records, 428:** each of GOAT's 214 labelled units (`goat_labels`) on its two other amps (`P.AMPS3` less its forced amp), sorted by key (`unit|amp`).
- **The recipe is the stored labels' own,** so the three amps are like for like.
  - **The code:** `pipeline_fix.search_units`, the function that wrote `goat/search/`. Arm A's main stage (`K.space`, 52 evaluations, seed 20261013) runs from the class's S, with one discarded priming render, the unit's DI, its stored halves and its stored lag, in a fresh process per record.
  - **Output:** `goat/search-c2b/`.
  - **What it reuses:** GOAT's stored lags and S renders, rendered on all three amps in 5C's lag pass (phase_5c). So C2b renders no lag.
  - **`search_units` gains six options, each off by default,** so GOAT's and L1a's callers run exactly as before: an output folder, the lag files' phase, a start tolerance, a systematic-miss guard, a per-amp guard, and refusing a unit with no stored lag rather than rendering one into GOAT's stored lags.
- **The start check.**
  - The first evaluation is S on the new amp. It must be bit-identical to that amp's stored S render, as the stored labels' check was.
  - Otherwise, it is accepted and flagged if its search-half judge is within 0.005 (|log ratio|) of the stored one, as C1a's and C2's start tolerance.
  - Otherwise the record is written refused, with both values, and the shard goes on. Before C2b a mismatch stopped the shard.
- **Guards.**
  - **Disk:** `search_units`' own, 31 GB.
  - **Systematic miss.** In 5C, fresh-primed against fresh-primed was bit-identical on 214 of 214, so a start that is not bit-identical means the plugin or the environment changed. Such a start counts as a miss whether it is refused or accepted and flagged, and so does a unit with no stored lag file.
    - A shard stops when 5 of the first 10 records it reaches miss.
    - It also stops when 3 of one amp's first 5 miss (`pipeline_fix.systematic_miss`).
    - **Before a resume** after such a stop, the refused records are moved aside, never deleted, so they are searched again.
  - **Near silence:**
    - The search's own fallback writes no label when the best's peak is below −60 dBFS or its search half is non-finite (`fallback_reason`, as for the stored labels).
    - The amp choice then counts only labels whose best peaks at or above −57 dBFS, like for like on all three amps. This is not C2's min(−57, start) − 0.05 rule: every search here starts from S. It applies to the stored records and C2b's alike.
    - One stored GOAT label, `goat/item_1@25.0#amp_4` at −57.3 dBFS, therefore drops out of its unit's choice. It is listed in the report's `quiet` list with C2b's own.
    - **A sensitivity check at −54 dBFS** runs at zero renders. The report counts the units whose choice it changes.
- **Zero-render checks, done at declaration:**
  - All 214 stored searches replay exactly with `arm_a_levers.Replay` on their stored curves: the same 52 evaluations, the same best value and the same best setting. So the main stage is deterministic, and C2b's run on another amp is the stored recipe.
  - Every unit's stored lag file is phase_5c, holds a lag and holds S's judge and render sha on all three amps.
  - The stored halves equal `goat_halves`, and every unit's forced amp and class fit the draw.
- **The amp label.** For each unit, the argmin of best.judge[search] over its usable labels among the three, ties going to the first in sorted order, as `full_controls.bks_amp_choice` does on BKS.
  - It is written to `c2b/report.json`'s `labels`, with every amp's value and `n_usable`.
  - **Labels only from complete sets:** while any of the 428 records is missing, the report writes no labels.
  - **A unit with a refused record gets no label.** A refusal is a technical gap, not evidence about the amp.
  - A unit with no usable label gets none either.
- **The read, at zero renders.** Every-control stage 0b's reading, as F69's −0.058 on BKS: the chosen amp's held half, ln, less the mean log held half over the usable amps.
  - Clustered by item (`pipeline_fix.clustered`), all and by class.
  - Beside it: the same reading for the forced amp, for scale.
  - Counts: units with a choice, withheld, with three usable amps, where the choice is the forced amp, and where it is the held half's best. Also counted: units dropped from the read for a non-finite held half on the chosen amp, or with only one usable amp.
  - The choices are also reported by amp, overall and by forced amp.
  - Also listed: refusals, fallbacks, quiet labels, and starts accepted with a differing sha.
  - There is no bar: C2b makes labels.
- **The order.** Records go by key, round robin over 3 shards, at most 3 render processes. A shard skips records already written, so a stopped run resumes.
- **Cost.** One priming render and 52 evaluations a record: at most 428 × 53 = 22,684 renders. That is about 3.6 to 4.2 h at C1a's and C2's measured 5,400 to 6,300 an hour on 3 processes. A refused record costs 2. No training.
- **What it leads to: C3b,** declared separately before it trains. It is the amp head trained on real rows: BKS's argmin over C2's three labels, and GOAT's from C2b.
  - **A zero-render check for C3b, declared now.** Once C2 is done, compare on BKS the argmin over the stored 52-evaluation labels with the argmin over C2's labels. This shows how much the amp label moves with the label's recipe, since GOAT's C2b labels are 52-evaluation `K.space` labels like the stored ones.

## L1c in detail: batch 3's units and ear gate (declared 2026-11-10, before any render; ledger `phase_l1c`)

*Amended the same day, before any render, after its independent review (three required changes on the declaration and two on the code, all made, and the cheap optional points; noted where they land), and again after its re-check (the DI rule made the Why's own, and N12's 7 noted as heard).*

**Why.** C4 is a blind ear page of full-control presets against FT2 and S. It needs units that no model trained on, that no read chose anything on, and that were heard on no ranking page. Only 7 such units are left (above). On 2026-11-10 the user said yes to a third TONE3000 batch for C4. L1c turns it into units and runs them past the ear gate. It follows L1b, the second batch ([pipeline-fix-plan.md](pipeline-fix-plan.md), L1b and its gates), with the changes named below.

- **The captures.** `manifest-batch3.csv` lists 44 named captures, fetched 2026-11-10 with no failures. They come from 31 packs and 22 creators, 15 of them new to batches 1 and 2. By the makers' words, with the fetcher's guess on 11, 28 are clean and 16 light crunch. All 44 are calibrated: 40 are A2 (the loader takes the container's largest submodel) and 4 are A1 Standard.
  - **Checked at zero renders:** all 44 load in `tools/nam-venv` with `nam_load.load`. A 12 s input takes about 0.5 s on the CPU.
  - **Checked in code before the draw:** each file's sha256 against the manifest. The draw also refuses any capture whose sha256 or model id is in `manifest.csv` or `manifest-batch2.csv`. The review found no overlap by sha256, model id, tone id, content hash, pack, or creator and name.
  - **Recorded:** the manifest's sha256 starts `8d71c10136c342a7` (ledger), so later loaders and draws can refuse these captures by file. The DI files the walk uses go in L1c's outcome entry.
- **What stays as L1b:**
  - the loader and the level rule (9 dBu less the stored level, the input's peak never past 1.0);
  - the walk: 9 candidates a capture, the bands taking turns, at most 3 units a DI section, high-gain candidates playing nothing;
  - one forced amp per capture, balanced and seeded (`capture_units.amps_balanced`);
  - the DI's section written beside the render;
  - the lag to the DI;
  - creator folds;
  - the ear page's one card per capture, then the heavy page on the firmly driven passed units. With one unit a capture, the heavy page plays the ear card's clip again: a second hearing that can only drop units;
  - the gates in code (`passed`, `trusted`).
- **What differs, and why:**
  - **The DIs.** L1b's library rule (`library_dis`: trusted, clean, disjoint sections outside every held band, at most 40 a band) applies, plus three more conditions:
    - T0's verdict on the DI is `verified`. N10b found that L1b's draw took `training_ok` for T0's verdict, and 15 of its 47 units sat on DIs that T0 had refused or left unheard. A DI with no verdict is left out of the draw, not refused.
    - The DI file is not among W's training rows (`score_ear.w_dis()`, 25 files). C3 and FT2 fine-tune from W on GOAT's and BKS's rows only, and neither set's DIs are in the library pool. So the performance is new to every model C4 compares, as the capture is.
    - **The DI file was heard on no ranking or preset page** (`played_dis`). That means no card or spare of N12's or H4b's pages, and no card of C1a's ear page (`c1a/ear/plan.json`; its N12 units are L1b's, its BKS units a held band).
      - **Why:** the risk is ranking memory, a riff on which the listener has already ranked candidates, and a gate page carries none.
      - So files heard only on L1b's gate page `capture-ear-2`, which is record-only, stay. L1c's own gate plays every unit too.
      - The review found 13 of N12's 14 card files and 11 of H4b's 12 in the pool before this condition.
      - Earlier listening pages, before L1b, are not checked file by file. T0's own DI checks may have played a DI on its own.
    - **Counted at zero renders:**
      - L1b's rule alone: 391 sections.
      - With T0 and W: 196 sections, 37 DI files, 10 bands.
      - Without N12's and H4b's cards and spares: 105 sections, 21 files, 8 bands. C1a's cards add 7 files to the 18 left out, all N12 files already out or BKS files outside the pool, so the pool stays at **105 sections, 21 DI files, 8 bands.**
      - By band: Death Of A Romantic 29 sections on 3 files, Hollow Ground 25 on 3, Renesans 24 on 2, Ale Lak 13 on 3, Storm Of Particles 6 on 2, Cnoc An Tursa 4 on 4, Dark Ride 3 on 3, Starnes And Shah 1 on 1.
    - **All 44 captures fit.** A seeded dry run with every candidate playable gives every capture a unit and tries all 396 candidates. C4 clusters by DI file. The units per section and per DI file are reported.
    - **C4 re-runs this pool check when it is built:** any ranking page built on library DIs before C4 joins `played_dis`, and a unit whose DI file it then holds is named and left out.
  - **The class taken first is the capture's own tag.** A capture tagged clean takes its first clean candidate, and a crunch candidate only if no clean one plays. A capture tagged crunch takes crunch first, then clean. L1a and L1b took crunch first for every capture. Why: on batch 2's ear page crunch passed 9 of 73 and clean 40 of 74, and too distorted was the main fault named. C4's scope is clean and light crunch.
  - **The seed** is 20261150, for the DI order, the walk and the amps. The page order and card ids keep L1a's and L1b's 20261105 (`SEED`), and the page's key records both.
  - **One more verdict on the ear page:** "Too distorted for clean or light crunch", beside believable, odd, a bad DI and not sure. L1b's page folded too distorted into odd, so the two faults could not be told apart. Only "believable amp" passes, as before. This page asks for a verdict, not a ranking, so the rule on ties does not arise.
  - **Answers** are kept in the Artifact's own store (`answers/<build>-part<k>`, as on C1a's page) as well as by Export, so the listener need not send a file.
    - The page shows whether they are saving, and asks for one device.
    - When both are given, the stored copy wins. An Export that differs from it on any id is refused and the ids are named, never merged. That means a different verdict, or an answer the stored copy lacks.
    - Exports alone that differ on an id are refused the same way.
  - **No minimum.** The minimum of 10 units per amp and class protected a cell's centre read. L1c makes no centre read and no training row. So the per-cell counts are only reported, and a short cell does not stop the batch.
  - **No labels ahead of the ear.** No label search runs in L1c: it renders nothing on the plugin.
- **Files.** Records go under `captures3/`, and the pages are `capture-ear-3` and `capture-heavy-3`. The first two manifests are not touched.
- **Renders.**
  - **Plugin renders:** none.
  - **NAM renders:** at most 44 × 9 = 396 of 10.25 s each, all tried in the dry run.
  - **One NAM process beside C2.** The machine's cap of 3 render processes counts Morgan plugin processes, and C2's three shards hold it. One NAM process, on the CPU in `tools/nam-venv`, runs beside them on the 8-core Mac, whose load is about 4.7.
    - It runs with two threads: `OMP_NUM_THREADS`, `VECLIB_MAXIMUM_THREADS` and `OPENBLAS_NUM_THREADS` are set to 2 before Python starts, and `torch.set_num_threads(2)` inside it.
    - C2's rate is checked before and after the walk. The executor reports about 6,600 renders/h.
    - The 0.5 s a render was timed at the default thread count, so expect up to about 10 minutes, plus the class measures. Encoding the page's AAC clips takes a few minutes more.
- **Use.**
  - Batch 3 is C4's source only. Its units never become training rows, and no recipe, threshold, adoption or other choice is made on them.
  - Any label searched on them later is a measurement only, declared with C4.
  - The units stay out of every read before C4. Their DIs are out of W, and their captures out of every model's real rows.
- **Read (zero renders).** Once the gate's answers are in:
  - the verdicts by the tagged and the measured class, and by amp;
  - how many fail as too distorted against odd;
  - the trusted units, by amp, class, creator, band and DI file;
  - the yield against batch 2's, like for like: the share passed on the ear page alone, against batch 2's 49 of 147, of which 14 were bad-DI verdicts on DIs T0 never verified. Batch 2's 32 trusted units come after the lag rule and T0, which L1c lacks, so that row is labelled as not like for like;
  - every bad-DI verdict, here a disagreement with T0, since every DI was verified;
  - the units per DI section and per DI file.
- **Goal check and stop rule.**
  - **Goal check:** L1c serves C4 alone. It gives C4 believable, in-scope units on captures and DI files that no compared model saw, and that were heard on no ranking or preset page.
  - **Stop rule:** one gate page, and a heavy page if any passed unit is firmly driven. No re-draw and no second page to raise the count. L1c ends when the answers are read and the trusted units counted. C4's declaration takes whatever passes, and states its power on that count. Batch 3 is C4's only unheard source: C1a's ear page played N12's 7.
    - At batch 2's 33%, about 15 of the 44 units would pass.
  - **A fourth batch** needs the user's yes. The fetcher found the calibrated clean and low-gain full rigs outside batches 1 to 3 mostly used up.


### L1c's ear answers and the user's DI marks (2026-11-10)

- **The gate page's answers:** 44 of 44 heard. 27 believable amp, 14 too distorted, 2 bad DI and 1 not sure. Stored as `captures3/answers-444ab6963e8b-part1.json`, and read by `capture_labels --batch 3 answers --store`.
- **The user's DI marks, applied per DI file (Amendment, declared now).**
  - The user marked DIs they do not want: tuned too low, or played too metal, for the model's future input.
  - 5 cards carry such a mark: the 2 bad-DI verdicts, plus 3 notes reading "I don't like this DI" on cards answered amp, too distorted and not sure.
  - They sit on 3 DI files:
    - Death Of A Romantic, "The Well", ElecGtr01;
    - Storm Of Particles, ElecGtr07;
    - Renesans, "Less Than Nothing" take 2, GTR 1.
  - The reason is the performance, not the card, so every unit on those 3 files leaves. That includes 9 the user passed as amp.
  - The marks are listed in `captures3/di-marks.json`, with the cards and the user's words, and the gates read that file.
- **No heavy page:** no passed unit is firmly driven.
- **What passes:** 18 units on 10 DI files from 6 songs, 16 clean and 2 crunch. Dark Ride holds 9 of the 18. C4 clusters by DI file, and reports by song beside, since the source is thin.
  - 6 of batch 3's creators also make R-all's rows (C3r, below). C4 reads their units apart.

## C2r and C3r in detail: every trusted real row, by rotation (declared 2026-11-10, before any render or training; ledger `phase_c2r`, `phase_c3r`)

*Amended the same day, before any render or training, after its independent review. All five of its required changes are made: the panel's units, lags and halves; bleed judged per amp track; the DI drops within a set; the deciding pool; and C4's creator overlap. Most of its optional points are made too, noted where they land.*

**Why.** The user asked, 2026-11-10: "why are we even discussing GOAT and BKS? What about the other materials we've gathered? Why not every usable track is used for training and testing?" Then they gave the go: "Go for 3", the plan to train and test on all usable tracks by rotation.

- **Where the rows stand now.** FT2, FTm and C3 fine-tune on GOAT's 214 and BKS's 306 rows only. Three trusted sets sit outside every product model:
  - TONE3000 batch 1's 121 trusted labels, used only in N9 and N10, both undecided;
  - batch 2's 31 (N12), declared "measurement only and never training rows" (F69);
  - the panel's 45, a test set read as a strong hint (5D: effective N 15.4 below its minimum of 20).
- **The fix:** rotation. Every trusted real unit is used for both training and testing. It trains the models of the folds it is not in, and is scored only by the fold model that never saw its DI file, its creator, or its panel band.
- **What stays sealed:**
  - V-real and the reserve stay sealed, as the one final exam that no choice has touched.
  - Batch 3 stays C4's unheard source (L1c): never training rows, never a read set.
  - The NS songs remain W's plugin held set, as before.
- **How it differs from what did not work before.**
  - **Real rows went into the base training once, and it cost the base read.** Here real rows enter only at the fine-tuning step, as in FTm and C3.
  - **N9 and N10 added batch 1 alone,** on `K.space` labels, and read by the knobs. Both came out undecided, not worse: undecided is not failed.
  - **This step instead:**
    - adds three sets at once: 170 rows from 43 capture creators and 6 more bands;
    - labels every control with C2's recipe;
    - reads by the score, against a control trained on the same folds without the new rows.
- **Caveat:** the captures share DI files with GOAT. All of batch 1's 121 use a GOAT DI, and 111 use the DI of a labelled GOAT row. Batch 2's own DI files also straddle its creator folds. Keeping performances apart drops overlapping rows from each fold model (counted below), which shrinks the gain.

### C2r: the labels

- **What C2r is.** Labels, not a measurement: C2's per-record recipe exactly as declared and amended (C2 in detail: C1a's search at budget 200, then C1b's stages A and B, the fresh final, the near-silent guard with its constrained bests, the systematic-miss guard, no effect stage), on the new trusted rows. No training.
- **Records, 170, in three blocks, in this order:**
  1. **`cap1`, 121:** batch 1's trusted labelled units (`capture_labels.search_records()` with a label), one forced amp each as stored. The start is the stored label. That label is search v2's (N2: `K.space`'s dims, 32 to 43 evaluations, like N12's v2 labels), not GOAT's 52-evaluation recipe. C2's recipe continues from it as it does from a GOAT record's. Clustered by DI file; folds are the stored creator folds.
  2. **`n12`, 31:** batch 2's C1a records (`captures2/search-c1a/`), continued to 200 exactly as C2's C1a block (25 at budget 100, 6 subset records that ran to 300 and already hold their 200 incumbent):
     - their stored evaluations are replayed at zero renders, with each setting checked against the stored one;
     - then the evaluations past 100 are rendered;
     - then stages A and B and the fresh final.
     A record refused for an inexact replay keeps its C1b record (`captures2/search-c1b/`) as C3r's input, as C2's C1a block does. The 32nd trusted unit of batch 2, `cap/5pmq8qku9nq#sw50r`, has no C1a record: it is named out with its reason.
  3. **`panel`, 18:** the units 5D searched and read (`panel_lagged_units`: the ear-passed read units with a usable lag), less every unit on an amp track with any measured window above BKS's reamps' maximum bleed (`PANEL_BLEED_MAX_DB`, −18.35 dB).
     - **Why bleed is judged per amp track:** bleed is a property of the mic in the room. A window that never went quiet enough to measure does not have clean bleed, so a track measured above the bound in one window is out in all of them.
     - **Why those units are out:** the trusted-data rule excludes dirty examples. 5D already reported high-bleed units apart and acted on "worse" only without them. A label searched against bleed teaches the bleed.
     - **What leaves:**
       - 22 read units are measured above the bound: The Laminar Flow 20, Little Tybee 1 and Big Troubles 1.
       - 4 more units are unmeasured but sit on The Laminar Flow's ElecGtr01 Mic1 (−18.2 dB) and Mic3 (−18.0 dB) tracks, at 55 s and 105 s.
       - `Jen Hartswick & Nick Cassarino/Novacaine@315.0` has no usable lag: 5D's lag rule held it out, with its judge lag at −171 against the DI-to-track estimate of −52.
     - **What is left:** 18 units on 8 DI files in 6 bands, 11 clean and 7 crunch:
       - The Laminar Flow 4;
       - Jen Hartswick & Nick Cassarino 5;
       - Aimee Norwich 3 (its track at −18.5 dB, just inside the bound);
       - Port St Willow 3;
       - Blue Manic 2;
       - Big Troubles 1.
     - **The halves are 5D's as stored,** dealt over all of `panel_lagged_units`, never re-dealt on the kept set. Re-dealt, one unit's search half would change.
     - **The panel has no stored label,** so each record first runs **step 0**: the stored labels' own recipe, arm A's main stage (`K.space`, 52 evaluations, seed 20261013) from the class's S, with one priming render, on its stored halves and stored lag (`panel/lags/`, phase_5d, S on all three amps). Step 0's best is the start of C2's recipe, its start check against step 0's in-process best.
     - **One forced amp a unit,** balanced within class.
       - The 5 kept units of 5D's ceiling (one per band) keep their ceiling amp: Aimee Norwich sw50r, Port St Willow sw50r, Blue Manic sw50r, Big Troubles pr12, and Jen Hartswick & Nick Cassarino ac20. They count in their class's balance.
       - The other units of each class go in a seeded order (seed 20261151). Each takes the amp with the fewest units in its class so far, ties in `P.AMPS3`'s order.
       - On the 5 ceiling units, step 0 is checked against their stored `panel/ceiling/` records. If that search used this recipe and seed, step 0 must reproduce its best exactly. A mismatch is reported, not refused.
     - **The effect switches are not recorded off by source** (`known_keys` empty, with the reason). The panel's amp tracks are real recordings and may carry an amp's spring or a pedal's delay. C3 masks every effect head on real rows anyway, so this changes no training row.
- **Each record's cluster:**
  - cap1 and n12: the DI file, with the creator stored beside;
  - panel: the DI file (8), with the band stored beside.
- **Order and shards:**
  - blocks in the order above; within a block, by key, round robin over 3 shards, at most 3 render processes;
  - a shard skips records already written and resumes a saved step 1 at step 2;
  - outputs go to `captures/search-c2r/`, `captures2/search-c2r/` and `panel/search-c2r/`.
- **Guards:** C2's, unchanged, plus one for step 0.
  - **Step 0's systematic-miss guard,** as C2b's: a shard stops when 3 of the first 5 panel records it reaches are refused at step 0's start. A refusal means S is not bit-identical to the stored S render and is more than 0.005 off it. Before a resume, refused records are moved aside, never deleted.
  - **The near-silent bound** is min(−57 dBFS, the start's peak) − 0.05 dB. For the panel, the start is step 0's best.
  - **Quiet** is flagged below −50 dBFS and counted.
  - **A shard stops** when 5 of its first 10 records are refused at the start.
  - **The disk guard** is 31 GB.
- **The read (zero renders past the fresh final).** C2's rows, per block and class, record-weighted with the cluster jackknife and band- or creator-weighted beside. Its counts: start kinds, refusals, replay mismatches, constrained bests, fallbacks, quiet, drift, mic changes, left cab off, rooms on, pedals on, gate threshold moved.
  - **The output level is counted, not changed.** The quiet and drift rows report what C2's GOAT audit found: J0 removes level, so 31 of GOAT's 214 labels ended more than 10 dB quieter than their start, 14 of them 20 to 48 dB (corrected by F71; across C2's 520, 72 and 43). The product's loudness step handles output level after prediction (C0's output-gain row). With the output control at +24 dB, 90 of C2's 520 labels still peak below −12 dBFS, and 49 of the stored labels did before C2 (F71). So the step needs a second lever; it is declared before any preset ships.
  - There is no bar: C2r's output is C3r's input.
- **Cost:**
  - **cap1:** at most 268 renders a record, 32,428.
  - **n12:** 25 × 169 + 6 × 67, 4,627.
  - **panel:** 53 more renders a record for step 0, 18 × 321 = 5,778.
  - **In all:** at most about 42,800 renders. At C2's measured 6,600 to 7,100 an hour on 3 processes, that is 6.0 to 6.5 h.
- **When it runs.** Right after C2b, the last job on the render slots tonight. Its launcher waits for C2b's launcher to exit, by its PID, and `_wait_cap` guards the cap. Under the user's rule of 2026-11-10 it launches once its review has passed, and the user is told.

### C3r: training and the read, by rotation

- **What C3r is.** C3's recipe (FTm's, with C3's per-record masks and answer hold) on every trusted real row, trained and read fold by fold.
  - **R-all:** GOAT's and BKS's rows on C2's labels, plus cap1, n12 and the panel on C2r's labels.
  - **R-ctl:** the same folds, drops and validation rows, without the new rows, so R-all − R-ctl is the new rows alone.
- **The rows.**
  - **GOAT's 214 and BKS's 306 take C2's `label`,** with C3's fallbacks: a record with no C2 label takes its source.
  - **The new rows take C2r's `label`:**
    - a cap1 record with none takes its stored label, with `K.space`'s mask;
    - an n12 record with none takes its C1b record, with C1a's space ∪ C1b's stage A and B keys as the mask, as C3 does for C1a's block;
    - a panel record with none takes step 0's best, with `K.space`'s mask, or leaves the rows if step 0 itself fell back.
  - **Masks:** C3's, per record: `K.space`'s keys ∪ C2r's `searched_keys`.
- **The model inputs.**
  - **cap1 and n12:** their built `build-dfix-real` inputs (`--captures`, N6; `--capture-batch 2`, N10).
  - **The panel:** a new `build-dfix-real --panel`. A panel unit reads as a GOAT unit does: 25 pool backings, lent by class, never the unit's own session. CPU, zero renders, built before C3r trains. Each built input's pool check is as for every other set.
- **The folds: 4, as `REAL_FOLDS`.**
  - **GOAT and BKS:** FTm's own (GOAT's stored item folds, BKS's DI pairs, `real_folds`). Their held sets are C3's.
  - **cap1:** the stored creator folds.
  - **n12:** batch 2's stored creator folds, except that a creator in both batches takes batch 1's fold. 4 creators are shared, so a creator never sits on both sides of a fold.
  - **The panel, by band:** the bands are taken largest first, bands of equal size by name. Each goes to the fold with the fewest panel units so far, ties to the lowest fold. That gives:
    - Jen Hartswick & Nick Cassarino (5): fold 0;
    - The Laminar Flow (4): fold 1;
    - Aimee Norwich (3) and Blue Manic (2): fold 2;
    - Port St Willow (3) and Big Troubles (1): fold 3.
    So the folds hold 5, 4, 5 and 4 units. So no fold model sees the panel band it is scored on. That is stricter than 5D's folds, which dealt one band's DIs over all folds.
- **The drops: no shared performance or creator across a fold.**
  - **Model k** (FT_k) trains on the other folds' rows, less every row that shares a DI file or a capture creator with any fold-k unit of any set, its own set included. Within n12 this matters: 6 of its 18 DI files straddle its creator folds.
  - **Inner run k** trains on the folds other than k and j = (k + 1) mod 4, less every row that shares a DI file or a creator with a unit of fold k or j. It validates on fold j's rows, as C3's inner runs do.
  - **R-ctl's drops are R-all's,** so the held and validation sets are identical.
  - **Counted at zero renders on the final folds** (the review's recount, with the panel's 18): FT_k keeps 415 to 507 rows, against C3's 354 to 450.
    - GOAT drops 36, 36, 35 and 30 rows in folds 0 to 3.
    - cap1 drops 34, 46, 30 and 31, all by DI: once n12's shared creators take batch 1's folds, no row is dropped by creator.
    - n12 drops 7, 2, 3 and 7, all by DI.
    - A test pins the within-set DI rule on n12's own folds. The report recounts every drop.
  - **The all-labels pair** trains on every row, with no drops: R-all's product model.
- **Each epoch's mix is FTm's.** Two sources, each cycled to at least 300 rows an epoch as FT does: real amps (BKS + the panel, as `REAL_PER_EPOCH`) and captures (GOAT + cap1 + n12, as `GOAT_PER_EPOCH`). No fold's source passes 300 (fold 3's real amps: 282 + 14 = 296), so R-all and R-ctl take the same number of updates an epoch, and R-all spreads them over more distinct rows.
  - **Within a source, no set is favoured by its place in the list** (the code review). Each set's records are shuffled (seed 20261152 with the arm, fold, run and source), and the sets are interleaved in proportion to their size before cycling. So every record is shown k or k + 1 times an epoch, and each set's showings are within one row of its share of the source.
  - **The cost of this mix** (recounted on the drawn records):
    - **FT_k:** each GOAT row is shown 35 to 40% less often an epoch in R-all than in R-ctl, and each BKS row 5 to 6% less.
    - **Inner runs:** GOAT 27 to 34% less, BKS 4 to 8% less.
    - A GOAT veto may then reflect the mix rather than the rows, and the write-up says so.
- **Validation.** Both arms' inner runs choose E on fold j's rows of all five sets. R-ctl never trains on the new sets' rows, so this leans towards R-ctl: conservative for R-all.
  - *Corrected after the read (F77): it was the opposite. R-ctl stopped early (E 47.3 against R-all's 59.3 and C3's 59.5), which handicapped the control. Where the two arms' E match (fold 3), the new rows read about −0.04.*
- **The recipe is C3's, unchanged** otherwise:
  - W's NS-best state per seed;
  - `train-ft --masked --ft-cap 300`, seeds 20261042 and 20261043;
  - 8 inner runs, 8 FT_k, and the all-labels pair for R-all only (R-ctl's would be C3's rows: it is no candidate);
  - each FT_k takes its own inner run's E, the pair the median of the eight;
  - per-head held losses logged;
  - the answer's hold is C3's adopted configuration, as C3's read sets it.
  - Every run has its own base name (`C3r-all-…`, `C3r-ctl-…`) and records the sha256 of C2's and C2r's records. It refuses until all 520 and all 170 are written, and until C3's adoption record exists.
- **If C3 is shown worse than FTm** (C3's own rule), C3r trains FTm's recipe instead, on each record's `K.space` labels:
  - GOAT and BKS on their stored labels;
  - cap1 on its stored label;
  - n12 on its v2 label;
  - the panel on step 0's best.
  The same folds, drops and read apply, and the write-up names the switch.
- **The read, by the score, as H4a and C3:** each held unit's answer from its fold's FT_k, from the search half, judged on the held half.
  - **Tags:** R-all and R-ctl on every set: BKS (40 units × 3 amps), GOAT (214), cap1 (121), n12 (31), the panel (18).
  - **C3's stored scores** sit beside on BKS, GOAT and n12. That is a product comparison, since C3's folds drop nothing. C3's n12 scores cover one direction only, so n12's R-all − C3 uses that direction.
  - **The reader's input** is each set's existing read input:
    - BKS and GOAT as H4a;
    - n12 as `score_ear h4-*`;
    - cap1 and the panel as GOAT, on variant 0 of their inputs.
- **The rows read, per set and pooled:**
  - **Primary:** R-all − R-ctl, per set and on the deciding pool.
  - **Beside:** R-all − S, R-ctl − S, R-all − C3 (where stored).
  - **Intervals:** the cluster jackknife on the mean of cluster means, as C3's `clustered`: GOAT by item, BKS by DI, cap1 and n12 by creator as N9 and N10, the panel by DI with the band-weighted reading beside. Band- or creator-weighted means beside each.
  - **The deciding pool is BKS, GOAT and the panel, weighted equally** (the mean of the three set means), its interval from the three sets' jackknife variances. Their DI files are disjoint, so the variances are independent.
  - **The five-set pool is reported beside it.** It does not decide: cap1 and n12 lean towards R-all by design, and cap1 shares DI files with GOAT, so independent set variances would make its interval too narrow.
  - **An incomplete read decides nothing:** if BKS, GOAT, the panel or the deciding pool has no interval, the adoption record says so and replaces nothing.
  - **Read apart, counted:**
    - units of the new sets whose DI file is among W's plugin training rows (`score_ear.w_dis()`: 4 n12 units on 2 files). BKS is left out of this split: all 120 of its read units sit on W's DIs, as in every earlier BKS read;
    - H4's real_out units (17 GOAT, 6 BKS): kept in every training row and every main read row, as in C3, with a reading without them beside;
    - cap1 and n12 split by whether the held unit's band or GOAT player trains in its FT_k. Only the panel is folded by band; n12's 9 bands and GOAT's players straddle folds.
- **Adoption: kept unless shown worse.** R-all's all-labels model replaces C3's adopted model, unless R-all − R-ctl has its 90% interval wholly above 0:
  - on the deciding pool; or
  - on BKS, on GOAT, or on the panel (the multi-band real-amp set; small, 18 units on 8 DI files, so a fair veto but not a strong measure).
  - cap1 and n12 are reported but do not decide: R-ctl never saw a capture, so they lean towards R-all.
  - C4 can reverse the decision, through PR #422's conflict rule.
  - No bar on size: the effect size is reported. A small gain sets priority, never inclusion.
- **What C3r does not do, and stays open in C0:**
  - **Amp choice on the new rows.** C2b's recipe on each new unit's two other amps, at about 170 × 2 × 53 ≈ 18,000 renders.
  - **The amp head on them.** C3b trains the amp head on GOAT and BKS. Its combination with C3r is declared after C3b's read.
  - **The effects:** as C3, masked.
- **Stop rule.** One label run, one training of two arms and one read. No tuning loop on the read sets: they choose adoption only.
- **What it changes downstream.**
  - **C4** hears the model adopted when C4 is built.
    - **C4's source on the capture side.** By C3r's own creator rule, R-all has already seen part of it: 6 of batch 3's 22 creators make R-all's new rows (amalgamaudio, claybennett, rxguitar, tone3000, danieljdtaylor04, lorenzobona), and 17 of its 44 captures are by them.
    - FT2 and S never trained on a capture, so this edge goes one way. If R-all is adopted, C4 reads those captures' units apart by whether their creator trains in the adopted model, and states the split.
    - The DI side is clean: none of n12's 18 DI files is among L1c's 21.
  - **C5's comparator** becomes the adopted model. C5 is restated on C3r's rows before it trains. N12 is then a rotation set, so C5 reads it fold-wise, not as an unheard pool.
  - **The panel** is no longer a test of unseen bands for any later step, since later models train on it. This is its third counted read (phase_5d_panel_reads).
  - **N12's "measurement only" (F69) is lifted** in C3r's loader, explicitly, citing `phase_c3r`. The check is not dropped.
  - **The bands still unseen** by any product model after C3r: V-real's, the NS songs', and among the reserve's held bands Dahka Band, Guitar-TECHS P3, Little Tybee and Sonnet & Alcohol. The Laminar Flow's high-bleed tracks belong to a band that now trains.
  - **Open, a read closer to the goal:** the panel scored on each unit's own session mix. BKS's variant 0 is its own song's backing, but the panel's own sessions are not in the stem store, so it reads on pool backings only.
- **Cost:**
  - **Training:** 34 runs, two arms of C3's 18 less R-ctl's pair, about 2.3 to 4.6 h of MPS at C3's measured 1.2 to 2.3 h an arm. It runs beside the render slots.
  - **The read:** every set is answered on both halves, as BKS and GOAT already are. That is 505 units (GOAT's 215 include its one read-only unit, as in C3), so 1,010 answers × 2 renders × 2 arms ≈ 4,040 renders, about 35 min.
  - **The panel's input build:** zero renders.


### C2r and C3r, Amendment 1 (2026-11-10, before any C2r render): the DI scope

- **Why.** On batch 3's ear page the user marked DIs "way too low (in frequency, not volume)" or played "too metal (though not necessarily too distorted)", because they "don't fit the model future input and might hurt its accuracy". Asked whether the same check should run on the DIs C3r trains on, they chose the library recordings: n12's and the panel's. GOAT's dataset DIs (and so cap1's) and BKS's are not checked.
- **No measure stands in for the ear.** At zero renders, pYIN's low pitch percentiles and the spectral centroid or low-band share of batch 3's 18 DI files did not separate the 3 the user marked from the rest. So no threshold is drawn.
- **The page.** `di-scope`, build f75f017f9d66.
  - One card per library DI file: n12's 18 and the panel's 8.
  - Each card plays the DI alone: a 10 s window from the first unit on that file, by key, levelled as the scope page levels its clips.
  - The cards are in a seeded order (seed 20261153), and the page names no source.
  - The answers are Keep, "Drop: too low or too metal" and Not sure. Only Keep stays in, as on the scope page.
  - The answers are stored in the artifact's `answers/<build>` and read into `di-scope/verdicts.json`.
- **The rule.** A DI file not kept takes every unit on it out of C2r's records, C3r's rows and every read.
  - C2r skips such a record at zero renders, writing it as `scope_out`, when the verdicts exist by the time its shard reaches it. The n12 and panel blocks come after cap1's 121.
  - If the verdicts are not there yet, the record is labelled anyway, and C3r drops it.
  - C3r's training refuses until the verdicts hold all 26 answers.
  - The folds stay as declared, with no re-deal. The drops only remove units, and the report counts them.
  - **The panel decides only with at least 3 DI files left** (declared before any answer, after the review). The panel clusters by DI file, so with 1 file it has no interval, and with 2 its jackknife has 1 degree of freedom. With fewer than 3, the deciding pool is BKS and GOAT, and the panel is reported beside.
  - **A changed verdict is refused, not absorbed.**
    - `di_scope answers` refuses to overwrite an answer already stored with a different one. A later sitting may only add answers.
    - C3r refuses if a `scope_out` record's DI is kept by the final verdicts. Such a record needs its label: it is moved aside and its shard resumed.
  - **A verdicts file for another build** makes the waiting launcher fail with a message. It does not wait for ever.
- **Cost.** Zero renders. At most it saves the renders of the records it drops.
- **The amp-track version of the page (2026-11-11, the user's ask, after 2 of 26 answers).** The user asked: "add the amp track also so I could compare the DI and make sure its not processed".
  - **The same 26 cards, ids and build** (f75f017f9d66), so the 2 answers already stored carry over. `key.json` is untouched; the page and its key are `di-scope/page-amp.html` and `amp-key.json` (`di_scope page-amp`). The DI clips are byte-identical to the first version's.
  - **Each DI has the amp track its own session recorded for the same part,** at the same moment, levelled alike, with an instant switch. Each card starts on the DI.
    - n12: the session's track named for the part (`SESSION_AMP`, 15 of 18). Dark Ride's 3 DI files have no amp track, and their cards say so.
    - The panel: each unit's own amp track (8 of 8).
  - **Checked at zero renders, and recounted by the review:**
    - All 23 amp clips cover the DI's 10 s exactly.
    - **By coherence (80 to 1000 Hz, best of ±60 ms), 19 pairs are the same performance** (0.23 to 0.97). 4 are not (0.006 to 0.032), so the amp track there is another take or a double: The Long Wait's `10_ElecGtr1DI`, Cnoc An Tursa's `32_ElecGtr5DI` and `35_ElecGtr6D`, and Renesans's `GTR 1 DI_TDP-1`.
    - Those 4 cards say so, and that their amp track can't show whether the DI is processed. Neither stored answer is on them.
    - Heavy gain doesn't explain the low readings. Through a two-stage clipper at drive 3000, these DIs still read 0.31 or more against themselves. Onsets that line up show only that the rhythm lines up, which a tight double also does.
  - **A fourth answer, "Drop: processed".** Like every answer but Keep, it drops the DI file. Read the answers with `di_scope answers` from this version on, since older code refuses the new answer. The waiting launchers' `ready` and `dropped_dis` only count answers and non-keeps, so they need no change.

### C2r, Amendment 2 (2026-11-11, before any C2r render): the search on 5 render processes

- **Why.** The user asked whether the chain could go faster, and said "Yes, try 5" to running C2r's search on 5 render processes instead of 3.
  - The Mac has 6 performance cores. At 3 render processes it ran at a load of about 4 (12:32, after Chrome closed), and each render server took 0.11 to 0.15 GB.
  - At C2b's 6,750 renders an hour, C2r's at most 38,000 renders (after the DI scope) take about 5.7 h. If the rate scales with the processes, 5 take about 3.5 to 4 h.
- **What changes.** Only how the work is split:
  - The launcher runs `C2R_SHARDS` shards, 5 by default, each `--shard k/5 --cap 5`.
  - Two waits count the other render processes, and both take the `--cap` a shard is given (1 to 5) in its own process only:
    - `_wait_cap`, once at a shard's start, instead of `local_objective.CAP` (3);
    - `direct_stems.wait_render_slot`, at every new renderer, which counts both the Python render jobs and the render servers. Its cap is now read at call time, and the shard sets `direct_stems.RENDER_CAP`. Without this, the 5 shards would wait for ever at their first renderer, as the review found.
  - C2's own searches and every other job keep 3.
  - Nothing in a record's recipe changes. Each record runs in its own primed process, with its own fixed seeds (20261123, 20261125, 20261126 and step 0's 20261013), so its label does not depend on which shard runs it.
  - The guards stay per shard: the systematic miss (5 of a shard's first 10 refused) and step 0's (3 of its first 5 panel records). With the panel's 12 searched records over 5 shards, some shard still holds 3 or more, so step 0's guard still fires on a full miss. It is weaker on a partial miss.
  - A relaunch after a stop skips the draw once `c2r/records.json` exists, so a resume writes to the same `c2r.log`. The launchers waiting on that log's last line (C3r's training, C3i's read) are unchanged.
- **The check, declared before the run.**
  - **The measure.** A shard's log prints its renders so far once per finished record, with no time. So for each shard, take its renders at its last finished record over the time from the launcher's "search on 5 shards" line to that record's output `time`. Sum this over the shards.
  - **When.** Read it once every shard has finished at least 2 records that rendered (the 25 `scope_out` records take none), and at least 20 minutes in.
  - The reference is 3 processes' measured rate: C2b's 6,751 renders an hour after Chrome closed.
  - **If the 5 shards don't beat it by at least 20%** (8,100 renders an hour), the executor stops the launcher first, then its 5 search processes, by the PIDs recorded in `c2r-pids.txt`. The launcher rotates that file at each start. C2r then relaunches with `C2R_SHARDS=3`, and the shards resume. The launcher goes first because a search killed first would write FAILED, and C3r's training and C3i's read stop on that line.
  - A stop loses at most the records in progress: 5 records, at most about 1,600 renders (a panel record with step 0 takes up to about 320).
  - Otherwise it runs to the end on 5.
- **Not changed:** the 3-process cap for every other job; one MPS job at a time; the disk guard (31 GB); `setopt no_bg_nice`.
- **Cost.** Zero extra renders.

## C5: the heavy clean-up re-tested on the full-control model
- **What F68 said, and what has changed.** F68 closed the clean-up with "This clean-up is not reopened." Its verdict on the `K.space` model stands.
  - The user asked, 2026-11-09, whether it should be re-run after these steps.
  - C5 is a new test on a changed premise: a model with a different head layout, learning every control.
- **Why it could differ.** W's plugin rows carry exact drawn labels, so heavy plugin rows can't teach wrong values. Their risk is distribution and scope, as in H4. Label noise comes from J0's searches on heavy real recordings, now for every control. That is H4's real-only arm, so C5 keeps all three arms.
- **What it is.**
  - C3's recipe, trained with H4's pinned exclusions (sha256 cc7b9ab9…cb36f2): full, gentle and real only. No new line and no new listening.
  - It is compared against C3's adopted model.
  - **First, at zero renders:** for each new family, count what each cut removes, both W rows with that family on and real labels with it on. An arm whose cut removes little of the new families goes back to the user before training.
- **The read.** The score as in H4a, then one blind page. Ranks allow ties, and the decision pairs repeat, so a page that can't decide the pair shows it.
- **The rules.**
  - **Adoption** goes through PR #422's conflict rule.
  - **No arm better by ear:** the clean-up closes again. If the page is undecided, closing it is a decision on cost, and the write-up says so.
- **The conditions.** C5 runs only if C3 is adopted. Its comparator is C3's adopted model. It reads on N12's unheard pool only while N12 stays out of training.
- **Cost:** about 4.3 h of MPS for three arms, as in H4, plus its reads.

## Caveats
- **The search half flatters the search.** The held half is the read.
- **Search order.** The core knobs re-tune with the pedals, so a pedal's gain can come back as amp-knob gain. The ablations bound that.
- **A short search.** At 100 evaluations over 37 to 42 dims, the search makes about 1.5 sweeps. So the primary is a lower bound on what these controls are worth, and the subset's 300-evaluation rows bound how loose it is.
- **The scores are J0's.** F44: J0 weighs treble and drive above the ear. C4 is the ear check.
- **N12's labels are v2's,** a different search from BKS's main stage. C1a continues from each record's stored label either way.
