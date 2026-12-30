# Setting up audio matching on another Mac

`generate`'s audio matching ([model-path.md](model-path.md)) needs its data and one Python environment on the Mac it
runs on. `scripts/songfile_setup.py` puts them under the data root (`~/ndsp-presets`, or the root `--data-dir` names).
It is standard library only, and it downloads nothing until the user has read the list and accepted its hash.

## The four commands

- **`status`**: can this Mac run audio matching, and is it set up? It exits 0 when it is ready, 2 when the Mac is supported
  but not set up, and 1 when it is not supported, with the reasons. Add `--json` for a record.
- **`plan`**: prints every file it would download or write, with its source, size, sha256 and licence, then the
  packages, the interpreter it would build from, the total download and a plan hash. It downloads nothing.
- **`install --accept <hash>`**: installs exactly the list `plan` printed. A changed list, source or interpreter gives
  a new hash, and install refuses the old one. Every download is sha256-checked and resumes where it stopped. A file
  with a wrong hash is moved aside under `songfile-setup/aside/`, never deleted, and nothing from that step is put in
  place. Setup never overwrites a file that exists with other content.
- **`verify`**: hashes everything again, checks the environment's package versions and renders a fixed canary
  (2 renders). Add `--no-canary` to skip the renders.

Agents ask the user before the first download, showing `plan`'s files, sources and sizes. `--source` and
`--upstream-source` point setup at local copies of the release assets and the upstream file. `--python` names the
CPython 3.14 to build from.

## What it downloads

| What | Size | Source |
|---|---|---|
| `songfile-data-1.tar.gz`: this project's networks (C′ fold 2, 39.2 MB; the settings model's two seeds, 4.3 MB each, and their run records), its sealed records, a smoothed average spectrum, and the subset of X-LANCE's code that the separate stage reads | 44,454,854 B | this repository's GitHub release `songfile-data-1` |
| `songfile-stock-di-1.tar.gz`: four stock guitar recordings (CC BY 4.0) and their per-amp numbers | 2,802,281 B | this repository's GitHub release `songfile-stock-di-1` |
| `gtr_mss.pth`: X-LANCE's guitar separator weights | 204,409,973 B | Hugging Face, chenxie95/xlance-msr-ckpt at revision c275b1fd, fetched from upstream |
| 41 Python packages (torch 2.14.0, numpy 2.5.1, scipy 1.18.0 and the rest), each pinned with its sha256 in `scripts/songfile-requirements.txt` | about 220,669,213 B | PyPI |

That is about 472 MB of downloads. Setup also writes two files on the Mac itself:
- `menu-S.json`, built from the user's own Morgan Amps Suite X factory presets and the shipped override table, and
  checked against its sealed sha256;
- the stock list (`a1/plan.json`), with that Mac's paths.

The two release assets are published separately from the plugin, as a GitHub release of this repository. If a
download stops (the release is not reachable, a hash is wrong), `install` says why and puts nothing from that step in
place.

The environment is `tools/product-venv` under the data root. Once its marker `songfile-ready.json` is written,
`model_preset.py` uses it for every stage. The marker holds the lock's sha256: if a plugin update changes the lock,
`model_preset.py` stops and names setup, and `plan` then `install` bring the environment up to date.

## Measured on the development Mac

These numbers come from one run of the whole sequence (`plan`, `install` and `verify`) on the development Mac, from an
empty home folder with only the tracked plugin files (2026-12-12, at 0.7.136, commit 8246a12a; U5):
- **Download:** about 472 MB in the list. In this run the two release assets (47 MB) were read from a local copy, as
  there was no release yet; `gtr_mss.pth` (204 MB, Hugging Face) and the packages (221 MB, PyPI) came over the
  network.
- **Install:** 51 s.
- **Disk:** 1.8 GB in all:
  - the data root, 1.41 GB: the environment 1.12 GB, the separator weights 0.20 GB, the data 0.05 GB, and setup's kept
    downloads 0.05 GB;
  - pip's cache, 0.22 GB;
  - the render server's build cache, 0.15 GB.
