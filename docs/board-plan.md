# The board: build it (T1) and put the first two entries on it (T2)

**Declared 2026-11-29** (ledger `board` `phase_board`). Nothing is built, rendered or heard yet. This is the git twin
of the planner's plan (handover, sha256 `309ffeb637bc`…), with its independent review's seven binding amendments
applied (listed at the end). The public repo holds titles and 12-hex tags only: no audio, paths, presets, settings
values or part keys (a test greps this file). Code: `learn/board.py` (U0, the core), tests `tests/test_board.py`.

**T3 (brd-model) is declared at the end** (2026-11-30, ledger `phase_board_model`):
[T3: brd-model on the board](#t3-brd-model-on-the-board-declared-2026-11-30).

## The gate, answered

1. **Board entry.** This builds the board and puts two entries on it. **brd-now** is today's product output on every
   board song. **brd-ceil** is the true-DI search preset on the self-built songs only. brd-ceil is a ceiling and a
   check of the board, never a product candidate.
2. **Product change.** None directly. brd-now becomes the baseline every later entry must be heard above. brd-ceil
   tells us whether a preset that is better by the score is heard as closer in the song's context, which no page has
   shown.
3. **Cheapest.** Every step reuses existing code: the ladder's units, lenders and mix, the from-scratch search, the
   exam's headless `generate` runner, the ladder ear page's player and read. About 4,380 plugin renders, of which the
   search is about 4,200 (36 to 39 minutes at the measured rate). No separation on day one.
4. **Next.** `BRD_TABLE` (section 4) decides: brd-ceil heard above brd-now, then T3 (brd-model) and T4 (brd-search)
   run against brd-now; not known by ear, then the effect size, its interval and the power, the guitar-alone page,
   and the user chooses a fresh draw for more songs or a change of material; heard below, a fault: stop and audit.
5. **End to end.** Yes for brd-now: song file to one preset, heard against the song. brd-ceil is end to end except
   for the one thing that makes it a ceiling: it is given the true DI.

**Names.** E0 to E3 and B0 to B3 already mean other things in `docs/`, so entries are `brd-*` and every ledger key
starts `phase_board`. The planner's 47 from-scratch parts are not used: their truth is a real amp track, not a known
preset; they are the most reused parts in the project; and T4's search was developed on them.

---

# Human-readable part

## Goal

A fixed, reusable measure of the product's one job: a song file in, one preset out, judged by ear against the song.
After this plan:
- The board exists in the data root: about 20 songs, sealed, with sha256 manifests.
- brd-now holds one preset per board song; brd-ceil holds one per self-built song.
- One listening read says whether a better preset is heard in context, and by how much.
- Any later entry is added and read with four commands, the same way.

## How this differs from the read that had no power

The real-song exam's ear page (2026-11-17) missed its own control: the stored label against research went 5/2/2 on
9 units, at a score gap of −0.305. The board's first read differs on purpose:

| | The exam's page | The board's first page |
|---|---|---|
| Units | 9, in 7 bands | 12 songs |
| A card | 4 presets ranked | 2 presets ranked |
| Clip | about 4.5 s, looping | about 10 s, looping |
| Playback | a phone | headphones asked for, and what was used is recorded |
| The control's true gap | a real amp track; the label is the plugin's best fit, not the truth | the target is a plugin render of a known preset, so the ceiling can come close to exact |
| Power | computed after the miss (about 38% for a 75% preference) | simulated before, with the same reading rule (section 1) |

One thing is harder: the board plays in the song's context, and the only earlier in-mix pages (effects, 2026-10-30)
were not heard. That is the plan's main risk, and `BRD-not-heard` is its declared branch.

## Design

### 1. The song set

Two kinds of song, about 20 in all.

**Self-built songs: 12 kept, 16 drawn (4 spares).** Each is one stored ladder unit turned into a known-truth song:
- **The guitar.** The unit's true DI section (10 s), levelled as every DI is, rendered through a **true preset**.
- **The true preset.** A stored search label (the C2 and C2r outputs) from *another* unit of the same class, from a
  different DI file and a different band or player. The tone is one the plugin can reach and a real amp once had,
  and no unit meets its own label.
- **The backing.** The unit's stored lender, mixed by the ladder's lender mix with the target 3 dB under everything
  else and no other guitar (the construction of `xlnoG@-3`). The lender mix itself can't run any more: it reads each
  lender's own renders from D_CC's recipe audio, which a cleanup on 2026-11-23 removed. The no-other-guitar mix never
  plays those renders, so the build rebuilds it from what is on disk with the lender mix's own steps: the session's
  stems, the ladder build's stored gains and guitar gain, and the lender's mastering draw. **The ladder check**
  (`board_build ladder-check`, zero renders) puts each drawn unit's own amp track through those parts. It must give
  the ladder's stored mix of that unit, sha256 for sha256. In a zero-render probe on 2026-11-29 it did, on all 16
  drawn units. A miss stops the build.
- **The song file.** The mastered stereo mix, 10 s. This is what an entry receives.

**Which stored units qualify** (`board_draw`, every filter counted by name, none ever relaxed):
- Sets GOAT, BKS and the panel (`cap1` and `n12` are captures, left out).
- Clean, or crunch at or under its set's median drive (the panel by its keep). No heavy part.
- Both halves active at 0.8 or more.
- The DI heard Keep on a scope page where one asked.
- Out: Silent Waves and Drowning; every unit on a sealed list, by name: the ladder ear check's sitting 2, route 3's
  fresh draw, V-real, the reserve, NS.
- The unit's stored lender: no drawn vocals and not a catalogue-metal band (an unknown flag is out). No two songs
  share a lender section; the songs spread over lender sessions as evenly as the pool allows (the spread is
  printed).
- Spread: 6 clean and 6 crunch kept, 2 and 2 spares; the kept songs' true-preset amps 4, 4 and 4; one song a DI file;
  no lender section or label twice. These hold over all 16, so a spare can replace a dropped song of its class.
- **The session-or-player limit** was decided by the orchestrator as a technical call, 2026-11-29:
  - The 12 kept: at most 2 songs from one session or player, as declared.
  - All 16 drawn: at most 3.
  - The seal promotes a Keep spare only if the final 12 still meet every limit, with this cap at 3. Otherwise it
    refuses and reports to the orchestrator.
  - If this hybrid could not fill, the draw would take at most 3 a group for kept and spares alike, and say so.
  - Why: the inventory found the eligible pool's capacity at exactly 12 songs under 2 a group, with all 16 counted.
    So no spare could exist, and a drop from a small group could never be refilled.
  - The hybrid fills; the draw records the rule it used.
- If the draw falls short it stops and prints the counts.
- **Known limits of the self-built pool** (the inventory of 2026-11-29):
  - 77 eligible units come from only 7 sessions or players, and one GOAT player holds most of them. At 2 a group the
    capacity is about 12, so the 12 kept are close to forced.
  - A fresh confirm draw (rule 4 below) will need new DI material.
  - The backings come from only 3 lender sessions.

**Real songs: R1's seven (the user's yes, 2026-11-29), plus up to five the user downloads.**

| Song | Class (research's, some are guesses) | Part |
|---|---|---|
| Autumn Leaves (Eric Clapton) | clean | outro lead |
| How Long (Eagles) | clean | main part |
| Long Road Out of Eden (Eagles) | clean | solo |
| Cut It Out (Gary Moore) | crunch | main part |
| Frail Grasp on the Big Picture (Eagles) | crunch | solo |
| Hotel California (Eagles) | crunch | outro section |
| Still Got the Blues (Gary Moore) | crunch | solo 1 |

- Each song's part span and its 10-s excerpt are R1's stored ones (the user's picks of 2026-11-14). They become board
  definition, fixed.
- **Hotel California has two lead guitars** (the user, 2026-11-29). They are kept explicitly distinct in research,
  separation and cards: each is its own part, with its own record, tag and card, never merged. The board's schema
  requires a `guitar` field naming the player or lead on any song with more than one lead, and refuses a record that
  names two.
- Hotel California's 40-s cut is gone from disk; the build re-derives the excerpt from the full file and checks it
  against R1's stored window (correlation 0.999, the exam's rule). A miss stops, to the user.
- The user also makes Moises stems for the real songs: a development aid only (cards and carriers). No entry sees
  them.
- Three artists are too few: four of seven songs are one band. That is why downloads matter.
- The real-song carrier path is deferred to the first read that plays real songs (amendment 5). Real-song brd-now runs
  proceed. Nothing on day one's path waits on downloads or stems.

**What is not spent.** Route 3's fresh parts, V-real, the reserve, NS and sitting 2 are untouched. R1's seven songs
are used on the user's yes; that retires R1's unread page.

**Why 12 and about 20.** The read's power, simulated with the declared reading rule (200,000 draws; recomputed by
`board.power_table`, the test holding it within 0.02):

| True share preferring the better preset (each range: no ties, then 20% ties) | 12 songs | 20 songs | 24 songs |
|---|---|---|---|
| 0.90 | 0.97 to 1.00 | 1.00 | 1.00 |
| 0.80 | 0.79 to 0.85 | 0.91 to 0.96 | 0.91 to 0.98 |
| 0.75 | 0.65 to 0.69 | 0.79 to 0.85 | 0.77 to 0.91 |
| 0.50 (no preference; no ties, then 50% ties): false "heard" | 0.05 to 0.07 | 0.05 to 0.06 | 0.03 to 0.05 |

- Twelve self-built songs find a clear ceiling (0.90) 97% of the time. That is the day-one question.
- About 20 songs find a 0.80 share 9 times in 10. That is a later entry's question. At 16 songs it is 0.80 to 0.92,
  so the real half is needed for it.

**How the board resists being overfit.** Four plain rules, no held-back songs:
1. **An entry sees only the song.** Its inputs come from one function, `entry_inputs`: the song file, the part span
   and, for a real song, the title, artist, part and guitar; for a self-built song, the class line a user would give.
   The truth (the true preset, the true DI, the true guitar) and the carriers are the board's own, read only by its
   render and score steps.
2. **Frozen before it runs.** An entry's code commit and its presets' hash go into the ledger before any board
   render. A rerun is a new entry with a new name; an entry is never overwritten.
3. **No tuning on board songs.** Methods are developed elsewhere. Every page built and read is appended to the
   board's reads log.
4. **The self-built half can be redrawn.** The draw is a seeded recipe. A fresh draw is the confirm set before any
   default flip. A newly downloaded real song joins as "fresh" and its first read is reported apart.

The board is versioned: songs may be added, never changed. Every read is paired per song, so earlier reads stay
valid.

**Known limits of the set (stated, not solved here):**
- The adopted model was trained on these units' DIs, and on backings from the same lender sessions, so on self-built
  songs brd-model plays at home. Each song carries a `seen_by` record: the stored models and labels that saw its DI,
  its lender session, its true preset's label source (amendment 6) and its carrier's recipe (amendment 5). Reads
  report self-built and real apart, and an entry that rebuilds a DI the way a song's carrier was made is flagged on
  that song (`carrier_flags`).
- Self-built truths are dry. T5 (effects) will need songs whose truth has an effect; they are added as a version bump.
- A self-built song is exactly 10 s. The model's script wants a part of 10 s clear of the file's ends, so T3 must pass
  `--start 0`.

### 2. brd-now, exactly

**brd-now is one headless run of the `generate` skill at its defaults per song,** by the real-song exam's audited
runner (model `claude-opus-5-5`):
- a fresh root outside the repo and the data root, holding a copy of the plugin at the run's commit, a copy of the
  routing study's venv and one neutral folder per song;
- the exam's prompt, word for word: the song, the artist, the file, the part's start and end, "use the generate
  skill", no listening page, no install, write the preset and the choices to the run's folder;
- the run cannot read the repo, the data root or any earlier research; the transcript audit refuses a run that tried;
- the entry is the main preset the run names, not the second starting point;
- one run a song. A run that fails the audit is re-run once in a fresh folder (the exam's rule). Nothing is picked
  among runs.

**Reproducible means:** the plugin commit and version, the model id, the prompt's hash, the transcript, the result
and the preset's hash are stored, and the collect step replays the recorded `apply_spec.py` command and checks it
writes the same preset. The stored preset is brd-now from then on.

**On a self-built song there is nothing to research.** brd-now there is the same run with a made-up neutral title and
one added line answering the one question the skill asks when nothing documents the part: "the part is clean" or
"the part is clearly driven, not heavy" (the true preset's class, recorded). The run then does what the product does
with no sources: the class's dry starting preset on an amp of its choosing. A made-up title could match a real track,
so the audit flags any research source cited for a self-built song, and that song's run is redone once under a new
made-up title (amendment 6).

### 3. How candidates are heard

Every card plays **Song** (the excerpt) and lettered candidates. A candidate is the same excerpt with the guitar
replaced by the candidate preset's render. Everything is mono at 48 kHz; each clip is levelled to −23 LUFS; all loop
together and switch instantly.

**Self-built songs: the true DI carries every entry.**
- The candidate preset is rendered fresh and primed through the song's true DI.
- It is levelled to the truth guitar's loudness and placed with the stored pan, gains and mastering draw. The backing,
  the gains and the compressor's draw are fixed at build time.
- Check at build: placing the truth render reproduces the song's own mid, hash for hash.
- No confound: only the preset differs.

**Real songs: deferred** (amendment 5) to the first read that plays them (T3's). The plan's design for them (a
rebuilt DI as the one stored carrier per song, the excerpt minus the separated guitar as the backing, and the four
stated confounds) is re-planned then. The schema already holds a `carrier` field and the `seen_by` carrier recipe.

**brd-ceil** exists only where the true DI does. Per self-built song it is `scratch_search.run_part`, unchanged: C2's
label search (200 evaluations, then the rooms and mic stages, about 263 renders) from Cen, with the true DI as the dry
guitar, **against the song's true guitar track** with everything outside half A set to zeros (amendment 3). It runs on
the true preset's amp and class: a ceiling may know the amp. If brd-ceil is then not heard, context or power is the
cause, not separation error.

### 4. The read

Declared before any page is built. It is the ladder ear check's read, unchanged, with songs as the units.

- **A card:** Song, and 2 letters. Rank the letters, 1 closest to the Song; the same rank for any that can't be told
  apart. Closeness of each to the Song on four steps (optional). "Can't judge this one" and a note. Answers are saved
  in the page's db, with Export. This is the regular layout.
- **Blind:** letters shuffled per card from a recorded seed (20262102); the key is sealed (its hash committed) before
  the page is published. Card headings are "Song 1", "Song 2".
- **Repeats:** 2 a page (one clean, one crunch), at least 4 cards after the first hearing. They measure the listener
  and are not counted.
- **The numbers, per pair "first over second", first hearings only, one song one vote** (`board.read_rows`):
  - above / tied / below;
  - the share preferring the first, a tie counting half, with its 90% delete-one-song jackknife t interval;
  - the mean closeness gap on 0 to 3 with the same interval;
  - the one-sided sign test on untied cards, reported.
- **The reading:** "heard above" when the share's interval lies wholly above 0.5, "heard below" when wholly under,
  else "not known by ear". This is the meaning of "heard". No other bar.
- **Beside, never deciding:** self-built and real apart; clean and crunch apart; real songs also with artists as the
  clusters; self-built songs split by their lender session (only 3 serve the board; the orchestrator, 2026-11-29);
  the repeats' agreement; what the listener played it on.
- **The score beside, self-built only:** J0 through the true DI against the true guitar, as ln(d_first / d_second)
  with its interval; how often the ear and the score agree on untied cards, split at gaps of 0.05 and 0.15; the knob
  distance to the true preset. An interval inside ±0.05 reads "not readable by the score". Half A is in-sample for
  brd-ceil (its search heard it), so halves are reported apart.
- **A page is read** with at least 85% of its first hearings answered (R1's `min_read`: 11 of 12), once.
- **The listening rules, applied:** the regular card layout; clean and crunch only, the guitar exposed, a complete
  backing with no vocals, headphones asked for; ties by shared rank; a layout confound is a caveat on the read, never
  a reason to void the sitting; no action rests on a score gap under 0.05.
- **The board's "current best" changes** only when a new entry is heard above it. "Not known by ear" leaves it, with
  the effect size and what the read could have found.

**Day one's coded outcomes** (`BRD_TABLE`; the pair is brd-ceil over brd-now; page 1 has 2 letters). The guard
(`table_problems`) proves that every reachable (page read?, reading) pair hits exactly one cell, and fails when a cell
is removed. brd-ceil is a ceiling, never a product candidate, so **brd-now stays the current best in every cell**.

| Code | When | What follows |
|---|---|---|
| `BRD-void` | the page has under 85% of its first hearings answered | the page is not read; finish it |
| `BRD-inverted` | brd-ceil heard below brd-now | stop; audit the clips and the score. Nothing proceeds |
| `BRD-not-heard` | not known by ear | report the share, its 90% interval and the simulated power at the interval's upper end; then build the guitar-alone page (zero renders); to the user with the options: a fresh draw for more songs, or a change of material. Never "failed" |
| `BRD-heard` | brd-ceil heard above brd-now | T3 (brd-model) and T4 (brd-search) run against brd-now |

A second, real-path page is re-planned only if a later read hears the self-built half and leaves the real half not
known by ear (amendment 2).

### 5. Storage and adding an entry

The board lives in the data root, outside git: `board.json` (the songs), `draw.json` (the self-built draw and spares,
private), a sha256 manifest over the songs and the truth, one folder per song, one truth folder per self-built song
(read only by the render and score steps), one folder per entry (`entry.json`, one preset per song, clips, scores) and
one per read (the sealed key, the page, the answers, the read), and an append-only reads log. The exact file names,
the path helpers and every schema are in `learn/board.py`'s module docstring.

- A tag is the first 12 hex of sha256("seed|song"). A real song's key names its artist, title, part and guitar, so
  two leads of one song get two tags. Git holds tags, real songs' titles, counts and hashes.
- The board joins the protect-in-cleanup list, with the lender sessions and sections it reads.

**Adding a later entry, the same way every time** (U4 and U6 build these):
```
$MAIN -m learn.board add-entry NAME --from DIR --about "..." --commit SHA    # one preset a song; hashed; never overwritten
$MAIN -u -m learn.board render NAME --shard k/3                              # through each song's stored carrier; scores self-built
$MAIN -m learn.board page --read ID --first NAME --second BEST              # zero renders; key sealed
$MAIN -m learn.board read --read ID --answers FILE                          # the rows, once; the reads log
```

## Phases, each with its check

| # | Phase | Renders | Verify before moving on |
|---|---|---|---|
| A | Declaration: code, tests, ledger phases, `BRD_TABLE`, the read (U0, done 2026-11-29) | 0 | Tests pass; the table guard passes and fails on a removed cell |
| B | Inventory and draw | 0 | 16 units drawn; zero overlap with every sealed list printed; `draw.json`'s hash committed (`phase_board_draw`) |
| C | Build: truth renders, mixes; real excerpts | 32 | Placing the truth reproduces each mix by hash; each real song's stored window equals the excerpt re-read from its file; Hotel California's excerpt matches R1's |
| D | brd-now: headless runs on all songs | 0 | Every run passes the transcript audit; each replayed command writes the same preset; presets hashed (`phase_board_now`) |
| E | brd-ceil search on all 16, against the true guitar | about 4,240 | Each start value within 0.005 of its reference; no refusal unexplained; answers hashed before any score (`phase_board_ceil`) |
| F | Scope page (one tap a card, self-built only), then the seal | about 32 | The user's answers stored; only Keep stays; spares fill drops; `board.json` and the manifest hashed (`phase_board_seal`) |
| G | Scores and cards; page 1; its read | about 72 | The truth re-rendered scores under 1% of Cen's distance on every song; every clip within 0.5 LU after levelling; key sealed before publishing (`phase_board_day1_key`) |
| H | By `BRD_TABLE`: on `BRD-not-heard`, the guitar-alone page | 0 | As G; `phase_board_day1_outcome` |
| I | Result audit; the north star's board table; one PR | 0 | An independent recompute of the read from the raw answers and the key |

Phases C, D and E run back to back. Phase F is the first thing the user hears. The render counts after the cuts are
recomputed from the planner's (the half-way preset's 24 and page 2's 48 gone; the scope clips self-built only).

## Dependencies and risks

- **Disk.** The plan writes about 1.5 GB; the per-song disk guard (31 GB then; 15 GB since 2026-12-01, the user: an operational stop only) protects the rest. Freeing the idle scratch
  worktrees first is advised, not required (amendment 7).
- **In-context hearing.** The only earlier in-mix pages were not heard. If page 1 is not heard, the guitar-alone page
  tells masking from "no audible gap", and the user chooses the next change.
- **brd-now is a language-model run.** It costs agent credits (up to 28 runs: 16 self-built, 7 real, up to 5 downloads;
  the exam measured 1.7 to 2.6 minutes each) and does not repeat exactly. The exam's first runner check failed at sign-in.
- **Clips fetched by the player** inside the artifact viewer are untested. A two-card page of test tones is published
  privately first; if fetching fails, the clips go inline (about 7 MB, under the 16-MB page limit).
- **Route 3's guard pins files** on its branch. Board code imports them and edits none.
- **The level measure's known clip fault** (DIs up to 7 dB off the average) is carried as it is, so board scores
  match every stored score.
- **One listener.** Repeats measure consistency; nothing more is claimed.
- **The mix puts the target 3 dB under everything else** while the listening rule asks for the guitar exposed; the
  scope page's "guitar buried" drop is the guard, and its drop rate is watched.

## Done test

1. `$MAIN -m learn.board verify` passes: `board.json` sealed, at least 12 self-built songs, every file's hash matching
   (amendment 7; the real half is counted on the user's yes).
2. brd-now's folder holds a preset for every song and brd-ceil's one for every self-built song; both hashed in the
   ledger before their renders.
3. Day one's read exists with a `BRD` code, and the guitar-alone page's read where the table calls for it.
4. The north star's board table shows brd-now as the current best and brd-ceil's row with its effect sizes.
5. A made-up third entry goes through `add-entry`, `render` (stubbed), `page` and `read` in the tests.

---

# Implementation part

For implementer subagents (Opus, high), in worktrees on one branch, `board` (cut from the route-3 branch so route 3's
sealed record rides in the same milestone PR). Seals are commits pushed to `origin/board`; one PR at the milestone,
which also carries T6's housekeeping.

**Conventions for every unit**
- New files only. Import, never edit, any file in `route_guard.PIN_FILES`. `real_song_exam.py` is not pinned: U3 adds
  a `root=` keyword to its research helpers, defaults unchanged, its tests still passing.
- Seeds: 20262101 (the draw and the tags), 20262102 (pages), 20262103 (simulation).
- Tests that touch numpy or scipy use `pytest.importorskip`. Test keys are plainly made up.
- Renders: at most 3 processes on the machine, the disk guard before every song, launched with `setopt no_bg_nice`
  and `caffeinate`, PIDs recorded at launch. Every run over 10 minutes is watched by the executor.
- Guarded commands refuse unless the file's sha256 is the ledger's on `origin/board` (`board.seal_refusal`,
  `require_seal`).

**Ledger** (`test_id: "board"`, append-only): `phase_board` (the declaration), `phase_board_draw`,
`phase_board_now`, `phase_board_ceil`, `phase_board_seal`, `phase_board_day1_key`, `phase_board_day1_outcome`.
Later: `phase_board_entry_<name>`, `phase_board_read_<id>`.

**The shared API** is written down in `learn/board.py`'s module docstring: the names, keys and seeds; the path
helpers; the schemas of `board.json`, `draw.json` (and the draw's inputs), `entry.json`, `key.json` and the reads
log's rows; `entry_inputs`; and the read's card format. Later units add to it and never change it.

### U0. Core and declaration (done 2026-11-29)

- **Files:** `learn/board.py`, `tests/test_board.py`, `docs/board-plan.md`, `docs/dev-test-ledger.json`,
  `docs/DOCS-INDEX.md`, `docs/ROADMAP.md` (its top reset to the board).
- **Built (pure):** `tag`, `real_key`, the path helpers, `manifest`, `write_manifest` and `verify`, `seal_refusal`
  and `require_seal`, `board_problems` (the schema, one guitar a part), `entry_inputs`, the draw rule
  (`board_draw(pool, labels, lends, seed)` with every filter and limit of section 1, `draw_refusal`, and `DrawShort`,
  which prints the shortfall), `entry_refusal`, `carrier_flags`, `BRD_TABLE` with its guard `table_problems` and
  `brd_code`, `read_rows` (on `ladder_ear.pair_row`, songs as clusters), `min_read`, `day1_outcome`, the power table
  (`power`, `power_table`, `not_heard_power`), `leaks`, the reads log (`append_read`, `read_once_refusal`).
- **Test:** `$MAIN -m pytest tests/test_board.py -q -n0`, then the suite: `$MAIN -m pytest -q`.

### U1. Inventory and draw (zero renders)

- **Files:** `learn/board.py` (`inventory`, `draw`), `tests/test_board.py`.
- **Builds:** the draw's inputs in the documented form (the pool, the labels, the lenders with their vocals and band
  flags, every unit's `seen_by` models from the stored splits), then `board_draw`, written once.
- **Accept:** `draw.json` written once, with 12 songs and 4 spares, 6 and 6 by class, amps 4/4/4; zero overlap
  printed against each sealed list by name; each song's `seen_by`; no judge value read.

### U2. Build

- **Files:** `learn/board_build.py`, `tests/test_board_build.py`.
- **Commands:** `ladder-check` (zero renders: each drawn unit's stored mix rebuilt exactly), `build-built --shard k/3`
  (truth renders, mixes, song files), `draft` (the draft board from the built songs and the real songs' record, which
  the page side's `board_real write` makes; no carrier).
- **Accept:** placing the truth guitar reproduces each built mix's mid, equal sha256; each real song's stored window
  mix equals the excerpt re-read from its file at the stored gain; Hotel California's excerpt correlates 0.999 or
  more with R1's stored window, else stop; Hotel California's two leads are two records; `entry_inputs` returns
  nothing under the truth and no carrier.

### U3. brd-now's runner

- **Files:** `learn/board_e0.py`, `tests/test_board_e0.py`; a `root=` keyword in `learn/real_song_exam.py`'s research
  helpers.
- **Builds:** `prepare` (a fresh root, one neutral folder a song, the exam's prompt; for a self-built song the made-up
  title and the class line), `check` (the exam's runner check, first), `route` (one run at a time), `collect`
  (audit, replay, presets into brd-now's folder).
- **Accept:** the plugin copy is the run commit's and holds no self-built song's tag, made-up title or truth; every
  run passes the audit or is re-run once; any research source cited for a self-built song flags it and its run is
  redone once under a new made-up title (amendment 6); each replayed command writes an identical preset; the class
  and amp recorded per song; the entry's hash printed for `phase_board_now`.

### U4. Entries, renders, scores

- **Files:** `learn/board.py` (`add-entry`, `render`, `score`, `status`, `seal`), `tests/test_board.py`.
- **The seal** takes the scope page's answers: only Keep songs stay, and spares fill drops under the session-or-player
  rule above. It writes the sealed board and its manifest once, and prints both hashes for `phase_board_seal`.
- **Accept:** `render` refuses an entry whose hash is not on `origin/board`; the truth re-rendered scores under 1% of
  Cen's distance, else stop; every placed clip within 0.5 LU of its Song after levelling; an effect's tail follows
  R1's tail rule; `status` prints the north star's board table.

### U5. brd-ceil

- **Files:** `learn/board_ceil.py`, `tests/test_board_ceil.py`.
- **Commands:** `start` (2 renders a song), `search --shard k/3 [--first 2]`, `answers` (zero renders: brd-ceil into
  its folder).
- **Accept:** the search is handed the song's true guitar with half A only (the rest zeros, checked on the array);
  each first evaluation within 0.005 of its start reference; a refused song is reported with its reason, never dropped
  silently; `--first 2` runs before the rest; the answers' hash printed for `phase_board_ceil`.

### U6. Pages and the read

- **Files:** `learn/board_page.py`, `tests/test_board_page.py`.
- **Builds:** `scope` (one card a self-built song: Song, and brd-now in the song; Keep, "Drop: too heavy or too
  dense", "Drop: guitar buried", "Drop: processed or broken", Not sure); `page` (2 letters, 2 repeats, seeded; clips
  beside the page, fetched and decoded; a "what are you listening on" choice; headphones asked for; the key); `alone`
  (page 1's renders with no backing); `smoke` (two cards of test tones); `read` and `outcome` (on `read_rows`,
  `day1_outcome`).
- **Accept:** every card has its own play and answer buttons, a can't-judge mark and a note; ties allowed; answers
  save to the page's db and Export; the page text shows no self-built song's title, tag source, entry name or path
  (`leaks`); letters re-derive from the seed; the key's hash printed before publishing; `read` refuses a second read
  and a page under 85% answered.

### Parallel and serial

- **Code.** U0 first, alone (it defines the shared API and the ledger keys). Then two implementers in parallel,
  sharing no file: one takes U1, U2, U4 and U5 (`board.py`, `board_build.py`, `board_ceil.py`); the other takes U3
  and U6 (`board_e0.py`, `board_page.py`, and the one keyword in `real_song_exam.py`). Neither touches the ledger
  after U0.
- **After the merge to `board`:** the full suite once, then the independent review of the build.
- **Runs, serial, in this order:** `draw` (commit `phase_board_draw`); `build-built` on 3 shards, `build-real`;
  brd-now's `check`, `route`, `collect` (commit `phase_board_now`; it renders nothing, so it may run beside the next
  step); brd-ceil's `start`, `search --first 2`, the rest on 3 shards, `answers` (commit `phase_board_ceil`);
  `render brd-now` (scope clips); the `smoke` page, then the `scope` page to the user; the seal (commit
  `phase_board_seal`); `render brd-ceil`, `score`; `page --read day1` (commit `phase_board_day1_key`), publish;
  `read`, then by `BRD_TABLE` (commit `phase_board_day1_outcome`); the hand-back, the audit, the north star's board
  table, the PR.

## Questions and calls recorded

- **The user's (2026-11-29):** R1's seven songs on the board: yes. Up to five downloads: the user is choosing from a
  shortlist. Moises stems for the real songs: the user makes them, a development aid only. Hotel California's two
  leads: distinct, never merged. Deleting the idle scratch worktrees: advised, not blocking.
- **Technical, recorded:** the entry names; brd-now on a self-built song is the headless run with the class answered,
  not a fixed rule; cards are mono; the current best changes only on "heard above"; no held-back songs, the
  self-built half redrawable; brd-ceil's target is the true guitar (the review's call).

## The independent review's binding amendments (2026-11-29, PASS WITH AMENDMENTS), as applied

1. The half-way preset is cut: page 1 has 2 letters, brd-ceil and brd-now.
2. The second, real-path page is cut from day one: `BRD_TABLE` has four cells.
3. brd-ceil searches against the song's true guitar track, not a separated stem; no self-built separation on day one.
4. `BRD-not-heard` is evidence-led: the share, its interval and the power at the interval's upper end, then the
   guitar-alone page; to the user with the options; never "failed".
5. The real-song carrier path is deferred to the first read that plays real songs; `seen_by` records the carrier's
   recipe.
6. `seen_by` records the true preset's label source; brd-now's audit flags any source cited for a self-built song and
   redoes its run once under a new made-up title.
7. Done test 1 counts at least 12 self-built songs; freeing disk is advised.

---

## T3: brd-model on the board (declared 2026-11-30)

**Declared 2026-11-30** (ledger `board` `phase_board_model`). Nothing in it is run, rendered or heard yet. This is
the git twin of the planner's brd-model plan (handover, sha256 `1e18d407fea8`…), with its independent review's eight
binding amendments applied (listed at the end of this section). Code: `learn/board.py` (`BRDM_TABLE`,
`entry_outcome`, `d5_note`, the real half's rules), tests `tests/test_board.py`. The declaration in the ledger is
built from the code's constants, and a test holds the two equal.

### The gate, answered

1. **Board entry.** **brd-model**: the existing settings model as it is, one preset per board song, and its read
   `model-1` against brd-now. The real-song card path built here (excerpts, carriers, board version 2) directly
   unblocks brd-model's real read, and every later entry's.
2. **Product change.** If brd-model is heard above brd-now, the model path (behind a flag since 0.7.123) becomes
   `generate`'s default. That flip (D5) is the user's call, and it implies D4 (shipping the weights). Both entries are
   dry on every board song, so this read cannot see the effects side of the product.
3. **Cheapest.** Zero training and zero agent credits: 22 runs of the shipped script (46 to 66 s each, measured on
   the exam) and 322 plugin renders in all. The declaration itself is zero renders.
4. **Next.** `BRDM_TABLE` decides. T4 (brd-search) runs next in every cell, against whichever entry is then the
   current best.
5. **End to end.** Song file, the product's research class, the model, one preset, judged by ear against the song,
   paired per song.

**The prior.** By the score the real-song exam (2026-11-17, 10 parts, 7 bands) read the model path level with
research: −0.019 [−0.126, +0.088], undecided. By ear its M over R read 0.679 [0.464, 0.893], not known by ear: that
page had no power (its control was not heard). "Not known by ear" is the likeliest cell here, which is why T3 stays
cheap and never holds T4.

### brd-model, exactly

One run of the shipped `scripts/model_preset.py` per live song (15 built, 7 real), from a frozen worktree whose
model-path files and every module they import equal `origin/main` at plugin 0.7.129:

| | Built song | Real song |
|---|---|---|
| Song | the song file the board gives an entry | the user's file, its hash checked |
| Class | the class line a user gives | the class brd-now's sealed research run gave this song |
| Window | `--start 0` (the file is exactly 10 s, so the selector holds no window) | `--part` the span, `--part-from "the user"` (amendment 4); the script's own selector picks the window |
| Version, delay reader | the default (`stem`), none | the same |

- **Inputs:** what the board gives an entry (`entry_inputs`), and brd-now's research class. Nothing of the truth, no
  carrier, no stem, no excerpt.
- **Effects:** the model path adds research's effects afterwards. Research set none on any board song. The runner
  stops for the orchestrator if a research spec holds any effect parameter (reverb, delay, tremolo, the doubler, or
  the amp's own spring reverb), or if a model preset has a time effect on. Nothing is dropped silently.
- **One run a song.** A stopped run resumes with the same command; a song that fails twice stops, for the
  orchestrator; nothing is picked among runs.
- **Frozen.** The entry's presets, its record and its run plan are hashed into `phase_board_entry_brd-model` before
  any board render. The run plan seals the model's data as well as its code (amendment 5): the adopted model's
  record, each seed's best net, the S table and the stock-DI plan, each by sha256. Collect refuses if any changed
  between the first run and the last.
- **The entry record:** scope all, a product candidate, rebuilds no DI.
- **Amended 2026-11-30 (`phase_board_model_amendment`, the orchestrator's technical call):** the first run stopped
  at its first song, because the model path's input level is computed from its training inputs and a cleanup had
  removed them. #670 (plugin 0.7.130) gives that level a sealed record, used only when the inputs are absent. With it
  the shipped answers and picks reproduce exactly (9 of 9 stored runs each). The entry now runs at that main commit;
  the run plan also seals the record and the hold state the answers read. brd-now ran at 0.7.129, and the two versions
  differ only in where the model path's level comes from, which brd-now's research route never reads. The first
  run plan is kept aside; a fresh one is made.
- **Known, stated:** the built half is the model's home ground. The adopted model (C3r-all) saw every built song's
  DI with that DI's own labels as the target, every built song's true preset is one of its training labels (on other
  units), and the built backings come from the lender sessions its pretraining used.

### The read and its outcome table

One page over every open song of board version 2 both entries cover: the 12 open built songs and the real songs the
user keeps, each once, plus 2 repeats (one clean, one crunch). 2 letters, blind; the board's declared read unchanged.
The "all" row decides. Beside it, never deciding: built and real, clean and crunch, real by artist, real by carrier
recipe, built by lender session, the halves, the repeats, the listening device, and the score on built songs. If no
real song survives the real scope page, the page runs on the 12 built songs with the same table. The five downloads
are not in this read: they join later as version 3.

**`BRDM_TABLE`** (brd-model over brd-now). A cell matches on (page read?, the "all" row's reading, the real row's
reading or "no real songs"). The guard (`model_table_problems`) proves that every one of the 24 reachable states hits
exactly one cell, every cell is reached and every code is unique; it is tested to fail on a removed cell or a doubled
code.

| Code | When | Current best after | What follows |
|---|---|---|---|
| `BRDM-void` | under 85% of first hearings answered | brd-now | the page is not read; finish it |
| `BRDM-above` | the "all" row heard above, the real row not heard below | brd-model | D5 goes to the user with the built and real rows apart and the D5 note; T4 runs against brd-model |
| `BRDM-split` | the "all" and real rows heard in opposite directions | brd-now | the case goes to the user with both rows; D5 is neither offered nor closed; T4 runs against brd-now |
| `BRDM-unknown` | the "all" row not known by ear | brd-now | the share, its interval, the closeness gap, the power at the interval's upper end and the score beside; the model path stays behind its flag; T4 runs against brd-now. Never "failed" |
| `BRDM-below` | the "all" row heard below, the real row not heard above | brd-now | the model path stays off; D5 is closed with the effect size; T4 runs against brd-now |

The board table's current best follows the cell, not the row alone: a `BRDM-split` read leaves brd-now.

**The page-2 trigger, on the rows, in every read cell** (amendment 2): wherever the built row is heard above and the
real row is not known by ear, the outcome records "real-path check to be re-planned". It is not set only when no real
card was shown; real cards shown but all can't-judge count as "not known by ear" and set it (model-1's amendment,
ledger `phase_board_read_model-1_outcome_amendment`).

**The D5 note, with numbers, in every cell** (amendment 3). Descriptive; it changes no cell. It states:
- the home-ground contamination above;
- the built and real rows' shares and intervals, and the real row by carrier recipe;
- the simulated chance that the "all" row reads "heard above" from the home ground alone: the built share at its
  observed value and the real share at 0.5, on the page's own song counts and tie rates (the board's power machinery,
  its seed). At a built share of 0.80 over 12 songs and 7 real songs at 0.5 it is about 43%;
- the exam's ear prior (M over R 0.679 [0.464, 0.893], no power) and its score prior.
- In words: with no real song heard, or the real row alone not known by ear, the case for the flip would rest on songs
  the model plays at home. A real "heard above" carried only by X-LANCE cards is flagged (confound 6).

**Before the read, by day one's cell:** `BRD-heard`: the version-2 seal, the real renders, page `model-1` and its
read go ahead. `BRD-void`: wait for day one to be finished. `BRD-not-heard`: no read; brd-model's presets and scores
stand; the board's change goes to the user first. `BRD-inverted`: nothing proceeds.

### The board's real half

**The excerpts: a rule, then one tap** (zero renders, no user time to run it):
1. The song's span, unchanged, read as the mono mix with the carrier's 0.25-s lead-in before it, separated once by
   X-LANCE as the product's selector does.
2. Candidates: the 10-s windows on a 0.5-s hop wholly inside the span.
3. Keep the steady ones (the product's guard: every 0.5 s of the stem within 12 dB of the window); if none, all are
   kept and the record says so.
4. Then keep those whose stem is active at 0.8 or more on both halves (amendment 7); if none, the steady ones are
   kept and the record says so.
5. Rank by exposure (the stem's loudness less the mix's), highest first, the earliest on a tie. The first candidate is
   rank 1; the second is the best window starting at least 5 s away, where the span allows one.

The excerpts' hash goes into `phase_board_real_excerpts` before the real scope page is built. That page has one card a
candidate, the Song only, with the title, part and guitar; the answers are Keep, "Drop: singing in it", "Drop: guitar
buried", "Drop: not this part, or another lead guitar", "Drop: too heavy or too dense", and Not sure. A song takes its
first Keep in rank order; a song with no Keep stays out of version 2 and is reported.

**The Moises rule, exact** (amendment 6). A song's card uses the user's Moises files only when both the lead-guitar
stem and the backtrack exist, as WAV, made from the board's own file, and they align: the lag (the cross-correlation
peak of stem plus backtrack against the excerpt) within ±100 ms, the least-squares gain within 1 dB of unity, and the
correlation after both 0.999 or more. The guitar is then the stem with that lag and gain, and the backing the excerpt
less it. Any miss, a missing backtrack or an MP3 stem uses X-LANCE, reported with its numbers. There is no stem-only
pass. Sealed songs never change, so a song sealed with X-LANCE keeps it.

**The carrier.** LOUDAR as released (CPU, 4 threads), once on the separated guitar over the excerpt with the DI
section's 0.25-s lead-in (10.25 s), levelled as every DI is and stored in the built songs' DI form. A candidate clip
is the preset rendered through it, brought to the separated guitar's loudness and added to the backing; the Song is
exactly backing plus guitar. The recipe, `loudar-moises` or `loudar-xlance`, is recorded per song in `seen_by` and
the real row is also read by recipe. **No carrier check stops the night** (amendment 7): a carrier that is not finite,
not the right length, not active at 0.8 on both halves or placed more than 2 ms off drops that candidate, reported
with its numbers; a song with no passing candidate is left off the scope page and reported. Only a code error stops a
run. (Note 2026-12-30: this check keeps its reading, `carrier_placement.ENVELOPE`: LOUDAR's guitar sits on its input's own
time. New runs with the rebuild net read by the phase; see "The carrier's place, read by the phase" at the end.)

**The stated confounds, printed with every real-song read:** the carrier is not the player's DI (by the score it
searched 0.19 worse than the true DI); the backing keeps whatever guitar the separator missed; the Song keeps the
record's room, effects and mastering; cards are the mono fold; an entry that rebuilds a DI the carrier's way shares
its errors (brd-model does not); on X-LANCE cards brd-model matched the same stem the card is levelled to; X-LANCE's
guitar is every guitar; the real cards have never been shown to carry a heard difference; brd-model's class is
research's, which differs from the record's on two songs; and LOUDAR removes distortion, not the record's reverb or
delay.

### What runs when

- **Tonight, no ears:** the code units; brd-model's 22 runs (two first, checked); the entry sealed; its 30 built clips
  and the score (by the score only, deciding nothing); the excerpt rule and its hash; LOUDAR on both candidates of each
  real song; the Moises check if the user's files exist; the real scope page, for the orchestrator to publish.
- **With the user:** day one's read, the scope taps, the Moises files (a request: the user agreed on 2026-11-29).
- **Only after `BRD-heard`:** the version-2 seal (`phase_board_seal_v2`), 28 real renders, page `model-1` and its key
  (`phase_board_read_model-1`), the read, the audit (`phase_board_read_model-1_outcome`).

**Counts:** 322 plugin renders (264 inside the model path, 30 built clips, 28 real clips); 22 model-path runs; 36 MPS
separations (29 inside the model path, 7 for the excerpt rule); 14 LOUDAR runs, up to 7 more with Moises files; up to
14 scope cards; 21 read cards (up to 19 first hearings and 2 repeats). Zero headless agent runs.

### The independent review's binding amendments (2026-11-30, PASS WITH AMENDMENTS), as applied

1. `BRDM_TABLE` gains `BRDM-split`; cells match on the "all" and real rows together; the guard covers every state.
2. The page-2 trigger is computed on the rows in every read cell.
3. The D5 note carries numbers: the contamination, the rows with their intervals, the real row by recipe, the
   simulated home-ground chance and the exam's ear prior.
4. Real songs run with `--part-from "the user"`.
5. The entry seals the model's data with its code.
6. The Moises check is exact: stem and backtrack, WAV, lag, gain and correlation; no stem-only pass.
7. No carrier check stops the night; the excerpt rule adds the activity filter.
8. The Moises stems are a request, not a question; freeing disk is advised, not blocking.

**Recorded calls** (technical): the class is brd-now's research class, not a new research run; on real songs the
model reads its own selector's window, which may differ from the board's excerpt (that is the product); one page on
both kinds; version 2 is sealed only after `BRD-heard`; the separation reads the span with the carrier's lead-in
before it; the review's non-binding notes on a non-overlapping second excerpt and LOUDAR's own seed slot are not
adopted (the plan's 5-s gap and seed slot hold).

## T4: brd-search on the board (declared 2026-12-01)

**Declared 2026-12-01** (ledger `board` `phase_board_search`). Nothing in it is run, rendered or heard yet. This is
the git twin of the planner's brd-search plan (handover, sha256 `109abb4c8b0e`…), with its independent review's ten
binding amendments applied (listed at the end of this section). Code: `learn/board_search.py` (the pure core: the
three tables and their guards, the screen's statistics, the band, the carriers, the hold, the declaration), and in
`learn/board.py` the name, its pair and `BRDS_TABLE` (so the board's read tables hold it); tests
`tests/test_board_search.py`. The declaration in the ledger is built from the code's constants, and a test holds the
two equal.

### The gate, answered

1. **Board entry.** **brd-search**: one preset for every live board song (12 open built, 3 spare built, 5 real),
   from the song file alone, and its read `brds-1` against the current best, brd-model.
2. **Product change.** If brd-search is heard above brd-model, `generate`'s model path gains a search stage after the
   model's answer: every dry control set by this search from the song alone. Effects stay T5.
3. **Cheapest.** A no-ears screen first (about 1,860 renders, 20 separations), then a transfer check (about 8,400
   renders), both on 20 new built songs that are not on the board. Only after both: the board run (about 21,500
   renders) and one page of 14 cards. This declaration is zero renders.
4. **Next.** `BRDS_SCREEN_TABLE`, `BRDS_TRANSFER_TABLE` and `BRDS_TABLE` hold every cell (below).
5. **End to end.** Song to one preset, heard against the song on the 12 open built songs. The 5 real songs get a
   preset but no card in this read: the board's real half gives no ear evidence a second time (a drift signal,
   named). `BRDS-above` records "real-path check to be planned".

### brd-search, exactly

- **The entry.** The product's model path as sealed for brd-model (its window, X-LANCE stem, answers and stock-DI
  amp pick, from brd-model's sealed run folders) gives the start and the amp. The song's 4 carriers are picked from a
  stock pool by the stem alone. The search runs C2's staging on brd-model's amp from brd-model's preset: each
  evaluation renders the candidate through the 4 carriers, and its value is the tone distance (stem against the
  renders) plus the band's penalty. The output gain is then re-matched by the shipped loudness step. One preset.
- **Inputs.** What the board gives an entry, brd-model's sealed run folder for the song, and stores that hold no
  board truth (the stock pool, the band, the adopted model). Never the truth, a board carrier or a board score: a test
  runs the path with those readers patched to raise. The start must equal brd-model's sealed preset by hash.
- **The objectives** (all on the same renders, lower is closer):
  - `ts-embed` (primary): the shipped amp pick's statistic, unchanged: the adopted model's body features, their time
    mean and spread, both seeds, half A; the stem brought to the model's level by the mix's gain, each render by its
    own; cosine distance averaged over the carriers.
  - `ts-hand` (beside): a fixed vector on the same model-level log-mel: the broad spectral envelope with each
    signal's own level removed, dynamics, clutter and decay; a weighted distance, the weights fitted once at zero
    renders.
  - `ts-both` (beside): the two, each scaled by its median spread over a song's candidates, summed.
  - `ts-embed-oof` (beside, never deciding): ts-embed through the four fold models; their initialisation saw every
    DI in pretraining, so they are only partly out of fold.
  - Every objective is unchanged by a gain on the song (mix and stem together) and on any render; a non-finite
    render scores the worst value.
- **The carriers.** `matched-4` (primary): per song the 4 trusted 10-s library sections on 4 different DI files
  nearest the stem by onset rate, median pitch and pitch spread, each z-scored over the class's pool, ties by seed
  20262105. `fixed-2` (beside): the shipped pick's two stock DIs for the class. The pool leaves out every DI file,
  session or player of any board or screen song and every sealed list; under 12 sections on 4 files in a class stops
  for the orchestrator.
- **The band.** Per class and amp, from the stored C2 and C2r search labels, after leaving out each of the 16 drawn
  built songs' truth label and its cluster on any amp, each drawn song's own unit and DI file, sealed units, and
  Silent Waves and Drowning. Per continuous control (unit space): the median and the half-width of the 5th to 95th
  percentile (under 20 labels: the full range, said so; a floor of 0.025). Free inside; outside, the squared excess
  in half-widths, averaged. Its weight is set on the screen and frozen: a penalty of 1 costs the median, over screen
  songs, of the objective's interquartile spread across the label candidates. Never a menu.
- **The search.** Step 1 (200 evaluations, the pinned search code), then copies of C1b's rooms (16) and
  mics-and-EQ (48) stages, the final rendered fresh, C2's peak guard; the 50- and 100-evaluation incumbents kept.
  The carriers are joined with silence in one render process; the screen renders through the same path. Each
  objective's start tolerance is 0.005 in ln if the screen's repeat renders are bit-exact, else the larger of that and
  twice their largest miss, written into the run plan before the board run. Dry only.
- **A song that refuses** (both start forms change what sounds, a start-check miss, or a feature failure) gets
  brd-model's sealed preset, flagged `fallback: start` in the entry; it plays on one letter and leaves the read. The
  staging's own fallbacks are recorded per song.

### The screen

20 new built songs (10 clean, 10 crunch), drawn by the board's rule with seed 20262104 under their own root; none
shares a DI file with a board song, and no true preset is a board truth label or of its cluster. Per song 12
candidates on the truth's amp: the truth, Cen, the model's answer, the points a third and two thirds of the way from
the answer to the truth, and 7 leak-free labels. Each is rendered through the true DI (the true J0) and through both
carrier sets.

**The statistic** (amendment 1). Per song, `rho_own`: Spearman over the 12 candidates between the objective and the
true J0. `rho_wrong`: the mean over the other screen songs of the class of the same correlation with that song's stem
in place of the song's own (zero renders). `d = rho_own − rho_wrong`. A row **reads the song** when the 90%
delete-one-song jackknife intervals of mean d and of mean `rho_own` both lie wholly above zero. Only song-specific
information can lift a search over brd-model, and "better than random" can come from a population preference alone.

| Code | When | What follows |
|---|---|---|
| `BRDS-screen-void` | a truth control over 1% of Cen's distance, or under 18 songs built | fix and rerun; nothing is read |
| `BRDS-screen-inverted` | the primary row's plain rho interval wholly below zero | stop; audit the code |
| `BRDS-screen-conflict` | the row that would carry the run reads the song, but its pick reads decided worse than the model's answer by the score | stop, to the orchestrator |
| `BRDS-screen-pass` | the primary row (`ts-embed`, `matched-4`, the stem) reads the song | the transfer check with it |
| `BRDS-screen-other` | the primary does not, and a beside row does after Holm's correction on d over the five beside rows | the transfer check with the best such row (largest mean d), flagged |
| `BRDS-screen-chance` | no row reads the song | no board run; every row's rho and d reported; option 2 next |

The five Holm rows: `ts-hand` and `ts-both` on `matched-4`; all three objectives on `fixed-2`; all on the stem.
Beside, never deciding: the truth's rank (chance 6.5 of 12), the path points, the ranking with the penalty,
`ts-embed-oof` with its d (if ts-embed reads the song and it does not, the hand-back's first line says home ground
carries the screen), a song-blind ranker `band-prior` (each candidate's band penalty, no song input: what a
population prior alone earns), the true guitar as the target, 1 to 4 carriers, clean and crunch, halves, lender
sessions and players. The guard covers all 24 (void, inverted, carrier, conflict) states.

**Power, stated before the run** (tested code, seed 20262103). Under the null the interval's edge sits at a mean
rho of about 0.12 on 20 songs. In a simulation where the objective is a population preference plus a song-specific
part, a population preference alone (latent correlation 0.33 against any stem) clears plain rho in over 99% of draws
and reads the song in about 6%; a song-specific part of latent correlation 0.21 reads the song in about 84%.

### The transfer check (amendment 2)

Only after `BRDS-screen-pass` or `-other`, on the 20 screen songs, never on a board song. From the product's model
path (answers, then the stock-DI pick), step 1 only at budget 100 with the configuration that would carry the board
run. The start and the 50- and 100-evaluation incumbents are scored by J0 through the true DI on half B, whose notes
the stem's half A never showed. The records' hash goes into `phase_board_search_transfer` before the read.

| Code | When | What follows |
|---|---|---|
| `BRDS-transfer-fooled` | the 90% interval of ln(J0 of the 100-evaluation incumbent / J0 of the start) lies wholly above zero | no board run; the objective is dropped with its effect size; option 2 reuses these records |
| `BRDS-transfer-go` | any other result | the board run, reported with the effect size, both checkpoints, clean and crunch, and row (c)'s r |

### The read and its outcome table

**The hold, by the score.** On the 12 open built songs, ln(J0 of brd-search / J0 of brd-model) on half B: if its
90% interval lies wholly above zero and its mean is +0.10 or beyond, the page is not built by default. The user is
told the effect size and may ask to hear it anyway. The score never promotes an entry; here it only spares a sitting.
Commands: `learn.board_page hold` (brds-1 by default) writes `reads/brds-1/hold.json` once (the user's ask goes in with
`hold --user-yes "WORDS"`);
the page's key records `hold.json`'s sha256 and `read` refuses if it changed after the page was built; a held page is
recorded by `read --read brds-1` with no `--answers`, then `outcome`.

**The page `brds-1`:** 12 first hearings and 2 repeats (one clean, one crunch), 2 letters, blind, the board's
declared read unchanged; brd-search over brd-model.

**`BRDS_TABLE`.** A cell matches on `held` and, with it false, on (page read?, the "all" row's reading, the real row's
reading or "no real songs"), as `BRDM_TABLE`, so a later page with real cards reuses it. The guard covers all 25
states.

| Code | When | Current best after | What follows |
|---|---|---|---|
| `BRDS-held` | the score holds the page and the user has not asked to hear it | brd-model | the effect size by the score; option 2 next. Not an ear result |
| `BRDS-void` | under 85% of first hearings answered | brd-model | finish the page |
| `BRDS-above` | the "all" row heard above, the real row not heard below | brd-search | the default question to the user with the home-ground note; "real-path check to be planned"; T5 builds on brd-search |
| `BRDS-split` | the "all" and real rows heard in opposite directions (unreachable on this page) | brd-model | to the user with both rows |
| `BRDS-unknown` | not known by ear | brd-model | the share, its interval, the closeness gap, the power at the upper end, the score beside; option 2 next. Never "failed" |
| `BRDS-below` | heard below, the real row not heard above | brd-model | this objective is dropped with its effect size; options 2 and 3 next |

**The home-ground note, printed with every cell:** brd-search starts from brd-model's preset, ts-embed is the
model's own feature, the band's labels are the population the built truths were drawn from, and the screen's songs
share the board's players and lender backings. A built-song win says the search adds to the model at home; it says
nothing yet about real records. The screen's `ts-embed-oof` row is printed with it.

### Machine and disk (amendment 8)

The disk guard reads decimal GB: 33.2 GB was free at review time, above the 31-GB guard, so renders are not blocked
and freeing disk is optional. Since 2026-12-01 the guard is 15 GB (the user: "30GB is probably too strict";
`phase_board_disk_guard`): an operational stop with no effect on any result. Since the brd-rebuild code review it
lives in `board.DISK_GUARD_GB`, which every board step reads; route 3's pinned `trusted_data` and the finished
historical modules keep 31 GB (`phase_board_disk_guard_split`). The margin is small, so pytest's retention flags are mandatory, the board run keeps
per-song records only (no per-evaluation audio or mel), and the screen and the transfer check may keep compact mels.
Free disk is reported at the first-2 check. Each feature process caps torch at 1 or 2 threads, at most one per
render shard, on 8 cores; the feature time is measured on the screen and the board run's time re-estimated before
launch.

### What runs when

The code units (U1, U2 and U5, then U3, U4 and U6), the full suite and the review; the pool, the band and the screen's
draw (`phase_board_search_screen_draw`); the screen and its records' hash (`_screen_records`), its read and audit
(`_screen_outcome`); on a pass, the transfer check (`_transfer`, `_transfer_outcome`); on `-go`, the run plan
(`_plan`), the board run, the entry's seal (`phase_board_entry_brd-search`), the clips and the score, the hold; unless
held, the page's key (`phase_board_read_brds-1`), then the sitting and the read (`phase_board_read_brds-1_outcome`).

**Counts:** about 1,860 screen renders and 20 separations; about 8,400 transfer renders; about 21,500 board-run
renders (20 songs); 30 board clips; one page of 14 cards. About 31,800 renders on a full go, about 1,860 if the screen
stops it. Zero training and zero downloads.

### The independent review's binding amendments (2026-12-01, PASS WITH AMENDMENTS), as applied

1. The screen decides on d (`rho_own` less `rho_wrong`) with plain rho also above zero; Holm runs on d; the
   song-blind ranker sits beside.
2. A transfer check between the screen and the board run, with `BRDS_TRANSFER_TABLE`.
3. The objectives' invariance is restated: a gain on the song or on any render; ts-hand on the same footing.
4. Carriers are joined in one render process on the screen and the search alike; each objective has a declared start
   tolerance, a parameter of the copied stage.
5. `BRDS_TABLE` gains the `held` key: 25 states; `-above`, `-below` and `-split` copy `BRDM_TABLE`'s real-row tuples.
6. A refused song gets brd-model's preset, flagged `fallback: start`.
7. The band's exclusions name all 16 drawn built songs.
8. The disk and machine facts corrected: renders are not blocked; retention, records and threads as above.
9. The page unit extends the existing page code and keeps model-1's recompute test.
10. `ts-embed-oof` is reported with d and printed in every cell's home-ground note.

**Recorded calls** (technical, the implementer's, in the ledger's `implementer_calls`): `BRDS_TABLE` lives in
`learn/board.py`; two more ledger keys (`_screen_records`, `_transfer_outcome`) hold the screen's records' hash and
the transfer code; the carrier distance weighs the three z-scored descriptors equally; the band works in each
control's unit space with a half-width floor; "decided worse" follows the house rule (wholly above zero and readable);
the path points' switches take the nearer end; the start tolerance's factor 2.

## T4b: brd-rebuild on the board (declared 2026-12-01)

**Declared 2026-12-01** (ledger `board` `phase_board_rebuild`). Nothing in it is run, rebuilt, rendered or heard yet.
This is the git twin of the planner's brd-rebuild plan (handover, sha256 `0ef6b94f128e`…) with the orchestrator's
decisions O1 to O5 and its independent review's five binding amendments (R1 to R5, review sha256 `87a7f82f635a`…)
applied. Code: `learn/board_rebuild.py` (the pure core: names, the fold rule, the carrier gate, the stops, the hold and
the home-ground note, `BRDR_TABLE`'s guard, the declaration) and `learn/board_rebuild_run.py` (the run); in
`learn/board.py` the name, its pair and `BRDR_TABLE`; the read is `learn/board_page.py --read brdr-1`. Tests
`tests/test_board_rebuild.py` and `tests/test_board_rebuild_run.py`. The ledger's declaration is built from the code's
constants, and a test holds the two equal.

### The gate, answered

1. **Board entry.** **brd-rebuild**: one preset for every built board song (12 open, 3 spare), from the song alone.
   Real songs are out of scope here (O4).
2. **Product change.** If brd-rebuild is heard above brd-model, `generate` gains rebuild-then-search, setting every
   dry control per song with fold 2's net. Effects stay T5. Shipping C′'s weights is the user's call.
3. **Cheapest.** About 4,080 renders (15 songs of about 270, and about 30 board renders), after a carrier gate at zero
   renders. No separation, MPS job, training or download.
4. **Next.** A score hold gives `BRDR-held`: the DI branch is parked with a board result and option 2 is next. A page
   is decided by the user's ear (`BRDR_TABLE`). A stop is `BRDR-stopped`.
5. **End to end.** Page `brdr-1` against brd-model on the open built songs, heard against the song; J0 against the true
   guitar on half B beside.

**Told to the user:** this loads an old model, C′, and reopens the parked DI rebuild for this one entry, from stored
weights only (a drift signal, named).

### brd-rebuild, exactly

- **The entry.** brd-ceil's search with one lever changed: the carrier. The song's X-LANCE stem (brd-model's sealed run
  folder, the whole 10 s) is rebuilt into a dry guitar by a stored C′ net on the CPU (2 threads, the demucs venv),
  then the recipe's level step. The carrier is 0.25 s of silence followed by that rebuild, levelled as every board DI is
  and checked by the board's carrier rule, unchanged. The search is brd-ceil's: C2's staging, step 1 at 200
  evaluations, then rooms (16) and mics and EQ (48), the final rendered fresh, C2's peak guard, the J0 judge on half A
  against the stem blanked outside half A, from brd-model's sealed preset on brd-model's amp. The output gain is left
  as the search leaves it; no shrink. One preset a song. The entry's recipe is `cprime-xlance` (its `rebuilds_di`); no
  stored board carrier has it, so no song is flagged for sharing the carrier's recipe.
- **The nets.** C′ itself, fold 0 (`103f9a304a23`…) and fold 2 (`7b8b83f2349f`…), and fold 2's average
  (`9aa3c3bfefc2`…), each pinned by sha256: any other file refuses. Fold 2's recipe re-equalises by its average less
  itself (zero); fold 0's average was not kept, so it skips the re-EQ, which the board's levelling step absorbs (O1).
- **The fold** (O1 with R1). Fold 2 where it saw neither the song's DI nor its backing session; fold 0 for the songs on
  the backing session K3 fold 0 holds. Where fold 0's carrier fails the carrier rule and fold 2's passes, the song
  takes fold 2 and is flagged: the backing session was seen by fold 2 as bleed, with that session's other DIs; the
  song's own DI and player were never seen. Expected: 3 songs on fold 0, 12 on fold 2, 1 flagged. `folds.json` is
  written once from D0's records (their hashes pinned) and stays private; the ledger holds its hash and counts.
- **The carrier gate** (R2, zero renders). The carriers step must reproduce the review's preview: every song passes,
  placement in whole ms (−2 to 0) and activity within 0.01. Any difference, or 3 or more open built songs failing,
  stops the run before the plan seal. `rebuild-di` records its largest difference from D0's saved file of the same fold
  and the torch version.
- **The lag.** Fixed at 0 for every song (O3): C′ places its output 51 to 73 samples ahead of the stem, the plugin adds
  52, so each render lands within about 0.5 ms. The lag estimate of the stem against the start render is recorded
  beside and never used; a song beyond ±96 samples (2 ms) is flagged; a first-two song beyond it stops the rest.
- **Inputs.** `entry_inputs`, brd-model's sealed preset and run folder, the folds, the nets and the average. Never the
  truth, a board carrier, the draw or a board score: a test runs the whole path with those readers patched to raise.
- **Equivalence** (R5). A stub-renderer test runs the run's own path with the true DI as carrier, the blanked truth as
  target, Cen as start and the truth's amp, and its record equals brd-ceil's `search_row_part` call on the same stub;
  it also checks the start tolerance, the budgets and lag 0, and that the judge's DI is the carrier. The four
  differences from brd-ceil (carrier, target, start, amp) are by design.
- **A song that falls back** (its carrier fails, or its start refuses) gets brd-model's sealed preset, named in the
  entry; it plays on one letter and leaves the read. A technical refusal reruns once. 3 or more open built songs
  falling back stops before the entry seal.

### The stops (R4)

`BRDR-stopped`, written once to the rebuild folder by the step that stops, with the reason and the per-song numbers,
and sealed under `phase_board_rebuild_stop`. The reasons: the carriers differ from the preview; 3 or more open built
songs fail their carrier check; a first-two song's lag estimate beyond ±96 samples (one render can lock onto a pitch
period: look before parking); 3 or more open built songs fall back at the entry. Next: a rerun under the same plan only
for a technical cause the orchestrator names; otherwise the DI branch is parked with that result and option 2 is next.

### The read and its outcome table

**The hold, by the score** (the BRDS rule unchanged). On the 12 open built songs, ln(J0 of brd-rebuild / J0 of
brd-model) on half B: if its 90% interval lies wholly above zero and its mean is +0.10 or beyond, the page is not built
by default (`BRDR-held` unless the user asks to hear it). The hold prints its beside groups: clean and crunch, fold 0
and fold 2, the flagged song, the spares, the fallbacks.

**The page `brdr-1`:** 12 first hearings and 2 repeats (one clean, one crunch), 2 letters, blind, the board's declared
read unchanged; brd-rebuild over brd-model. The flagged song is on the page, but its card is read beside: the other 11
open built songs decide (R1). On 11 songs a true 0.80 share reads heard above about 0.62 (no ties) to 0.82 (ties 0.2) of
the time, 0.75 about 0.45 to 0.66; on 12 songs 0.79 to 0.85 and 0.65 to 0.69.

**`BRDR_TABLE`** mirrors `BRDS_TABLE`'s six cells; the guard covers BRDS's 25 states (R3).

| Code | When | Current best after | What follows |
|---|---|---|---|
| `BRDR-held` | the score holds the page and the user has not asked to hear it | brd-model | the effect size by the score; the DI branch parked again; option 2 next. Not an ear result |
| `BRDR-void` | under 85% of first hearings answered | brd-model | finish the page |
| `BRDR-above` | the "all" row heard above, the real row not heard below | brd-rebuild | the current best, with the home-ground note; "real-song judging method to be planned"; then the rebuild retrained on trusted pairs through X-LANCE (the user's yes), with T5 on top |
| `BRDR-split` | the "all" and real rows heard in opposite directions (unreachable on this page) | brd-model | to the user with both rows |
| `BRDR-unknown` | not known by ear | brd-model | the share, its interval, the closeness gap, the power at the upper end, the score beside; the DI branch parked; option 2 next. Never "failed" |
| `BRDR-below` | heard below, the real row not heard above | brd-model | dropped with its effect size; where the score said closer, the clips and score audited first; the DI branch parked; option 2 next |

**Beside rows** (all zero renders): clean and crunch; the fold-0 and fold-2 songs apart; the flagged song; by lender
session; the repeats and the listening device; the score with its halves apart; the spares by the score; whether the
picked amp is the truth's; how many controls moved from the start; the fallbacks; the lag estimates; each song's
balance offsets (O5); and the real songs' line (out of scope, O4).

**The home-ground note, printed with every cell:** the built songs' true presets are exactly reachable in the plugin;
C′ was trained on this plugin's renders; the board's true DIs sit 0.6 to 4.1 dB rms off the average balance after the
levelling step (the ±15 dB measure clip), against 0.35 to 0.9 dB for the carriers, so the search bakes each true DI's
residual into its EQ and the board renders through that DI again, which can only hurt brd-rebuild (O5; each song's
offset printed beside); the search starts from brd-model's preset; the guitar is exposed and alone in the window
(about 35 to 45% of real songs have such a window); C′'s training data predates the trusted-data rule; the product
would ship fold 2's net, and the fold-0 songs test a sibling net. A built-song win says the rebuild adds to the model
at home, and nothing yet about real records.

### What runs when

The code (U0, then U1 and U2), the full suite and an independent code review; then, from a frozen worktree at the
reviewed commit: `folds`, `rebuild-di` (demucs venv, CPU, 2 threads), `carriers` (the gate), `plan`, and the seal
`phase_board_rebuild_plan`; `search --shard 0/1 --first 2`, a look at the start checks and lag estimates, then
`search --shard k/3` for k = 0, 1, 2; `answers` and the seal `phase_board_entry_brd-rebuild`; the board's render and
score; `board_page hold --read brdr-1`; unless held, the page's key (`phase_board_read_brdr-1`), the sitting, the read
and its outcome (`phase_board_read_brdr-1_outcome`).

**Recorded calls** (technical, the implementer's, in the ledger's `implementer_calls`): the flagged song stays on the
page and in the hold but leaves the deciding row, the void decided on the whole page; the fold rule is computed
from D0's leak table and saved rebuilds, not listed; the preview is pinned in the code and each stop writes one record;
the 11-song power is recomputed by a test; O5's offset is the in-band rms of the smoothed spectrum against fold 2's
average; entry.json carries the fallbacks, the flagged song, the folds and the lag estimates; a record's renders are
the staging's, the start reference's apart.

### What brdr-1 found (2026-12-01)

The score did not hold the page: +0.071 over the 12 open songs, with a 90% interval of −0.197 to +0.339. brdr-1 read
**BRDR-unknown**. On the 11 deciding songs brd-rebuild was heard closer on 7, tied on 1 and further on 3: share 0.682
(90% 0.429 to 0.934), closeness gap +0.636 (−0.147 to +1.420). The flagged song was heard below.

The audit confirmed the cell with corrections. The read could detect only very large effects: 0.37 at its own share and
0.74 at a true share of 0.80. So "not known" here is not evidence of no effect.

The orchestrator, under the user's delegation, chose a second page over parking (`phase_board_read_brdr-1_outcome`).

## T4b: brdr-2, brd-rebuild's second page (declared 2026-12-01)

**Declared 2026-12-01** (ledger `board` `phase_board_rebuild_page2`). Nothing in it is run, rebuilt, rendered or heard
yet. Code: `learn/board_rebuild2.py` (the pure core: the pinned gate, the stops, the outcome with the pooled row, the
declaration) and `learn/board_rebuild2_run.py` (the run, the page over two roots, the read). Tests:
`tests/test_board_rebuild2.py` and `tests/test_board_rebuild2_run.py`.

### The gate, answered

1. **Board entry.** brd-rebuild, read a second time on built songs with true DIs: the 20 songs of brd-search's screen
   and the board's 3 spares.
2. **Product change.** If heard above brd-model, `generate` gains rebuild-then-search.
3. **Cheapest.** About 4,000 renders (15 searches of about 261, then 80 board renders), with no separation or training.
   That is 3 to 6 times cheaper than option 2.
4. **Next.** If brdr-2 is heard above, brd-rebuild becomes the current best. If not known or below, the DI branch is
   parked and option 2 is next (it needs the user's yes for training).
5. **End to end.** Page `brdr-2` against brd-model, heard against the song.

### The songs and their sources

- **The 20 screen songs.**
  - The draw is sealed (`phase_board_search_screen_draw`).
  - Each song's Song, backing, true DI, true guitar and true preset follow the board's layout under the screen's root.
    They are checked against the song's build record, and that record's hash is sealed with the plan.
  - The stem is the product's X-LANCE window, its hash equal to D0's record of the song.
  - brd-model's preset is the product's model path at 0.7.130 (`product_path` render, then pick). It is the screen's
    transfer start, equal to the start in each sealed transfer record (`phase_board_search_transfer`).
  - `product_path.py` and `model_preset.py` are unchanged since d0f6f87b, brd-model's recipe. The plan checks this.
- **The 3 spares.** Their brd-rebuild and brd-model presets, clips and scores are the sealed entries' from the first
  run. No new search or render.
- **The screen entries.** brd-rebuild and brd-model live under the screen root's entries and are sealed together
  (`phase_board_rebuild_page2_entry`).

### Unchanged from brdr-1

brd-rebuild's search, start, amp and lag are unchanged, and so are the nets, the recipe, the fold rule with amendment
1, the carrier rule, the hold rule, `BRDR_TABLE` and the home-ground note.

The folds from D0's leak table: 6 songs on fold 0 (the backing session that fold 0 holds) and 14 on fold 2, with none
flagged.

### The carrier gate, pinned (the orchestrator's call)

Page 2's carrier gate is its own zero-render preview: the board's carrier rule on D0's saved rebuilds, pinned in the
code with the 5 songs that fail. In the preview:

| Songs | Result |
|---|---|
| 15 | pass |
| 1 | fails: the song is sparse (its own true DI is under 0.8 active on half A) |
| 1 | fails: the rebuild loses half B's activity, on both folds |
| 3 | fail: placed −3, −3 and −47 ms |

- Any difference from the pinned preview stops the run before the plan (`BRDR-stopped`, `phase_board_rebuild_page2_stop`).
- The 5 songs fall back to brd-model's preset, play on one letter and stay out of the read.
- The count rule is dropped for page 2 only. With it unchanged, 5 failing open songs would stop page 2 at zero renders.
- The entry stops if 3 or more songs fall back beyond the pinned five.

### The read

**The page `brdr-2`.**
- 23 first hearings (20 screen songs and the 3 spares; the 5 fallbacks on one letter) and 2 repeats (one clean, one
  crunch), 2 letters, blind, in the regular layout. No real card.
- The cards come from two roots; the key and the reads live with the board.

**The hold**, by the score, uses the unchanged rule over the 23 page songs (a fallback at ln 0).

**The deciding row** is brdr-2 alone, at the 90% interval, on the 18 songs heard on two letters, coded by `BRDR_TABLE`.

**The pooled row.** Beside it, and never deciding: brdr-1's 11 deciding songs and brdr-2's 18 pooled, one song one
cluster, at a 95% interval. A 90% pooled row would lift a false "above" to 13 to 15% given brdr-1's lean; at 95% it is
about 7%.

**Power on 18 songs** (tie rate 1/11): the chance of reading "heard above" by true share.

| True share | 0.50 | 0.60 | 0.682 | 0.75 | 0.80 | 0.85 |
|---|---|---|---|---|---|---|
| Heard above | 0.05 | 0.24 | 0.52 | 0.77 | 0.91 | 0.98 |

brdr-2 is underpowered for shares under about 0.75, so "not known" is not evidence of no effect.

**Beside rows:** clean and crunch; the screen songs and the spares; fold 0 and fold 2; clustered by lender session and
by truth source; the repeats and the device; the score with its halves; the fallbacks; the lag estimates; the balance
offsets; the real songs' line.

### What runs when

The code and a short review come first. Then, from a frozen tree, these zero-render steps:
1. `folds`
2. `rebuild-di` (demucs venv, CPU, 2 threads)
3. `carriers` (the pinned gate)
4. `plan`, then the seal `phase_board_rebuild_page2_plan`

Then the renders:
5. `search --shard 0/1 --first 2`, then `search --shard k/3`
6. `answers`, then the seal `phase_board_rebuild_page2_entry`
7. `render --shard k/3`, then `score`

Then the read:
8. `hold`
9. unless held, `page`, then the key seal `phase_board_read_brdr-2`
10. the sitting, `read`, the audit, and `phase_board_read_brdr-2_outcome`

**Recorded calls** (the implementer's):
- The entry stop counts only fallbacks beyond the pinned five.
- The hold reads all 23 page songs.
- brd-model's screen entry carries the screen's transfer commit.
- The pooled row's 95% t quantiles are tabled.
- Beside, by ear: clustered by lender session and by truth source.

## T4d: brd-rebuild-2 on the board (declared 2026-12-02)

**Declared 2026-12-02** (ledger `board` `phase_board_retrain`). Nothing in it is rendered, separated, trained or heard
yet; only N2's zero-render window count ran before it. The user's route decision of 2026-12-02 approved the training:
retrain the rebuild net with X-LANCE in the loop, overnight. Code: `learn/board_retrain.py` (the pure core and the
declaration), `learn/stem_pairs.py` (the training pairs), `learn/direc_stem.py` (the trainer),
`learn/board_retrain_run.py` (the board run), `learn/board_retrain_read.py` (hold, page, read) and
`learn/stem_pairs_chain.zsh` (the launcher). Tests: `tests/test_board_retrain.py` and one file per unit.

### The gate, answered

1. **Board entry.** brd-rebuild-2: brd-rebuild's pipeline with a rebuild net retrained on X-LANCE stems, one preset per
   built song of the board and the screen (35).
2. **Product change.** If heard above brd-model, `generate` gains rebuild-then-search with the new net (one net on all
   players, a third fit run only after a heard win; shipping weights stays the user's call).
3. **Cheapest.** A fine-tune from October fold 0 on about 3,000 pairs, two nets split by GOAT player; no from-scratch run.
4. **Next.** Page brdt-1 decides (`BRDT_TABLE`); otherwise section 7, branched on the coded cell and the ear only.
5. **End to end.** Page brdt-1 by ear against brd-model, with brd-rebuild beside on one three-letter page. The nets'
   losses are diagnostics only.

### What changes from brd-rebuild

- **The nets.** October C′ fold 0 (recipe `cprime-xlance`) is fine-tuned twice (recipe `stemfit-xlance`). Each pair's
  input is the X-LANCE stem of a self-built mix (the product's own separator call on the 10-s mono mid), and its
  target is the levelled DI window (the board's DI form). October trained on renders with imitated bleed and never
  met X-LANCE.
- **Two nets, split by GOAT player (O1).** stemfit-no1 trains on group two (GOAT players 2 and 4 and five non-GOAT DI
  files) and rebuilds the 19 songs whose DI is GOAT player 1's. stemfit-no24 trains on group one (GOAT player 1) and
  rebuilds the other 16. Each song's net never trained on its player; its stopping step was chosen on that player's
  other recordings, never on board, screen or fresh files (the selection row, the review's amendment 5).
- **No re-EQ.** The target already has the average-fold2 form.
- **A sealed preview.** After the nets are sealed, a zero-render carrier check of the 35 songs through the new nets
  (the board's carrier rule plus D0's broken-output list). 11 or more failing carriers stop the run. The board run
  must reproduce it.

### The board run and the read, coded (U3, U4; 2026-12-02, zero renders)

- **The board stage, in order.** `board_retrain_run assign` (main venv; the only step that reads a song's player, from
  D0's pinned leak table; the built songs split 19 / 16) → `preview` (the demucs venv, CPU, 2 threads; then seal
  `_preview`) → `rebuild-di` (the demucs venv; bit-exact with the preview) → `carriers` (main venv; the preview's pass
  or fail, placement in whole ms, activity within 0.01) → `plan` (then seal `_plan`) → `search --shard 0/1 --first 2`,
  then `search --shard k/3` for k = 0, 1, 2 (`--rerun` once for a technical refusal) → `answers` (then seal
  `phase_board_entry_brd-rebuild-2` with both roots' hashes) → `render --shard k/3` (70 renders) → `score`. Then
  `board_retrain_read hold` → `page` (then seal `phase_board_read_brdt-1`, tell the user the songs were heard before,
  publish) → `read --answers FILE` → `outcome`. With a stop or a hold standing, `read` (no answers) codes BRDT-stopped
  or BRDT-held with no page.
- **The smoke preview (R3, review C's fix 1).** `preview --smoke [--limit 2]` runs the smoke root's nets.json
  (unsealed, no assignment) on the first two songs through both nets, by the same recipe and checks, and writes only
  the smoke root's smoke-preview.json. It runs before the board stage. The orchestrator pushes every seal; no script
  does (review C's fix 2).
- **The search is brd-rebuild's.** A stub-renderer test holds this run's records equal to brd-rebuild's run on a board
  song and to brdr-2's on a screen song (COMPARE_FIELDS), at the declared budgets for the board song.
- **The rebuild path is October's when given October's nets.** On real data, this run's rebuild call with C′ folds 0
  and 2 (fold 2 with brd-rebuild's re-EQ) rebuilds all 35 of brd-rebuild's stored DIs bit-exact (the demucs venv, torch
  2.14.0, 2 threads; `board_retrain_run reproduce`, a test that does not skip where numpy is).
- **D0's broken-output list as coded:** finite; 480,000 samples; −22.9 LUFS within 0.1; not silent; |r| with its own
  stem under 0.9 (not a copy); the 10-ms onset envelopes' best lag 0 frames; GCC-PHAT below 2 kHz 40 to 120 samples
  early, in the preview and the smoke preview alike. October's 35 stored DIs all pass (−73 to −52 samples, |r| at most
  0.36). The timing band was 40 to 80 until review A's note (2026-12-02): GCC-PHAT put the board truths' delay at 46 to
  86 samples, so 80 would fail a truth at 86.
- **Implementer calls (for review C):** assign.json and preview.json sit beside nets.json in the pairs folder (LAYOUT);
  the run-wide records under the board root's retrain/, each song's files under its own root's retrain/. The hold
  covers the searched songs (HOLD_RULE). A start that changes what sounds falls back; a technical refusal still standing
  after its one rerun is BRDT-stopped (P8). Letters are balanced within class for cards with the same letter groups (a
  card with two identical clips has one letter fewer) by Latin rotations, the cards of a class ordered by lender session
  first (N5); a repeat moves every group one letter on. Identical presets (by hash) share a letter like identical clips.

### The training pairs (N2 counted first)

| Group | DIs | Windows (5-s grid, every passing one) | Pairs a window | Pairs |
|---|---|---|---|---|
| one | GOAT player 1, 53 items (at most 8 windows an item, 400 in all) | 305 | 3 | 915 |
| two | GOAT players 2 and 4, 19 items, and 5 non-GOAT DI files | 343 | 6 | 2,058 |

- The disjoint count is 183 windows in group two (minimum 100) and 252 in group one with the cap (minimum 250). The
  implementer read "every passing grid window" as the overlapping grid; review A may switch it.
- **Exclusions, both nets.** Every DI file of the board's eligible pool (58 files, a superset of the board's, the
  screen's and the fresh clean songs); the board's DI bands whole; the board's lender sessions and bands; every sealed
  list; Silent Waves and Drowning; heavy bands; the 227 labels the board can draw as truths; as backings, any session
  an October net trained on. No window goes into a backing of its own session or band (amendment 6).
- **Presets.** Stored labels the board can never draw as truths (the capture sets' and the crunch labels above their
  set's median drive), none with a time effect on; 60% crunch, 40% clean, amps a third each.
- **The mix.** Guitar-to-rest uniform −6 to +4 dB, mid level −17 to −10 LUFS, mastered with probability 0.4, pan within
  ±0.15, built with the board's own mixdown and mastering.
- **Checks.** P1 (minimums, the leak table clear but for the selection rows, the plan re-derives), P2 (finite, −22.9
  LUFS within 0.1, no guitar or vocal in a backing), P3 (refusals at most 10%, six fresh re-renders to −60 dB, the
  render's lag a median of 52 ± 2 samples with 27 of 30 within ± 4), P4 (stems whole, the stem 40–80 samples after the
  DI on 95%, twelve mixes rebuild to the same hash, three product-path checks on the pair's own device to −60 dB).
  Every threshold is calibrated on the smoke run before review A (the review's amendments 2 and 3).
- **Disk.** Float32 throughout, about 13–15 GB; the mixes are kept only by their hash. Launch only with at least 30 GB
  free (N3); the guard is the board's 15 GB.

### The training (U2)

C′'s architecture from October fold 0 (its hash checked before and after), batch 12, 3-s crops, AdamW warm-up to 1e-4
then cosine to 2e-5 at step 4,500, the loss on the CPU, validation on 192 fixed crops of the other group at step 0 and
every 250 steps, the best step kept (0.2% rule, step 0 included), early stop after 1,500 steps without gain. Stop
rules: non-finite gradients (skip; reload after 25 in a row or over 20% of 200; stop after 5 reloads), divergence (1.15
× step 0 at two checks after step 500), the disk guard and the cap. The trainer refuses any output under C′'s folders.
**A kept step 0 on either net is BRDT-stopped** (the review's amendment 4). One training interpreter: the msst venv.

**On the CPU** (ledger `phase_board_retrain_trainer_cpu`, the orchestrator's technical call of 2026-12-02; the base
declaration is unchanged). The smoke run's MPS training stopped at P5: the first batch's gradient on MPS was 1.31% off
the CPU's (limit 1%, cosine 0.99995). On 8 real smoke batches against a CPU float64 reference, the CPU float32 gradient
itself was 0.2-1.6% off, and MPS showed a repeatable error in the last decoder biases (one batch 6.1% off, cosine
0.998). A CPU training step measured 1.0 s at batch 12 with 6 threads, about October's MPS rate. So the trainer runs on
the CPU with 6 threads; P5's two MPS-against-CPU checks are recorded as not run; step 0 must still beat the input-as-DI
baseline, and a kept step 0 still stops. Training never runs beside a render or a separation: the chain's train stage
needs data.DONE, and the trainer waits until none runs. The budget is unchanged (at most 4,500 steps a net, about 80
minutes a net with its validations).

The trainer, `learn/direc_stem.py` (`train --net stemfit-no1|stemfit-no24 --device cpu`, `eval`, `nets`; tests in
`tests/test_direc_stem.py`):
- **Input.** data.json only (the pairs step's output): each row's `id`, `group` (one, two), `net`, `cls`, the stem
  under stems/ (`stem_sha256`) and its window under windows/ (`window_sha256`), cut to data.json's target slice; every
  file is hash-checked on load, and data.json's leak hash must be leak.json's. A net trains on its `trains_on` group
  (each row naming that net) and validates on its `validates_on` group (no row in both).
- **Records.** `train/<net>/train.json` holds the declared recipe and kept rule before step 0, the P5 numbers (step 0
  against the input-as-DI baseline; on MPS, smoke root only, also the step-0 validation and the first batch's gradient
  against the CPU's), the threads, the wait, the validation curve and the kept step. best.pt (step 0's weights first), last.pt, step-NNNN.pt
  are plain state dicts `direc.load_model` reads, written atomically; SIGTERM saves last.pt and stops.
- **Stops.** A P5 failure writes STOPPED.json (exit 2). A finished run (the cap, the early stop, divergence) that kept
  step 0 is the R4 stop: STOPPED.json, exit 3. Non-finite, DISK GUARD and a signal stop early (exit 2), keeping best.pt;
  if no gain came first, that is "stopped early before any gain", never R4, and `nets` refuses it (review B's A2).
  Otherwise a finished run exits 0 with DONE. **The step cap is soft** (ledger `phase_board_retrain_soft_cap`, the
  orchestrator applying the user's rule "no arbitrary predefined limits; follow the evidence"): at 4,500 a run that
  still improves goes on, at the cosine's end rate, until the early-stop rule ends it; real faults still stop it; a
  kept step 0 is reported with its curve in the stop record (still no new net for the board stage). The smoke's
  `--steps` stays a hard stop. The CPU trainer's wait counts python programs only, so a watcher shell
  naming the trainer never blocks it (review B's A1). The chain records each trainer's pid and runs P6 after `nets`.
- **nets.json** refuses unless each net's data.json and leak.json hashes are today's and leak.json's is origin/board's
  `phase_board_retrain_pairs` `leak_sha256`; a run that stopped early is flagged. `eval` (P6) compares the kept net with
  October folds 0 and 2 on the held-out group by class: diagnostic only.
- **Smoke.** `--smoke` (learn/stem-pairs-smoke) alone allows `--steps` and `--val-every`; there a kept step 0 is
  flagged, not stopped, so the smoke writes nets.json.

### The read

- **Page brdt-1.** Every searched song as a first hearing, plus 2 repeats; three letters (brd-rebuild-2, brd-rebuild,
  brd-model), blind; identical clips share a letter; letters balanced within class (and class × session where it
  can). A fallback song is left off the page and counted (O4). The user is told before the sitting that the songs and
  two of the three clips were heard before (amendment 8d).
- **Deciding row.** brd-rebuild-2 over brd-model at 90%. Power with a tie rate of 1/11: at a true share of 0.667, 0.541
  on 24 songs, 0.607 on 29 and 0.677 on 35.
- **Beside, never deciding.** brd-rebuild-2 over brd-rebuild (section 7's branch); the recognition check, brd-rebuild
  over brd-model against the same clips on brdr-1 and brdr-2 (amendment 8a); the product row, the fallbacks counted as
  ties (amendment 8c); clean and crunch; by net, session and root; the score with its halves.
- **The hold**, unchanged: the score's 90% interval wholly above 0 with a mean of +0.10 or beyond means no page.

| Cell | When | Then | Current best |
|---|---|---|---|
| BRDT-stopped | A coded stop, a kept step 0 included | Section 7 item 1 | brd-model |
| BRDT-held | The score holds | Effect by the score; section 7 item 1 | brd-model |
| BRDT-void | Under 85% answered | Finish the page | brd-model |
| BRDT-above | Heard above brd-model | Current best on used built songs, provisional; real songs, then the fresh clean confirmation (brd-model restored if it fails), then the product net | brd-rebuild-2 |
| BRDT-unknown | Not known by ear | Report; section 7 item 3 if heard above brd-rebuild, else item 1 | brd-model |
| BRDT-below | Heard below | Dropped; section 7 item 3 if heard above brd-rebuild, else item 1 | brd-model |

**Section 7.** Item 1: keep October C′ and run the confirmation page on the 12 fresh clean songs (no training); if it
does not confirm, park the DI branch, option 2 next. Item 3: one more round with more GOAT windows and a crunch-led
draw. The branch follows the coded cell and the ear only; the nets' losses never pick it.

**The home-ground note** (printed with every cell): built songs only; the nets start from October weights; training
guitars from the same dataset as most board songs, never the same player for a song; the selection row; the board's
own DI form as the target; these songs heard twice before (a win here is provisional until the fresh clean songs and
the real songs confirm it); class and session confounded.

### Ledger phases

`phase_board_retrain` (this declaration), `phase_board_retrain_pairs` (plan and leak hashes, before any render),
`phase_board_retrain_nets` (before any board step), `phase_board_retrain_preview` (before the plan),
`phase_board_retrain_plan` (before any search render), `phase_board_retrain_stop` (BRDT-stopped),
`phase_board_entry_brd-rebuild-2`, `phase_board_read_brdt-1` and `phase_board_read_brdt-1_outcome`. The data folder `learn/stem-pairs` under
the data root joins the cleanup protection list.

## T4b: brdr-3, a confirmation page on fresh clean songs (declared 2026-12-03)

**Declared 2026-12-03** (ledger `board` `phase_board_rebuild_page3`). **Read 2026-12-05: BRDR-above** on the 9 deciding songs (7 / 0 / 2, share 0.778, 90% [0.504, 1.051]); audited, CONFIRMED WITH CORRECTIONS (`phase_board_read_brdr-3_outcome`). brd-rebuild is the current best for clean built songs only; brd-model stays the current best elsewhere. Every win is load-bearing, and the win sits on one backing session on all four pages (17 / 2 / 1 against 11 / 0 / 8, pooled). Next: the real-song step, its judging method planned first.
- **Why.** brdr-1 and brdr-2 read BRDR-unknown, and brdt-1 (the retrained nets) read BRDT-unknown. Pooled, the clean
  songs leaned toward brd-rebuild (12 / 1 / 2 at 95%), but that row was beside, and class was confounded with the
  backing session.
- **The decision.** The user (2026-12-03) chose a confirmation page for brd-rebuild (October C′) on fresh clean songs.
- **Code.** `learn/board_rebuild3.py` (the core: the leak rule, the gate's form, the outcome, the declaration) and
  `learn/board_rebuild3_run.py` (the draw, build, separation, model path, preview and gate, and page 3's adapter). The
  steps from `folds` on are `learn/board_rebuild2_run.py`'s, unchanged, through that adapter.
- **Tests.** `tests/test_board_rebuild3.py` and `tests/test_board_rebuild3_run.py`.

### The gate, answered

1. **Board entry.** brd-rebuild (October C′), read `brdr-3` on fresh clean built songs with true DIs; one preset per
   song from the song alone.
2. **Product change.** If heard above brd-model, clean songs' presets come from rebuild-then-search. The scope is the
   user's call.
3. **Cheapest.** The 12 fresh clean songs: about 3,600 renders and 12 separations, with no training.
4. **Next, declared up front.**
   - Heard above: brd-rebuild becomes the current best for clean songs, then the real-song step. A confound-breaking
     page may come before any product routing.
   - Not known or below: the DI branch is parked, and review option 2 is next.
5. **End to end.** Page `brdr-3` by ear against brd-model, heard against the song.

### The songs, and the confounds named up front

**The songs.** Every eligible clean unit not on a DI file of the board's or the screen's songs: 12 songs, one DI file
each. They follow the board's draw rules: the true preset is a stored label from another DI file and player, no label
twice, and the amps as even as the pool allows.
- **Departure (counted).** Two pairs share a lender section. The board's "no section twice" would cap the page at 10,
  and the spec is all 12.
- **The truth labels** take the board's own exclusions.

**Confound 1, session.** All 12 songs are clean and sit on two of the three backing sessions, **7 / 5**. None is on the
crunch session, so "clean" cannot be told apart from "those backings". It is read beside, by session.

**Confound 2, fold.** The 7 songs on the session K3 fold 0 holds can use only **fold 0**, the sibling net; the other 5
use fold 2, the net the product would ship. It is read beside, fold 0 against fold 2.

**Home ground.** These are built songs on this plugin, with C′ trained on its renders. A win says nothing yet about
real records.

### How the songs are made, and the gate

Each step is sealed before the next:
1. **The draw.** Sealed as `phase_board_rebuild_page3_draw`.
2. **The build.** The song and its truth control, by the board's own code.
3. **The separation.** The product's X-LANCE stem, one at a time, never beside renders.
4. **brd-model's preset.** The product's model path at 0.7.130 (answers, render, pick), with `product_path.py` and
   `model_preset.py` checked unchanged. Sealed as `phase_board_rebuild_page3_models`.
5. **The preview, at zero renders.** Both C′ folds are rebuilt for every song. D0's leak rule, extended to these songs,
   picks the fold (a test reproduces D0's own leak table for the 36 board and screen songs), with amendment 1 applied.
   Then the board's carrier rule runs on the chosen fold.
6. **The gate.** The preview is sealed as `phase_board_rebuild_page3_preview`. `folds`, `rebuild-di` and `carriers` must
   reproduce it.

**What stops the run, and what is only reported.** The user's standing rule: there are no made-up limits.
- **The run stops only on real faults:**
  - a carrier differing from the sealed preview;
  - a first-two lag beyond ±96 samples (misaligned audio);
  - a leak;
  - broken audio, a crash, or the disk guard.
- **Counts are reported.** A song the preview fails falls back to brd-model's preset, plays on one letter, stays out of
  the read and is counted. There is no count stop.
- **The only decision rule** is the read's 90% cell.

brd-rebuild's search, start, amp, lag 0, nets, recipe, the hold rule, `BRDR_TABLE` and the home-ground note are
unchanged.

### The read

**The page `brdr-3`.**
- The 12 songs as first hearings and 2 repeats (both clean, two different songs), 2 letters, blind.
- **The letters are balanced** within class × session: brd-rebuild is on letter A for half the two-letter cards. This
  uses `build_read_page_n`, brdt-1's.

**The deciding row** is the 12 alone, at 90%, coded by `BRDR_TABLE`.

**Beside, never deciding:**
- by session;
- fold 0 against fold 2;
- clustered by session and by truth source;
- **the pooled clean row across the four pages at 95%:** brdr-1, brdr-2, brdt-1's brd-rebuild-over-brd-model cards,
  and brdr-3. A song heard on several pages is one cluster.

**Power on 12 songs** (tie rate 1/11): the chance of reading "heard above" by true share.

| True share | 0.50 | 0.60 | 0.682 | 0.70 | 0.75 | 0.80 | 0.833 | 0.85 |
|---|---|---|---|---|---|---|---|---|
| Heard above | 0.05 | 0.19 | 0.39 | **0.45** | 0.62 | 0.78 | 0.87 | 0.91 |

brdr-3 is underpowered for shares under about 0.8, so "not known" is not evidence of no effect.

### The amendment, before the draw (2026-12-03)

The code review passed with amendments. They sit in an append-only phase, `phase_board_rebuild_page3_amend`; the
declaration is not edited.
1. **Amendment-1 songs leave the deciding row.** A song that amendment 1 moves from fold 0 to fold 2 (fold 2 saw its
   backing session) is read beside, never deciding:
   - its tag goes in the page's key;
   - its cards leave the deciding row, and the first hearings are counted without it;
   - it is shown beside as "flagged (amendment 1)", and the page is also shown with it;
   - it is out of brdr-3's part of the pooled clean row and out of the 95% rows.

   The deciding row is the 12 less any such song.
2. **The session and fold rows are also given at 95%,** beside, over the deciding cards.
3. **Confound 3, true presets.** The DIs and backings are fresh, but most true presets are not. In the review's draw,
   9 of the 12 are also true presets of screen songs, which brdr-2 and brdt-1 heard. `draw.json` counts them, and the
   outcome carries the count.
4. **The count stop is never used.** The third declared stop reason (a count stop) never fires, under the user's
   standing rule.

**Smaller fixes:**
- the leak rule is "made general", not "unchanged": its rows equal D0's on all 48 songs;
- in the pooled row the point is the card mean, with the interval clustered by song;
- on a one-class page the repeats come from two-letter cards;
- `model` checks the frozen code first;
- a hold by the score goes to the user, and is not a result.

### What runs when

The code and a short review come first. Then, from a frozen tree:
1. `draw`, then seal `phase_board_rebuild_page3_draw`.
2. `build --shard k/3` (the songs and their controls).
3. `separate` (12 runs; MPS; never beside renders).
4. `model`, then `models`, then seal `phase_board_rebuild_page3_models`.
5. `preview` (demucs venv, CPU), then `preview-gate`, then seal `phase_board_rebuild_page3_preview`.
6. `folds`, `rebuild-di`, `carriers`, `plan`, then seal `phase_board_rebuild_page3_plan`.
7. `search --shard 0/1 --first 2`, then `search --shard k/3`.
8. `answers`, then seal `phase_board_rebuild_page3_entry`.
9. `render --shard k/3`, `score`, `hold`.
10. `page`, then seal `phase_board_read_brdr-3`.
11. The sitting, `read`, the audit, and `phase_board_read_brdr-3_outcome`.

## Real-song step: cardcheck-1, the card check (declared 2026-12-05)

**Declared 2026-12-05** (ledger `board` `phase_board_cardcheck`). Nothing selected, staged, rebuilt, rendered or heard
yet. Phase 1 of the real-song plan, with its review's binding amendments A1 to A9.
- **Why.** brd-rebuild chose each preset by rendering through a C′ DI rebuilt from the song's X-LANCE stem and matching
  that stem. A real-song card through the same C′ DI, placed in "Song minus stem", plays exactly the audio the search
  optimised (`REAL_CONFOUNDS` item 5). So before any real read of this entry counts, the card itself is checked by ear
  on built songs whose answer is known.
- **Code.** `learn/board_cardcheck.py` (the core: the selection, the rows, `BRDK_TABLE` and its guard, the limits, the
  declaration), `learn/board_cardcheck_run.py` (select, rebuild-real, cardsets, screen, render) and
  `learn/board_cardcheck_page.py` (the two pages and the read).
- **Tests.** `tests/test_board_cardcheck.py`, `tests/test_board_cardcheck_run.py`, `tests/test_board_cardcheck_page.py`.

### The gate, answered

1. **Board entry.** brd-rebuild's real-song row. cardcheck-1 directly unblocks it: no real read of this entry can be
   interpreted through a circular card.
2. **Product change.** None by itself. If the later real read is heard above, generate gains rebuild-then-search for
   clean songs (the scope is the user's call).
3. **Cheapest.** About 210 renders and one sitting of two short pages, before any real search.
4. **Next.** `BRDK_TABLE`: follows leads to Phase 2 (`brdr-r1`); flips or bad lead to `brdr-4`, and the DI-free options
   go to the user.
5. **End to end.** The card is judged by ear against known truth; the later real read is by ear against the real song.

### Part 1, the real cards (Keep/Drop, the scope layout)

One card a real song: the Song and one Version, brd-model's sealed preset through the C′ fold-2 carrier in "Song minus
stem". The 5 real songs of board version 2 (recipe `cprime-xlance`), and Autumn Leaves twice, X-LANCE-backed and
Moises-backed (recipe `cprime-moises`, from the staged Moises files), marked "not yet scoped" in the key only. The
answers: Keep; Drop: missing or wrong notes; Drop: other instruments changed; Drop: guitar processed or broken; Not sure;
and a note. Only Keep keeps.

### Part 2, the known-truth check (the read layout, two letters, blind)

Built songs carded the real way: the X-LANCE stem, the backing the Song less the stem, brd-rebuild's own C′ carrier
(A9: each card's carrier and stem are the ones the search used, by sha256), brd-rebuild against brd-model.
- **Known truth (A1).** A song counts only if every hearing on brdr-1, brdr-2, brdr-3 and brdt-1 picked the same entry
  with no tie (re-hearings and repeats included) and the half-B score agrees in sign. Every truth-model song is taken
  (10: 4 clean, 6 crunch); each is paired with a truth-rebuild song of the same class nearest in |ln J0| on half B,
  without replacement, then across classes where a class runs out. 20 songs on the page (truth-rebuild 7 clean, 3
  crunch; 3 cross-class pairs; the residual class imbalance, clean -3 and crunch +3, recorded), and 2 repeats. The
  letters are balanced within class and side.
- **Rows (A2).** Agreement (the card's answer matches the song's truth), a_m (the truth-model side, where circularity
  shows), a_r (the truth-rebuild side) and the lean (the share for brd-rebuild over every card; 0.5 if the card is
  fair). Each has the 90% delete-one-song jackknife interval against 0.5, by class and by fold beside.
- **The score screen first (A6).** Zero listening: both entries through each known-truth song's own carrier and, where
  that fold saw neither the DI nor the backing session, the other fold's (9 of 29 left out). The card's own order by
  the score, ln J0(card vs Song) on each half, predicts a_m, a_r, the agreement and the lean before the sitting; the
  prediction goes into the user update. The ear decides. The page plays the own carrier (A9).

### BRDK_TABLE (precedence top to bottom; the current best unchanged in every cell)

| Code | When | Next |
|---|---|---|
| BRDK-void | Under 85% of either page answered | Finish the page |
| BRDK-bad | No X-LANCE-backed real card is Keep | If the Moises card is Keep: ask for Moises stems and rebuild part 1. Otherwise `brdr-4`, and the DI-free options go to the user |
| BRDK-inverted | Agreement heard below 0.5 | A fault audit of clips and letters; if no fault is found, the BRDK-flips next (A3) |
| BRDK-flips | The lean heard above 0.5 | No real read through this card counts: `brdr-4`, and the DI-free options go to the user |
| BRDK-follows | Agreement and a_m heard above 0.5, the lean not above | Phase 2 on the Keep songs (A7) |
| BRDK-unknown | Otherwise | Both rows reported; a decision agent picks more known-truth cards or Phase 2 marked unverified, which never changes the best or routes the product (A4) |

The guard covers all 108 states (read, keep, agreement, a_m, lean) and is tested to fail on a removed cell, a doubled
code, and follows without a_m.

**Printed limits (A8).** Only 4 clean truth-model songs exist, 2 of them flagged. The listener has heard every
known-truth song before (1 to 3 times). Built stems separate more easily than real ones, so BRDK-flips carries over to
real songs and BRDK-follows does not fully.

**The code review's amendments (2026-12-05, `phase_board_cardcheck_amend`, before any step ran).**
- Every row set carries a side-balanced lean beside the raw lean: the mean of brd-rebuild's share on the truth-rebuild
  songs and on the truth-model songs. The raw lean is labelled "not centred (sides n_m/n_r)" where the sides differ
  (the screen's eligible and other-fold sets). The page's sides are 10 / 10, so the lean BRDK_TABLE reads is centred.
- The outcome prints the rows by class and by fold, as A2 says.
- The page step checks the real cards first: with no passing real carrier it writes nothing.
- Each card's place.json is pinned to cardsets.json. A crash inside one song's screen leaves that song's clips: move
  them aside before the rerun. The user update before the sitting carries the aggregate prediction only.

### What runs when

The code and its review come first. Then, from a frozen tree:
1. `select` (zero renders), then seal `phase_board_cardcheck_songs`.
2. `rebuild-real` (the demucs venv, CPU: 7 forward passes).
3. `cardsets` (zero renders).
4. `screen` (196 renders), then seal `phase_board_cardcheck_screen`; the prediction goes into the user update.
5. `render` (14 renders: the real cards).
6. `page`, then seal `phase_board_read_cardcheck-1` (both keys) before publishing.
7. The sitting, `read`, the audit, and `phase_board_read_cardcheck-1_outcome`.

### Outcome (2026-12-05): BRDK-flips, by the score

The screen (188 renders) predicted the card's lean toward brd-rebuild on 19 of 20 page songs (a_m 0 / 10, lean 0.95,
heard above; the other fold the same). The user agreed that a C′ real-song card is unfair, so the ear check was not
run and neither page was published (`phase_board_read_cardcheck-1_outcome`, decided by the score). Next: `brdr-4` plus
the crunch split search. Meanwhile brd-rebuild's presets for the 5 real songs (`learn/board_rebuild_real_run.py`:
fold 2's C′ card as the carrier, the excerpt's X-LANCE stem as the target, from brd-model's sealed preset on its amp;
`phase_board_rebuild_real_presets`) go to the user, who compares them with brd-model's in the plugin. That is not a
board read.

## The board renders on Morgan Amps Suite X (2026-12-05)

> **Status, 2026-12-13.** The edition switch below describes the original run.
> New renders require X. The parity run now stops before accessing songs or rendering.
> The sealed comparison and recipe remain available as historical evidence.

The user retires the original Morgan Amps Suite, so every board render moves to Morgan Amps Suite X (MASX 1.0.0).
X rendered exact silence through our host until its engine got one turn of the main run loop after its first render;
learn's bounded server now gives it that turn (docs/measuring-against-the-plugin.md). Learn renders X by default
(`learn/morgan_edition.py`; `NDSP_MORGAN_EDITION=original` while the original is installed) and reads presets from X's
folder. Records rendered from now on carry `render_path` "x"; sealed records keep "original".

- **Carry-over** (`learn/board_x_parity.py`, ledger `phase_board_x_parity`, 272 renders): the five sealed entries'
  presets (brd-now, brd-model, brd-ceil, brd-rebuild, brd-rebuild-2) on their 77 built entry-songs, re-rendered on X by
  the board's own render and judged against the stored truths. On the ln scale the largest per-song shift is 0.019 and
  each entry's mean ln against Cen moved by at most 0.0006, against the 0.05 ln floor of what the score reads (the
  largest absolute J0 shift is 0.0101); the sealed scores and reads stand. brd-model on X against the original:
  -52.4 dB relative, -0.007 LU, J0 0.009 between them. Real-song clips and the brdr/brdt page renders were not
  re-rendered: they carry over by the same render path. The ledger declares the carry-over (`phase_board_x_carry`):
  a read may play sealed "original" records beside new X ones (`board.path_carry`); new records carry X's
  `render_path` {bundle, version, server_sha256} (`board.RENDER_PATH`, from `morgan_edition.render_path`).
- **Recipe** (`phase_board_x_recipe`): part C's render recipe re-sealed for X; `direct_stems.check_recipe` reads it on X.
- **Change warmup:** on X a render after a setting change in a reused process first renders 1 s of its input and
  discards it; the board's kept render repeats its priming state and is not warmed.
- **Not at parity:** reverb, doubler and delay sound different on X (J0 up to 1.2, 3.95 and 0.09 on three presets).
  No board preset turns them on; anything that does (brd-fx, T5) is measured on X.

## Next tracks (2026-12-05)

Declared 2026-12-05 (U0) from the next-tracks plan and its independent review (PASS WITH AMENDMENTS, binding
amendments 1 to 12). Ledger: `phase_board_rebuild_page4`, `phase_board_split`, `phase_board_realamp`,
`phase_board_scorecheck` (`board.next_tracks_declarations()`; a test holds the ledger equal to the code). Nothing
drawn, built, rendered or heard by U0.

### The gate, per track

| Track | Board entry | Product change | Cheapest | Next | End to end |
|---|---|---|---|---|---|
| T-A, brdr-4 | brd-rebuild (confirms an existing entry: a drift signal, named) | clean songs route to rebuild-then-search (fold 2), the user's scope | 24 clean songs on backings fold 2 never saw; asked again once the census is sealed (amendment 8) | `BRDR_TABLE`, with brdr-4's own next text and the session split (amendment 10) | by ear, against brd-model |
| T-B, brd-split | the new entry brd-split, read brdp-1 | crunch songs get the split preset | a score screen of about 56 renders picks the variant, then a page sized to decide (amendment 5) | `BRDP_TABLE` | by ear, against brd-model |
| T-C, brda-1 | brd-rebuild's clean real row and brd-split's crunch real row | settles whether clean routing reaches real recordings | the census: zero renders, zero downloads | the count and its power, then `BRDA_TABLE` | by ear: the preset through the true DI in the real backing |
| T-D, brdq-1 | none until the user rules a row "by the measure" may move the board | none | stage 0 zero renders | `BRDQ_TABLE` (in `learn/board_scorecheck.py`, unit D1) | no: a score |

T-D starts only on the user's yes (amendment 3).

### Names and tables

- **brd-split** (`board.SPLIT`, pair `SPLIT_PAIR` over brd-model): brd-rebuild's search on brd-model's linear block
  (V1; V1' the mirror, `step1_only` at 200). Its read **brdp-1** is coded by `BRDP_TABLE`: BRDP-held, BRDP-void,
  BRDP-above (brd-split the current best for crunch built songs), BRDP-unknown, BRDP-below; 7 states, guarded by
  `brdp_table_problems`. No BRDP cell ends in `-split` (already a cell suffix).
- **brdr-4** (`READ_REBUILD4`): brd-rebuild over brd-model, coded by `BRDR_TABLE` by its pair.
- **brda-1** (`READ_REALAMP`): two pairs on one page, one per class row (`REALAMP_ROWS`: clean brd-rebuild over
  brd-model, crunch brd-split over brd-model). Its table `BRDA_TABLE` is keyed by the read id in `READ_TABLES`
  (amendment 7), so a brda-1 code never resolves through `BRDR_TABLE`: BRDA-none (the row has no song, or brdp-1 did
  not call the crunch row), BRDA-void, BRDA-above (the row's first entry the current best for its class on real-amp
  songs), BRDA-unknown, BRDA-below. No hold. `CLEAN_ROUTING` holds the plan's routing table for the user.
- **brdq-1** (`READ_SCORECHECK`): declared by name only.

### The code after U0 (2026-12-06)

- **B1, brd-split's space** (`learn/board_split.py`): the gain and linear blocks split C1a's step-1 space exactly; V1,
  V1', the composites and the variant screen's rule are coded and tested. `board_search_run.stage` and `step1` take a
  `space` (none: the pinned search, the record unchanged) and `step1_answer`; the rebuild pages' adapter supplies the
  entry, the pair and the space. The orchestrator's scope change of 2026-12-06 (after an independent crunch-route
  review, and the user: "I don't want to rely on heuristics"): brd-split's search run, its screen and any half-way
  composite are not built or run.
- **A1, the backing builder** (`learn/board_backing.py`): the session rule, the window rule, a donor's stored parts on
  a section no page has used, a new session's parts by the ladder's own mix code (it rebuilds stored builds sha256
  for sha256: `learn.board_rebuild4_run backing-check`), the song with its first check, the scope cards.
- **A2, brdr-4** (`learn/board_rebuild4.py`, `learn/board_rebuild4_run.py`; ledger `phase_board_rebuild_page4_code`):
  the sessions (`sessions`, `scope`, `scope-answers`, sealed `_sessions`), the draw (24 songs, 4 sessions of 6, the DI
  files balanced over their former session, amps 2/2/2 a session, no (DI, label) pair of an earlier page, fold 2 for
  every song), the build, then page 3's steps and the shared steps through `Page4`: the letters balanced within
  session (`board_page.balance_letters_n` with `restart`), the move tally, the sessions' rows at 95% and amendment
  10's line, the five-page pooled clean row. Separations, searches and the page wait for `phase_board_rebuild_page4_go`
  (amendment 8). brdr-4 is coded by its own table, `BRDR4_TABLE`, keyed by its read id (the orchestrator's decision;
  ledger `phase_board_rebuild_page4_table`): BRDR_TABLE's codes, but a BRDR-unknown keeps brd-rebuild's one-session
  clean claim and only BRDR-below returns built clean to brd-model.

### The current best, per class

`board.current_bests` keeps one best per (kind, class) slot: built clean, built crunch, real clean, real crunch. A read
moves the slots its page covered (`READ_SLOTS` by read id: model-1 every slot, brdr-3 and brdr-4 built clean, brdp-1
built crunch; brda-1 by class row). A coded read moves a slot only when the slot's best is one of its pair. On the
reads so far it gives brd-rebuild for built clean songs and brd-model for the rest, as the north star's board says.
The old `current_best` refuses a brda-1 row. The board table prints the slots each best holds.

### The render path (amendment 1)

Every render record, entry, score and page key records `render_path` ("original" or {bundle, version,
server_sha256}); a record with none is "original", so sealed files are never edited. A read refuses when the key,
the entries, their scores and the clip records do not share one path (`render_path_refusal` over `read_path_docs`,
called by `board_page` and the rebuild pages' read). No render starts until the X check has run or the user names
the path for that step.

### The census (C1)

`learn/board_realamp.py` (rules) and `learn/board_realamp_run.py` (`census`, `seal`): zero renders, zero downloads.
Tiers: the label table's parts; the kept parts of held-out sets 1 to 3; sets 4 and 5 in their own tier, unspent until
the user says yes. There is no song bar (amendment 2): the census reports the count by tier, class and fold, and the
power at the count (`census_power`, shares 0.70, 0.75 and 0.80, tie 0.1, "underpowered at n" where the power at 0.75
is under 0.5). C′ folds 1 and 3 are pinned (`board_rebuild.NETS_REAL`, re-EQ none) after the fit records show no
checkpoint was chosen on its own held-out bands (amendment 6); the count is printed with and without them, with a
fold-2-only row beside. Vocals are silent by a bleed-relative rule (`VOCAL_RULE`); the count with the vocal rule
left to the scope page is printed beside. Parts of sessions or bands released into training on 2026-10-28
(`cc_pool.refuse_test`: never a test again, the user's rule) are out; the count if they were allowed is printed
beside. census.json stays private; `phase_board_realamp_census` holds its sha256
and counts only.

### The census, sealed (2026-12-05, `phase_board_realamp_census`)

Zero renders, zero downloads, 30 s on 4 CPU workers. Usable real-amp parts after every rule and at most 2 a session
(clean / crunch): the label table 12 / 0; with held-out sets 1 to 3, 18 / 3; with sets 4 and 5 (unspent), 20 / 6.
Without folds 1 and 3: 8 / 3 and 10 / 6. The clean counts need folds 1 and 3 for 10 parts. Power at the clean count
of 18 (tie 0.1): 0.59 at a share of 0.70, 0.77 at 0.75, 0.91 at 0.80; the crunch row is underpowered at 3. Beside:
with the vocals left to the scope page, 29 / 4 and 31 / 8; with the bands released into training on 2026-10-28
allowed, 22 / 7 and 26 / 11. The fit records show no C′ checkpoint chosen on its own held-out bands; the pinned nets
match; the sealed-list overlap of the counted parts is zero.

### C2: intake, build, scope, entries, cards and the read brda-1 (code only, 2026-12-05, `phase_board_realamp_c2`)

`learn/board_realamp_run.py` adds the steps after the census; `learn/board_realamp.py` holds the rules (`SONG_RULE`,
`CARD_RULE`, `READ_RULE`) and `c2_declaration()`, which the ledger holds as `phase_board_realamp_c2`. Nothing intaken,
built, separated, searched, rendered or heard yet.

- **Tiers.** The default is the label table plus held-out sets 1 to 3 (18 clean / 3 crunch on the census). Sets 4 and
  5 come in only with `--tier set45`, and the released bands only with `--allow-released`: both are the user's yes.
- **The Song** (an input file only, no render): the part's amp tracks summed at their recorded balance, placed centred
  3 dB under everything else (the board's exposure, on the mid's LUFS) in the session's other tracks (the other
  guitars as recorded, no vocal track), mastered by the board's own step (p 0.5, the draw seeded by the tag). The mix
  before mastering equals the backing plus the placed amp track to 1e-6, and `board_build.place_mix`, unchanged (its
  source is pinned by a test), replays the Song from the stored parts sha256 for sha256 (amendment 9 c).
- **The scope page:** Song-only cards in the regular layout, answers Keep, Drop: singing, Drop: buried, Drop: processed
  or broken. Only Keep stays in; the verdicts seal the set.
- **The entries** see the Song only: the X-LANCE stem, brd-model by the product path, then brd-rebuild (clean) through
  the song's leak-free C′ fold, fold 2 where it is leak-free; folds 1 and 3 by their pins
  (`board_rebuild_run.net_checked_pinned`). The crunch row runs only on brdp-1's call and once brd-split's search
  (unit B1) is wired; until then it is BRDA-none.
- **The card:** each preset through the true DI, moved by the measured lag, levelled to the amp track and placed in the
  exact backing with the Song's gains and master. Nothing on the card came from the search. J0 against the amp track
  sits beside, by the score.
- **The read:** per class row at 90%, coded by `BRDA_TABLE`, no hold. Beside: the power at the actual count, clustered
  by band and session, by fold with the fold-2-only row, by source and tier, seen_by, bleed, the move tally
  (amendment 11), the score's halves. Every record carries `render_path`; the page and the read refuse mixed paths.

**After the C2 code review (PASS WITH AMENDMENTS, 2026-12-05; `phase_board_realamp_c2_amend`).**
- *Render path (binding 1).* `model`, `search` and `render` refuse until origin/board holds brda-1's render-path
  decision (`phase_board_realamp_render_path`: the path and its source, the X check's outcome or the user's named
  path). Every renderer they open must report that path before its first render (`PathGate`; a renderer with no
  `render_path` is the original plugin's). Each card records its renderer's path; brd-model's renders run under the
  same gate (`model-render`, product_path unchanged) and write render_path.json, which models.json carries.
- *Band report (binding 2, reporting only).* Each row that runs prints the share by band, the row without the largest
  band, the row clustered by band and the power at the band count. On BRDA-above or BRDA-below the cell and the board
  line say whether the band-clustered row agrees.
- *Taken from the notes.* A double-take note on the scope cards and a beside group; each card's lag re-estimated beside
  (flagged beyond 1 ms); `fold-smoke`, a CPU check of every pinned C′ fold; a render slot held before brd-model's
  renders.
- *Decisions (the orchestrator).* The clean row runs now, crunch BRDA-none until brdp-1 calls it; brd-split wired after
  B1; the Song's calls accepted; sets 4 and 5 in (the user's yes), the released bands out.

## brd-dyn: crunch dynamics, the premise check first (declared 2026-12-06)

Ledger `board` `phase_board_dyn` (U0 of the brd-dyn plan, after its independent review: PASS WITH AMENDMENTS, A1 to
A13 binding; the orchestrator's calls O1 to O4, Q1 and Q2). Code `learn/board_dyn.py` (the names, the four tables, the
level rules, the declaration), `learn/board_dyn_check.py` (P1, the only brd-dyn module that reads the truth) and
`learn/board_dyn_chain.zsh` (the launcher's `premise` stage). Nothing rendered yet.

### The gate, answered
| # | Answer |
|---|---|
| 1 Board entry | **brd-dyn**: brd-rebuild's pipeline with a level stage learned on a frozen C′. Reads **brdd-1** (built crunch, against the crunch slot's best) and **brdd-2** (built clean, against the clean slot's best when the page is made) |
| 2 Product change | Heard above on crunch: crunch songs get brd-dyn's preset. Clean changes only on a heard win; otherwise it keeps its best |
| 3 Cheapest | P1: two oracle rows on the 14 stored crunch songs (at most about 7.5k renders) before any trainer code (O1) |
| 4 Next | `DYNP_TABLE`: no-carrier drops the route for crunch (to the user); carrier-only goes to the user; level runs P2 (`DYNF_TABLE`), then P3 (`DYNS_TABLE`), then the pages (`BRDD1_TABLE`, `BRDD2_TABLE`) |
| 5 End to end | P1's rows read the true DI: they are drift-signal diagnostics that gate the training, never results. The entry is judged by ear on fresh songs |

### The entry
brd-dyn's rebuilt DI is C′(stem) × 10^(g(t)/20): C′ frozen, g in dB on 5-ms frames interpolated to samples, predicted
by a small net (three 1-D convolutions and a two-layer bidirectional GRU) from the whole 10-s stem, before the board's
carrier rule. Two nets split by GOAT player (`dynfit-no1`, `dynfit-no24`). The recipe name is `cprime-dynfit`. Nothing
in it is set by hand on a board song; its kept step is chosen on a selection half of held-out players (A3).

### P1, the premise check (`phase_board_dyn_premise`)
On the 14 stored searched crunch songs (13 on one backing session, 1 on another; board and screen roots), brd-rebuild's
search, unchanged, through two oracle carriers. Each answer is then scored through the true DI against the true guitar
on half B (2 renders a song), against brd-model's stored half-B J0:
- **dyn-true-di**: the stored true DI, levelled as every carrier, exempt from the placement check only (Q2: it is aligned
  by construction; brd-ceil searches it at lag 0). It must still pass finite, length and activity.
- **dyn-true-level**: C′'s stored output times the gain that makes it carry the stored true DI's 5-ms level (Q1, a′: the
  stage's own loss optimum, refined before the carrier rule; the check is within 0.5 dB, median over active frames),
  then the full carrier rule. It runs only on DYNP's call (dyn-true-di at -0.10 or beyond).
- Before any search: the carrier rule on brd-rebuild's stored rebuilt DI reproduces its stored carrier bit-exact (zero
  renders), and brd-rebuild's start reference on the first two songs is reproduced on X within the X carry's per-song
  floor, 0.0194 ln (A6; 4 renders). A song whose carrier fails is dropped from both rows; 3 or more dropped stops P1.
- Beside, never deciding: the split by amp (brd-model's amp is the truth's on 5 songs) and by session, half A, the
  search's own view through its carrier, brd-rebuild's stored row, the carriers' level figures (quiet, loud, crest,
  1-ms spread, the 5-ms error against the stored DI and against the true-DI row's carrier).

Measured before any render (zero renders, on the stored files): the oracle gain lands within 0.006 to 0.06 dB of the
target before the carrier rule. The carrier rule's levelling step (a static EQ toward the average guitar) then moves
the 5-ms envelope again: the level row's carrier sits 0.3 to 1.2 dB (median) from the true-DI row's carrier. Both rows
pass through the same levelling, so their gap stays readable. Two true DIs are placed 3 to 4 ms off by the placement
measure (exempt, Q2). One level carrier fails the activity check (half B 0.795 against 0.8), so that song is dropped
from both rows: P1 runs on 13 songs.

### DYNP_TABLE (the mean alone, -0.10: a lenient premise gate, A5)
| Cell | When | Then |
|---|---|---|
| DYNP-stopped | a coded P1 stop | nothing proceeds; to the orchestrator |
| DYNP-no-carrier | dyn-true-di above -0.10, also on the right-amp songs | no training; route 1 is not yet called dropped: dyn-true-di is the true DI after the carrier rule's re-EQ toward the average guitar, not the raw DI. To the user: the raw-DI row (priced, about 3.45k renders, on a yes only), else route 2; the true-amp row as the amp lever's test |
| DYNP-no-carrier-amp | dyn-true-di above -0.10, but at -0.10 or beyond on the right-amp songs (A4) | no training; the same note on the carrier rule; to the user: a song-only amp choice through the carrier (priced), the raw-DI row (priced), or route 2 |
| DYNP-carrier-only | dyn-true-di at -0.10 or beyond, dyn-true-level above it (also on the right-amp songs) | no level stage; to the user: a crunch-led whole-net fine-tune or route 2 |
| DYNP-carrier-only-amp | as above, the level row at -0.10 or beyond on the right-amp songs | to the user: the amp choice through the carrier, the fine-tune, or route 2 |
| DYNP-level | both at -0.10 or beyond | P2 (A13: the user told first) |

### After the code review (PASS WITH AMENDMENTS, 2026-12-06; `phase_board_dyn_amend`)
`phase_board_dyn` stays as declared; `phase_board_dyn_amend` holds the code's declaration after the review, and the
plan step compares both.
- **The carrier rule's re-EQ (amendment 1).** The board's carrier rule levels every carrier with a whole-signal EQ
  toward the average guitar and the LUFS step. dyn-true-di therefore searches the true DI after that EQ, while brd-ceil
  and the score use the raw DI; on the stored songs the rule alone adds about +2.8 dB (median) of quiet-frame fill to
  a perfect carrier. The two drop cells now say so, and offer the raw-DI row **dyn-raw-di** (the stored true DI with
  the LUFS step only, the same search and score, about 3.45k renders) before route 1 is called dropped. It runs only
  once `phase_board_dyn_raw_di` holds the user's yes, is never run by the chain, and is printed beside DYNP, never
  deciding it. rows.json also holds, at zero renders, the true-DI carrier against the raw DI, brd-rebuild's stored
  carrier against raw C′, and the oracle gain's range and largest frame-to-frame step.
- **Render path (amendment 2).** Every start, search and score record carries its render path; repro, search and score
  refuse a path other than the plan's; the outcome refuses mixed paths over everything it reads (the X carry mapped).
- **PIDs (amendment 3).** The chain records its own PID, its caffeinate's and every python step's; a failing shard
  stops the chain, and STOPPED.json names the still-running sibling shards, which are not killed.
- **No silent song loss (amendment 4).** A scored song with no finite J0 stops P1.
- **Beside (the review's note).** ln against brd-model's X-rendered half-B J0, where phase_board_x_parity holds it (the
  board root's 8 crunch songs), so that part of the ratio has no path mix.

### P1's outcome (2026-12-06, `phase_board_dyn_premise_outcome`): DYNP-carrier-only, by the score
Two oracle rows on 13 songs (6,870 renders, about 61 min), each ln(J0 of the row / J0 of brd-model) on half B through
the true DI:
- dyn-true-di: -0.137 [-0.326, +0.051], not decided.
- dyn-true-level: +0.019 [-0.237, +0.274].
- So no level stage is built.

The audit's corrections are part of the seal:
- C1: the true-DI row's gain sits on the wrong-amp songs. Against brd-rebuild it is -0.180, decided; on the right-amp
  songs it is +0.015.
- C2: the level was "not shown to" help.
- C3: the carrier rule puts every carrier on one average-guitar spectrum, 0.4 to 6.4 dB rms an octave from the raw true
  DI.
- C4: through the raw DI, the stem target ranks presets as the truth does.

These are drift-signal diagnostics, never results.

### The rule-flip check (`phase_board_dyn_ruleflip`, declared before any render)
The orchestrator's technical call after the audit. A diagnostic: no entry, no board change.
- **What is rendered:** on the 13 P1 songs, brd-model's, brd-rebuild's and dyn-true-di's sealed presets, each through
  two carriers: the carrier rule's measure(DI) (P1's true-DI carrier) and the LUFS-only true DI (dyn-raw-di's carrier).
- **The measure:** J0 against the stem on half A; the truth beside. 12 renders a song, 156 in all.
- **What decides:** dyn-true-di's preset on the right-amp songs of the main backing session (four songs).
  - A song flips when the measured carrier prefers dyn-true-di's preset over brd-model's (d below 0) while the raw DI
    prefers brd-model's (d above 0).
  - DYNR-flip needs the mean d through the measured carrier below 0, the mean d through the raw DI above 0, and at least
    3 of the 4 songs flipping.
  - DYNR-flip offers the user dyn-raw-di (about 3.45k renders, on a yes only); DYNR-none brings route 2 back.
- **Beside, never deciding:** brd-rebuild's preset is read the same way. The audit's amp-ranking renders are not in this
  batch.

### After DYNR-flip: the raw-DI row and the deployable row (2026-12-06)
- **The rule-flip result** (`phase_board_dyn_ruleflip_outcome`): DYNR-flip on 4 of 4 deciding songs.
- **dyn-raw-di** (`phase_board_dyn_raw_di`) runs as declared. This is the orchestrator's decision under the user's
  approval of renders for this crunch route; it is not the user's yes by name.
- **dyn-cprime-lufs** (`phase_board_dyn_cprime_lufs`, declared before any of its renders) is the deployable variant:
  no truth in the carrier.
  - **The carrier:** October C′'s stored rebuilt DI, levelled by the LUFS step only (no re-EQ). The carrier rule's
    other checks stay: finite, length, activity and placement.
  - **The path:** the levelling is a declared, tested parameter of one carrier check (`levellings`; "rule" equals the
    board's carrier check). P1's search and score are unchanged, on the same 13 songs, under the row's own plan sealed
    before its first render (`_plan`).
  - **What decides:** `DYNC_TABLE`. DYNC-candidate needs the mean against brd-model on half B at -0.10 or beyond: a
    mean-only gate, with the decided interval and the amp split reported beside. It makes the row the candidate crunch
    entry for a page. Otherwise DYNC-none.

### dyn-cprime-lufs on its own song set (`phase_board_dyn_cprime_lufs_amend`, declared before its renders)
- **Where this stands.** The 12-song cell is sealed: DYNC-candidate, -0.157 [-0.282, -0.031], by the score. The audit's
  C1 to C5 are its note:
  - C1: the song set must be decided by the row's own carrier checks;
  - C2: 4292aa counts as brd-model's fallback;
  - C3: the average-guitar EQ is wrong for crunch DIs;
  - C4: clean keeps the carrier rule, so there is no clean row;
  - C5: the fresh-song expectation is about -0.12 to -0.145.
- **The amendment.** Over P1's 14 stored crunch songs, each song's own C′-LUFS check decides:
  - 3655ef rejoins and is searched under an added plan (`_amend_plan`);
  - 4292aa counts as brd-model's fallback (ln 0).
- **The cell.** DYNC on the 14-song mean, with the 13- and 12-song figures and the splits beside.
  - Holds: page brdd-1 on fresh crunch songs from more than one backing session.
  - Flips: crunch stays brd-model; to the user.

### The crunch page brdd-1 (`phase_board_dyn_page`, declared 2026-12-06; code only)
The 14-song cell held (DYNC-candidate, -0.119 [-0.235, -0.002], by the score), so the coded next step is the page.
Code: `learn/board_dyn_page.py` and `learn/board_dyn_page_run.py`.

**The entry, brd-dyn.** brd-rebuild's run unchanged (X-LANCE stem, October C′ by brd-rebuild's fold rules, the aligned
J0 search from brd-model's preset, 200/16/48), with one declared parameter: the carrier is levelled by the LUFS step only
(recipe `cprime-xlance-lufs`, crunch only). The carrier rule's other checks stay, and clean keeps the carrier rule. A song
whose carrier fails keeps brd-model's preset and is counted.

**The songs.** 24 crunch songs, 4 backing sessions of 6, at least 3: fresh pages, not all fresh DIs (10 fresh DI files and 14 reused with a new truth and a new backing, about 12 of them on the 14-song cell's DI files):
- every fresh crunch DI file first (10 by the zero-render count);
- then the crunch DI files of P1's stored songs, each with a new true preset and a session other than its former one.

No DI file appears twice, no (DI, label) pair of an earlier page is reused, no label appears twice, and the amps are
2/2/2 a session.

**The labels.** The plan's rule: a mild crunch label of another DI file and player. brdr-4's extra truth-label
exclusions are not applied: with them only 13 songs could hold a distinct true preset. This is recorded as the
orchestrator's delegated call.

**The sessions:**
- the stored crunch session's unused sections;
- the stored clean session in no K3 fold;
- new sessions outside the stem-pairs bank (A7, O4), each heard on a scope card.

**The read.** Two letters, blind, against brd-model, which `page` checks is the crunch slot's best (A7). The songs play
once, plus 2 repeats, with the letters balanced within session. BRDD1_TABLE decides, keyed by brdd-1, and the hold rule is
unchanged. Beside, never deciding:
- by session at 95%, and clustered by session;
- the fresh-DI songs;
- the reused DIs that were P1 or P3 songs (A8);
- by amp;
- the score with its halves;
- the fallbacks;
- the move tally.

**After the code review (`phase_board_dyn_page_amend`).** The draw runs without the go. The hold's refusal looks
up the read's table by read id. brdr-4's fold-2 guard runs at the draw, and a flagged song is refused. Two rows sit
beside, never deciding: the selection set (songs on the 14-song cell's DI files) and the songs whose true preset an
earlier page used. The deciding row stays the all row.

**The trim (`phase_board_dyn_page_trim`, the orchestrator's option A).** A new session whose tracks differ only in
length is read to its shortest kept track's length (an opt-in of this page; brdr-4 is unchanged). The windows lie
inside the trimmed span. There is no envelope alignment check: the scope card is the check (Drop: broken), as with
the stored sessions, whose tracks also differ in length. An onset-envelope check was measured: it could not
separate a 10-ms shifted track from the stored sessions' own spread of 11 to 91 ms. No one-shot track is left out.

**The scope answers and the draw.** Of the two sessions on the scope page one was kept and one dropped (a guitar is
heard), so the page has 3 sessions and 18 songs. One session holds 6 fresh DI files, one 4 fresh and 2 reused, and
the kept one 6 reused: the fresh-DI row and the session rows are confounded, beside only. (The twin names no drawn
session; the private draw does.)

**No rebuild (`phase_board_dyn_page_preview_amend`, the orchestrator's option A).** On one song of the kept session the
X-LANCE stem is almost silent (−66.8 LUFS against the mix's −13.3; a repeat separation gives the same stem), though the
guitar sits level with the backing. C′'s rebuild of it is not finite. Such a song (non-finite, the stem's length, the
stem under −50 dB rms) now counts as the entry's declared fallback: brd-dyn keeps brd-model's preset, the card plays on
one letter, out of the deciding read (17 deciding). The page opts in (`NO_REBUILD_FALLBACK`); every earlier page still
stops on a non-finite rebuild. The product falls back the same way when separation fails.

**The read (2026-12-07, audited CONFIRMED WITH CORRECTIONS; `phase_board_read_brdd-1_outcome`): BRDD-above,
narrowly.**
- **The result.** brd-dyn was heard above brd-model on the 13 built crunch songs where its route ran: 8/3/2, share
  0.73 [0.54, 0.92] at 90%, closeness +0.92.
- **The fallbacks.** 5 of 18 songs fell back to brd-model's preset. This was fixed by the zero-render carrier check
  before any search: 4 songs placed outside ±2 ms, and the no-rebuild song. Counted as ties, the share is 0.67 [0.53,
  0.81] on 18.
- **The page.** 18 songs over 3 sessions: 10 fresh DI files (one player's) and 8 reused; 6 on the selection set's DI
  files (5 deciding); 6 shared truths (4 deciding).
- **Not shown beyond this page:**
  - clustered by backing session, not known [0.47, 1.00];
  - fresh DI files, 4/1/2, not known;
  - outside the DI files that chose the LUFS step, 0.63 [0.33, 0.92], not known;
  - 11 of the 13 on one player's DIs;
  - 3 sessions and 13 deciding, against a plan of 24 (power 0.48 to 0.66);
  - one card moves the bound to 0.50;
  - the North To Alaska backing is unverified (the listener's note on a fallback card, its scope-card note, high
    backing gains).
- **The score beside:** −0.179 [−0.308, −0.050]; ear and score agree on 9 of 10.
- **What follows.** brd-model stays for released real songs (unjudged). Moving the product's crunch route is the
  user's call.

**The gates.** Zero-render steps may run on their seals. Every render step waits for `phase_board_dyn_page_go`, the
orchestrator's go after the code review.

**The cost.** About 6,650 renders and about 75 min of machine time at measured rates, plus one sitting of 26 cards.

### Later phases, declared now (built only after DYNP-level: O1)
- **P2, `DYNF_TABLE`:** DYNF-learned (the crunch level error of C′ + stage decided lower than C′'s for both nets on
  their read halves, clustered by DI file, and no kept step 0) runs P3; otherwise DYNF-flat goes to the user.
- **P3, `DYNS_TABLE`** (the stored songs, by the score): crunch DYNS-crunch-page (passes: decided better, the mean at
  -0.10 or beyond), DYNS-crunch-lean (the user's yes), DYNS-crunch-round (A10's data-round trigger: the top lift bin's
  residual quiet error decided worse than the rest), DYNS-crunch-none; clean DYNS-clean-page, DYNS-clean-lean,
  DYNS-clean-worse (reported as the routing cost) and DYNS-clean-none, against the clean slot's best.
- **The pages:** brdd-1 (fresh crunch DIs first, then reused DIs with new truths and backings, up to 24 songs, at
  least three sessions) and brdd-2 (the clean slot's best as the second, A7). `BRDD1_TABLE` and `BRDD2_TABLE` are keyed by
  read id; a cell's best is the read's first or second entry (`board.row_best`, used by `current_bests`).

Home ground: built songs only; truths reachable in the plugin; C′'s weights predate the trusted-data rule; training
guitars come from the same dataset as most songs, never the same player for a song; P1 and P3 used the 14 stored crunch
songs, the page uses others; reused DIs are counted.


## The clean route: brd-rebuild into the product (declared 2026-12-06)

**Declared 2026-12-06** (ledger `board` `phase_product_clean_route`; the render path `phase_product_render_path`).
From the orchestrator's clean-route plan and its independent review (PASS WITH 11 BINDING AMENDMENTS, A1 to A11, all
applied). Nothing in it is run. The user said "Plan and ship" for the clean route (2026-12-06). On crunch, by the
score, brd-model leads research, so crunch defaults to the model path (D1, the user's "whichever measured with a higher
score").

**Gate.**
1. Board entry: brd-rebuild, the current best for clean songs (brdr-3; brda-1 16/3/0 on 19 real-amp clean songs,
   audited). No new entry.
2. Product change: with a song file, a clean part gets brd-rebuild's preset and a crunch part brd-model's. Any declared
   failure of the rebuild route gives brd-model's preset, with the reason printed.
3. Cheapest: the board's own functions are imported, not copied (`learn/product_rebuild.py`). Parity runs on brda-1's
   8 songs that used the product's fold-2 net.
4. Next: PCR-exact or PCR-within, then the product session wires the route in (U3). Otherwise the failing stage is
   found and fixed.
5. End to end: the product's output must reproduce the sealed presets that were heard.

**The stage** (`learn/product_rebuild.py`, after the model path's four stages in the same folder):
- `rebuild` (the demucs venv, CPU, 2 threads): C′ fold 2 on the window's X-LANCE stem, then fold 2's recipe (the net's
  and the average's sha256 pinned).
- `search` (the main venv): the carrier first (zero renders), then the search.
  - The carrier: `silence_plus` on the DI and the stem, then `board_build.carrier_checks`. That step applies the
    average-guitar balance re-EQ (bins clipped to ±15 dB) and −22.9 LUFS, then the activity and placement checks.
    The average it reads is checked against `AVERAGE_SHA` first. (Note 2026-12-30: the placement check now reads the
    phase on both classes; see "The carrier's place, read by the phase" at the end.)
  - The search: `board_rebuild_run.start_reference` (its body is line for line brda-1's page copy) and
    `board_search_run.stage` (budget 200, then 16 rooms and 48 mics and EQ; lag 0; `START_TOL`; half A). A technical
    start miss is rerun once.
- It writes `route.json` and prints `Route: ...`.
- brd-dyn's LUFS-only levelling is crunch only and is not in this route.

**The route** is decided before any stage (A5): clean → rebuild, crunch → model. Only `--version stem` (the version
heard) and no delay reader take the rebuild route.

**Fallbacks**, each giving brd-model's preset with its reason:
- the rebuild's assets are missing or not the pinned ones;
- the rebuild is not finite;
- the average is not the pinned one;
- the carrier failed its checks;
- the stem's search half is blank;
- both start forms change what sounds;
- the start's score is not finite;
- the start check missed (after one rerun);
- time effects are on in the answer.

**Inert effects (A8; the smaller option):** `route.json`'s settings take brd-model's values for every parameter of each
time effect that is off in the answer. The switches themselves are never reset, so the reset can never turn on an
effect the heard preset had off (the code review's U1-1, tested). So a research spec that switches one on gets the
model route's parameters.
Parity compares the answer before this reset (`answer_sha256`). The effects are off there, so the reset does not
sound.

**No git, no ledger (A2):** the stage and the route read no ledger, call no git and never read origin/board. A test runs
them with git refused. The import-closure rule (A3, option a, which leaves every sealed `learn/board*.py` unchanged):
`tests/test_board_model.py` keeps `learn/board.py` out of `learn/product_path.py`'s closure (brd-model's frozen recipe).
The rebuild route may import the board's modules, and the no-git test covers it.

**Parity** (`learn/product_parity.py`, U2). Each of the 8 songs runs from its song file with `--start 0`, brda-1's
command.
- Every comparison is by content hash (A6): the stem array, brd-model's start preset, the rebuilt DI file, the carrier
  array, and the final preset's bytes.
- The order:
  1. the separations, after zero live renders;
  2. the rebuild and the carriers (zero renders);
  3. brd-model's 12 renders, only on songs whose stem is equal;
  4. the searches, only on songs whose every input is equal (two first);
  5. cards (2 renders) for songs whose preset differs.
- Every render goes through brda-1's render-path gate on `phase_product_render_path`'s path.
- Every render step (`search`, `cards`, `repeat`) holds a render slot before its first render (no separation
  beside, `local_objective._wait_cap`, then a wait while 3 render servers already run machine-wide), and checks the
  15 GB disk guard before each song (the code review's U1-2). The `model` step checks the disk guard and the
  separation but takes no slot: its renders run in a child (`model-render` -> `product_path render`) that takes its
  own. Its parent holding one as well deadlocked the three model shards on 2026-12-07 (each parent held a slot, each
  child waited for a fourth; no render ran), so it was stopped and fixed (`phase_product_clean_route_slot_fix`).
- The outcome reads the work files, not `inputs.json` alone (U1-3): it recomputes the four input hashes, refuses when
  `inputs.json` or a searched song's `route.json` disagrees with them, and refuses a card that is not of its song's
  final preset or not on the plan's render path.
- The start renders (U1-4, zero renders): `starts` compares parity's `start.json` (`render_sha256`, `value`) and the
  search's `step1.start.render_sha256` with brda-1's run records. It needs no sealed plan, and its rows sit beside the
  outcome and in each repeat. With equal inputs a different start render means the renderer differs, not the draw:
  0.7.131 moved X's change warm-up into `match/renderer_au.py` and added `packs/layout.fold_edits`, and the render path
  id (bundle, version, server sha256) captures neither. Run at declaration (2026-12-07): parity holds no start render
  yet (0 of 8 compared; brda-1 holds all 8), so it is first read after `search --first 2`.
- Seals come from origin/main's ledger.
- About 2,200 renders.

| Code | When | Then |
|---|---|---|
| `PCR-stopped` | a sealed file missing, or a technical stop before every song has a final | fix and rerun |
| `PCR-differs` | an input to the search differs on a song | do not ship; the differing stage is named; fix; a new row |
| `PCR-exact` | every input equal and all 8 finals equal the sealed presets | ship; the reads carry over |
| `PCR-within` | inputs equal, not all finals equal; mean ln(J0 product / J0 sealed), half B through the true DI, 90% interval inside ±0.05, no song beyond ±0.10, and no search fell back | ship; "equal by the score, N of 8 exact" |
| `PCR-draw` | inputs equal, a final differs, PCR-within not met | do not ship; the start renders read first (`starts`, zero renders); then one song searched twice more (`repeat`, about 530 renders), read by `REPEAT_TABLE` |

`REPEAT_TABLE` (coded and tested before any run; precedence top to bottom). "First" is the song's first product run. `repeat` refuses, at zero renders, a song whose first run already equals the sealed preset, and one whose first run fell back (read `starts` first, or pick a differing song that searched).

| Code | When | Then |
|---|---|---|
| `PCRR-stopped` | a repeat has no answer (a fallback or a technical stop) | fix and rerun the repeat |
| `PCRR-fault` | every repeat equals the sealed preset, and a technical cause in the first run's records (its log, `starts`, its render path) was named before the repeat (`repeat --cause`) | no ship until that cause is fixed, then a new parity row on every song; never "search again until it matches": without a named cause these answers read `PCRR-varies` |
| `PCRR-renderer` | the repeats equal each other and the first run, not the sealed preset | the search repeats, but the render environment differs from brda-1's: do not ship; `starts` localises it; fix, then a new parity row |
| `PCRR-varies` | otherwise: the repeats and the first run are not all equal | the search does not repeat: the same method, not the same draw; do not ship on parity; its own board page (the orchestrator's call) |

**Not covered by parity (A11).** Parity shows that the product runs the heard entry's chain from a given 10-s window
onward. These were not heard:
- the selector's window;
- research's class;
- research's effects;
- any matched-gain step.

The docs say "heard better on real-amp clean songs", never "real songs".

**Guidance for U3 (the product wiring; the code review's notes, adopted 2026-12-07).**
- **Always one preset (N1).** Undeclared stops leave no `route.json` and exit non-zero: a SystemExit inside
  `board_search_run.stage`, a renderer error, the plugin missing. U3 treats a non-zero exit of `rebuild` or `search`
  as brd-model's preset with the reason "the search stopped".
- **A subprocess, not an import (N2).** `scripts/model_preset.py` calls the stage as `-m learn.product_rebuild`.
  Importing it would pull `learn/board.py` into brd-model's frozen closure, which `tests/test_board_model.py` refuses.
- **No crunch rebuild (N3).** `--route rebuild` on a crunch song runs the clean carrier rule on crunch. brd-dyn's
  rule-flip found that rule misleads crunch, and no crunch rebuild was heard better. U3 refuses it for crunch, or
  labels it unheard.
- **Fail closed on A5's inputs (N4).** A window with no `version` currently counts as the heard version, and the delay
  reader is a flag. U3 routes an unknown version, or an existing `DIR/delay.json`, to the model route.
- **A render slot on this Mac (N5).** The product stage takes no render slot. That is right for users, but U3's runs
  on this Mac, with board jobs live, hold one.
- **Fallbacks after equal inputs (N7, coded in parity).** On an equal-input parity song, a search that ends in a
  fallback brda-1 did not have is a non-repeat: it can never pass `PCR-within`, so the outcome is `PCR-draw`.
- **Replay from the sealed stem (N11).** If the stem differs (MPS non-determinism), the table names the separation,
  but no tool yet replays the chain from the sealed stem. That tool is the next unit after a `PCR-differs` on
  "stem".

**U3: the route in the product (0.7.132, 2026-12-07).** After parity read `PCR-within` (audited), `generate` runs it.
- `scripts/model_preset.py` runs the model path's four stages, then, on the rebuild route, `learn.product_rebuild
  rebuild` (the torch venv, `OMP_NUM_THREADS=2`) and `search` (the main venv) as subprocesses, never imported (N2).
  `ROUTES` is mirrored there; a test holds it equal to the stage's.
- The route is decided before the route's stages and fails closed (N4): a window that does not record `--version stem`,
  or the delay reader asked for or on disk, takes the model route. `--route model` forces it; `--route rebuild` is
  refused on crunch (N3) and off the heard version.
- Always one preset (N1): a non-zero exit of either stage, a missing or unreadable `route.json`, or a declared fallback
  gives brd-model's preset, and the printed `Route:` line names the reason.
- The gate (the parity audit's sec. 5): the shipped preset's noise gate, every gate key, is brd-model's. The search's
  gate is a draw that never acted on its dense 10-s window. Like A8's reset, it changes no card render.
- The canary (the audit's sec. 6): each work folder first renders one fixed canary (`scripts/route_canary.py`: the
  shipped example preset with its time effects off, through the shipped `chords` riff, on the route's renderer; 2
  renders). Its sha256, the plugin and its version go to `canary.json`, compared with the release pin for that render
  path. `run.json` logs the route and each stage's seconds.
- Render slots (N5): the script takes none; each child that renders takes its own (`wait_render_slot`), as the parity
  deadlock taught.
- The A7 check, before the PR (zero search renders, 36 renders): on the 8 parity folders the written XML parses back to
  `route.json`'s preset (127 non-gate keys equal on every song; the gate is brd-model's by design). Each XML, rendered
  by the product renderer through the true DI with the clip's trim and lag, nulls against the heard clip at about
  −152 dB with ln J0 0 on both halves on the 6 named songs. 27af973299e3 and ef92319b966b, different presets equal by
  the score, null against their own parity card presets at −134 dB (ln J0 within 1e-8) and against the heard clips at
  −13.0 and −26.3 dB.

## brd-stemfit-lufs: the retrained net with LUFS-only levelling on clean, the score cell first (declared 2026-12-07)

Ledger `board` `phase_board_stemfit_lufs` (U0 of the stemfit-lufs plan, after its independent review: PASS WITH
AMENDMENTS, A1 to A9 binding). Code `learn/board_stemfit.py` (the names, `SFL_TABLE`, the rules, the declaration),
`learn/board_stemfit_check.py` (Phase A's runner, the only module of this cell that reads the truth) and
`learn/board_stemfit_chain.zsh` (the launcher's `cell` stage). Records under `<data>/board-stemfit/cell/`. Run on
2026-12-07 after the code review (PASS) and audited: **SFL-none**, see "Phase A's result" at the end of this section.

### The gate, answered
| # | Answer |
|---|---|
| 1 Board entry | **brd-stemfit-lufs**: the retrained stemfit nets (`stemfit-no1`, `stemfit-no24`, each never trained on the song's player), the carrier levelled by the LUFS step only, then brd-rebuild's search, against **brd-rebuild** (the current best for clean). This step is the score cell SFL on 18 stored clean songs; page **brdf-1** runs only on SFL-candidate, under its own amendment |
| 2 Product change | If heard above, the clean route swaps its net and its levelling. The product cannot hold a net out per player: it needs one net for all players (a new training yes) or October fold 2 with LUFS-only levelling (`sfl-october`) |
| 3 Cheapest | The score cell, about 4.6k renders and no user time; the page only on a candidate |
| 4 Next | SFL-candidate: `sfl-october`, then a Phase B amendment and its review. SFL-none: clean stays as shipped; effort goes to crunch (brdd-1) and released songs |
| 5 End to end | The cell only gates. The page against the song decides adoption |

**The prediction, told to the user before any run (A9):** SFL-none, a candidate about 1 in 8, by the score. The board's
carrier rule erases the difference between the nets (2.0 dB apart raw, 0.07 dB after the rule), and stemfit's raw
output is darker than October's (−6.9 against −5.1 dB at 2–8 kHz). Stored stemfit with the rule already sits +0.081
against brd-rebuild on the 18 deciding songs.

**Drift signals:** a by-the-score component read on 18 stored clean songs scored many times before; the spectrum reads
are diagnostics; no released song has ear evidence; an SFL-none leaves the board unchanged, and brdd-1's read is the
next board change.

### Phase A, the cell SFL (`sfl-clean`)
- **Songs.** The 19 clean songs of brd-rebuild-2's sealed run plan (7 on the board root, 12 on the screen root), each
  with its stored stemfit rebuild and its net by the sealed assignment (10 `stemfit-no1`, 9 `stemfit-no24`). No net runs.
- **A1, the start weights.** Both nets are fine-tunes of October fold 0. A song is clean for them only if fold 0 never
  saw its DI or its backing session (the leak kind `start_fold0`, from D0's pinned leak table). All 19 pass; a miss
  stops the cell.
- **The carrier.** The stored stemfit DI with silence in front, the LUFS step only (`board_dyn.carrier_check`, levelling
  `lufs`), then the carrier rule's other checks: finite, length, activity, placement. Zero-render checks before the
  plan: levelling `rule` on the same DIs reproduces brd-rebuild-2's stored carriers bit-exact, and the preview
  reproduces (17 of 19 pass; `0dbfb3c087b9` and `38a3d1c749bd` fail activity). A song whose carrier fails keeps
  brd-rebuild's sealed preset, its number 0 by rule. 3 or more failures beyond the two stop the cell.
- **The search.** brd-rebuild's, unchanged, from brd-model's sealed preset (`board_dyn_check.run_song`): the first two
  songs alone, a first-two lag beyond ±96 samples stops, any refusal reruns once, and a refusal left after that stops.
  Before any search, brd-rebuild's start reference on the first two songs is reproduced on X within the X carry's
  per-song floor, 0.0194 ln (A6, reused; 4 renders).
- **The score, one render path.** Per song, each distinct preset among the row's, brd-rebuild's sealed one and
  brd-model's sealed one goes through the true DI on X in this run (2 renders a preset), J0 against the true guitar.
  A J0 that is not finite stops the cell. The outcome refuses records that mix render paths.
- **Deciding row.** ln(J0 of the row / J0 of brd-rebuild) on half B over the 18 songs brd-rebuild's entry does not
  flag. One song one cluster; the mean with its 90% delete-one-song jackknife. 17 are searched; `38a3d1c749bd` counts
  0. On `730de6fd6f94` and `e53a31eca5e1` brd-rebuild itself fell back to brd-model's preset.
- **Beside, never deciding (A4).** (a) the 15 both-searched songs; (b) per song, brd-rebuild's sealed preset on X
  against its stored J0 (the original-versus-X caveat, at most 0.0194 a song); (c) stored stemfit with the rule against
  brd-rebuild (+0.081 on 18, +0.098 on 15); (d) the opponent's fold per song (fold 0 on 8 of 18). Also: against
  brd-model on X; by root, which is nearly by net (named once); half A; the search's own view; the flagged song; each
  carrier's octave-shape distance from the true DI.

### SFL_TABLE (the mean alone, −0.10: DYNC's mean-only gate, reused)
| Cell | When | Then |
|---|---|---|
| SFL-stopped | a coded stop (stop.json, sealed under `phase_board_stemfit_lufs_stop`) | to the orchestrator; no cell |
| SFL-candidate | the 18-song mean at −0.10 or beyond (a mean-only gate, never "passes"; the decided interval beside, A5) | `sfl-october` beside under its own plan (`phase_board_stemfit_lufs_october_plan`); it decides which entry a page carries (October can ship without a retrain). Then a short Phase B amendment with its own review before page brdf-1; the hand-back gives the share the mean implies and the power there (A2). If the both-searched songs' mean is above −0.10, the hand-back's first line says the candidate rests on the two opponent-fallback songs (A4) |
| SFL-none | the mean above −0.10 | no page; clean keeps brd-rebuild as shipped. The limit (A3): every card's DI is measure(DI), the rule's own balance, so the cell is tilted toward the rule by construction and does not show whether LUFS-only helps a player's own guitar; a loss shows that this net's own balance does not beat the rule's; it does not show that the network is not the limit. Beside: "decided worse", "not readable" or "not shown"; never "failed" |

### What runs when
- **Zero renders:** `rows`, then `plan` (it refuses unless origin/board holds `phase_board_stemfit_lufs` equal to the
  code's declaration), then the seal `phase_board_stemfit_lufs_plan` (rows.json's and plan.json's sha256).
- **Renders, about 4.6k (about 263 a search on 17 songs, 4 for the reproduction, about 104 for the scores):** the chain's
  `cell` stage: repro, the first two, three search shards, one rerun pass, three score shards, the outcome. Before each
  rendering launch it logs `pgrep -fl` for the render processes on the machine and checks the 15 GB disk guard (A8);
  every python step holds a render slot itself (at most 3). A failed step leaves STOPPED.json and kills nothing; the
  chain never touches the PACE licence daemon, deletes nothing, and its worktree stays in place while it runs.
- **After:** a raw hand-back, an independent audit, then `phase_board_stemfit_lufs_outcome`.

### Phase B, the page brdf-1 (only on SFL-candidate; not coded now, A6)
Its table, its `board.py` hooks and its ledger keys come with U4, after a short amendment with its own review. The page
set is brdr-3's unflagged clean songs plus brda-1's real-amp clean songs that October fold 0 never trained on (A1): at
most 19. The power at 19 songs and a tie rate of 0.1 is 0.22, 0.39, 0.59 and 0.78 at true shares 0.60, 0.65, 0.70 and
0.75 (the review's `board.power`, 4,000 draws).

Home ground: built songs only; truths reachable in the plugin; the true DI has the average-guitar form; the opponent is
the sealed board entry (sibling folds on 8 of 18 songs); the 18 songs were scored many times before.

### Phase A's result (2026-12-07, audited: CONFIRMED WITH CORRECTIONS, wording only)

**SFL-none, "not shown", by the score.** Nothing was heard.
- **The deciding row** is sfl-clean against brd-rebuild on the 18 deciding stored clean songs, as ln J0 on half B.
  - Mean +0.238, 90% interval [−0.028, +0.503] (delete-one-song jackknife).
  - So it is not decided better and not decided worse.
- **The shape.** 6 songs better, 11 worse, 1 tie; median +0.21. Without the three largest losses the mean is +0.016.
  - It leans worse, concentrated in three songs. It is not a uniform loss.
- **Against brd-model:** −0.116 [−0.266, +0.034]. It is not shown better than brd-model by the score.
- **The losses are not a pipeline fault.**
  - On two of the three songs brd-rebuild had reached unusually close presets.
  - The losses track how dark the LUFS-only carrier is: ρ −0.83 on 15 songs, as a diagnostic.
  - The audit found no fault in the DI, the levelling, the timing or the start.
- **By net**, post hoc and confounded with root, beside only:
  - stemfit-no1: +0.540 on 10;
  - stemfit-no24: −0.140 on 8.
  - This split reopens neither the page nor sfl-october.
- **The run.**
  - One chain, 37 minutes, 4,626 renders, all on Morgan X.
  - The start-reference reproduction passed.
  - Nothing stopped and nothing was refused.
- **The seals.** The ledger holds `phase_board_stemfit_lufs_plan` and `phase_board_stemfit_lufs_outcome`. The outcome seal holds outcome.json's sha256, the audit's sha256 and the six wording corrections.
- **Next.**
  - No page (brdf-1 is not built) and no sfl-october.
  - Clean keeps brd-rebuild as shipped.
  - brdd-1's read is the next board change.
- **The limit stands (A3).** The board's true DIs carry the average-guitar balance, so this cannot show whether LUFS-only levelling helps a player's own guitar.

## The crunch route: brd-dyn into the product (declared 2026-12-07)

**Declared 2026-12-07** (ledger `board` `phase_product_crunch_route`; later `_parity_plan` and `_parity_outcome`). From
the crunch-route plan and its independent review (PASS WITH AMENDMENTS, 7 binding, A1 to A7, all applied), after the
user's "Switch now" on brdd-1's read. This unit is the stage and the parity check's code only: zero renders, and no
preset the product ships changes.

**Gate.**
1. Board entry: brd-dyn, the current best for crunch built songs (brdd-1 BRDD-above, 8/3/2 on 13, share 0.73
   [0.54, 0.92], audited). No new entry.
2. Product change: only after a sealed, audited PCR-exact or PCR-within and the gate row (U3), a crunch song file gets
   brd-dyn's preset (the X-LANCE stem, C′ fold 2, LUFS-only levelling, the aligned J0 search from brd-model's preset);
   any declared failure gives brd-model's preset with its reason. Clean is unchanged.
3. Cheapest: the shipped clean stage with one levelling parameter. Parity runs on brdd-1's 13 deciding songs; its 5
   fallback songs cost no search renders.
4. Next: PCR-exact or PCR-within, then U3 flips crunch's route. PCR-differs: the differing stage is fixed, a new row.
   PCR-draw: stop and report to the user.
5. End to end: the product's crunch output against the heard brd-dyn presets on brdd-1's songs, through the true DI.

**The stage** (`learn/product_rebuild.py`):
- The carrier's levelling goes by class (`LEVELLING`): clean keeps the carrier rule as 0.7.132 does; crunch takes
  brd-dyn's LUFS-only step (`board_dyn.carrier_check(..., "lufs")`, the same call as brdd-1's `PageDyn`). Crunch's
  carrier reads no average guitar; the rebuild keeps its own pins.
- carrier.json and route.json name the levelling; a carrier.json of the other levelling is refused. route.json also
  names the entry (`ENTRIES`, or brd-model on a fallback) and the stem's rms.
- A stem under −50 dB rms prints a warning that the separator found almost no guitar. The preset is unchanged.
- Every declared failure gives brd-model's preset, crunch as clean.
- `ROUTES` stays crunch → model (A1). Parity reaches the crunch chain with `--route rebuild`; U3 flips the table. The
  clean declaration pins its routes as declared, so the flip leaves `phase_product_clean_route` equal.

**The parity check** (`learn/product_parity_crunch.py`, through `learn/product_parity.py`'s steps and a source
adapter):
- The songs are brdd-1's 18 in its order, the first two as sealed. 13 decide; 5 fell back in brdd-1.
- **The fallbacks (A2)** are keyed on brdd-1's carriers.json, never the plan's fallback text: four carriers placed
  outside ±2 ms (−3, −4, +12, +3 ms) and one near-silent stem with no rebuild. Each must fall back for its sealed
  reason at its sealed placement, from brd-model's sealed start, to brd-model's preset. A differing row refuses the
  search (PCR-differs). (Note 2026-12-30: all four were right guitars, read wrongly. This check asks for the boards'
  reading by name, so they still fall back here; the product's own reading accepts them. See "The carrier's place, read
  by the phase" at the end.)
- **The table** is the clean `PCR_TABLE`'s codes under the crunch keys, with the crunch rows added: a fallback row not
  as sealed is PCR-differs, and a gate row that stopped stops the read. PCR-differs comes first: any differing deciding
  input or fallback row reads PCR-differs, even with no finals and no gate row (the search never starts on a differing
  fallback set). Only then does a stop read PCR-stopped: a technical stop, an incomplete fallback row, or a gate row
  that is missing or PCG-stopped (the U1 code review's B2). The gate rows must be on the plan's render path (N5).
- **The near-silent fallback (B1):** a rebuild fallback has no carrier; `inputs` runs the stage on it with a renderer
  that refuses, which writes its carrier.json and route.json, so its row completes and the search can start.
- **The cards (A7)** render a differing final through the song's true DI as brdd-1's clips were rendered, on the
  plan's render path, and keep the guitar-alone audio and its sha256 for the release check.
- **The gate row PCG (A3).** Each of the 13 sealed brd-dyn presets with brd-model's gate keys, through the card path
  (26 renders). The 4 songs whose sealed gate already equals brd-model's are anchors. They must null against their
  heard clips at −100 dB and reproduce score.json's J0 within 1e-6 on both halves, else PCG-stopped. Then PCG-inert
  (every swap at −40 dB or under with |ln J0| at most 0.01): crunch takes brd-model's gate as clean does. PCG-acts:
  crunch keeps the search's gate as heard (as planned; superseded by ML's D3 at U3, below: brd-model's gate).
- **Seals (A5)** come from origin/main's ledger only, and brdd-1's records from disk. Nothing reads origin/board or a
  board runner's ledger; a test holds the plan step to that with git refused.
- **The budget:** about 3,700 renders (216 model-path, about 3,430 search, at most 26 card, 26 gate-row) and 18
  separations, at most 3 render processes machine-wide, the 15 GB disk guard before every song.

**Checked at zero renders on the stored records:** the plan step reproduces brdd-1's songs, fallbacks and anchors from
the sealed files; the product's LUFS carrier check reproduces brdd-1's carriers.json on all 17 rebuilt songs (the
carrier's sha256, the reason and the placement).

**Not covered:** the selector's window, research's class and effects, the level, the user's own guitar. Built crunch
songs only, never released songs.

### The parity outcome (2026-12-07, audited: CONFIRMED WITH CORRECTIONS)

Sealed as `phase_product_crunch_route_parity_outcome` (outcome.json 5fbc366b, unchanged; the audit's C1 to C8 are in
the row's wording). The run spent 3,683 renders: 216 model path, 3,425 search (with their start renders), 16 cards,
26 gate row.

- **PCR-within.** Inputs hash-equal on all 13 deciding songs (the stem and the carrier by array hash, the rebuilt DI by
  file hash, the start by preset hash). No deciding search fell back. The 5 fallbacks fell back as sealed, at their
  sealed placements, from brd-model's sealed start; their preset's settings equal brd-model's.
- **Equal by the score:** 5 of 13 finals exact; 10 of 13 the same sound by the null rule (not heard; one passes by
  0.4 dB). The mean ln J0 product / J0 sealed on half B is +0.0012, 90% interval [−0.0072, +0.0096], inside ±0.05; the
  largest song is +0.054, inside 0.10. Three finals are different-sounding presets, equal by the score and not heard.
- **The renderer drift.** Start renders differ by 7.8e-10 to 2.6e-8 relative on all 13 songs. Inside the searches,
  identical trial settings score 1e-6 to 4.6e-5 apart, with peaks moving up to 1.4 dB on clipping renders. That drift
  flips choices between near-equal points. The card path reproduces the heard clips at −133 dB. So the product ships
  the method, equal by the score, not the heard presets.
- **PCG-acts.** The 4 anchors hold at −133 dB with J0 equal to the sealed score. On 3 songs the search set the noise
  gate about 24 dB above brd-model's (around −40 dBFS), and swapping in brd-model's gate changes the sound. Crunch keeps
  the search's own gate, which is how brd-dyn was heard (the user's D3 default; it does not block U3; superseded by
  ML's D3 at U3, below: brd-model's gate). By the score
  only, not heard: on 2 of those songs brd-model's gate is closer, ln −0.19 on half B.
- **The beside row.** The product's gap to brd-model on half B is −0.178 [−0.304, −0.051], beside brdd-1's sealed
  −0.179.
- **Next:** U3 ships the crunch route. The release notes say "equal by the score, 5 of 13 exact, 10 of 13 the same
  sound (null rule, not heard)", built crunch songs only, with the gate note.

**U3: the route in the product (0.7.133, 2026-12-07; PR #682, not yet released).** `scripts/model_preset.py` and
`learn/product_rebuild.py` both route crunch to the rebuild route (`ROUTES = {clean: rebuild, crunch: rebuild}`, a test
holds the two tables equal, and `LEVELLING` too); the refusal of `--route rebuild` on crunch is gone; `--route model`
still forces brd-model's preset. The gate is table-driven (`GATE_FROM`): both classes take brd-model's. For crunch that
is ML's D3 call by the score (2026-12-07): on the 3 songs where the gate acts, brd-model's gate scores closer or equal
on both halves (inert on the other 10; not heard). A route record of another levelling is refused (a 0.7.132 clean
record without one reads "rule"), and the stage's near-silent warning is printed and logged in run.json.

**Phase B (passed; ledger `phase_product_crunch_route_u3`).**
- **The XML check (32 renders):** the XML written from each of the 13 parity folders parses back to route.json's
  preset on every non-gate key, with brd-model's gate; the A8 reset touches no gate key. Rendered by the product
  renderer through the true DI, all 13 pass (≤ −40 dB, |ln J0| ≤ 0.01 on both halves) against their reference: the
  heard clip where the final is exact, the parity card clip (sha256 re-checked) where it differs, and, on the 3 songs
  where the gate acts, a fresh card-path render of the product's preset with brd-model's gate (on the 2 exact ones that
  is the gate row's own preset, J0 equal). 10 null at the drift floor (−133.4 to −177.8 dB); on 3 whose reference
  carries another gate the swap is nearly inert (−46.9 to −64.9 dB, |ln J0| at most 0.008). The 5 stereo-cab songs
  render with L and R within −86 to −109 dB of each other.
- **The fallback writes (zero renders):** a placement fallback and the near-silent song print their fallback lines
  (the second with its Warning: line) and write brd-model's settings exactly.
- **One end-to-end run** on a brdd-1 crunch song (`--start 0`): 282 s (search 233 s, 269 renders); the stem, rebuilt
  DI, carrier and start are hash-equal to the parity's, and the answer equals the sealed brd-dyn preset; installed in
  Morgan Amps Suite X/User with brd-model's gate.

## brd-fx: effects set from the song (declared 2026-12-08)

**Declared 2026-12-08** (ledger `board` `phase_board_fx`; later `_draw`, `_fxk_outcome`, `_dev`, `_dev_outcome`,
`_freeze`, `_page_draw`, `_stop`, the two entries' keys and `phase_board_read_brde-1` with its `_outcome`). Task T5,
from the brd-fx plan and its independent review (PASS WITH AMENDMENTS: B1 to B8 binding, N1 to N9 non-binding, all
accepted by the orchestrator; N2 as "fixed off"), after the user's answers (Q1, Q2, Q3, and Q5 "GO"). This unit is the
code only (U0 to U4): zero renders, no separation, no draw, and no preset the product ships changes.

**Gate.**
1. Board entry: **brd-fx**, the product's preset at 0.7.133 with reverb, delay and tremolo set from the song. Its
   opponent is **brd-prod**, the shipped preset (every time effect off on every board song). The page is **brde-1**.
2. Product change: on BRDE-above, the product sets time effects from the song. The song reading wins over the song
   research; on a conflict the product asks the user (Q1). That is Phase 4, a separate plan.
3. Cheapest: wet twins of built songs that already exist. The readability check FXK (about 250 renders with brd-model's
   preset and the twins) gates every product search (B1); crunch dry forms reuse sealed product runs (B2).
4. Next: FXK-none stops with no page; FXK-go runs the searches, FXW and the setter; SET-none stops; SET-lean freezes
   the setter, draws the page and reads brde-1 by `BRDE_TABLE`.
5. End to end: brde-1 by ear in the song, paired, ties allowed; J0 beside. FXK and FXW are diagnostics.

**Drift signals, named.** FXK uses the true effect block, an oracle row: it only chooses which setter to build and gates
the spend, never adoption. FXW reads dry settings against the dry true guitar, a true-DI row. The dev score beside is
in-sample.

**Scope (Q2).** Reverb, delay and tremolo. The doubler, the delay's width and the amp's spring are out of v1.

**The wet twin** (`learn/board_fx_build.py`). An existing built song (fold 2 for the product's C′ net) with an effect
block: its stored true DI through its dry true preset plus the block, rendered fresh, primed and prerolled (2 renders),
then placed in the song by the song's own stored parts (`board_build.place_mix`). The stored parts read back from disk
must replay the twin's mid sha256 for sha256, and the first two twins render their truth twice, bit-exact, else a
technical stop. The files keep the board's layout, so `board.render_song` reads a twin as any built song.
- **The block rule.** A block is one factory preset's modules (the X factory folder: 108 files under Artists, Neural
  DSP and the Default preset, never User) for the twin's kind, switched on. A synced delay time or tremolo rate runs
  free at the backing's tempo (N1: `analysis.features.tempo` on the stored backing, folded by octaves into 60 to 800 ms
  and 1 to 10 Hz). Ping-pong is off and the width 0 in every test block and every setter point (N2).
- **The level (Q3).** Half the blocks as shipped, half at a reduced level: the amount key x0.5 (reverb mix, delay mix,
  tremolo depth: about −6 dB on a reverb's or delay's wet level, half a tremolo's swing). Every other key stays as
  shipped. The scale is the implementer's proposal, for the reviewer to check.
- **The X tail check (10 renders).** r1-tail's probe on Morgan Amps Suite X: as planned, with 6 s of preroll, the
  priming tail alone, with 12 s of preroll, and the 6-s render again. It passes when the 6-s and 12-s renders differ by
  at most −60 dB of the clip and the repeat is bit-exact. A miss is a technical stop.
- **The out-of-family twins (N3, zero renders).** 4 twins with an open-source delay or reverb (pedalboard) on the dry
  true guitar. Their truth stays the dry preset; they sit beside FXK and never decide a cell.

**The pool and the dev draw.** The pool is every fold-2 song of the four built roots: 51 songs, 18 clean (3 flagged for
session bleed, kept and flagged) and 33 crunch. Dev draws 16 songs, 8 clean and 8 crunch. Each class gets 2 of each
kind (delay, reverb, tremolo, reverb plus delay), one at each level, one song a DI file and one factory file a song.
Crunch dev songs come only from the 13 brdd-1 songs whose sealed product-parity-crunch run took the rebuild route
(B2). The draw is seeded (board seed + 10) and sealed (`phase_board_fx_draw`) before any build.

**Phase 1: the readability check first (B1)** (`learn/board_fx_run.py`). Each dev song has two forms: its wet twin
and its dry song. A form is a product work folder. A crunch dry form is product-parity-crunch's sealed folder, its
inputs recomputed equal to the sealed parity plan's and read only (B2). The stages run separation, the C′ rebuild, the
model path (P0, brd-model's preset, about 12 renders a form) and the class's carrier. FXK then renders P0 and P0 with
each of the song's true effect modules, fresh and prerolled, through the form's carrier. J0 is read against the form's
stem on half A (the search's own judge). The fx_t0 features are read on the stem, the carrier and the true guitar. D1's
delay reader runs beside as a baseline (B3); it writes under the fx folder, never the product folder's delay file.
- **FXK per effect** (`FXK_EFFECT_TABLE`): **FXK-loop** when J0 separates wet from dry (reverb and delay only; the mean
  of g(dry) − g(wet) at least 0.10, with g(wet) below 0 on average); **FXK-direct** when not by J0 but its feature
  separates the wet stems (at least 75% of pairs up and an AUC of 0.75, over at least 3 songs); **FXK-off** when
  neither (a named gap; its next route is a stem that keeps tails); **FXK-thin** under 3 songs.
- **The run's cell** (`FXK_RUN_TABLE`): **FXK-stopped** on a technical stop; **FXK-none**, no effect readable, which
  stops with no product search and no page; **FXK-go**, which runs the product's searches. Those run only on the dev
  songs carrying a passing effect, sealed first as `phase_board_fx_dev`. Their code is pinned to 0.7.133's blobs.
- **FXW** (a diagnostic; `FXW_TABLE`). Where both forms took the rebuild route (N9), the product's preset from the wet
  song against the one from its dry twin, through the true DI against the dry true guitar on half B. **FXW-pushes**
  (decided above zero, mean at +0.10 or beyond) means a later amendment holds the set effects on during the dry
  search. **FXW-none** and **FXW-thin** change nothing.

**Phase 2: the setter** (`learn/board_fx_set.py`). It starts from P, the product's written preset (route.json's
settings with `model_preset.canonical_gate`, or brd-model's on a fallback). It refuses a P with a time effect on and
returns P's keys exactly. It runs after the stage's time-effects check and never feeds the search (N7, tested on the
real stage). Candidates cost zero renders: the delay time from the stem's cepstral lag, the tremolo rate from its
modulation peak. The grid is each amount's quartiles over the Q3 population, plus a fourth point at the shipped upper
quartile (reverb mix 0.12/0.17/0.29/0.34 with decay 1.16/2.59/3.03; delay mix 0.09/0.17/0.29/0.41 with feedback
0.19/0.32; tremolo depth 0.23/0.33/0.52/0.66); a test recomputes it from the installed factory folder.
- A loop effect is on when its best grid point's J0 gain reaches its threshold. A direct effect is on when the stem's
  feature reaches its threshold, at the point whose render's feature is nearest the stem's. Two loop effects whose
  combination is worse than the better one alone keep that one. At most 52 renders a form, half A only.
- Thresholds are frozen on dev: true-ons minus false-ons at its maximum, ties to the higher, the whole curve reported.
  They are sealed with the setter's code hash (`phase_board_fx_freeze`) before any page song is built.
- **The dev cell** (`SET_TABLE`, in-sample, said so): **SET-lean** when some set effect's mean ln(J0 brd-fx / J0
  brd-prod) through the true DI against the truth on half B is below 0; **SET-none** otherwise, which stops with no
  page.

**Phase 3: the page brde-1.**
- **The draw.** From the pool less dev's DI files, and with factory files dev never used (B7). Whole blocks as
  shipped, half of each class's wet songs at the reduced level. One form a DI file (N5). The dry share is 1/3, or 1/5
  when dev's false-on rate is at most 0.10 (N4). Classes are as even as the pool allows. The page holds
  max(24, ceil(13 / r)) songs, capped by the pool, where r is the expected two-letter share and 13 is brdd-1's
  two-letter count. The draw is sealed (`phase_board_fx_page_draw`) before any page song is built.
- **The cards.** The regular layout; headphones asked. Songs where brd-fx set nothing play on one letter, at most 3
  (N8, `ONE_LETTER_MAX`); the rest count as ties in the all-songs row. Cards with tremolo are flagged
  phase-sensitive in the key. Every card also plays its clips **alone**, an aid only (B6): the in-song rank is the
  answer, and a card's use of the aid is stamped (`alone_used`) and read as a separate split.
- **The hold (B5).** The score holds the page when ln(J0 brd-fx / J0 brd-prod) on half B over the two-letter songs,
  the tremolo-flagged ones left out, has its 90% interval wholly above zero and its mean at +0.10 or beyond. It goes to
  the user citing F47 and F70, recommending the page be sat anyway.

**`BRDE_TABLE`** (`learn/board.py`, keyed by its read id; B4). The deciding row is the pooled two-letter cards at 90%,
delete-one-song. Beside, never deciding: wet, dry, by class, clustered by backing session, and the all-songs row.

| Cell | When | Then |
|---|---|---|
| BRDE-stopped | a coded stop before the page (FXK-none, SET-none, a technical stop) | no page; the stop and its evidence go to the user |
| BRDE-held | the score holds the page and the user has not asked to hear it | the effect size to the user; no page unless asked |
| BRDE-void | under 85% of the first hearings answered | not read; finish the page |
| BRDE-thin | fewer than 8 two-letter first hearings judged (power 0.5 at a true share of 0.8) | not a read; a second page sized from the share, or the user decides |
| BRDE-above | brd-fx heard above brd-prod | brd-fx is the current best for built songs with in-plugin effects; Phase 4 is planned |
| BRDE-unknown | not known by ear | a candidate; the share, interval and split rows to the user |
| BRDE-below | heard below | dropped as built; the dry and wet rows say whether false-ons or wrong settings lost |

brd-prod is not a new method: it is the product's output, which reproduces each built slot's current best. So a brde-1
cell moves a built slot whose best is brd-rebuild (clean) or brd-dyn (crunch) as if that entry were the read's second
(`board.PROD_OF`, `prod_second`). Every outcome carries the transfer limits (B8). The wet truths use Morgan's own
effects, so the setter's grid can reproduce them exactly. The factory prior may be lusher than records. The read is
against off, not against the song research. Released songs stay unjudged until Phase 4's live A/B.

**Renders (N6: a fresh evaluation counts 2).**
- Phase 1: the tail check 10; dev builds 32, plus 4 repeats; P0 about 336; FXK 144, plus 16 for the out-of-family
  twins.
- Product searches, after FXK-go only: about 265 a form, at most about 6.4k.
- FXW at most 64; the setter at most 1,664; the dev score beside at most 128.
- The page's renders are counted at its draw.
- Fresh prerolled renders on X are not yet measured: the first shard reports the rate.

**Names** (grepped free before this declaration): brd-fx, brd-prod, brde-1, `BRDE_*`, `FXK-*`, `FXW-*`, `SET-*`,
`phase_board_fx*`, the data folder board-fx, and the twin tags fx-wet and fx-oof. FXR is taken in these docs, so the
readability check is FXK. Seeds: board seed + 10 for dev, + 11 for the page.

**Implementer calls, for the reviewer.**
- The bleed-flagged songs stay in the pool, flagged.
- The grid is recomputed on the Q3 population.
- Every FXK and setter evaluation is prerolled, effects on or off.
- The FXK rules are as stated above.
- The X tail check's design and its −60 dB bar.
- The x0.5 reduced level.
- Dev searches only the forms of songs carrying a passing effect.

### Amendment after the code review (2026-12-08, `phase_board_fx_amend`)

The code review passed the code with 3 binding fixes and 12 non-binding ones. The fixes are in the same PR, at zero
renders. The ledger keeps `phase_board_fx` as first declared and appends `phase_board_fx_amend`, the declaration as
amended; a test holds the code equal to it.
- **SET-none is a coded stop at the freeze (binding 1).** `thresholds.json` is written once. The dev score records its
  sha256. The freeze refuses unless `set-dev.json` is sealed (`phase_board_fx_dev_outcome`), its cell is SET-lean,
  and its thresholds and their sha256 are `thresholds.json`'s.
- **The freeze covers every file the setter runs through (binding 2).** `freeze.json` records each file's sha256
  (`FROZEN_FILES`); Phase 3 refuses on any difference (`freeze_refusal`). The product's own files stay held by the pin.
- **A non-finite J0 never passes (binding 3).** A song with a non-finite or non-positive J0 in any FXK record is
  dropped and counted ("non-finite J0"). In the setter such a P drops the form, such a grid point is never chosen,
  and the dev score leaves such a pair out, counted.
- **Done from the non-binding list.** Every stage checks the pin first. FXK's features are read on half A like the
  setter's, with the whole values beside. D1's delay catch and false-on rates sit beside the setter's in
  `set-dev.json`. The outcome takes the alone split and the class counts beside. The page builder refuses when more
  than 3 songs play on one letter, counted where the letters are made. An effect whose own dev row leans worse is
  frozen off, with the reason. The shared backing sessions are named as a limit. The reused crunch answer's sha256 is
  recorded in the plan (the parity outcome holds no per-song answer to check it against). The grid gains the shipped
  upper quartile (setter at most 52 renders a form). The draw counts delay blocks outside 60 to 800 ms. The hold
  test's escape is gone. FXK reports the wet mean's interval beside.
- **Not done: searching the failing kinds' wet songs as negatives (non-binding 7).** It would add about 1.1k product
  search renders, so it is named as a transfer limit instead.

### Amendment for X's tail check (2026-12-08, `phase_board_fx_tail_amend`)

Phase 1 stopped at its first stage: the X tail check missed. The 6-s and 12-s kept renders differed by −1.6 dB of the
clip, against a bar of −60. The priming render's tail alone was silent (−70 LUFS every second), and the 6-s repeat was
bit-exact. So X carries nothing over between renders. Its output depends on the process's history instead: how much
audio ran before the kept render, and in how many calls. This holds even with every time effect off, so no preroll can
pass that bar.

The orchestrator made two technical decisions, and no stop is sealed:
1. amend the check;
2. after the silent-prime check below, use a silent prime and 0 s everywhere.

- **The render.** Every compared render of brd-fx is `board_fx_build.silent_render`:
  - a fresh process;
  - exactly one silent prime of the DI's length, with the same settings, discarded;
  - then the kept render at 0 s of preroll.

  The structure is asserted in code. On X it is bit-exact to `board.render_preset`'s DI-primed 0-s render, the
  sealed reads' convention, so brd-prod stays on it.
- **The silent-prime check** (scratch, 13 renders):
  - (a) the repeat is bit-exact;
  - (c) with effects off, the silent prime equals the old DI prime at 0 s, bit-exact;
  - (d) with effects on, the silent prime equals the old DI prime at 0 s, bit-exact. So the prime's content leaves
    nothing: no tail.
  - (b) one silent prime against two misses (−1.4 dB). That is the process's history, not a tail. One prime against
    two half-length primes of the same total gives −10.9 dB; one double-length prime against two full ones gives
    −35.9 dB.

  **Caveat:** every compared render keeps one structure, one prime of the DI's length.
- **The pass, as amended** (10 renders). The probe runs with its effects on and off. The check passes when the
  silent-primed repeat is bit-exact and the silent and DI primes give the bit-exact same kept render. A miss is still
  a technical stop. The first `tail.json` is moved aside, with its sha256 recorded, and re-recorded under this rule.
- **The 6-s findings, kept for the record.** The first amendment used one 6-s preroll everywhere. It was built, then
  replaced; it is on a side branch and was never a PR. Its measurements stand (scratch, 44 renders, by the score):
  - with the probe's delay and reverb, the 6-s and 12-s renders differ by −1.6 dB, J0 1.92 / 2.19;
  - with reverb alone, −2.0 dB;
  - with delay alone, −12.5 dB;
  - with every time effect off, −23.3 dB, J0 0.38 / 0.50.

  For scale, halving both mixes gives J0 3.23 / 3.76. It is not block alignment (12 renders): one sample of offset
  gives −86.6 dB and 512 samples −38.6 dB, and the difference is full by 4096 samples.
- **One preroll, 0 s.** It applies to the wet twins' truths, FXK, the setter, the dev score beside (both letters) and
  FXW.
  - The hold refuses unless both letters' records carry the same preroll.
  - The page refuses unless both entries' clip records do. brd-fx's clips must be rendered at 0 s, not at
    `board.render_preset`'s 6 s for a time effect.
  - Two identical presets so render bit-exact, and the page's one-letter equality holds.
  - The wet twins' truths now sit at 0 s, like the stored dry truths.
- **Earlier sealed reads.** Every stored card and score record of the board's reads (608 records, 111 songs) sits at
  0 s with no time effect on, and no song mixes prerolls. So none of them compared renders at different prerolls.

### FXK outcome (2026-12-09, `phase_board_fx_fxk_outcome`; audited: CONFIRMED WITH CORRECTIONS, `phase_board_fx_fxk_audit_amend`)

Phase 1 ran at ca42d18b in 20 min 40 s and used 512 renders. Everything here is by the score (J0); nothing was heard.

**The result: FXK-go.** Reverb is FXK-loop, delay is FXK-loop and tremolo is FXK-direct. 14 of the 16 dev songs were read; 2 were dropped because their carriers fell back on both forms.

| Effect | J0 separation, ln [90%] | Feature (paired, AUC) | Cell |
|---|---|---|---|
| reverb | +0.137 [−0.029, +0.303] on 7 | late_early 4/7, 0.47 | FXK-loop |
| delay | +0.128 [+0.029, +0.227] on 7 | cep_h 5/7, 0.35 | FXK-loop |
| tremolo | not read by J0 (declared) | mod_p 3/3, 0.88 | FXK-direct |

The audit made 7 wording corrections and changed no values:
- **One song carries both J0 passes.** f8de47665a08 alone decides them. Without it, reverb's separation is 0.065 and delay's is 0.086, both under the bar.
- **The two passes are not independent.** The three reverb+delay songs count in both.
- **J0 mostly penalises an effect that isn't there.** It rarely rewards the right one: g_dry is about +0.11, while g_wet's interval includes 0. So the loop setter will likely become a least-harm chooser, with negative thresholds and small margins, at the grid's lowest amount.
- **The features are blind on the true guitar too.** This holds for reverb and delay. The tremolo reader does see the effect.
- **The page draw counts out-of-range tremolo rates.** It now counts free-running rates outside 1 to 10 Hz (`tremolo_out_of_range`), as it already does for delay times.

**Reporting rows for the dev stage.** These are reporting rows only, never rules; they sit beside SET_TABLE's cell in set-dev.json (`board_fx_set.beside_doc`):
1. Each threshold's sign and margin.
2. For each on-call, whether J0 rewards it or only penalises it less.
3. The chosen amount against the true amount.
4. Splits: lush blocks against modest ones (reverb mix at least 0.3 or decay at least 5 s), shipped against reduced, and clean against crunch.
5. Every row again without f8de47665a08.

**Next.** The dev stage goes ahead as declared: `phase_board_fx_dev`, then the searches. It waits on disk space.

### The dev outcome and the freeze (2026-12-09, `phase_board_fx_dev_outcome`, `phase_board_fx_freeze`; audited: CONFIRMED WITH CORRECTIONS)

The dev stage ran at 42303c3a in 53 min and used 6,787 renders. All 20 searches took the rebuild route. Every number here is by the score (J0) and in-sample on dev.

**The cells.** FXW-none: d = +0.068 [−0.040, +0.176] on 14 songs. SET-lean: reverb −0.173 on 2 forms, tremolo −0.022 on 2 forms, delay never set.

**The freeze, as declared:**
- **reverb:** on when −gain ≥ +0.0031 ln J0. This threshold is a tie broken by the declared rule, inside the band where the score cannot be read.
- **tremolo:** on when the stem's mod_p ≥ 22.12. It is kept on a J0 row that cannot be read; its own evidence is the feature.
- **delay:** never.

The setter made 4 calls, all true and all on shipped blocks. Three of the four set the amount below the truth's.

**The page-size catch rate is pinned per wet form** (`CATCH_RULE`): 4/14, against a false-on rate of 0/14.

**The pool caps the page at 28 songs** (22 wet, 6 dry). About 6 two-letter cards are expected, so BRDE-thin is the likely outcome, and the pool cannot supply a second page.

**The page's form is the user's call before any draw.** The options are to sit the page as declared, to amend it to whole blocks as shipped, or to park brd-fx.

### Phase 3: the page (declared 2026-12-09, `phase_board_fx_page`; code `learn/board_fx_page.py`)

**The user's choice (2026-12-09, relayed by the coordinator).** The page is sat as declared. The user agreed in advance that a BRDE-thin result means "park, or build more songs", with no re-analysis of the page's cards, scores or splits. The outcome prints that decision beside a BRDE-thin cell.

**The gate.**
- **Board entry:** brd-fx against brd-prod on brde-1.
- **Product change:** on BRDE-above, the product sets reverb, delay and tremolo from the song (Phase 4, a separate plan).
- **Cheapest:** the page as declared, sized by `CATCH_RULE` and capped by the pool, with no songs beyond the page's wet twins.
- **Next:** each `BRDE_TABLE` cell's own "then"; BRDE-thin as the user decided.
- **End to end:** song → the product's preset → the setter → heard against the song.

**What runs, in order.** None of these steps change a rule. They call the frozen `page_draw`, `page_size`, `dev_page_rates`, `hold_rule` and `brde_outcome`, and the frozen setter.
1. **The draw (zero renders, sealed as `phase_board_fx_page_draw`).** The pool less dev's DI files, one form a DI file (N5), and factory files that dev never used (B7). The dry share follows N4; dry crunch songs come only from the reusable brdd-1 runs (B2). The size is n = `page_size(catch, false_on, cap)`, where the cap is the DI files left. Each wet row's block is resolved at its backing's tempo. The draw records `delay_out_of_range`, `tremolo_out_of_range`, the expected two-letter count with its power beside, and the frozen setter's hash. A short draw, or a block key the dry preset lacks, is refused.
2. **The builds.** A wet twin costs 2 renders (the first two are repeated, bit-exact). A dry song is copied under the page root at zero renders.
3. **The product's stages, as on dev.** Separate, rebuild, model, carriers, then search with `--route auto`, pinned to 0.7.133. A dry crunch song reuses product-parity-crunch's sealed run (B2).
4. **The setter.** It is refused unless `freeze.json` is sealed, `freeze_refusal` is None, and `set-dev.json` is sealed with SET-lean. The step measures each form with dev's modes, decides at the frozen thresholds and applies the decision on brd-prod's preset. A form the setter cannot read keeps brd-prod's preset.
5. **The entries (sealed as `phase_board_entry_brd-fx` and `phase_board_entry_brd-prod`).** A song where brd-fx's preset equals brd-prod's is a no-change song. At most 3 of them stay on the page as one-letter cards (`one_letter_keep`); the rest leave the page and count as ties in the all-songs row only. `entries.json` records `sure_thin` when fewer than 8 songs are two-letter, since such a page can only read BRDE-thin.
6. **The truth controls, then the cards.** Every page song's truth control runs first, in one pass before any letter renders. A miss on a song whose truth was rendered on the original plugin is a path mismatch (`RENDER_PATH_RULE`): it goes to the X check, and its truth is re-rendered on X by a declared amendment. It is never a fault and never BRDE-stopped.
   Then both letters of every song on the page are rendered. Controls and letters both go through `render_doc`: one silent prime, then 0 s of preroll. Each clip record carries its `preroll_s`.
7. **The score and the hold (B5).** The hold reads each letter's `preroll_s` from its clip record. A song whose letters sit at different prerolls is refused. The tremolo-flagged songs are left out.
8. **The page.** `build_brde_page` under the board root (`reads/brde-1`), with the alone aid; the intro asks for headphones. It is sealed as `phase_board_read_brde-1`.
9. **The read and the outcome.** `brde_outcome` on the answers. A hold without the user's ask reads BRDE-held with no page; a sealed page stop reads BRDE-stopped.

No draw and no render runs before the independent code review.

### brde-1's outcome: BRDE-thin, certain, with no sitting; brd-fx parked (2026-12-09, `phase_board_read_brde-1_outcome`; audited: CONFIRMED WITH CORRECTIONS, wording only)

**The run.** Every stage from build to entries ran at main 057165f5 and exited 0. The two entries were sealed in PR #692.

**The result.** The frozen setter turned no effect on for any of the 28 page songs, so brd-fx's presets equal brd-prod's on every song (one `presets_sha256`).
- 0 songs are two-letter, 3 are one-letter and 25 are left off. All 28 are no-change songs.
- The setter read 21 songs. It could not read the other 7, because the product fell back to brd-model's preset: on 6 the carrier failed its ±2 ms placement check, and on 1 the rebuild was not finite.
- The highest scores stayed under the frozen thresholds:
  - reverb: +0.0008 against +0.0031 (ln J0);
  - tremolo: mod_p 21.09, on a dry clean song, against 22.12;
  - delay: frozen at "never".

**Why it is certain.** BRDE-thin needs fewer than 8 two-letter songs. Even if all 7 unread songs had fired, the page would hold 7. No declared read path fits a page that is thin before it is built:
- `read --stopped` codes BRDE-stopped, which is for a coded phase stop;
- the answers path needs a sitting.

So the outcome row records the thin cell from the sealed entries' counts, and `read.json` is not written. No sitting was held: no truth control, card render, score, hold or page. The 3 one-letter songs were skipped, because with no two-letter card they check nothing.

**The audit's corrections (wording).**
1. The page has 4 tremolo songs, not 3. The 3 that were measured read 16.07, 12.35 and 11.99. The fourth, 4c6a81b0accd, was not measured because its rebuild fell back.
2. `entries.json`'s `renders` field (1,092) counts only the setter.
   - The page's stages used 6,181 renders: builds 48, model 300, searches 4,741, setter 1,092.
   - brd-fx used 13,579 in all: FXK 611, dev 6,787 and the page 6,181.

**Why the setter fired on none of these songs.** This is the known weakness, not a bug. Each frozen threshold sits on dev's second-best true score, so the thresholds are in-sample. Below dev's top two, the page's reverb scores look like dev's. The dev audit had already rated the reverb signal weak, and it had noted that tremolo reads low through the stem.

**The user's decision (2026-12-09): "Park, plan a delay detector".**
- brd-fx is parked. There is no second page and no re-analysis of brde-1, as the user agreed in advance for BRDE-thin.
- A delay detector will be planned separately, under its own gate. This setter froze delay at "never".
- The product is unchanged: 0.7.133 ships every time effect off. brd-prod keeps the built slots.

## Any Mac: the song-file path off this Mac (declared 2026-12-09)

**Declared 2026-12-09** (ledger `board` `phase_product_anymac`). From the any-Mac plan (planner) and its independent
review (PASS WITH AMENDMENTS: B1 to B6 binding, all accepted; N1 adopted). The user's decisions: D2, swap the stock DIs
to open-licence ones in a separate plan (the stock DIs are not touched here); D6, yes, our nets ship with every
training source named. This unit is U0: the trace's code, the starved run's outcome table, B1's canary and the traced
runs. No preset the product ships changes.

**Gate.**
1. Board entry: none new. It ships the current best entries (product 0.7.133: clean brd-rebuild, crunch brd-dyn,
   fallback brd-model) to any Apple Silicon Mac, as the user chose on 2026-12-09. Drift signal: this milestone passes
   with no board change; the delay detector (brd-delay) is the next entry.
2. Product change: `generate` with a song file gives the same route and preset off this Mac. Today it stops for want
   of the model's data and answers by research. This Mac is unchanged.
3. Cheapest: B1's canary under a scratch HOME first (2 renders), then U0's trace trimmed by N1, before any record,
   bundle or setup code.
4. Next: if B1 does not render, stop and ask the user D8 (a second macOS account). Otherwise U0's list fixes U1's
   sealed records and U2's manifest, and the starved run (U5) reads `PCF_TABLE`.
5. End to end: equivalence to the sealed product presets (heard on brda-1 and brdd-1) from the song file in a starved
   HOME. No new quality claim; every number is by the score.

**B1, the canary under a scratch HOME (run 2026-12-09, before the declaration).** `scripts/route_canary.py` from a
tracked-files export, under `env -i` with a scratch HOME empty but for part C's two recipe files in its data root
(byte-equal copies), because the canary's renderer checks them. The copied recipe still carries its unread home path;
U1's re-sealed recipe replaces it. Morgan Amps Suite X rendered: not silent, no
refusal, no licence prompt seen by the run. The kept render's sha256 equals the release pin (`same_as_release` true),
and the Swift server rebuilt under the scratch HOME has the same sha256. 2 renders. D8 is not needed.

**U0, the trace** (`learn/product_trace.py`):
- `hook` writes a `sitecustomize.py` that every stage's Python process loads through `PYTHONPATH`. Its audit hook logs,
  per process, each distinct file opened, listed, globbed, made, renamed or removed, each library loaded and each
  child started. `soundfile` opens in C, so the hook wraps its `SoundFile` at import. It does not see the plugin's or
  the Swift server's reads, extension modules' loads, or `os.stat`. The starved run is the proof; the trace is the
  list.
- `report` gives each path one location class (`CLASSES`): the trace, the run's work, the input song, the
  environments, caches, the plugin's tracked files, its untracked files, the data root, temp, places not on every Mac
  (Homebrew, `/usr/local`, `/Applications`), the system, or unclassed. A bytecode file takes its source's class (with a
  valid `.pyc` the import system opens only the bytecode); only an environment's bytecode and the Swift build cache are
  "cache". A data-root read also gets the plan's row (`DATA_ROWS`: how the file gets to another Mac), or is listed as
  unlisted for U1 and U2. For U5 the report also flags a Python child with no process header and a temp path read but
  never written.
- `hashes` compares a work folder's stage hashes (stem, start, DI, carrier, answer) with the sealed product run's and
  the board's plan row.
- The runs (N1): the clean parity song (635f78ef5f20) in full by the default route; the crunch parity song
  (63058735d1d4) by `--route model`, then its rebuild and carrier alone at zero renders. The reference XMLs come from
  `--write-only` on copies of the sealed records. About 300 renders.

**After the code review of U0's code (PASS WITH FIXES, 2026-12-09).**
- Fix 1: a bytecode file is classed by its source. The clean search had opened set3's `_tools/classify` module from
  its `.pyc` only, which the first report classed as cache. The chain: `full_controls_c1b.mic_lists` →
  `pipeline_fix.goat_labels` → `goat_ear_passed` → `goat_ear_page.heavy_candidates` → `firmly_driven`, which imports
  and runs `classify`. On another Mac without
  that folder it would be an ImportError.
- Fix 2: `references/datasets-set3/_tools/` is a mic-list source row. U1's acceptance carries it: with the sources
  hidden, the mic lists come from the sealed record without reaching `goat_labels`, so without importing `classify`.
- Fix 3: the leak cell tests each path as logged and resolved, and each child's executable as well as each header's
  prefix (a child started with a stripped environment leaves no header).
- Also: a song row without a final preset codes PCF-stopped; the places not on every Mac have their own class.
- The report was rerun on U0's logs (zero renders).
- The scratch HOME (N8): the data root's `product-parity-anymac/home/` is a scratch HOME for B1 and U5. It holds a
  scratch data root and a scratch `Library/Caches`; neither is real data, and real data is never placed there except as
  the declared copies.

**The starved run's table (`PCF_TABLE`, for U5; precedence top to bottom).**

| Code | When | Then |
|---|---|---|
| PCF-leak | a read under the real HOME outside its allowances (the scratch HOME, the exported plugin tree, the trace's folder, the base CPython), each path as logged and resolved, or any process or child on one of this Mac's three venvs (B2) | void: fix the leak and rerun; no outcome sealed |
| PCF-stopped | setup or a stage stopped, or a song is missing or has no final preset | the gap names itself; fix; rerun |
| PCF-exact | on both songs every stage hash and the written XML equal the sealed ones | ship |
| PCF-within | on each song the preset through the true DI on half B within 0.10 in ln J0 of the sealed product card, no new fallback, the same amp | ship; "equal by the score"; name the first differing stage; the null rule beside |
| PCF-differs | anything else | do not ship; pin or split the environment; rerun |

The starved run goes under `env -i` with the trace on. A canary with no release pin for its server (`None`) reads
"equal by the score" and is not called drift. With two songs no interval is declared. One product environment if the
run reads PCF-exact or PCF-within; otherwise the three version sets are locked separately and the row is rerun. The
lock starts from the main venv's numpy 2.5.1 and scipy 1.18.0, with torch 2.14.0 (B6).

### U1: the sealed records (2026-12-09, `phase_product_anymac_records`; code `learn/product_records.py`; zero renders)

Each record stands in for a private source only on a Mac that lacks the source. Where the source exists (this Mac),
the value is computed as today and must equal the record (with order); where the source exists and the record does
not, behaviour is today's (N3). Each record's sha256 is pinned in the code and in the ledger row; a wrong record refuses.
- `c3/trained-union.json`: per amp, the controls C2 trained, with the C2 state's sha256. `full_controls_c3.hold_for`
  reads it when C2's records are absent.
- `mic-lists.json` (in GOAT's folder): per amp, GOAT's short mic lists. `full_controls_c1b.mic_lists` reads it when GOAT's units file
  is absent, so it never reaches `goat_labels` and never imports set3's `classify` (the U0 code review's fix 2).
- `recipe-x-portable.json`: X's recipe with the average's path relative (the only change; the path is never read).
  Setup lays it down as `recipe-x.json`; `direct_stems.recipe_x_refusal` accepts either sealed sha256.
- `menu-S-table.json` (B3): per amp and class the factory start's file, its key order and the values the stored menu
  canonicalised: switches off, amp reverb 0, the effects section on, and the original layout's two per-side cab stereo
  switches. Only `true`, `false` and `0`: no factory knob value. `write_menu_s` (standard library, setup's step) builds
  `menu-S.json` from the user's own X factory folder.

**Results (zero renders).**
- On this Mac every record equals its computed value and its pin. The menu built from X's factory folder through the
  table equals `menu-S.json` byte for byte, so B3 holds and D7 is not needed.
- `product_path answers` ran on copies of the two sealed parity work folders under a scratch HOME. The scratch held no
  C2 or GOAT source, and its menu-S was built from the table. `cls`, `gain_db`, `model_lufs`, `answers` and
  `stem_feat` equal the sealed `answers.json` on both songs.
- With GOAT's sources hidden, the mic lists come from the record and `classify` is never imported (tested in a fresh
  process).
- `learn/product_path.py`, `learn/product_rebuild.py` and `scripts/model_preset.py` are byte-unchanged (tested), and
  none of the edited files is frozen or pinned. The stock DIs, `a1/plan.json` and `ls/s-table.json` belong to the
  stock-swap plan and are not touched here.

### U2 and U3: the bundle and the starved run's runner (2026-12-09, `phase_product_anymac_bundle`; zero renders)

Gate: no new board entry. The bundle lets product 0.7.133's entries (brd-rebuild for clean, brd-dyn for crunch,
brd-model as the fallback) run on another Mac; on this Mac the product does not change. Drift signal: no board change
at this milestone; brd-delay is the task that puts the next entry on the board.

**U2, the bundle (`learn/product_bundle.py`).** `build` stages the asset `songfile-data-1` privately under the data
root's `product-bundle/` folder, at the same relative paths `learn/` reads, so no code path changes. Nothing is
published from this module; the release is the product session's, after U5's audited outcome and the user's D9.
- Members, byte-equal: X-LANCE's manifest and the code subset its separator imports (U0's trace) with its LICENSE and
  system card (no `.git`, no data lists, no training code); the adopted model record; the settings model's two runs
  (records and weights); C' fold 2; the average spectrum. U1's records: the trained union, the mic lists, the menu's
  override table, and the portable recipe laid down as `recipe-x.json`.
- One declared change (the U1 code review's note 2): `model-input-lufs.json` with each stored answers.json path
  removed from `sources` (74 home paths, never read). Its sha256 and model level per source stay; the bundle's copy
  has its own pin. This Mac's live file is unchanged: `board.MODEL_INPUT_LUFS`' sha256 belongs to brd-model's runner
  and to the stock swap's `stock_now`, not to the product path, which reads the schema, the key fields and `lufs`.
- Fetched by setup, never in our asset: the separator's weights at their pinned Hugging Face revision (D10). Written
  by setup: `menu-S.json` (`write_menu_s`, B3) and `a1/plan.json`. Replaced by U1's records: the hold's C2 sources,
  GOAT's mic-list sources, set3's tools. Made at run time: the render slots.
- The stock asset (`songfile-stock-di-1`: open-r's four CC BY 4.0 riffs at `stock-open/`, byte-equal to the plugin's
  `samples/riffs/`, and open-r's s-table; the stock list in the song-file manifest) is filled and pinned by the S5 PR
  (2,802,281 bytes, `STOCK_ASSET_PIN` 2b579b38…). Its pin and the manifest's (`MANIFEST_PIN` f03bc271…, the adopted
  form) are computed from the set's sealed files, so the adoption on disk moves neither; `build` stages it only once
  the ledger holds `phase_product_stock_adopted`, and reports the manifest unpinned before. songfile-data-1's
  `ASSET_PIN` is unchanged. The song-file manifest has no slot left (0.7.136).
- Coverage (U2's acceptance): every read in U0's two traces is a data-root path with a disposition (member, fetched,
  setup, stock slot, replaced, run time, a member's folder, an absent probe) or a class with a source on another Mac.
  A read classed unclassed, plugin_untracked or not_portable stops, as does a data-root read with no disposition (the
  U0 code review's carry-forward).
- The scan (B5): text members, the weights' zip internals (names, pickle and small parts as text, storages as bytes)
  and array headers, for home paths, the account name, Downloads paths, the private title lists, band names outside
  the attribution list, and audio anywhere. The menu table's factory preset names are whitelisted for the band check
  only (the U1 code review's note 3). The tar is deterministic: ustar, sorted, uid and gid 0, no user or group names,
  mtime 0, mode 0644; gzip with no file name and mtime 0. The manifest (path, bytes, sha256, kind, licence, change)
  has no time field and is pinned.
- Training sources (D6: yes, with every source named): compiled from the nets' run records on this Mac. The private
  list keeps the bands; git gets the datasets, their terms and counts.

**U3, the runner (`learn/product_parity_anymac.py`).** It never calls git and never reads origin/board; seals come
from the plugin tree's tracked ledger.
- `lock`: the candidate lock (B6) from U0's traced imports, by each venv's metadata.
- `stages [--env PY]`: separate, answers, rebuild and carrier, each on the sealed run's inputs in a fresh folder,
  against the sealed hashes (zero renders). The first differing stage names the package to pin.
- `plan` (once): per song the sealed work folder's hashes and answers' fields, its route, its parity plan (sha256
  against the tracked ledger), its sealed card (the sealed preset's, on the plan's render path) and the XML 0.7.133
  writes from it (`--write-only` on a copy, no `--name`); the stock record (B4). After the stock swap's adoption the
  references are S5's two runs on these songs, and `plan` refuses until their reader is coded.
- `compare` (U5): the stage hashes, the answers' fields and the written XML against the plan; route, amp, fallback;
  B2's leak; the trace's stops (as in coverage); the stock record against the plan's (B4).
- `cards`: 2 renders a song whose preset differs, through the true DI as its sealed card was rendered (clean brda-1's
  card, crunch brdd-1's, with the crunch residual against the sealed card's alone audio), under a run marker. Coded,
  not run.
- `outcome` (once): `PCF_TABLE` by `pcf_code`, the cards' ln on half B and the null rule beside (crunch only:
  clean's sealed card kept no alone audio).
- The PR review's fixes:
  - ln counts as 0 only where the answer and the written XML are both equal. An equal answer with a different XML
    codes PCF-differs at stage `write` (the writer or the factory start), because a card renders the work records and
    cannot hear it.
  - A read of a replaced source that exists in the scratch stops U5, because such a run is not starved.
  - The tracked list is the export's own git-archive listing, taken when the export is made.
  - The factory-name whitelist applies to the menu table only.

**Results (zero renders; 2 separations in the stages self-check).**
- The bundle: 33 members, 44.5 MB, every pin holds, the scan is clean (no member and no tar header flagged), and two
  builds give the same bytes. Coverage: no stop on either song.
- Training sources. The settings model: Cambridge-MT (18 bands: 1787 plugin rows, 117 real units), GOAT (335 real or
  capture DI units), MedleyDB (2 bands, 4 units), Telefunken LFTL (1 band, 5 units), TONE3000 (133 capture units from
  27 creators or packs), and the plugin's renders. C' fold 2: Cambridge-MT and Telefunken LFTL (5 K3 bands each),
  Guitar-TECHS P1 and the plugin's renders. The separator fine-tune kept step 0, so its library only chose the kept
  checkpoint. One item is open: the C' cache's bands outside K3 have had no record since the 2026-11-23 cleanup, so
  Guitar-TECHS P1 is named from the plan's record only.
- The starved answers stage, rerun with the U1 code review's note 1 (traced, on the CPU, the scratch moved aside, never
  deleted) and the bundle's input level: the sealed answers on both songs, no read outside the scratch, the plugin
  tree and the interpreters, no private source path.
- The stages self-check with this Mac's three venvs: the stem, answers, DI and carrier equal the sealed runs' on both
  songs. The reference XML is the same bytes twice.
- The candidate lock: 25 traced distributions, no conflict once numpy, scipy and torch follow B6; their install
  dependencies resolve when U4 locks with hashes.

Next: U4 (setup, the product session) installs the bundle and the lock; the stock swap's adoption fills the slot; U5's
starved run reads `PCF_TABLE`.

**U3's reader of S5's references (2026-12-12, `phase_product_anymac_references`; zero renders).** Once the tracked
ledger holds the stock swap's `_adopted` row, U3's references are S5's two real runs on the Any-Mac songs, as U3
declared; before it, the sealed parity runs.
- `plan` reads the stock swap's `adopt/runs.json` and `adoption.json`, each refused unless it is the `_adopted` seal's.
  The runs must have agreed, the set must be the seal's, and each song's route, preset and XML must be the ones the
  seal lists.
- Per song, the run's folder is checked against `runs.json`: its stage hashes and answers' fields, its route and its
  preset (`board_fx_set.prod_doc`, as S5 recorded it). Its XML must equal the recorded sha256 and `--write-only` on a
  copy of the folder. The song file must be the run's. The live stock must be the runs' (B4).
- The render path comes from the stock swap's sealed plan, read with the tracked ledger entry (no git).
- `cards` renders through `product_stock.card`, as S5 rendered its cards, and reads ln J0 on half B against S5's card.
  S5's cards kept no alone audio, so the null rule has no song on these references.
- `stages` seeds from, and compares with, the reference run's folder.
- On this Mac, against the `_adopted` seal: both songs' references hold, and `--write-only` reproduces both runs'
  XMLs.

**U5, the starved run (2026-12-12, `phase_product_anymac_outcome`; audited CONFIRMED WITH CORRECTIONS, wording
only).** The code is **PCF-exact** on S5's references.
- **How it ran.** The product session ran setup under a fresh scratch HOME from the staged bundle and a `git archive`
  export of 8246a12a; `verify`'s canary was bit-identical. Then `scripts/model_preset.py --song … --cls … --start 0`
  ran on both songs under `env -i` (HOME the scratch, `PATH=/usr/bin:/bin`, the trace on), with the product
  environment's interpreter and no `--name`. Then `compare --export-list`, `cards` and `outcome` ran.
- **The result.** On both songs every stage hash (stem, start, answers, DI, carrier, answer) equals S5's real run, and
  the written XML equals S5's real-run XML byte for byte. The route is rebuild, the amp is the same and there is no
  fallback. The leak cell is clean: no read under the real HOME outside its allowances, and only the product
  environment's interpreter ran. There was no trace stop and every Python child had its header.
- **PCF_TABLE's wording.** Its PCF-exact row names the 0.7.133 `--write-only` XML. On S5's references the reference is
  S5's real-run XML, which `--write-only` on S5's folder reproduces (PR #716's review).
- **No card.** No song's answer differed, so no card was due and no `cards.json` was written. That is correct.
- **Cost and measures.** 552 renders (12 + 2 + the search, 269 clean and 255 crunch) and 2 separations. Each song took
  270 s (clean) and 256 s (crunch) end to end. The largest single process in each run's tree used about 1.22 GB
  resident, from `/usr/bin/time -l`.
- **Corrections from the audit.**
  - The launcher copied each song with no sha256 check first. The audit checked afterwards: both copies equal the
    plan's song sha256.
  - `compare` ran from a worktree with no `.venv`, so its check of this Mac's main `.venv` pointed at a missing folder.
    The audit found no process, spawn or read under the checkout.
- **Audit notes.**
  - Native processes (the AU server, the plugin, `swiftc`, `ps`) are outside the trace, as declared.
  - `swiftc` reads the Command Line Tools, so a fresh Mac needs them.
  - This is one run of two songs, with no interval declared.
- **U6 to-do from U5:**
  - `compare --input`, so the song file is classed as input (U5 put each song copy in its work folder);
  - `--label` for `compare` and `outcome`, so a rerun does not hit their write-once records;
  - the launcher checks each song's sha256 before the copy;
  - the Command Line Tools named in `status` and NOTICE if they are not already.
- **Next:** U6 (the product session) after the user's D9 (publish). D9's open items are D6's sources list
  (`complete: false`) and the TONE3000 wording.

## brd-delay: a delay detector from the song (declared 2026-12-09)

**The gate.**
1. Board entry: brd-delay (the product's preset at 0.7.133 with delay set from the song) against brd-prod, on the page brdl-1.
2. Product change: on BRDL-above, `generate` sets delay from the song (Phase 5, its own plan).
3. Cheapest: zero-render code first; then the screen, the twin round and the freeze; then one held-out read on the 28 unheard brde-1 songs, which are the first page when the frozen detector fires on 8 or more (B5).
4. Next: the DLS and BRDL cells below.
5. End to end: a page by ear, the score beside and never a hold.

The plan is `delay-detector-plan.md` (2026-12-09, with its appended review decisions). Its review passed with amendments B1 to B7, all binding and all accepted. The ledger row `phase_board_delay` holds the declaration (`learn/board_delay.py`, `declaration()`), the plan's and review's sha256 and every implementer call. Zero renders and zero separations at declaration.

**Code.**
- `learn/echo_asym.py` (U1): the time-order echo measure. In pitch bands, strong note starts followed by a quieter, one-way repeat at the same lag; unlike the cepstrum it survives tape drift. Its constants are declared with their sources (B4).
- `learn/board_delay_screen.py` (U2): the feature table (dev in-sample, E1e as B2 filters it, the bank's dry stems, the twins), Phase 1's report (`screen-a.json`, a report, never a cell: B3) and Phase 3's one held-out read.
- `learn/board_delay_twins.py` (U3): Phase 2's wet and dry twins of one performance from the stem-pairs bank's recipes, rendered on X; the leak test (B7, N5); the twin report and its DLT cell.
- `learn/board_delay_fit.py` (U4): the classifier (L2 logistic on 32 inputs), the level regressors or the user's prior (the factory median), the operating point, and the freeze.
- `learn/board_delay_page.py` (U5): the census (the supply by tier, the sessions a fresh page may use, the projection) and the page draw.
- `learn/board.py`: `BRDL_TABLE`, the reads brdl-1 and brdl-2.

**The held-out set (B1).** The 28 brd-fx page forms were read once by brd-fx's frozen setter (delay frozen at never). This work has not opened their delay truth beyond the plan review's counts (the beat forms, the 16-ms form). The held-out loader refuses to run before the freeze is sealed, refuses a second read, reads only the page draw and the work folders' audio, and never opens the page's set records. D1's row there is labelled "already computed by brd-fx". Every form is measured before the detector runs. A data fault (`DLS-broken`) writes `held-out-broken-<k>.json` with the fault and the freeze's sha256 only, never the read itself; after the data is fixed, the read reruns only under the same freeze.

**Phases and their keys.**
1. Phase 1, screen part A (`phase_board_delay_screen_a`): time hits within 10% and 5%, the cross-validated on/off AUC (by backing session; by DI file beside), the operating point, the bank's false-on rate, the level tests, the E1e-to-X transfer row and the classic rule and D1 beside. A report only.
2. Phase 2, the twins (`phase_board_delay_twins`, then `_b<K>` per later batch): 200 twins a batch, a first round of 2 batches (B3), then `DLT_TABLE`:
   - `DLT-round`: the first round is not built yet;
   - `DLT-more`: on the same evaluation rows (all but the newest batch's twins), the AUC with the newest batch in training beat the AUC without it by more than its interval's half-width; add a batch;
   - `DLT-freeze`: it did not; fit on every batch and freeze.
3. The freeze (`phase_board_delay_freeze`): the weights and the threshold, and the sha256 of `weights.json`, `report.json` (its false-on rate decides DLS-fresh against DLS-stop), the detector's code, every file that builds the read's inputs or decides its cell (`board_delay`, `board_delay_screen`, `board_delay_page`, `song_aug`, `board_fx`), the source of `board.py`'s cell functions, numpy's version, and the census (the supply the projection uses). Every later stage refuses on any difference.
4. Phase 3, the held-out read (`phase_board_delay_screen_outcome`), `DLS_TABLE`:
   - `DLS-broken`: a data fault; fix and rerun with the freeze unchanged;
   - `DLS-page`: on-calls on 8 or more held-out songs; brdl-1 on them (at most 3 one-letter cards);
   - `DLS-fresh`: fewer on-calls, but true-ons exceed false-ons and the census supply gives 8 or more expected cards; a fresh-song page (U6, coded only then);
   - `DLS-stop`: otherwise; no board read, never "delay cannot be read".
5. The page draw (`phase_board_delay_page_draw`), then the entry (`phase_board_entry_brd-delay`) and the read (`phase_board_read_brdl-1`), `BRDL_TABLE`:
   - `BRDL-stopped`: no page (DLS-stop or a technical stop);
   - `BRDL-void`: under 85% of first hearings answered;
   - `BRDL-thin`: fewer than 8 two-letter first hearings judged;
   - `BRDL-above`: brd-delay heard above brd-prod (the all row, 90%); brd-delay becomes the best entry;
   - `BRDL-unknown`, `BRDL-below`: brd-prod stays.
   A fresh page 2 (brdl-2) decides alone; the pooled row is beside at 95%.

**The code review (2026-12-09, PR #695: PASS WITH FIXES).** The five binding fixes are in: the freeze covers the read's files, `report.json` is checked, DLS-broken keeps the fault only, B2's E1e-to-twins transfer row is in the twin report, and the stock base is declared (`STOCK_RULE`). The held-out page's base is the 0.7.133 stock under brd-prod's sealed presets for all 28 songs, and its draw records the sealed brd-prod entry. A fresh page records `board_model.model_data_now()` at plan time and for each song, and refuses on a change. On BRDL-above, Phase 5's parity runs on the stock in force then. Also taken: E1e keeps 199 clips; a twin's factory time under 60 ms is redrawn; 3/4 of a beat joins the beat split; band levels in float64; each held-out window's sha256 is recorded.

**Phases 1 and 2 ran; brd-delay is parked before the held-out read (2026-12-09, amendment 1).**
- **Phase 1, screen-a** (`phase_board_delay_screen_a`, zero renders):
  - The on/off AUC was 0.909 by session (0.946 by DI file). Time was within 10% on 4 of E1e's 125 delay stems. The operating point fired on nothing.
  - The audit found that the 0.909 measured the source, not the delay: within E1e the AUC is 0.504, and dry E1e against the dry bank already gives 0.916.
- **Phase 2, the first round** (`phase_board_delay_twin_report`): 400 twins, 1,604 renders, 800 separations. The repeat check was bit-exact.
  - `DLT-freeze`: with batch 1 in training the AUC is 0.762 [0.689, 0.835], against 0.759 without it.
  - The E1e-to-twins transfer AUC is 0.563.
  - Beside, in no cell: on the twins' 400 wet stems the best time reader is within 10% on 125 (the declared measure and D1's cepstrum alike). On the guitar-alone renders it reaches 186 at most. Under mix 0.15 every reader is near chance, and that is where the factory delays sit.
- **The audit** (`delay-twins-audit.md`, sha256 05564296…) **is CONFIRMED WITH CORRECTIONS.** Its six corrections are in the twin-report row. The main ones:
  - The freeze would get a finite threshold: about 0.2 on-calls are projected on the 28 held-out songs, so DLS-stop is above 99%.
  - The mix level would come from its regressor.
  - On the twins alone, the on/off read is at chance where the factory delays sit: 0.49 under mix 0.15, and 0.56 at the reduced level.
- **The user parked brd-delay and kept the 28 held-out songs unread** (`phase_board_delay_stopped`, code `BRDL-stopped`).
  - It is a stop before the read: no freeze, no held-out read, no page.
  - `BRDL-stopped` is the cell for "no page", and its "then" is this park's: delay stays as research sets it, and brd-prod keeps the built slots.
  - DLS-stop is not used, because its match is an outcome of a held-out read that never runs.
  - The held-out loader refuses while the key is sealed, before the freeze or any file is opened; a test holds this.
- **Reopen** (`board_delay.REOPEN`), on either condition:
  - a stem time reader within 10% on at least 60% of factory-kind twins' wet stems, scored with the twins' backing sessions held out;
  - an ear check showing that factory-level delays are heard in the band mix.

  A sealed amendment must name the condition met and lift the stop. The twins stay on disk as reusable data.

**Fixed rules.** An on-call at the wrong time counts as a false-on (the orchestrator's section 7.2). An unreadable delay level takes the factory population's median: mix 0.17, feedback 0.30 (the user, 2026-12-09; the user's "about 0.32" was the grid's upper feedback point, and the measured median is 0.30). A fresh page keeps half as shipped and half reduced, and its wet blocks hold the delay module only (B7). Route 3's 31 files are not released; the census reports whether they would be needed.

## brd-open: the stock-DI swap (declared 2026-12-09)

Code `learn/product_stock.py`; ledger `phase_product_stock` (later `_sets`, `_answers`, `_outcome`, `_adopted`). The plan passed review with amendments: B1–B8 are binding and N3 is adopted. Zero renders at declaration.

**Why.** The product's model path (its start and its fallback) picks the amp by rendering each amp's answer through two stock DIs a class. The four stock sections come from Cambridge-MT multitracks, which Any-Mac cannot ship. The user's D2 (c) of 2026-12-09: swap them for open-licence audio (CC BY 4.0) and switch this Mac's product too.

**The gate.**
- **Board entry:** brd-open, the product's three routes on four CC BY 4.0 stock DIs, against brd-prod (0.7.133). It is a parity entry forced by the licence, so at best it reads level with the current best. That is a drift signal, named here.
- **Product change:** the stock DIs become open-licence audio. The amp pick and the output gain can change; where the amp changes, every searched setting does. Any-Mac can ship the files.
- **Cheapest:** data only. Nothing in `learn/product_path.py`, `learn/product_rebuild.py` or `scripts/model_preset.py` changes. S0 and S1 are zero renders; 336 renders a set count the amp changes; searches run only where the amp changed or B3 fails. About 4.1k renders are expected.
- **Next:** each SDS cell's own step (below).
- **End to end:** song file → product preset on the new stock, against the 0.7.133 product preset, through the true DI on half B by the score, on the 26 sealed parity songs (8 clean, 18 crunch). Page brdo-1 against the song runs only if the score cannot settle it (D-b). Released real songs stay unjudged.

**The two candidate sets (S1, zero renders).**
- **open-m:** four 10.25 s sections (a 0.25 s lead-in, then 10 s) cut from Guitar-TECHS P1/P2 direct-input scales and chords. Each is the nearest window to one stock DI in use by `r1_di.distance`, each on its own file, assigned greedily. Out: P3, the hum list, held-out material, files the user drops (D-a), and any window that clips or fails B8.
- **open-r:** the shipped riffs, copied bit-exact (clean `chords` and `line-mid`, crunch `line` and `chords-high`). The clean `chords` riff is synthetic; the user is told at D-a.
- **The checks:** the licence record (cc-by-4.0 with its Zenodo id), activity, clipping, length, and stereo sources dual-mono over the cut span or one channel declared.
  - **B8 (the orchestrator's call on the code review, 2026-12-09):** the measure step's own consequence decides. After `song_bank.measure`, the section's balance against the average guitar (each level-free, mean |dB| over 80 Hz–8 kHz) must be at or under the worst stock section in use: 3.5 dB today. The other three sections in use read 0.4–1.2 dB.
  - Beside it: the max dB, and the share of the band's bins whose wanted correction lies beyond ±15 dB. That share was the first bar (0.314 today). It would have removed three of the four riffs; under the balance bar all four riffs pass (2.0–3.3 dB).
  - open-m's cut skips any window that fails B8.
- **The choice:** the set with fewer amp changes on the 26 songs against the sealed picks. A tie goes to open-r, and an unfit set is out. Never by score. The count is in-sample (N1).

**The steps.**
1. **S1 (zero renders):** `plan` (the 26 songs and the B5 manifest of the sealed parity folders), `candidates`, `check-sets`, `repick`. `repick` reproduced all 26 sealed picks from stored renders on 2026-12-09.
2. **S2 (48 + 336 a set):**
   - Controls: the live s-table within 0.05 dB, and the two Any-Mac songs' picks (the sealed amp, the gain within one 0.1 dB step).
   - The order: `table --set live`, `render --set live --anymac`, `$TORCH … pick --set live`, then `control`. Then, for each set: `table --set S`, `render --set S --shard k/3` and `$TORCH … pick --set S`. Then `answers`. (Wording fix, 2026-12-09: the first chain went from the live renders straight to `control` with no live pick, read the Any-Mac picks as null and stopped; the live pick, zero renders, then gave the sealed amp and gain exactly.)
   - `_answers` is sealed before any search.
   - **The result (2026-12-09, 720 renders):** the controls passed (s-table within 0.048 dB; both Any-Mac picks exact; repick 26/26). Amp changes on the 26: open-m 14, open-r 8. Neither set is unfit, so by the choice rule **open-r** is chosen (fewer changes). The count is in-sample (N1).
3. **S3:** B3, the searches, the cards and the outcome.
   - **Kinds.** "gain": same amp, the sealed preset at the new gain, only after B3. "search": a changed amp, a B3 failure, or a fallback whose reason depends on the start (any fallback code other than carrier and rebuild is searched, the safe side; none of the 26 has one). "model": a changed amp on a carrier or rebuild fallback.
   - **B3 (a)** (32 renders, 8 a song): on the two same-amp songs a class with the largest gain change, J0 and the peak follow the gain change through the carrier and the true DI.
   - **B3 (b)** (zero renders): every evaluation of the sealed search keeps its usable status under the shifted peak bound.
   - **Cards:** old and new product presets through the true DI, as the parity cards render them. The old card renders fresh beside the new one. Each song's cards go to their own file (`cards/<tag>.json`), written only by the shard that holds the song; the outcome merges them (`load_cards`) and writes the merged `cards.json` beside. Fixed 2026-12-09 before S3 ran: one shared `cards.json` let parallel shards drop each other's rows.
   - **The card-path control:** the parity's own sealed preset is rendered again on the two Any-Mac songs (4 renders) against its sealed J0. brd-prod's presets have no sealed J0: A8's inert time-effect reset (every routed song) and the canonical gate (some songs) change their bytes. The 5 crunch fallbacks have none in either form.
   - **The result (2026-12-12, open-r, 2,013 renders: searches 1,841, cards 140, B3 (a) 32; audited CONFIRMED WITH CORRECTIONS, wording only):** SDS-level, SDL-ok, so adopt at S5. J0 is a distance, so a plus is worse.
     - B3 held: (a) on its 4 songs (J0 within 2e-8 relative, peaks with the gain to 0.001 dB), (b) on all 14 same-amp routed songs. The card-path control reproduced its sealed J0 exactly.
     - Pooled over the 26: +0.006 [−0.014, +0.026] (90%), not readable by the score; not shown worse. 18 of the 26 are 0 by construction (14 same-amp routed songs after B3 and the 4 same-amp fallbacks), which is why the interval is narrow.
     - The changed-amp read (B1), 8 songs: +0.019 [−0.055, +0.093], not readable by the score either. It leaves room for a loss of up to about 10% in J0 on the songs whose amp changed.
     - Clean changed amps lean worse, not decided: all 3 are pr12 → sw50r and all 3 read worse (+0.075 [−0.011, +0.161]). Crunch changed: −0.015 [−0.136, +0.107] on 5.
     - 2 songs worse by more than 0.10 (95311fb9adb6 +0.115, b4e3699d0013 +0.183, whose old amp was the true one), 1 better by more than 0.10 (9ebc6f5a2142 −0.169); all three changed amp.
     - SDL: the paired median gap to S moves −0.25 dB over the 26. Beside: on the 8 changed-amp songs the gap grows by a median of +3.9 dB, on 5 of 8, each of those 5 further below the factory start (max +11.8 dB, bdebd6ccb669). Not a declared hold, but it is how loud the shipped preset plays.
     - N3 beside: the carrier value and the true DI agree on the better amp on 3 of 7 changed-amp searched songs (chance level). The true amp on crunch: old 8 of 18, new 9 of 18.
4. **S4:** page brdo-1, only on SDS-open with D-b = page.
5. **S5:** adoption after the audit and the go.
   - S5 waited for brd-ampfit's grid outcome (2026-12-09); the grid is sealed and brd-ampfit parked (#711), so the wait is over. The orchestrator's go came on 2026-12-12, under the user's D2.
   - Coded in the S5 PR (0.7.136), run after its review and merge: `adopt-check` (zero renders, no write under `pipeline-fix/`: the sealed `_outcome` adopts, SDL-ok, its set is `_answers`' choice, the set's plan, sections and s-table are the sealed ones, B6, every target as expected, nothing live (B4), the restore line), `adopt` (zero renders: the switch, once), `adopt-runs` (two real runs and a card each; the seal line for `_adopted`).
   - `adopt`: the 0.7.133 XMLs written from copies of the two Any-Mac songs' sealed folders first; the four riffs copied byte-equal to `pipeline-fix/stock-open/`; each live file moved aside as `*.cambridge.json` (a hard link, then the unlink: never a replaced file) and the new one placed in its path, written beside as a temp and then linked (`a1/plan.json`: the old with `stock` alone replaced, B6; `ls/s-table.json`: open-r's sealed table, byte-equal); read back (B6, the live stock's audio is the set's, the live s-table is the sealed one). The live check runs again just before the first write, and B5's sealed-folder manifest must match before (`adopt-check`) and after (`adopt-runs`, else not ok). Any error from the first write to the read-back undoes the switch, deleting nothing (new or partial files and xml-before moved aside as `*.failed-<time>`, the Cambridge copies linked back), and stops with the exact recovery commands (also in `adopt/stopped-<time>.json`); the restore line serves only the complete switched state.
   - `adopt-runs`: the real `scripts/model_preset.py --song … --cls … --start 0` on the Any-Mac songs (clean 635f78ef5f20, crunch 63058735d1d4) must agree with the runner: the same amp, the output gain within one 0.1 dB step, and the product preset within 0.10 of the runner's by the score (|ln J0| on half B, a card each). The XMLs written again from copies of the sealed folders must equal the ones before. The runs' stage hashes, routes and XMLs become Any-Mac's references.
   - The restore line (the S0 re-check's carry-forward): every existence check runs before any of the four moves (the four sources exist, the two `.<set>` targets do not; each live target is freed by the move just before it), so a missing or present file stops it with nothing moved. `old_stock_record` now reads `plan.json` only when it is `_sets`' sealed `plan_sha256`.

**SDS (first match wins).**

| Cell | When | Then |
|---|---|---|
| SDS-stopped | a control fails, a sealed file is missing, a technical stop | fix and rerun; nothing is read |
| SDS-unfit | the set fails a check | open-m is recut without the file; open-r is out |
| SDS-same | no amp changed and every song's kind is "gain" (B3 held, nothing searched) | adopt at S5 |
| SDS-worse | the pooled interval, or the changed-amp songs' interval alone, lies wholly above 0 (B1) | the other set; both worse is D-c |
| SDS-level | the pooled interval lies inside ±0.05 | "not readable by the score", never "equal" (B2); adopt |
| SDS-better | the pooled interval lies wholly below 0 | adopt; it "passes" only at −0.10 or beyond |
| SDS-open | anything else | D-b: page brdo-1, or adopt as "not shown worse by the score" if neither interval lies wholly above 0 |

**SDL (B7, loudness).** The paired median gap to S grows by more than 1 dB → SDL-worse. Every adopting path then waits on the user (D-e). Counts within 1 and 2 dB, clamps and peaks over 0 dBFS are beside.

**B4 (runners sharing the stock).**
- Every product-path runner records `stock_now` (the model data and the stock sections' audio sha256) at plan time and per song, and refuses on a change (`stock_refusal`).
- `stock_now` reads this Mac's live files only. Any-Mac U5's installed bundle rests on U2's manifest hashes.
- A page refuses mixed stock (`mixed_stock_refusal`), and, given its declared base, any record that differs from it. The delay page's runner and Any-Mac U3/U5 call these, and the delay page declares its base.
- Songs that reuse sealed 0.7.133 presets (the delay page's 28) carry the explicit old-stock record: `old_stock_record` (product-stock `plan.json`'s `stock`, recorded before S5), or `reused_records` for a list of songs.
- S5 adopts only after `live_refusal` (run markers and the process table) finds nothing live. The table catches every `learn.product_*` runner, Any-Mac's `learn.product_parity_anymac` included.
- The restore line guards each move: the source must exist and the target must not, so it stops before overwriting anything.

**B5.** New runs write only under `<data>/product-stock/`. A sha256 manifest of the sealed parity folders is taken at `plan` and checked at the outcome. Nothing writes under `pipeline-fix/` before S5.

**User decisions.**
- **D-a:** keep or drop each candidate section by ear.
- **D-b:** on SDS-open, the page or adopt.
- **D-c:** both sets worse.
- **D-d:** decided: this Mac switches too at adoption.
- **D-e:** SDL-worse.

## brd-ampfit: the amp picked on the song's own rebuilt guitar (declared 2026-12-09)

Code `learn/board_ampfit.py` (the declaration, the AFN, AFG, BRDN and BRDG tables with their guards, the pickers, B6's freeze rule, the class gate, the forced start, ampfit-n3's read, the grid's outcome), `learn/board_ampfit_run.py` (ampfit-n3 and the grid: plan, search, feat, cards, outcome) and `learn/board_ampfit_gridpage.py` (B4's grid page brdg-1: draw, copy, entries, cards, page, read, outcome); ledger `phase_board_ampfit` and its later keys. The plan passed review with amendments: B1–B7 are binding and accepted; N1, N2 and N4 are taken. Zero renders at declaration. `learn/product_path.py`, `learn/product_rebuild.py`, `scripts/model_preset.py` and `learn/product_stock.py` are not changed; `product_rebuild.do_search` runs unchanged.

**Why.** The amp is the one final setting the product's search never moves. Today the stock-DI pick sets it, and that pick flips with the stock DI on about half the songs. On brdd-1's 18 crunch songs it never picks pr12, which is the true amp on 5 of the 13 routed ones.

**The gate.**
- **Board entry:** brd-ampfit, the product's preset except the amp: each amp is searched through the song's own carrier, and own-value keeps the best fit. The opponent is the product at page time (brd-open once the swap adopts, else brd-prod 0.7.133). Both are read from one grid (N1).
- **Product change:** `generate` searches all three amps and keeps own-value's. That costs about 9 minutes more a song (D1). The output gain and the fallback stay as they are.
- **Cheapest:** this code, zero renders. ampfit-n3 is free inside the swap's S3. The grid is one score cell of about 11.3k renders. B4's grid page costs about 100 renders. The fresh page (30k to 36k) runs only on AFG-candidate, or on the user's D2.
- **Next:** the AFG table below.
- **End to end:** song file → one preset, judged against the song by ear, on brdg-1 (the grid's changed-amp songs) or brdn-1 (fresh built songs), the score beside. ampfit-n3 and the grid are score gates on true-DI cards.

**Drift signals, named.** The grid's "best amp by the truth" row and the "picked amp = true amp" count are oracle and diagnostic rows, beside only. The 26 parity songs are scored again. A stop at ampfit-n3 or the grid is a milestone with no board change. A score-only gate that parks without an ear read is the proxy signal; B4's grid page answers it.

**The record (B2, corrected).** F73 is a decided small cost of a wrong amp after a true-DI search: −0.054 [−0.063, −0.044] against a blind pick, about 0.05 to 0.08 against one other amp. The real-song exam's stock pick, before any search, read at chance. dyn-raw-di's and P1's wrong/right-amp splits are neutral. So the grid's likely cell, if the route works modestly, is AFG-open: undecided, which is not failed (B3).

**The start.** For each amp, the model's answer on that amp with the loudness step's output gain (`forced_preset`). The gain comes from the sealed stock renders and the table that made the sealed picks. Checked at zero renders on 2026-12-09: on all 26 sealed folders the forced start for the sealed amp is the sealed preset body, and on the 21 routed songs it hashes to the sealed start. The output gain is the "gain" of the brief (N4): J0 is level-free and the cards are loudness-matched, so the board cannot judge a gain taken on the rebuilt DI. The level gap to the factory start S sits beside where an S card exists.

**The pickers (declared before any render).**

| Picker | Rule | Product cost |
|---|---|---|
| own-value (primary) | the lowest final search value; it leaves the opponent's amp only beyond 0.05 in ln | 2 more searches a song |
| own-value-0 | the same, no band | the same |
| own-start | the lowest start value through the carrier | 6 renders, then one search |
| own-feat | the product's own cosine, with each amp's answer rendered through the carrier | 3 renders, then one search |
| own-value-at-50, own-value-at-100 (N2) | own-value at the search's 50- and 100-render checkpoints, the same band | about +2 min |

An exact tie keeps the opponent's amp. An amp whose search refused is not a candidate. A song with no carrier keeps the opponent's preset.

**ampfit-n3 (zero renders).** It reads the swap's sealed, audited S3 outcome: on each changed-amp song searched on both amps, both carrier values and both true-DI J0s. It never parks the route on its own (B1): it sees only the two stock-picked amps. It runs once the swap's outcome is sealed; the grid does not wait for it (N1). An AFN-against sealed before the grid's plan stops the grid.

| Cell | When | Then |
|---|---|---|
| AFN-none | under 3 such songs (B5) | each song's numbers, no interval; the grid runs |
| AFN-against | "take the lower value" decided worse, on at least 6 songs or both classes (B1) | stop and park |
| AFN-flat | the two-amp bound's lower end above −0.05 | a reported lean only; the grid runs (B1) |
| AFN-go | anything else | the grid runs; ampfit-n3 is a lean |

**The grid (AFG).** Every amp is searched on the 21 routed sealed parity songs (8 clean real-amp, 13 crunch built): 42 searches. The 5 fallbacks are equal by construction. Each searched preset goes through the true DI, as the product writes it. For picker p, d = ln(J0 of p's preset / J0 of the opponent's), half B; d is 0 where p keeps the opponent's amp. The deciding read is own-value against the live opponent, over the songs where it changes the amp: the mean and a 90% t interval by song (df n−1). Beside: the mean over all 21; by class; the leak-free clean real-amp row against the built crunch row (B7); clustered by session; every other picker; both opponents; the best amp by the truth (in sample); picked amp = true amp on crunch; the level gap to S (N4).

| Cell | When | Then |
|---|---|---|
| AFG-stopped | a control fails (the card path, the manifest, the stock, the search inputs, a missing search or card) | fix and rerun |
| AFG-same | own-value changes no amp | park |
| AFG-thin | 1 or 2 changed songs (B5) | each song's d, no interval; the user: brdg-1 or park |
| AFG-worse | the interval wholly above 0 | drop; no page |
| AFG-candidate | wholly below 0 and the mean at −0.10 or beyond | freeze (B6), census, brdn-1 |
| AFG-flat | inside ±0.05 | "not readable by the score, which is a coin flip for the ear under 0.05" (B3); park |
| AFG-lean | the mean at −0.10 or beyond, the interval reaching 0 | undecided, not failed; the user: brdg-1, brdn-1 or park (D2) |
| AFG-open | anything else | undecided, not failed, never "closed" (B3); the user: brdg-1 or park (B4) |

**The class gate.** On AFG-candidate or AFG-lean, if one class's own mean is above 0, the page and any product change take the other class only.

**B6's freeze (the fresh page only).** own-value stays, unless a beside picker with at least 3 changed songs has a mean over all 21 songs lower than own-value's by more than own-value's 90% half-width. Then it is frozen instead, and the hand-back says it was chosen in sample. brdg-1 always plays own-value, frozen before the grid.

**B4's grid page brdg-1.** Offered on AFG-thin, AFG-lean or AFG-open, and drawn only with the user's yes.
- The songs are own-value's changed-amp songs against the live product, every one a two-letter card.
- The letters are brd-ampfit (the grid's preset on own-value's amp) and the live product's own preset, on one stock.
- The songs' files are copied from brdd-1's and brda-1's roots, each copy checked against its build record. Crunch letters render with their truth control first; clean letters as brda-1's cards.
- The regular layout: one card a song, its own play and answer buttons, blind letters, ties allowed. The key is sealed before publishing.
- Caveats printed: the songs were heard before (brdd-1, brda-1); most crunch songs are one player's; B7's home ground on the built ones.

| Cell | When | Then |
|---|---|---|
| BRDG-void | a stop, or under 85% answered | fix or re-sit |
| BRDG-above | heard above the product (the all row, 90%) | a heard lean, not yet the board's best: the user picks brdn-1 as the confirmation, or the product change (D5) |
| BRDG-below | heard below | drop |
| BRDG-unknown | not known by ear | undecided, not failed; the user: brdn-1 or park |

**The fresh page brdn-1 (U3, U4: later code).** On AFG-candidate, or the user's D2. The tiers: the fold-2 DI files outside the screen; brdd-1's crunch DI files, flagged and read apart; the real-amp crunch songs taken in for brda-1, read apart; route 3's sealed files only on the user's release (D3). The clean fold-0 files are out.

| Cell | When | Then |
|---|---|---|
| BRDN-void | a stop, or under 85% answered | fix or re-sit |
| BRDN-above | the share's 90% interval wholly above 0.5 | the current best where read; the product change is the user's (D5) |
| BRDN-below | wholly below 0.5 | drop |
| BRDN-unknown | anything else | a candidate; a second page or park |

**B7, home ground.** Every built song's true preset is one of brd-model's training labels, so the true-amp search may start near the truth. That inflates own-value on built songs, crunch most of all. The leak-free songs (the grid's clean real-amp songs, the fresh page's real-amp crunch songs) are their own row in the grid, both pages and the board row. A heard win resting on built songs alone carries "home ground: truths are model training labels".

**The stock (N1).** The grid does not wait for the swap's adoption or D-a. The stock and model data are recorded at the plan and checked before every search and card; a change is AFG-stopped. The swap's entry is the deciding opponent only once its adoption is sealed, and only with its B3 (a) passed.

**Renders.** ampfit-n3 0. The grid about 11.3k (42 searches of about 264, cards 126, own-feat 63, the control 4), about 1.8 hours on 3 processes. The grid page about 4 to 6 renders a song. The fresh page about 815 a routed song.

**User decisions.** D1: may `generate` take about 9 more minutes a song? D2: on AFG-lean, brdg-1, brdn-1 or park. D2-b: on AFG-thin or AFG-open, brdg-1 or park. D3: release route 3's files if the census is thin. D4: the sittings. D5: the product change after a heard win.

**Code review (PASS WITH FIXES, 2026-12-09), applied.**
- F1: each song's cards are kept in their own file, merged at the outcome, so parallel card shards never overwrite each other.
- N-a: `outcome` refuses to leave own-feat out unless `--no-feat` puts that on the record.
- N-c: with the swap's entry live, the N1 gain check is a flagged control (a song beyond 0.01 in ln is named).
- N-e: the grid page's draw records the opponent when it differs from the one the AFG cell was read against.

**Parked (2026-12-09, the user's B4 pick; ledger `phase_board_ampfit_outcome`).** The grid read **AFG-open** against brd-prod. The audit is CONFIRMED WITH CORRECTIONS: every deciding number reproduces, and no correction moves the cell.
- **The effect.** own-value changed the amp on 4 songs, all built crunch. By the score: −0.035 [−0.151, +0.081] (90%, df 3); one song better by 0.17, one worse by 0.06, two within ±0.04. No clean (leak-free) song changed.
- **Over all 21 songs:** −0.007 [−0.022, +0.009], inside ±0.05, so at the product level the gain is not readable by the score.
- **Why parked.** The rebuilt carrier ranks amps at chance: its best amp is the true DI's best on 5 of 21 songs (chance 7), and pairwise order agrees on 32 of 63 pairs. Even the best amp by the truth (an oracle, in sample) is worth only −0.068 [−0.098, −0.037], and own-value realises about a tenth of it. Without the band, own-value-0 is decided worse on clean (+0.064 [+0.026, +0.101]); own-feat is decided worse on its changed songs (+0.079 [+0.004, +0.154]).
- **Not drawn.** brdg-1 would have been 4 songs and about 32 renders (not about 100), one short sitting. The user chose to park.
- **Empty rows.** The brd-open opponent rows, the N1 gain check and N4's level gap are empty because the swap had sealed neither its answers nor S3. All three amps were searched on every song, so that read costs zero renders once the swap seals its amps.
- **The plan's power line was off:** it expected 10 to 14 changed songs; the 0.05 band gave 4.
- **Renders:** 11,273 (searches 11,080, own-feat 63, cards 130).
- **Board:** no change. brd-prod keeps every slot; the product's amp pick stays the stock-DI pick. A milestone with no board change (named).
- **Reopen** only with a carrier that ranks amps better than chance. ampfit-n3 stays as declared: a zero-render record inside the swap's S3, never deciding.

## brd-tame: the product's search answer trimmed back, and a locked search, on the released songs (declared 2026-12-13)

Code `learn/board_tame.py` (the declaration, the trim-back, the lock, the replay, the reduced diagnosis, `BRDU_TABLE`), `learn/board_tame_run.py` (Phase 2: plan, levels, trim, lock, status), `learn/board_tame_page.py` (brdu-1's letters, X files, level match, cards and install). Ledger `phase_board_tame` and its later keys. The plan passed review with amendments: B1–B8 are binding and accepted; N1, N4 and N5 are taken. Zero renders at declaration. `learn/product_rebuild.py`, `learn/product_path.py`, `scripts/model_preset.py` and `learn/board_search_run.py` (brd-fx's freeze pins it) are not changed.

**Why.** On the released songs the product's search answer moves many controls to the end of their range (on 4 of 5 songs an EQ band sits at ±12 dB) and often leaves the preset far quieter than the start. brd-tame asks whether the same fit with fewer and smaller moves is heard closer to the song.

**The gate.**
- **Board entry:** brd-tame (the product's answer trimmed back within 0.05 in ln of its value) and brd-tame-lock (a fresh search with the amp's level knob and the nine EQ bands locked, then trimmed back), on the 5 released songs. The read brdu-1 sets brd-tame against brd-model; the product and brd-tame-lock sit beside.
- **Product change:** the rebuild route's search gains the trim-back, or the lock.
- **Cheapest:** Phases 0 and 2 only: about 2.5k renders (brd-tame's trim about 0.55k, the lock search about 1.32k, brd-tame-lock's trim about 0.55k, the levels and the match about 0.12k).
- **Next:** the BRDU table below.
- **End to end:** song file → one preset, judged by the user's ear on the released songs.

**Phase 0, reduced (B3), zero renders.** Every stored search of the released songs and of brda-1, brdd-1, brdr-1..3 and the four parity and retrain sets (145) replays exactly from its record. The checks the plan and the review cite all reproduce. B6: moves of several keys at once carry about none of the gain (the largest share on a released song 3.5%; set medians near 0), so the trim-back's one-key steps lose nothing to patterns. The lock's knob per amp is the amp-section knob with the largest median level change over the stored quarter-step trials (pr12 Volume, sw50r Volume, ac20 Power); the diagnosis refuses if that rule picks another knob.

**Range end (N4, N5).** A value at either end of its range, except a filter's off end (the high-pass at its lowest, the low-pass at its highest).

**The trim-back.**
- The loss is ln(v / v_ref): J0 on half A, the carrier against the stem, v_ref the shipped answer's value. It is measured against the best, not step by step.
- Candidates for a moved key: the start's value, then the key's values on the search's own replayed path that lie nearer the start, nearest first (B7; no midpoint).
- Order: round 1's full-step loss, smallest first. A step is kept when the loss stays within 0.05, the render stays usable under the search's peak bound, and the level condition holds. Passes repeat until one keeps nothing.
- Never trimmed: the gate, the time effects, the output gain.
- After the walk, a control that cannot sound in the result takes the start's stored value (`board_tame.tidy_inert`). (Note 2026-12-31, product 0.7.150: until then a control that did sound was reset too when its value was the one a silent control is written with. By replay of stored runs, nothing heard: 7 of 189 stored trims, none of the 32 board presets, each a room mic that then played 6 dB louder than what was scored; all 7 are test runs with the song's true guitar or one corrected with it. Now it is reset only when the whole canonical form stays the same, so a control that is silent in the result but sounds in the start keeps the result's value.)

**The level condition (B1).** The loudness step on the class's two live stock DIs must bring the preset within brd-model's own shortfall plus 1 dB. A miss goes back to the repair once, then falls back to brd-model's preset. The output-level step itself is a separate product unit (B1, the product session's): since 0.7.139 the rebuild route's preset gets it (0.7.139's `learn/product_rebuild.output_level`; since 0.7.140 the level step of `board_tame_run.trim_rung`, recorded by `learn/product_rebuild.output_record`, inside `tame`; output gain only, clamped at ±24 dB, the shortfall on the route line and in route.json; 0.7.139 had no repair and no fallback, and 0.7.140 adds this level condition with its repair and fallback).

**The lock (B4).** C1a's space less the amp's level knob and the nine EQ bands; step 2's rooms, mics and EQ less the same keys (`locked_stage` runs `board_search_run.stage` unchanged with step 2's dims filtered). The high-pass and low-pass stay searched. A test checks that no locked key moves in either step.

**The read brdu-1 (later, B2).** Published only after survey3 is read, the gate re-run on its result. Each song a card with blind letters, all level-matched on the song's rebuilt DI. Product is on a card only where it meets the same level condition. Identical presets (but for the output gain) share one letter, the board's rule; a pair on one letter is coded a tie (F1). B8: Morgan X shows the knobs, so the sitting asks the listener to switch letters without opening the EQ and amp pages; a "controls seen" checkbox sits inside each card, and the read is reported with and without those cards (N6). The install moves survey3's files aside, so it refuses until the seal holds survey3's answers and their sha256 (N3).

| Cell | When | Then |
|---|---|---|
| BRDU-void | a stop, or the page not answered | fix or re-sit |
| BRDU-above | brd-tame heard above brd-model (5/0/0 or 4/0/1 at 5 cards) | brd-tame the best on released songs; the product change is the user's call |
| BRDU-not-known | anything else | more released songs; never a drop |
| BRDU-below | heard below | drop, the user's call, shown beside brda-1 and brdd-1 |

**One page (2026-12-13, the coordinator's call on the user's "one page").** survey3 (Product against Model) is retired unread, so B2's order no longer applies; the release seal records `survey3 retired unread` in place of N3's answers. brdu-1 holds brd-model and brd-tame only. brd-tame-lock is dropped: by the score it is worse than Product on every song where it ran, and on Hotel California it fell back to brd-model. Product stays off. Blind letters, F1, the level match, the controls-seen checkbox, db survey4 and the regular layout are kept; more songs join later as more cards on the same page and db.

**More released songs: song set `released-2` (2026-12-13, BRDU_TABLE's "more released songs").** brdu-1 has 5 cards; the user downloaded more songs. Six join as cards 6–11 on the same page and db (survey4): Back In Black (solo), Sultans of Swing (middle solo; the file is an edit of the album cut, its solo intact), Wonderful Tonight (intro lead), Gravity (solo), Autumn Leaves (outro lead) and How Long (the solo: R1's main-part span holds singing, by the user's scope note, and its intro is too short for a 10-s window clear of the track's start). Each part was chosen by the board's rule: the documented part, guitar exposed, no vocals. The parts were set by research, with the vocals checked against synced lyric timings and a separator's activity, which feeds no entry. Inside each part the product's own selector picks the window. Back In Black and Gravity were first run on their intros. There the selector found no steady window, and the product fell back to brd-model, so brd-tame could only equal it. Both were re-run on their solos (crunch) so that the card can differ. The first runs are kept, and the seal names them. The code takes a song set (`board_tame.SONG_SETS`, `--set` on the runner and the page; the default is the 5 sealed songs, every path and record unchanged). `released-2` reads today's product runs (main 5c8789a6, 0.7.139) and writes under `board-tame/released-2/`. It makes brd-tame only (the lock refuses), keeps every rule above (EPS, the level condition, F1, the level match), numbers its cards from 6 and seals in `phase_board_tame_released_2`.

**Renders.** Declaration 0. Phase 2, about 2.5k (an expectation, not a limit): levels 40, brd-tame's trim about 550, the lock search about 1,320, brd-tame-lock's trim about 550, the match about 80; plus any reference reruns and second level passes.

### brd-tame Phase 1: the built-song check, read TMK (declared 2026-12-15)

Code `learn/board_tame_built.py` (plan, run, summary, records, read); the TMK table, its actions and the read in `learn/board_tame.py`; the rung step shared with Phase 2 is `board_tame_run.trim_rung`. Ledger `phase_board_tame_trim` (the declaration), then `phase_board_tame_trim_records` (records.json's sha256) and `phase_board_tame_trim_outcome` (read.json's). The user said yes on 2026-12-15. The Phase 1 review (PASS WITH FIXES) added B1, the shipped row as the deciding base, and B2, a reference miss dropped and counted. Zero renders at declaration.

**Gate.**
- **Board entry:** brd-tame (the product's search, the trim-back at 0.05, the level condition and the output-level step) against what the product ships today, on the built songs where the current route won: brda-1's 19 clean real-amp songs (brd-rebuild heard above brd-model 16/3/0) and brdd-1's 13 crunch songs (brd-dyn 8/3/2).
- **Product change:** if TMK keeps on a class, the product's search route ships tamed on that class in the any-Mac release (Phase 5). If it costs, the product stays as shipped.
- **Cheapest:** the review's N1 cut, plus the shipped row (at most 64 renders). Seven rows on the stored searches, the three rungs sharing one cache; about 4.0k renders. No reserve songs unless TMK reads open, and then only after a report.
- **Next:** keeps: a product unit ships the tamed step. Costs: the 0.025 rung is read the same way; if that costs too, the product stays as shipped. Open: stop and report.
- **End to end:** by the score through the true DI on the held half B, beside the ear wins brda-1 16/3/0 and brdd-1 8/3/2. brdu-1 on the released songs was level, 6/5/0.

**Rows, all through the true DI with each set's own scorer** (brda-1: J0 against the amp track at the song's measured lag; brdd-1: J0 against the true guitar, lag 0), fresh and primed, 2 renders for each distinct preset:
- `control`: the stored answer again. It must reproduce its stored J0 on half B within 0.005 in ln, else the song is dropped from the read and counted.
- `shipped`: the stored answer as the product ships it today (the inert time effects reset, brd-model's gate). This is the deciding base (B1). The output gain stays as stored, because J0 normalises loudness. A song whose shipped form equals the stored answer reuses its render.
- `trim-0.05` (the entry), `trim-0.025` and `trim-0.1` (beside): the trim-back exactly as Phase 2 runs it (the reference within START_TOL, brd-model's live-stock level, the level repair, the fresh final, the loudness step, one more pass on a level miss, then brd-model's preset). A level fallback stays in the read as brd-model's preset, since that is what the tamed product would ship. A reference miss (the replay did not reproduce the stored search's value) is a failed measurement: the song leaves the deciding interval and is counted, and the read with it scored as brd-model's preset is shown beside (B2). A song's rungs share the evaluations, the fresh finals and the loudness steps by the canonical setting.
- `eq-back` and `level-back` (beside, against the stored answer): the stored answer with the nine graphic EQ bands, or the amp's level knob, put back at the search's start. `eq-back` resets the band values only, not the EQ's on/off switch.

**TMK** (per class, by the score; d = ln(J0_B entry / J0_B shipped) per song, over the songs whose control reproduced and that had no reference miss; the 90% t interval over songs, df n − 1):

| Code | When | Reads |
|---|---|---|
| TMK-keeps | mean at or under +0.05, and the upper end under +0.10 | the trim-back keeps the gain |
| TMK-costs | mean above +0.05, and the interval wholly above 0 | the trim-back costs |
| TMK-open | anything else (including under 2 readable songs or a non-finite score) | open |

Actions per class: keeps → ship at 0.05. Costs → read `trim-0.025` the same way: keeps → ship at 0.025; costs → the product stays as shipped; open → stop and report. Open → stop and report; the 41 reserve songs (about 5.1k renders) only after the report. Beside the read: the 0.10 rung, the rungs against the stored answer, shipped against the stored answer (the gate's own share), the group rows, the read with the reference misses in, the session-clustered interval, the delete-one-song jackknife, and N3 (each song's carrier trim loss beside its true-DI change). A keeps reads "no cost shown by the score on the built songs", with the session-clustered upper end and the jackknife stated beside it; a per-song keeps that the session interval does not support reads "keeps by song, not shown by session". The hand-back leads with the drop counts per class. Also reported: range-end controls and EQ bands at ±12 dB before and after, level lost on the carrier, the live-stock shortfalls, level repairs, fallbacks, dropped songs. No pooled read.

**Order.** The declaration merges; `plan` (zero renders, pinned to the merged commit); `run` in 3 shards; `records`; `summary` (it refuses before `records`); the records' seal merges; `read` (once); the outcome's seal.

**Sealed match records.** The `"entries"` field of the two sealed brdu-1 `match.json` files holds each letter's output gain, not its entries: the bug this phase's code fixes in `do_match`. The seals stand; `key.json` carries the mapping.

### brd-tame Phase 1's outcome: TMK-keeps on both classes (2026-12-15, `phase_board_tame_trim_outcome`; audited: CONFIRMED WITH CORRECTIONS, wording only)

`read` ran once on 2026-12-15 from a worktree pinned and clean at c0b67a53 (#728, the records' seal); its codes equal the audit's, computed before it. Records: 32 songs, 3,519 renders, no drops on either class (control 0, reference 0). read.json sha256 `987295d5…2ffc`.

| Class | Songs (sessions) | trim-0.05 against shipped, by the score | By session | Jackknife | Code → action |
|---|---|---|---|---|---|
| clean (brda-1) | 19 (13) | +0.020 [−0.006, +0.045] | [−0.014, +0.048] | the same | TMK-keeps → ship-0.05 |
| crunch (brdd-1) | 13 (3) | +0.001 [−0.086, +0.088] | [−0.103, +0.082], df 2 | not the same: 6 of 13 deletions give TMK-open | TMK-keeps → ship-0.05 |

- **What it says:** no cost shown by the score on the built songs. Nothing here is heard, so never "sounds the same". Clean keeps with margin. Crunch keeps, narrowly.
- **Crunch, the caveats:** about +0.024 of the crunch mean (+0.0011 against −0.0244 without it) comes from one level fallback to brd-model (+0.307). The trim moves 7 of 13 crunch songs by more than 0.1 by the score, in both directions. That is a size the ear can usually hear, so the tamed crunch preset will sound different from today's on about half the songs. It is no worse on average by the score; that is not the same as no change.
- **Beside:**
  - clean: trim-0.025 and trim-0.1 keep; eq-back is open (+0.036); level-back keeps; shipped against stored +0.0001.
  - crunch: trim-0.025 keeps; trim-0.1 is open; eq-back costs (+0.154); level-back keeps; shipped against stored −0.029.
- **The quiet clean song:** clean 498a84f37e7f's stored answer plays at −49.6 LUFS on the carrier, 38.2 dB under brd-model's preset. J0 removes level, so the score cannot see it. The product's output-level step must act after the trim. The clean "level lost +0.57 dB" mean is carried by this one song: without it, about −1.5 dB.
- **Released songs:** this says nothing about them; brdu-1 stays level, 6/5/0, not known. The ear wins that put these routes on the board (brda-1 16/3/0, brdd-1 8/3/2) were won by the untamed presets, and TMK is not a heard re-read.
- **Board:** no change. brd-rebuild (clean) and brd-dyn (crunch) stay the current best. Both actions are ship-0.05, so Phase 5 follows.

### brd-tame Phase 5: the product ships the tamed step (0.7.140)

**Gate.**
- **Board entry:** brd-tame, as the product's output on both search routes: clean brd-rebuild and crunch brd-dyn, tamed. It is the entry Phase 2 made on the 11 released songs (heard level with brd-model in brdu-1) and that Phase 1 read as TMK-keeps on the built songs.
- **Product change:** after the search, the product's preset is trimmed back at 0.05. The level condition is checked, then the output-level step runs last. A preset that cannot reach brd-model's level gives brd-model's preset.
- **Cheapest:** no new search and no page. Parity on the stored runs: the search reused, about 60 renders a song for the trim.
- **Next:** the user's call on a heard re-read. Without one, the tamed step stays as the product's form of the current best entries.
- **End to end:** the same song → preset path; this phase only moves the product onto what Phase 1 read.

**Code.** `learn/product_rebuild.tame`, called from `do_search` after the search record and before route.json, on both rebuild routes. It runs `learn/board_tame_run.py`'s own steps, the ones that made the heard and scored presets:
- `loudness` for brd-model's level on the class's two stock DIs (4 renders);
- the reference, with one rerun (`Evaluator`);
- `trim_rung` at `board_tame.EPS` on the answer as shipped (`shipped`: the inert reset, then brd-model's gate; equal to `board_tame_run.ship`). It walks the replayed search's path (`board_tame.replay`) with the carrier's level condition, then the inert tidy and the fresh final, then the output-level step on the stock DIs (F84's rule, the same as 0.7.139's), and one more pass on a level miss.

**What route.json holds.**
- `output_gain` is that last measurement's record, in 0.7.139's form.
- `tame` holds the reference, the passes, brd-model's level and the renders.
- search.json and `answer_sha256` are unchanged.

**Fallbacks to brd-model's preset,** with their reasons:
- `tame_replay`: the record does not replay;
- `tame_reference`: the answer did not render back within START_TOL, twice;
- `tame_level`: the level condition missed on both passes.

A silent or failed stock render stops the stage before route.json, as in 0.7.139; the script then writes brd-model's preset. No new route and no flag. `scripts/model_preset.py` prints a `Note:` line for a route record made before 0.7.140, which holds no `tame`.

**The quiet preset (the audit's 498a84f37e7f).** The output-level step always runs after the trim, on the trimmed preset. A preset far below level ends one of three ways:
- the output gain repairs it;
- the trim-back's level repair puts back what made it quiet;
- the level condition refuses it, and brd-model's preset ships.

It is never shipped silent. Tests in `tests/test_product_rebuild.py` cover each case and the order.

**Parity.** 871 renders, on 2026-12-16, at fb76622d. Each check runs the branch's code on the stored runs.
- **The 11 released songs** (Phase 2: 5 sealed and released-2's 6). Each stored product folder is copied without its route.json, and `do_search` reruns it. The search reuses the stored search.json (zero search renders), and brd-tame's steps run. 673 renders.
  - All 11 route presets are byte-equal to Phase 2's brd-tame presets: preset sha256, settings, the steps taken.
  - Every search.json is byte-equal to the stored one, and every `answer_sha256` is the stored route's.
- **4 built songs** (Phase 1: brda-1 498a84f37e7f, the audit's quiet song, and 14561c71fa72; brdd-1 eeade83fcc02 and 210bf663dd50). `tame` runs on the stored search through Phase 1's own loader. 198 renders.
  - All 4 equal Phase 1's trim-0.05 preset.
  - That includes eeade83fcc02's level fallback to brd-model, which the product codes `tame_level`.
- **Renders are deterministic here.** Every reference re-rendered at ln 0 on the 11 released songs, and within 1.4e-8 on the 4 built ones. The tamed step costs 34–74 renders a song (42–99 s each, three songs at a time).
- **No new data reads.** brd-tame's steps open nothing under the data root that 0.7.139's route did not already read: the mic lists, the stock DIs' plan and average, and the S table. The replay and the canonical form read no file.

## brd-one: one route for every song, the class picked from the song (declared 2026-12-16)

**Gate.**
- **Board entry:** brd-one, one route for every song with the class picked from the song, read as brdu-2 against brd-model on the released songs.
- **Product change:** if it works, the clean/crunch split goes. The class comes from the song and every song gets one levelling (the LUFS step).
- **Cheapest:** Phase 0 runs before any sitting. It holds the class pick (about 2.1k renders on stored windows) and the levelling check sfl-october (about 6k to 8.5k renders on brda-1's 19 clean songs).
- **Next:** CLP-open → brd-one keeps research's class. If sfl-october shows a cost, a decision agent picks between one levelling and an internal clean switch (the user delegated it, 2026-12-16). Then Phase 1, the released songs.
- **End to end:** the deciding read is brdu-2, the user's ear on released songs against brd-model. Built songs are scored beside.

**Plan and review.** The planner's released-next plan (handover, sha256 `f77d18c1d55e`…) and its independent review (handover, sha256 `2ceafd876239`…, PASS WITH AMENDMENTS; A1–A7 binding). Ledger `phase_board_one` (the declaration, zero renders); code `learn/board_one.py` (rules, tables, the chain and its search seam) and `learn/board_one_check.py` (Phase 0's runner). Data under `<data>/board-one/check/`; the page database is survey5.

**The user's answers (2026-12-16).** Go on brd-one. No level recording: LVL is cut (no `level` command, no host trim). The How Long anchor and any own-preset rule are dropped (the file's origin is unknown). Up to 9 more songs later: the `released-3` slot is empty and declared. If the levelling check shows a cost, a decision agent decides.

**Cut.** LVL; the drive table and RPC (A4); the How Long anchor; the centre-stem separations.

### Phase 0, part 1: the class pick (CLP)

- **What runs.** On every stored window (brda-1's 19, brdd-1's 13, the released 5 and released-2's 6: 43 songs), the model's answers for both classes. A1: all six candidates (two classes, three amps) go through the same four stock DIs, two per class. The class whose renders sit nearest the stem wins; ties go to the class order and are marked. The amp within the picked class is chosen on that class's own two DIs, as the product does today. 24 fresh renders a song, 48 counted with priming.
- **Read (A2).** Per known class, the share of built songs picked right, with its exact 90% interval. CLP-reads needs the lower end above one half within each class (at least 14 of 19 clean and 10 of 13 crunch). Anything less is CLP-open: brd-one keeps research's class. The known class is read only after every pick is written.
- **Stops.** Stem features that change with the class, or a silent stock render.

### Phase 0, part 2: one levelling (OCL, the sfl-october row)

- **What runs.** On each of brda-1's 19 clean songs, brd-one's chain on the song's stored October C′ DI, levelled by the LUFS step only, from brd-model's stored preset. Then the product's search, the shipped steps and the output level.
- **Read (A3).** Per song ln(J0_B sfl-october / J0_B shipped), through the true DI on half B, both rendered in this run. "Shipped" is brd-tame Phase 1's trim-0.05 preset (product 0.7.140). 90% t interval by song. A song is dropped and counted if its control does not render back within 0.005, or if the chain fell back for `tame_reference`. Every other fallback stays in, scored as brd-model's preset.
- **Cells.** OCL-cost: the interval wholly above 0 → the decision agent picks `one` or `switch`. OCL-none: brd-one levels every song by the LUFS step. OCL-open: stop and report.
- **Tilt, named.** The true DIs are rule-balanced, so the cell leans toward the rule.
- **Preview (zero renders, unaudited).** The rule carrier reproduces bit for bit on 19 of 19 songs. The LUFS carrier passes on 17 of 19; 537d2c324fa2 and f6524a629b7e fail the activity check, fall back to brd-model and stay in the read.

- **Fault and fix (2026-12-16).** The first search launch stopped before any OCL record was wrong. `ocl_prepare` looked up the song's net in `board_rebuild.NETS`, which holds folds 0 and 2 only. brda-1 rebuilt each song with its held-out fold, and folds 1 and 3 are pinned in `NETS_REAL`. The lookup is now `board_rebuild.pinned_net(fold)`, which equals brda-1's own rebuild record on all 19 songs; a fold with no pinned net is a coded stop. The DI is never rebuilt here: rebuild.json only names the stored DI's net. Two fold-2 songs finished correctly before the fault.
  - Because the fix lands after plan.json's commit, the plan's steps also run from a commit that an amendment on main names (`phase_board_one_check_amend`: `from` the plan's commit, `to` the fixed commit, `written_before` as `{relpath under board-one/check/: sha256}`).
  - Once an amendment from the plan's commit is on main, that commit runs nothing more. So every file in `written_before` came from the plan's commit, and every later one from the fixed commit.
  - `records` reads the ledger through the same guard (a missing or changed declaration refuses) and the same commit rule. It checks each `written_before` file on disk before it lists the amendments in records.json.
  - For fold-1 and fold-3 songs, rebuild.json also carries brda-1's re-EQ wording (`re_eq_folds_0_1_3`), as brda-1's own record does.

**The parts.** PARTS_TABLE sets brd-one's class and levelling from CLP, OCL and the decision. One case stops: research's class with the internal switch would be brd-tame itself, so brd-one would carry nothing new.

### The two search checks (beside, 2026-12-16)

Both come from the search review (handover, sha256 `a46da6629f7a`…, proposals 1 and 2). Each is a built-song check by the score through the true DI on half B with a 90% interval. Neither gates the sitting. Both are declared here with zero renders; their runner is a separate unit with its own review.

- **srch-drive (DRV), the drive stage.**
  - What runs: after step 1, each drive pedal is flipped on or off and three drive controls (input gain, the amp's level knob, the pedal's gain) are re-tuned at a quarter, then an eighth, of the range.
  - Where: on the 21 built crunch songs, from their stored answers. About 1.0k renders.
    - brdd-1's 13 are on the LUFS-only carrier brd-one ships.
    - The first board's 8 are pinned by tag from its sealed plan: 1c2732ed5ed9, 729e143f973d, 949f85185c68, aa9a472edb97, dbcd9f4ce887, f36202a18908, 4292aaf3e98d and 81b3cc94b58f. They are on the rule carrier.
    - The read is also reported by set.
  - Deciding read: srch-drive against `stored-form`, the stored answer in the shipped form, untrimmed. It is named apart from OCL's and SCUT's "shipped", which is TMK's trim-0.05 preset.
  - Beside: the same pair with brd-tame's trim at 0.05 applied (`srch-drive-trim` against `stored-trim`). This row shows whether the drive moves survive the trim.
  - DRV-folds only on the house's pass: the 90% interval wholly under 0 and the mean at −0.10 or beyond. Anything else drops it, including "not readable by the score".
- **srch-cut (SCUT), the cost cut.**
  - What runs: no step 2, the gate out of the searched keys, step 1 stopped at 100.
  - Where: on TMK's 32 built songs, from the stored path at evaluation 100, then the shipped steps. About 1.8k renders.
  - SCUT-folds only on TMK-keeps for both classes; anything else drops it.
  - Named limit: a search with the gate out of its keys may walk another path. The check reads the stored path's state, not that search.
- **The seam.** SEARCH_TABLE's cells (`ONESRCH-*`; `SEARCH-` is taken) name brd-one's search from the two codes: `product` (default), `drive`, `cut` or `cut+drive`. A check sets the search only if its sealed read is on main before Phase 1 runs. A check that is unread then, or read later, enters as `DRV-unread` or `SCUT-unread`, and both keep the product's search. `board_one.cut_search` is the cut's candidate for the seam.
- **The runner (`learn/board_one_srch.py`, code PR after #730; zero renders until its own review and merge).**
  - Commands: `plan`, then `drive` and `cut` in shards, then `records` and `summary`. `outcome` runs only after the records seal (`phase_board_one_srch`).
  - Writes go only under `<data>/board-one/srch/`, each file once. A coded stop of one check halts only that check, including a problem found when the plan is built.
  - `drive` and `cut` refuse while any PID in Phase 0's `pids.txt` is alive.
  - plan.json declares the rules before any render: the control runs first, and a failed control runs no search; a reference miss is dropped and counted. It also records brdr-1's seals: the plan against `phase_board_rebuild_plan` and the brd-rebuild entry against its seal. brdr-1's stored score has no seal of its own; plan.json pins it.
  - Drops are reported by cause and by set.
  - DRV runs on each song's stored carrier with the search's judge.
    - The reference is the stored answer: within the start tolerance, with one rerun; a miss drops the song and counts it.
    - The drive stage (`drive_stage`) runs from the incumbent and from each drive pedal flipped. It re-tunes input gain, the level knob and the on pedals' gains at a quarter of the range, then an eighth, in a fixed order. Evaluations below the peak bound never win, and a tie keeps the incumbent.
    - Then brd-tame's steps at 0.05 run on the drive answer, and on the stored answer for brdr-1. brdd-1's stored-trim is TMK's sealed trim-0.05 preset. When the stage keeps the answer, the drive trim is the stored trim, at no renders.
    - All six rows are scored through the true DI on half B.
  - SCUT replays each stored search and takes step 1's best among its first 100 evaluations. That state is checked against the stored checkpoint (all 32 reproduce at zero renders). brd-model's gate is set, then brd-tame's steps at 0.05 run along the path up to that state, over step 1's dims less the gate. Scored against TMK's trim-0.05 preset.
  - Expected renders (not limits): DRV about 4k to 8k, above the declared 1.0k because the trim beside row was added; SCUT about 2.2k to 5.8k.
  - Named risk: brdr-1's stored scores were made before the X editions, on the original plugin. X's measured shift reached 0.0075 on half B, above SCORE_TOL (0.005), so some of brdr-1's controls may drop. That is the declared rule, not a fault.
- **Phase 0's stops.** A coded stop halts every step and every shard: `run_guard` refuses, and each per-song loop re-checks stop.json.
- **U2's acceptance.** `chain` skips `route_decision`'s non-class refusals (a window whose version is not `stem`, or the delay reader on). U2 either calls `route_decision` inside the chain or shows the case cannot reach it. This has no effect on Phase 0: all 19 brda-1 windows are `stem`.

**Renders.** Zero at this declaration. Expected: CLP about 2.1k, OCL about 6k to 8.5k, the search checks about 2.8k. These are expectations, not limits.

### Results (2026-12-16; by the score, nothing heard; both audits CONFIRMED WITH CORRECTIONS)

**Phase 0** (records `phase_board_one_check`, 418 files, 7,559 renders: CLP 2,064, OCL 5,495; no drops, no stop).
- **CLP-open.** Built songs picked right: clean 8 of 19, exact 90% interval [0.230, 0.632]; crunch 4 of 13, [0.113, 0.573].
  - The declared pick is no better than a coin, leaning against the known class: 12 of 32 right, one-sided P 0.11 against a coin, Fisher p 0.17. It is not decided below a coin, so not "inverted".
  - Beside: the distances under the pick lean against the known class on every stock DI alone. The mean over amps gives AUC 0.21 (Fisher p 0.02). Class and set are the same thing here (clean songs are brda-1's real-amp sessions, crunch songs brdd-1's self-built mixes), so the cause is untested. The audit found no bug: every pick and distance reproduces from the stored renders.
  - Released songs: 9 of 11 flip from research's class (all 7 research-crunch songs are picked clean). No song is a tie; the class margins are small (median about 1.3% of the best distance).
  - Today's amp re-picked on the own DI differs from the stored amp on 10 of 43. That is the stock-DI swap of 2026-12-09 (the stored runs used the old stock), not a reproduction fault: with the same stock, renders and amps reproduce exactly.
- **OCL-cost.** LUFS-only levelling against shipped on brda-1's 19 clean songs: +0.0948 [+0.0182, +0.1714].
  - Leave one song out: OCL-cost on all 19. By backing session (13 clusters): +0.102 [+0.011, +0.193].
  - **The cost rests largely on one backing session:** leaving its 2 songs out (2c38c7058032 +0.372, 930e10fee400 +0.405) moves the lower end to −0.013, not decided. Five songs sit at +0.29 or more. Read beside OCL_TILT.
  - The two carrier fallbacks (537d2c324fa2, f6524a629b7e) stay in as brd-model's preset, as declared.
- **PARTS-research-decide → 'switch'.** The levelling was decided as 'switch' by a delegated decision agent under the user's standing instruction (Q5, 2026-12-16), not by the user's go (`phase_board_one_check_decision`).
  - Accuracy first: LUFS-only costs clean by the score, and 'one' saves no renders.
  - With research's class, 'switch' is brd-tame itself (today's product): brd-one carries nothing new. So **brd-one is not a new board entry**: stop and report, and Phase 1 (brdu-2) does not run.
  - Next: the more-songs read of brd-tame against brd-model on the user's new songs, under a new name.

**The search checks** (records `phase_board_one_srch`, 296 files, 3,433 renders: DRV 1,764, SCUT 1,669; no drops).
- **DRV-drops.** srch-drive against stored-form on 21 crunch songs: +0.0139 [+0.0009, +0.0269]. Not readable by the score (inside ±0.05), leaning worse. 3 better, 5 worse, 13 unchanged; the one flip (bdebd6ccb669) is worse at +0.116.
- **SCUT-folds** (TMK-keeps on both classes, by the sealed rule).
  - Clean: +0.0089 [−0.0158, +0.0335], not readable by the score; stable with any one song left out.
  - Crunch: +0.0447 [+0.0102, +0.0792]: **a cost decided by the score, within TMK's tolerance** (mean at or under +0.05, upper end under +0.10). It is not "no cost". Half A codes TMK-costs (+0.0627 [+0.024, +0.102]).
  - **The crunch fold is not stable with one song left out:** without 5979ba307dfb the read is +0.0518 [+0.0167, +0.0870], TMK-costs, which would give SCUT-drops. Five crunch songs sit at +0.09 to +0.17.
  - The saving, about 150 renders a song, is the declared figure from the search review, not measured in this run.
- **Product note.** Under 'switch' these checks set no brd-one search. The product keeps the full search, by the user's accuracy-first rule, whatever SCUT's code. This note was decided by a delegated decision agent under the user's standing instruction, not by the user's go.

## brd-dial: one network sets every control from the separated guitar (declared 2026-12-16)

**Gate.**
- **Board entry:** brd-dial, the product (brd-tame, 0.7.141) with an all-settings model's output in place of brd-model's preset as the search's start, reference, gate and fallback. The controls the search can't hear (effects, the drive class, pedal switches) stay as the model set them. It is read as brdi-1, by ear against the product on the user's released songs (brdu-1's 11 and up to 9 new).
- **Product change:** on a switch, one network sets every control from the separated guitar. brd-model, the research class and the delay stage retire. Still one route.
- **Cheapest:** this declaration and its code cost nothing. Phase 0 costs zero renders and zero separations on the stem-pairs bank. The pilot (about 6,000 renders and 3,000 separations) runs only on DBK-reads.
- **Next:** DBK-reads → the pilot (the user's go, given in advance). DBK-none → stop; the user picks park or pilot. DBK-fault → fix, rerun once. Then DHR, DRT, the freeze (DCL, DFX), DKS and BRDI, as coded.
- **End to end:** brdi-1, song to preset by ear against the song, against the product. Phases 0 to 2 are component reads that gate spend only.

**Plan and review.** The planner's brd-dial plan (handover, sha256 `fa2522826f03`…) and its independent review (handover, sha256 `e66f52fe1012`…, A1–A8 binding, minor 9–14 accepted as written). Ledger `phase_board_dial` (the declaration, zero renders) and its later keys. Code: `learn/board_dial.py` (rules and tables), `learn/dial_fans.py` (the census and U3's fan builder), `learn/dial_fans_chain.zsh` (the fans' chain), `learn/dial_net.py` (the nets dial-p and dial-t) and `learn/dial_read.py` (Phase 0's runner and U4's pilot read, batches and freeze). Data under `<data>/board-dial/`; the page database is survey6.

**The user's answers (2026-12-16).** Go on Phase 0 and, if it reads, the pilot without asking again; the real-amp check (A4) runs before Phase 2. The stem-pairs bank's deletion is held until Phase 0 is read. A class clash: the song's reading wins with no question; research only when the model can't read the song. An effect clash keeps the 2026-12-08 rule: the song wins, the product asks on a conflict. Tie goes to newer.

**How this differs (with the review's minor 12).** The idea was tried in October (the direct model, D_F5, D_CC). What changes: the exposed regime of the bank's mix rule (−6 to +4 dB; D_CC's exposure was a median 6.2 dB under, alone in 78 of 3,033), draws centred on real search labels, no class input, a ship gate per head fixed before any song. ROADMAP's re-centred stem model was level with Cen on the X-LANCE stem (+0.008 [−0.042, +0.058]; a gain beyond 0.042 ruled out) and brd-one's DRV was not readable (+0.014, leaning worse), so the dry heads are expected near Cen: the bet is on class, pedal switches and effects. The space is 115 controls with 116 heads.

### The rules (A1, A5, A8; minor 9)

- **Ship gate (A1).** A non-class head ships only if it reads above what is written when it does not ship: **Cen**, the draw centre for the predicted amp and class (the median of the training labels, each label once however many pairs carry it; a switch by majority, a tie off), on the held-out cell. The 90% interval that decides is the wider of two: clustered by DI file and clustered by label key (labels repeat across test pairs; both recorded).
  - A knob: the mean of |model − y| − |Cen − y| over the rows where the label sounds, decided below 0.
  - A switch: its 0.5 call against Cen's call by balanced accuracy, decided above 0. Never by its AUC: a head that ranks perfectly but calls off everywhere does not ship (tested).
  - Beside, never deciding: the true-class constant, the class-blind constant (the plan's old baseline) and the seed spread.
  - An effect switch that does not ship is written off, not at Cen.
- **The class head** ships on its AUC interval above 0.5. It reads the audio only (no amp, no loudness), so the class is set before the amp pick.
- **Folds (A5).** Label folds crossed with player folds: train on one player group less one label fold, test on the other group's pairs of that fold. 2 groups by 4 folds, each pair tested once. The labels are dealt to folds within each (amp, class), seeded.
- **Effects in the preset (A8).** An effect called on takes its whole block, free-running, the delay feedback capped at 0.6. Otherwise only its switch is set off. The page and the product state where the class and the effects came from.
- **Fallback (minor 9, settled by the PR review).** No brd-dial preset (separation or the net fails): Cen at research's class for research's amp. On a switch brd-model leaves every path, the fallback included: it is about level with Cen by the score and near-constant, and keeping it for a rare fallback would keep a second model. The trade-off, for Phase 5's plan and the user update: brd-model reads the mix without a separator, so it could still run when separation fails; Cen does not use the song at all.
- **Many heads (finding 9).** Beside every read of several heads, the count expected to pass by chance (5% a head). At the freeze the ship list is Holm-corrected; a head that ships only uncorrected is named and written at Cen.

### The census (unit U1, zero renders)

- The pool in comparable names: windows by group, player and DI file; backing sessions and sections; the label pool by amp and class.
- **The leak table (A6):** brda-1's 19 and brdd-1's 13 built songs (DI file, session, backing session, label, the label's DI, band), brd-fx's 28 held-out effect songs (DI file, session, backing session) and the brdi-1 songs (band from a data-side table, `<data>/board-dial/bands.json`, never parsed from the file name; the census refuses while a song has no entry; new songs join before their read). A non-GOAT effect DI keeps its recording session and band, as brdd-1's do. Every hit is dropped from the pool (a window, a backing or a label), and the table on the kept pool must be empty.
- Beside: the player overlap (home ground), the factory effect files left after the delay split, and each built truth's distance to its amp's nearest centre against sigma (minor 10).
- `census.json` is written once; its sha256 is sealed as `phase_board_dial_census` before Phase 0.

### Phase 0: the bank read (unit U2, zero renders, zero separations)

- **What runs.** dial-p (full_space's net with no class input and a class head) on the bank's usable pairs that survive the census, in the 8 crossed cells by 3 seeds. Input: the stem and the rebuilt mix, a half drawn per example, half A's first second masked. Every mix is rebuilt from the stored render and the bank and must match the bank's build hash.
- **Positive control.** The same net on the guitar-alone render in both channels must read class above 0.5 **and** have a named drive head decided better than the class-given constant (the class alone is near certain on the bank's labels, so it cannot show the pipeline reads drive). Its drive gates are reported beside the main arm's. A failed control is DBK-fault.
- **Gradient check.** MPS against CPU on the first real batch (P5's bounds and the loss within 0.005). If it fails, the fits run on the CPU.
- **Read (A2).** Each named drive head (both drive pedal switches, the compressor switch, input gain, each amp's gain knob) against the **class-given constant**: the training labels' centre for the pair's amp and true class, by A1's measures. DBK-reads only if a drive head is decided better. The class AUC alone never reads (on the bank's labels it is near certain).
  - Beside: the class AUC pooled and per tertile of label drive (the amp's gain knob, tertiles within the amp), the class-blind constant, each head per class, the seed spread.
- **Checks.** All 8 cells by 3 seeds trained, each pair tested once, the counts match the census, every pair predicted, every mix rebuilt exactly. A failed check is DBK-fault.

| DBK cell | When | Then |
|---|---|---|
| DBK-reads | checks and control pass; a named drive head decided better than the class-given constant | The pilot (the user's go, given) |
| DBK-none | checks and control pass; no drive head reads | Stop: "not shown readable on the bank". The user picks park or pilot |
| DBK-fault | a check or the control fails | Fix, rerun once |

The pilot trains 5 seeds; 3 only when its projected training exceeds 24 h (as declared: Phase 0's median minutes a fit, scaled to the pilot's examples, times its 64 fits a seed and 5 seeds; the pilot's amendment C1 makes the projection like for like, below); never 2 (minor 13, settled by the PR review: about 70% of the old model's answer was seed noise). The fits' rows keep the last row of each fit, so a crash between a state and its row retrains rather than faulting.

### The later tables (coded and tested now; each runs only after its own plan step)

- **DHR (the pilot, held-out player group):** DHR-wide (class or a drive head, and an effect switch, read) → DRT, then Phase 2 with all heads; DHR-drive-grow (no effect switch, an effect curve still rising) → DRT, then Phase 2 for the effect heads; DHR-drive-freeze → DRT, then the freeze at pilot size, effects written off; DHR-fx → Phase 2, class stays research's, no DRT; DHR-none → park, the user's pick. Named: the class head's plugin AUC is near certain, so DHR-fx and DHR-none are nearly unreachable; the class head's real gate is DCL.
- **Growth:** batches of 3,000; a batch that moves no named head by more than its interval's half-width stops it; the next batch runs only if free disk after it stays above 25 GB.
- **DRT (A4, real-amp units, after the pilot):** DRT-na (no dry or drive head ships, including when only the class and effect heads read: DHR's cell decides); DRT-transfers (a shipped dry or drive head decided better than Cen) → DHR's next step; DRT-plugin-first → Phase 2b, then DRT once more; DRT-plugin-after → the dry and drive heads are written at Cen, and the entry goes on only with class and effect heads that pass DCL and DFX. A head decided worse than Cen there leaves the ship list.
- **DCL (A3, at the freeze):** the frozen class head on the 32 built stems, p(crunch) above 0.5, CLP's bar: at least 14 of 19 clean and 10 of 13 crunch. DCL-ships → the class head picks the class and its levelling; DCL-research → research's class.
- **DFX (A6, at the freeze, per effect head):** DFX-off-plugin (not shipped by the pilot's gate) and DFX-off-bar (misses the precision bar on the 28 held-out effect songs, or the 28 are not readable for it) → written off; DFX-held (meets the bar but calls on for more than half of the brdi-1 songs) → held off; DFX-ships → the effect from the song's reading. The bar: false-on rate at most 0.20 and at least 3 true on-calls, readable only when the 28 hold at least 5 songs with the effect off and 3 with it on. Named: the 28 are plugin wet twins, mostly on one GOAT player's DIs, from the fans' family of sources; the source guard against released songs is DFX-held.
- **DKS (A7, per class, the 32 built songs):** d = ln(J0_B brd-dial / J0_B brd-tame) through the true DI. Inside ±0.05 is DKS-not-readable, whichever side. DKS-gains (decided below, outside ±0.05) → page; DKS-costs-small (above, mean under +0.10) → page with the cost beside; DKS-costs-heard (mean +0.10 or more) → Phase 2b, re-read once; DKS-undecided → page; DKS-open → stop.
- **BRDI (A7, brdi-1):** the deciding share is the board's (`ladder_ear.pair_row`) on the cards on the page only, a tie by the listener counted as half. Songs with the same sound by the null rule get no card and never enter it; they are reported beside as "as ties on all songs". Under 6 cards on the page the ear is not read, whatever the interval (3 unanimous cards among 20 songs are not heard above; at 6 a unanimous page first decides by an exact sign read).
  - The answer "Neither is close" counts as a tie, and how many there are is printed beside the read (`phase_board_read_brdi-1_rules`: the coordinator's decision, 2026-12-30, before any answer was read). The row on the cards without a "controls seen" tick has no interval under 3 cards, and says so.
  - BRDI-above (at least 6 cards) → switch; a class cost by the score is stated beside.
  - BRDI-level-switch (share 0.5 or more, no class decided worse by the score, at least 6 cards) → switch: tie goes to newer.
  - Kept with a stated reason: BRDI-level-thin (under 6 cards: the ear not read), BRDI-level-cost (a class decided worse by the score), BRDI-lean-keep (share under 0.5, the score not for it).
  - BRDI-lean-gains → the user's call with both numbers. BRDI-below → keep; brd-dial parks. BRDI-void → the sheet is not read; finish it.

**Settled by the PR review** (2026-12-16, delegated technical calls under the user's standing instruction of 2026-11-23; `settled` in the declaration): FX_BAR with its readability guard, MIN_DIFF_CARDS = 6 on the cards-only share, the seed rule, the DRT ship-list rule, the label-drive tertiles (descriptive), the control input with its drive pass rule, the within-class constant (pooled, each class beside) and the fallback.

**The product letter's source (finding 6).** On brdu-1's 11 songs the product letter is the sealed brd-tame preset plus the research effects, recorded and sealed per song before any install (the skill's research is not deterministic code). The new songs run the full product.

**Renders.** Zero at this declaration. Phase 0: zero renders and zero separations.

### Phase 0's result: DBK-reads (2026-12-17, audited CONFIRMED WITH CORRECTIONS)

Zero renders, zero separations; plugin renders on the stem-pairs bank, so every number is a held-out unit-space error or accuracy difference by the score, never heard. Ledger `phase_board_dial_bank` (report.json's sha256 `4ab1638b`…, the code at `b5f4fcca`). The census kept 2,542 pairs on 142 labels (the sealed record names this count `label_folds`; it is the number of labels dealt to the folds, not a fold count); 48 fits (8 cells by 3 seeds, main and control).

- **The cell.** DBK-reads, by the sealed rule: the checks and the positive control pass, and one named drive head, input gain, is decided better than the class-given constant: −0.021 [−0.039, −0.004] (90%, the label clustering, the wider). That is about 9% of the constant's own error. By class: clean −0.032 [−0.058, −0.010], decided; crunch −0.014 [−0.039, +0.010], not decided. The seeds agree in sign and size.
- **The other drive heads.** pr12 gain and drive1 are not decided; ac20 gain +0.022 [+0.004, +0.042] and sw50r gain +0.038 [+0.019, +0.058] are decided worse than the class-given constant. drive2 is worse than the true-class constant (balanced accuracy 0.750 against 0.978), an oracle the product lacks, so this is not a plain "decided worse" (W2).
- **Beside.** The class AUC 0.955 [0.935, 0.971] (never deciding: on the bank's labels the class is near certain). The control: class AUC 0.905 [0.864, 0.940], drive1 +0.122 [+0.049, +0.201], pr12 gain −0.063 [−0.098, −0.032].
- **How much it shows (the audit's wording).**
  - W1: input gain's one-sided bootstrap p is about 0.02, above Holm's 0.05/7 at the freeze: it ships only if the pilot strengthens it.
  - W3: the cap counts: 5 main and 12 control fits ran the full 30 epochs; 4 and 10 of them were still improving when the cap cut them.
  - W4: main against control: the backings are disjoint between the player groups, the mix draws do not predict the class (AUC 0.50–0.51) and the length is fixed; the likely cause is that the control's input is not level-normalised and its fits were cut by the cap.
  - W5: the read is fragile only beside: 384 of the 2,542 bank renders are under −50 LUFS (76 at the −70 clamp, mis-levelled by about 5 dB in their mixes); two cuts made after the fact (test rows with no sibling capture in training; renders above −50 LUFS) each leave input gain undecided.
  - W6: the pilot's seeds: 3 as coded (a projection of 28.68 h); like for like about 5.3 h for 5 seeds at the measured rate, so 5 (C1).
  - W7: the pass rests on input gain, a dry knob the plan expects near Cen. It shows nothing about the class in the product, the pedal switches or the effects: the read authorises the pilot and nothing more.

### The pilot's amendment (U3 and U4; ledger `phase_board_dial_pilot_amend`, zero renders)

The sealed declaration is unchanged; the pilot's rules and the audit's corrections (orchestrator, audit corrections 2026-12-17) are their own phase, `phase_board_dial_pilot_amend` (`learn/board_dial.py`'s `pilot_amend()`), which the fan builder and the pilot's runner require on main.

- **C1, 5 seeds.** `seeds_for`'s projection is like for like: Phase 0's minutes a training example a fit (0.00179) times the pilot's training examples summed over its fits a seed (each crossed cell's training examples after its early-stopping share, both nets at full size, then the picked net's curve points by their sizes) times the seeds. Both projections are recorded in the pilot's seeds.json: the old one as coded and the new one. Never 2 seeds.
- **C2, the epoch cap 100** for the pilot and every later fit, early stopping unchanged (patience 4). Each fit that still runs to the cap is a check row. A gate row that rests on a capped fit is never read: whatever the state, a named head that does not ship while the picked net's full-size fits include a capped one is the check stop **DHR-capped**, not a cell (the PR review's F2: a capped effect head could otherwise turn DHR-wide into DHR-drive-freeze, a capped drive head turn class-or-drive into DHR-fx). Its next step: the capped fits are re-fitted at the cap 200 with their own seeds, the other fits copied unchanged, and the read reruns once into a new folder (`reads/<part>-cap200`; the chain's `refit` stage); a second DHR-capped stops for the orchestrator's decision. The re-fit folder recomputes the net pick from its own full-size fits, so the pick can change after a re-fit (the re-fit's hand-back says so). The capped fits at each curve point are reported beside the rising-curve read. A failed check is **DHR-fault** (the report's code and its nested DHR code both): fix, rerun once.
- **C3, loudness.** The fan builder records each render's integrated loudness and its halves', and refuses a render at or below the meter's floor (−70 LUFS) in any of them; the example takes its next sealed alternate draw (3 a draw). Every gate row is reported beside with the renders under −50 LUFS left out; that row never decides. Verify renders stops when the examples refused with every alternate exceed 2% of the part, or number at least 3 with more than half in one (amp, class) cell (the review's S1).
- **C4, folds by capture.** Every label of one capture (all its amp versions) falls in the same label fold; the folds are stratified by the capture's class signature, seeded. A wide draw (no centre) takes a seeded fold of its own.
- **The draw (U3).** 300 windows by 10 examples (3,000), half from each player group, from the census's kept windows; a centre label of the example's amp (never one on the window's own DI file); jitter around it (80%) or a wide draw over every learned control; each effect on with p 1/3, half from an eligible factory file and half uniform, free-running, the delay feedback at most 0.6 (a uniform block draws it under 0.6; a factory block above 0.6 is set to 0.6 and the file kept with its time and mix: 4 of the 56 held-in delay files, the count in draw.json); the doubler off; the backing from a session and band other than the window's. The draw is written zero-render and its sha256 is sealed (`phase_board_dial_pilot_draw`; `phase_board_dial_batch<n>_draw` for growth batch n) before any render; every render step refuses an unsealed draw. A smoke run (the sealed draw's first 12 examples) checks the chain first.
- **The fans (U3).** Renders in 3 shards (the render-path gate, at most 3 render processes), each mix stored as 24-bit FLAC with its sha256, the first two renders repeated bit-exact, 30 seeded renders kept for the lag check. Then X-LANCE separations (one MPS job, never beside a render; a throughput check picks the batch whose stems match the unbatched ones within −60 dB), the features, and the checks. `learn/dial_fans_chain.zsh` runs the stages (smoke, fans, train) and asserts the machine is idle before each separation and training step.
- **The render-lag rule, amended 2026-12-17** (the pilot amendment's dated `amended` record, after the smoke stop and an 8-render diagnostic). Verify renders' GCC-PHAT lag rule reads only the kept renders with every time effect off and no room mic on; the other kept renders' lags are recorded beside, and the 30 seeded kept renders are drawn from the eligible examples. The smoke's failing render read 915 samples whatever its delay did (off, mix 0, tape 0, other delay files), 61 with its room mic off and 76 with its cab polarity normal: the room mic carried most of the energy and GCC-PHAT read that path. The direct path was aligned, and no later step assumes the render is aligned with the DI or the backing.
- **The pilot's read (U4).** The gradient check on dial-t's first batch; both nets at full size on the 8 crossed cells; the net pick (dial-t only if a time-effect head is decided better with dial-t than with dial-p and no named head is decided worse on either held-out player group; else dial-p); the picked net's curve (25%, 50%, half the windows); then DHR (A1's gate against Cen at the predicted class), with the true-class and class-blind constants, each player group, C3's quiet rows and the capped fits beside. Reads land under `<data>/board-dial/reads/<part>/`; growth batches re-read everything up to the batch. `pilot-outcome` writes the pilot's outcome (its DHR cell) once its report is sealed; a DHR-fault or DHR-capped report has none.
- **Holm (the PR review's F1).** The ship list is Holm-corrected over the family of every head read (about 116), not only the heads that pass. Each passing head's one-sided bootstrap p is (k + 1) / (n + 1) on 20,000 resamples (never 0, so the smallest p is under 0.05 / 116), computed for the passing heads only: a head that fails the 90% gate has a one-sided p of about 0.05 or more, ranks after them and never changes their multipliers.
- **Guards.** Every pilot step needs Phase 0's sealed outcome: `phase_board_dial_bank_outcome` with the code DBK-reads, equal to Phase 0's outcome.json (F3; it is sealed with the pilot's draw key in one hash PR). A batch's fits and the freeze need the pilot's sealed report and outcome with a cell that leads there (a batch: DHR-wide, DHR-drive-grow or DHR-fx; the freeze: those and DHR-drive-freeze), and DRT's sealed record (`phase_board_dial_realamp`: its code and the heads it removes), except on DHR-fx; the freeze refuses on DRT-plugin-first (F4). The freeze reads DRT's removals from that record only. The separations' machine check also runs before verify stems' MPS product checks (S2).
- **The freeze waits (the re-check's R1).** `pilot-freeze` refuses on every cell, DHR-fx included, until origin/main's ledger holds `phase_board_dial_freeze_amend`: the later PR's amendment with the product's amp pick at the freeze, DRT coded with its record, and a check that the growth has ended (the last grow.json says grow false, for the Phase 2 cells). The freeze rules below are the interim ones that PR replaces or confirms.
- **The freeze.** It trains the picked net on every example, applies Holm and DRT's removals to the ship list and reads DCL and DFX at zero renders. The product does not average over the amps: it writes the answer of the amp its stock-DI pick chooses (renders). The class head reads the audio only, so DCL is amp-free. DFX reads each amp's effect calls: an effect meets the bar only if it meets it on every amp, and DFX-held applies when any amp's calls are on for more than half of the brdi-1 songs (the zero-render stand-in for the picked amp; open for the orchestrator). The per-amp calls and their disagreement are recorded beside.
- **Kept from the implementer's readings (the orchestrator's calls).** The net pick reads the plan's "group" as both the head groups and the player groups (the stricter reading). The mic heads, for which the plan names no rule, are gated by accuracy against Cen's mode. DRT itself is coded in its own PR before Phase 2 or the freeze.
- **Expected spend** (expectations, not limits): about 6,000 renders and 3,060 separations for the pilot.

### The pilot's result: DHR-drive-grow (2026-12-17, audited CONFIRMED WITH CORRECTIONS)

Ledger `phase_board_dial_pilot` (report.json's sha256 `c9eeee74`…, the code at `9e7631cb`) and its outcome
`phase_board_dial_pilot_outcome` (the cell DHR-drive-grow). 3,000 fans (3,238 render calls, 6,476 renders, 236
refusals, 219 alternates taken), 3,043 separations, 200 fits (none capped), the net dial-p. Every number is a held-out
difference by the score on plugin renders; nothing is heard.

- **The cell.** By the sealed rule: a class or drive head is decided better than Cen, no effect switch ships, and an
  effect curve still rises, so DHR-drive-grow: DRT, then Phase 2 for the effect heads.
- **Holm.** 18 heads keep their pass over the family of 96 heads read: the class and 17 dry or drive heads (input gain,
  drive1's tone, the compressor's amount, the gate threshold, a room mic level and amp EQ and level heads). drive1's
  switch passes A1's gate but not Holm (adjusted p 0.55): it does not ship, and the freeze code enforces that (tested).
  Nine heads are decided worse than Cen; none passes the gate, so each is written at Cen (tested).
- **How much it shows (the audit's wording).**
  - The delay curve "rises" on thin ground: on-calls 0 → 2 → 29 (0 → 1 → 14 right), precision 0.48 against a base
    rate of 0.34, the half-windows point at 0. Its threshold-free AUC moves 0.509 → 0.534 → 0.545 → 0.570; reverb
    0.545, tremolo 0.499. So every growth batch now reports each effect switch's AUC and on-calls beside, with an
    'effects flat' flag (report-only).
  - drive1's switch: 30 on-calls of 3,000 (15 right), all in one player group, not decided against the true class;
    written at Cen.
  - pr12's volume is not decided against the true-class constant (−0.020 on right-class rows); pr12's EQ band 7 sits
    at a resolution boundary (p 0.0575).
  - The class AUC is 0.800 (call accuracy 0.743, near DCL's bar); label noise, the effects and quiet renders weigh on
    it. Input gain's error is 8.7% under Cen's, pr12's volume's 13%.
  - The draw as rendered: clean 845, crunch 1,557, wide 598; ac20 1,019, pr12 990, sw50r 991; delay on 1,021, reverb
    993, tremolo 986. Class counts are now reported both as drawn and as rendered.
  - The product change, if brdi-1 allows it: heard above, or level with a share of 0.5 or more and no class decided
    worse by the score (the tie rule, A7).

### The freeze's amendment: DRT, the amp pick, the growth's end (ledger `phase_board_dial_freeze_amend`, zero renders)

`board_dial.freeze_amend()`; DRT's steps and every freeze stage refuse unless origin/main's ledger holds exactly it.

- **DRT (A4), the orchestrator's six technical decisions (2026-12-17):**
  1. Units: all 40 BKS parts (120 rows, each part on its 3 amps) and seeded draws of 80 GOAT and 80 cap1 parts, about
     200 separations. BKS alone is reported beside: its players are in neither pilot group and its labels are never
     centres.
  2. Nets: each part is read by the 5-seed ensembles of every crossed cell that holds it out, averaged; Cen from those
     cells' training centres at the predicted class (A1).
  3. Mix: the fan mix rule, a backing section from the pilot's sessions (never the part's own session or band), the
     draw sealed before any separation (`phase_board_dial_realamp_draw`), the product's X-LANCE call at batch 1, the
     fans' features.
  4. Truth: each (unit, amp) row's C2 or C2r label; amp-specific heads read on that amp; A1's gate, the wider of the
     DI-file and label clustering, at 90%.
  5. Transfers: at least one of the pilot's 17 non-class Holm-ship heads passes Holm inside DRT (one-sided bootstrap
     p over those heads). A head decided worse than Cen at 90% leaves the ship list. Every head is reported beside,
     with the class AUC (report-only).
  6. Spend: 0 renders, about 200 separations. drt.json (the report) is sealed as `phase_board_dial_realamp`; after
     its audit, `dial_drt outcome` writes outcome.json, sealed as `phase_board_dial_realamp_outcome` (the PR review's
     F6, the pilot's pattern). Phase 2's batches and the freeze read DRT's cell and removals from the outcome only.
- **Held out (`DRT_HELD_RULE`, with the PR review's F1).** A cell (g, f) holds a part out when the part's player is not
  in group g, its DI file is not in the cell's training examples, none of its label captures is a training jitter
  draw's centre (a wide draw redraws every learned control, so it carries no label values; the review's F4 kept this),
  and its backing session is not a training backing. A part's player: a GOAT unit's band or a cap1 DI's GOAT player;
  BKS's band. The groups' players come from the bank pool's windows: group one is GOAT's first player; group two its
  second and fourth and one CC band. BKS's band is in neither group, so both groups' cells may hold a BKS part.
  The draw's dry run (in memory, nothing written): 40 BKS, 80 GOAT and 80 cap1 parts drawn (all 375 parts eligible),
  280 rows, 200 separations. Every GOAT and cap1 part is read only by the other player group's cells. Held by one cell
  (its capture is a centre: only its fold's cell of the other group holds it): GOAT 17, cap1 77; by more: BKS 40, GOAT
  63, cap1 3. The parts held by one cell and by more are reported beside (report-only).
- **Guards (the PR review's F2 and F3).** A batch's draw, renders, separations and features refuse, as its fits do,
  unless the pilot's sealed cell leads to a batch and DRT's sealed outcome allows it; DRT-plugin-first refuses a batch
  (Phase 2b, then DRT once more). The read after Phase 2b is refused until Phase 2b is coded with its own nets, record
  and key.
- **The freeze's amp pick (`FREEZE_PICK_RULE`, replacing the every-amp stand-in).** For each song read at the freeze
  (DCL's 32, DFX's 28, the brdi-1 songs), the product's own stock-DI pick chooses the amp from the frozen net's three
  dry per-amp presets (the ship list without the effect and class heads, Cen elsewhere): product_path's answers,
  render (6 render calls a song, about 480 in all) and pick stages. The class used: the class head's call when DCL
  ships it, else the stored product run's. DFX's bar and the brdi-1 on-rates read the picked amp's effect calls;
  every amp's calls are kept beside. Stages: `pilot-freeze` (zero renders), `pilot-freeze-pick` (renders, up to 3
  shards) and `pilot-freeze-write` (freeze.json, once).
- **The growth's end (`GROWTH_END_RULE`).** On DHR-wide, DHR-drive-grow and DHR-fx the freeze reads a batch whose
  grow.json says grow false; on DHR-drive-freeze it reads the pilot.
- **The pilot audit's calls (orchestrator, pilot audit 2026-12-17).** Beside each read: each effect switch's AUC with
  its interval and on-calls, and 'effects flat' when the growth goes on but no effect AUC rose by more than its
  interval's half-width (report-only, never a gate); the class, amp and effect counts as drawn and as rendered; the
  Holm drop of drive1's switch and the worse-than-Cen heads at Cen are held by tests.

### The growth's end: freeze at pilot size for brdi-1 (ledger `phase_board_dial_growth_end`, zero renders)

`board_dial.growth_end()`, the user's route call of 2026-12-17 on the brd-dial next plan (its review PASS WITH
AMENDMENTS, all 11 binding amendments taken). The sealed bodies (`phase_board_dial`, `_pilot_amend`, `_freeze_amend`)
are unchanged; this record adds to them, and every step it changes refuses unless origin/main's ledger holds exactly it.

- **What it overrides.** On DHR-drive-grow the freeze reads the pilot (`--upto pilot`) and refuses any batch; every
  other cell keeps the sealed growth rule. The pilot's cell stays DHR-drive-grow and DRT's stays DRT-transfers. The
  sealed code named this a spend and route call, so it is the user's. Why: the pilot audit put the odds that more
  plugin batches make an effect switch ship at about 10% or less; the DRT audit found that batches do not reach the
  plugin-to-real-amp offsets and recommended the freeze. For honesty, the pilot audit had recommended growing.
- **Both letters dry.** brdi-1's songs are brdu-1's 11 released songs (no new songs). The product letter is the sealed
  brd-tame preset brdu-1 heard; the dial letter is the entry runner's preset. No effect head ships, so every effect is
  DFX-off-plugin, decided without the 28 held-out effect songs, which stay unopened for a later effects model. If an
  effect switch were on the ship list the freeze would stop. The page states that both letters are dry.
- **Product change on a switch.** The product's search starts from the dial preset; its research effects stay on top.
- **The amp pick** reads the 32 built and 11 released songs only: about 260 render calls, not the sealed 480.
- **The entry runner** (`learn/board_dial_run.py`): per song a product folder whose preset is the dial preset, then the
  product's own stage (`product_rebuild.do_search`), so the dial preset is the search's start, the trim reference, the
  gate and the fallback. Every runner step waits for both the freeze's seal and brd-multi's draw seal (one hash PR);
  draw.json records its commit. Prepare (zero renders) checks each carrier bit-exact against the stored run's at the
  stored class (a class clash is counted). The control comes first: two songs, one per class by rule (the first
  brda-1 song, clean, and the first released song whose stored class is crunch), rebuilt from brd-model's stored
  preset and search record, must give the sealed brd-tame presets byte for byte (the product parity's method, zero
  search renders). DKS then scores the dial and brd-tame presets through each built
  song's true DI; the brd-tame row must reproduce TMK's stored score within 0.005.
- **Too few differences** (user 2026-12-17): under 6 differing cards there is no page and the product stays brd-tame.
  The cell (BRDI-level-thin) is recorded as 'too few differences'; adding songs later can reopen it. Restated in this
  record; the sealed table is unchanged.
- **Same sound** (amendment 5): the same amp and select, identical apart from the output gain once inert values are in
  the product's canonical form; such a song gets no card. The stored-value comparison is counted beside, with the
  songs that differ only in inert values. Under 6 differing
  cards there is no page (BRDI-level-thin's reason).
- **The page** (`learn/board_dial_page.py`, db survey6): brdu-1's flow with letters re-randomised per song by the
  read's own seed string, the controls-seen checkbox, and beside each card (never on it) both letters' gate values and
  the ship-list heads that differ, the gate first. The letters and the one-process re-score refuse any time effect or
  effect switch that is on, since the page says both letters are dry. The install waits for `phase_board_dial_released` and a DKS outcome whose next step is the
  page.
- **Seal order:** this record and `phase_board_multi` (this PR); `phase_board_dial_freeze` with
  `phase_board_multi_draw` in one hash PR before any board render; DKS's records, audit, outcome;
  `phase_board_dial_released` (letters' key, both presets, the two-start pick) before any install; brd-multi's built
  records, audit, outcome; brdi-1's answers, audit, outcome; brdj-1 only on MSB-gains or MSB-undecided.
- **Named next** (S6): the effect heads need their own plan (net or loss), since 'effects must be learned' still
  stands. The drive stage stays the open drive bet.

### brdi-1's result (2027-01-01, audited; ledger `phase_board_read_brdi-1_outcome`)

**Not known by ear; BRDI-lean-keep.** brd-dial was heard closer on 5 of the user's 11 released songs and the product on 6, with
no ties and no "Neither is close": share 0.455 [0.169, 0.740] at 90%.

- **What it can't say.** Heard above needed 9 of 11, so a true share of 0.7 had a 0.31 chance to show. It is not "level".
- **The code turns on one card.** One more pick for brd-dial, or one tie, reads BRDI-level-switch. Keeping or switching is the
  user's call; until then the product stays as it is.
- **What can't be done.** The cell's next step takes the blamed head groups off the ship list, but no answer points at a control.
- **Beside it.** The rebuilt guitar was rated on 8 songs and was bad on all 8, and the listener heard other guitars left in the
  separation. Both presets of a card came from those same inputs, so this favours neither.
- **Drift, named.** These are the same 11 songs as brdu-1's, and the board did not change.
- **The user's call (2027-01-01).** The user keeps today's product; `brd-dial` is not shipped.

## brd-multi: the product's search from several starts (declared 2026-12-17)

`board_multi.declaration()`, ledger `phase_board_multi`; code `learn/board_multi.py`. The user's choice of 2026-12-17.
Board entry: brd-multi. Product change on BRDJ-above: the product searches from several starts on the dial's amp
and carrier and keeps the best by its own score.

- **Starts.** The dial preset (brd-dial's run), brd-model's preset (brd-tame's stored run, checked against its sealed
  hash), and one random start. A start counts only on the dial run's amp and class, because the carrier ranks amps at
  chance; ineligible songs are counted by class.
- **The random start** (amendment 4): the continuous controls of the product's step-1 set, less the product-fixed gate
  (the product ships the folder preset's gate, so a drawn gate would act only inside the search), drawn uniformly in
  the search's own unit scale, seeded per song (3 sealed alternates). Switches, the gate, mics, step-2 controls, class
  and amp stay the dial's. A random start whose route fell back (the fallback writes the unsearched dial preset) is no
  candidate; the dial preset stands, and the fallbacks are counted beside by class. A start that fails the product's level condition takes the next draw. The
  trim-back reverts toward the dial preset's start, not the random one (`board_tame_run.trim_rung` wrapped, never
  edited). The draw is written before any render and sealed with the freeze.
- **The pick** (amendment 5, S5): every eligible finished preset is re-scored in one fresh renderer process on the dial
  run's carrier and half, the dial preset included. Another start replaces the dial only when it is lower by more than
  0.05 (the trim-back's tolerance). The pick reads no true-DI number.
- **MSB** (built songs, by the score, as DKS): per class d = ln(J0_B brd-multi / J0_B brd-dial), 90% t by song.
  - MSB-open: a class has no finite interval; stop and report.
  - MSB-costs: a class decided worse; brd-multi is dropped.
  - MSB-gains: a class gains and none costs; random starts on the 11 released songs, then brdj-1.
  - MSB-level: both classes inside ±0.05; no more renders, the single start stays (user decision 1).
  - MSB-undecided: as MSB-gains.
  Beside: the songs where the pick moved and d on them, the two free starts alone, each start left out (zero renders),
  each start's wins, the ineligible songs.
- **brdj-1** (db survey7; only on MSB-gains or MSB-undecided): brd-multi against the current best after brdi-1, on the
  11 released songs, both dry, cards only where the two differ, at least 6.
  - BRDJ-void: under 85% answered.
  - BRDJ-thin: under 6 cards differ; keep the single start.
  - BRDJ-above: the product searches from several starts (a start may be removed only if it was picked on none of
    brdj-1's cards; otherwise removing brd-model's start goes to the user).
  - BRDJ-level-keep and BRDJ-lean-keep: keep the single start, with the stated reason (an extra route and about three
    times the search, no gain heard; or the ear leans against).
  - BRDJ-below: brd-multi is dropped.
- **Inside brdi-1, for free** (amendment 8, descriptive): the two-start pick, sealed with brdi-1's letters, against
  the ear; agreement beside its independence expectation, 'not readable' when the pick is one-sided.
- **User decision 1** (sealed by the orchestrator on the planner's recommendation; the user can override before the
  reads): a level or not-known multi-start result keeps the single start.
- **Drift named:** work centred on starting presets (the user's knowing choice, bounded); a proxy may end it (MSB-level
  or MSB-costs); more reads of the same songs.
- **Renders, expected, not limits:** about 33 for the two-start pick, 9.3k for the random starts on the 32 built songs,
  about 130 for their re-scores, 3.2k for the released random starts if earned.

## Small faults from the full-flow audit (2026-12-30, `phase_flow_audit_fixes`; zero renders)

No board entry and no change to a preset. New runs take the new rule by name; a stored record that names none keeps its old one.

- **Scores (J-4):** a score file refuses a J0 that is not a finite number above 0, instead of leaving the song out of the mean.
- **Card level (J-5):** the loudness meter leaves out what is under -70 LUFS, so one gain left a nearly silent render too quiet on
  its card. A new entry.json says `"card_level": "again"`: the level is read a second time at the level the card plays at, and a
  guitar still more than 0.5 LU off stops. A clip's record names its reading (none: one, as in brd-fx's frozen page code).
- **Silent band (D2):** a new pool.json or draw.json says `"bank_check": "sounding"`: a backing whose loudest 100 ms is under -70 dB
  is not active, and brd-dial's bank step now stops on a bad section. A new draw from the stored pool can still pick its 3 silent
  sections, and then stops there: build the pool again first.
- **Silent stock render (RO-1):** the model route stops when a render is exact silence. The guard sits where the gain is read
  (`direct_existing.inference_gain_db`), because `audibility_measure.fresh_render` is in brd-fx's freeze.
- **Text (C-1)** of `sep_s0.load_track`, and **tests only** for the isolate check, the 52-sample latency and the stereo loudness
  (RO-5), the switches' 0.5 (model-8), and the best trial of the search's first step (SR-5).

Against main on every stored input: 233 card clips, 14 score files and 195 bank rows are the same, and the 466 stored scores
come back within 9e-8.

## Tone King X groundwork (T11, declared 2026-12-19)

`board_tk.declaration()`, ledger `phase_board_tk`; code `learn/board_tk.py` (unit U0: the control table, the outcome
tables, the pure preset rules, the guards, the record schemas, and the interfaces and stand-ins U1–U5 code against). Revised
the same day after its independent review (PASS WITH FIXES, F1–F12; re-check R1–R3, N1–N4), before any phase ran and before any render.
`python -m learn.board_tk table` prints everything. The user's go of 2026-12-18 covers preparation; a Tone King entry is kept
apart from the Morgan rows.

**Amended 2026-12-23** (ledger `phase_board_tk_amend`; the sealed row is unchanged and every phase needs both on main). The
reason is the user's rule of 2026-12-19: only how close the sound is counts, over all songs together; the class and a matched
amp are never a result or a gate. A2's table now reads the mean over all the units fitted, and its third unit is the draw's
next, whatever its class. Nothing had been rendered.

**Code state, 2026-12-23:** the renderer and A1 (`learn/tk_render.py`), the search route and A2 (`learn/tk_route.py`) and the
census, draw and fits (`learn/tk_fit.py`) are in, each reviewed, with the reviews' fixes. The census, the draw, the factory
record and the recipe are written, and their hashes sealed (`phase_board_tk_recipe`, `phase_board_tk_fit_draw`). The plugin was
opened for its version only: still zero renders. Next: A1, then A2.

**Amended again 2026-12-23** (`phase_board_tk_amend_2`, from the re-check of the merged code; both earlier rows unchanged; every
phase needs all three on main). When A2's song falls back to its given preset (`hold_b`), Phase B is now shut in code until the
cause and the fix are on main (`phase_board_tk_hold_b`), and `phase_board_tk_check` must say whether there is such a hold. After
the fix the song's route alone must run once more (`tk_route check --song-again`), in a folder and a record of its own. Phase B
opens only when that result is on main too (`phase_board_tk_song_again`), with the route `search` and no new hold. There is no
third run. A2's own record and cell stand.

**A1's first run and the third amendment, 2026-12-24** (`phase_board_tk_amend_3`; unaudited). A1 read TKR-fault after 11
renders: its Lead start was exact silence. After any change of the amp's channel X's engine stays stopped until the host's main
run loop has turned and the state has then been written and the resources allocated again (54 diagnostic renders; the first two
explanations, a turn alone and a throwaway render, were tested and wrong). Tone King now renders through its own server,
`learn/au_render_server_tkx.swift`; the shared one and Morgan's seals are unchanged. The recipe is sealed again
(`phase_board_tk_recipe_2`). Silence is never scored: in A2, the fits and the search a silent render stops the run. Next: A1's one
rerun, then A2.

**A1's rerun, the late check and the fourth amendment, 2026-12-24** (`phase_board_tk_amend_4`; unaudited; all by the score).
A1 read TKR-ok on 139 renders: fresh repeats are bit-exact and a reused process carries nothing over. A check of 20 renders then
moved the 23 controls that are the same in A1's three starts, in one reused process: none arrives a render late. By the sealed rule four
controls would have left the search, the compressor's switch among them, although it changes the sound (0.27 of the score). The
rule was changed after those readings were seen, and before any search ran: a control leaves only when every stored reading of it
is inside 0.005 on both scales, against the recording and against its own twin. One leaves, EQ band 9; 52 of 53 are searched.
Both records are sealed by hash (`phase_board_tk_key_readings`), and A2, the fits and the songs read them from there
(`board_tk.search_config`). Next: A2.

**A2 and the fifth amendment, 2026-12-24** (`phase_board_tk_check`, `phase_board_tk_amend_5`, `phase_board_tk_b_go`). A2 read
TKS-works on 870 renders (audited, confirmed with corrections). The search ran from start to finish, with no faults, on two test
recordings and one released song, all on Rhythm, and on all three ended closer to the target than the stock preset it started
from, by the score. Nobody has listened. On the half it did not see, the crunch recording gained much less (0.247 against
0.790). Lead has not been searched. The user said yes to Phase B the same day. It covers the 11 songs' searches and the 7-song
page, and not the 4 more cards, a product switch, the fits or any training. The amendment changes these, before any of it ran:
- **The search reads the whole window:** a song's score is the mean of its two halves' scores, both stored for every trial.
- **No setting with both cabs off is rendered,** by one guard before every render of a song; a given preset like that falls back.
- **Each song keeps three renders** (start, untrimmed answer, trimmed answer) and the untrimmed settings.
- **The first song is the check** (table TKP: TKP-fault, TKP-hold, TKP-ok, TKP-open). The other songs wait for its cell on main
  (`phase_board_tk_pre`). The first song on Lead, if there is one, is a second check. Each has one more pass at most.
- **The page has 7 cards,** in an order drawn from the tags alone; 4 more only after a "not known" and the user's own yes. It also
  asks how close each letter is, and has two boxes for what he saw of the knobs; only "closer" decides.
- **Nothing of the page is built, staged or installed before survey6's answers are sealed.** No render runs while the user sits
  that page. The install never opens an existing file.

Next, as it stood then: the route's changes, brd-tk-now's runner and the page (UB1 to UB3), in parallel; then the runs.

**The sixth amendment and the route's changes, 2026-12-24** (`phase_board_tk_amend_6`, before anything of Phase B ran; zero
renders). A song that is not a check and stops on a crash or a silent render runs once more after its cause is recorded; a second
stop gives it no card, it is reported with its reason, and the other songs go on. `learn/tk_route.py` now has Phase B's form
(UB1): the judge on both halves, the one guard against both cabs off, the three kept renders, and the check song's record. A2's
folders keep A2's form.

**Phase B's code is whole, 2026-12-24** (zero renders, no agent run, nothing of Phase B has run). The two new modules:
- **`learn/board_tk_now.py` (UB2), brd-tk-now's runner:** one headless run of the `generate` skill a song, one rerun at most. Every
  run's settings deny the preset User folders to the file tools and to the shell. A probe has to show that this holds before any
  song's run may start, and each transcript is read for a touch afterwards. The runs are on a newer model than brd-now's
  (`claude-opus-5-6` against `claude-opus-5-5`), one more reason a Tone King entry is never judged against a Morgan one.
  Every run's settings also hold Claude Code's largest limit for a command's output (`bashOutputMaxChars`, 128,000 characters). Past
  the default, 30,000, a long output is saved outside the run's folder, and the audit fails the run for that path; two factory
  presets shown in one command pass it. Two song runs were made before the setting; each run's record says which limit it had.
- **`learn/board_tk_page.py` (UB3), the songs' runner and brdtk-1's page:** the check song alone, then the others; the key, the
  letters' files, the level match, the cards, the install and the read, each once and each behind its key on main.
  `phase_board_tk_songs` holds a hash a song and counts over all 11, so it tells nothing of one song.
  The earlier page's level would push Tone King's peaks over full scale, so a card whose higher peak would pass −1 dBFS plays lower,
  both letters together and still within 0.5 dB of each other. A final that peaks over 0 dBFS makes no page.

`tests/test_board_tk_chain.py` runs the three units together by their commands, from the folder's hash to the read, on made-up
songs and a made-up plugin.

**brd-tk-now is sealed, 2026-12-24** (`phase_board_tk_now`, the entry file's hash alone). All 11 presets are collected, from 16 of the
22 runs allowed; one of them is the declared substitute. Nobody has listened to them.

**Why Tone King X fell silent, the offline server and the seventh amendment, 2026-12-24** (`phase_board_tk_amend_7`; zero renders in
the change itself). The third amendment's explanation and its second state write were wrong; the user turned repeated writes down as
a workaround and asked for the cause. Three things make the plugin mute itself until its main thread has finished them: a new
instance's own start, a change of the amp's channel, and switching the effects section off. Our server renders faster than real time
with that thread busy, and never told the plugin that it renders offline. `learn/au_render_server_offline.swift` says so before it
allocates, and the plugin then finishes the change inside its own render calls: one state write, no repeats, no waits. The two-write
server is removed. The cause was reviewed independently (confirmed with corrections): with only that property changed, 20 of 20
predictions were right.
- **Not ready is not silent.** A plugin that never sounds is its own or the server's fault (`board_tk.NotReady`): a named failure in A1,
  and everywhere else a stop that writes no record and spends no rerun. Exact zeros from a plugin that was ready are the settings' own silence.
- **The recipe is sealed a third time** (`phase_board_tk_recipe_3`), after this change is on main, because it hashes the code.
- **A1 runs once more in full** (139 renders) into a record of its own. Phases B and C wait for its reading (`phase_board_tk_a1_recheck`).
- **The late check is not repeated:** every render now has a plugin instance of its own, so nothing can be left over from the one before.
- **A2 stands, by the score, and is not rendered again:** the reviewer's renders of its states on the new server score the same
  (the two test recordings within 0.00005; the song's agree as well).
- **Every start, search and route record names its recipe** by hash. A record without it, or with another, is refused, so songs run from an
  older checkout cannot be taken for ones on the new server. A2's records name none and keep reading, as made with recipe 2.
- **The first song renders its start once more** at the end of the search's first step, in the same process. A single bit of difference
  holds the other songs. That is one render more: 347 for that song, 3,863 for Phase B.

**The page shows its window and plays the guitar, 2026-12-30** (`phase_board_tk_page_rules`; zero renders; the full-flow audit's finding
TK-2). Declared after the page was, and before any letter was drawn, any card made or anything answered. The user's rules of
2026-12-26, for every such page:
- **The window.** A card says at which part of the song to compare the presets: start and end in the user's own file, and that file's
  length. It is the 10 s brd-tk-tame was fitted on. brd-tk-now's research was given a longer part that contains them (on all 11 songs),
  and that difference stays off the page.
- **Five looped clips of that part,** switched at the same place: the record, the separated guitar, the DI (the rebuilt dry guitar), the
  DI through A and through B. The last two are the level match's own final renders, which are now kept, so the clips take no render:
  the page is still 56 for 7 cards, and 32 for the 4 more.
- **Their loudness.** A and B stay as far apart as the match left them (within 0.5 dB) and get one gain. The guitar, the DI and the mean
  of A and B play at −18 LUFS, the record at the guitar's gain, all five lower together where one would peak over −3 dBFS.
- **Two more fields of an answer** in survey8: `di` (good, usable or bad, optional) and `preset_heard_before_pick`, which the page saves
  itself. Beside the read: both counted, and the share without the cards where a letter's clip was played before the pick, by the
  rule of the ticked boxes. The first question alone decides, as before.
- **No tone words** to pick from: which one is closer, and a free note.
- **Blind.** Whatever a card holds for one letter it holds for the other. A clip that is missing, silent, of another length or not the
  match's own stops the page, whichever letter it is. The cards' sealed hash now covers every clip.
- **The DI on the page is the rebuilt one as it is,** the same for both letters and the one the level match plays. The search heard it
  levelled by the song's class.

The page's steps, `key` to `read`, have to run from one checkout, and that one holds this: an older one would build the page without it.
A match, a song's record of it, or cards of the older form are refused, as are cards of another key or match. The records do not say
which code wrote them, so nothing else tells two checkouts apart. A song of the match that is interrupted starts over, and its
record counts both times: the page is 56 renders when none is.

**The page's HTML, 2026-12-30.** `python -m learn.board_tk_html` runs after `cards` and before the page is published. It puts the cards'
texts into learn/board_tk_page.html and writes `page/index.html` beside `clips/`; with `--more`, `page/index-more.html`. It renders
nothing, changes nothing else and waits for survey6 like every step of the page. The layout is the earlier pages': a card a song, its
part of the song, the five clips that loop and switch at the same place, a tie allowed. A card's answers are one document in survey8,
`di` and `preset_heard_before_pick` included. It was tried in a browser engine with made-up cards and clips only.

**How it saves, 2027-01-01.** A review found that the page could lose an answer: it wrote a whole card from one early read, kept one time
a card, and waited without a limit for a save. Now each answer has its own time (`savedAt` has the answers' shape), every save reads the
store first and the later of two answers counts, a read from the browser's cache is no read, no save waits for another, and a store that does not answer for 10 seconds is tried
again. The step prints `put_online`, the page and its 35 clips by name, because the key is in the same folder; only those go online.

Next, as it stood after the seventh amendment: the recipe's seal, A1's recheck, the first song, then the rest.

- **The entries.**
  - **brd-tk-now:** today's Tone King X output, sealed per song.
  - **brd-tk-tame:** brd-tame's steps started from brd-tk-now's preset, with no training (the user's yes, 2026-12-24).
  - **brd-tk-dial:** brd-dial's approach on Tone King X. No training before brdi-1 is read.
- **The opponent** is the current best Tone King entry: brd-tk-now at the start, the best one later.
- **The deciding read is brdtk-1** (db survey8), by ear on 7 of the 11 released songs, brd-tk-tame against brd-tk-now. Phases A
  and C are diagnostics.
- **The control table.** Each of the pack's 111 keys is in exactly one place: step 1 (44 keys; 41 dims on Rhythm, 40 on
  Lead; Morgan's is 37 to 42), step 2 (9), held with its rule (44), never (14). Step 1 mirrors Morgan's, plus the
  attenuation, HF Comp, the Rhythm attenuation bypass and the compressor's speed. One row a key is in
  [full-controls-plan.md](full-controls-plan.md#tone-king-x-every-manifest-key-111-2026-12-19).
- **The start rules.**
  - The EQ section is held on; a start with it off goes flat first.
  - Two presets are compared in one form (`sound_form`): every section on with what was off kept silent. It decides the
    start form and which songs get no card. On X's 128 factory files 127 have a start; one is refused (its cab section is
    off).
  - A preset that shifts the pitch, or plays a custom IR on a cab that is on, is refused with a named fallback.
  - The wah is off in the search and the fits and comes back with research's other effects. A wah song is noted in the
    records and the hand-back, never on the page.
  - The Lead start is the class's already measured Lead pick, made dry.
  - The mic short list is the 4 commonest factory mics a side with that cab on, plus the start's own. The list stays in the
    data folder, sealed by hash; only the number of mics left out is published.
- **The phases.**

| Phase | What | Renders, about | Runs when |
|---|---|---|---|
| C0 | Unit census; the fits' draw sealed | 0 | after this declaration's review |
| A1 | Renderer check, latency, rate (TKR) | 140, and 139 once more on the offline server | after the review and the sealed draw |
| A2 | Search check on two units and one song (TKS) | 860, and 270 more only on TKS-more (once again if that fit faults) | after A1, and any hold A1 sets is seen first |
| B | brd-tk-now on 11 songs, brd-tk-tame, brdtk-1 | 3,863 and 11 to 22 agent runs | the user's yes, 2026-12-24; the first song's check before the other 10; the page after survey6 |
| C | The other 58 fits on real recordings (TKC) | up to 15,700 | held until brdi-1 is read and the user decides; also shut in code until TKC and the channel cell stop deciding by class |

- **The tables are ordered:** the first matching cell applies, and no cell switches the product.
  - **TKR** (renderer): TKR-fault, TKR-key-stop, TKR-carry, TKR-ok. Reuse of a process is decided by the score at 0.005,
    not by dB. A1 plays the draw's first clean and first crunch unit: its true DI in, every render scored against its
    real-amp recording, and each reading is the log ratio of two such scores. TKR-carry goes back to the user with the
    measured rate before B or C. Silence is a fault only on a process's first render or a state's own render; a later silent
    trial scores as the worst.
  - **What holds A2 after A1**, beside the cell: an output gain that is not heard as asked, or a dropped control that did
    change the sound. A1 drops a control whose move leaves the score against the recording where it was; the sound can still
    have changed, and end as far from the recording as before. So each moved render is also scored against its own twin, as a
    share of the twin's score, at no extra render. A dropped control above 0.005 there holds A2 until the rule is looked at.
    It did, and the rule now reads both (`phase_board_tk_amend_4`).
  - **TKS** (search), read from the mean d over all the units fitted, each unit's class printed beside it: TKS-fault,
    TKS-works (the mean below −0.05), TKS-flat (both units inside ±0.05), TKS-more (the mean inside ±0.05, a unit outside
    it: one more unit, the draw's next whatever its class, and one re-read of all three), TKS-open (not known: the mean above
    +0.05, or a re-read that does not work, its unit having faulted twice included: undecided, to the user, no more renders).
    TKS-works with a unit that did not gain is called mixed, in the record and in any request for Phase B; the cell stands.
    When A2's song falls back to its given preset the cell stands, but Phase B is shut until its cause and fix are recorded
    and the song has run once more to the search.
    After TKS-flat or TKS-open the user's
    recorded choice stands in for TKS-works, for Phases B and C; each still needs TKR-ok or TKR-carry and its own
    go, and C brdi-1's outcome.
  - **BRDTK** (by ear): BRDTK-thin (under 6 cards differ), BRDTK-void (under 85% answered), BRDTK-above, BRDTK-below,
    BRDTK-level-newer (a share of 0.5 or more: brd-tk-tame by the tie rule, unless the user keeps brd-tk-now for the cost of
    a second plugin's route), BRDTK-level-keep.
  - **TKC** (fits): TKC-thin, TKC-none, TKC-open, TKC-labels. Centres are decided a class at a time, and only at 15 or more
    usable fits a class and channel. This, and the channel cell, still decide by class or channel; both need an amendment of
    their own before Phase C can start (`C_FIXES_OWED`).
  - **The channel** (beside, zero renders): CH-pays, CH-small, CH-open.
- **Power, stated before the read:** on 7 cards without ties, heard above needs 6. It is found 33% of the time at a true share of
  0.7, 58% at 0.8 and 85% at 0.9; with a tie on one card in five, 20%, 37% and 63%. When the two are truly equal it says "heard
  above" 6% of the time. With the 4 more cards after a "not known" (9 of 11 pooled): 41%, 69%, 93%, and 7% when equal. "Not known"
  is the likeliest result.
- **The fits' draw.** 15 units a class, each on both channels. The units are those behind brd-dial's kept labels (amp
  captures and GOAT, no BKS), less every unit that touches one of the 32 built or 11 released songs. A unit is a capture,
  whatever amp its label was made on: one row a capture, by rule, and none in both classes. The clean pool is nearly all one set
  of amp captures; the rule stays as it is, and the limit is printed beside the centres.
- **The guards are code:** every function that renders, writes a phase's record or touches the page asks the ledger on main
  first (`GUARDS`), as its first statement; each unit's tests check that (`guard_problems`). A2's one song, named by rule,
  runs in a folder of its own, so Phase B can never take its records up and no other song runs there.
- **Reruns** move the faulted records aside and delete nothing; one that was interrupted resumes.
- **While survey6 is open:** per-song results stay in hand-back files, the user gets totals only, and nothing is installed or
  published; `page_refusal` blocks the staged files, the cards and the install.
- **The code path.** Five new modules (`learn/tk_render.py`, `learn/tk_route.py`, `learn/tk_fit.py`,
  `learn/board_tk_now.py`, `learn/board_tk_page.py`) that import shared functions and edit none. No Morgan render or search
  code changes.
- **Seal order:** `phase_board_tk`, `_amend`, `_recipe`, `_fit_draw`, `_check`, `_now`, `_pre` (and `_pre_lead`), `_songs`, `_released`, `phase_board_read_brdtk-1`, its
  `_outcome`, `phase_board_tk_fit`. The user's answers are recorded as `_tks_go`, `_b_go` and `_c_go`.
- **Drift named:** true-DI rows (A2's two fits and Phase C); fits whose only consumer may be parked; a third hearing of the
  same 11 songs; groundwork that changes no board row until Phase B.

## The carrier's place, read by the phase (2026-12-30; the full-flow audit's finding R-1)

Which entry: it unblocks **brd-tame**, the product's own route. On a song whose rebuilt guitar the placement check refuses,
the product ships brd-model's preset and the search never counts. No entry, no page and no read of its own. Only the
price at the end took renders; nothing was heard. Ledger `phase_product_carrier_placement`; code `learn/carrier_placement.py`; tests
`tests/test_carrier_placement.py`.

**What was wrong.** The check refused 7 of the 84 built songs (5 of 34 crunch, 2 of 50 clean), all 7 wrongly. All 7 are
among the 59 made with the product's own net (fold 2). By three estimators that share no code with the check, their
rebuilt guitars sit within 7 samples (0.15 ms) of the true ones; the check read −4 to +12 ms.

**The cause.** `scratch_codec.envelope_lag_ms` compares level curves of 1 ms. That is too fast to be a level curve: it
follows the single swings of the wave. Drive alone does not mislead it (0 of 65 songs), nor does an amp's colour (0); drive
followed by a low cut does (18), because the filter changes which swing is the loud one. The best match then sits a swing or
more away. Slower curves are no cure: 20-ms windows refuse 24 of 64 rebuilt guitars. The slip was seen on 2026-11-23
([scratch-search-plan.md](scratch-search-plan.md), "the 1-ms envelope slips a cycle") and the check made report-only there.

**The new reading**, `carrier_placement.PHASE`: the delay at the peak of the two waves' phase-only cross-correlation, 80 to
2,000 Hz. The one place that holds it, its floor and its limit is that module.
- **Where the carrier should sit:** 52 samples ahead of the stem (`direc_check.LAG`): the plugin's latency, which the net was
  trained to take out.
- **The floor is 9:** the peak's height over the curve's rms. Right guitars read 16.8 to 25.0 on 83 built songs, other
  guitars 6.1 at most (7,485 pairs). Chosen on one half of the players, sessions or recordings it comes out at 9.2 to 10.9
  and reads the other half without an error. 12 would refuse twice as many right guitars as 9 on 565 other stems with a room
  mic, an effect or a wide preset (84 against 42).
- **The limit is 48 samples (1 ms) each way.** Right guitars sit −22 to +2 from the lead. It has to stay under the lead
  itself: the stem not rebuilt and the backing both match clearly at lag 0, 52 samples off, and 96 would let them in.
- **Refused in tests on made-up guitars:** 5 ms late and early, one bar off, another song's guitar, noise, the bare stem, the
  backing, a drift. On main 6 of 8 right guitars behind drive and a low cut were refused, and noise, the bare stem and the
  backing were accepted.
- **What it can't see:** missing notes (the activity check refuses those, unchanged) and a stretch of 0.1% or less.

**What the check writes.** carrier.json names the reading and keeps the raw delay and the peak's height (`reading`,
`delay_samples`, `peak_height`). A refusal says what was found: no clear match at any delay, or how many ms late or early.

**Which run uses which.**
- **New runs and the product:** PHASE, the default of `board_build.carrier_checks`, `board_dyn.carrier_check` and
  `product_rebuild.do_carrier`.
- **Every run sealed under the old reading** asks for it by name (`placement=carrier_placement.ENVELOPE`), so its songs
  replay as sealed: brdr-1 to brdr-4, the card check, brdt-1, brda-1, DYNC and brdd-1, brd-one's checks and both parity checks
  (brdd-1's four placement fallbacks included). A page adapter says so in its own `PLACEMENT`; a new one that extends a sealed
  adapter does not take it along.
- **Runs held to a stored carrier** (brd-dial, brd-multi, the Tone King route) read as that stored run was read: a
  carrier.json that names no reading was read by the old one. The sealed records keep their old words.
- **brd-fx's frozen files are not edited.** Their own pin refuses to run on this product code.
- **LOUDAR's carriers** (the board's real half) keep the old reading: they sit on their input's own time.

**Before and after**, the product's own function on the 84 built songs' stored stems and rebuilt guitars, zero renders:

| | Accepted | Refused for their place | Refused by the activity check | No rebuild |
|---|---|---|---|---|
| Before | 74 | 7 | 2 | 1 |
| After | 81 | 0 | 2 | 1 |

Exactly the 7 change and none is lost. The other 74 carriers are the same files, and with the old reading asked for by name
all 84 carrier.json records are main's.

**What decides.** The price of the 7 songs' searched presets against brd-model's, by the score, is measured apart from this
change. Closer or level: the user is asked to ship it. Further away: it stays unmerged. No product version carries it before
that answer.

**The price** (2026-12-30, by the score, unheard; ln against brd-model's preset, true DI, half B): −0.490 [−0.891, −0.089],
5 closer, 1 further, 1 tie; only 3 sessions and 2 players. Through the raw guitar −0.328 [−0.750, +0.093], not known. The tie
is a song whose searched preset is still refused, as too quiet: it keeps brd-model's.
So a searched preset that can't be matched in loudness was seen on 2 of the 39 built songs searched
(`reference/model-path.md` quotes it): 1 of the 32 trim-check songs (`tame_level`, above) and this one of the 7 regained.

**The release** (product 0.7.147): both halves, this check and `generate`'s plain words for a refused rebuilt guitar and every
other fallback, went out together. Each was reviewed on its own. Released 2026-12-30 on the user's yes (#770).

## brd-clear: a rebuilt guitar that holds every guitar of the stem, the stop test (declared 2026-12-30)

Code: `learn/board_clear.py` (songs, reads, outcomes, the declaration), `learn/clear_inputs.py` (the inputs) and
`learn/clear_settle.py` (the runs). Ledger `board`: `phase_board_clear_rank` (R1), `_twog` (R2), `_record` (R3), each equal to
`board_clear.declaration`. Written before any render or score of it. All on the branch `ml/brd-clear`; one PR at the end, with
the result.

**The gate.**
1. *Board entry:* `brd-clear`, brd-tame's route with a rebuild net that returns every guitar the stem holds. This is the one small
   stop test before that entry is built. It makes no preset for the board and can end the route.
2. *Product change:* if it leads to a net, the rebuilt guitar changes, so every searched preset moves. If not, nothing.
3. *Cheapest:* stored real sessions; no made songs, no separation, no training. First stop at 336 renders at most, about 8,700 in
   all, cap 9,000.
4. *Next:* every result has a row below. A no closes the route, and the next entry is picked elsewhere.
5. *End to end:* not yet. It reads by the score, with true guitars: a named drift signal. The board is reached later, by the page
   `brdh-1`.

**The idea.** The search is fed two things made from one separated stem: the target, and the guitar rebuilt from it. When a second
guitar is left in the stem, both hold it. On made songs a true guitar alone against such a stem was worse than today's
(+0.265 [+0.102, +0.428]). So the two inputs should hold the same guitars, and the ceiling of that is the arm `TWOG`: the
product's own search played through the dry recordings of every guitar in the stem.

**How often it matters** (counted on 103 multitrack songs, recorded here since that audio is no longer on disk). The share of
10-second windows that hold another guitar is 0.570 by song: 0.084 in parts that offer a guitar-alone window elsewhere, 0.486 in
parts that offer none. By band: 0.651, 0.106, 0.545. With 10% tolerance the first is 0.567. On the 36 songs with known levels
(recording levels, against the target): any other guitar 0.683; −12 dB or louder 0.676; −9 dB 0.658; −5 dB 0.597; −3 dB 0.524;
0 dB 0.394.

**The steps.**

| Step | What runs | Renders | Its stop |
|---|---|---|---|
| R1 | 7 presets no search chose, on 15 real-session songs (12 with a second guitar that has its own dry recording, 3 with one guitar), through today's rebuilt guitar, the true guitar and the dry sum. The number is how wrongly each guitar orders the presets | 309, cap 336 | On the 12 the dry sum is decided worse than today's guitar |
| R2 | One stored search repeated as the control, then `TWOG` on the 15 against the board's stored product search (searched 2026-12-06, trimmed 2026-12-15) | about 5,200, cap 5,500 | The mean at or above 0: R3 runs `ONEG-T` only |
| R3 | Made songs like records: `ONEG-T` (the second guitar removed perfectly, the true guitar) on 5, `TWOG` on 4, against their stored product search | about 3,000, cap 3,100 | None; read beside R2 |

**What decides.** The 90% t interval over **session means**, and their mean: 10 sessions in R2, 7 of them with a second guitar,
4 in each arm of R3. Four pairs of songs are the same recordings with the target and the second guitar swapped, so songs are not
independent. By song is printed beside and never decides. The finals are the trimmed ones, scored through the true guitar on the
half of the window no search saw.

| Outcome (the first that holds) | When | Then |
|---|---|---|
| `CLE-fault` | A control failed, an input is wrong, a song of R1 or R2 has no complete record, or a timing check failed on a song that was not left out | Stop; no numbers are read |
| `CLE-end` | R1: on the 12 the interval is above 0 | The test ends. The matched net is not pursued |
| `CLE-design` | R2: the interval is below 0, and the mean stays below 0 with any one session left out | Two checks, then the training question with its size |
| `CLE-unknown` | R2: the mean is below 0, anything less than the row above; or the two readings after a refused search give different rows | Not known. Size, interval and the sessions needed are reported; no training is asked for |
| `CLE-no` | R2: the mean is at or above 0 | The matched net is not pursued |

| Flag | When | What it does |
|---|---|---|
| `hurts` | On the 12 the interval is above 0 | Blocks the training question |
| `rests-on-7` | `CLE-design`, and the mean on the 8 songs with a loud second guitar is at or above 0 | Blocks the training question |
| `record-differs` | R3's `TWOG` mean has the other sign than R2's | Blocks it only when R3's interval is wholly above 0 |
| `remover-open` | Not `CLE-design`, and `ONEG-T` is closer than the record search with its interval below 0 | One more test is asked for, before any tool is built |

A flag whose step did not run prints "not read". A full cap pauses the run and is reported; it is not a fault.

**When the product refuses a search.** On built songs its own route did so for 2 of 39, so the rule is fixed before any score.
- *In R2* it is no fault. The song is named and counted, and D is read twice: without it, and with what the product would ship in
  its place, the settings model's preset. That preset's score through the same true guitar, on the same half, is stored for all 15
  songs. The outcome is the row both readings give, `CLE-unknown` when they differ. A flag that blocks the training question is up
  when either reading raises it. A refusal that only a wrong input can bring about stays `CLE-fault`.
- *In R3* a refused search or a fault leaves that arm unread, in a list of its own. R2's outcome stands. While R3's `TWOG` is
  unread the training question is not asked.

**What it can't settle.**
- Whether real records behave like these real sessions or like the made songs. Only a page can.
- Small effects: at 10 sessions an effect of −0.20 is found with power 0.75 when session means spread by 0.25, and 0.47 at 0.37.
- No single song: each arm is one draw of the search. Every song was read before, so this is a ceiling, not a fresh confirmation.
- The dry sum leans slightly towards `TWOG`: its target is exactly the guitar the preset is scored through, and it takes one
  levelling step fewer than the product gives a rebuilt guitar. A training target would have to take the same form.
- The dry sum does not keep the stem's sign on 3 songs and its exact timing on 8 (5 to 37 samples). With a made-up amp that moved
  R1 by 0.0002 and R2 by about 0.002, so the sums are not rebuilt. If the result lands near a boundary, that is mended first.
- In R3 the two guitars of `5979ba307dfb` are levelled by different rules: about 0.01 on that arm's mean.

**The proof before the first render** (zero renders, `clear_settle port`): the ranking error computed by this code on the 5 songs
the full-flow audit read equals the audit's stored table, 40 cells within 1e-15.

### The result: CLE-unknown (2026-12-30, `phase_board_clear_outcome_audited`; audited: CONFIRMED WITH CORRECTIONS)

"Not known: letting the search play through every real guitar in the song came out about 3% closer on 14 songs, anywhere from 12% closer to 7% further, and level once the one song the product refused is counted, so there is no case for training that net now." (the audit's sentence)

By the score, through the true guitar, on the half of the window no search saw; nobody has listened to it. Below 0 is closer.
The interval is the 90% t interval over session means. The board does not change, and no training is asked for.

| Reading | Songs (sessions) | Mean [90%] | Sessions closer |
|---|---|---|---|
| R2, first: the refused song left out | 14 (9) | −0.032 [−0.127, +0.064] | 5 of 9 |
| R2, second: the settings model's preset in its place | 15 (10) | +0.007 [−0.103, +0.118] | 5 of 10 |
| R2, the songs with a second guitar | 12 (7) | −0.070 [−0.182, +0.042] | 5 of 7 |
| R3, `ONEG-T` against the stored product search | 5 (4) | −0.178 [−0.409, +0.053] | 3 of 4 |
| R3, `TWOG` against the stored product search | 4 (4) | −0.023 [−0.171, +0.125] | 2 of 4 |

- **Why `CLE-unknown`.** The product's route refused one `TWOG` search: its trimmed preset could not reach the settings model's
  level. So R2 was read twice, as declared. The first reading is below 0 but undecided, the second is above 0. They fall in
  different rows. No value of the refused song could have given `CLE-design`.
- **What is ruled out** (one-sided 95%, by the score): a pooled gain above about 12% by the first reading, 10% by the second. On
  the songs with a second guitar, only a gain above about 17%. A small gain stays open.
- **R1 let the test go on, and did not carry over.** The dry sum ordered the fixed presets better than today's rebuilt guitar:
  −0.021 [−0.039, −0.004], 6 of 7 sessions. The search did not show it. A ranking test with fixed presets should not decide a
  route alone.
- **Renders:** 309 + 5,160 + 2,970 = 8,439 of 9,000. No crash, no fault, one refused search.

**The audit's five corrections** (they change the wording and the rows beside, not the outcome):

1. The flag `record-differs` is up in the sealed outcome, and it is not a finding. By the first reading the signs agree (−0.032 and
   −0.023); only the second (+0.007) raises it. The declared rule lets either reading raise a flag that blocks the training
   question, and this one blocks only when R3's interval is wholly above 0, which it is not. No real disagreement is shown.
2. The trim-back's cost is one song, not a property of the new arm. Printed: +0.070 [−0.049, +0.189] for the arm and +0.020
   [−0.019, +0.059] for the opponent, on different songs (14 against 15). Without one song, which has one guitar: +0.007 [−0.016,
   +0.029] and +0.006 [−0.028, +0.041]. Paired on the same 14 songs: +0.058 [−0.036, +0.152]; without that song +0.011 [−0.028,
   +0.049].
3. R3's opponent pays for its trim too, and the read does not print it: +0.086 [−0.031, +0.203] on `ONEG-T`'s songs and +0.111
   [+0.031, +0.190] on `TWOG`'s, against +0.082 and +0.090 for the new arms.
4. The session means spread less than the declaration assumed: 0.154 (0.191 in the second reading), not 0.25 or 0.37. At that
   spread the power is 0.55 for an effect of −0.10, 0.85 for −0.15 and 0.97 for −0.20 (second reading 0.45, 0.74, 0.92). 80% is
   reached at about −0.14 (−0.165).
5. R1's read does not say which presets it dropped: 3 of 105. Dropping them was declared, and the numbers stand.

**What it doesn't show.**
- Not that the design fails or is level with today's. Not that it helps songs with a second guitar. Not that the trim hurts the new
  arm. Not that records differ from built songs. Nothing about one song, about released records, or about how it sounds.
- It is a ceiling with true recordings; a trained net would give less. The songs were read before, and four pairs share recordings
  (handled by session). The opponent was picked as best partly on these songs. One search is one draw.
- `ONEG-T`'s guitar was removed perfectly, so its lean does not say that a real remover pays.

**The sums' sign and timing** (named above as a limit) are not mended: the result is not near enough a boundary. Mended sums moved
the first reading by about +0.0002 in the auditor's own test (after the run, with recorded real amps, not the plugin). That is
about 150 times too small to change the row.

**Two faults of the product, found here and not mended** (built songs, by the score):
- The trim-back's level repair has no loss limit (`learn/board_tame.py`, lines 442 to 453): it puts a control back to regain
  loudness, whatever that costs. Here that is about 0.05 on R2's trimmed mean.
- The level condition is a hard 1 dB limit, then a full fallback (`learn/board_tame_run.py`, lines 336 to 343). A near miss throws
  the whole search away. Here that is the 0.039 between the two readings.

**Faults of the test's own code, left as they ran** (none changes the outcome):
- `learn/clear_settle.py`: the trim costs are printed on different sets of songs, and R3's opponent cost is not printed
  (corrections 2 and 3).
- `learn/board_clear.py`, `flags`: `record-differs` goes up on either reading, beyond the declared sentence (correction 1).
- `learn/clear_inputs.py`, the dry sum: it ignores the stem's sign and the target's measured delay (about 0.0002, above).
- `learn/board_clear.py`, `POWER_AT`: the assumed spreads are wider than the observed one (correction 4).

**What it leaves open** (no choice is made here). A net that returns every guitar is less promising. Removing the second guitar from
the stem is still open, weakly supported: 4 sessions, undecided. This test is not extended without a new entry behind it.

## brd-lone: a target that holds only the song's own guitar, the first listening page (declared 2027-01-01)

Code: `learn/lone_hear.py`; ledger `board` `phase_board_lone_hear`, equal to `lone_hear.declaration`. Written and pushed before the
first separation. Zero renders, no download, no training.

**The gate.**
1. *Board entry:* `brd-lone`, today's product search with one change at the front. The separated guitar is cleaned by one fixed chain so
   that it holds only the song's own guitar, and the dry guitar is rebuilt from that. This page makes no preset; it unblocks the entry
   or ends it.
2. *Product change:* where the chain takes something out, the search gets another target and another dry guitar, so the preset changes.
3. *Cheapest:* one page of 6 songs, 16 separations, at most 6 rebuilds.
4. *Next:* one cell for every result, below.
5. *End to end:* not yet. The deciding read is the later page `brdlo-1`, presets by ear against the record, with brd-tame as the opponent
   (the user keeps today's product). Drift, named: this page plays separated guitars, which is one part of the route. It is a stop
   before spending and never a result for the entry.

**The chain**, the same on every song, its numbers fixed before anything ran:
1. *The middle of the stereo picture.* What leaves is the loudness of today's stem less that of the middle stem. Under 0.7 dB, today's
   stem stays. From 0.7 to under 3 dB, the middle stem is taken. From 3 dB, today's stem stays, since the song's own guitar may sit at the
   side. The 0.7 is the largest level the middle stem took from a dry one-guitar mix, on 27 stored built mixes.
2. *The acoustic mask.* Mega-53 finds an electric and an acoustic guitar in the mix. Step 1's stem is multiplied by E / (E + A); Mega-53's own
   audio is never used. When step 1 kept today's stem and the mask takes out less than 0.7 dB, the chain kept today's.

**The page `brdlo-0`.** Hotel California, Still Got the Blues, How Long, Back In Black, Long Road Out of Eden and Wonderful Tonight, 10
seconds each, the windows of the stored product runs. Each card plays the record and today's separated guitar by name. Under hidden letters
it plays the chain's result, the middle stem (or the two sides), a hidden repeat of today's, and on 3 songs the user's Moises file (a
development aid that no entry sees). Each letter asks "Which should the preset copy? This one / today's / no difference", with one
tick: "the song's guitar is thinner, duller or missing". Last come today's rebuilt dry guitar and the chain's, in a hidden order: cleaner /
same / worse. It is shown only after the Tone King page is answered.

**How a song counts**, for the chain's clip alone: *preferred* is "this one" without the tick; *wrong or damaged* is the tick, whatever was
chosen; *not better* is the rest, and a song where the chain kept today's.

| Cell (the first that applies) | When | Then |
|---|---|---|
| `LON-fault` | A card, a clip or an answer is missing | Nothing is read; it is mended first |
| `LON-loose` | The hidden repeat of today's is called "this one" on 2 or more songs | No go and no stop; back to the user |
| `LON-go` | The chain is preferred on 3 or more of the 6, and wrong or damaged on at most 1 | The songs and the frozen chain, then the ask for the searches |
| `LON-tool-missing` | Not that, and Moises is "this one" on 2 or 3 of its 3 songs | The target matters and our tool is missing: the user chooses between two lead / rhythm models and a plan for a trained separator |
| `LON-stop` | Not that, and Moises is "this one" on 0 or 1 of its 3 songs | Cleaning the target ends; the better rebuilt dry guitar is next |

**What it can't tell.** The chain can't tell a stereo room from a second guitar. Where the song's own guitar sits at the side and another in the
middle, it keeps the wrong one whenever less than 3 dB leaves. The mask may dull the guitar: a check on two one-guitar windows, by octave, is
reported beside the page and stops nothing.
