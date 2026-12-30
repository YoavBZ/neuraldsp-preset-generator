"""The clean route's parity check (clean-route plan Phase A, U2; ledger `board` `phase_product_clean_route_parity_plan`,
`_parity_outcome`): does the product's stage (`learn/product_rebuild.py`) reproduce the brd-rebuild presets brda-1
heard, on brda-1's 8 songs that ran the product's fold-2 net, each from its song.wav with `--start 0`?

    $MAIN -m learn.product_parity plan --data-dir ~/ndsp-presets                 # zero renders; seal _parity_plan
    $MAIN -m learn.product_parity separate --data-dir ~/ndsp-presets             # 8 X-LANCE separations, no renders beside
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.product_parity rebuild --data-dir ~/ndsp-presets   # C′ fold 2, CPU
    $MAIN -u -m learn.product_parity model --shard k/3 --data-dir ~/ndsp-presets  # brd-model: 12 renders a song
    $MAIN -m learn.product_parity inputs --data-dir ~/ndsp-presets               # the carriers, then every input compared
    $MAIN -u -m learn.product_parity search --shard k/3 [--first 2] --data-dir ~/ndsp-presets   # input-equal songs only
    $MAIN -u -m learn.product_parity cards --data-dir ~/ndsp-presets            # 2 renders a song whose preset differs
    $MAIN -m learn.product_parity starts --data-dir ~/ndsp-presets               # zero renders: start renders vs brda-1's
    $MAIN -m learn.product_parity outcome --data-dir ~/ndsp-presets              # PCR_TABLE; seal _parity_outcome
    $MAIN -u -m learn.product_parity repeat TAG --data-dir ~/ndsp-presets        # PCR-draw only: 2 more; REPEAT_TABLE

Every comparison is by content hash (review amendment A6 a): the stem array's `npy_sha` against brda-1's plan
`stem_sha256`; `start_sha256` = sha256 of `preset_bytes(model_doc(preset.json))`; the rebuilt DI's file sha against
`di_sha256`; the carrier's `npy_sha`; the searched answer's `preset_bytes` against brd-rebuild's sealed preset.
`window.npz` and `preset.json` change on every run, so their file hashes are never compared. The order (A6 b): the
separations wait for zero live renders; the rebuild and carriers are zero renders; brd-model's renders run only on songs
whose stem is equal; the searches only on songs whose every search input is equal. Every render goes through brda-1's
render-path gate on `phase_product_render_path`'s path, and the outcome records it (A6 d).

Seals are read from origin/main's ledger (A2), never origin/board. The records stay under <data>/product-parity/; git
gets tags, hashes, counts and codes only. Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import sys
import time

PARITY_TAGS = ("14561c71fa72", "27af973299e3", "535de94945fc", "635f78ef5f20", "8e2aa53f8d9f", "95311fb9adb6",
               "be845a7cf64b", "ef92319b966b")          # brda-1's fold-2 songs (entry.json folds), the plan's list
FIRST = 2                                              # the board's habit: two songs first
ENTRY = "brd-rebuild"
ROOT_DIR = "product-parity"
SCHEMA = {k: f"product-parity-{k}-1" for k in ("plan", "inputs", "cards", "outcome", "repeat", "starts")}
KEY_ROUTE = "phase_product_clean_route"
KEY_PLAN = KEY_ROUTE + "_parity_plan"
KEY_OUTCOME = KEY_ROUTE + "_parity_outcome"
KEY_RENDER_PATH = "phase_product_render_path"
MAIN_REF = "origin/main"
WITHIN_LN = 0.05            # the house band: an interval inside +-0.05 is "not readable by the score"
SONG_LN = 0.10              # the ear matches the score from about 0.1: no song beyond it
INPUTS = ("stem", "start", "di", "carrier")
MODEL_RENDERS, CARD_RENDERS = 12, 2
# The route table as `phase_product_clean_route` declared it (2026-12-06), pinned so the append-only row stays equal to
# `declaration()` when the product's ROUTES change (the crunch-route plan's finding 7 and review A1).
DECLARED_ROUTES = {"clean": "rebuild", "crunch": "model"}


class Source:
    """Where a parity check's songs, sealed runs and records live, and how the stage runs them (the crunch-route plan's
    T5: one runner, two sources). This class is the clean route's (brda-1's 8 fold-2 songs); every step takes `src`
    (None: this one). `learn/product_parity_crunch.py` supplies brdd-1's."""

    name = "clean"
    root_dir = ROOT_DIR
    tags = PARITY_TAGS
    first = FIRST
    cls = "clean"
    route = "auto"                  # the stage's --route: clean takes the rebuild route by ROUTES
    levelling = "rule"
    key_plan, key_outcome = KEY_PLAN, KEY_OUTCOME

    def song_path(self, t, data=None):
        from learn import board as B
        from learn import board_realamp_run as RAR

        return B.song_dir(t, RAR.root(data)) / B.SONG_FILES["song"]

    def sealed_runs(self, t, data=None):
        """(start.json, search.json) of the heard entry's own run for song t."""
        from learn import board_realamp_run as RAR
        from learn import board_rebuild2_run as P2

        return P2.start_path(t, data, RAR.PAGE), P2.search_path(t, data, RAR.PAGE)


CLEAN = Source()


def _src(src):
    return CLEAN if src is None else src


