"""brd-search's feature process (U1; `learn/board_search.py`'s interface, `OBJECTIVE_RULES["ts-embed"]`): the adopted
model's pooled body features, served to a caller in the main venv that cannot import torch.

    $TORCH_PY -m learn.tone_embed_server [--models adopted[,C3r-all-k0,...]] [--threads 2]

Started by `learn.tone_stats.EmbedClient` (one process a render shard, torch at most `MACHINE["feature_threads"]`
threads, CPU only); never run by hand except to check it starts. It reads nothing but the model files and writes nothing.

**What it computes** is exactly `product_path.cmd_answers`' and `cmd_pick`'s feature call: per item, the model-level
uint8 log-mel of half A (`direct_stems.step4_half`'s output, computed by the caller) floored at u8 44 (-90 dB), put
through `direct_stems.model_input(m, m, lufs, lufs, "A", "sw50r", cls, "Dstem")`, then `product_path._feats` (the body's
time mean and standard deviation, both seeds averaged). One item at a time, as the shipped pick computes them, so the
features are the shipped ones to the last bit.

**Models.** `adopted`: `product_path._adopted()` (adopted-model.json's runs, both seeds, hash-checked; its input level
is reported in the handshake as `model_lufs`). A fold model name (`C3r-all-k0` .. `k3`): `pipeline_fix.load_run(name,
seed, "best")` for both seeds (ts-embed-oof, `board_search.OOF_MODELS`).

**Wire format** (binary, on the process's own stdout; anything a library prints goes to stderr):
- the handshake, one JSON line: {"ready": true, "models": [...], "model_lufs": float, "threads": n, "dim": d};
- a request: one JSON line {"op": "feats", "items": [{"model", "cls", "lufs", "shape": [mels, frames]}]}, then each
  item's uint8 bytes in order (C order);
- the answer: one JSON line {"ok": true, "n": k, "dim": d} then k * d float64 values (little-endian), or
  {"ok": false, "error": str};
- {"op": "quit"} ends it.
The pure framing (`encode_request`, `decode_header`, ...) is tested without torch in tests/test_tone_stats.py.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

ADOPTED = "adopted"
MAX_THREADS = 2                         # board_search.MACHINE["feature_threads"]


# --- the framing (pure) ---------------------------------------------------------------------------------------------------

def encode_request(items):
    """items: [(model, cls, lufs, uint8 array)] -> the request's bytes (header line, then the arrays)."""
    import numpy as np

    head, body = [], []
    for model, cls, lufs, m in items:
        a = np.ascontiguousarray(m, dtype=np.uint8)
        head.append({"model": model, "cls": cls, "lufs": float(lufs), "shape": list(a.shape)})
        body.append(a.tobytes())
    return (json.dumps({"op": "feats", "items": head}) + "\n").encode() + b"".join(body)


def item_bytes(item):
    n = 1
    for s in item["shape"]:
        n *= int(s)
    return n


def decode_header(line):
    """One JSON line (bytes) -> dict; refuses (ValueError) anything that is not a JSON object."""
    d = json.loads(line.decode() if isinstance(line, (bytes, bytearray)) else line)
    if not isinstance(d, dict):
        raise ValueError("a header is a JSON object")
    return d


def encode_answer(feats):
    """[[float] * d] * k -> the answer's bytes."""
    import numpy as np

    a = np.asarray(feats, dtype="<f8")
    k, d = (a.shape[0], a.shape[1]) if a.ndim == 2 else (0, 0)
    return (json.dumps({"ok": True, "n": int(k), "dim": int(d)}) + "\n").encode() + a.tobytes()


def decode_answer(head, payload):
    """(header dict, bytes) -> [[float] * d] * k."""
    import numpy as np

    k, d = int(head["n"]), int(head["dim"])
    if len(payload) != 8 * k * d:
        raise ValueError(f"answer payload {len(payload)} bytes, not {8 * k * d}")
    return np.frombuffer(payload, dtype="<f8").reshape(k, d).tolist() if k else []


