"""brdtk-1's page as HTML, from the cards and the clips learn/board_tk_page.py made (named `P` here). Zero renders.

    $MAIN -m learn.board_tk_html                 # after `cards`: page/index.html, beside clips/; with --more, page/index-more.html

The page is learn/board_tk_page.html with the cards' own texts put in; it adds only the title, the buttons' states and what is said
when something does not load or save. It reads cards.json and the clips and writes that one file, so it is the one step of the page
that may run from another checkout: cards of another form are refused, and so is a clip that is gone or changed.

What leaves the machine is index.html and clips/<tag>-<clip>.mp4 at those names: `put_online` in what the step prints, and nothing else
from the folder, which holds the key too. The step stops if the page or that list names a file of PRIVATE. No hash, key or path is in the
page, and nothing in it knows which preset a letter is.

**The answers** are one document a card, <T.PAGE_DB>/<tag>, with T.PAGE_ANSWER's fields and `savedAt`; "Copy answers" gives
{"answers": {tag: fields}}, the form `P.read` takes. `savedAt` has the fields' own shape with the time of each one (a letter's rating has
its own), and `P.read` does not look at it. Each save reads the store first and puts the two copies together field by field: the later one
counts. A copy stays in the browser until the store has it. `preset_heard_before_pick` is set when a preset's clip starts to sound on a
card whose first question has no answer.

Standard library at import. Tests: tests/test_board_tk_html.py.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T, board_tk_page as P  # noqa: E402  (stdlib at import)

TEMPLATE = pathlib.Path(__file__).with_name("board_tk_page.html")
PLACE = "@@PAGE@@"
KEPT = ("card", "title", "part", "letters", "db", "note", "monitor", "clips_note", "questions", "checkboxes", "text")
PRIVATE = tuple(pathlib.Path(T.FILES[n]).name for m in ("", "_more") for n in ("key" + m, "match" + m, "cards" + m)) + (
    pathlib.Path(T.FILES["beside"]).name,)                                        # in the page's folder, and never online
ONLINE = re.compile(r"index(-more)?\.html|clips/[^/\\]+\.mp4")


def page_of(doc):
    """(Pure but for the template.) cards.json -> the page: the cards' texts, answers' places and clips' names, without any hash."""
    P._stop("a card does not have the letters A and B" if any(c["letters"] != ["A", "B"] for c in doc["cards"]) else None)
    page = {"db": doc["db"], "notes": doc["page_notes"], "cards": [
        {"id": c["song_id"], **{k: c[k] for k in KEPT if k in c}, "window": c["window"]["text"],
         "seconds": round(c["window"]["end_s"] - c["window"]["start_s"], 3),
         "clips": [{k: x[k] for k in ("id", "label", "file")} for x in c["clips"]]} for c in doc["cards"]]}
    text = json.dumps(page, ensure_ascii=False)
    for ch in "<>&\u2028\u2029":
        text = text.replace(ch, f"\\u{ord(ch):04x}")
    whole = TEMPLATE.read_text()
    P._stop(f"{TEMPLATE.name} does not have one place for the cards" if whole.count(PLACE) != 1 else None)
    return whole.replace(PLACE, text)


def online_refusal(html, files):
    """(Pure.) Why this page with these files (names in the page's folder) may not go online, or None."""
    named = [n for n in PRIVATE if n in html or any(n in f for f in files)]
    other = [f for f in files if not ONLINE.fullmatch(f)]
    return (f"{', '.join(named)} would be named online" if named else f"not a file of the page: {', '.join(other)}" if other else
            "a file is in the list twice" if len(set(files)) != len(files) else None)


def build(data=None, more=False):
    """The page in place, whole or not at all, never over another one. -> {'page', 'page_sha256', 'cards_sha256', 'cards', 'clips', 'bytes',
    'put_online'}: the last is every file to put online, by its name in the page's folder, the page first."""
    T.require_page(data)
    P._open(data, more)
    doc, cards_sha = P._load(P._file("cards", data, more), "`cards`")
    P._stop(f"cards.json {P.OLDER}" if doc.get("schema") != P.CARDS_SCHEMA else None)
    P._stop(P.clips_refusal(doc["cards"], P._page(data)))
    P._stop(f"a text on the page could tell the letters apart: {P.hints(doc)}" if P.hints(doc) else None)
    html, out = page_of(doc), P._page(data) / ("index-more.html" if more else "index.html")
    names = [out.name, *(x["file"] for c in doc["cards"] for x in c["clips"])]
    P._stop(online_refusal(html, names))
    if not out.exists():
        tmp = out.with_name(f".{out.name}.{os.getpid()}.tmp")
        tmp.write_text(html)
        try:
            os.link(tmp, out)
        except FileExistsError:
            pass                                                                  # another one came first: the check below says which
        finally:
            tmp.unlink()
    P._stop(f"there is another {out.name} already: nothing is written over it" if out.read_text() != html else None)
    return {"page": str(out), "page_sha256": P._sha(out), "cards_sha256": cards_sha, "cards": len(doc["cards"]), "clips": len(names) - 1,
            "bytes": sum((P._page(data) / f).stat().st_size for f in names), "put_online": names}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tk_html", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--more", action="store_true")
    a = ap.parse_args(argv)
    print(json.dumps(build(a.data_dir, a.more), indent=1), flush=True)


if __name__ == "__main__":
    main()
