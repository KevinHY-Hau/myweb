#!/usr/bin/env python3
"""Adds "2 players, online" to chap41 (Go). usage: python3 tools/patch_go.py <games folder> [--dry]   (safe to run twice)
   Online Go has no "mark the dead stones" step: after two passes the server counts area (Tromp-Taylor style, every stone left on the board
   counts as alive) plus komi. Players capture dead stones before they pass. A move on the wire: 0 = pass, else 1 + y*n + x."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap41', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
OPP_OLD = "[['cpu', '🤖 vs computer'], ['two', '👥 2 players']].map(([k, t]) => '<button class=\"btn sm' + (st.opp === k ? ' on' : '')"
OPP_NEW = "[['cpu', '🤖 vs computer'], ['two', '👥 2 players, same device'], ['net', '🌐 2 players, online']].map(([k, t]) => '<button class=\"btn sm' + ((sh.net ? 'net' : st.opp) === k ? ' on' : '')"
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap41: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server keeps the moves and checks them) ---------- */
const wire = p => (p < 0 ? 0 : 1 + goXY(S, p)[1] * n + goXY(S, p)[0]);
function sendMove(p) { cursor = -1; showBars(); sh.net.send(wire(p)); }                  // the move is played when the server echoes it back
function applyQuiet(i) { const p = i === 0 ? -1 : goPt(S, (i - 1) % n, Math.floor((i - 1) / n)); let T; if (p < 0) { T = goClone(S); goPlay(T, -1, T.turn); } else T = goTry(S, p, S.turn, seen); if (!T) return false; S = T; seen.add(goKey(S)); keys.push(goKey(S)); marker = p; return true; }
Object.assign(sh, {
  cfg: { title: 'Go', optionDefs: [{ id: 'size', label: 'Board', options: [[5, '5×5'], [7, '7×7'], [9, '9×9'], [13, '13×13'], [19, '19×19']] }, { id: 'handicap', label: 'Handicap (9×9 and bigger)', options: [[0, 'None'], [2, '2'], [3, '3'], [4, '4'], [5, '5'], [6, '6'], [7, '7'], [8, '8'], [9, '9']] }],
    status: () => (lastPassMsg ? lastPassMsg + ' ' : '') + (S.turn === me ? 'Your move' : 'Your friend’s move'),
    winText: () => { const a = goArea(S, new Uint8Array(S.W * S.W)), d = a.diff - komi; own = S.own.slice(); return 'Every stone left on the board counts. Black ' + a.black + ' – White ' + a.white + ' + ' + komi + ' komi = ' + (a.white + komi) + '. ' + (d ? NAME[d > 0 ? 1 : 2] + ' wins by ' + Math.abs(d) + '.' : 'A draw.'); },
    drawText: 'Equal score after komi.', endDelay: 700 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(), first: 1,
  reset(side, moves) {                                                // (re)build the game from the server's move list
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; newGame(); sh.first = S.turn;
    for (const i of moves) { if (!applyQuiet(i)) break; sh.moves.push(i); }
    lastPassMsg = ''; hud(); showBars(); sh.net.status();
  },
  doMove(i) { const p = i === 0 ? -1 : goPt(S, (i - 1) % n, Math.floor((i - 1) / n)), T = p < 0 ? (() => { const t = goClone(S); goPlay(t, -1, S.turn); return t; })() : goTry(S, p, S.turn, seen); if (!T) return; sh.moves.push(i); commit(T, p); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return st.opp === 'two' ? 'two' : 'ai'; }, set mode(v) { st.opp = v === 'two' ? 'two' : 'cpu'; }, get opts() { return { size: +st.size, handicap: +st.handicap }; }, set opts(o) { st.size = +o.size; st.handicap = +o.handicap; } } },
  state: { value: { get turn() { return S.turn === sh.first ? 0 : 1; }, get over() { return over; }, set over(v) { over = !!v; }, winner: null } }
});

"""
rep(r"^let deadVer = 0,", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nlet deadVer = 0,", regex=True)
rep("const pname = c => !cpu() ? NAME[c] : c === me ? 'You' : 'The computer';", "const pname = c => !cpu() ? NAME[c] : c === me ? 'You' : sh.net ? 'Your friend' : 'The computer';")
rep("const komiFor = () => st.komi !== 'auto' ?", "const komiFor = () => (st.komi !== 'auto' && !sh.net) ?")
rep("me = cpu() ? (st.colour === 'white' ? 2 : 1) : 1; bars(); showBars(); hud();\n  if (cpu() && S.turn !== me) aiMove(); else setMsg(prompt());",
    "me = sh.net ? (sh.human === 0 ? S.turn : 3 - S.turn) : cpu() ? (st.colour === 'white' ? 2 : 1) : 1; bars(); showBars(); hud();\n  if (sh.net) { if (sh.net.status) sh.net.status(); } else if (cpu() && S.turn !== me) aiMove(); else setMsg(prompt());")
html = re.sub(r"'COMPUTER([^']*)'", lambda m: "(sh.net ? 'FRIEND' : 'COMPUTER') + '%s'" % m.group(1), html)
rep(": 'Computer')", ": sh.net ? 'Friend' : 'Computer')")
rep("$('recLine').textContent = cpu() ?", "if (!sh.net) $('recLine').textContent = cpu() ?")
rep("$('resignBtn').textContent = resignArm > 0 ? '🏳 Sure?' : '🏳 Resign';", "$('resignBtn').textContent = resignArm > 0 ? '🏳 Sure?' : '🏳 Resign'; $('resignBtn').style.display = sh.net ? 'none' : '';   // online: the New game button turns into Resign")
rep(OPP_OLD, OPP_NEW)
rep("$('sizeBar').innerHTML = [", "$('sizeBar').parentNode.style.display = sh.net ? 'none' : ''; $('sizeBar').innerHTML = [")
rep("const canAct = () => phase === 'play' && !over && !thinking && ", "const canAct = () => phase === 'play' && !over && !thinking && !sh.busy && ")
rep("if (S.pass >= 2) { enterMark(); return; }", "if (S.pass >= 2) { if (sh.net) { setMsg('Both passed. Counting…'); return; } enterMark(); return; }")
rep("if (cpu() && S.turn !== me) { setMsg(lastPassMsg + ' …'); aiMove(); } else setMsg(", "if (sh.net) { sh.net.status(); } else if (cpu() && S.turn !== me) { setMsg(lastPassMsg + ' …'); aiMove(); } else setMsg(")
rep("setMsg(why(p)); A.beep(120, .08, 'sawtooth', .06); return; } commit(T, p);", "setMsg(why(p)); A.beep(120, .08, 'sawtooth', .06); return; } if (sh.net) sendMove(p); else commit(T, p);")
rep("goPlay(T, -1, S.turn); commit(T, -1); }", "goPlay(T, -1, S.turn); if (sh.net) sendMove(-1); else commit(T, -1); }")
rep("function undo() {\n", "function undo() {\n  if (sh.net) return;\n")
rep("function hint() {\n", "function hint() {\n  if (sh.net) return;\n")
rep("restart: newGame,", "restart: () => (sh.net ? sh.net.again() : newGame()),")
rep("size: b => { st.size = +b.dataset.k;", "size: b => { if (sh.net) return; st.size = +b.dataset.k;")
rep("opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); }",
    "opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) Online.open(); return; } if (sh.net || Online.active()) Online.leave(); st.opp = k; S0.save(); newGame(); }")
rep("], st, $('panel'), () => { st.handicap = +st.handicap; const k = cfgKey(); S0.save(); if (k !== cfg) newGame(); });", "], st, $('panel'), () => { st.handicap = +st.handicap; const k = cfgKey(); S0.save(); if (k !== cfg && !sh.net) newGame(); });")
rep('<button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
rep('<button class="btn sm" data-act="undo" type="button">↩ Undo</button>', '<button class="btn sm" id="bUndo" data-act="undo" type="button">↩ Undo</button>')
rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>')
rep('<div class="tbar"><span class="kl">Board:</span>', '<div class="tbar keep"><span class="kl">Board:</span>'); rep('<div class="tbar"><span class="kl">Play:</span>', '<div class="tbar keep"><span class="kl">Play:</span>')
rep("/* ---------- drawing ---------- */", ADAPT + "/* ---------- drawing ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, pick: p => (sh.net ? sendMove(p) : playAt(p)),", regex=True)
st0 = html.index('const GO_E = 0'); st0 = html.rfind('<script>\n', 0, st0)        # before the script that holds the rules and the game
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
