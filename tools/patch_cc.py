#!/usr/bin/env python3
"""Adds "2 players, online" to chap45 (Chinese Checkers): two players, opposite corners. usage: python3 tools/patch_cc.py <games folder> [--dry]
   On the wire a move is  from * 121 + to  (hole numbers); the hops in between are worked out by the same rules code on both sides.
   Each player sees their own corner at the bottom. The server stops a game after 600 moves (most marbles home wins)."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap45', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap45: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server keeps the moves and checks them) ---------- */
const netQ = []; let netT = 0;
const netMove = m => { const f = Math.floor(m / CC_N), t = m % CC_N; if (S.owner[f] !== S.turn) return null; const path = ccReach(S, f).get(t); return path ? { from: f, to: t, path } : null; };
const netPass = () => { if (S.winner < 0 && !ccMoves(S, S.turn).length) S.turn = (S.turn + 1) % S.camps.length; };   // a player who is completely boxed in misses the turn (the server does the same)
function netDrain() {                                                              // play what the server sent, one move at a time, after the marble has stopped
  clearTimeout(netT);
  while (netQ.length) { if (anim) { netT = setTimeout(netDrain, 90); return; } const mv = netMove(netQ.shift()); if (mv) doMove(mv); }
}
Object.assign(sh, {
  cfg: { title: 'Chinese Checkers', optionDefs: [{ id: 'pcs', label: 'Marbles each', options: [[10, '10'], [15, '15']] }, { id: 'rule', label: 'Hops', options: [['long', 'Long (any distance)'], ['short', 'Adjacent only']] }],
    status: () => (S.turn === sh.human ? 'Your move: tap one of your marbles' : 'Your friend’s move'),
    winText: () => 'Marbles home: you ' + ccInTarget(S, sh.human) + '/' + st.pcs + ', your friend ' + ccInTarget(S, 1 - sh.human) + '/' + st.pcs + '.' + (S.winner < 0 && S.moves >= 600 ? ' (Stopped after 600 moves: most marbles home wins.)' : ''),
    drawText: 'Stopped after 600 moves with the same number of marbles home.', endDelay: 700 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                              // (re)build the game from the server's move list
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netQ.length = 0; clearTimeout(netT); newGame();
    for (const m of list) { const mv = netMove(m); if (!mv) break; ccPlay(S, mv); netPass(); sh.moves.push(m); }
    setView(); hud(); rec(); setMsg(prompt()); sh.net.status();
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { pcs: +st.pcs === 15 ? 15 : 10, rule: st.rule }; }, set opts(o) { st.pcs = +o.pcs; st.rule = o.rule; } } },
  state: { value: { get turn() { return S.turn; }, get over() { return over || S.winner >= 0; }, set over(v) { if (v) { over = true; sel = -1; reach = null; } }, winner: null } }
});

"""
rep("const cpuTurn = () => st.opp === 'cpu' && S.turn !== 0;", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nconst cpuTurn = () => !sh.net && st.opp === 'cpu' && S.turn !== 0;")
rep("  viewAng = (st.opp === 'two' && st.rotate && S && !over) ? -S.camps[S.turn] * Math.PI / 3 : 0;", "  viewAng = sh.net && S ? -S.camps[sh.human] * Math.PI / 3 : (st.opp === 'two' && st.rotate && S && !over) ? -S.camps[S.turn] * Math.PI / 3 : 0;   // online: your own corner is at the bottom")
rep("  if (st.n >= 4) st.pcs = 10;\n  S = ccNew(st.n, st.pcs, st.rule);", "  if (st.n >= 4 && !onl()) st.pcs = 10;\n  S = ccNew(onl() ? 2 : st.n, st.pcs, st.rule);")
rep("const prompt = () => over ? '' : cpuTurn() ?", "const prompt = () => over ? '' : sh.net ? (S.turn === sh.human ? 'Your turn (' + NAME[S.camps[S.turn]] + '). Tap one of your marbles.' : 'Your friend (' + NAME[S.camps[S.turn]] + ') is thinking…') : cpuTurn() ?")
rep("    if (S.winner >= 0) return endGame();\n    setView(); setMsg(prompt()); kick();", "    if (S.winner >= 0) return endGame();\n    if (sh.net) { netPass(); if (over) { hud(); return; } }\n    setView(); setMsg(prompt()); kick();")
rep("function undo() {\n", "function undo() {\n  if (sh.net) return;\n")
rep("function hint() {\n", "function hint() {\n  if (sh.net) return;\n")
rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { over = true; hud(); sh.net.finish(); return; }                     // online: the server decides the end\n")
rep("function setMsg(t) { $('msg').textContent = t; }", "function setMsg(t) { KIT.setText($('msg'), t); }")
rep("$('s1').textContent = over ? 'Over' : NAME[S.camps[S.turn]] + (cpuTurn() ? ' 🤖' : ''); $('s2').textContent = S.moves; $('s3').textContent = ccInTarget(S, S.turn) + '/' + st.pcs;",
    "$('s1').textContent = over ? 'Over' : sh.net ? (S.turn === sh.human ? 'You' : 'Friend') : NAME[S.camps[S.turn]] + (cpuTurn() ? ' 🤖' : ''); $('s2').textContent = S.moves; $('s3').textContent = ccInTarget(S, sh.net ? sh.human : S.turn) + '/' + st.pcs;")
rep("function rec() { $('recLine').textContent = st.opp === 'cpu' ? 'You: ' + st.wins + ' wins, ' + st.losses + ' losses' : ''; }", "function rec() { KIT.setText($('recLine'), sh.net ? sh.net.line() : st.opp === 'cpu' ? 'You: ' + st.wins + ' wins, ' + st.losses + ' losses' : ''); }")
rep("  mk('pcsBar', st.n <= 3 ? [[10, '10'], [15, '15']] : [[10, '10']], st.pcs, 'pcs');", "  mk('pcsBar', st.n <= 3 || onl() ? [[10, '10'], [15, '15']] : [[10, '10']], st.pcs, 'pcs');\n  $('nBar').parentNode.style.display = onl() ? 'none' : ''; $('pcsBar').parentNode.style.display = $('ruleBar').parentNode.style.display = sh.net ? 'none' : '';")
rep("mk('oppBar', [['cpu', '🤖 You (Red) vs computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 You (Red) vs computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], onl() ? 'net' : st.opp, 'opp');")
rep("const canPlay = () => !over && !anim && !thinking && !cpuTurn();", "const canPlay = () => !over && !anim && !thinking && !cpuTurn() && !sh.busy && !netQ.length && (!sh.net || S.turn === sh.human);")
rep("function tryTo(c) { const path = reach && reach.get(c); if (path) { doMove({ from: sel, to: c, path }); return true; } return false; }",
    "function tryTo(c) { const path = reach && reach.get(c); if (path) { if (sh.net) { const f = sel; sel = -1; reach = null; sh.net.send(f * CC_N + c); } else doMove({ from: sel, to: c, path }); return true; } return false; }   // online: the move is played when the server sends it back")
rep("restart: newGame, undo, hint,", "restart: () => (sh.net ? sh.net.again() : newGame()), undo, hint,")
rep("n: b => { st.n = +b.dataset.k; S0.save(); newGame(); }, pcs: b => { st.pcs = +b.dataset.k; S0.save(); newGame(); }, rule: b => { st.rule = b.dataset.k; S0.save(); newGame(); }, opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); }",
    "n: b => { if (onl()) return; st.n = +b.dataset.k; S0.save(); newGame(); }, pcs: b => { if (sh.net) return; st.pcs = +b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }, rule: b => { if (sh.net) return; st.rule = b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); },\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); newGame(); } return; } if (onl()) Online.leave(); st.opp = k; S0.save(); newGame(); }")
rep('<button class="btn sm" data-act="undo" type="button">↩ Undo</button>\n    <button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>',
    '<button class="btn sm" id="bUndo" data-act="undo" type="button">↩ Undo</button>\n    <button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
for k in ('Players', 'Marbles each', 'Hops', 'Play'): rep('<div class="tbar"><span class="kl">%s:</span>' % k, '<div class="tbar keep"><span class="kl">%s:</span>' % k)
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, send: (a, b) => { if (!canPlay()) return false; const r = ccReach(S, a); if (S.owner[a] !== S.turn || !r.has(b)) return false; sh.net.send(a * CC_N + b); return true; },", regex=True)
st0 = html.index("/* 波子棋 Chinese checkers: board, moves"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
