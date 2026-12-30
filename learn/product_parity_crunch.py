"""The crunch route's parity check (crunch-route plan U1/U2, 2026-12-07; ledger `board` `phase_product_crunch_route`,
later `_parity_plan` and `_parity_outcome`): does the product's stage (`learn/product_rebuild.py`, crunch's levelling
"lufs", reached with `--route rebuild`) reproduce the brd-dyn presets brdd-1 heard, on brdd-1's 13 deciding songs, and
does it fall back on brdd-1's 5 fallback songs for their sealed reasons? Each song runs from its song.wav with
`--start 0`, `--cls crunch`. `product_parity`'s steps run it through a source adapter (`CRUNCH`); this module adds
brdd-1's plan, the fallback rows, the cards that keep their audio, the gate row (PCG) and the outcome.

    $MAIN -m learn.product_parity_crunch plan --data-dir ~/ndsp-presets            # zero renders; seal _parity_plan
    $MAIN -m learn.product_parity_crunch separate --data-dir ~/ndsp-presets        # 18 X-LANCE separations, alone
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.product_parity_crunch rebuild --data-dir ~/ndsp-presets   # C′ fold 2, CPU
    $MAIN -m learn.product_parity_crunch inputs --data-dir ~/ndsp-presets          # carriers + fallback rows, 0 renders
    $MAIN -u -m learn.product_parity_crunch model --shard k/3 --data-dir ~/ndsp-presets   # brd-model: 12 renders a song
    $MAIN -m learn.product_parity_crunch inputs --data-dir ~/ndsp-presets          # again: starts, fallback routes
    $MAIN -u -m learn.product_parity_crunch search --first 2 --data-dir ~/ndsp-presets
    $MAIN -m learn.product_parity_crunch starts --data-dir ~/ndsp-presets          # zero renders, read only
    $MAIN -u -m learn.product_parity_crunch search --shard k/3 --data-dir ~/ndsp-presets
    $MAIN -u -m learn.product_parity_crunch cards --data-dir ~/ndsp-presets        # 2 renders a song whose preset differs
    $MAIN -u -m learn.product_parity_crunch gate --data-dir ~/ndsp-presets         # PCG: 2 renders a deciding song (26)
    $MAIN -m learn.product_parity_crunch outcome --data-dir ~/ndsp-presets         # PCR (crunch) + PCG; seal _outcome

The fallbacks (review A2) are keyed on brdd-1's `rebuild/carriers.json`, never plan.json's fallback text: four carrier
placements outside +-2 ms and one non-finite rebuild of a near-silent stem (`FALLBACK_EXPECTED`); each must fall back
for that reason (the placement equal), from brd-model's start (`start_sha256`), to brd-model's preset (brd-dyn's sealed
preset for that song). A differing fallback row refuses the search (PCR-differs). The four placements are the boards'
reading, `carrier_placement.ENVELOPE`, which `product_parity.song_inputs` asks for by name; the product's own reading
since 2026-12-30 accepts all four.

The cards (A7) and the gate row (A3) render a preset as brdd-1's clips were rendered (`board.render_preset` through the
song's true DI, `board.judge_truth`, `board_build.mix_candidate`, levelled), under the plan's render path
(`board_realamp_run.PathGate`), and keep the `-alone` audio (the cards also its file, for the release check). The gate
row's 4 anchor songs, whose sealed gate already equals brd-model's, must null against their heard clips at the drift
floor and reproduce score.json's J0, else PCG-stopped, and neither PCG nor the cards are read.

Seals come from origin/main's ledger only, and brdd-1's records from disk (A5): nothing here reads origin/board or a
board runner's context (`ctx.ledger()`, `require_path`, `code_check`). The records stay under
<data>/product-parity-crunch/; git gets tags, hashes, counts and codes. Standard library at import.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import pathlib
import sys
import time

from learn import product_parity as PP

# --- the songs (brdd-1's, `board-dyn/crunch/rebuild/plan.json` 8dc05f22, order and first as sealed) ---------------------

ORDER = ("0445c76d197b", "0640d7622402", "210bf663dd50", "32b99a60685e", "4d65a816cc27", "5979ba307dfb",
         "63058735d1d4", "7314921d68f2", "8a64ed9e8177", "8fbd62e887e3", "997c6caddd4f", "9d7395b47233",
         "9ebc6f5a2142", "b4e3699d0013", "b8b74bdbd731", "bdebd6ccb669", "d505ff40a9f3", "eeade83fcc02")
FIRST = ("0640d7622402", "210bf663dd50")
# brdd-1's fallbacks by its carriers.json (A2): the product's reason code and the sealed placement (None: no rebuild)
FALLBACK_EXPECTED = {"0445c76d197b": ("carrier", -3.0), "8a64ed9e8177": ("carrier", -4.0),
                     "8fbd62e887e3": ("rebuild", None), "b4e3699d0013": ("carrier", 12.0),
                     "b8b74bdbd731": ("carrier", 3.0)}
DECIDING = tuple(t for t in ORDER if t not in FALLBACK_EXPECTED)
# the deciding songs whose sealed brd-dyn gate keys already equal brd-model's: their gate-row render is the sealed preset
PCG_ANCHORS = ("210bf663dd50", "32b99a60685e", "997c6caddd4f", "9d7395b47233")
GATE_KEYS = ("parameters/gateActive", "parameters/gateThreshold")   # scripts/model_preset.GATE_KEYS (a test holds it)

ENTRY, MODEL = "brd-dyn", "brd-model"
ROOT_DIR = "product-parity-crunch"
KEY_ROUTE = "phase_product_crunch_route"
KEY_PLAN = KEY_ROUTE + "_parity_plan"
KEY_OUTCOME = KEY_ROUTE + "_parity_outcome"
SCHEMA = {k: f"product-parity-crunch-{k}-1" for k in ("plan", "fallbacks", "cards", "gate", "outcome")}

ANCHOR_DB = -100.0          # an anchor's render nulls against its heard clip at the renderer's drift floor
ANCHOR_REL = 1e-6           # and reproduces score.json's J0 on both halves within this relative difference
SAME_DB = -40.0             # "the same sound": the residual against the heard clip at or under -40 dB
SAME_LN = 0.01              # and |ln(J0 / J0 heard)| at most 0.01 on both halves
MODEL_GAP_SEALED_B = -0.179  # brdd-1's score beside: brd-dyn against brd-model on half B (the outcome's beside row)
CARD_RENDERS = PP.CARD_RENDERS

PCR_TABLE = (
    {"code": "PCR-stopped", "when": "nothing differs, and a sealed file is missing, a technical stop came before every "
                                    "deciding song has a final, a fallback row is not complete, or the gate row is "
                                    "missing or PCG-stopped (the card path is not the heard one)",
     "then": "fix and rerun"},
    {"code": "PCR-differs", "when": "first, whatever else holds: a search input (stem, start, rebuilt DI, carrier) "
                                    "differs on a deciding song (a deciding song falling back at the carrier included); "
                                    "or a fallback song does not fall back for its sealed reason (4 carrier at their "
                                    "placements, 1 rebuild), or not from brd-model's sealed start to brd-model's preset, "
                                    "or the fallback set is not the plan's",
     "then": "do not ship; the differing stage is named by the comparisons; fix it; a new row. The search does not "
             "start on a differing fallback set, so this is read with no finals and no gate row"},
    {"code": "PCR-exact", "when": "every input equal, every fallback row as sealed, and all 13 deciding finals equal "
                                  "the sealed brd-dyn presets",
     "then": "ship (U3)"},
    {"code": "PCR-within", "when": "inputs equal and fallbacks as sealed, not all finals equal; the mean ln(J0 product "
                                   "/ J0 sealed) on half B through the true DI has its 90% interval inside +-0.05, no "
                                   "song beyond +-0.10, and no deciding search fell back",
     "then": "ship (U3); say 'equal by the score, N of 13 exact, M of 13 the same sound'"},
    {"code": "PCR-draw", "when": "inputs equal and fallbacks as sealed, at least one final not equal, PCR-within not met",
     "then": "do not ship; report to the user; the repeat step (product_parity's REPEAT_TABLE, about 530 renders) "
             "only on the orchestrator's go"},
)
PCR_CODES = tuple(c["code"] for c in PCR_TABLE)

PCG_TABLE = (
    {"code": "PCG-stopped", "when": "a deciding song's gate render is missing, or an anchor (sealed gate = brd-model's) "
                                    "does not null against its heard clip at -100 dB or under, or does not reproduce "
                                    "score.json's J0 within 1e-6 relative on both halves",
     "then": "the card path is not the heard one: neither PCG nor the PCR cards are read; fix and rerun"},
    {"code": "PCG-inert", "when": "anchors hold, and every one of the 13 sealed brd-dyn presets with brd-model's gate "
                                  "keys nulls against its heard clip at -40 dB or under with |ln J0| at most 0.01 on "
                                  "both halves",
     "then": "crunch takes brd-model's gate, as clean does (U3)"},
    {"code": "PCG-acts", "when": "anchors hold, and some song's gate swap is beyond -40 dB or |ln J0| 0.01 on a half",
     "then": "the gate sounds on crunch cards: crunch keeps the search's gate as heard (the user's D3; default as "
             "heard)"},
)
PCG_CODES = tuple(c["code"] for c in PCG_TABLE)


# --- the source -----------------------------------------------------------------------------------------------------------

class _DynWork:
    """brdd-1's run-folder root, for `board_rebuild2_run.start_path` / `search_path` (PageDyn's `work_root`)."""

    @staticmethod
    def work_root(data=None):
        from learn import board_dyn_page as PD

        return PD.work_root(data)


class CrunchSource(PP.Source):
    """brdd-1's songs for `product_parity`'s steps: the crunch class, the stage reached with --route rebuild (ROUTES
    keeps crunch on the model path until U3), brd-dyn's levelling."""

    name = "crunch"
    root_dir = ROOT_DIR
    tags = ORDER
    first = FIRST
    cls = "crunch"
    route = "rebuild"
    levelling = "lufs"
    key_plan, key_outcome = KEY_PLAN, KEY_OUTCOME

    def song_path(self, t, data=None):
        from learn import board as B

        return B.song_dir(t, dyn_root(data)) / B.SONG_FILES["song"]

    def sealed_runs(self, t, data=None):
        from learn import board_rebuild2_run as P2

        return P2.start_path(t, data, _DynWork), P2.search_path(t, data, _DynWork)


