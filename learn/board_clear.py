"""brd-clear's stop test (plan of 2026-12-30, amendments E1 to E15): the names, songs, caps and file layout shared by
its units, and (below them) the declared reads and outcome table. Pure; the standard library only.

The test asks one question before any net is trained: does the product's own search come closer to the song's guitar when
it plays through the dry recordings of every guitar the stem holds (`TWOG`) than through today's rebuilt guitar? It
makes no preset for the board and can end the route.

- U1 (`learn/clear_inputs.py`) writes the inputs under `<data>/board-clear/inputs/` in the layout of the path functions
  here; U2 (`learn/clear_settle.py`) reads them, renders, and writes under `<data>/board-clear/{rank,...}` only.
- Song tags and library titles only: no audio, no local song path, no setting value, no per-song score is kept here.
"""

from __future__ import annotations

import itertools
import json
import math
import pathlib

ENTRY = "brd-clear"
PLAN_DOC = "handover 2026-12-30/plans/next-entry-plan.md (amendments E1 to E15; docs/board-plan.md, brd-clear)"
BRANCH = "ml/brd-clear"                              # E2: the guards read the ledger from origin/<BRANCH>
# E4: the opponent's one name, in the declaration, the reads and every report.
OPPONENT = "the board's stored product search (searched 2026-12-06, trimmed 2026-12-15)"

# --- the ledger's phases and the arms -----------------------------------------------------------------------------------

PHASE_RANK = "phase_board_clear_rank"                # R1
PHASE_TWOG = "phase_board_clear_twog"                # R2
PHASE_RECORD = "phase_board_clear_record"            # R3
PHASES = (PHASE_RANK, PHASE_TWOG, PHASE_RECORD)

TWOG = "TWOG"                                        # the search through the dry sum of every guitar in the stem
ONEG_T = "ONEG-T"                                    # the second guitar removed perfectly, the true guitar
ONEG = "ONEG"                                        # the audit's stored arm: the same stem, its rebuilt guitar
GUITARS = ("today", "true", "sum")                   # R1's three: today's rebuilt guitar, the true one, the dry sum

# --- the songs (the plan's lists; review A2) ----------------------------------------------------------------------------

SECOND_DRY = ("14561c71fa72", "27af973299e3", "2c38c7058032", "40b507b96621", "535de94945fc", "537d2c324fa2",
              "635f78ef5f20", "8da9edcc41ca", "8f5ffd4d41b5", "930e10fee400", "abc49f27f30c", "eacf361c0d63")
ONE_GUITAR = ("498a84f37e7f", "8e2aa53f8d9f", "f6524a629b7e")          # the dry sum is the true guitar
SONGS = SECOND_DRY + ONE_GUITAR                                        # R1 and R2, in this order
SECONDS = {t: (2 if t in ("2c38c7058032", "930e10fee400") else 1) for t in SECOND_DRY}   # dry second guitars a song
LEFT_OUT = ("95311fb9adb6", "be845a7cf64b", "de6d05f8ffd8", "ef92319b966b")              # a dry recording is missing
# The other guitar over -5 dB in the stem (a line drawn after looking: a beside row and a flag, never the outcome).
LOUD = ("14561c71fa72", "27af973299e3", "2c38c7058032", "40b507b96621", "535de94945fc", "635f78ef5f20", "8f5ffd4d41b5",
        "930e10fee400")

RECORD_ONEG_T = ("0640d7622402", "32b99a60685e", "5979ba307dfb", "210bf663dd50", "8e2aa53f8d9f")     # R3, ONEG-T
RECORD_TWOG = ("8e2aa53f8d9f", "5979ba307dfb", "14561c71fa72", "535de94945fc")                       # R3, TWOG
ADDED = ("8e2aa53f8d9f", "5979ba307dfb")             # R3's TWOG songs whose second guitar mixes.py added; the other two
#                                                      hold the session's own, so their dry sum is R2's
RECORD_SONGS = tuple(dict.fromkeys(RECORD_ONEG_T + RECORD_TWOG))
# The stored made song (whole-known/songs/<tag>/<name>/work) each R3 search takes its stem from.
RECORD_STEM = {ONEG_T: {t: "ALL-G" for t in RECORD_ONEG_T},
               TWOG: {"8e2aa53f8d9f": "ALL", "5979ba307dfb": "ALL", "14561c71fa72": "ALL-G", "535de94945fc": "ALL-G"}}
