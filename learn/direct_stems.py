"""The direct model with realistic stems (`docs/direct-model-stems-plan.md`, amendments 1-4 in force; 5 approved
2026-10-22, in force when merged).
Development data only. Gate 1's zero-render checks (steps 1a, 1b), 1c, the pilot build and the
pilot (step 2), the full models (step 3) and the decision test on stage F (step 4).

    MSST=~/ndsp-presets/tools/msst-venv/bin/python; TORCH_PY=~/ndsp-presets/tools/demucs-venv/bin/python
    $MSST     -m learn.direct_stems separate --sep mega53     # Mega-53 fast: audit true mixes + stage F crops
    $TORCH_PY -m learn.direct_stems separate --sep htdemucs   # htdemucs: audit true mixes
    $TORCH_PY -m learn.direct_stems move                      # 1a: stem-swap movement, the audit cost, GATE1
    $TORCH_PY -m learn.direct_stems reliance                  # 1b: stem vs mix reliance (V_dev, stage F)
    $MSST     -m learn.direct_stems sepcheck                  # 1c: fast vs stored Mega-53 (MPS), SEPCHECK FAST|STORED
    .venv/bin/python -m learn.direct_stems build --part pilot --stage mix --shard k/3   # renders + true mixes
    .venv/bin/python -m learn.direct_stems build --part vsep --stage mix --shard k/3
    $MSST     -m learn.direct_stems build --part pilot --stage stem --sep mega53 --device mps --order asc
    $MSST     -m learn.direct_stems build --part pilot --stage stem --sep mega53 --device cpu --order desc
    $TORCH_PY -m learn.direct_stems build --part vsep --stage stem --sep htdemucs
    $TORCH_PY -m learn.direct_stems train --arm D0|Dmix|Dstem|Dstem-noaug --n 5000 --seed 20261042|20261043
    $TORCH_PY -m learn.direct_stems pilot-report              # PILOT STOP | PILOT MIX | PILOT STEM
    # amendment 2 (in force 2026-10-21): xlance_g stems for the full build, step 3 and step 4
    $MSST     -m learn.direct_stems build --part vsep|pilot|rest --stage stem --sep xlance_g --device mps --order asc
    $MSST     -m learn.direct_stems build --part vsep|pilot|rest --stage stem --sep xlance_g --device cpu --order desc
    $TORCH_PY -m learn.direct_stems train --arm Dstem|Dmix|D0 --n full --seed 20261042|20261043|20261044
    $TORCH_PY -m learn.direct_stems readout                   # step 3 (zero renders): the E check (descriptive; amendment 6 decides)
    $MSST     -m learn.direct_stems stems --device mps        # step 4's stored crop-only xlance_g stems (stage F, known answer)
    $MSST     -m learn.direct_stems parity --device mps       # step 4's inputs path on 20 V_sep examples (renders)
    $TORCH_PY -m learn.direct_stems predict                   # step 4's answers (zero renders)
    OMP_NUM_THREADS=1 .venv/bin/python -m learn.direct_stems render --shard k/3   # 321 renders (cap 400)
    .venv/bin/python -m learn.direct_stems report             # STEP4 CLOSER | NOT SHOWN | WORSE | INCOMPLETE
    $TORCH_PY -m learn.direct_stems constant-check --pilot    # descriptive: pilot runs against the constant
    $TORCH_PY -m learn.direct_stems train --arm Dstem --n 1250|2500 --seed 20261042|20261043   # amendment 4
    $TORCH_PY -m learn.direct_stems curve                     # amendment 4: PROBE PAUSE | PROBE CONTINUE
    $TORCH_PY -m learn.direct_stems pilot-xlance-readout      # amendment 2 (descriptive): pilot runs on xlance_g R_in
    $TORCH_PY -m learn.direct_stems readout-check             # amendment 5 (descriptive): the readouts on the pilot's early-stopping set

Outputs go to ~/ndsp-presets/learn/direct-stems/ (gate 1 under gate1/, 1c under sepcheck/, the
build under build/, the pilot's runs under pilot/).

**1a.** D_existing (part C's three 40k curve models, hashes checked against
`direct-existing/predictions.json`) reads stage F's 126 directions with the stored mix crop held
fixed and the stem swapped: a (the amp track), a' (the amp track plus the part's own backing at a
leak drawn U(0, 6) dB below the guitar, as part C; three draws per direction), b (htdemucs, as
stored), c (Mega-53, as stored), c_f (Mega-53 fast, the 10-s crop alone), z (stem zeroed), m (stem
:= mix). Each condition runs with its own stem LUFS (as at inference) and with the stem LUFS held at
b's. Per seed: movement (mean |delta| of the top-component means over the amp's labelled continuous
settings), switch and mic agreement, and the likelihood shift. Band-weighted with 90% band-bootstrap
intervals (4,000 draws). The audit cost: E on the 164 non-stage-F audit examples under (i) the
training stem, (ii) the guitar alone, (iii) Mega-53 fast, (iv) htdemucs of the true mix.
Prints `GATE1 STEM` or `GATE1 MIX-ONLY`.

**1b.** E on V_dev (part C's val examples of the 5 non-stage-F val bands) under stem or mix zeroed,
shuffled, stem := mix, stem := guitar alone; and stage F movement with the mix zeroed or shuffled.
Descriptive.

**1c.** Gate 1's Mega-53 fast stems of the 164 audit true mixes (hashes recorded and checked, five
re-separated on MPS within 60 dB) against the stored setting on MPS; SNR against the rendered
guitar, paired, band-clustered t (6 bands). Fast if the interval reaches 0 or lies above it.

**The build.** The band-clean pool (21,311 examples, 277 sections, 9 bands; every exclusion asserted,
recounted and printed), split into the pilot (5k stratified by band and amp, seed 20261073, plus the
1,000 early-stopping examples), the rest and V_sep (V_dev's 1,720). Per example, deterministic
from its index: the guitar re-rendered (isolated, one discarded priming render first, 0.25 s
trimmed) and refused unless its mels match part C's within one step on 99% of cells; the true mix
with its section's backing rebuilt from the session's tracks (checked against part C's stored
backing); mastering p 0.5 (seed 20261076). The mix stage stores the mix mels and exact half LUFS;
the stem stage re-renders, checks the mix reproduces, and separates (Mega-53 in 1c's setting;
htdemucs for V_sep). Disk guard 31 GB (pilot build: down to 26 GB, logged), memory and swap guards.

**The pilot.** D0 (part C's composition), D_mix (stem zeroed), D_stem (mix zeroed, augmented:
separator failure, merged training-pool guitar, drop-outs, darkening, in that order) and
D_stem-noaug; part C's net and recipe, at most 40 epochs, patience 4. `pilot-report` reads R_out
(unmastered V_sep, htdemucs stem) and R_in (V_sep, Mega-53 stem), Bannockburn and every
MUSDB18-tagged section left out, and applies amendment 1's rules.

**Step 3.** D (D_stem, with or without its augmentations as rule 4 read; or D_mix if the pilot
read PILOT MIX) and D0 on the full band-clean pool (20,311 train, 1,000 early stopping), 3 seeds,
the pilot's recipe and guards, xlance_g stems (amendment 2; `--sep mega53` is the fallback; D0 reads
no separated stem but drops the same refusals, so its runs carry the separator's name); `train` refuses unless a real
pilot-report read PILOT STEM or PILOT MIX and the build is complete; every run drops the same
refusals. `readout`: R_out, R_in and V_dev for D, D0 and D_existing, per seed and the ensemble
(the pooled mixture's top component, switches by majority, mics by summed probability), each seed
against the ensemble in knob space, and the constant predictor (training-label medians per amp and
base class). Amendment 5's answer, every model alike: each seed's per-knob mixture median (A1),
averaged over the 3 seeds and both halves (A2), pulled toward the constant per knob, amp and base
class by b in [0, 1] fitted on step 3's early-stopping set (A3); E, the constant's medians and the
fit leave out the knobs of a feature switched off in the true label (the right cab's when
rightCabActive is false). The E check reads OK if D - constant on R_in, read so, has a
band-clustered interval entirely below 0; the old top-component readings, A1, A1+A2 and the unmasked
E are beside. Since the user's approval (2026-10-22) the E check is descriptive: amendment 6's sound
gate (learn/direct_sound_gate.py) decides step 3, and step 4's renders wait for it (`step3_gate`).
Amendment 7 (user, 2026-10-22): step 4 may run despite a GATE STOP when `direct_sound_gate
gate-override` has recorded the user's decision against that exact report (sha256); `predict`,
`render` and `report` then record the override and carry the label "run under a user override of a
GATE STOP". Step 4's design, rule, readout and early stops are unchanged.

**Step 4.** `stems` stores the 21 stage F crop-only stems and the 16 known-answer crops' of step 3's
separator (xlance_g under amendment 2; Mega-53 fast reused gate 1's), hash-recorded. `parity`
rebuilds 20 V_sep examples (seed 20261082) and passes them through step 4's path. `predict`: the
stored crop (hash-checked) with one gain to the training median, the stem the same gain, the stored
grid, the half-A mask and the arm's zeroing (`model_input`, the V_sep readouts' path); D_stem reads
the stem only, D0 both; the answer is amendment 5's (the search half only, so A2 averages the seeds;
the pull is step 3's, from `readout.json`). `render`: per (part, amp) group one discarded priming render at S, the 6
repeat groups (seed 20261077) re-judge S within 1e-3, then D and D0 once per direction through the
measure DI; 321 renders (cap 400). `report`: D - S (primary), D - D0, and the rows beside them.

The pure parts are unit-tested (`tests/test_direct_stems.py`); the commands that load models or
separators are not, like the other step modules.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import random
import re
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))

HOME = pathlib.Path("~/ndsp-presets").expanduser()
OUT = HOME / "learn/direct-stems/gate1"
DE_OUT = HOME / "learn/direct-existing"
LEAK_SEED = 20261071                  # a' leak draws
BOOT_SEED = 20261078                  # band bootstrap
SHUFFLE_SEED = 20261079               # 1b shuffles (stated in the results; the plan gave no seed)
BOOT_N = 4000
N_LEAK = 3
LEAK_DB = (0.0, 6.0)                  # pretrain_set.STEM_LEAK_DB
FAST_CHUNK = 441_000                  # Mega-53 fast: one 10-s chunk at 44.1 kHz, overlap 1
FAST_OVERLAP = 1
MUSDB_SONGS = ("It Was My Fault For Waiting", "Femme", "Signs")
THREADS = 4
REPRO_TOL = 1e-4                      # the stored D_existing run's pooled weight, reproduced
BACKING_TOL = 1e-4                    # mix - reference against backing.wav


def _save(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    tmp.replace(path)


def _load(path):
    path = pathlib.Path(path)
    return json.loads(path.read_text()) if path.exists() else None


# --- pure helpers ------------------------------------------------------------------------------------

def norm_name(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def is_musdb(slug, songs=MUSDB_SONGS):
    n = f" {norm_name(slug)} "
    return any(f" {norm_name(s)} " in n for s in songs)


def leak_draws(dirs, seed=LEAK_SEED, n=N_LEAK, lo_hi=LEAK_DB):
    """{direction key: [leak dB] * n}, drawn in the sorted order of the directions."""
    rng = random.Random(seed)
    return {k: [rng.uniform(*lo_hi) for _ in range(n)] for k in sorted(dirs)}


def leak_gain_db(lufs_guitar, lufs_backing, leak_db):
    """The backing's gain so it sits `leak_db` below the guitar (part C's `mix_gains_db` rule,
    the backing's read capped at 40 dB below the guitar)."""
    lb = max(lufs_backing, lufs_guitar - 40.0)
    return lufs_guitar - leak_db - lb


def training_stem(ref, backing, leak_db, lufs):
    """a': the amp track plus its own backing `leak_db` below it (LUFS over the whole clip)."""
    import numpy as np

    g = leak_gain_db(lufs(ref), lufs(backing), leak_db)
    return np.asarray(ref, np.float64) + np.asarray(backing, np.float64) * 10 ** (g / 20)


def derangement_avoid(keys, group_of, avoid, seed, max_tries=10_000):
    """{key: partner}: within each group a random permutation where no key gets a partner for which
    `avoid(key, partner)` holds (retried; SystemExit if impossible)."""
    rng = random.Random(seed)
    groups = {}
    for k in sorted(keys):
        groups.setdefault(group_of(k), []).append(k)
    out = {}
    for g in sorted(groups):
        ks = groups[g]
        for _ in range(max_tries):
            p = ks[:]
            rng.shuffle(p)
            if all(not avoid(a, b) for a, b in zip(ks, p)):
                out.update(zip(ks, p))
                break
        else:
            raise SystemExit(f"no admissible shuffle in group {g!r}")
    return out


def top(logpi, mu):
    import numpy as np

    return np.asarray(mu, np.float64)[int(np.argmax(logpi))]


def movement(ox, oy, cm, swm, km):
    """One seed's answer movement between two inputs. o = (logpi [K], mu [K, n], ls [K, n],
    swl [n_sw], [cat logits]); masks over the continuous, switch and mic dims.
    -> (mean |delta top mean| over cm, switch agreement, mic agreement)."""
    import numpy as np

    cm, swm, km = (np.asarray(m, bool) for m in (cm, swm, km))
    d = float(np.abs(top(ox[0], ox[1]) - top(oy[0], oy[1]))[cm].mean())
    sx, sy = np.asarray(ox[3]) > 0, np.asarray(oy[3]) > 0
    sw = float((sx == sy)[swm].mean()) if swm.any() else math.nan
    mx = np.array([int(np.argmax(z)) for z in ox[4]])
    my = np.array([int(np.argmax(z)) for z in oy[4]])
    mic = float((mx == my)[km].mean()) if km.any() else math.nan
    return d, sw, mic


def mixture_logp(o, theta, cm):
    """log p(theta) under the seed's mixture over the masked continuous dims, per dim (nats)."""
    import numpy as np

    logpi, mu, ls = (np.asarray(v, np.float64) for v in o[:3])
    cm = np.asarray(cm, bool)
    z = (np.asarray(theta, np.float64)[None] - mu) / np.exp(ls)
    lp = ((-0.5 * z ** 2 - ls - 0.5 * math.log(2 * math.pi)) * cm[None]).sum(-1)
    a = logpi + lp
    m = a.max()
    return float((m + math.log(np.exp(a - m).sum())) / max(1, cm.sum()))


def likelihood_shift(ox, oy, cm):
    """log p_x(theta_x | x) - log p_x(theta_y | x): how unlikely y's answer looks to the model on x."""
    return mixture_logp(ox, top(ox[0], ox[1]), cm) - mixture_logp(ox, top(oy[0], oy[1]), cm)


def top_error(o, c, cm):
    """One seed's continuous error against a label: mean |top mean - theta| over the label's mask."""
    import numpy as np

    cm = np.asarray(cm, bool)
    return float(np.abs(top(o[0], o[1]) - np.asarray(c))[cm].mean())


def band_weighted(rows):
    """rows: (band, part, value). Part means, then band means, then the mean of bands.
    -> (mean, {band: mean})."""
    parts = {}
    for b, p, v in rows:
        parts.setdefault((b, p), []).append(v)
    bands = {}
    for (b, _), vs in parts.items():
        bands.setdefault(b, []).append(sum(vs) / len(vs))
    bm = {b: sum(v) / len(v) for b, v in bands.items()}
    return (sum(bm.values()) / len(bm) if bm else math.nan), bm


def bootstrap(rows, n=BOOT_N, seed=BOOT_SEED):
    """Band-weighted mean with a 90% band-bootstrap interval (bands resampled with replacement)."""
    m, bm = band_weighted(rows)
    bands = sorted(bm)
    if len(bands) < 2:
        return {"mean": m, "lo90": None, "hi90": None, "bands": len(bands)}
    rng = random.Random(seed)
    vals = sorted(sum(bm[rng.choice(bands)] for _ in bands) / len(bands) for _ in range(n))
    return {"mean": m, "lo90": vals[int(0.05 * n)], "hi90": vals[int(0.95 * n) - 1], "bands": len(bands),
            "bands_positive": sum(v > 0 for v in bm.values())}


def t_interval(rows):
    """Band-weighted mean with a 90% band-clustered t interval (bands - 1 df)."""
    from learn import pretrain_set as PS

    _, bm = band_weighted(rows)
    by = {b: [v] for b, v in bm.items()}
    m, lo, hi, n = PS.band_t_interval(by) if by else (math.nan, None, None, 0)
    return {"mean": m, "lo90": lo if n > 1 else None, "hi90": hi if n > 1 else None, "bands": n,
            "bands_positive": sum(v > 0 for v in bm.values())}


def above_zero(s):
    return s is not None and s.get("lo90") is not None and s["lo90"] > 0


def gate1(f_rows, audit_cost):
    """The declared gate: the stem matters if any of d(a', b) - null or d(a, b) - null on stage F
    (all bands or the unseen bands), or the audit cost (iii) - (i), has an interval entirely above 0.
    f_rows: {contrast: {row: interval}}. -> (decision, [reasons])."""
    why = []
    for c in ("d(a',b)-null", "d(a,b)-null"):
        for r in ("all", "unseen_by_part_c"):
            if above_zero(f_rows.get(c, {}).get(r)):
                why.append(f"{c} on {r}")
    if above_zero(audit_cost):
        why.append("audit (iii)-(i)")
    return ("STEM" if why else "MIX-ONLY"), why


# --- shared model plumbing ---------------------------------------------------------------------------

def load_nets():
    import torch

    from learn import direct_existing as DE
    from learn import pretrain_set as PS

    torch.set_num_threads(THREADS)
    stored = _load(DE_OUT / "predictions.json")
    nets = []
    for p in DE.model_paths():
        if DE.sha256(p) != stored["models"][p.name]:
            raise SystemExit(f"{p.name}: hash differs from direct-existing's")
        net = PS.build_net()
        net.load_state_dict(torch.load(p, map_location="cpu"))
        nets.append(net.eval())
    return nets


def run_nets(nets, X, C, batch=128):
    """-> per seed, per row: (logpi, mu, ls, swl, [cat logits]) as numpy."""
    import numpy as np
    import torch

    outs = [[] for _ in nets]
    with torch.no_grad():
        for j in range(0, len(X), batch):
            x = torch.tensor(np.asarray(X[j:j + batch], np.float32))
            c = torch.tensor(np.asarray(C[j:j + batch], np.float32))
            for k, net in enumerate(nets):
                lp, mu, ls, sw, cat = net(x, c)
                for n in range(len(x)):
                    outs[k].append((lp[n].numpy(), mu[n].numpy(), ls[n].numpy(), sw[n].numpy(),
                                    [z[n].numpy() for z in cat]))
    return outs


def feat(stem_db, mix_db, half):
    """Normalised, half-A-masked input from dB mels (already quantised)."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_model as SM

    return PS.mask_half_a(SM.norm_feat(np.stack([stem_db, mix_db]))[None], [half == "A"])[0]


def qmel(y):
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    q = PS.quant(SA.logmel(y))
    return PS.dequant(q), float((q == 0).mean())


def masks(amp, cls):
    """(continuous, switch, mic) masks of the amp's labelled dims (`knob_ceiling.space` at the
    class's S; it equals part C's label keys per amp and class, checked by hand 2026-10-19)."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import knob_ceiling as K
    from learn import song_model as SM

    _, S = A.L.menu_S()[amp][cls]
    names = {d.name for d in K.space(amp, S)}
    return (np.array([n in names for n in SM.CONT]), np.array([n in names for n in SM.SW]),
            np.array([n in names for n in SM.CAT]))


# --- separation (msst-venv for Mega-53, demucs-venv for htdemucs) -------------------------------------

def audit_rows():
    from learn import arm_a_mega53 as A
    from learn import pretrain_set as PS

    F = set(A.F_POOL)
    rows = sorted((r for r in PS.all_rows().values() if r.get("audit") and r["band"] not in F), key=lambda r: r["i"])
    if len(rows) != 164 or any(r["mix"].get("mastered") for r in rows):
        raise SystemExit(f"{len(rows)} non-stage-F audit rows (plan: 164, unmastered)")
    return rows


def audit_audio(r):
    """(guitar render, backing at the mix's gain, backing at the stem's gain, overall gain dB)."""
    import soundfile as sf

    from learn import pretrain_set as PS

    y, _ = sf.read(str(PS.example_path(r["i"]).with_suffix(".flac")), dtype="float64")
    y = y / 0.99 * r["peak"]
    b, _ = PS.load_backing_audio(r["section"], "v" if r["mix"]["vocals"] else "n")
    gb, gl, ga = r["mix"]["gains_db"]
    return y, b * 10 ** (gb / 20), b * 10 ** (gl / 20), ga


def stem_path(sep, kind, key):
    return OUT / "stems" / sep / kind / f"{key}.npy"


def separator(sep):
    if sep == "mega53":
        from learn import separator_screen as SCR

        s = SCR.MsstSeparator(prune=True)
        s.config.inference.chunk_size = FAST_CHUNK
        s.config.inference.num_overlap = FAST_OVERLAP
        return s
    from learn import separator_screen as SCR

    return SCR.htdemucs()


