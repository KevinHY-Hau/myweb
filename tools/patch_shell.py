#!/usr/bin/env python3
"""Add "2 players, online" to chapter pages that use the shared Shell (chapters 22, 23, 24 ...).

    python3 patch_shell.py path/to/games            (every chap*/index.html that has the Shell)
    python3 patch_shell.py path/to/games --dry      (only says what it would do)

Per page it (1) adds a few hook lines to the Shell, (2) loads ../qrcode.js and ../online.js before the game script, and
(3) fixes the footer "Home" link (../index.html -> ../../index.html) if it still points at the games list.
Safe to run twice ("already patched"). A page that does not match exactly is left untouched and reported.
"""
import sys, pathlib
args = [a for a in sys.argv[1:] if not a.startswith('--')]; dry = '--dry' in sys.argv
if len(args) != 1: sys.exit(__doc__)
root = pathlib.Path(args[0]); changed = 0

EDITS = [   # (old, new)  each must match exactly once
 ("const isAI = p => st.mode === 'ai' && p !== sh.human;", "const isAI = p => st.mode === 'ai' && !sh.net && p !== sh.human;"),
 ("function saveGame() { st.game =", "function saveGame() { if (sh.net) return; st.game ="),
 ("const sh = { st, S, A, O, E, state: null,", "const sh = { st, S, A, O, E, cfg, net: null, state: null,"),
 ("sh.newGame = function () {\n    sh.token++;", "sh.newGame = function () {\n    if (sh.net) { sh.net.again(); return; }\n    sh.token++;"),
 ("  sh.humanMove = function (m) {",
  "  /* hooks used by online.js (2 players, online) */\n  sh.reset = function (side, moves) { sh.token++; sh.busy = false; sh.hintMove = null; O.hideAll(); sh.human = side; sh.moves = moves.slice(); rebuild(); sh.lastInfo = { fresh: true }; cfg.onState(sh, sh.lastInfo); after(); };\n  sh.doMove = (m, byHuman) => doMove(m, byHuman); sh.after = () => after();\n  sh.humanMove = function (m) {"),
 ("    if (!E.legal(s).some(x => x === m)) return false; doMove(m, true); return true;",
  "    if (sh.net && s.turn !== sh.human) return false;\n    if (!E.legal(s).some(x => x === m)) return false; if (sh.net) { sh.net.send(m); return true; } doMove(m, true); return true;"),
 ("    else { KIT.setText($('msg'), cfg.status(sh, s)); }", "    else if (sh.net) sh.net.status();\n    else { KIT.setText($('msg'), cfg.status(sh, s)); }"),
 ("  function finish() {\n    const s = sh.state; sh.busy = false; st.game = null; let h, p;", "  function finish() {\n    if (sh.net) { sh.net.finish(); return; }\n    const s = sh.state; sh.busy = false; st.game = null; let h, p;"),
 ("const v = cfg.stats(sh, sh.state), r = rec();", "const v = cfg.stats(sh, sh.state).map(x => sh.net && x === 'Computer' ? 'Friend' : x), r = rec();"),
 ("KIT.setText(rr, st.mode === 'ai' ?", "KIT.setText(rr, sh.net ? sh.net.line() : st.mode === 'ai' ?"),
 ("$('bUndo').disabled = !sh.moves.length ||", "$('bUndo').disabled = !!sh.net || !sh.moves.length ||"),
 ("sh.undo = function () {\n    if (!sh.moves.length) return;", "sh.undo = function () {\n    if (sh.net || !sh.moves.length) return;"),
 ("sh.hint = function () {\n    const s = sh.state; if (!s || s.over", "sh.hint = function () {\n    if (sh.net) return;\n    const s = sh.state; if (!s || s.over"),
 ("    let h = grp('mode', 'Play', [['ai', '🤖 vs Computer'], ['two', '👥 2 players']], st.mode);\n    if (st.mode === 'ai') h += grp('level'",
  "    const onl = !!(window.Online && Online.active());\n    let h = grp('mode', 'Play', [['ai', '🤖 vs Computer'], ['two', '👥 2 players, same device'], ['net', '🌐 2 players, online']], onl ? 'net' : st.mode);\n    if (st.mode === 'ai' && !onl) h += grp('level'"),
 ("    for (const d of cfg.optionDefs || []) h += grp(", "    if (!sh.net) for (const d of cfg.optionDefs || []) h += grp("),
 ("    $('setup').innerHTML = h;\n", "    $('setup').innerHTML = h; if (window.Online) Online.refresh();\n"),
 ("    set: b => { const k = b.dataset.k, v = b.dataset.v;\n", "    set: b => { const k = b.dataset.k, v = b.dataset.v; if (sh.net && k !== 'mode') return;\n"),
 ("else if (k === 'mode') { st.mode = v; S.save(); renderSetup(); sh.newGame(); }", "else if (k === 'mode') { if (v === 'net') { if (window.Online) Online.open(); return; } if (window.Online) Online.leave(); st.mode = v; S.save(); renderSetup(); sh.newGame(); }"),
 ("sh.start = function () { renderSetup(); if (!sh.resume()) sh.newGame(); };", "sh.start = function () { renderSetup(); if (!sh.resume()) sh.newGame(); if (window.Online) Online.install(sh); };"),
]
SCRIPTS = '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n'

for f in sorted(root.glob('chap*/index.html')):
    t = f.read_text(encoding='utf8')
    if 'function Shell(cfg)' not in t: continue
    if 'online.js' in t: print('already patched:', f); continue
    new = t; bad = None
    for old, rep in EDITS:
        if new.count(old) != 1: bad = old[:70].replace('\n', ' '); break
        new = new.replace(old, rep)
    if bad: print('NOT patched (this page differs here): %s\n    %s' % (f, bad)); continue
    # put the two script tags right before the <script> that holds the Shell
    k = new.rfind('<script>', 0, new.index('function Shell(cfg)'))
    new = new[:k] + SCRIPTS + new[k:]
    new = new.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>') if '<a href="../../index.html">Home</a>' not in new else new
    if not dry: f.write_text(new, encoding='utf8')
    changed += 1; print(('would patch' if dry else 'patched') + ':', f)
print(changed, 'page(s) %s' % ('would change' if dry else 'changed'))
