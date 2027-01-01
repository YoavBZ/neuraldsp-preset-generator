"""brdtk-1's page as HTML (learn/board_tk_html.py and its template), on made-up cards and clips: no letter, render or real answer."""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from learn import board_tk as T
from learn import board_tk_html as H
from learn import board_tk_page as P
from tests.test_board_tk_page import FIVE, TONE, world  # noqa: F401  (fixture: the page's stand-in data root)

NODE = shutil.which("node")
TEMPLATE = H.TEMPLATE.read_text()


def embedded(html):
    return json.loads(html.split("const PAGE=", 1)[1].split(";\n", 1)[0])


def said(html):
    """What a reader sees or a script says: the template without its styles, tags and code comments."""
    html = re.sub(r"<style>.*?</style>|<!--.*?-->|/\*.*?\*/", " ", html, flags=re.S)
    quoted = " ".join(a or b or c for a, b, c in re.findall(r'"([^"\n]*)"|`([^`]*)`|\'([^\'\n]*)\'', html))
    return re.sub(r"<[^>]*>", " ", html.split("<script>")[0]) + " " + re.sub(r"<[^>]*>", " ", quoted)


def made(w, more=False):
    w.key()
    w.fake_match()
    P.cards(w.data)
    return json.loads(P._file("cards", w.data, more).read_text())


def test_nothing_is_built_before_survey6(world):
    w = world()
    w.all_songs()
    with pytest.raises(SystemExit, match="survey6"):
        H.build(w.data)
    assert not (P._page(w.data) / "index.html").exists()


def test_the_page_holds_every_text_of_the_cards_and_no_hash(world):
    w = world()
    doc = made(w)
    before = {str(p) for p in P._page(w.data).rglob("*")}
    got = H.build(w.data)
    html = (P._page(w.data) / "index.html").read_text()
    assert {str(p) for p in P._page(w.data).rglob("*")} - before == {str(P._page(w.data) / "index.html")}
    page = embedded(html)
    assert got["put_online"] == ["index.html", *(x["file"] for c in doc["cards"] for x in c["clips"])] and len(set(got["put_online"])) == 36
    assert all((P._page(w.data) / f).is_file() for f in got["put_online"]) and not any(n in html for n in H.PRIVATE)
    assert got["cards"] == 7 and got["clips"] == 35 and page["db"] == T.PAGE_DB == "survey8" and page["notes"] == doc["page_notes"]
    assert len(page["cards"]) == len(doc["cards"]) == 7
    for c, was in zip(page["cards"], doc["cards"]):
        assert (c["id"], c["card"], c["title"], c.get("part"), c["db"]) == (was["song_id"], was["card"], was["title"], was.get("part"), was["db"])
        assert c["window"] == was["window"]["text"] and c["seconds"] == 10.0
        assert all(c[k] == was[k] for k in ("note", "monitor", "clips_note", "questions", "checkboxes", "text", "letters"))
        assert [x["id"] for x in c["clips"]] == FIVE and [x["label"] for x in c["clips"]] == [t for _, t in P.CLIPS]
        assert all((P._page(w.data) / x["file"]).exists() and not x["file"].startswith("/") for x in c["clips"])
    assert not re.search(r"[0-9a-f]{40}|sha256|brd-|/Users/|\.mp3", html) and str(w.data) not in html


def test_the_page_does_not_know_which_preset_is_which(world):
    """The same page, to the byte, when every letter holds the other entry."""
    w = world()
    doc = made(w)
    key = T.path_of("key", w.data)
    rec, html = json.loads(key.read_text()), H.page_of(doc)
    for s in rec["songs"].values():
        s["letters"] = s["letters"] and dict(zip("AB", reversed(list(s["letters"].values()))))
    key.write_text(json.dumps(rec))
    assert H.page_of(json.loads(P._file("cards", w.data, False).read_text())) == html
    for c in embedded(html)["cards"]:                                             # one letter's things are the other's but for the letter
        a, b = (json.dumps([x for x in c["clips"] if x["id"] == L]).replace(f"-{L}.", "-.").replace(f'"{L}"', '""').replace(f"preset {L}", "") for L in "AB")
        assert a == b


