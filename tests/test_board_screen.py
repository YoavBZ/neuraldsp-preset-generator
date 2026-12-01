"""brd-search's screen and transfer check (`learn/board_screen.py`; U3 and U6 of the brd-search plan): the draw (one
song a DI file, 10 and 10, nothing shared with the board's 16, the rarer player first, leak-free truths and label
candidates, refusing a short pool), the candidates, the read on made-up stored numbers (an objective that reads the
song passes; a song-blind one does not; the song-blind ranker reads d = 0), the read's and the transfer check's
refusals, and the transfer rows. Pure: test keys and numbers are plainly made up."""

import json
import math
import pathlib
import random

import pytest

from learn import board as B
from learn import board_screen as SC
from learn import board_search as S


# --- a made-up pool ------------------------------------------------------------------------------------------------------------

def _label(unit, amp, cls, cluster, who):
    return {"unit": unit, "amp": amp, "cls": cls, "cluster": cluster, "who": who, "band": "Made-Up Band",
            "source": "c2", "key": f"key-{unit}-{amp}", "sha": "0" * 64}


def _world(n_files=(14, 14), units_per_file=1, rare=2):
    """Units on made-up DI files (player A mostly, `rare` units of player B per class), each with a lender section of
    its own; labels from a label-only population of other players on every amp; 16 board songs on their own files."""
    units, labels = [], []
    for c, nf in zip(B.CLASSES, n_files):
        for f in range(nf):
            for k in range(units_per_file):
                who = "player-B" if f < rare else "player-A"
                u = f"made-up/{c}/file{f}.wav@{k}.0#x"
                units.append({"unit": u, "set": "goat", "cls": c, "cluster": f"made-up/{c}/file{f}.wav", "group": who,
                              "who": who, "band": None, "models": [],
                              "lender": {"example": f"ex-{c}-{f}-{k}", "section": f"sec-{c}-{f}-{k}",
                                         "session": f"session-{f % 3}", "band": "Lender Band"}})
        for j in range(40):
            for a in B.AMPS:
                labels.append(_label(f"made-up/labels/{c}/l{j}.wav@1.0#y", a, c, f"made-up/labels/{c}/l{j}.wav",
                                     f"label-player-{j % 5}"))
    board = []
    for i in range(S.DRAWN):
        c = B.CLASSES[i % 2]
        board.append({"tag": f"board{i}", "unit": f"made-up/board/{i}.wav@1.0#z", "cluster": f"made-up/board/{i}.wav",
                      "cls": c, "label": {"unit": f"made-up/labels/{c}/l{i}.wav@1.0#y", "amp": B.AMPS[i % 3],
                                          "cluster": f"made-up/labels/{c}/l{i}.wav"}})
    for u in units:
        u["fit"] = [lb for lb in labels if B.label_fits(lb, u)]
    return units, labels, board


def test_the_draw_fills_ten_and_ten_shares_nothing_with_the_board_and_takes_the_rarer_player_first():
    units, labels, board = _world()
    d = SC.screen_draw(units, board, labels)
    assert SC.draw_refusal(d, board) is None
    assert [sum(s["cls"] == c for s in d["songs"]) for c in B.CLASSES] == [10, 10]
    assert not any(d["board_overlap"].values())
    assert sum(s["group"] == "player-B" for s in d["songs"]) == 4          # every rare unit (2 a class) taken
    for c in B.CLASSES:
        amps = [d["spread"]["amps"].get(f"{c}|{a}", 0) for a in B.AMPS]
        assert max(amps) - min(amps) <= 1                                  # as even as the pool allows
    board_truth_files = {s["label"]["cluster"] for s in board}
    for s in d["songs"]:
        assert s["tag"] == B.tag(s["unit"], S.SCREEN_SEED) and s["role"] == "screen"
        assert s["label"]["cluster"] not in board_truth_files
        assert len(s["label_candidates"]) == S.SCREEN_LABELS
        assert all(x["amp"] == s["amp"] and x["cluster"] not in board_truth_files and
                   (x["unit"], x["amp"]) != (s["label"]["unit"], s["label"]["amp"]) for x in s["label_candidates"])
    screen_truth_files = {s["label"]["cluster"] for s in d["songs"]}
    assert not any(x["cluster"] in screen_truth_files for s in d["songs"] for x in s["label_candidates"])
    assert SC.screen_draw(units, board, labels) == d                       # the seed decides


