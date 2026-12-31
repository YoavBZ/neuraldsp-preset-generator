"""A made-up data root for `learn/clear_settle.py`'s rehearsal: made-up guitars, a stand-in renderer, U1's file layout and
the stored opponents' files, all plainly invented. `tests/test_clear_settle.py` runs every step on a few songs; run as a
script it does all 15 songs with the real score (zero plugin renders):

    $MAIN tests/clear_rehearsal.py DIR build | <a step of learn.clear_settle> [--shard k/n]
"""

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from learn import board_clear as C  # noqa: E402
from learn import clear_settle as S  # noqa: E402

AMP, SELECT = "ac20", 0
LISTS = {AMP: {"leftMicType": ["1", "2"], "rightMicType": ["3", "4"]}}
PATH = {"bundle": "made-up.component", "version": "0", "server_sha256": "0" * 64}
STEMS = {"song": 0.7, "ALL": 0.7, "ALL-G": 0.0}          # how loud the second guitar is in each made-up stem


def start_settings():
    """A start preset from the code's own forms (no stored preset)."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C1B
    from learn import local_objective as LO

    cen = LO.sdict(F.c1a_start({}, AMP))
    x0 = LO.sdict(C1B.plugin(C1B.c1b_start(cen, AMP), AMP))
    cen = {**cen, **{k: x0[k] for k in C1B.audible_change(C1B.c1b_start(cen, AMP), cen, AMP)}}
    st = {**cen, "parameters/outputGain": "0", "cabParameters/leftCabActive": "true", "cabParameters/leftMicType": "1",
          "cabParameters/rightMicType": "3"}
    mid = {f"{d.module}/{d.key}": "false" if d.kind == "switch" else "%.6g" % ((d.lo + d.hi) / 2)
           for d in F.c1a_space(AMP, LO.tdict(st))}             # the middle of each searched control's own range
    off = {f"cabParameters/{c}{k}": v for c in ("left", "right") for k, v in (
        ("RoomActive", "false"), ("RoomMicLevel", "-10"), ("CabPhase", "false"), ("CabMicLevel", "0"))}
    return {**off, **mid, **{f"{e}/{e}Active": "false" for e in ("reverb", "delay", "tremolo")},
            "parameters/doublerActive": "false", **st}


def notes(seed):
    """A made-up dry guitar: 10.25 s of decaying notes, silence before the first."""
    import numpy as np

    r = np.random.default_rng(seed)
    n = S.LEAD + C.SAMPLES
    y, t = np.zeros(n), np.arange(C.SR // 2) / C.SR
    for at in range(S.LEAD, n - len(t), C.SR // 4):
        f = 110 * 2 ** (r.integers(0, 24) / 12)
        y[at:at + len(t)] += r.uniform(0.6, 1) * np.exp(-5 * t) * sum(
            np.sin(2 * np.pi * f * k * t + k) / k for k in range(1, 9))
    return (0.05 * y).astype(np.float32)


class Rig:
    """The stand-in renderer: a tone and a drive set by what is switched and turned, at the output gain."""

    def render(self, di, sel, x):
        import numpy as np

        aud = sorted(("/".join(k), v) for k, v in x.items() if k[0] in ("ac20Amp", "ac20EQ", "compressor")
                     or k[1].endswith("MicType") or k == ("parameters", "inputGain"))
        h = int(hashlib.sha1(json.dumps(aud).encode()).hexdigest()[:8], 16)
        a, g = (h & 0xffff) / 0xffff * 1.6 - 0.8, 1 + 6 * (h >> 16) / 0xffff
        di = np.asarray(di, np.float64)
        y = np.tanh(g * di)
        y[1:] += a * y[:-1]
        return y * 0.3 * 10 ** (float(x.get(("parameters", "outputGain"), 0)) / 20)

    def close(self):
        pass


class Room(S.Machine):
    """A machine that allows everything, with the stand-in renderer."""

    def launch(self, need_gb, data=None):
        pass

    def song(self):
        pass

    def renderer(self, want):
        return Rig


def state():
    from learn import product_parity as PP

    return ({**{p: C.declaration(p) for p in C.PHASES}, PP.KEY_RENDER_PATH: {"path": PATH}}, True, "", "0" * 40)


def seed_of(tag):
    return int(tag[:6], 16)


def play(di, st):
    from learn import local_objective as LO

    return S.ten(Rig().render(di, SELECT, LO.tdict(st)))


def true_settings():
    """The made-up songs' own tone."""
    return {**start_settings(), "ac20Amp/ac20Volume": "0.31", "ac20Amp/ac20Cut": "0.62"}


def lag_of(tag):
    return -20 if tag in C.SONGS else 0


def parts(tag):
    """(The made-up true DI, its guitar track, the lag): the track lags the DI as a real one does."""
    import numpy as np

    di = notes(seed_of(tag))
    return di, np.roll(play(di, true_settings()), lag_of(tag)), lag_of(tag)


def second(tag):
    return None if tag in C.ONE_GUITAR else notes(seed_of(tag) + 1)