def test_the_words_of_the_page(world):
    text = said(TEMPLATE)
    assert "Which preset is closer?" in text and "Copy answers" in text
    assert not P.HINTS.search(text.replace("claude:search", "")) and not TONE.search(text)
    assert not re.search(r"made (for|from|of|with)|fitted|based on", text, re.I)
    assert "preset_heard_before_pick" in TEMPLATE and P.PAGE_SAVES == ("preset_heard_before_pick",) and "survey6" not in TEMPLATE


@pytest.mark.parametrize("fault, says", [("schema", "older"), ("clip", "card 2"), ("word", "tell the letters apart"), ("letters", "A and B")])
def test_a_page_that_may_not_be_is_refused(world, fault, says):
    w = world()
    doc = made(w)
    if fault == "clip":
        (P._page(w.data) / doc["cards"][1]["clips"][4]["file"]).write_text("another")
    if fault == "schema":
        doc["schema"] = "tk-cards-1"
    if fault == "word":
        doc["cards"][0]["note"] += " A is the factory one."
    if fault == "letters":
        doc["cards"][0]["letters"] = ["A"]
    P._file("cards", w.data, False).write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match=says):
        H.build(w.data)
    assert not (P._page(w.data) / "index.html").exists()


@pytest.mark.parametrize("name", ["key.json", "beside.json", "match.json", "cards.json", "key-more.json", "match-more.json", "cards-more.json"])
def test_a_file_that_must_stay_here_is_never_named_online(world, name):
    assert name in H.PRIVATE and "named online" in H.online_refusal("a page", ["index.html", name])
    assert "named online" in H.online_refusal(f"see {name}", ["index.html"])
    w = world()
    doc = made(w)
    clip = doc["cards"][0]["clips"][0]
    (P._page(w.data) / name).exists() or (P._page(w.data) / name).write_text("made up")
    clip.update(file=name, sha256=P._sha(P._page(w.data) / name))
    w.mp.setattr(P, "clips_refusal", lambda cards, page: None)                   # the clips' own check aside: this one stands alone
    P._file("cards", w.data, False).write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match="named online"):
        H.build(w.data)
    assert not (P._page(w.data) / "index.html").exists()


@pytest.mark.parametrize("files, says", [
    (["index.html", "clips/a-A.mp4", "index-more.html"], None), (["index.html", "staged/a.xml"], "not a file of the page"),
    (["index.html", "clips/../a.mp4"], "not a file"), (["index.html", "/clips/a.mp4"], "not a file"), (["index.html", "clips/a.mp4", "clips/a.mp4"], "twice")])
def test_only_the_page_and_its_clips_may_go_online(files, says):
    got = H.online_refusal("a page", files)
    assert got is None if says is None else says in got


def test_a_page_is_never_put_over_another(world):
    w = world()
    made(w)
    H.build(w.data)
    path = P._page(w.data) / "index.html"
    was = path.read_text()
    assert H.build(w.data)["page_sha256"] == P._sha(path) and path.read_text() == was   # the same page again is no change
    path.write_text("another page")
    with pytest.raises(SystemExit, match="another"):
        H.build(w.data)
    assert path.read_text() == "another page" and not list(P._page(w.data).glob(".*tmp"))


def test_a_title_cannot_break_the_page(world):
    w = world()
    doc = made(w)
    doc["cards"][0]["title"] = 'A </script><b>"bold"</b> & \u2028 title'
    html = H.page_of(doc)
    assert html.count("</script>") == TEMPLATE.count("</script>") and "\u2028" not in html
    assert embedded(html)["cards"][0]["title"] == doc["cards"][0]["title"]