PCR_TABLE = (
    {"code": "PCR-stopped", "when": "a sealed file missing, or a technical stop before every song has a final",
     "then": "fix and rerun"},
    {"code": "PCR-differs", "when": "an input to the search (stem, start, rebuilt DI, carrier) differs on a song",
     "then": "do not ship; the differing stage is named by the comparisons; fix it; a new row"},
    {"code": "PCR-exact", "when": "every search input equal and all 8 final presets equal the sealed ones",
     "then": "ship; the reads carry over as they are"},
    {"code": "PCR-within", "when": "every search input equal, not all finals equal; the mean ln(J0 product / J0 sealed) "
                                   "on half B through the true DI has its 90% interval inside +-0.05, no song beyond "
                                   "+-0.10, and no search fell back",
     "then": "ship; say 'equal by the score, N of 8 exact'"},
    {"code": "PCR-draw", "when": "every search input equal, at least one final not equal, PCR-within not met",
     "then": "do not ship; first the start renders compared at zero renders (`starts`); then one song's sealed inputs "
             "searched twice more in fresh processes (`repeat`, about 530 renders), read by REPEAT_TABLE"},
)
PCR_CODES = tuple(c["code"] for c in PCR_TABLE)

# PCR-draw's next step, coded before any run (the review's U1-4): one song's two repeats against the first product run
# and the sealed preset. Precedence top to bottom.
REPEAT_TABLE = (
    {"code": "PCRR-stopped", "when": "a repeat has no answer (a fallback or a technical stop)",
     "then": "fix and rerun the repeat"},
    {"code": "PCRR-fault", "when": "every repeat equals the sealed preset, and a technical cause in the first run's "
                                   "records (its log, `starts`, its render path) was named before the repeat",
     "then": "no ship until that cause is fixed; then a new parity row on every song. Never 'search again until it "
             "matches': without a named cause the same answers read PCRR-varies"},
    {"code": "PCRR-renderer", "when": "the repeats equal each other and the first product run, not the sealed preset",
     "then": "the search repeats but the render environment differs from brda-1's, not the draw: do not ship; the "
             "start renders (`starts`) localise it (0.7.131's change warm-up and edit folding are not in the render "
             "path id); fix, then a new parity row"},
    {"code": "PCRR-varies", "when": "the repeats and the first product run are not all equal (none of the above)",
     "then": "the search does not repeat: the product path is the same method but not the same draw; do not ship on "
             "parity; it goes to its own board page (the orchestrator's call, recorded)"},
)
REPEAT_CODES = tuple(c["code"] for c in REPEAT_TABLE)


# --- the outcome table (pure) -------------------------------------------------------------------------------------------

def pcr_code(stopped, inputs_equal, all_exact, within):
    """(Pure.) The one PCR_TABLE cell a state hits."""
    if stopped:
        return "PCR-stopped"
    if not inputs_equal:
        return "PCR-differs"
    if all_exact:
        return "PCR-exact"
    return "PCR-within" if within else "PCR-draw"


def pcr_states():
    """Every (stopped, inputs_equal, all_exact, within) state."""
    return [(s, i, e, w) for s in (False, True) for i in (False, True) for e in (False, True) for w in (False, True)]


def pcr_table_problems():
    """(Pure.) The guard: every state hits one known cell, and every cell is hit. -> [problems]."""
    out, hit = [], set()
    for st in pcr_states():
        c = pcr_code(*st)
        if c not in PCR_CODES:
            out.append(f"{st} -> unknown {c}")
        hit.add(c)
    out += [f"{c} is never hit" for c in PCR_CODES if c not in hit]
    return out


def repeat_code(first, sealed, repeats, cause=None):
    """(Pure.) The one REPEAT_TABLE cell: first, the first product run's answer sha256; sealed, brd-rebuild's;
    repeats, the repeats' answers (None where a repeat has none); cause, a technical cause named from the first run's
    records before the repeat, or None. A song whose first run already matched is never repeated (the review's R1)."""
    if first == sealed:
        raise ValueError("the first run already equals the sealed preset: an exact song is never repeated")
    if not repeats or any(r is None for r in repeats):
        return "PCRR-stopped"
    if all(r == sealed for r in repeats):
        return "PCRR-fault" if cause else "PCRR-varies"     # renders that varied once are a non-repeat (R1)
    if len(set(repeats) | {first}) == 1:
        return "PCRR-renderer"
    return "PCRR-varies"


def repeat_table_problems():
    """(Pure.) The guard: every (first, two repeats, cause) state over {none, sealed, first's, two others} and {no
    cause, a named one} hits one known cell, and every cell is hit. -> [problems]."""
    vals = (None, "s", "f", "x", "y")
    out, hit = [], set()
    for a in vals:
        for b in vals:
            for cause in (None, "named"):
                c = repeat_code("f", "s", [a, b], cause)
                if c not in REPEAT_CODES:
                    out.append(f"{(a, b, cause)} -> unknown {c}")
                hit.add(c)
    out += [f"{c} is never hit" for c in REPEAT_CODES if c not in hit]
    return out


def t90(df):
    from learn import pretrain_set as PS

    return PS.t90(df)


def within_read(lns, tq=None):
    """(Pure, given the t quantile.) {mean, lo90, hi90, max_abs, n, within} of the per-song ln ratios (half B); within:
    the 90% interval inside +-WITHIN_LN and every |ln| at most SONG_LN."""
    lns = [float(v) for v in lns]
    n = len(lns)
    if n == 0 or not all(math.isfinite(v) for v in lns):
        return {"n": n, "mean": None, "lo90": None, "hi90": None, "max_abs": None, "within": False}
    mean = sum(lns) / n
    if n > 1:
        sd = math.sqrt(sum((v - mean) ** 2 for v in lns) / (n - 1))
        h = (tq or t90)(n - 1) * sd / math.sqrt(n)
    else:
        h = math.inf
    lo, hi, mx = mean - h, mean + h, max(abs(v) for v in lns)
    return {"n": n, "mean": mean, "lo90": lo, "hi90": hi, "max_abs": mx,
            "within": -WITHIN_LN < lo and hi < WITHIN_LN and mx <= SONG_LN}


