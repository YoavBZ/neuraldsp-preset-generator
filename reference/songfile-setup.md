# Setting up the song-file path on another Mac

`generate`'s song-file path ([model-path.md](model-path.md)) needs its data and one Python environment on the Mac it
runs on. `scripts/songfile_setup.py` puts them under the data root (`~/ndsp-presets`, or the root `--data-dir` names).
It is standard library only, and it downloads nothing until the user has read the list and accepted its hash.

## The four commands

- **`status`**: can this Mac run the path, and is it set up? It exits 0 when it is ready, 2 when the Mac is supported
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
- the stock list (`a1/plan.json`), with this Mac's paths.

The environment is `tools/product-venv` under the data root. Once its marker `songfile-ready.json` is written,
`model_preset.py` uses it for every stage.

## Measured on this Mac

These numbers come from one run of the whole sequence (`plan`, `install` and `verify`), from an empty home folder with
only the tracked plugin files (2026-12-12):
- **Download:** about 472 MB.
- **Install:** 51 s on this Mac's network.
- **Installed size:** 1.8 GB.
- **Verify:** 56 s with the canary, peak memory 1.49 GB.
- **Presets:** on one clean and one crunch song, the run wrote presets byte for byte equal to this Mac's own, and every
  stage's hash was equal too.

A Mac on a slower network takes longer to download.

## What a Mac needs

- **Apple Silicon** and **macOS 14 or later.** The environment's torch wheel exists only for arm64 macOS 14.
- **Morgan Amps Suite X 1.0.0, exactly.** The render recipe is sealed on 1.0.0. On another X version, `status` says
  so and `install` refuses before any download. A new X version needs a new release of this path, checked again
  against the sealed presets.
- **The Xcode Command Line Tools**, installed with Apple's `xcode-select` tool (`status` prints the command). Their
  `swiftc` builds the render server; `/usr/bin/swiftc` alone is a stand-in, and `status` does not count it.
- **CPython 3.14 (arm64)**, from Homebrew, pyenv, uv or python.org, to build the environment from. It is needed only
  for `plan` and `install`; a ready install does not need it.

## The canary: what "the same" means on another Mac

`verify` renders the shipped example preset through the shipped chord riff and compares it with the release's
render:
- **Bit-identical to the release's:** this Mac renders exactly as the release's did, so the presets are expected to
  be the same.
- **No release pin for this renderer:** the method is the same, and the presets are equal by the score, not
  byte for byte. A renderer difference as small as 1e-8 moves the search's draw. This is not drift.
- **Different on the same renderer:** the renderer drifted, and `verify` says so.

## Licences

| Files | Licence |
|---|---|
| C′ fold 2 and the settings model's two seeds | Ours; trained for educational, non-commercial use on non-commercial sources; for non-commercial use only; takedown on request |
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
