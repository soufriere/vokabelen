"""Build Margot's trainer and Jim's recorder.   python3 -I margot-speak/_src/build.py [--bundle DIR]

Deck = every Lëtz Speak word (same ids, same clips) + words.txt (Margot's sessions).
Clips: margot-speak/audio/ first, else ../letzspeak/audio/ — only while the recorded spelling matches.
--bundle DIR writes a self-contained copy (both folders' pages and clips) that works outside the repo."""
import json, os, re, shutil, sys

sys.dont_write_bytecode = True
SRC = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SRC); REPO = os.path.dirname(ROOT)
LS = os.path.join(REPO, "letzspeak")
sys.path.insert(0, os.path.join(LS, "_src")); import deck as BASE

rd = lambda *p: open(os.path.join(*p), encoding="utf8").read()
GROUPS = {"num": "Zuelen · les nombres", "s10": "Séance 10 · Akafen", "s9": "Séance 9 · Doheem",
          "s8": "Séance 8 · Beim Dokter", "s7": "Séance 7 · d'Auer", "s6": "Séance 6 · Verben",
          "s5": "Séance 5 · Am Café", "s4": "Séance 4 · Maart an Telefon", "s3": "Séance 3 · Um Büro",
          "s2": "Séance 2 · Eng Woch", "s1": "Séance 1 · Premiers mots", "s0": "Histoire · D'Kou",
          "base": "Lëtz Speak · les bases"}


