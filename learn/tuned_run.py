"""LOUDAR with a ledger-pinned prior (`docs/prior-tune-plan.md`, unit T5; ledger `preset-ladder` `phase_scratch_tune`):
`loudar_run`'s clip path, the network's EMA weights either the released checkpoint's or a fine-tuned checkpoint sealed
on the route branch (`prior_tune.ROUTE_REF`). Runs in `~/ndsp-presets/tools/loudar-venv` on the CPU at 4 threads.

    $LV learn/tuned_run.py check --models ~/ndsp-presets/tools/codec-models --code ~/ndsp-presets/tools/loudar
    $LV learn/tuned_run.py run --inp PF/fs/loudar/in/ld-stem --out <dir> --sets bks panel --seed-slot 0 \\
        --prior released | --prior PF/fs/tune/ck/ema-<n>.pt --prior-sha <sha256> --models ... --code ...

**What runs.** `build_with` is `loudar_run.build` line for line (its YAML files, `tester_args(setting)`, the sampler)
with one change: the EMA weights come from `--prior`. The clip path is `loudar_run.run_clip` itself (the level rule,
the padding, the seeded operator, run and decode), and the seeds are `loudar_run.seeds(slot, j)` with j the part's
index in in.json's sorted keys, as `loudar_run.cmd_run` sets them. LOUDAR's files the sampler path reads are pinned by
sha256 (`SAMPLER_FILES`: the stored `ld-stem` run record's `code_sha256`); a pin that fails stops the run.

**The prior.** `released`: `loudar_run.load_checkpoint` (size, sha256, revision, the manifest, the pickle globals and
the guarded weights-only load). A fine-tuned file: its sha256 must be sealed on the route branch, in
`phase_scratch_tune_kept` (the dev sets only, for the dev screen) or `phase_scratch_tune_model` (any set; the fresh
parts only after PT-go); its pickle globals (listed by `pickletools`, nothing executed) must be torch's own
(`loudar_run.TORCH_GLOBALS`); it loads weights-only, `state["ema"]` alone (`loudar_run.ema_only`), strictly into the
network.

**The check (T5's acceptance).** With the released weights, the first two dev clips (in.json's sorted bks keys) through
this module's path must be byte-equal (float32 samples) to the stored `ld-stem` outputs. -> PF/fs/tune/t5-check.json.

**The file rule.** An `open` audit hook as the prior probe's: writes only under --out (or the tune folder for the
check), reads of data only under the LOUDAR inputs, the tune folder and the models; no weights file is written.

The pure parts are tested in tests/test_prior_tune.py; the top-level imports are the standard library, `loudar_run`
and `prior_tune` (stdlib-only at their tops).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

try:
    from learn import loudar_run as LR
    from learn import prior_tune as PT
except ImportError:                    # run as a script ($LV learn/tuned_run.py): learn/ is sys.path[0]
    import loudar_run as LR
    import prior_tune as PT

PP = PT.PP
# The files loudar_run.build's sampler path reads, as the stored ld-stem and ld-stem-b run records' code_sha256
SAMPLER_FILES = {
    "conf/tester/blind_estimation_m2l_EDM_guitar.yaml": "567e083948f108575bdfe8cf2384e0bc86b12edde1b14c6a28926205b67eb2e4",
    "conf/network/dit_M2L.yaml": "fe332e6766b76f7fff0bc20607314933b681f35e64e2961a8d580a0432258cbb",
    "conf/diff_params/FM_to_EDM_m2l.yaml": "bdbded1c9293b11987dc57336291179952a82cfe9361dbe2d92b5d7cc8c8bdb2",
    "testing/DPS_EM.py": "3db1dcefd48a0239677772037075da57d244a1754356f9d765d559c1e02d3237",
    "testing/operators/latent_models.py": "0a30a234d523f79cfbb14a970c29c2b3e44c29e3e65aeb279cccbc47a83ef833",
    "diff_params/diffusion_latent.py": "551c874467a499c7b3634b59da6629851cf0f135071172a75dc36b2135d45ac8",
    "networks/dit.py": "fe7529323b52eecf45db4113daf41a9493b0c2f4285298dfdd2061cd40ca3088",
    "networks/transformer.py": "116b1da3bd61c1a721b444377f2ae278b410922ee2401569caae7befb5287c6d",
}
RELEASED = "released"
TUNED_GLOBALS = frozenset(LR.TORCH_GLOBALS)
CHECK_CLIPS = 2
CHECK_SET = "bks"


# --- the pure rules ---------------------------------------------------------------------------------------------------

def sampler_refusals(shas, pins=None):
    """(Pure.) The sampler path's pins that fail. shas {rel path: sha256 or None}. -> sorted list."""
    pins = SAMPLER_FILES if pins is None else pins
    return sorted(f"{f}: sha256 not the pin" for f, s in pins.items() if shas.get(f) != s)


