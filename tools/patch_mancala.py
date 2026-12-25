#!/usr/bin/env python3
"""Adds "2 players, online" to chap47 (Mancala: Kalah, Oware, Mangala). usage: python3 tools/patch_mancala.py <games folder> [--dry]
   On the wire a move is the pit number (0..5 for the first player, 7..12 for the second). Each player sees their own row at the bottom."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap47', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap47: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server keeps the moves and checks them) ---------- */
const netQ = []; let netT = 0;
function netDrain() {                                                              // play what the server sent, one move at a time, after the sowing animation
  clearTimeout(netT);
  while (netQ.length) { if (anim) { netT = setTimeout(netDrain, 90); return; } const m = netQ.shift(); if (mcMoves(S).includes(m)) doMove(m); }
}
Object.assign(sh, {
  cfg: { title: 'Mancala', optionDefs: [{ id: 'v', label: 'Game', options: [['kalah', 'Kalah'], ['oware', 'Oware'], ['mangala', 'Mangala']] }, { id: 'seeds', label: 'Seeds per pit', options: [[3, '3'], [4, '4'], [5, '5'], [6, '6']] }],
    status: () => (S.turn === sh.human ? 'Your move: tap one of your pits' : 'Your friend’s move'),
    winText: () => 'You ' + S.b[MC_STORE[sh.human]] + ', your friend ' + S.b[MC_STORE[1 - sh.human]] + '.' + (S.v === 'oware' && S.plies > 400 ? ' (Stopped after 400 moves.)' : ''), drawText: 'The same number of seeds each.', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                              // (re)build the game from the server's move list
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netQ.length = 0; clearTimeout(netT); newGame(); S = mcNew(st.v, st.seeds);
    for (const m of list) { if (!mcMoves(S).includes(m)) break; mcPlay(S, m); sh.moves.push(m); last = { pit: m, p: mcSide(m) }; }
    view = S.b.slice(); over = S.over; hud(); rec(); setMsg(prompt()); sh.net.status();
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { v: st.v, seeds: +st.seeds }; }, set opts(o) { st.v = o.v; st.seeds = +o.seeds; } } },
  state: { value: { get turn() { return S.turn; }, get over() { return over || S.over; }, set over(v) { if (v) over = true; }, winner: null } }
});

"""
rep("let S, view = new Int8Array(14),", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nlet S, view = new Int8Array(14),")
rep("const cpuTurn = () => st.opp === 'cpu' && S.turn === 1;", "const cpuTurn = () => !sh.net && st.opp === 'cpu' && S.turn === 1;")
rep("const me = () => st.opp === 'cpu' ? 0 : S.turn;", "const youP = p => (sh.net ? p === sh.human : p === 0 && st.opp === 'cpu');   // is player p \"you\" on this screen\nconst me = () => sh.net ? sh.human : st.opp === 'cpu' ? 0 : S.turn;")
# each player sees their own row at the bottom: online, the second player's board is turned half a turn
rep("function posXY(i) {\n", "function posXY(i) {\n  if (sh.net && sh.human === 1) i = (i + 7) % 14;\n")
rep("const who = p => st.opp === 'cpu' ?", "const who = p => sh.net ? (p === sh.human ? 'You' : 'Your friend') : st.opp === 'cpu' ?")
rep("const prompt = () => over ? '' : cpuTurn() ?", "const prompt = () => over ? '' : sh.net ? (S.turn === sh.human ? 'Your turn. Tap one of your pits.' : 'Your friend is thinking…') : cpuTurn() ?")
rep("(p === 0 && st.opp === 'cpu' ? ' capture ' : ' captures ')", "(youP(p) ? ' capture ' : ' captures ')")
rep("(p === 0 && st.opp === 'cpu' ? 'You move again!' : who(p) + ' moves again.')", "(youP(p) ? 'You move again!' : who(p) + ' moves again.')")
rep("  if (S.over) return endGame();\n  if (tr.grand)", "  if (S.over) return endGame();\n  if (sh.net && over) { hud(); return; }                                           // the game was ended by the server (a resignation) while the seeds were still moving\n  if (tr.grand)")
rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { over = true; hud(); sh.net.finish(); return; }                     // online: the server decides the end\n")
rep("function undo() {\n", "function undo() {\n  if (sh.net) return;\n")
rep("function showHint() { if (over", "function showHint() { if (sh.net || over")
rep("if (!S) return; const two = st.opp === 'two';", "if (!S) return; const two = !sh.net && st.opp === 'two', mi = sh.net ? sh.human : 0;")
rep("$('s2').textContent = (anim ? view : S.b)[6]; $('s3').textContent = (anim ? view : S.b)[13];", "$('s2').textContent = (anim ? view : S.b)[MC_STORE[mi]]; $('s3').textContent = (anim ? view : S.b)[MC_STORE[1 - mi]];")
rep("$('undoBtn').disabled = !hist.length || !!anim;", "$('undoBtn').disabled = !!sh.net || !hist.length || !!anim; if (sh.net) $('s1').textContent = over ? 'Over' : S.turn === sh.human ? 'You' : 'Friend';")
rep("function rec() { const r", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; const r")
rep("function setMsg(t) { $('msg').textContent = t; }", "function setMsg(t) { KIT.setText($('msg'), t); }")
rep("mk('oppBar', [['cpu', '🤖 You vs computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 You vs computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], sh.net || (typeof Online !== 'undefined' && Online.active()) ? 'net' : st.opp, 'opp');")
rep("$('firstBar').parentNode.style.display = st.opp === 'cpu' ? '' : 'none';", "$('firstBar').parentNode.style.display = st.opp === 'cpu' && !sh.net && !(typeof Online !== 'undefined' && Online.active()) ? '' : 'none';\n  $('vBar').parentNode.style.display = sh.net ? 'none' : ''; if (sh.net) $('seedRow').style.display = 'none';")
rep("const canPlay = () => !over && !anim && !thinking && !cpuTurn();", "const canPlay = () => !over && !anim && !thinking && !cpuTurn() && !sh.busy && !netQ.length && (!sh.net || S.turn === sh.human);")
rep("if (!mine) { setMsg(st.opp === 'cpu' ?", "if (!mine) { setMsg(sh.net ? 'Those are your friend’s pits. Tap one of yours (bottom row).' : st.opp === 'cpu' ?")
rep("  doMove(pit);\n}\ncv.addEventListener('pointerdown'", "  if (sh.net) sh.net.send(pit); else doMove(pit);                                   // online: the move is played when the server sends it back\n}\ncv.addEventListener('pointerdown'")
rep("restart: newGame, undo, hint: showHint,", "restart: () => (sh.net ? sh.net.again() : newGame()), undo, hint: showHint,")
rep("v: b => { st.v = b.dataset.k; S0.save(); newGame(); }, seeds: b => { st.seeds = +b.dataset.k; S0.save(); newGame(); }, opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); },",
    "v: b => { if (sh.net) return; st.v = b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }, seeds: b => { if (sh.net) return; st.seeds = +b.dataset.k; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); },\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) Online.open(); return; } if (sh.net || Online.active()) Online.leave(); st.opp = k; S0.save(); newGame(); },")
rep("else if (e.key >= '1' && e.key <= '6') { const k = +e.key - 1; tap(me() === 0 ? k : 12 - k); }", "else if (e.key >= '1' && e.key <= '6') { const k = +e.key - 1; tap(me() === 0 ? k : sh.net ? 7 + k : 12 - k); }")
rep('<button class="btn sm" id="undoBtn" data-act="undo" type="button">↩ Undo</button>\n    <button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>',
    '<button class="btn sm" id="undoBtn" data-act="undo" type="button">↩ Undo</button>\n    <button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
rep('<div class="tbar"><span class="kl">Game:</span>', '<div class="tbar keep"><span class="kl">Game:</span>')
rep('<div class="tbar" id="seedRow">', '<div class="tbar keep" id="seedRow">')
rep('<div class="tbar"><span class="kl">Play:</span>', '<div class="tbar keep"><span class="kl">Play:</span>')
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh,", regex=True)
st0 = html.index("/* Mancala family: Kalah, Oware"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