def test_the_more_cards_have_their_own_page(world):
    w = world()
    doc = made(w)
    doc["cards"] = [{**c, "card": c["card"] + 7} for c in doc["cards"][:4]]
    P._file("cards", w.data, True).write_text(json.dumps(doc))
    w.mp.setattr(P, "_open", lambda data, more: w.entry())
    got = H.build(w.data, more=True)
    html = (P._page(w.data) / "index-more.html").read_text()
    assert got["put_online"][0] == "index-more.html" and len(got["put_online"]) == 21
    assert got["cards"] == 4 and [c["card"] for c in embedded(html)["cards"]] == [8, 9, 10, 11] and not (P._page(w.data) / "index.html").exists()


def test_the_more_cards_wait_for_their_yes(world):
    w = world()
    made(w)
    with pytest.raises(SystemExit, match="more cards follow"):
        H.build(w.data, more=True)


# --- the page's own rules, in node ------------------------------------------------------------------------------------------------------

def node(js):
    if not NODE:
        pytest.skip("no node")
    logic = TEMPLATE.split("// --- the rules", 1)[1].split("\n", 1)[1].split("// --- the page", 1)[0]
    r = subprocess.run([NODE, "-e", logic + "\nconsole.log(JSON.stringify((()=>{" + js + "})()))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_a_tap_answers_and_a_second_one_takes_it_back():
    assert node('return tap({},"closer","A")') == {"closer": "A", "preset_heard_before_pick": False}
    assert node('return tap(tap({},"di","bad"),"di","bad")') == {"di": None}
    assert node('return tap(tap({},"close","very","A"),"close","far","B")') == {"close": {"A": "very", "B": "far"}}
    assert node('return tap(tap({},"close","very","A"),"close","very","A")') == {"close": {"A": None}}
    assert node('const d={closer:"B"};tap(d,"closer","A");return d') == {"closer": "B"}


@pytest.mark.parametrize("js, want", [
    ('return heard({},"A")', True), ('return heard(undefined,"B")', True), ('return tap(heard({},"B"),"closer","tie")', True),
    ('return heard(tap({},"closer","A"),"A")', False), ('return heard(tap(tap({},"closer","A"),"closer","A"),"B")', True),
    *((f'return tap(heard({{}},"{c}"),"closer","A")', False) for c in ("record", "guitar", "di"))])
def test_only_a_preset_heard_before_the_pick_is_noted(js, want):
    assert node(js)["preset_heard_before_pick"] is want


def copy_of(**fields):
    """A card's document from field=(answer, time); close_A is the rating of A."""
    out = {"savedAt": {}}
    for k, (v, t) in fields.items():
        for d, x in ((out, v), (out["savedAt"], t)):
            if k[:6] == "close_":
                d.setdefault("close", {})[k[6:]] = x
            else:
                d[k] = x
    return out


heard_ = lambda v, t: {HEARD: (v, t)}  # noqa: E731
HEARD = P.PAGE_SAVES[0]


@pytest.mark.parametrize("mine, kept, known, want", [
    (None, copy_of(closer=("A", 5)), {}, copy_of(closer=("A", 5))),
    (copy_of(closer=("B", 9)), None, {}, copy_of(closer=("B", 9))),
    (copy_of(closer=("B", 9)), copy_of(closer=("A", 5), di=("bad", 12)), {}, copy_of(closer=("B", 9), di=("bad", 12))),                   # the later answer, not the later card
    (copy_of(closer=("A", 1), note=("new", 9)), copy_of(closer=("B", 5)), {}, copy_of(closer=("B", 5), note=("new", 9))),                # fault 2: an old pick here
    (copy_of(close_A=("very", 9)), copy_of(close_A=("far", 5), close_B=("some", 6)), {}, copy_of(close_A=("very", 9), close_B=("some", 6))),
    (copy_of(closer=("B", 5)), copy_of(closer=("A", 5)), {}, copy_of(closer=("A", 5))),                                                   # no telling: what is stored
    (copy_of(closer=(None, 9)), copy_of(closer=("A", 5)), {"closer": 5}, copy_of(closer=(None, 9))),                                      # taken back
    (copy_of(closer=(None, 9)), copy_of(closer=("A", 5)), {}, copy_of(closer=("A", 5))),                                                  # a tap undone before the store came
    (copy_of(closer=(None, 9)), copy_of(closer=("A", 7)), {"closer": 5}, copy_of(closer=("A", 7))),                                       # one that this browser never saw
    (copy_of(closer=(None, 9)), None, {}, {"savedAt": {}}),
    (copy_of(**heard_(True, 9)), copy_of(closer=("A", 5), **heard_(False, 5)), {}, copy_of(closer=("A", 5), **heard_(False, 5))),         # the pick was already there
    (copy_of(**heard_(True, 9)), copy_of(closer=("A", 5)), {}, copy_of(closer=("A", 5), **heard_(False, 5))),
    (copy_of(**heard_(True, 3)), copy_of(closer=("A", 5), **heard_(False, 5)), {}, copy_of(closer=("A", 5), **heard_(True, 6))),          # heard here first
    (copy_of(closer=("B", 5), **heard_(False, 5)), copy_of(**heard_(True, 3)), {}, copy_of(closer=("B", 5), **heard_(True, 3))),          # heard there first
    (copy_of(**heard_(True, 9)), copy_of(closer=(None, 7), **heard_(False, 5)), {}, copy_of(closer=(None, 7), **heard_(True, 9))),        # that pick was taken back
    (copy_of(**heard_(True, 9)), copy_of(di=("good", 5)), {}, copy_of(di=("good", 5), **heard_(True, 9)))])
def test_two_copies_of_a_cards_answers(mine, kept, known, want):
    a, b = (json.dumps(x) if x else "undefined" for x in (mine, kept))
    assert node(f"const m=merge({a},{b},{json.dumps(known)});return merge(m,m)") == want                              # the same again changes nothing


def test_one_time_for_a_card_counts_for_each_of_its_answers():
    assert node('return merge({closer:"A",savedAt:1},{closer:"B",di:"bad",savedAt:5},{})') == copy_of(closer=("B", 5), di=("bad", 5))
    assert node('return merge({closer:"A",di:"good"},{closer:"B",savedAt:5},{})') == copy_of(closer=("B", 5), di=("good", 0))


def test_only_what_changed_gets_a_new_time_and_a_later_one():
    was = copy_of(closer=("A", 5), note=("x", 50))
    js = f"const d={json.dumps(was)};"
    assert node(js + 'return stamp(d,put(d,"note","y"),9)') == copy_of(closer=("A", 5), note=("y", 51))                # later than what it replaces, by any clock
    assert node(js + 'return stamp(d,tap(d,"close","very","A"),9)') == copy_of(closer=("A", 5), note=("x", 50), close_A=("very", 9))
    assert node(js + 'return stamp(d,put(d,"note","x"),9)===d&&stamp(d,d,9)===d') is True


# --- the page's whole script, in node: a made-up document, browser copy and answers store; its clock runs 20 times as fast -----------------

WORLD = """
const SPEED=20,sleep=ms=>new Promise(r=>setTimeout(r,ms/SPEED)),copy=x=>JSON.parse(JSON.stringify(x)),PAGE=@@PAGE@@;
const disk={},db={},m={failGet:0,failSet:0,hangSet:0,cached:0},local={getItem:k=>k in disk?disk[k]:null,setItem:(k,v)=>{disk[k]=String(v)}};
const api={doc:p=>({set:async v=>{const x=copy(v);await sleep(20);if(m.hangSet>0){m.hangSet--;return new Promise(()=>{})}if(m.failSet>0){m.failSet--;throw new Error("set")}db[p]=x}}),
 collection:k=>({get:async()=>{await sleep(20);if(m.failGet>0){m.failGet--;throw new Error("get")}if(m.cached>0){m.cached--;return {metadata:{fromCache:true},docs:[]}}return {docs:Object.keys(db).map(p=>({id:p.split("/")[1],exists:true,data:()=>copy(db[p])}))}}})};
const TIMED=/savedAt:whole/.test(SCRIPT),other=(i,v,t=Date.now())=>{const p="survey8/"+PAGE.cards[i].id,w=db[p]||{};
 db[p]={...w,...v,savedAt:TIMED?{...w.savedAt,...Object.fromEntries(Object.keys(v).map(k=>[k,t]))}:t}};
const doc=i=>{const d=db["survey8/"+PAGE.cards[i].id];if(!d)return null;const {savedAt,...a}=d;return a};
function load(wait=30){const on={},els={},el=()=>({style:{},dataset:{},addEventListener(){},querySelectorAll:()=>[]});
 const document={getElementById:k=>els[k]=els[k]||el(),querySelector:()=>null,querySelectorAll:()=>[],addEventListener:(k,f)=>{(on[k]=on[k]||[]).push(f)}};
 const window={claude:{use:async()=>{await sleep(wait);return api}},addEventListener(){}};
 new Function("document","window","localStorage","setTimeout",SCRIPT)(document,window,local,(f,ms)=>setTimeout(f,ms/SPEED));
 const card=i=>({dataset:{doc:PAGE.cards[i].id}}),fire=(k,target)=>on[k].forEach(f=>f({target}));
 return {line:()=>els.status.textContent,warned:()=>els.warn.hidden===false,
  tap:(i,k,v,l)=>{const b={dataset:{v},parentElement:{dataset:{k,l}}};b.closest=q=>q===".seg button"?b:q==="[data-doc]"?card(i):null;fire("click",b)},
  write:(i,value)=>fire("input",{tagName:"TEXTAREA",value,dataset:{k:"note"},closest:()=>card(i)})}}
"""


def whole_page(steps, template=None):
    """`steps` beside the page's whole script, as it stands in the template. -> what they return."""
    if not NODE:
        pytest.skip("no node")
    page = {"db": T.PAGE_DB, "notes": [], "cards": [{**P.card_of(i + 1, f"madeup{i}", f"Song {i}", None, {"text": ""}, []), "id": f"madeup{i}"} for i in range(7)]}
    script = (template or TEMPLATE).split("<script>", 1)[1].split("</script>")[0]
    js = f"const SCRIPT={json.dumps(script.replace(H.PLACE, json.dumps(page)))};" + WORLD.replace("@@PAGE@@", json.dumps(page))
    js += "(async()=>{" + steps + "})().then(x=>{console.log(JSON.stringify(x));process.exit(0)},e=>{console.error(e);process.exit(1)})"
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


PICK = {HEARD: False}


def test_an_answer_here_keeps_another_browsers_pick():                            # fault 1
    got = whole_page('const p=load();await sleep(400);other(3,{closer:"B",note:"from the phone",preset_heard_before_pick:false});p.tap(3,"di","good");'
                     'await sleep(1500);return [doc(3),p.line()]')
    assert got == [{"closer": "B", "note": "from the phone", "di": "good", **PICK}, "Saved"]


def test_an_old_copy_here_does_not_beat_a_later_pick():                           # fault 2
    got = whole_page('disk.survey8=JSON.stringify({madeup3:{closer:"A",preset_heard_before_pick:false,savedAt:1000}});other(3,{closer:"B",preset_heard_before_pick:false});'
                     'const p=load(1500);await sleep(200);p.write(3,"early");await sleep(3000);return [doc(3),p.line()]')
    assert got == [{"closer": "B", "note": "early", **PICK}, "Saved"]


def test_a_save_without_an_answer_holds_nothing_up():                             # fault 3
    got = whole_page('m.hangSet=1;const p=load();await sleep(400);p.tap(3,"closer","A");await sleep(1500);p.tap(4,"closer","B");p.tap(5,"closer","tie");await sleep(1500);'
                     'const soon=[doc(4),doc(5)];await sleep(13000);return [soon,doc(3),p.line(),p.warned()]')
    assert got == [[{"closer": "B", **PICK}, {"closer": "tie", **PICK}], {"closer": "A", **PICK}, "Saved", False]


def test_a_store_that_never_answers_is_said():
    assert whole_page('m.hangSet=99;const p=load();await sleep(400);p.tap(3,"closer","A");await sleep(1500);const a=p.line();await sleep(10500);return [a,p.line(),p.warned()]') == [
        "Saving…", "Not saved yet: kept in this browser", True]


def test_a_first_read_that_fails_is_tried_again_without_a_reload():
    got = whole_page('m.failGet=1;other(0,{closer:"B"});const p=load();await sleep(500);const a=[p.line(),p.warned()];p.tap(3,"closer","A");await sleep(4000);return [a,doc(3),doc(0),p.line(),p.warned()]')
    assert got == [["Not saved yet: kept in this browser", True], {"closer": "A", **PICK}, {"closer": "B"}, "Saved", False]


def test_a_read_from_the_browsers_cache_is_no_read_of_the_store():
    """Such a read may be empty: a save made on it wiped another browser's pick."""
    got = whole_page('const p=load();await sleep(400);other(3,{closer:"B",preset_heard_before_pick:false});m.cached=1;p.tap(3,"di","good");await sleep(1500);'
                     'const a=[doc(3),p.line(),p.warned()];await sleep(3000);return [a,doc(3),p.line(),p.warned()]')
    assert got == [[{"closer": "B", **PICK}, "Not saved yet: kept in this browser", True], {"closer": "B", "di": "good", **PICK}, "Saved", False]


def test_a_store_read_only_from_the_cache_is_said():
    got = whole_page('m.cached=1e9;const p=load();await sleep(400);p.tap(3,"closer","A");await sleep(20000);'
                     'return [doc(3),p.line(),p.warned(),JSON.parse(disk.survey8).madeup3.closer]')
    assert got == [None, "Not saved yet: kept in this browser", True, "A"]


def test_saved_is_said_only_when_the_store_has_it():
    got = whole_page('m.failGet=1;m.failSet=2;const p=load(600);let early=0;await sleep(50);p.tap(3,"closer","A");'
                     'for(let i=0;i<3000&&p.line()!=="Saved";i++){await sleep(20);if(/^Saved/.test(p.line())&&!doc(3))early++}return [early,p.line(),doc(3)]')
    assert got == [0, "Saved", {"closer": "A", **PICK}]


def test_what_the_page_saves_is_what_the_read_takes(world):
    """Seven cards answered by the page's own rules, copied out as it copies them, read by `P.page_read`."""
    w = world()
    key = w.key()
    tags = key["order"]
    js = f"const st={{}},ids={json.dumps(tags)};" + """
    ids.forEach((t,i)=>{let d={};if(i<2)d=heard(d,"A");d=heard(d,"di");
      d=tap(d,"closer",i<5?"A":"tie");d=tap(d,"close","very","A");d=tap(d,"close","some","B");d=tap(d,"enough",i%2?"yes":"no");d=tap(d,"di",["good","usable","bad"][i%3]);
      if(i===6)d=put(d,"controls_seen",true);d=put(d,"note","a note");st[t]=merge(stamp({},d,1),undefined,{});});
    return exported(st)"""
    doc = node(js)
    assert set(doc) == {"answers"} and all(set(a) <= set(T.PAGE_ANSWER) for a in doc["answers"].values())
    got = P.page_read(key, doc["answers"])
    assert got["cards"] == got["answered"] == 7 and got["share"]["ties"] == 2
    b = got["beside"]
    assert b["heard_before_pick"] == 2 and b["picked_first"]["cards"] == 5 and b["di"] == {"good": 3, "usable": 2, "bad": 2}
    assert b["ticked"]["controls_seen"] == 1 and b["enough"]["yes"] == 3 and b["ratings"]["gap"]["cards"] == 7


def test_the_builder_deletes_and_moves_nothing():
    src = pathlib.Path(H.__file__).read_text()
    assert "shutil" not in src and not re.search(r"os\.(replace|rename|remove|unlink)|\.(rename|rmdir|write_text|write_bytes)\(", src.replace("tmp.write_text(", ""))
    assert src.count(".unlink(") == 1 and "tmp.unlink()" in src
