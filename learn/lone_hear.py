"""brdlo-0, the listening page before the board entry brd-lone: can the song's own guitar be cleaned out of a separation that holds other
guitars too? Six released songs, 16 separations, zero renders (docs/board-plan.md, brd-lone; ledger `board` `phase_board_lone_hear`).

    $MSST_PY -u -m learn.lone_hear --data-dir ~/ndsp-presets versions     # the separations, the chain, its dry guitars; resumes
    $MAIN -m learn.lone_hear --data-dir ~/ndsp-presets check              # check.json: `ok` only when everything holds
    $MAIN -m learn.lone_hear --data-dir ~/ndsp-presets page               # the page and its clips; its key outside the page's folder
    $MAIN -m learn.lone_hear --data-dir ~/ndsp-presets read ANSWERS.json  # the cell

**The chain**, the same on every song, with three fixed numbers (EDGE_LOW_DB, EDGE_HIGH_DB, MASK_LEAST_DB):
1. the middle of the stereo picture (`product_path.StereoCentre`) in place of today's stem, when 0.7 dB or more and less than 3 dB leaves
   with it; else today's stem stays;
2. the acoustic guitar that Mega-53 finds in the mix is masked out of step 1's stem. Mega-53's own audio is never used as a guitar.
When step 1 kept today's stem and the mask takes out less than 0.7 dB, the chain kept today's: no clip of it, and the song counts as not
better.

**What is local.** Which stored run a song is, the other files beside it and the tone check's two windows are in <data>/board-lone/config.json.
Nothing of them, no level and no finding about a song is printed by `page` or `read` beyond the answers, or is in git. The stored run
folders are only read; the chain's dry guitar is made in a copy.

**What the page does not say.** The key is beside the page's folder. Every clip file has the same size, no time in it and random bytes at its
end, so the hidden repeat of today's guitar is no copy of today's file although it holds the same audio. The page is the earlier card
(learn/board_tk_page.html) with its saving as it stands there: `page_of` changes the title, the card's layout and what counts as done.

Standard library at import. Tests: tests/test_lone_hear.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import re
import struct
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk_html as H, board_tk_page as P  # noqa: E402  (stdlib at import)

ENTRY, READ, PHASE, BRANCH = "brd-lone", "brdlo-0", "phase_board_lone_hear", "ml/brd-lone"
SONGS = {                                          # the card's id: (title, which guitar)
    "hotel-california": ("Hotel California", "Don Felder's lead, the first solo of the outro"),
    "still-got-the-blues": ("Still Got the Blues", "the lead guitar, first solo"),
    "how-long": ("How Long", "the lead guitar, solo"),
    "back-in-black": ("Back In Black", "the lead guitar, solo"),
    "long-road-out-of-eden": ("Long Road Out of Eden", "the lead guitar, solo"),
    "wonderful-tonight": ("Wonderful Tonight", "the lead guitar, intro"),
}
EDGE_LOW_DB, EDGE_HIGH_DB, MASK_LEAST_DB = 0.7, 3.0, 0.7
SIDES = {"side-l": -1.0, "side-r": 1.0}
SEED = 20270101
SR, N = 48000, 480_000
STEM_E, STEM_A = "electric-guitar", "acoustic-guitar"
TONE_DB, TONE_FROM_HZ = 3.0, 320
OCTAVES = tuple((40 * 2 ** k, 80 * 2 ** k) for k in range(9))
SEPARATIONS = 16
START_GB, GUARD_GB = 16.0, 15.0
HIDDEN = ("chain", "mid", "side-l", "side-r", "repeat", "moises")
N_MOISES = 3                                       # cell 4's "its 3 songs"
PREFERRED, DAMAGED, NOT_BETTER = "preferred", "wrong or damaged", "not better"
KEPT = "kept today's"
CELLS = (
    ("LON-fault", "a card, a clip or an answer is missing", "nothing is read; it is mended first"),
    ("LON-loose", "the hidden repeat of today's is called 'this one' on 2 or more songs",
     "the answers are too loose to use: no go and no stop is read from them; back to the user before anything else"),
    ("LON-go", "the chain is preferred on 3 or more of the 6 songs, and wrong or damaged on at most 1",
     "the songs and the frozen chain, then the ask for the searches"),
    ("LON-tool-missing", "not LON-go, and Moises is called 'this one' on 2 or 3 of its 3 songs",
     "the target matters and our tool is missing: the user chooses between two lead / rhythm models to fetch and hear, and a plan for a "
     "trained separator"),
    ("LON-stop", "not LON-go, and Moises is called 'this one' on 0 or 1 of its 3 songs",
     "cleaning the target ends; the better rebuilt dry guitar is next"),
)

# --- the page's words -------------------------------------------------------------------------------------------------------------
DB = "lone0"
TITLE = "Which guitar should the preset copy?"
ABOUT = "A short card per song: the record, the guitar pulled out of it, and a few other versions of that guitar. Answers save as you go."
NOTES = (
    "Listen to the record and to today's guitar, then to each lettered clip, and answer beside it. Today's is the guitar as we pull it out of "
    "the record now.",
    "Use headphones, and do the whole page on one device.",
)
COPY = ("Which should the preset copy?", (("this", "This one"), ("today", "Today's"), ("none", "No difference")))
OFF = "The song's guitar is thinner, duller or missing"
DRY = ("Dry guitar 2, next to dry guitar 1:", (("cleaner", "Cleaner"), ("same", "Same"), ("worse", "Worse")))
DRY_NOTE = "The same part as it would sound straight from the guitar, without an amp."
WINDOW = "{} to {} of your song file, which is {} long."
NOTE = "A note (optional)"
# a word that would name a tool, a version or what a clip is; the songs' own texts are read too
TELLS = re.compile(r"brd-|brdlo|moises|mega|x-?lance|roformer|mdx|separat|\b(chain|repeat\w*|middle|mid|sides?|mask\w*|acoustic|stereo|centre|stem)\b",
                   re.I)


# --- the declaration --------------------------------------------------------------------------------------------------------------

def declaration():
    """The ledger's body of PHASE."""
    return json.loads(json.dumps({
        "declared": "2027-01-01, before any separation of it; zero renders",
        "plan": "docs/board-plan.md, brd-lone",
        "entry": ENTRY, "read": READ,
        "gate": {
            "board_entry": "brd-lone: today's product search with one change at the front, a target and a rebuilt dry guitar that hold only the "
                           "song's own guitar. This page makes no preset; it unblocks the entry or ends it",
            "product_change": "where the chain takes something out, the search gets another target and another dry guitar, so the preset changes",
            "cheapest": "6 songs, 16 separations, at most 6 rebuilds; no renders, no download, no training",
            "next": "one cell for every result (cells)",
            "end_to_end": "not yet: the deciding read is the later page brdlo-1, presets by ear against the record. This page is a diagnostic stop "
                          "and never a result for the entry",
        },
        "songs": [t for t, _ in SONGS.values()],
        "chain": {
            "step_1": "the middle of the stereo picture, by what leaves = LUFS(today's stem) - LUFS(the middle stem)",
            "edge_low_db": EDGE_LOW_DB, "edge_high_db": EDGE_HIGH_DB,
            "branches": "under the low edge: today's stem; from it to under the high edge: the middle stem; from the high edge: today's stem",
            "step_2": "step 1's stem x |E| / (|E| + |A|), with E and A the electric and the acoustic guitar Mega-53 finds in the window's mono "
                      "mix; where both are silent nothing is taken out",
            "mask_least_db": MASK_LEAST_DB,
            "kept": "step 1 kept today's stem and the mask takes out less than mask_least_db: no clip, and the song counts as not better",
            "edges_from": "the low edge is the largest level the middle stem took from a dry one-guitar mix on 27 stored built mixes (0.68 dB); "
                          "nothing is tuned here, and no separation is run again for another value",
        },
        "clips": {"named": ["the record", "today's separated guitar"], "hidden": list(HIDDEN),
                  "mid": "where it differs from the chain's result; the two side stems instead where 3 dB or more leaves with it",
                  "moises": "beside, on the 3 songs the user has a file for; a development aid that no entry ever sees",
                  "dry": "today's rebuilt dry guitar and the chain's, in a hidden order; today's twice where the chain kept today's",
                  "level": "every clip of a card at the LUFS of today's stem; a card with a clip that would peak over -3 dBFS plays lower as a "
                           "whole"},
        "seed": SEED, "db": DB,
        "asked": {"each hidden clip": [COPY[0], [t for _, t in COPY[1]]], "tick": OFF, "dry guitars": [t for _, t in DRY[1]]},
        "counting": {PREFERRED: "'this one', no tick", DAMAGED: "the tick is set, whatever was chosen",
                     NOT_BETTER: "'today's' or 'no difference' without the tick, or the chain kept today's stem"},
        "cells": [{"code": c, "when": w, "then": t} for c, w, t in CELLS], "cells_rule": "the first that applies",
        "beside": "the clips other than the chain's, the ticks on Moises' and the dry guitars' answers decide nothing. On a song with two "
                  "electric guitars where Moises is chosen and the chain is not preferred, the lead / rhythm models are asked for",
        "tone_check": "the mask on two one-guitar windows, by octave; 3 dB or more in an octave from 320 Hz up is reported to the coordinator and "
                      "stops nothing",
        "separations": SEPARATIONS,
        "shown": "only after the Tone King page brdtk-1 is answered",
    }, ensure_ascii=False))