def cmd_separate(args):
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import confirm_run as CR
    from learn import pretrain_set as PS

    if not PS.disk_ok(guard=20.0):
        raise SystemExit("free disk below 20 GB")
    if args.sep not in ("mega53", "htdemucs"):
        raise SystemExit("`separate` is gate 1's (mega53, htdemucs)")
    sep = separator(args.sep)
    jobs = [("audit", str(r["i"]), r) for r in audit_rows()]
    if args.sep == "mega53":
        jobs += [("stagef", s, None) for s in A.pool_slugs()]
    t0, n = time.time(), 0
    for kind, key, r in jobs:
        p = stem_path(args.sep, kind, key)
        if p.exists():
            continue
        if kind == "audit":
            y, bm, _, _ = audit_audio(r)
            x = y + bm
        else:
            x = CR.mono(A.f_part(key)["crop"] / "mix.wav")
        s = np.asarray(sep(x), np.float32)
        if len(s) != len(x) or not np.isfinite(s).all():
            raise SystemExit(f"{kind} {key}: bad stem")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p.with_suffix(".tmp.npy"), s)
        p.with_suffix(".tmp.npy").replace(p)
        n += 1
        if n % 10 == 0:
            print(f"{args.sep}: {n} done, {(time.time() - t0) / n:.1f} s each", flush=True)
    info = sep.info() if hasattr(sep, "info") else {}
    info.pop("pip_freeze", None)
    _save(OUT / "stems" / args.sep / "run.json", {"separator": args.sep, "info": info, "jobs": len(jobs),
                                                    "fast": args.sep == "mega53", "chunk_size": FAST_CHUNK if args.sep == "mega53" else None,
                                                    "num_overlap": FAST_OVERLAP if args.sep == "mega53" else None,
                                                    "seconds": round(time.time() - t0, 1), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"SEPARATE {args.sep}: {len(jobs)} stems ({n} new) in {time.time() - t0:.0f} s")


# --- 1a and the stage F reliance rows ----------------------------------------------------------------

STEM_CONDS = ("a", "b", "c", "c_f", "m") + tuple(f"a'{j}" for j in range(N_LEAK))


def stage_f_inputs():
    """Per part: the stored mix crop (hash-checked), stems b and c, the amp track, the backing,
    c_f, gain; and the direction list."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import confirm_run as CR
    from learn import direct_existing as DE
    from learn import song_aug as SA

    stored = _load(DE_OUT / "predictions.json")
    parts = {}
    for slug in A.pool_slugs():
        mix, stem_b, h = DE.f_inputs(slug, "htdemucs")
        if h != stored["inputs"][slug]:
            raise SystemExit(f"{slug}: htdemucs inputs differ from the stored run")
        _, stem_c, _ = DE.f_inputs(slug, "mega53")
        crop = A.f_part(slug)["crop"]
        ref = CR.mono(crop / "reference.wav")
        back = mix - ref
        bwav = CR.mono(crop / "backing.wav")
        dev = float(np.max(np.abs(back - bwav)))
        cf = np.load(stem_path("mega53", "stagef", slug)).astype(np.float64)
        parts[slug] = {"mix": mix, "b": stem_b, "c": stem_c, "a": ref, "back": back, "c_f": cf,
                       "backing_dev": dev, "gain_db": DE.inference_gain_db(mix, stored["target_mix_lufs"]),
                       "lufs_ref": SA.lufs(ref), "lufs_back": SA.lufs(back)}
        if dev > BACKING_TOL:
            raise SystemExit(f"{slug}: mix - reference differs from backing.wav by {dev:.2e}")
    return parts, stored


def half_input(stem, mix, half, gain_stem_db, gain_mix_db):
    """(stem dB mel, mix dB mel, stem LUFS, mix LUFS, stem floor share) of one half."""
    from learn import direct_existing as DE
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    sl = PS.half_slices()[half]
    s = DE.mono(stem)[sl] * 10 ** (gain_stem_db / 20)
    m = DE.mono(mix)[sl] * 10 ** (gain_mix_db / 20)
    sd, fl = qmel(s)
    md, _ = qmel(m)
    return sd, md, SA.lufs(s), SA.lufs(m), fl


def cmd_move(args):
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import direct_existing as DE
    from learn import song_model as SM
    from learn import song_aug as SA

    nets = load_nets()
    parts, stored = stage_f_inputs()
    dirs = A.stage_dirs("F")
    keys = [f"{s}|{a}|{sh}" for s, a, sh, _ in dirs]
    leaks = leak_draws(keys)
    slugs = sorted(parts)
    band_of = {s: A.f_part(s)["band"] for s in slugs}
    sh_stem = derangement_avoid(slugs, lambda s: 0, lambda x, y: band_of[x] == band_of[y], SHUFFLE_SEED)
    sh_mix = derangement_avoid(slugs, lambda s: 0, lambda x, y: band_of[x] == band_of[y], SHUFFLE_SEED + 1)
    # per (slug, half): the mels of every stem and the mix, computed once
    X, C, who, floor, lufs_tab = [], [], [], {}, {}
    for slug, amp, search, held in dirs:
        p = parts[slug]
        k = f"{slug}|{amp}|{search}"
        g = p["gain_db"]
        cls = A.f_part(slug)["gain_class"]
        stems = {"a": p["a"], "b": p["b"], "c": p["c"], "c_f": p["c_f"], "m": p["mix"]}
        for j, ld in enumerate(leaks[k]):
            stems[f"a'{j}"] = training_stem(p["a"], p["back"], ld, SA.lufs)
        base = half_input(p["b"], p["mix"], search, g, g)
        lb_s, lb_m = base[2], base[3]
        for name, st in stems.items():
            sd, md, ls, lm, fl = half_input(st, p["mix"], search, g, g)
            floor[(k, name)] = fl
            lufs_tab[(k, name)] = ls
            for conv, lu in (("own", [ls, lm]), ("held", [lb_s, lm])):
                X.append(feat(sd, md, search))
                C.append(SM.cond_vec(amp, cls, lu))
                who.append((k, name, conv))
        # z: stem zeroed (LUFS held at b's); mix zeroed (b's stem, mix LUFS held)
        sd, md = base[0], base[1]
        x = feat(sd, md, search)
        xz = x.copy()
        xz[0] = 0
        X.append(xz), C.append(SM.cond_vec(amp, cls, [lb_s, lb_m])), who.append((k, "z", "held"))
        xm = x.copy()
        xm[1] = 0
        X.append(xm), C.append(SM.cond_vec(amp, cls, [lb_s, lb_m])), who.append((k, "mix0", "held"))
        # stem shuffled across parts (another band's b stem at its own gain); mix shuffled likewise
        q = parts[sh_stem[slug]]
        sd2, _, ls2, _, _ = half_input(q["b"], q["mix"], search, q["gain_db"], q["gain_db"])
        for conv, lu in (("own", [ls2, lb_m]), ("held", [lb_s, lb_m])):
            X.append(feat(sd2, md, search)), C.append(SM.cond_vec(amp, cls, lu)), who.append((k, "stem_shuf", conv))
        q = parts[sh_mix[slug]]
        _, md2, _, lm2, _ = half_input(q["b"], q["mix"], search, q["gain_db"], q["gain_db"])
        for conv, lu in (("own", [lb_s, lm2]), ("held", [lb_s, lb_m])):
            X.append(feat(sd, md2, search)), C.append(SM.cond_vec(amp, cls, lu)), who.append((k, "mix_shuf", conv))
    outs = run_nets(nets, X, C)
    O = {w: [outs[s][n] for s in range(len(nets))] for n, w in enumerate(who)}
    # reproduce the stored run (b, own LUFS) through the ensemble
    repro = 0.0
    for k in keys:
        _, _, _, diag = DE.ensemble([(o[0], o[1], o[3], o[4]) for o in O[(k, "b", "own")]])
        sd_ = stored["predictions"][k]["diag"]
        if diag["seed"] != sd_["seed"] or diag["component"] != sd_["component"]:
            raise SystemExit(f"{k}: ensemble choice differs from the stored run")
        repro = max(repro, abs(diag["pooled_weight"] - sd_["pooled_weight"]))
    if repro > REPRO_TOL:
        raise SystemExit(f"stored run not reproduced: pooled weight off by {repro:.2e}")
    unseen = set(stored["unseen_by_part_c"])
    per_dir = {}
    for slug, amp, search, held in dirs:
        k = f"{slug}|{amp}|{search}"
        cm, swm, km = masks(amp, A.f_part(slug)["gain_class"])

        def mv(x, y, conv="own", kk=k, cm=cm, swm=swm, km=km):
            ox, oy = O[(kk, x, conv if (kk, x, conv) in O else "held")], O[(kk, y, conv if (kk, y, conv) in O else "held")]
            r = [movement(ox[s], oy[s], cm, swm, km) + (likelihood_shift(ox[s], oy[s], cm),) for s in range(len(ox))]
            return [float(np.nanmean([v[i] for v in r])) for i in range(4)]

        rec = {"slug": slug, "band": band_of[slug], "amp": amp, "search": search, "musdb": is_musdb(slug),
               "unseen": band_of[slug] in unseen, "leaks_db": leaks[k],
               "floor": {n: floor[(k, n)] for n in STEM_CONDS}, "lufs": {n: lufs_tab[(k, n)] for n in STEM_CONDS}}
        for conv in ("own", "held"):
            m = {}
            ap = [f"a'{j}" for j in range(N_LEAK)]
            pairs = [(ap[i], ap[j]) for i in range(N_LEAK) for j in range(N_LEAK) if i != j]
            null = np.mean([mv(x, y, conv) for x, y in pairs], axis=0)
            m["null"] = null.tolist()
            for y in ("b", "c", "c_f", "z", "m", "stem_shuf"):
                m[f"a'|{y}"] = np.mean([mv(x, y, conv) for x in ap], axis=0).tolist()
            for x, y in (("a", "b"), ("a", "c"), ("a", "c_f"), ("b", "c"), ("c", "c_f"), ("b", "z"), ("b", "m"),
                         ("b", "mix0"), ("b", "mix_shuf"), ("b", "stem_shuf"), ("a", "z")):
                m[f"{x}|{y}"] = mv(x, y, conv)
            m["a|a'"] = np.mean([mv("a", y, conv) for y in ap], axis=0).tolist()
            rec[conv] = m
        per_dir[k] = rec
    # the readout
    rows_def = {"all": lambda r: True, "unseen_by_part_c": lambda r: r["unseen"], "no_musdb": lambda r: not r["musdb"]}
    contrasts = {
        "d(a',b)-null": lambda m: m["a'|b"][0] - m["null"][0],
        "d(a,b)-null": lambda m: m["a|b"][0] - m["null"][0],
        "d(a',c)-null": lambda m: m["a'|c"][0] - m["null"][0],
        "d(a',c_f)-null": lambda m: m["a'|c_f"][0] - m["null"][0],
        "d(a,c)-null": lambda m: m["a|c"][0] - m["null"][0],
        "dl(a',b)-null": lambda m: m["a'|b"][3] - m["null"][3],
        "dl(a,b)-null": lambda m: m["a|b"][3] - m["null"][3],
    }
    levels = {f"{x}|{y}": (lambda m, xy=f"{x}|{y}": m[xy]) for x, y in (
        ("a'", "b"), ("a'", "c"), ("a'", "c_f"), ("a", "b"), ("a", "c"), ("a", "c_f"), ("a", "a'"), ("b", "c"),
        ("c", "c_f"), ("b", "z"), ("b", "m"), ("b", "mix0"), ("b", "mix_shuf"), ("b", "stem_shuf"), ("a", "z"),
        ("a'", "z"), ("a'", "m"), ("a'", "stem_shuf"))}
    levels["null"] = lambda m: m["null"]
    rep = {"plan": "docs/direct-model-stems-plan.md 1a",
           "c_f": "Mega-53 fast (one 10-s chunk, overlap 1) on the crop alone; 1c not run, so not 'the setting 1c picks'",
           "decision_rule": "own stem LUFS decides, held reported; audit (iii)-(i) on the band t interval, bootstrap reported",
           "directions": len(per_dir), "repro_pooled_weight_max_dev": repro,
           "backing_dev_max": max(p["backing_dev"] for p in parts.values()), "shuffle_stem": sh_stem, "shuffle_mix": sh_mix,
           "contrasts": {}, "levels": {}, "floor_share_median": {}, "lufs_median": {}}
    for conv in ("own", "held"):
        rep["contrasts"][conv] = {c: {rn: bootstrap([(r["band"], r["slug"], f(r[conv])) for r in per_dir.values() if rf(r)])
                                      for rn, rf in rows_def.items()} for c, f in contrasts.items()}
        rep["levels"][conv] = {c: {nm: band_weighted([(r["band"], r["slug"], f(r[conv])[i]) for r in per_dir.values()
                                                       if not math.isnan(f(r[conv])[i])])[0]
                                   for i, nm in enumerate(("move", "switch_agree", "mic_agree", "dloglik"))}
                               for c, f in levels.items()}
    for n in STEM_CONDS:
        rep["floor_share_median"][n] = float(np.median([r["floor"][n] for r in per_dir.values()]))
        rep["lufs_median"][n] = float(np.median([r["lufs"][n] for r in per_dir.values()]))
    # the audit cost
    rep["audit"] = audit_cost(nets)
    dec, why = gate1(rep["contrasts"]["own"], rep["audit"]["contrasts"]["own"]["(iii)-(i)"])
    rep["gate1"] = {"decision": dec, "reasons": why, "convention": "own stem LUFS (as at inference)"}
    dec_h, why_h = gate1(rep["contrasts"]["held"], rep["audit"]["contrasts"]["held"]["(iii)-(i)"])
    rep["gate1_held_lufs"] = {"decision": dec_h, "reasons": why_h}
    rep["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(OUT / "move.json", rep)
    _save(OUT / "move-directions.json", per_dir)
    for conv in ("own", "held"):
        print(f"[{conv} stem LUFS]")
        for c, v in rep["contrasts"][conv].items():
            print(f"  {c:16s}", "  ".join(f"{rn}: {fmt(s)}" for rn, s in v.items()))
        for c, v in rep["levels"][conv].items():
            print(f"  level {c:12s} move {v['move']:.4f} switch {v['switch_agree']:.3f} mic {v['mic_agree']:.3f} "
                  f"dloglik {v['dloglik']:+.3f}")
        print("  audit E", {k: round(v, 4) for k, v in rep["audit"]["E"][conv].items()})
        for c, s in rep["audit"]["contrasts"][conv].items():
            print(f"  audit {c:12s} {fmt(s)}")
    print("floor share", rep["floor_share_median"])
    print(f"GATE1 {dec}", why, "| held-LUFS reading:", dec_h, why_h)


def fmt(s):
    if not s or s.get("mean") is None or (isinstance(s["mean"], float) and math.isnan(s["mean"])):
        return "n/a"
    lo, hi = s.get("lo90"), s.get("hi90")
    return f"{s['mean']:+.4f}" + ("" if lo is None else f" [{lo:+.4f}, {hi:+.4f}]") + f" ({s['bands']}b)"


def audit_cost(nets):
    """E of D_existing on the 164 non-stage-F audit examples with the true mix and four stems."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import pretrain_set as PS
    from learn import song_model as SM

    rows = audit_rows()
    X, C, who, Y, parity = [], [], [], {}, []
    for r in rows:
        y, bm, bl, ga = audit_audio(r)
        mix = y + bm
        stems = {"(i)": y + bl, "(ii)": y, "(iii)": np.load(stem_path("mega53", "audit", r["i"])).astype(np.float64),
                 "(iv)": np.load(stem_path("htdemucs", "audit", r["i"])).astype(np.float64)}
        Y[r["i"]] = SM.encode(r["label"])
        d = np.load(PS.example_path(r["i"]))
        for h in "AB":
            ins = {n: half_input(s, mix, h, ga, ga) for n, s in stems.items()}
            stored_s = PS.dequant(d[f"s{h}"])
            keep = np.ones(stored_s.shape, bool)
            if h == "A":
                keep[:, :PS.MASK_A_FRAMES] = False
            parity.append(float(np.mean(np.abs(ins["(i)"][0] - stored_s)[keep] <= PS.Q_STEP_DB + 1e-6)))
            held = ins["(i)"][2]
            for n, (sd, md, ls, lm, _) in ins.items():
                for conv, lu in (("own", [ls, lm]), ("held", [held, lm])):
                    X.append(feat(sd, md, h)), C.append(SM.cond_vec(r["amp"], r["base"], lu)), who.append((r["i"], n, conv))
    if min(parity) < DE.PARITY_CELL_SHARE:
        raise SystemExit(f"audit parity: worst share within one step {min(parity):.4f}")
    outs = run_nets(nets, X, C)
    E = {}
    for n_, (i, n, conv) in enumerate(who):
        c, cm = Y[i][0], Y[i][1]
        e = float(np.mean([top_error(outs[s][n_], c, cm) for s in range(len(nets))]))
        E.setdefault((conv, n, i), []).append(e)
    band = {r["i"]: r["band"] for r in rows}
    out = {"examples": len(rows), "bands": sorted(set(band.values())), "parity_worst_share": min(parity),
           "E": {}, "contrasts": {}}
    for conv in ("own", "held"):
        per = {n: {i: float(np.mean(E[(conv, n, i)])) for i in band} for n in ("(i)", "(ii)", "(iii)", "(iv)")}
        out["E"][conv] = {n: t_interval([(band[i], str(i), v) for i, v in per[n].items()])["mean"] for n in per}
        out["contrasts"][conv] = {f"{a}-{b}": t_interval([(band[i], str(i), per[a][i] - per[b][i]) for i in band])
                                  for a, b in (("(iii)", "(i)"), ("(iv)", "(i)"), ("(ii)", "(i)"), ("(iii)", "(iv)"))}
        out["contrasts"][conv]["(iii)-(i) bootstrap"] = bootstrap([(band[i], str(i), per["(iii)"][i] - per["(i)"][i]) for i in band])
    return out


# --- 1b: V_dev ---------------------------------------------------------------------------------------

def vdev_rows():
    from learn import arm_a_mega53 as A
    from learn import pretrain_set as PS

    F = set(A.F_POOL)
    rows = sorted((r for r in PS.all_rows().values() if r["split"] == "val" and r["band"] not in F), key=lambda r: r["i"])
    if len(rows) != 1720:
        raise SystemExit(f"V_dev has {len(rows)} examples, not the plan's 1,720")
    return rows


def cmd_reliance(args):
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_model as SM

    nets = load_nets()
    rows = vdev_rows()
    by_i = {r["i"]: r for r in rows}
    part = derangement_avoid([r["i"] for r in rows], lambda i: (by_i[i]["amp"], by_i[i]["base"]),
                             lambda a, b: by_i[a]["section"] == by_i[b]["section"], SHUFFLE_SEED)
    conds = ("stored", "stem0", "stem_shuf_own", "stem_shuf_held", "mix0", "mix_shuf_own", "mix_shuf_held",
             "stem=mix_own", "stem=mix_held", "stem=guitar_own", "stem=guitar_held", "both0",
             "guitar+mix0", "guitar+mix_shuf")     # the last two: post hoc, the clean-target-only reading
    E = {c: {} for c in conds}
    cache = {}

    def load(i):
        if i not in cache:
            cache[i] = np.load(PS.example_path(i))
        return cache[i]

    for j0 in range(0, len(rows), 200):
        X, C, who = [], [], []
        for r in rows[j0:j0 + 200]:
            d, q = load(r["i"]), load(part[r["i"]])
            rq = by_i[part[r["i"]]]
            for h in "AB":
                st, mx = PS.dequant(d[f"s{h}"]), PS.dequant(d[f"m{h}"])
                ls, lm = r["mix"][f"lufs_s{h}"], r["mix"][f"lufs_m{h}"]
                st2, mx2 = PS.dequant(q[f"s{h}"]), PS.dequant(q[f"m{h}"])
                ls2, lm2 = rq["mix"][f"lufs_s{h}"], rq["mix"][f"lufs_m{h}"]
                ga = r["mix"]["gains_db"][2]
                g = PS.dequant(d[f"g{h}"]) + ga
                lg = r[f"lufs_{h}"] + ga
                x = feat(st, mx, h)
                variants = {"stored": (x, [ls, lm]), "stem_shuf_own": (feat(st2, mx, h), [ls2, lm]),
                            "stem_shuf_held": (feat(st2, mx, h), [ls, lm]), "mix_shuf_own": (feat(st, mx2, h), [ls, lm2]),
                            "mix_shuf_held": (feat(st, mx2, h), [ls, lm]), "stem=mix_own": (feat(mx, mx, h), [lm, lm]),
                            "stem=mix_held": (feat(mx, mx, h), [ls, lm]), "stem=guitar_own": (feat(g, mx, h), [lg, lm]),
                            "stem=guitar_held": (feat(g, mx, h), [ls, lm])}
                x0 = x.copy()
                x0[0] = 0
                variants["stem0"] = (x0, [ls, lm])
                x1 = x.copy()
                x1[1] = 0
                variants["mix0"] = (x1, [ls, lm])
                x2 = x.copy()
                x2[:] = 0
                variants["both0"] = (x2, [ls, lm])
                xg = feat(g, mx, h)
                xg[1] = 0
                variants["guitar+mix0"] = (xg, [lg, lm])
                variants["guitar+mix_shuf"] = (feat(g, mx2, h), [lg, lm2])
                for c, (xx, lu) in variants.items():
                    X.append(xx), C.append(SM.cond_vec(r["amp"], r["base"], lu)), who.append((r["i"], c))
        outs = run_nets(nets, X, C)
        for n_, (i, c) in enumerate(who):
            y = SM.encode(by_i[i]["label"])
            e = float(np.mean([top_error(outs[s][n_], y[0], y[1]) for s in range(len(nets))]))
            E[c].setdefault(i, []).append(e)
        cache.clear()
        print(f"reliance: {min(j0 + 200, len(rows))}/{len(rows)}", flush=True)
    per = {c: {i: float(np.mean(v)) for i, v in E[c].items()} for c in conds}
    band = {r["i"]: r["band"] for r in rows}
    rep = {"plan": "docs/direct-model-stems-plan.md 1b", "examples": len(rows), "bands": sorted(set(band.values())),
           "E": {c: t_interval([(band[i], str(i), v) for i, v in per[c].items()])["mean"] for c in conds},
           "dE": {c: t_interval([(band[i], str(i), per[c][i] - per["stored"][i]) for i in band]) for c in conds if c != "stored"},
           "per_band_dE": {}}
    for c in conds[1:]:
        rep["per_band_dE"][c] = band_weighted([(band[i], str(i), per[c][i] - per["stored"][i]) for i in band])[1]
    # with a clean guitar stem, what does the mix add? (post hoc, the clean-target-only reading)
    rep["clean_target"] = {f"{a} - {b}": t_interval([(band[i], str(i), per[a][i] - per[b][i]) for i in band])
                           for a, b in (("guitar+mix0", "stem=guitar_own"), ("guitar+mix_shuf", "stem=guitar_own"))}
    _save(OUT / "reliance-per-example.json", {"band": {str(i): b for i, b in band.items()},
                                               "E": {c: {str(i): v for i, v in per[c].items()} for c in conds}})
    for a, b, name in (("stem0", "mix0", "zeroed"), ("stem_shuf_held", "mix_shuf_held", "shuffled_held"),
                       ("stem_shuf_own", "mix_shuf_own", "shuffled_own")):
        ds, dm = rep["dE"][a]["mean"], rep["dE"][b]["mean"]
        rep[f"stem_share_{name}"] = ds / (ds + dm) if (ds + dm) else None
    mo = _load(OUT / "move.json")
    if mo:
        rep["stage_f_movement"] = {c: mo["levels"][conv][c] for conv in ("own", "held")
                                   for c in ("b|z", "b|m", "b|mix0", "b|mix_shuf", "b|stem_shuf", "null")}
        rep["stage_f_movement_by_conv"] = {conv: {c: mo["levels"][conv][c] for c in
                                                  ("null", "b|z", "b|m", "b|mix0", "b|mix_shuf", "b|stem_shuf")}
                                           for conv in ("own", "held")}
        rep.pop("stage_f_movement")
    rep["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(OUT / "reliance.json", rep)
    print("E", {c: round(v, 4) for c, v in rep["E"].items()})
    for c, s in rep["dE"].items():
        print(f"  dE {c:18s} {fmt(s)}")
    for c, s_ in rep["clean_target"].items():
        print(f"  clean target {c:34s} {fmt(s_)}")
    print("stem share", {k: rep[k] for k in rep if k.startswith("stem_share")})
    if mo:
        print(json.dumps(rep["stage_f_movement_by_conv"], indent=1))


def cmd_audit_mix(_args):
    """Post hoc (the audit's suggestion): on the 164 audit examples, what the mix adds behind each
    stem. E with the mix present against the mix channel zeroed (mix LUFS held), own stem LUFS."""
    import numpy as np

    from learn import song_model as SM

    nets = load_nets()
    rows = audit_rows()
    X, C, who, Y = [], [], [], {}
    for r in rows:
        y, bm, bl, ga = audit_audio(r)
        mix = y + bm
        stems = {"(i)": y + bl, "(ii)": y, "(iii)": np.load(stem_path("mega53", "audit", r["i"])).astype(np.float64),
                 "(iv)": np.load(stem_path("htdemucs", "audit", r["i"])).astype(np.float64)}
        Y[r["i"]] = SM.encode(r["label"])
        for h in "AB":
            for n, st in stems.items():
                sd, md, ls, lm, _ = half_input(st, mix, h, ga, ga)
                x = feat(sd, md, h)
                x0 = x.copy()
                x0[1] = 0
                for m, xx in (("mix", x), ("mix0", x0)):
                    X.append(xx), C.append(SM.cond_vec(r["amp"], r["base"], [ls, lm])), who.append((r["i"], n, m))
    outs = run_nets(nets, X, C)
    E = {}
    for k, (i, n, m) in enumerate(who):
        e = float(np.mean([top_error(outs[s][k], Y[i][0], Y[i][1]) for s in range(len(nets))]))
        E.setdefault((n, m), {}).setdefault(i, []).append(e)
    per = {key: {i: float(np.mean(v)) for i, v in d.items()} for key, d in E.items()}
    band = {r["i"]: r["band"] for r in rows}
    rep = {"post_hoc": True, "examples": len(rows),
           "E": {f"{n} {m}": t_interval([(band[i], str(i), v) for i, v in per[(n, m)].items()])["mean"] for n, m in per},
           "mix0_minus_mix": {n: t_interval([(band[i], str(i), per[(n, "mix0")][i] - per[(n, "mix")][i]) for i in band])
                              for n in ("(i)", "(ii)", "(iii)", "(iv)")},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(OUT / "audit-mix.json", rep)
    print("E", {k: round(v, 4) for k, v in rep["E"].items()})
    for n, st in rep["mix0_minus_mix"].items():
        print(f"  mix zeroed - mix, stem {n:6s} {fmt(st)}")


# =====================================================================================================
# Step 1c, the pilot build and the pilot (plan step 2, as amendment 1 has it)
# =====================================================================================================

ROOT = HOME / "learn/direct-stems"
SEPCHECK_REPRO_SEED = 20261081        # 1c: the fast stems re-separated on MPS (set here; the plan gave none)
SEPCHECK_REPRO_N = 5
SEPCHECK_REPRO_DB = 60.0              # the plan's MPS-against-CPU check read 81 dB
PILOT_SEED = 20261073                 # the pilot's 5k, stratified by band and amp
AUG_SEED = 20261074                   # SeedSequence([AUG_SEED, i, epoch])
MASTER_SEED = 20261076                # mastering, p 0.5, seeded by index
MASTER_P = 0.5
TRAIN_SEEDS = (20261042, 20261043)
N_PILOT_TRAIN = 5_000
MAX_EPOCHS = 40
MATCH_SHARE = 0.99                    # a re-render: within one 0.5-dB step of the stored mels on 99% of cells
POOL_EXPECT = {"examples": 21_311, "train": 20_311, "early_stop": 1_000, "sections": 277, "bands": 9}
VSEP_EXPECT = {"examples": 1_720, "bands": 5}
KNOWN_ANSWER_BANDS = frozenset({"Chris Coltraine", "Rebecca Haviland", "The Apprehended"})   # clean_di.KNOWN_ANSWER
MUSDB_TRAIN = frozenset({"It Was My Fault For Waiting", "Femme", "Bannockburn"})          # locator_truth
MUSDB_TEST = frozenset({"Signs", "Ill Fate"})
MUSDB_ARTIST = frozenset({"The Long Wait"})
DISK_GUARD_GB = 31.0
DISK_GUARD_PILOT_GB = 26.0
DISK_OVERRIDE_NOTE = "user, 2026-10-20: pilot build only, stop below 26 GB"
FULL_BUILD_START_GB = 34.0
MEM_FREE_MIN_GB = 4.0
SWAP_GROWTH_MB = 256.0
EXIT_DISK, EXIT_MEMORY = 4, 5
QUEUE = 2                             # the stem stage's bounded render -> separation queue
RENDER_CAP = 3
ARMS = ("D0", "Dmix", "Dstem", "Dstem-noaug")
STEM_ARMS = ("Dstem", "Dstem-noaug")
# the augmentations (plan, "Augmentations"; amendment 1's order: failure, merge, drop-outs, darkening)
P_FAIL, P_MERGE, P_DROP, P_DARK = 0.05, 0.2, 0.3, 0.3
FAIL_DB = (-6.0, 0.0)
MERGE_DB = (-12.0, 0.0)
DROP_N = (1, 3)
DROP_S = (0.2, 1.0)
DROP_DB = (10.0, 40.0)
DARK_HZ = (3000.0, 8000.0)
DARK_DB = (0.0, 15.0)
FRAMES_PER_S = 100                    # song_aug: 48 kHz, hop 480
Q_FLOOR_DB = -112.0                   # pretrain_set.Q_LO_DB: the stored grid's floor


# --- pure: the pool, exclusions, tags -----------------------------------------------------------------

def musdb_tag(song, band):
    """'musdb_train' / 'musdb_test' / 'musdb_artist' or None: material a separator may have trained on."""
    if song in MUSDB_TRAIN:
        return "musdb_train"
    if song in MUSDB_TEST:
        return "musdb_test"
    if band in MUSDB_ARTIST:
        return "musdb_artist"
    return None


def check_example(r, sec, split, f_bands, ka_bands, refuse, held_bands=frozenset()):
    """Assert every exclusion on one example and its section (SystemExit naming what failed);
    `refuse(sec)` raises on held-out material (clean_di.refuse_held_out)."""
    why = []
    if r["band"] in f_bands:
        why.append("a stage F band")
    if r["band"] in ka_bands:
        why.append("a known-answer band")
    if r["band"] in held_bands:
        why.append("a held-out band")
    if sec is None:
        why.append("its section is not in part C's pool")
    else:
        path = str(sec.get("path", ""))
        if sec["split"] != split:
            why.append(f"section split {sec['split']!r}, not {split!r}")
        if sec["band"] != r["band"]:
            why.append("band differs from its section's")
        if sec.get("source") == "guitar-techs" or "guitar-techs" in path.lower():
            why.append("Guitar-TECHS")
        if "P3" in path:
            why.append("Guitar-TECHS P3")
        if sec.get("stage_f_session"):
            why.append("a stage F session")
        if split == "train" and bool(sec.get("early_stop")) != bool(r.get("early_stop")):
            why.append("early-stopping flag differs from its section's")
    if why:
        raise SystemExit(f"example {r['i']}: refused ({'; '.join(why)})")
    refuse(sec)


def pool_examples(rows, sections, f_bands, ka_bands=KNOWN_ANSWER_BANDS, refuse=lambda s: None,
                  held_bands=frozenset()):
    """The band-clean pool: part C's train and early-stopping examples outside stage F's and the
    known-answer bands, every other exclusion asserted. -> rows sorted by index."""
    out = []
    for r in rows:
        if r["split"] != "train" or r["band"] in f_bands or r["band"] in ka_bands:
            continue
        check_example(r, sections.get(r["section"]), "train", f_bands, ka_bands, refuse, held_bands)
        out.append(r)
    return sorted(out, key=lambda r: r["i"])


def vsep_examples(rows, sections, f_bands, ka_bands=KNOWN_ANSWER_BANDS, refuse=lambda s: None,
                  held_bands=frozenset()):
    """V_sep: part C's val examples outside stage F's bands (V_dev), exclusions asserted."""
    out = []
    for r in rows:
        if r["split"] != "val" or r["band"] in f_bands:
            continue
        check_example(r, sections.get(r["section"]), "val", f_bands, ka_bands, refuse, held_bands)
        out.append(r)
    return sorted(out, key=lambda r: r["i"])


def counts(rows):
    bands = {}
    for r in rows:
        bands[r["band"]] = bands.get(r["band"], 0) + 1
    return {"examples": len(rows), "train": sum(not r.get("early_stop") for r in rows),
            "early_stop": sum(bool(r.get("early_stop")) for r in rows),
            "sections": len({r["section"] for r in rows}), "bands": len(bands), "per_band": dict(sorted(bands.items()))}


def check_counts(c, expect, what):
    bad = {k: (c[k], v) for k, v in expect.items() if c[k] != v}
    if bad:
        raise SystemExit(f"{what}: recount differs from the plan's: {bad}")


def stratified_pick(rows, n, seed=PILOT_SEED):
    """n rows, stratified by (band, amp): proportional quotas by largest remainder, then a seeded
    sample within each stratum (strata in sorted order). -> rows sorted by index."""
    strata = {}
    for r in sorted(rows, key=lambda r: r["i"]):
        strata.setdefault((r["band"], r["amp"]), []).append(r)
    total = sum(len(v) for v in strata.values())
    if n > total:
        raise SystemExit(f"cannot pick {n} of {total}")
    q = {k: n * len(v) / total for k, v in strata.items()}
    base = {k: int(math.floor(v)) for k, v in q.items()}
    for k in sorted(q, key=lambda k: (-(q[k] - base[k]), k))[:n - sum(base.values())]:
        base[k] += 1
    rng = random.Random(seed)
    out = []
    for k in sorted(strata):
        out += rng.sample(strata[k], base[k])
    return sorted(out, key=lambda r: r["i"])


def split_parts(pool, vsep, n_pilot=N_PILOT_TRAIN, seed=PILOT_SEED):
    """{pilot: 5k stratified train + every early-stopping example, rest: the other train examples,
    vsep: V_sep}."""
    train = [r for r in pool if not r.get("early_stop")]
    pick = stratified_pick(train, n_pilot, seed)
    ids = {r["i"] for r in pick}
    pilot = sorted(pick + [r for r in pool if r.get("early_stop")], key=lambda r: r["i"])
    return {"pilot": pilot, "rest": [r for r in train if r["i"] not in ids], "vsep": list(vsep)}


# --- pure: features, guards ---------------------------------------------------------------------------

def match_share(a, b):
    """Share of uint8 mel cells within one 0.5-dB step."""
    import numpy as np

    return float(np.mean(np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)) <= 1))


def half_features(y, logmel=None, lufs=None):
    """({half: uint8 mel}, {half: LUFS}, floor share) of a 10-s signal. A silent stem (a separator
    that hears no guitar) reads -70 LUFS (`song_aug.lufs`) and sits at the grid's floor."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_aug as SA

    logmel = logmel or SA.logmel
    lufs = lufs or SA.lufs
    mels, lu = {}, {}
    for h, sl in PS.half_slices().items():
        mels[h] = PS.quant(logmel(np.asarray(y, np.float64)[sl]))
        lu[h] = float(lufs(np.asarray(y, np.float64)[sl]))
    floor = float(np.mean(np.concatenate([(m == 0).ravel() for m in mels.values()])))
    return mels, lu, floor


def master_draw(i):
    """(mastered, rng): the mastering draw of example i (seed 20261076, p 0.5); the rng goes on to
    `song_aug.compress`."""
    from learn import pretrain_set as PS

    rng = random.Random(PS.seed_int(MASTER_SEED, int(i)))
    return rng.random() < MASTER_P, rng


def snr_db(est, ref):
    import numpy as np

    est, ref = np.asarray(est, np.float64), np.asarray(ref, np.float64)
    return 10 * math.log10(float(np.sum(ref ** 2)) / max(float(np.sum((est - ref) ** 2)), 1e-30))


def sepcheck_rule(iv):
    """1c's declared rule on the paired SNR difference (fast - stored), iv = (mean, lo, hi, bands):
    fast if the interval reaches 0 or lies above it, else stored."""
    return "fast" if iv[2] >= 0 else "stored"


def disk_guard(part, guard_gb=None):
    """-> (guard GB, note). The 31 GB guard by default; the pilot build only (pilot, vsep) may
    run to 26 GB, and the override is logged with the user's note."""
    g = DISK_GUARD_GB if guard_gb is None else float(guard_gb)
    if g >= DISK_GUARD_GB:
        return g, None
    if part not in ("pilot", "vsep"):
        raise SystemExit(f"the {DISK_GUARD_GB:.0f} GB guard holds for --part {part} (amendment 1)")
    if g < DISK_GUARD_PILOT_GB:
        raise SystemExit(f"--disk-guard-gb {g} is below the user's {DISK_GUARD_PILOT_GB:.0f} GB")
    return g, DISK_OVERRIDE_NOTE


def rest_allowed(report, stage):
    """The rest of the build follows the pilot's rule only: PILOT STEM (both stages) or PILOT MIX (the
    mix stage only), from a real (not smoke) pilot-report. SystemExit otherwise."""
    if not report or report.get("smoke"):
        raise SystemExit("--part rest needs a real pilot-report (PILOT STEM, or PILOT MIX for the mix stage)")
    dec = report.get("decision")
    if dec == "STEM" or (dec == "MIX" and stage == "mix"):
        return dec
    raise SystemExit(f"the pilot read PILOT {dec}: --part rest --stage {stage} is not built")


def disk_start_ok(part, free_gb, guard):
    """A build may start: free disk at or above its guard, and the rest at 34 GB or more."""
    return free_gb >= guard and (part != "rest" or free_gb >= FULL_BUILD_START_GB)


def disk_stop(free_gb, guard):
    return free_gb < guard


def mem_stop(avail_gb, swap_growth_mb, min_free=MEM_FREE_MIN_GB, max_growth=SWAP_GROWTH_MB):
    """The memory guard: a reason to stop, or None."""
    if avail_gb is not None and avail_gb < min_free:
        return f"free memory {avail_gb:.1f} GB below {min_free:.0f} GB"
    if swap_growth_mb is not None and swap_growth_mb > max_growth:
        return f"swap grew by {swap_growth_mb:.0f} MB"
    return None


def avail_gb():
    """Free + inactive + speculative memory (vm_stat), GB; None if unreadable."""
    import subprocess

    try:
        s = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        page = int(re.search(r"page size of (\d+)", s).group(1))
        n = sum(int(re.search(rf"Pages {k}:\s+(\d+)", s).group(1)) for k in ("free", "inactive", "speculative"))
        return n * page / 1e9
    except Exception:
        return None


def swap_mb():
    from learn import separator_screen as SCR

    return SCR.swap_used_mb()


RENDER_SLOT_DIR = pathlib.Path.home() / "ndsp-presets" / "learn" / "render-slots"
_RENDER_SLOT = None                   # (fd, index): the slot this process holds until it exits


def try_render_slot(cap, slot_dir=None):
    """One pass over the slot files 0..cap-1, each an exclusive non-blocking `flock`. -> (fd, index) or None. The lock
    lives as long as the fd, so a process's slot is freed when it exits, however it exits."""
    import fcntl

    d = pathlib.Path(slot_dir or RENDER_SLOT_DIR)
    d.mkdir(parents=True, exist_ok=True)
    for i in range(cap):
        fd = os.open(d / f"slot-{i}.lock", os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            continue
        os.ftruncate(fd, 0)
        os.write(fd, f"{os.getpid()}\n".encode())
        return fd, i
    return None


def acquire_render_slot(cap=None):
    """Hold one of `cap` render slots for the rest of this process (returns at once if it holds one). Only holders
    count against the cap, so processes that wait never block each other: two jobs of 3 shards can no longer deadlock
    (2026-11-11, when each counted the other's waiting shards). The cap is read at call time (`RENDER_CAP` unless
    given), so C2r's 5-shard search (Amendment 2) can use slots 3 and 4; every other job keeps 3. -> the slot index.
    Two invariants keep the lifetime hold deadlock-free: a holder never waits on another render process, and it never
    forks a child that takes a slot (the fd is not inherited across exec, so a render server never holds one)."""
    global _RENDER_SLOT
    if _RENDER_SLOT is None:
        cap = RENDER_CAP if cap is None else cap
        while (got := try_render_slot(cap)) is None:
            print("waiting for a render slot", flush=True)
            time.sleep(60)
        _RENDER_SLOT = got
    return _RENDER_SLOT[1]


def wait_render_slot(cap=None):
    """Before a render: hold a render slot (`acquire_render_slot`), then wait while `cap` render servers already run
    (renders by processes that hold no slot, such as older code). A holder's own server isn't running while it waits,
    so holders alone never fill it."""
    from learn import ks_extend as X

    cap = RENDER_CAP if cap is None else cap
    acquire_render_slot(cap)
    while True:
        servers = sum("au_render_server" in c for _, c in X._ps())
        if servers < cap:
            return
        print("waiting for a render server to finish", flush=True)
        time.sleep(60)


def needs_priming(last, key):
    """A discarded priming render is due when the (DI section, amp) changes, and at process start
    (last is None)."""
    return last is None or last != key


def render_order(rows, reverse=False):
    """Rows grouped by (section, amp), then index: the order that primes once per group."""
    return sorted(rows, key=lambda r: (r["section"], r["amp"], r["i"]), reverse=reverse)


def shard_sections(rows, n):
    """{section: shard}: whole sections to shards, largest first to the least-loaded shard
    (deterministic), so a shard's (section, amp) groups stay whole."""
    size = {}
    for r in rows:
        size[r["section"]] = size.get(r["section"], 0) + 1
    load, out = [0] * n, {}
    for sec in sorted(size, key=lambda s: (-size[s], s)):
        k = min(range(n), key=lambda j: (load[j], j))
        out[sec] = k
        load[k] += size[sec]
    return out


def render_count(rows):
    """Renders for one pass over `rows` in render order (one shard or worker): examples + groups."""
    return len(rows) + len({(r["section"], r["amp"]) for r in rows})


# --- pure: the arms' inputs and the augmentations -----------------------------------------------------

def half_of(i, epoch):
    """The half example i shows at an epoch (part C's draw, `CurveData.params`; epoch -1 is the
    fixed early-stopping draw). 0 = A, 1 = B."""
    from learn import pretrain_set as PS

    return int(random.Random(PS.seed_int(PS.SEED, "half", int(i), int(epoch))).random() < 0.5)


def zero_inputs(x, c, arm):
    """Amendment 1's exact zeroing, on normalised inputs [N, 2, mels, frames] (after the half-A
    mask) and conditioning [N, ...] (`cond_vec`; the last two slots are stem and mix LUFS):
    D_mix's stem and D_stem's mix are 0 (-60 dB), and their LUFS slot 0. In place; returned."""
    if arm == "Dmix":
        x[:, 0] = 0
        c[:, -2] = 0
    elif arm in STEM_ARMS:
        x[:, 1] = 0
        c[:, -1] = 0
    elif arm != "D0":
        raise ValueError(f"unknown arm {arm!r}")
    return x, c


def mel_centres_hz():
    import numpy as np

    from learn import song_aug as SA

    def hz_to_mel(f):
        return 2595 * np.log10(1 + f / 700)

    def mel_to_hz(m):
        return 700 * (10 ** (m / 2595) - 1)

    edges = mel_to_hz(np.linspace(hz_to_mel(SA.FMIN), hz_to_mel(SA.FMAX), SA.MELS + 2))
    return edges[1:-1]


def aug_rng(i, epoch):
    import numpy as np

    return np.random.default_rng(np.random.SeedSequence([AUG_SEED, int(i), int(epoch)]))


def sep_failure(mix_db, lufs_mix, rng):
    """stem := the true-mix mel + U(-6, 0) dB; its LUFS := the mix LUFS + the same offset."""
    import numpy as np

    off = float(rng.uniform(*FAIL_DB))
    return np.maximum(np.asarray(mix_db, np.float32) + off, Q_FLOOR_DB), lufs_mix + off


def merge_guitar(stem_db, other_db, gain_db):
    """Another guitar's mel added in the power domain at `gain_db`."""
    import numpy as np

    s, o = np.asarray(stem_db, np.float64), np.asarray(other_db, np.float64) + gain_db
    return (10 * np.log10(10 ** (s / 10) + 10 ** (o / 10))).astype(np.float32)


def merge_gain_db(lufs_target_half, mix_gain_db, lufs_other_half, u_db):
    """The merged guitar's gain: it sits u_db (U(-12, 0)) relative to the target guitar at its level
    in the mix (render LUFS + the mix's overall gain)."""
    return lufs_target_half + mix_gain_db - lufs_other_half + u_db


def dropouts(stem_db, rng, fps=FRAMES_PER_S):
    """1-3 segments of 0.2-1.0 s, each attenuated by U(10, 40) dB (floored at the grid's floor)."""
    import numpy as np

    x = np.array(stem_db, np.float32)
    n_fr = x.shape[-1]
    for _ in range(int(rng.integers(DROP_N[0], DROP_N[1] + 1))):
        L = max(1, min(n_fr, int(round(float(rng.uniform(*DROP_S)) * fps))))
        a = int(rng.integers(0, n_fr - L + 1))
        x[..., a:a + L] -= float(rng.uniform(*DROP_DB))
    return np.maximum(x, Q_FLOOR_DB)


def darken(stem_db, rng, centres_hz):
    """Mel bands centred above a corner at U(3, 8) kHz attenuated by U(0, 15) dB."""
    import numpy as np

    corner, att = float(rng.uniform(*DARK_HZ)), float(rng.uniform(*DARK_DB))
    x = np.array(stem_db, np.float32)
    x[np.asarray(centres_hz) > corner] -= att
    return np.maximum(x, Q_FLOOR_DB)


def augment(i, epoch, stem_db, lufs_stem, mix_db, lufs_mix, merge_draw, centres_hz):
    """D_stem's augmentations on one stem half, in amendment 1's order: separator failure (p 0.05),
    the merged guitar (p 0.2; `merge_draw(rng)` -> (other guitar dB mel, gain dB)), drop-outs
    (p 0.3), darkening (p 0.3). The four gates are drawn first, then each applied step's values.
    Only the failure step changes the LUFS. -> (stem dB, stem LUFS, [applied])."""
    rng = aug_rng(i, epoch)
    u = rng.random(4)
    applied = []
    stem = stem_db
    if u[0] < P_FAIL:
        stem, lufs_stem = sep_failure(mix_db, lufs_mix, rng)
        applied.append("fail")
    if u[1] < P_MERGE:
        other, gain = merge_draw(rng)
        stem = merge_guitar(stem, other, gain)
        applied.append("merge")
    if u[2] < P_DROP:
        stem = dropouts(stem, rng)
        applied.append("drop")
    if u[3] < P_DARK:
        stem = darken(stem, rng, centres_hz)
        applied.append("dark")
    return stem, lufs_stem, applied


def merge_candidates(rows):
    """{base class: [(position, section)]} over training rows only (never early stopping or V_sep;
    asserted)."""
    out = {}
    for pos, r in enumerate(rows):
        if r.get("split") != "train" or r.get("early_stop"):
            continue
        out.setdefault(r["base"], []).append((pos, r["section"]))
    for v in out.values():
        for pos, _ in v:
            assert rows[pos]["split"] == "train" and not rows[pos].get("early_stop") and rows[pos]["i"] < VAL_BASE_ID
    return out


VAL_BASE_ID = 1_000_000                # pretrain_set.VAL_BASE


def merge_partner(rng, cands, section, tries=1000):
    """A partner position from `cands` ([(position, section)]) in another section."""
    for _ in range(tries):
        pos, sec = cands[int(rng.integers(len(cands)))]
        if sec != section:
            return pos
    raise SystemExit("no merge partner in another section")


# --- pure: the pilot readout --------------------------------------------------------------------------

def paired(per_a, per_b, band_of, keep):
    """Paired difference a - b per example on `keep`, band-clustered t: (mean, lo, hi, bands)."""
    from learn import pretrain_set as PS

    by = {}
    for i in sorted(set(per_a) & set(per_b) & set(keep)):
        by.setdefault(band_of[i], []).append(per_a[i] - per_b[i])
    return PS.band_t_interval(by) if by else None


def pilot_rules(c):
    """Amendment 1's rules, in order. c: {'Dstem-D0|R_out', 'Dmix-D0|R_out', 'Dmix-Dstem|R_in',
    'Dstem-Dstem-noaug|R_in'}: (mean, lo, hi, bands) or None.
    -> (decision STOP / MIX / STEM, augmentation kept, [reasons])."""
    def below(k):
        return c.get(k) is not None and c[k][2] is not None and c[k][2] < 0

    def above(k):
        return c.get(k) is not None and c[k][1] is not None and c[k][1] > 0

    why = []
    stem_beats, mix_beats = below("Dstem-D0|R_out"), below("Dmix-D0|R_out")
    if stem_beats:
        why.append("D_stem beat D0 on R_out")
    if mix_beats:
        why.append("D_mix beat D0 on R_out")
    if not (stem_beats or mix_beats):
        dec = "STOP"
        why.append("neither D_stem nor D_mix beat D0 on R_out (rule 1)")
    elif mix_beats and below("Dmix-Dstem|R_in"):
        dec = "MIX"
        why.append("D_mix clearly better than D_stem on R_in and beat D0 (rule 2)")
    else:
        dec = "STEM"
        why.append("rule 3: build the rest, train D_stem")
    aug = not above("Dstem-Dstem-noaug|R_in")
    why.append("augmentation kept (rule 4)" if aug else "augmentation dropped: D_stem worse than noaug on R_in (rule 4)")
    return dec, aug, why


# --- the build: paths, context ------------------------------------------------------------------------

def out_root(args):
    return pathlib.Path(args.out).expanduser() if getattr(args, "out", None) else ROOT


def ex_path(root, i, kind):
    return root / "build" / "ex" / f"{int(i) // 1000:04d}" / f"{int(i):07d}-{kind}.npz"


def rows_dir(root):
    return root / "build" / "rows"


def read_jsonl(path):
    from learn import pretrain_set as PS

    return PS.read_rows(path) if pathlib.Path(path).exists() else []


def build_rows(root, part, stage):
    """{i: last row} over every worker's JSONL of a part and stage ('mix', 'mega53', 'htdemucs')."""
    out = {}
    for f in sorted(rows_dir(root).glob(f"{part}-{stage}-*.jsonl")):
        for r in read_jsonl(f):
            out[r["i"]] = r
    return out


def _save_npz(path, **arrays):
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + f".{os.getpid()}.tmp.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)


class Ctx:
    """Part C's rows and pool, the exclusions asserted, the parts, the tags, and the backings."""

    def __init__(self, quiet=False):
        from learn import arm_a_mega53 as A
        from learn import clean_di as CD
        from learn import pretrain_set as PS
        from learn import song_bank as B

        if set(CD.KNOWN_ANSWER) != KNOWN_ANSWER_BANDS:
            raise SystemExit("clean_di.KNOWN_ANSWER changed")
        from learn import locator_truth as LT

        if (set(LT.MUSDB_TRAIN), set(LT.MUSDB_TEST), set(LT.MUSDB_ARTIST)) != (MUSDB_TRAIN, MUSDB_TEST, MUSDB_ARTIST):
            raise SystemExit("locator_truth's MUSDB18 lists changed")
        self.p = PS.pool()
        if not PS.manifest_ok(self.p["manifest_sha256"]):
            raise SystemExit("part C's pool was built from the pre-amendment manifest")
        self.sections = {s["id"]: s for s in self.p["sections"]}
        self.inv = {r["id"]: r for r in json.loads(PS.INVENTORY.read_text())["dis"]}
        self.rows = PS.all_rows()
        self.f_bands = set(A.F_POOL)
        held = CD._held_out_names()
        refused = {}

        def refuse(sec):
            if sec["id"] not in refused:
                CD.refuse_held_out(self.inv[sec["di"]])
                refused[sec["id"]] = True

        ordered = [self.rows[i] for i in sorted(self.rows)]
        self.pool = pool_examples(ordered, self.sections, self.f_bands, KNOWN_ANSWER_BANDS, refuse, held)
        self.vsep = vsep_examples(ordered, self.sections, self.f_bands, KNOWN_ANSWER_BANDS, refuse, held)
        self.pool_counts, self.vsep_counts = counts(self.pool), counts(self.vsep)
        check_counts(self.pool_counts, POOL_EXPECT, "the pool")
        check_counts(self.vsep_counts, VSEP_EXPECT, "V_sep")
        if set(self.pool_counts["per_band"]) & (set(self.vsep_counts["per_band"]) | self.f_bands | KNOWN_ANSWER_BANDS):
            raise SystemExit("training bands overlap V_sep, stage F or the known-answer bands")
        self.parts = split_parts(self.pool, self.vsep)
        self.tag = {}
        for r in self.pool + self.vsep:
            sec = self.sections[r["section"]]
            self.tag[r["i"]] = musdb_tag(self.inv[sec["di"]].get("song"), r["band"])
        self.leak = PS._load(PS.OUT / "leakage.json")
        self.ratios = PS.ratio_values()
        self.eval_mix = json.loads((B.OUT / "levels.json").read_text())["summary"]["eval_mix_lufs_median"]
        self._back = {}
        if not quiet:
            self.print_counts()

    def print_counts(self):
        c, v = self.pool_counts, self.vsep_counts
        print(f"pool: {c['examples']:,} examples ({c['train']:,} train, {c['early_stop']:,} early stopping) from "
              f"{c['sections']} sections in {c['bands']} bands: {c['per_band']}", flush=True)
        tags = {}
        for i, t in self.tag.items():
            if t:
                tags.setdefault(t, set()).add(self.rows[i]["section"])
        print("MUSDB18-tagged sections:", {k: len(s) for k, s in sorted(tags.items())}, flush=True)
        print(f"V_sep: {v['examples']:,} examples in {v['bands']} bands {v['per_band']}; "
              f"Bannockburn (MUSDB18 train) left out of readouts: "
              f"{sum(1 for r in self.vsep if self.tag[r['i']])} examples", flush=True)
        print("parts:", {k: len(v) for k, v in self.parts.items()}, flush=True)

    def backing(self, sid, kind):
        """The section's backing rebuilt from the session's tracks by part C's rule, checked
        against part C's stored backing mels and LUFS. -> (audio, stored meta)."""
        import numpy as np

        from learn import pretrain_set as PS
        from learn import song_aug as SA

        key = (sid, kind)
        if key not in self._back:
            sec = self.sections[sid]
            rec = self.inv[sec["di"]]
            sess = pathlib.Path(rec["session_dir"])
            files = sorted(f.name for f in sess.glob("*.wav"))
            withv, nov = PS.backing_tracks(rec, files, self.leak[sec["di"]]["dropped"])
            b = np.zeros(int(round((PS.SEC_S + PS.TRIM_S) * PS.SR)), np.float64)
            for t in (withv if kind == "v" else nov):
                b += PS.section_audio(sess / t, sec["start_s"])
            b = b[int(PS.TRIM_S * PS.SR):]
            meta = json.loads(PS.backing_path(sid).with_suffix(".json").read_text())
            stored = np.load(PS.backing_path(sid))
            share = min(match_share(m, stored[f"{kind}{h}"]) for h, m in PS.halves_mel(b).items())
            dl = abs(SA.lufs(b) - meta[f"lufs_{kind}"])
            if share < MATCH_SHARE or dl > 0.01:
                raise SystemExit(f"{sid}/{kind}: rebuilt backing differs from part C's (cells {share:.4f}, LUFS {dl:.3f})")
            if len(self._back) >= 4:
                self._back.pop(next(iter(self._back)))
            self._back[key] = (b, meta)
        return self._back[key]


class Primer:
    """The renderer with the priming rule: one discarded render after any process start, amp change
    or DI change. Examples run in (section, amp) order, so a group sharing a DI section and amp is
    primed once; every render is counted."""

    def __init__(self, rr):
        self.rr, self.last, self.renders, self.primes = rr, None, 0, 0

    def render(self, key, di, sel, x):
        import numpy as np

        if needs_priming(self.last, key):
            self.rr.render(di, sel, x)
            self.renders += 1
            self.primes += 1
        self.last = key
        self.renders += 1
        return np.asarray(self.rr.render(di, sel, x), np.float64)


def example_audio(ctx, primer, menu, r):
    """Example r re-rendered (primed on a DI or amp change) and mixed. -> dict with 'refused' (a reason) or the render y,
    the mastered true mix, the mix draw and the render's match share."""
    import numpy as np

    from learn import knob_ceiling as K
    from learn import pretrain_set as PS
    from learn import song_bank as B

    i = r["i"]
    sec = ctx.sections[r["section"]]
    check_example(r, sec, "val" if i >= VAL_BASE_ID else "train", ctx.f_bands, KNOWN_ANSWER_BANDS, lambda s: None)
    rng, amp, mode, base = PS.plan_example(i)
    if (amp, base) != (r["amp"], r["base"]):
        raise SystemExit(f"{i}: the plan's draw differs from part C's row")
    sel, x, label, _ = PS.settings_for(rng, amp, mode, base, menu, K.START, K.space, K.fmt)
    if {f"{m}/{k}": v for (m, k), v in x.items()} != r["settings"]:
        raise SystemExit(f"{i}: settings differ from part C's row")
    di = B.measure(PS.section_audio(sec["path"], sec["start_s"])).astype(np.float32)
    y = primer.render((r["section"], amp), di, sel, x)
    y = (y.mean(axis=1) if y.ndim == 2 else y)[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)]
    stored = np.load(PS.example_path(i))
    share = min(match_share(m, stored[f"g{h}"]) for h, m in PS.halves_mel(y).items())
    if share < MATCH_SHARE:
        return {"refused": "re-render differs from part C's stored mels", "g_share": share}
    meta = json.loads(PS.backing_path(r["section"]).with_suffix(".json").read_text())
    ratio, v, leak, target = PS.mix_params(i, ctx.ratios, meta["has_vocals"], ctx.eval_mix, 0)
    kind = "v" if v else "n"
    b, meta = ctx.backing(r["section"], kind)
    gb, gl, ga = PS.mix_gains_db(r["lufs"], meta[f"lufs_{kind}"], ratio, leak, target)
    if i >= VAL_BASE_ID and max(abs(p - q) for p, q in zip((gb, gl, ga), r["mix"]["gains_db"])) > 1e-6:
        raise SystemExit(f"{i}: the V_sep mix draw differs from part C's val mix")
    mix = (y + b * 10 ** (gb / 20)) * 10 ** (ga / 20)
    mastered, mrng = master_draw(i)
    if mastered:
        from learn import song_aug as SA

        mix = SA.compress(mix, mrng)
    return {"y": y, "mix": mix, "g_share": share, "mastered": mastered,
            "draw": {"ratio_db": ratio, "vocals": v, "target_lufs": target, "gains_db": [gb, ga]}}


RECIPE_X_NAME = "recipe-x.json"          # part C's recipe re-sealed for Morgan Amps Suite X (phase_board_x_recipe)
RECIPE_X_PHASE = "phase_board_x_recipe"


def recipe_path(edition_name):
    """Part C's recipe for a renderer's edition: the original's recipe.json, or X's recipe-x.json."""
    from learn import pretrain_set as PS

    return PS.OUT / ("recipe.json" if edition_name == "original" else RECIPE_X_NAME)


def board_ledger_entry():
    """The ledger's `board` entry in this checkout (read here, not through learn/board.py, which the product's
    import closure must not hold)."""
    doc = json.loads((pathlib.Path(__file__).resolve().parents[1] / "docs" / "dev-test-ledger.json").read_text())
    return next((t for t in doc.get("tests", []) if t.get("test_id") == "board"), None)


RECIPE_X_PORTABLE_PHASE = "phase_product_anymac_records"   # the any-Mac plan's U1: the same recipe, average relative


def recipe_x_refusal(sha, entry):
    """(Pure.) Why X's recipe file (sha256 `sha`) may not be used, or None: the ledger's `board` entry must seal it
    (`phase_board_x_recipe`'s `recipe_sha256`), or it is the portable re-seal (`phase_product_anymac_records`'s
    `recipe_portable_sha256`: every field the same but the average's path, which is never read, relative)."""
    rec = (entry or {}).get(RECIPE_X_PHASE)
    if not isinstance(rec, dict) or not rec.get("recipe_sha256"):
        return f"the ledger's board entry has no {RECIPE_X_PHASE} recipe_sha256: X's recipe is not sealed"
    portable = ((entry or {}).get(RECIPE_X_PORTABLE_PHASE) or {}).get("recipe_portable_sha256")
    if rec["recipe_sha256"] != sha and (not portable or portable != sha):
        return f"{RECIPE_X_NAME}'s sha256 {sha[:12]} is not {RECIPE_X_PHASE}'s {rec['recipe_sha256'][:12]}"
    return None


def check_recipe(rr):
    """Refuse unless the renderer renders as part C's recipe did: isolating, on the recipe's plugin version, with
    the same average DI. On Morgan Amps Suite X the recipe is X's re-seal (recipe-x.json, sealed in the ledger after
    the board's X parity, phase_board_x_parity)."""
    from learn import confirm_run as CR
    from learn import pretrain_set as PS

    ed = getattr(rr, "edition", "original")
    path = recipe_path(ed)
    old = PS._load(path)
    if old is None:
        raise SystemExit(f"part C's recipe for the {ed} edition ({path.name}) is missing")
    if ed != "original":
        why = recipe_x_refusal(PS.file_sha256(path), board_ledger_entry())
        if why:
            raise SystemExit(why)
    pv = rr.r.metadata().plugin_version
    if rr.r.isolate is not True:
        raise SystemExit("the renderer is not isolating renders")
    if pv != old["plugin_version"] or PS.file_sha256(CR.AVERAGE) != old["average_sha256"]:
        raise SystemExit(f"part C's recipe changed: plugin {pv} vs {old['plugin_version']}, or the average DI")


def _guards(part, guard, swap0):
    """None, or (exit code, reason): disk, then memory and swap."""
    from learn import pretrain_set as PS

    free = PS.free_gb()
    if disk_stop(free, guard):
        return EXIT_DISK, f"DISK GUARD: {free:.1f} GB free, below {guard:.0f} GB"
    s = swap_mb()
    why = mem_stop(avail_gb(), None if swap0 is None or s is None else s - swap0)
    return (EXIT_MEMORY, f"MEMORY GUARD: {why}") if why else None


def _log_build(root, rec):
    rows_dir(root).mkdir(parents=True, exist_ok=True)
    with open(rows_dir(root) / "build-log.jsonl", "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def parse_shard(s):
    k, n = (int(x) for x in s.split("/"))
    if not 0 <= k < n:
        raise argparse.ArgumentTypeError(f"bad shard {s}")
    return k, n


def cmd_build(args):
    from learn import pretrain_set as PS

    root = out_root(args)
    if args.limit and not args.out:
        raise SystemExit("--limit is for smoke tests into a scratch --out only")
    guard, note = disk_guard(args.part, args.disk_guard_gb)
    free = PS.free_gb()
    if not disk_start_ok(args.part, free, guard):
        raise SystemExit(f"free disk {free:.1f} GB: the {args.part} build needs {guard:.0f} GB"
                         + (f" (and {FULL_BUILD_START_GB:.0f} GB to start)" if args.part == "rest" else ""))
    if args.part == "rest":
        rest_allowed(_load(root / "pilot" / "pilot-report.json"), args.stage)
    ctx = Ctx()
    items = ctx.parts[args.part]
    if args.limit:
        items = items[:args.limit] if args.part != "pilot" else (
            [r for r in items if not r["early_stop"]][:args.limit - args.limit // 4]
            + [r for r in items if r["early_stop"]][:args.limit // 4])
    log = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "pid": os.getpid(), "part": args.part, "stage": args.stage,
           "sep": stem_stage_sep(args.part, args.sep) if args.stage == "stem" else args.sep, "device": args.device, "shard": args.shard, "items": len(items), "disk_guard_gb": guard,
           "disk_override_note": note, "free_gb": round(free, 1), "limit": args.limit}
    if note:
        print(f"disk guard {guard:.0f} GB ({note})", flush=True)
    _log_build(root, log)
    if args.stage == "mix":
        stage_mix(args, ctx, items, root, guard)
    else:
        stage_stem(args, ctx, items, root, guard)


def stage_mix(args, ctx, items, root, guard):
    """Renders (primed), true mixes and mastering; the mix mels and exact half LUFS stored. No
    separation."""
    from learn import knob_ceiling as K
    from learn import pretrain_set as PS

    k, n = args.shard
    done = set(build_rows(root, args.part, "mix"))
    shard = shard_sections(items, n)
    todo = render_order(r for r in items if shard[r["section"]] == k and r["i"] not in done)
    print(f"mix stage {args.part} shard {k}/{n}: {len(todo)} to do", flush=True)
    if not todo:
        print(f"BUILD DONE {args.part} mix {k}/{n}", flush=True)
        return
    wait_render_slot()
    rr = K.Renderer()
    primer = Primer(rr)
    refused = 0
    try:
        menu = rr.menu()
        check_recipe(rr)
        rp = rows_dir(root) / f"{args.part}-mix-{k}of{n}.jsonl"
        PS.read_rows(rp, repair=True) if rp.exists() else None
        with open(rp, "a") as fh:
            for m, r in enumerate(todo):
                g = _guards(args.part, guard, None)
                if g:
                    print(g[1], flush=True)
                    raise SystemExit(g[0])
                t0 = time.time()
                ex = example_audio(ctx, primer, menu, r)
                row = {"i": r["i"], "section": r["section"], "band": r["band"], "early_stop": bool(r.get("early_stop")),
                       "split": r["split"], "amp": r["amp"], "base": r["base"], "tag": ctx.tag[r["i"]]}
                if "refused" in ex:
                    refused += 1
                    row.update(refused=ex["refused"], g_share=ex["g_share"])
                else:
                    mels, lu, _ = half_features(ex["mix"])
                    _save_npz(ex_path(root, r["i"], "mix"), mA=mels["A"], mB=mels["B"],
                              lufs=[lu["A"], lu["B"]], gain_db=ex["draw"]["gains_db"][1], mastered=ex["mastered"])
                    row.update(g_share=ex["g_share"], mastered=ex["mastered"], lufs_mA=lu["A"], lufs_mB=lu["B"],
                               **ex["draw"])
                row["seconds"] = round(time.time() - t0, 2)
                fh.write(json.dumps(row) + "\n")
                fh.flush()
                if m % 50 == 0:
                    print(f"mix {m + 1}/{len(todo)} i={r['i']} {row['seconds']} s, refused so far {refused}", flush=True)
    finally:
        rr.close()
    print(f"BUILD DONE {args.part} mix {k}/{n} (refused {refused}; renders {primer.renders}, of them priming "
          f"{primer.primes})", flush=True)


def mega53_separator(setting, device):
    """Mega-53's pruned electric-guitar head in the 1c setting ('fast': one 10-s chunk, overlap 1;
    'stored': the yaml's 20-s chunks, overlap 2), on 'mps' or 'cpu' (4 threads)."""
    import torch

    from learn import separator_screen as SCR

    s = SCR.MsstSeparator(prune=True)
    if setting == "fast":
        s.config.inference.chunk_size = FAST_CHUNK
        s.config.inference.num_overlap = FAST_OVERLAP
    elif setting != "stored":
        raise SystemExit(f"unknown setting {setting!r}")
    if device == "mps":
        if not torch.backends.mps.is_available():
            raise SystemExit("MPS is not available")
        s.model = s.model.to("mps")
        s.device = torch.device("mps")
        torch.set_num_threads(2)
    s.setting, s.device_name = setting, device
    return s


def chosen_setting(root, override=None):
    sc = _load(root / "sepcheck" / "sepcheck.json") or _load(ROOT / "sepcheck" / "sepcheck.json")
    if override:
        if sc and sc["chosen"] != override:
            raise SystemExit(f"--setting {override} contradicts 1c's {sc['chosen']}")
        return override, sc is None
    if not sc:
        raise SystemExit("run `sepcheck` first (1c chooses the separator setting)")
    return sc["chosen"], False


# --- X-LANCE gtr_mss alone (amendment 2; docs/xlance-screen-results.md, amendment 1) -------------------

XL_ROOT = HOME / "tools/xlance"
XL_SR = 44_100
XL_CHUNK, XL_OVERLAP = 441_000, 44_100   # 10-s chunks, 1-s crossfade (inference_full.py); a 10-s clip is one pass
STEM_SEPS = ("mega53", "xlance_g")       # what D_stem can train and read out on


def xl_chunk_starts(n, chunk=XL_CHUNK, overlap=XL_OVERLAP):
    """Chunk starts covering n samples with hop chunk - overlap (the last chunk may run past n)."""
    hop = chunk - overlap
    if n <= chunk:
        return [0]
    return [i * hop for i in range(math.ceil((n - overlap) / hop))]


def xl_windows(starts, chunk=XL_CHUNK, overlap=XL_OVERLAP):
    """Linear crossfades on interior overlaps only, so the weights sum to 1 (as the X-LANCE screen)."""
    import numpy as np

    ws = []
    for i, _ in enumerate(starts):
        w = np.ones(chunk)
        if i > 0:
            w[:overlap] = np.linspace(0, 1, overlap)
        if i < len(starts) - 1:
            w[-overlap:] = np.linspace(1, 0, overlap)
        ws.append(w)
    return ws


def xl_run_chunked(f, a, chunk=XL_CHUNK, overlap=XL_OVERLAP):
    """f on (c, n) audio in crossfaded chunks; f maps (c, chunk) -> (c, chunk); exact for n == chunk."""
    import numpy as np

    c, n = a.shape
    starts = xl_chunk_starts(n, chunk, overlap)
    pad = np.zeros((c, starts[-1] + chunk), a.dtype)
    pad[:, :n] = a
    out = np.zeros(pad.shape)
    for s0, w in zip(starts, xl_windows(starts, chunk, overlap)):
        out[:, s0:s0 + chunk] += np.asarray(f(pad[:, s0:s0 + chunk]), np.float64) * w
    return out[:, :n]


def xl_unload(code, path=None, modules=None):
    """Remove X-LANCE's code folder from sys.path and forget every module loaded from it (and its
    top-level names `models`, `inference`, `utils`), so MSST's packages of the same names import
    cleanly afterwards. The loaded model keeps its own references. -> the forgotten module names."""
    path = sys.path if path is None else path
    modules = sys.modules if modules is None else modules
    while code in path:
        path.remove(code)
    root = os.path.realpath(code)
    gone = []
    for k in list(modules):
        f = getattr(modules[k], "__file__", None) or ""
        if f and os.path.realpath(f).startswith(root + os.sep):
            del modules[k]
            gone.append(k)
    return sorted(gone)


def stem_stage_sep(part, sep):
    """build --stage stem's separator: as given; by default xlance_g for the rest (amendment 2) and
    Mega-53 for the pilot and V_sep (their stored stems, reproducible; their xlance_g re-separation
    is asked for with --sep xlance_g)."""
    return sep or (STEP_SEP if part == "rest" else PILOT_SEP)


def require_amendment2(sep, what):
    """xlance_g stems belong to amendment 2 (in force since 2026-10-21; refused while it was a draft,
    the time-mps check exempt)."""
    if sep == "xlance_g" and not AMENDMENT2_IN_FORCE:
        raise SystemExit(f"{what} --sep xlance_g: amendment 2 is a draft, not in force")


class XLanceG:
    """X-LANCE's `gtr_mss.pth` alone on mono 48-kHz audio, exactly as the X-LANCE screen's X_g: two
    equal channels at 44.1 kHz, crossfaded 10-s chunks, the mean of the output channels, back to
    48 kHz. Weights hash-checked against ~/ndsp-presets/tools/xlance/manifest.json."""

    def __init__(self, device="cpu", threads=2):
        import torch

        from learn import separator_screen as SCR       # noqa: F401  (its lzma stub, before librosa)

        man = json.loads((XL_ROOT / "manifest.json").read_text())
        w = next(f for f in man["weights"] if f["name"] == "gtr_mss.pth")
        if hashlib_file(XL_ROOT / w["path"]) != w["sha256"]:
            raise SystemExit("gtr_mss.pth: hash differs from the manifest")
        torch.set_num_threads(threads)
        for k in [k for k in sys.modules if k in ("models", "inference") or k.startswith(("models.", "inference."))]:
            del sys.modules[k]                           # MSST's packages of the same names, if loaded
        code = str(XL_ROOT / "code")
        sys.path.insert(0, code)
        cwd = os.getcwd()
        os.chdir(code)                                   # its configs are read from ./configs
        try:
            from inference import load_config_and_state_dict, load_generator
            cfg, sd = load_config_and_state_dict(str(XL_ROOT / w["path"]), "cpu")
            if cfg["data"]["sample_rate"] != XL_SR:
                raise SystemExit("gtr_mss: unexpected sample rate")
            self.model = load_generator(cfg, sd, device="cpu")
        finally:
            os.chdir(cwd)
            xl_unload(code)                              # MSST's `utils`, `models`, `inference` not shadowed
        if device == "mps":
            if not torch.backends.mps.is_available():
                raise SystemExit("MPS is not available")
            self.model = self.model.to("mps")
        self.device = torch.device(device)
        self.device_name, self.setting, self.sha256 = device, "gtr_mss", w["sha256"]

    def _f(self, a):
        import numpy as np
        import torch

        with torch.no_grad():
            x = torch.from_numpy(np.ascontiguousarray(a, np.float32))[None].to(self.device)
            y = self.model(x)[0].float().cpu().numpy()
        out = np.zeros(a.shape)
        k = min(a.shape[1], y.shape[-1])
        out[:, :k] = y.reshape(a.shape[0], -1)[:, :k]
        return out

    def __call__(self, x):
        import numpy as np

        from learn import separator_screen as SCR

        y = SCR.to44(np.asarray(x, np.float64))
        return SCR.to48(xl_run_chunked(self._f, np.stack([y, y])).mean(0), len(x))


def stem_separator(sep_name, device, setting=None):
    """The stem stage's separator: Mega-53 (1c's setting, mps|cpu), X-LANCE gtr_mss (mps, or cpu at 4
    threads like Mega-53's CPU worker) or htdemucs (CPU)."""
    if sep_name == "mega53":
        return mega53_separator(setting, device)
    if sep_name == "xlance_g":
        return XLanceG(device, threads=THREADS if device == "cpu" else 2)
    import torch

    from learn import separator_screen as SCR

    s = SCR.htdemucs()
    torch.set_num_threads(2)
    return s


XL_TIMING_CLIPS = (2080, 6910, 8380, 8390, 14860, 20610, 29670, 34280, 39380, 39470)   # the X-LANCE screen's 10
XL_COST_LIMIT = 1.5
XL_SCREEN = HOME / "learn/xlance-screen/stems/X_g/audit"


def cost_verdict(mega_s, xg_s, limit=XL_COST_LIMIT):
    """(ratio, passes) of X-LANCE gtr_mss's mean seconds per clip over Mega-53 fast's."""
    r = (sum(xg_s) / len(xg_s)) / (sum(mega_s) / len(mega_s))
    return round(r, 3), r <= limit


def training_procs(ps, own, is_training):
    """PIDs of training processes (e.g. `-m learn.direct_stems train`) other than our own (read-only)."""
    return [p for p, c in ps if p not in own and is_training(c)]


def cmd_time_mps(args):
    """Wall seconds per 10-s clip of Mega-53 fast and X-LANCE gtr_mss on the same audit clips and device,
    interleaved clip by clip after one untimed warm-up of each; the ratio against the 1.5x limit.
    Each stem is also compared with its stored CPU stem (gate 1's; the X-LANCE screen's X_g)."""
    import numpy as np

    from learn import ks_extend as X
    from learn import local_objective_1c as C

    busy = training_procs(X._ps(), {os.getpid(), os.getppid()}, C.is_training)
    if busy:
        raise SystemExit(f"a training process is running ({busy}): time-mps would share the device; wait")
    clips = list(XL_TIMING_CLIPS[:args.limit] if args.limit else XL_TIMING_CLIPS)
    if args.limit and not args.out:
        raise SystemExit("--limit is for smoke tests into a scratch --out only")
    by = {r["i"]: r for r in audit_rows()}
    mix = {i: sum(audit_audio(by[i])[:2]) for i in clips}
    mega = mega53_separator("fast", args.device)
    mega(mix[clips[0]])                                   # warm-up, untimed (also caches MSST's utils)
    xg = XLanceG(args.device)
    xg(mix[clips[0]])                                     # warm-up, untimed
    rows = {}
    for i in clips:
        t0 = time.time()
        sm = np.asarray(mega(mix[i]), np.float64)
        t1 = time.time()
        sx = np.asarray(xg(mix[i]), np.float64)
        t2 = time.time()
        px = XL_SCREEN / f"{i}.npy"
        rows[i] = {"mega53_s": round(t1 - t0, 2), "xlance_g_s": round(t2 - t1, 2),
                   "mega53_db_vs_gate1": round(snr_db(sm, np.load(stem_path("mega53", "audit", i))), 1),
                   "xlance_g_db_vs_screen": round(snr_db(sx, np.load(px)), 1) if px.exists() else None}
        print(f"{i}: Mega-53 {rows[i]['mega53_s']} s, gtr_mss {rows[i]['xlance_g_s']} s", flush=True)
    ratio, ok = cost_verdict([v["mega53_s"] for v in rows.values()], [v["xlance_g_s"] for v in rows.values()])
    out = {"device": args.device, "clips": clips, "rows": rows, "ratio": ratio, "limit": XL_COST_LIMIT, "passes": ok,
           "xlance_g_sha256": xg.sha256, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(out_root(args) / "xlance-time" / f"time-{args.device}.json", out)
    print(f"TIME {args.device}: gtr_mss / Mega-53 fast = {ratio}x ({'within' if ok else 'over'} the {XL_COST_LIMIT}x limit)")


def stage_stem(args, ctx, items, root, guard):
    """Separation of each example's true mix, fed by its own re-render through a bounded queue:
    the re-render and mix must reproduce the stored mix mels (99% of cells within one step)."""
    import queue
    import threading

    import numpy as np

    from learn import knob_ceiling as K
    from learn import pretrain_set as PS

    sep_name = stem_stage_sep(args.part, args.sep)
    require_amendment2(sep_name, "build --stage stem")
    if sep_name == "htdemucs" and args.part != "vsep":
        raise SystemExit("htdemucs stems are for V_sep only")
    setting, unchecked = chosen_setting(root, args.setting) if sep_name == "mega53" else (None, False)
    if unchecked and not args.out:
        raise SystemExit("--setting without a 1c result is for smoke tests into a scratch --out only")
    mixrows = build_rows(root, args.part, "mix")
    done = set(build_rows(root, args.part, sep_name))
    todo = render_order([r for r in items if r["i"] in mixrows and not mixrows[r["i"]].get("refused")
                         and r["i"] not in done], reverse=args.order == "desc")
    waiting = sum(1 for r in items if r["i"] not in mixrows)
    device = args.device if sep_name in STEM_SEPS else "cpu"          # htdemucs: CPU, as `separator_screen.htdemucs`
    print(f"stem stage {args.part} {sep_name} ({setting or ('gtr_mss' if sep_name == 'xlance_g' else 'htdemucs')}, {device}, "
          f"{args.order}): {len(todo)} to do; "
          f"{waiting} without a mix yet", flush=True)
    if not todo:
        print(f"BUILD DONE {args.part} {sep_name}", flush=True)
        return
    sep = stem_separator(sep_name, device, setting)
    swap0 = swap_mb()
    q, stop, err = queue.Queue(maxsize=QUEUE), threading.Event(), []
    worker = f"{device}-{args.order}-{os.getpid()}"

    def produce():
        rr = None
        try:
            wait_render_slot()
            rr = K.Renderer()
            primer = Primer(rr)
            menu = rr.menu()
            check_recipe(rr)
            for r in todo:
                if stop.is_set():
                    break
                if r["i"] in build_rows(root, args.part, sep_name):         # another worker's row: done
                    continue
                ex = example_audio(ctx, primer, menu, r)
                if "refused" not in ex:
                    st = np.load(ex_path(root, r["i"], "mix"))
                    mels, lu, _ = half_features(ex["mix"])
                    ms = min(match_share(mels[h], st[f"m{h}"]) for h in "AB")
                    if ms < MATCH_SHARE:
                        ex = {"refused": "the mix differs from the stored mix stage", "g_share": ex["g_share"], "m_share": ms}
                    else:
                        ex["m_share"] = ms
                while not stop.is_set():
                    try:
                        q.put((r, ex), timeout=1)
                        break
                    except queue.Full:
                        pass
        except BaseException as e:                     # noqa: BLE001 - handed to the main thread
            err.append(e)
        finally:
            if rr is not None:
                rr.close()
            while True:
                try:
                    q.put(None, timeout=1)
                    break
                except queue.Full:
                    if stop.is_set():
                        try:
                            q.get_nowait()
                        except queue.Empty:
                            pass

    th = threading.Thread(target=produce, daemon=True)
    th.start()
    rp = rows_dir(root) / f"{args.part}-{sep_name}-{worker}.jsonl"
    rp.parent.mkdir(parents=True, exist_ok=True)
    n_done, refused, exit_code = 0, 0, 0
    t_start = time.time()
    counter = {}
    try:
        _consume(q, stop, args, root, guard, swap0, sep, sep_name, setting, worker, ctx, rp, todo, t_start, counter)
    finally:
        stop.set()
        while th.is_alive():
            try:
                q.get(timeout=1)
            except queue.Empty:
                pass
        th.join()
    n_done, refused, exit_code = counter.get("done", 0), counter.get("refused", 0), counter.get("exit", 0)
    if err:
        raise err[0]
    if exit_code:
        raise SystemExit(exit_code)
    print(f"BUILD DONE {args.part} {sep_name} ({n_done} this run, refused {refused})", flush=True)


def _consume(q, stop, args, root, guard, swap0, sep, sep_name, setting, worker, ctx, rp, todo, t_start, counter):
    import numpy as np

    n_done, refused = 0, 0
    with open(rp, "a") as fh:
        while True:
            item = q.get()
            if item is None:
                break
            g = _guards(args.part, guard, swap0)
            if g:
                print(g[1], flush=True)
                counter["exit"] = g[0]
                stop.set()
                break
            r, ex = item
            out = ex_path(root, r["i"], sep_name)
            if r["i"] in build_rows(root, args.part, sep_name):              # rows decide "done", not files
                continue
            row = {"i": r["i"], "sep": sep_name, "setting": setting, "device": worker.split("-")[0], "worker": worker,
                   "tag": ctx.tag[r["i"]]}
            if "refused" in ex:
                refused += 1
                counter["refused"] = refused
                row.update(refused=ex["refused"], g_share=ex.get("g_share"), m_share=ex.get("m_share"))
            else:
                t0 = time.time()
                s = np.asarray(sep(ex["mix"]), np.float64)
                if len(s) != len(ex["mix"]) or not np.isfinite(s).all():
                    raise SystemExit(f"{r['i']}: bad stem")
                mels, lu, floor = half_features(s)
                _save_npz(out, sA=mels["A"], sB=mels["B"], lufs=[lu["A"], lu["B"]])
                row.update(lufs_sA=lu["A"], lufs_sB=lu["B"], floor_share=floor, g_share=ex["g_share"],
                           m_share=ex["m_share"], sep_seconds=round(time.time() - t0, 2))
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            n_done += 1
            counter.update(done=n_done, refused=refused)
            if n_done % 25 == 0:
                print(f"{sep_name} {n_done}/{len(todo)} i={r['i']} {(time.time() - t_start) / n_done:.1f} s each, "
                      f"refused {refused}", flush=True)


# --- 1c: the separator setting (msst-venv, MPS) -------------------------------------------------------

def cmd_sepcheck(args):
    """1c: Mega-53 fast (gate 1's stored audit stems, hash-checked, a sample reproduced on MPS)
    against the stored setting (separated here on MPS) on the 164 non-stage-F audit true mixes;
    SNR against the rendered guitar, paired, band-clustered; the declared rule picks the setting."""
    import gc
    import hashlib

    import numpy as np
    import torch

    from learn import pretrain_set as PS

    root = out_root(args)
    d = root / "sepcheck"
    guard, note = disk_guard("pilot", args.disk_guard_gb)              # 1c belongs to the pilot build
    if note:
        print(f"disk guard {guard:.0f} GB ({note})", flush=True)
        _log_build(root, {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "pid": os.getpid(), "cmd": "sepcheck",
                          "disk_guard_gb": guard, "disk_override_note": note})
    if disk_stop(PS.free_gb(), guard):
        raise SystemExit(f"free disk below {guard:.0f} GB")
    rows = audit_rows()
    run = _load(OUT / "stems" / "mega53" / "run.json")
    inf = run["info"]["inference"]
    if not (run["fast"] and inf["chunk_size"] == FAST_CHUNK and inf["num_overlap"] == FAST_OVERLAP):
        raise SystemExit("gate 1's Mega-53 stems are not the fast setting")
    hashes = {str(r["i"]): hashlib.sha256(stem_path("mega53", "audit", r["i"]).read_bytes()).hexdigest() for r in rows}
    old = _load(d / "fast-stem-hashes.json")
    if old is not None and old != hashes:
        raise SystemExit("gate 1's fast audit stems changed since their hashes were recorded")
    if old is None:
        _save(d / "fast-stem-hashes.json", hashes)
    log = {r["i"]: r for r in read_jsonl(d / "per-example.jsonl")}
    rep = _load(d / "repro.json")
    if rep is None:                                       # the stored fast stems, reproduced on MPS
        sep = mega53_separator("fast", "mps")
        pick = sorted(random.Random(SEPCHECK_REPRO_SEED).sample([r["i"] for r in rows], SEPCHECK_REPRO_N))
        by = {r["i"]: r for r in rows}
        rep = {"seed": SEPCHECK_REPRO_SEED, "min_db": SEPCHECK_REPRO_DB, "rows": {}}
        for i in pick:
            y, bm, _, _ = audit_audio(by[i])
            t0 = time.time()
            s = np.asarray(sep(y + bm), np.float64)
            rep["rows"][str(i)] = {"snr_vs_stored_cpu_db": snr_db(s, np.load(stem_path("mega53", "audit", i))),
                                   "seconds": round(time.time() - t0, 2)}
            print("repro", i, rep["rows"][str(i)], flush=True)
        rep["worst_db"] = min(v["snr_vs_stored_cpu_db"] for v in rep["rows"].values())
        if rep["worst_db"] < SEPCHECK_REPRO_DB:
            raise SystemExit(f"MPS fast does not reproduce gate 1's CPU stems: {rep['worst_db']:.1f} dB")
        _save(d / "repro.json", rep)
        del sep
        gc.collect()
        torch.mps.empty_cache()
    todo = [r for r in rows if r["i"] not in log]
    if todo:
        sep = mega53_separator("stored", "mps")
        inference = dict(sep.config.inference)
        swap0 = swap_mb()
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "per-example.jsonl", "a") as fh:
            for n, r in enumerate(todo):
                s0 = swap_mb()
                why = mem_stop(avail_gb(), None if swap0 is None or s0 is None else s0 - swap0)
                if why:
                    print("MEMORY GUARD", why, flush=True)
                    raise SystemExit(EXIT_MEMORY)
                y, bm, _, _ = audit_audio(r)
                t0 = time.time()
                s = np.asarray(sep(y + bm), np.float64)
                dt = time.time() - t0
                fast = np.load(stem_path("mega53", "audit", r["i"])).astype(np.float64)
                rec = {"i": r["i"], "band": r["band"], "snr_stored_db": snr_db(s, y), "snr_fast_db": snr_db(fast, y),
                       "seconds": round(dt, 2), "stem_sha256": hashlib.sha256(s.astype(np.float32).tobytes()).hexdigest()}
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                log[r["i"]] = rec
                if n % 10 == 0:
                    print(f"stored {n + 1}/{len(todo)}", rec, flush=True)
    else:
        inference = None
    vals = [(v["band"], str(i), v["snr_fast_db"] - v["snr_stored_db"]) for i, v in sorted(log.items())]
    t = t_interval(vals)
    iv = (t["mean"], t["lo90"], t["hi90"], t["bands"])
    chosen = sepcheck_rule(iv)
    out = {"plan": "docs/direct-model-stems-plan.md 1c (amendment 1: first)", "examples": len(log),
           "bands": sorted({v["band"] for v in log.values()}),
           "snr_fast_minus_stored": t, "snr_fast_minus_stored_bootstrap": bootstrap(vals),
           "snr_fast_mean": t_interval([(v["band"], str(i), v["snr_fast_db"]) for i, v in log.items()])["mean"],
           "snr_stored_mean": t_interval([(v["band"], str(i), v["snr_stored_db"]) for i, v in log.items()])["mean"],
           "per_band": band_weighted(vals)[1], "seconds_stored_median": float(np.median([v["seconds"] for v in log.values()])),
           "rule": "fast if the paired interval (fast - stored) reaches 0 or lies above it, else stored",
           "chosen": chosen, "fast": {"chunk_size": FAST_CHUNK, "num_overlap": FAST_OVERLAP},
           "stored_inference": inference, "repro": rep, "fast_stem_hashes": "fast-stem-hashes.json",
           "device": "mps", "disk_guard_gb": guard, "disk_override_note": note,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(d / "sepcheck.json", out)
    print(f"SNR fast {out['snr_fast_mean']:.2f} dB, stored {out['snr_stored_mean']:.2f} dB; fast - stored {fmt(t)}")
    print(f"SEPCHECK {chosen.upper()}: Mega-53 {'fast (one 10-s chunk, overlap 1)' if chosen == 'fast' else 'stored (20-s chunks, overlap 2) on exact 10-s clips'}")


# --- the pilot training (TORCH_PY, MPS) ----------------------------------------------------------------

def pilot_examples(ctx, root, arm, smoke=False, stem_sep="mega53"):
    """(rows, dropped): the pilot's examples with every feature this arm needs; refused examples
    (either stage) are dropped from every arm. `stem_sep`: whose stems the stem arms read."""
    mixrows = build_rows(root, "pilot", "mix")
    stemrows = build_rows(root, "pilot", stem_sep)
    unbuilt = pilot_unbuilt(ctx.parts["pilot"], mixrows, stemrows)
    if unbuilt and not smoke:
        raise SystemExit(f"{len(unbuilt)} pilot examples lack a mix or {stem_sep} row: the stem stage must finish "
                         "before any arm trains (every arm drops the same refusals)")
    out, dropped, missing = [], refusals(mixrows, stemrows, {r["i"] for r in ctx.parts["pilot"]}), []
    for r in ctx.parts["pilot"]:
        i = r["i"]
        if i in dropped:
            continue
        if i not in mixrows or (arm in STEM_ARMS and i not in stemrows):
            missing.append(i)                                 # smoke only (rows decide what is built)
            continue
        need = ["mix"] + ([stem_sep] if arm in STEM_ARMS else [])
        if any(not ex_path(root, i, k).exists() for k in need):
            raise SystemExit(f"{i}: a row says built but the features file is missing")
        out.append(r)
    return out, sorted(dropped)


CURVE_SEEDS = {2500: 20261084, 1250: 20261085}     # amendment 4: nested subsets of the pilot's 5k
CURVE_EPOCHS = {1250: 160, 2500: 80, 5000: 40}       # amendment 4 review: about equal optimisation steps
CURVE_EDGE = 4                                       # a best epoch within 4 of its cap is flagged


def epoch_cap(n):
    """At most 40 epochs for the pilot's 5k; amendment 4's subsets get the same number of steps."""
    return CURVE_EPOCHS.get(int(n), MAX_EPOCHS)


def merge_pool_problems(train_rows, min_sections=2):
    """Amendment 4 review: every base class in a training set needs merge partners from at least 2
    sections (a partner must come from another section). -> [problems]."""
    secs = {}
    for r in train_rows:
        secs.setdefault(r["base"], set()).add(r["section"])
    return [f"{b}: {len(v)} section(s)" for b, v in sorted(secs.items()) if len(v) < min_sections]


def capped_projection(v_prev, v_last, doublings):
    """Amendment 4 review: the last observed per-doubling gain (v_last - v_prev), halved at each
    further doubling: v_last + gain * (1 - 0.5 ** doublings)."""
    return v_last + (v_last - v_prev) * (1 - 0.5 ** doublings)


def advisory(at_target, slope):
    """Amendment 4 review's advisory flag (it pauses nothing): the seed-averaged projected point at
    20,311 above 0, or a slope that is not negative."""
    if at_target is None or slope is None:
        return None
    return "PROJECTED ABOVE CONSTANT" if (at_target[0] > 0 or slope[0] >= 0) else None
CURVE_NS = (1250, 2500, 5000)
CURVE_ARMS = ("Dstem",)
CURVE_TARGET_N = 20_311


def curve_subsets(pilot_rows):
    """Amendment 4's nested training subsets: 2,500 of the pilot's 5k train examples, stratified by
    band and amp (seed 20261084), and 1,250 of those 2,500 the same way (seed 20261085).
    -> {n: set of example ids} (5,000 included)."""
    five = [r for r in pilot_rows if not r.get("early_stop")]
    s2 = stratified_pick(five, 2500, CURVE_SEEDS[2500])
    s1 = stratified_pick(s2, 1250, CURVE_SEEDS[1250])
    return {5000: {r["i"] for r in five}, 2500: {r["i"] for r in s2}, 1250: {r["i"] for r in s1}}


def curve_fit(by_n, x_target=None):
    """Per band, ordinary least squares of a band's mean (E - constant) on log2(n) over the n it
    has, then the band-clustered 90% t interval of the bands' slopes and of their values at
    `x_target` (log2 of 20,311 by default). by_n: {n: {band: value}}.
    -> {slope: (m, lo, hi, bands), at_target: (...), per_band: {band: (slope, at_target)}}."""
    from learn import pretrain_set as PS

    x_target = math.log2(CURVE_TARGET_N) if x_target is None else x_target
    bands = sorted(set.intersection(*(set(v) for v in by_n.values())))
    per = {}
    for b in bands:
        xs = [math.log2(n) for n in sorted(by_n)]
        ys = [by_n[n][b] for n in sorted(by_n)]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        per[b] = (slope, my + slope * (x_target - mx))
    return {"slope": PS.band_t_interval({b: [v[0]] for b, v in per.items()}) if per else None,
            "at_target": PS.band_t_interval({b: [v[1]] for b, v in per.items()}) if per else None,
            "per_band": per}


def probe_reading(at_target):
    """Amendment 4's declared reading on R_in: PAUSE if the extrapolated value's interval lies
    entirely above 0 (the full build projects to MODEL STOP), else CONTINUE."""
    if at_target is None or at_target[3] < 2 or not math.isfinite(at_target[1]):
        return "INCOMPLETE"
    return "PAUSE" if at_target[1] > 0 else "CONTINUE"


def refusals(mixrows, stemrows, ids):
    """The examples refused by either stage."""
    return {i for i in ids if mixrows.get(i, {}).get("refused") or stemrows.get(i, {}).get("refused")}


def pilot_unbuilt(items, mixrows, stemrows):
    """Examples without a mix row, or unrefused without a Mega-53 row (rows decide, not files)."""
    return [r["i"] for r in items if r["i"] not in mixrows
            or (not mixrows[r["i"]].get("refused") and r["i"] not in stemrows)]


def check_run_parity(runs, final_refused, n_train_expected):
    """Every run dropped exactly the final refusal set and trained on the same count. -> [problems]."""
    bad = []
    for r in runs:
        if set(r.get("dropped_refused") or []) != set(final_refused):
            bad.append(f"{r['arm']}-{r['seed']}: dropped {len(r.get('dropped_refused') or [])}, final {len(final_refused)}")
        if r.get("train") != n_train_expected:
            bad.append(f"{r['arm']}-{r['seed']}: trained on {r.get('train')}, expected {n_train_expected}")
    return bad


class StemData:
    """The pilot's stored true mixes and Mega-53 stems in memory (uint8 halves), the arm's inputs
    per batch: D_mix's stem and D_stem's mix zeroed, D_stem's stem augmented (training only)."""

    def __init__(self, rows, arm, root, aug, stem_sep="mega53"):
        import numpy as np

        from learn import pretrain_set as PS
        from learn import song_model as SM

        self.rows, self.arm, self.aug = rows, arm, aug
        n = len(rows)
        self.M = np.zeros((n, 2, 96, 446), np.uint8)
        self.LM = np.zeros((n, 2), np.float32)
        self.S = np.zeros((n, 2, 96, 446), np.uint8) if arm in STEM_ARMS else None
        self.LS = np.zeros((n, 2), np.float32)
        self.ga = np.zeros(n, np.float32)
        for j, r in enumerate(rows):
            d = np.load(ex_path(root, r["i"], "mix"))
            self.M[j, 0], self.M[j, 1], self.LM[j] = d["mA"], d["mB"], d["lufs"]
            self.ga[j] = float(d["gain_db"])
            if self.S is not None:
                e = np.load(ex_path(root, r["i"], stem_sep))
                self.S[j, 0], self.S[j, 1], self.LS[j] = e["sA"], e["sB"], e["lufs"]
        self.cands = merge_candidates(rows) if aug else {}
        self.gpos, self.G = {}, None
        if aug:
            pos = sorted({p for v in self.cands.values() for p, _ in v})
            self.gpos = {p: k for k, p in enumerate(pos)}
            self.G = np.zeros((len(pos), 2, 96, 446), np.uint8)
            for p, k in self.gpos.items():
                d = np.load(PS.example_path(rows[p]["i"]))
                self.G[k, 0], self.G[k, 1] = d["gA"], d["gB"]
        self.centres = mel_centres_hz()
        enc = [SM.encode(r["label"]) for r in rows]
        self.Y = [np.stack(z) for z in zip(*enc)]
        self.masked = 0
        self.applied = {}

    def half_input(self, j, epoch):
        """(stem dB, mix dB, stem LUFS, mix LUFS, half) of row j at an epoch (augmented if training)."""
        from learn import pretrain_set as PS

        r = self.rows[j]
        h = half_of(r["i"], epoch)
        mix = PS.dequant(self.M[j, h])
        lm = float(self.LM[j, h])
        if self.S is None:
            return mix, mix, 0.0, lm, h
        stem, ls = PS.dequant(self.S[j, h]), float(self.LS[j, h])
        if self.aug and epoch >= 0:
            def draw(rng, j=j, h=h, r=r):
                p = merge_partner(rng, self.cands[r["base"]], r["section"])
                q = self.rows[p]
                assert q["split"] == "train" and not q.get("early_stop")
                hh = "AB"[h]
                gain = merge_gain_db(r[f"lufs_{hh}"], float(self.ga[j]), q[f"lufs_{hh}"], float(rng.uniform(*MERGE_DB)))
                return PS.dequant(self.G[self.gpos[p], h]), gain

            stem, ls, ap = augment(r["i"], epoch, stem, ls, mix, lm, draw, self.centres)
            for a in ap:
                self.applied[a] = self.applied.get(a, 0) + 1
        return stem, mix, ls, lm, h

    def batch(self, idx, epoch, dev):
        import numpy as np
        import torch

        from learn import pretrain_set as PS
        from learn import song_model as SM

        idx = np.asarray(idx)
        X, C, H = [], [], []
        for j in idx:
            stem, mix, ls, lm, h = self.half_input(int(j), epoch)
            X.append(np.stack([stem, mix]))
            C.append(SM.cond_vec(self.rows[j]["amp"], self.rows[j]["base"], [ls, lm]))
            H.append(h == 0)
        x = SM.norm_feat(np.stack(X))
        PS.mask_half_a(x, np.array(H))
        c = np.stack(C)
        zero_inputs(x, c, self.arm)
        if epoch >= 0:
            self.masked += int(np.sum(H)) * PS.MASK_A_FRAMES
        y = [torch.tensor(z[idx], device=dev) for z in self.Y]
        return torch.tensor(x, device=dev), torch.tensor(c, device=dev), y


class D0Data:
    """Part C's composition (`CurveData`: leak stem, power-sum mix redrawn every epoch), counting
    the masked frames."""

    def __init__(self, rows):
        from learn import pretrain_set as PS
        from learn import song_bank as B

        lv = json.loads((B.OUT / "levels.json").read_text())
        self.d = PS.CurveData(rows, PS.ratio_values(), lv["summary"]["eval_mix_lufs_median"])
        self.rows = rows
        self.masked = 0
        self.applied = {}

    def batch(self, idx, epoch, dev):
        from learn import pretrain_set as PS

        if epoch >= 0:
            self.masked += sum(half_of(self.rows[int(j)]["i"], epoch) == 0 for j in idx) * PS.MASK_A_FRAMES
        return self.d.batch(idx, epoch, dev)


def model_input(s_u8, m_u8, lufs_s, lufs_m, half, amp, cls, arm):
    """One half's model input from stored-grid (uint8) stem and mix mels and their exact LUFS:
    normalised, half A's first second masked, the conditioning vector, then the arm's zeroing
    (`zero_inputs`). The one path for V_sep readouts and step 4. -> (x [2, 96, frames], c)."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_model as SM

    x = SM.norm_feat(np.stack([PS.dequant(s_u8), PS.dequant(m_u8)]))[None]
    PS.mask_half_a(x, [half == "A"])
    c = SM.cond_vec(amp, cls, [lufs_s, lufs_m])[None]
    zero_inputs(x, c, arm)
    return x[0], c[0]


def readout_tensors(root, vrows, stem_kind, arm):
    """V_sep inputs for an arm: (X, C, Y, who) over both halves, the stored true mix and the
    `stem_kind` stem ('mega53' R_in, 'htdemucs' R_out), exact LUFS, mask and zeroing as in training."""
    import numpy as np

    from learn import song_model as SM

    X, C, Y, who = [], [], [], []
    for r in vrows:
        pm, ps_ = ex_path(root, r["i"], "mix"), ex_path(root, r["i"], stem_kind)
        if not (pm.exists() and ps_.exists()):
            raise SystemExit(f"{r['i']}: a row says built but the features file is missing")
        dm, ds = np.load(pm), np.load(ps_)
        for k, h in enumerate("AB"):
            x, c = model_input(ds[f"s{h}"], dm[f"m{h}"], float(ds["lufs"][k]), float(dm["lufs"][k]), h,
                               r["amp"], r["base"], arm)
            X.append(x), C.append(c), Y.append(SM.encode(r["label"])), who.append(r["i"])
    if not X:
        return None
    return np.stack(X).astype(np.float32), np.stack(C), [np.stack(z) for z in zip(*Y)], who


def readout_kinds(stem_sep="mega53"):
    """(readout, stem kind): R_in reads the stems the arm trained on; R_out is always htdemucs."""
    if stem_sep not in STEM_SEPS:
        raise SystemExit(f"unknown stem separator {stem_sep!r}")
    return (("R_in", stem_sep), ("R_out", "htdemucs"))


def vsep_ready(ctx, root, smoke=False, stem_sep="mega53"):
    """{readout: rows} when V_sep is built (mix, Mega-53 and htdemucs for every unrefused
    example); None otherwise (smoke: whatever is built)."""
    mixrows = build_rows(root, "vsep", "mix")
    out = {}
    for name, kind in readout_kinds(stem_sep):
        st = build_rows(root, "vsep", kind)
        ok = [r for r in ctx.parts["vsep"] if r["i"] in mixrows and not mixrows[r["i"]].get("refused")
              and r["i"] in st and not st[r["i"]].get("refused")]
        pending = [r for r in ctx.parts["vsep"] if r["i"] not in mixrows or (r["i"] not in st and not mixrows[r["i"]].get("refused"))]
        if pending and not smoke:
            return None
        out[name] = ok
    return out


def evaluate_readouts(net, ctx, root, arm, dev, smoke=False, stem_sep="mega53"):
    from learn import pretrain_set as PS

    ready = vsep_ready(ctx, root, smoke, stem_sep)
    if ready is None:
        return None
    res = {}
    for name, kind in readout_kinds(stem_sep):
        val = readout_tensors(root, ready[name], kind, arm)
        if val is None:
            res[name] = {}
            continue
        per, nll, extra = PS.evaluate(net, val, dev)
        res[name] = {"per_example": per, "nll": nll, "switch_error": extra["switch_error"],
                     "mic_agreement": extra["mic_agreement"]}
    return res


def grad_norm(params):
    """The global gradient norm, computed by hand (MPS `clip_grad_norm_` has returned NaN here)."""
    import torch

    gs = [p.grad.detach().float().pow(2).sum() for p in params if p.grad is not None]
    return torch.sqrt(torch.stack(gs).sum()) if gs else torch.tensor(0.0)


def train_arm(data, tr, es, seed, dev, log, epochs=MAX_EPOCHS, build=None, loss=None):
    """Part C's recipe (`pretrain_set.train_one`): Adam 1e-3, batch 64, one half per example per
    epoch, gradients scaled to norm 5, early stopping on the early-stopping loss (patience 4), at
    most `epochs`; an epoch skipping more than 5% of its steps aborts. `build` and `loss` default to
    part C's network and loss (T3's full space passes its own). -> (best state, best epoch)."""
    import numpy as np
    import torch

    from learn import pretrain_set as PS
    from learn import song_model as SM

    build = build or PS.build_net
    loss_fn = loss or SM.loss_fn
    torch.manual_seed(seed)
    net = build().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=PS.LR)
    best, bad, state, best_ep = math.inf, 0, None, None
    rng = np.random.default_rng(seed)
    for epoch in range(epochs):
        net.train()
        t0 = time.time()
        order = rng.permutation(tr)
        tl, skipped, steps = [], 0, 0
        for j in range(0, len(order), PS.BATCH):
            x, c, y = data.batch(order[j:j + PS.BATCH], epoch, dev)
            loss = loss_fn(net(x, c), *y)
            opt.zero_grad()
            loss.backward()
            g = grad_norm(net.parameters())
            steps += 1
            if torch.isfinite(g) and torch.isfinite(loss):
                for q in net.parameters():
                    if q.grad is not None:
                        q.grad.mul_(min(1.0, 5.0 / (float(g) + 1e-9)))
                opt.step()
                tl.append(float(loss))
            else:
                skipped += 1
        net.eval()
        with torch.no_grad():
            el = []
            for j in range(0, len(es), PS.BATCH):
                x, c, y = data.batch(es[j:j + PS.BATCH], -1, dev)          # one fixed draw, never augmented
                el.append(float(loss_fn(net(x, c), *y)))
        v = sum(el) / max(1, len(el))
        dt = max(time.time() - t0, 1e-9)
        mem = None
        if dev.type == "mps":
            mem = round(torch.mps.driver_allocated_memory() / 1e9, 2)
        log.append({"epoch": epoch, "train": sum(tl) / max(1, len(tl)), "early_stop": v, "seconds": round(dt, 1),
                    "samples_per_s": round(len(order) / dt, 1), "skipped_steps": skipped, "steps": steps,
                    "mps_driver_gb": mem})
        print(log[-1], flush=True)
        if skipped > PS.MAX_SKIP_SHARE * max(1, steps):
            raise PS.StepsSkipped(f"epoch {epoch}: {skipped} of {steps} steps non-finite")
        if math.isfinite(v) and v < best - 1e-4:
            best, bad, best_ep = v, 0, epoch
            state = {k: t.detach().cpu().clone() for k, t in net.state_dict().items()}
        else:
            bad += 1
            if bad >= PS.PATIENCE:
                break
    if state is None or not math.isfinite(best):
        raise PS.StepsSkipped("no finite early-stopping loss in any epoch")
    net.load_state_dict(state)
    net.eval()
    return net, state, best_ep, best


def run_path(root, arm, n, seed, stem_sep="mega53"):
    """A run's record (the pilot's under pilot/runs, step 3's under full/runs); xlance_g-stem runs
    get their own name, so Mega-53 runs are never overwritten."""
    suffix = "" if stem_sep == "mega53" else f"-{stem_sep}"
    return root / ("full" if str(n) == "full" else "pilot") / "runs" / f"{arm}-{n}-{seed}{suffix}.json"


def train_stem_sep(arm, sep):
    """train --sep: which stems the stem arms read (default Mega-53); other arms take no --sep."""
    stem_sep = sep or "mega53"
    if stem_sep not in STEM_SEPS:
        raise SystemExit(f"train --sep must be one of {STEM_SEPS}")
    if stem_sep != "mega53" and arm not in STEM_ARMS:
        raise SystemExit(f"--sep {stem_sep} is for the stem arms {STEM_ARMS}")
    return stem_sep


def cmd_train(args):
    import resource

    import numpy as np
    import torch

    from learn import pretrain_set as PS

    if args.epochs and not 0 < args.epochs <= MAX_EPOCHS:
        raise SystemExit(f"--epochs must be 1-{MAX_EPOCHS}")
    if args.n == "full":
        return train_full(args)
    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    if args.seed not in TRAIN_SEEDS and not args.smoke:
        raise SystemExit(f"the pilot's seeds are {TRAIN_SEEDS}")
    stem_sep = train_stem_sep(args.arm, args.sep)
    require_amendment2(stem_sep, f"train --n {args.n}")
    n_train = int(args.n)
    if n_train != N_PILOT_TRAIN and args.arm not in CURVE_ARMS:
        raise SystemExit(f"--n {args.n} is amendment 4's curve probe: arms {CURVE_ARMS} only")
    root = out_root(args)
    rp = run_path(root, args.arm, args.n, args.seed, stem_sep)
    if rp.exists():
        print(f"{rp.name} exists: nothing to do")
        return
    ctx = Ctx()
    rows, dropped = pilot_examples(ctx, root, args.arm, args.smoke, stem_sep)
    if n_train != N_PILOT_TRAIN:                          # amendment 4: a nested subset of the 5k
        sub = curve_subsets(ctx.parts["pilot"])[n_train]
        rows = [r for r in rows if r["early_stop"] or r["i"] in sub]
        dropped = [i for i in dropped if ctx.rows[i]["early_stop"] or i in sub]
        bad = merge_pool_problems([r for r in rows if not r["early_stop"]])
        if bad and not args.smoke:
            raise SystemExit(f"the subset's merge pool is too small: {bad}")
    tr = np.array([j for j, r in enumerate(rows) if not r["early_stop"]])
    es = np.array([j for j, r in enumerate(rows) if r["early_stop"]])
    if not len(tr) or not len(es):
        raise SystemExit(f"{len(tr)} training and {len(es)} early-stopping examples")
    if not args.smoke and len(tr) + len(dropped) - sum(1 for i in dropped if ctx.rows[i]["early_stop"]) != n_train:
        raise SystemExit(f"the training examples do not add up to {n_train:,}")
    torch.set_num_threads(2)
    dev = torch.device("cpu" if os.environ.get("DS_DEVICE") == "cpu" or not torch.backends.mps.is_available() else "mps")
    t_load = time.time()
    data = D0Data(rows) if args.arm == "D0" else StemData(rows, args.arm, root, aug=args.arm == "Dstem", stem_sep=stem_sep)
    print(f"{args.arm} seed {args.seed}: {len(tr)} train, {len(es)} early stopping, {len(dropped)} refused examples "
          f"dropped; loaded in {time.time() - t_load:.0f} s on {dev}", flush=True)
    t0 = time.time()
    for attempt in (1, 2):
        log = []
        data.masked, data.applied = 0, {}
        try:
            net, state, best_ep, best = train_arm(data, tr, es, args.seed, dev, log, args.epochs or epoch_cap(n_train))
            break
        except PS.StepsSkipped as e:
            print(f"attempt {attempt} aborted: {e}", flush=True)
            if dev.type == "mps":
                torch.mps.empty_cache()
            if attempt == 2:
                raise SystemExit(f"TRAIN FAILED {args.arm} {args.seed}: {e}")
    minutes = (time.time() - t0) / 60
    rp.parent.mkdir(parents=True, exist_ok=True)
    mp = rp.with_suffix(".pt")
    torch.save(state, mp)
    readouts = evaluate_readouts(net, ctx, root, args.arm, dev, args.smoke, stem_sep)
    rec = {"plan": "docs/direct-model-stems-plan.md step 2, amendment 1", "arm": args.arm, "n": args.n, "seed": args.seed,
           "stem_sep": stem_sep,
           "train": len(tr), "early_stop": len(es), "dropped_refused": dropped, "attempts": attempt,
           "epochs_run": len(log), "best_epoch": best_ep, "best_early_stop_loss": best, "minutes": round(minutes, 1),
           "examples_per_s": round(len(tr) * len(log) / max(minutes * 60, 1e-9), 1),
           "skipped_steps": sum(e["skipped_steps"] for e in log), "masked_frames": int(data.masked),
           "augmentations_applied": data.applied, "peak_rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2),
           "peak_mps_driver_gb": max((e["mps_driver_gb"] or 0) for e in log), "device": str(dev),
           "max_epochs": args.epochs or epoch_cap(n_train), "smoke": bool(args.smoke), "model": mp.name,
           "model_sha256": hashlib_file(mp), "readouts": readouts, "log": log, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(rp, rec)
    print(f"TRAIN DONE {args.arm} {args.seed}: best epoch {best_ep} of {len(log)}, {minutes:.1f} min"
          + ("" if readouts else "; V_sep not built yet, readouts pending (pilot-report evaluates them)"), flush=True)


def hashlib_file(p):
    import hashlib

    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


# --- the pilot readout -----------------------------------------------------------------------------------

def cmd_pilot_report(args):
    """R_out (unmastered V_sep, htdemucs stem) and R_in (V_sep, Mega-53 stem): E seed-averaged,
    paired per example, band-clustered t over V_sep's bands, Bannockburn and every MUSDB18-tagged
    section left out; amendment 1's rules."""
    root = out_root(args)
    ctx = Ctx()
    runs = {}
    for arm in ARMS:
        for seed in TRAIN_SEEDS:
            r = _load(run_path(root, arm, "5000", seed))
            if r is None:
                continue
            if not r.get("readouts"):
                import torch

                from learn import pretrain_set as PS

                dev = torch.device("cpu" if os.environ.get("DS_DEVICE") == "cpu" or not torch.backends.mps.is_available() else "mps")
                net = PS.build_net()
                net.load_state_dict(torch.load(run_path(root, arm, "5000", seed).with_suffix(".pt"), map_location="cpu"))
                net = net.to(dev).eval()
                r["readouts"] = evaluate_readouts(net, ctx, root, arm, dev, args.smoke)
                if r["readouts"] is None:
                    raise SystemExit("V_sep is not built: no readout yet")
                _save(run_path(root, arm, "5000", seed), r)
            runs.setdefault(arm, []).append(r)
    missing = [f"{a}-{s}" for a in ARMS for s in TRAIN_SEEDS if not any(x["seed"] == s for x in runs.get(a, []))]
    if missing and not args.smoke:
        raise SystemExit(f"runs missing: {missing}")
    pm, pst = build_rows(root, "pilot", "mix"), build_rows(root, "pilot", "mega53")
    pilot_ids = {r["i"] for r in ctx.parts["pilot"]}
    final = refusals(pm, pst, pilot_ids)
    n_tr = sum(1 for r in ctx.parts["pilot"] if not r["early_stop"] and r["i"] not in final)
    bad = check_run_parity([x for rs in runs.values() for x in rs], final, n_tr)
    if pilot_unbuilt(ctx.parts["pilot"], pm, pst):
        bad.append("the pilot's stem stage is not complete")
    if bad and not args.smoke:
        raise SystemExit("arms did not train on the same examples: " + "; ".join(bad))
    mixrows = build_rows(root, "vsep", "mix")
    band_of = {str(r["i"]): r["band"] for r in ctx.parts["vsep"]}
    untagged = {str(r["i"]) for r in ctx.parts["vsep"] if not ctx.tag[r["i"]]}
    unmastered = {str(i) for i, m in mixrows.items() if not m.get("refused") and not m.get("mastered")}
    keep = {"R_in": untagged, "R_out": untagged & unmastered}
    from learn import pretrain_set as PS

    per = {(a, ro): PS.seed_avg([x["readouts"][ro]["per_example"] for x in rs], keep[ro])
           for a, rs in runs.items() for ro in ("R_in", "R_out")}
    levels = {f"{a}|{ro}": PS.band_t_interval({b: v for b, v in PS.by_band(p, band_of).items()}) if p else None
              for (a, ro), p in per.items()}
    want = {"Dstem-D0|R_out": ("Dstem", "D0", "R_out"), "Dmix-D0|R_out": ("Dmix", "D0", "R_out"),
            "Dmix-Dstem|R_in": ("Dmix", "Dstem", "R_in"), "Dstem-Dstem-noaug|R_in": ("Dstem", "Dstem-noaug", "R_in")}
    beside = {"Dstem-D0|R_in": ("Dstem", "D0", "R_in"), "Dmix-D0|R_in": ("Dmix", "D0", "R_in"),
              "Dmix-Dstem|R_out": ("Dmix", "Dstem", "R_out"), "Dstem-Dstem-noaug|R_out": ("Dstem", "Dstem-noaug", "R_out")}
    thr = PS._load(PS.OUT / "scope-threshold.json")                     # part C's frozen scope line
    scope_in = {str(r["i"]) for r in ctx.parts["vsep"] if not PS.is_beyond(r, thr)}
    con = {}
    for k, (a, b, ro) in {**want, **beside}.items():
        pa, pb = per.get((a, ro)), per.get((b, ro))
        con[k] = paired(pa, pb, band_of, keep[ro]) if pa and pb else None
    for k, (a, b, ro) in want.items():                                  # descriptive: part C's keep_in rule
        pa, pb = per.get((a, ro)), per.get((b, ro))
        con[f"scope_in {k}"] = paired(pa, pb, band_of, keep[ro] & scope_in) if pa and pb else None
    dec, aug, why = pilot_rules({k: con[k] for k in want})
    out = {"plan": "docs/direct-model-stems-plan.md step 2, amendment 1 rules", "levels": levels, "contrasts": con,
           "deciding": list(want), "decision": dec, "augmentation_kept": aug, "reasons": why,
           "examples": {ro: len(keep[ro]) for ro in keep}, "scope_in_examples": len(scope_in),
           "parity_problems": bad, "final_refused": sorted(final),
           "left_out_tagged": sum(1 for r in ctx.parts["vsep"] if ctx.tag[r["i"]]),
           "runs": {a: [x["seed"] for x in rs] for a, rs in runs.items()}, "smoke": bool(args.smoke),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(root / "pilot" / "pilot-report.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    for k, v in levels.items():
        print(f"E {k:20s} {f(v)}")
    for k, v in con.items():
        print(f"{'*' if k in want else ' '} {k:26s} {f(v)}")
    print("; ".join(why))
    print(f"PILOT {dec}" + ("" if aug else " (augmentation dropped)"))



# =====================================================================================================
# Step 3 (the full models, zero judged renders) and step 4 (the decision test on stage F)
# =====================================================================================================

FULL_SEEDS = (20261042, 20261043, 20261044)
N_FULL_TRAIN = POOL_EXPECT["train"]                 # 20,311
N_FULL_ES = POOL_EXPECT["early_stop"]               # 1,000
AMENDMENT2_IN_FORCE = True                          # the X-LANCE build (amendment 2): in force, user 2026-10-21
STEP_SEP = "xlance_g"                               # amendment 2: the full build's, step 3's and step 4's stems
PILOT_SEP = "mega53"                                # the pilot's (amendment 1); its runs and readouts stay on it
STEP4_REPEAT_SEED = 20261077
STEP4_REPEAT_N = 6
STEP4_REPEAT_TOL = 1e-3                             # |log| of S's fresh judge against the stored one
STEP4_CAP = 400
STEP4_ARMS = ("D", "D0")
PARITY_SEED = 20261082                              # step 4's parity draw (set here; the plan gave none)
PARITY_N = 20
PARITY_LUFS_TOL = 0.01                              # the mix's half LUFS
PARITY_STEM_LUFS_TOL = 0.03                         # amendment 3: the stem's, from measured repeatability
STEP4_ROWS = ("all", "no_high_dir", "f_song", "unseen_by_part_c", "without_any_musdb")
STEP4_FIXED = ("S", "H", "M", "D", "D0")            # the directions every D contrast reads
STEP4_CONTRASTS = {"D-S": ("D", "S"), "D-D0": ("D", "D0"), "D-H": ("D", "H"), "D-M": ("D", "M"),
                   "D-D_existing": ("D", "D_existing"), "D-XO": ("D", "XO"), "D-YT": ("D", "YT"),
                   "D0-S": ("D0", "S")}
STEP4_DECIDING = "D-S"
KA_ITEM = {"s1": 1, "s2": 1, "s3": 3, "s4": 3}      # B1's single-guitar items: item 1 (s1, s2), the switch item 3 (s3, s4)


# --- pure: which models, the build's state ---------------------------------------------------------------

def d_arm(report, smoke=False):
    """Step 3's D from the pilot's verdict: PILOT STEM -> D_stem (its augmentations as rule 4 kept
    them: `Dstem`, or `Dstem-noaug` if rule 4 dropped them); PILOT MIX -> D_mix. Only a real (not
    smoke) pilot-report counts, unless this is a smoke run. SystemExit otherwise."""
    if not report:
        raise SystemExit("step 3 needs pilot/pilot-report.json (PILOT STEM or PILOT MIX)")
    if report.get("smoke") and not smoke:
        raise SystemExit("the pilot-report is a smoke test's: step 3 needs a real one")
    dec = report.get("decision")
    if dec == "STEM":
        return "Dstem" if report.get("augmentation_kept", True) else "Dstem-noaug"
    if dec == "MIX":
        return "Dmix"
    raise SystemExit(f"the pilot read PILOT {dec}: no step 3")


def full_stem_sep(sep):
    """Step 3's and step 4's stems (amendment 2): xlance_g by default; Mega-53 (the fallback) only by
    --sep mega53. D_stem reads them, and every step-3 run (D0 too, which reads no separated stem in
    training) drops the refusals of their stem stage, so its runs carry the separator's name."""
    stem_sep = sep or STEP_SEP
    if stem_sep not in STEM_SEPS:
        raise SystemExit(f"step 3/4 --sep must be one of {STEM_SEPS}")
    require_amendment2(stem_sep, "step 3/4")
    return stem_sep


def step_sep(report, sep, smoke=False):
    """The separator of step 3's build for the pilot's D: `full_stem_sep` when D reads stems
    (PILOT STEM), else none needed (Mega-53, the default names)."""
    return full_stem_sep(sep) if d_arm(report, smoke) in STEM_ARMS else PILOT_SEP


def full_unbuilt(items, mixrows, stemrows, need_stem):
    """Pool examples not yet built: no mix row, or (D_stem) unrefused without a stem row."""
    if need_stem:
        return pilot_unbuilt(items, mixrows, stemrows)
    return [r["i"] for r in items if r["i"] not in mixrows]


def full_counts_ok(rows_kept, dropped_ids, rows_by_i, n_train=N_FULL_TRAIN, n_es=N_FULL_ES):
    """The kept and dropped examples add up to the pool's 20,311 train and 1,000 early stopping.
    -> [problems]."""
    tr = sum(1 for r in rows_kept if not r.get("early_stop"))
    es = sum(1 for r in rows_kept if r.get("early_stop"))
    dtr = sum(1 for i in dropped_ids if not rows_by_i[i].get("early_stop"))
    des = sum(1 for i in dropped_ids if rows_by_i[i].get("early_stop"))
    bad = []
    if tr + dtr != n_train:
        bad.append(f"train: {tr} kept + {dtr} refused != {n_train}")
    if es + des != n_es:
        bad.append(f"early stopping: {es} kept + {des} refused != {n_es}")
    return bad


# --- pure: the ensemble readout --------------------------------------------------------------------------

def seed_vs_ensemble(o, cont, sw, mics, cm, swm, km):
    """One seed against the ensemble answer in knob space: (mean |top mean - ensemble| over the
    labelled continuous dims, switch agreement, mic agreement); NaN where nothing is labelled."""
    import numpy as np

    cm, swm, km = (np.asarray(m, bool) for m in (cm, swm, km))
    d = float(np.abs(top(o[0], o[1]) - np.asarray(cont, np.float64))[cm].mean()) if cm.any() else math.nan
    s = float(((np.asarray(o[3]) > 0) == np.asarray(sw, bool))[swm].mean()) if swm.any() else math.nan
    m = np.array([int(np.argmax(z)) for z in o[4]])
    k = float((m == np.asarray(mics))[km].mean()) if km.any() else math.nan
    return d, s, k


def ensemble_error(cont, c, cm):
    """The ensemble answer's continuous error against a label (E's metric)."""
    import numpy as np

    cm = np.asarray(cm, bool)
    return float(np.abs(np.asarray(cont, np.float64) - np.asarray(c, np.float64))[cm].mean())


def label_medians(rows, encode):
    """The constant predictor: per (amp, base class), each continuous dim's median over the
    training labels that set it (NaN where none does). -> {(amp, base): array}."""
    import numpy as np

    by = {}
    for r in rows:
        c, cm = encode(r["label"])[:2]
        by.setdefault((r["amp"], r["base"]), []).append((np.asarray(c, np.float64), np.asarray(cm, bool)))
    out = {}
    for k, v in by.items():
        C = np.stack([c for c, _ in v])
        M = np.stack([m for _, m in v])
        med = np.full(C.shape[1], np.nan)
        for j in range(C.shape[1]):
            if M[:, j].any():
                med[j] = float(np.median(C[M[:, j], j]))
        out[k] = med
    return out


def const_error(med, c, cm):
    """The constant predictor's error on one label (dims without a median count as 0.5 off-centre:
    never the case for a labelled dim of a trained amp and class, asserted by the caller)."""
    import numpy as np

    cm = np.asarray(cm, bool)
    if np.isnan(np.asarray(med)[cm]).any():
        raise SystemExit("a labelled dim has no training median")
    return float(np.abs(np.asarray(med) - np.asarray(c, np.float64))[cm].mean())


def model_stop(iv):
    """D - constant on R_in (paired, band-clustered): OK if the interval lies entirely below 0, else
    STOP. Step 3's early stop as first declared; amendment 5's E check (descriptive) reads it too.
    iv = (mean, lo, hi, bands) or None."""
    if iv is None or iv[2] is None or not math.isfinite(iv[2]) or iv[3] < 2:
        return "STOP"
    return "OK" if iv[2] < 0 else "STOP"


def ensemble_flag(decision, ens_iv, what="the ensemble's"):
    """A flag (not a rule) when the deciding reading says MODEL OK but another reading's (`what`;
    by default the ensemble's) D - constant interval on R_in does not also lie entirely below 0."""
    if decision == "OK" and model_stop(ens_iv) != "OK":
        return (f"{what} D - constant on R_in does not clear 0 "
                + ("(n/a)" if ens_iv is None else f"({ens_iv[0]:+.4f} [{ens_iv[1]:+.4f}, {ens_iv[2]:+.4f}])"))
    return None


def per_example_mean(d):
    """{i: [values]} -> {i: mean} (the halves of an example averaged)."""
    return {i: sum(v) / len(v) for i, v in d.items() if v}


# --- pure: amendment 5's readout (the summary E rewards) -------------------------------------------------

READOUT_RULE = "amendment 5"           # A1 + A2 + A3: the declared answer of step 3 and step 4
MEDIAN_STEPS = 40                      # bisection steps on a bracket at most 1 wide: about 1e-12
READOUT_CHUNK = 64                     # examples per input chunk (inputs built per chunk: low memory)
READOUT_CHECK_SEED = 20261086          # amendment 5's sanity check: the early-stopping sections in two folds
READOUT_TAGS = ("A1+A2+A3", "A1+A2", "A1", "top", "top ensemble")   # the declared answer first, then beside it
# Amendment 5 (user, 2026-10-21): the knobs of a feature switched off in the TRUE label are all one setting,
# so they leave E (and the constant's medians and the pull's fit). The only on/off gate in the labelled space
# (knob_ceiling.space): the left cab is already out of the space when S has it off; the amp switches change
# the voicing and turn no knob off. The right mic leaves the (descriptive) mic agreement the same way.
SILENT_GATES = {"cabParameters/rightCabActive": ("cabParameters/rightCabPosition", "cabParameters/rightCabDistance",
                                                 "cabParameters/rightCabMicLevel", "cabParameters/rightMicType")}


def silent_masks(Y, cont=None, sw=None, cat=None):
    """Amendment 5: encoded labels (`song_model.encode`'s six arrays, one example or stacked) with the
    continuous and mic masks of every feature switched off in the true label set to 0. -> a new list;
    the inputs are not changed (training never reads this)."""
    import numpy as np

    from learn import song_model as SM

    cont, sw, cat = cont or SM.CONT, sw or SM.SW, cat or SM.CAT
    c, cm, s, sm, k, km = Y
    cm, km = np.array(cm, copy=True), np.array(km, copy=True)
    for switch, gated in SILENT_GATES.items():
        if switch not in sw:
            continue
        j = sw.index(switch)
        off = (np.asarray(sm)[..., j] > 0) & (np.asarray(s)[..., j] < 0.5)
        for name in gated:
            if name in cont:
                cm[..., cont.index(name)] = np.where(off, 0, cm[..., cont.index(name)])
            if name in cat:
                km[..., cat.index(name)] = np.where(off, 0, km[..., cat.index(name)])
    return [c, cm, s, sm, k, km]


def encode_audible(label):
    """`song_model.encode` with amendment 5's silent masks: what the constant's medians and E read."""
    from learn import song_model as SM

    return tuple(silent_masks(list(SM.encode(label))))


def audible(name, settings):
    """False for a knob of a feature switched off in `settings` ({'module/key': stored value})."""
    for switch, gated in SILENT_GATES.items():
        if name in gated and str(settings.get(switch, "true")).lower() in ("false", "0"):
            return False
    return True


def mixture_median(logpi, mu, ls, steps=MEDIAN_STEPS):
    """A1: per dim, the median of a diagonal Gaussian mixture (log weights [..., K], means and log-sds
    [..., K, n]), by bisection between the smallest and largest component mean (the mixture's CDF is
    at most 0.5 at the one and at least 0.5 at the other), clipped to [0, 1]. -> [..., n]."""
    import numpy as np
    from scipy.special import ndtr

    lp = np.asarray(logpi, np.float64)
    w = np.exp(lp - lp.max(-1, keepdims=True))
    w = (w / w.sum(-1, keepdims=True))[..., None]
    mu = np.asarray(mu, np.float64)
    sd = np.exp(np.asarray(ls, np.float64))
    lo, hi = mu.min(-2), mu.max(-2)
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        below = (w * ndtr((mid[..., None, :] - mu) / sd)).sum(-2) < 0.5
        lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
    return np.clip(0.5 * (lo + hi), 0.0, 1.0)


def median_answers(outs, who):
    """A1 and A2 on one readout set. outs: per seed, per row (logpi [K], mu [K, n], ls [K, n], ...);
    who: each row's example (an example's halves are two rows). -> (per seed [rows, n] of A1
    medians, {i: the mean of the medians over the seeds and the example's rows})."""
    import numpy as np

    meds = [mixture_median(np.stack([o[0] for o in so]), np.stack([o[1] for o in so]), np.stack([o[2] for o in so]))
            for so in outs]
    rows = {}
    for n, i in enumerate(who):
        rows.setdefault(i, []).append(n)
    return meds, {i: np.mean([m[n] for m in meds for n in ix], axis=0) for i, ix in rows.items()}


def labels_of(who, Y):
    """{i: (continuous label [n], mask [n])} from the readout's encoded labels (the first row of each example)."""
    out = {}
    for n, i in enumerate(who):
        out.setdefault(i, (Y[0][n], Y[1][n]))
    return out


def fit_pull(d, r, n=None):
    """A3 for one knob in one cell: b minimising sum_i |b d_i - r_i| / n_i (d = answer - constant, r = label
    - constant, n_i = the example's audible labelled dims, default 1), i.e. the weighted median of r/d
    with weights |d| / n. Summed over a cell's knobs this is the fitting set's example-mean E. The loss
    is convex in b, so the best b in [0, 1] is the unconstrained one clipped; a flat minimum gives the
    point nearest 0; a model that never leaves the constant gives 0. -> (b in [0, 1], unconstrained b)."""
    import numpy as np

    d, r = np.asarray(d, np.float64), np.asarray(r, np.float64)
    n = np.ones(len(d)) if n is None else np.asarray(n, np.float64)
    nz = np.abs(d) > 1e-12
    if not nz.any():
        return 0.0, 0.0
    t, w = r[nz] / d[nz], np.abs(d[nz]) / n[nz]
    o = np.argsort(t, kind="stable")
    t, w = t[o], w[o]
    cw = np.cumsum(w)
    half, tol = cw[-1] / 2, 1e-12 * cw[-1]
    k = min(int(np.searchsorted(cw, half - tol)), len(t) - 1)
    lo = float(t[k])
    hi = float(t[k + 1]) if abs(cw[k] - half) <= tol and k + 1 < len(t) else lo
    b_unc = lo if lo > 0 else (hi if hi < 0 else 0.0)
    return min(1.0, max(0.0, b_unc)), b_unc


def fit_pull_table(ans, lab, cell_of, med):
    """A3's weights per knob x amp x base class, fitted on one set: ans {i: answer}, lab {i: (label,
    mask)}, cell_of {i: (amp, base)}, med {(amp, base): the constant}. Each example's terms weigh
    1 / its scored dims, so the fit minimises the set's example-mean E under `lab`'s masks.
    -> {cell: {"b": [n], "b_unconstrained": [n], "examples": count}} (NaN where no example labels the knob)."""
    import numpy as np

    by = {}
    for i in ans:
        by.setdefault(cell_of[i], []).append(i)
    out = {}
    for cell, ids in sorted(by.items()):
        n = len(ans[ids[0]])
        b, bu = np.full(n, np.nan), np.full(n, np.nan)
        c0 = np.asarray(med[cell], np.float64)
        for j in range(n):
            use = [i for i in ids if lab[i][1][j] > 0]
            if not use:
                continue
            if not math.isfinite(c0[j]):
                raise SystemExit(f"{cell}: a labelled dim has no training median")
            b[j], bu[j] = fit_pull([ans[i][j] - c0[j] for i in use], [float(lab[i][0][j]) - c0[j] for i in use],
                                   [float(np.sum(np.asarray(lab[i][1]) > 0)) for i in use])
        out[cell] = {"b": b, "b_unconstrained": bu, "examples": len(ids)}
    return out


def pull(ans, const, b):
    """A3: c + b (answer - c) per dim; the answer unchanged where b or c is not finite (dims outside the
    amp's space)."""
    import numpy as np

    a, c, b = (np.asarray(v, np.float64) for v in (ans, const, b))
    ok = np.isfinite(b) & np.isfinite(c)
    return np.where(ok, c + np.where(ok, b, 0.0) * (a - np.where(ok, c, 0.0)), a)


def cell_b(table, cell, mask):
    """The cell's b, and how many labelled dims have no fitted b (they read b = 0, the constant)."""
    import numpy as np

    m = np.asarray(mask) > 0
    t = table.get(cell)
    if t is None:
        return np.zeros(len(m)), int(m.sum())
    b = np.asarray(t["b"], np.float64)
    gap = m & ~np.isfinite(b)
    return np.where(gap, 0.0, b), int(gap.sum())


def score_medians(outs, who, Y, cell_of, med, table):
    """Amendment 5's readouts per example: 'A1' per seed (each half's median, E halves averaged),
    'A1+A2' (one answer, the mean of the medians over seeds and halves), 'A1+A2+A3' (that answer pulled
    toward the cell's constant by the cell's b). -> ({tag: {i: E}, 'A1': [{i: E}] per seed}, {i: A1+A2
    answer}, labels, gaps: labelled dims without a fitted b)."""
    meds, ans = median_answers(outs, who)
    lab = labels_of(who, Y)
    a1 = [{} for _ in meds]
    for n, i in enumerate(who):
        for s, m in enumerate(meds):
            a1[s].setdefault(i, []).append(ensemble_error(m[n], Y[0][n], Y[1][n]))
    pulled, gaps = pulled_errors(ans, lab, cell_of, med, table, list(ans))
    a1a2 = {i: ensemble_error(th, *lab[i]) for i, th in ans.items()}
    return {"A1": [per_example_mean(d) for d in a1], "A1+A2": a1a2, "A1+A2+A3": pulled}, ans, lab, gaps


def score_all(outs, who, Y, cell_of, med, table):
    """Every reading of one model on one set (E over Y's masks): the old top-component ones
    (`score_readout`) and amendment 5's (`score_medians`). -> (scores, A1+A2 answers, labels, gaps)."""
    sc = score_readout(outs, who, Y)
    new, ans, lab, gaps = score_medians(outs, who, Y, cell_of, med, table)
    sc.update(new)
    return sc, ans, lab, gaps


def const_errors(rows, med, encode):
    """The constant predictor's E per example over `encode`'s mask. -> {i: E}."""
    return {r["i"]: const_error(med[(r["amp"], r["base"])], *encode(r["label"])[:2]) for r in rows}


def pulled_errors(ans, lab, cell_of, med, table, ids):
    """E of A1+A2+A3 on `ids` under a given weight table. -> ({i: E}, gaps)."""
    out, gaps = {}, 0
    for i in ids:
        c, cm = lab[i]
        b, g = cell_b(table, cell_of[i], cm)
        gaps += g
        out[i] = ensemble_error(pull(ans[i], med[cell_of[i]], b), c, cm)
    return out, gaps


def band_crossfit(ans, lab, cell_of, med, band_of):
    """Descriptive (amendment 5): A1+A2+A3 with b fitted on every other band of the same set and scored
    on the left-out band. -> ({i: E}, gaps)."""
    out, gaps = {}, 0
    for band in sorted({band_of[i] for i in ans}):
        fit = {i: a for i, a in ans.items() if band_of[i] != band}
        table = fit_pull_table(fit, lab, cell_of, med)
        e, g = pulled_errors(ans, lab, cell_of, med, table, [i for i in ans if band_of[i] == band])
        out.update(e)
        gaps += g
    return out, gaps


def pull_summary(table):
    """The fitted weights in brief: knob x cell weights fitted, median b, shares at 0 and at 1, and how
    many unconstrained b lie above 1 or below 0."""
    import numpy as np

    b = np.concatenate([np.asarray(t["b"], np.float64) for t in table.values()]) if table else np.zeros(0)
    u = np.concatenate([np.asarray(t["b_unconstrained"], np.float64) for t in table.values()]) if table else np.zeros(0)
    b, u = b[np.isfinite(b)], u[np.isfinite(u)]
    if not len(b):
        return {"fitted": 0}
    return {"fitted": int(len(b)), "median_b": float(np.median(b)), "share_b_0": float(np.mean(b == 0)),
            "share_b_1": float(np.mean(b == 1)), "unconstrained_above_1": int(np.sum(u > 1)),
            "unconstrained_below_0": int(np.sum(u < 0)), "median_unconstrained": float(np.median(u))}


def _num_list(v):
    return [None if not math.isfinite(float(x)) else float(x) for x in v]


def _arr(v):
    import numpy as np

    return np.array([np.nan if x is None else x for x in v], np.float64)


def table_json(table):
    """A weight table as JSON: cells 'amp|base', NaN as null."""
    return {f"{a}|{c}": {"b": _num_list(t["b"]), "b_unconstrained": _num_list(t["b_unconstrained"]),
                         "examples": t["examples"]} for (a, c), t in table.items()}


def table_from_json(d):
    """The inverse of `table_json`. -> {(amp, base): {"b": array, "b_unconstrained": array, "examples": n}}."""
    return {tuple(k.split("|")): {"b": _arr(v["b"]), "b_unconstrained": _arr(v["b_unconstrained"]),
                                  "examples": v["examples"]} for k, v in d.items()}


def medians_json(med):
    return {f"{a}|{c}": _num_list(v) for (a, c), v in med.items()}


def medians_from_json(d):
    return {tuple(k.split("|")): _arr(v) for k, v in d.items()}


def section_folds(rows, seed=READOUT_CHECK_SEED):
    """Amendment 5's sanity check: the early-stopping sections sorted, shuffled by the seed, the first
    half fold 0, the rest fold 1. -> {i: fold}."""
    secs = sorted({r["section"] for r in rows})
    random.Random(seed).shuffle(secs)
    f0 = set(secs[:len(secs) // 2])
    return {r["i"]: 0 if r["section"] in f0 else 1 for r in rows}


def run_rows(nets, rows, make, chunk=READOUT_CHUNK, batch=128):
    """`run_nets` (in batches of `batch` rows) over rows in chunks; make(rows) -> (X, C, Y, who) builds each
    chunk's inputs, so only one chunk's inputs are held. -> (outs per seed, who, Y)."""
    import numpy as np

    outs, who, ys = [[] for _ in nets], [], []
    for j in range(0, len(rows), chunk):
        X, C, Y, w = make(rows[j:j + chunk])
        o = run_nets(nets, X, C, batch)
        for k in range(len(nets)):
            outs[k] += o[k]
        who += list(w)
        ys.append(Y)
        del X, C
    return outs, who, ([np.concatenate([y[k] for y in ys]) for k in range(len(ys[0]))] if ys else [])


# --- pure: step 4's renders ------------------------------------------------------------------------------

def step4_expected(n_groups=63, n_dirs=126, arms=len(STEP4_ARMS), repeat=STEP4_REPEAT_N):
    """One priming render per (part, amp) group, each arm once per direction, the repeat checks."""
    return n_groups + n_dirs * arms + repeat


def step4_group_renders(repeat, arms=len(STEP4_ARMS), directions=2):
    return 1 + arms * directions + (1 if repeat else 0)


def step4_repeat_groups(groups, n=STEP4_REPEAT_N, seed=STEP4_REPEAT_SEED):
    """The repeat-check groups: `random.Random(20261077)` over the sorted (part, amp) groups."""
    return sorted(random.Random(seed).sample(sorted(groups), n))


def deviation(new, stored):
    """|log new/stored|; 0 when both are refusals, inf when only one is (`local_objective.deviation`)."""
    def pos(x):
        return isinstance(x, (int, float)) and math.isfinite(x) and x > 0

    if not pos(new) and not pos(stored):
        return 0.0
    if not (pos(new) and pos(stored)):
        return math.inf
    return abs(math.log(new / stored))


def run_group(rr, g, settings, repeat, stored_judge, judge, keep=None, tol=STEP4_REPEAT_TOL,
              directions=(("A", "B"), ("B", "A")), arms=STEP4_ARMS):
    """One (part, amp) group of step 4: one discarded priming render at S (a new DI or amp), on a
    repeat group S re-rendered and judged against the stored judge (a miss stops the group before
    any arm renders), then each arm's answer once per direction through the measure DI, judged on
    both halves. g: {sel, S, di, di32, ref, lag}; settings: {arm: {search half: settings}};
    keep(arm, search, y): optional (the kept audio). -> the group's record."""
    n0 = rr.count
    rr.render(g["di32"], g["sel"], g["S"])                                  # priming, discarded
    rec = {"primes": 1, "judge": {}, "status": "running"}
    if repeat:
        j = judge(g["ref"], rr.render(g["di32"], g["sel"], g["S"]), g["di"], g["lag"])
        dev = max(deviation(j[h], stored_judge[h]) for h in ("A", "B"))
        rec["repeat"] = {"S": j, "stored": stored_judge, "dev": dev}
        if not dev <= tol:
            rec.update(status="stopped", renders=rr.count - n0,
                       why=f"S's judge moved {dev:.5f} from the stored (tolerance {tol})")
            return rec
    for arm in arms:
        for search, _ in directions:
            y = rr.render(g["di32"], g["sel"], settings[arm][search])
            rec["judge"][f"{arm}|{search}"] = judge(g["ref"], y, g["di"], g["lag"])
            if keep:
                keep(arm, search, y)
    rec.update(status="done", renders=rr.count - n0)
    return rec


def parity_ok(shares, lufs_diffs, share=MATCH_SHARE, tol=PARITY_LUFS_TOL, explained=None):
    """Step 4's parity: every rebuilt half's stem and mix mels within one 0.5-dB step of the stored
    features on 99% of cells, and every half LUFS within 0.01 LU, or (amendment 3) a miss explained
    by the one block nearest the relative gate (`explained`, parallel to `lufs_diffs`)."""
    explained = explained or [False] * len(lufs_diffs)
    return (bool(shares) and min(shares) >= share
            and all(d <= tol or bool(e) for d, e in zip(lufs_diffs, explained)))


GATE_MARGIN_LU = 0.05                 # amendment 3: the toggled block sits within 0.05 LU of the relative gate


def gate_toggle(block_lufs, stored, tol=PARITY_LUFS_TOL, margin=GATE_MARGIN_LU, abs_gate=-70.0):
    """Amendment 3 (post hoc, after the first real parity run): BS.1770's integrated loudness from
    its gating blocks (`pyloudnorm`: mono, blocks above -70 LUFS, relative gate 10 LU under their
    mean power, strictly above both gates), and the same with the single block nearest the
    relative gate toggled in or out. A half that misses `stored` by more than `tol` passes only if
    that block is within `margin` LU of the gate and the toggled loudness is within `tol` of it.
    -> {own, gate, block, gate_margin, toggled, own_diff, toggled_diff, explained}."""
    import numpy as np

    l = np.asarray(block_lufs, np.float64)
    z = 10 ** ((l + 0.691) / 10)
    above = l >= abs_gate

    def integ(mask):
        return float(-0.691 + 10 * np.log10(z[mask].mean())) if mask.any() else -math.inf

    gate = integ(above) - 10.0
    inc = (l > gate) & (l > abs_gate)
    own = integ(inc)
    out = {"own": own, "gate": gate, "block": None, "gate_margin": None, "toggled": None,
           "own_diff": abs(own - stored), "toggled_diff": None, "explained": False}
    cand = np.flatnonzero(above)
    if len(cand):
        k = int(cand[np.argmin(np.abs(l[cand] - gate))])
        alt = inc.copy()
        alt[k] = not alt[k]
        tog = integ(alt)
        out.update(block=k, gate_margin=float(l[k] - gate), toggled=tog, toggled_diff=abs(tog - stored))
        out["explained"] = bool(abs(l[k] - gate) <= margin and abs(tog - stored) <= tol)
    return out


def parity_verdict(rows, stem_tol=PARITY_STEM_LUFS_TOL, mix_tol=PARITY_LUFS_TOL, margin=GATE_MARGIN_LU):
    """Amendment 3's verdict on parity rows (each half: mel shares, LUFS differences and the stored
    gate record per channel): mels within one step on 99% of cells; stem LUFS within 0.03 LU and mix
    LUFS within 0.01 LU, or a miss explained by toggling the block nearest the relative gate (within
    0.05 LU of it, toggled loudness within the same tolerance). Re-derived from the stored numbers,
    so a record can be re-read under the rule. -> dict."""
    ok_rows = [o for o in rows if "refused" not in o]
    shares = [o[k] for o in ok_rows for k in ("share_stem", "share_mix")]
    diffs, expl, unexpl, gated = [], [], [], []
    for o in ok_rows:
        for c, tol in (("stem", stem_tol), ("mix", mix_tol)):
            d, g = o[f"lufs_{c}_diff"], o.get(f"gate_{c}") or {}
            e = (d > tol and g.get("gate_margin") is not None and abs(g["gate_margin"]) <= margin
                 and g.get("toggled_diff") is not None and g["toggled_diff"] <= tol)
            diffs.append(d <= tol or e)
            expl.append(e)
            if e:
                gated.append(f"{o['i']}{o['half']} {c}")
            else:
                unexpl.append(d)
    ok = (bool(shares) and min(shares) >= MATCH_SHARE and all(diffs) and len(ok_rows) == len(rows))
    return {"ok": ok, "explained_by_gate": gated, "worst_share": min(shares) if shares else None,
            "worst_lufs_diff": max((o[k] for o in ok_rows for k in ("lufs_stem_diff", "lufs_mix_diff")), default=None),
            "worst_unexplained_lufs_diff": max(unexpl, default=None), "refused": len(rows) - len(ok_rows),
            "rule": (f"amendment 3 (post hoc): mels within one 0.5-dB step on 99% of cells; stem LUFS within "
                     f"{stem_tol} LU, mix LUFS within {mix_tol} LU, or a miss explained by toggling the one gating "
                     f"block within {margin} LU of the relative gate")}


def parity_line(v):
    return (f"PARITY {'OK' if v['ok'] else 'FAIL'} (under amendment 3, a post-hoc rule): worst share "
            f"{v['worst_share']}, worst LUFS diff {v['worst_lufs_diff']}, worst unexplained LUFS diff "
            f"{v['worst_unexplained_lufs_diff']}; misses explained by the gate: {v['explained_by_gate']}")


def parity_path(root, sep="mega53"):
    """Step 4's parity record per separator: Mega-53's parity.json (amendment 3), parity-xlance_g.json."""
    return step4_dir(root) / ("parity.json" if sep == "mega53" else f"parity-{sep}.json")


def save_parity(root, rec, sep="mega53"):
    pp = parity_path(root, sep)
    old = _load(pp)
    if old is not None:                                   # earlier records are kept, never overwritten
        _save(pp.with_name(f"{pp.stem}-{(old.get('time') or 'old').replace(' ', 'T').replace(':', '')}.json"), old)
    _save(pp, rec)


def block_loudness(x):
    """pyloudnorm's gating-block loudness of a mono signal at 48 kHz (`song_aug.lufs`'s meter)."""
    import numpy as np
    import pyloudnorm

    from learn import song_aug as SA

    m = pyloudnorm.Meter(SA.SR)
    m.integrated_loudness(np.asarray(x, np.float64))
    return [float(v) for v in m.blockwise_loudness]


# --- pure: step 4's report -----------------------------------------------------------------------------

def add_step4_arm(units, arm, value_of):
    """Each unit's held-half distance for a new arm. value_of(u) -> None (not rendered) or the
    distance; a rendered but refused (non-finite) answer scores as S. -> refused count."""
    refused = 0
    for u in units:
        v = value_of(u)
        if v is not None and not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
            v = u["d"].get("S")
            refused += 1
        u["d"][arm] = v
    return refused


def step4_complete(done, statuses, stopped, n_dirs=126, n_groups=63):
    """Step 4 reads only when finished: all 126 directions done, all 63 groups' status done, and no
    STOP.json."""
    return (not stopped and done == n_dirs and len(statuses) == n_groups
            and all(s == "done" for s in statuses))


def p_reading(st):
    """The primary contrast's declared reading: 'closer' (interval entirely below 0), 'worse'
    (entirely above), 'not shown' (contains 0), or 'incomplete'."""
    if not st or st.get("lo90") is None or st.get("hi90") is None:
        return "incomplete"
    if st["hi90"] < 0:
        return "closer"
    if st["lo90"] > 0:
        return "worse"
    return "not shown"


def step4_contrast(units, a, b, filters, rows=STEP4_ROWS, fixed=STEP4_FIXED):
    """a - b (log of the held distances), per part then band-weighted with the 90% band-clustered t
    interval (`arm_a_levers.effects`), on the directions where every fixed arm and a, b score."""
    from learn import arm_a_levers as L
    from learn import song_readout as R

    kept, dropped = R.drop_refused(units, methods=tuple(dict.fromkeys((*fixed, a, b))))
    out = {"directions": len(kept), "dropped": [list(d) for d in dropped], "rows": {}}
    for row in rows:
        sel = [u for u in kept if filters[row](u)]
        out["rows"][row] = L.effects(sel, a, b) if sel else None
    return out


# --- step 3: training -------------------------------------------------------------------------------------

def full_examples(ctx, root, arm, need_stem, smoke=False, stem_sep="mega53"):
    """(rows, dropped): the full band-clean pool (pilot + rest) with every feature this arm needs;
    the refusals of either stage (D's stages) are dropped from every arm alike."""
    mixrows = {**build_rows(root, "pilot", "mix"), **build_rows(root, "rest", "mix")}
    stemrows = {**build_rows(root, "pilot", stem_sep), **build_rows(root, "rest", stem_sep)} if need_stem else {}
    unbuilt = full_unbuilt(ctx.pool, mixrows, stemrows, need_stem)
    if unbuilt and not smoke:
        raise SystemExit(f"{len(unbuilt)} pool examples are not built (mix{' and ' + stem_sep if need_stem else ''}): "
                         "step 3 trains on the complete build")
    ids = {r["i"] for r in ctx.pool}
    dropped = refusals(mixrows, stemrows, ids)
    out = []
    for r in ctx.pool:
        i = r["i"]
        if i in dropped or i not in mixrows or (need_stem and i not in stemrows):
            continue                                       # (unbuilt: smoke only)
        need = ["mix"] + ([stem_sep] if arm in STEM_ARMS else [])
        if any(not ex_path(root, i, k).exists() for k in need):
            raise SystemExit(f"{i}: a row says built but the features file is missing")
        out.append(r)
    return out, sorted(dropped)


def fit(data, tr, es, seed, dev, epochs, tag):
    """`train_arm` with part C's guard: an aborted run (non-finite steps) gets one retry."""
    import torch

    from learn import pretrain_set as PS

    for attempt in (1, 2):
        log = []
        data.masked, data.applied = 0, {}
        try:
            net, state, best_ep, best = train_arm(data, tr, es, seed, dev, log, epochs)
            return net, state, best_ep, best, log, attempt
        except PS.StepsSkipped as e:
            print(f"attempt {attempt} aborted: {e}", flush=True)
            if dev.type == "mps":
                torch.mps.empty_cache()
            if attempt == 2:
                raise SystemExit(f"TRAIN FAILED {tag}: {e}")


def train_full(args):
    """Step 3: D (D_stem, or D_mix by rule 2) or D0 on the full band-clean pool, one seed, part C's
    recipe (at most 40 epochs, patience 4), the guards. Refuses unless the pilot read PILOT STEM or
    PILOT MIX and the build is complete."""
    import resource

    import numpy as np
    import torch

    from learn import pretrain_set as PS

    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    if args.seed not in FULL_SEEDS and not args.smoke:
        raise SystemExit(f"step 3's seeds are {FULL_SEEDS}")
    root = out_root(args)
    report = _load(root / "pilot" / "pilot-report.json")
    D = d_arm(report, args.smoke)
    if args.arm not in (D, "D0"):
        raise SystemExit(f"the pilot read PILOT {report['decision']}: step 3 trains {D} and D0, not {args.arm}")
    need_stem = D in STEM_ARMS
    stem_sep = step_sep(report, args.sep, args.smoke)
    rp = run_path(root, args.arm, "full", args.seed, stem_sep)
    if rp.exists():
        print(f"{rp.name} exists: nothing to do")
        return
    if not PS.disk_ok(DISK_GUARD_GB):
        raise SystemExit(f"free disk below {DISK_GUARD_GB:.0f} GB")
    ctx = Ctx()
    rows, dropped = full_examples(ctx, root, args.arm, need_stem, args.smoke, stem_sep)
    bad = full_counts_ok(rows, dropped, ctx.rows)
    if bad and not args.smoke:
        raise SystemExit("the full set does not add up: " + "; ".join(bad))
    tr = np.array([j for j, r in enumerate(rows) if not r["early_stop"]])
    es = np.array([j for j, r in enumerate(rows) if r["early_stop"]])
    if not len(tr) or not len(es):
        raise SystemExit(f"{len(tr)} training and {len(es)} early-stopping examples")
    torch.set_num_threads(2)
    dev = torch.device("cpu" if os.environ.get("DS_DEVICE") == "cpu" or not torch.backends.mps.is_available() else "mps")
    t_load = time.time()
    data = D0Data(rows) if args.arm == "D0" else StemData(rows, args.arm, root, aug=args.arm == "Dstem", stem_sep=stem_sep)
    print(f"step 3 {args.arm} seed {args.seed} (D is {D}): {len(tr)} train, {len(es)} early stopping, "
          f"{len(dropped)} refused examples dropped; loaded in {time.time() - t_load:.0f} s on {dev}", flush=True)
    t0 = time.time()
    epochs = args.epochs or MAX_EPOCHS
    net, state, best_ep, best, log, attempt = fit(data, tr, es, args.seed, dev, epochs, f"{args.arm} {args.seed}")
    minutes = (time.time() - t0) / 60
    rp.parent.mkdir(parents=True, exist_ok=True)
    mp = rp.with_suffix(".pt")
    torch.save(state, mp)
    rec = {"plan": "docs/direct-model-stems-plan.md step 3, amendments 1 and 2", "arm": args.arm, "n": "full", "seed": args.seed,
           "D": D, "pilot_decision": report["decision"], "augmentation_kept": report.get("augmentation_kept", True),
           "stem_sep": stem_sep, "train": len(tr), "early_stop": len(es), "dropped_refused": dropped, "attempts": attempt,
           "epochs_run": len(log), "best_epoch": best_ep, "best_early_stop_loss": best, "minutes": round(minutes, 1),
           "examples_per_s": round(len(tr) * len(log) / max(minutes * 60, 1e-9), 1),
           "skipped_steps": sum(e["skipped_steps"] for e in log), "masked_frames": int(data.masked),
           "augmentations_applied": data.applied,
           "peak_rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2),
           "peak_mps_driver_gb": max((e["mps_driver_gb"] or 0) for e in log), "device": str(dev),
           "max_epochs": epochs, "smoke": bool(args.smoke), "model": mp.name, "model_sha256": hashlib_file(mp),
           "log": log, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(rp, rec)
    print(f"TRAIN DONE step 3 {args.arm} {args.seed}: best epoch {best_ep} of {len(log)}, {minutes:.1f} min", flush=True)


# --- step 3: the readout (zero renders) -----------------------------------------------------------------

def load_full_runs(root, arm, smoke=False, seeds=FULL_SEEDS, stem_sep="mega53"):
    """(nets, records) of an arm's step-3 runs, model hashes checked; all three seeds unless smoke."""
    import torch

    from learn import pretrain_set as PS

    nets, recs = [], []
    for s in seeds:
        rp = run_path(root, arm, "full", s, stem_sep)
        r = _load(rp)
        if r is None:
            if smoke:
                continue
            raise SystemExit(f"{rp.name} missing: step 3's runs are 3 seeds each")
        if r.get("smoke") and not smoke:
            raise SystemExit(f"{rp.name} is a smoke run")
        mp = rp.with_suffix(".pt")
        if hashlib_file(mp) != r["model_sha256"]:
            raise SystemExit(f"{mp.name}: hash differs from its run record")
        net = PS.build_net()
        net.load_state_dict(torch.load(mp, map_location="cpu"))
        nets.append(net.eval())
        recs.append(r)
    if not nets:
        raise SystemExit(f"no step-3 runs of {arm}")
    return nets, recs


def full_models(root, smoke=False, sep=None):
    """{model: (nets, zeroing arm, records)} for D, D0 and D_existing, after the run checks (every
    run dropped the same refusals, trained on the same count and came from the same build's
    separator, `step_sep`: xlance_g under amendment 2)."""
    report = _load(root / "pilot" / "pilot-report.json")
    D = d_arm(report, smoke)
    stem_sep = step_sep(report, sep, smoke)
    nd, rd = load_full_runs(root, D, smoke, stem_sep=stem_sep)
    n0, r0 = load_full_runs(root, "D0", smoke, stem_sep=stem_sep)
    bad = [f"{r['arm']}-{r['seed']}: stems {r.get('stem_sep', 'mega53')}, not {stem_sep}"
           for r in rd + r0 if r.get("stem_sep", "mega53") != stem_sep]
    ref = rd[0]
    for r in rd + r0:
        if set(r["dropped_refused"]) != set(ref["dropped_refused"]) or r["train"] != ref["train"]:
            bad.append(f"{r['arm']}-{r['seed']}: dropped {len(r['dropped_refused'])}, trained on {r['train']}")
    if bad and not smoke:
        raise SystemExit("step 3's runs did not train on the same examples: " + "; ".join(bad))
    ne = load_nets()                                    # D_existing, hash-checked
    return {"D": (nd, D, rd), "D0": (n0, "D0", r0), "D_existing": (ne, "D0", [])}, D, report, bad


def score_readout(outs, who, Y):
    """Per example (halves averaged): each seed's E, the ensemble's E, and each seed against the
    ensemble in knob space. -> {per_seed: [{i: E}], ensemble: {i: E}, vs: [{i: (d, sw, mic)}]}."""
    import numpy as np

    from learn import direct_existing as DE

    n_s = len(outs)
    ps, ens, vs = [{} for _ in range(n_s)], {}, [{} for _ in range(n_s)]
    for n, i in enumerate(who):
        c, cm, _, swm, _, km = (Y[k][n] for k in range(6))
        cont, sw, mics, _ = DE.ensemble([(o[n][0], o[n][1], o[n][3], o[n][4]) for o in outs])
        ens.setdefault(i, []).append(ensemble_error(cont, c, cm))
        for s in range(n_s):
            ps[s].setdefault(i, []).append(top_error(outs[s][n], c, cm))
            vs[s].setdefault(i, []).append(seed_vs_ensemble(outs[s][n], cont, sw, mics, cm, swm, km))
    return {"per_seed": [per_example_mean(p) for p in ps], "ensemble": per_example_mean(ens),
            "vs": [{i: tuple(float(np.nanmean([v[k] for v in vv])) for k in range(3)) for i, vv in d.items()} for d in vs]}


def vdev_tensors(rows, arm):
    """V_dev (part C's val examples, stored stem and true mix), both halves, the arm's zeroing."""
    from learn import pretrain_set as PS

    X, C, Y, who = PS.val_tensors(rows)
    zero_inputs(X, C, arm)
    return X, C, Y, who


E_CHECK = "D-constant [A1+A2+A3]"      # amendment 5's E check on R_in (descriptive since the user's 2026-10-22 approval)
STEP3_GATE = "amendment 6"            # the deciding step 3 gate (user, 2026-10-22): the sound gate, learn/direct_sound_gate.py


def step3_gate(root):
    """Step 3's deciding gate before any judged render. Under amendment 5 as approved (user, 2026-10-22),
    amendment 6's sound gate decides and the E check is descriptive. Amendment 6's own code wires its
    verdict in here (wired 2026-10-22): ok only for a real GATE OK. -> (ok, why)."""
    from learn import direct_sound_gate as G                      # imported here: it imports this module

    return G.step3_verdict(root)


STEP4_OVERRIDE = "amendment 7"        # step 4 may run under the user's override of a GATE STOP (user, 2026-10-22)
STEP4_OVERRIDE_LABEL = "run under a user override of a GATE STOP"


def step3_gate_record(root):
    """Step 3's gate as step 4's outputs record it: {'ok', 'why', 'override' (amendment 7's record when
    the gate passes through it, else None), 'label' (STEP4_OVERRIDE_LABEL or None)}."""
    from learn import direct_sound_gate as G

    ok, why = step3_gate(root)
    ov = G.override_in_force(root) if ok else None
    return {"ok": ok, "why": why, "override": ov, "label": STEP4_OVERRIDE_LABEL if ov else None}


def step4_label(*gates):
    """Amendment 7: the label every step 4 output carries if any of its inputs ran under the override."""
    return STEP4_OVERRIDE_LABEL if any((g or {}).get("override") for g in gates) else None


def readout_per(sc):
    """One model's per-example E on one set under each readout (READOUT_TAGS): the declared answer
    (A1+A2+A3), A1+A2, A1 (seed-averaged) and the old top-component readings (seed-averaged, as first
    declared, and the pooled-mixture ensemble)."""
    from learn import pretrain_set as PS

    keep = set(sc["ensemble"])
    return {"A1+A2+A3": sc["A1+A2+A3"], "A1+A2": sc["A1+A2"], "A1": PS.seed_avg(sc["A1"], keep),
            "top": PS.seed_avg(sc["per_seed"], keep), "top ensemble": sc["ensemble"]}


def readout_contrasts(per, const, band_of, keep, pairs=(("D", "D0"), ("D", "D_existing"), ("D0", "D_existing"))):
    """Paired, band-clustered contrasts under each readout: '{a}-{b} [tag]' (both models read the same
    way) and '{a}-constant [tag]'. per: {model: {tag: {i: E}}}."""
    con = {}
    for tag in READOUT_TAGS:
        for a, b in pairs:
            if a in per and b in per:
                con[f"{a}-{b} [{tag}]"] = paired(per[a][tag], per[b][tag], band_of, keep)
        for a in per:
            con[f"{a}-constant [{tag}]"] = paired(per[a][tag], const, band_of, keep)
    return con


def cmd_readout(args):
    """Step 3's readouts (zero renders): R_out, R_in and V_dev for D, D0 and D_existing. The declared
    answer (amendment 5, every model alike): each seed's per-knob mixture median (A1), averaged over
    the 3 seeds and both halves (A2), pulled toward the constant per knob, amp and base class by a
    weight in [0, 1] fitted on step 3's early-stopping set read through R_in's path (A3). E, the
    constant's medians and the fit leave out the knobs of a feature switched off in the true label
    (`silent_masks`). The E check (descriptive; amendment 6's sound gate decides) reads OK if
    D - constant on R_in, read so, has a band-clustered interval entirely below 0. Beside it: the same
    readings over every labelled knob (unmasked), A1, A1+A2, the old top-component readings
    (seed-averaged, as first declared, and the pooled ensemble), each seed against the old ensemble,
    the in-sample readings on the early-stopping set, the weights, and the pull cross-fitted over
    R_in's bands. full/readout.json also holds the weights and the constant that step 4 (and
    amendment 6) read D's and D0's answers with."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_model as SM

    root = out_root(args)
    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    if args.limit and not args.smoke:
        raise SystemExit("--limit is for smoke tests (with --smoke) only")
    ctx = Ctx()
    models, D, report, bad = full_models(root, args.smoke, args.sep)
    stem_sep = step_sep(report, args.sep, args.smoke)          # R_in: the build's stems (xlance_g), every model
    ready = vsep_ready(ctx, root, args.smoke, stem_sep)
    if ready is None:
        raise SystemExit(f"V_sep is not built (mix, {stem_sep} and htdemucs)")
    mixrows = build_rows(root, "vsep", "mix")
    untagged = {r["i"] for r in ctx.parts["vsep"] if not ctx.tag[r["i"]]}
    unmastered = {i for i, m in mixrows.items() if not m.get("refused") and not m.get("mastered")}
    vdev = vdev_rows()
    readouts = {"R_in": ([r for r in ready["R_in"] if r["i"] in untagged], stem_sep),
                "R_out": ([r for r in ready["R_out"] if r["i"] in untagged & unmastered], "htdemucs"),
                "V_dev": (vdev, None)}
    if args.limit:
        readouts = {k: (rows[:args.limit], kind) for k, (rows, kind) in readouts.items()}
    band_of = {r["i"]: r["band"] for r in ctx.parts["vsep"]}
    band_of.update({r["i"]: r["band"] for r in vdev})
    # the constant predictor: training-label medians per amp and base class (D's training rows), over the
    # labels that leave the knob audible (amendment 5: a switched-off feature's knobs are one setting)
    dropped = set(models["D"][2][0]["dropped_refused"]) if models["D"][2] else set()
    train_rows = [r for r in ctx.pool if not r["early_stop"] and r["i"] not in dropped]
    med = label_medians(train_rows, encode_audible)
    med_first = label_medians(train_rows, SM.encode)     # the first-declared constant (beside only)
    # amendment 5: step 3's early-stopping set (the pool's 1,000 less the refusals), read through R_in's
    # path (the true mix and the build's stem, both halves), fits each model's pull on the masked E
    es_rows = [r for r in ctx.pool if r["early_stop"] and r["i"] not in dropped]
    unbuilt = {r["i"] for r in es_rows if not (ex_path(root, r["i"], "mix").exists()
                                               and ex_path(root, r["i"], stem_sep).exists())}
    if unbuilt and not args.smoke:
        raise SystemExit(f"{len(unbuilt)} early-stopping examples lack their mix or {stem_sep} features")
    es_rows = [r for r in es_rows if r["i"] not in unbuilt][:args.limit or None]
    if not es_rows:
        raise SystemExit("no early-stopping example to fit the pull on")
    band_of.update({r["i"]: r["band"] for r in es_rows})
    cell_of = {r["i"]: (r["amp"], r["base"]) for r in es_rows + ctx.parts["vsep"] + vdev}
    es_const = const_errors(es_rows, med, encode_audible)
    pulls, fitting = {}, {}
    for name, (nets, zarm, _) in models.items():
        outs, who, Y = run_rows(nets, es_rows, lambda rr, z=zarm: readout_tensors(root, rr, stem_sep, z))
        Ym = silent_masks(Y)
        _, ans = median_answers(outs, who)
        pulls[name] = fit_pull_table(ans, labels_of(who, Ym), cell_of, med)
        fitting[name] = readout_per(score_all(outs, who, Ym, cell_of, med, pulls[name])[0])
        del outs
        print(f"early-stopping set {name}: {len(es_rows)} examples; pull {pull_summary(pulls[name])}", flush=True)
    res, crossfit, gaps = {}, {}, {}
    for ro, (rows, kind) in readouts.items():
        if not rows:
            res[ro] = None
            continue
        need = {}
        for r in rows:
            k, cm = (r["amp"], r["base"]), encode_audible(r["label"])[1]
            need[k] = need.get(k, np.zeros(len(cm), bool)) | (np.asarray(cm) > 0)
        for name, t in pulls.items():                   # every scored dim has a fitted weight
            g = sum(cell_b(t, cell, m)[1] for cell, m in need.items())
            gaps[f"{ro} {name}"] = g
            if g and not args.smoke:
                raise SystemExit(f"{ro} {name}: {g} labelled dims have no weight fitted on the early-stopping set")
        res[ro] = {"examples": len(rows), "const": const_errors(rows, med, encode_audible),
                   "const_unmasked": const_errors(rows, med, SM.encode),
                   "const_first": const_errors(rows, med_first, SM.encode), "models": {}, "models_unmasked": {}}
        for name, (nets, zarm, _) in models.items():
            if kind is None:
                outs, who, Y = run_rows(nets, rows, lambda rr, z=zarm: vdev_tensors(rr, z))
            else:
                outs, who, Y = run_rows(nets, rows, lambda rr, z=zarm, k=kind: readout_tensors(root, rr, k, z))
            sc, ans, lab, _ = score_all(outs, who, silent_masks(Y), cell_of, med, pulls[name])
            res[ro]["models"][name] = sc
            res[ro]["models_unmasked"][name] = score_all(outs, who, Y, cell_of, med, pulls[name])[0]
            if ro == "R_in":                              # descriptive: never chooses the readout
                crossfit[name] = band_crossfit(ans, lab, cell_of, med, band_of)[0]
            del outs
            print(f"readout {ro} {name}: {len(rows)} examples", flush=True)

    def iv(per):
        return PS.band_t_interval(PS.by_band(per, band_of)) if per else None

    out = {"plan": "docs/direct-model-stems-plan.md step 3, amendment 5", "readout_rule": READOUT_RULE, "D": D,
           "pilot_decision": report["decision"], "stem_sep": stem_sep,
           "smoke": bool(args.smoke), "parity_problems": bad, "left_out_tagged": len(ctx.parts["vsep"]) - len(untagged),
           "models": {m: {str(r["seed"]): r["model_sha256"] for r in models[m][2]} for m in STEP4_ARMS},
           "silent_gates": {k: list(v) for k, v in SILENT_GATES.items()},
           "constant": medians_json(med), "pull": {n: table_json(t) for n, t in pulls.items()},
           "pull_summary": {n: pull_summary(t) for n, t in pulls.items()}, "gaps": gaps,
           "fitting_set": {"examples": len(es_rows), "note": "in-sample: on the example-mean masked E, A1+A2+A3 "
                           "cannot lose to the constant or to A1+A2 here (band-weighted readings can differ)", "levels": {"constant": iv(es_const)},
                           "contrasts": readout_contrasts(fitting, es_const, band_of, set(es_const))},
           "levels": {}, "contrasts": {}, "contrasts_unmasked": {}, "seed_vs_ensemble": {}, "examples": {}}
    for name, p in fitting.items():
        for t in READOUT_TAGS:
            out["fitting_set"]["levels"][f"{name} [{t}]"] = iv(p[t])
    for ro, rr in res.items():
        if rr is None:
            continue
        out["examples"][ro] = rr["examples"]
        per = {name: readout_per(sc) for name, sc in rr["models"].items()}
        lv = {"constant": iv(rr["const"]), "constant (unmasked)": iv(rr["const_unmasked"])}
        for name, sc in rr["models"].items():
            for t in READOUT_TAGS:
                lv[f"{name} [{t}]"] = iv(per[name][t])
            for k, p in enumerate(sc["per_seed"]):
                lv[f"{name} [top] seed {k}"] = iv(p)
            for k, p in enumerate(sc["A1"]):
                lv[f"{name} [A1] seed {k}"] = iv(p)
            out["seed_vs_ensemble"][f"{ro} {name}"] = [
                {m: iv({i: v[j] for i, v in d.items() if math.isfinite(v[j])})
                 for j, m in enumerate(("knob_move", "switch_agree", "mic_agree"))} for d in sc["vs"]]
        out["levels"][ro] = lv
        keep = set(rr["const"])
        con = readout_contrasts(per, rr["const"], band_of, keep)
        if ro == "R_in":
            for name, e in crossfit.items():
                con[f"{name}-constant [A1+A2+A3, R_in band cross-fit, descriptive]"] = paired(e, rr["const"], band_of, keep)
        out["contrasts"][ro] = con
        per_u = {name: readout_per(sc) for name, sc in rr["models_unmasked"].items()}
        out["contrasts_unmasked"][ro] = readout_contrasts(per_u, rr["const_unmasked"], band_of, keep)
    r_in = out["contrasts"].get("R_in") or {}
    out["decides"] = STEP3_GATE                          # user, 2026-10-22: the sound gate; this E check is descriptive
    out["e_check"] = model_stop(r_in.get(E_CHECK))
    out["e_check_unmasked"] = model_stop((out["contrasts_unmasked"].get("R_in") or {}).get(E_CHECK))
    # the rule as first declared: the top component, seed-averaged, every labelled knob, and the first-declared
    # constant (medians over every training label, `SM.encode`)
    if res.get("R_in"):
        top = readout_per(res["R_in"]["models_unmasked"]["D"])["top"]
        out["e_check_first_declared"] = paired(top, res["R_in"]["const_first"], band_of, set(res["R_in"]["const"]))
    out["e_check_top_unmasked"] = model_stop(out.get("e_check_first_declared"))
    out["pull_flag"] = ensemble_flag(out["e_check"], r_in.get("D-constant [A1+A2]"), "A1+A2's (no pull)")
    out["e_check_rule"] = ("amendment 5, descriptive (amendment 6's sound gate decides): D's answer (A1 mixture medians, "
                           "averaged over 3 seeds x 2 halves, pulled toward the constant by b in [0, 1] fitted per knob, "
                           "amp and base class on step 3's early-stopping set) minus the constant predictor on R_in, E over "
                           "the audible labelled knobs (a switched-off feature's knobs left out), paired, band-clustered t: "
                           "OK if the interval lies entirely below 0")
    out["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(root / "full" / "readout.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    print(f"[early-stopping set (the pull's fitting set, in-sample): {len(es_rows)} examples]")
    for k, v in out["fitting_set"]["contrasts"].items():
        if "-constant" in k:
            print(f"  {k:40s} {f(v)}")
    for ro in out["levels"]:
        print(f"[{ro}: {out['examples'][ro]} examples; E over audible knobs]")
        for k, v in out["levels"][ro].items():
            if " seed " not in k:
                print(f"  E {k:32s} {f(v)}")
        for k, v in out["contrasts"][ro].items():
            print(f"{'*' if k == E_CHECK and ro == 'R_in' else ' '} {k:40s} {f(v)}")
        print(f"  {E_CHECK} over every labelled knob (unmasked, beside) {f(out['contrasts_unmasked'][ro].get(E_CHECK))}")
    for n, s in out["pull_summary"].items():
        print(f"  pull {n}: {s}")
    print(f"  beside: unmasked {out['e_check_unmasked']}; the rule as first declared (top component, seed-averaged, "
          f"unmasked, the first-declared constant) {out['e_check_top_unmasked']} {f(out.get('e_check_first_declared'))}")
    if out["pull_flag"]:
        print(f"FLAG: {out['pull_flag']}")
    print(f"E check (descriptive; Amendment 6 decides): {out['e_check']}")


# --- step 4: inputs ---------------------------------------------------------------------------------

def step4_dir(root):
    return root / "step4"


def stems_manifest_path(root, sep="mega53"):
    """Step 4's stored crop-only stems per separator: Mega-53 fast's stems/stems.json (amendment 1),
    xlance_g's stems/xlance_g/stems.json (amendment 2)."""
    d = step4_dir(root) / "stems"
    return d / "stems.json" if sep == "mega53" else d / sep / "stems.json"


def step4_half(stem, mix, half, gain_db):
    """One half through step 4's path: both channels times one gain (the crop's mix brought to the
    training median; the stem the same gain), arm B's log-mel on the stored grid, exact half LUFS.
    -> (stem uint8, mix uint8, stem LUFS, mix LUFS)."""
    from learn import direct_existing as DE
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    k = 10 ** (gain_db / 20)
    sl = PS.half_slices()[half]
    s, m = DE.mono(stem)[sl] * k, DE.mono(mix)[sl] * k
    return PS.quant(SA.logmel(s)), PS.quant(SA.logmel(m)), float(SA.lufs(s)), float(SA.lufs(m))


def ka_crop(song, lab):
    """A known-answer section's 10-s full-mix crop (B1's item 1 for s1/s2, item 3 for s3/s4) and its
    stored htdemucs stem (as D_existing's stage F run read htdemucs)."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import known_answer as KAM

    it = KA_ITEM[lab]
    off = json.loads((KAM.OUT / "mix" / "log.json").read_text())[song]["offsets"][f"{it}-{lab}"]
    ctxa = DE.mono(np.load(KAM.OUT / "mix" / f"{song}-{it}-{lab}-context.npy"))
    crop = ctxa[off:off + int(KAM.SEC_S * KAM.SR)]
    if len(crop) != int(KAM.SEC_S * KAM.SR):
        raise SystemExit(f"{song} {lab}: the crop has {len(crop)} samples")
    return crop, DE.mono(np.load(KAM.OUT / "sep" / f"{song}-{it}-{lab}.npy"))


def gate1_fast_ok():
    """Gate 1's stage F Mega-53 stems are exactly step 4's: the fast setting (one 10-s chunk,
    overlap 1) on the 10-s crop's mix alone."""
    run = _load(OUT / "stems" / "mega53" / "run.json") or {}
    inf = (run.get("info") or {}).get("inference") or {}
    return bool(run.get("fast")) and inf.get("chunk_size") == FAST_CHUNK and inf.get("num_overlap") == FAST_OVERLAP


def cmd_stems(args):
    """Step 4's stored stems (msst-venv), made once per separator (`--sep`, default xlance_g under
    amendment 2): the 21 stage F crop-only stems and the 16 known-answer crops'. Mega-53 fast reuses
    gate 1's stage F stems when they are exactly that setting; xlance_g separates every crop alone
    (gtr_mss, as the build). Hash-recorded (`stems_manifest_path`); a recorded stem never changes."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import confirm_run as CR
    from learn import direct_existing as DE

    root = out_root(args)
    sep_name = full_stem_sep(args.sep)
    man_p = stems_manifest_path(root, sep_name)
    d = man_p.parent
    man = _load(man_p) or ({"setting": "fast", "chunk_size": FAST_CHUNK, "num_overlap": FAST_OVERLAP, "stems": {}}
                           if sep_name == "mega53" else {"separator": sep_name, "setting": "gtr_mss", "stems": {}})
    for k, v in man["stems"].items():
        if hashlib_file(v["path"]) != v["sha256"]:
            raise SystemExit(f"{k}: the stored stem changed since it was recorded")
    sep = None
    reuse = sep_name == "mega53" and gate1_fast_ok()
    jobs = [(f"stagef/{s}", s) for s in A.pool_slugs()]
    if not args.no_ka:
        jobs += [(f"ka/{song}-{lab}", (song, lab)) for song, lab in DE.ka_sections()]
    for key, what in jobs:
        if key in man["stems"]:
            continue
        if key.startswith("stagef/"):
            g = stem_path("mega53", "stagef", what)
            if reuse and g.exists() and len(np.load(g)) == A.CROP:
                man["stems"][key] = {"path": str(g), "sha256": hashlib_file(g), "source": "gate 1 (fast, crop only)"}
                _save(man_p, man)
                continue
            x = CR.mono(A.f_part(what)["crop"] / "mix.wav")
        else:
            x, _ = ka_crop(*what)
        if sep is None:
            sep = mega53_separator("fast", args.device) if sep_name == "mega53" else stem_separator(sep_name, args.device)
        s = np.asarray(sep(x), np.float32)
        if len(s) != len(x) or not np.isfinite(s).all():
            raise SystemExit(f"{key}: bad stem")
        p = d / f"{key}.npy"
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p.with_suffix(".tmp.npy"), s)
        p.with_suffix(".tmp.npy").replace(p)
        man["stems"][key] = {"path": str(p), "sha256": hashlib_file(p), "source": f"made here ({args.device})"}
        _save(man_p, man)
        print("stem", sep_name, key, flush=True)
    print(f"STEMS DONE {sep_name}: {len(man['stems'])} recorded ({sum(k.startswith('ka/') for k in man['stems'])} known-answer)")


def stored_stem(man, key):
    """A recorded step-4 stem, hash-checked."""
    import numpy as np

    v = man["stems"].get(key)
    if v is None:
        return None
    if hashlib_file(v["path"]) != v["sha256"]:
        raise SystemExit(f"{key}: the stored stem changed since it was recorded")
    return np.load(v["path"]).astype(np.float64)


def cmd_parity(args):
    """Step 4's parity test (msst-venv; renders): 20 V_sep examples (seed 20261082) re-rendered,
    mixed and separated (Mega-53 fast) as the build made them, then through step 4's path (one gain
    to the example's own level, so 0 dB; the stored grid; exact half LUFS); their stem and mix mels
    must match the stored features within one 0.5-dB step on 99% of cells; LUFS under amendment 3
    (post hoc): stem within 0.03 LU, mix within 0.01 LU, or a miss explained by one gating block at
    the relative gate. `--reevaluate` re-reads the stored record under the rule (zero renders).
    `--sep` (default xlance_g, amendment 2): the separator, its stored V_sep features and its record
    (`parity_path`); Mega-53's record stays parity.json."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import knob_ceiling as K
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    root = out_root(args)
    sep_name = full_stem_sep(args.sep)
    if args.reevaluate:                                   # zero renders: the stored record under the rule
        old = _load(parity_path(root, sep_name))
        if not old or any("gate_stem" not in o for o in old["rows"] if "refused" not in o):
            raise SystemExit("no stored parity record with per-block gate data: re-run parity")
        v = parity_verdict(old["rows"])
        rec = {**old, **v, "reevaluated": time.strftime("%Y-%m-%d %H:%M:%S"), "time": old["time"]}
        save_parity(root, rec, sep_name)
        print(parity_line(v))
        if not v["ok"]:
            raise SystemExit(1)
        return
    if args.limit and not args.out:
        raise SystemExit("--limit is for smoke tests into a scratch --out only")
    ctx = Ctx()
    mixrows, strows = build_rows(root, "vsep", "mix"), build_rows(root, "vsep", sep_name)
    cands = sorted(i for i, m in mixrows.items() if not m.get("refused") and i in strows
                   and not strows[i].get("refused") and not ctx.tag.get(i))
    n = args.limit or PARITY_N
    if len(cands) < n:
        raise SystemExit(f"{len(cands)} built V_sep examples, {n} needed")
    pick = set(random.Random(PARITY_SEED).sample(cands, n))
    rows = render_order([r for r in ctx.parts["vsep"] if r["i"] in pick])
    wait_render_slot()
    rr = K.Renderer()
    primer = Primer(rr)
    out = []
    try:
        menu = rr.menu()
        check_recipe(rr)
        sep = mega53_separator("fast", args.device) if sep_name == "mega53" else stem_separator(sep_name, args.device)
        for r in rows:
            ex = example_audio(ctx, primer, menu, r)
            if "refused" in ex:
                out.append({"i": r["i"], "refused": ex["refused"]})
                continue
            stem = np.asarray(sep(ex["mix"]), np.float64)
            gain = DE.inference_gain_db(ex["mix"], SA.lufs(ex["mix"]))
            dm, ds = np.load(ex_path(root, r["i"], "mix")), np.load(ex_path(root, r["i"], sep_name))
            sl, kg = PS.half_slices(), 10 ** (gain / 20)
            for k, h in enumerate("AB"):
                s8, m8, ls, lm = step4_half(stem, ex["mix"], h, gain)
                row = {"i": r["i"], "half": h, "share_stem": match_share(s8, ds[f"s{h}"]),
                       "share_mix": match_share(m8, dm[f"m{h}"]), "lufs_stem_diff": abs(ls - float(ds["lufs"][k])),
                       "lufs_mix_diff": abs(lm - float(dm["lufs"][k])), "gain_db": gain}
                for ch, y, st in (("stem", stem, float(ds["lufs"][k])), ("mix", ex["mix"], float(dm["lufs"][k]))):
                    g = gate_toggle(block_loudness(DE.mono(y)[sl[h]] * kg), st)       # amendment 3
                    g.pop("own_diff")
                    row[f"gate_{ch}"] = g
                out.append(row)
            print("parity", out[-1], flush=True)
    finally:
        rr.close()
    v = parity_verdict(out)
    rec = {**v, "smoke": bool(args.limit), "examples": len(rows), "seed": PARITY_SEED, "device": args.device,
           "separator": sep_name, "renders": primer.renders, "rows": out, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_parity(root, rec, sep_name)
    print(parity_line(v))
    ok = v["ok"]
    if not ok:
        raise SystemExit(1)


def answer(nets, x, c, b, const):
    """The declared answer on one input (amendment 5): each seed's per-knob mixture median (A1),
    averaged over the seeds (A2; step 4 reads one half, the search half), pulled toward the cell's
    constant by step 3's weights b (A3); switches by majority and mics by summed probability, as
    `direct_existing.ensemble`. -> (cont, switches, mics, diag, per-seed outs); diag keeps the old
    pooled top-component answer beside it."""
    import numpy as np

    from learn import direct_existing as DE

    outs = [o[0] for o in run_nets(nets, [x], [c])]
    top_cont, sw, mics, diag = DE.ensemble([(o[0], o[1], o[3], o[4]) for o in outs])
    meds = [mixture_median(o[0], o[1], o[2]) for o in outs]
    a1a2 = np.mean(meds, axis=0)
    cont = pull(a1a2, const, b)
    diag = {**diag, "readout": READOUT_RULE, "top_cont": _num_list(top_cont), "a1a2": _num_list(a1a2),
            "seed_spread_a1": float(np.mean([np.abs(m - a1a2).mean() for m in meds]))}
    return cont, sw, mics, diag, outs


def step4_pulls(ro, models, smoke=False):
    """Step 3's fitted pull for step 4 (amendment 5): the readout must be amendment 5's, from the same
    model hashes. -> ({model: weight table}, {(amp, base): constant})."""
    if not ro or ro.get("readout_rule") != READOUT_RULE or "pull" not in ro:
        raise SystemExit("run `readout` first: step 4's answer uses step 3's fitted pull (amendment 5)")
    if ro.get("smoke") and not smoke:
        raise SystemExit("the readout is a smoke test's")
    for m in STEP4_ARMS:
        if {str(r["seed"]): r["model_sha256"] for r in models[m][2]} != (ro.get("models") or {}).get(m) and not smoke:
            raise SystemExit(f"{m}: step 3's readout was made with other models")
    missing = [m for m in models if m not in ro["pull"]]
    if missing:
        raise SystemExit(f"the readout has no pull for {missing}")
    return {n: table_from_json(t) for n, t in ro["pull"].items()}, medians_from_json(ro["constant"])


def cmd_predict(args):
    """Step 4's answers (zero renders): D and D0 on stage F's 126 directions, from the stored crop
    (hash-checked) and the stored crop-only stem of step 3's separator (`step_sep`: xlance_g under
    amendment 2, as `c_f`); D_stem reads the stem only, D0 both, the same stem. The answer is
    amendment 5's (`answer`: A1 medians averaged over the 3 seeds, pulled by step 3's weights). Also:
    D's and D0's per-seed top-component movement and the answer's movement with stems c (Mega-53
    stored setting), b (htdemucs) and, under xlance_g, m_f (Mega-53 fast, the fallback) against c_f;
    the known-answer knob errors (D, D0, D_existing, S)."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import direct_existing as DE
    from learn import knob_ceiling as K
    from learn import known_answer as KAM
    from learn import local_objective as LO

    root = out_root(args)
    od = step4_dir(root)
    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    report = _load(root / "pilot" / "pilot-report.json")
    sep_name = step_sep(report, args.sep, args.smoke)
    par = _load(parity_path(root, sep_name)) or {}
    if not par.get("ok") and not args.smoke:
        raise SystemExit(f"run `parity --sep {sep_name}` first (step 4's inputs path against stored V_sep features)")
    if par.get("smoke") and not args.smoke:
        raise SystemExit("the parity record is a smoke test's")
    gate = step3_gate_record(root)                 # recorded, not required: predict renders nothing (amendment 7)
    if gate["label"]:
        print(f"*** step 4 {gate['label']} ({STEP4_OVERRIDE}) ***", flush=True)
    models, D, report, _ = full_models(root, args.smoke, args.sep)
    pulls, cmed = step4_pulls(_load(root / "full" / "readout.json"), models, args.smoke)

    def pull_of(name, amp, cls):
        b, gap = cell_b(pulls[name], (amp, cls), masks(amp, cls)[0])
        if gap and not args.smoke:
            raise SystemExit(f"{name} {amp} {cls}: {gap} labelled dims have no fitted weight")
        return b, cmed[(amp, cls)]

    man = _load(stems_manifest_path(root, sep_name))
    if not man:
        raise SystemExit(f"run `stems --sep {sep_name}` first")
    man_m = _load(stems_manifest_path(root, "mega53")) if sep_name != "mega53" else None
    target = json.loads(DE.LEVELS.read_text())["summary"]["eval_mix_lufs_median"]
    realised = training_mix_lufs(root)
    print(f"inference target {target:.2f} LUFS (levels median); the stored training mixes: {realised}", flush=True)
    ms = A.L.menu_S()
    zarm = {"D": D, "D0": "D0"}
    preds = {m: {} for m in STEP4_ARMS}
    inputs, extra = {}, []
    for slug, amp, search, held in A.stage_dirs("F"):
        part = A.f_part(slug)
        cls = part["gain_class"]
        if slug not in inputs:
            mix, stem_c, hashes = DE.f_inputs(slug, "mega53")
            _, stem_b, hb = DE.f_inputs(slug, "htdemucs")
            cf = stored_stem(man, f"stagef/{slug}")
            if cf is None:
                raise SystemExit(f"{slug}: no stored fast stem (run `stems`)")
            inputs[slug] = {"mix": mix, "stems": {"c_f": cf, "c": stem_c, "b": stem_b},
                            "gain_db": DE.inference_gain_db(mix, target),
                            "hashes": {"context": hashes["context"], "c_f": man["stems"][f"stagef/{slug}"]["sha256"],
                                       "c": hashes["stem"], "b": hb["stem"]}}
            mf = stored_stem(man_m, f"stagef/{slug}") if man_m else None
            if mf is not None:                             # the fallback's stem, a descriptive swap (amendment 2)
                inputs[slug]["stems"]["m_f"] = mf
                inputs[slug]["hashes"]["m_f"] = man_m["stems"][f"stagef/{slug}"]["sha256"]
        it = inputs[slug]
        _, S = ms[amp][cls]
        cm, swm, km = masks(amp, cls)
        key = f"{slug}|{amp}|{search}"
        mv, mva = {}, {}
        for m in STEP4_ARMS:
            nets = models[m][0]
            b, c0 = pull_of(m, amp, cls)
            res = {}
            for sname, st in it["stems"].items():
                s8, m8, ls, lm = step4_half(st, it["mix"], search, it["gain_db"])
                x, c = model_input(s8, m8, ls, lm, search, amp, cls, zarm[m])
                res[sname] = answer(nets, x, c, b, c0) + ((ls, lm),)
            cont, sw, mics, diag, outs, lu = res["c_f"]
            xs = settings_from(amp, S, cont, sw, mics)
            preds[m][key] = {"settings": LO.sdict(xs), "diag": diag, "cond_lufs": list(lu), "gain_db": it["gain_db"],
                             "held": held, "floor_share": float(np.mean(step4_half(it["stems"]["c_f"], it["mix"], search,
                                                                                    it["gain_db"])[0] == 0))}
            mv[m] = {y: [list(movement(outs[s], res[y][4][s], cm, swm, km)) for s in range(len(outs))]
                     for y in it["stems"] if y != "c_f"}
            mva[m] = {y: ensemble_error(res[y][0], cont, cm) for y in it["stems"] if y != "c_f"}
        extra.append({"key": key, "slug": slug, "band": part["band"], "movement_vs_c_f": mv, "answer_movement_vs_c_f": mva})
    # the known-answer row (zero renders): knob error against the truth
    ka = []
    tr = json.loads((DE.KA / "truth" / "truth.json").read_text())
    for song, lab in DE.ka_sections():
        st = stored_stem(man, f"ka/{song}-{lab}")
        if st is None:
            if args.smoke:
                continue
            raise SystemExit(f"known answer {song} {lab}: no stored fast stem (run `stems`)")
        mix, st_b = ka_crop(song, lab)
        truth = tr[song]["draws"][KAM.truth_of(song, lab)]
        amp, cls = truth["amp"], KAM.s_class(truth["class"])
        _, S = ms[amp][cls]
        dims = K.space(amp, S)
        gain = DE.inference_gain_db(mix, target)
        row = {"song": song, "label": lab, "band": KAM.SONGS[song]["band"], "amp": amp, "class": cls, "errors": {}}
        for name, nets, za, stem in (("D", models["D"][0], D, st), ("D0", models["D0"][0], "D0", st),
                                     ("D_existing", models["D_existing"][0], "D0", st_b)):
            errs, errs_s = [], []
            b, c0 = pull_of(name, amp, cls)
            for h in "AB":
                s8, m8, ls, lm = step4_half(stem, mix, h, gain)
                x, c = model_input(s8, m8, ls, lm, h, amp, cls, za)
                cont, sw, mics, _, _ = answer(nets, x, c, b, c0)
                ke = KAM.knob_errors(LO.sdict(settings_from(amp, S, cont, sw, mics)), truth["settings"], LO.sdict(S), dims)
                ke = {k: v for k, v in ke.items() if audible(k, truth["settings"])}      # amendment 5
                errs.append(float(np.mean([v[0] for v in ke.values()])))
                errs_s.append(float(np.mean([v[1] for v in ke.values()])))
            row["errors"][name] = sum(errs) / 2
            row["errors"]["S"] = sum(errs_s) / 2
        ka.append(row)
    rec = {"plan": "docs/direct-model-stems-plan.md step 4, amendment 5", "readout_rule": READOUT_RULE, "D": D,
           "pilot_decision": report["decision"],
           "stem_sep": sep_name, "smoke": bool(args.smoke), "target_mix_lufs": target, "training_mix_lufs": realised,
           "models": {m: {r["seed"]: r["model_sha256"] for r in models[m][2]} for m in STEP4_ARMS},
           "inputs": {s: v["hashes"] for s, v in inputs.items()}, "predictions": preds,
           "stem_swap": extra, "known_answer": ka, "unseen_by_part_c": _load(DE_OUT / "predictions.json")["unseen_by_part_c"],
           "step3_gate": gate, "label": gate["label"], "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(od / "predictions.json", rec)
    sp = [p["diag"]["seed_spread"] for p in preds["D"].values()]
    print(f"PREDICT: {len(preds['D'])} directions (D is {D}, {sep_name} stems); seed spread median {float(np.median(sp)):.4f}; "
          f"known-answer sections {len(ka)}" + (f" [{gate['label']}]" if gate["label"] else ""))


def lufs_medians(mixrows):
    """The stored training mixes' level: the median drawn target (whole clip, before mastering) and
    the median stored half LUFS (after mastering), over unrefused rows."""
    import statistics

    ok = [m for m in mixrows.values() if not m.get("refused")]
    halves = [m[k] for m in ok for k in ("lufs_mA", "lufs_mB") if m.get(k) is not None]
    tg = [m["target_lufs"] for m in ok if m.get("target_lufs") is not None]
    return {"examples": len(ok), "drawn_target_median": statistics.median(tg) if tg else None,
            "stored_half_lufs_median": statistics.median(halves) if halves else None}


def training_mix_lufs(root):
    return lufs_medians({**build_rows(root, "pilot", "mix"), **build_rows(root, "rest", "mix")})


def settings_from(amp, S, cont, sw, mics):
    from learn import direct_existing as DE
    from learn import knob_ceiling as K
    from learn import song_model as SM

    return DE.settings_from(amp, S, cont, sw, mics, K.space, K.fmt, (SM.CONT, SM.SW, SM.CAT, SM.MICS))


# --- step 4: the renders --------------------------------------------------------------------------------

def step4_spent(od):
    g = od / "groups"
    return sum(int((_load(p) or {}).get("renders", 0)) for p in g.glob("*.json")) if g.exists() else 0


def _step4_stop(od, why):
    _save(od / "STOP.json", {"why": why, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    raise SystemExit(why)


def cmd_render(args):
    """Step 4's renders for one shard of the 63 (part, amp) groups: per group one discarded priming
    render at S, on the 6 repeat groups S re-judged (1e-3 or every shard stops), then D and D0 once
    per direction through the part's measure DI, judged on both halves. isolate=True; at most 3
    render processes machine-wide; resumable (a done group is skipped); cap 400."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import direct_existing as DE
    from learn import knob_ceiling as K
    from learn import local_objective as LO
    from learn import pretrain_set as PS

    root = out_root(args)
    od = step4_dir(root)
    if (od / "STOP.json").exists():
        raise SystemExit("STOP.json present")
    ro = _load(root / "full" / "readout.json")
    if not ro or ro.get("smoke"):
        raise SystemExit("step 3's readout (a real one) must exist: it holds the pull step 4's answers use")
    ok, why = step3_gate(root)                     # amendment 6's sound gate decides (user, 2026-10-22)
    if not ok:
        raise SystemExit(f"no judged render before step 3's gate reads OK (or amendment 7's override): {why}")
    gate = step3_gate_record(root)
    if gate["label"]:
        print(f"*** step 4 {gate['label']} ({STEP4_OVERRIDE}) ***", flush=True)
    pred = _load(od / "predictions.json")
    if not pred or pred.get("smoke") or any(len(pred["predictions"][m]) != A.N_DIRS["F"] for m in STEP4_ARMS):
        raise SystemExit("run `predict` first (a real one)")
    if pred.get("readout_rule") != READOUT_RULE or ro.get("readout_rule") != READOUT_RULE:
        raise SystemExit(f"step 3's readout and step 4's predictions must both be read by {READOUT_RULE}")
    sep_name = pred.get("stem_sep", "mega53")
    models, _, _, _ = full_models(root, sep=sep_name)
    for m in STEP4_ARMS:
        if {str(r["seed"]): r["model_sha256"] for r in models[m][2]} != {str(k): v for k, v in pred["models"][m].items()}:
            raise SystemExit(f"{m}'s models changed since predict")
    man = _load(stems_manifest_path(root, sep_name))
    all_groups = A.groups(A.stage_dirs("F"))
    rep_groups = set(map(tuple, step4_repeat_groups(all_groups)))
    mine = DE.shard(all_groups, args.shard)
    if step4_spent(od) >= STEP4_CAP:
        raise SystemExit("cap reached")
    wait_render_slot()
    rr = A.renderer()
    ms = A.L.menu_S()
    try:
        menu = rr.menu()
        for slug, amp in mine:
            gp = od / "groups" / f"{slug}|{amp}.json"
            if (_load(gp) or {}).get("status") == "done":
                continue
            if (od / "STOP.json").exists():
                raise SystemExit("STOP.json present")
            if not PS.disk_ok(DISK_GUARD_GB):
                _step4_stop(od, f"free disk below {DISK_GUARD_GB:.0f} GB")
            repeat = (slug, amp) in rep_groups
            if step4_spent(od) + step4_group_renders(repeat) > STEP4_CAP:
                _step4_stop(od, f"cap {STEP4_CAP}")
            _, _, hashes = DE.f_inputs(slug, "mega53")
            if hashes["context"] != pred["inputs"][slug]["context"]:
                _step4_stop(od, f"{slug}: the stored crop changed since predict")
            stored_stem(man, f"stagef/{slug}")
            if man["stems"][f"stagef/{slug}"]["sha256"] != pred["inputs"][slug]["c_f"]:
                _step4_stop(od, f"{slug}: the stem changed since predict")
            ctx = A.group_ctx(menu, ms, "F", slug, amp)
            if K.key(dict(ctx["S"])) != K.key(ctx["S_stored"]):
                _step4_stop(od, f"{amp}: the live S differs from the stored copy")
            g = {"sel": ctx["sel"], "S": ctx["S"], "di": ctx["di"], "di32": ctx["di32"], "ref": ctx["ref"],
                 "lag": ctx["part"]["judge_lag"]}
            settings = {m: {sh: LO.tdict(pred["predictions"][m][f"{slug}|{amp}|{sh}"]["settings"]) for sh, _ in K.DIRECTIONS}
                        for m in STEP4_ARMS}
            stored_j = json.loads(A.s_path(slug, amp).read_text())["judge"]

            def keep(arm, search, y, slug=slug, amp=amp):
                A.save_kept_flac(od / "audio" / slug / amp / f"{arm}-{search}.flac", np.asarray(y))

            rec = run_group(rr, g, settings, repeat, stored_j, K.judge, keep)
            rec.update(slug=slug, amp=amp, repeat_group=repeat, step3_gate=gate, label=gate["label"])
            _save(gp, rec)
            if rec["status"] == "stopped":
                _step4_stop(od, f"{slug} {amp}: {rec['why']}")
            print(slug, amp, "repeat" if repeat else "", {k: round(v[h], 4) for k, v in rec["judge"].items()
                                                           for h in ("B" if k.endswith("|A") else "A",)},
                  rec["renders"], flush=True)
    finally:
        rr.close()
    print(f"RENDER DONE {args.shard[0]}/{args.shard[1]}; renders this process {rr.count}; spent {step4_spent(od)}",
          flush=True)


# --- step 4: the report ------------------------------------------------------------------------------

def step4_units(od):
    """Stage F's units with S, H, M, XO, YT (stored), D_existing (its stored measure-DI judge) and
    D, D0 (this step's groups); a refused answer scores as S. -> (units, refused counts)."""
    from learn import direct_existing as DE
    from learn import perfect_sep_arm as P

    units = P.build_units()
    groups = {}

    def g_of(u, d):
        k = (d, u["slug"], u["amp"])
        if k not in groups:
            groups[k] = _load((od if d == "own" else DE.OUT) / "groups" / f"{u['slug']}|{u['amp']}.json") or {}
        return groups[k]

    def own(arm):
        def f(u):
            g = g_of(u, "own")
            if g.get("status") != "done":
                return None
            return g["judge"][f"{arm}|{u['search']}"][u["held"]]
        return f

    def dex(u):
        g = g_of(u, "de")
        return g["measure"][f"D|{u['search']}"][u["held"]] if g.get("status") == "done" else None

    refused = {a: add_step4_arm(units, a, own(a)) for a in STEP4_ARMS}
    refused["D_existing"] = add_step4_arm(units, "D_existing", dex)
    return units, refused


XL_FAILURE_PARTS = ("telefunken-She's_Gone-GTR", "cambridge-colour-me-red-elecgtr02",
                    "cambridge-colour-me-red-elecgtr03")   # X-LANCE's stage F failures (xlance-screen-results.md)


def failure_part_rows(units, stem_swap, slugs=XL_FAILURE_PARTS, arms=("D", "D0"), base="S"):
    """Amendment 2: per listed part, each arm's mean log(d_arm / d_S) over its scored directions, and
    the seed-mean knob movement of D and D0 when the xlance_g stem is swapped for the others
    (m_f: Mega-53 fast). Listed beside the contrasts, never promoted. -> {slug: row}."""
    out = {}
    for slug in slugs:
        us = [u for u in units if u["slug"] == slug]
        row = {"directions": len(us)}
        for a in arms:
            v = [math.log(u["d"][a] / u["d"][base]) for u in us
                 if u["d"].get(a) is not None and u["d"].get(base) not in (None, 0)]
            row[f"{a}-{base}"] = sum(v) / len(v) if v else None
            row[f"{a} scored"] = len(v)
        mv = {}
        for e in (e for e in stem_swap if e["slug"] == slug):
            for m, ys in e["movement_vs_c_f"].items():
                for y, per_seed in ys.items():
                    mv.setdefault(f"{m} {y} vs c_f", []).append(sum(x[0] for x in per_seed) / len(per_seed))
        row["movement"] = {k: sum(v) / len(v) for k, v in mv.items()}
        out[slug] = row
    return out


def cmd_report(args):
    """Step 4's report: P = D - S (primary), D - D0 (the fix's own reading), and beside them D - H,
    D - M, D - D_existing, D - XO, D - YT, D0 - S; rows all, no high bleed (direction rule), F-song,
    unseen by part C, without the MUSDB18 songs; per class and amp, leave one band out,
    part-weighted, bands better and worse; the zero-render stem swap and the known-answer row."""
    import statistics

    from learn import arm_a_mega53 as A
    from learn import local_objective_1c as C

    root = out_root(args)
    od = step4_dir(root)
    pred = _load(od / "predictions.json")
    if not pred:
        raise SystemExit("run `predict` first")
    units, refused = step4_units(od)
    gfiles = sorted((od / "groups").glob("*.json")) if (od / "groups").exists() else []
    gate = step3_gate_record(root)
    label = step4_label(gate, pred.get("step3_gate"), *((_load(p) or {}).get("step3_gate") for p in gfiles))
    bt = C.load_bleed_table()
    unseen = set(pred["unseen_by_part_c"])
    filters = {r: (lambda u: u["band"] in unseen) if r == "unseen_by_part_c" else A.row_filter(r, "F", bt, {})
               for r in STEP4_ROWS}
    rep = {"plan": "docs/direct-model-stems-plan.md step 4", "D": pred["D"], "directions": len(units),
           "done": sum(1 for u in units if u["d"].get("D") is not None), "renders": step4_spent(od),
           "expected": step4_expected(), "cap": STEP4_CAP, "refused_scored_as_S": refused,
           "repeat": {p.stem: (_load(p) or {}).get("repeat", {}).get("dev") for p in (od / "groups").glob("*.json")
                      if (_load(p) or {}).get("repeat")} if (od / "groups").exists() else {},
           "step3_gate": gate, "label": label, "contrasts": {}}
    for name, (a, b) in STEP4_CONTRASTS.items():
        rep["contrasts"][name] = step4_contrast(units, a, b, filters)
    prim = ((rep["contrasts"][STEP4_DECIDING]["rows"].get("all") or {}).get("all"))
    statuses = [(_load(p) or {}).get("status") for p in gfiles]
    rep["complete"] = step4_complete(rep["done"], statuses, (od / "STOP.json").exists())
    rep["reading"] = p_reading(prim) if rep["complete"] else "incomplete"
    # zero renders: D's and D0's movement with stems c and b against c_f, per seed, band-weighted
    sw = {}
    for m in STEP4_ARMS:
        for y in (pred["stem_swap"][0]["movement_vs_c_f"][m] if pred["stem_swap"] else ()):
            n_s = len(pred["stem_swap"][0]["movement_vs_c_f"][m][y])
            sw[f"{m} {y} vs c_f"] = [band_weighted([(e["band"], e["slug"], e["movement_vs_c_f"][m][y][s][0])
                                                    for e in pred["stem_swap"]])[0] for s in range(n_s)]
    rep["stem_swap_movement_per_seed"] = sw
    rep["stem_sep"] = pred.get("stem_sep", "mega53")
    if rep["stem_sep"] == "xlance_g":                      # amendment 2: the known product risk, listed
        rep["xlance_failure_parts"] = failure_part_rows(units, pred.get("stem_swap") or [])
    ka = pred.get("known_answer") or []
    rep["known_answer"] = {}
    for m in ("D", "D0", "D_existing", "S"):
        by = {}
        for r in ka:
            by.setdefault(r["band"], []).append(r["errors"][m])
        rep["known_answer"][m] = {"band_weighted": statistics.fmean([statistics.fmean(v) for v in by.values()]) if by else None,
                                  "per_band": {b: statistics.fmean(v) for b, v in by.items()}}
    rep["known_answer_note"] = "knob error against the truth (unit scale, labelled continuous dims), 3 bands, no interval"
    rep["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(od / "report.json", rep)

    def f(s):
        if not s or s.get("band_weighted_mean") is None:
            return "n/a"
        lo, hi = s.get("lo90"), s.get("hi90")
        return (f"{s['band_weighted_mean']:+.3f}" + ("" if lo is None else f" [{lo:+.3f}, {hi:+.3f}]")
                + f" ({s['bands']} bands, {s.get('bands_negative', '?')} better, {s.get('bands_positive', '?')} worse)")

    if label:
        print(f"*** STEP 4 {label.upper()} ({STEP4_OVERRIDE}): {gate['why']} ***")
    print(f"{rep['done']}/{rep['directions']} directions; renders {rep['renders']} (expected {rep['expected']}, cap "
          f"{STEP4_CAP}); refused scored as S {refused}")
    for name, c in rep["contrasts"].items():
        print(f"{'*' if name == STEP4_DECIDING else ' '} {name:13s} " + "  ".join(
            f"{r}: {f((c['rows'].get(r) or {}).get('all'))}" for r in STEP4_ROWS))
    print("  stem swap", {k: [round(x, 4) for x in v] for k, v in sw.items()})
    print("  known answer", {m: v["band_weighted"] for m, v in rep["known_answer"].items()})
    for slug, r in (rep.get("xlance_failure_parts") or {}).items():
        print(f"  X-LANCE failure part {slug}: " + ", ".join(
            f"{k} {'n/a' if v is None else f'{v:+.3f}'}" for k, v in r.items() if k.endswith("-S"))
            + f"; movement {({k: round(v, 4) for k, v in r['movement'].items()})}")
    print(f"STEP4 {rep['reading'].upper()}: D - S {f(prim)}" + (f" [{label}]" if label else ""))



# --- descriptive: the pilot's runs against the constant predictor (zero renders, no models run) ------------

def pilot_medians(ctx, root, encode=None):
    """The pilot's constant predictor: the median of its 5k training labels (refusals dropped) per amp
    and base class, over `encode`'s mask (default every labelled knob). -> {(amp, base): array}."""
    from learn import song_model as SM

    pm, pst = build_rows(root, "pilot", "mix"), build_rows(root, "pilot", "mega53")
    final = refusals(pm, pst, {r["i"] for r in ctx.parts["pilot"]})
    return label_medians([r for r in ctx.parts["pilot"] if not r["early_stop"] and r["i"] not in final],
                         encode or SM.encode)


def pilot_constant(ctx, root):
    """The constant predictor of the pilot's readouts: the median of the pilot's 5k training labels
    (refusals dropped) per amp and base class. -> (constant E per V_sep example, band_of, keep sets
    for R_in and R_out as pilot-report reads them), keys str."""
    from learn import song_model as SM

    med = pilot_medians(ctx, root)
    mixrows = build_rows(root, "vsep", "mix")
    band_of = {str(r["i"]): r["band"] for r in ctx.parts["vsep"]}
    untagged = {str(r["i"]) for r in ctx.parts["vsep"] if not ctx.tag[r["i"]]}
    unmastered = {str(i) for i, m in mixrows.items() if not m.get("refused") and not m.get("mastered")}
    keep = {"R_in": untagged, "R_out": untagged & unmastered}
    const = {}
    for r in ctx.parts["vsep"]:
        c, cm = SM.encode(r["label"])[:2]
        const[str(r["i"])] = const_error(med[(r["amp"], r["base"])], c, cm)
    return const, band_of, keep


def full_pool_constant(ctx, root):
    """Amendment 4 review (zero renders): the constant from the full pool's training labels (refusals
    of the build so far excluded), per amp and base class. -> constant E per V_sep example (str keys)."""
    from learn import song_model as SM

    mixrows = {**build_rows(root, "pilot", "mix"), **build_rows(root, "rest", "mix")}
    stemrows = {**build_rows(root, "pilot", "mega53"), **build_rows(root, "rest", "mega53")}
    bad = refusals(mixrows, stemrows, {r["i"] for r in ctx.pool})
    med = label_medians([r for r in ctx.pool if not r["early_stop"] and r["i"] not in bad], SM.encode)
    out = {}
    for r in ctx.parts["vsep"]:
        c, cm = SM.encode(r["label"])[:2]
        out[str(r["i"])] = const_error(med[(r["amp"], r["base"])], c, cm)
    return out


def cmd_curve(args):
    """Amendment 4's learning-curve probe (descriptive, zero renders, no model run): D_stem's stored
    per-example E on R_in and R_out at n = 1,250, 2,500 and 5,000 (seeds 20261042/43) minus the
    pilot's 5k constant predictor, per band; per band a least-squares line on log2(n), extrapolated
    to 20,311, band-clustered 90% t intervals, seed-averaged and per seed's nested chain; a capped
    projection (the last per-doubling gain halved each further doubling); the full-pool constant
    beside the 5k one. Prints PROBE PAUSE (R_in's seed-averaged extrapolated interval entirely above
    0) or PROBE CONTINUE, and the advisory PROJECTED ABOVE CONSTANT."""
    from learn import pretrain_set as PS

    root = out_root(args)
    ctx = Ctx()
    const, band_of, keep = pilot_constant(ctx, root)
    cfull = full_pool_constant(ctx, root)
    sub = curve_subsets(ctx.parts["pilot"])
    out = {"plan": "docs/direct-model-stems-plan.md amendment 4 (descriptive)", "arm": "Dstem", "ns": list(CURVE_NS),
           "target_n": CURVE_TARGET_N, "levels": {}, "fit": {}, "per_seed": {}, "capped": {}, "constant": {},
           "best_epochs": {}, "edge_flags": [], "missing": [], "smoke": bool(args.smoke),
           "merge_pool": {n: merge_pool_problems([ctx.rows[i] for i in sub[n]]) for n in (1250, 2500)},
           "note": "the band interval does not capture common-mode seed noise (both seeds share every band)"}
    d_target = math.log2(CURVE_TARGET_N / 5000)

    def iv(d):
        return PS.band_t_interval(PS.by_band(d, band_of)) if d else None

    def bands(d):
        return {b: sum(v) / len(v) for b, v in PS.by_band(d, band_of).items()}

    for ro in ("R_in", "R_out"):
        k = keep[ro] & set(const)
        out["constant"][ro] = {"5k": iv({i: const[i] for i in k}), "full_pool": iv({i: cfull[i] for i in k}),
                               "full_minus_5k": iv({i: cfull[i] - const[i] for i in k})}
        per_n, seed_n = {}, {s: {} for s in TRAIN_SEEDS}
        for n in CURVE_NS:
            runs = []
            for seed in TRAIN_SEEDS:
                r = _load(run_path(root, "Dstem", str(n), seed))
                per = ((r or {}).get("readouts") or {}).get(ro, {}).get("per_example") if r else None
                if not per:
                    out["missing"].append(f"Dstem-{n}-{seed} {ro}")
                    continue
                runs.append(per)
                cap = r.get("max_epochs") or epoch_cap(n)
                out["best_epochs"][f"{n}-{seed}"] = {"best": r.get("best_epoch"), "cap": cap, "run": r.get("epochs_run")}
                if ro == "R_in" and r.get("best_epoch") is not None and r["best_epoch"] >= cap - CURVE_EDGE:
                    out["edge_flags"].append(f"Dstem-{n}-{seed}: best epoch {r['best_epoch']} within {CURVE_EDGE} of {cap}")
                d1 = {i: per[i] - const[i] for i in k if i in per}
                seed_n[seed][n] = bands(d1)
                out["levels"][f"{ro} n={n} seed {seed}"] = iv(d1)
            if not runs:
                continue
            sa = PS.seed_avg(runs, k)
            d = {i: sa[i] - const[i] for i in sa}
            out["levels"][f"{ro} n={n}"] = iv(d)
            per_n[n] = bands(d)
        if len(per_n) >= 2:
            f = curve_fit(per_n)
            out["fit"][ro] = {"slope_per_doubling": f["slope"], "at_20311": f["at_target"],
                              "per_band": {b: {"slope": v[0], "at_20311": v[1]} for b, v in f["per_band"].items()},
                              "points": sorted(per_n)}
        out["per_seed"][ro] = {s: curve_fit(v)["at_target"] for s, v in seed_n.items() if len(v) >= 2}
        if 2500 in per_n and 5000 in per_n:
            cp = {b: capped_projection(per_n[2500][b], per_n[5000][b], d_target) for b in per_n[5000] if b in per_n[2500]}
            out["capped"][ro] = PS.band_t_interval({b: [v] for b, v in cp.items()})
    if out["missing"] and not args.smoke:
        raise SystemExit(f"runs or readouts missing: {out['missing']}")
    fin = out["fit"].get("R_in") or {}
    out["reading"] = probe_reading(fin.get("at_20311"))
    out["advisory"] = advisory(fin.get("at_20311"), fin.get("slope_per_doubling"))
    out["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(root / "pilot" / "curve.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    for ro, c in out["constant"].items():
        print(f"  constant E {ro}: 5k {f(c['5k'])}; full pool {f(c['full_pool'])}; full - 5k {f(c['full_minus_5k'])}")
    for k_, v in out["levels"].items():
        print(f"  E - constant {k_:26s} {f(v)}")
    for ro, v in out["fit"].items():
        print(f"  {ro}: slope per doubling {f(v['slope_per_doubling'])}; at 20,311 {f(v['at_20311'])} (log-linear, likely "
              f"optimistic given part C's flattening); capped {f(out['capped'].get(ro))}; per seed "
              + ", ".join(f"{s}: {f(x)}" for s, x in out["per_seed"][ro].items()))
    print("  best epochs", out["best_epochs"], "| merge pool", out["merge_pool"])
    for e in out["edge_flags"]:
        print("  FLAG:", e)
    print("  note:", out["note"])
    if out["advisory"]:
        print(out["advisory"] + " (advisory: for the user; it pauses nothing)")
    print(f"PROBE {out['reading']} (descriptive, amendment 4)")


def cmd_constant_check(args):
    """Descriptive, zero renders, CPU only, no model is run: each pilot run's stored per-example E
    on R_out and R_in (as pilot-report reads them) against the constant predictor (the pilot's
    training-label median per amp and base class), paired, band-clustered t; per run and per arm
    seed-averaged."""
    from learn import pretrain_set as PS

    if not args.pilot:
        raise SystemExit("constant-check needs --pilot (the only reading declared)")
    root = out_root(args)
    ctx = Ctx()
    const, band_of, keep = pilot_constant(ctx, root)
    out = {"descriptive": True, "smoke": bool(args.smoke), "runs": {}, "arms": {}, "missing": [],
           "constant_E": {}, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    for ro in ("R_in", "R_out"):
        k = keep[ro] & set(const)
        out["constant_E"][ro] = PS.band_t_interval(PS.by_band({i: const[i] for i in k}, band_of)) if k else None
    for arm in ARMS:
        pers = {"R_in": [], "R_out": []}
        for seed in TRAIN_SEEDS:
            r = _load(run_path(root, arm, "5000", seed))
            if not r or not r.get("readouts"):
                out["missing"].append(f"{arm}-{seed}")
                continue
            for ro in ("R_in", "R_out"):
                per = (r["readouts"].get(ro) or {}).get("per_example") or {}
                if per:
                    pers[ro].append(per)
                out["runs"][f"{arm}-{seed} {ro}"] = paired(per, const, band_of, keep[ro]) if per else None
        for ro, runs in pers.items():
            if runs:
                out["arms"][f"{arm} {ro}"] = paired(PS.seed_avg(runs, keep[ro]), const, band_of, keep[ro])
    _save(root / "pilot" / "constant-check.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    print("constant E", {ro: f(v) for ro, v in out["constant_E"].items()})
    for k, v in {**out["runs"], **out["arms"]}.items():
        print(f"  E - constant {k:24s} {f(v)}")
    if out["missing"]:
        print("runs without stored readouts (run pilot-report first):", out["missing"])
    print("CONSTANT-CHECK (descriptive)")


def xlance_transfer_table(per_x, per_m, const, band_of, keep):
    """Amendment 2's pilot transfer reading (descriptive): per arm, runs' per-example E on R_in with
    xlance_g stems (per_x[arm] = [per seed]) and with Mega-53 stems (per_m, the same runs' stored
    R_in), on the examples both have: xlance_g - Mega-53 and each against the constant, seed-averaged
    and per seed, paired, band-clustered t. -> {key: (mean, lo, hi, bands) or None}."""
    from learn import pretrain_set as PS

    out = {}
    for arm in per_x:
        xs, ms = per_x[arm], per_m.get(arm) or []
        if not xs or len(xs) != len(ms):
            out[f"{arm} xlance_g-mega53"] = None
            continue
        k = set(keep) & set.intersection(*(set(r) for r in xs + ms))
        sx, sm = PS.seed_avg(xs, k), PS.seed_avg(ms, k)
        out[f"{arm} xlance_g-mega53"] = paired(sx, sm, band_of, k)
        out[f"{arm} xlance_g-constant"] = paired(sx, const, band_of, k)
        out[f"{arm} mega53-constant"] = paired(sm, const, band_of, k)
        for n, (x, m) in enumerate(zip(xs, ms)):
            out[f"{arm} seed {n} xlance_g-mega53"] = paired(x, m, band_of, k)
    return out


def cmd_pilot_xlance_readout(args):
    """Amendment 2, descriptive, zero renders, decides nothing: the stored pilot runs (4 arms x 2
    seeds, trained on Mega-53 stems) read V_sep's R_in with xlance_g stems against the same runs'
    stored Mega-53 R_in, paired per example, band-clustered t; and E - constant (the pilot's
    constant). Bannockburn and every MUSDB18-tagged section left out, as pilot-report. CPU by
    default (the MPS separates); DS_DEVICE=mps to use it."""
    import torch

    from learn import pretrain_set as PS

    root = out_root(args)
    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    ctx = Ctx()
    ready = vsep_ready(ctx, root, args.smoke, STEP_SEP)
    if ready is None:
        raise SystemExit(f"V_sep's {STEP_SEP} stems are not built")
    const, band_of, keep = pilot_constant(ctx, root)
    built = {str(r["i"]) for r in ready["R_in"]}
    k_in = keep["R_in"] & built
    rows = [r for r in ready["R_in"] if str(r["i"]) in k_in]
    if not rows:
        raise SystemExit("no V_sep example to read")
    dev = torch.device("mps" if os.environ.get("DS_DEVICE") == "mps" and torch.backends.mps.is_available() else "cpu")
    torch.set_num_threads(2)
    per_x, per_m, missing, models = {}, {}, [], {}
    for arm in ARMS:
        val = None
        for seed in TRAIN_SEEDS:
            rp = run_path(root, arm, "5000", seed)
            r = _load(rp)
            if not r or not (r.get("readouts") or {}).get("R_in"):
                missing.append(f"{arm}-{seed}")
                continue
            mp = rp.with_suffix(".pt")
            if hashlib_file(mp) != r["model_sha256"]:
                raise SystemExit(f"{mp.name}: hash differs from its run record")
            net = PS.build_net()
            net.load_state_dict(torch.load(mp, map_location="cpu"))
            net = net.to(dev).eval()
            if val is None:
                val = readout_tensors(root, rows, STEP_SEP, arm)
            per, _, _ = PS.evaluate(net, val, dev)
            per_x.setdefault(arm, []).append(per)
            per_m.setdefault(arm, []).append(r["readouts"]["R_in"]["per_example"])
            models[f"{arm}-{seed}"] = r["model_sha256"]
            print(f"{arm} seed {seed}: {len(per)} examples read with {STEP_SEP} stems", flush=True)
    if missing and not args.smoke:
        raise SystemExit(f"pilot runs missing or without stored R_in: {missing}")
    table = xlance_transfer_table(per_x, per_m, const, band_of, k_in)
    out = {"plan": "docs/direct-model-stems-plan.md amendment 2 (descriptive; decides nothing)", "descriptive": True,
           "smoke": bool(args.smoke), "examples": len(rows), "stem_sep": STEP_SEP, "device": str(dev),
           "models": models, "missing": missing, "contrasts": table, "per_example_xlance_g": per_x,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(root / "pilot" / "xlance-readout.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    print(f"[R_in, {len(rows)} examples]")
    for k, v in table.items():
        print(f"  {k:36s} {f(v)}")
    print("PILOT-XLANCE-READOUT (descriptive)")


def part_c_rows(ids):
    """{i: part C's row (its id, section, band, split, early-stop flag, amp, base and label)} for `ids`,
    streamed line by line from part C's row shards, the last row of an id winning (`all_rows`)."""
    from learn import pretrain_set as PS

    want, out = set(ids), {}
    keys = ("i", "section", "band", "split", "early_stop", "amp", "base", "label")
    for f in sorted((PS.OUT / "rows").glob("shard-*.jsonl")):
        with open(f) as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue                                   # a torn last line (`read_rows` skips it too)
                if r["i"] in want:
                    out[r["i"]] = {k: r[k] for k in keys}
    missing = want - set(out)
    if missing:
        raise SystemExit(f"{len(missing)} ids have no part C row")
    return out


def readout_check_table(per, const, band_of, ids):
    """Amendment 5's sanity check on one set of early-stopping examples: each readout's E (band-weighted
    and the example mean) and its paired, band-clustered contrasts with the constant and with the
    previous readout. per: {tag: {i: E}}."""
    from learn import pretrain_set as PS

    keep = set(ids)
    out = {"examples": len(keep), "levels": {}, "example_mean": {}, "contrasts": {}}
    for tag, p in {"constant": const, **per}.items():
        sel = {i: p[i] for i in keep if i in p}
        out["levels"][tag] = PS.band_t_interval(PS.by_band(sel, band_of)) if sel else None
        out["example_mean"][tag] = sum(sel.values()) / len(sel) if sel else None
        if tag != "constant":
            out["contrasts"][f"{tag} - constant"] = paired(p, const, band_of, keep)
    for a, b in (("A1", "top"), ("A1+A2", "A1"), ("A1+A2+A3", "A1+A2"), ("A1+A2+A3", "top")):
        if a in per and b in per:
            out["contrasts"][f"{a} - {b}"] = paired(per[a], per[b], band_of, keep)
    return out


def cmd_readout_check(args):
    """Amendment 5's sanity check (descriptive, zero renders, CPU, decides nothing): the pilot's two
    stored D_stem runs on the pilot's early-stopping set only (998 examples, Mega-53 stems as trained;
    V_sep is never read). E over the audible knobs (the unmasked E beside) of the old top-component
    readout (seed-averaged; the pooled ensemble), A1, A1+A2 and A1+A2+A3 against the pilot's constant
    (its training-label medians over the audible labels). A3 is fitted on one fold of the
    early-stopping sections (seed 20261086) and scored on the other, both ways; the primary reading
    scores fold 1 with fold 0's weights. Output: pilot/readout-check.json."""
    import torch

    from learn import pretrain_set as PS
    from learn import song_model as SM

    root = out_root(args)
    if args.smoke and not args.out:
        raise SystemExit("--smoke writes into a scratch --out only")
    torch.set_num_threads(2)
    # the pilot's own build rows and part C's labels, streamed (Ctx would hold all of part C's rows)
    mixrows, stemrows = build_rows(root, "pilot", "mix"), build_rows(root, "pilot", PILOT_SEP)
    final = refusals(mixrows, stemrows, set(mixrows))
    ids = sorted(i for i in mixrows if i not in final and i in stemrows)
    rowc = part_c_rows(ids)
    for i in ids:
        if any(rowc[i][k] != mixrows[i][k] for k in ("section", "band", "amp", "base", "early_stop", "split")):
            raise SystemExit(f"{i}: the pilot's build row and part C's row disagree")
    es = [rowc[i] for i in ids if rowc[i]["early_stop"]]
    if any(r["i"] >= VAL_BASE_ID or r["split"] != "train" for r in es):
        raise SystemExit("the sanity check reads the pilot's early-stopping set only, never V_sep")
    nets, hashes = [], {}
    for seed in TRAIN_SEEDS:
        rp = run_path(root, "Dstem", "5000", seed)
        r = _load(rp)
        if r is None:
            raise SystemExit(f"{rp.name} missing")
        if (r["early_stop"] != len(es) or set(r["dropped_refused"]) != final) and not args.smoke:
            raise SystemExit(f"{rp.name}: early-stopped on {r['early_stop']} examples, not these {len(es)}")
        mp = rp.with_suffix(".pt")
        if hashlib_file(mp) != r["model_sha256"]:
            raise SystemExit(f"{mp.name}: hash differs from its run record")
        net = PS.build_net()
        net.load_state_dict(torch.load(mp, map_location="cpu"))
        nets.append(net.eval())
        hashes[seed] = r["model_sha256"]
    es = es[:args.limit or None]
    med = label_medians([rowc[i] for i in ids if not rowc[i]["early_stop"]], encode_audible)   # pilot_medians, masked
    outs, who, Y = run_rows(nets, es, lambda rr: readout_tensors(root, rr, PILOT_SEP, "Dstem"), chunk=16, batch=16)
    cell_of = {r["i"]: (r["amp"], r["base"]) for r in es}
    band_of = {r["i"]: r["band"] for r in es}
    fold = section_folds(es)
    out = {"plan": "docs/direct-model-stems-plan.md amendment 5, sanity check (descriptive; decides nothing)",
           "descriptive": True, "smoke": bool(args.smoke), "models": hashes, "stem_sep": PILOT_SEP,
           "examples": len(es), "bands": len(set(band_of.values())), "fold_seed": READOUT_CHECK_SEED,
           "fold_sections": {f: len({r["section"] for r in es if fold[r["i"]] == f}) for f in (0, 1)},
           "fold_examples": {f: sum(1 for r in es if fold[r["i"]] == f) for f in (0, 1)}, "time": None}
    for mname, Yx, enc in (("masked", silent_masks(Y), encode_audible), ("unmasked", Y, SM.encode)):
        const = const_errors(es, med, enc)
        sc, ans, lab, _ = score_all(outs, who, Yx, cell_of, med, {})
        keep = set(ans)
        per = {"top": PS.seed_avg(sc["per_seed"], keep), "top ensemble": sc["ensemble"],
               "A1": PS.seed_avg(sc["A1"], keep), "A1+A2": sc["A1+A2"]}
        tabs, crossed = {}, {}
        for f in (0, 1):
            tabs[f] = fit_pull_table({i: a for i, a in ans.items() if fold[i] == f}, lab, cell_of, med)
            crossed.update(pulled_errors(ans, lab, cell_of, med, tabs[f], [i for i in ans if fold[i] != f])[0])
        per["A1+A2+A3"] = crossed                            # each example scored by the other fold's weights
        whole = fit_pull_table(ans, lab, cell_of, med)
        insample = pulled_errors(ans, lab, cell_of, med, whole, list(ans))[0]
        out[mname] = {
            "fold 1 (primary: A3 fitted on fold 0)": readout_check_table(per, const, band_of, [i for i in ans if fold[i] == 1]),
            "fold 0 (A3 fitted on fold 1)": readout_check_table(per, const, band_of, [i for i in ans if fold[i] == 0]),
            "both folds (each scored by the other's weights)": readout_check_table(per, const, band_of, list(ans)),
            "in-sample (A3 fitted and scored on the whole set)": readout_check_table(
                {**per, "A1+A2+A3": insample}, const, band_of, list(ans)),
            "pull": {f"fit on fold {f}": pull_summary(t) for f, t in tabs.items()} | {"fit on all": pull_summary(whole)},
            "weights_fold0": table_json(tabs[0])}
    out["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(root / "pilot" / "readout-check.json", out)

    def f(v):
        return "n/a" if v is None else f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] ({v[3]} bands)"

    print(f"early-stopping set: {len(es)} examples, {out['bands']} bands; folds {out['fold_sections']} sections, "
          f"{out['fold_examples']} examples (seed {READOUT_CHECK_SEED})")
    for mname in ("masked", "unmasked"):
        for k, t in out[mname].items():
            if not isinstance(t, dict) or "levels" not in t:
                continue
            print(f"[{mname}: {k}; {t['examples']} examples]")
            for tag, v in t["levels"].items():
                print(f"  E {tag:14s} {f(v)}  (example mean {t['example_mean'][tag]:.4f})")
            for c, v in t["contrasts"].items():
                print(f"  {c:24s} {f(v)}")
        print(f"  pull ({mname}): {out[mname]['pull']}")
    print("READOUT-CHECK (descriptive)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("separate", "move", "reliance", "audit-mix", "sepcheck", "build", "train",
                                    "pilot-report", "time-mps", "readout", "stems", "parity", "predict", "render",
                                    "report", "constant-check", "curve", "pilot-xlance-readout", "readout-check"))
    ap.add_argument("--sep", choices=("mega53", "htdemucs", "xlance_g"),
                    help="build --stage stem: the separator (default: xlance_g for the rest, mega53 for the pilot and "
                         "V_sep); train --n 5000|2500|1250: the stem arms' stems (default mega53); train --n full, "
                         "readout, stems, parity, predict: step 3/4's stems (default xlance_g, amendment 2)")
    ap.add_argument("--part", choices=("pilot", "vsep", "rest"))
    ap.add_argument("--stage", choices=("mix", "stem"))
    ap.add_argument("--shard", type=parse_shard, default=(0, 1), help="mix stage: whole sections, balanced (shard_sections)")
    ap.add_argument("--device", choices=("mps", "cpu"), default="mps", help="stem stage (Mega-53, xlance_g); time-mps")
    ap.add_argument("--order", choices=("asc", "desc"), default="asc",
                    help="stem stage: two workers (MPS asc, CPU desc) meet in the middle")
    ap.add_argument("--setting", choices=("fast", "stored"), help="smoke tests only: a Mega-53 setting without 1c")
    ap.add_argument("--disk-guard-gb", type=float, default=None,
                    help=f"default {DISK_GUARD_GB:.0f}; the pilot build may go to {DISK_GUARD_PILOT_GB:.0f} ({DISK_OVERRIDE_NOTE})")
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--n", default="5000", choices=("1250", "2500", "5000", "full"),
                    help="5000: the pilot; 1250/2500: amendment 4's curve probe (Dstem only); full: step 3")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--epochs", type=int, help=f"at most {MAX_EPOCHS} (smoke tests: fewer)")
    ap.add_argument("--out", help="a scratch output root instead of ~/ndsp-presets/learn/direct-stems (smoke tests)")
    ap.add_argument("--limit", type=int, help="build: the first N examples of the part (smoke tests, scratch --out only)")
    ap.add_argument("--smoke", action="store_true",
                    help="train / pilot-report / readout / predict on whatever is built (scratch --out only)")
    ap.add_argument("--pilot", action="store_true", help="constant-check: the pilot's runs")
    ap.add_argument("--reevaluate", action="store_true", help="parity: the stored record under amendment 3 (zero renders)")
    ap.add_argument("--no-ka", action="store_true", help="stems: the stage F stems only (no known-answer crops)")
    a = ap.parse_args(argv)
    if a.sep == "htdemucs":
        os.environ.setdefault("HF_HUB_OFFLINE", "1")          # the cached htdemucs model only, before any import
    if a.cmd == "separate" and not a.sep:
        ap.error("separate needs --sep")
    if a.cmd == "build" and not (a.part and a.stage):
        ap.error("build needs --part and --stage")
    if a.cmd == "train" and not (a.arm and a.seed is not None):
        ap.error("train needs --arm and --seed")
    {"separate": cmd_separate, "move": cmd_move, "reliance": cmd_reliance, "audit-mix": cmd_audit_mix,
     "sepcheck": cmd_sepcheck, "build": cmd_build, "train": cmd_train, "pilot-report": cmd_pilot_report,
     "time-mps": cmd_time_mps, "readout": cmd_readout, "stems": cmd_stems, "parity": cmd_parity,
     "predict": cmd_predict, "render": cmd_render, "report": cmd_report,
     "constant-check": cmd_constant_check, "curve": cmd_curve,
     "pilot-xlance-readout": cmd_pilot_xlance_readout, "readout-check": cmd_readout_check}[a.cmd](a)


if __name__ == "__main__":
    main()
