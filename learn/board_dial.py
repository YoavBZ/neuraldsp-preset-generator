"""brd-dial: one network sets every control from the separated guitar (the brd-dial plan, 2026-12-16, with its review's
binding amendments A1-A8 and minor items 9-14, all accepted, and the user's answers of 2026-12-16; ledger `board`
`phase_board_dial`). The pure core and the declaration (unit U0). The census is `learn/dial_fans.py` (U1); the net and
Phase 0's bank read are `learn/dial_net.py` and `learn/dial_read.py` (U2).

    $MAIN -m learn.board_dial table              # the tables and their guards (zero renders)
    $MAIN -m learn.board_dial declare            # phase_board_dial's body, as JSON (zero renders)
    $MAIN -m learn.board_dial amend              # phase_board_dial_pilot_amend's body (U3, U4, the audit's C1-C4)

**The entry, brd-dial.** The product (brd-tame's route, 0.7.141) with an all-settings model's output in place of
brd-model's preset as the search's start, the trim-back's reference, the gate and the fallback; the controls the search
cannot hear (effects, the drive class, the pedal switches) kept as the model set them. A head that does not pass its ship
gate (A1, `ship_gate`) is written at the draw centre for the predicted amp and class (Cen, `centre_of`, `written`); an
effect head that does not ship is written off. The model's effect block joins after the trim and before the loudness
step (`merge_effects`). The class head picks the levelling and the stock DIs only after its freeze read on the 32 built
songs (A3, `DCL_TABLE`); on a clash with research the song's reading wins (the user, 2026-12-16).

**The reads.** Deciding: `brdi-1`, by ear on the user's released songs against the product (`BRDI_TABLE`, tie goes to
newer as amended by A7). Phases 0 to 2 are component reads, each bounded by a coded table: DBK (Phase 0, the stem-pairs
bank at zero renders), DHR (the pilot), DRT (A4's real-amp transfer read), DCL (A3) and DFX (A6) at the freeze, DKS (the
built songs by the score, per class).

Standard library at import; nothing here renders, separates, trains or reads audio. Tests: tests/test_board_dial.py.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

# --- names (grepped unused in docs, learn, scripts, tests, skills, reference, the ledger, the handover folder and memory,
# 2026-12-16; the plan's grep and the implementer's again for the cells it added: DRT, DCL, DFX) --------------------------

DIAL = "brd-dial"
READ = "brdi-1"
MODEL, TAME = "brd-model", "brd-tame"
PRODUCT = TAME                                     # the opponent: today's product (brd-tame's route, 0.7.141)
PRODUCT_VERSION = "0.7.141"
NETS = ("dial-p", "dial-t")                        # dial-p: full_space's net, no class input, a class head; dial-t: + lag
KEY = "phase_board_dial"                           # this declaration (zero renders)
KEY_CENSUS = KEY + "_census"                       # U1's census.json sha256, before Phase 0's read
KEY_BANK = KEY + "_bank"                           # Phase 0's records (report.json's sha256), before its outcome
KEY_BANK_OUT = KEY + "_bank_outcome"               # Phase 0's DBK cell, after the audit
KEY_PILOT_DRAW = KEY + "_pilot_draw"               # U3's fan draw, before any fan render
KEY_PILOT = KEY + "_pilot"                         # the pilot's records (DHR), before its outcome
KEY_PILOT_OUT = KEY + "_pilot_outcome"
KEY_REALAMP = KEY + "_realamp"                     # A4's real-amp transfer read (DRT)
KEY_FREEZE = KEY + "_freeze"                       # weights, ship list, centres, readout; DCL and DFX rows (A3, A6)
KEY_BUILT = KEY + "_built"                         # Phase 3's records (DKS), before its outcome
KEY_BUILT_OUT = KEY + "_built_outcome"
KEY_RELEASED = KEY + "_released"                   # Phase 4's presets and the letters' key, before any install
KEY_READ = "phase_board_read_" + READ              # board.READ_KEY_PREFIX + READ
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_CENSUS, KEY_BANK, KEY_BANK_OUT, KEY_PILOT_DRAW, KEY_PILOT, KEY_PILOT_OUT, KEY_REALAMP, KEY_FREEZE,
        KEY_BUILT, KEY_BUILT_OUT, KEY_RELEASED, KEY_READ, KEY_READ_OUT)
NAMES_GREPPED = ("brd-dial", "brdi-1", "board_dial", "board-dial", "dial_fans", "dial_net", "dial_read", "dial-p",
                 "dial-t", "fan", "DBK", "DHR", "DKS", "BRDI", "DRT", "DCL", "DFX", "phase_board_dial", "survey6")
NAMES_TAKEN = {"brdn-, brdk-, brdm-, brdo-, brds-": "taken page ids (the plan's grep)", "DFZ, DLT, DLS": "taken cells",
               "survey5": "brd-one's page db (brdu-2)", "CLS": "not used: CLP is brd-one's; the class gate is DCL"}
ROOT_DIR = "board-dial"                            # <data>/board-dial/
PAGE_DB = "survey6"                                # brdi-1's page db prefix (U6)

CLASSES = ("clean", "crunch")
AMPS = ("pr12", "sw50r", "ac20")                   # full_space.AMPS's order
CONF = 0.90
DIAL_SEED = 20261216                               # brd-dial's seeds: label folds, inner early-stopping split, nets


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


# --- the named heads ------------------------------------------------------------------------------------------------------------

DRIVE_SWITCHES = ("drive1/drive1Active", "drive2/drive2Active", "compressor/compressorActive")
GAIN_KNOB = {"pr12": "pr12Amp/pr12Volume", "sw50r": "sw50rAmp/sw50rVolume", "ac20": "ac20Amp/ac20Volume"}  # render_pairs'
INPUT_GAIN = "parameters/inputGain"
DRIVE_KNOBS = (INPUT_GAIN,) + tuple(GAIN_KNOB[a] for a in AMPS)
DRIVE_HEADS = DRIVE_SWITCHES + DRIVE_KNOBS        # the plan's named drive heads
EFFECTS = ("reverb", "delay", "tremolo")
EFFECT_SWITCHES = tuple(f"{e}/{e}Active" for e in EFFECTS)
CLASS_HEAD = "class"
NAMED_HEADS = {"class": (CLASS_HEAD,), "drive": DRIVE_HEADS, "effects": EFFECT_SWITCHES}
FREE_SYNC = {"delay/delaySync": "0", "tremolo/tremoloSync": "false"}   # full_space.FREE: sync off (ms and Hz)
FEEDBACK_MAX = 0.6                                 # the draw's (no runaway); also the written answer's cap
FEEDBACK_KEY = "delay/delayFeedback"


def head_kind(name):
    """(Pure.) 'class', 'switch' or 'cont' for a named head (the switches end in Active)."""
    if name == CLASS_HEAD:
        return "class"
    return "switch" if name in DRIVE_SWITCHES or name in EFFECT_SWITCHES else "cont"


# --- the interval helpers (pure) -------------------------------------------------------------------------------------------------

def cluster_interval(items, stat, clusters, n=1000, seed=DIAL_SEED):
    """A 90% percentile interval of stat(items) resampling whole clusters (`pipeline_fix.cluster_boot`, imported, never
    copied). -> (lo, hi) or (None, None)."""
    from learn import pipeline_fix as P

    return P.cluster_boot(list(items), stat, list(clusters), n=n, seed=seed)


def wider_interval(items, stat, n=1000, seed=DIAL_SEED):
    """(Pure apart from the bootstrap.) Finding 3 of the PR review: the 90% interval clustered by DI file (row["cluster"])
    and, where the rows carry one, clustered by label key (row["label"]); the wider of the two decides (a tie in width
    keeps the DI file's). -> {"lo", "hi", "by": "di_file" | "label", "di_file": (lo, hi), "label": (lo, hi) or None}."""
    items = list(items)
    if not items:
        return {"lo": None, "hi": None, "by": None, "di_file": (None, None), "label": None}
    di = cluster_interval(items, stat, [r["cluster"] for r in items], n, seed)
    lab = (cluster_interval(items, stat, [r["label"] for r in items], n, seed)
           if all(r.get("label") is not None for r in items) else None)

    def width(iv):
        return -1.0 if iv is None or None in iv else iv[1] - iv[0]
    by = "label" if lab is not None and width(lab) > width(di) else "di_file"
    lo, hi = lab if by == "label" else di
    return {"lo": lo, "hi": hi, "by": by, "di_file": tuple(di), "label": None if lab is None else tuple(lab)}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def balanced_accuracy(rows, call):
    """(Pure.) The mean of the true-on and true-off rates of `call(row)` against row["y"] (0 or 1); None without both."""
    on = [r for r in rows if r["y"]]
    off = [r for r in rows if not r["y"]]
    if not on or not off:
        return None
    return (sum(bool(call(r)) for r in on) / len(on) + sum(not call(r) for r in off) / len(off)) / 2


def exact_interval(k, n, conf=CONF):
    """Clopper-Pearson (`board_one.exact_interval`, imported)."""
    from learn import board_one as O

    return O.exact_interval(k, n, conf)


def fewest_above_half(n, conf=CONF):
    from learn import board_one as O

    return O.fewest_above_half(n, conf)


# --- A1: the ship gate --------------------------------------------------------------------------------------------------------------

SHIP_RULE = ("A1. A non-class head ships only if it reads above the value written when it does not ship: Cen, the draw "
             "centre for the predicted amp and class (centre_of over the training labels), on the held-out cell (player "
             "group and label fold both held out, A5), with a 90% interval: the wider of the one clustered by DI file "
             "and the one clustered by label key (both recorded; the PR review's finding 3). A continuous head: the "
             "mean of |model - y| - |Cen - y| over the rows where the true label sounds, decided below 0 (the interval's "
             "upper end under 0). A switch: gated on its thresholded call (p above 0.5) against Cen's call, by balanced "
             "accuracy (model less Cen), decided above 0 (the lower end above 0); never on the AUC. Beside each row: the "
             "true-class constant and the class-blind constant (the plan's old baseline), and the seed spread (minor 13)")
CLASS_RULE = ("the class head reads when its AUC's 90% interval (the wider of the DI-file and label clusterings) lies above 0.5 on the held-out "
              "cells; its role in the product (the levelling and the stock DIs) waits on DCL at the freeze (A3)")


def cont_rows_diff(rows):
    """(Pure.) rows: [{"cluster", "y", "model", "base"}] (unit values, masked rows left out by the caller)
    -> [(cluster, |model - y| - |base - y|)]."""
    return [(r["cluster"], abs(r["model"] - r["y"]) - abs(r["base"] - r["y"])) for r in rows]


def _ivs(iv):
    return {"lo90": iv["lo"], "hi90": iv["hi"], "interval_by": iv["by"], "by_di_file": iv["di_file"],
            "by_label": iv["label"]}


def gate_cont(rows, n=1000, seed=DIAL_SEED):
    """(Pure.) A continuous head against a baseline: the mean error difference and its 90% interval, the wider of the
    DI-file and label clusterings (`wider_interval`). -> {"n", "clusters", "labels", "mean", "lo90", "hi90",
    "interval_by", "by_di_file", "by_label", "decided_better"}."""
    d = [dict(r, v=v) for r, (_, v) in zip(rows, cont_rows_diff(rows))]
    iv = wider_interval(d, lambda rs: mean(r["v"] for r in rs), n, seed)
    return {"n": len(d), "clusters": len({r["cluster"] for r in d}), "labels": len({r.get("label") for r in d}),
            "mean": mean(r["v"] for r in d), **_ivs(iv), "decided_better": iv["hi"] is not None and iv["hi"] < 0}


def gate_switch(rows, n=1000, seed=DIAL_SEED):
    """(Pure.) A switch head's call (p above 0.5) against a baseline's call by balanced accuracy. rows: [{"cluster", "y",
    "p", "base_call"}]. -> {"n", "clusters", "ba_model", "ba_base", "mean", "lo90", "hi90", "decided_better"}."""
    def diff(rs):
        a = balanced_accuracy(rs, lambda r: r["p"] > 0.5)
        b = balanced_accuracy(rs, lambda r: bool(r["base_call"]))
        return None if a is None or b is None else a - b
    iv = wider_interval(rows, diff, n, seed)
    return {"n": len(rows), "clusters": len({r["cluster"] for r in rows}), "labels": len({r.get("label") for r in rows}),
            "ba_model": balanced_accuracy(rows, lambda r: r["p"] > 0.5),
            "ba_base": balanced_accuracy(rows, lambda r: bool(r["base_call"])), "mean": diff(rows) if rows else None,
            **_ivs(iv), "decided_better": iv["lo"] is not None and iv["lo"] > 0}


def auc(scores, labels):
    """(Pure.) Mann-Whitney AUC by ranks (ties half): `pipeline_fix.auc`'s value in O(n log n) (a test holds them equal)."""
    pairs = sorted(zip(scores, labels), key=lambda t: t[0])
    n_pos = sum(1 for _, y in pairs if y)
    n_neg = len(pairs) - n_pos
    if not n_pos or not n_neg:
        return None
    rank_sum, i = 0.0, 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        r = (i + j) / 2 + 1
        rank_sum += r * sum(1 for k in range(i, j + 1) if pairs[k][1])
        i = j + 1
    return (rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def gate_class(rows, n=1000, seed=DIAL_SEED):
    """(Pure.) The class head: the AUC of p(crunch) against the true class, with its 90% cluster interval. rows:
    [{"cluster", "y" (1 crunch), "p"}]. -> {"n", "clusters", "auc", "lo90", "hi90", "reads"}."""
    stat = (lambda rs: auc([r["p"] for r in rs], [r["y"] for r in rs]))
    iv = wider_interval(rows, stat, n, seed)
    return {"n": len(rows), "clusters": len({r["cluster"] for r in rows}), "labels": len({r.get("label") for r in rows}),
            "auc": stat(rows) if rows else None, **_ivs(iv), "reads": iv["lo"] is not None and iv["lo"] > 0.5}


def ship_gate(name, rows, n=1000, seed=DIAL_SEED):
    """(Pure.) A1's gate for one head on the held-out cells. rows carry the model's value and Cen's (`base` for a
    continuous head, `base_call` for a switch); the class head is read by its AUC (`gate_class`). -> the gate's dict with
    "ships"."""
    kind = head_kind(name)
    g = gate_class(rows, n, seed) if kind == "class" else gate_switch(rows, n, seed) if kind == "switch" else \
        gate_cont(rows, n, seed)
    return {"head": name, "kind": kind, **g, "ships": g["reads"] if kind == "class" else g["decided_better"]}


# --- Cen: the centre written for a head that does not ship ---------------------------------------------------------------------

CEN_RULE = ("per (amp, class) over the training labels' unit values, each label key once however many pairs carry it "
            "(the PR review's finding 8): a continuous head's median over the labels where it "
            "sounds; a switch's majority (on when more than half are on; a tie is off). An amp's cell with no label of a "
            "class falls back to the amp's labels of both classes (named in the record). Effects not shipped are off")


def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def centre_of(rows):
    """(Pure.) Cen for one cell. rows: [{"cont": {name: unit value or None (not sounding)}, "sw": {name: 0/1 or None}}].
    -> {"cont": {name: median}, "sw": {name: 0/1}, "n": rows}."""
    cont, sw = {}, {}
    for r in rows:
        for k, v in (r.get("cont") or {}).items():
            if v is not None:
                cont.setdefault(k, []).append(float(v))
        for k, v in (r.get("sw") or {}).items():
            if v is not None:
                sw.setdefault(k, []).append(int(bool(v)))
    return {"cont": {k: median(v) for k, v in sorted(cont.items())},
            "sw": {k: int(sum(v) * 2 > len(v)) for k, v in sorted(sw.items())}, "n": len(rows)}


def by_label(rows):
    """(Pure.) Each label key once (the first row of each; rows without a "label" are kept as they are)."""
    seen, out = set(), []
    for r in rows:
        k = r.get("label")
        if k is not None and k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


def centres(rows):
    """(Pure.) {(amp, cls): Cen} with the fallback named, over the labels (`by_label`: a label counts once). rows:
    [{"amp", "cls", "cont", "sw", "label"}] (a wide draw carries no class and joins only the amp's fallback).
    -> {"cells": {"amp|cls": Cen}, "fallback": ["amp|cls"]}."""
    rows = by_label(rows)
    out, fb = {}, []
    for a in AMPS:
        mine = [r for r in rows if r["amp"] == a]
        for c in CLASSES:
            got = [r for r in mine if r.get("cls") == c]
            if not got:
                got = mine
                fb.append(f"{a}|{c}")
            out[f"{a}|{c}"] = centre_of(got)
    return {"cells": out, "fallback": fb}


def written(model, cen, ship):
    """(Pure.) The answer as written: each head that ships keeps the model's value; any other head takes Cen's; an
    effect switch that does not ship is off whatever Cen holds (effects default off). model, cen: {"cont": {...}, "sw":
    {...}}; ship: the set of shipped head names. -> {"cont", "sw", "from": {name: "model" | "cen" | "off"}}."""
    out = {"cont": {}, "sw": {}, "from": {}}
    if "cat" in model or "cat" in cen:                    # the mics (the pilot's amendment: categorical heads)
        out["cat"] = {}
    for part in ("cont", "sw", "cat"):
        for k in sorted(set(model.get(part, {})) | set(cen.get(part, {}))):
            if k in ship and k in model.get(part, {}):
                out[part][k], out["from"][k] = model[part][k], "model"
            elif part == "sw" and k in EFFECT_SWITCHES:
                out[part][k], out["from"][k] = 0, "off"
            elif k in cen.get(part, {}):
                out[part][k], out["from"][k] = cen[part][k], "cen"
    return out


# --- the effect merge (the plan's "How the output joins the product") -------------------------------------------------------------

MERGE_RULE = ("the search runs dry as today; after the trim-back and before the loudness step (today's reset_inert_effects "
              "slot) each effect is set from the model: one that ships and is called on takes the model's whole module "
              "block (sync off, feedback at most 0.6); any other is switched off and its parameters left as they are. "
              "The doubler stays off (a mono stem can't show it: a named gap)")


def merge_effects(settings, block, on):
    """(Pure.) settings: the trimmed preset's {"module/key": value}; block: {effect: {"module/key": value}} the model's
    written effect blocks; on: {effect: bool} (shipped and called on). -> (settings, [keys changed])."""
    out, changed = dict(settings), []
    for e in EFFECTS:
        sw = f"{e}/{e}Active"
        if on.get(e):
            keys = dict((block or {}).get(e) or {})
            if sw not in keys:
                raise SystemExit(f"{e}: the model's block has no {sw}")
            keys[sw] = "true"
            keys.update({k: v for k, v in FREE_SYNC.items() if k.startswith(e + "/")})
            if FEEDBACK_KEY in keys and float(keys[FEEDBACK_KEY]) > FEEDBACK_MAX:
                from learn import knob_ceiling as K

                keys[FEEDBACK_KEY] = K.fmt(FEEDBACK_MAX)
        else:
            keys = {sw: "false"}
        for k, v in sorted(keys.items()):
            if out.get(k) != v:
                out[k] = v
                changed.append(k)
    return out, changed


# --- the leak rule (census; A6, minor 10) ------------------------------------------------------------------------------------------

LEAK_KINDS = ("di_file", "session", "backing_session", "label", "label_di", "band")
LEAK_RULE = ("every protected song (the 32 built songs of Phase 3: brda-1's 19 and brdd-1's 13; the 28 held-out effect "
             "songs: brd-fx's page draw; the brdi-1 songs: brdu-1's 11 and every new song added later) against the fan "
             "pool: a pool window on the song's DI file (di_file) or recording session (session); a pool window or backing "
             "section on the song's backing session (backing_session); a centre label that is the song's truth (label) or "
             "was made on the song's DI file (label_di); a pool window's band or backing band equal to the song's band "
             "(band, the released songs). Every hit is dropped from the pool and counted; the table on what is kept must "
             "be empty. Player overlap (GOAT players shared with brdd-1's DIs) is home ground: named and counted, never a "
             "hit, beside 'Cen is built from all labels' (minor 10)")


def norm_session(s):
    """(Pure.) A session's comparable name: the last path part, lower case, letters and digits only, a trailing 'full'
    dropped ('BandM_SongN_Full' and 'bandmsongnfull' agree)."""
    n = "".join(ch for ch in str(s or "").rstrip("/").split("/")[-1].lower() if ch.isalnum())
    return n[:-4] if n.endswith("full") and len(n) > 4 else n


def norm_di(d, session=None):
    """(Pure.) A DI file's comparable name: GOAT's 'goat/item_N' as it is (lower case, before '@'); any other DI as its
    session's comparable name and its file name ('set5/X_Full/31_GtrDI.wav' -> 'x/31_gtrdi.wav')."""
    d = str(d or "").split("@")[0].strip()
    if d.lower().startswith("goat/"):
        return d.lower()
    parts = d.rstrip("/").split("/")
    sess = session if session is not None else (parts[-2] if len(parts) > 1 else "")
    return f"{norm_session(sess)}/{parts[-1].lower()}" if parts[-1] else ""


def norm_band(b):
    return "".join(ch for ch in str(b or "").lower() if ch.isalnum())


def leak_hits(songs, pool):
    """(Pure.) songs: [{"tag", "which", "di", "session", "backing", "label", "band"}] (comparable names, None when
    unknown); pool: {"windows": [{"id", "di", "session", "band"}], "backings": [{"session", "band"}], "labels": [{"key",
    "cluster"}]}. -> [{"song", "which", "kind", "what": "window" | "backing" | "label", "pool": its id}], sorted."""
    hits = []
    wins, backs, labs = pool.get("windows") or [], pool.get("backings") or [], pool.get("labels") or []
    for s in songs:
        def hit(kind, what, ref):
            hits.append({"song": s["tag"], "which": s["which"], "kind": kind, "what": what, "pool": ref})
        own = {x for x in (s.get("session"), s.get("backing")) if x}
        for w in wins:
            if s.get("di") and w["di"] == s["di"]:
                hit("di_file", "window", w["id"])
            if s.get("session") and w["session"] == s["session"]:
                hit("session", "window", w["id"])
            elif s.get("backing") and w["session"] == s["backing"]:
                hit("backing_session", "window", w["id"])
            if s.get("band") and w.get("band") == s["band"]:
                hit("band", "window", w["id"])
        for b in backs:
            if b["session"] in own:
                hit("backing_session", "backing", b["session"])
            if s.get("band") and b.get("band") == s["band"]:
                hit("band", "backing", b["session"])
        for lb in labs:
            if s.get("label") and lb["key"] == s["label"]:
                hit("label", "label", lb["key"])
            if s.get("di") and lb.get("cluster") == s["di"]:
                hit("label_di", "label", lb["key"])
    return sorted(hits, key=lambda h: (h["which"], h["song"], h["kind"], h["what"], str(h["pool"])))


def home_ground(songs, pool_players):
    """(Pure.) The players shared by the protected songs and the pool (named, never a hit). -> {player: [song tags]}."""
    out = {}
    for s in songs:
        if s.get("player") and s["player"] in pool_players:
            out.setdefault(s["player"], []).append(s["tag"])
    return {k: sorted(v) for k, v in sorted(out.items())}


# --- Phase 0: DBK (the bank read; A2) ----------------------------------------------------------------------------------------------

GROUPS = ("one", "two")                            # board_retrain.GOAT_GROUPS: GOAT player1; GOAT players 2 and 4 and CC
LABEL_FOLDS = 4
PHASE0_SEEDS = 3                                   # minor 13: at least 3 in Phase 0; the pilot's count from its timing
PHASE0_CELLS = tuple((g, f) for g in GROUPS for f in range(LABEL_FOLDS))
DBK_READS, DBK_NONE, DBK_FAULT = "DBK-reads", "DBK-none", "DBK-fault"
DBK_RULE = ("A2. Per named drive head, on the held-out cells (trained on one player group less one label fold, tested on "
            "the other group's pairs of that fold; each pair tested once), the head against the class-given constant: the "
            "training constant for the pair's amp and TRUE class (centre_of on the cell's training labels), by A1's "
            "measures (a knob: the mean error difference; a switch: balanced accuracy of the 0.5 call against the "
            "constant's call), 90% interval the wider of the DI-file and label-key clusterings (both recorded). DBK-reads only if a named drive head is decided better "
            "than that constant; the class AUC alone never reads (A2: on the bank's labels it is near certain). Beside, "
            "never deciding: the class AUC pooled and per tertile of label drive (the amp's gain knob, tertiles within the "
            "amp over the label pool), the class-blind constant, each head per class, the seed spread")
DBK_TABLE = (
    {"code": DBK_FAULT, "match": ({"checks_ok": False}, {"control_ok": False}),
     "when": ("the positive control fails (its class AUC's lower end at or under 0.5, or no named drive head on the "
              "control arm decided better than the class-given constant), or a check fails: a cell or seed "
              "not trained to a finite loss, a pair tested other than once, the pair count not the census's, a rebuilt "
              "mix not the bank's (mix sha256)"),
     "then": "fix and rerun once (the same cells and seeds); a second fault goes to the orchestrator", "best": PRODUCT},
    {"code": DBK_READS, "match": {"checks_ok": True, "control_ok": True, "drive_reads": True},
     "when": "a named drive head decided better than the class-given constant within class (A2)",
     "then": "Phase 1, the pilot (the user's go, 2026-12-16: it runs automatically)", "best": PRODUCT},
    {"code": DBK_NONE, "match": {"checks_ok": True, "control_ok": True, "drive_reads": False},
     "when": "no named drive head decided better than the class-given constant, the control passing",
     "then": ("stop before any render: 'not shown readable on the bank's stems and labels' (with the counts); the user "
              "picks park or pilot. The stem-pairs bank's deletion may then go to the user (held until this read)"),
     "best": PRODUCT},
)
CONTROL_RULE = ("the positive control: the same net, cells and seeds with the bank's stored guitar-alone render in both "
                "input channels (no backing, no separation; its loudness in both condition slots); it passes when its "
                "class AUC's 90% interval lies above 0.5 AND at least one named drive head on the control arm is decided "
                "better than the class-given constant by A2's measure (the PR review's finding 2: the class alone is near "
                "certain on the bank's labels, so it cannot show the pipeline reads drive within class). Its drive gates "
                "are reported beside the main arm's. A failed control voids the read (DBK-fault)")


def control_passes(class_gate, drive_gates):
    """(Pure.) CONTROL_RULE: the control arm's class gate reads and one of its named drive heads is decided better."""
    return bool(class_gate and class_gate.get("reads")) and any(
        g.get("decided_better") for h, g in (drive_gates or {}).items() if h in DRIVE_HEADS)


MULTIPLICITY_RULE = ("the PR review's finding 9: beside every read of several heads, the count expected to pass by chance "
                     "(each head one-sided at 5%: 0.05 times the heads read). Phase 0 stays as it is (it gates spend; the "
                     "user approved the pilot). At the freeze (U4) the ship list is Holm-corrected (ladder_ear.holm) on "
                     "each head's one-sided bootstrap p; a head that ships uncorrected but not after Holm is named as a "
                     "possible false ship and written at Cen")
CHANCE_RATE = 0.05


def expected_by_chance(n_heads):
    """(Pure.) MULTIPLICITY_RULE's count beside a read."""
    return CHANCE_RATE * n_heads


def dbk_states():
    return [{"checks_ok": a, "control_ok": b, "drive_reads": c} for a in (False, True) for b in (False, True)
            for c in (False, True)]


def dbk_state(checks_ok, control_ok, drive_gates):
    """(Pure.) drive_gates: {head: gate dict against the class-given constant}."""
    return {"checks_ok": bool(checks_ok), "control_ok": bool(control_ok),
            "drive_reads": any(g.get("decided_better") for h, g in (drive_gates or {}).items() if h in DRIVE_HEADS)}


def tertile_edges(values):
    """(Pure.) The two cut points of three equal-count groups (nearest rank on the sorted values)."""
    v = sorted(values)
    if len(v) < 3:
        return None
    return v[len(v) // 3], v[(2 * len(v)) // 3]


def tertile_of(x, edges):
    if edges is None:
        return None
    return 0 if x < edges[0] else 1 if x < edges[1] else 2


# --- Phase 1: DHR (the pilot; A5 crossed folds) -------------------------------------------------------------------------------------

DHR_RULE = ("each head by A1's ship gate on the cell with both the player group and the label fold held out (A5; the "
            "pilot's 2 player folds by its label folds, every pair tested once); 'reads' = ships by the gate. A head "
            "undecided with a rising curve (25%, 50%, 100% of the examples) gets more data; it is not dropped. Named (the "
            "PR review's finding 10): 'cd' is met by the class head's plugin AUC, which is near certain on plugin labels "
            "(A2's point), so DHR-fx and DHR-none are nearly unreachable; the class head's real gate is DCL at the freeze")
DHR_TABLE = (
    {"code": "DHR-wide", "match": {"cd": True, "fx": True},
     "when": "class or a drive head reads, and an effect switch reads",
     "then": "DRT (A4) on the dry and drive heads, then Phase 2 with all heads", "best": PRODUCT},
    {"code": "DHR-drive-grow", "match": {"cd": True, "fx": False, "fx_rising": True},
     "when": "class or a drive head reads; no effect switch reads, and an effect head's curve still rises",
     "then": "DRT (A4), then Phase 2 for the effect heads", "best": PRODUCT},
    {"code": "DHR-drive-freeze", "match": {"cd": True, "fx": False, "fx_rising": False},
     "when": "class or a drive head reads; no effect switch reads, and no effect head's curve rises",
     "then": "DRT (A4), then the freeze at pilot size, the effects written off (the review's default)", "best": PRODUCT},
    {"code": "DHR-fx", "match": {"cd": False, "fx": True},
     "when": "an effect switch reads; no class or drive head",
     "then": "Phase 2; the class stays research's, as a named exception; DRT does not apply", "best": PRODUCT},
    {"code": "DHR-none", "match": {"cd": False, "fx": False},
     "when": "nothing reads above its baseline",
     "then": ("park brd-dial with that result; the user picks a new DI source (more players) or the released songs with "
              "the product"), "best": PRODUCT},
)


def dhr_states():
    return [{"cd": a, "fx": b, "fx_rising": c} for a in (False, True) for b in (False, True) for c in (False, True)]


# --- A4: DRT, the real-amp transfer read (after the pilot, before Phase 2) -----------------------------------------------------------

DRT_RULE = ("A4. Zero renders: the dry and drive heads that ship by the pilot's gate are read on held-out real-amp units "
            "(GOAT capture renders and BKS, their DI files and players outside the fold's training; about 200 X-LANCE "
            "separations of their stored mixes) against their search labels, by A1's gate against Cen. 'Transfers': at "
            "least one shipped dry or drive head decided better than Cen there; a head decided worse than Cen there leaves "
            "the ship list. 'Plugin-only': none transfers")
DRT_TABLE = (
    {"code": "DRT-na", "match": {"applicable": False},
     "when": ("no dry or drive head ships by the pilot (DHR-fx, DHR-none, or any DHR cell where only the class head "
              "and effect heads read)"), "then": "DHR's cell decides", "best": PRODUCT},
    {"code": "DRT-transfers", "match": {"applicable": True, "transfers": True},
     "when": "a shipped dry or drive head decided better than Cen on the real-amp units",
     "then": "DHR's next step (Phase 2 or the freeze); heads decided worse there leave the ship list", "best": PRODUCT},
    {"code": "DRT-plugin-first", "match": {"applicable": True, "transfers": False, "after_2b": False},
     "when": "no dry or drive head transfers, before Phase 2b",
     "then": "Phase 2b first (fine-tune the dry heads on the 690 real rows' stems), then DRT once more",
     "best": PRODUCT},
    {"code": "DRT-plugin-after", "match": {"applicable": True, "transfers": False, "after_2b": True},
     "when": "still no transfer after Phase 2b",
     "then": ("the dry and drive heads are written at Cen; the entry goes on only with the class and effect heads that "
              "passed their own gates (DCL, DFX); none: park brd-dial, the user's call"), "best": PRODUCT},
)


def drt_states():
    return [{"applicable": False}] + [{"applicable": True, "transfers": t, "after_2b": a} for t in (False, True)
                                      for a in (False, True)]


# --- Phase 2: the growth stop and the disk rule -------------------------------------------------------------------------------------

GROW_RULE = ("batches of 3,000, new windows first; after each, retrain and re-read the crossed held-out cells. A batch "
             "that improves no named head by more than its interval's half-width stops the growth. The next batch runs "
             "only if free disk after it stays above 25 GB at the measured rate")
DISK_FLOOR_GB = 25.0


def batch_improves(before, after):
    """(Pure.) Phase 2's growth rule. before, after: {head: {"mean", "lo90", "hi90"}} of the gate's measure (oriented so
    that larger is better: the caller negates error differences). -> the heads improved by more than the new interval's
    half-width."""
    out = []
    for h, a in sorted((after or {}).items()):
        b = (before or {}).get(h)
        if not b or None in (a.get("mean"), a.get("lo90"), a.get("hi90"), b.get("mean")):
            continue
        if a["mean"] - b["mean"] > (a["hi90"] - a["lo90"]) / 2:
            out.append(h)
    return out


def next_batch_fits(free_gb, mb_per_example, examples, floor_gb=DISK_FLOOR_GB):
    """(Pure.) The disk rule: free disk after the batch stays above the floor at the measured rate."""
    return free_gb - mb_per_example * examples / 1024.0 > floor_gb


PILOT_FITS_PER_SEED = 2 * LABEL_FOLDS * len(NETS) * 4   # crossed cells x nets x curve points (25%, 50%, 100%, half K)
PILOT_EXAMPLES = 3000
SEEDS_MAX, SEEDS_MIN, SEEDS_HOURS = 5, 3, 24.0
SEEDS_RULE = ("minor 13, settled by the PR review (2026-12-16): the pilot trains 5 seeds; 3 only when its projected "
              "training exceeds 24 h (Phase 0's median minutes a fit, scaled by the pilot's examples over Phase 0's "
              "training examples a fit, times the pilot's fits a seed: 2 player folds by 4 label folds, 2 nets, 4 curve "
              "points, times 5 seeds); never 2. Why: about 70% of the old model's answer was seed noise; accuracy first")


def projected_hours(fit_minutes, scale=1.0, fits_per_seed=PILOT_FITS_PER_SEED, seeds=SEEDS_MAX):
    """Phase 0's projection as coded (kept for the record; the audit's C1 found it not like for like: the pilot's
    3,000 examples over Phase 0's median fit size, 4 curve points counted as 4 full fits)."""
    return fit_minutes * scale * fits_per_seed * seeds / 60.0


def projected_hours_as_coded(fit_minutes, scale=1.0, fits_per_seed=PILOT_FITS_PER_SEED, seeds=SEEDS_MAX):
    return projected_hours(fit_minutes, scale, fits_per_seed, seeds)


def seeds_for(rate, example_fits):
    """(Pure.) SEEDS_RULE as corrected by C1 (the orchestrator, audit corrections 2026-12-17): like for like. rate: Phase
    0's minutes a training example a fit (the main arm's median of minutes over fit size); example_fits: the pilot's
    training examples summed over its fits a seed (`pilot_example_fits`: each crossed cell's training examples times
    each fit's share, the curve points by their sizes). 5 seeds; 3 only when that projection passes 24 h; never 2."""
    if rate is None or example_fits is None or not (math.isfinite(rate) and math.isfinite(example_fits)):
        return SEEDS_MAX
    return SEEDS_MIN if like_hours(rate, example_fits) > SEEDS_HOURS else SEEDS_MAX


def like_hours(rate, example_fits, seeds=SEEDS_MAX):
    """(Pure.) C1's like-for-like projection: minutes an example-fit times the example-fits a seed times the seeds."""
    return rate * example_fits * seeds / 60.0


# --- the pilot's amendment (phase_board_dial_pilot_amend): the audit's corrections and U3/U4's rules ------------------------------

KEY_FREEZE_AMEND = KEY + "_freeze_amend"           # the later PR's (the freeze's amp pick, DRT, the growth's end)
KEY_PILOT_AMEND = KEY + "_pilot_amend"             # the pilot's rules (U3, U4) and the audit's corrections, before the draw
AUDIT_SOURCE = "handover brd-dial-p0-audit.md (2026-12-17; CONFIRMED WITH CORRECTIONS, the cell DBK-reads)"
CORRECTIONS_BY = "orchestrator, audit corrections 2026-12-17"
CORRECTIONS = {
    "C1": ("5 seeds. seeds_for's projection made like for like: Phase 0's minutes a training example a fit (the main "
           "arm's median of minutes over fit size, 0.00179 in the audit) times the pilot's training examples summed over "
           "its fits a seed (each crossed cell's training examples after its early-stopping share, both nets at full "
           "size, then the picked net's curve points by their sizes: 0.25, 0.5 and half the windows, 0.5) times the "
           "seeds. Both projections are recorded: the old one as coded (28.68 h, 3 seeds) and the new one"),
    "C2": ("the epoch cap raised from 30 to 100 for the pilot and every later fit, early stopping unchanged (patience "
           "4). Each fit that still runs to the cap is a check row. A gate row that rests on a capped fit is reported "
           "and never read as 'none': a DHR state that would be DHR-none while a head's row rests on a capped fit is "
           "the check stop DHR-capped, not a cell"),
    "C3": ("the fan builder records each render's integrated loudness and its two halves' and refuses a render at or "
           "below the meter's floor (-70 LUFS, song_aug.lufs's clamp) in any of the three; the refused example takes "
           "its next sealed alternate draw. Every gate row is reported with the examples whose render is under -50 "
           "LUFS left out beside it; that row never decides"),
    "C4": ("label folds by capture: every label of one capture (all its amp versions: the key before '#') falls in the "
           "same fold; the folds stratified by the capture's class signature, seeded, dealt round-robin. A wide draw "
           "(no centre) takes a seeded fold of its own id"),
}
WORDING = {
    "W1": ("input gain's one-sided bootstrap p is about 0.02, above Holm's 0.05/7 at the freeze: it ships only if the "
           "pilot strengthens it"),
    "W2": "drive2 is worse than the true-class constant (an oracle the product lacks), not plainly decided worse",
    "W3": "cap counts: 5 and 12 fits ran 30 epochs; 4 and 10 were still improving when the cap cut them",
    "W4": ("main against control: the backings are disjoint between the player groups, the mix draws do not predict the "
           "class (AUC 0.50-0.51) and the length is fixed; the likely cause is that the control's input is not "
           "level-normalised and its fits were cut by the cap"),
    "W5": ("beside-only fragility: 384 of 2,542 bank renders under -50 LUFS (76 at the -70 clamp, mis-levelled by "
           "about 5 dB in their mixes); two cuts made after the fact (test rows with no sibling capture in training; "
           "renders above -50 LUFS) each leave input gain undecided"),
    "W6": ("pilot seeds: 3 as coded (28.68 h); like for like about 5.3 h for 5 seeds at the measured rate, so 5 (C1)"),
    "W7": ("the pass rests on input gain, a dry knob the plan expects near Cen; it shows nothing about the class in the "
           "product, the pedal switches or the effects"),
}

PILOT_PART = "pilot"
PILOT_WINDOWS, PILOT_K = 300, 10                    # 3,000 examples: 150 windows a player group, 10 presets each
SMOKE_WINDOWS, SMOKE_K = 6, 2                       # the smoke run: 12 examples (3 windows a group)
BATCH_WINDOWS = PILOT_WINDOWS                       # Phase 2: batches of 3,000, new windows first
JITTER_SHARE = 0.8                                  # 80% jitter around a centre, 20% wide
EFFECT_ON_P = 1.0 / 3.0                             # reverb, delay and tremolo each on independently
FACTORY_SHARE = 0.5                                 # an on-block: half factory (as shipped or reduced), half uniform
ALTERNATES = 3                                      # sealed redraws an example, taken in order when C3 refuses a render
DRAW_TRIES = 1000                                   # a refused draw (both cabs off, feedback above 0.6) is redrawn
KEEP_RENDERS = 30                                   # seeded renders kept as files for the stem-vs-render lag check
REPEAT_FIRST = 2                                    # the first two examples render twice: bit-exact, else a stop
LUFS_FLOOR, QUIET_LUFS = -70.0, -50.0               # C3: song_aug.lufs's clamp; the beside row's cut
PILOT_EPOCHS = 100                                  # C2
CURVE = (("p100", 1.0, "examples"), ("p25", 0.25, "examples"), ("p50", 0.5, "examples"),
         ("half_windows", 0.5, "windows"))         # the curve: shares of a cell's training examples, or of its windows
SEP_BATCHES = (1, 2, 4)                             # separation throughput at batch 1, 2 and 4 (60 extra separations)
THROUGHPUT_MIXES = 20
SEP_MATCH_DB = -60.0                                # a batched stem against the unbatched: board_retrain.P4's product bound
DISK_RATE_FIRST = 100                               # the disk rate measured on the first 100 examples
FX_TIME = ("reverb", "delay", "tremolo")            # the time-effect modules (dial-t's case)


def part_name(n):
    """(Pure.) The pilot is part 0; Phase 2's batches are batch1, batch2, ..."""
    return PILOT_PART if n == 0 else f"batch{int(n)}"


def draw_key(part):
    """(Pure.) The ledger key a part's draw.json is sealed under, before any of its renders."""
    return KEY_PILOT_DRAW if part == PILOT_PART else f"{KEY}_{part}_draw"


def capture_base(key):
    """(Pure.) C4: a label key's capture (the part before '#': every amp version of one capture or GOAT window)."""
    return str(key).split("#", 1)[0]


def capture_folds(labels, k=LABEL_FOLDS, seed=DIAL_SEED):
    """(Pure.) C4. labels: [(key, amp, cls)]. Captures stratified by their class signature (the sorted classes of their
    labels), each stratum shuffled by seed and dealt round-robin, the deal running on across strata. -> {key: fold}."""
    caps = {}
    for key, _, cls in labels:
        caps.setdefault(capture_base(key), set()).add(cls)
    sig = {c: "+".join(sorted(v)) for c, v in caps.items()}
    out_cap, i = {}, 0
    for stratum in sorted(set(sig.values())):
        cs = sorted(c for c, v in sig.items() if v == stratum)
        random.Random(f"{seed}|capture-folds|{stratum}").shuffle(cs)
        for c in cs:
            out_cap[c] = i % k
            i += 1
    return {key: out_cap[capture_base(key)] for key, _, _ in labels}


def wide_fold(example_id, k=LABEL_FOLDS, seed=DIAL_SEED):
    """(Pure.) C4: a wide draw's fold, seeded on its own id."""
    import hashlib

    return int(hashlib.sha256(f"{seed}|wide-fold|{example_id}".encode()).hexdigest(), 16) % k


def example_fold(row, folds):
    """(Pure.) row: {"id", "centre" (a label key, or None for a wide draw)}."""
    return folds[row["centre"]] if row.get("centre") else wide_fold(row["id"])


def pilot_split(rows, group, fold):
    """(Pure.) A5's crossed cell (group, fold): train on `group`'s examples outside `fold`, test on the other group's
    examples in `fold`. rows: [{"id", "group", "fold"}]. -> (train ids, test ids)."""
    tr = sorted(r["id"] for r in rows if r["group"] == group and r["fold"] != fold)
    te = sorted(r["id"] for r in rows if r["group"] != group and r["fold"] == fold)
    return tr, te


def curve_subset(rows, ids, point, seed=DIAL_SEED, tag=""):
    """(Pure.) A curve point's training ids: a seeded share of the examples ('examples'), or every example of a seeded
    share of the windows ('windows': half the windows at full K). rows: {id: {"window"}}."""
    name, share, unit = next(c for c in CURVE if c[0] == point)
    ids = sorted(ids)
    if share >= 1.0:
        return ids
    rng = random.Random(f"{seed}|curve|{point}|{tag}")
    if unit == "examples":
        return sorted(rng.sample(ids, int(round(share * len(ids)))))
    wins = sorted({rows[i]["window"] for i in ids})
    keep = set(rng.sample(wins, int(round(share * len(wins)))))
    return [i for i in ids if rows[i]["window"] in keep]


def curve_units(nets=len(NETS)):
    """(Pure.) Full-size fits a seed a cell: both nets at full size, then the picked net's other curve points by size."""
    return nets * 1.0 + sum(share for name, share, _ in CURVE if name != "p100")


def pilot_example_fits(cell_train_sizes, es_share=0.10, nets=len(NETS)):
    """(Pure.) C1: the training examples summed over one seed's fits: each crossed cell's training examples less its
    early-stopping share, times `curve_units`."""
    return sum(n * (1.0 - es_share) for n in cell_train_sizes) * curve_units(nets)


def phase0_rate(fits):
    """(Pure.) Phase 0's minutes a training example a fit: the main arm's median of minutes over fit size."""
    return median([r["minutes"] / r["fit"] for r in fits if r.get("arm") == "main" and r.get("fit")])


CAP_REFIT = 200                                     # DHR-capped's re-fit cap (the PR #739 review's F2; the orchestrator's call)


def cap_of(row):
    """(Pure.) The epoch cap a fit ran under: its own record's, else the pilot's (100)."""
    return int(row.get("cap") or PILOT_EPOCHS)


def capped(row, cap=None):
    """(Pure.) C2: a fit that ran to its epoch cap."""
    return int(row.get("epochs") or 0) >= (cap or cap_of(row))


def cut_by_cap(row, cap=None, patience=4):
    """(Pure.) A capped fit still improving when cut: best epoch (0-based) within the patience of the cap."""
    cap = cap or cap_of(row)
    return capped(row, cap) and row.get("best_epoch") is not None and row["best_epoch"] >= cap - patience


def lufs_refusal(whole, halves):
    """(Pure.) C3: why a render is refused (its integrated loudness or a half's at or below the meter's floor, or not
    finite), or None."""
    vals = [whole] + list(halves)
    if any(v is None or not math.isfinite(v) for v in vals):
        return f"loudness not finite: {vals}"
    if min(vals) <= LUFS_FLOOR:
        return f"at or below the meter's floor ({LUFS_FLOOR:g} LUFS): whole {whole:.1f}, halves {list(halves)}"
    return None


def quiet(render_lufs):
    """(Pure.) C3's beside cut: the render under -50 LUFS."""
    return render_lufs is not None and render_lufs < QUIET_LUFS


def oriented(gate):
    """(Pure.) A gate's measure oriented so that larger is better (an error difference negated), or None."""
    if not gate or gate.get("mean") is None and gate.get("auc") is None:
        return None
    if gate.get("kind") == "class":
        return gate["auc"]
    return -gate["mean"] if gate.get("kind") == "cont" else gate["mean"]


def curve_rising(by_point):
    """(Pure.) The plan's 'rising curve' on a head: its oriented measure better at 50% than at 25% and better at 100%
    than at 50%. by_point: {"p25": gate, "p50": gate, "p100": gate}."""
    v = [oriented(by_point.get(p)) for p in ("p25", "p50", "p100")]
    return None not in v and v[0] < v[1] < v[2]


DHR_CAPPED = "DHR-capped"                           # C2's check stop (not a cell): a non-shipping head on capped fits
DHR_CAPPED_THEN = ("re-fit the capped fits (each capped net, point, cell and seed, its own seed) at the cap " +
                   str(CAP_REFIT) + ", the other fits' states copied unchanged, and rerun the read once into a new read "
                   "folder (reads/<part>-cap" + str(CAP_REFIT) + "; report.json is written once); a second DHR-capped "
                   "stops for the orchestrator's decision")


def dhr_read(gates, rising, capped_heads):
    """(Pure.) DHR's state from the picked net's gates on the crossed cells. gates: {head: ship_gate}; rising: {effect
    head: bool}; capped_heads: heads whose rows rest on a capped fit. -> {"state", "code", "why", "then"}. C2 with the
    PR #739 review's F2: whatever the state, a named head that does not ship while its rows rest on capped fits is the
    check stop DHR-capped (a capped effect head could turn DHR-wide into DHR-drive-freeze, a capped drive head cd into
    DHR-fx), not a cell."""
    cd = any(gates[h]["ships"] for h in (CLASS_HEAD,) + DRIVE_HEADS if h in gates)
    fx = any(gates[h]["ships"] for h in EFFECT_SWITCHES if h in gates)
    state = {"cd": cd, "fx": fx, "fx_rising": any(bool(rising.get(h)) for h in EFFECT_SWITCHES)}
    held = sorted(h for h in capped_heads if h in gates and not gates[h]["ships"])
    if held:
        return {"state": state, "code": DHR_CAPPED, "then": DHR_CAPPED_THEN,
                "why": f"{held} do not ship and rest on fits that ran to the cap (C2): not read"}
    code = B_code(state, DHR_TABLE)
    return {"state": state, "code": code, "why": None,
            "then": next(c["then"] for c in DHR_TABLE if c["code"] == code)}


NET_PICK_RULE = ("the plan's net pick, read in the crossed cells at full size: dial-t ships only if a time-effect head "
                 "(the reverb, delay and tremolo modules' switches and knobs) is decided better than dial-p's (paired "
                 "on the same rows: |t - y| - |p - y| decided below 0, or the switch's balanced accuracy decided above "
                 "0) and no named head is decided worse than dial-p's on either held-out player group; else dial-p. "
                 "'Group' is read as both the head groups and the player groups (the stricter reading; the "
                 "implementer's, named for the review)")


def time_effect_head(name):
    return name.split("/", 1)[0] in FX_TIME


def net_pick(better, worse_by_group):
    """(Pure.) NET_PICK_RULE. better: the time-effect heads where dial-t is decided better; worse_by_group: {player
    group: [named heads where dial-t is decided worse]}. -> (net, why)."""
    worse = sorted({h for hs in worse_by_group.values() for h in hs})
    good = sorted(h for h in better if time_effect_head(h))
    if good and not worse:
        return NETS[1], f"dial-t decided better on {good}, worse on none"
    return NETS[0], (f"dial-t worse on {worse}" if worse else "no time-effect head decided better with dial-t")


def boot_values(items, stat, clusters, n=1000, seed=DIAL_SEED):
    """`pipeline_fix.cluster_boot`'s resamples themselves (the same draws in the same order), for a one-sided p."""
    rng = random.Random(seed)
    ids = sorted(set(clusters))
    by = {c: [it for it, k in zip(items, clusters) if k == c] for c in ids}
    vals = []
    for _ in range(n):
        v = stat([it for _ in ids for it in by[rng.choice(ids)]])
        if v is not None:
            vals.append(v)
    return vals


HOLM_BOOT = 20000                                   # one-sided p's resamples (F1: the smallest p under 0.05 / 116)


def _cluster_stat(kind, rows, clusters):
    """(Pure.) A decomposable head statistic as per-cluster sums, so a resample costs one pass over the clusters, not
    the rows: a knob's or a mic's mean difference, a switch's balanced-accuracy difference. -> (ids, sums, stat)."""
    ids = sorted(set(clusters))
    at = {c: j for j, c in enumerate(ids)}
    if kind in ("cont", "cat"):
        sums = [[0.0, 0] for _ in ids]
        for r, c in zip(rows, clusters):
            d = (abs(r["model"] - r["y"]) - abs(r["base"] - r["y"])) if kind == "cont" else \
                (int(r["k"] == r["y"]) - int(r["base"] == r["y"]))
            sums[at[c]][0] += d
            sums[at[c]][1] += 1

        def stat(tot):
            return tot[0] / tot[1] if tot[1] else None
    else:
        sums = [[0, 0, 0, 0, 0, 0] for _ in ids]       # on, model on-right, base on-right, off, model off-right, base
        for r, c in zip(rows, clusters):
            s = sums[at[c]]
            if r["y"]:
                s[0] += 1
                s[1] += int(r["p"] > 0.5)
                s[2] += int(bool(r["base_call"]))
            else:
                s[3] += 1
                s[4] += int(not r["p"] > 0.5)
                s[5] += int(not r["base_call"])

        def stat(tot):
            if not tot[0] or not tot[3]:
                return None
            return (tot[1] / tot[0] + tot[4] / tot[3]) / 2 - (tot[2] / tot[0] + tot[5] / tot[3]) / 2
    return ids, sums, stat


def one_sided_p(rows, gate, n=HOLM_BOOT, seed=DIAL_SEED):
    """(Pure apart from the bootstrap.) HOLM_RULE's p for one head: (k + 1) / (n + 1), k the resamples (clustered as
    the gate's interval was: by DI file or by label; `boot_values`' draws) on the wrong side (an error difference at or
    above 0; a switch's or a mic's accuracy difference at or below 0; the class AUC at or below 0.5), n the resamples
    with a value; never 0 (the PR #739 review's F1). None without resamples. The knobs, switches and mics resample
    per-cluster sums (the same draws, the same values as resampling the rows); the class AUC resamples the rows."""
    kind = gate["kind"]
    key = "label" if gate.get("interval_by") == "label" else "cluster"
    clusters = [r[key] for r in rows]
    if kind == "class":
        def stat(rs):
            return auc([r["p"] for r in rs], [r["y"] for r in rs])
        vals = boot_values(rows, stat, clusters, n, seed)
        wrong = (lambda v: v <= 0.5)
    else:
        ids, sums, stat = _cluster_stat(kind, rows, clusters)
        rng = random.Random(seed)
        width = len(sums[0]) if sums else 0
        idx = list(range(len(ids)))                 # rng.choice on the indices: the same draws as on the ids
        vals = []
        for _ in range(n):
            tot = [0] * width
            for _ in idx:
                s = sums[rng.choice(idx)]
                for j in range(width):
                    tot[j] += s[j]
            v = stat(tot)
            if v is not None:
                vals.append(v)
        wrong = (lambda v: v >= 0) if kind == "cont" else (lambda v: v <= 0)
    return (sum(1 for v in vals if wrong(v)) + 1) / (len(vals) + 1) if vals else None


def gate_cat(rows, n=1000, seed=DIAL_SEED):
    """(Pure.) A mic head (categorical; the pilot's amendment: the plan names no rule for the mics): the model's pick
    against Cen's mode by accuracy, decided above 0 (the interval's lower end), the wider clustering as A1's. rows:
    [{"cluster", "label", "y", "k", "base"}]."""
    def diff(rs):
        return mean(int(r["k"] == r["y"]) - int(r["base"] == r["y"]) for r in rs) if rs else None
    iv = wider_interval(rows, diff, n, seed)
    return {"head": None, "kind": "cat", "n": len(rows), "clusters": len({r["cluster"] for r in rows}),
            "labels": len({r.get("label") for r in rows}), "mean": diff(rows), **_ivs(iv),
            "decided_better": iv["lo"] is not None and iv["lo"] > 0}


def centre_cat(rows):
    """(Pure.) Cen of the mics: each label once, the mode (a tie takes the smaller index). rows: [{"cat": {name: index
    or None}}]."""
    votes = {}
    for r in rows:
        for k, v in (r.get("cat") or {}).items():
            if v is not None:
                votes.setdefault(k, {}).setdefault(int(v), 0)
                votes[k][int(v)] += 1
    return {k: min(c, key=lambda i: (-c[i], i)) for k, c in sorted(votes.items())}


HOLM_RULE = ("at the freeze the ship list is Holm-corrected over the family of every head read (each head with a "
             "gate on the last crossed read, about 116; the PR #739 review's F1), not only the heads A1's gate passes. "
             "Each passing head's one-sided bootstrap p is (k + 1) / (n + 1) on " + str(HOLM_BOOT) + " resamples "
             "(`one_sided_p`, the gate's own clustering; never 0, so the smallest p is under 0.05 / 116); it is computed "
             "for the passing heads only: a head that fails the 90% gate has a one-sided p of about 0.05 or more, so it "
             "ranks after the passing heads and never changes their multipliers (the passing heads take m, m - 1, ... "
             "in the order of their p). A head that ships uncorrected but not after Holm (adjusted p above 0.05) is "
             "named as a possible false ship and written at Cen; the class head is read by DCL and the effect heads by "
             "DFX as well")
HOLM_ALPHA = 0.05


def holm_family(ps, m):
    """(Pure.) Holm's step-down over a family of m heads of which `ps` ({head: p}) are the smallest (the rest rank
    after them): the i-th smallest takes the multiplier m - i (0-based), running maximum, at most 1. -> {head:
    adjusted p} (None stays None)."""
    named = sorted((p, k) for k, p in ps.items() if p is not None)
    if len(named) > m:
        raise ValueError(f"{len(named)} p values in a family of {m}")
    out, run = {k: None for k in ps}, 0.0
    for i, (p, k) in enumerate(named):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def holm_ship(gates, ps, alpha=HOLM_ALPHA):
    """(Pure.) HOLM_RULE. gates: {head: gate with "ships", or None (no rows)}; ps: {head: one-sided p} (the passing
    heads'). -> {"ships": [...], "dropped": [...], "adjusted": {head: p}, "family": m}."""
    family = sum(1 for g in gates.values() if g is not None)
    cand = {h: ps.get(h) for h, g in gates.items() if g and g.get("ships")}
    adj = holm_family(cand, family) if cand else {}
    keep = sorted(h for h, p in adj.items() if p is not None and p <= alpha)
    return {"ships": keep, "dropped": sorted(set(cand) - set(keep)), "adjusted": adj, "alpha": alpha,
            "family": family}


def grow_step(before, after, free_gb, mb_per_example, examples=BATCH_WINDOWS * PILOT_K):
    """(Pure.) GROW_RULE after a batch: the named heads improved by more than the new interval's half-width
    (`batch_improves`, on oriented measures), and the disk rule for the next one. -> {"improved", "grow", "disk_ok",
    "why"}."""
    def ori(gs):
        out = {}
        for h, g in (gs or {}).items():
            if g is None:
                continue
            if g.get("kind") == "cont":
                if None in (g.get("mean"), g.get("lo90"), g.get("hi90")):
                    continue
                out[h] = {"mean": -g["mean"], "lo90": -g["hi90"], "hi90": -g["lo90"]}
            else:
                m = g.get("auc") if g.get("kind") == "class" else g.get("mean")
                out[h] = {"mean": m, "lo90": g.get("lo90"), "hi90": g.get("hi90")}
        return out
    imp = batch_improves(ori(before), ori(after))
    disk = next_batch_fits(free_gb, mb_per_example, examples)
    grow = bool(imp) and disk
    why = ("a named head improved and the disk holds the next batch" if grow else
           "no named head improved by more than its interval's half-width" if not imp else
           f"free disk after the next batch would fall under {DISK_FLOOR_GB:g} GB")
    return {"improved": imp, "grow": grow, "disk_ok": disk, "why": why}


REFUSED_MAX_SHARE = 0.02                            # the review's S1: fully refused examples, a stop above this share
REFUSED_CLUSTER_MIN = 3                             # ... or at least this many with more than half in one amp and class
REFUSED_RULE = ("verify renders stops when the examples refused with every alternate (C3) exceed 2% of the part, or "
                "number at least 3 with more than half of them in one (amp, class) cell (a wide draw's class 'none'), "
                "so C3 cannot thin one label region unseen (the PR #739 review's S1)")


def refused_stop(ex, rows):
    """(Pure.) REFUSED_RULE. ex: the part's examples; rows: {id: render row}. -> why, or None."""
    refused = [e for e in ex if (rows.get(e["id"]) or {}).get("refused_all")]
    if not ex or not refused:
        return None
    share = len(refused) / len(ex)
    if share > REFUSED_MAX_SHARE:
        return f"{len(refused)} of {len(ex)} examples refused with every alternate ({share:.1%} > 2%)"
    cells = {}
    for e in refused:
        k = f"{e['amp']}|{e.get('cls') or 'none'}"
        cells[k] = cells.get(k, 0) + 1
    top = max(sorted(cells), key=lambda k: cells[k])
    if len(refused) >= REFUSED_CLUSTER_MIN and cells[top] * 2 > len(refused):
        return f"{cells[top]} of the {len(refused)} fully refused examples are in one cell ({top})"
    return None


# --- the F4 guards: Phase 2's fits and the freeze follow the pilot's sealed result ------------------------------------------------------

PHASE2_CELLS = ("DHR-wide", "DHR-drive-grow", "DHR-fx")
FREEZE_CELLS = ("DHR-wide", "DHR-drive-grow", "DHR-drive-freeze", "DHR-fx")
NO_DRT_CELLS = ("DHR-fx",)                           # DRT does not apply there (DHR_TABLE)
DRT_NOT_FREEZE = ("DRT-plugin-first",)               # its then: Phase 2b, then DRT once more
OUTCOME_SEAL = "{\"sha256\": outcome.json's sha256, \"code\": its cell}"
PILOT_GATE_RULE = (
    "the PR #739 review's F4: Phase 2's fits (a batch) and the freeze refuse unless origin/main's ledger holds "
    + KEY_PILOT + " (the pilot report's sha256; the re-fit folder's report when DHR-capped sent it there) and "
    + KEY_PILOT_OUT + " (" + OUTCOME_SEAL + ", written by pilot-outcome from that report) with a cell whose then leads "
    "there: a batch needs DHR-wide, DHR-drive-grow or DHR-fx; the freeze DHR-wide, DHR-drive-grow, DHR-drive-freeze "
    "or DHR-fx. Both also need DRT's sealed record (" + KEY_REALAMP + ": realamp/drt.json's sha256; the record holds "
    "its DRT code and the heads it removes), except on DHR-fx, where DRT does not apply; the freeze refuses on "
    "DRT-plugin-first (Phase 2b, then DRT once more). The freeze's DRT removals are read from that record only. A "
    "DHR-fault or DHR-capped report has no outcome (pilot-outcome refuses)")


FREEZE_WAITS_RULE = (
    "the PR #739 re-check's R1: pilot-freeze refuses until origin/main's ledger holds " + KEY_FREEZE_AMEND + ", the "
    "later PR's amendment (the product's amp pick at the freeze, DRT coded and its record, and a check that the "
    "growth has ended: the last grow.json says grow false, for the Phase 2 cells). Until then no freeze runs on any "
    "cell, DHR-fx included (where DRT does not apply), and the interim every-amp DFX rule (FREEZE_AMPS_RULE) is never "
    "used")


def pilot_gate(step, outcome_code, drt_code=None):
    """(Pure.) PILOT_GATE_RULE. step: 'batch' or 'freeze'; outcome_code: the sealed pilot outcome's DHR cell;
    drt_code: the sealed DRT record's code, or None. -> why refused, or None."""
    allowed = PHASE2_CELLS if step == "batch" else FREEZE_CELLS
    if outcome_code not in allowed:
        return f"the pilot's sealed cell {outcome_code!r} does not lead to {step} (needs one of {list(allowed)})"
    if outcome_code in NO_DRT_CELLS:
        return None
    if drt_code is None:
        return f"{outcome_code} needs DRT first: no sealed {KEY_REALAMP_OUT}"
    if drt_code not in {c["code"] for c in DRT_TABLE}:
        return f"DRT's record has no DRT cell ({drt_code!r})"
    if step == "freeze" and drt_code in DRT_NOT_FREEZE:
        return f"{drt_code}: Phase 2b, then DRT once more, before the freeze"
    if step == "batch" and drt_code in DRT_NOT_BATCH:
        return f"{drt_code}: Phase 2b, then DRT once more, before any batch (the PR #745 review's F2)"
    return None


FREEZE_AMPS_RULE = (
    "the product does not average over the amps: it computes the model's three per-amp answers and the stock-DI pick "
    "(product_path.pick_amp, renders) chooses one, whose preset (effects included) it writes; the class head reads the "
    "audio only, so its call is the same on every amp. At zero renders the freeze does not know the picked amp, so DCL "
    "reads the class call (amp-free) and DFX reads each amp's effect calls: an effect meets DFX's bar only if it meets "
    "it on every amp's calls, and DFX-held applies when any amp's calls are on for more than half of the brdi-1 songs "
    "(the conservative stand-in, open for the orchestrator). Every song's per-amp calls and the amps' disagreement "
    "are recorded beside")

FREEZE_RULE = ("the frozen nets: the picked net trained on every example of every part (both player groups, all folds), "
               "its seeds as fitted, early stopping on 10% of the DI files, the cap 100; each state's sha256; the ship "
               "list from the last crossed read (A1's gate, then Holm: HOLM_RULE; DRT's removals applied); Cen per "
               "(amp, class) over every centre label (each once; the mics' mode beside); the readout (continuous: "
               "mixture median; switches: p above 0.5; mics: the arg max; class: p(crunch) above 0.5); then, at zero "
               "renders, DCL on the 32 built songs' stored product stems, DFX on the 28 held-out effect songs' stored "
               "stems and the effect heads' on-rate on the brdi-1 stems, per amp (FREEZE_AMPS_RULE). The DRT removals "
               "come from DRT's sealed record (PILOT_GATE_RULE). Sealed as " + KEY_FREEZE + " before any board render")


def dfx_per_amp(e, fx_calls, fx_truth, rel_calls, ships):
    """(Pure.) FREEZE_AMPS_RULE for one effect switch. fx_calls / rel_calls: {song: {"by_amp": {amp: {"sw": {head:
    p}}}}}; fx_truth: {song: bool}; ships: the heads that ship by the gate. -> {"code", "bars", "released_rates",
    "released_most", "disagree"}."""
    on = {a: {t: c["by_amp"][a]["sw"][e] > 0.5 for t, c in fx_calls.items()} for a in AMPS}
    rel = {a: {t: c["by_amp"][a]["sw"][e] > 0.5 for t, c in rel_calls.items()} for a in AMPS}
    bars = {a: fx_bar(on[a], fx_truth) for a in AMPS}
    most = {a: released_most(rel[a]) for a in AMPS}
    if e not in ships:
        st = {"plugin_ships": False}
    else:
        st = {"plugin_ships": True, "bar_met": all(b["bar_met"] for b in bars.values()),
              "released_most": any(most.values())}
    dis = {k: sum(1 for t in calls if len({calls_a[t] for calls_a in by.values()}) > 1)
           for k, (calls, by) in (("dfx_songs", (fx_calls, on)), ("released_songs", (rel_calls, rel)))}
    return {"code": B_code(st, DFX_TABLE), "bars": bars, "released_most": most,
            "released_rates": {a: (sum(r.values()) / len(r) if r else None) for a, r in rel.items()}, "disagree": dis}


def freeze_record(net, states, gates, ps, cen, drt=None, dcl=None, dfx=None, released_rates=None, parts=None):
    """(Pure.) The freeze record's body. states: [{"seed", "sha256"}]; gates: the last crossed read's {head: gate};
    ps: {head: one-sided p}; cen: the centres; drt: DRT's sealed record ({"code", "removed", "sha256"}; None on DHR-fx,
    PILOT_GATE_RULE): its removals leave the ship list; dcl: dcl_read's result with its code; dfx: {effect switch: DFX
    code}; released_rates: {effect switch: the on-rate on the brdi-1 stems at each song's picked amp} (FREEZE_PICK_RULE;
    the every-amp stand-in's {amp: rate} before the freeze's amendment)."""
    h = holm_ship(gates, ps)
    drt_removed = tuple((drt or {}).get("removed") or ())
    ships = [x for x in h["ships"] if x not in set(drt_removed)]
    fx_ship = {e: (dfx or {}).get(e) == "DFX-ships" for e in EFFECT_SWITCHES}
    final = sorted(x for x in ships if x not in EFFECT_SWITCHES or fx_ship[x])
    if CLASS_HEAD in final and (dcl or {}).get("code") != "DCL-ships":
        final.remove(CLASS_HEAD)
    return {"key": KEY_FREEZE, "net": net, "states": sorted(states, key=lambda s: s["seed"]), "parts": parts,
            "holm": h, "drt": drt, "drt_removed": sorted(drt_removed), "dcl": dcl, "dfx": dfx,
            "released_on_rates": released_rates,
            "ship_list": final, "centres": cen, "rule": FREEZE_RULE, "readout": READOUT_RULE}


READOUT_RULE = ("continuous heads: the mixture median, averaged over seeds and both halves; switches: p above 0.5; mics: "
                "the arg max; the class: p(crunch) above 0.5; a head off the ship list is written at Cen for the "
                "predicted amp and class (`written`); an effect off the list is off")


LAG_RULE_2026_12_17 = (
    "verify renders' render-lag rule (board_retrain.render_lag_check, GCC-PHAT below 2 kHz, the calibrated band) reads "
    "only the kept renders whose rendered preset has every time effect off (reverb, delay, tremolo) and no room mic on "
    "(a cab's room mic with that cab on); every other kept render's lag is recorded beside, never deciding. The "
    "KEEP_RENDERS seeded kept renders are drawn from the examples eligible by their own preset (the first "
    "REPEAT_FIRST kept as before; the smoke run keeps all). Why (the smoke stop of 2026-12-17 and diagnostic B, 8 "
    "render calls): example bbfc3f7b7555 read 915 samples by GCC-PHAT as drawn, with its delay off, at delay mix 0, at "
    "tape drive 0 and with two other factory delay files, so not the delay; it read 61 with its right room mic off "
    "and 76 with its left cab's polarity normal: the room mic carried most of the energy (-13.4 LUFS with it, -20.3 "
    "without) and GCC-PHAT read the room path, while the direct path was aligned. Nothing downstream assumes the "
    "render aligned with the DI or the backing (the mix adds an unaligned backing section; the features, dial-t's lag "
    "input and Cen read the stem or the labels alone; the stem-vs-render check compares a stem with its own render)")
AMENDED = {"2026-12-17": {"lag_rule": LAG_RULE_2026_12_17,
                          "by": "orchestrator, after diagnostic B (pilot-diag/results.json, results-2.json)"}}


def lag_eligible(settings):
    """(Pure.) LAG_RULE_2026_12_17: a preset whose render the lag rule reads: every time effect off and no room mic on
    (a cab's room mic with that cab on)."""
    def on(k):
        return str(settings.get(k, "false")).strip().lower() in ("true", "1")
    if any(on(f"{e}/{e}Active") for e in EFFECTS):
        return False
    return not any(on(f"cabParameters/{c}RoomActive") and on(f"cabParameters/{c}CabActive") for c in ("left", "right"))


def pilot_amend():
    """`phase_board_dial_pilot_amend`'s body (zero renders; deterministic: the pilot's steps refuse unless origin/main's
    ledger holds exactly this). Later rules go in its dated "amended" sub-record (first, so the ledger only gains
    lines)."""
    d = {
        "amended": AMENDED,
        "declared": ("2026-12-17, units U3 (the fan builder) and U4 (the pilot's fits and read, the batches, the freeze) "
                     "of the brd-dial plan, with the Phase 0 audit's corrections C1-C4 (" + CORRECTIONS_BY + "); zero "
                     "renders"),
        "source": AUDIT_SOURCE,
        "corrections": {"by": CORRECTIONS_BY, **CORRECTIONS},
        "wording": WORDING,
        "gate": {"board_entry": "brd-dial (T10)", "product_change": ("the search starts from the dial preset, with its "
                                                                     "effects, class and switches"),
                 "cheapest": "the pilot is the next declared step (DBK-reads)", "next": "the DHR table, then DRT",
                 "end_to_end": "brdi-1 by ear against the product decides"},
        "draw": {"windows": PILOT_WINDOWS, "k": PILOT_K, "smoke": {"windows": SMOKE_WINDOWS, "k": SMOKE_K},
                 "jitter_share": JITTER_SHARE, "effect_on_p": "1/3", "factory_share": FACTORY_SHARE,
                 "alternates": ALTERNATES, "draw_tries": DRAW_TRIES, "feedback_max": FEEDBACK_MAX,
                 "rule": FAN_DRAW_RULE},
        "build": FAN_BUILD_RULE,
        "checks": FAN_CHECK_RULE,
        "fit": {"cells": [f"{g}|{f}" for g, f in PHASE0_CELLS], "label_folds": "C4: by capture",
                "curve": [list(c) for c in CURVE], "epochs": PILOT_EPOCHS, "patience": 4,
                "seeds": "C1: seeds_for(phase0_rate, pilot_example_fits)", "order": PILOT_FIT_ORDER},
        "read": {"dhr": DHR_RULE, "capped": CORRECTIONS["C2"], "capped_reach": (
                     "any named head that does not ship while its rows rest on capped fits (any capped full-size fit "
                     "of the picked net) is DHR-capped, whatever the state (the PR #739 review's F2); capped fits at "
                     "the curve points are reported beside the rising-curve read"), "capped_then": DHR_CAPPED_THEN,
                 "cap_refit": CAP_REFIT, "quiet_beside": CORRECTIONS["C3"],
                 "net_pick": NET_PICK_RULE, "mics": "gate_cat: accuracy against Cen's mode (the plan names no mic rule)",
                 "heads": {"class": CLASS_HEAD, "drive": list(DRIVE_HEADS), "effects": list(EFFECT_SWITCHES)}},
        "grow": {"rule": GROW_RULE, "batch_windows": BATCH_WINDOWS, "disk_floor_gb": DISK_FLOOR_GB,
                 "draw_keys": f"{KEY_PILOT_DRAW} for the pilot; {KEY}_batch<n>_draw for batch n"},
        "freeze": {"rule": FREEZE_RULE, "holm": HOLM_RULE, "holm_boot": HOLM_BOOT, "amps": FREEZE_AMPS_RULE,
                   "readout": READOUT_RULE},
        "guards": {"bank_outcome": ("every pilot step refuses unless origin/main's ledger holds " + KEY_BANK_OUT + " ("
                                    + OUTCOME_SEAL + ") with the code DBK-reads, equal to Phase 0's outcome.json "
                                    "(the PR #739 review's F3)"),
                   "pilot_result": PILOT_GATE_RULE, "freeze_waits": FREEZE_WAITS_RULE, "refused": REFUSED_RULE},
        "keys": {"this": KEY_PILOT_AMEND, "bank_outcome": KEY_BANK_OUT, "draw": KEY_PILOT_DRAW, "records": KEY_PILOT,
                 "outcome": KEY_PILOT_OUT, "drt": KEY_REALAMP, "freeze_amend": KEY_FREEZE_AMEND, "freeze": KEY_FREEZE},
        "review": ("PR #739 review (2026-12-17, PASS WITH FIXES): F1-F4 and S1-S3 applied; the orchestrator's calls; "
                   "the re-check's R1 (the freeze waits on " + KEY_FREEZE_AMEND + ")"),
        "renders": {"pilot_about": 6000, "separations_about": 3060, "note": "expectations, not limits"},
        "code": ["learn/board_dial.py", "learn/dial_fans.py", "learn/dial_fans_chain.zsh", "learn/dial_net.py",
                 "learn/dial_read.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


FAN_DRAW_RULE = (
    "per part, seeded (DIAL_SEED, the part's name): the windows from the census's kept windows, half from each player "
    "group, unused windows first (Phase 2's 'new windows first'); per window K examples. An example: the amp uniform; "
    "a centre label uniform among the census's centre labels of that amp; mode jitter (p 0.8) or wide; every learned "
    "control (full_space.dims and the springs) jittered around the centre (sigma 0.1 in unit space, switches kept with "
    "p 0.7, else a fair coin) or drawn wide (uniform; the gate threshold under the factory 95th percentile; switches a "
    "fair coin), full_space's rule on all controls rather than its new ones only; then reverb, delay and tremolo each "
    "on with p 1/3: an on-block half factory (a census factory file with the effect on, held-out files excluded, "
    "board_fx.block_settings as shipped or reduced at the file's own tempo) and half uniform (the module's learned "
    "controls uniform in unit space), an off effect switched off; sync off, ping-pong off and width 0 (board_fx.FIXED), "
    "the doubler off, every section on; a uniform block's delay feedback is drawn under 0.6 and a factory block's "
    "delay feedback above 0.6 is set to 0.6, the file kept with its time and mix (the PR #739 review's point 3: 4 of "
    "the 56 held-in delay files; the count is in draw.json); a draw with both cabs off is redrawn (up to 1,000 tries; "
    "the feedback check stays as a guard). The class label is the centre's (a wide draw carries none). Each example also draws its backing section "
    "(its group's census-kept sections, never its window's own session or band: board_retrain.backing_out) and its mix "
    "(board_retrain.MIX), and 3 sealed alternate presets taken in order when C3 refuses a render")
FAN_BUILD_RULE = (
    "bank: each used backing section built as stem_pairs.bank_section builds it (CPU). render (3 shards, the render-path "
    "gate, a fresh process a render with one silent prime: board_fx_build.render_doc; at most 3 render processes): each "
    "example's preset through its window's measured DI section (the stem-pairs bank's windows/<id>.npy, read only, its "
    "sha256 checked), its loudness and its halves' recorded and C3's refusal applied (the next alternate is rendered); "
    "the mix (stem_pairs.mix_of) stored as 24-bit FLAC with its sha256; the render kept only for the 30 seeded lag "
    "examples, the smoke run and the repeats. separate (the msst venv, MPS, one MPS job, never beside a render): the "
    "throughput check first (20 mixes at batch 1, 2 and 4; a batched stem must match the unbatched within -60 dB, else "
    "batch 1), then each mix through X-LANCE as the product calls it (direct_stems.stem_separator(trusted_data.SEP)) "
    "and the stem stored as 24-bit FLAC. features (CPU): the stem's and the mix's uint8 mel halves "
    "(pretrain_set.halves_mel), their half loudness, the stem's lag features (dial_net.lag_features), the label "
    "(full_space.encode) and the class; the centres' encodings once a part")
FAN_CHECK_RULE = (
    "verify draw: every window, backing session and centre in the census's kept sets (no leak hit), K examples a "
    "window, every draw within its tries. verify renders: every example rendered or refused with every alternate "
    "(counted; each refused draw topped up by its alternate), the first two examples' repeats bit-exact (else a stop), "
    "the GCC-PHAT render lag in board_retrain's calibrated band. verify stems: stem_pairs' stem checks (finite, the "
    "length, not silent), the stem-vs-render lag (board_retrain.stem_lag_ok2) on the kept renders, the mixes rebuilt "
    "to their sha256 on the kept renders, 3 product-path checks within -60 dB, MB an example on the first 100. The "
    "smoke run (12 examples) passes these before the pilot's own renders")
PILOT_FIT_ORDER = (
    "the gradient check (MPS against CPU on dial-t's first real batch: the lag branch's), then for each seed the 8 "
    "crossed cells with both nets at full size; the net pick (NET_PICK_RULE); then the picked net's curve points (25%, "
    "50%, half the windows at full K); the read (DHR) with C2's check rows and C3's beside rows; report.json once; "
    "then the seal " + KEY_PILOT)


# --- A3: DCL, the class head's freeze read on the 32 built songs -------------------------------------------------------------------

DCL_RULE = ("A3, read once at the freeze at zero renders: the frozen class head on the 32 built songs' stored product "
            "stems (brda-1's 19 clean, brdd-1's 13 crunch; the class known), the call p(crunch) above 0.5, no retraining "
            "and no threshold tuned on these songs. CLP's bar: the exact 90% interval's lower end above one half within "
            "each class (at least 14 of 19 clean and 10 of 13 crunch). The row joins the freeze record")
DCL_TABLE = (
    {"code": "DCL-ships", "match": {"clean_above": True, "crunch_above": True},
     "when": "both classes above one half (CLP's bar)",
     "then": ("the class head picks the levelling and the stock DIs; on a clash with research the song's reading wins, "
              "with no question (the user, 2026-12-16); research only when the model cannot read the song"),
     "best": PRODUCT},
    {"code": "DCL-research", "match": ({"clean_above": False}, {"crunch_above": False}),
     "when": "either class at or under one half",
     "then": "research's class stays, as a named exception (DHR-fx's); brdi-1's letters carry research's class",
     "best": PRODUCT},
)


def dcl_states():
    return [{"clean_above": a, "crunch_above": b} for a in (False, True) for b in (False, True)]


def dcl_read(calls, known):
    """(Pure.) calls: {tag: called class}; known: {tag: known class}. -> {"by_cls", "state"} (`board_one.clp_read`'s
    form, imported)."""
    from learn import board_one as O

    r = O.clp_read(calls, known, CONF)
    return {"by_cls": r["by_cls"], "state": {f"{c}_above": r["by_cls"][c]["above"] for c in CLASSES}}


# --- A6: DFX, an effect head's freeze read -------------------------------------------------------------------------------------------

FX_BAR = {"max_false_on_rate": 0.20, "min_true_on": 3, "min_truth_off": 5, "min_truth_on": 3}   # settled (the review)
DFX_RULE = ("A6, read once at the freeze, at zero renders: each effect head that ships by the pilot's gate makes its call "
            "on the 28 held-out effect songs' stored stems (brd-fx's page set; only DI files, sessions and the truth's "
            "on/off are read, after the freeze). It ships only if its false-on rate (false on-calls over the songs with "
            "the effect off) is at most FX_BAR's and its true on-calls are at least FX_BAR's; it can meet the bar only "
            "when the 28 hold at least 5 songs with the effect off and at least 3 with it on, else DFX-off-bar, 'not "
            "readable on the 28' (the guard is coded here, before anyone reads the 28's on/off counts at the freeze). "
            "Named: the 28 are plugin wet twins, mostly on one GOAT player's DIs, so from the fans' family of sources; the "
            "source guard against released songs is DFX-held. Before the sitting, its "
            "on-rate on the brdi-1 stems is reported against its training rate; a head that calls on for more than half "
            "of the brdi-1 songs is held off")
DFX_TABLE = (
    {"code": "DFX-off-plugin", "match": {"plugin_ships": False},
     "when": "the head does not ship by the pilot's gate", "then": "written off", "best": PRODUCT},
    {"code": "DFX-off-bar", "match": {"plugin_ships": True, "bar_met": False},
     "when": ("it misses the precision bar on the 28 held-out effect songs, or the 28 are not readable for it (under 5 "
              "songs off or under 3 on)"), "then": "written off", "best": PRODUCT},
    {"code": "DFX-held", "match": {"plugin_ships": True, "bar_met": True, "released_most": True},
     "when": "it meets the bar but calls on for more than half of the brdi-1 songs",
     "then": "held off (it would fire on most released songs: the source, not the effect)", "best": PRODUCT},
    {"code": "DFX-ships", "match": {"plugin_ships": True, "bar_met": True, "released_most": False},
     "when": "it meets the bar and calls on for at most half of the brdi-1 songs",
     "then": "ships: the effect from the song's reading", "best": PRODUCT},
)


def dfx_states():
    return [{"plugin_ships": False}] + [{"plugin_ships": True, "bar_met": b, "released_most": r}
                                        for b in (False, True) for r in (False, True)]


def fx_bar(calls, truth, bar=None):
    """(Pure.) calls, truth: {song: bool}. -> {"true_on", "false_on", "truth_off", "truth_on", "false_on_rate",
    "readable", "bar_met"}."""
    bar = bar or FX_BAR
    tags = sorted(truth)
    missing = [t for t in tags if t not in calls]
    if missing:
        raise SystemExit(f"no call for {missing}")
    tp = sum(bool(calls[t]) and bool(truth[t]) for t in tags)
    fp = sum(bool(calls[t]) and not truth[t] for t in tags)
    off = sum(not truth[t] for t in tags)
    on = len(tags) - off
    rate = fp / off if off else None
    readable = off >= bar["min_truth_off"] and on >= bar["min_truth_on"]
    return {"true_on": tp, "false_on": fp, "truth_off": off, "truth_on": on, "false_on_rate": rate,
            "readable": readable,
            "bar_met": readable and rate is not None and rate <= bar["max_false_on_rate"] and tp >= bar["min_true_on"]}


def released_most(calls):
    """(Pure.) calls: {song: bool} on the brdi-1 stems. More than half on."""
    return bool(calls) and sum(bool(v) for v in calls.values()) * 2 > len(calls)


# --- Phase 3: DKS per class (A7) ---------------------------------------------------------------------------------------------------

DKS_OPEN, DKS_NR, DKS_UNDECIDED = "DKS-open", "DKS-not-readable", "DKS-undecided"
DKS_GAINS, DKS_COSTS_SMALL, DKS_COSTS_HEARD = "DKS-gains", "DKS-costs-small", "DKS-costs-heard"
DKS_COSTS = (DKS_COSTS_SMALL, DKS_COSTS_HEARD)
NOT_READABLE_BAND, HEARD_SIZE = 0.05, 0.10
DKS_RULE = ("per class, d = ln(J0_B brd-dial / J0_B brd-tame) through the true DI, half B, on the TMK check's 32 built "
            "songs, the 90% t interval by song (clustered by session beside). A7: inside +-0.05 is not readable by the "
            "score whatever its sign; a cost is the lower end above 0 and not inside +-0.05 (heard-size when the mean is "
            "+0.10 or more); a gain is the upper end below 0 and not inside +-0.05; anything else spans 0 (undecided)")
DKS_TABLE = (
    {"code": DKS_OPEN, "match": {"finite": False},
     "when": "no interval (under 2 songs, or a number that is not finite)", "then": "stop and report", "best": PRODUCT},
    {"code": DKS_NR, "match": {"finite": True, "inside": True},
     "when": "the interval inside +-0.05", "then": "the page (tie goes to newer; not readable by the score)",
     "best": PRODUCT},
    {"code": DKS_GAINS, "match": {"finite": True, "inside": False, "hi_lt0": True},
     "when": "the upper end below 0", "then": "the page", "best": PRODUCT},
    {"code": DKS_COSTS_SMALL, "match": {"finite": True, "inside": False, "lo_gt0": True, "mean_ge": False},
     "when": "the lower end above 0, the mean under +0.10", "then": "the page, with the cost stated beside",
     "best": PRODUCT},
    {"code": DKS_COSTS_HEARD, "match": {"finite": True, "inside": False, "lo_gt0": True, "mean_ge": True},
     "when": "the lower end above 0, the mean +0.10 or more",
     "then": "Phase 2b (the dry heads fine-tuned on the 690 real rows' stems), DKS once more; still so: to the user before "
             "any sitting", "best": PRODUCT},
    {"code": DKS_UNDECIDED, "match": {"finite": True, "inside": False, "hi_lt0": False, "lo_gt0": False},
     "when": "the interval spans 0 and reaches beyond +-0.05", "then": "the page (undecided is not failed)",
     "best": PRODUCT},
)


def dks_states():
    out = [{"finite": False}, {"finite": True, "inside": True}]
    for hi_lt0, lo_gt0 in ((True, False), (False, True), (False, False)):
        for m in (False, True):
            if not lo_gt0 and m:
                continue
            out.append({"finite": True, "inside": False, "hi_lt0": hi_lt0, "lo_gt0": lo_gt0, "mean_ge": m})
    return out


def dks_state(read):
    """(Pure.) The features a class's DKS read is coded by ({"mean", "lo90", "hi90"})."""
    m, lo, hi = (read or {}).get("mean"), (read or {}).get("lo90"), (read or {}).get("hi90")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (m, lo, hi)):
        return {"finite": False}
    if -NOT_READABLE_BAND < lo and hi < NOT_READABLE_BAND:
        return {"finite": True, "inside": True}
    return {"finite": True, "inside": False, "hi_lt0": hi < 0, "lo_gt0": lo > 0, "mean_ge": lo > 0 and m >= HEARD_SIZE}


def dks_code(read):
    return B_code(dks_state(read), DKS_TABLE)


def dks_summary(by_cls):
    """(Pure.) {cls: DKS code} -> "costs" (a cost on any class), "gains" (a gain on a class and no cost) or "neither"."""
    codes = [by_cls.get(c) for c in CLASSES]
    if any(c in DKS_COSTS for c in codes):
        return "costs"
    return "gains" if any(c == DKS_GAINS for c in codes) else "neither"


def dks_next(by_cls):
    """(Pure.) What runs after DKS: 'stop' (an open class), '2b' (a heard-size cost on a class), else 'page'."""
    codes = [by_cls.get(c) for c in CLASSES]
    if any(c == DKS_OPEN or c is None for c in codes):
        return "stop"
    return "2b" if DKS_COSTS_HEARD in codes else "page"


# --- Phase 4: BRDI (A7: tie goes to newer, decided worse keeps) -------------------------------------------------------------------

HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN = "heard above", "heard below", "not known by ear"   # board.READINGS
READINGS = (HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN)
MIN_DIFF_CARDS = 6                                 # settled by the PR review (A7): cards on the page before any ear call
SHARE_RULE = ("the board's share rule (ladder_ear.pair_row), on the cards on the page only (the PR review's finding 1): "
              "each card one cluster, a preference 1 or 0, a tie by the listener counted as half, the 90% jackknife t "
              "interval on the mean. Songs whose two presets have the same sound by the null rule get no card and never "
              "enter the deciding share; they are reported beside as 'as ties on all songs' (brdd-1's form). With fewer "
              "than MIN_DIFF_CARDS (6) cards on the page the ear is not read: the reading is 'not known by ear' whatever "
              "the interval (at 6 a unanimous page first decides by an exact sign read: lower bound 0.61), and a share of "
              "0.5 or more is level-thin, a stated reason. diff_cards = the cards on the page")
BRDI_TABLE = (
    {"code": "BRDI-void", "match": {"read": False},
     "when": "under 85% of the cards answered (`board.min_read`)", "then": "the sheet is not read; finish it",
     "best": PRODUCT},
    {"code": "BRDI-above", "match": {"read": True, "reading": HEARD_ABOVE},
     "when": "the share's 90% interval above 0.5, at least MIN_DIFF_CARDS cards on the page",
     "then": ("the product switches to brd-dial (Phase 5); a class cost by the score (DKS) is stated beside, as "
              "DKS-costs-small's is (the ear decides; A7 covers the level case only)"), "best": DIAL},
    {"code": "BRDI-level-switch",
     "match": {"read": True, "reading": NOT_KNOWN, "share_ge_half": True, "dks": ("gains", "neither"), "enough": True},
     "when": ("the interval spans 0.5, the share 0.5 or more, no class decided worse by the score, at least "
              "MIN_DIFF_CARDS cards differ"),
     "then": ("switch (the user's rule, 2026-12-16: tie goes to newer); it also removes brd-model, the research class "
              "and the delay stage"), "best": DIAL},
    {"code": "BRDI-level-thin",
     "match": {"read": True, "reading": NOT_KNOWN, "share_ge_half": True, "dks": ("gains", "neither"), "enough": False},
     "when": "as level-switch, but fewer than MIN_DIFF_CARDS cards differ",
     "then": ("keep the product. Stated reason: too few cards differ to read a level result; next: more released songs "
              "(the user's call)"), "best": PRODUCT},
    {"code": "BRDI-level-cost",
     "match": {"read": True, "reading": NOT_KNOWN, "share_ge_half": True, "dks": "costs"},
     "when": "the interval spans 0.5, the share 0.5 or more, a class decided worse by the score (DKS costs)",
     "then": ("keep the product. Stated reason: decided worse by the score on <class> (A7; a per-class switch would add "
              "a route, not offered). Next: Phase 2b, then DKS once more"), "best": PRODUCT},
    {"code": "BRDI-lean-keep",
     "match": {"read": True, "reading": NOT_KNOWN, "share_ge_half": False, "dks": ("costs", "neither")},
     "when": "the interval spans 0.5, the share under 0.5, the score not showing a gain",
     "then": ("keep the product. Stated reason: the ear leans against and the score does not favour it. Next: the "
              "blamed head groups leave the ship list; another page is the user's call"), "best": PRODUCT},
    {"code": "BRDI-lean-gains",
     "match": {"read": True, "reading": NOT_KNOWN, "share_ge_half": False, "dks": "gains"},
     "when": "the interval spans 0.5, the share under 0.5, a gain by the score and no cost",
     "then": "the user's call, with both numbers", "best": PRODUCT},
    {"code": "BRDI-below", "match": {"read": True, "reading": HEARD_BELOW},
     "when": "the share's 90% interval below 0.5, at least MIN_DIFF_CARDS cards on the page",
     "then": "keep the product; brd-dial parks, or returns with Phase 2b if unused", "best": PRODUCT},
)
BRDI_BESTS = (PRODUCT, DIAL)
BRDI_DECIDING = ("brd-dial over the product on the user's released songs (brdu-1's 11 and up to 9 new): each letter is "
                 "what its product would output (today's product with its research effects; brd-dial with its own "
                 "song-read effects), the same window and stem, level-matched, blind letters, Morgan X, the regular card "
                 "page, db survey6")
BRDI_BESIDE = ("the built songs by the score (DKS per class)", "where the two presets differ: class, pedal switches, "
               "effects on (counted before the sitting)", "split by the second-guitar tag (minor 11; descriptive)",
               "by class", "the new songs alone", "the score beside each card where known, never deciding")


def brdi_states():
    out = [{"read": False}]
    out += [{"read": True, "reading": HEARD_ABOVE, "share_ge_half": True, "dks": d, "enough": True}
            for d in ("costs", "gains", "neither")]
    out += [{"read": True, "reading": HEARD_BELOW, "share_ge_half": False, "dks": d, "enough": True}
            for d in ("costs", "gains", "neither")]
    out += [{"read": True, "reading": NOT_KNOWN, "share_ge_half": s, "dks": d, "enough": e}
            for s in (False, True) for d in ("costs", "gains", "neither") for e in (False, True)]
    return out


def brdi_share(cards, no_card=0):
    """(Pure apart from ladder_ear's interval helpers.) SHARE_RULE. cards: [(cluster, preference)] for the cards on the
    page (1 brd-dial, 0 the product, 0.5 a tie by the listener); no_card: the songs with the same sound by the null rule
    (no card). -> {"cards", "share", "lo90", "hi90", "reading" (floored by MIN_DIFF_CARDS), "reading_interval",
    "above", "below", "ties", "sign_p_above", "sign_p_below", "all_songs": the share as ties on all songs (beside)}."""
    from learn import ladder_ear as L

    cards = list(cards)
    iv = L.mean_interval(cards) if cards else None
    lo, hi = (iv or {}).get("lo"), (iv or {}).get("hi")
    raw = L.reading(lo, hi)
    above, below = sum(v == 1.0 for _, v in cards), sum(v == 0.0 for _, v in cards)
    pad = cards + [(f"no-card-{i}", 0.5) for i in range(int(no_card))]
    beside = L.mean_interval(pad) if pad else None
    return {"cards": len(cards), "no_card": int(no_card), "share": (iv or {}).get("mean"), "lo90": lo, "hi90": hi,
            "reading_interval": raw, "reading": raw if len(cards) >= MIN_DIFF_CARDS else NOT_KNOWN,
            "above": above, "below": below, "ties": len(cards) - above - below,
            "sign_p_above": L.sign_p(above, above + below), "sign_p_below": L.sign_p(below, above + below),
            "all_songs": None if beside is None else {"share": beside["mean"], "lo90": beside.get("lo"),    # none under 3 songs
                                                       "hi90": beside.get("hi")}}


def brdi_state(read, reading, share, dks_by_cls, diff_cards):
    """(Pure.) BRDI's state from the page's read (`read`: answered enough; `reading`, `share`: `brdi_share`'s, on the
    cards only), DKS per class and the cards on the page. Under MIN_DIFF_CARDS cards the ear is not read (SHARE_RULE)."""
    if not read:
        return {"read": False}
    enough = int(diff_cards) >= MIN_DIFF_CARDS
    return {"read": True, "reading": reading if enough else NOT_KNOWN,
            "share_ge_half": share is not None and share >= 0.5, "dks": dks_summary(dks_by_cls), "enough": enough}


def brdi_code(read, reading, share, dks_by_cls, diff_cards):
    return B_code(brdi_state(read, reading, share, dks_by_cls, diff_cards), BRDI_TABLE)


def brdi_reason(code, dks_by_cls):
    """(Pure.) The stated reason of a keeping cell (the tie rule asks for one)."""
    if code == "BRDI-level-cost":
        worse = [c for c in CLASSES if dks_by_cls.get(c) in DKS_COSTS]
        return f"decided worse by the score on {' and '.join(worse)}"
    return {"BRDI-level-thin": BRDI_THIN_REASON,
            "BRDI-lean-keep": "the ear leans against and the score does not favour it",
            "BRDI-below": "heard below", "BRDI-void": "not read"}.get(code)


# --- the tables' guards ---------------------------------------------------------------------------------------------------------

def B_code(state, table):
    from learn import board as B

    return B.table_code(state, table)


def guard(table, states, bests=None):
    """(Pure.) Every state hits exactly one cell, every cell is reached, codes unique, bests declared."""
    from learn import board as B

    out, hit = [], set()
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    for st in states:
        got = B.cells_of(st, table)
        if len(got) != 1:
            out.append(f"{st} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    if bests is not None:
        out += [f"{c['code']}: best {c.get('best')!r}" for c in table if c.get("best") not in bests]
    return out


TABLES = {"DBK": (DBK_TABLE, dbk_states), "DHR": (DHR_TABLE, dhr_states), "DRT": (DRT_TABLE, drt_states),
          "DCL": (DCL_TABLE, dcl_states), "DFX": (DFX_TABLE, dfx_states), "DKS": (DKS_TABLE, dks_states),
          "BRDI": (BRDI_TABLE, brdi_states)}


def table_report():
    return {name: guard(t, f(), BRDI_BESTS) for name, (t, f) in TABLES.items()}


# --- the declaration -------------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": ("brd-dial: the product with an all-settings model's output as the search's start, reference, gate "
                    "and fallback, and the controls the search can't hear (effects, drive class, pedal switches) as the "
                    "model set them; read brdi-1 by ear against the product on the user's released songs"),
    "product_change": ("on a switch, one network sets every control from the separated guitar; brd-model, the research "
                       "class and the delay stage retire (the research effects added after the model today and the "
                       "off-by-default delay reader included); still one route"),
    "cheapest": ("U0-U2 are code only; Phase 0 costs zero renders and zero separations on the stem-pairs bank; the pilot "
                 "(about 6,000 renders, 3,000 separations) only on DBK-reads; growth only while a named head's curve "
                 "rises"),
    "next": ("DBK-reads -> the pilot (the user's go); DBK-none -> stop, the user's call; DBK-fault -> fix, rerun once. "
             "Then DHR, DRT, the freeze (DCL, DFX), DKS and BRDI as coded"),
    "end_to_end": ("brdi-1, song to preset by ear against the song, against the product; Phases 0-2 are component reads "
                   "that gate spend only"),
}
USER = {"date": "2026-12-16",
        "go": "Phase 0 and, if it reads, the pilot automatically; then the real-amp check (A4) before Phase 2",
        "bank": "the stem-pairs bank's deletion is held until Phase 0 is read",
        "class_clash": ("the song's clean/crunch reading wins over research, with no question; research only when the "
                        "model cannot read the song"),
        "effects_clash": "the 2026-12-08 rule: the song's reading wins; the product asks on a conflict",
        "tie_rule": "tie goes to newer: keeping the incumbent on a level result needs a stated reason"}
ORCHESTRATOR = {
    "letters": ("brdi-1's letters are each product as it would output: today's product with its research effects; "
                "brd-dial with its own song-read effects (A8). Source (the PR review's finding 6): the product letter on "
                "brdu-1's 11 songs = the sealed brd-tame preset plus the research effects, recorded and sealed per song "
                "(in phase_board_dial_released) before any install, because the skill's research is not deterministic "
                "code; the new songs run the full product"),
    "per_class_switch": ("not offered (the user prefers one route, 2026-12-15); a cost on one class keeps the product "
                         "with the stated reason and goes back to Phase 2b"),
    "amendments": "A1-A8 binding, minor 9-14 accepted as written, 2026-12-16"}
AMENDMENTS = {
    "A1": SHIP_RULE,
    "A2": DBK_RULE,
    "A3": DCL_RULE,
    "A4": DRT_RULE,
    "A5": ("label folds crossed with player folds in Phase 0 (2 groups by 4 label folds), in DHR and in every Phase 2 "
           "read; the ship gate reads the cell with both held out"),
    "A6": DFX_RULE + "; the 28 songs' DI files, sessions and backing sessions and the brdi-1 songs' bands join the census "
                     "leak table (LEAK_RULE)",
    "A7": DKS_RULE + ". BRDI: " + SHARE_RULE + "; a level read with a class decided worse keeps the product",
    "A8": ("effects and class: each letter carries what its product would output (ORCHESTRATOR['letters']); the page and "
           "the product state where the effects and the class come from (the song's reading or research); Phase 5 "
           "follows the 2026-12-08 rule for effects and the user's 2026-12-16 rule for the class"),
}
MINOR = {
    "9": ("the fallback when separation or the net fails (no brd-dial preset): Cen at research's class for the amp "
          "research names (else the stock-DI pick over Cen's three per-amp answers where a stem exists); on a switch "
          "brd-model is retired from every path, the fallback included (settled by the PR review: brd-model is about "
          "level with Cen by the score and near-constant; keeping it for a rare fallback keeps a second model). The "
          "trade-off, named in Phase 5's plan and the user update: brd-model reads the mix without a separator, so it "
          "could still run when separation fails; Cen does not use the song at all"),
    "10": ("the census reports the centre pool by class and amp and, for each Phase 3 truth with a preset, the distance "
           "to its amp's nearest centre against sigma; if coverage is thin, leaving out only the protected songs' truths "
           "and releasing the other drawable labels is a delegated technical call; the player overlap is home ground"),
    "11": ("other guitars: fans hold the target guitar alone, released songs often hold a second (a named gap); brdi-1's "
           "songs are tagged for a second guitar and BRDI is reported split by the tag; the optional second-DI fan share "
           "is U3's call, not declared here"),
    "12": ("the differs table gains ROADMAP's re-centred stem model (level with Cen on the X-LANCE stem, +0.008 "
           "[-0.042, +0.058], a gain beyond 0.042 ruled out) and brd-one's DRV (not readable, leaning worse, +0.014): "
           "the dry heads are expected near Cen; the bet is on class, pedals and effects. D_CC's exposure is a median "
           "6.2 dB under, alone in 78 of 3,033 (the -9 dB was T1's draws); the space is 115 controls with 116 heads"),
    "13": "seeds: Phase 0 runs PHASE0_SEEDS (3) and measures a fit's minutes; the pilot's count is seeds_for: " + SEEDS_RULE,
    "14": ("full_space.py and every route_guard.PIN_FILES file are imported or wrapped, never edited; ROADMAP, "
           "DOCS-INDEX and ledger text change only in U0 and the results PRs; training never runs beside a separation "
           "or a render (one MPS job); torch tests use pytest.importorskip"),
}
DRIFT_SIGNALS = (
    "Phases 0-2 are component reads: each is bounded by a coded table that leads to brdi-1 or stops the entry",
    "Phase 0 re-reads reused parts (the stem-pairs bank), once; its deciding drive read is against the class-given "
    "constant, so a class read alone cannot pass it (A2)",
    "the start preset is one output among all controls, never the target",
)
SETTLED_BY = ("settled by the review (pr-737-review.md, 2026-12-16; delegated technical calls under the user's standing "
              "instruction of 2026-11-23)")
SETTLED = {
    "FX_BAR": ("A6's precision bar: false-on rate at most 0.20 of the held-out songs with the effect off, at least 3 true "
               "on-calls, and readable only with at least 5 songs off and 3 on among the 28 (else DFX-off-bar)"),
    "MIN_DIFF_CARDS": ("6 cards on the page, on the cards-only share (finding 1); under 6 the ear is not read and a share "
                       "of 0.5 or more is level-thin"),
    "seeds_for": SEEDS_RULE,
    "DRT ship list": ("A4: a head decided worse than Cen on the real-amp units leaves the ship list; after Phase 2b with "
                      "no transfer the dry and drive heads are written at Cen; class and effect heads go on only through "
                      "DCL and DFX"),
    "label drive": ("A2's tertiles (descriptive, never deciding): the amp's gain knob (render_pairs.GAIN_KNOB) in unit "
                    "space, tertiles within the amp over the label pool"),
    "control input": "the guitar-alone render in both input channels; the pass rule also needs a drive head (CONTROL_RULE)",
    "within class": ("A2's constant per (amp, true class), pooled, each class beside (pooling against a per-class "
                     "baseline measures the information beyond the class; crunch is about two thirds of the pooled read)"),
    "fallback": "minor 9: Cen at research's class, brd-model retired from every path; the trade-off named (MINOR['9'])",
}


def phase0_rules():
    """Phase 0's run rules (U2's `learn/dial_read.py`), declared."""
    return {
        "order": ["census (U1, zero renders) -> " + KEY_CENSUS, "prep (CPU: rebuild each kept pair's mix by "
                  "stem_pairs.mix_of, check its sha256 against the bank's build row, mel halves and loudness of the "
                  "stem, the mix and the render)", "gradcheck (MPS against CPU at the real batch)",
                  "fit (8 cells x seeds, then the control's)", "read -> report.json", f"the seal {KEY_BANK}",
                  "outcome (once, after the audit)"],
        "pairs": ("the bank's usable pairs (data.json) whose window, backing session and label the census keeps; "
                  "rendered on the original Morgan (a diagnostic only)"),
        "cells": [f"{g}|{f}" for g, f in PHASE0_CELLS], "label_folds": LABEL_FOLDS,
        "fold_rule": ("label keys stratified by (amp, class), shuffled by DIAL_SEED and dealt round-robin into 4 folds; "
                      "cell (g, f) trains on group g's pairs with a label outside fold f and tests on the other "
                      "group's pairs with a label in fold f"),
        "input": ("both halves (A 1.0-5.5 s with its first second masked, B 5.5-10.0 s) of the stem's and the mix's "
                  "log-mel (pretrain_set.halves_mel), song_model.norm_feat; the condition: the amp's one-hot and the "
                  "two halves' loudness ((LUFS + 20) / 10); no class input; one half per example per epoch, both halves "
                  "averaged at test"),
        "net": NETS[0] + " (dial_net.build_net(lag=False))", "seeds": PHASE0_SEEDS,
        "train": ("Adam 1e-3, batch 64, gradients scaled to norm 5 by hand (direct_stems.grad_norm: no clip_grad_norm_ "
                  "on MPS), at most 30 epochs, early stopping on 10% of the training DI files (patience 4)"),
        "gradcheck": ("before any fit: the first real batch's whole flattened gradient on MPS against the CPU's at "
                      "board_retrain.P5's bounds (relative L2 at most 1%, cosine at least 0.999; dropout off, the same "
                      "weights); failing, the fits run on the CPU (board_retrain's TRAINER_CPU precedent), recorded"),
        "rule": DBK_RULE, "control": CONTROL_RULE,
        "table": [{k: c[k] for k in ("code", "match", "when", "then")} for c in DBK_TABLE],
        "heads": {"drive": list(DRIVE_HEADS), "class": CLASS_HEAD}, "boot": {"n": 1000, "seed": DIAL_SEED},
        "renders": 0, "separations": 0,
        "guards": ["origin/main's ledger holds phase_board_dial equal to this declaration",
                   f"census.json's sha256 is {KEY_CENSUS}'s on origin/main", "the disk guard (15 GB)",
                   "no render or separation process runs (one MPS job; never beside a render)",
                   "writes under <data>/board-dial/phase0/ only, report.json once",
                   "the stem-pairs bank is read only, never moved or written"],
    }


def census_rules():
    """U1's census rules (`learn/dial_fans.py census`), declared."""
    return {"what": ("usable windows by player, group and DI file; backing sessions; the centre label pool by amp and "
                     "class; factory effect files left after the held-out split; the leak table; the Phase 0 pairs; each "
                     "Phase 3 truth's distance to its nearest centre (minor 10); the home-ground players"),
            "pool": ("the stem-pairs bank's pool.json (stem_pairs' pool rule: board_retrain's exclusions), sha256 "
                     "recorded, then brd-dial's leak rule"),
            "labels": ("pool.json's centre labels (C2 and C2r, less the labels the board can draw as truths: "
                       "stem_pairs.label_pool), less any leak hit"),
            "factory": ("per effect, the factory files with it on less the files brd-fx's page draw used "
                        "(board_delay_twins.held_out_files); for delay also board_delay_twins.factory_split's halves"),
            "leak_rule": LEAK_RULE, "kinds": list(LEAK_KINDS),
            "protected": {"built": "brda-1's 19 and brdd-1's 13 (board_tame_built.set_songs)",
                          "effects": "brd-fx's page draw: 28 (board_delay_page.held_out_units: DI files and sessions only)",
                          "released": ("brdu-1's 11 (board_one.released_songs) and released-3's slot (empty); each "
                                       "song's band from the data-side table <data>/board-dial/bands.json, never "
                                       "parsed from the file name (the PR review's finding 7); the census refuses "
                                       "while a song has no entry"),
                          "effects_sessions": ("a non-GOAT effect DI's recording session from its path and its band "
                                               "from its player, as for brdd-1 (finding 4)")},
            "key": KEY_CENSUS, "renders": 0, "separations": 0}


def declaration():
    """`phase_board_dial`'s body (zero renders; deterministic: later steps refuse unless origin/main's ledger holds
    exactly this)."""
    d = {
        "declared": ("2026-12-16, units U0-U2 of the brd-dial plan (2026-12-16) with its review's binding amendments A1-A8 "
                     "and minor items 9-14 (PASS WITH AMENDMENTS, all accepted) and the user's answers of 2026-12-16; "
                     "zero renders"),
        "sources": {"plan": "handover, sha256 fa2522826f03...", "review": "handover, sha256 e66f52fe1012...",
                    "pr_review": "handover pr-737-review.md (PASS WITH FIXES; findings 1-11 applied, settlements 1-8)"},
        "gate": GATE, "user": USER, "orchestrator": ORCHESTRATOR, "amendments": AMENDMENTS, "minor": MINOR,
        "settled": {"by": SETTLED_BY, "choices": SETTLED}, "drift_signals": list(DRIFT_SIGNALS),
        "names": {"entry": DIAL, "read": READ, "opponent": f"{PRODUCT} (product {PRODUCT_VERSION})", "nets": list(NETS),
                  "page_db": PAGE_DB, "data_folder": f"<data>/{ROOT_DIR}/", "grepped_free": list(NAMES_GREPPED),
                  "taken": NAMES_TAKEN},
        "keys": {"this": KEY, "declared_for_later": list(KEYS[1:])},
        "heads": {"drive": list(DRIVE_HEADS), "effects": list(EFFECT_SWITCHES), "class": CLASS_HEAD,
                  "gain_knob": GAIN_KNOB},
        "entry": {"ship": SHIP_RULE, "class": CLASS_RULE, "cen": CEN_RULE, "merge": MERGE_RULE,
                  "fallback": MINOR["9"]},
        "census": census_rules(),
        "phase0": phase0_rules(),
        "tables": {name: {"cells": [{k: c[k] for k in ("code", "match", "when", "then", "best")} for c in t]}
                   for name, (t, _) in TABLES.items()},
        "rules": {"DHR": DHR_RULE, "DRT": DRT_RULE, "DCL": DCL_RULE, "DFX": DFX_RULE, "fx_bar": FX_BAR,
                  "grow": GROW_RULE, "disk_floor_gb": DISK_FLOOR_GB, "seeds": SEEDS_RULE,
                  "multiplicity": MULTIPLICITY_RULE, "DKS": DKS_RULE, "not_readable_band":
                  NOT_READABLE_BAND, "heard_size": HEARD_SIZE, "share": SHARE_RULE, "min_diff_cards": MIN_DIFF_CARDS,
                  "brdi_deciding": BRDI_DECIDING, "brdi_beside": list(BRDI_BESIDE)},
        "renders": {"declaration": 0, "phase0": 0, "pilot_about": 6000, "pilot_separations_about": 3060,
                    "note": "expectations, not limits; every hand-back reports the renders used"},
        "code": ["learn/board_dial.py", "learn/dial_fans.py", "learn/dial_net.py", "learn/dial_read.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


# --- the freeze's amendment (phase_board_dial_freeze_amend): DRT coded, the freeze's amp pick, the growth's end and the
#     pilot audit's calls; zero renders here ------------------------------------------------------------------------------

KEY_REALAMP_DRAW = KEY + "_realamp_draw"           # DRT's draw (parts, backings, mixes), sealed before any separation
KEY_REALAMP_OUT = KEY + "_realamp_outcome"         # DRT's cell, after drt.json's seal and its audit (the PR #745 review's F6)
DRT_NOT_BATCH = ("DRT-plugin-first",)               # its then: Phase 2b, then DRT once more, before any batch (F2)
DRT_BY = "orchestrator, technical, 2026-12-17"      # the six DRT decisions (technical calls, delegated 2026-11-23)
AUDIT_CALLS_BY = "orchestrator, pilot audit 2026-12-17"
PILOT_AUDIT_SOURCE = ("handover brd-dial-pilot-audit.md (2026-12-17; CONFIRMED WITH CORRECTIONS, the cell DHR-drive-grow "
                      "stands by the sealed rule)")
DRT_SETS = ("bks", "goat", "cap1")                  # the labelled real-amp units (full_controls_c3r.read_units's sets)
DRT_DRAW_N = {"goat": 80, "cap1": 80}               # seeded parts of each; BKS: all 40 parts
DRT_FULL_SET = "bks"                                # reported alone beside: held out of every cell
DRT_DECISIONS = {
    "1_units": ("all 40 BKS parts (120 rows: each part on its 3 amps) and a seeded draw of about 80 GOAT and 80 cap1 parts "
                "(GOAT's real-amp tracks; GOAT DIs through NAM captures) held out for at least one crossed cell (about "
                "200 separations); BKS alone is reported beside (its players are in neither pilot group and its "
                "labels are never centres), report-only"),
    "2_nets": ("each part is predicted by the 5-seed ensembles of every crossed cell that holds it out (its DI file's group "
               "and its label's capture fold; DRT_HELD_RULE), averaged over those cells; Cen comes from those cells' "
               "training centres (their union, each label once) at the predicted class (A1)"),
    "3_mix": ("the fan mix rule (stem_pairs.mix_of with board_retrain.MIX's draws); the backing a pilot section (its "
              "bank array), never the unit's own session or band; the draw sealed before any separation; the product's "
              "X-LANCE call at batch 1; the features as the fans' (dial_fans.cmd_features)"),
    "4_truth": ("each (unit, amp) row's C2 or C2r search label; the amp-specific heads read on that amp; A1's head_gate, "
                "the wider of the DI-file and the label clustering, at 90%"),
    "5_transfers": ("'transfers' = at least one of the pilot's non-class Holm-ship heads (17 at the pilot) passes Holm "
                    "inside DRT (one-sided bootstrap p over those heads, HOLM_BOOT resamples); 'leaves the ship list' = "
                    "any head decided worse than Cen at 90% on DRT (the freeze removes those on its ship list); every "
                    "head reported beside; the class AUC on DRT beside, report-only"),
    "6_spend": ("0 renders, about 200 separations; sealed as " + KEY_REALAMP_DRAW + " (draw.json, first), then "
                + KEY_REALAMP + " (drt.json, the report) and, after its audit, " + KEY_REALAMP_OUT + " (outcome.json, "
                "the cell; the PR #745 review's F6)"),
}
DRT_HELD_RULE = (
    "a crossed cell (g, f) holds a DRT part out when: the part's player is not in group g (the PR #745 review's F1: "
    "decision 2's 'its DI file's group'; a part's player is a GOAT unit's or cap1 DI's GOAT player, else its band, "
    "matched against the players of each group's windows in the bank's pool: group one is GOAT's first player, group "
    "two its second and fourth and one CC band; a player in neither group, as BKS's, is held by both), the part's DI "
    "file is not among the DI files of the cell's training examples (group g, folds other than f), none of its rows' "
    "label captures (the key before '#') is the capture of a training jitter draw's centre (C4's capture folds: the "
    "capture's fold is f, or it is no centre; a wide draw redraws every learned control, so it carries none of its "
    "centre's label values), and its backing session is not a training example's backing session. A part is drawn "
    "only if a cell holds it out by player, DI file and label; its backing comes from a player group some such cell "
    "did not train on (a seeded choice when both qualify), so the cells that hold it out by all four exist")
DRT_READ_RULE = (
    "zero renders. Each part's real-amp section (pipeline_fix.real_amp_track) in its sealed backing and mix, the product's "
    "X-LANCE stem, the fans' features; each (unit, amp) row predicted on its own amp by the held cells' 5-seed ensembles "
    "of the pilot's picked net at full size (readouts averaged over the cells: knob medians and switch probabilities by "
    "mean, a mic by the cells' most common pick, p(crunch) by mean); Cen from the held cells' training centres at the "
    "predicted class. Gates: A1's head_gate per head (the wider clustering, 90%); 'transfers' and 'leaves the ship list' "
    "as DRT_DECISIONS 5; the class AUC, every head, BKS alone and the parts held by one cell against more beside. "
    "DRT-na when the pilot ships no dry or drive head. The read after Phase 2b (DRT-plugin-after's) is refused until "
    "Phase 2b is coded with its own nets, record and key (the PR #745 review's F3)")
DRT_NOT_DRY = ("parameters/doublerActive", "parameters/doublerSpread")   # never a DRT head (a mono stem; doubler off)


def capture_bases(keys):
    """(Pure.) C4's captures of label keys (None skipped)."""
    return {capture_base(k) for k in keys if k}


def drt_cell_info(train, group):
    """(Pure.) A crossed cell's training side for DRT_HELD_RULE. train: [{"di", "centre" (a jitter draw's; None for a wide
    draw), "backing_session"}] (comparable names); group: the cell's training player group. -> {"group", "dis",
    "bases", "sessions"}."""
    return {"group": group, "dis": {r["di"] for r in train if r.get("di")},
            "bases": capture_bases(r.get("centre") for r in train),
            "sessions": {r["backing_session"] for r in train if r.get("backing_session")}}


def player_groups(player, players):
    """(Pure.) F1: the pilot groups a part's player belongs to. player: comparable name (norm_band); players: {group:
    {comparable player names of its windows}}. -> sorted groups ([] for a player in neither)."""
    return sorted(g for g, ps in players.items() if player and player in ps)


def drt_holds(part, info, backing=True):
    """(Pure.) DRT_HELD_RULE. part: {"groups", "di", "bases", "backing_session"} (comparable names); info: drt_cell_info's;
    backing False: by player, DI file and label only (the draw's eligibility, before the backing is chosen)."""
    if info["group"] in part["groups"]:
        return False
    if part["di"] in info["dis"] or set(part["bases"]) & info["bases"]:
        return False
    return not (backing and part.get("backing_session") in info["sessions"])


def drt_held_cells(part, infos, backing=True):
    """(Pure.) The crossed cells ({"g|f": info}) that hold a part out, sorted."""
    return sorted(c for c, info in infos.items() if drt_holds(part, info, backing))


def drt_backing_groups(part, infos):
    """(Pure.) The player groups whose backing sections keep at least one cell holding the part out: a group g' such
    that some cell trained on another group holds the part by player, DI file and label (that cell never saw g''s
    backings, the groups' backing sessions being disjoint in the pilot draw)."""
    out = set()
    for c in drt_held_cells(part, infos, backing=False):
        out |= {g for g in GROUPS if g != c.split("|")[0]}
    return sorted(out)


def drt_pick_parts(parts, n=None, seed=DIAL_SEED):
    """(Pure.) DRT_DECISIONS 1. parts: [{"id", "set", "eligible"}] -> the drawn ids: every eligible BKS part, a seeded
    sample of each other set's eligible parts (DRT_DRAW_N; all when fewer), in id order."""
    n = n or DRT_DRAW_N
    out = []
    for s in DRT_SETS:
        ids = sorted(p["id"] for p in parts if p["set"] == s and p["eligible"])
        if s in n and len(ids) > n[s]:
            ids = sorted(random.Random(f"{seed}|drt|{s}").sample(ids, n[s]))
        out += ids
    return out


def decided_worse(g):
    """(Pure.) A gate decided worse than its baseline at 90%: a knob's error difference above 0, a switch's or a mic's
    accuracy difference below 0 (the class head: never)."""
    if not g or g.get("kind") == "class" or g.get("lo90") is None or g.get("hi90") is None:
        return False
    return g["lo90"] > 0 if g["kind"] == "cont" else g["hi90"] < 0


def drt_heads(pilot_ships):
    """(Pure.) The heads DRT reads for 'transfers': the pilot's Holm ship list less the class head, the time-effect
    heads and the doubler (the dry and drive heads)."""
    return sorted(h for h in pilot_ships if h != CLASS_HEAD and not time_effect_head(h) and h not in DRT_NOT_DRY)


def drt_removable(head):
    """(Pure.) A head DRT may remove: a dry or drive head (not the class, a time effect or the doubler)."""
    return head != CLASS_HEAD and not time_effect_head(head) and head not in DRT_NOT_DRY


def drt_state(heads, gates, ps, after_2b=False):
    """(Pure.) DRT's state. heads: drt_heads(the pilot's Holm ships); gates: {head: DRT gate or None}; ps: {head:
    one-sided p (the passing heads)}. -> (state, holm): Holm over the heads with a gate (DRT_DECISIONS 5)."""
    if not heads:
        return {"applicable": False}, None
    fam = {h: gates.get(h) for h in heads}
    h = holm_ship(fam, {k: ps.get(k) for k in heads})
    return {"applicable": True, "transfers": bool(h["ships"]), "after_2b": bool(after_2b)}, h


def drt_record(heads, gates, ps, every, after_2b=False):
    """(Pure.) drt.json's body: the code, the heads removed (decided worse than Cen at 90%, the dry and drive heads
    only; DRT-plugin-after: every dry and drive head), the state and Holm. every: {head: DRT gate or None}, every head
    read."""
    state, h = drt_state(heads, gates, ps, after_2b)
    code = B_code(state, DRT_TABLE)
    if code == "DRT-plugin-after":
        removed = sorted(k for k in every if drt_removable(k))
    else:
        removed = sorted(k for k, g in every.items() if drt_removable(k) and decided_worse(g))
    return {"code": code, "state": state, "holm": h, "heads": list(heads), "removed": removed,
            "then": next(c["then"] for c in DRT_TABLE if c["code"] == code)}


# --- the freeze's amp pick (the product's own; renders) ---------------------------------------------------------------------------

FREEZE_PICK_RULE = (
    "replaces FREEZE_AMPS_RULE's every-amp stand-in: at the freeze, for each song read (DCL's 32 built songs, DFX's 28 "
    "effect songs, the brdi-1 songs), the product's own stock-DI amp pick chooses the amp, as `generate` will: "
    "product_path's answers stage (the adopted model's stem features and input level), the frozen net's three per-amp "
    "presets written in its place (`written`: the dry ship list, Holm after DRT's removals and without the effect and "
    "class heads, so the presets are dry as the product's search is; Cen at the class used), product_path's render "
    "stage (each amp through the class's two stock DIs: 6 render calls a song, one silent prime each, about 480 in all) "
    "and its pick stage (product_path.pick_amp). The class used for the stock DIs and Cen: the frozen class head's call "
    "when DCL ships it, else the stored product run's class (research's, the named fallback). DFX's bar and the brdi-1 "
    "on-rates then read each song's picked amp's effect calls; every amp's calls, the distances and the amps' "
    "disagreement are recorded beside")
DRT_OUTCOME_RULE = (
    "the PR #745 review's F6, the pilot's pattern: DRT's read writes drt.json (the report) once; its sha256 is sealed as "
    + KEY_REALAMP + " by a hash PR; the audit reads it; then `dial_drt outcome` writes outcome.json (the cell, the "
    "heads removed, the report's sha256) once, sealed as " + KEY_REALAMP_OUT + " {sha256, code}. Phase 2's batches and "
    "the freeze read DRT's cell and removals from the outcome only (dial_read.pilot_result), never from the report")
BATCH_GUARD_RULE = (
    "the PR #745 review's F2: a batch (any part but the pilot) refuses its draw, renders and separations as well as "
    "its fits unless pilot_result('batch') passes, and pilot_gate refuses a batch on " + ", ".join(DRT_NOT_BATCH)
    + " (Phase 2b, then DRT once more, before Phase 2)")
GROWTH_END_RULE = (
    "the freeze's growth check: on a Phase 2 cell (DHR-wide, DHR-drive-grow, DHR-fx) the freeze reads a batch (never the "
    "pilot alone) and that read's grow.json says grow false (the growth ended by GROW_RULE: no named head improved, or "
    "the disk); on DHR-drive-freeze it reads the pilot")


def pick_class(dcl_code, call, stored):
    """(Pure.) FREEZE_PICK_RULE's class: the class head's call when DCL ships it, else the stored product run's."""
    return call if dcl_code == "DCL-ships" else stored


def pick_ships(ship_list_dry):
    """(Pure.) The heads the pick's presets take from the model: no effect switch (dry presets) and no class head."""
    return sorted(h for h in ship_list_dry if h not in EFFECT_SWITCHES and h != CLASS_HEAD)


def dfx_picked(e, fx_calls, fx_truth, rel_calls, ships, picked):
    """(Pure.) FREEZE_PICK_RULE for one effect switch: DFX on each song's picked amp's call. fx_calls / rel_calls:
    {song: {"by_amp": {amp: {"sw": {head: p}}}}}; picked: {song: amp}. -> {"code", "bar", "released_rate",
    "released_most", "per_amp" (dfx_per_amp's, beside)}."""
    on = {t: c["by_amp"][picked[t]]["sw"][e] > 0.5 for t, c in fx_calls.items()}
    rel = {t: c["by_amp"][picked[t]]["sw"][e] > 0.5 for t, c in rel_calls.items()}
    bar = fx_bar(on, fx_truth)
    most = released_most(rel)
    st = {"plugin_ships": False} if e not in ships else {"plugin_ships": True, "bar_met": bar["bar_met"],
                                                         "released_most": most}
    return {"code": B_code(st, DFX_TABLE), "bar": bar, "released_rate": (sum(rel.values()) / len(rel) if rel else None),
            "released_most": most, "per_amp": dfx_per_amp(e, fx_calls, fx_truth, rel_calls, ships)}


def freeze_growth_refusal(outcome_code, upto, grow=None):
    """(Pure.) GROWTH_END_RULE. grow: the read's grow.json (None when absent). -> why refused, or None."""
    if outcome_code == "DHR-drive-freeze":
        return None if upto == PILOT_PART else f"{outcome_code} freezes at pilot size, not at {upto}"
    if outcome_code in PHASE2_CELLS:
        if upto == PILOT_PART:
            return f"{outcome_code}: Phase 2 first; the freeze reads the batch where the growth ended"
        if grow is None:
            return f"{upto} has no grow.json: the growth's end is not read"
        if grow.get("grow"):
            return f"{upto}'s grow.json says grow true: the growth has not ended"
        return None
    return f"{outcome_code} does not lead to the freeze"


# --- the pilot audit's calls (report-only beside each read, and two freeze tests) --------------------------------------------------

EFFECTS_BESIDE_RULE = (
    "beside every growth batch's read (and the pilot's, recomputed from its stored outputs when a batch compares with it), "
    "each effect switch's threshold-free AUC of the ensemble p against the truth (A1's cluster bootstrap, the wider of "
    "the DI-file and the label clustering, 90%) and its on-calls (p above 0.5: all, right, truly on); 'effects flat' "
    "when the growth goes on (grow true) while no effect switch's AUC rose by more than its new interval's half-width. "
    "Report-only, never a gate: whether to freeze for brdi-1 instead is a spend and route call, not a rule")
CLASS_COUNTS_RULE = ("the class, amp and effect counts are reported both as drawn (draw.json's first draws) and as rendered "
                     "(each example's rendered preset, its alternate when C3 refused the first): verify renders and "
                     "every read")
AUDIT_CALLS = {
    "effects_beside": EFFECTS_BESIDE_RULE,
    "class_counts": CLASS_COUNTS_RULE,
    "holm_drops": ("a head that passes A1's gate but not Holm (the pilot: drive1/drive1Active, adjusted p 0.55 over 96) "
                   "does not ship: freeze_record's ship list is Holm's (tested)"),
    "worse_at_cen": ("a head decided worse than Cen (the pilot: nine, cab stereo and pan, drive2's switch and three "
                     "knobs, the gate switch) never passes A1's gate, so it is written at Cen (`written`; tested)"),
}


def count_presets(presets):
    """(Pure.) presets: [{"cls", "amp", "fx": {effect: {"on"}}}]. -> {"by_cls", "by_amp", "fx_on"}."""
    def tally(f):
        out = {}
        for p in presets:
            k = f(p)
            out[k] = out.get(k, 0) + 1
        return dict(sorted(out.items()))
    return {"n": len(presets), "by_cls": tally(lambda p: p.get("cls") or "none"), "by_amp": tally(lambda p: p["amp"]),
            "fx_on": {x: sum(bool(((p.get("fx") or {}).get(x) or {}).get("on")) for p in presets) for x in EFFECTS}}


def class_counts(examples, alt_of):
    """(Pure.) CLASS_COUNTS_RULE. examples: draw.json's; alt_of: {id: the rendered alternate index (0: the first
    draw)} for the rendered examples. -> {"as_drawn", "as_rendered"}."""
    drawn = count_presets(examples)
    rendered = count_presets([e if not alt_of[e["id"]] else e["alternates"][alt_of[e["id"]] - 1]
                              for e in examples if e["id"] in alt_of])
    return {"as_drawn": drawn, "as_rendered": rendered}


def effects_flat(before, after, grow):
    """(Pure.) EFFECTS_BESIDE_RULE. before, after: {effect switch: {"auc", "lo90", "hi90"}}. -> {"rose": [...],
    "flat": bool}."""
    rose = []
    for e in EFFECT_SWITCHES:
        a, b = (after or {}).get(e) or {}, (before or {}).get(e) or {}
        if None in (a.get("auc"), a.get("lo90"), a.get("hi90"), b.get("auc")):
            continue
        if a["auc"] - b["auc"] > (a["hi90"] - a["lo90"]) / 2:
            rose.append(e)
    return {"rose": rose, "flat": bool(grow) and not rose}


def freeze_amend():
    """`phase_board_dial_freeze_amend`'s body (zero renders; deterministic: DRT's steps and the freeze refuse unless
    origin/main's ledger holds exactly this)."""
    d = {
        "declared": ("2026-12-17, after the pilot's read (DHR-drive-grow, audited): DRT (A4) coded, the freeze's amp "
                     "pick, the growth's end and the pilot audit's calls; zero renders"),
        "source": PILOT_AUDIT_SOURCE,
        "review": ("PR #745 review (2026-12-17, PASS WITH FIXES): F1 (hold out by player group), F2 (a batch's spend "
                   "gated on DRT; DRT-plugin-first refuses a batch), F3 (the after-2b read refused until Phase 2b is "
                   "coded), F6 (DRT's report and outcome sealed apart), F7 applied; F4 (jitter centres only) kept"),
        "gate": {"board_entry": "brd-dial (T10); brdi-1 by ear against the product (brd-tame) on released songs",
                 "product_change": ("if brdi-1 is heard above, or level with share 0.5 or more and no class decided "
                                    "worse by the score (the tie rule, A7), the product's search starts from the dial "
                                    "preset with the class, pedal and effect switches as the net set them"),
                 "cheapest": "code and one seal; DRT is the next spend (0 renders, about 200 separations)",
                 "next": ("DRT-transfers: Phase 2 batches under GROW_RULE; DRT-plugin-first: Phase 2b, then DRT once "
                          "more; DRT-plugin-after: the dry and drive heads at Cen"),
                 "end_to_end": "brdi-1 decides; DRT and the growth only gate spend"},
        "drt": {"by": DRT_BY, "decisions": DRT_DECISIONS, "held": DRT_HELD_RULE, "read": DRT_READ_RULE,
                "outcome": DRT_OUTCOME_RULE, "batch_guard": BATCH_GUARD_RULE, "not_batch": list(DRT_NOT_BATCH),
                "sets": list(DRT_SETS), "draw_n": DRT_DRAW_N, "full_set": DRT_FULL_SET, "not_dry": list(DRT_NOT_DRY),
                "boot": HOLM_BOOT, "keys": {"draw": KEY_REALAMP_DRAW, "record": KEY_REALAMP,
                                            "outcome": KEY_REALAMP_OUT}},
        "freeze": {"pick": FREEZE_PICK_RULE, "growth_end": GROWTH_END_RULE,
                   "renders_about": 480, "note": "render calls, expectations, not limits"},
        "audit_calls": {"by": AUDIT_CALLS_BY, **AUDIT_CALLS},
        "keys": {"this": KEY_FREEZE_AMEND, "drt_draw": KEY_REALAMP_DRAW, "drt": KEY_REALAMP,
                 "drt_outcome": KEY_REALAMP_OUT, "freeze": KEY_FREEZE,
                 "pilot_outcome": KEY_PILOT_OUT},
        "code": ["learn/board_dial.py", "learn/dial_drt.py", "learn/dial_fans.py", "learn/dial_read.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


# --- the growth's end (phase_board_dial_growth_end): the user's route call of 2026-12-17, by addition only ---------------
#
# The sealed bodies (declaration, pilot_amend, freeze_amend) stay byte-identical; every override lives here, and the
# freeze stages, the entry runner (`learn/board_dial_run.py`) and the page (`learn/board_dial_page.py`) read it from
# origin/main's ledger and refuse unless it equals this code (the next plan's review, amendments 1 and 10).

KEY_GROWTH_END = KEY + "_growth_end"
GROWTH_END_CELL = "DHR-drive-grow"                  # the only cell this record overrides
RELEASED_N = 11                                     # brdu-1's released songs (board_one.released_songs): brdi-1's set
GROWTH_END_BY = "the user, 2026-12-17 (AskUserQuestion, after the pilot and DRT audits and the brd-dial next plan)"
GROWTH_END_USER = {
    "date": "2026-12-17",
    "route": "(a) freeze at pilot size now, then DKS on the built songs, then brdi-1; not Phase 2 growth, not 2b, not park",
    "songs": "existing songs only: brdi-1 reads brdu-1's 11 released songs; the up-to-9 new songs do not come",
    "effects_on_switch": "today's research effects stay on top of the dial preset on a product switch",
    "multi_start": ("yes, now (against the planner's 'not now'): several starts of the product's search, kept by its "
                    "own score, declared apart as phase_board_multi (learn/board_multi.py)"),
}
ROUTE_CALL_WORDS = "whether to freeze for brdi-1 instead is a spend and route call, not a rule"   # EFFECTS_BESIDE_RULE's
GROWTH_END_REASONS = {
    "pilot_audit": ("handover brd-dial-pilot-audit.md (2026-12-17): the effect switches' 'rise' rests on 0 -> 2 -> 29 "
                    "on-calls of 3,000 (0 -> 1 -> 14 right); threshold-free, delay's AUC is 0.57 and tremolo's 0.50; "
                    "the odds that Phase 2 makes any effect switch ship through DFX are about 10% or less; the effect "
                    "bottleneck looks like the net or its loss, not the data size"),
    "drt_audit": ("handover brd-dial-drt-audit.md (2026-12-17): plugin batches do not address the gap DRT exposes, the "
                  "plugin-to-real-amp offsets (33 heads decided worse than Cen, the one Holm pass reproduced by a "
                  "constant, inputGain a small real read); recommendation: freeze at pilot size now and go to the "
                  "built score and brdi-1, about 70% sure"),
    "against": ("for honesty: the pilot audit recommended growing, as the sealed cell says, about 60% sure, and called a "
                "switch to a freeze after seeing the data a post-hoc choice; the DRT audit came later and recommended "
                "the freeze"),
}
GROWTH_END_OVERRIDES = (
    "this record OVERRIDES the then of DHR-drive-grow ('DRT (A4), then Phase 2 for the effect heads') and "
    "GROWTH_END_RULE ('on a Phase 2 cell ... the freeze reads a batch (never the pilot alone)'): on DHR-drive-grow the "
    "freeze reads the pilot, only while origin/main's ledger holds this record equal to the code. Neither cell is "
    "re-coded: the pilot's sealed cell stays DHR-drive-grow, DRT's stays DRT-transfers, and brdi-1, the deciding read, "
    "is unread. The sealed code names this choice a spend and route call (EFFECTS_BESIDE_RULE: '" + ROUTE_CALL_WORDS
    + "'); spend and route calls are the user's (the delegation of 2026-11-23/24)")
BRDI_THIN_THEN = (
    "keep the product (brd-tame): no page is built. Recorded as 'too few differences'; adding songs later can reopen it "
    "(user 2026-12-17)")
BRDI_THIN_REASON = f"too few differences: fewer than {MIN_DIFF_CARDS} cards differ, so the ear is not read"
GROWTH_END_CHANGES = {
    "thin_page": {"by": "user 2026-12-17", "cell": "BRDI-level-thin", "then": BRDI_THIN_THEN,
                  "restates": ("BRDI-level-thin's then-text in " + KEY + " (that sealed body is unchanged; this record "
                               "restates it, and brdi_then reads it); the behaviour is unchanged: under "
                               "MIN_DIFF_CARDS differing cards no page and the product stays")},
    "freeze": ("on DHR-drive-grow the freeze stages (dial_read pilot-freeze, -pick, -write) read the pilot (--upto pilot) "
               "and refuse any batch; on every other cell GROWTH_END_RULE applies as sealed"),
    "released": ("brdi-1's songs are brdu-1's 11 released songs (board_one.released_songs: 'released' 5, 'released-2' "
                 "6), no new songs: BRDI_DECIDING's 'up to 9 new' and BRDI_BESIDE's 'the new songs alone' do not apply"),
    "letters": ("both brdi-1 letters are dry at this freeze: the product letter is the sealed brd-tame preset brdu-1 "
                "heard (phase_board_tame_released, _released_2; without research effects), the dial letter the entry "
                "runner's preset (no effect head ships). Replaces ORCHESTRATOR['letters'] and A8's 'its own song-read "
                "effects' at this freeze; the page states that both letters are dry"),
    "effects": ("every effect is DFX-off-plugin, decided without the 28 held-out effect songs: no effect switch is on the "
                "pilot's Holm ship list less DRT's removals (the pilot audit: fx false), and the freeze stops if one "
                "is. The 28 are not opened at this freeze (their plan, DI files, sessions, truths and stems stay "
                "unread), kept for a later effects model"),
    "pick": ("the freeze's amp pick (FREEZE_PICK_RULE) and DCL read the 32 built and the 11 released songs only: about "
             "260 render calls (43 songs x 6), not the sealed 'about 480'; the brdi-1 on-rates per picked amp are "
             "reported beside"),
    "product_change": ("on a switch (BRDI-above or BRDI-level-switch) the product's search starts from the dial preset "
                       "(start, trim reference, gate and fallback), its class the net's on DCL-ships, else research's; "
                       "today's research effects stay on top (the user, 2026-12-17). brd-model retires; the research "
                       "class retires on DCL-ships only; the research effects stay. Replaces GATE['product_change'] and "
                       "the effects part of BRDI-level-switch's then"),
    "drt": ("DRT sealed as DRT-transfers by the rule (phase_board_dial_realamp_outcome, #748), with the DRT audit's "
            "corrections 1 and 6 in that PR's text: (1) an audio-free constant reproduces the one Holm transfer "
            "(sw50rEQBand1; a constant 0.5 is decided better than the net), so DRT-transfers stands by the sealed rule, "
            "not as evidence that the net reads real-amp audio; (6) the class AUC 0.872 counts BKS's three rows per "
            "part from one recording: 0.830 per part, 0.808 per DI file"),
}
GROWTH_END_GATE = {
    "board_entry": ("brd-dial (T10), frozen at pilot size; brdi-1 by ear against the product (brd-tame) on the 11 "
                    "released songs on hand; brd-multi beside (phase_board_multi)"),
    "product_change": GROWTH_END_CHANGES["product_change"],
    "cheapest": ("the shortest path to brdi-1: the freeze (about 260 render calls, MPS minutes), DKS (about 9.6k "
                 "renders) and the released runs (about 3.2k renders); no growth batch"),
    "next": ("DKS: open -> stop; a heard-size class cost -> Phase 2b (its own plan), DKS once more; else the page. "
             "brdi-1: BRDI_TABLE as sealed, with this record's letters and product change"),
    "end_to_end": "brdi-1, song to preset by ear against the song, against the product, decides; DKS gates the page",
}

# The entry runner (N2, `learn/board_dial_run.py`): the product's own stage (`product_rebuild.do_search`, imported) on a
# product folder per song whose preset.json is the dial preset, so the dial preset is the search's start, the trim-back's
# reference, the gate and the fallback (the product's roles of brd-model's preset).
RUN_RULE = (
    "per song a product folder under <data>/board-dial/run/: the song's stored window (its audio and its record), the "
    "frozen entry's preset as preset.json (the freeze pick's product_path pick output for that song: the picked amp, "
    "the class used, the dry ship list on Cen), the song's stored rebuilt DI (built: brda-1's board-realamp/work/di, "
    "brdd-1's board-dyn/crunch/rebuild/di, rebuild.json naming the stored fold's pinned C' net as OCL did; released: "
    "the product run's rebuilt DI and rebuild.json, copied); then product_rebuild.do_search (the product's carrier "
    "levelled by the class, its search, brd-tame's trim-back and the output level, every declared fallback to the "
    "folder's preset). Zero-render prepare first: each folder's carrier must equal the stored run's carrier "
    "bit-exact when the class used is the stored class (a coded stop otherwise); a class clash levels by the dial's "
    "class and is counted beside")
CONTROL_RULE_RUN = (
    "the runner's control, before any dial search: two songs, the first brda-1 song in brd-tame Phase 1's order (clean) "
    "and the first released song in tag order whose stored class is the other class (crunch), so both classes are "
    "covered by rule, not by tag order (the PR #749 review's finding 8; at least one released: the next plan's review, "
    "amendment 9); no such song refuses. Each gets a "
    "control folder built as the dial folders are but with the stored brd-model preset.json and the stored search "
    "record copied in as search.json (the brd-tame product parity's method: zero search renders), the record's "
    "carrier_sha256 equal to the folder's; do_search then runs brd-tame's steps. Passes when both outputs equal the "
    "sealed brd-tame presets byte for byte (board.preset_bytes): built, TMK's trim-0.05 preset (sha256 in "
    "phase_board_tame_trim_records' records.json); released, the brd-tame preset brdu-1 heard (sha256 in "
    "phase_board_tame_released(_2)'s Phase 2 records). A miss is a coded stop before any dial render")
DKS_RUN_RULE = (
    "DKS's records: per built song the dial folder's output (route.json, as product_parity.product_doc forms it) and "
    "brd-tame's (TMK's trim-0.05 preset, its sha256 checked against phase_board_tame_trim_records), each scored through "
    "the song's true DI on both halves by the set's own scorer (board_tame_built.scorer; 2 renders a distinct preset, "
    "fresh and primed); the TMK row scored again must reproduce its stored J0 on half B within board_tame.SCORE_TOL, "
    "else the song is dropped from the deciding interval and counted. d = ln(J0_B dial / J0_B brd-tame) per class, "
    "product_stock.interval (90% t by song), session-clustered beside; dks_code per class; records.json sealed as "
    + KEY_BUILT + " before the read, the read sealed as " + KEY_BUILT_OUT + " after its audit")
SAME_SOUND_RULE = (
    "the next plan's review, amendment 5, on canonical values (the PR #749 review's finding 5): two presets have the "
    "same sound when they are on the same amp and select and identical apart from the output gain after the product's "
    "canonical form (board_tame_run.canon_of(amp): an inert value, such as an off pedal's knob, does not count); such a "
    "song gets no card and enters the share only beside, as a tie on all songs. The stored-value comparison (brdu-1's "
    "F1, board_tame_page.preset_key) is counted beside. Named before any preset exists; no render null")
RELEASED_RULE = (
    "Phase 5: the dial folder on each of the 11 released songs; the letters: the dial output and the sealed brd-tame "
    "preset brdu-1 heard (both dry); letters by SAME_SOUND_RULE (one letter when the same), a seeded order per song "
    "(random.Random('<board.PAGE_SEED>|brdi-1|<tag>')); the cards that differ counted, and under MIN_DIFF_CARDS (6) "
    "no page is built (BRDI-level-thin's stated reason). Sealed as " + KEY_RELEASED + " (both letters' presets' "
    "sha256, the letters' key, brd-multi's two-start pick per song) before any install")
PAGE_RULE = (
    "the brdi-1 page (learn/board_dial_page.py): brdu-1's flow (staged X files read back equal to their source; the "
    "level match on the song's rebuilt DI by the output gain only, each final file nulled against its first render; "
    "the regular card layout, one card per differing song, the controls-seen checkbox; db survey6). The install waits "
    "for " + KEY_RELEASED + " to hold the key's and the match's sha256 and for " + KEY_BUILT_OUT + " to hold a DKS "
    "code per class whose dks_next is 'page' (the DKS audit first). The page never shows an entry name or a pick")
CARD_BESIDE = (
    "the next plan's review, S2, beside each brdi-1 card (never on the page): the ship-list heads whose value differs "
    "between the two letters, gateThreshold first, each letter's gateThreshold and gateActive, the class and amp of "
    "each letter; feeds BRDI-lean-keep's 'blamed head groups'")
AUDIT_CAVEAT = (
    "the next plan's review, S4, for the brdi-1 audit: the user heard these 11 songs' brd-tame letters in brdu-1 and "
    "the plugin shows the knobs; the letters are re-randomised per song (a new seed string)")
NAMED_NEXT = (
    "the next plan's review, S6: 'effects must be learned' keeps a next step, a separate plan for the effect heads' net "
    "or loss (the pilot audit's finding 3); the search review's drive stage stays the open drive bet")
FREEZE_MPS = ("projected, not a limit: about 15 MPS minutes for the 5 freeze fits on 3,000 examples, from the pilot's "
              "measured rate (208.3 fit-minutes for 200 fits at about 1.1k examples), linear in examples")
SEAL_ORDER = (
    "phase_board_dial_realamp_outcome (done, #748)",
    KEY_GROWTH_END + " and phase_board_multi (this declaration PR)",
    KEY_FREEZE + " (freeze.json's sha256) and phase_board_multi_draw (the random starts of all 43 songs), one hash PR, "
    "before any board render",
    KEY_BUILT + " (DKS records) -> audit -> " + KEY_BUILT_OUT,
    KEY_RELEASED + " (both letters' presets, the letters' key, the two-start pick per song), before any install",
    "phase_board_multi_built (records) -> audit -> phase_board_multi_built_outcome (the MSB cell)",
    KEY_READ + " (the answers' sha256) -> audit -> " + KEY_READ_OUT + " (the BRDI cell; the pick agreement beside)",
    "only on MSB-gains or MSB-undecided: phase_board_multi_released -> phase_board_read_brdj-1 -> audit -> "
    "phase_board_read_brdj-1_outcome",
)


def brdi_then(code):
    """(Pure.) A BRDI cell's then-text as in force: BRDI-level-thin's as restated by the user on 2026-12-17
    (GROWTH_END_CHANGES['thin_page']), every other cell's as sealed."""
    if code == "BRDI-level-thin":
        return BRDI_THIN_THEN
    return next(c["then"] for c in BRDI_TABLE if c["code"] == code)


def growth_end_refusal(outcome_code, upto, grow=None, sealed=False):
    """(Pure.) GROWTH_END_RULE with this record: on DHR-drive-grow and with `sealed` (origin/main's ledger holds
    phase_board_dial_growth_end equal to `growth_end()`), the freeze reads the pilot and refuses a batch; otherwise the
    sealed `freeze_growth_refusal`. -> why refused, or None."""
    if sealed and outcome_code == GROWTH_END_CELL:
        return None if upto == PILOT_PART else (f"{outcome_code} under {KEY_GROWTH_END}: the freeze reads the pilot, "
                                                f"not {upto}")
    return freeze_growth_refusal(outcome_code, upto, grow)


def growth_end_state(entry):
    """(Pure.) True when the ledger entry holds this record equal to the code, False when it lacks it; a different
    record refuses (SystemExit: the code moved after the seal)."""
    rec = (entry or {}).get(KEY_GROWTH_END)
    if rec is None:
        return False
    if rec != growth_end():
        raise SystemExit(f"origin/main's {KEY_GROWTH_END} is not this code's: the code moved after the seal")
    return True


def growth_end_dfx(ship_list):
    """(Pure.) GROWTH_END_CHANGES['effects']: every effect switch DFX-off-plugin, decided without the 28; refuses
    (SystemExit) if an effect switch is on `ship_list` (the pilot's Holm ships less DRT's removals)."""
    on = sorted(e for e in EFFECT_SWITCHES if e in set(ship_list))
    if on:
        raise SystemExit(f"{on} on the ship list: {KEY_GROWTH_END}'s effects rule does not hold (to the orchestrator)")
    code = B_code({"plugin_ships": False}, DFX_TABLE)
    return {e: code for e in EFFECT_SWITCHES}


def growth_end():
    """`phase_board_dial_growth_end`'s body (zero renders; deterministic: the freeze on DHR-drive-grow, the entry runner
    and the page refuse unless origin/main's ledger holds exactly this)."""
    d = {
        "declared": ("2026-12-17, the brd-dial next plan (sha256 4cc8d302...) with its review PASS WITH AMENDMENTS (the 11 "
                     "binding amendments accepted; the zero-render suggestions adopted) and the orchestrator's "
                     "resolution; an amendment by addition: the sealed bodies are unchanged; zero renders"),
        "by": GROWTH_END_BY, "user": GROWTH_END_USER, "overrides": GROWTH_END_OVERRIDES, "cell": GROWTH_END_CELL,
        "reasons": GROWTH_END_REASONS, "changes": GROWTH_END_CHANGES, "gate": GROWTH_END_GATE,
        "released_songs": RELEASED_N,
        "runner": {"rule": RUN_RULE, "control": CONTROL_RULE_RUN, "dks": DKS_RUN_RULE, "released": RELEASED_RULE,
                   "same_sound": SAME_SOUND_RULE, "code": "learn/board_dial_run.py"},
        "page": {"rule": PAGE_RULE, "db": PAGE_DB, "card_beside": CARD_BESIDE, "audit_caveat": AUDIT_CAVEAT,
                 "code": "learn/board_dial_page.py"},
        "named_next": NAMED_NEXT, "freeze_mps": FREEZE_MPS,
        "renders_about": {"freeze_pick_calls": 258, "dks": 9600, "released": 3200,
                          "note": "expectations, not limits; every hand-back reports the renders used"},
        "seal_order": list(SEAL_ORDER),
        "guards": ["every freeze stage on DHR-drive-grow, the runner and the page read origin/main's ledger "
                   "(product_parity.main_entry) and refuse unless it holds this record equal to the code",
                   "the runner refuses unless origin/main holds " + KEY_FREEZE + " equal to freeze.json's sha256 and "
                   "phase_board_multi_draw equal to draw.json's sha256 (sealed in the same hash PR, before any board "
                   "render; draw.json records its commit: the PR #749 review's finding 3)",
                   "the re-score and the brdi-1 and brdj-1 letters refuse a time effect or an effect switch that is on "
                   "(the one-process re-score and the page's dry note rely on it: the PR #749 review's finding 4)",
                   "an install needs " + KEY_RELEASED + " and " + KEY_BUILT_OUT + " (dks_next 'page')"],
        "keys": {"this": KEY_GROWTH_END, "freeze": KEY_FREEZE, "built": KEY_BUILT, "built_outcome": KEY_BUILT_OUT,
                 "released": KEY_RELEASED, "read": KEY_READ, "read_outcome": KEY_READ_OUT},
        "code": ["learn/board_dial.py", "learn/dial_read.py", "learn/board_dial_run.py", "learn/board_dial_page.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


# --- the command line (zero renders) ----------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_dial", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    sub.add_parser("declare")
    sub.add_parser("amend")
    sub.add_parser("freeze-amend")
    sub.add_parser("growth-end")
    a = ap.parse_args(argv)
    if a.cmd == "table":
        for name, why in table_report().items():
            print(f"{name}_TABLE: {why or 'passes its guard'}")
        print(f"DCL needs: clean {fewest_above_half(19)} of 19, crunch {fewest_above_half(13)} of 13")
    elif a.cmd == "amend":
        print(json.dumps({KEY_PILOT_AMEND: pilot_amend()}, indent=1, ensure_ascii=False))
    elif a.cmd == "freeze-amend":
        print(json.dumps({KEY_FREEZE_AMEND: freeze_amend()}, indent=1, ensure_ascii=False))
    elif a.cmd == "growth-end":
        print(json.dumps({KEY_GROWTH_END: growth_end()}, indent=1, ensure_ascii=False))
    else:
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
