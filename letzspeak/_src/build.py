"""Rebuild letzspeak/index.html (trainer) and letzspeak/record/index.html (recorder).
Run from anywhere:  python3 letzspeak/_src/build.py
Edit vocab in deck.py (never change an existing id), UI in body.html / rec_body.html."""
import json, os, sys
SRC = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC); import deck as D
GOATCOUNTER = "djkfhsdihfeh"  # your GoatCounter site code, e.g. "letzspeak" → https://letzspeak.goatcounter.com (trainer only, not the recorder)
rd = lambda f: open(os.path.join(SRC, f), encoding="utf8").read()
deck = D.deck(); mods = {str(k): list(v) for k, v in D.MODULES.items()}
# ---- progress-safety guard: published.json is an append-only registry of everything students may have progress on
reg_p = os.path.join(SRC, "published.json")
reg = json.load(open(reg_p, encoding="utf8")) if os.path.exists(reg_p) else {"ids": {}, "modules": 0}
man_p = os.path.join(ROOT, "audio", "manifest.json")
man = json.load(open(man_p, encoding="utf8")) if os.path.exists(man_p) else {}
_lbs = {c["id"]: c["lb"] for c in deck}
_has = {i for i, v in man.items() if os.path.exists(os.path.join(ROOT, "audio", i + ".mp3")) and _lbs.get(i) == v["lb"]}
pending = set(getattr(D, "PENDING", set())) - _has  # new words stay out of the trainer until their audio is in
rec_deck = deck; deck = [c for c in deck if c["id"] not in pending]
cur_ids = {c["id"]: c["m"] for c in deck}
retired = getattr(D, "RETIRED", set())
missing = [i for i in reg["ids"] if i not in cur_ids and i not in retired]
nums = sorted(int(k) for k in mods)
errs = []
if missing: errs.append(f"published ids missing from deck.py (renamed? restore the old id, or add to RETIRED): {missing}")
if nums != list(range(1, len(nums) + 1)): errs.append(f"modules must be numbered 1..N without gaps: {nums}")
if len(nums) < reg["modules"]: errs.append(f"module count dropped from {reg['modules']} to {len(nums)} — only append modules")
if "letzspeak-vocab-v1" not in rd("body.html"): errs.append("storage KEY in body.html changed — this would reset every student")
if errs: sys.exit("BUILD REFUSED (would break student progress):\n - " + "\n - ".join(errs))
moved = {i: (reg["ids"][i], m) for i, m in cur_ids.items() if i in reg["ids"] and reg["ids"][i] != m}
if moved: print(f"note: words moved between modules (progress kept): {moved}")
reg["ids"].update(cur_ids); live_mods = {c["m"] for c in deck}
mods_live = {k: v for k, v in mods.items() if int(k) in live_mods}  # modules whose words are all still pending stay hidden from the trainer
reg["modules"] = max(reg["modules"], len(mods_live))
json.dump(reg, open(reg_p, "w", encoding="utf8"), ensure_ascii=False, indent=0, sort_keys=True)
live = {i: v["lb"] for i, v in man.items() if os.path.exists(os.path.join(ROOT, "audio", i + ".mp3"))}
live_t = {i: man[i].get("t") or 0 for i in live}
cur = {c["id"]: c["lb"] for c in rec_deck}
audio = {i: 1 for i, lb in live.items() if cur.get(i) == lb}
stale = sorted(i for i, lb in live.items() if i in cur and cur[i] != lb)
head = rd("head.html").replace("<title>Margots Kaarten</title>", '<title>Lëtz Speak Vocab</title>\n<meta name="description" content="Lëtzebuergesch fir Ufänker · luxembourgeois pour débutants · Luxembourgish for beginners">\n<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 3 3%22%3E%3Crect width=%223%22 height=%221%22 fill=%22%23C8323A%22/%3E%3Crect y=%221%22 width=%223%22 height=%221%22 fill=%22%23fff%22/%3E%3Crect y=%222%22 width=%223%22 height=%221%22 fill=%22%234AA3DF%22/%3E%3C/svg%3E">')
J = lambda o: json.dumps(o, ensure_ascii=False)
def sub(t): return t.replace("__MODULES__", J(mods_live)).replace("__DECK__", J(deck)).replace("__AUDIO__", J(audio))
gc = (f'\n<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>\n' if GOATCOUNTER else "")
open(os.path.join(ROOT, "index.html"), "w", encoding="utf8").write(head + sub(rd("body.html")) + gc)
open(os.path.join(ROOT, "record", "index.html"), "w", encoding="utf8").write(head.replace("<title>Lëtz Speak Vocab</title>", "<title>Lëtz Speak · Recorder</title>") + rd("rec_body.html").replace("__MODULES__", J(mods)).replace("__DECK__", J(rec_deck)).replace("__AUDIO_T__", J(live_t)).replace("__AUDIO__", J(live)))
print(f"built: {len(deck)} items live, {len(pending)} pending (recorder only), {len(audio)} with audio, {len(deck)-len(audio)} without" + (f", STALE (spelling changed, re-record): {stale}" if stale else ""))