CRUNCH = CrunchSource()


def dyn_root(data=None):
    """brdd-1's root (<data>/board-dyn/crunch)."""
    from learn import board_dyn_page as PD

    return PD.root(data)


def root(data=None):
    return PP.root(data, CRUNCH)


def work(t, data=None):
    return PP.work(t, data, CRUNCH)


def deciding_view(plan):
    """The plan over the deciding songs only (the search and the PCR read run on them)."""
    return {**plan, "order": list(plan["deciding"]), "first": list(plan["first"])}


# --- the tables (pure) ----------------------------------------------------------------------------------------------------

def crunch_code(base, fb_differs, fb_complete, gate_code):
    """(Pure.) The crunch PCR cell (the U1 review's B2: differs before stopped). `base` the clean table's cell on the
    deciding songs (`product_parity.outcome_doc`); fb_differs: a fallback row has a problem or the set is not the
    plan's; fb_complete: every fallback row complete. PCR-differs first (base differs or a fallback differs), then
    PCR-stopped (base stopped, a fallback row incomplete, the gate row missing or PCG-stopped), else base."""
    if base == "PCR-differs" or fb_differs:
        return "PCR-differs"
    if base == "PCR-stopped" or not fb_complete or gate_code in (None, "PCG-stopped"):
        return "PCR-stopped"
    return base


def crunch_states():
    return [(b, d, c, g) for b in PP.PCR_CODES for d in (False, True) for c in (False, True)
            for g in (None,) + PCG_CODES]


def pcr_table_problems():
    """(Pure.) Every (clean cell, a fallback differs?, fallbacks complete?, gate cell) state hits one known crunch cell;
    every cell is hit; a differing state never reads otherwise; the codes are the clean table's (the same table under
    the crunch keys)."""
    out, hit = [], set()
    for st in crunch_states():
        c = crunch_code(*st)
        if c not in PCR_CODES:
            out.append(f"{st} -> unknown {c}")
        if (st[0] == "PCR-differs" or st[1]) and c != "PCR-differs":
            out.append(f"{st} differs but reads {c}")
        hit.add(c)
    out += [f"{c} is never hit" for c in PCR_CODES if c not in hit]
    if PCR_CODES != PP.PCR_CODES:
        out.append("the crunch codes are not the clean table's")
    return out


