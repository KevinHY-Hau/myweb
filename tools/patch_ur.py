#!/usr/bin/env python3
"""Adds "2 players, online" to chap48 (Royal Game of Ur): Blue against Orange, the SERVER throws the dice. usage: python3 tools/patch_ur.py <games folder> [--dry]
   On the wire: 100 = ask for a throw (the server answers with 200 + the number thrown, 0 to 4), 0, 1, 2 ... = which of the legal moves.
   Each player sees their own row at the bottom."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap48', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap48: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server throws the dice and keeps the moves) ---------- */
const mineNow = () => S.turn === sh.human;
function pmH(m) {                                                                  // a move chosen on this screen: online it is played when the server sends it back
  if (!sh.net) return doMove(m);
  if (!mineNow() || sh.busy || anim || phase !== 'move') return; const i = legal.indexOf(m); if (i >= 0) sh.net.send(i);
}
const netQ = []; let netT = 0;
function netDrain() {                                                              // play what the server sent, one thing at a time, after the animations
  clearTimeout(netT);
  while (netQ.length) {
    if (phase === 'over') { netQ.length = 0; return; }
    if (anim || (phase !== 'roll' && phase !== 'move')) { netT = setTimeout(netDrain, 90); return; }
    const m = netQ.shift();
    if (m >= 200) rollNow(m - 200); else if (legal[m]) doMove(legal[m]);
  }
}
Object.assign(sh, {
  cfg: { title: 'Royal Game of Ur', optionDefs: [{ id: 'pieces', label: 'Pieces each', options: [[7, '7'], [5, '5']] }, { id: 'exact', label: 'Bearing off', options: [[true, 'Exact throw'], [false, 'Any throw']] }],
    status: () => (mineNow() ? 'Your move' + (phase === 'roll' ? ': throw the dice' : phase === 'move' ? ': tap a glowing piece' : '') : 'Your friend’s move'),
    winText: () => 'Pieces home: you ' + urOff(S, sh.human) + ', your friend ' + urOff(S, 1 - sh.human) + '.', drawText: '', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                              // (re)build the game from the server's list of throws and moves
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netQ.length = 0; clearTimeout(netT); newGame(); S.turn = 0; legal = [];
    for (const m of list) {
      sh.moves.push(m);
      if (m >= 200) { const r = m - 200; S.roll = r; const L = urMoves(S, r); thrown = [0, 1, 2, 3].map(i => (i < r ? 1 : 0)); if (!L.length) { urPass(S); legal = []; } else legal = L; }
      else if (legal[m]) { last = { p: S.turn, to: legal[m].to }; urPlay(S, legal[m]); legal = []; }
    }
    V = [S.p[0].slice(), S.p[1].slice()]; phase = S.over ? 'over' : legal.length ? 'move' : 'roll'; showDice(); hud(); rec(); setMsg(phase === 'move' ? (mineNow() ? 'You threw ' + S.roll + '. Tap a glowing piece.' : 'Your friend threw ' + S.roll + '…') : prompt()); sh.net.status();
    if (phase === 'move' && mineNow() && st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) pmH(legal[0]); });
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { pieces: +st.pieces === 5 ? 5 : 7, exact: !!st.exact }; }, set opts(o) { st.pieces = +o.pieces; st.exact = String(o.exact) !== 'false'; } } },
  state: { value: { get turn() { return S.turn; }, get over() { return phase === 'over' || S.over; }, set over(v) { if (v) { token++; netQ.length = 0; clearTimeout(netT); anim = null; V = [S.p[0].slice(), S.p[1].slice()]; legal = []; phase = 'over'; hud(); } }, winner: null } }
});

"""
rep("let S, V, phase = 'roll', legal = [],", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nlet S, V, phase = 'roll', legal = [],")
rep("const cpuTurn = () => st.opp === 'cpu' && S.turn === 1;", "const cpuTurn = () => !sh.net && st.opp === 'cpu' && S.turn === 1;")
rep("const human = () => !cpuTurn();", "const human = () => sh.net ? S.turn === sh.human && !sh.busy : !cpuTurn();")
rep("const who = p => st.opp === 'cpu' ?", "const who = p => sh.net ? (p === sh.human ? 'You' : 'Your friend') : st.opp === 'cpu' ?")
rep("const rowOf = p => p === 0 ? 2 : 0;", "const rowOf = p => (p === (sh.net && sh.human === 1 ? 1 : 0) ? 2 : 0);              // online: your own row is at the bottom")
rep("const prompt = () => cpuTurn() ?", "const prompt = () => sh.net ? (S.turn === sh.human ? 'Your turn. Throw the dice.' : 'Your friend is about to throw…') : cpuTurn() ?")
rep("function throwDice() {\n  if (phase !== 'roll' || S.over) return; phase = 'rolling'; hud(); const t = token; let n = 0;\n  const r = forced.length ? forced.shift() : null, bits =",
    "function throwDice() {\n  if (phase !== 'roll' || S.over) return;\n  if (sh.net) { if (S.turn !== sh.human || sh.busy) return; $('rollBtn').disabled = true; sh.net.send(100); return; }   // online: ask the server to throw\n  rollNow(forced.length ? forced.shift() : null);\n}\nfunction rollNow(r) {\n  phase = 'rolling'; hud(); const t = token; let n = 0;\n  const bits =")
rep("  setMsg((st.opp === 'cpu' ? 'You' : name) + ' threw ' + r + '. Tap a glowing piece.');\n  if (st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) doMove(legal[0]); });",
    "  if (sh.net && S.turn !== sh.human) { setMsg('Your friend threw ' + r + '…'); return; }\n  setMsg((st.opp === 'cpu' || sh.net ? 'You' : name) + ' threw ' + r + '. Tap a glowing piece.');\n  if (st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) pmH(legal[0]); });")
rep("if (again) notes.push(p === 0 && st.opp === 'cpu' ? 'Rosette: throw again!'", "if (again) notes.push((sh.net ? p === sh.human : p === 0 && st.opp === 'cpu') ? 'Rosette: throw again!'")
rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { phase = 'over'; hud(); sh.net.finish(); return; }                  // online: the server decides the end\n")
rep("function showHint() { if (S.over", "function showHint() { if (sh.net) return; if (S.over")
rep("function setMsg(t) { $('msg').textContent = t; }", "function setMsg(t) { KIT.setText($('msg'), t); }")
rep("if (!S) return; $('s1').textContent = S.over ? 'Over' : who(S.turn).replace('The computer', 'Computer')", "if (!S) return; $('s1').textContent = S.over || phase === 'over' ? 'Over' : who(S.turn).replace('The computer', 'Computer').replace('Your friend', 'Friend')")
rep("$('s3').textContent = urOff(S, 0) + '–' + urOff(S, 1);", "$('s3').textContent = sh.net ? urOff(S, sh.human) + '–' + urOff(S, 1 - sh.human) : urOff(S, 0) + '–' + urOff(S, 1);")
rep("function rec() { $('recLine').textContent =", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent =")
rep("mk('oppBar', [['cpu', '🤖 You (blue) vs computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 You (blue) vs computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], onl() ? 'net' : st.opp, 'opp');")
rep("$('firstBar').parentNode.style.display = st.opp === 'cpu' ? '' : 'none';", "$('firstBar').parentNode.style.display = st.opp === 'cpu' && !onl() ? '' : 'none'; $('pcsBar').parentNode.style.display = $('exBar').parentNode.style.display = sh.net ? 'none' : '';")
rep("return { kind: 'stock', p: row === 2 ? 0 : 1 };", "return { kind: 'stock', p: rowOf(0) === row ? 0 : 1 };")
rep("return { kind: 'home', p: py < Y0 + 1.5 * CS ? 1 : 0 };", "return { kind: 'home', p: (py < Y0 + 1.5 * CS) === (rowOf(1) === 0) ? 1 : 0 };")
rep("  if (m) return doMove(m);\n", "  if (m) return pmH(m);\n")
rep("hint: showHint, restart: newGame,", "hint: showHint, restart: () => (sh.net ? sh.net.again() : newGame()),")
rep("pcs: b => { st.pieces = +b.dataset.k; S0.save(); newGame(); }, ex: b => { st.exact = b.dataset.k === '1'; S0.save(); newGame(); }, opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); },",
    "pcs: b => { if (sh.net) return; st.pieces = +b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }, ex: b => { if (sh.net) return; st.exact = b.dataset.k === '1'; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); },\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); st.opp = k; S0.save(); newGame(); },")
rep("g.fillRect(X0, p === 0 ? y + CS - 4 : y, 4 * CS, 4); g.fillRect(X0 + 6 * CS, p === 0 ? y + CS - 4 : y, 2 * CS, 4);", "g.fillRect(X0, rowOf(p) === 2 ? y + CS - 4 : y, 4 * CS, 4); g.fillRect(X0 + 6 * CS, rowOf(p) === 2 ? y + CS - 4 : y, 2 * CS, 4);")
rep('<div class="dicerow">', '<div class="dicerow tbar">')
rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
for k in ('Pieces each', 'Bearing off', 'Play'): rep('<div class="tbar"><span class="kl">%s:</span>' % k, '<div class="tbar keep"><span class="kl">%s:</span>' % k)
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, pick: i => { const m = legal[i]; if (m) pmH(m); return !!m; },", regex=True)
st0 = html.index("/* The Royal Game of Ur (Finkel rules)"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
