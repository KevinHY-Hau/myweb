#!/usr/bin/env python3
"""Adds "2 players, online" to chap51 (Senet): Light against Dark, the SERVER throws the sticks. usage: python3 tools/patch_senet.py <games folder> [--dry]
   On the wire: 100 = ask for a throw (the server answers with 200 + the number thrown, 1 to 5), 0, 1, 2 ... = which of the legal moves.
   The host picks the protection / blockade rule. Both players share the one S-shaped track, so the board is the same on both screens."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap51', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap51: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server throws the sticks and keeps the moves) ---------- */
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
const colName = p => (p === 0 ? 'light' : 'dark');
Object.assign(sh, {
  cfg: { title: 'Senet', optionDefs: [{ id: 'prot', label: 'Protection and blockades', options: [[true, 'On'], [false, 'Off']] }],
    status: () => (mineNow() ? 'Your move (' + colName(sh.human) + ')' + (phase === 'roll' ? ': throw the sticks' : phase === 'move' ? ': tap a glowing piece' : '') : 'Your friend’s move'),
    winText: () => 'Pieces home: you ' + snOff(S, sh.human) + ', your friend ' + snOff(S, 1 - sh.human) + '.', drawText: '', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                              // (re)build the game from the server's list of throws and moves
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netQ.length = 0; clearTimeout(netT); newGame(); S.turn = 0; legal = [];
    for (const m of list) {
      sh.moves.push(m);
      if (m >= 200) { const r = m - 200; S.roll = r; const L = snMoves(S, r); thrown = [0, 1, 2, 3].map(i => (i < (r === 5 ? 0 : r) ? 1 : 0)); if (!L.length) { snPass(S); legal = []; } else legal = L; }
      else if (legal[m]) { last = { p: S.turn, to: legal[m].to }; snPlay(S, legal[m]); legal = []; }
    }
    V = [S.p[0].slice(), S.p[1].slice()]; phase = S.over ? 'over' : legal.length ? 'move' : 'roll'; showDice(); hud(); rec(); setMsg(phase === 'move' ? (mineNow() ? 'You threw ' + S.roll + '. Tap a glowing piece.' : 'Your friend threw ' + S.roll + '…') : prompt()); sh.net.status();
    if (phase === 'move' && mineNow() && st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) pmH(legal[0]); });
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { prot: !!st.prot }; }, set opts(o) { st.prot = String(o.prot) !== 'false'; } } },
  state: { value: { get turn() { return S.turn; }, get over() { return phase === 'over' || S.over; }, set over(v) { if (v) { token++; netQ.length = 0; clearTimeout(netT); anim = null; V = [S.p[0].slice(), S.p[1].slice()]; legal = []; phase = 'over'; hud(); } }, winner: null } }
});

"""
rep("let S, V, phase = 'roll', legal = [],", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nlet S, V, phase = 'roll', legal = [],")
rep("const cpuTurn = () => st.opp === 'cpu' && S.turn === 1;", "const cpuTurn = () => !sh.net && st.opp === 'cpu' && S.turn === 1;")
rep("const human = () => !cpuTurn();", "const human = () => sh.net ? S.turn === sh.human && !sh.busy : !cpuTurn();")
rep("const who = p => st.opp === 'cpu' ?", "const who = p => sh.net ? (p === sh.human ? 'You' : 'Your friend') : st.opp === 'cpu' ?")
rep("const prompt = () => cpuTurn() ?", "const prompt = () => sh.net ? (S.turn === sh.human ? 'Your turn (' + colName(sh.human) + '). Throw the sticks.' : 'Your friend is about to throw…') : cpuTurn() ?")
rep("function throwDice() {\n  if (phase !== 'roll' || S.over) return; phase = 'rolling'; hud(); const t = token; let n = 0;\n  const r = forced.length ? forced.shift() : null, bits =",
    "function throwDice() {\n  if (phase !== 'roll' || S.over) return;\n  if (sh.net) { if (S.turn !== sh.human || sh.busy) return; $('rollBtn').disabled = true; sh.net.send(100); return; }   // online: ask the server to throw\n  rollNow(forced.length ? forced.shift() : null);\n}\nfunction rollNow(r) {\n  phase = 'rolling'; hud(); const t = token; let n = 0;\n  const bits =")
rep("  const back = legal[0].back; setMsg((st.opp === 'cpu' ? 'You' : name) + ' threw ' + r + (back ? ': no forward move, so a piece must go back.' : '.') + ' Tap a glowing piece.');\n  if (st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) doMove(legal[0]); });",
    "  const back = legal[0].back;\n  if (sh.net && S.turn !== sh.human) { setMsg('Your friend threw ' + r + (back ? ' and must move a piece back…' : '…')); return; }\n  setMsg((st.opp === 'cpu' || sh.net ? 'You' : name) + ' threw ' + r + (back ? ': no forward move, so a piece must go back.' : '.') + ' Tap a glowing piece.');\n  if (st.auto && legal.length === 1) sleep(800, () => { if (phase === 'move' && legal.length === 1) pmH(legal[0]); });")
rep("notes.push((p === 0 && st.opp === 'cpu' ? 'You swap' : who(p) + ' swaps')", "notes.push(((sh.net ? p === sh.human : p === 0 && st.opp === 'cpu') ? 'You swap' : who(p) + ' swaps')")
rep("if (again) notes.push(p === 0 && st.opp === 'cpu' ? 'A ' + rolled + ': throw again!'", "if (again) notes.push((sh.net ? p === sh.human : p === 0 && st.opp === 'cpu') ? 'A ' + rolled + ': throw again!'")
rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { phase = 'over'; hud(); sh.net.finish(); return; }                  // online: the server decides the end\n")
rep("function showHint() { if (S.over", "function showHint() { if (sh.net) return; if (S.over")
rep("const setMsg = t => { $('msg').textContent = t; };", "const setMsg = t => { KIT.setText($('msg'), t); };")
rep("if (!S) return; $('s1').textContent = S.over ? 'Over' : who(S.turn).replace('The computer', 'Computer')", "if (!S) return; $('s1').textContent = S.over || phase === 'over' ? 'Over' : who(S.turn).replace('The computer', 'Computer').replace('Your friend', 'Friend')")
rep("$('s3').textContent = snOff(S, 0) + '–' + snOff(S, 1);", "$('s3').textContent = sh.net ? snOff(S, sh.human) + '–' + snOff(S, 1 - sh.human) : snOff(S, 0) + '–' + snOff(S, 1);")
rep("function rec() { $('recLine').textContent =", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent =")
rep("mk('oppBar', [['cpu', '🤖 You (light) vs computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 You (light) vs computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], onl() ? 'net' : st.opp, 'opp');")
rep("$('firstBar').parentNode.style.display = st.opp === 'cpu' ? '' : 'none';", "$('firstBar').parentNode.style.display = st.opp === 'cpu' && !onl() ? '' : 'none'; $('protBar').parentNode.style.display = sh.net ? 'none' : '';")
rep("  if (m) return doMove(m);\n", "  if (m) return pmH(m);\n")
rep("hint: showHint, restart: newGame,", "hint: showHint, restart: () => (sh.net ? sh.net.again() : newGame()),")
rep("prot: b => { st.prot = b.dataset.k === '1'; S0.save(); newGame(); }, opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); }, first: b => { st.first = b.dataset.k; S0.save(); newGame(); }",
    "prot: b => { if (sh.net) return; st.prot = b.dataset.k === '1'; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); },\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); st.opp = k; S0.save(); newGame(); },\n  first: b => { if (onl()) return; st.first = b.dataset.k; S0.save(); newGame(); }")
rep('<div class="dicerow">', '<div class="dicerow tbar">')
rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
for k in ('Protection and blockades', 'Play'): rep('<div class="tbar"><span class="kl">%s:</span>' % k, '<div class="tbar keep"><span class="kl">%s:</span>' % k)
rep('<small>HOME YOU–THEM</small>', '<small>HOME</small>')
rep('<li>Tap a glowing piece to move it (a gold ring shows where it lands). If only one move is possible it is played for you (a setting).</li>',
    '<li>Tap a glowing piece to move it (a gold ring shows where it lands). If only one move is possible it is played for you (a setting).</li>\n      <li><b>🌐 2 players, online:</b> share the QR code or link with a friend. Light starts; the host picks whether protection and blockades are on. The server throws the sticks for both of you, so nobody can cheat the throw. You swap colours every rematch.</li>')
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, pick: i => { const m = legal[i]; if (m) pmH(m); return !!m; },", regex=True)
st0 = html.index("/* Senet (ancient Egyptian race game)"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