def test_the_draw_leaves_every_board_song_file_out_and_refuses_a_short_pool():
    units, labels, board = _world()
    units[0] = {**units[0], "cluster": board[0]["cluster"]}                # one unit on a board song's DI file
    pool, left = SC.screen_pool(units, board)
    assert len(pool) == len(units) - 1 and left == {"on a drawn board song's DI file": 1,
                                                    "Silent Waves or Drowning (by path)": 0}
    small, labels2, board2 = _world(n_files=(14, 9))
    with pytest.raises(SC.ScreenShort):
        SC.screen_draw(small, board2, labels2)
    with pytest.raises(SystemExit):
        SC.screen_draw(units, board[:15], labels)


def test_silent_waves_and_drowning_are_out_by_path_not_only_by_band():
    assert SC.out_band({"cluster": "panel/Made-Up Duo/Drowning", "band": "Made-Up Duo"})
    assert SC.out_band({"unit": "panel/Made-Up Duo/Silent Waves@1.0#x"})
    assert SC.out_band({"band": "Drowning"})
    assert not SC.out_band({"cluster": "panel/Made-Up Duo/Drowning Sorrows", "band": "Made-Up Duo"})
    units, labels, board = _world()
    bad = _label("panel/Made-Up Duo/Drowning@1.0#y", "pr12", "clean", "panel/Made-Up Duo/Drowning", "duo")
    kept, dropped = SC.trusted_labels(labels + [bad])
    assert dropped == 1 and bad not in kept
    units[3] = {**units[3], "cluster": "panel/Made-Up Duo/Silent Waves"}
    pool, left = SC.screen_pool(units, board)
    assert left["Silent Waves or Drowning (by path)"] == 1


def test_max_fill_is_a_matching_of_di_files_to_distinct_labels():
    a, b = _label("l/a@1#y", "pr12", "crunch", "l/a", "p"), _label("l/b@1#y", "pr12", "crunch", "l/b", "p")
    pool = [{"cls": "crunch", "cluster": "f1", "fit": [a]}, {"cls": "crunch", "cluster": "f2", "fit": [a, b]},
            {"cls": "crunch", "cluster": "f3", "fit": [a]}, {"cls": "crunch", "cluster": "f3", "fit": [b]}]
    keep = {SC._lab_key(a), SC._lab_key(b)}
    assert SC.max_fill(pool, keep, "crunch") == 2 and SC.max_fill(pool, {SC._lab_key(a)}, "crunch") == 1


def test_a_departure_from_the_declared_draw_is_recorded_and_checked():
    units, labels, board = _world()
    assert SC.parse_need("clean=12,crunch=8") == {"clean": 12, "crunch": 8}
    with pytest.raises(SystemExit):
        SC.parse_need("heavy=3")
    d = SC.screen_draw(units, board, labels, need={"clean": 12, "crunch": 8}, scope="song")
    assert d["departures"] == {"need": {"clean": 12, "crunch": 8}, "candidate_scope": "song"}
    assert SC.draw_refusal(d, board) is None
    assert SC.screen_draw(units, board, labels)["departures"] == {}
    for s in d["songs"]:                                   # scope "song": never the song's own file or truth's file
        assert all(x["cluster"] not in (s["cluster"], s["label"]["cluster"]) for x in s["label_candidates"])
    small = dict(d, need={"clean": 9, "crunch": 8}, songs=[x for x in d["songs"]
                                                           if x["cls"] == "crunch" or x is not d["songs"][0]])
    assert SC.draw_refusal(small, board)                   # 17 songs: under the screen's 18
    with pytest.raises(SystemExit):
        SC.label_candidates(d["songs"], labels, board, scope="made-up")