def pcg_code(anchors_ok, complete, all_inert):
    """(Pure.) The one PCG_TABLE cell."""
    if not complete or not anchors_ok:
        return "PCG-stopped"
    return "PCG-inert" if all_inert else "PCG-acts"


def pcg_table_problems():
    out, hit = [], set()
    for st in [(a, c, i) for a in (False, True) for c in (False, True) for i in (False, True)]:
        c = pcg_code(*st)
        if c not in PCG_CODES:
            out.append(f"{st} -> unknown {c}")
        hit.add(c)
    return out + [f"{c} is never hit" for c in PCG_CODES if c not in hit]


def residual_db(a, b):
    """(Pure, numpy.) 10 log10(sum (a - b)^2 / sum b^2): the render against the heard clip. -inf when equal."""
    import numpy as np

    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    if a.shape != b.shape:
        return math.inf
    den = float(np.sum(b ** 2))
    num = float(np.sum((a - b) ** 2))
    if den <= 0:
        return math.inf
    return -math.inf if num == 0 else 10 * math.log10(num / den)


def ln_pair(j0, sealed):
    """(Pure.) {half: ln(J0 / J0 sealed)}; None where either is not finite and positive."""
    out = {}
    for h in ("A", "B"):
        a, b = (j0 or {}).get(h), (sealed or {}).get(h)
        ok = all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (a, b))
        out[h] = math.log(a / b) if ok else None
    return out


def same_sound(res_db, lns, db=SAME_DB, ln=SAME_LN):
    """(Pure.) The residual at or under `db` and |ln J0| at most `ln` on both halves."""
    return (isinstance(res_db, (int, float)) and res_db <= db
            and all(v is not None and abs(v) <= ln for v in (lns or {}).values()) and len(lns or {}) == 2)


def anchor_holds(res_db, j0, sealed):
    """(Pure.) An anchor: the residual at or under ANCHOR_DB and J0 within ANCHOR_REL relative on both halves."""
    if not (isinstance(res_db, (int, float)) and res_db <= ANCHOR_DB):
        return False
    for h in ("A", "B"):
        a, b = (j0 or {}).get(h), (sealed or {}).get(h)
        if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (a, b)):
            return False
        if abs(a / b - 1) > ANCHOR_REL:
            return False
    return True


def with_model_gate(doc, model_doc):
    """(Pure.) A board preset with every GATE_KEYS key set to brd-model's. -> (doc, [keys changed])."""
    st, changed = dict(doc["settings"]), []
    for k in GATE_KEYS:
        if k in model_doc["settings"] and st.get(k) != model_doc["settings"][k]:
            st[k] = model_doc["settings"][k]
            changed.append(k)
    return {**doc, "settings": dict(sorted(st.items()))}, changed


def expected_fallbacks(carriers):
    """(Pure.) brdd-1's fallbacks read from its carriers.json (A2): {tag: (product reason code, placement_ms)}. A row
    with no rebuild (`board_rebuild2.NO_REBUILD`) is the product's `rebuild` fallback; any other failed check its
    `carrier` fallback at the recorded placement."""
    from learn import board_rebuild2 as R2

    out = {}
    for t, r in (carriers.get("songs") or {}).items():
        if r.get("carrier_sha256"):
            continue
        chk = r.get("check") or {}
        out[t] = ("rebuild", None) if chk.get("why") == R2.NO_REBUILD else ("carrier", chk.get("placement_ms"))
    return out


def fallback_row(t, sealed, got, route, carrier, preset_sha):
    """(Pure.) One fallback song: the product against brdd-1's sealed fallback. sealed: the plan row; got: the work
    files' input hashes; route: route.json (None before it is written); carrier: carrier.json; preset_sha: the
    product's preset (`product_parity.product_doc`). -> {complete, problems, ...}."""
    code, place = sealed["fallback"]["code"], sealed["fallback"]["placement_ms"]
    probs = []
    if got.get("stem") != sealed["stem_sha256"]:
        probs.append("the stem differs")
    if (got.get("di") or None) != (sealed.get("di_sha256") or None):
        probs.append("the rebuilt DI differs")
    if got.get("start") is not None and got.get("start") != sealed["start_sha256"]:
        probs.append("brd-model's start differs from the sealed one")
    if carrier is not None:
        if carrier.get("carrier_sha256"):
            probs.append("the carrier passed: brdd-1's failed")
        elif carrier.get("fallback") != code:
            probs.append(f"the carrier step falls back for {carrier.get('fallback')!r}, sealed {code!r}")
        elif code == "carrier" and (carrier.get("check") or {}).get("placement_ms") != place:
            probs.append(f"placed {(carrier.get('check') or {}).get('placement_ms')} ms, sealed {place} ms")
    if route is not None:
        if route.get("route") != "model" or route.get("reason") != code:
            probs.append(f"route.json: {route.get('route')} ({route.get('reason')}), sealed a {code} fallback")
        if preset_sha != sealed["answer_sha256"]:
            probs.append("the preset is not brd-model's sealed one (brd-dyn's fallback preset)")
    complete = route is not None and carrier is not None and got.get("start") is not None
    return {"expected": {"code": code, "placement_ms": place}, "got": {
        "carrier_fallback": (carrier or {}).get("fallback"), "placement_ms": ((carrier or {}).get("check") or {}).get(
            "placement_ms"), "route": (route or {}).get("route"), "reason": (route or {}).get("reason"),
        "preset_sha256": preset_sha}, "problems": probs, "complete": complete}


def search_refusal(fdoc):
    """(Pure.) The search waits for every fallback row complete and as sealed (A2): why not, or None."""
    if not fdoc:
        return "no fallbacks.json (`inputs` after `model` first)"
    bad = {t: r["problems"] for t, r in fdoc["songs"].items() if r["problems"]}
    if bad:
        return f"a fallback differs from brdd-1's ({bad}): PCR-differs; the search does not start"
    open_ = sorted(t for t, r in fdoc["songs"].items() if not r["complete"])
    if open_:
        return f"fallback rows not complete on {open_} (`inputs` after `model`)"
    return None