def tuned_globals_refusal(found):
    """(Pure.) A fine-tuned file's pickle globals must be torch's own (no class of anyone else's). -> why, or None."""
    other = sorted(set(found) - TUNED_GLOBALS)
    return f"the prior file pickles {other}: not torch's own; stop and ask" if other else None


def prior_refusal(prior, sha, entry, sets):
    """(Pure.) Why a prior may not run on `sets`, or None. `released` always may. A file's sha256 must be sealed on the
    route branch: phase_scratch_tune_model for any set, phase_scratch_tune_kept for the dev sets only."""
    if prior == RELEASED:
        return None
    if not sha:
        return "a fine-tuned prior needs --prior-sha"
    model = ((entry or {}).get(PT.KEY_MODEL) or {}).get("sha256")
    if sha == model:
        return None
    if sha in PT.kept_shas(entry).values():
        extra = sorted(set(sets) - set(PT.DEV_SETS))
        return None if not extra else (f"a kept checkpoint runs on the dev sets only, not {extra}: the fresh parts "
                                       f"wait for {PT.KEY_MODEL}")
    return f"the prior's sha256 {sha[:12]} is sealed neither in {PT.KEY_KEPT} nor in {PT.KEY_MODEL} on {PT.ROUTE_REF}"


def check_keys(in_parts, n=CHECK_CLIPS, s=CHECK_SET):
    """(Pure.) The check's clips: the first n of in.json's sorted keys in the set."""
    return LR.keys_for(in_parts, [s])[:n]


def check_verdict(rows):
    """(Pure.) T5 passes when every check clip is byte-equal to the stored ld-stem output. rows: [{"equal": bool}]."""
    return bool(rows) and all(r.get("equal") is True for r in rows)


# --- LOUDAR (torch inside) ------------------------------------------------------------------------------------------------

class RunAudit(PP.Audit):
    """The probe's file rule with this run's roots: the inputs and the prior read, writes only under `out`."""

    def __init__(self, code, models, out_dir, data_root, extra_roots):
        super().__init__(code, models, out_dir, data_root)
        home, roots, w, mo, dr = self.args
        self.args = (home, tuple(sorted(set(roots) | {str(pathlib.Path(r).resolve()) for r in extra_roots})), w, mo,
                     dr)


def load_prior(prior, sha, manifest, network):
    """The EMA weights into `network`. -> the prior's record."""
    import torch

    if prior == RELEASED:
        from huggingface_hub import hf_hub_download

        ema, ck = LR.load_checkpoint(hf_hub_download(repo_id=LR.LOUDAR_REPO, filename=LR.CHECKPOINT,
                                                     local_files_only=True), manifest)
        network.load_state_dict(ema)
        return dict(ck, prior=RELEASED)
    p = pathlib.Path(prior)
    got = LR.file_sha(p)
    if got != sha:
        raise SystemExit(f"{p.name}: sha256 {got[:12]}, not --prior-sha's")
    found = LR.pickle_globals(p)
    why = tuned_globals_refusal(found)
    if why:
        raise SystemExit(why)
    state = torch.load(str(p), map_location="cpu", weights_only=True)
    ema = LR.ema_only(state)
    del state
    network.load_state_dict(ema, strict=True)
    return {"prior": "tuned", "sha256": got, "globals": found, "bytes": p.stat().st_size}


