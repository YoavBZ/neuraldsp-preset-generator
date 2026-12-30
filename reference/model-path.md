# Audio matching: a preset from the song itself

`generate` either researches a song by name, or does audio matching from an audio file of the song. Given an audio
file and a clean or crunch Morgan part, `generate` sets the controls from the song's audio **by default** (since
0.7.132; crunch takes the rebuild route since 0.7.133), on the machine that holds the model's data. Research
still gives the part's class, its span and its effects. Elsewhere, and for a heavier part or Tone King, research sets
the controls (`generate`'s steps 2 to 5).

The script picks the route by the part's class: the board's current best preset for each (`ROUTES` in
`scripts/model_preset.py`, the same table as `learn/product_rebuild.py`):

- **Both classes take the rebuild route.** The trained model's preset first, then a dry guitar rebuilt from the
  song's separated guitar, and a search of every dry setting against the song's guitar through it, starting from the
  model's preset. Only the rebuilt guitar's levelling differs by class (`LEVELLING`):
  - **Clean** (brd-rebuild): levelled by the average-guitar rule. Heard best on real-amp clean songs (below).
  - **Crunch** (brd-dyn): levelled by loudness only, with no average-guitar re-EQ. Heard best, narrowly, on built
    crunch songs (below).

Any stop of the rebuild route gives the trained model's preset, and the script says why. If the script stops before
writing, its last lines give the reason: do what they ask once. If that is not possible or does not fix it, answer by
research (steps 2 to 5) and tell the user why audio matching did not run. Either way the user gets one preset.

## What it needs

- An audio file of the song (WAV, FLAC, AIFF, Ogg or MP3; for an .m4a or .aac file the script prints the command that
  converts it), and the part's class (clean or crunch), from step 2's research.
  - The model knows these two classes only.
  - For a heavier part, or when the class is a guess, say so. A wrong class changes both the answer and the amp pick,
    and that is unmeasured.
- **The part's span** in the song's audio file, start and end in seconds, at least 10 s long (more gives the script windows to
  compare; a shorter section the user names is fine at 10 s or more, also at the song's very start or end): the
  section the user names, else the song's main guitar part from step 2's research (its time from synced lyrics,
  timestamped tabs or the song's structure, kept a second or two inside the section's edges).
- **Morgan only (Morgan Amps Suite X), not Tone King.** It writes onto X's own factory starts, in X's layout, and
  renders on X.
- The model's data and its environment under `~/ndsp-presets`: on another Apple Silicon Mac, setup puts them there
  ([songfile-setup.md](songfile-setup.md): about 472 MB, only after the user's yes to the list `plan` shows); on the
  machine the model was built on, its own environments (msst-venv, the torch venv and the main `.venv`). Without
  them the script refuses and names setup, and the research path is the answer. It is also the answer when a model-path
  stage itself stops and what its message asks for does not fix it.
  - Once setup's environment is ready, the script uses it for every stage. Otherwise, from the installed plugin, set
    `NDSP_MAIN_PY` to the repository's `.venv/bin/python` (an installed copy has no `.venv`); the other two are found
    under `~/ndsp-presets/tools`.
  - The model's input level comes from its training inputs when they are on the machine, else from the sealed record
    `model-input-lufs.json` beside the adopted model (written once with `learn.product_path record-input-lufs` from
    stored answers that computed it; since 0.7.130). With neither, the script stops at the answers step and says so.

## The steps

1. Research the part as in steps 1 and 2, for the class and the effects.
2. Run the script. **It takes about 6 to 7 minutes** (the search renders about 255 times; measured end to end on
   clean, the crunch search alone about 4 min; since 0.7.140 the trim-back adds 34–74 renders, 42–99 s measured,
   about 40 s to 1.5 min): run it in the background (preferred), else with the Bash tool's timeout at 10
   minutes, and tell the user it may take about 6 to 7 minutes. A timeout stops the script but can leave its search
   running; wait for that to end before any rerun, or the rerun's own search fails and falls back to the model's
   preset.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/model_preset.py" --song SONG.mp3 --cls clean \
  --part PART_START PART_END --part-from "the user" --work WORK_DIR --out OUT_DIR/model.xml --name "NAME"
```

   - **Always pass the part with `--part`.** `--part-from` says who named it: `"the user"` or `"research"`. The model
     reads one 10-s window. The script takes the most typical one inside the part (1-s steps, clear of the track's first
     and last 2 s), among the windows where the guitar holds steady throughout and sits within 12 dB of the mix. If
     none qualifies it falls back to the steady ones, then to all, and says so. If the part or the file is so short that
     every window comes within those 2 s, it reads the one farthest from the track's ends and says so: tell the user
     that a fade or an ending there can color the preset. Without `--part` it searches the whole song, which may land on
     a part the user didn't mean. `--start` forces a window without choosing; use it only when the user names an exact
     moment, or a section shorter than 10 s (start it there). Say which window was read and how it was chosen.
   - **Which signal is separated** (`--version`): both channels by default. Only the separator reads the version; the
     model's mix, also its gain reference, stays the full mix of both channels. Use the default unless the user picked
     a version by ear. The score below comes from built stereo test mixes with a known guitar (200 from 7 bands, 71
     with the guitar centred; and 60 of them rebuilt with other guitars hard left and right; 2026-11-15). Those mixes
     pan mono parts, so they cannot show what a version does to a real lead's stereo reverb, echo and width, and no
     listener has compared these versions on real songs yet.
     - `xlst_mdxc` separates the stereo pair, then keeps its centre with a phantom-centre model (MDX23C, on the CPU).
       For a single centred guitar it is the best by the score: +10.9 dB over the default (90% interval +8.7 to
       +12.3), +5.3 dB with other guitars hard left and right, and the model's read improves too. It is worse for a
       part doubled left and right (−2.9 dB), and it removes a guitar panned off centre (−15 dB there), so use it only
       for a single part in the centre. It strips the sides hardest, the lead's own stereo reverb and echo included,
       which the delay reader may then no longer hear. Always pass `--part`: without it the selector runs it on the
       whole song. On a mono file it should change little (unmeasured). With everything on the CPU, the separate stage
       took 2.5 min for a 28-s part (2026-11-15).
     - `stem_L` or `stem_R`, the guitar's own channel, for a part on one side: +7.2 dB by the score.
     - `stem_C` keeps only what is the same in both channels before separating. One listener picked it as their best
       version on 5 of 7 songs (by ear, 2026-11-14), still hearing leaks. By the score it is undecided for a centred
       guitar (−1.8 dB, interval −5.8 to +1.6), and the model's read of it is worse. It also drops the lead's own
       stereo reverb, echo and width, and the model never trained on such a masked stem. `stem_S` (the side) is for
       listening tests.
   - Use a folder under the data root for `WORK_DIR` (`~/ndsp-presets/auditions/<song>/model`).
   - It separates the guitar, takes the model's settings on each of the three amps and renders them through two stock
     guitar recordings (12 renders). It picks the amp whose renders sound closest to the song's guitar, sets the output
     so the preset plays at the factory start's loudness, and writes the result onto that amp's factory starting
     preset.
   - **The route** (`--route`): `auto` by default (the rebuild route on both classes). `model` forces the model's
     preset on either class (say so). `rebuild` asks for the rebuild route. The rebuild route runs only on the default
     `--version stem` (the one heard) and without the delay reader; otherwise the preset is the model's. A crunch work
     folder from 0.7.132 holds no route record, so 0.7.133 runs the crunch route there. A route record made with the
     other class's levelling is not used: the script warns and writes the model's preset, with the line
     `Route: the model (fallback: the search's record is not readable, or is another route's; use a new --work to run
     the route)`.
   - **The printed `Route:` line** says which route made the preset: `Route: rebuild and search (clean)` or
     `(crunch)`, or `Route: the model (fallback: <reason>)` (asked for with `--route model`, the rebuild
     stage or the search stopped, the rebuilt guitar could not be used and why, another `--version`, and so on).
     Always tell the user this line, with what it says to do, if anything. On the 84 built songs the rebuilt guitar
     can't be used on 3: on 2 it sounds for too little of the window, on 1 there is no rebuild. On released songs expect
     it more often; another part of the song may still work. After the search a fallback is rare: on 2 of 39 built songs
     checked the searched preset could not be matched in loudness.
   - **An older work folder** keeps the verdict it got. If the older check refused its rebuilt guitar for its place in
     time, the script prints a `Note:` line. That check was wrong on all 7 built songs it refused for that, so offer to
     run the song again in a new `--work`.
   - **The output gain on the rebuild route** (since 0.7.139; since 0.7.140 the last of the trim-back's steps, below)
     is set the same way as the model's preset: so the preset plays at the factory start's loudness on the class's
     two stock guitar recordings (4 renders, on the trimmed preset). Only the output gain changes. The plugin's ±24 dB
     limit can stop it short. A clamp within the model's own shortfall plus 1 dB ships, and is printed: the `Route:`
     line ends `; output gain clamped at +24.0 dB, +N dB short` and the `Output gain:` line says the same. Tell the
     user the preset plays N dB quieter than intended and to raise the monitor for that song. At the bottom (−24 dB)
     the line ends `; output gain clamped at -24.0 dB, N dB too loud`: the preset plays N dB louder than intended, so
     tell the user to lower the monitor. A clamp beyond that allowance never ships: it goes back to the trim-back's
     level repair, then, if still short, to the model's preset (the `tame_level` fallback, below). route.json's
     `output_gain` records the gain before and after and the shortfall. A silent or failed level render stops the
     search stage (the preset is then the model's, "the search stopped"). Rerunning the same command reuses the
     search and redoes all the trim-back's steps (34–74 renders). A route record made before 0.7.139 holds none: its
     preset keeps the model's output gain, and the script prints a `Note:` line saying so; use a new `--work` to get
     the level.
   - **The trim-back on the rebuild route** (since 0.7.140, both classes; brd-tame): after the search, each setting
     it moved is put back toward the model's preset (to the model's value, or to a value the search passed on its
     way) as long as the match to the song stays within 0.05 by the score. The output gain is then set as above, always
     last, on the trimmed preset. The preset must reach the stock recordings' loudness within 1 dB of the model's own
     shortfall. If it does not, the trim-back gets one more pass that puts back what made it quiet. If it still does
     not, the preset is the model's: `Route: the model (fallback: the searched preset could not be matched in loudness
     to the model's preset with the output gain)`. The trim-back has two more fallbacks, both giving the model's preset:
     the search's steps could not be retraced, or the searched preset did not score the same when rendered again. On
     the built songs the trim-back showed no cost by the score (not heard): clean keeps; crunch keeps, narrowly. On crunch the trimmed preset is likely to sound
     different from the untrimmed one on about half the songs (by the score, 7 of 13 built crunch songs moved by more
     than 0.1), and is no worse on average by the score. A route record made before 0.7.140 holds no trim-back: the script
     prints a `Note:` line saying so. Use a new `--work` to get it.
   - **Almost no guitar in the window** (the separated guitar under −50 dBFS): the script stops before it makes a
     preset, whether the window came from `--part`, `--start` or the whole song. Ask the user for a part where the
     guitar plays clearly and run it in a new `--work`; with none, answer by research. If the message says that the song
     file is almost silent there, ask for a louder part or a louder copy of the song. A folder made before this check
     (0.7.149) keeps its preset, with a `Warning:` line: that preset was read from an almost empty stem.
   - **A silent test render.** Exact silence stops the run at the render stage, with no preset written. Run the same
     command again once: it redoes only the renders and what follows them. If it stops again, answer by research and
     tell the user why. An almost silent render, or a silent one in a folder made before this stop (0.7.149), still
     gives a preset, with a `Warning:` line that names the amp: run the song again in a new `--work`, and tell the user
     if the warning stays.
   - **The noise gate** on the rebuild route (`GATE_FROM`) is the model's on both classes. On clean the search's gate
     never acted on the 10-s window it was heard on, and a live guitar has rests. On crunch the model's gate is closer
     or equal by the score on the 3 built crunch songs where the gate acts, and makes no difference on the other 10
     (not heard; the heard crunch presets carried the search's own gate). As with any preset, if the gate cuts note
     tails on the user's guitar, lower its threshold.
   - **The canary.** Each work folder first renders one fixed canary (the shipped example preset, dry, through the
     shipped chord riff; 2 renders) and records its sha256 and the plugin version in `WORK_DIR/canary.json`, so a
     change in the renderer can be traced. It runs once per folder: a later rerun in the same folder keeps the first
     record. If it differs from the release's on the same plugin, a `Warning:` line says so: the preset is still made,
     and the user should know. Installing or checking the setup's files again doesn't change it.
     `WORK_DIR/run.json` logs the route and each stage's seconds.
   - **A stopped run resumes with the same command** (add `--force` if it already wrote `--out`). A finished stage is
     not run again. A stopped search starts its own stage again from the beginning, because its record is written only
     at its end (about 4 minutes). If the search stops, the script still writes the model's preset and names the stop.
   - **A work folder answers only the song file and the part it was made with.** If the file has changed since, or
     `--part` is dropped, the script stops and asks for a new `--work`. A folder from before the script kept the file's
     hash (`WORK_DIR/asked.json`, 0.7.149) can't tell that its file has changed.
     `--write-only` doesn't check whether the song or the part changed: it writes what the folder holds.
   - **The delay reader, only when asked for:** add `--delay-reader` to this command. It is the real-song test's third
     arm, a candidate, never a default. Give research's delay mix and feedback as `--delay-mix` and `--delay-feedback`
     (0 to 1, both or neither). Without them it uses 0.30 each, a default the user has yet to confirm. When it hears a
     delay, it switches it on at the time it read. When it hears none, the delay is left to step 3. It doesn't read the
     echo's tone (ping-pong, tape drive, width, low and high cut). Its figures were measured with those drawn at
     random, so they don't assume the factory start's.
3. **Add the effects from research** (reverb, delay, modulation, doubler) with `apply_spec.py`, as in step 5:
   - use `--template OUT_DIR/model.xml`, a spec of those effects only, and `--strip-irs`;
   - keep the dry run first.
   - if the delay reader switched the delay on, keep its on, sync, time, mix and feedback out of the spec. Set the echo's
     tone (ping-pong, tape drive, width, low and high cut) from research where it describes it (darker repeats, tape,
     mono or ping-pong), else leave the factory start's. Say which you set.
   - Don't change the input gain, amp, EQ, pedals, gate, mics or output: those are the model's. The amp's own spring
     reverb counts as an effect (the model was rendered with it at 0), so research may turn it up.
4. Install and report as in step 6. Say:
   - the `Route:` line: which route set the controls, and why when it fell back;
   - the amp it picked, and the window it read with how it was chosen and the version separated (the script's window
     line, fallback included);
   - the output change;
   - every `Warning:`, `warning:`, `Note:` and `note:` line the script printed, in plain words. Two are easy to miss:
     the cab's stereo switch to check after loading the preset, and a canary that differs from the release's;
   - with the delay reader, its line: on or off, the time, and where the mix and feedback came from;
   - the limits below.

## What is known, and the limits

- **The clean route (brd-rebuild), by ear.** On 19 real-amp clean songs (self-mixed real sessions with their true DIs,
  9 bands, 13 sessions; not released mixes) one listener heard it closer to the song than the model's preset on 16,
  level on 3, and the model's on none: share 0.921 [0.847, 0.996] (brda-1, audited). On built clean songs it was also
  heard above (7 / 0 / 2). Its rebuild net, the one the product runs, was read on only 8 of those 19 songs: 5 closer,
  3 level, none the other way (share 0.81).
- **The product reproduces it, by the score.** On those 8 songs the product's own run gave presets equal by the score
  to the heard ones (PCR-within: every song within 0.0035 in ln J0), but none byte for byte: on 6 the differences do
  not sound on the 10-s card, and 2 are different presets equal by the score that nobody has heard. A renderer change
  as small as 1e-8 moves the search's draw, so on another Mac expect the same method, equal by the score, not the
  heard presets.
- **What the clean evidence does not cover:** the script's own window choice (the board read declared windows),
  research's class (the board used the true class), research's effects, released mixes, your own guitar through the
  preset, and its level (the heard cards were levelled). The presets are extreme: most set an EQ band at ±12 dB, many
  switch the compressor on, and some move the input 8 dB or more.
- **The crunch route (brd-dyn), by ear, narrowly.** On the 13 built crunch songs where its route ran, one listener heard
  it closer to the song than the model's preset on 8, level on 3, and the model's on 2: share 0.73 [0.54, 0.92] at 90%
  (brdd-1, audited). 5 of 18 songs fell back to the model's preset (4 by the older check of the rebuilt guitar's place,
  since corrected; their searched presets are unheard); counted as ties, 0.67 [0.53, 0.81]. The score
  agreed (ln −0.179 [−0.308, −0.050]). Not shown beyond that page: by backing session (not known), on fresh DI files
  (4 / 1 / 2, not known), outside the DI files that chose the loudness-only step (not known); 11 of the 13 are one
  player's DIs, over 3 sessions. These are built songs, not released mixes, and the window, class, effects, level
  and your own guitar are not covered, as for clean.
- **The product reproduces it, by the score.** On those 13 songs the product's own run gave presets equal by the
  score to the heard ones (PCR-within, audited: mean ln J0 +0.001 [−0.007, +0.010], the largest one song 0.054): 5 of
  13 exact, 10 of 13 the same sound by the null rule (not heard; one by a 0.4 dB margin), and 3 different presets equal
  by the score that nobody has heard. With the older check of the rebuilt guitar's place its 5 fallback
  songs fell back as on the board, to the model's settings exactly; 4 of them now reach the search.
  A renderer difference as small as 1e-8 moves the search's draw, so on another Mac expect the same method, equal by
  the score, not the heard presets.
- **The crunch presets are extreme:** an EQ band at its limit on 10 of 13, the compressor on in 11, the input moved 8
  dB or more in 4.
- **A wrong class.** A crunch part classed clean gets the clean levelling: on built crunch songs that was heard level
  with the model's preset. A clean part classed crunch gets the loudness-only levelling, not shown on clean songs: on
  another rebuild net it leaned worse by the score (+0.24 [−0.03, +0.50]).
- **The model's preset on crunch (brd-model),** now only the fallback: by the score on built crunch songs it leans ahead
  of research's preset, undecided (ln −0.191 [−0.429, +0.047], 5 of 8 songs); one listener leaned the same way
  (4 / 1 / 1). Not decided by ear or by the score.

### The trained model's own read

- **What it was read on:** reamped and stock-DI sets of clean and crunch parts (the ML session's reads), not real
  songs. By the score the model reads level with the one it replaced. By the score the amp pick beats always-SW50R on
  one set and is worse on none (F81). By ear it was heard closer than the model's own amp pick (F83), and undecided
  against always-SW50R. The output matching closed the loudness gap (F84), and a short listening page showed no bias (5 of 12 heard quieter, 1 louder; p 0.22).
  - The pick was also read by the score on the separated guitar of those sets, the input this path uses, and holds
    there (F90). It has not yet been read by ear on real songs.
- **The delay reader** (only with `--delay-reader`), on synthetic songs:
  - it caught about a quarter of audible delays;
  - about 6 in 10 of the delays it switched on were real when half the songs had one, and 3 in 10 when a quarter had;
  - its time was within 10% only about half the time, and that figure is optimistic.
  - On real songs more false echoes are expected (F89).
- **Loud peaks.** At the matched loudness about 2 in 3 presets peak over 0 dBFS, as the plugin renders in floating
  point. Tell the user to lower the output a little if their host clips.
- **Effects** stay the research's: the model was trained with them off.
- **What the model sets:** the input gain, the amp, both mics, the EQ, the pedals and the gate. The rest of the cab
  (room mics, pan, phase) stays the factory start's.
- **Sparse parts:** a clean part with rests of half a second or more can fail the steadiness check, so the window may
  move to a denser passage of the part, or fall back as above.
- Every guitar there played at one input level. A much louder or quieter guitar drives the amp differently.

Where it comes from: `learn/product_path.py` (the model's stages) and `learn/product_rebuild.py` (the rebuild
route), the ML session's single copies of the validated steps;
[full-controls-plan.md](../docs/full-controls-plan.md), "The model path";
[board-plan.md](../docs/board-plan.md), "The clean route".