def test_draw_refusal_names_each_broken_rule():
    units, labels, board = _world()
    d = SC.screen_draw(units, board, labels)
    bad = json.loads(json.dumps(d))
    bad["songs"][1]["lender"]["section"] = bad["songs"][0]["lender"]["section"]
    assert "lender section" in SC.draw_refusal(bad, board)
    bad = json.loads(json.dumps(d))
    bad["songs"][0]["label"]["cluster"] = bad["songs"][0]["cluster"]
    assert "own DI file" in SC.draw_refusal(bad, board)
    bad = json.loads(json.dumps(d))
    bad["songs"][0]["label_candidates"] = bad["songs"][0]["label_candidates"][:6]
    assert "label candidates" in SC.draw_refusal(bad, board)
    bad = json.loads(json.dumps(d))
    bad["songs"][0]["cluster"] = board[3]["cluster"]
    assert SC.draw_refusal(bad, board)


# --- the candidates -------------------------------------------------------------------------------------------------------------

def test_the_candidates_are_in_the_declared_order_on_one_amp(monkeypatch):
    monkeypatch.setattr(S, "between", lambda a, b, specs, t: {**a, "amp/gain": f"{t:.3f}"})
    truth = {"select": 1, "settings": {"amp/gain": "0.9"}}
    cen = {"select": 1, "settings": {"amp/gain": "0.5"}}
    model = {"select": 1, "settings": {"amp/gain": "0.1"}}
    labels = [{"select": 1, "settings": {"amp/gain": f"0.{i}"}} for i in range(7)]
    docs = SC.candidate_docs(truth, cen, model, labels, [])
    assert len(docs) == len(SC.CANDIDATES) == 13 and SC.CANDIDATES[-1] == SC.REPEAT
    assert [d["settings"]["amp/gain"] for d in docs[:5]] == ["0.9", "0.5", "0.1", "0.333", "0.667"]
    assert docs[-1] == docs[2] and all(d["select"] == 1 and d["schema"] == B.PRESET_SCHEMA for d in docs)
    with pytest.raises(SystemExit):
        SC.candidate_docs(truth, {**cen, "select": 2}, model, labels, [])
    with pytest.raises(SystemExit):
        SC.candidate_docs(truth, cen, model, labels[:6], [])


# --- the read on made-up stored numbers ------------------------------------------------------------------------------------------

DIM = 8
WEIGHTS = {"names": list(__import__("learn.tone_stats", fromlist=["x"]).HAND_NAMES)}
WEIGHTS.update({"sd": [1.0] * len(WEIGHTS["names"]), "weight": [1.0] * len(WEIGHTS["names"])})


def _unit(v):
    s = math.sqrt(sum(x * x for x in v))
    return [x / s for x in v]


