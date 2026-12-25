#!/usr/bin/env python3
"""Adds "2 players, online" to chap46 (Backgammon, Plakoto, Fevga): White against Black, the SERVER throws the dice. usage: python3 tools/patch_backgammon.py <games folder> [--dry]
   On the wire: 100 = ask for a throw (the server answers with 200 + first die * 10 + second die), 1000 + (from * 25 + to) * 6 + (die - 1) = one checker step.
   The opening throw is asked for by White; equal dice are thrown again. Online there is no doubling cube and a step cannot be taken back."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap46', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap46: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server throws the dice and keeps the moves) ---------- */
const netEnc = m => 1000 + (m.f * 25 + m.t) * 6 + (m.d - 1);
const netDec = m => { const x = m - 1000, ft = Math.floor(x / 6); return { f: Math.floor(ft / 25), t: ft % 25, d: x % 6 + 1 }; };
const netSame = (a, b) => a.f === b.f && a.t === b.t && a.d === b.d;
const mineNow = () => S.turn === sh.human;
function stepH(m) {                                                                // a step chosen on this screen: online it is played when the server sends it back
  if (!sh.net) return doStep(m);
  if (!mineNow() || sh.busy || anim || phase !== 'move') return; sel = null; sh.net.send(netEnc(m));
}
function netPrompt() {
  if (phase === 'over' || S.over) return '';
  const nm = ' (' + NAME[S.turn] + ')';
  if (netOpen) return sh.human === 0 ? 'Opening roll: tap Roll. The higher die starts and plays both dice.' : 'Waiting for your friend’s opening roll…';
  if (phase === 'roll') return mineNow() ? 'Your turn' + nm + '. Roll the dice.' : 'Your friend' + nm + ' is rolling…';
  return mineNow() ? 'Your move' + nm + '. Tap a checker, then tap where it goes.' : 'Your friend' + nm + ' is moving…';
}
function netApply(m) {                                                             // one throw or step from the server's list, with no animation
  if (m >= 200 && m < 300) {
    const a = Math.floor((m - 200) / 10), b = (m - 200) % 10;
    if (netOpen) { if (a === b) { S.roll = [a, b]; return; } netOpen = false; S.turn = a > b ? 0 : 1; }
    bgSetRoll(S, a, b); lastMoves = []; if (!bgLegal(S).length) { bgEndTurn(S); phase = 'roll'; } else phase = 'move';
  } else {
    const mv = netDec(m), x = bgLegal(S).find(q => netSame(q, mv)); if (!x) return; bgApply(S, { f: x.f, t: x.t, d: x.d }); lastMoves.push(mv);
    if (S.over) phase = 'over'; else if (!S.dice.length || !bgLegal(S).length) { bgEndTurn(S); phase = 'roll'; }
  }
}
const netQ = []; let netT = 0;
function netDrain() {                                                              // play what the server sent, one thing at a time, after the animations
  clearTimeout(netT);
  while (netQ.length) {
    if (phase === 'over') { netQ.length = 0; return; }
    if (anim || (phase !== 'roll' && phase !== 'move')) { netT = setTimeout(netDrain, 90); return; }
    const m = netQ.shift();
    if (m >= 200 && m < 300) rollNow([Math.floor((m - 200) / 10), (m - 200) % 10]);
    else { const mv = netDec(m), x = bgLegal(S).find(q => netSame(q, mv)); if (x) doStep(x); }
  }
}
Object.assign(sh, {
  cfg: { title: 'Backgammon', optionDefs: [{ id: 'v', label: 'Game', options: [['std', 'Backgammon'], ['pla', 'Plakoto (pin)'], ['fev', 'Fevga (block)']] }],
    status: () => (netOpen ? (sh.human === 0 ? 'Your move: the opening roll' : 'Your friend’s move: the opening roll') : mineNow() ? 'Your move' : 'Your friend’s move'),
    winText: () => (S.why === 'gammon' ? 'A gammon!' : S.why === 'backgammon' ? 'A backgammon!' : S.why === 'mars' ? 'Mars (the loser had borne off nothing).' : S.why === 'mother' ? 'The “mother” checker was pinned.' : 'All fifteen checkers are off.'),
    drawText: 'Neither side can move any more: a tie.', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                              // (re)build the game from the server's list of throws and steps
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netQ.length = 0; clearTimeout(netT);
    token++; O.hideAll(); anim = null; sel = null; legal = []; undoStack = []; hintMv = null; cpuSeq = []; lastMoves = [];
    S = bgNew(st.v, { cube: false }); S.turn = 0; netOpen = true; phase = 'roll'; bars();
    for (const m of list) { sh.moves.push(m); netApply(m); }
    legal = phase === 'move' ? bgLegal(S) : []; showDice(); hud(); rec(); setMsg(netPrompt()); sh.net.status();
    if (phase === 'move' && mineNow() && st.auto && isForced()) sleep(650, () => { if (phase === 'move' && !anim) { const m = autoStep(); if (m) stepH(m); } });
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { v: st.v }; }, set opts(o) { st.v = o.v; } } },
  state: { value: { get turn() { return S.turn; }, get over() { return phase === 'over' || S.over; }, set over(v) { if (v) { token++; netQ.length = 0; clearTimeout(netT); anim = null; phase = 'over'; sel = null; showDice(); hud(); } }, winner: null } }
});

"""
rep("let S, phase = 'roll', legal = [],", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nlet netOpen = false;                                                               // online: the opening throw has not been decided yet\nlet S, phase = 'roll', legal = [],")
rep("const human = () => !(st.opp === 'cpu' && S.turn === 1);", "const human = () => sh.net ? S.turn === sh.human && !sh.busy : !(st.opp === 'cpu' && S.turn === 1);")
rep("const cpuTurn = () => st.opp === 'cpu' && S.turn === 1;", "const cpuTurn = () => !sh.net && st.opp === 'cpu' && S.turn === 1;")
rep("function newGame() {\n  token++; O.hideAll();", "function newGame() {\n  netOpen = false; token++; O.hideAll();")
rep("S = bgNew(st.v, { cube: st.cube && st.v === 'std' });", "S = bgNew(st.v, { cube: st.cube && st.v === 'std' && !onl() });")
rep("  setMsg((st.opp === 'cpu' ? 'Your move. ' : NAME[S.turn] + ' to move. ') + 'Tap a checker, then tap where it goes.'); hud();\n  if (st.auto && isForced()) sleep(650, () => { if (phase === 'move' && !anim) { const m = autoStep(); if (m) doStep(m); } });",
    "  setMsg(sh.net ? netPrompt() : (st.opp === 'cpu' ? 'Your move. ' : NAME[S.turn] + ' to move. ') + 'Tap a checker, then tap where it goes.'); hud();\n  if (st.auto && isForced() && (!sh.net || mineNow())) sleep(650, () => { if (phase === 'move' && !anim) { const m = autoStep(); if (m) stepH(m); } });")
rep("    else if (st.auto && isForced()) sleep(450, () => { if (phase === 'move' && !anim) { const x = autoStep(); if (x) doStep(x); } });",
    "    else if (st.auto && isForced() && (!sh.net || mineNow())) sleep(450, () => { if (phase === 'move' && !anim) { const x = autoStep(); if (x) stepH(x); } });\n    if (sh.net) setMsg(netPrompt());")
rep("  setMsg((st.opp === 'cpu' ? 'Your turn. ' : NAME[S.turn] + ': ') + 'Roll the dice' + (canDbl() ? ' or double.' : '.'));\n}", "  setMsg(sh.net ? netPrompt() : (st.opp === 'cpu' ? 'Your turn. ' : NAME[S.turn] + ': ') + 'Roll the dice' + (canDbl() ? ' or double.' : '.'));\n}")
rep("function rollDice() {\n  if (phase !== 'roll' || S.over) return; phase = 'rolling'; const t = token; let n = 0; const ds = $('dice').children;\n  const fin = [forced.length ? forced.shift() : 1 + Math.floor(Math.random() * 6), forced.length ? forced.shift() : 1 + Math.floor(Math.random() * 6)];",
    "function rollDice() {\n  if (phase !== 'roll' || S.over) return;\n  if (sh.net) { if (!mineNow() || sh.busy) return; $('rollBtn').disabled = true; sh.net.send(100); return; }   // online: ask the server to throw\n  rollNow([forced.length ? forced.shift() : 1 + Math.floor(Math.random() * 6), forced.length ? forced.shift() : 1 + Math.floor(Math.random() * 6)]);\n}\nfunction rollNow(fin) {\n  phase = 'rolling'; const t = token; let n = 0; const ds = $('dice').children;")
rep("  setTimeout(() => { clearInterval(iv); if (t !== token) return; bgSetRoll(S, fin[0], fin[1]); afterRoll(); }, 600 * TS);",
    "  setTimeout(() => {\n    clearInterval(iv); if (t !== token) return;\n    if (sh.net && netOpen) {                                                       // the opening throw: equal dice are thrown again, the higher die starts\n      if (fin[0] === fin[1]) { S.roll = fin.slice(); phase = 'roll'; showDice(); hud(); setMsg('Opening roll: both dice show ' + fin[0] + '. ' + (sh.human === 0 ? 'Roll again.' : 'Your friend rolls again…')); return; }\n      netOpen = false; S.turn = fin[0] > fin[1] ? 0 : 1; bgSetRoll(S, fin[0], fin[1]); phase = 'open'; setMsg('Opening roll: White ' + fin[0] + ', Black ' + fin[1] + '. ' + NAME[S.turn] + ' plays ' + fin[0] + '-' + fin[1] + '.'); showDice(); hud(); sleep(900, afterRoll); return;\n    }\n    bgSetRoll(S, fin[0], fin[1]); afterRoll();\n  }, 600 * TS);")
rep("function undo() {\n", "function undo() {\n  if (sh.net) return;                                                              // online a step is final\n")
rep("function hint() {\n", "function hint() {\n  if (sh.net) return;\n")
rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { phase = 'over'; hud(); sh.net.finish(); return; }                  // online: the server decides the end\n")
rep("function setMsg(t) { $('msg').textContent = t; }", "function setMsg(t) { KIT.setText($('msg'), t); }")
rep("$('s1').textContent = over ? 'Over' : NAME[S.turn] + (cpuTurn() ? ' 🤖' : '');", "$('s1').textContent = over || phase === 'over' ? 'Over' : sh.net ? (mineNow() ? 'You' : 'Friend') : NAME[S.turn] + (cpuTurn() ? ' 🤖' : '');")
rep("$('s4').textContent = st.sc[0] + '–' + st.sc[1];", "$('s4').textContent = st.sc[0] + '–' + st.sc[1];\n  if (sh.net) { const sc = sh.net.score || [0, 0, 0], k = sh.net.seat < 0 ? 0 : sh.net.seat; $('s4').textContent = sc[k] + '–' + sc[1 - k]; } $('s4').previousElementSibling.textContent = sh.net ? 'YOU–FRIEND' : 'SCORE W–B';")
rep("$('rollBtn').disabled = !(phase === 'roll' && human() && !over);", "$('rollBtn').disabled = !(phase === 'roll' && human() && !over);")
rep("$('undoBtn').disabled = !(undoStack.length && human()", "$('undoBtn').disabled = !!sh.net || !(undoStack.length && human()")
rep("function rec() { $('recLine').textContent =", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent =")
rep("mk('oppBar', [['cpu', '🤖 You (White) vs computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 You (White) vs computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], onl() ? 'net' : st.opp, 'opp');")
rep("$('cubeRow').style.display = st.v === 'std' ? '' : 'none';", "$('cubeRow').style.display = st.v === 'std' && !onl() ? '' : 'none'; $('vBar').parentNode.style.display = sh.net ? 'none' : '';")
rep("if (ms.length) { return doStep(ms.sort((a, b) => a.d - b.d)[0]); } }", "if (ms.length) { return stepH(ms.sort((a, b) => a.d - b.d)[0]); } }")
rep("if (ms.length) return doStep(ms[0]); }", "if (ms.length) return stepH(ms[0]); }")
rep("if (ms.length) doStep(ms.sort((a, b) => a.d - b.d)[0]); } });", "if (ms.length) stepH(ms.sort((a, b) => a.d - b.d)[0]); } });")
rep("restart: newGame, undo, hint,", "restart: () => (sh.net ? sh.net.again() : newGame()), undo, hint,")
rep("v: b => { st.v = b.dataset.k; S0.save(); newGame(); }, opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); }, cube: b => { st.cube = b.dataset.k === '1'; S0.save(); newGame(); }",
    "v: b => { if (sh.net) return; st.v = b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }, cube: b => { if (onl()) return; st.cube = b.dataset.k === '1'; S0.save(); newGame(); },\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); st.opp = k; S0.save(); newGame(); }")
rep('<div class="dicerow">', '<div class="dicerow tbar">')
rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
rep('<div class="tbar"><span class="kl">Game:</span>', '<div class="tbar keep"><span class="kl">Game:</span>')
rep('<div class="tbar"><span class="kl">Play:</span>', '<div class="tbar keep"><span class="kl">Play:</span>')
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, get netOpen() { return netOpen; }, pick: i => { const m = legal[i]; if (m) stepH(m); return !!m; },", regex=True)
st0 = html.index("/* Backgammon (Tawla / Shesh Besh) and two regional cousins"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