def input_equal(sealed, got):
    """(Pure.) {input: equal?} for one song: the sealed plan row's hashes against the product's."""
    want = {"stem": sealed.get("stem_sha256"), "start": sealed.get("start_sha256"), "di": sealed.get("di_sha256"),
            "carrier": sealed.get("carrier_sha256")}
    return {k: bool(want[k]) and got.get(k) == want[k] for k in INPUTS}


def inputs_refusal(recomputed, recorded):
    """(Pure.) The outcome reads the work files, not a rewritable inputs.json (the review's U1-3): why inputs.json's
    equalities are not the ones recomputed now, or None. recomputed: {tag: {input: equal?}}; recorded: inputs.json's
    songs."""
    bad = sorted(t for t, eq in recomputed.items() if ((recorded or {}).get(t) or {}).get("equal") != eq)
    if bad:
        return (f"inputs.json is not the work files' inputs on {bad}: rerun `inputs`, then `search` on them: "
                "PCR-stopped")
    return None


def search_inputs_refusal(t, got, route):
    """(Pure.) A searched song's route.json must name the inputs its work files hold now: why not, or None."""
    h = (route or {}).get("hashes") or {}
    bad = [k for k in INPUTS if k in h and h[k] != got.get(k)]
    return f"{t}: route.json's {bad} are not the work files' (searched on other inputs): PCR-stopped" if bad else None


def cards_refusal(cards, finals, plan_path, cards_path):
    """(Pure.) Every card must be of its song's final preset, on the plan's render path: why not, or None."""
    if cards and cards_path != plan_path:
        return f"cards.json renders on {cards_path}, the plan on {plan_path}: PCR-stopped"
    for t, c in sorted(cards.items()):
        if c.get("preset_sha256") != finals.get(t):
            return f"{t}: the card's preset {str(c.get('preset_sha256'))[:12]} is not the song's final: PCR-stopped"
        if c.get("render_path", cards_path) != plan_path:
            return f"{t}: the card renders on {c.get('render_path')}, the plan on {plan_path}: PCR-stopped"
    return None


def _start_value(q):
    return (((q or {}).get("step1") or {}).get("start") or {}).get("render_sha256")


def start_row(p_start, b_start, p_search, b_search):
    """(Pure.) One song's start renders, the product's against brda-1's (the review's U1-4; zero renders): start.json's
    `render_sha256` and `value`, and the search's `step1.start.render_sha256`. Each None when either side lacks it."""
    def cmp(a, b):
        return None if a is None or b is None else a == b

    return {"start_render": cmp((p_start or {}).get("render_sha256"), (b_start or {}).get("render_sha256")),
            "start_value": cmp((p_start or {}).get("value"), (b_start or {}).get("value")),
            "step1_start_render": cmp(_start_value(p_search), _start_value(b_search)),
            "held": {"product": p_start is not None, "brda1": b_start is not None}}


def starts_summary(rows):
    """(Pure.) {compared, equal, differ, not_held}: a song is compared when any field has both sides; equal when every
    compared field is equal."""
    comp = {t: [v for k, v in r.items() if k != "held" and v is not None] for t, r in rows.items()}
    compared = sorted(t for t, v in comp.items() if v)
    return {"compared": len(compared), "equal": sum(all(comp[t]) for t in compared),
            "differ": sorted(t for t in compared if not all(comp[t])),
            "not_held": sorted(t for t, v in comp.items() if not v)}


def outcome_doc(plan, inputs, finals, cards, render_path, tq=None, fallbacks=()):
    """(Pure, given the t quantile.) The parity outcome. plan: the parity plan; inputs: {tag: {input: equal?}};
    finals: {tag: answer sha256 or None (not searched or a fallback)}; cards: {tag: {"j0_B": product J0}} for songs whose
    final differs; fallbacks: songs whose search fell back to brd-model's preset. On equal inputs brda-1 had no
    fallback, so one is a non-repeat: it can never pass PCR-within (the code review's note N7). -> {code, rows, read,
    ...}."""
    tags = list(plan["order"])
    missing = [t for t in tags if t not in inputs]
    eq = {t: all((inputs.get(t) or {}).get(k) for k in INPUTS) for t in tags}
    inputs_equal = not missing and all(eq.values())
    exact = {t: finals.get(t) is not None and finals.get(t) == plan["songs"][t]["answer_sha256"] for t in tags}
    lns, need = {}, []
    if inputs_equal:
        for t in tags:
            if exact[t]:
                lns[t] = 0.0                    # the same preset on the same path: the sealed card's J0
            elif finals.get(t) is None or t not in cards:
                need.append(t)
            else:
                lns[t] = math.log(cards[t]["j0_B"] / plan["songs"][t]["sealed_j0_B"])
    stopped = bool(missing) or (inputs_equal and bool(need))
    read = within_read(list(lns.values()), tq) if inputs_equal and not need else None
    fell = sorted(t for t in tags if t in set(fallbacks))
    code = pcr_code(stopped, inputs_equal, inputs_equal and all(exact.values()),
                    bool(read and read["within"]) and not fell)
    return {"schema": SCHEMA["outcome"], "code": code, "songs": len(tags), "exact": sum(exact.values()),
            "inputs_equal": inputs_equal, "differing_inputs": {t: [k for k in INPUTS if not (inputs.get(t) or {}).get(k)]
                                                               for t in tags if not eq.get(t)},
            "missing": missing, "needs": need, "ln_B": lns, "read": read, "fallbacks": fell,
            "render_path": render_path,
            "then": next(c["then"] for c in PCR_TABLE if c["code"] == code)}