def _songs(reads_song, seed=7, n=20):
    """Made-up stored numbers: per song a target direction; candidate i's true J0 rises with i; with `reads_song` each
    candidate's features drift from its own song's target as J0 rises (so only its own target orders it), else from one
    direction shared by every song (a population preference). Hand vectors are noise."""
    rng = random.Random(seed)
    shared = _unit([rng.gauss(0, 1) for _ in range(DIM)])
    songs = []
    for k in range(n):
        tag = B.tag(f"made-up-screen-{k}", S.SCREEN_SEED)
        tgt = _unit([rng.gauss(0, 1) for _ in range(DIM)]) if reads_song else \
            _unit([shared[d] + 0.3 * rng.gauss(0, 1) for d in range(DIM)])
        j0 = [0.05 + 0.03 * i + rng.uniform(0, 0.004) for i in range(len(SC.CANDIDATES))]
        j0[-1] = j0[SC.CANDIDATES.index(SC.REPEAT_OF)]
        anchor = tgt if reads_song else shared
        emb = []
        for i in range(len(SC.CANDIDATES)):
            a = 0.08 * (i if i < SC.N_CAND else SC.CANDIDATES.index(SC.REPEAT_OF))
            emb.append([_unit([(1 - a) * anchor[d] + a * rng.gauss(0, 1) for d in range(DIM)])
                        for _ in range(SC.N_SLOTS)])
        hand = [[[rng.gauss(0, 1) for _ in WEIGHTS["names"]] for _ in range(SC.N_SLOTS)]
                for _ in range(len(SC.CANDIDATES))]
        m = SC.CANDIDATES.index(SC.REPEAT_OF)
        emb[-1], hand[-1] = emb[m], hand[m]                    # bit-exact repeat renders
        songs.append({"tag": tag, "cls": B.CLASSES[k % 2], "amp": "pr12", "session": f"s{k % 3}",
                      "player": "player-A", "fold": None, "embed": emb, "hand": hand, "oof": None,
                      "target": {t: {"embed": tgt, "hand": [rng.gauss(0, 1) for _ in WEIGHTS["names"]]}
                                 for t in SC.TARGETS},
                      "oof_target": {}, "j0": {"A": j0, "B": j0},
                      "penalty": [rng.uniform(0, 1) for _ in SC.CANDIDATES],
                      "settings": [{"amp/gain": "0.5"} for _ in SC.CANDIDATES]})
    return songs


def test_an_objective_that_reads_the_song_passes_the_screen():
    songs = _songs(True)
    out = SC.screen_compute(songs, WEIGHTS, {s["tag"]: 0.001 for s in songs}, len(songs))
    assert out["code"] == "BRDS-screen-pass" and out["carrying_row"] == S.PRIMARY
    assert out["rows"][S.PRIMARY]["reads_song"] and S.PRIMARY in out["rows"]          # U5 reads rows by row id
    assert out["rows"][S.BLIND_ROW]["d"]["mean"] == 0.0 and not out["rows"][S.BLIND_ROW]["reads_song"]
    cfg = out["configuration"]
    assert cfg["row"] == S.PRIMARY and cfg["objective"] == S.TS_EMBED and cfg["carriers"] == S.MATCHED
    assert cfg["band_weight"] is not None and cfg["band_weight"] > 0
    assert cfg["start_tols"][S.TS_EMBED] == {"tol": S.START_TOL, "bit_exact": True, "pairs": len(songs)}
    assert set(out["beside"]["carriers_k"]) == {f"{o}|{k}" for o in S.OBJECTIVES for k in (1, 2, 3)}
    assert out["beside"]["start_direction"][S.PRIMARY]["songs"] == len(songs)
    assert "with_band_penalty" in out["beside"] and out["beside"]["by_lender_session"]
    from learn import board_search_run as R

    of = out["outcome_fields"]                                                        # what U4's plan reads
    assert set(R.SCREEN_FIELDS) <= set(of) and of["start_tols"][S.TS_EMBED] == S.START_TOL
    assert R.config_refusal({S.KEY_SCREEN_OUT: {**of, "read_sha256": "e" * 64},
                             S.KEY_TRANSFER_OUT: {"code": "BRDS-transfer-go"}}) is None
    json.dumps(out)                                                                   # the read is JSON


def test_a_population_preference_alone_does_not_pass():
    songs = _songs(False, seed=8)
    out = SC.screen_compute(songs, WEIGHTS, {s["tag"]: 0.001 for s in songs}, len(songs))
    prim = out["rows"][S.PRIMARY]
    assert S.above(prim["rho_own"])                    # it ranks presets above chance ...
    assert not prim["reads_song"]                      # ... but not by reading the song (amendment 1)
    assert out["code"] == "BRDS-screen-chance" and out["carrying_row"] is None