- **Verify:** 56 s with the canary, peak memory 1.49 GB.
- **A song, at 0.7.136:** about 4.5 min (270 s clean, 256 s crunch), largest process 1.22 GB. Since then the route
  has two more steps after the search: the output level (0.7.139) and brd-tame's trim-back (0.7.140), 34–74 more
  renders and 42–99 s measured on the development Mac, so a song now takes about 6 to 7 minutes.
- **Presets, at 0.7.136:** on one clean and one crunch song, the run wrote presets byte for byte equal to the
  development Mac's own, and every stage's hash was equal too. That check ran on the route before the output level and
  the trim-back, so its presets are not what a run writes today. At 0.7.141 one clean song was checked again the same
  way, from a fresh home folder against a run on the development Mac (PR #719 records the result).

A slower network makes the download longer.

## What a Mac needs

- **Apple Silicon** and **macOS 14 or later.** The environment's torch wheel exists only for arm64 macOS 14.
- **Morgan Amps Suite X 1.0.0, exactly.** The render recipe is sealed on 1.0.0. On another X version, `status` says
  so and `install` refuses before any download. A new X version needs a new release of this path, checked again
  against the sealed presets.
- **The Xcode Command Line Tools**, installed with Apple's `xcode-select` tool (`status` prints the command). Their
  `swiftc` builds the render server; `/usr/bin/swiftc` alone is a stand-in, and `status` does not count it.
- **CPython 3.14 (arm64)**, from Homebrew, pyenv, uv or python.org. Setup builds the environment from it.
  - The environment links to it, so keep it installed. If it is removed, the environment's python no longer runs:
    `status` reports the install as not ready, and `install` must run again.
  - It need not be on PATH once the install is ready.

## The canary: what "the same" means on another Mac

`verify` renders the shipped example preset through the shipped chord riff and compares it with the release's
render:
- **Bit-identical to the release's:** your Mac renders exactly as the release's did, so the presets are expected to
  be the same.
- **No release pin for this renderer:** the method is the same, and the presets are equal by the score, not
  byte for byte. A renderer difference as small as 1e-8 moves the search's draw. This is not drift.
- **Different on the same renderer:** the renderer drifted. `verify` says so and exits 1, though the files are right:
  installing or checking them again changes nothing. Audio matching still runs and repeats the warning in its summary.
  The way a preset is made stays the same, but its closeness was tested on the release's sound.

## Licences

| Files | Licence |
|---|---|
| C′ fold 2 and the settings model's two seeds | CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/), neuraldsp-preset-generator; trained for educational, non-commercial use on non-commercial sources; takedown on request |
| this project's records, the average spectrum, the per-amp numbers, the stock list | this repository's MIT licence |
| X-LANCE's code (ModistAndrew/xlance-msr at 7f55df1f) | MIT, (c) 2025 Yongyi Zang |
| `gtr_mss.pth` (fetched from upstream, not redistributed here) | MIT per its model card; fine-tuned from BS-RoFormer-SW, which states no licence; trained on MoisesDB and RawStems, per its system card |
| `line.flac`, `line-mid.flac`, `chords-high.flac` | CC BY 4.0: Guitar-TECHS (Pedroza Villalobos, Taheri, Abreu, Corey and Roman; Zenodo record 14963133); P1 direct-input excerpts cut, joined, faded and level-adjusted |
| `chords.flac` | CC BY 4.0: EGFxSet (Pedroza, Meza and Roman; Zenodo record 7044411); Clean-set single notes retuned, denoised above 3 kHz, faded and assembled into chords |
| `menu-S.json` | built on your Mac from your own factory presets; no factory value ships |
| the Python packages | each its own |

The networks were trained partly on renders of a licensed copy of the plugin and partly on audio released for
educational, non-commercial use. [NOTICE.md](../NOTICE.md) has the full notice.

## Not in this release

- `model_preset.py`'s `--delay-reader`.
- The `xlst_mdxc` separation.

Their data and packages are not in the download, and the default route uses neither.