def gate_doc_rows(rows):
    """(Pure.) PCG's read from the per-song rows {tag: {residual_db, j0, sealed_j0, anchor}}. -> {code, ...}."""
    complete = all(t in rows for t in DECIDING)
    anchors = {t: anchor_holds(rows[t]["residual_db"], rows[t]["j0"], rows[t]["sealed_j0"])
               for t in PCG_ANCHORS if t in rows}
    anchors_ok = complete and len(anchors) == len(PCG_ANCHORS) and all(anchors.values())
    inert = {t: same_sound(r["residual_db"], ln_pair(r["j0"], r["sealed_j0"])) for t, r in rows.items()}
    code = pcg_code(anchors_ok, complete, complete and all(inert.values()))
    return {"code": code, "anchors": anchors, "inert": inert, "acts_on": sorted(t for t, v in inert.items() if not v),
            "then": next(c["then"] for c in PCG_TABLE if c["code"] == code)}


def gate_path_refusal(gdoc, want):
    """(Pure.) Every gate row rendered on the plan's path (the U1 review's N5, as `product_parity.cards_refusal` for
    the cards): why not, or None. No gate.json is no refusal (the read is then PCR-stopped)."""
    if not gdoc:
        return None
    bad = sorted(t for t, r in (gdoc.get("songs") or {}).items() if r.get("render_path") != want)
    if bad or gdoc.get("render_path") != want:
        return f"gate.json rows not on the plan's path {want}: {bad or 'the doc'}: PCR-stopped"
    return None


def model_gap(prod_b, model_b, tq=None):
    """(Pure, given the t quantile.) Beside: mean ln(J0 product / J0 brd-model) on half B with its 90% interval, against
    brdd-1's sealed -0.179."""
    lns = [math.log(prod_b[t] / model_b[t]) for t in prod_b
           if t in model_b and all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0
                                   for v in (prod_b[t], model_b[t]))]
    n = len(lns)
    if n < 2:
        return {"n": n, "mean": (lns[0] if lns else None), "lo90": None, "hi90": None, "sealed": MODEL_GAP_SEALED_B}
    mean = sum(lns) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in lns) / (n - 1))
    h = (tq or PP.t90)(n - 1) * sd / math.sqrt(n)
    return {"n": n, "mean": mean, "lo90": mean - h, "hi90": mean + h, "sealed": MODEL_GAP_SEALED_B,
            "above_minus_0_10": mean > -0.10}


# --- the declaration --------------------------------------------------------------------------------------------------------

def declaration():
    """The ledger's `phase_product_crunch_route` (declared before any run; a test holds the ledger equal)."""
    from learn import product_rebuild as PR

    return {
        "declared": "2026-12-07, the crunch-route plan (planner), its review PASS WITH AMENDMENTS (7 binding, A1-A7) and "
                    "the orchestrator's decisions; the user's 'Switch now' (D1); the U1 code review's PASS WITH "
                    "AMENDMENTS (B1 a rebuild fallback's row, B2 differs before stopped; N5 the gate rows' path) "
                    "applied; zero renders at declaration",
        "gate": {"board_entry": "brd-dyn, the current best for crunch built songs (brdd-1 BRDD-above, 8/3/2 on 13, "
                                "share 0.73 [0.54, 0.92], audited); no new entry",
                 "product_change": "after a sealed, audited PCR-exact or PCR-within and PCG (U3): a crunch song file "
                                   "gives brd-dyn's preset (X-LANCE stem, C′ fold 2, LUFS-only levelling, the aligned "
                                   "J0 search from brd-model's preset), any declared failure brd-model's with its "
                                   "reason; clean unchanged. This declaration changes no preset the product ships",
                 "cheapest": "the shipped clean stage with one levelling parameter; parity on brdd-1's 13 deciding "
                             "songs, the 5 fallback songs at zero search renders",
                 "next": "PCR-exact or PCR-within: U3 flips crunch's route; PCR-differs: the differing stage is fixed, "
                         "a new row; PCR-draw: stop and report to the user",
                 "end_to_end": "the product's crunch output against the heard brd-dyn presets on brdd-1's songs, "
                               "through the true DI"},
        "routes_now": dict(PP.DECLARED_ROUTES), "routes_after_u3": {"clean": "rebuild", "crunch": "rebuild"},
        "levelling": dict(PR.LEVELLING), "entries": dict(PR.ENTRIES), "model_entry": PR.MODEL_ENTRY,
        "stage": "learn/product_rebuild.py: do_carrier's levelling by class (clean 'rule' as 0.7.132, crunch 'lufs' = "
                 "board_dyn.carrier_check(..., 'lufs'), brdd-1's PageDyn.carrier_checks; no average pin on crunch's "
                 "carrier, the rebuild's own pin kept); carrier.json and route.json name the levelling (a carrier.json "
                 "of another levelling refused); route.json names the entry and the stem's rms, with a warning under "
                 "-50 dB (the preset unchanged); every fallback gives brd-model's preset; ROUTES unchanged (A1)",
        "parity": {"songs": list(ORDER), "deciding": list(DECIDING), "first": list(FIRST),
                   "fallbacks": {t: {"code": c, "placement_ms": p} for t, (c, p) in FALLBACK_EXPECTED.items()},
                   "fallback_rule": "keyed on brdd-1's carriers.json, never plan.json's fallback text (A2); each must "
                                    "fall back for its sealed reason at its sealed placement, from brd-model's sealed "
                                    "start, to brd-model's preset; a differing row refuses the search",
                   "route": "the stage with --route rebuild (route_decision allows it on the heard version)",
                   "inputs": list(PP.INPUTS), "table": list(PCR_TABLE),
                   "codes": "the clean table's PCR codes under the crunch keys: the same table, the crunch rows "
                            "added (the fallback rows, the gate row's stop); no new code name. Precedence (the U1 "
                            "review's B2): PCR-differs (a deciding input or a fallback row differs) before PCR-stopped "
                            "(a stop, an incomplete fallback row, the gate row missing or PCG-stopped)",
                   "repeat": "product_parity's REPEAT_TABLE, only on PCR-draw and the orchestrator's go",
                   "within_ln": PP.WITHIN_LN, "song_ln": PP.SONG_LN},
        "cards": {"rule": "each deciding song whose final differs: the preset through the song's true DI as brdd-1's "
                          "clips were rendered (board.render_preset, board.judge_truth, board_build.mix_candidate, "
                          "levelled) under the plan's render path; J0 on both halves against the truth; the -alone "
                          "audio and its sha256 kept (A7, for the release check); beside: the residual against the "
                          "heard -alone clip, 'the same sound' at -40 dB or under with |ln J0| at most 0.01 on both "
                          "halves", "renders": CARD_RENDERS},
        "gate_row": {"table": list(PCG_TABLE), "keys": list(GATE_KEYS), "anchors": list(PCG_ANCHORS),
                     "anchor_db": ANCHOR_DB, "anchor_rel": ANCHOR_REL, "same_db": SAME_DB, "same_ln": SAME_LN,
                     "rule": "each of the 13 sealed brd-dyn presets with brd-model's gate keys, through the card path, "
                             "against its heard -alone clip (A3); the anchors validate the card path for PCG and the "
                             "PCR cards", "renders": 26},
        "beside": ["the product card against the heard clip (residual dB, same sound)",
                   f"the product's gap to brd-model on half B beside brdd-1's sealed {MODEL_GAP_SEALED_B}",
                   "the start renders against brdd-1's (zero renders)"],
        "renders": "about 3,700: 216 model-path renders, about 3,430 search renders, at most 26 card renders, 26 "
                   "gate-row renders; 18 separations",
        "machine": "every render step holds a render slot (3 render processes machine-wide, no separation beside); the "
                   "15 GB disk guard before every song",
        "seals": "read from origin/main's ledger only (A5); brdd-1's records from disk; the plan's and the outcome's "
                 "sha256 under _parity_plan and _parity_outcome",
        "not_covered": "the selector's window, research's class and effects, the level, the user's own guitar; built "
                       "crunch songs only, never 'real songs'",
        "code": "learn/product_rebuild.py (the stage), learn/product_parity.py (the clean check with its Source "
                "adapter; its declaration pins the routes as declared), learn/product_parity_crunch.py (this check); "
                "learn/product_path.py unchanged",
    }


