#!/usr/bin/env python3
"""Adds "2 players, online" to chap53 (Food Court Empire): you against one friend. usage: python3 tools/patch_tycoon.py <games folder> [--dry]
   The SERVER shuffles the two card decks at the start and throws every roll of the dice (a random number it adds to the move list),
   so nobody can fake a roll. On the wire, one number per action (see tcEnc): roll = 99, pay the fine, use a card, buy, pass, end turn,
   bankrupt, and add shop / sell shop / mortgage / reopen on a square."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
p = os.path.join(folder, 'chap53', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap53: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)

# 1. online moves, shared by the page and the server (the server copies the rules up to "computer players")
SHARED = """/* ---------- online moves (2 players). The server replays these with this same code ---------- */
// One number per action: kind * 100 + square.  1 pay the fine · 2 use a Lockup card · 3 buy · 4 pass · 5 end turn · 6 bankrupt
// 10 add a shop · 11 sell a shop · 12 mortgage · 13 reopen (unmortgage).  99 = roll: the server answers with 1e9 + a random number,
// which shuffles the decks at the start and throws the two dice after that.
const TC_OM = { CHANCE: 99, RAND: 1e9 };
const tcEnc = (k, sq) => k * 100 + (sq || 0);
function tcMul(a) { return () => { a = (a + 0x6D2B79F5) | 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function tcOnNew(o, names) { return { S: null, short: !o || String(o.short) !== 'false', names: names || null }; }
const tcOnRoll = g => !g.S || g.S.phase === 'roll';            // may the player to move ask for a roll (or, at the start, the shuffle)?
function tcOnPlay(g, m) {                                       // plays one online action; returns what happened; throws if it is not allowed
  if (!Number.isSafeInteger(m) || m < 0) throw new Error('bad');
  if (m >= TC_OM.RAND) {
    const R = m - TC_OM.RAND; if (R >= 4294967296 || !tcOnRoll(g)) throw new Error('no roll due'); const rng = tcMul(R);
    if (!g.S) { g.S = tcNew(2, { short: g.short, rng, names: g.names }); delete g.S.rng; return { kind: 'deal' }; }
    const d = [1 + Math.floor(rng() * 6), 1 + Math.floor(rng() * 6)]; tcRoll(g.S, d); return { kind: 'roll', d };
  }
  const S = g.S; if (!S || S.phase === 'over') throw new Error('no game');
  const k = Math.floor(m / 100), sq = m % 100, solo = sq === 0; let ok = false;
  if (k === 1) ok = solo && tcPayJail(S); else if (k === 2) ok = solo && tcUseCard(S); else if (k === 3) ok = solo && tcBuy(S); else if (k === 4) ok = solo && tcDecline(S);
  else if (k === 5) ok = solo && tcEndTurn(S); else if (k === 6) ok = solo && tcDeclareBankrupt(S);
  else if (k === 10) ok = sq < 40 && S.phase !== 'debt' && tcBuild(S, sq); else if (k === 11) ok = sq < 40 && tcSell(S, sq);
  else if (k === 12) ok = sq < 40 && tcMortgage(S, sq); else if (k === 13) ok = sq < 40 && S.phase !== 'debt' && tcUnmortgage(S, sq);
  if (!ok) throw new Error('not allowed');
  if ((k === 11 || k === 12) && S.debt && S.pl[S.cur].cash >= S.debt.amt) tcSettleDebt(S);     // raised enough: pay at once, as on the page
  return { kind: 'act', k, sq };
}

"""
rep("/* ---------- computer players ---------- */", SHARED + "/* ---------- computer players ---------- */")

# 2. the screen
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server shuffles, rolls the dice and keeps the moves) ---------- */
let G = null, netOver = false; const netQ = []; let netT = 0;
function netSend(m) { if (!sh.net || sh.busy || netOver) return false; sh.net.send(m); hud(); return true; }
function netNew() {
  token++; clearTimeout(timer); clearTimeout(netT); netQ.length = 0; O.hide('ovEnd'); closeMan(); ME = sh.human; netOver = false;
  G = tcOnNew({ short: st.short }, ME === 0 ? ['You', 'Friend'] : ['Friend', 'You']); S = null;
  cardShow = null; cardSeen = 0; hold = 0; rolling = false; anim = null; vis = [0, 0]; sel = -1; hintSq = -1; deadShown = false; forcedDice = null; flashes = {};
  bars(); $('log').innerHTML = ''; say('Shuffling the cards…'); hudEmpty();
}
function hudEmpty() { ['s1', 's2', 's3', 's4'].forEach(id => { $(id).textContent = '–'; }); ['bRoll', 'bPay', 'bCard', 'bBuy', 'bPass', 'bEnd', 'bBank', 'bMan'].forEach(id => { $(id).style.display = 'none'; }); $('score').innerHTML = ''; }
function netDrive() {                                           // after every action: say what to do; the first player asks the server to shuffle
  if (netOver) return;
  if (!S) { if (ME === 0 && !sh.busy) sh.net.send(TC_OM.CHANCE); say(ME === 0 ? 'Shuffling the cards…' : 'Your friend is shuffling the cards…'); hudEmpty(); return; }
  if (S.phase === 'over') { hud(); renderLog(); return endGame(); }
  hud(); renderLog(); if (manOpen) { if (S.cur !== ME) closeMan(); else renderMan(); }
  if (netQ.length) return netDrain();
  if (S.cur === ME) prompt();
  else { const tail = S.log.slice(-2).filter(x => !/rolls/.test(x)).join(' '); say('Your friend’s turn' + ({ buy: ': deciding whether to buy.', debt: ': raising money.', end: ': managing shops.' }[S.phase] || '.') + (tail ? ' ' + tail : '')); }
}
function netDrain() {                                           // play what the server sent, one action at a time, after the animations
  clearTimeout(netT);
  while (netQ.length) {
    if (lock()) { netT = setTimeout(netDrain, 90); return; }
    const m = netQ[0];
    if (m >= TC_OM.RAND && G.S && G.S.phase === 'roll') {          // a roll: dice spin first, then the token walks
      netQ.shift(); rolling = true; cardShow = null; hud(); const t = token; let n = 0;
      const iv = setInterval(() => { if (t !== token) return clearInterval(iv); randDice = [1 + Math.floor(Math.random() * 6), 1 + Math.floor(Math.random() * 6)]; if (n++ % 2 === 0) A.beep(260 + (n % 5) * 50, .025, 'square', .05); }, 70);
      setTimeout(() => { clearInterval(iv); if (t !== token) return; rolling = false; const p = S.cur, from = S.pl.map(x => x.pos); try { tcOnPlay(G, m); } catch (e) { sh.net.status(); return; } S = G.S; A.beep(600, .05, 'triangle', .1); moveTokens(from, () => afterMove(p)); }, 600 * TS);
      return;
    }
    netQ.shift(); const wasDebt = !!(G.S && G.S.phase === 'debt'); let info; try { info = tcOnPlay(G, m); } catch (e) { sh.net.status(); continue; } S = G.S;
    if (wasDebt && S.phase !== 'debt') closeMan();
    if (info.kind === 'deal') { vis = S.pl.map(x => x.pos); cardSeen = S.cardSeq; }
    else if (info.k === 3) { A.beep(500, .06, 'triangle', .1); flashes[S.pl[S.cur].pos] = performance.now() + 500; }
    else if (info.k >= 10) { A.beep(info.k === 10 ? 520 : 360, .06, 'triangle', .1); flashes[info.sq] = performance.now() + 500; }
    else if (info.k === 1) A.beep(300, .06, 'sine', .1);
    if (info.k === 5) sel = -1;
  }
  netDrive();
}
Object.assign(sh, {
  cfg: { title: 'Food Court Empire', optionDefs: [{ id: 'short', label: 'Game length', options: [[true, 'Short (25 rounds)'], [false, 'Full (150 rounds)']] }],
    status: () => (!S ? 'Shuffling the cards before the first move…' : S.cur === ME ? 'Your move: ' + ({ roll: 'roll the dice', buy: 'buy or pass', end: 'manage shops or end your turn', debt: 'raise money or go bankrupt' }[S.phase] || '')  : 'Your friend’s move'),
    winText: () => S ? (tcAlive(S).length > 1 ? 'Round limit reached: the richest player wins. ' : 'Bankrupt! ') + 'You ' + (S.pl[ME].alive ? money(tcNet(S, ME)) : 'out') + ', your friend ' + (S.pl[1 - ME].alive ? money(tcNet(S, 1 - ME)) : 'out') + '.' : '', drawText: '', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                           // (re)build the game from the server's list of actions
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netNew();
    for (const m of list) { try { tcOnPlay(G, m); } catch (e) { break; } sh.moves.push(m); }
    S = G.S; if (S) { vis = S.pl.map(x => x.pos); cardSeen = S.cardSeq; sel = S.pl[S.cur].pos; } rec(); netDrive(); sh.net.status();
  },
  doMove(m) { sh.moves.push(m); netQ.push(m); netDrain(); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { short: !!st.short }; }, set opts(o) { st.short = String(o.short) !== 'false'; } } },
  state: { value: { get turn() { return G && G.S ? G.S.cur : 0; }, get over() { return netOver || !!(G && G.S && G.S.phase === 'over'); }, set over(v) { if (v) { netOver = true; token++; clearTimeout(timer); clearTimeout(netT); netQ.length = 0; rolling = false; anim = null; if (S) vis = S.pl.map(x => x.pos); closeMan(); if (S) hud(); } }, winner: null } }
});

"""
rep("let cardShow = null, cardSeen = 0,", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nlet ME = 0;                                                        // online: your seat (0 Blue, 1 Red)\nlet cardShow = null, cardSeen = 0,")
rep("const isHum = p => !!st.hum[p];", "const isHum = p => sh.net ? true : !!st.hum[p];")
rep("const humanTurn = () => isHum(S.cur) && S.pl[S.cur].alive && S.phase !== 'over';", "const humanTurn = () => sh.net ? !!S && S.cur === ME && S.pl[ME].alive && S.phase !== 'over' && !netOver && !sh.busy && !netQ.length : isHum(S.cur) && S.pl[S.cur].alive && S.phase !== 'over';")
rep("const view = () => humanTurn() ?", "const view = () => sh.net ? ME : humanTurn() ?")
rep("const solo = () => humans().length === 1;", "const solo = () => !!sh.net || humans().length === 1;")
rep("const say = t => { $('msg').textContent = t; };", "const say = t => { KIT.setText($('msg'), t); };")
rep("function newGame() {\n  token++;", "function newGame() {\n  if (sh.net) return netNew();\n  ME = 0; token++;")
rep("function drive() {\n", "function drive() {\n  if (sh.net) return netDrive();\n")
rep("function doRoll() {\n  if (S.phase !== 'roll' || lock()) return;", "function doRoll() {\n  if (sh.net) { if (humanTurn() && S.phase === 'roll' && !lock()) netSend(TC_OM.CHANCE); return; }   // online: the server throws the dice\n  if (S.phase !== 'roll' || lock()) return;")
rep("function endGame() {\n  if (S.phase !== 'over') return;", "function endGame() {\n  if (sh.net) { netOver = true; hud(); sh.net.finish(); return; }   // online: the server decides the end\n  if (S.phase !== 'over') return;")
rep("  $('s1').textContent = ph === 'over' ? 'Over' : S.pl[S.cur].name + (isHum(S.cur) ? '' : ' 🤖');", "  $('s1').textContent = ph === 'over' || netOver ? 'Over' : S.pl[S.cur].name + (isHum(S.cur) ? '' : ' 🤖');")
rep("function rec() { $('recLine').textContent =", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent =")
rep("  mk('npBar', [[2, '2'], [3, '3'], [4, '4'], [5, '5']], st.np, 'np');", "  mk('oppBar', [['local', '🤖 People & computers (this screen)'], ['net', '🌐 2 players, online']], onl() ? 'net' : 'local', 'opp');\n  ['npBar', 'seatBar', 'lvBar'].forEach(id => { $(id).parentNode.style.display = onl() ? 'none' : ''; });\n  mk('npBar', [[2, '2'], [3, '3'], [4, '4'], [5, '5']], st.np, 'np');")
rep("function manOp(op, sq) {\n", "function manOp(op, sq) {\n  if (sh.net) { if (humanTurn()) netSend(tcEnc({ bld: 10, sell: 11, mort: 12, unm: 13 }[op], sq)); return; }   // online: done when the server sends it back\n")
rep("  payjail: () => { if (humanTurn() && tcPayJail(S)) { A.beep(300, .06, 'sine', .1); drive(); } }, usecard: () => { if (humanTurn() && tcUseCard(S)) drive(); },\n  buy: () => { if (humanTurn() && tcBuy(S)) { A.beep(500, .06, 'triangle', .1); drive(); } }, decline: () => { if (humanTurn() && tcDecline(S)) drive(); },\n  endturn: () => { if (humanTurn() && !lock() && tcEndTurn(S)) drive(); }, bankrupt: () => { if (humanTurn() && tcDeclareBankrupt(S)) { closeMan(); drive(); } },",
    "  payjail: () => { if (sh.net) return humanTurn() && netSend(tcEnc(1)); if (humanTurn() && tcPayJail(S)) { A.beep(300, .06, 'sine', .1); drive(); } }, usecard: () => { if (sh.net) return humanTurn() && netSend(tcEnc(2)); if (humanTurn() && tcUseCard(S)) drive(); },\n  buy: () => { if (sh.net) return humanTurn() && netSend(tcEnc(3)); if (humanTurn() && tcBuy(S)) { A.beep(500, .06, 'triangle', .1); drive(); } }, decline: () => { if (sh.net) return humanTurn() && netSend(tcEnc(4)); if (humanTurn() && tcDecline(S)) drive(); },\n  endturn: () => { if (sh.net) return humanTurn() && !lock() && netSend(tcEnc(5)); if (humanTurn() && !lock() && tcEndTurn(S)) drive(); }, bankrupt: () => { if (sh.net) { if (humanTurn()) { closeMan(); netSend(tcEnc(6)); } return; } if (humanTurn() && tcDeclareBankrupt(S)) { closeMan(); drive(); } },")
rep("  restart: newGame, closeov: () => O.hide('ovEnd'),\n  hint: () => { if (!humanTurn()) return;", "  restart: () => (sh.net ? sh.net.again() : newGame()), closeov: () => O.hide('ovEnd'),\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); newGame(); },\n  hint: () => { if (sh.net || !humanTurn()) return;")
rep("  np: b => { st.np = +b.dataset.k; S0.save(); newGame(); }, seat: b => { st.hum[+b.dataset.k] = !st.hum[+b.dataset.k]; S0.save(); newGame(); }, lv: b => { st.level = b.dataset.k; S0.save(); bars(); }, len: b => { st.short = b.dataset.k === '1'; S0.save(); newGame(); }",
    "  np: b => { if (onl()) return; st.np = +b.dataset.k; S0.save(); newGame(); }, seat: b => { if (onl()) return; st.hum[+b.dataset.k] = !st.hum[+b.dataset.k]; S0.save(); newGame(); }, lv: b => { if (onl()) return; st.level = b.dataset.k; S0.save(); bars(); },\n  len: b => { if (sh.net) { ui.toast('Online, the host picked the game length.', 2200); return; } st.short = b.dataset.k === '1'; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }")
rep("function renderLog() {\n", "function renderLog() {\n  if (!S) return;\n")
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep("newGame();\nKIT.hook({\n", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, get G() { return G; }, get me() { return ME; }, get netOver() { return netOver; }, get q() { return netQ.length; }, enc: tcEnc, send: m => netSend(m),\n")
# html
rep('<div class="tbar"><button class="btn sm" data-act="hint" type="button">💡 Hint</button><button class="btn sm" data-act="restart" type="button">🔄 New game</button></div>',
    '<div class="tbar"><button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button><button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button></div>')
rep('  <div class="tbar"><span class="kl">Players:</span><span id="npBar"></span></div>', '  <div class="tbar keep"><span class="kl">Play:</span><span id="oppBar"></span></div>\n  <div class="tbar"><span class="kl">Players:</span><span id="npBar"></span></div>')
rep('<div class="tbar"><span class="kl">Game length:</span>', '<div class="tbar keep"><span class="kl">Game length:</span>')
rep('    <h3>On your turn</h3>', '    <p><b>🌐 2 players, online:</b> you against one friend on another phone or computer (share the QR code or link). Blue goes first; the host picks the game length. The server shuffles the cards and throws every roll of the dice, so nobody can fake a roll. Colours swap every rematch.</p>\n    <h3>On your turn</h3>')
st0 = html.index("/* Tycoon: rules and computer players"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