def build_with(code, models, setting, manifest, prior, sha=None):
    """`loudar_run.build` with the EMA weights from `prior` (and the sampler path's pins checked first)."""
    LR.set_env(models)
    src = pathlib.Path(code).expanduser() / "src"
    why = sampler_refusals({f: (LR.file_sha(src / f) if (src / f).is_file() else None) for f in SAMPLER_FILES})
    if why:
        raise SystemExit(f"LOUDAR's sampler files are not the pinned: {why}")
    import torch

    import omegaconf
    why = LR.version_refusal(torch.__version__, omegaconf.__version__)
    if why:
        raise SystemExit(why)
    torch.set_num_threads(LR.THREADS)
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    import hydra
    from omegaconf import OmegaConf

    tester = OmegaConf.load(src / LR.TESTER_YAML)
    over = OmegaConf.create(LR.tester_args(setting))
    tester = OmegaConf.merge(tester, over)
    args = OmegaConf.create({"tester": tester, "network": OmegaConf.load(src / LR.NETWORK_YAML),
                             "diff_params": OmegaConf.load(src / LR.DIFF_YAML), "exp": {"sample_rate": LR.SR}})
    diff_params = hydra.utils.instantiate(args.diff_params)
    network = hydra.utils.instantiate(args.network)
    ck = load_prior(prior, sha, manifest, network)
    network = network.to("cpu").eval()
    sampler = hydra.utils.instantiate(args.tester.sampler, network, diff_params, args)
    return {"torch": torch, "hydra": hydra, "args": args, "diff_params": diff_params, "sampler": sampler,
            "checkpoint": ck, "code_sha256": {f: LR.file_sha(src / f) for f in SAMPLER_FILES}}