def declared_refusal(entry):
    """(Pure.) Why no separation may run: the pushed ledger's board entry must hold PHASE, equal to this code's."""
    rec, want = (entry or {}).get(PHASE), declaration()
    if not isinstance(rec, dict):
        return f"origin/{BRANCH}'s ledger has no {PHASE}: push the declaration first"
    diff = sorted(k for k in set(want) | set(rec) if rec.get(k) != want.get(k))
    return f"{PHASE} on origin/{BRANCH} is not this code's: {diff}" if diff else None


def pushed_entry():
    for ref in (f"origin/{BRANCH}", "origin/main"):
        got = subprocess.run(["git", "-C", str(PLUGIN_ROOT), "show", f"{ref}:docs/dev-test-ledger.json"], capture_output=True, text=True)
        board = next((t for t in json.loads(got.stdout)["tests"] if t["test_id"] == "board"), None) if got.returncode == 0 else None
        if board and PHASE in board:
            return board
    return None


# --- the chain's rules (pure) -----------------------------------------------------------------------------------------------------------

def step1(drop_db):
    """What step 1 takes, by the level that leaves with the middle stem."""
    return "mid" if EDGE_LOW_DB <= drop_db < EDGE_HIGH_DB else "today"


def chain_kept(first, mask_db):
    """Whether the chain kept today's: nothing by step 1, and less than MASK_LEAST_DB by the mask."""
    return first == "today" and mask_db < MASK_LEAST_DB