def stand_ins(mp, quick=True):
    """What the made-up root lacks: the stock guitars, the level table, the average's pin; `quick`: a cheap score."""
    import numpy as np

    from learn import board_tame_run as TR
    from learn import knob_ceiling as K
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    stock = [notes(1), notes(2)]
    st = start_settings()
    level = [TR.trim_lufs(Rig().render(d, SELECT, LO.tdict(st))) for d in stock]
    mp.setattr(TR, "stock_dis", lambda cls: (["made-up-1", "made-up-2"], stock))
    mp.setattr(TR, "s_table", lambda: {AMP: {"clean": level, "crunch": level}})
    mp.setattr(PR, "average_refusal", lambda path=None: None)
    if not quick:
        return
    mp.setattr(SS, "BUDGET", 100)

    def cheap(ref, y, lag, half):
        a = 60000 if half == "A" else 300000

        def spec(x):
            p = np.abs(np.fft.rfft(np.asarray(x, np.float64)[a:a + 65536])) ** 2
            q = 10 * np.log10(p[:32768].reshape(128, 256).sum(1) + 1e-12)
            return q - q.mean()
        return float(np.abs(spec(ref) - spec(np.roll(y, lag))).mean() + 1e-3)
    mp.setattr(K, "judge", lambda ref, y, di, lag: {h: cheap(ref, y, lag, h) for h in "AB"})
    mp.setattr(NR, "half_distance", lambda ref, y, di, lag, half: cheap(ref, y, lag, half))


def poor(stem, seed):
    """A made-up rebuilt guitar: noise that follows the stem's loudness, nothing of its tone (so the true ones rank
    better, and R1 lets the test go on)."""
    import numpy as np

    env = np.sqrt(np.convolve(stem ** 2, np.ones(24000) / 24000, "same"))
    hiss = np.convolve(np.random.default_rng(seed).standard_normal(len(stem)), np.exp(-np.arange(400) / 40), "same")
    return env * hiss / np.abs(hiss).max()


def write(p, obj):
    import numpy as np

    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, (dict, list)):
        p.write_text(json.dumps(obj, indent=1))
    else:
        np.save(p, obj)
    return p


