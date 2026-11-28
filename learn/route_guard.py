"""Route 3's shared guard (`docs/prior-tune-plan.md`, `docs/scratch-fresh-plan.md`; the branch review of
`route3-loudar` at 390d6532, items 4 and 5): the reviewed declaration is pinned in the ledger, and every guarded step
on either side refuses unless the route branch still holds what was reviewed.

    $MAIN -m learn.route_guard pin --commit <reviewed commit>    # the pin's JSON value, the blobs at that commit
    $MAIN -m learn.route_guard check [files ...]                  # the check, printed (logs the head it saw)

**The pin** (`preset-ladder` `phase_scratch_route_pin`, append-only): the reviewed declaration commit and the sha256
of the content (the git blob's bytes) of every guarded file of both sides (`PIN_FILES`: the two sides' modules, the
launcher and the pinned modules they import). A later `phase_scratch_route_pin_<n>` (n = 2, 3, ...) may name new
blobs, but only for a re-reviewed change: it must carry the reviewer's verdict (`review`, a non-empty string); its
blobs override the earlier pins' and its commit must also be on the branch.

**`check(files)`** refuses when:
- the branch holds no pin, or a later pin has no review verdict;
- a pin's commit is not an ancestor of `origin/route3-loudar` (`git merge-base --is-ancestor`);
- a guarded file's blob on the branch differs from the latest pin's sha256 (or the pin does not name it);
- a `phase_scratch_*` value on the branch differs from its baseline: its value at the pin commit for a key the pin
  commit already held (what the review read), else its value at the first branch commit that added it (the seals);
- a branch head an earlier guarded run saw is no longer an ancestor of the current head (an amend or a force-push
  after the pin). Every passing check appends the head it saw to the local append-only log
  `PF/fs/route3/seen-heads.log` (`SEEN_LOG`); a merge (of main, say) keeps every logged head an ancestor and passes.
  Main's history amended two older keys before the route (phase_scratch_voice, phase_scratch_envelope); the baseline
  at the pin keeps those as reviewed.

Stdlib only (git through subprocess), so `$LV learn/prior_tune.py` imports it as a script. The pure parts are tested
in tests/test_route_guard.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
LEDGER_PATH = "docs/dev-test-ledger.json"
LEDGER_ID = "preset-ladder"
ROUTE_BRANCH = "route3-loudar"
ROUTE_REF = "origin/" + ROUTE_BRANCH
PIN_KEY = "phase_scratch_route_pin"
PIN_RE = re.compile(r"^phase_scratch_route_pin(?:_(\d+))?$")
SEALED_PREFIX = "phase_scratch_"
SEEN_LOG = pathlib.Path("~/ndsp-presets/learn/trusted-data/pipeline-fix/fs/route3/seen-heads.log").expanduser()
# Both sides' guarded files: the modules, the launcher and the pinned modules they import (a test holds this to cover
# prior_tune's, tuned_run's, tune_devrow's, fresh_world's and scratch_fresh's lists)
PIN_FILES = tuple(sorted({
    "learn/prior_tune.py", "learn/tuned_run.py", "learn/tune_devrow.py", "learn/prior_tune_run.zsh",
    "learn/route_guard.py", "learn/fresh_world.py", "learn/scratch_fresh.py",
    "learn/prior_probe.py", "learn/loudar_run.py", "learn/scratch_loudar.py", "learn/scratch_search.py",
    "learn/note_replay.py", "learn/audibility_measure.py", "learn/scratch_exact.py", "learn/song_bank.py",
    "learn/cc_build.py", "learn/scratch_codec.py", "learn/scratch_notes.py", "learn/preset_ladder.py",
    "learn/pipeline_fix.py", "learn/verify_tracks.py", "learn/trusted_data.py", "learn/cc_pool.py",
    "learn/capture_labels.py", "learn/capture_units.py", "learn/di_scope.py", "learn/scope_page.py",
    "learn/clean_di.py", "learn/pretrain_set.py", "learn/rederive_rows.py", "learn/ladder_ear.py",
    "learn/ear_vreal.py"}))


# --- the pure rules ---------------------------------------------------------------------------------------------------

def pins_of(entry):
    """(Pure.) The pins in order: [(n, value)] with the base pin as n = 1. -> list (empty without a pin)."""
    out = []
    for k, v in (entry or {}).items():
        mt = PIN_RE.match(k)
        if mt:
            out.append((int(mt.group(1)) if mt.group(1) else 1, k, v))
    return sorted(out)


def pin_state(entry):
    """(Pure.) The effective pin: the base pin's commit, every pin's commit, and the blobs with each later pin's
    overriding. -> ({"commit", "commits", "blobs", "pins"}, None) or (None, why)."""
    pins = pins_of(entry)
    if not pins or pins[0][0] != 1:
        return None, f"{ROUTE_REF}'s {LEDGER_ID} entry holds no {PIN_KEY}: the reviewed declaration is not pinned"
    blobs, commits = {}, []
    for n, k, v in pins:
        if not isinstance(v, dict) or not isinstance(v.get("commit"), str) or not isinstance(v.get("blobs"), dict):
            return None, f"{k} holds no commit and blobs"
        if n > 1 and not (isinstance(v.get("review"), str) and v["review"].strip()):
            return None, f"{k} names new blobs without the reviewer's verdict (review)"
        blobs.update(v["blobs"])
        commits.append(v["commit"])
    return {"commit": pins[0][2]["commit"], "commits": commits, "blobs": blobs, "pins": [k for _, k, _ in pins]}, None


def blob_refusals(pinned, got, files):
    """(Pure.) The guarded files whose branch blob is not the pin's. pinned {path: sha256}; got {path: sha256 or
    None}. -> sorted list of reasons."""
    out = []
    for f in sorted(set(files)):
        if f not in pinned:
            out.append(f"{f}: not in the pin")
        elif got.get(f) != pinned[f]:
            out.append(f"{f}: the branch's blob is not the pin's")
    return out


def baselines(at_pin, history, prefix=SEALED_PREFIX):
    """(Pure.) Each `phase_scratch_*` key's baseline value: its value at the pin commit (at_pin: that commit's
    entry) for a key it held, else its value at the first commit (in history order) that added it. history:
    [(commit, entry)] oldest first. -> {key: value}."""
    base = {k: v for k, v in (at_pin or {}).items() if k.startswith(prefix)}
    for _, e in history:
        for k, v in (e or {}).items():
            if k.startswith(prefix) and k not in base:
                base[k] = v
    return base


def drift(current, base, prefix=SEALED_PREFIX):
    """(Pure.) The `phase_scratch_*` keys whose value on the branch differs from the baseline (or that vanished).
    -> sorted list."""
    cur = {k: v for k, v in (current or {}).items() if k.startswith(prefix)}
    out = [k for k, v in cur.items() if k in base and base[k] != v]
    out += [k for k in base if k not in cur]
    return sorted(out)


def rewrite_refusal(logged, head, ancestor):
    """(Pure but for `ancestor`.) The logged heads that are no longer ancestors of `head` (an amend or a force-push
    after they were seen). logged: [commit]; ancestor(a, b): a is an ancestor of b (or equal). -> why, or None."""
    gone = [c for c in dict.fromkeys(logged) if not ancestor(c, head)]
    if gone:
        return (f"the route branch was rewritten: {len(gone)} head(s) an earlier guarded run saw are not ancestors "
                f"of {head[:12]} (first {gone[0][:12]}); stop, to the orchestrator")
    return None


def read_seen(path=None):
    """The seen-heads log's commits, oldest first (each line: commit, then the time)."""
    p = pathlib.Path(path or SEEN_LOG)
    if not p.exists():
        return []
    return [ln.split()[0] for ln in p.read_text().splitlines() if ln.strip()]


