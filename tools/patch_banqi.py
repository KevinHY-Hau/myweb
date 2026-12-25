#!/usr/bin/env python3
"""Banqi (chapter 39) needs two small changes to work with the shared play page and the table limit.

    python3 patch_banqi.py path/to/games/chap39/index.html [--dry]

1. when the site is at its table limit, show "All tables are busy" (the server now answers 503)
2. open the page as  chap39/?online=new  (the play page's "Play online" button) and it creates a table straight away
Safe to run twice.
"""
import sys, pathlib
args = [a for a in sys.argv[1:] if not a.startswith('--')]; dry = '--dry' in sys.argv
if len(args) != 1: sys.exit(__doc__)
f = pathlib.Path(args[0]); t = f.read_text(encoding='utf8')
if 'All tables are busy' in t: sys.exit('already patched: ' + str(f))
E = [("if (!j.room) throw 0; netStart(j.room, true); }",
      "if (r.status === 503) { pane = 'dead'; paneMsg = 'All tables are busy right now. Please try again in a few minutes.'; bars(); return; } if (!j.room) throw 0; netStart(j.room, true); }"),
     ("if (jr && /^[0-9a-f]{64}$/.test(jr)) netStart(jr, false); }",
      "if (jr && /^[0-9a-f]{64}$/.test(jr)) netStart(jr, false); else if (new URLSearchParams(location.search).get('online') === 'new') { try { history.replaceState(null, '', location.pathname); } catch (e) {} pane = 'setup'; netCreate(); } }")]
for old, new in E:
    if t.count(old) != 1: sys.exit('NOT patched, this page differs here: ' + old[:60])
    t = t.replace(old, new)
if not dry: f.write_text(t, encoding='utf8')
print(('would patch: ' if dry else 'patched: ') + str(f))