def run(code, models, inp, out, sets, setting, slot, prior, prior_sha=None, entry=None, data_dir=None, audit=None):
    """LOUDAR on every clip of the named sets in `inp` (in.json's), each refused unless in.json's sha256 and
    loudar_run's length, written once to `out` with run-<name>-<sets>.json (the prior's sha256 in it). A caller that
    runs several outs in one process passes one `audit` (audit hooks cannot be removed)."""
    import numpy as np

    entry = PT.require_route() if entry is None else entry
    why = prior_refusal(prior, prior_sha, entry, sets)
    if why:
        raise SystemExit(why)
    inp, out = pathlib.Path(inp).expanduser(), pathlib.Path(out).expanduser()
    if audit is None:                  # one audit a process: a caller running several outs passes its own
        audit = RunAudit(code, models, out, data_dir or PT.DATA,
                         [inp.parent] + ([] if prior == RELEASED else [pathlib.Path(prior).parent]))
    name = out.name
    rec_p = out / f"run-{name}-{'-'.join(sorted(sets))}.json"
    if rec_p.exists():
        raise SystemExit(f"{rec_p} exists: never overwritten")
    in_rec = json.loads((inp.parent / "in.json").read_text())["names"][inp.name]
    keys = LR.keys_for(in_rec["parts"], sets)
    all_keys = sorted(in_rec["parts"])
    for k in keys:
        if (out / f"{k}.npy").exists():
            raise SystemExit(f"{PT.tag(k)}.npy exists: never overwritten")
    manifest = json.loads((pathlib.Path(models).expanduser() / "manifest.json").read_text())
    m = build_with(code, models, setting, manifest, prior, prior_sha)
    out.mkdir(parents=True, exist_ok=True)
    secs, parts = [], {}
    for k in keys:
        f = inp / f"{k}.npy"
        x = np.load(f)
        why = LR.input_refusal({"parts": in_rec["parts"]}, k, LR.file_sha(f), len(x), bool(np.isfinite(x).all()))
        if why:
            raise SystemExit(why)
        sd = LR.seeds(slot, all_keys.index(k))
        t0 = time.time()
        y, loss = LR.run_clip(m, x, sd)
        secs.append(time.time() - t0)
        if not np.isfinite(y).all():
            raise SystemExit(f"{PT.tag(k)}: a non-finite output")
        np.save(out / f"{k}.npy", y)
        parts[k] = {"sha256": LR.file_sha(out / f"{k}.npy"), "seeds": sd, "seconds": secs[-1], "operator_loss": loss}
        print(f"{len(parts)}/{len(keys)} {PT.tag(k)}: {secs[-1]:.0f} s", flush=True)
    anomaly = audit.anomalies()
    rec_p.write_text(json.dumps({"plan": PT.PLAN, "unit": "T5", "setting": setting, "tester": LR.tester_args(setting),
                                 "seed_slot": slot, "sets": sorted(sets), "commit": LR.LOUDAR_COMMIT,
                                 "code_sha256": m["code_sha256"], "checkpoint": m["checkpoint"],
                                 "versions": LR.versions(), "threads": LR.THREADS, "device": "cpu",
                                 "env": {k: os.environ.get(k) for k in LR.ENV}, "anomaly": anomaly,
                                 "file_events": audit.events,
                                 "seconds_a_clip": sum(secs) / len(secs) if secs else None, "parts": parts,
                                 "time": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1))
    if anomaly:
        raise SystemExit(f"PT-anomaly: {anomaly}")
    print(f"TUNED RUN DONE {name}: {len(parts)} clips, prior {m['checkpoint'].get('prior')}")


def cmd_run(a):
    run(a.code, a.models, a.inp, a.out, a.sets, a.setting, a.seed_slot, a.prior, a.prior_sha, data_dir=a.data_dir)


def cmd_check(a):
    """T5: the released weights through this module's path on the first two dev clips, byte-equal to stored ld-stem.
    -> PF/fs/tune/t5-check.json."""
    import numpy as np

    PT.require_route()
    loudar = PT.pf_dir(a.data_dir) / "fs" / "loudar"
    outp = PT.tune_dir(a.data_dir) / "t5-check.json"
    if outp.exists():
        raise SystemExit(f"{outp} exists: never overwritten")
    audit = RunAudit(a.code, a.models, PT.tune_dir(a.data_dir), a.data_dir, [loudar])
    in_rec = json.loads((loudar / "in" / "in.json").read_text())["names"]["ld-stem"]
    stored = json.loads((loudar / "out" / "ld-stem" / "run-ld-stem-bks-panel.json").read_text())
    if stored["setting"] != PT.SETTING or stored["seed_slot"] != 0:
        raise SystemExit("the stored ld-stem record is not the gate's setting at seed slot 0")
    keys = check_keys(in_rec["parts"])
    all_keys = sorted(in_rec["parts"])
    manifest = json.loads((pathlib.Path(a.models).expanduser() / "manifest.json").read_text())
    m = build_with(a.code, a.models, PT.SETTING, manifest, RELEASED)
    rows = []
    for k in keys:
        f = loudar / "in" / "ld-stem" / f"{k}.npy"
        x = np.load(f)
        why = LR.input_refusal({"parts": in_rec["parts"]}, k, LR.file_sha(f), len(x), bool(np.isfinite(x).all()))
        if why:
            raise SystemExit(why)
        sd = LR.seeds(0, all_keys.index(k))
        if sd != stored["parts"][k]["seeds"]:
            raise SystemExit(f"{PT.tag(k)}: the seeds are not the stored run's")
        t0 = time.time()
        y, _ = LR.run_clip(m, x, sd)
        sp = loudar / "out" / "ld-stem" / f"{k}.npy"
        if LR.file_sha(sp) != stored["parts"][k]["sha256"]:
            raise SystemExit(f"{PT.tag(k)}: the stored output is not its run record's")
        ref = np.load(sp)
        eq = bool(ref.dtype == y.dtype and ref.shape == y.shape and ref.tobytes() == y.tobytes())
        rows.append({"part": PT.tag(k), "equal": eq, "seconds": time.time() - t0,
                     "max_abs_diff": float(np.max(np.abs(ref.astype(np.float64) - y.astype(np.float64))))})
        print(f"{PT.tag(k)}: byte-equal {eq}", flush=True)
    anomaly = audit.anomalies()
    ok = check_verdict(rows) and not anomaly
    PT.write_json(outp, {"plan": PT.PLAN, "unit": "T5", "rows": rows, "pass": ok, "checkpoint": m["checkpoint"],
                         "code_sha256": m["code_sha256"], "anomaly": anomaly, "file_events": audit.events,
                         "versions": LR.versions(), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"T5 CHECK {'PASS' if ok else 'FAIL (PT-anomaly)'}: {rows}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--inp", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--sets", nargs="+", required=True)
    r.add_argument("--setting", default=PT.SETTING, choices=LR.SETTINGS)
    r.add_argument("--seed-slot", type=int, choices=PT.SLOTS, default=0)
    r.add_argument("--prior", required=True, help="'released' or a fine-tuned EMA file")
    r.add_argument("--prior-sha", default=None)
    c = sub.add_parser("check")
    for p in (r, c):
        p.add_argument("--models", default=PT.MODELS_DEFAULT)
        p.add_argument("--code", default=PT.CODE_DEFAULT)
        p.add_argument("--data-dir", default=str(PT.DATA))
    a = ap.parse_args(argv)
    a.models, a.code = str(pathlib.Path(a.models).expanduser()), str(pathlib.Path(a.code).expanduser())
    (cmd_run if a.cmd == "run" else cmd_check)(a)


if __name__ == "__main__":
    main()