# --- the plan (zero renders) -------------------------------------------------------------------------------------------------

def _need(p):
    if not pathlib.Path(p).exists():
        raise SystemExit(f"{p} is missing: PCR-stopped")
    return p


def plan_doc(data=None, entry=None):
    """The parity plan's body (zero renders, nothing written) from brdd-1's sealed records on disk, each checked
    against origin/main's ledger entry `entry`: plan.json (`phase_board_dyn_page_plan`), carriers.json (its
    carriers_sha256), both entries (`phase_board_entry_brd-dyn`), the read (`_outcome` BRDD-above), both scores, the
    heard clips; the coded songs, fallbacks and anchors held against them. -> plan."""
    from learn import board as B
    from learn import board_dyn_page as PD
    from learn import product_rebuild as PR

    entry = PP.main_entry() if entry is None else entry
    r, w = dyn_root(data), PD.work_root(data)
    bp, cp = _need(w / "plan.json"), _need(w / "carriers.json")
    for name in (ENTRY, MODEL):
        _need(B.entry_json(name, r))
        _need(B.score_json(name, r))
    why = PP.seal_refusal(entry, PD.KEY_PLAN, PP.file_sha(bp))
    if why:
        raise SystemExit(why)
    seal = entry[PD.KEY_PLAN]
    if seal.get("carriers_sha256") != PP.file_sha(cp):
        raise SystemExit(f"carriers.json is not {PD.KEY_PLAN}'s")
    ent = entry.get(PD.KEY_ENTRY) or {}
    ed, esha, ddocs = B.load_entry(ENTRY, r)
    em, msha, mdocs = B.load_entry(MODEL, r)
    if (ent.get("dyn") or {}).get("sha256") != esha or (ent.get("model") or {}).get("sha256") != msha:
        raise SystemExit(f"the entries are not {PD.KEY_ENTRY}'s")
    out = (entry.get(PD.KEY_READ_OUT) or {}).get("code")
    if out != "BRDD-above":
        raise SystemExit(f"{PD.KEY_READ_OUT} is {out!r}, not BRDD-above")
    sd, sm = (json.loads(B.score_json(n, r).read_text()) for n in (ENTRY, MODEL))
    if sd.get("presets_sha256") != ed["presets_sha256"] or sm.get("presets_sha256") != em["presets_sha256"]:
        raise SystemExit("a score.json is not about its entry")
    bplan, cj = json.loads(bp.read_text()), json.loads(cp.read_text())
    if bplan["inputs"]["carriers"] != PP.file_sha(cp):
        raise SystemExit("brdd-1's plan does not name this carriers.json")
    if tuple(bplan["order"]) != ORDER or tuple(bplan["first"]) != FIRST:
        raise SystemExit("brdd-1's plan's order or first is not the coded one")
    exp = expected_fallbacks(cj)
    if exp != FALLBACK_EXPECTED or sorted(bplan["fallbacks"]) != sorted(FALLBACK_EXPECTED) \
            or sorted(seal.get("fallbacks") or []) != sorted(FALLBACK_EXPECTED):
        raise SystemExit(f"brdd-1's carriers.json fallbacks {exp} are not the coded {FALLBACK_EXPECTED}")
    want = PP.wanted_path(entry)
    if B.render_path_id(ed["render_path"]) != want:
        raise SystemExit(f"brd-dyn rendered on {B.render_path_id(ed['render_path'])}, the product path is {want}")
    songs, anchors = {}, []
    for t in ORDER:
        sr = bplan["songs"][t]
        if sr["cls"] != "crunch" or sr["fold"] != 2 or ed["folds"].get(t) != 2:
            raise SystemExit(f"{t}: not a fold-2 crunch song in brdd-1")
        if em["presets"][t] != sr["start_sha256"]:
            raise SystemExit(f"{t}: brd-model's sealed preset is not brdd-1's start")
        row = {"cls": "crunch", "amp": sr["amp"], "select": sr["select"], "stem_sha256": sr["stem_sha256"],
               "start_sha256": sr["start_sha256"], "di_sha256": sr["di_sha256"],
               "carrier_sha256": (sr.get("carrier") or {}).get("sha256"), "answer_sha256": ed["presets"][t],
               "model_sha256": em["presets"][t], "song_sha256": PP.file_sha(_need(CRUNCH.song_path(t, data))),
               "deciding": t in DECIDING}
        if t in FALLBACK_EXPECTED:
            code, place = FALLBACK_EXPECTED[t]
            row["fallback"] = {"code": code, "placement_ms": place}
            if row["carrier_sha256"] or t not in ed.get("fallbacks", {}):
                raise SystemExit(f"{t}: a coded fallback with a carrier in brdd-1")
            mdoc = PR.board_doc(mdocs[t]["select"], mdocs[t]["settings"])
            if PR.preset_sha(mdoc) != ed["presets"][t]:
                raise SystemExit(f"{t}: brd-dyn's fallback preset is not brd-model's")
        else:
            if not row["carrier_sha256"]:
                raise SystemExit(f"{t}: a deciding song without a carrier in brdd-1")
            row["fallback"] = None
            cpath, apath, rpath = B.clip_paths(ENTRY, t, r)
            rec = json.loads(_need(rpath).read_text())
            if PP.file_sha(_need(apath)) != rec["alone_sha256"]:
                raise SystemExit(f"{t}: the heard -alone clip is not its record's")
            j0s = sd["songs"][t]["j0_by_half"]
            row.update({"sealed_j0": dict(j0s), "sealed_j0_B": j0s["B"],
                        "model_j0": dict(sm["songs"][t]["j0_by_half"]), "alone_sha256": rec["alone_sha256"]})
            gated, changed = with_model_gate(ddocs[t], mdocs[t])
            row["gate_changed"] = changed
            if not changed:
                anchors.append(t)
        songs[t] = row
    if tuple(anchors) != PCG_ANCHORS:
        raise SystemExit(f"the songs whose sealed gate equals brd-model's are {anchors}, not the coded {PCG_ANCHORS}")
    return {"schema": SCHEMA["plan"], "order": list(ORDER), "deciding": list(DECIDING), "first": list(FIRST),
            "fallbacks": sorted(FALLBACK_EXPECTED), "anchors": list(PCG_ANCHORS), "songs": songs,
            "render_path": want, "sources": {"brdd1_plan": PP.file_sha(bp), "carriers": PP.file_sha(cp),
                                             "entry": esha, "model_entry": msha,
                                             "score": PP.file_sha(B.score_json(ENTRY, r)),
                                             "model_score": PP.file_sha(B.score_json(MODEL, r))},
            "budgets": bplan["budgets"], "tolerance": bplan["tolerance"], "lag": bplan["lag"], "half": bplan["half"],
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def make_plan(data=None, entry=None):
    """plan.json, once (zero renders). -> (plan, sha256)."""
    plan = plan_doc(data, entry)
    PP.save_once(PP.plan_path(data, CRUNCH), plan)
    return plan, PP.file_sha(PP.plan_path(data, CRUNCH))


# --- the fallback rows (zero renders) ----------------------------------------------------------------------------------------

def _no_render():
    raise SystemExit("a fallback song reached a render: PCR-differs")


def do_fallbacks(plan, data=None, log=print):
    """fallbacks.json (zero renders; rewritten each time): each fallback song's carrier, and once brd-model's preset
    exists and the carrier or the rebuild failed, its route.json (the stage with --route rebuild and a renderer that
    refuses; for a rebuild fallback the stage also writes carrier.json), against brdd-1's sealed fallback. -> the
    doc."""
    from learn import product_rebuild as PR

    rows = {}
    for t in plan["fallbacks"]:
        d = work(t, data)
        got = PP.file_inputs(t, data, src=CRUNCH)
        carrier = PP.read(d / "carrier.json")
        route = PP.read(d / "route.json")
        failed = (carrier is not None and not carrier.get("carrier_sha256")) \
            or bool((PP.read(d / "rebuild.json") or {}).get("fallback"))       # a rebuild fallback has no carrier yet
        if route is None and failed and (d / "preset.json").exists():
            route = PR.do_search(d, route="rebuild", make=_no_render, lists=[], log=log)
            carrier = PP.read(d / "carrier.json")                         # the stage writes a rebuild fallback's
        sha = PP.product_doc(d)[1] if route is not None else None
        rows[t] = fallback_row(t, plan["songs"][t], got, route, carrier, sha)
        log(f"{t}: fallback {rows[t]['got']['reason'] or rows[t]['got']['carrier_fallback']}; "
            f"problems {rows[t]['problems']}")
    doc = {"schema": SCHEMA["fallbacks"], "songs": rows, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    root(data).mkdir(parents=True, exist_ok=True)
    (root(data) / "fallbacks.json").write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc


def do_inputs(plan, data=None, log=print, carrier_checks=None):
    """`inputs` (zero renders): every song's search inputs (`product_parity.do_inputs`, the carrier levelled 'lufs'),
    then the fallback rows."""
    PP.do_inputs(plan, data, log, carrier_checks, src=CRUNCH)
    return do_fallbacks(plan, data, log)


def do_search(plan, shard=(0, 1), first=0, data=None, log=print, make=None):
    """The deciding songs' searches (`product_parity.do_search` on the deciding view, --route rebuild), refused while a
    fallback row is open or differs (A2). -> renders."""
    why = search_refusal(PP.read(root(data) / "fallbacks.json"))
    if why:
        raise SystemExit(why)
    return PP.do_search(deciding_view(plan), shard, first, data, log, make, src=CRUNCH)


# --- the card path (renders) -------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def on_path(want, make=None):
    """`cc_build.new_renderer` wrapped by `board_realamp_run.PathGate` for the block (as `model_render` does), so
    `board.render_preset` renders only on the plan's path."""
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    real = CB.new_renderer
    CB.new_renderer = RAR.PathGate(make or real, want)
    try:
        yield CB.new_renderer
    finally:
        CB.new_renderer = real


def card_core(t, doc, sroot, render=None):
    """One preset through song t's true DI as brdd-1's clips were rendered (`board.render_song`'s calls, no file
    written): `board.render_preset`, `board.judge_truth`, `board_build.mix_candidate` (the guitar levelled), the levels
    checked. -> {j0, alone (float32), preroll_s, levels}."""
    import numpy as np

    from learn import board as B
    from learn import board_build as BB

    parts = B.song_parts(t, sroot)
    y, pre = (render or B.render_preset)(parts["di"], doc)
    j0 = B.judge_truth(parts["truth"], y, parts["di"])
    mix, gtr = BB.mix_candidate(y, parts["place"], parts["backing"])
    lufs, bad = B.level_check(parts["ref"], mix)
    alone_lufs, bad2 = B.level_check(parts["truth"], gtr)
    if bad or bad2:
        raise SystemExit(f"{t}: the card's levels sit more than 0.5 LU off ({lufs}, {alone_lufs}): PCR-stopped")
    return {"j0": j0, "alone": np.asarray(gtr, np.float32), "preroll_s": pre,
            "levels_lufs": lufs, "alone_levels_lufs": alone_lufs}


def heard_alone(t, data=None):
    """brd-dyn's heard -alone clip for song t (float32)."""
    import numpy as np

    from learn import board as B

    return np.load(B.clip_paths(ENTRY, t, dyn_root(data))[1])


def _render_one(plan, t, doc, data, make, render):
    PP.disk_guard()
    PP.machine_check()
    with on_path(plan["render_path"], make):
        return card_core(t, doc, dyn_root(data), render)


def do_cards(plan, data=None, log=print, make=None, render=None):
    """cards.json: each deciding song whose product preset differs from the sealed one (2 renders), its J0 on both
    halves, its -alone audio kept (cards/<tag>-alone, sha256 recorded; A7), the residual against the heard clip and
    'the same sound' beside. -> {tag: row}."""
    import numpy as np

    out_p = root(data) / "cards.json"
    have = (PP.read(out_p) or {}).get("songs") or {}
    for t in plan["deciding"]:
        doc, sha = PP.product_doc(work(t, data))
        if sha is None or sha == plan["songs"][t]["answer_sha256"] or t in have:
            continue
        c = _render_one(plan, t, doc, data, make, render)
        ap = root(data) / "cards" / f"{t}-alone.npy"
        ap.parent.mkdir(parents=True, exist_ok=True)
        np.save(ap, c["alone"])
        res = residual_db(c["alone"], heard_alone(t, data))
        lns = ln_pair(c["j0"], plan["songs"][t]["sealed_j0"])
        have[t] = {"j0_A": c["j0"]["A"], "j0_B": c["j0"]["B"], "preset_sha256": sha, "renders": CARD_RENDERS,
                   "render_path": plan["render_path"], "alone_sha256": PP.file_sha(ap), "residual_db": res,
                   "ln": lns, "same_sound": same_sound(res, lns), "levels_lufs": c["levels_lufs"]}
        log(f"{t}: J0 B {c['j0']['B']:.4f} against the sealed {plan['songs'][t]['sealed_j0_B']:.4f}; residual "
            f"{res:.1f} dB")
        _write_cards(out_p, have, plan)
    _write_cards(out_p, have, plan)
    return have


def _write_cards(p, have, plan):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"schema": SCHEMA["cards"], "songs": have, "render_path": plan["render_path"],
                             "time": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1, default=float) + "\n")