# The stored made song whose product search is the opponent ("the record search") of an R3 song.
RECORD_SEARCH = {t: ("ALL-G" if t in ("14561c71fa72", "535de94945fc") else "ALL") for t in RECORD_SONGS}

SESSION = {"14561c71fa72": "back-to-the-nineties", "27af973299e3": "back-to-the-nineties", "2c38c7058032": "prodigal",
           "930e10fee400": "prodigal", "40b507b96621": "first-offering", "8f5ffd4d41b5": "first-offering",
           "535de94945fc": "57-chevy", "635f78ef5f20": "57-chevy", "537d2c324fa2": "gym-hours",
           "8da9edcc41ca": "russian-cream", "abc49f27f30c": "sculptors-request", "eacf361c0d63": "sculptors-request",
           "498a84f37e7f": "bloomlight", "8e2aa53f8d9f": "pretty-peace", "f6524a629b7e": "fragments",
           # R3's plugin-made songs, by the session their backing is from (board-dyn/crunch's s1, s2 and n4)
           "5979ba307dfb": "sugar-faith", "0640d7622402": "a-mi-lado", "32b99a60685e": "a-mi-lado",
           "210bf663dd50": "north-to-alaska"}
# (E11) Four pairs are the same recordings with the target and the second guitar swapped; the seconds the two share.
SWAPPED = {("2c38c7058032", "930e10fee400"): 10.0, ("abc49f27f30c", "eacf361c0d63"): 10.0,
           ("14561c71fa72", "27af973299e3"): 7.75, ("40b507b96621", "8f5ffd4d41b5"): 5.75}
BAND = {"back-to-the-nineties": "Sonnet & Alcohol", "prodigal": "Starnes And Shah", "57-chevy": "Rebecca Haviland",
        "first-offering": "Dom McLennon", "gym-hours": "Dom McLennon", "russian-cream": "Dom McLennon",
        "sculptors-request": "Dom McLennon", "bloomlight": "Eggy", "fragments": "Eggy", "pretty-peace": "Briana Maia",
        "sugar-faith": "Forkupines", "a-mi-lado": "Hazael", "north-to-alaska": "North To Alaska"}

# --- the caps (renders) -------------------------------------------------------------------------------------------------

CAPS = {PHASE_RANK: 336, PHASE_TWOG: 5500, PHASE_RECORD: 3100}
CAP_ALL = 9000
TIMING_TOL = 48                                      # samples: the two halves of a window agree on a guitar's delay (U1)
SR = 48000
SAMPLES = 480000                                     # the 10 seconds of true.npy and sum.npy

# --- the files between U1 and U2 (amendment E6) -------------------------------------------------------------------------

ROOT_DIR = "board-clear"
# A search folder's files, by the product's own names (`product_rebuild.FILES`). INPUTS and GUITAR are what a search
# reads; STORED are the stored search's own records, kept for the controls and never copied into an arm's folder.
FOLDER_INPUTS = ("window.npz", "window.json", "preset.json")
FOLDER_GUITAR = ("rebuild.json", "rebuilt.npy", "carrier.json", "carrier.npy")
FOLDER_STORED = ("start.json", "search.json")
FOLDER_FILES = FOLDER_INPUTS + FOLDER_GUITAR + FOLDER_STORED


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


def inputs_dir(data=None):
    return root(data) / "inputs"


def song_dir(tag, data=None):
    """R1 and R2: true.npy, sum.npy, guitars.json and folder/."""
    return inputs_dir(data) / tag


def record_dir(tag, data=None):
    """R3: true.npy, sum.npy (the TWOG songs), guitars.json, folder-oneg-t/, folder-twog/."""
    return inputs_dir(data) / "record" / tag


def true_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "true.npy"


def sum_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "sum.npy"


def guitars_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "guitars.json"


def folder(tag, data=None):
    """The folder of the stored product search of an R1/R2 song."""
    return song_dir(tag, data) / "folder"


RECORD_FOLDER = {ONEG_T: "folder-oneg-t", TWOG: "folder-twog"}


def record_folder(arm, tag, data=None):
    """The folder an R3 search starts from (its stem, start preset and the stored guitar of that stem)."""
    return record_dir(tag, data) / RECORD_FOLDER[arm]


def folder_json(d):
    """The folder's hash record: {"files": {name: sha256}, "matched": true, ...}."""
    return pathlib.Path(d) / "folder.json"


def check_path(data=None):
    """U1's check.json: {"ok", "files": {path relative to inputs/: sha256}, "answers": {...}}."""
    return inputs_dir(data) / "check.json"