def append_seen(head, path=None, when=None):
    """Append the head to the log (append-only; a head equal to the last line is not repeated)."""
    import time

    p = pathlib.Path(path or SEEN_LOG)
    seen = read_seen(p)
    if seen and seen[-1] == head:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(f"{head} {when or time.strftime('%Y-%m-%d %H:%M:%S')}\n")


def content_sha(data):
    return hashlib.sha256(data).hexdigest()


# --- git ------------------------------------------------------------------------------------------------------------

def git(*a, text=True):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=text)


def entry_of(text, ledger_id=LEDGER_ID):
    try:
        doc = json.loads(text)
    except ValueError:
        return None
    return next((t for t in doc.get("tests", []) if t.get("test_id") == ledger_id), None)


def is_ancestor(commit, ref=ROUTE_REF):
    return git("merge-base", "--is-ancestor", commit, ref).returncode == 0


def blobs_at(ref, files):
    """{path: sha256 of the file's content at ref, or None}."""
    out = {}
    for f in files:
        r = git("show", f"{ref}:{f}", text=False)
        out[f] = content_sha(r.stdout) if r.returncode == 0 else None
    return out


def ledger_history(ref=ROUTE_REF):
    """[(commit, preset-ladder entry)] for every commit on ref that touched the ledger, oldest first (one
    `git cat-file --batch`)."""
    cs = git("log", "--reverse", "--format=%H", ref, "--", LEDGER_PATH).stdout.split()
    p = subprocess.Popen(["git", "-C", str(REPO), "cat-file", "--batch"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    out = []
    try:
        for c in cs:
            p.stdin.write(f"{c}:{LEDGER_PATH}\n".encode())
            p.stdin.flush()
            head = p.stdout.readline().split()
            if len(head) < 3 or head[1] != b"blob":
                continue
            data = p.stdout.read(int(head[2]))
            p.stdout.read(1)
            out.append((c, entry_of(data)))
    finally:
        p.stdin.close()
        p.wait()
    return out


def resolve(commit):
    r = git("rev-parse", "--verify", f"{commit}^{{commit}}")
    return r.stdout.strip() if r.returncode == 0 else None


def check_refusal(files, ref=ROUTE_REF, fetch=True, seen_log=None):
    """The route branch's entry and why the guarded `files` may not run, or None (the module's rules); a pass
    appends the head it saw to the seen-heads log. -> (entry, why)."""
    if fetch:
        git("fetch", "-q", "origin", ROUTE_BRANCH)
    head = resolve(ref)
    if head is None:
        return None, f"{ref} does not resolve"
    why = rewrite_refusal(read_seen(seen_log), head, is_ancestor)
    if why:
        return None, why
    led = git("show", f"{ref}:{LEDGER_PATH}")
    if led.returncode:
        return None, f"{ref}'s ledger is not readable: {led.stderr.strip()}"
    entry = entry_of(led.stdout)
    st, why = pin_state(entry)
    if why:
        return entry, why
    for c in st["commits"]:
        full = resolve(c)
        if full is None or not is_ancestor(full, ref):
            return entry, f"the pinned commit {c[:12]} is not an ancestor of {ref}"
    bad = blob_refusals(st["blobs"], blobs_at(ref, files), files)
    if bad:
        return entry, "the route branch's guarded files are not the pinned ones: " + "; ".join(bad)
    at = git("show", f"{resolve(st['commit'])}:{LEDGER_PATH}")
    if at.returncode:
        return entry, f"the pinned commit's ledger is not readable: {at.stderr.strip()}"
    base = baselines(entry_of(at.stdout), ledger_history(ref))
    moved = drift(entry, base)
    if moved:
        return entry, f"sealed ledger values changed on {ref} since they were added: {moved}"
    append_seen(head, seen_log)
    return entry, None


def check(files, ref=ROUTE_REF, fetch=True, seen_log=None):
    """`check_refusal`, raising SystemExit on a refusal. -> the route branch's entry."""
    entry, why = check_refusal(files, ref, fetch, seen_log)
    if why:
        raise SystemExit(why)
    return entry


def pin_value(commit, files=PIN_FILES):
    """The pin key's JSON value: the reviewed commit and each guarded file's content sha256 at that commit itself
    (the re-review's fix 1: never the branch tip's)."""
    full = resolve(commit)
    if full is None:
        raise SystemExit(f"{commit}: not a commit here")
    got = blobs_at(full, files)
    missing = sorted(f for f, s in got.items() if s is None)
    if missing:
        raise SystemExit(f"not in {full[:12]}: {missing}")
    return {"commit": full, "blobs": got,
            "rule": "route_guard.check: the commit an ancestor of origin/route3-loudar, every guarded blob this one, "
                    "every phase_scratch_* value its baseline"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pin")
    p.add_argument("--commit", required=True)
    c = sub.add_parser("check")
    c.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    if a.cmd == "pin":
        print(json.dumps(pin_value(a.commit), indent=1))
        return
    _, why = check_refusal(a.files or list(PIN_FILES))
    print("ROUTE GUARD " + ("HOLDS" if why is None else "REFUSES: " + why))
    sys.exit(0 if why is None else 3)


if __name__ == "__main__":
    main()
