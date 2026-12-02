# Margot — Lëtz Speak trainer (FR ↔ LB), sources

- Deck = all Lëtz Speak words (`../../letzspeak/_src/deck.py`, shared ids and clips) + `words.txt` (her sessions).
- `body.html` — trainer (one module; cards + multiple choice 2:1; ~10 min sittings; streak and score charts).
- Goal (Jim, 2026-11-25): 80% of the core words (cat `base` + `num`) acquired. Core is introduced first; core review gaps never exceed 7 days; bonus words (session cats) unlock when the goal is reached.
- `build.py` — writes `../index.html` and `../record/index.html` (Lëtz Speak recorder, patched). `--bundle DIR` for a standalone copy.
- `process_audio.py <zip>` — imports a recorder export into `../audio/`, then rebuilds.

Rules: never change or reuse an id (progress and audio are keyed by it); never change the storage key `margot-speak-v1`.
New session: append lines to `words.txt`, spellcheck (`01 work/_Tools/tutoring/lbspell.py`), Jim signs off, rebuild, record.
Conjugation tables and pronunciation rules from the old Kaarten deck are deliberately left out.
`kinds.txt` (Jim, 2026-11-25: learn single words): sentences are multiple choice only; redundant variations are dropped.