def declaration():
    """The ledger's `phase_product_clean_route` (declared before any run; a test holds the ledger equal)."""
    from learn import product_rebuild as PR

    return {
        "declared": "2026-12-06, the clean-route plan (orchestrator), its review PASS WITH 11 BINDING AMENDMENTS "
                    "(A1-A11) and the orchestrator's decisions; zero renders at declaration",
        "gate": {"board_entry": "brd-rebuild, the current best for clean songs (brdr-3; brda-1 16/3/0 on 19 real-amp "
                                "clean songs, audited); no new entry",
                 "product_change": "a clean song file gives brd-rebuild's preset, a crunch one brd-model's; any "
                                   "declared failure gives brd-model's with its reason",
                 "cheapest": "the board's code imported, not copied; parity on brda-1's 8 fold-2 songs",
                 "next": "PCR-exact or PCR-within: the product session wires the route (U3); otherwise the failing "
                         "stage is found and fixed",
                 "end_to_end": "the product's output must reproduce the sealed presets that were heard"},
        "routes": dict(DECLARED_ROUTES), "heard_version": PR.HEARD_VERSION, "fold": PR.FOLD,
        "not_routed": dict(PR.NOT_ROUTED), "fallbacks": {k: v for k, v in PR.FALLBACKS.items()
                                                       if k not in PR.TAME_FALLBACKS},   # as sealed (0.7.140's later)
        "inert_effects": "A8, the smaller option: route.json's settings take brd-model's values for every parameter "
                         "of each time effect that is off in the answer (reverb, delay, tremolo, the doubler), never "
                         "a switch (the code review's U1-1); answer_sha256 is the board preset before it",
        "code": "learn/product_rebuild.py (the stage), learn/product_parity.py (the check); learn/product_path.py "
                "unchanged",
        "parity": {"songs": list(PARITY_TAGS), "first": FIRST, "inputs": list(INPUTS), "table": list(PCR_TABLE),
                   "repeat_table": list(REPEAT_TABLE),
                   "within_ln": WITHIN_LN, "song_ln": SONG_LN, "renders": "about 2,200: 12 model renders and about "
                   "263 search renders a song, at most 16 card renders; 8 separations",
                   "machine": "every render step holds a render slot (3 render processes machine-wide, no separation "
                              "beside) and stops below the 15 GB disk guard (the code review's U1-2)",
                   "outcome_reads": "the inputs recomputed from the work files, checked against inputs.json and each "
                                    "route.json; each card of its song's final on the plan's path (U1-3)",
                   "start_renders": "zero renders: start.json's render_sha256 and value and the search's "
                                    "step1.start.render_sha256 against brda-1's, beside the outcome and in each "
                                    "repeat (U1-4: 0.7.131's change warm-up and edit folding are not in the path id)"},
        "not_covered": "parity shows the product runs the heard entry's chain from a given 10-s window onward; not "
                       "heard: the selector's window, research's class, research's effects, any matched-gain step "
                       "(A11). Docs say 'heard better on real-amp clean songs', never 'real songs'",
        "seals": "read from origin/main's ledger; the plan's and the outcome's sha256 under _parity_plan and "
                 "_parity_outcome",
    }


# --- paths and seals ----------------------------------------------------------------------------------------------------

def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None, src=None):
    return data_root(data) / _src(src).root_dir


def work(t, data=None, src=None):
    return root(data, src) / "work" / t


def plan_path(data=None, src=None):
    return root(data, src) / "plan.json"


def file_sha(p):
    from learn import product_rebuild as PR

    return PR.file_sha(p)


def save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    return obj


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def main_entry():
    """The `board` entry of origin/main's ledger (after a fetch), or None."""
    from learn import board as B

    B.git("fetch", "-q", "origin", "main")
    r = B.git("show", f"{MAIN_REF}:{B.LEDGER_PATH}")
    return B.entry_of(r.stdout) if r.returncode == 0 else None


def seal_refusal(entry, key, sha):
    rec = (entry or {}).get(key)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"{MAIN_REF}'s ledger has no {key} sha256: merge the seal first"
    if rec["sha256"] != sha:
        return f"the file's sha256 {sha[:12]} is not {key}'s {rec['sha256'][:12]} on {MAIN_REF}"
    return None


def wanted_path(entry):
    """The render path id the parity gates on: `phase_product_render_path`'s (A1)."""
    from learn import board as B

    rec = (entry or {}).get(KEY_RENDER_PATH) or {}
    if not rec.get("path"):
        raise SystemExit(f"{MAIN_REF}'s ledger has no {KEY_RENDER_PATH} path")
    return B.render_path_id(rec["path"])