def read_json(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


# --- the renders (declared; a cap refusal pauses the run and is reported, it is never a fault) --------------------------

PRESETS = ("start", "h1", "h2", "h3", "h4", "h5", "h6")      # R1: the start and six presets no search chose
WARM_UPS = 1                                         # R1: one discarded render a song, in the song's one renderer
CONTROL_SONG = "14561c71fa72"                        # R2's control: the oldest stored search (2026-12-06 00:17:37)
CONTROL_TOL = 0.001                                  # in ln: the control's finals and R1's start against their records
PORT_TOL = 1e-6                                      # R1's ranking error against the audit's stored table
CHECKPOINT = "100"                                   # the preset at trial 100 (review A6)
SCORE_RENDERS = 2                                    # a scored preset: one priming render, one kept
NEED = {"search": 360, "control": 350}               # reserved before a search starts (the audit's: 313 to 356 with scoring)
START_FREE_GB, STOP_FREE_GB = 16.0, 15.0             # a step starts at 16 GB free or more and stops under 15
FOLDER_MB, CLIP_MB = 17, 2                           # a search folder and a kept clip (measured)
PORTS_MAX = 200_000                                  # the licence service's port count over which nothing starts
SERVERS_MAX = 3                                      # render processes machine-wide
SEARCH_CHAINS = 2                                    # at most, for twog and record; rank and control run as one process
DRAW = {"seed": "numpy default_rng([int(tag[:8], 16), k]), k = 1..6", "move_chance": 0.5, "sd_of_range": 0.33,
        "even_k": "half that", "flip_chance": 0.2, "gate": "untouched", "cabs": "one stays on",
        "controls": "the stored search's own searched controls",
        "from": "the audit's held-out preset draw (verify-wk4b-render.py), around the stored start"}
# Two guitars no search used, for R3's plugin-made songs (beside): the stored song set and tag each one's DI is under.
OFF_HOME = {"laminar": ("board-dyn/crunch", "eeade83fcc02"), "starnes": ("board-realamp", "2c38c7058032")}


def rank_jobs(tag):
    """R1's renders of one song in order, the warm-up not counted: [(preset, guitar)]. The dry sum of a one-guitar song
    is its true guitar, so it is not rendered again."""
    gs = GUITARS if tag in SECOND_DRY else GUITARS[:2]
    return [(p, g) for p in PRESETS for g in gs]


def rank_need(tag):
    return WARM_UPS + len(rank_jobs(tag))


RANK_RENDERS = sum(rank_need(t) for t in SONGS)      # 309: 294 and one warm-up a song

# --- the statistics (pure) ----------------------------------------------------------------------------------------------


def finite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _t_two_sided(t, df):
    """P(|T| <= t) for a t distribution of integer df (the exact finite series)."""
    th = math.atan(t / math.sqrt(df))
    s, c = math.sin(th), math.cos(th)
    if df % 2:
        term, tot = c, 0.0
        for k in range(1, (df - 1) // 2 + 1):
            tot += term
            term *= c * c * (2 * k) / (2 * k + 1)
        return 2 / math.pi * (th + s * tot)
    term, tot = 1.0, 0.0
    for k in range(1, df // 2 + 1):
        tot += term
        term *= c * c * (2 * k - 1) / (2 * k)
    return s * tot


def t90(df):
    """The two-sided 90% t quantile."""
    lo, hi = 0.0, 50.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _t_two_sided(m, df) < 0.90 else (lo, m)
    return (lo + hi) / 2


def interval(xs):
    """The mean and its 90% t interval. -> {"n", "mean", "sd", "lo90", "hi90", "below"}; no interval under 2 values."""
    xs = [float(x) for x in xs]
    n = len(xs)
    if not n or not all(math.isfinite(x) for x in xs):
        return {"n": n, "mean": None, "sd": None, "lo90": None, "hi90": None, "below": None}
    m = math.fsum(xs) / n
    out = {"n": n, "mean": m, "sd": None, "lo90": None, "hi90": None, "below": sum(x < 0 for x in xs)}
    if n > 1:
        sd = math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (n - 1))
        h = t90(n - 1) * sd / math.sqrt(n)
        out.update(sd=sd, lo90=m - h, hi90=m + h)
    return out


def group_of(tag, by):
    return SESSION[tag] if by == "session" else BAND[SESSION[tag]]


def by_group(vals, by="session"):
    """The interval over the groups' means (a session or a band counts once)."""
    g = {}
    for t, v in vals.items():
        g.setdefault(group_of(t, by), []).append(v)
    return interval([math.fsum(v) / len(v) for v in g.values()])


def left_out(vals, by="session"):
    """{group: the mean of the session means with that group left out}; a group that is all there is gives None."""
    return {name: by_group({t: v for t, v in vals.items() if group_of(t, by) != name})["mean"]
            for name in dict.fromkeys(group_of(t, by) for t in vals)}


def power(n, effect, sd):
    """How often n sessions with this true effect (below 0) and spread give an interval wholly below 0: the noncentral t,
    integrated over the sample spread."""
    if n < 2 or sd <= 0:
        return None
    df, d, q = n - 1, effect / sd * math.sqrt(n), t90(n - 1)
    logc = math.log(2) + df / 2 * math.log(df / 2) - math.lgamma(df / 2)
    tot, steps, top = 0.0, 4000, 4.0
    for i in range(steps):
        s = (i + 0.5) * top / steps                                   # the sample sd over the true one
        pdf = math.exp(logc + (df - 1) * math.log(s) - df * s * s / 2)
        tot += pdf * 0.5 * math.erfc((q * s + d) / math.sqrt(2))      # P(Z < -q s - d)
    return tot * top / steps


POWER_AT = ((-0.20, 0.25), (-0.20, 0.37))            # (effect, spread of the session means): the review's two spreads


def power_at(n):
    return [{"effect": e, "sd": s, "power": power(n, e, s)} for e, s in POWER_AT]


def sessions_needed(mean, sd, want=0.80, most=400):
    """The sessions at which this mean and spread would read below 0 with `want` power, or None (none up to `most`)."""
    if not finite(mean) or not finite(sd) or mean >= 0 or sd <= 0:
        return None
    lo, hi = 2, most
    if power(hi, mean, sd) < want:
        return None
    while lo < hi:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if power(m, mean, sd) >= want else (m + 1, hi)
    return lo


def rank_error(numbers, truths):
    """R1's number, the audit's (`f_read.py` `read`): over every pair of presets, the mean of |the number's log
    difference less the truth's|. Beside: the pairs over 0.1 apart in truth that the number puts in the right order, and
    what the number's best pick loses. A preset without both values is left out. -> {"err", "right", "of", "lost",
    "presets"}."""
    keep = [(math.log(a), math.log(b)) for a, b in zip(numbers, truths) if finite(a) and finite(b) and a > 0 and b > 0]
    if len(keep) < 2:
        raise ValueError("under two presets with both scores")
    pairs = list(itertools.combinations(keep, 2))
    big = [(x, y) for x, y in pairs if abs(x[1] - y[1]) > 0.1]
    best = min(keep, key=lambda x: x[0])
    return {"err": math.fsum(abs((x[0] - y[0]) - (x[1] - y[1])) for x, y in pairs) / len(pairs),
            "right": sum((x[0] < y[0]) == (x[1] < y[1]) for x, y in big), "of": len(big),
            "lost": best[1] - min(k[1] for k in keep), "presets": len(keep)}


# --- the reads (pure) ---------------------------------------------------------------------------------------------------

def subset(vals, tags):
    return {t: v for t, v in vals.items() if t in tags}


def one_read(vals):
    """A number a song, read every declared way. (E11) `by_session`, the interval over the session means, decides
    wherever a stop, an outcome or a flag needs an interval or a mean; `by_song` is beside and never decides."""
    return {"by_session": by_group(vals), "by_song": interval(vals.values()), "by_band": by_group(vals, "band"),
            "session_left_out": left_out(vals), "band_left_out": left_out(vals, "band")}


def deciding(read):
    """The interval that decides (E11)."""
    return read["by_session"]


def above(r):
    """The interval is wholly above 0 (decided further)."""
    return bool(r["lo90"] is not None and r["lo90"] > 0)


def below(r):
    """The interval is wholly below 0 (decided closer)."""
    return bool(r["hi90"] is not None and r["hi90"] < 0)


def _beside(rows):
    return {k: by_group(v) for k, v in (rows or {}).items() if v}


def r1_read(errors):
    """R1. errors: {tag: {"today", "true", "sum"}} (ranking errors; a one-guitar song's sum is its true guitar's). The
    deciding number is error(sum) - error(today) over the songs with a second guitar, by session."""
    d = {g: {t: e[g] - e["today"] for t, e in errors.items()} for g in ("sum", "true")}
    out = {"songs": len(errors), "error": {g: interval([e[g] for e in errors.values()]) for g in GUITARS}}
    for g, vals in d.items():
        out[g] = {"second": one_read(subset(vals, SECOND_DRY)), "all": one_read(vals)}
    r = deciding(out["sum"]["second"])
    out["worse"], out["better"] = above(r), below(r)
    return out


def r2_read(d, beside=None):
    """R2. d: {tag: ln(TWOG / the stored product search)}, the trimmed finals, unseen half, true guitar. beside: {row:
    {tag: ln}}, read by session."""
    read = one_read(d)
    r = deciding(read)
    out = {"songs": len(d), "sessions": r["n"], "all": read, "second": one_read(subset(d, SECOND_DRY)),
           "loud": one_read(subset(d, LOUD)), "power": power_at(r["n"]), "sessions_needed": sessions_needed(r["mean"], r["sd"]),
           "beside": _beside(beside)}
    out["design"] = below(r) and all(v is not None and v < 0 for v in read["session_left_out"].values())
    return out


def r3_read(oneg_record=None, oneg_oneg=None, twog_record=None, beside=None):
    """R3, each {tag: ln} or None (not run): `ONEG-T` and `TWOG` against the record search, `ONEG-T` against `ONEG`."""
    f = (lambda v: one_read(v) if v else None)
    return {"oneg_t_record": f(oneg_record), "oneg_t_oneg": f(oneg_oneg), "twog_record": f(twog_record),
            "beside": _beside(beside)}


# --- the outcome (pure; the first row that holds) -----------------------------------------------------------------------

# (E14) The product's own reasons to ship the settings model's preset that the arm's guitar can bring about: no fault of the
# test. Its other reasons rest on the stored inputs alone (the stem, the start, the assets, the route): a wrong input, a fault.
REFUSALS = ("carrier", "start_score", "start_miss", "time_effects", "tame_replay", "tame_reference", "tame_level")
MODEL = "the settings model's preset"
FAULT, END, DESIGN, UNKNOWN, NO = "CLE-fault", "CLE-end", "CLE-design", "CLE-unknown", "CLE-no"
OUTCOMES = (
    {"code": FAULT, "when": ("a control failed, an input is wrong, a song of R1 or R2 has no complete record, or a timing check "
                             "failed on a song that was not left out; a fault in R3 is not one (E13)"),
     "then": "stop; to the coordinator; nothing later runs"},
    {"code": END, "when": ("R1: on the songs with a second guitar the dry sum orders presets decided worse (interval by session "
                           "above 0)"),
     "then": "the test ends here; the matched net is not pursued; plan section 5"},
    {"code": DESIGN, "when": ("R2: the interval by session is below 0, and the mean stays below 0 with any one session "
                              "left out"),
     "then": "worth a design: the two checks (U4, U5), then the training question with its size, unless a flag blocks it"},
    {"code": UNKNOWN, "when": ("R2: the mean of the session means is below 0, anything less than the row above; or, after a "
                               "refused search, the two readings by session give different rows (E14)"),
     "then": "not known: size, interval and sessions needed are reported; no training is asked for; section 5 meanwhile"},
    {"code": NO, "when": "R2: the mean of the session means is at or above 0", "then": "the matched net is not pursued; section 5"},
)
CODES = tuple(o["code"] for o in OUTCOMES)
REFUSED_RULE = ("a TWOG search in R2 that the product's own route refuses or falls back on is named and counted, no fault: D is "
                "read without the song, and again with what the product would ship in its place, the settings model's preset, "
                "by its stored score through the same true guitar on the same half; the outcome is the row both readings give, "
                "CLE-unknown when they differ; a flag that blocks the training question is up when either reading raises it "
                "(E14)")
RECORD_RULE = ("a fault or a refused search in an arm of R3 goes into R3's own list; that arm is not read and R2's outcome "
               "stands; while R3's TWOG is unread the training question is not asked (E13)")
NOT_READ = "not read"
FLAGS = {
    "hurts": "on the songs with a second guitar the interval by session is above 0: blocks the training question",
    "rests-on-7": ("CLE-design, and the mean of the session means on the 8 songs with a loud second guitar is at or above "
                   "0: blocks the training question"),
    "record-differs": ("by session, R3's TWOG mean lies on the other side of 0 than R2's: said beside; blocks the training question "
                       "only when R3's interval is wholly above 0"),
    "remover-open": ("not CLE-design, and ONEG-T is closer than the record search with its interval by session below 0: one more "
                     "test is asked for, a perfect removal on real songs"),
}


def _r2_row(r2):
    if r2["design"]:
        return DESIGN
    m = deciding(r2["all"])["mean"]
    if m is None:
        return FAULT                                     # no song left to read
    return UNKNOWN if m < 0 else NO


def outcome(faults, r1=None, r2=None, in_place=None):
    """The outcome's code, by the first row that holds, or None while R2 is not read. faults: the list of them (R1's, the
    control's and R2's; never R3's, E13). (E14) After a refused search `r2` is the reading without its song and `in_place`
    the one with the settings model's preset in its place: the row both give, else CLE-unknown."""
    if faults:
        return FAULT
    if r1 is not None and r1["worse"]:
        return END
    if r2 is None:
        return None
    a = _r2_row(r2)
    if in_place is None or _r2_row(in_place) == a or a == FAULT:
        return a
    return UNKNOWN


def flags(code, r2=None, r3=None, in_place=None):
    """{flag: True, False or "not read"}: a flag whose step did not run, or whose arm of R3 has a fault, is not read. After
    a refused search a flag on R2 is up when either reading raises it."""
    out = dict.fromkeys(FLAGS, NOT_READ)
    if r2 is None or code in (FAULT, END, None):
        return out
    reads = [x for x in (r2, in_place) if x is not None]
    loud = [deciding(x["loud"])["mean"] for x in reads]
    out["hurts"] = any(above(deciding(x["second"])) for x in reads)
    out["rests-on-7"] = code == DESIGN and any(m is None or m >= 0 for m in loud)
    tw, on = (r3 or {}).get("twog_record"), (r3 or {}).get("oneg_t_record")
    if tw and deciding(tw)["mean"] is not None:
        out["record-differs"] = any((deciding(tw)["mean"] < 0) != (deciding(x["all"])["mean"] < 0) for x in reads)
    if on and deciding(on)["mean"] is not None:
        out["remover-open"] = code != DESIGN and below(deciding(on))
    return out


def training_blocks(code, fl, r3=None):
    """Why the training question is not asked; empty when it may be (after U4 and U5). A flag not read yet blocks."""
    if code != DESIGN:
        return [code or NOT_READ]
    out = [f for f in ("hurts", "rests-on-7") if fl[f] is not False]
    if fl["record-differs"] == NOT_READ:
        out.append("record-differs not read")
    elif fl["record-differs"] and above(deciding(r3["twog_record"])):
        out.append("record-differs")
    return out


def record_arms(code):
    """The arms R3 runs after R2's outcome: none after a fault or an end, `ONEG-T` alone after CLE-no, else both."""
    if code in (None, FAULT, END):
        return ()
    return (ONEG_T,) if code == NO else (ONEG_T, TWOG)


def input_faults(guitars, usable):
    """Timing faults (pure). guitars: {tag: guitars.json}; usable: the tags read. A song read although one of its
    guitars was not accepted is a fault."""
    out = []
    for t in usable:
        g = guitars[t]
        if g.get("usable") is not True:
            out.append(f"{t}: read, but its inputs are not usable")
        elif any(x.get("accepted") is False for x in g.get("guitars") or []):
            out.append(f"{t}: read, but a guitar's delay was not accepted")
    return out


LIMITS = (
    "it can't settle whether real records behave like these real sessions or like the made songs: only a page can (E10)",
    "its real sessions have no singing, room, doubling or limiter; R3 covers those on 4 to 5 songs, 3 of them also in R2",
    "every song was read before: a ceiling, not a fresh confirmation; one player's sessions hold 6 of the 15",
    ("few sessions: 10 in R2 (7 with a second guitar), 4 in each of R3's arms; four pairs of songs are the same recordings "
     "with the target and the second guitar swapped, so the reads decide by session (E11)"),
    ("the dry sum does not keep the stem's sign on 3 songs and its exact timing on 8 (5 to 37 samples); with a made-up amp that "
     "moved R1 by 0.0002 and R2 by about 0.002, so the sums are not rebuilt; if the result lands near a boundary, that is "
     "mended first (E15)"),
    ("5979ba307dfb's two guitars in R3 are levelled by different rules: about 0.01 on that arm's mean (E15)"),
    ("the dry sum leans slightly towards TWOG: its target is exactly the guitar the preset is scored through, and it takes "
     "one levelling step fewer than the product gives a rebuilt guitar; a training target would have to take the same form, "
     "and whether the product levels a new net's output again would have to be settled first (E12)"),
    "no single song is read: each arm is one draw of the search",
    "by the score, through true guitars: a named drift signal; the board is reached only by the page brdh-1",
)


# --- the declaration (the ledger's three phases, built from the code) ----------------------------------------------------

GATE = {
    "board_entry": ("brd-clear: brd-tame's route with a rebuild net that returns every guitar the stem holds; this is the "
                    "one small stop test before that entry is built, and it can end the route"),
    "product_change": "if it leads to a net, the rebuilt guitar changes, so every searched preset moves; if not, nothing",
    "cheapest": ("stored real sessions; no made songs, no separation, no training; the first stop at 336 renders at most, "
                 "about 8,700 in all, cap 9,000"),
    "next": "every result has a row (OUTCOMES, FLAGS); a no closes the route and the decision agent picks the next entry",
    "end_to_end": "not yet: by the score with true guitars; the board is reached later, by the page brdh-1",
}
WIRING = ("the true guitar and the dry sum as the audit's TDI test wired the true guitar: moved by their own delay (done in "
          "U1's files), the 0.25 s lead-in, then the carrier check with the loudness step only and the placement reading "
          "exempt, every other check kept; a refusal is recorded with its reason, never replaced by another guitar; "
          "today's guitar is the stored carrier, by hash")


def _songs(tags):
    return list(tags)


def rank_declaration():
    return {
        "declared": "2026-12-30, before any render; plan and its amendments E1 to E15", "plan": PLAN_DOC, "entry": ENTRY,
        "gate": GATE, "go": ("as the plan records it (E1): R1 to R3 and the dose test; not a training, the remover test or a "
                             "product change"),
        "ledger_read_from": f"origin/{BRANCH}", "opponent": OPPONENT,
        "songs": {"second_guitar_with_its_own_dry_recording": _songs(SECOND_DRY), "one_guitar": _songs(ONE_GUITAR),
                  "left_out_a_dry_recording_missing": _songs(LEFT_OUT), "sessions": len({SESSION[t] for t in SONGS}),
                  "bands": len({BAND[SESSION[t]] for t in SONGS})},
        "timing": f"U1: a second guitar's delay read on each half; accepted within {TIMING_TOL} samples; a song that fails "
                  "is left out and said, never replaced",
        "presets": {"names": list(PRESETS), "draw": DRAW},
        "guitars": {"today": "the stored rebuilt guitar the stored search used", "true": "the true dry guitar",
                    "sum": "the dry sum of every guitar in the stem (the true guitar on the one-guitar songs)"},
        "wiring": WIRING,
        "number": "J0 against the stem on the searched half (A), through each guitar",
        "truth": "J0 of the true-guitar render against the true guitar track on the unseen half (B)",
        "error": ("over every pair of the 7 presets, the mean of |the number's log difference less the truth's|; proved "
                  f"first on the audit's 5 stored songs with no render, within {PORT_TOL:g}"),
        "deciding": ("error(dry sum) - error(today's guitar) over the songs with a second guitar, 90% t over the means of their "
                     "7 sessions (E11)"),
        "stop": "interval by session above 0: CLE-end; anything else: R2 runs, and R1 never decides for the design",
        "beside": "the same by song (never deciding), by band, over all songs, and for the true guitar",
        "same_recordings_swapped": [{"songs": list(k), "seconds_shared": v} for k, v in SWAPPED.items()],
        "control": (f"the start preset through today's guitar gives each stored start value within {CONTROL_TOL} in ln on "
                    "every song, else CLE-fault"),
        "renders": {"expected": RANK_RENDERS, "warm_ups": "one a song, in the song's one renderer (15)",
                    "cap": CAPS[PHASE_RANK], "cap_all": CAP_ALL},
        "kept": "scores and render hashes, no clips",
    }


def twog_declaration():
    return {
        "declared": "2026-12-30, before any render", "plan": PLAN_DOC, "opponent": OPPONENT, "arm": {
            TWOG: "the product's own search, played through the dry sum of every guitar in the stem; same stem, start, "
                  "seed and trials as the stored search"},
        "songs": _songs(SONGS), "wiring": WIRING, "a_refused_search": REFUSED_RULE,
        "counted_as_refused": list(REFUSALS), "same_search": ("start, budget, tolerance and step 1's controls equal the stored "
                                                              "search's; step 2's follow from what step 1 found"),
        "control": {"song": CONTROL_SONG, "why": "the oldest stored search", "tolerance_ln": CONTROL_TOL,
                    "what": ("the stored search repeated from its folder gives its stored search final and its stored trimmed "
                             "final; else CLE-fault, stop, to the coordinator; the opponent is never re-run on its own")},
        "deciding": ("D = ln(TWOG / the opponent), the trimmed finals, true guitar, the half no search saw (B); the 90% t "
                     "interval over the means of the 10 sessions, and their mean (E11)"),
        "rows": {"trim": "the trimmed final (deciding)", "untrimmed": "the search's answer as shipped, without the trim",
                 "cp100": "the best preset within the first 100 trials", "raw": "the trimmed final through the guitar as "
                                                                                 "recorded"},
        "beside": {"the songs with a second guitar": len(SECOND_DRY), "the songs with a loud one": _songs(LOUD),
                   "loud": "over -5 dB in the stem, a line drawn after looking: never the outcome",
                   "also": "by song (never deciding), by band, each band left out in turn, half A"},
        "outcomes": [dict(o) for o in OUTCOMES], "flags": dict(FLAGS),
        "order": "the first outcome that holds; every flag printed with it; a flag whose step did not run prints 'not read'",
        "cap_refusal": "pauses and reports; it is not CLE-fault",
        "power": {"at": [list(p) for p in POWER_AT], "printed": "at the number of sessions read",
                  "at_10_sessions": [round(p["power"], 2) for p in power_at(10)]},
        "limits": list(LIMITS),
        "renders": {"expected": "about 5,200 (16 searches, 8 scoring renders a song)", "cap": CAPS[PHASE_TWOG],
                    "cap_all": CAP_ALL, "reserved_a_search": NEED["search"]},
        "chains": SEARCH_CHAINS,
    }


def record_declaration():
    return {
        "declared": "2026-12-30, before any render", "plan": PLAN_DOC, "songs": {
            ONEG_T: _songs(RECORD_ONEG_T), TWOG: _songs(RECORD_TWOG)},
        "arms": {ONEG_T: "the second guitar removed perfectly from the song before separation, played through the true guitar",
                 TWOG: "the record song as it is, played through the dry sum of its guitars"},
        "stems": {a: dict(v) for a, v in RECORD_STEM.items()}, "opponent": {
            "the record search": dict(RECORD_SEARCH), ONEG: "ONEG-T's stem with its own rebuilt guitar"},
        "opponents_made": "2026-12-30, by the full-flow audit's product searches on the made songs",
        "wiring": WIRING,
        "reads": ["ln(ONEG-T / the record search)", "ln(ONEG-T / ONEG)", "ln(TWOG / the record search)"],
        "interval": "90% t over the session means, 4 sessions an arm (E11); by song beside",
        "rows": {"trim": "the trimmed final (read)", "untrimmed": "without the trim", "cp100": "at trial 100",
                 "raw": "the real sessions, through the guitar as recorded",
                 "off home": "the plugin-made songs, through two guitars no search used"},
        "after": "CLE-no in R2: ONEG-T alone; a fault or an end: nothing", "decides": "nothing by itself: read beside R2",
        "a_fault_or_a_refused_search": RECORD_RULE,
        "renders": {"expected": "about 3,000 (9 searches)", "cap": CAPS[PHASE_RECORD], "cap_all": CAP_ALL,
                    "reserved_a_search": NEED["search"]},
    }


def declaration(phase):
    """A phase's body as the ledger holds it."""
    f = {PHASE_RANK: rank_declaration, PHASE_TWOG: twog_declaration, PHASE_RECORD: record_declaration}[phase]
    return json.loads(json.dumps(f(), ensure_ascii=False))


def declared_refusal(entry):
    """Why no step may run: the route branch's ledger must hold the three phases equal to this code's."""
    for p in PHASES:
        rec = (entry or {}).get(p)
        if not isinstance(rec, dict):
            return f"origin/{BRANCH}'s ledger has no {p}: push the declaration first"
        want = declaration(p)
        diff = sorted(k for k in set(want) | set(rec) if rec.get(k) != want.get(k))
        if diff:
            return f"{p} on origin/{BRANCH} is not this code's ({diff})"
    return None


def main(argv=None):
    """`python -m learn.board_clear declare`: the three phases as JSON (zero renders)."""
    import sys

    if (argv if argv is not None else sys.argv[1:]) != ["declare"]:
        raise SystemExit("python -m learn.board_clear declare")
    print(json.dumps({p: declaration(p) for p in PHASES}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