def load_deck():
    deck = []
    for c in BASE.deck():
        num = c["m"] == 5
        deck.append({"id": c["id"], "lb": c["lb"], "fr": c["fr"], "note": c["note"], "cat": "num" if num else "base"})
    seen = {c["id"] for c in deck}
    for n, line in enumerate(rd(SRC, "words.txt").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        p += [""] * (5 - len(p))
        assert len(p) == 5 and p[1] and p[2], f"words.txt line {n}: bad line"
        assert re.fullmatch(r"[a-z0-9-]+", p[0]), f"words.txt line {n}: bad id {p[0]!r}"
        assert p[0] not in seen, f"words.txt line {n}: duplicate id {p[0]!r}"
        assert p[3] in GROUPS, f"words.txt line {n}: unknown category {p[3]!r}"
        seen.add(p[0])
        deck.append({"id": p[0], "lb": p[1], "fr": p[2], "note": p[4], "cat": p[3]})
    return apply_kinds(deck)


def apply_kinds(deck):
    """kinds.txt: drop redundant cards; mark sentences ("p": 1, multiple choice only)."""
    kinds = {"learn": set(), "quiz": set(), "drop": set()}
    for line in rd(SRC, "kinds.txt").splitlines():
        if line.strip() and not line.startswith("#"):
            k, ids = line.split(":", 1)
            kinds[k.strip()].update(ids.split())
    unknown = set().union(*kinds.values()) - {c["id"] for c in deck}
    assert not unknown, f"kinds.txt: unknown ids {sorted(unknown)}"
    out = []
    for c in deck:
        if c["id"] in kinds["drop"]:
            continue
        words = re.sub(r"^(de |den |d'|e |eng |en |dat )", "", c["lb"], flags=re.I).split()
        if c["id"] in kinds["quiz"] or (len(words) > 1 and c["id"] not in kinds["learn"] and not c["lb"].endswith("hallwer …")):
            c["p"] = 1
        out.append(c)
    return out


def clips(deck):
    """id -> (path relative to the repo root, import time)"""
    out = {}
    cur = {c["id"]: c["lb"] for c in deck}
    for folder in (LS, ROOT):                       # later wins: Margot's own recordings override
        mp = os.path.join(folder, "audio", "manifest.json")
        man = json.load(open(mp, encoding="utf8")) if os.path.exists(mp) else {}
        for i, v in man.items():
            if cur.get(i) == v["lb"] and os.path.exists(os.path.join(folder, "audio", i + ".mp3")):
                out[i] = (f"{os.path.basename(folder)}/audio/{i}.mp3", v.get("t") or 0)
    return out


def head(title):
    h = rd(LS, "_src", "head.html")
    assert "<title>Margots Kaarten</title>" in h
    icon = ("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 3 3%22%3E%3Crect width=%223%22 height=%221%22 fill=%22%23C8323A%22/%3E"
            "%3Crect y=%221%22 width=%223%22 height=%221%22 fill=%22%23fff%22/%3E%3Crect y=%222%22 width=%223%22 height=%221%22 fill=%22%234AA3DF%22/%3E%3C/svg%3E")
    return h.replace("<title>Margots Kaarten</title>", f'<title>{title}</title>\n<meta name="robots" content="noindex,nofollow">\n<link rel="icon" href="{icon}">')


def build():
    deck = load_deck(); au = clips(deck)
    J = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    # trainer (margot-speak/index.html): clip URLs relative to this folder
    rel = {i: (p.split("/", 1)[1] if p.startswith(os.path.basename(ROOT) + "/") else "../" + p) for i, (p, _) in au.items()}
    page = head("Lëtz Speak · Margot") + rd(SRC, "body.html").replace("__DECK__", J(deck)).replace("__AUDIO__", J(rel))
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf8").write(page)
    # recorder (margot-speak/record/index.html): Lëtz Speak's recorder, grouped numbers -> newest sessions -> basics
    order = list(GROUPS) + ["phrases"]            # sentences come last: recording them is optional
    mods = {str(n): [GROUPS.get(g, "Phrases (optional)")] for n, g in enumerate(order, 1)}
    rdeck = sorted(({"id": c["id"], "lb": c["lb"], "fr": c["fr"], "en": "", "note": c["note"], "m": order.index("phrases" if c.get("p") else c["cat"]) + 1} for c in deck), key=lambda c: c["m"])
    live = {i: next(c["lb"] for c in deck if c["id"] == i) for i in au}
    liveurl = {i: ("../" + u) for i, u in rel.items()}
    rec = rd(LS, "_src", "rec_body.html")
    swaps = [("Lëtz Speak · Recorder", "Margot · Enregistreur"),
             ("letzspeak-rec", "margot-speak-rec"),
             ('"letzspeak-audio-"', '"margot-audio-"'),
             ('\'<span class="pill l">M\'+c.m+\' · \'', '\'<span class="pill l">\''),
             ("esc(c.fr)+' · '+esc(c.en)", "esc(c.fr)"),
             ("'<section><h3>Module '+m+' · '+esc", "'<section><h3>'+esc"),
             ('new Audio("../audio/"+id+".mp3")', "new Audio(LIVE_URL[id])"),
             ("var LIVE_T = __AUDIO_T__;", "var LIVE_T = __AUDIO_T__;\nvar LIVE_URL = __AUDIO_URL__;"),
             # Jim, 2026-11-25: "Next" starts recording the next word straight away
             ("next:function(){ if(recording) stop(); nextTodo(); }", "next:keepNext"),
             ('e.preventDefault(); if(recording) stop(); nextTodo(); }', 'e.preventDefault(); if(!e.repeat) keepNext(); }'),
             ("function toggle(){ recording?stop():start(); }",
              "function toggle(){ recording?stop():start(); }\n"
              "function keepNext(){ if(starting) return; var was=DECK[idx].id; if(recording) stop(); nextTodo(); var c=DECK[idx]; if(c.id!==was && !done(c)) start(); }"),
             # each take keeps its own audio chunks, so a new take cannot wipe the one still being saved
             ("chunks=[]; var item=DECK[idx];", "var chunks=[], t0=performance.now(); var item=DECK[idx]; if(au) au.pause();"),
             # a take under half a second is an accidental double tap: keep nothing
             ('var rec=mr; rec.onstop=function(){ ', 'var rec=mr; rec.onstop=function(){ if(performance.now()-t0<500){ render(); return; } '),
             ("var stream=null, mr=null, chunks=[],", "var starting=false, stream=null, mr=null,"),
             ("  getMic().then(function(s){\n", "  if(starting||recording) return; starting=true;\n  getMic().then(function(s){\n    starting=false;\n"),
             ('function(e){ $("st").textContent="Microphone blocked: "', 'function(e){ starting=false; $("st").textContent="Microphone blocked: "'),
             ('else $("st").textContent="Saved “"+item.lb+"”."; };', 'else if(!recording) $("st").textContent="Saved “"+item.lb+"”."; };'),
             # the click or key press itself must not count as speech
             ("if(p>0.06){ heard=true;", "if(p>0.06 && now-startT>300){ heard=true;")]
    for a, b in swaps:
        assert a in rec, f"Lëtz Speak recorder changed, cannot patch: {a!r}"
        rec = rec.replace(a, b)
    rec = (rec.replace("__MODULES__", J(mods)).replace("__DECK__", J(rdeck)).replace("__AUDIO_T__", J({i: t for i, (_, t) in au.items()}))
              .replace("__AUDIO_URL__", J(liveurl)).replace("__AUDIO__", J(live)))
    os.makedirs(os.path.join(ROOT, "record"), exist_ok=True)
    open(os.path.join(ROOT, "record", "index.html"), "w", encoding="utf8").write(head("Margot · Enregistreur") + rec)
    words = [c for c in deck if not c.get("p")]
    print(f"built: {len(words)} words ({sum(c['cat'] in ('num', 'base') for c in words)} core), {len(deck) - len(words)} sentences; "
          f"still to record: {sum(c['id'] not in au for c in words)} words, {sum(c['id'] not in au for c in deck if c.get('p'))} sentences")
    return au


if __name__ == "__main__":
    au = build()
    if "--bundle" in sys.argv:
        dest = os.path.abspath(sys.argv[sys.argv.index("--bundle") + 1])
        name = os.path.basename(ROOT)
        os.makedirs(os.path.join(dest, name, "record"), exist_ok=True)
        for f in ("index.html", "record/index.html"):
            shutil.copy2(os.path.join(ROOT, f), os.path.join(dest, name, f))
        for p, _ in au.values():
            os.makedirs(os.path.join(dest, os.path.dirname(p)), exist_ok=True)
            shutil.copy2(os.path.join(REPO, p), os.path.join(dest, p))
        print("bundle:", dest)