def sealed_plan(data=None, entry=None, src=None):
    """The parity plan, refused unless its sha256 is origin/main's `_parity_plan` (the source's key). -> plan."""
    p = plan_path(data, src)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    why = seal_refusal(main_entry() if entry is None else entry, _src(src).key_plan, file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


# --- the plan (zero renders) --------------------------------------------------------------------------------------------

def make_plan(data=None, entry=None):
    """plan.json (zero renders), once: per song the sealed hashes it must reproduce, from brda-1's sealed records
    (plan.json, brd-rebuild's entry.json and score.json under <data>/board-realamp/), each checked against origin/main's
    ledger, and the song.wav it runs from. -> (plan, sha256)."""
    from learn import board as B
    from learn import board_realamp as RA
    from learn import board_realamp_run as RAR

    entry = main_entry() if entry is None else entry
    rroot = RAR.root(data)
    bp, ep, sp = RAR.work_root(data) / "plan.json", B.entry_json(ENTRY, rroot), B.score_json(ENTRY, rroot)
    for p in (bp, ep, sp):
        if not p.exists():
            raise SystemExit(f"{p} is missing: PCR-stopped")
    why = seal_refusal(entry, RA.KEY_PLAN, file_sha(bp))
    ent = ((entry or {}).get(RA.KEY_ENTRY) or {}).get("entries", {}).get(ENTRY) or {}
    if not why and ent.get("sha256") != file_sha(ep):
        why = f"{ENTRY}'s entry.json is not {RA.KEY_ENTRY}'s"
    if why:
        raise SystemExit(why)
    bplan, e, sc = json.loads(bp.read_text()), json.loads(ep.read_text()), json.loads(sp.read_text())
    if sc.get("presets_sha256") != e["presets_sha256"]:
        raise SystemExit(f"{ENTRY}'s score.json is not about its entry")
    songs = {}
    for t in PARITY_TAGS:
        sr = bplan["songs"][t]
        if sr["fold"] != 2 or sr["cls"] != "clean" or not sr.get("carrier") or e["folds"].get(t) != 2:
            raise SystemExit(f"{t}: not a fold-2 clean song with a carrier in brda-1")
        song = B.song_dir(t, rroot) / B.SONG_FILES["song"]
        songs[t] = {"stem_sha256": sr["stem_sha256"], "start_sha256": sr["start_sha256"],
                    "di_sha256": sr["di_sha256"], "carrier_sha256": sr["carrier"]["sha256"],
                    "answer_sha256": e["presets"][t], "sealed_j0_B": sc["songs"][t]["j0_by_half"]["B"],
                    "song_sha256": file_sha(song), "amp": sr["amp"]}
    plan = {"schema": SCHEMA["plan"], "order": list(PARITY_TAGS), "first": list(PARITY_TAGS[:FIRST]),
            "songs": songs, "render_path": wanted_path(entry), "sources": {
                "brda1_plan": file_sha(bp), "entry": file_sha(ep), "score": file_sha(sp)},
            "budgets": bplan["budgets"], "tolerance": bplan["tolerance"], "lag": bplan["lag"], "half": bplan["half"],
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(plan_path(data), plan)
    return plan, file_sha(plan_path(data))


# --- the steps ----------------------------------------------------------------------------------------------------------

def song_path(t, data=None, src=None):
    return _src(src).song_path(t, data)


def mine(tags, shard):
    k, n = shard
    return [t for i, t in enumerate(tags) if i % n == k]


def _run(cmd, log, env=None):
    import subprocess

    from learn import board as B

    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], cwd=str(B.REPO), env=env)
    log(f"  {' '.join(str(c) for c in cmd[1:4])} ... exit {r.returncode}, {time.time() - t0:.0f} s")
    if r.returncode != 0:
        raise SystemExit(f"{cmd[1:4]} failed (exit {r.returncode}): PCR-stopped")


_SLOT = {"held": False}


def machine_check():
    """Once a process, before its first render (the review's U1-2; brda-1's `ctx.machine_check`): no separation beside,
    a render slot held (`local_objective._wait_cap`, the 3-render rule), then a wait while 3 render servers already run
    machine-wide (`direct_stems.wait_render_slot`, a process count, so renders by slotless processes count too). Not
    for the model stage: its renders run in a child (`model-render` -> `product_path render`) that takes its own slot
    (`local_objective._wait_cap`), so a parent holding one deadlocked three shards on 2026-12-07 (`model_check`)."""
    if _SLOT["held"]:
        return
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import note_replay as NR

    NR.no_separation_beside()
    LO._wait_cap()
    DS.wait_render_slot(LO.CAP)
    _SLOT["held"] = True


def model_check():
    """Before the model stage's child renders: no separation beside, and no render slot taken here. The child
    (`board_realamp_run model-render` -> `product_path render`) takes its own slot with `local_objective._wait_cap`,
    so the 3-render rule holds through it. A parent holding a slot as well took 3 slots for 3 shards whose children
    then waited for a fourth: the deadlock of 2026-12-07."""
    from learn import note_replay as NR

    NR.no_separation_beside()


def disk_guard():
    """Before each song's renders: free disk at least `board.DISK_GUARD_GB` (15 GB), or stop."""
    from learn import board as B
    from learn import pretrain_set as PS

    if PS.free_gb() < B.DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk below {B.DISK_GUARD_GB:.0f} GB: PCR-stopped")


def file_inputs(t, data=None, src=None):
    """One song's four search inputs recomputed from its work files (zero renders, nothing written): the stem's and
    the carrier's `npy_sha`, brd-model's start preset hash, the rebuilt DI's file sha256. A missing file is absent."""
    from learn import scratch_search as SS

    d = work(t, data, src)
    got = {}
    if (d / "window.json").exists():
        got["stem"] = stem_hash(d)
    if (d / "preset.json").exists():
        got["start"] = start_hash(d)
    if (d / "rebuilt.npy").exists():
        got["di"] = file_sha(d / "rebuilt.npy")
    if (d / "carrier.npy").exists():
        import numpy as np

        got["carrier"] = SS.npy_sha(np.load(d / "carrier.npy"))
    return got


def start_rows(tags=None, data=None, src=None):
    """(Zero renders, read only.) Each song's start renders, parity's work files against the heard entry's run
    records (brda-1's for clean)."""
    tags = _src(src).tags if tags is None else tags
    rows = {}
    for t in tags:
        d = work(t, data, src)
        s, q = _src(src).sealed_runs(t, data)
        rows[t] = start_row(read(d / "start.json"), read(s), read(d / "search.json"), read(q))
    return rows


