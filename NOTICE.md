# NOTICE

This project exists for **personal interoperability** with Neural DSP plugins —
production packs currently target **Morgan Amps Suite** and **Tone King Imperial
MKII**, and any other plugin can be supported by adding a pack. It lets someone
who has legitimately purchased a plugin generate and edit preset files (`.xml`)
for their own copy.

## What is and isn't included here

- **No Neural DSP code, audio, or impulse responses.** Nothing from the plugin
  binary or its sample content is in this repository.
- **No factory presets.** The plugin's own presets are git-ignored and are not
  redistributed.
- **No third-party presets.** Presets from other authors are git-ignored — they
  routinely embed absolute IR paths from their creator's machine and reference
  commercial IR packs.
- **Six guitar riffs are included** in `samples/riffs/`, for hearing presets on the
  audition page. They are not MIT-licensed. `chords` and `chords-mid` come from
  *EGFxSet: Electric guitar tones processed through real effects of distortion,
  modulation, delay and reverb*, by Hegel Pedroza, Gerardo Meza and Iran R. Roman
  (Zenodo record 7044411, https://zenodo.org/records/7044411,
  doi:10.5281/zenodo.7044411), licensed CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Changes: single notes of its Clean
  set (middle pickup) were retuned by up to 15 cents, denoised above 3 kHz, faded,
  assembled into strummed chords and level-adjusted. The other four come from
  *Guitar-TECHS: An Electric
  Guitar Dataset Covering Techniques, Musical Excerpts, Chords and Scales Using a
  Diverse Array of Hardware*, by Hegel Emmanuel Pedroza Villalobos, Termeh Taheri,
  Wallace Abreu, Ryan Corey and Iran R. Roman (Zenodo record 14963133,
  https://zenodo.org/records/14963133; ICASSP 2025,
  doi:10.1109/ICASSP49660.2025.10887996), licensed CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Changes: excerpts of its part-P1
  direct-input recordings were cut, joined, faded and level-adjusted by
  `research/build_riffs.py`, which made all six; `samples/riffs/riffs.json` records
  the sources.
- **One example preset is included**: `samples/Example_Clean_PR12.xml`, generated
  by this project. Because the writer is template-based (it clones a preset and
  mutates values rather than synthesizing bytes from scratch), that file
  necessarily carries the plugin's file structure: ~87% of its bytes are
  parameter key names and format markers that are identical in every Morgan
  preset. The tone settings are this project's own.
- **The observed-value catalog** (`packs/<id>/observed.json`) is derived from
  whichever presets you supply, so it is git-ignored too — build your own with
  `python scripts/build_observed.py`.
- **The pack manifest** (`packs/<id>/manifest.json`) *is* committed. It contains
  only parameter names, kinds, units, ranges and selector labels — the factual
  description needed to read and write presets for a licensed copy. It carries
  no Neural DSP code, audio, impulse responses, preset content, or values taken
  from factory presets.
- **The data for audio matching is not in this repository.** `generate`'s audio matching
  (`scripts/model_preset.py`) runs on a Mac that holds its data under `~/ndsp-presets`.
  `scripts/songfile_setup.py` puts it there, only after showing every file, its source,
  size, sha256 and licence and getting the user's yes
  ([reference/songfile-setup.md](reference/songfile-setup.md)). What it downloads:
  - **This project's networks** (the guitar-rebuild network C′, fold 2, and the two seeds
    of the settings model), in the `songfile-data-1` release asset. They are licensed
    under Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0,
    https://creativecommons.org/licenses/by-nc/4.0/), with credit to this project,
    neuraldsp-preset-generator. The licence line each carries: "CC BY-NC 4.0
    (https://creativecommons.org/licenses/by-nc/4.0/), neuraldsp-preset-generator; trained
    for educational, non-commercial use on non-commercial sources; takedown on request".
    They were trained partly on renders of a licensed copy of Neural DSP's plugin and
    partly on audio released for educational, non-commercial use. They carry no plugin
    code, audio or impulse responses. If you hold rights in any training audio and want the networks changed
    or withdrawn, open an issue: it will be honoured.
  - **This project's records** in the same asset (names, numbers and hashes; a smoothed
    average spectrum, not audio), MIT.
  - **X-LANCE's separator code**, a subset of ModistAndrew/xlance-msr at 7f55df1f, MIT
    (LICENSE, (c) 2025 Yongyi Zang), with its system card, in the same asset.
  - **X-LANCE's guitar weights** (`gtr_mss.pth`), fetched from Hugging Face
    (chenxie95/xlance-msr-ckpt at revision c275b1fd) and never redistributed by this
    project: MIT per its model card; fine-tuned from BS-RoFormer-SW, which states no
    licence; trained on MoisesDB and RawStems, per its system card.
  - **Four stock guitar recordings** (`songfile-stock-di-1`), CC BY 4.0
    (https://creativecommons.org/licenses/by/4.0/):
    - `line.flac`, `line-mid.flac` and `chords-high.flac`: Guitar-TECHS (Pedroza
      Villalobos, Taheri, Abreu, Corey and Roman; Zenodo record 14963133); P1
      direct-input excerpts cut, joined, faded and level-adjusted.
    - `chords.flac`: EGFxSet (Pedroza, Meza and Roman; Zenodo record 7044411); Clean-set
      single notes retuned, denoised above 3 kHz, faded and assembled into chords.
    - `samples/riffs/riffs.json` records their sources. Their per-amp numbers (`s-table.json`)
      are this project's own (MIT).
  - **No factory preset values.** `menu-S.json` is derived on the user's own Mac from
    their own Morgan Amps Suite X factory presets; the shipped table it is built from
    holds key order and switch or zero overrides only, no factory knob value.
  - **Python packages** from PyPI, each pinned with its sha256 in
    `scripts/songfile-requirements.txt`, under their own licences.
  - **Requirements:** Apple Silicon, macOS 14 or later, Morgan Amps Suite X 1.0.0
    exactly, the Xcode Command Line Tools (`swiftc` builds the render server), and
    CPython 3.14, which setup builds the environment from and which must stay installed.
- **One development tool is credited here, not included:** MuScriptor, by Kyutai and
  Mirelo (code MIT; weights CC BY-NC 4.0, gated), is used only as a development
  yardstick for the note rebuild's transcriber (`docs/note-transcriber-plan.md`).
  None of its code, weights or output is in this repository or in the product, and
  it is never shipped.

## Format documentation

The binary format is undocumented. What is described here was determined by
inspecting preset files, for the sole purpose of reading and writing presets for
a licensed copy of the plugin.

**Credit:** the meaning of the format's marker bytes was learned from the notes
in [vian21/toneparse](https://github.com/vian21/toneparse). All code in this
repository is original — no code is taken from that project, which carries no
license of its own. The acknowledgement is for factual insight into the file
layout, not for reused source.

This project is not affiliated with, endorsed by, or supported by Neural DSP.
"Morgan", "Morgan Amps Suite", "Tone King", "Tone King Imperial MKII", and
"Neural DSP" are the trademarks of their
respective owners and are used here only to describe what the tool interoperates
with.

If you are Neural DSP and would like this project changed or taken down, please
open an issue — it will be honoured.