def test_a_failed_truth_control_or_too_few_songs_voids_the_screen():
    songs = _songs(True)
    ctl = {s["tag"]: 0.001 for s in songs}
    ctl[songs[0]["tag"]] = 0.02
    assert SC.screen_compute(songs, WEIGHTS, ctl, len(songs))["code"] == "BRDS-screen-void"
    few = songs[:16]
    assert SC.screen_compute(few, WEIGHTS, {s["tag"]: 0.001 for s in few}, len(few))["code"] == "BRDS-screen-void"


def test_row_records_put_other_songs_of_the_class_in_wrong_and_drop_the_repeat():
    songs = _songs(True, n=6)
    recs, picks = SC.row_records(songs, S.PRIMARY, WEIGHTS, None)
    for r in recs:
        mine = next(s for s in songs if s["tag"] == r["song"])
        assert set(r["wrong"]) == {s["tag"] for s in songs if s["cls"] == mine["cls"] and s["tag"] != r["song"]}
        assert len(r["own"]) == len(r["j0"]) == SC.N_CAND and all(len(v) == SC.N_CAND for v in r["wrong"].values())
    assert [p["values"] for p in picks] == [r["own"] for r in recs]
    blind, _ = SC.blind_records(songs)
    assert all(v == r["own"] for r in blind for v in r["wrong"].values())


def test_a_missing_render_is_the_worst_in_the_read():
    songs = _songs(True, n=4)
    songs[0]["embed"][5][2] = None
    v = SC.song_values(songs[0], songs[0], S.TS_EMBED, S.MATCHED, S.STEM, WEIGHTS, None)
    assert v[5] == math.inf and all(math.isfinite(x) for i, x in enumerate(v) if i != 5)
    assert SC.song_values(songs[0], songs[0], S.TS_EMBED_OOF, S.MATCHED, S.STEM, WEIGHTS, None) is None


def test_path_points_and_start_direction():
    recs = [{"song": "a", "own": [0.1, 0.9, 0.5, 0.4, 0.3] + [1.0] * 7, "j0": [0.0, 1.0, 0.5, 0.4, 0.3] + [1.0] * 7,
             "wrong": {}}]
    sub = SC.sub_records(recs, SC.PATH_AT)
    assert sub[0]["own"] == [0.5, 0.4, 0.3, 0.1]
    assert SC.start_direction(recs) == {"objective_share": 1.0, "j0_share": 1.0, "songs": 1}


# --- the amendment: other songs' truths leave the wrong pairs (fix 1); the amp may carry d (fix 2) --------------------------------

def _recs(n=20, seed=11, wrong_of=None, own_of=None, amps=None):
    """Made-up per-song records: J0 rises with the candidate's index; own and wrong values from the given makers."""
    rng = random.Random(seed)
    tags = [f"made-up-{i}" for i in range(n)]
    cls = {t: B.CLASSES[i % 2] for i, t in enumerate(tags)}
    amp = {t: (amps[i] if amps else "pr12") for i, t in enumerate(tags)}
    recs = []
    for s in tags:
        j0 = [0.1 + 0.01 * i for i in range(SC.N_CAND)]
        others = [q for q in tags if q != s and cls[q] == cls[s]]
        recs.append({"song": s, "cls": cls[s], "j0": j0, "own": own_of(rng, s),
                     "wrong": {q: wrong_of(rng, s, q, amp) for q in others}, "amp": amp[s],
                     "wrong_amp": {q: amp[q] for q in others}})
    return recs


def test_a_truth_recogniser_gains_no_d_once_other_songs_truths_leave_the_wrong_pairs():
    k = S.SCREEN_CANDIDATES.index("label-3")          # in every wrong pair this label is the other song's truth

    base = {}

    def noise(rng, s):                                 # one song-blind ordering a song, no information on J0
        base[s] = [rng.random() for _ in range(SC.N_CAND)]
        return list(base[s])

    def wrong(rng, s, q, amp):
        v = list(base[s])
        v[k] = -1.0                                    # recognised against that song's stem: ranked first
        return v
    recs = _recs(own_of=noise, wrong_of=wrong)
    kept = S.screen_row(recs)
    biased = S.screen_row([{**r, "drop": {}} for r in recs])
    dropped = S.screen_row([{**r, "drop": {q: [k] for q in r["wrong"]}} for r in recs])
    assert kept["dropped"] == 0 and dropped["dropped"] == sum(len(r["wrong"]) for r in recs)
    assert S.above(biased["d"])                        # the bias the review found: d above zero from truths alone
    assert not S.above(dropped["d"])                   # the fix: no song information, no d
    assert abs(dropped["rho_wrong"]["mean"]) < abs(biased["rho_wrong"]["mean"])