def do_starts(data=None, log=print, src=None):
    """`starts` (zero renders): the start renders parity holds against brda-1's; starts.json beside when parity has a
    folder. -> {rows, summary}."""
    rows = start_rows(_src(src).tags, data, src)
    doc = {"schema": SCHEMA["starts"], "rows": rows, "summary": starts_summary(rows),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if root(data, src).exists():
        (root(data, src) / "starts.json").write_text(json.dumps(doc, indent=1) + "\n")
    s = doc["summary"]
    log(f"STARTS: {s['compared']} of {len(rows)} songs compared, {s['equal']} equal, differ {s['differ']}; "
        f"not held {len(s['not_held'])}")
    return doc


def stem_hash(d):
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    return SS.npy_sha(PR.stem_of(d))


def start_hash(d):
    from learn import product_rebuild as PR

    return PR.preset_sha(PR.model_doc(PR.model_preset(d)))


def do_separate(plan, data=None, log=print, src=None):
    """The separations (`product_path separate SONG --start 0`, the heard entry's command), each after zero live
    renders."""
    from learn import board_model as BM
    from learn import board_screen as SC

    done = 0
    for t in plan["order"]:
        d = work(t, data, src)
        if (d / "window.json").exists():
            continue
        if file_sha(song_path(t, data, src)) != plan["songs"][t]["song_sha256"]:
            raise SystemExit(f"{t}: song.wav is not the plan's: PCR-stopped")
        d.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(log)
        _run([SC.MSST_PY, "-m", "learn.product_path", "separate", song_path(t, data, src), "--out", d, "--start", "0"],
             log)
        done += 1
    return done


def do_rebuild(plan, data=None, log=print, src=None):
    """C′ fold 2 on each separated song (the demucs venv, OMP_NUM_THREADS=2), zero renders."""
    from learn import product_rebuild as PR

    out = {}
    for t in plan["order"]:
        d = work(t, data, src)
        if not (d / "window.json").exists():
            raise SystemExit(f"{t}: not separated")
        out[t] = PR.do_rebuild(d, data)
        log(f"{t}: rebuild {'fallback ' + out[t]['fallback'] if out[t].get('fallback') else 'done'}")
    return out


def do_model(plan, shard=(0, 1), data=None, log=print, src=None):
    """brd-model's preset on each song whose stem equals the sealed one: `product_path answers` (torch), the 12 renders
    through brda-1's render-path gate (`board_realamp_run model-render`), `pick` (torch). -> songs done."""
    from learn import board_screen as SC

    done = 0
    for t in mine(plan["order"], shard):
        d = work(t, data, src)
        if (d / "preset.json").exists():
            continue
        if stem_hash(d) != plan["songs"][t]["stem_sha256"]:
            log(f"{t}: the stem differs from the sealed one: not modelled (PCR-differs)")
            continue
        disk_guard()
        if not (d / "answers.json").exists():
            _run([SC.TORCH_PY, "-m", "learn.product_path", "answers", d, "--cls", _src(src).cls], log)
        if not (d / "renders.json").exists():
            model_check()                           # no slot here: the child takes its own (2026-12-07 deadlock)
            _run([sys.executable, "-m", "learn.board_realamp_run", "model-render", d, "--path", plan["render_path"]],
                 log)
        _run([SC.TORCH_PY, "-m", "learn.product_path", "pick", d], log)
        done += 1
    return done


def song_inputs(plan, t, data=None, carrier_checks=None, src=None):
    """One song's search inputs (the carrier made first, with the source's levelling, zero renders) as hashes. The
    carrier's place is read as the sealed boards read it (`carrier_placement.ENVELOPE`), not as the product does: the
    check asks whether the stage reproduces those boards, brdd-1's 4 carrier fallbacks at their sealed placements
    included. -> {stem, start, di, carrier}."""
    from learn import carrier_placement as CP
    from learn import product_rebuild as PR

    d = work(t, data, src)
    got = {}
    if (d / "window.json").exists():
        got["stem"] = stem_hash(d)
    if (d / "preset.json").exists():
        got["start"] = start_hash(d)
    rb = read(d / "rebuild.json")
    if rb is not None:
        got["di"] = rb.get("di_sha256")
        if rb.get("di_sha256"):
            cj = PR.do_carrier(d, carrier_checks=carrier_checks, levelling=_src(src).levelling, placement=CP.ENVELOPE)
            got["carrier"] = cj.get("carrier_sha256")
    return got


def do_inputs(plan, data=None, log=print, carrier_checks=None, src=None):
    """inputs.json (zero renders; rewritten each time, beside): per song every search input against the sealed one."""
    rows = {}
    for t in plan["order"]:
        got = song_inputs(plan, t, data, carrier_checks, src=src)
        rows[t] = {"got": got, "equal": input_equal(plan["songs"][t], got)}
        log(f"{t}: {rows[t]['equal']}")
    doc = {"schema": SCHEMA["inputs"], "songs": rows, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (root(data, src) / "inputs.json").write_text(json.dumps(doc, indent=1) + "\n")
    return doc


def gate_for(plan):
    """brda-1's render-path gate on the plan's path (`board_realamp_run.PathGate`)."""
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    return RAR.PathGate(CB.new_renderer, plan["render_path"])


def do_search(plan, shard=(0, 1), first=0, data=None, log=print, make=None, src=None):
    """The searches (renders): each song in the shard whose every input is equal (inputs.json), through the stage
    (`product_rebuild.do_search`, the source's --route) under the gate. --first N: only the plan's first N.
    -> renders."""
    from learn import product_rebuild as PR

    inp = read(root(data, src) / "inputs.json")
    if inp is None:
        raise SystemExit("no inputs.json (`inputs` first)")
    tags = plan["first"][:first] if first else mine(plan["order"], shard)
    if not first:
        for t in plan["first"]:
            if read(work(t, data, src) / "route.json") is None:
                raise SystemExit(f"run `search --first {len(plan['first'])}` first: {t} is not searched")
    total = 0
    for t in tags:
        if not all(((inp["songs"].get(t) or {}).get("equal") or {"inputs.json": False}).values()):
            log(f"{t}: an input differs (or inputs.json lacks it): not searched")
            continue
        if read(work(t, data, src) / "route.json") is not None:
            continue
        disk_guard()
        machine_check()
        if _src(src).route == "auto":
            r = PR.do_search(work(t, data, src), make=make or gate_for(plan), log=log)
        else:
            r = PR.do_search(work(t, data, src), route=_src(src).route, make=make or gate_for(plan), log=log)
        total += int(r.get("renders") or 0)
        log(f"{t}: {r['line']}; answer {str(r.get('answer_sha256'))[:12]} vs sealed "
            f"{plan['songs'][t]['answer_sha256'][:12]}")
    return total


def product_doc(d):
    """(board preset doc, sha256) of the product's preset for one song, before A8's reset: on the rebuild route the
    searched answer (its search record's, checked against route.json), on the model route brd-model's preset;
    (None, None) when unsearched."""
    from learn import product_rebuild as PR

    d = pathlib.Path(d)
    r = read(d / "route.json")
    if r is None:
        return None, None
    if r["route"] == "model":
        doc = PR.board_doc(r["select"], r["settings"])
        return doc, PR.preset_sha(doc)
    rer = read(d / "search-rerun.json")
    rec = rer if rer is not None else read(d / "search.json")
    doc = PR.board_doc(rec["answer"]["select"], rec["answer"]["settings"])
    if PR.preset_sha(doc) != r["answer_sha256"]:
        raise SystemExit(f"{d.name}: the search record's answer is not route.json's")
    return doc, r["answer_sha256"]


def finals_of(plan, data=None, src=None):
    """{tag: sha256 of the product's preset (`product_doc`), or None when unsearched}."""
    return {t: product_doc(work(t, data, src))[1] for t in plan["order"]}


def do_cards(plan, data=None, log=print, make=None):
    """cards.json: each searched song whose preset differs from the sealed one (a fallback's brd-model preset
    included), through the true DI as brda-1's cards render (2 renders), J0 against the amp track on both halves. The
    time effects are off in both, so A8's reset does not sound. -> {tag: {j0_A, j0_B, preset_sha256}}."""
    from learn import board_realamp_run as RAR

    out_p = root(data) / "cards.json"
    have = (read(out_p) or {}).get("songs") or {}
    gate = None
    for t in plan["order"]:
        doc, sha = product_doc(work(t, data))
        if sha is None or sha == plan["songs"][t]["answer_sha256"] or t in have:
            continue
        disk_guard()
        machine_check()
        gate = gate or make or gate_for(plan)
        parts = RAR.card_parts(t, RAR.root(data))
        y, _ = RAR.render_card(parts["di"], doc, gate)
        j0 = RAR.judge_amp(parts["amp"], y, parts["di"], parts["place"]["lag"])
        have[t] = {"j0_A": j0["A"], "j0_B": j0["B"], "preset_sha256": sha, "renders": CARD_RENDERS,
                   "render_path": plan["render_path"]}
        log(f"{t}: J0 B {j0['B']:.4f} against the sealed {plan['songs'][t]['sealed_j0_B']:.4f}")
    doc = {"schema": SCHEMA["cards"], "songs": have, "render_path": plan["render_path"],
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return have


def do_outcome(plan, data=None):
    """outcome.json, once (zero renders). The inputs are recomputed from the work files and must agree with inputs.json
    and with each searched song's route.json; each card must be of its song's final on the plan's path (the review's
    U1-3). The start renders against brda-1's sit beside (U1-4). -> (doc, sha256)."""
    from learn import product_rebuild as PR

    inp = read(root(data) / "inputs.json") or {"songs": {}}
    cdoc = read(root(data) / "cards.json") or {}
    cards = cdoc.get("songs") or {}
    rp = PR.render_path_id()
    if rp != plan["render_path"]:
        raise SystemExit(f"this code renders on {rp}, the plan on {plan['render_path']}: PCR-stopped")
    got = {t: file_inputs(t, data) for t in plan["order"]}
    recomputed = {t: input_equal(plan["songs"][t], got[t]) for t in plan["order"]}
    why = inputs_refusal(recomputed, inp["songs"])
    for t in plan["order"]:
        why = why or search_inputs_refusal(t, got[t], read(work(t, data) / "route.json"))
    finals = finals_of(plan, data)
    why = why or cards_refusal(cards, finals, plan["render_path"], cdoc.get("render_path"))
    if why:
        raise SystemExit(why)
    fell = [t for t in plan["order"] if (read(work(t, data) / "route.json") or {}).get("route") == "model"]
    doc = outcome_doc(plan, recomputed, finals, cards, rp, fallbacks=fell)
    doc["renders"] = sum(int((read(work(t, data) / "route.json") or {}).get("renders") or 0) for t in plan["order"])
    doc["card_renders"] = CARD_RENDERS * len(cards)
    rows = start_rows(plan["order"], data)
    doc["start_renders"] = {"rows": rows, "summary": starts_summary(rows)}
    save_once(root(data) / "outcome.json", doc)
    return doc, file_sha(root(data) / "outcome.json")


def do_repeat(plan, t, data=None, log=print, make=None, times=2, cause=None, src=None):
    """PCR-draw's next step: the song's search run again `times` times in fresh folders from its own equal inputs (the
    window, brd-model's preset, the rebuild and the carrier copied; their hashes the sealed ones). Refused at zero
    renders for a song whose first run already equals the sealed preset, and for one whose first run fell back (its
    repeats would fall back too: read `starts` first, or pick a differing song that searched). `cause`: a technical
    cause named from the first run's records before the repeat (REPEAT_TABLE's PCRR-fault). -> repeat.json."""
    import shutil

    from learn import product_rebuild as PR

    sk = {} if src is None else {"src": src}          # the clean calls keep their shape
    out = read(root(data, src) / "outcome.json")
    if (out or {}).get("code") != "PCR-draw":
        raise SystemExit("repeat runs only after a sealed PCR-draw")
    if t not in plan["order"]:
        raise SystemExit(f"{t} is not a parity song")
    first0 = finals_of(plan, data, **sk)[t]
    if first0 == plan["songs"][t]["answer_sha256"]:
        raise SystemExit(f"{t}: its first run already equals the sealed preset: an exact song is never repeated")
    if (read(work(t, data, src) / "route.json") or {}).get("route") != "rebuild":
        raise SystemExit(f"{t}: its first run did not search (a fallback or none): read `starts`, or pick a differing "
                         "song that searched")
    first_dir, rows = work(t, data, src), {}
    for k in range(1, times + 1):
        d = root(data, src) / "repeat" / t / str(k)
        d.mkdir(parents=True, exist_ok=True)
        for f in ("window.npz", "window.json", "preset.json", "rebuilt.npy", "rebuild.json", "carrier.npy",
                  "carrier.json"):
            if not (d / f).exists():
                shutil.copy2(first_dir / f, d / f)
        disk_guard()
        machine_check()
        if _src(src).route == "auto":
            r = PR.do_search(d, make=make or gate_for(plan), log=log)
        else:
            r = PR.do_search(d, route=_src(src).route, make=make or gate_for(plan), log=log)
        rows[str(k)] = {"answer_sha256": r.get("answer_sha256") if r.get("route") == "rebuild" else None,
                        "renders": r.get("renders")}
    first, sealed = finals_of(plan, data, **sk)[t], plan["songs"][t]["answer_sha256"]
    answers = [r["answer_sha256"] for r in rows.values()]
    code = repeat_code(first, sealed, answers, cause)
    doc = {"schema": SCHEMA["repeat"], "tag": t, "first": first, "sealed": sealed, "repeats": rows,
           "repeats_equal": len(set(answers) | {first}) == 1, "code": code, "cause": cause,
           "then": next(c["then"] for c in REPEAT_TABLE if c["code"] == code),
           "start_renders": start_rows([t], data, **sk)[t]}
    save_once(root(data, src) / "repeat" / t / "repeat.json", doc)
    return doc


# --- the command line ---------------------------------------------------------------------------------------------------

def parse_shard(s):
    k, n = (int(x) for x in s.split("/"))
    if not 0 <= k < n:
        raise argparse.ArgumentTypeError(f"bad shard {s}")
    return k, n


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_parity", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "separate", "rebuild", "model", "inputs", "search", "cards", "outcome", "repeat", "starts",
                 "table", "declare"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name in ("model", "search"):
            p.add_argument("--shard", type=parse_shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
        if name == "repeat":
            p.add_argument("tag")
            p.add_argument("--cause", default=None, help="a technical cause named from the first run's records "
                                                          "before the repeat (PCRR-fault needs one)")
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)            # noqa: E731
    if a.cmd == "table":
        print(json.dumps({"table": PCR_TABLE, "problems": pcr_table_problems(), "repeat_table": REPEAT_TABLE,
                          "repeat_problems": repeat_table_problems()}, indent=1))
        return
    if a.cmd == "starts":                           # zero renders, read only; needs no sealed plan
        print(json.dumps(do_starts(a.data_dir, log)["summary"], indent=1))
        return
    if a.cmd == "declare":
        print(json.dumps({KEY_ROUTE: declaration()}, indent=1, ensure_ascii=False))
        return
    if a.cmd == "plan":
        plan, sha = make_plan(a.data_dir)
        print(f"PARITY PLAN: {len(plan['songs'])} songs on {plan['render_path']}; for the ledger's {KEY_PLAN}: "
              f"{json.dumps({'sha256': sha, 'songs': len(plan['songs']), 'render_path': plan['render_path']})}")
        return
    plan = sealed_plan(a.data_dir)
    if a.cmd == "separate":
        print(f"PARITY SEPARATE: {do_separate(plan, a.data_dir, log)} separated")
    elif a.cmd == "rebuild":
        do_rebuild(plan, a.data_dir, log)
    elif a.cmd == "model":
        print(f"PARITY MODEL {a.shard[0]}/{a.shard[1]}: {do_model(plan, a.shard, a.data_dir, log)} songs")
    elif a.cmd == "inputs":
        do_inputs(plan, a.data_dir, log)
    elif a.cmd == "search":
        print(f"PARITY SEARCH {a.shard[0]}/{a.shard[1]}: {do_search(plan, a.shard, a.first, a.data_dir, log)} renders")
    elif a.cmd == "cards":
        print(f"PARITY CARDS: {len(do_cards(plan, a.data_dir, log))} songs")
    elif a.cmd == "outcome":
        doc, sha = do_outcome(plan, a.data_dir)
        print(f"PARITY {doc['code']}: {doc['exact']} of {doc['songs']} exact; read {doc['read']}; then: {doc['then']}")
        print(f"for the ledger's {KEY_OUTCOME}: {json.dumps({'code': doc['code'], 'sha256': sha})}")
    elif a.cmd == "repeat":
        print(json.dumps(do_repeat(plan, a.tag, a.data_dir, log, cause=a.cause), indent=1))


if __name__ == "__main__":
    sys.exit(main())