def do_gate(plan, data=None, log=print, make=None, render=None):
    """gate.json (PCG; 2 renders a deciding song, 26): each sealed brd-dyn preset with brd-model's gate keys through the
    card path, against its heard -alone clip and score.json's J0; the anchors' renders are the sealed presets. Resumes
    from the rows it holds. -> the doc."""
    from learn import board as B

    _, _, ddocs = B.load_entry(ENTRY, dyn_root(data))
    _, _, mdocs = B.load_entry(MODEL, dyn_root(data))
    out_p = root(data) / "gate.json"
    rows = (PP.read(out_p) or {}).get("songs") or {}
    for t in plan["deciding"]:
        if t in rows:
            continue
        doc, changed = with_model_gate(ddocs[t], mdocs[t])
        if (not changed) != (t in plan["anchors"]):
            raise SystemExit(f"{t}: the gate swap is not the plan's ({changed}): PCG-stopped")
        c = _render_one(plan, t, doc, data, make, render)
        res = residual_db(c["alone"], heard_alone(t, data))
        rows[t] = {"gate_changed": changed, "anchor": not changed, "residual_db": res, "j0": c["j0"],
                   "sealed_j0": plan["songs"][t]["sealed_j0"],
                   "preset_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(),
                   "renders": CARD_RENDERS, "render_path": plan["render_path"]}
        log(f"{t}: gate {'anchor' if not changed else 'swapped'}; residual {res:.1f} dB; J0 {c['j0']}")
        _write_gate(out_p, rows, plan)
    return _write_gate(out_p, rows, plan)