def test_wrong_drops_name_the_other_songs_truth_and_its_cluster():
    s = {"cand_ids": [{"unit": "u-t", "amp": "pr12", "cluster": "f-t"}, None, None, None, None,
                      {"unit": "u-q", "amp": "pr12", "cluster": "f-q"}, {"unit": "u-x", "amp": "pr12", "cluster": "f-q"},
                      {"unit": "u-y", "amp": "pr12", "cluster": "f-y"}] + [None] * 5}
    q = {"truth_id": {"unit": "u-q", "amp": "pr12", "cluster": "f-q"}}
    assert SC.wrong_drops(s, q) == [5, 6]
    assert SC.wrong_drops(s, {"truth_id": None}) == []
    units, labels, board = _world()
    d = SC.screen_draw(units, board, labels, need={"clean": 12, "crunch": 8}, scope="song")
    ids = {x["tag"]: SC.candidate_ids(x) for x in d["songs"]}
    for x in d["songs"]:
        assert ids[x["tag"]]["cand_ids"][S.TRUTH_AT] == ids[x["tag"]]["truth_id"]
        assert sum(c is not None for c in ids[x["tag"]]["cand_ids"]) == 1 + S.SCREEN_LABELS


def test_an_objective_that_reads_only_the_amp_codes_brds_screen_amp():
    amps = [B.AMPS[i % 3] for i in range(20)]

    def own(rng, s):
        return [i + rng.gauss(0, 2) for i in range(SC.N_CAND)]          # orders like J0

    def wrong(rng, s, q, amp):                                            # the same against any stem on its amp
        return own(rng, s) if amp[q] == amp[s] else [rng.random() for _ in range(SC.N_CAND)]
    recs = _recs(own_of=own, wrong_of=wrong, amps=amps)
    row = S.screen_row(recs)
    assert row["reads_song"] and not S.above(row["d_amp"]) and S.amp_carries(row)
    picks = [{"song": r["song"], "cls": r["cls"], "values": r["own"], "j0": r["j0"]} for r in recs]
    out = S.screen_read({S.PRIMARY: recs}, {S.PRIMARY: picks}, 20, {r["song"]: 0.001 for r in recs})
    assert out["code"] == "BRDS-screen-amp" and not out["proceeds"] and out["carrying_row"] is None

    def reads(rng, s, q, amp):                                            # nothing of the song on any other stem
        return [rng.random() for _ in range(SC.N_CAND)]
    recs = _recs(own_of=own, wrong_of=reads, amps=amps)
    picks = [{"song": r["song"], "cls": r["cls"], "values": r["own"], "j0": r["j0"]} for r in recs]
    out = S.screen_read({S.PRIMARY: recs}, {S.PRIMARY: picks}, 20, {r["song"]: 0.001 for r in recs})
    assert out["code"] == "BRDS-screen-pass" and out["state"]["amp"] is False


# --- the refusals ---------------------------------------------------------------------------------------------------------------

def test_the_read_refuses_before_the_records_seal_and_a_second_time():
    sha = "a" * 64
    assert "no phase_board_search_screen_records" in SC.read_refusal({}, sha, False)
    assert SC.read_refusal({S.KEY_SCREEN_RECORDS: {"sha256": "b" * 64}}, sha, False)
    assert SC.read_refusal({S.KEY_SCREEN_RECORDS: {"sha256": sha}}, sha, False) is None
    assert "read once" in SC.read_refusal({S.KEY_SCREEN_RECORDS: {"sha256": sha}}, sha, True)


