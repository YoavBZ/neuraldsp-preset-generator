# neuraldsp-preset-generator

A Claude Code plugin that generates, matches, and edits **Neural DSP** amp-sim preset
files (`.xml`, binary) — for personal interoperability with your own licensed
copy of the plugin.

Describe a song and a guitar role, supply a reference recording to match, or point
at a preset and describe a change in plain English.

> **You need your own copy of the plugin.** No Neural DSP code, audio, impulse
> responses, or factory presets are included here — see [NOTICE.md](NOTICE.md).
> The repo ships one example preset that this project generated
> (`samples/Example_Clean_PR12.xml`) and six CC BY 4.0 guitar riffs for the
> audition page (`samples/riffs/`); everything else you'd want as a template comes
> from your own library.

Production packs target **Morgan Amps Suite X** (pack `morgan`) and **Tone King
Imperial MKII X** (pack `toneking_x`), the X editions, since 0.7.131. The original Tone
King's pack (`toneking`) is kept as a retired record: its files still read, nothing
renders them. Match runs on Morgan only, until Tone King X is measured.
Both production packs have verified writable Audio Unit mappings, ranges, selector tables,
tone guidance, and composable recipes. Both Neural DSP preset encodings are
handled. Other plugins are supported by adding a pack — see [Packs](#packs).

## Requirements

- **Python 3.10 or later** on your `PATH` as `python` — the skills call it to read
  and write presets. Check with `python --version`. Reading, writing and editing
  presets needs **nothing else**: those tools are standard library only, on
  purpose.
- **The `analysis` extra** — only for measuring audio, which is everything the
  `match` skill does and the measurement step of `generate`. That is
  `numpy`, `scipy`, `soundfile` and `pyloudnorm`. From a clone,
  `pip install -e '.[analysis]'`; from an installed plugin there is no checkout
  to install from, so run any audio command once and it will print the exact
  `pip install` line for the interpreter that needs it.
- **Your own licensed copy** of the Neural DSP plugin. Nothing here works without
  at least one preset from it, and no plugin content ships in this repo.

## Audio matching on other Macs

`generate`'s audio matching (an audio file of the song sets a clean or crunch Morgan preset) needs its trained networks
and one Python environment on your Mac. Its data is not in the plugin: it comes from a GitHub release of this repository,
published separately, plus the upstream separator weights and PyPI packages. `scripts/songfile_setup.py` installs them:
`status` says whether your Mac can run it, `plan` lists every file with its source, size and licence (about 472 MB in
all), and `install` takes that list's hash, so nothing downloads before you have read it. It needs Apple Silicon, macOS
14 or later, Morgan Amps Suite X 1.0.0 exactly, the Xcode Command Line Tools and CPython 3.14 (kept installed: the
environment links to it). The `generate` skill asks before the first download. See
[songfile-setup.md](reference/songfile-setup.md) for the full list, the measured sizes and times, and the licences.

## Install

As a plugin, from this repo's own marketplace:

```
/plugin marketplace add YoavBZ/neuraldsp-preset-generator
/plugin install neuraldsp-preset-generator@yoavbz-tone-tools
```

Or from a clone, which is also the way to develop it:

```bash
git clone https://github.com/YoavBZ/neuraldsp-preset-generator
claude --plugin-dir ./neuraldsp-preset-generator
```

Installed as a plugin, your preset library and generated catalogs default to
`~/ndsp-presets` — outside the plugin directory, which Claude Code replaces on
every update. Nothing to configure. To keep them somewhere else, set:

```bash
export NDSP_PRESET_DATA=/path/you/control
```

See [Where your data lives](#where-your-data-lives). `show.py` reports the data
root and the rule that chose it, and `build_observed.py` warns when it is about
to write a catalog somewhere that will be wiped.

Then:

```
/neuraldsp-preset-generator:generate  Hotel California, clean rhythm
/neuraldsp-preset-generator:match     my-preset.xml  reference-guitar.wav  its-di.wav
/neuraldsp-preset-generator:edit      my-preset.xml  more reverb, tighter low end
```

You don't have to use the slash commands — just describing what you want
("give me a jangly rhythm tone for Morgan") triggers the right skill.

## The three skills

- **`generate`** — name a song, artist, or sound and the skill researches how the
  tone was recorded (measuring supplied audio when present), or give it an audio file
  of the song and it does audio matching (the song's audio sets the controls); either
  way it builds the whole preset: amp and channel, amp knobs, input gain, pedals, cab
  and mics, EQ and the effects the song needs. It starts from a factory preset, not to
  pick the closest one but as the place the controls begin, then sets what research
  documents, and puts the result where the plugin will find it. Audio matching in
  `generate` builds a new preset from the song; the `match` skill adjusts a preset you
  already have.
  - **Where a Morgan preset starts.** From a factory preset the plugin installs (or
    the shipped template if that preset isn't installed), picked by how much gain the
    part has: clean, crunch, or driven for a heavier part. It is made dry first (the
    pack's `dry/<amp>` recipe turns off reverb, delay, tremolo, doubler, the noise gate
    and the amp's spring reverb, and resets transpose), then the research adds back
    only what it documents for that part. A crunch start is then set to the centre of
    the trusted training data for that amp's crunch parts, which one listener preferred
    to the factory crunch preset on all 11 crunch comparisons
    ([ladder-ear-results.md](docs/ladder-ear-results.md)). These starting presets were chosen and
    checked by measurement: the clean ones held up on reserved recordings, the crunch
    ones only weakly, and the driven ones on two of the three amps (AC20's only on
    development recordings) ([clean](docs/clean-baseline-results.md),
    [crunch](docs/crunch-baseline-results.md), [driven](docs/driven-baseline-results.md)).
    By ear, one listener chose the starting preset `generate` now prefers on 17 of 21
    development parts (in-sample: the presets were chosen partly on these parts)
    ([listening](docs/starting-preset-listening-results.md)).
  - **Two starting points when the gain is unsure.** How much gain a part has is the
    step most often wrong from a song: before this was fixed, 10 of 22 clean development
    parts went to crunch or heavier, mostly by following the song's genre or band. It now decides from what documents the
    part, and when the part isn't clean, or the class is a guess, it installs the
    amp's neighbouring starting point beside the preset (for example "… (clean
    start)"), so you can try both. On the parts it was tuned on (in-sample), that routes
    better, and the better of the two had no clean-against-crunch cost on any part, if
    you pick it by ear
    ([routing](docs/generate-routing-results.md),
    [re-check](docs/generate-routing-recheck-results.md)).
  - **Tone King** clean and crunch parts start the same way, from a factory preset on
    the Rhythm channel made dry (`dry/toneking`), measured on the original Tone King; the
    crunch one rests on thin evidence ([Tone King](docs/toneking-baseline-results.md)). A heavier Tone King
    part needs one of your own presets.
  - **Audio matching: given an audio file of the song** (a clean or crunch Morgan part
    since 0.7.132; crunch takes the rebuild route since 0.7.133), the song itself sets the controls, on the machine that
    holds the trained model's data and its environments; elsewhere research does, as
    above. The part gets a guitar rebuilt from the song's separated guitar and a search
    of every dry setting against the song through it, starting from the trained model's preset (about 6 to 7 minutes); only the
    rebuilt guitar's levelling differs by class. Since 0.7.140 the search's settings are then put back toward the
    model's preset wherever that costs under 0.05 by the score, and the output gain is set last (no cost shown by the
    score on the built songs, not heard; clean keeps, crunch keeps narrowly; on crunch about half the presets are likely
    to sound different from before: by the score, 7 of 13 built crunch songs moved by more than 0.1). On clean, one listener heard that closer
    to the song than the model's own preset on 16 of 19 real-amp clean songs, level on the
    other 3, never the other way (self-mixed real sessions, not released mixes; the
    rebuild net the product runs was heard on 8 of them: 5 closer, 3 level). On crunch,
    narrowly: closer on 8 of 13 built crunch songs, level on 3, the other way on 2 (share
    0.73 [0.54, 0.92] at 90%; 11 of the 13 on one player's DIs, 3 sessions; 5 of 18 fell back
    to the model's preset, 4 of them through a check that has since been corrected). On
    those songs the product's own run is equal by the score to the heard presets (5 of 13
    exact, 10 of 13 the same sound by a null check, not heard). On both classes the noise
    gate is the model's (on crunch it scores closer or equal where it acts; not heard). Any stop of the route gives the model's preset, and
    the output says which route made it. If audio matching itself stops, research
    answers. Since 0.7.149 it stops and says why in four cases where it used to give a
    preset anyway: there is almost no guitar in the 10 s it reads; the song file has
    changed since its work folder was made; a finished song is run again in that folder
    without the part or start it was made with; or a test render comes out silent. It also
    stops on a preset value the plugin can't hold, and on a Python environment set up for
    another version of this plugin; neither is known to have happened. A part at the very
    start or end of a file now works. Not covered by that evidence: its own choice of window, a wrong class,
    research's effects, released songs, and your own guitar through it
    ([model-path.md](reference/model-path.md)).
  - **Give it a time** where the guitar plays clearly. Without one it can't find the
    part in a full mix (it can't listen), so it asks rather than guessing.
  - **Given a song,** it offers to put four candidates on a local listening page
    beside the song, including the plain dry starting preset (and the neighbouring one
    when the part isn't clean, its class is a guess, or you're unsure), and refines the one you pick. It asks first; you can skip it. The page plays
    shipped guitar riffs, not the song's part, so listen for tone, not notes.
  - Heavy metal and high-gain tones are out of scope: a heavier part still starts from
    the driven preset, but it isn't what the project is tuned for.
- **`match`** — supply reference audio, a DI of that performance and a starting
  preset; the skill measures the recording, calculates what can be inverted,
  searches the remaining controls, and presents a measured shortlist before
  writing. Without a DI it measures and describes the recording and keeps the
  starting preset: no search without one has been shown to beat it.
- **`edit`** — point at an existing preset, describe the change in plain
  English, get a new preset back. The input is never overwritten.

All three preview their changes before writing:

```
4 change(s) against Example_Clean_PR12.xml:
  name                  Example Clean PR12  ->  Hotel California Lead
  selectedAmp           PR12  ->  SW50R
  sw50rAmp/sw50rVolume  27.4%  ->  62%
  delay/delayTime       420 ms  ->  480 ms
```

## Layout

```
.claude-plugin/  — plugin manifest
skills/          — generate/, match/ and edit/, the three entry points
reference/       — shared detail, loaded on demand (spec format, cab/IRs,
                   selectors/timing, installing)
scripts/         — the plugin's own tools. show.py (inspect), apply_spec.py
                   (write), fingerprint.py + compare_audio.py (measure a
                   recording, and what a preset would have to change to match
                   it), match_preset.py (match a recording with a preset, and
                   say what not to believe about it), render_paired_reference.py,
                   export_match_audition.py + build_rab_audition.py +
                   log_blind_verdict.py (blind auditions of a match),
                   audition.py + build_di_library.py (hear a shortlist through a
                   guitar riff beside the song), probe.py and probe_state.py
                   (discover selectors), bootstrap_pack.py (support a new
                   plugin), build_observed.py (optional taste anchors),
                   arrangement.py (where a song's arrangement prior goes, and
                   checking one).
                   Maintainer tools: audit_manifest.py (re-check every declared
                   fact against the plugin), measure_eq_basis.py and
                   measure_drive_curve.py (measure a pack's controls),
                   benchmark_match.py (recover random parameter vectors to check
                   the pipeline beats its baselines), au_render.swift +
                   spectrum_diff.py (measure what a control does),
                   au_silence_check.swift, and the Swift sources the renderer
                   compiles (au_probe.swift, au_render_server.swift,
                   au_render_server_match.swift for match on Morgan, and
                   au_render_server_offline.swift for Tone King X on the
                   listening page)
research/        — the experiments behind docs/: benchmarks, kill tests,
                   listening tests, validation data, the shortlist measurement.
                   Not part of the installed plugin's workflow; each script is
                   run directly and named in the doc it produced
packs/           — one directory per Neural DSP plugin (see below)
format/          — NDSP binary parser + writer (lossless) + value translation
analysis/        — measure audio into a comparable fingerprint, plus a synthetic
                   amp chain to measure against (optional extra, never needed to
                   read or write a preset)
match/           — turn a measured sound into preset parameters: the Renderer
                   protocol, the synthetic backend, the conditional search space
                   built from a manifest, the inversions that calculate what does
                   not need searching for, the search that spends a render budget
                   on the rest and then tries every live control, a sqlite3 store so no render is
                   paid for twice, a self-contained HTML report, and the
                   benchmark that decides whether any of it beat the baselines.
                   Building the space, writing a spec and reading the store need
                   no dependencies; rendering, fitting and searching need the
                   analysis extra
samples/         — the bundled example preset, and riffs/ (six CC BY 4.0 guitar DI
                   riffs the audition page plays presets through; see NOTICE.md)
tests/           — round-trip, mutation, translation, cab, pack-contract,
                   record-encoding, audit, recipe, path, CLI and
                   plugin-metadata tests, plus audio-analysis, synthetic-chain,
                   renderer, search-space, inversion, search, store, report,
                   benchmark and bare-clone tests
docs/            — the project's record: ROADMAP.md (the living plan), each
                   experiment's declared plan and results, research reports in
                   research/, and closed experiments' outputs in data/.
                   docs/DOCS-INDEX.md is the index
```

## Packs

A **pack** is everything the tool knows about one Neural DSP plugin:

```
packs/<id>/
  manifest.json   committed — the contract: every parameter's kind, and
                  whatever else has been established for it — unit, declared
                  range, selector members, EQ band centres, UI name. A pack
                  carries what was measured, not a full set
  recipes.json    committed — composable tone recipes, one layer at a time
                  (Morgan 40, Tone King 39)
  tone.md         committed — amps, intent -> recipe table, tone vocabulary
  observed.json   git-ignored, optional — what values YOUR presets use
  templates/      git-ignored — your own presets
  learned-tones.md  git-ignored — what past runs learned, including your
                    corrections. Read before generating, appended after.
```

The last three live under the **data root**, not in the plugin directory, so a
plugin update can't take them with it.

The distinction that matters: **`manifest.json` says what is *legal*;
`observed.json` says what is *typical*.** The first is a shared, hand-curated
fact table with no plugin content in it. The second is generated from your
library, echoes absolute IR paths, and stays local.

Because the manifest ships, `show.py` and `apply_spec.py` work on a fresh clone
with **no build step**.

Presets identify their plugin in their first bytes (`morgan`), so the right pack
is selected automatically for any preset you point at.

### Recipes are composable, and the translation is tested

A preset is built by stacking layers — amp + compressor + drive + EQ + cab +
delay + reverb + output staging — then adapting the values to the song:

```bash
python scripts/apply_spec.py --template samples/Example_Clean_PR12.xml \
  --recipe amp/sw50r-singing-lead --recipe eq/lead-focus \
  --recipe delay/classic-lead --recipe reverb/large-lead \
  --bpm 96 --name "Singing Lead" --out lead.xml --dry-run
```

The EQ is per-amp, so EQ recipes are written against `{amp}EQ` and resolved to
whichever amp the stack selects — get that wrong and the EQ silently does
nothing, which is why it's done in code rather than by hand. Delay recipes carry
a note division rather than a fixed time, so `--bpm 96` turns a quarter note into
625 ms with no sync selector involved.

Recipe values use the same kinds, names, and units as the pack manifest.
The recipe tests for both production packs assert that every key exists and
every value survives translation, so a stale name, invalid selector, read-only
field, or out-of-range setting fails the suite.

Tone King X recipes use its own sections' keys and can be stacked the same
way:

```bash
python scripts/apply_spec.py --template ~/…/ToneKingXTemplate.xml \
  --pack toneking_x --recipe amp/lead-crunch \
  --recipe cab/balanced-57-ribbon --recipe delay/mono-quarter \
  --recipe reverb/lead-space --recipe output/unity \
  --name "Focused Lead" --out focused-lead.xml --dry-run
```

### Adding a pack for another plugin

You need one preset from that plugin — the writer clones, it never synthesises.
Then:

```bash
python scripts/bootstrap_pack.py --preset ~/…/SomePreset.xml \
  --display-name "Archetype Gojira"
```

It reads the plugin's own name out of the file, drafts a manifest covering every
parameter, and prints what it *couldn't* work out. That last part is the point:

- **Ranges cannot be inferred.** One preset shows one value, which says nothing
  about limits. They are left undeclared — meaning unchecked — until you add them.
- **Selector members cannot be inferred** either, because the plugin never
  displays the stored integer. `scripts/probe.py` is how you find those.
- **Kinds are guessed** from key names and are marked `needs_review`. A wrong
  kind writes a wrong value, so `apply_spec.py` warns every time it writes one
  through — the warning goes away when you confirm the kind and drop the flag.

The draft is immediately loadable, so `show.py` and `apply_spec.py` work against
it right away — correct it against the plugin's UI as you go, and drop
`"draft": true` when you trust it. The format layer is plugin-agnostic; only the
pack is per-plugin.

## Value convention

The human value depends on the manifest kind:

- **Rotation knobs** are **percent of rotation, 0–100** (noon = 50), stored as
  `0.0–1.0`.
- **Fraction controls** use their normalized value directly, `0.0–1.0`.
- **Metered controls** (gate, EQ, cutoffs, delay/reverb times, tempo, transpose,
  cab pans) use their **native unit** (dB / Hz / ms / s / BPM / semitones / pan).
  **`pan` is signed and its scale differs per pack** — Morgan and Tone King X store
  −50..50 and Tone King −1..1, while both *display* a position out of 50. Read the manifest.
- **Switches** are `true`/`false`, or the plugin's own label where the pack
  declares one (`"Active"`, `"Off"`); **selectors** take a member name
  (`"PR12"`, `"Ribbon 121"`) or an integer.

Every parameter's `kind` and `unit` live in `packs/<id>/manifest.json`.
The full table, with what to write for each kind, is in
[reference/preset-spec.md](reference/preset-spec.md).

## Musical timing without the sync selector

A "dotted eighth delay" is just arithmetic, so it doesn't need the plugin's
sync-note selector:

```python
from packs.timing import note_ms
note_ms(120, "1/8 dotted")   # 375.0  ms  -> write to delay/delayTime
```

Both sync-note tables are declared in the manifest and can be set by name
(`"1/8D"`), so the selector is available when you do want host-tempo sync. They
are ordered by note *duration* rather than grouped by kind, and delay's table
and tremolo's are offset by two — which is exactly why they are measured and
written down rather than guessed.

Two selectors still have no member names: `leftRoomMicType` and
`rightRoomMicType`. The plugin publishes no labels for them and has no control
for them anywhere in its UI, so there is nothing to read. Writing them works,
with a warning, but there is no reason to.

`scripts/au_probe.swift` reads whatever the plugin does publish, directly. For
anything it cannot, `scripts/probe.py` inverts the problem: it writes disposable
presets **named after the value they carry**, so the plugin's own preset browser
labels them. See
[reference/selectors-and-timing.md](reference/selectors-and-timing.md).

## Where your data lives

Two different things, in two different places:

- **Code and committed data** ship with the plugin: the pack manifests, the
  recipes, the bundled example preset. Located from the code itself, never from
  an environment variable.
- **Your preset library and anything generated from it** live under a *data
  root*, resolved in this order:

  1. `--data-dir`, on the two scripts that read or write it (`show.py`,
     `build_observed.py`)
  2. `$NDSP_PRESET_DATA`
  3. `$CLAUDE_PLUGIN_DATA`, when the host sets it
  4. `~/ndsp-presets` — the default when running from an installed plugin
  5. the repo root — correct when working in a clone

Your presets go in `<data root>/packs/<pack>/templates/`, and generated catalogs
in `<data root>/packs/<pack>/observed.json`. Neither is ever committed.

`show.py` prints the data root it resolved **and which of those rules chose it**,
so "no learned notes yet" can be told apart from "this looked in the wrong
place". Rule 4 exists because rule 3 cannot be relied on: `$CLAUDE_PLUGIN_DATA`
is not always set, and the chain used to fall through to the plugin's own
directory — which an update replaces, so a library written there was silently
lost and read back as empty.

## Optional: taste anchors from your own library

```bash
mkdir -p "$NDSP_PRESET_DATA/packs/morgan/templates"
cp ~/Library/Audio/Presets/Neural\ DSP/Morgan*/User/*.xml \
   "$NDSP_PRESET_DATA/packs/morgan/templates/"
python scripts/build_observed.py
```

This writes `observed.json` per pack, which `show.py` folds in as advisory "what
does this knob usually sit at" context. Nothing requires it. Presets are routed
to the right pack by the plugin name in their own first bytes, so a mixed library
sorts itself out.

## Optional: measure a recording

The preset tools never listen to anything — they go from a description to a
recipe stack to preset bytes, and nothing in that path can tell whether the
result got closer to the record. `analysis/` is the beginning of closing that
loop: it measures audio into a **fingerprint**, so two sounds can be compared as
numbers instead of adjectives.

```bash
pip install -e '.[analysis]'
python scripts/fingerprint.py song-excerpt.wav --regime mix --text
python scripts/compare_audio.py song-excerpt.wav my-render.wav
```

The comparison prints a per-band difference — what the candidate would have to
change to match the target — plus named distances for timbre, dynamics,
ambience, level, harmonic character and stereo width (the default profile
reports harmonic character but gives it no weight: measured on one note, it
did no better than chance at picking the setting between two performances). It reports what it could
*not* measure just as plainly: a fingerprint of a chord says it found no
sustained note to judge distortion from, and a match against a full mix says the
guitar was never isolated.

Nothing above this is affected. `show.py` and `apply_spec.py` still run on a bare
clone with no dependencies at all, and a test enforces it.

## Optional: match a recording

With `[match]` as well, and a DI (ideally of the very performance a recording
captured), a search becomes possible: given the recording, the DI and a preset to
start from, `match_preset.py` measures the
reference, calculates what can be calculated, searches the rest, and writes a spec
plus a report.

```bash
pip install -e '.[analysis,match]'
python scripts/match_preset.py \
  --template samples/Example_Clean_PR12.xml \
  --reference song-excerpt.wav --reference-mode mix \
  --probe-di performance-di.wav --renderer swift \
  --out-dir runs/match-001
```

With a DI it tries every live control (0.7.146): after the search over the controls that
matter most, each switch the other way, each microphone, and each remaining knob. It
works out how many renders that takes, prints the number and the minutes at the speed it
measured, and says of every control it did not try why not. With a DI, a small
`--budget` is refused with the number needed; `--passes off` gives the old search, at 300
renders. It takes about 6 to 9 minutes with a 4 s DI, against 3 to 4 for the old search.

When the recording is a reamp of that very DI, the calculation before the search is meant to set a
tremolo only if the recording has one that your starting preset's own sound lacks (0.7.148). Before,
it often took the rhythm of the playing for a tremolo; now that is rare. The search can still switch
on a faint one. The price: it misses most real tremolos, even some very strong ones, so expect to
switch one on yourself. And if your starting preset has a tremolo, it is switched off when the
recording does not show it, even if the recording has another one of its own. If you know the part
has one, look at the finished preset, and switch it on there if it is missing. For any other
recording the tremolo is left as the starting preset has it.

For such a reamp, add `--reference-mode paired_di --loss-profile paired-v3`, as the match skill
does. The search's score then no longer compares the pulse of the level, which on played parts is
mostly the playing (0.7.148). A real tremolo can still get lost in the search. A stem or a mix with
a DI keeps the old score, which still counts the pulse of the playing.

None of this is shown to end closer. On 12 known Morgan X presets, by our own score and with nobody
listening, this version was not shown closer or further than 0.7.146: some presets ended closer, as
many further, and a cost on average is not ruled out
([the read](docs/tone-matching-plan.md#12u-the-searchs-score-without-the-playings-pulse)). Nor was
0.7.146, the first to try every control, shown closer than the search before it
([its read](docs/tone-matching-plan.md#12s-every-live-control-tried-07146)).

Without a DI it refuses and says to keep the template: on 43 recordings per amp,
no search or calculation without a DI was shown to end closer to the recording
than the starting preset as it is ([the measurements](docs/tone-matching-plan.md)).
Those figures came from a score since retired as a measure of closeness; [a re-check
with its replacement](docs/no-di-rule-under-the-judge-results.md) was inconclusive,
so they are unconfirmed.

It writes `match-1.json` — a spec `apply_spec.py` turns into a preset — plus a
self-contained `report.html` and compact `summary.json`. Its scores are the
search's own objective, retired as a measure of closeness
([measuring-closeness.md](docs/measuring-closeness.md)); a blind listen decides
which candidate is closer. The match skill reads the summary, shows the shortlist and
dry-run change list, and waits for approval before writing.

`--renderer swift` drives the installed Audio Unit on macOS. It reports the exact
plugin version and whether its renders repeat: on Morgan they do, bit for bit, because
every render gets a new plugin instance (0.7.145). If the plugin itself fails, the match
stops and says so.
`--renderer synthetic` works without the plugin, but its numbers describe a Python
approximation of the topology rather than Neural DSP's processing. M5's real-plugin
measurements and caveats are in [the implementation plan](docs/tone-matching-plan.md#12d-what-m5-built-and-what-the-plugin-said-about-m1-m4).

## Fewer permission prompts

The skills run `scripts/show.py` and `scripts/apply_spec.py` through Bash, so
Claude asks before each run. The plugin deliberately does **not** pre-approve
Bash for itself — a plugin granting itself shell access is worth avoiding. If you
want fewer prompts, opt in yourself in `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": ["Bash(python *scripts/show.py *)"]
  }
}
```

`show.py` only reads. Leaving `apply_spec.py` to prompt is the point: that's the
one that writes a file.

## How it works

The `.xml` extension is a lie — the file is binary, with no public spec. Rather
than synthesize one, the writer **clones a known-good preset and mutates only
the values of parameters it already contains**, preserving every wrapper byte.
For a text value it recomputes the one length byte the plugin validates; for a
binary one it re-encodes in place at a fixed width. That's why round-trip
fidelity is tested byte-for-byte, and why a template is always required.

All three Morgan amp modules (AC20 / PR12 / SW50R) exist in every preset file,
so the top-level `selectedAmp` key can reach any amp from any template.

## Tests

```bash
pip install -e ".[dev]"                  # the preset tools
pip install -e ".[dev,analysis]"         # and the audio measurement
pip install -e ".[dev,analysis,match]"   # and the synthetic renderer
python -m pytest
```

`match` resolves to `analysis` today, so the second line is already enough to run
everything. `host` adds `pedalboard`, used only by the parked brd-fx
research (`learn/board_fx_build.py`) and never by CI.

Passes on a bare clone against the bundled example preset: the IR-stripping
check synthesises the preset it needs rather than requiring one of yours. The
audio tests skip without the `analysis` extra and synthesise every signal they
measure; the only committed audio is the six audition riffs in `samples/riffs/`. CI runs both installs, and one test
asserts that the preset tools still import and run with numpy made unavailable.

```bash
claude plugin validate ./.claude-plugin/plugin.json --strict   # manifest + skills
claude plugin validate ./.claude-plugin/marketplace.json --strict
```

Point it at `plugin.json` explicitly: with a `marketplace.json` present, a bare
`.` resolves to the marketplace manifest and the skills go unchecked.

## License and scope

MIT — see [LICENSE](LICENSE) — except `samples/riffs/`, which is CC BY 4.0 (its
attribution is in [NOTICE.md](NOTICE.md)). Read NOTICE.md for scope, what is
deliberately excluded, and format credits.

Not affiliated with, endorsed by, or supported by Neural DSP.