def read_exact(f, n):
    out = bytearray()
    while len(out) < n:
        b = f.read(n - len(out))
        if not b:
            raise EOFError(f"the stream ended after {len(out)} of {n} bytes")
        out += b
    return bytes(out)


# --- the server (torch) ------------------------------------------------------------------------------------------------------

def load_models(names):
    """{name: (nets, model_lufs or None)}: the adopted pair (`product_path._adopted`) or a fold model's two seeds."""
    from learn import pipeline_fix as P
    from learn import product_path as PP

    out = {}
    for name in names:
        if name == ADOPTED:
            nets, _, lufs = PP._adopted()
            out[name] = (nets, lufs)
        else:
            out[name] = ([P.load_run(name, sd, "best")[0].eval() for sd in P.SEEDS], None)
    return out


def feats_of(nets, m8, lufs, cls):
    """The shipped feature call on one model-level uint8 half-A mel (`product_path.cmd_answers`, `cmd_pick`)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import product_path as PP

    m = np.maximum(np.asarray(m8, np.uint8), PP.FLOOR_U8)
    return PP._feats(nets, DS.model_input(m, m, float(lufs), float(lufs), PP.HALF, PP.EMBED_AMP, cls, "Dstem")[0])


STUB_LUFS = -20.0                       # the stub's made-up input level (tests only)


def stub_feats(m8, lufs):
    """(Tests only: `--stub`, no torch.) A made-up deterministic feature: the floored mel's band means and standard
    deviations in dB, then the level. Never a model's feature."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import product_path as PP

    x = PS.dequant(np.maximum(np.asarray(m8, np.uint8), PP.FLOOR_U8)).astype(np.float64)
    return np.concatenate([x.mean(1), x.std(1), [float(lufs)]]).tolist()


def serve(models, out, inp, threads, stub=False):
    import numpy as np

    loaded = load_models(models) if not stub else {m: (None, STUB_LUFS if m == ADOPTED else None) for m in models}
    lufs = loaded[ADOPTED][1] if ADOPTED in loaded else None
    hello = {"ready": True, "models": list(models), "model_lufs": lufs, "threads": threads, "stub": bool(stub)}
    out.write((json.dumps(hello) + "\n").encode())
    out.flush()
    while True:
        line = inp.readline()
        if not line:
            return
        try:
            req = decode_header(line)
            if req.get("op") == "quit":
                return
            if req.get("op") != "feats":
                raise ValueError(f"unknown op {req.get('op')!r}")
            arrs = [np.frombuffer(read_exact(inp, item_bytes(it)), np.uint8).reshape(it["shape"]) for it in req["items"]]
            fs = []
            for it, a in zip(req["items"], arrs):
                if it["model"] not in loaded:
                    raise ValueError(f"model {it['model']!r} not loaded ({list(loaded)})")
                fs.append(stub_feats(a, it["lufs"]) if stub else feats_of(loaded[it["model"]][0], a, it["lufs"], it["cls"]))
            out.write(encode_answer(fs))
        except Exception as e:   # noqa: BLE001  (reported to the caller, which refuses)
            out.write((json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}) + "\n").encode())
        out.flush()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--models", default=ADOPTED, help="comma-separated: adopted and/or fold model names")
    ap.add_argument("--threads", type=int, default=MAX_THREADS)
    ap.add_argument("--stub", action="store_true", help=argparse.SUPPRESS)   # tests: made-up features, no torch
    a = ap.parse_args(argv)
    if not 1 <= a.threads <= MAX_THREADS:
        raise SystemExit(f"--threads in 1..{MAX_THREADS} (board_search.MACHINE['feature_threads'])")
    os.environ.setdefault("OMP_NUM_THREADS", str(a.threads))
    if not a.stub:
        import torch

        torch.set_num_threads(a.threads)
    out = os.fdopen(os.dup(sys.stdout.fileno()), "wb", buffering=0)
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())        # a library's print never reaches the wire
    serve([m for m in a.models.split(",") if m], out, sys.stdin.buffer, a.threads, a.stub)


if __name__ == "__main__":
    main()
