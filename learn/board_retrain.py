"""brd-rebuild-2 (T4d): the pure core and the declaration (`docs/board-plan.md`, section "T4d: brd-rebuild-2"; ledger
`board` `phase_board_retrain`). Unit U0 of the planner's plan (handover plans/rebuild-retrain-plan.md), with the
orchestrator's calls O1 to O4 and the independent review's binding amendments R1 to R8, N2 and N3 applied (they
override the plan's body).

brd-rebuild-2 is brd-rebuild's pipeline (brd-ceil's search through a dry guitar rebuilt from the song's own X-LANCE
stem) with one lever changed: the rebuild net. October C′ fold 0 is fine-tuned twice on training pairs whose input is
the X-LANCE stem of a self-built mix and whose target is the levelled DI window, so the net is trained on the
separator it meets in the product. Two nets, split by GOAT player (O1): `stemfit-no1` rebuilds the songs whose DI is
GOAT player 1's and never trained on that player; `stemfit-no24` rebuilds the rest. The read `brdt-1` plays three
letters (brd-rebuild-2, brd-rebuild, brd-model) on the 35 built songs of the board and the screen; brd-rebuild-2 over
brd-model decides.

    $MAIN -m learn.board_retrain table     # BRDT_TABLE and its guard (zero renders)
    $MAIN -m learn.board_retrain declare   # phase_board_retrain's code-built part, as JSON

Nothing here renders, separates, trains, reads a judge file or a board file. No numpy or torch at import. Tested in
tests/test_board_retrain.py. The units that use it: `learn/stem_pairs.py` (the pairs, U1), `learn/direc_stem.py` (the
trainer, U2), `learn/board_retrain_run.py` (the board run, U3), `learn/board_retrain_read.py` (hold, page, read, U4) and
`learn/stem_pairs_chain.zsh` (the launcher, U5).

# Names, keys
- Entry `REBUILD2 = "brd-rebuild-2"`; read `READ = "brdt-1"`; recipe `RECIPE = "stemfit-xlance"` (entry.json's
  `rebuilds_di`); nets `stemfit-no1`, `stemfit-no24`. `REBUILD2`, `REBUILD2_PAIR`, `REBUILD2_BESTS` and `BRDT_TABLE`
  live in `learn/board.py` (`board.READ_TABLES` holds the pair's table) and are re-exported here.
- Ledger keys (`RETRAIN_KEYS`): `phase_board_retrain` (this declaration), `_pairs` (plan.json's and leak.json's sha256
  and the counts, before any render), `_nets` (nets.json's sha256, before any board step), `_preview` (preview.json's
  sha256, before the plan), `_plan` (the board plan's sha256, before any search render), `_stop` (a coded stop,
  BRDT-stopped), `phase_board_entry_brd-rebuild-2`, `phase_board_read_brdt-1` (the key) and `_outcome`.
- Folders: the pairs and nets under <data>/learn/stem-pairs/ (`pairs_root`; protected in cleanup); the board run under
  each root's retrain/ (`run_root`: the board root and the screen root).
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_rebuild as R  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402  (stdlib at import)

# --- names, keys --------------------------------------------------------------------------------------------------------

REBUILD2, REBUILD2_PAIR, REBUILD2_BESTS, BRDT_TABLE = B.REBUILD2, B.REBUILD2_PAIR, B.REBUILD2_BESTS, B.BRDT_TABLE
READ = "brdt-1"                         # the three-letter page: brd-rebuild-2, brd-rebuild, brd-model
LETTERS = 3
ENTRIES = (B.REBUILD2, B.REBUILD, B.MODEL)   # the page's three entries (O3)
BESIDE_PAIRS = {"over_rebuild": (B.REBUILD2, B.REBUILD), "recognition": (B.REBUILD, B.MODEL)}
RECIPE = "stemfit-xlance"               # entry.json's rebuilds_di
NET_NO1, NET_NO24 = "stemfit-no1", "stemfit-no24"
NETS = (NET_NO1, NET_NO24)
SCOPE = "built"                         # the 35 built songs: the board's 15 live and the screen's 20; no real song
TAKEN_NAMES = ("board_rebuild2", "board_rebuild3", "brdr-2", "brdr-3", "phase_board_rebuild_page3", "board-clean3",
               "cstem", "sfit")         # the plan's grep: names already used elsewhere

KEY = "phase_board_retrain"
KEY_PAIRS = KEY + "_pairs"
KEY_NETS = KEY + "_nets"
KEY_PREVIEW = KEY + "_preview"
KEY_PLAN = KEY + "_plan"
KEY_STOP = KEY + "_stop"
KEY_ENTRY = B.ENTRY_KEY_PREFIX + REBUILD2
KEY_READ = B.READ_KEY_PREFIX + READ
KEY_READ_OUT = KEY_READ + "_outcome"
RETRAIN_KEYS = (KEY, KEY_PAIRS, KEY_NETS, KEY_PREVIEW, KEY_PLAN, KEY_STOP, KEY_ENTRY, KEY_READ, KEY_READ_OUT)

SCHEMAS = {"pool": "stem-pairs-pool-1", "plan": "stem-pairs-plan-1", "leak": "stem-pairs-leak-1",
           "windows": "stem-pairs-windows-1", "bank": "stem-pairs-bank-1", "render": "stem-pairs-render-1",
           "build": "stem-pairs-build-1", "data": "stem-pairs-data-1", "stop": "stem-pairs-stop-1",
           "calibration": "stem-pairs-calibration-1", "train": "stemfit-train-1", "nets": "stemfit-nets-1",
           "assign": "board-retrain-assign-1", "preview": "board-retrain-preview-1", "rebuild": "board-retrain-di-1",
           "carriers": "board-retrain-carriers-1", "run_plan": "board-retrain-plan-1", "run": "board-retrain-run-1",
           "hold": "board-retrain-hold-1", "board_stop": "board-retrain-stop-1"}

# --- folders (plan 3.8; N3) ---------------------------------------------------------------------------------------------

PAIRS_DIR = "learn/stem-pairs"          # under the data root; joins protect-in-cleanup with this declaration
SMOKE_DIR = "learn/stem-pairs-smoke"    # the review's amendment 3: the smoke run's scratch root
RUN_DIR = "retrain"                     # under each board root (the board's and the screen's), outside the manifest
LAYOUT = {
    "pool.json": "the pool: every candidate DI and window by group, every exclusion counted by reason, the labels, "
                 "the backing sections",
    "plan.json": "every pair's recipe (window, label, backing section, mix draw), seeded; its sha256 into "
                 "phase_board_retrain_pairs",
    "leak.json": "the leak table (LEAK_KINDS); its sha256 into phase_board_retrain_pairs",
    "windows/": "each window's DI section as cut (float32 at 48 kHz, 10.25 s) and its target (song_bank.measure, "
                "trimmed to the render's 10 s), one record a window",
    "bank/": "each backing section's summed non-guitar stems (float32 stereo, 10 s), one record a section",
    "renders/": "each pair's plugin render (float32 mono, 10 s), written by `render --shard k/3`",
    "stems/": "each pair's X-LANCE stem (float32 mono, 10 s), written by `build`; the mix is rebuilt from its parts "
              "and kept only by its sha256 (N3: disk)",
    "rows/": "one JSON line per finished step and item (resumable: an item with a row is done)",
    "data.json": "the pairs that passed P3 and P4 with their files' sha256: the trainer's only input",
    "calibration.json": "the smoke run's measured spreads behind the P3, P4 and P5 thresholds (the review's amendment 2)",
    "train/<net>/": "the trainer's checkpoints (last, numbered, best) and its log (U2)",
    "nets.json": "the two kept nets' sha256 and their steps; its sha256 into phase_board_retrain_nets",
    "assign.json": "song -> net (ASSIGN_RULE), written by the board run before the preview",
    "preview.json": "the zero-render carrier check of the 35 songs through the new nets; its sha256 into "
                    "phase_board_retrain_preview",
    "STOPPED.json, DONE, FAILED": "the chain's markers: a failed check writes STOPPED.json and exits non-zero",
}
DISK = {"guard_gb": B.DISK_GUARD_GB, "launch_gb": 30.0,
        "estimate": "float32 at 48 kHz, 1.92 MB a 10-s mono array: renders and stems for about 3,000 pairs, the "
                    "windows and the bank come to about 13-15 GB; checkpoints about 0.2 GB a net (N3: launch only "
                    "with at least 30 GB free)"}


def pairs_root(data=None, smoke=False):
    """<data>/learn/stem-pairs (or the smoke run's scratch root)."""
    return pathlib.Path(data or B.DATA).expanduser() / (SMOKE_DIR if smoke else PAIRS_DIR)


def run_root(board_root):
    """The board run's folder under one root (the board root or the screen root)."""
    return pathlib.Path(board_root) / RUN_DIR


# --- the pool and its exclusions (plan 3.2, 3.3; R5, R6; N2) ---------------------------------------------------------------

GOAT_GROUPS = {"one": ("player1",), "two": ("player2", "player4")}   # by GOAT's metadata player field
GROUP_OF_NET = {NET_NO1: {"trains_on": "two", "validates_on": "one"},
                NET_NO24: {"trains_on": "one", "validates_on": "two"}}
NET_FOR_PLAYER = {"GOAT player1": NET_NO1}     # every other song's DI (GOAT 2 and 4, BKS, the panel) -> NET_NO24
GOAT_TUNING = "standard"                 # GOAT's tuning_class: standard only (the training DIs never had a scope page)
GOAT_MIN_START_S = 1.0                   # pipeline_fix.goat_window's filter, unchanged
WINDOW_RULE = {
    "grid": "clean_di.measure_di's 10-s grid (5-s hop) on the DI's own mains vote, as pipeline_fix.cmd_goat_sections "
            "measures a GOAT item",
    "passes": "pipeline_fix.goat_window's filter, every passing window (not one drawn): the pool's activity rule "
              "(clean_di.passes), no clip run, drop-out or hard cut, no section flag (hum, hiss, clipping, bleed), "
              f"from {GOAT_MIN_START_S} s on",
    "item": f"GOAT {GOAT_TUNING} tuning only, the DI not near full scale (clean_di.NEAR_FS)",
    "cut": "the native DI from start - 0.25 s to start + 10 s, resampled to 48 kHz, as cmd_goat_sections cuts a "
           "section: the board's DI section form (pretrain_set.section_audio at 0.25 s)",
    "overlap": "the grid's windows overlap by 5 s; each window is its own pair source (the implementer's reading of "
               "'every passing 10-s grid window'; the disjoint count is printed beside: N2 found 343 grid and 183 "
               "disjoint windows in group two)",
}
GROUP_ONE_PER_ITEM, GROUP_ONE_MAX = 8, 400      # group one: at most 8 windows an item and 400 in all, seeded
CC_RULE = ("group two's non-GOAT DIs: D_CC's verdicts (cc_build, trains True: heard clean, measures pass, in time with "
           "its amp track), less every exclusion below; their windows are cc_build.candidates' sections (why None: "
           "part A's screen, the section rule, not high gain, not where the DI plays over its own silent amp track)")
MIN_WINDOWS = {"one": 250, "two": 100}   # P1: group two under 100 stops (back to the orchestrator: O1 changes)
N2_COUNTS = {"one": {"items": 53, "grid": 654, "grid_capped": 305, "disjoint": 362},
             "two": {"items": 19, "goat_grid": 335, "cc_sections": 8, "grid": 343, "disjoint": 183},
             "note": "counted at zero renders before the pair code (the review's N2), 2026-12-02"}

BOARD_WHOLE = ("BKS", "The Laminar Flow", "Aimee Norwich")      # board/screen DI bands, out whole for both nets
LENDER_BANDS = ("Forkupines", "Hazael", "The Travelling Band", "Dunning Kruger")   # the board's lender sessions' bands
HEAVY_BANDS = ("Storm Of Particles", "Ale Lak")                  # cc_build.HEAVY_BANDS: the DI scope (no metal)
BACKING_BANDS = {"one": ("Silona", "Chris Durban", "Peter White", "Boogie Snakes", "Lights Off Clarity"),
                 "two": ("Ronnie Jones", "Saturn Syndicate", "Tim Taler", "Hannes Keseberg")}
EXCLUSIONS = (
    ("eligible pool", "a DI file of the board's eligible pool (board.draw_pool on board.inventory: 58 files), a "
                      "superset of the board's 16 drawn, the screen's 20 and the 12 fresh clean songs (checked)"),
    ("board band", "a DI of BKS, The Laminar Flow or Aimee Norwich (whole bands)"),
    ("lender", "a DI of a board or screen lender session or its band"),
    ("sealed", "a DI, unit, band or session on a sealed list (board.SEALED_LISTS: ladder-ear sitting 2, the route-3 "
               "fresh draw, V-real, the reserve, NS)"),
    ("out band", "Silent Waves or Drowning (board.OUT_BANDS), by band or path"),
    ("heavy band", "a heavy band's DI (cc_build.HEAVY_BANDS: the DI scope, no metal)"),
    ("own player", "the net's own songs' GOAT players, whole (O1)"),
)
LABEL_RULE = {
    "source": "stored C2 and C2r labels (ladder_ear.labels on C3r's state) that the board's draw can never use as a "
              "truth: the capture sets' labels (board.label_rows' 'outside GOAT, BKS and the panel', 319) and the "
              "crunch labels above their set's median drive (85)",
    "out": "the 227 labels the board can draw as truths; a label of no class or high gain; any label with a time effect "
           "on (board.time_effects_on: the board's truths have none; an amp's own spring reverb is not a time effect "
           "and stays, as on the truths)",
    "draw": "60% crunch and 40% clean, amps a third each, seeded per pair; a label of the window's own DI file never",
}
LABEL_SHARES = {"crunch": 0.6, "clean": 0.4}
MIN_LABELS = 150
BACKING_RULE = {
    "stems": "a backing section is the sum of a session's non-guitar, no-vocal tracks that passed the stem scan, at "
             "their session gains, 10 s on the song's grid, active (no silent half)",
    "sessions": "group one's from BACKING_BANDS['one'], group two's from BACKING_BANDS['two']: sessions the board can't "
                "lend from and no October net trained on (K3's bands, checked against D0's k3.json)",
    "own_session": "a window is never mixed into a backing of its own session or band (the review's amendment 6)",
}
MIN_BACKING_SESSIONS = 3                 # a group
LEAK_KINDS = ("di_file", "session", "player", "lender_session", "label", "own_session", "selection")
LEAK_RULE = ("leak.json: every board, screen and eligible-pool song against its net's training rows by DI file, "
             "session, player, lender session and label; every pair against its own session (own_session); and one "
             "row of kind 'selection' per net (the review's amendment 5: its kept step was chosen on the other group, "
             "the players it rebuilds). Any hit but 'selection' stops the run before any render")
SELECTION_NOTE = ("each song's net never trained on its player; its stopping step was chosen on that player's other "
                  "recordings, never on board, screen or fresh files")


def goat_item_out(meta, track, di, excl):
    """(Pure.) Why a GOAT item gives no window, or None. meta: GOAT's metadata row ({player, tuning_class}); track:
    `clean_di.measure_di`'s track record; di: the item's DI key; excl: `exclusion_sets`' sets."""
    if meta.get("tuning_class") != GOAT_TUNING:
        return f"not {GOAT_TUNING} tuning"
    if track.get("near_fs"):
        return "near full scale"
    return di_out(di, band=f"GOAT {meta.get('player')}", session=di, excl=excl)


def di_out(di, band, session, excl, unit=None):
    """(Pure.) The first exclusion (EXCLUSIONS' names) a training DI hits, or None. excl: {"eligible": DI files,
    "sealed_dis": DI files, "sealed_units": units, "sealed_bands": bands, "sealed_sessions": sessions, "lender_sessions":
    sessions}; the band lists are this module's."""
    low = f"{di} {band} {session}".lower()
    if di in excl.get("eligible", ()):
        return "eligible pool"
    if band in BOARD_WHOLE:
        return "board band"
    if band in LENDER_BANDS or session in excl.get("lender_sessions", ()):
        return "lender"
    if (di in excl.get("sealed_dis", ()) or band in excl.get("sealed_bands", ()) or
            session in excl.get("sealed_sessions", ()) or (unit is not None and unit in excl.get("sealed_units", ()))):
        return "sealed"
    if band in B.OUT_BANDS or any(b.lower().replace(" ", "") in low.replace(" ", "") for b in B.OUT_BANDS):
        return "out band"
    if band in HEAVY_BANDS:
        return "heavy band"
    return None


def passing_windows(rows, track, flags, min_start_s=GOAT_MIN_START_S):
    """(Pure.) Every passing grid window's start (s) by `pipeline_fix.goat_window`'s filter. flags(row, track) ->
    (flags, tags): `clean_di.section_flags` (passed in, so this stays pure)."""
    return sorted(r["start_s"] for r in rows if r.get("passes_activity") and r["start_s"] >= min_start_s
                  and not (r.get("clip_runs") or r.get("dropouts") or r.get("hard_cuts"))
                  and not flags(r, track or {})[0])


def cap_windows(by_item, per_item=GROUP_ONE_PER_ITEM, total=GROUP_ONE_MAX, seed=0):
    """(Pure.) Group one's cap: at most `per_item` windows an item (a seeded pick per item), then at most `total` in
    all (a seeded pick). by_item: {item: [start_s]}. -> {item: sorted starts}."""
    import random

    out = {}
    for it in sorted(by_item):
        ws = sorted(by_item[it])
        out[it] = sorted(random.Random(f"{seed}|cap|{it}").sample(ws, min(per_item, len(ws))))
    flat = [(it, s) for it in sorted(out) for s in out[it]]
    if len(flat) > total:
        keep = set(random.Random(f"{seed}|total").sample(flat, total))
        out = {it: [s for s in ss if (it, s) in keep] for it, ss in out.items()}
    return {it: ss for it, ss in out.items() if ss}


def label_out(lb, info, board_labels):
    """(Pure.) Why a stored label may not be a training preset, or None. lb: {unit, amp, settings, cls}; info: its
    unit's pool record or None; board_labels: the board's drawable labels' (unit, amp) keys."""
    if (lb["unit"], lb["amp"]) in board_labels:
        return "a label the board can draw as a truth"
    cls = lb.get("cls") or (info or {}).get("cls")
    if cls not in B.CLASSES:
        return "no class, or high gain"
    if lb.get("amp") not in B.AMPS:
        return "an amp outside the board's three"
    if B.time_effects_on(lb.get("settings") or {}):
        return "a time effect on"
    if (info or {}).get("band") in B.OUT_BANDS:
        return "Silent Waves or Drowning"
    return None


def backing_out(window, section):
    """(Pure.) The review's amendment 6: why a backing section may not carry a window, or None. window, section:
    {"session", "band"}."""
    if section["session"] == window["session"] or (section.get("band") and section["band"] == window.get("band")):
        return "the window's own session or band (amendment 6)"
    return None


def leak_hits(songs, rows):
    """(Pure.) The leak table's hits. songs: [{tag, net, di, session, player, lender_session, label}] (the board,
    screen and eligible-pool songs, each with the net that rebuilds it); rows: [{net, di, session, player, band,
    label, backing_session}] (each net's training pairs). -> [{kind, tag, net, value}] for every kind but 'selection'
    (a hit stops the run)."""
    by = {}
    for r in rows:
        x = by.setdefault(r["net"], {"di_file": set(), "session": set(), "player": set(), "lender_session": set(),
                                     "label": set()})
        x["di_file"].add(r["di"])
        x["session"].add(r["session"])
        x["session"].add(r.get("backing_session"))
        if r.get("player"):
            x["player"].add(r["player"])
        x["lender_session"].update({r["session"], r.get("backing_session")})
        x["label"].add(r["label"])
    out = []
    for s in songs:
        x = by.get(s["net"]) or {}
        for kind, val in (("di_file", s.get("di")), ("session", s.get("session")), ("player", s.get("player")),
                          ("lender_session", s.get("lender_session")), ("label", s.get("label"))):
            if val is not None and val in x.get(kind, ()):
                out.append({"kind": kind, "tag": s["tag"], "net": s["net"], "value": val})
    for r in rows:
        if r.get("backing_session") is not None and (r["backing_session"] == r["session"] or
                                                     (r.get("backing_band") and r.get("backing_band") == r.get("band"))):
            out.append({"kind": "own_session", "tag": r.get("pair"), "net": r["net"], "value": r["session"]})
    return out


def selection_rows():
    """(Pure.) leak.json's 'selection' rows (the review's amendment 5), one per net: stated, never a stop."""
    return [{"kind": "selection", "net": n, "validates_on": GROUP_OF_NET[n]["validates_on"],
             "rebuilds": "GOAT player 1's songs" if n == NET_NO1 else "every other song (GOAT 2 and 4, BKS, the panel)",
             "says": SELECTION_NOTE, "stops": False} for n in NETS]


def net_for(player):
    """(Pure.) ASSIGN_RULE: the net that never trained on a song's DI player."""
    return NET_FOR_PLAYER.get(player, NET_NO24)


# --- the pair recipe (plan 3.2, 3.4; N4) ---------------------------------------------------------------------------------

PAIR_SEED = B.BOARD_SEED + 6             # the pairs' draws (labels, backings, mix draws, group one's cap): the
#                                         board's seed family (+3 the screen, +4 carrier ties, +5 a stopped page)
PER_WINDOW = {"one": 3, "two": 6}        # presets and backings a window (group two: 2 amps x 3)
MIX = {"g2r_db": (-6.0, 4.0), "mid_lufs": (-17.0, -10.0), "master_p": 0.4, "pan": (-0.15, 0.15)}
MIX_RULE = ("the render levelled (pipeline_fix.dfix_level) and panned (preset_ladder.place) into the backing at a "
            "guitar-to-rest ratio drawn uniform in g2r_db (board place.json's target_to_rest_db), the mix scaled so its "
            "mid sits at mid_lufs, mastered with probability master_p (preset_ladder.master with "
            "direct_stems.master_draw's chain on the pair's own seeded id), the mono mid (L+R)/2 taken: "
            "preset_ladder.mixdown and master, as the board builds its songs")
TARGET_RULE = ("song_bank.measure(the window's DI section) (the board's DI form: 492,000 samples, average-fold2, -22.9 "
               "LUFS, the +-15 dB clip), trimmed as the render is (0.25 s to 10.25 s): 480,000 samples on the DI's "
               "own timeline (the stem sits about 52 samples later: the plugin's latency, kept on both sides)")
INPUT_RULE = ("the X-LANCE stem of the mix's mid as float32, by the product's own call (direct_stems.stem_separator("
              "trusted_data.SEP, device)), as product_path separate reads a 10-s window")
RENDER_RULE = ("board.render_preset(the window's DI section as song_bank.measure levels it, the label's preset): fresh "
               "and primed in its own process, trimmed to 10 s, mono; a label with a time effect on refuses; each render "
               "process holds a board render slot (board_model.render_blockers sees it)")
COUNTS = {"windows": {"one": 305, "two": 343}, "pairs": {"one": 915, "two": 2058, "all": 2973},
          "renders": 2979, "renders_split": {"pairs": 2973, "p3_rerenders": 6}, "separations": 2973,
          "product_checks": 3, "rates": "renders 6,400 an hour on 3 processes (about 28 min); separations 4.6 s a stem "
                                        "on MPS, about 1,350 an hour with the CPU worker (about 2 h 12 min)",
          "note": "N4: one render per pair, plus P3's six fresh re-renders; one separation per pair, plus P4's three "
                  "product-path checks. The counts follow N2's grid windows (the plan's sizing assumed fewer)"}

# --- the checks (plan section 4; the review's amendment 2) --------------------------------------------------------------

P1 = {"min_windows": MIN_WINDOWS, "min_labels": MIN_LABELS, "crunch_share": LABEL_SHARES["crunch"],
      "min_backing_sessions": MIN_BACKING_SESSIONS, "leak": "all clear (selection rows aside)",
      "replan": "plan.json re-derives to the same sha256"}
P2 = {"lufs": -22.9, "lufs_tol": 0.1, "finite": True, "backing": "no guitar or vocal track in any backing section; "
                                                                 "none silent"}
P3 = {"refused_max_share": 0.10, "rerenders": 6, "rerender_db": -60.0, "lag_pairs": 30, "lag_median": 52,
      "lag_median_tol": 2, "lag_within": 4, "lag_within_min": 27,
      "rule": "every render done or refused with a reason, refusals at most 10%; six seeded fresh re-renders through "
              "board.render_preset agree to -60 dB; on 30 seeded pairs the render sits after its DI by a median of "
              "52 +- 2 samples and at least 27 of 30 lags are within +-4 of 52 (amendment 2)"}
P4 = {"lag_band_hz": 2000.0, "lag_lo": 40, "lag_hi": 80, "lag_min_share": 0.95, "rebuilds": 12, "product_checks": 3,
      "product_db": -60.0,
      "rule": "stems finite, full length, not silent; the stem sits 40-80 samples after the DI below 2 kHz on at least "
              "95% of pairs (the rest dropped and counted); twelve seeded mixes rebuild to the same sha256; three "
              "seeded pairs through `product_path separate --start 0` on the pair's own separator device, from a "
              "float32 WAV of the mix, match the stored stem to -60 dB (amendment 2); then data.json"}
P5 = {"mps_cpu_val_rel": 0.005, "grad_rel_l2": 0.01, "grad_cos": 0.999,
      "rule": "before training: step-0 validation on MPS within 0.5% of the CPU's; the first batch's whole flattened "
              "gradient on MPS against the CPU's at relative L2 error at most 1% and cosine at least 0.999 (amendment "
              "2); step 0 beats the input-as-DI baseline. During: loss finite and falling, validation moving. After: "
              "the kept step is not 0 (a kept step 0 on either net is BRDT-stopped: amendment 4)"}
CALIBRATION_RULE = ("the smoke run (amendment 3) measures each threshold's quantity on real data (P3's lags and "
                    "re-render differences, P4's lags and product-path differences, P5's MPS-CPU errors) and records "
                    "them in calibration.json beside the declared thresholds; a threshold the smoke data would trip goes "
                    "to the orchestrator before review A, never silently widened")


def db_diff(a_rms, diff_rms):
    """(Pure.) 20 log10(rms of the difference / rms of the reference); -inf when equal."""
    if diff_rms <= 0:
        return -math.inf
    return 20 * math.log10(diff_rms / max(a_rms, 1e-30))


def lag_check(lags, median=P3["lag_median"], tol=P3["lag_median_tol"], within=P3["lag_within"],
              need=P3["lag_within_min"], n=P3["lag_pairs"]):
    """(Pure.) P3's lag rule (amendment 2): the median of `n` lags within +-tol of `median`, and at least `need` of them
    within +-within of it. -> (passes, numbers)."""
    xs = sorted(int(x) for x in lags)
    if len(xs) != n:
        return False, {"lags": len(xs), "want": n}
    med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    close = sum(abs(x - median) <= within for x in xs)
    return abs(med - median) <= tol and close >= need, {"median": med, "within": close, "of": n}


def stem_lag_ok(lag, lo=P4["lag_lo"], hi=P4["lag_hi"]):
    """(Pure.) P4: the stem sits lo-hi samples after its DI below 2 kHz."""
    return isinstance(lag, int) and not isinstance(lag, bool) and lo <= lag <= hi


def refused_ok(done, refused, max_share=P3["refused_max_share"]):
    """(Pure.) P3: refusals at most `max_share` of the renders."""
    n = done + refused
    return n > 0 and refused / n <= max_share + 1e-12


def grad_check(rel_l2, cos, max_rel=P5["grad_rel_l2"], min_cos=P5["grad_cos"]):
    """(Pure.) P5's gradient rule (amendment 2): the whole flattened gradient on MPS against the CPU's."""
    return (rel_l2 is not None and cos is not None and math.isfinite(rel_l2) and math.isfinite(cos) and
            rel_l2 <= max_rel and cos >= min_cos)


# --- the smoke run's calibration (the review's amendments 2 and 3; ledger phase_board_retrain_calibration) ---------------
#
# The smoke run (2026-12-02, 12 pairs on real data) tripped the declared lag rules of P3 and P4. Review A (2026-12-02,
# A1) decided the rules below: `estimate_lag` (a plain cross-correlation, 80 Hz-2 kHz) follows the cab and EQ's
# low-frequency group delay (45-311 samples on the 36 board and screen truths), while GCC-PHAT below 2 kHz
# (`rank_margin.gcc_lag`, P7's estimator) measures the delay itself (46-86 on the truths). P3 reads the render's delay
# by GCC-PHAT; P4 reads each stem against its own render (0 on every smoke pair), with no band on the DI lag. Both DI
# lags (cross-correlation and GCC-PHAT) are kept beside as diagnostics. Every other threshold stands as declared.
KEY_CALIBRATION = KEY + "_calibration"
CALIBRATED = {
    "render_lag_estimator": "rank_margin.gcc_lag(render, di[TRIM:TRIM + N_SEC], below_hz=2000) (GCC-PHAT, P7's)",
    "render_lag_band": [40, 120], "render_lag_min_within": 29, "render_lag_pairs": 30,
    "stem_lag_estimator": "analysis.aligned.estimate_lag(stem, [the pair's own render])",
    "stem_minus_render_tol": 4, "stem_lag_min_share": 0.95,
    "p3_rule": "at least 29 of 30 seeded renders have a GCC-PHAT lag below 2 kHz against their DI of 40-120 samples (a "
               "ValueError counts as out); replaces 'median 52 +- 2, 27 of 30 within +- 4'",
    "p4_rule": "a pair passes when its stem's lag against its own render is within +-4 of 0; at least 95% of pairs pass, "
               "the rest dropped and counted; no band on the DI lag; replaces 'the stem 40-80 samples after the DI'",
    "diagnostics": "both DI lags (cross-correlation and GCC-PHAT) of every checked render and stem, in calibration.json "
                   "and data.json; never a check",
    "kept": "P2 (-22.9 LUFS within 0.1 on the measured section), P3's refusals and -60 dB re-renders, P4's whole stems, "
            "twelve rebuilds and -60 dB product-path checks: all as declared",
}
SMOKE = {"pairs": 12, "windows": 6,
         "render_lags_xcorr": [53, 54, 64, 73, 77, 77, 85, 101, 103, 106, 108, 116],
         "render_lags_gcc_phat": "55-73 (12 of 12; review A's re-measure)",
         "board_truth_lags": "cross-correlation 45-311, GCC-PHAT 46-86 on the 36 board and screen truths (review A)",
         "stem_minus_render": [0] * 12, "rerender_db_max": -150.15, "product_db": "-inf on 3 of 3 (bit-identical)",
         "rebuilds_equal": "12 of 12", "window_lufs": [-22.9, -22.9], "window_lufs_trimmed": [-23.12, -22.72],
         "bank_activity_min": 0.84, "devices": {"mps": 8, "cpu": 4},
         "times": "12 renders in 19 s on 3 shards; 12 stems in 33 s on the two workers together (8 MPS, 4 CPU)"}


def render_lag_check(lags, c=CALIBRATED):
    """(Pure.) The calibrated P3 lag rule on the GCC-PHAT lags (None: a ValueError, counted as out). The smoke run scales
    29 of 30 to its own count. -> (passes, numbers)."""
    xs = list(lags)
    n = len(xs)
    lo, hi = c["render_lag_band"]
    need = c["render_lag_min_within"] if n == c["render_lag_pairs"] else \
        math.ceil(c["render_lag_min_within"] / c["render_lag_pairs"] * n)
    within = sum(isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi for x in xs)
    return n > 0 and within >= need, {"within": within, "of": n, "need": need, "band": [lo, hi]}


def stem_lag_ok2(stem_vs_render, c=CALIBRATED):
    """(Pure.) The calibrated P4 rule on one pair: the stem's lag against its own render within +-tol of 0."""
    x = stem_vs_render
    return isinstance(x, int) and not isinstance(x, bool) and abs(x) <= c["stem_minus_render_tol"]


A2_SCOPE = ("review A's A2, scoped by a delegated decision agent (2026-12-02, handover p1-labels-decision.md; the "
            "user's standing instruction of 2026-11-23 on technical calls): a label of a BOARD_WHOLE band is refused "
            "whatever its set; a GOAT, BKS or panel label on a board DI file (the eligible pool or a drawn song's DI) "
            "is refused; a capture-set label on a board DI file is kept (its fit target is an amp capture, never a "
            "truth's tone). P1's minimum stays 150 labels; the count review A measured is 163")


P2_POOL = {
    "by": "the orchestrator (technical, 2026-12-02), after the real pairs stage stopped at P2 (5 of 648 windows at -23.00 "
          "to -23.10 LUFS; 1 of 94 backing sections at 0.778 active on half A); P2's thresholds unchanged",
    "windows": "the pool measures every capped window's section (song_bank.measure, the board's DI form) and drops a "
               "window that misses -22.9 LUFS +- 0.1, counted in pool.json; likely cause: song_bank.measure's +-15 dB "
               "clip (the measure-step clip fault), which the board's own DIs carry too",
    "backings": "the pool's activity screen reads the bank's own panned mix (preset_ladder.assemble with the section's "
                "seeded pans), so the plan never draws a section that P2 would fail; a fix, before the plan's seal",
}


NO_LIMITS = {
    "by": "the orchestrator (2026-12-02), applying the user's standing rule (no arbitrary predefined limits: each step "
          "goes as far as the evidence allows) to the data steps still to run (P3, P4); nothing sealed changes",
    "stops": "real faults only: a leak hit; broken audio (non-finite, silent, wrong length); a pair neither rendered nor "
             "refused, or rendered and kept but never built (a crash); disk",
    "drops": "items failing a quality check are dropped and counted: refused renders; renders whose GCC-PHAT lag is "
             "outside 40-120 samples (every render measured); stems off their own render by more than +-4 samples",
    "reports": "never a stop: the refusal share, the re-render difference, the 29-of-30 ratio, the 95% stem share, the "
               "mix rebuild check, the product-path difference",
}


def calibration_declaration():
    """`phase_board_retrain_calibration`'s code-built part (a test holds the ledger equal)."""
    return json.loads(json.dumps({"key": KEY_CALIBRATION, "amends": KEY + " checks P3 and P4 (the lag rules only)",
                                  "rules": CALIBRATED, "smoke": SMOKE, "a2_scope": A2_SCOPE,
                                  "p2_pool": P2_POOL, "no_limits": NO_LIMITS}))


# --- the trainer on the CPU (ledger phase_board_retrain_trainer_cpu; decided by the orchestrator, 2026-12-02) ----------
#
# The smoke run's MPS training stopped at P5: the first batch's whole gradient on MPS was 1.31% off the CPU's (limit 1%;
# cosine 0.99995). Calibrated on 8 real smoke batches with fold 0 against a CPU float64 reference: the CPU float32
# gradient itself is 0.2-1.6% off it, and MPS carries a repeatable error in the last decoder biases' gradients (one batch
# 6.1% off, cosine 0.998). A CPU training step measured about as fast as October's MPS rate. So the trainer runs on the
# CPU; the MPS-against-CPU checks of P5 do not apply there; every other rule of TRAIN, STOPS and P5 stands.
KEY_TRAINER_CPU = KEY + "_trainer_cpu"
TRAINER_CPU = {
    "device": "cpu", "was": "mps", "threads": 6,
    "threads_why": "the Mac's 6 performance cores (8 cores: 6 performance, 2 efficiency); torch.set_num_threads and "
                   "OMP_NUM_THREADS",
    "p5": "the two MPS-against-CPU checks (step 0's validation, the first batch's gradient) do not apply on the CPU and "
          "are recorded as not run; step 0 must still beat the input-as-DI baseline; a kept step 0 is still the R4 stop",
    "beside": "training never runs beside a render or a separation (the CPU worker included): the chain's train stage "
              "needs data.DONE, and the trainer waits until no render slot holder, render server, board render or msst "
              "venv python (a separation) runs, its own launcher shells aside",
    "kept": "every other number and rule of TRAIN, KEEP_REL, EARLY, STOPS and P5, the interpreter (the msst venv) and "
            "the budget (at most 4,500 steps a net)",
}
TRAINER_CPU_SMOKE = {
    "mps_run": {"val0_mps": 6.2436, "val0_cpu": 6.2436, "val0_rel": 9.5e-08, "input_as_di": 14.6378,
                "grad_rel_l2": 0.01308, "grad_cos": 0.99995, "stopped": "P5 (the declared gradient limit 1%)"},
    "calibration_8_batches": {"cpu32_vs_cpu64_rel_l2": [0.0023, 0.0159], "mps_vs_cpu64_rel_l2": [0.0005, 0.0606],
                              "mps_vs_cpu32_rel_l2": [0.0021, 0.0662], "worst_mps_cos": 0.99817,
                              "worst_where": "the last decoder biases' gradients (dec.4.2.bias, dec.4.0.bias), repeatable"},
    "cpu_rate": {"step_s": [0.99, 1.03], "threads": 6, "validation_192_crops_s": 9,
                 "october_mps_steps_per_s": 1.08},
    "cpu_smoke": {"steps": 20, "val_every": 10, "net_1_val": [6.244, 6.207, 6.139], "net_24_val": [8.647, 8.612, 8.515]},
}


def trainer_cpu_declaration():
    """`phase_board_retrain_trainer_cpu`'s code-built part (a test holds the ledger equal)."""
    return json.loads(json.dumps({"key": KEY_TRAINER_CPU, "amends": KEY + " training: the trainer's device and P5's MPS "
                                  "checks", "decided_by": "the orchestrator (technical), 2026-12-02",
                                  "rules": TRAINER_CPU, "smoke": TRAINER_CPU_SMOKE}))


# --- the step cap is not a hard stop (ledger phase_board_retrain_soft_cap; the orchestrator's call, 2026-12-02) ----------
#
# The user's standing rule, restated 2026-12-02: no arbitrary predefined limits; follow the evidence (memory notes
# learn-from-improvements and no-fixed-render-limit). So the 4,500-step cap no longer ends a run that still improves: at
# 4,500 the run goes on, at the cosine's end rate, for as long as the early-stop rule allows (a 0.2% gain within the last
# 1,500 steps); it ends by that rule or by a real fault.
KEY_SOFT_CAP = KEY + "_soft_cap"
SOFT_CAP = {
    "steps": 4500,                       # TRAIN["max_steps"] (defined below; a test holds them equal)
    "rule": "at the step cap a run ends only if the early-stop rule holds there (no 0.2% gain for 1,500 steps); "
            "otherwise it goes on while it improves and ends at the early stop; the learning rate stays at lr_end after "
            "the cap (the cosine's end)",
    "faults": "the real-fault stops stay as declared: non-finite gradients past the reload limit, divergence, the disk "
              "guard, a crash or a signal",
    "kept_step_0": "a finished run that keeps step 0 is reported with its validation curve, not read as the route's end; "
                   "it still means no new net for the board stage (the R4 stop record carries the curve)",
    "smoke": "the smoke root's --steps stays a hard stop (a scratch run's budget, never a result)",
    "why": "the user's standing rule (no arbitrary predefined limits; follow the evidence), restated 2026-12-02",
}


def soft_cap_declaration():
    """`phase_board_retrain_soft_cap`'s code-built part (a test holds the ledger equal)."""
    return json.loads(json.dumps({"key": KEY_SOFT_CAP, "amends": KEY + " training: the step cap (max_steps)",
                                  "decided_by": "the orchestrator, applying the user's standing rule, 2026-12-02",
                                  "rules": SOFT_CAP}))


# --- the training recipe and its stops (plan 3.5, section 5; R4, R7) -------------------------------------------------------

START_NET = R.NET_PATH.format(f=0)       # under the data root: October C′ fold 0, read only
START_SHA = R.NETS[0]
PROTECTED = ("learn/direc-sep/", "learn/rebuild-gap/")   # the trainer refuses any output under these (amendment 7)
TRAINER = {"interpreter": "the msst venv (tools/msst-venv under the data root): torch and pytest in one place; every "
                          "msst-venv python is an MPS job to real_song_exam.mps_jobs, so the trainer is seen by every "
                          "waiter (the review's amendment 3: one training interpreter; the MPS gradient test runs with "
                          "it)",
           "device": "mps", "loss_device": "cpu (direc.mrstft moves MPS tensors: the MPS stft gradient bug)"}
TRAIN = {"arch": "direc.build_model() defaults, 9,783,105 parameters, unchanged; direc.py is not edited",
         "start": START_NET, "start_sha256": START_SHA, "loss": "100 L1 plus the multi-resolution STFT "
                                                                "(direc.training_loss), on the CPU",
         "batch": 12, "crop_s": 3.0, "optimiser": "AdamW", "lr_peak": 1e-4, "warmup_steps": 200, "lr_end": 2e-5,
         "max_steps": 4500, "schedule": "linear warm-up to lr_peak over warmup_steps, then cosine to lr_end at max_steps",
         "augment": "C′'s tilt and bell on the input, noise on half the batches; no imitated bleed",
         "val_every": 250, "val_crops": 192, "val_seed": PAIR_SEED + 1,
         "validation": "192 fixed seeded crops from the other group's pairs (GROUP_OF_NET), at step 0 and every 250",
         "keep": "the best validation step, step 0 included: a later step replaces it only when it is lower by more "
                 "than 0.2% (KEEP_REL); declared before training, never chosen on board songs",
         "early_stop": "no gain under the 0.2% rule for 1,500 steps, after at least 1,500 steps",
         "checkpoints": "last.pt every 250 steps, a numbered copy every 500, best.pt on each gain, all written "
                        "atomically (temp then rename); SIGTERM saves last.pt and exits cleanly",
         "seed": 0}
KEEP_REL = 0.002
EARLY = {"patience": 1500, "min_steps": 1500}
STOPS = {"nonfinite": {"skip": True, "run": 25, "share": 0.20, "window": 200, "max_reloads": 5,
                       "rule": "a non-finite gradient skips the step; after 25 in a row, or more than 20% of the last "
                               "200, reload the last good checkpoint with a fresh optimiser; after 5 reloads stop and "
                               "keep best.pt"},
         "divergence": {"factor": 1.15, "checks": 2, "after_step": 500,
                        "rule": "validation above 1.15 x its step-0 value at two checks in a row after step 500 stops, "
                                "keeping best.pt"},
         "disk": {"guard_gb": B.DISK_GUARD_GB, "rule": "under the guard at a checkpoint write: a clean stop, logged as "
                                                       "DISK GUARD"},
         "cap": {"steps": 4500},
         "protect": {"paths": list(PROTECTED), "rule": "the trainer refuses an output path under learn/direc-sep/ or "
                                                       "learn/rebuild-gap/; it reads fold0.pt read only and checks its "
                                                       "sha256 before and after training (amendment 7)"},
         "morning": "killing the trainer's recorded PID leaves best.pt and last.pt usable; nets.json may then be written "
                    "from best.pt, flagged 'stopped early'"}


def output_refusal(path, data_root):
    """(Pure.) Amendment 7: why the trainer may not write `path`, or None."""
    p = pathlib.Path(path).expanduser().resolve()
    d = pathlib.Path(data_root).expanduser().resolve()
    for sub in PROTECTED:
        q = (d / sub).resolve()
        if p == q or q in p.parents:
            return f"{p} is under {sub}: C′'s only copy (amendment 7)"
    return None


def keeps(best, new, rel=KEEP_REL):
    """(Pure.) The keep rule: does validation `new` replace the kept `best`? Lower by more than `rel` of it."""
    return best is None or (math.isfinite(new) and new < best * (1 - rel))


def nonfinite_action(history, reloads, s=STOPS["nonfinite"]):
    """(Pure.) The non-finite rule on `history` (True: the step's gradient was non-finite, newest last) and the reloads
    so far. -> "ok" | "reload" | "stop"."""
    run = 0
    for x in reversed(history):
        if not x:
            break
        run += 1
    last = history[-s["window"]:]
    hit = run >= s["run"] or (len(last) >= s["window"] and sum(last) > s["share"] * s["window"])
    if not hit:
        return "ok"
    return "stop" if reloads >= s["max_reloads"] else "reload"


def diverged(vals, s=STOPS["divergence"]):
    """(Pure.) The divergence rule on validation checks [(step, value)], step 0 first."""
    if not vals or vals[0][0] != 0:
        return False
    v0 = vals[0][1]
    late = [v for st, v in vals if st > s["after_step"]]
    return len(late) >= s["checks"] and all(v > s["factor"] * v0 for v in late[-s["checks"]:])


def early_stop(vals, rel=KEEP_REL, e=EARLY):
    """(Pure.) Early stopping on validation checks [(step, value)]: no gain under the keep rule for `patience` steps,
    after at least `min_steps`."""
    if not vals:
        return False
    best_step, best = None, None
    for st, v in vals:
        if keeps(best, v, rel):
            best_step, best = st, v
    last = vals[-1][0]
    return last >= e["min_steps"] and last - best_step >= e["patience"]


def kept_step(vals, rel=KEEP_REL):
    """(Pure.) The kept step under the keep rule. vals: [(step, value)], in order."""
    best_step, best = None, None
    for st, v in vals:
        if keeps(best, v, rel):
            best_step, best = st, v
    return best_step


# --- the board run (plan 3.6; section 4 P7-P9) ----------------------------------------------------------------------------

ASSIGN_RULE = {
    "rule": "a song whose true DI is GOAT player 1's takes stemfit-no1 (it never trained on player 1); every other song "
            "(GOAT players 2 and 4, BKS, the panel) takes stemfit-no24",
    "reads": "the song's DI player only, as D0's fold choice read the backing session: leak avoidance, no answer "
             "information; `assign` is the only step that reads it, and says so; sealed before any carrier",
    "expected": {NET_NO1: 19, NET_NO24: 16},
}
ROOTS = {"board": "the board root (15 live built songs: 12 open and 3 spares)",
         "screen": "the screen root (20 songs, board_search.screen_root)"}
SONGS = {"board": 15, "screen": 20, "all": 35}
PREVIEW_RULE = {
    "when": "after nets.json is sealed, zero renders: each song's stem through its net (direc.rebuild, the recipe of "
            "board_rebuild with no re-EQ), levelled, and the board's carrier rule plus D0's broken-output list",
    "broken": ["finite", "length and rate kept", "-22.9 LUFS", "not silent", "not a copy of the stem", "onsets within "
               "10 ms of the stem's", "the rebuild 40-80 samples early against the stem below 2 kHz"],
    "seal": "preview.json's sha256 into phase_board_retrain_preview before the plan; rebuild-di and carriers must "
            "reproduce it (any difference stops)",
}
RE_EQ = None                             # brd-rebuild-2: no re-EQ (the target is average-fold2's form already)
CARRIER_STOP = 11                        # 11 or more of the 35 carriers failing stops (BRDT-stopped)
LAG_FLAG_SAMPLES = R.LAG_FLAG_SAMPLES    # the first two songs' lags within +-96 samples, else stop
SEARCH_RULE = {**R.SEARCH_RULE,
               "carrier": "the song's carrier rebuilt by its assigned net (assign.json), levelled and checked",
               "first": "the first two songs in tag order, board root first, run alone first (--first 2)",
               "inputs": "entry_inputs, brd-model's sealed preset and run folder, assign.json, nets.json; never "
                         "truth/, a board carrier, draw.json or a board score (a test runs the path with those readers "
                         "patched to raise)"}
EVALS = R.EVALS
FALLBACK_RULE = ("a song whose carrier fails or whose start refuses gets brd-model's sealed preset, named in "
                 "entry.json's fallbacks; it is left off the page and counted (O4), and counted as a tie in the "
                 "product row beside (the review's amendment 8c)")
STOP_CODE = "BRDT-stopped"
STOP_REASONS = (
    "the pairs: a P1-P4 check failed",
    "training: a kept step 0 on either net (the review's amendment 4)",
    "training: a P5 check failed",
    f"the preview: {CARRIER_STOP} or more of the 35 carriers fail",
    "rebuild-di or carriers differ from the sealed preview",
    f"a first-two song's lag estimate is beyond +-{LAG_FLAG_SAMPLES} samples",
    "refusals left after one rerun",
)
STOP_RULE = {"code": STOP_CODE, "key": KEY_STOP,
             "record": "STOPPED.json (the pairs and training stages) or <root>/retrain/stop.json (the board stage), "
                       "written once by the step that stops, with the reason and its numbers; its sha256 and the code "
                       "into phase_board_retrain_stop; every later step refuses while it stands",
             "next": "section 7 item 1, unless the orchestrator names a technical cause and a rerun under the same plan"}


def stop_record(reason, numbers, step):
    """(Pure.) The stop record's body (BRDT-stopped)."""
    if reason not in STOP_REASONS:
        raise SystemExit(f"{reason!r} is not one of {STOP_REASONS}")
    return {"schema": SCHEMAS["board_stop"], "code": STOP_CODE, "reason": reason, "step": step, "numbers": numbers,
            "next": STOP_RULE["next"]}


def kept_step_stop(kept):
    """(Pure.) Amendment 4: {net: kept step} -> a stop record when either net kept step 0, else None."""
    zero = sorted(n for n, k in kept.items() if k == 0)
    if zero:
        return stop_record(STOP_REASONS[1], {"kept_step": dict(sorted(kept.items())), "step_0": zero}, "nets")
    return None


def carrier_stop(failed, songs=SONGS["all"]):
    """(Pure.) The preview's stop: {tag: why} of failing carriers -> a stop record at CARRIER_STOP or more."""
    if len(failed) >= CARRIER_STOP:
        return stop_record(STOP_REASONS[3], {"failed": dict(sorted(failed.items())), "of": songs}, "preview")
    return None


# --- the read (plan 3.7; the review's amendments 4 and 8) ---------------------------------------------------------------

HOLD_HALF, HOLD_MEAN = S.HOLD_HALF, S.HOLD_MEAN
HOLD_RULE = ("by the score, before the page: on every searched song, ln(J0 of brd-rebuild-2 / J0 of brd-model) on half "
             "B: if its 90% jackknife interval lies wholly above zero and its mean is +0.10 or beyond, the page is not "
             "built unless the user asks (BRDT-held). The score never promotes an entry")
TIE_RATE = 1 / 11
POWER = {(n, s): v for n, row in ((24, (0.05, 0.269, 0.541, 0.683, 0.86, 0.961)),
                                  (29, (0.049, 0.302, 0.607, 0.753, 0.911, 0.982)),
                                  (35, (0.048, 0.338, 0.677, 0.82, 0.951, 0.994)))
         for s, v in zip((0.5, 0.6, 0.667, 0.7, 0.75, 0.8), row)}   # board.power(n, share, 1/11), the plan's table
POWER_TOL = B.POWER_TOL
PAGE_RULE = {
    "page": "brdt-1: every song where brd-rebuild-2 has a searched preset as a first hearing, plus 2 repeats (one clean, "
            "one crunch); three letters (brd-rebuild-2, brd-rebuild, brd-model), blind, the regular layout, ranks with "
            "ties; identical clips share a letter; letters balanced within class and, where it can, within class x "
            "session (N5); answers saved as you go",
    "deciding_row": "brd-rebuild-2 over brd-model, the all row of the first pair only, at 90%, coded by BRDT_TABLE",
    "beside": ["brd-rebuild-2 over brd-rebuild (section 7's branch)",
               "the recognition check: brd-rebuild over brd-model on brdt-1 against the same songs on brdr-1 and brdr-2 "
               "(amendment 8a)", "the product row: the fallback songs counted as ties (amendment 8c)",
               "clean and crunch", "by net, by session and by root", "the score with its halves", "the fallbacks, lags "
               "and offsets", "the repeats and the listening device"],
    "tell_user": "before the sitting: the songs were heard before (brdr-1, brdr-2), and two of the three clips "
                 "(brd-rebuild and brd-model) are the same as there (amendment 8d)",
    "fallbacks": "a fallback song is left off the page and counted (O4)",
}
SECTION7 = {
    1: "keep October C′; the confirmation page on the 12 fresh clean songs (about 4,500 renders, no training); if it "
       "does not confirm, the DI branch is parked and option 2 (a learned tone measure) is next",
    3: "one more round: more GOAT windows and a crunch-led preset draw (the data scaled once)",
}
SECTION7_RULE = ("the branch follows the coded cell and the ear only (amendment 4): item 1 for BRDT-stopped and "
                 "BRDT-held, and for BRDT-unknown or BRDT-below when the beside row brd-rebuild-2 over brd-rebuild is "
                 "not heard above; item 3 for BRDT-unknown or BRDT-below when it is heard above; BRDT-above and "
                 "BRDT-void have no section-7 branch. P6's losses never pick a branch, and the board is never skipped "
                 "on a loss comparison")
RECOGNITION_RULE = ("beside only: brd-rebuild over brd-model on brdt-1's songs that brdr-1 or brdr-2 played, against "
                    "those songs' earlier answers (the same clips); printed with the cell: the brdt-1 share, the "
                    "earlier share on the same songs, the songs whose preference flipped sign, and a flag when the "
                    "brdt-1 share lies above the pooled earlier 95% interval's upper end (0.843) or a third or more of "
                    "the untied songs flip")
POOLED_EARLIER = {"share": 0.672, "lo95": 0.502, "hi95": 0.843, "counts": "18/3/8"}

HOME_GROUND = (
    "Built songs only, with truths reachable in the plugin and the guitar alone in the window.",
    "The nets start from October weights trained on this plugin's renders, before the trusted-data rule.",
    "Training guitars come from the same dataset as most board songs, though never the same player for a given song.",
    "Each net's stopping step was chosen on the other group: the players it rebuilds, on their other recordings, never "
    "on board, screen or fresh files (the review's amendment 5).",
    "The target is the board's own levelled DI form.",
    "These songs were heard twice before and leaned toward this approach, so a win here repeats on used songs; the "
    "fresh clean songs and the real songs are the confirmation (provisional, the review's amendment 8b).",
    "Class and session are confounded.",
)
HOME_GROUND_NOTE = "home ground: " + " ".join(HOME_GROUND)


def brdt_states():
    """Every reachable state of BRDT_TABLE: a coded stop; the hold; the page's read states (read?, the all row's
    reading) with no real card (brdt-1 holds built songs only)."""
    return ([{"stopped": True}, {"stopped": False, "held": True}] +
            [{"stopped": False, "held": False, "read": r, "reading": x, "real": B.NO_REAL}
             for r in (False, True) for x in B.READINGS])


def brdt_table_problems(table=BRDT_TABLE):
    """(Pure.) BRDT_TABLE's guard over its 8 states, the current bests brd-rebuild-2 and brd-model."""
    return S.guard(table, brdt_states(), REBUILD2_BESTS)


def _unstopped(match):
    if isinstance(match, (list, tuple)):
        return tuple(_unstopped(m) for m in match)
    return {k: v for k, v in match.items() if k != "stopped"}


def section7(code, over_rebuild_reading=None):
    """(Pure.) Section 7's branch (amendment 4) from the coded cell and the beside row brd-rebuild-2 over brd-rebuild.
    -> {"item": 1 | 3 | None, "then": text or None}."""
    if code in ("BRDT-stopped", "BRDT-held"):
        item = 1
    elif code in ("BRDT-unknown", "BRDT-below"):
        item = 3 if over_rebuild_reading == B.HEARD_ABOVE else 1
    elif code in ("BRDT-above", "BRDT-void"):
        item = None
    else:
        raise SystemExit(f"{code!r} is not a BRDT cell")
    return {"item": item, "then": SECTION7.get(item)}


def home_ground_note():
    return {"table": "BRDT", "says": HOME_GROUND_NOTE, "items": list(HOME_GROUND)}


def product_row(cards, fallback_tags, pair=REBUILD2_PAIR):
    """(Pure apart from the interval helpers.) Amendment 8c, beside: the deciding pair's all row with each fallback song
    added as a tie (one song one vote). -> the row, or None with no song at all."""
    from learn import ladder_ear as LE

    a, b = pair
    use = [c for c in cards if not c.get("repeat") and c.get("heard")]
    cs = [{"id": c["tag"], "cluster": c["tag"], "heard": c["heard"], "item": c["item"], "j0": {a: 1.0, b: 1.0}}
          for c in use]
    tie = {"rank": 1, "close": None}
    cs += [{"id": t, "cluster": t, "heard": {a: tie, b: tie}, "item": {"letters": {"A": [a], "B": [b]}},
            "j0": {a: 1.0, b: 1.0}} for t in sorted(set(fallback_tags))]
    if not cs:
        return None
    r = LE.pair_row(cs, a, b)
    r.update({"fallback_ties": len(set(fallback_tags)), "note": "beside only: O4 leaves the fallbacks off the deciding "
                                                                 "row"})
    return r


def recognition_check(cards, earlier):
    """(Pure apart from the interval helpers.) Amendment 8a, beside: brd-rebuild over brd-model on brdt-1 against the
    earlier pages. earlier: {tag: preference in [0, 1]} (brdr-1 and brdr-2's first hearings, the same clips). -> the
    brdt-1 row on those songs, the earlier mean, the flips and the flag (RECOGNITION_RULE)."""
    from learn import ladder_ear as LE

    a, b = BESIDE_PAIRS["recognition"]
    use = [c for c in cards if not c.get("repeat") and c.get("heard") and c["tag"] in earlier]
    row = B.read_rows(use, a, b)["all"] if use else None
    now = {c["tag"]: LE.pref(c["heard"], a, b) for c in use if not LE.same_letter(c["item"], a, b)}
    flips = sorted(t for t, v in now.items() if v != 0.5 and earlier[t] != 0.5 and (v > 0.5) != (earlier[t] > 0.5))
    untied = sum(1 for t, v in now.items() if v != 0.5 and earlier[t] != 0.5)
    before = sum(earlier[t] for t in now) / len(now) if now else None
    share = (row or {}).get("share")
    flag = bool((share is not None and share > POOLED_EARLIER["hi95"]) or (untied and 3 * len(flips) >= untied))
    return {"row": row, "earlier_share": before, "songs": len(now), "flips": flips, "untied": untied, "flag": flag,
            "rule": RECOGNITION_RULE}


def brdt_outcome(cards, n_first, stopped=None, held=False, hold=None, fallbacks=(), earlier=None,
                 sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brdt-1's coded outcome. stopped: the stop
    record (BRDT-stopped, no card read); else `board_search.held_outcome` on BRDT_TABLE's unstopped view (held True:
    BRDT-held), the deciding pair brd-rebuild-2 over brd-model; re-coded on the full table (the two must agree). Beside:
    brd-rebuild-2 over brd-rebuild (section 7's branch), the recognition check (earlier given), the product row
    (fallbacks as ties). Every cell carries the home-ground note and section 7's branch. A real card refuses."""
    note = home_ground_note()
    if stopped is not None:
        state = {"stopped": True}
        code = S.table_code(state, BRDT_TABLE)
        cell = next(c for c in BRDT_TABLE if c["code"] == code)
        return {"code": code, "then": cell["then"], "best": cell["best"], "state": state, "stop": stopped,
                "home_ground": note, "section7": section7(code)}
    if any(c.get("kind") == "real" for c in cards):
        raise SystemExit("brdt-1 holds built songs only: a real card is on the page")
    view = tuple({**c, "match": _unstopped(c["match"])} for c in BRDT_TABLE if c["match"] != {"stopped": True})
    out = S.held_outcome(view, REBUILD2_PAIR, [] if held else cards, n_first, held, hold, sim_draws)
    out["state"] = {"stopped": False, **out["state"]}
    code = S.table_code(out["state"], BRDT_TABLE)
    if code != out["code"]:
        raise SystemExit(f"the table codes {out['state']} {code}, the read view {out['code']}")
    over = None
    if not held:
        over = B.read_rows(cards, *BESIDE_PAIRS["over_rebuild"])["all"]
        out["beside"] = {"over_rebuild": over, "product": product_row(cards, fallbacks),
                         "fallbacks": sorted(set(fallbacks))}
        if earlier is not None:
            out["beside"]["recognition"] = recognition_check(cards, earlier)
    out["home_ground"] = note
    out["section7"] = section7(code, (over or {}).get("reading"))
    return out


# --- the declaration ------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": "brd-rebuild-2 (T4d): brd-rebuild's pipeline with a rebuild net retrained on X-LANCE stems; one "
                   "preset per built song of the board and the screen (35), from the song alone",
    "product_change": "if heard above brd-model (BRDT-above, provisional), generate gains rebuild-then-search with the "
                      "new net; the product would ship one net trained on all players, a third fit run only after a "
                      "heard win; shipping weights stays the user's D4 call; dry only, effects stay T5",
    "cheapest": "a fine-tune from October fold 0 on about 3,000 pairs (N2's windows), two nets split by GOAT player; no "
                "from-scratch run",
    "next": "page brdt-1 decides (BRDT_TABLE); the fallbacks are section 7's, branched on the coded cell and the ear "
            "only (amendment 4)",
    "end_to_end": "page brdt-1 by ear against brd-model, with brd-rebuild beside on one three-letter page; J0 on half "
                  "B beside; the nets' losses are diagnostics only",
}
ORCHESTRATOR = {
    "O1": "two nets, split by GOAT player; each song is rebuilt by the net that never trained on its player; " +
          SELECTION_NOTE + " (restated by the review's amendment 5)",
    "O2": "fine-tune from October fold 0; no from-scratch run tonight",
    "O3": "three letters: brd-rebuild-2, brd-rebuild and brd-model; brd-rebuild-2 over brd-model decides",
    "O4": "a song where brd-rebuild-2 falls back is left off the page and counted",
}
AMENDMENTS = {
    "R1": "the separation workers: only the first waits on MPS jobs (board_model.wait_renders); the sibling CPU worker "
          "waits on renders only (render_blockers, the stage's recorded worker PIDs as its own); no caffeinate parent "
          "around python inside the chain (python ... & caffeinate -i -w $pid &); a test shows both progress together",
    "R2": "checks that can't false-stop: P4's product-path check on the pair's own device from a float32 WAV; P3's lag "
          "rule as a median and 27 of 30; P5's gradient as relative L2 and cosine; all calibrated on the smoke run",
    "R3": "a real-data smoke run of the chain as launched, into a scratch root, before review A; the data-dependent "
          "tests run and never skip",
    "R4": "a kept step 0 on either net is BRDT-stopped; section 7 branches on the coded cells and the ear only",
    "R5": "the selection leak stated: O1 restated, a 'selection' row in leak.json, a home-ground line",
    "R6": "no window mixed into a backing of its own session or band; in leak.json, with a planted-leak test",
    "R7": "the trainer refuses outputs under learn/direc-sep/ and learn/rebuild-gap/, and checks fold0.pt's sha256 "
          "before and after training",
    "R8": "the page: (a) the recognition check beside; (b) BRDT-above provisional, brd-model restored if the "
          "fresh-song confirmation fails; (c) a product row with the fallbacks as ties; (d) the user told before the "
          "sitting",
    "N2": "the group-two windows counted at zero renders first: 343 on the grid (183 disjoint), above the 100 minimum",
    "N3": "the disk estimate restated at float32 (DISK); launch only with at least 30 GB free",
}
IMPLEMENTER_CALLS = [
    "the windows: every passing window of the 5-s grid, overlapping (WINDOW_RULE's 'overlap'); the disjoint reading "
    "would give 183 group-two and 252 group-one windows (cap 8 an item); review A may switch it",
    "BRDT-held takes section 7 item 1 (no page, so no ear row against brd-rebuild exists); BRDT-below with the beside "
    "row heard above takes item 3, as section 7's own text ('heard above brd-rebuild but not above brd-model')",
    "the heavy bands (cc_build.HEAVY_BANDS) are out as training DIs, by the user's DI-scope rule (no metal); with the "
    "other exclusions this leaves the plan's five non-GOAT DI files",
    "the mixes are not stored, only their sha256 (N3: disk); the P4 rebuild check rebuilds twelve from their parts",
    "the training interpreter is the msst venv (TRAINER)",
]


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def retrain_declaration():
    """`phase_board_retrain`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY, "declared_for_later": list(RETRAIN_KEYS[1:]), "read_from": B.BOARD_REF},
         "names": {"entry": REBUILD2, "read": READ, "pair": list(REBUILD2_PAIR), "bests": list(REBUILD2_BESTS),
                   "entries_on_page": list(ENTRIES), "letters": LETTERS, "recipe": RECIPE, "nets": list(NETS),
                   "scope": SCOPE, "pairs_folder": f"<data>/{PAIRS_DIR}", "smoke_folder": f"<data>/{SMOKE_DIR}",
                   "run_folder": f"<each board root>/{RUN_DIR}", "taken": list(TAKEN_NAMES),
                   "code": ["learn/board_retrain.py", "learn/stem_pairs.py", "learn/direc_stem.py",
                            "learn/board_retrain_run.py", "learn/board_retrain_read.py", "learn/stem_pairs_chain.zsh"]},
         "gate": GATE, "orchestrator": ORCHESTRATOR, "amendments": AMENDMENTS, "implementer_calls": IMPLEMENTER_CALLS,
         "layout": LAYOUT, "disk": DISK,
         "pool": {"goat_groups": {k: list(v) for k, v in GOAT_GROUPS.items()}, "nets": GROUP_OF_NET,
                  "windows": WINDOW_RULE, "group_one_cap": {"per_item": GROUP_ONE_PER_ITEM, "total": GROUP_ONE_MAX},
                  "cc": CC_RULE, "minimum_windows": MIN_WINDOWS, "n2": N2_COUNTS,
                  "exclusions": {k: v for k, v in EXCLUSIONS}, "board_whole": len(BOARD_WHOLE),
                  "lender_bands": len(LENDER_BANDS), "backing_bands": {k: len(v) for k, v in BACKING_BANDS.items()},
                  "labels": LABEL_RULE, "label_shares": LABEL_SHARES, "min_labels": MIN_LABELS,
                  "backings": BACKING_RULE, "min_backing_sessions": MIN_BACKING_SESSIONS},
         "leak": {"kinds": list(LEAK_KINDS), "rule": LEAK_RULE, "selection": SELECTION_NOTE},
         "pairs": {"seed": PAIR_SEED, "per_window": PER_WINDOW, "mix": {k: (list(v) if isinstance(v, tuple) else v)
                                                                       for k, v in MIX.items()},
                   "mix_rule": MIX_RULE, "target": TARGET_RULE, "input": INPUT_RULE, "render": RENDER_RULE,
                   "counts": COUNTS},
         "checks": {"P1": P1, "P2": P2, "P3": P3, "P4": P4, "P5": P5, "calibration": CALIBRATION_RULE},
         "training": {"trainer": TRAINER, "recipe": TRAIN, "keep_rel": KEEP_REL, "early": EARLY, "stops": STOPS},
         "board": {"assign": ASSIGN_RULE, "roots": ROOTS, "songs": SONGS, "preview": PREVIEW_RULE, "re_eq": RE_EQ,
                   "carrier_stop": CARRIER_STOP, "search": SEARCH_RULE, "evals": EVALS, "fallbacks": FALLBACK_RULE,
                   "lag_flag_samples": LAG_FLAG_SAMPLES},
         "stop": {**STOP_RULE, "reasons": list(STOP_REASONS)},
         "read": {**PAGE_RULE, "hold": {"half": HOLD_HALF, "mean": HOLD_MEAN, "rule": HOLD_RULE},
                  "power": [{"songs": n, "share": s, "tie": round(TIE_RATE, 4), "power": v}
                            for (n, s), v in sorted(POWER.items())],
                  "section7": {str(k): v for k, v in SECTION7.items()}, "section7_rule": SECTION7_RULE,
                  "recognition": RECOGNITION_RULE, "pooled_earlier": POOLED_EARLIER,
                  "home_ground": list(HOME_GROUND),
                  "table": {"order": [c["code"] for c in BRDT_TABLE], "cells": _cells(BRDT_TABLE),
                            "bests": list(REBUILD2_BESTS),
                            "guard": "brdt_table_problems over 8 states ({stopped: True}, {stopped: False, held: "
                                     "True}, and the 6 (page read?, the all row's reading) states with no real card): "
                                     "each hits exactly one cell, every cell reached, codes unique, every current "
                                     "best brd-rebuild-2 or brd-model; tested to fail on a removed cell or a doubled "
                                     "code"}},
         "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


# --- the command line (zero renders) ---------------------------------------------------------------------------------------

def cmd_table(_args):
    print(f"BRDT_TABLE: {[c['code'] for c in BRDT_TABLE]}; guard: {brdt_table_problems() or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(retrain_declaration(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_retrain", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
