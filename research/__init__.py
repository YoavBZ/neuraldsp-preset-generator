"""Research and measurement tooling: the experiments behind docs/.

Mostly not part of what a user runs; the product's tools are in `scripts/`.
Each script here is run directly (`python research/<name>.py`) and imports
the product's helpers from `scripts/`. A few modules are imported by the
learn/ code the song-file `generate` route runs; `tests/test_plugin_manifest.py`
(`runtime_research_files`) lists them.
"""