def mask(stem, electric, acoustic):
    """stem x |E| / (|E| + |A|), by `sep_s1b.competing_mask`'s transform; a place where both are silent is left as it is."""
    import numpy as np

    from learn import sep_s1b as S1B

    G, E, A = (S1B._stft(np.asarray(x, np.float64)) for x in (stem, electric, acoustic))
    return S1B._istft(G * (np.abs(E) + 1e-12) / (np.abs(E) + np.abs(A) + 1e-12), len(stem))


def octaves(x):
    """Level per octave of OCTAVES, dB."""
    import numpy as np
    from scipy.signal import welch

    f, p = welch(np.asarray(x, np.float64), SR, nperseg=8192)
    return [float(10 * np.log10(p[(f >= a) & (f < b)].sum() * f[1] + 1e-20)) for a, b in OCTAVES]


def tone_flags(before, after):
    """(Pure.) The octaves from TONE_FROM_HZ up that the mask changes by TONE_DB or more: their lower edges, Hz."""
    return [a for (a, _), x, y in zip(OCTAVES, before, after) if a >= TONE_FROM_HZ and abs(y - x) >= TONE_DB]


def hidden_order(present, slug, seed=SEED):
    """{letter: clip} for the hidden clips a card has."""
    names = [c for c in HIDDEN if c in present]
    random.Random(f"{seed}|{READ}|{slug}").shuffle(names)
    return dict(zip("ABCDEF", names))


def dry_order(slug, seed=SEED):
    names = ["today", "chain"]
    random.Random(f"{seed}|{READ}|{slug}|dry").shuffle(names)
    return dict(zip("12", names))


def card_order(seed=SEED):
    names = list(SONGS)
    random.Random(f"{seed}|{READ}|cards").shuffle(names)
    return names


# --- files --------------------------------------------------------------------------------------------------------------------------------

def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def hear(data=None):
    return data_root(data) / "board-lone" / "hear"


def config(data=None):
    """The local facts: {"songs": {id: {"run", "moises", "two_electrics"}}, "tone": {"released", "built"}}."""
    c = json.loads((data_root(data) / "board-lone" / "config.json").read_text())
    if set(c["songs"]) != set(SONGS) or sum(bool(s.get("moises")) for s in c["songs"].values()) != N_MOISES:
        raise SystemExit("config.json does not hold the six songs, three of them with a Moises file")
    return c


def _save(path, x):
    """An array in place, whole or not at all, never over another one."""
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.stem}.{os.getpid()}.npy")
    np.save(tmp, np.asarray(x, np.float32))
    try:
        os.link(tmp, path)
    except FileExistsError:
        raise SystemExit(f"{path.name} is written once") from None
    finally:
        tmp.unlink()


def _put(path, rec):
    """A record that a later step may write again (nothing here decides)."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
    tmp.replace(path)
    return rec


def _clip(folder, name):
    import numpy as np

    return np.asarray(np.load(folder / f"{name}.npy"), np.float64)


def _array_sha(x):
    import numpy as np

    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def _lufs(x):
    from learn import song_aug as SA

    return float(SA.lufs(x))


def _stored(run):
    """A stored run's mono mix and stem, as they are in its file (float32)."""
    import numpy as np

    with np.load(run / "window.npz") as z:
        return z["mix"], z["stem"]


# --- the machine ----------------------------------------------------------------------------------------------------------------------------

def busy(ps, own):
    """(Pure.) [(pid, command)] -> the first process that renders or may separate, or None: a render server, or a Python that runs code of
    this project. A shell or a search that only names one is none."""
    for pid, cmd in ps:
        prog = (cmd.split() or [""])[0].rsplit("/", 1)[-1].lower()
        python = prog.startswith("python")
        if pid in own or not (python or "au_render_server" in cmd) or prog.lstrip("-") in ("zsh", "bash", "sh", "caffeinate", "grep", "ugrep", "pgrep", "tail"):
            continue
        if not python or re.search(r"learn[./]|scripts/", cmd):
            return pid
    return None


def guards(first=False):
    from learn import ks_extend as X
    from learn import pretrain_set as PS

    need = START_GB if first else GUARD_GB
    if PS.free_gb() < need:
        raise SystemExit(f"DISK GUARD: under {need:.0f} GB free")
    pid = busy(X._ps(), {os.getpid(), os.getppid()})
    if pid:
        raise SystemExit(f"process {pid} renders or separates: this waits")


# --- versions ---------------------------------------------------------------------------------------------------------------------------------