def _write_gate(p, rows, plan):
    doc = {"schema": SCHEMA["gate"], "songs": rows, "read": gate_doc_rows(rows), "render_path": plan["render_path"],
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc


# --- the outcome (zero renders) ----------------------------------------------------------------------------------------------

def outcome_body(plan, recomputed, finals, cards, fallback_rows, gate, render_path, fell, tq=None):
    """(Pure, given the t quantile.) The crunch outcome: the clean table's cell on the deciding songs
    (`product_parity.outcome_doc`), then `crunch_code` with the fallback rows and the gate row; beside, the same-sound
    count, the product's gap to brd-model on half B and the gate row's read."""
    view = deciding_view(plan)
    base = PP.outcome_doc(view, recomputed, finals, cards, render_path, tq, fallbacks=fell)
    fb_differs = any(r["problems"] for r in fallback_rows.values()) \
        or sorted(fallback_rows) != sorted(plan["fallbacks"])
    fb_complete = all(r["complete"] for r in fallback_rows.values())
    fb_ok = not fb_differs and fb_complete
    gcode = (gate or {}).get("code")
    code = crunch_code(base["code"], fb_differs, fb_complete, gcode)
    exact = [t for t in plan["deciding"] if finals.get(t) is not None
             and finals.get(t) == plan["songs"][t]["answer_sha256"]]
    same = sorted(set(exact) | {t for t, c in cards.items() if c.get("same_sound")})
    prod_b = {t: (plan["songs"][t]["sealed_j0_B"] if t in exact else (cards.get(t) or {}).get("j0_B"))
              for t in plan["deciding"]}
    model_b = {t: plan["songs"][t]["model_j0"]["B"] for t in plan["deciding"]}
    return {**base, "schema": SCHEMA["outcome"], "code": code, "base_code": base["code"],
            "then": next(c["then"] for c in PCR_TABLE if c["code"] == code),
            "fallback_rows": {t: {"expected": r["expected"], "got": r["got"], "problems": r["problems"]}
                              for t, r in fallback_rows.items()},
            "fallbacks_as_sealed": fb_ok, "fallbacks_differ": fb_differs, "fallbacks_complete": fb_complete,
            "pcg": gcode, "gate_read": gate,
            "same_sound": {"n": len(same), "of": len(plan["deciding"]), "songs": same},
            "model_gap_B": model_gap({t: v for t, v in prod_b.items() if v is not None}, model_b, tq)}


def do_outcome(plan, data=None):
    """outcome.json, once (zero renders): the inputs recomputed from the work files (against inputs.json and each
    route.json), each card of its song's final on the plan's path, the fallback rows recomputed, the gate row read.
    -> (doc, sha256)."""
    from learn import product_rebuild as PR

    rp = PR.render_path_id()
    if rp != plan["render_path"]:
        raise SystemExit(f"this code renders on {rp}, the plan on {plan['render_path']}: PCR-stopped")
    view = deciding_view(plan)
    inp = PP.read(root(data) / "inputs.json") or {"songs": {}}
    cdoc = PP.read(root(data) / "cards.json") or {}
    cards = cdoc.get("songs") or {}
    got = {t: PP.file_inputs(t, data, src=CRUNCH) for t in view["order"]}
    recomputed = {t: PP.input_equal(plan["songs"][t], got[t]) for t in view["order"]}
    why = PP.inputs_refusal(recomputed, {t: v for t, v in inp["songs"].items() if t in recomputed})
    for t in view["order"]:
        why = why or PP.search_inputs_refusal(t, got[t], PP.read(work(t, data) / "route.json"))
    finals = PP.finals_of(view, data, src=CRUNCH)
    why = why or PP.cards_refusal(cards, finals, plan["render_path"], cdoc.get("render_path"))
    if why:
        raise SystemExit(why)
    fdoc = do_fallbacks(plan, data, log=lambda m: None)
    gdoc = PP.read(root(data) / "gate.json")
    why = gate_path_refusal(gdoc, plan["render_path"])
    if why:
        raise SystemExit(why)
    gate = gate_doc_rows(gdoc["songs"]) if gdoc else None
    fell = [t for t in view["order"] if (PP.read(work(t, data) / "route.json") or {}).get("route") == "model"]
    doc = outcome_body(plan, recomputed, finals, cards, fdoc["songs"], gate, rp, fell)
    doc["renders"] = sum(int((PP.read(work(t, data) / "route.json") or {}).get("renders") or 0) for t in plan["order"])
    doc["card_renders"] = CARD_RENDERS * len(cards)
    doc["gate_renders"] = sum(int(r.get("renders") or 0) for r in ((gdoc or {}).get("songs") or {}).values())
    rows = PP.start_rows(view["order"], data, src=CRUNCH)
    doc["start_renders"] = {"rows": rows, "summary": PP.starts_summary(rows)}
    PP.save_once(root(data) / "outcome.json", doc)
    return doc, PP.file_sha(root(data) / "outcome.json")


# --- the command line ---------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_parity_crunch", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "separate", "rebuild", "model", "inputs", "search", "starts", "cards", "gate", "outcome",
                 "repeat", "table", "declare"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name in ("model", "search"):
            p.add_argument("--shard", type=PP.parse_shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
        if name == "repeat":
            p.add_argument("tag")
            p.add_argument("--cause", default=None)
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)            # noqa: E731
    if a.cmd == "table":
        print(json.dumps({"table": PCR_TABLE, "problems": pcr_table_problems(), "gate_table": PCG_TABLE,
                          "gate_problems": pcg_table_problems()}, indent=1))
        return
    if a.cmd == "declare":
        print(json.dumps({KEY_ROUTE: declaration()}, indent=1, ensure_ascii=False))
        return
    if a.cmd == "starts":
        print(json.dumps(PP.do_starts(a.data_dir, log, src=CRUNCH)["summary"], indent=1))
        return
    if a.cmd == "plan":
        plan, sha = make_plan(a.data_dir)
        print(f"CRUNCH PARITY PLAN: {len(plan['deciding'])} deciding and {len(plan['fallbacks'])} fallback songs on "
              f"{plan['render_path']}; for the ledger's {KEY_PLAN}: "
              f"{json.dumps({'sha256': sha, 'songs': len(plan['order']), 'deciding': len(plan['deciding'])})}")
        return
    plan = PP.sealed_plan(a.data_dir, src=CRUNCH)
    if a.cmd == "separate":
        print(f"CRUNCH PARITY SEPARATE: {PP.do_separate(plan, a.data_dir, log, src=CRUNCH)} separated")
    elif a.cmd == "rebuild":
        PP.do_rebuild(plan, a.data_dir, log, src=CRUNCH)
    elif a.cmd == "model":
        print(f"CRUNCH PARITY MODEL {a.shard[0]}/{a.shard[1]}: "
              f"{PP.do_model(plan, a.shard, a.data_dir, log, src=CRUNCH)} songs")
    elif a.cmd == "inputs":
        do_inputs(plan, a.data_dir, log)
    elif a.cmd == "search":
        print(f"CRUNCH PARITY SEARCH {a.shard[0]}/{a.shard[1]}: {do_search(plan, a.shard, a.first, a.data_dir, log)} "
              "renders")
    elif a.cmd == "cards":
        print(f"CRUNCH PARITY CARDS: {len(do_cards(plan, a.data_dir, log))} songs")
    elif a.cmd == "gate":
        g = do_gate(plan, a.data_dir, log)
        print(f"CRUNCH PARITY GATE: {g['read']['code']}; anchors {g['read']['anchors']}; acts on {g['read']['acts_on']}")
    elif a.cmd == "outcome":
        doc, sha = do_outcome(plan, a.data_dir)
        print(f"CRUNCH PARITY {doc['code']} (PCG {doc['pcg']}): {doc['exact']} of {doc['songs']} exact, "
              f"{doc['same_sound']['n']} the same sound; read {doc['read']}; then: {doc['then']}")
        print(f"for the ledger's {KEY_OUTCOME}: {json.dumps({'code': doc['code'], 'pcg': doc['pcg'], 'sha256': sha})}")
    elif a.cmd == "repeat":
        print(json.dumps(PP.do_repeat(deciding_view(plan), a.tag, a.data_dir, log, cause=a.cause, src=CRUNCH),
                         indent=1))


if __name__ == "__main__":
    sys.exit(main())