def make_folder(d, tag, second_level, template=None):
    """A stored search's folder in U1's layout: the stem, the start, a rebuilt guitar and its carrier; the search itself
    is the product's own (template None) or copied from one, with this folder's start and carrier."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import board_rebuild as RB
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR
    from learn import local_objective as LO
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    d = pathlib.Path(d)
    d.mkdir(parents=True)
    di, stem, lag = parts(tag)
    if second(tag) is not None and second_level:                # both guitars through one tone: the dry sum fits the stem
        stem = np.roll(play(di + second_level * second(tag), true_settings()), lag)
    np.savez(d / "window.npz", stem=stem)
    write(d / "window.json", {"version": "stem"})
    cls = sorted(PR.LEVELLING)[seed_of(tag) % 2]                # made up, like the song
    write(d / "preset.json", {"cls": cls, "amp": AMP, "select": SELECT, "settings": start_settings()})
    rebuilt = poor(stem, seed_of(tag))
    np.save(d / "rebuilt.npy", rebuilt)
    write(d / "rebuild.json", {"schema": PR.SCHEMA_REBUILD, "fallback": None, "stem_sha256": SS.npy_sha(stem),
                               "di_sha256": S.file_sha(d / "rebuilt.npy"), "net_sha256": "0", "average_sha256": "0"})
    cj = PR.do_carrier(d, carrier_checks=S.arm_checks, levelling=PR.LEVELLING[cls])
    assert cj["fallback"] is None, cj
    if template is None:
        r = PR.do_search(d, make=Rig, lists=LISTS, log=lambda m: None)
        assert r["route"] == "rebuild", r["reason"]
        (d / "route.json").rename(d.parent / f"{d.name}-route.json")
        rec = S.read_json(d / "search.json")
    else:
        rec = {**template, "part": tag}
        x32 = np.load(d / "carrier.npy")
        part = {"pkey": tag, "amp": AMP, "select": SELECT}
        start = BSR.choose_start(start_settings(), AMP)[1]
        R.start_reference(PR._Ctx(Rig), tag, {"sha256": "0"}, part, x32, BSR.j0_judge(
            x32, BCE.blank_truth(stem), RB.LAG, S.SEEN), start, stem, path=d / "start.json")
        assert LO.sdict(start) == rec["start_settings"]
    write(d / "search.json", {**rec, "carrier_sha256": cj["carrier_sha256"]})
    write(d / "folder.json", {"files": {n: S.file_sha(d / n) for n in C.FOLDER_FILES}, "matched": True})
    return rec


def build(root):
    """The whole made-up data root."""
    import numpy as np

    from learn import board as B
    from learn import product_rebuild as PR

    root = pathlib.Path(root)
    made, inputs = root / "runs/flow-audit/whole-known", C.inputs_dir(root)
    template = make_folder(C.folder(C.CONTROL_SONG, root), C.CONTROL_SONG, STEMS["song"])
    aside = C.song_dir(C.CONTROL_SONG, root) / "folder-route.json"
    route = S.read_json(aside)
    aside.unlink()

    def guitars(d, tag):
        di, _, lag = parts(tag)
        true = S.ten(np.roll(np.asarray(di, np.float64), lag)).astype(np.float32)
        sec = second(tag)
        write(d / "true.npy", true)
        write(d / "sum.npy", (true + 0.7 * S.ten(sec)).astype(np.float32) if sec is not None else true)
        write(d / "guitars.json", {"usable": True, "why": None, "guitars": [{"role": "target", "accepted": True}]})
    for t in C.SONGS:
        guitars(C.song_dir(t, root), t)
        if t != C.CONTROL_SONG:
            make_folder(C.folder(t, root), t, STEMS["song"], template)
        doc = PR.preset_sha(B.preset_doc(SELECT, start_settings()))
        write(root / "board-tame/trim/brda-1" / t / "trim.json",
              {"rungs": {S.OPPONENT_ROW: {"passes": route["tame"]["passes"]}}})
        j = {"A": 4.0 + seed_of(t) % 7 / 10, "B": 4.5}
        write(root / "board-tame/trim/brda-1" / t / "score.json", {"control": {"ok": True}, "rows": {
            S.OPPONENT_ROW: {"j0": j, "preset_sha256": doc}, S.UNTRIMMED_ROW: {"j0": j, "preset_sha256": doc}}})
        write(root / f"board-own/rawdi-check/out/jobs/raw-{t}-shipped.json", {"j0": j, "preset_sha256": doc})
        write(root / f"board-own/rawdi-check/out/raw-di/{t}.npy", parts(t)[0])
    entries, model = root.joinpath(*S.MODEL_ENTRY), {}
    for t in C.SONGS:                                            # the settings model's preset (the start), scored and kept
        di, g, lag = parts(t)
        y = play(di, start_settings())
        write(entries / "clips" / f"{t}-alone.npy", np.roll(y, lag))
        model[t] = {"j0_by_half": S.judge(g, y, S.ten(di), lag),
                    "preset_sha256": PR.preset_sha(B.preset_doc(SELECT, start_settings()))}
    write(entries / "score.json", {"render_path": "made up", "songs": model})
    write(entries.with_name("brd-rebuild") / "score.json", {"render_path": "made up", "songs": {}})
    scores = {}
    for where, tag in C.OFF_HOME.values():
        write(root / where / "truth" / tag / "di.npy", notes(seed_of(tag) + 7))
    for t in C.RECORD_SONGS:
        di, g, _ = parts(t)
        guitars(C.record_dir(t, root), t)
        for arm, tags in ((C.ONEG_T, C.RECORD_ONEG_T), (C.TWOG, C.RECORD_TWOG)):
            if t in tags:
                make_folder(C.record_folder(arm, t, root), t, STEMS[C.RECORD_STEM[arm][t]], template)
        a, j = C.RECORD_SEARCH[t], {"A": 4.2, "B": 4.6}
        write(made / "songs" / t / a / "work" / "search.json", template)
        for k in ("", "|raw"):
            scores[f"{t}|{a}|tame{k}"] = {"j0": j, "di_sha256": S.array_sha(di)}
        write(root / f"runs/flow-audit/verify-wk4b/clips/{t}-search-untrimmed-true.npy", g.astype(np.float32) * 0.9)
        rows = {o: {"search": j, "oneg": j} for o in C.OFF_HOME}
        write(made / "tdi" / f"{t}.json", {"rows": rows})
        write(made / "oneg" / f"{t}.json", {"rows": {"card": {"j0": j}, "raw": {"j0": j}, **rows}})
        for o, (where, tag) in C.OFF_HOME.items():
            x = np.load(root / where / "truth" / tag / "di.npy")
            write(made / "kept" / f"{t}-true-{o}.npy", play(x, true_settings()).astype(np.float32))
    write(made / "scores.json", scores)
    seal(root)
    write(C.root(root) / "port.json", {"ok": True, "note": "made up: `port` reads the audit's stored files"})
    return root


def seal(root):
    """check.json over whatever is under inputs/ now."""
    inputs = C.inputs_dir(root)
    files = {str(p.relative_to(inputs)): S.file_sha(p) for p in sorted(inputs.rglob("*"))
             if p.is_file() and p != C.check_path(root)}
    write(C.check_path(root), {"ok": True, "files": files, "answers": {}})


def settle(root, log=print, **k):
    return S.Settle(root, **{**dict(machine=Room(), state=state(), lists=LISTS, parts=parts, log=log), **k})


def main(argv):
    from pytest import MonkeyPatch

    root, step, rest = pathlib.Path(argv[0]), argv[1], argv[2:]
    stand_ins(MonkeyPatch(), quick="--quick" in rest)
    rest = [x for x in rest if x != "--quick"]
    if step == "build":
        build(root)
        return
    f = getattr(settle(root, log=lambda m: print(m, flush=True)), step.replace("-", "_"))
    f(S.shard(rest[1])) if rest else f()


if __name__ == "__main__":
    main(sys.argv[1:])