def test_the_read_file_sits_where_the_page_reads_it(tmp_path):
    root = S.screen_root(tmp_path)
    assert SC.read_path(root) == pathlib.Path(tmp_path) / "board-screen" / "screen" / "read.json"


def test_the_transfer_check_runs_only_after_a_proceeding_audited_screen():
    sha = "c" * 64
    doc = {"code": "BRDS-screen-pass", "configuration": {"row": S.PRIMARY}}
    assert S.KEY_SCREEN_OUT in SC.transfer_refusal({}, sha, doc)
    assert SC.transfer_refusal({S.KEY_SCREEN_OUT: {"read_sha256": "d" * 64, "code": "BRDS-screen-pass"}}, sha, doc)
    for code in ("BRDS-screen-chance", "BRDS-screen-void", "BRDS-screen-conflict", "BRDS-screen-inverted"):
        e = {S.KEY_SCREEN_OUT: {"read_sha256": sha, "code": code}}
        assert "does not proceed" in SC.transfer_refusal(e, sha, {**doc, "code": code})
    ok = {S.KEY_SCREEN_OUT: {"read_sha256": sha, "code": "BRDS-screen-pass"}}
    assert SC.transfer_refusal(ok, sha, doc) is None
    assert SC.transfer_refusal(ok, sha, {**doc, "code": "BRDS-screen-other"})          # the read and the seal differ
    other = {S.KEY_SCREEN_OUT: {"read_sha256": sha, "code": "BRDS-screen-other"}}
    assert SC.transfer_refusal(other, sha, {"code": "BRDS-screen-other", "configuration": {"row": None}})


def _trec(tag, cls, j0s, vals, refused=False):
    if refused:
        return {"tag": tag, "cls": cls, "refused": {"start": {"value": 1.0}}}
    return {"tag": tag, "cls": cls, "scored": {k: {"j0": {"A": 9.0, "B": j}, "value": v}
                                               for k, j, v in zip(("start", "cp50", "cp100"), j0s, vals)}}


def test_transfer_rows_read_half_b_and_leave_refused_songs_out():
    recs = [_trec("t1", "clean", (0.2, 0.18, 0.16), (0.3, 0.2, 0.1)), _trec("t2", "crunch", (0.3, 0.3, 0.33),
                                                                          (0.4, 0.35, 0.3)),
            _trec("t3", "clean", None, None, refused=True)]
    rows, refused = SC.transfer_rows(recs)
    assert refused == ["t3"] and [r["song"] for r in rows] == ["t1", "t2"]
    assert rows[0] == {"song": "t1", "cls": "clean", "j0_start": 0.2, "j0_cp50": 0.18, "j0_cp100": 0.16,
                       "value_start": 0.3, "value_cp50": 0.2, "value_cp100": 0.1}
    out = S.transfer_read(rows)
    assert out["code"] in ("BRDS-transfer-go", "BRDS-transfer-fooled")


def test_the_transfer_reads_fooled_when_the_search_moves_away_from_the_truth():
    recs = [_trec(f"t{i}", B.CLASSES[i % 2], (0.2, 0.24 + 0.001 * i, 0.26 + 0.002 * i),
                  (0.3, 0.2, 0.1 + 0.001 * i))
            for i in range(20)]
    rows, _ = SC.transfer_rows(recs)
    out = S.transfer_read(rows)
    assert out["code"] == "BRDS-transfer-fooled" and out["r_value_j0"] is not None


def test_the_command_line_names_every_step_and_shards_the_rendering_ones(capsys):
    for name in ("draw", "ladder-check", "separate", "answers", "carriers", "features", "records", "read",
                 "transfer-start", "transfer-records", "transfer-read", "build", "render", "transfer"):
        with pytest.raises(SystemExit) as e:
            SC.main([name, "--help"])
        assert e.value.code == 0
        assert ("--shard" in capsys.readouterr().out) == (name in ("build", "render", "transfer"))