class Work:
    """The separations, each made once and kept: a file that is there is never made again."""

    def __init__(self, root):
        self.root, self.log = root, root / "separations.jsonl"

    def have(self, *names):
        return all((self.root / n).exists() for n in names)

    def count(self):
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0

    def make(self, what, fn, **files):
        """fn() -> {name: array}; files: {name: path below the root}."""
        if self.have(*files.values()):
            return
        if self.count() >= SEPARATIONS:
            raise SystemExit(f"{SEPARATIONS} separations are made: no more")
        guards()
        t0 = time.time()
        got = fn()
        for name, path in files.items():
            _save(self.root / path, got[name])
        with self.log.open("a") as f:
            f.write(json.dumps({"what": what, "seconds": round(time.time() - t0, 1), "time": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")
        print(f"separation {self.count()}: {json.loads(self.log.read_text().splitlines()[-1])['seconds']} s", flush=True)


def _pair(w, mix):
    """The window's stereo pair at 48 kHz, held to the stored mono mix. -> ([N, 2], its difference from it in dB)."""
    import numpy as np

    from learn import product_path as PP

    x = np.asarray(PP.load_stereo(w["song"], SR, float(w["start_s"]), N / SR), np.float64)
    x = np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
    off = float(10 * np.log10(np.sum((x.mean(1) - mix) ** 2) / np.sum(np.asarray(mix, np.float64) ** 2) + 1e-20))
    if off > -60:
        raise SystemExit("a song file does not give its stored window")
    return x, off


def steered(centre, pair, p):
    """The stem of what sits at position p of the stereo picture, at the level it has in the mono mix (`sep_s3.cmd_steer`)."""
    import numpy as np

    from learn import sep_s3 as S3

    phi = S3.steer_phi(p)
    return S3.steered_stem(centre(np.stack(S3.rotate(pair[:, 0], pair[:, 1], phi), 1)), phi)


def _separate(data, cfg):
    """The stereo separations, then Mega-53's, one model at a time."""
    import gc

    import numpy as np

    root = hear(data)
    work, centre = Work(root), None

    def middle():
        from learn import direct_stems as DS
        from learn import product_path as PP
        from learn import trusted_data as T

        return PP.StereoCentre(DS.stem_separator(T.SEP, "mps"))

    for slug, s in cfg["songs"].items():
        run, d = data_root(data) / s["run"], root / slug
        mix, stem = _stored(run)
        if not (d / "today.npy").exists():
            _save(d / "today.npy", stem)
            _save(d / "record.npy", mix)
        sides = {n: f"{slug}/{n}.npy" for n in SIDES}
        if work.have(f"{slug}/mid.npy") and (step1_of(d)["drop_db"] < EDGE_HIGH_DB or work.have(*sides.values())):
            continue
        pair, off = _pair(json.loads((run / "window.json").read_text()), mix)
        _put(d / "pair.json", {"off_db": off})
        centre = centre or middle()
        work.make(f"{slug} mid", lambda: {"mid": centre(pair)}, mid=f"{slug}/mid.npy")
        if step1_of(d)["drop_db"] >= EDGE_HIGH_DB:
            for n, p in SIDES.items():
                work.make(f"{slug} {n}", lambda p=p: {"side": steered(centre, pair, p)}, side=sides[n])
    centre = None
    gc.collect()
    windows = {**{slug: root / slug / "record.npy" for slug in SONGS}, **{f"tone-{k}": root / f"tone-{k}" / "record.npy" for k in cfg["tone"]}}
    for k, t in cfg["tone"].items():
        if not windows[f"tone-{k}"].exists():
            with np.load(data_root(data) / t["window"]) as z:
                _save(root / f"tone-{k}" / "today.npy", z["stem"])
                _save(windows[f"tone-{k}"], z["mix"])
    mega = None
    for name, path in windows.items():
        files = {STEM_E: f"{name}/electric.npy", STEM_A: f"{name}/acoustic.npy"}
        if work.have(*files.values()):
            continue
        if mega is None:
            from learn import separator_screen as SCR

            guards()
            mega = SCR.MsstSeparator(stems=(STEM_E, STEM_A))
        work.make(f"{name} mega53", lambda path=path: mega.stems_of(np.load(path)), **files)


def step1_of(d):
    """{'drop_db', 'step1'} of a song's folder."""
    drop = _lufs(_clip(d, "today")) - _lufs(_clip(d, "mid"))
    return {"drop_db": drop, "step1": step1(drop)}


def _lag(a, b, most_s):
    """Samples to delay b by, to line it up with a, and the match there (signed, -1 to 1)."""
    import numpy as np
    from scipy.signal import correlate

    n = min(len(a), len(b))
    c, k = correlate(a[:n], b[:n], mode="full", method="fft"), int(most_s * SR)
    c = c[n - 1 - k:n + k]
    i = int(np.argmax(np.abs(c)))
    return i - k, float(c[i] / (np.linalg.norm(a[:n]) * np.linalg.norm(b[:n]) + 1e-20))


def moises_clip(spec, start_s, today, mix):
    """The guitar Moises took out of the song, in the card's window -> (samples, what was measured). spec['how']: 'song less backing' (two files of one
    recording), 'lead' (the guitar's own file, lined up with today's stem), 'mix less fitted backing' (a backing track of another
    file; cut at spec['lowpass_hz'])."""
    import numpy as np
    from scipy.signal import butter, sosfiltfilt

    from learn import product_path as PP

    margin, most, name = {"song less backing": (0.5, 0.1, "backing"), "lead": (1.0, 0.9, "lead"),
                          "mix less fitted backing": (2.0, 1.9, "backing")}[spec["how"]]
    m = int(margin * SR)
    if start_s < margin:
        raise SystemExit("a window too near its file's start to be lined up")

    def load(path):
        x = np.asarray(PP.load_stereo(pathlib.Path(path).expanduser(), SR, start_s - margin, N / SR + 2 * margin), np.float64).mean(1)
        return np.pad(x, (0, max(0, N + 2 * m - len(x))))[:N + 2 * m]

    other = load(spec[name])
    ref = load(spec["song"]) if "song" in spec else np.pad(np.asarray(today if name == "lead" else mix, np.float64), (m, m))
    lag, match = _lag(ref, other, most)
    if match < 0.5:
        raise SystemExit("a Moises file does not line up with its song")
    cut = other[m - lag:m - lag + N]
    gain = None
    if name == "backing":
        here = ref[m:m + N]
        gain = 1.0 if "song" in spec else float(np.dot(here, cut) / np.dot(cut, cut))
        cut = here - gain * cut
    if spec.get("lowpass_hz"):
        cut = sosfiltfilt(butter(8, spec["lowpass_hz"], "low", fs=SR, output="sos"), cut)
    return cut, {"lag": lag, "match": match, "gain": gain}


def _derive(data, cfg):
    """The chain, the Moises clips, the tone check and the chain's dry guitars, from what is separated. No separation."""
    import numpy as np

    root = hear(data)
    for slug, s in cfg["songs"].items():
        d, run = root / slug, data_root(data) / s["run"]
        today, mix = _clip(d, "today"), _clip(d, "record")
        st = step1_of(d)
        first = _clip(d, st["step1"])
        chain = np.asarray(mask(first, _clip(d, "electric"), _clip(d, "acoustic")), np.float32)
        off = _lufs(first) - _lufs(np.asarray(chain, np.float64))
        rec = {**st, "mask_db": off, "chain": KEPT if chain_kept(st["step1"], off) else "clip", **json.loads((d / "pair.json").read_text())}
        if rec["chain"] == "clip" and not (d / "chain.npy").exists():
            _save(d / "chain.npy", chain)
        if s.get("moises"):
            clip, rec["moises"] = moises_clip(s["moises"], float(json.loads((run / "window.json").read_text())["start_s"]), today, mix)
            if not (d / "moises.npy").exists():
                _save(d / "moises.npy", clip)
        _put(d / "steps.json", rec)
        if rec["chain"] == "clip":
            _rebuild(d, run, data)
    tone = {}
    for k, t in cfg["tone"].items():
        d = root / f"tone-{k}"
        before = _clip(d, "today")
        rows = {"stem": octaves(before), "masked": octaves(mask(before, _clip(d, "electric"), _clip(d, "acoustic")))}
        if "guitar" in t:
            g = np.asarray(np.load(data_root(data) / t["guitar"]), np.float64)
            rows["true_guitar"] = octaves(g[-N:])
        tone[k] = {**rows, "change_db": [b - a for a, b in zip(rows["stem"], rows["masked"])],
                   "octaves_changed_by_3_db_from_320_hz": tone_flags(rows["stem"], rows["masked"])}
    _put(root / "tone-check.json", {"octaves_hz": [list(o) for o in OCTAVES], "levels": "dB, the whole window", "windows": tone})


def _rebuild(d, run, data):
    """The chain's dry guitar: the product's own rebuild in the product's own interpreter, on a copy of the run's window that holds the chain's
    stem. The stored run is not touched."""
    import numpy as np

    copy = d / "run"
    if (copy / "rebuild.json").exists():
        return
    copy.mkdir(exist_ok=True)
    with np.load(run / "window.npz") as z:
        body = {k: z[k] for k in z.files}
    np.savez(copy / "window.npz", **{**body, "stem": np.load(d / "chain.npy")})
    (copy / "window.json").write_bytes((run / "window.json").read_bytes())
    py = data_root(data) / "tools/demucs-venv/bin/python"
    subprocess.run([str(py), "-m", "learn.product_rebuild", "rebuild", str(copy), "--route", "rebuild", "--data-dir", str(data_root(data))],
                   cwd=PLUGIN_ROOT, env={**os.environ, "OMP_NUM_THREADS": "2"}, check=True)


def versions(data=None):
    why = declared_refusal(pushed_entry())
    if why:
        raise SystemExit(why)
    cfg, root = config(data), hear(data)
    root.mkdir(parents=True, exist_ok=True)
    guards(first=True)
    print(f"pid {os.getpid()}", flush=True)
    before = root / "stored.json"
    if not before.exists():
        _put(before, _stored_shas(data, cfg))
    _separate(data, cfg)
    _derive(data, cfg)
    print("VERSIONS DONE", flush=True)


def _stored_shas(data, cfg):
    return {slug: {f: P._sha(data_root(data) / s["run"] / f) for f in ("window.npz", "window.json", "rebuilt.npy", "rebuild.json")}
            for slug, s in cfg["songs"].items()}


# --- check --------------------------------------------------------------------------------------------------------------------------------------

def present(d, rec):
    """The hidden clips a song has: the middle stem where it is another sound than the chain's, or the two side stems."""
    import numpy as np

    got = ["repeat"] + (["chain"] if rec["chain"] == "clip" else []) + (["moises"] if "moises" in rec else [])
    if rec["drop_db"] >= EDGE_HIGH_DB:
        return got + list(SIDES)
    same = rec["chain"] == "clip" and np.allclose(_clip(d, "mid"), _clip(d, "chain"), atol=1e-4)
    return got + ([] if same else ["mid"])


def _source(d, run, name):
    """A clip's samples. `repeat` is today's; the chain's dry guitar is today's where the chain kept today's."""
    import numpy as np

    if name == "dry-today" or (name == "dry-chain" and not (d / "run" / "rebuilt.npy").exists()):
        return np.asarray(np.load(run / "rebuilt.npy"), np.float64)
    if name == "dry-chain":
        return np.asarray(np.load(d / "run" / "rebuilt.npy"), np.float64)
    return _clip(d, "today" if name == "repeat" else name)


def check(data=None):
    """check.json: every fault by song, and `ok`."""
    import numpy as np

    from learn import scratch_search as SS

    cfg, root = config(data), hear(data)
    now, songs = _stored_shas(data, cfg), {}
    for slug, s in cfg["songs"].items():
        d, run, bad = root / slug, data_root(data) / s["run"], []
        rec = json.loads((d / "steps.json").read_text())
        stem = _stored(run)[1]
        shas = {"today": _array_sha(np.load(d / "today.npy")), "stored_stem": _array_sha(stem)}
        if len(set(shas.values())) != 1:
            bad.append("today is not the stored stem")
        if now[slug] != json.loads((root / "stored.json").read_text())[slug]:
            bad.append("the stored run changed")
        hidden = present(d, rec)
        levels = {}
        for name in ("record", "today", *hidden, "dry-today", "dry-chain"):
            x = _source(d, run, name)
            fine = x.shape == (N,) and bool(np.isfinite(x).all())
            levels[name] = _lufs(x) if fine else None
            if not fine or levels[name] <= P.SILENT_LUFS:
                bad.append(f"{name} is not {N} finite samples of sound")
        if bool(s.get("moises")) != ("moises" in hidden):
            bad.append("its Moises clip is missing")
        if rec["chain"] == "clip":
            old, new = (json.loads((p / "rebuild.json").read_text()) for p in (run, d / "run"))
            if new.get("fallback") or new["stem_sha256"] != SS.npy_sha(_clip(d, "chain")):
                bad.append("the chain's dry guitar is not made from the chain")
            rec["same_rebuild_recipe"] = all(old.get(k) == new.get(k) for k in ("net_sha256", "average_sha256", "recipe", "versions"))
        songs[slug] = {**rec, "sha256": shas, "lufs": levels, "hidden": hidden, "faults": bad}
    tone = json.loads((root / "tone-check.json").read_text())
    work = Work(root)
    faults = [f"{k}: {f}" for k, v in songs.items() for f in v["faults"]]
    if work.count() > SEPARATIONS:
        faults.append("more separations than declared")
    doc = _put(root / "check.json", {"ok": not faults, "faults": faults, "songs": songs, "separations": work.count(), "tone_flags": {
        k: v["octaves_changed_by_3_db_from_320_hz"] for k, v in tone["windows"].items()}, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print("ok" if doc["ok"] else "\n".join(faults), flush=True)
    for k, v in doc["tone_flags"].items():
        print(f"tone check, {k}: " + (f"3 dB or more in the octaves from {v} Hz" if v else "no octave from 320 Hz up changes by 3 dB"))
    return doc


# --- the page -----------------------------------------------------------------------------------------------------------------------------------

def gains(lufs, peaks, target):
    """(Pure.) {clip: dB}: every clip at `target` LUFS, and all of a card down together where one would peak over P.CLIP_PEAK_DBFS.
    -> (gains, how far the card went down)."""
    up = {c: target - v for c, v in lufs.items()}
    down = min(0.0, P.CLIP_PEAK_DBFS - max(peaks[c] + g for c, g in up.items()))
    return {c: g + down for c, g in up.items()}, down


def _boxes(raw, at, end):
    while at < end:
        size, kind = struct.unpack(">I4s", raw[at:at + 8])
        if size < 8 or at + size > end:
            raise ValueError("not an mp4 of the form this reads")
        yield kind, at, at + size
        at += size


def plain_mp4(raw, size, rng):
    """An encoded clip without the time it was made, and a `free` box of random bytes at its end that brings it to `size` bytes. The audio is as it was."""
    out = bytearray(raw)

    def clear(at, end):
        for kind, a, b in _boxes(raw, at, end):
            if kind in (b"moov", b"trak", b"mdia"):
                clear(a + 8, b)
            elif kind in (b"mvhd", b"tkhd", b"mdhd"):
                wide = 8 if raw[a + 8] else 4
                out[a + 12:a + 12 + 2 * wide] = bytes(2 * wide)
    clear(0, len(raw))
    room = size - len(raw)
    if room < 8:
        raise ValueError("no room for the free box")
    return bytes(out) + struct.pack(">I4s", room, b"free") + rng.randbytes(room - 8)


CARD = """const lacks=c=>{const d=st[c.id]||{};return c.letters.filter(l=>!(d.copy||{})[l]).length+(d.dry?0:1)};
const play=x=>`<button type="button" class="clip" data-c="${x.id}" aria-pressed="false">${esc(x.label)}</button>`;
$("cards").innerHTML=PAGE.cards.map(c=>{const some=k=>c.clips.filter(x=>x.group===k),q=id=>c.questions.find(x=>x.id===id);
return `<section class="card" data-doc="${c.id}">
 <div class="head"><h2>${esc(c.title)} <span>${esc(c.part)}</span></h2><span class="small left"></span></div>
 <p class="when">${esc(c.window)}</p>
 <div class="clips">${some("named").map(play).join("")}</div>
 <div class="pos"><i></i></div><p class="hint msg" role="status"></p>
 <div class="q">${esc(q("copy").label)}</div>
 ${some("hidden").map(x=>`<div class="row pick">${play(x)}${seg(q("copy"),x.letter)}<label class="box"><input type="checkbox" data-k="off_${x.letter}"> ${esc(c.tick)}</label></div>`).join("")}
 <div class="q">${esc(q("dry").label)}</div><p class="hint">${esc(c.dry_note)}</p>
 <div class="row pick">${some("dry").map(play).join("")}${seg(q("dry"))}</div>
 <label class="q" style="display:block" for="t-${c.id}">${esc(c.text.label)}</label><textarea id="t-${c.id}" data-k="${c.text.id}"></textarea>
 </section>`}).join("");"""
CHANGES = (                                        # (what the earlier card's page says, what this one says): each is there once
    ("<title>Tone King A/B survey</title>", f"<title>{TITLE}</title>"),
    (re.compile(r'(<meta name="claude:search" content=")[^"]*'), lambda m: m.group(1) + ABOUT),
    ("<h1>Which preset is closer?</h1>", f"<h1>{TITLE}</h1>"),
    ("</style>", ".pick{flex-wrap:wrap;padding:10px 0}.pick .clip{flex:none}\n</style>"),
    (re.compile(r'\$\("cards"\)\.innerHTML=.*?</section>`\)\.join\(""\);', re.S), lambda m: CARD),
    ("const n=PAGE.cards.filter(c=>(st[c.id]||{}).closer).length",
     'PAGE.cards.forEach(c=>{const el=cardOf(c.id),k=lacks(c);if(el)el.querySelector(".left").textContent=k?`${k} to answer`:"Done"});'
     "const n=PAGE.cards.filter(c=>!lacks(c)).length"),
)


def template():
    """The earlier card's page with CHANGES; the saving and the playing are untouched."""
    html = H.TEMPLATE.read_text()
    for was, now in CHANGES:
        n = len(was.findall(html)) if hasattr(was, "findall") else html.count(was)
        if n != 1:
            raise SystemExit(f"{H.TEMPLATE.name} changed: this page does not fit it any more")
        html = was.sub(now, html) if hasattr(was, "sub") else html.replace(was, now)
    return html


def card_of(slug, letters, window):
    """(Pure.) One song's card."""
    title, part = SONGS[slug]
    clips = [("record", "Record", "named", None), ("today", "Today's", "named", None),
             *((f"clip-{x}", f"Clip {x}", "hidden", x) for x in letters),
             *((f"dry-{i}", f"Dry guitar {i}", "dry", None) for i in "12")]
    return {"id": slug, "title": title, "part": part, "window": window, "seconds": N / SR, "db": f"{DB}/{slug}", "letters": list(letters),
            "clips": [{"id": i, "label": t, "group": g, **({"letter": x} if x else {}), "file": f"clips/{slug}-{i}.mp4"} for i, t, g, x in clips],
            "questions": [P._choice("copy", COPY), P._choice("dry", DRY)], "tick": OFF, "dry_note": DRY_NOTE,
            "text": {"id": "note", "label": NOTE}}


def tells(page):
    """(Pure.) The texts of the page's own data that say what a clip is, or name a tool."""
    def texts(x):
        return [t for v in (x.values() if isinstance(x, dict) else x) for t in texts(v)] if isinstance(x, (dict, list, tuple)) else [str(x)]
    return [t for t in texts(page) if TELLS.search(t)]


def page_of(cards):
    page = {"db": DB, "notes": list(NOTES), "cards": cards}
    if tells(page):
        raise SystemExit(f"the page would say what a clip is: {tells(page)}")
    text = json.dumps(page, ensure_ascii=False)
    for ch in "<>&\u2028\u2029":
        text = text.replace(ch, f"\\u{ord(ch):04x}")
    html = template()
    if html.count(H.PLACE) != 1:
        raise SystemExit(f"{H.TEMPLATE.name} does not have one place for the cards")
    return html.replace(H.PLACE, text)


def page(data=None):
    """page/index.html and page/clips/; key.json and page.json (the levels) beside the folder. The same again is no change; another page is never
    written over."""
    from learn import board_page as BP

    cfg, root = config(data), hear(data)
    checked = json.loads((root / "check.json").read_text())
    if not checked["ok"]:
        raise SystemExit("check.json is not ok")
    cards, key, coded, levels = [], {}, {}, {}
    for slug in card_order():
        d, run, song = root / slug, data_root(data) / cfg["songs"][slug]["run"], checked["songs"][slug]
        w = json.loads((run / "window.json").read_text())
        letters, dry = hidden_order(song["hidden"], slug), dry_order(slug)
        start = float(w["start_s"])
        cards.append(card_of(slug, letters, WINDOW.format(P.clock(start), P.clock(start + N / SR), P.clock(round(float(w["duration_s"]))))))
        role = {"record": "record", "today": "today", **{f"clip-{x}": c for x, c in letters.items()},
                **{f"dry-{i}": f"dry-{c}" for i, c in dry.items()}}
        y = {i: _source(d, run, c) for i, c in role.items()}
        up, down = gains({i: _lufs(v) for i, v in y.items()}, {i: P._peak_db(v) for i, v in y.items()}, song["lufs"]["today"])
        for clip in cards[-1]["clips"]:
            enc = root / "encoded" / pathlib.Path(clip["file"]).name
            BP.write_mp4(y[clip["id"]] * 10 ** (up[clip["id"]] / 20), enc, root / "aac-cache")
            coded[clip["file"]] = enc.read_bytes()
        levels[slug] = {"lufs": song["lufs"]["today"] + down, "card_lowered_db": down}
        key[slug] = {"hidden": letters, "dry": dry, "chain": song["chain"], "two_electrics": bool(cfg["songs"][slug].get("two_electrics"))}
    size = (max(map(len, coded.values())) + 8 + 4095) // 4096 * 4096
    files = {name: plain_mp4(raw, size, random.Random(f"{SEED}|{READ}|{name}")) for name, raw in coded.items()}
    html = page_of(cards)
    why = H.online_refusal(html, ["index.html", *files])
    if why:
        raise SystemExit(why)
    keyed = json.dumps({"schema": "lone-key-1", "read": READ, "seed": SEED, "songs": key}, indent=1) + "\n"
    out = {root / "page" / name: raw for name, raw in {**files, "index.html": html.encode()}.items()}
    out[root / "key.json"] = keyed.encode()
    if any(p.exists() and p.read_bytes() != raw for p, raw in out.items()):
        raise SystemExit("there is another page already: nothing is written over it")
    for p, raw in out.items():
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = root / f".page.{os.getpid()}.tmp"
            tmp.write_bytes(raw)
            tmp.replace(p)
    rec = {"page": str(root / "page"), "cards": len(cards), "clips": len(files), "clips_a_card": {c["id"]: len(c["clips"]) for c in cards},
           "minutes_played_once": round(len(files) * N / SR / 60, 1), "bytes": size * len(files) + len(html.encode()), "levels": levels,
           "index_sha256": hashlib.sha256(html.encode()).hexdigest(), "key_sha256": hashlib.sha256(keyed.encode()).hexdigest(),
           "tone_flags": checked["tone_flags"], "put_online": ["index.html", *files]}
    _put(root / "page.json", rec)
    print(json.dumps({k: rec[k] for k in ("page", "cards", "clips", "minutes_played_once", "bytes", "index_sha256", "key_sha256")}, indent=1))
    return rec


# --- the read -----------------------------------------------------------------------------------------------------------------------------------

def missing(key, answers):
    """(Pure.) What cell 1 finds: cards, clips and answers that are not there, and ones that should not be."""
    out = [f"{s}: no card" for s in SONGS if s not in key] + [f"{s}: not a card of this page" for s in answers if s not in key]
    if sum("moises" in k["hidden"].values() for k in key.values()) != N_MOISES:
        out.append(f"Moises is not on {N_MOISES} songs")
    for slug, k in key.items():
        clips, a = set(k["hidden"].values()), answers.get(slug) or {}
        out += [f"{slug}: no {c} clip" for c in ("repeat", *(("chain",) if k["chain"] == "clip" else ())) if c not in clips]
        out += [f"{slug}: clip {x} has no answer" for x in k["hidden"] if (a.get("copy") or {}).get(x) not in dict(COPY[1])]
        out += [f"{slug}: the dry guitars have no answer"] if a.get("dry") not in dict(DRY[1]) else []
    return out


def song_class(choice, tick):
    """(Pure.) The chain's clip on one song."""
    return DAMAGED if tick else PREFERRED if choice == "this" else NOT_BETTER


def cell(classes, repeats, moises):
    """(Pure.) The first cell that applies to complete answers. classes: one a song; repeats and moises: the choices."""
    if repeats.count("this") >= 2:
        return "LON-loose"
    if classes.count(PREFERRED) >= 3 and classes.count(DAMAGED) <= 1:
        return "LON-go"
    return "LON-tool-missing" if moises.count("this") >= 2 else "LON-stop"


def reading(key, answers):
    """(Pure.) The page's read: {'cell', 'then', 'songs', ...}; with something missing only that."""
    then = {c: t for c, _, t in CELLS}
    gone = missing(key, answers)
    if gone:
        return {"cell": "LON-fault", "then": then["LON-fault"], "missing": gone}
    songs = {}
    for slug, k in key.items():
        a = answers[slug]
        got = {c: {"choice": a["copy"][x], "tick": a.get(f"off_{x}") is True} for x, c in k["hidden"].items()}
        dry = a["dry"] if k["dry"]["2"] == "chain" else {"cleaner": "worse", "worse": "cleaner", "same": "same"}[a["dry"]]
        songs[slug] = {"chain": song_class(got["chain"]["choice"], got["chain"]["tick"]) if "chain" in got else NOT_BETTER,
                       **({} if "chain" in got else {"chain_note": KEPT}), "clips": got, "chain_dry_guitar_against_todays": dry,
                       **({"note": a["note"]} if a.get("note") else {})}
    code = cell([s["chain"] for s in songs.values()], *([s["clips"][c]["choice"] for s in songs.values() if c in s["clips"]]
                                                       for c in ("repeat", "moises")))
    ask = [s for s, v in songs.items() if key[s]["two_electrics"] and v["clips"].get("moises", {}).get("choice") == "this"
           and v["chain"] != PREFERRED]
    return {"cell": code, "then": then[code], "counts": {c: sum(s["chain"] == c for s in songs.values()) for c in (PREFERRED, DAMAGED, NOT_BETTER)},
            "ask_for_the_lead_rhythm_models": bool(ask), "songs": songs}


def read(path, data=None):
    doc = json.loads(pathlib.Path(path).read_text())
    answers = doc.get("answers") if isinstance(doc, dict) else None
    if not isinstance(answers, dict) or not all(isinstance(a, dict) for a in answers.values()):
        raise SystemExit('the answers are {"answers": {card: its fields}}, as the page copies them')
    got = reading(json.loads((hear(data) / "key.json").read_text())["songs"], answers)
    print(json.dumps(got, indent=1, ensure_ascii=False))
    if got["cell"] == "LON-fault":
        raise SystemExit("LON-fault: nothing is read")
    return got


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.lone_hear", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("declare", "versions", "check", "page"):
        sub.add_parser(name)
    sub.add_parser("read").add_argument("answers")
    a = ap.parse_args(argv)
    if a.cmd == "declare":
        print(json.dumps({PHASE: declaration()}, indent=1, ensure_ascii=False))
    elif a.cmd == "read":
        read(a.answers, a.data_dir)
    else:
        {"versions": versions, "check": check, "page": page}[a.cmd](a.data_dir)


if __name__ == "__main__":
    main()
