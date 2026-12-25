#!/usr/bin/env python3
"""Adds "2 players, online" to chap52 (Conquest: Europe 1914): you against one friend, head to head. usage: python3 tools/patch_conquest.py <games folder> [--dry]
   The SERVER deals the map and rolls every battle (a random number it adds to the move list), so nobody can fake the dice.
   On the wire (one number per action, see cqEnc): place armies, aim an attack (once or blitz), move in, end attack, fortify, end turn; 99 = "deal / roll now".
   The neighbour lists become a fixed table (the same numbers the map code works out), so every browser and the server agree on who borders whom."""
import re, sys, os, json
folder = sys.argv[1]; dry = '--dry' in sys.argv
here = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(folder, 'chap52', 'index.html'); html = open(p, encoding='utf-8').read()
if 'online.js' in html: sys.exit('already patched: ' + p)
ADJ = json.load(open(os.path.join(here, 'conquest_adj.json')))
def rep(old, new, count=1, regex=False):
    global html
    found = len(re.findall(old, html, re.M)) if regex else html.count(old)
    if found != count: raise SystemExit('chap52: expected %d of %r, found %d' % (count, old[:70], found))
    html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)

# 1. a fixed neighbour table (worked out once from the map; the map code still paints the borders)
rep("const CQ_N = CQ_T.length;\n", "const CQ_N = CQ_T.length;\n// neighbours of every territory: worked out once by cqGrid() below and written down, so every browser and the online server agree exactly\nconst CQ_ADJ = " + json.dumps(ADJ, separators=(',', ':')) + ";\n")
rep("const cqAdj = () => cqGrid().adj;", "const cqAdj = () => CQ_ADJ;")

# 2. online moves, shared by the page and the server (the server copies the rules up to "computer players")
SHARED = """/* ---------- online moves (2 players). The server replays these with this same code ---------- */
// One number per action: kind * 1e9 + x * 1e4 + y.  1 place (x territory, y armies) · 3 aim an attack (x = from * 64 + to, y = 1 for blitz) · 4 move in (y armies)
// 5 end attack · 7 end turn · 6 fortify (x = from * 64 + to, y armies).  99 asks the server for a random number; it stores 8e9 + that number,
// which deals the map at the start and rolls the dice of the attack just aimed (all the rounds of a blitz).
const CQ_OM = { CHANCE: 99, RAND: 8e9 };
const cqEnc = (k, x, y) => k * 1e9 + (x || 0) * 1e4 + (y || 0);
function cqMul(a) { return () => { a = (a + 0x6D2B79F5) | 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function cqOnNew(o) { return { S: null, short: !!o && String(o.short) === 'true', pa: null }; }
const cqOnChance = g => !g.S || !!g.pa;                       // waiting for the deal, or for the dice of an aimed attack
function cqOnPlay(g, m) {                                     // plays one online action; returns what happened (for the screen); throws if it is not allowed
  if (!Number.isSafeInteger(m) || m < 0) throw new Error('bad');
  if (m >= CQ_OM.RAND) {
    const R = m - CQ_OM.RAND; if (!cqOnChance(g) || R >= 4294967296) throw new Error('no throw due'); const rng = cqMul(R);
    if (!g.S) { g.S = cqNew(2, { short: g.short, rng }); delete g.S.rng; return { kind: 'deal' }; }
    const { f, t, all } = g.pa; g.pa = null; const rounds = []; let r;
    do { r = cqAttack(g.S, f, t, rng); rounds.push(r); } while (all && r && !r.conquered && g.S.arm[f] >= 2 && g.S.phase !== 'over');
    return { kind: 'battle', rounds, f, t, all };
  }
  if (cqOnChance(g)) throw new Error('throw first');
  const S = g.S, k = Math.floor(m / 1e9), x = Math.floor(m / 1e4) % 1e5, y = m % 1e4, f = Math.floor(x / 64), t = x % 64;
  if (S.phase === 'over') throw new Error('over');
  if (k === 1) { if (y < 1 || y > S.pool || x >= CQ_N || S.owner[x] !== S.turn || !cqPlace(S, x, y)) throw new Error('bad place'); return { kind: 'place', t: x, n: y }; }
  if (k === 3) { if (y > 1 || f >= CQ_N || t >= CQ_N || !cqCanAttack(S, f, t)) throw new Error('bad attack'); g.pa = { f, t, all: y === 1 }; return { kind: 'aim', f, t, all: y === 1 }; }
  if (k === 4) { const mi = S.moveIn; if (!mi || x || y < mi.min || y > mi.max) throw new Error('bad move in'); const to = mi.to; cqMoveIn(S, y); return { kind: 'movein', n: y, t: to, f: mi.from }; }
  if (k === 5) { if (x || y || S.phase !== 'attack' || S.moveIn) throw new Error('bad end'); cqEndAttack(S); return { kind: 'endatk' }; }
  if (k === 6) { if (f >= CQ_N || t >= CQ_N || !cqCanFortify(S, f, t) || y < 1 || y > S.arm[f] - 1) throw new Error('bad fortify'); cqFortify(S, f, t, y); return { kind: 'fortify', f, t, n: y }; }
  if (k === 7) { if (x || y || S.phase !== 'fortify') throw new Error('bad end turn'); cqEndTurn(S); return { kind: 'endturn' }; }
  throw new Error('bad move');
}

"""
rep("/* ---------- computer players ---------- */", SHARED + "/* ---------- computer players ---------- */")

# 3. the screen: "you" is player 0 offline, and your side online
ADAPT = """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server deals, rolls the dice and keeps the moves) ---------- */
let G = null, netOver = false, autoQ = [];
const FR = 'Your friend';
function netSend(m) { if (!sh.net || sh.busy || netOver) return false; sh.net.send(m); hud(); return true; }
function netNew() {
  token++; clearTimeout(timer); O.hide('ovEnd'); O.hide('ovMove'); G = cqOnNew({ short: st.short }); S = G.S; ME = sh.human; netOver = false; autoQ = [];
  sel = tgt = -1; busy = false; hintObj = null; floats = []; flashT = {}; deadShown = false; lastBattle = ''; pendingAmt = null;
  $('battle').textContent = ' '; $('tinfo').textContent = 'Tap any territory to see who holds it and its region bonus.'; bars(); say('Dealing the map…');
}
function netDrive() {                                          // after every action: say what to do, and ask the server to deal / roll when it is our job
  if (netOver) return; busy = false;
  const myTurn = (S ? S.turn : 0) === ME;
  if (cqOnChance(G)) { if (myTurn) { if (!sh.busy) sh.net.send(CQ_OM.CHANCE); say(S ? 'Rolling the dice…' : 'Dealing the map…'); } else say(S ? FR + ' is rolling the dice…' : 'Your friend is dealing the map…'); hud(); return; }
  if (S.phase === 'over') { hud(); return endGame(); }
  hud();
  if (!myTurn) { say({ setup: FR + ' is placing starting armies…', reinforce: FR + ' is placing reinforcements…', attack: FR + ' is attacking…', fortify: FR + ' is moving armies…' }[S.phase] || FR + '’s turn'); return; }
  if (S.moveIn) { const m = S.moveIn; if (m.min === m.max) { if (!sh.busy) netSend(cqEnc(4, 0, m.min)); } else if (!pendingAmt) askAmount('Move how many armies into ' + tname(m.to) + '?', m.min, m.max, n => netSend(cqEnc(4, 0, n))); return; }
  if (autoQ.length && (S.phase === 'setup' || S.phase === 'reinforce')) { if (!sh.busy) netSend(autoQ.shift()); return; }
  autoQ = []; prompt();
}
function netAuto() {                                           // auto-place online: work it out here, then send it territory by territory
  if (!human() || busy || sh.busy || autoQ.length) return; const c = cqClone(S), cnt = {};
  while ((c.phase === 'setup' || c.phase === 'reinforce') && c.turn === ME && c.pool > 0 && c.turn === S.turn) { const t = cqAiPlace(c, 'normal'); cqPlace(c, t, 1); cnt[t] = (cnt[t] || 0) + 1; if (c.turn !== ME) break; }
  autoQ = Object.keys(cnt).map(t => cqEnc(1, +t, cnt[t])); netDrive();
}
function netEcho(m) {                                          // an action came back from the server: play it here with the same rules
  let info; try { info = cqOnPlay(G, m); } catch (e) { sh.net.status(); return; }
  S = G.S; const now = performance.now();
  switch (info.kind) {
    case 'deal': sel = tgt = -1; A.beep(520, .08, 'triangle', .1); break;
    case 'place': flashT[info.t] = now + 250; A.beep(420, .04, 'sine', .1); if (S.turn !== ME || S.phase === 'attack') tinfo(info.t); break;
    case 'aim': if (S.turn === ME) { sel = info.f; tgt = info.t; } break;
    case 'battle': {
      for (const r of info.rounds) if (r) showBattle(r);
      const last = info.rounds[info.rounds.length - 1];
      if (info.all && info.rounds.length > 1) { $('battle').textContent = (S.turn === ME ? 'Blitz' : FR + '’s blitz') + ': ' + info.rounds.length + ' rounds. ' + lastBattle; lastBattle = $('battle').textContent; }
      if (S.turn === ME) { if (last && last.conquered) tgt = -1; else if (S.arm[info.f] < 2) sel = tgt = -1; }
      break;
    }
    case 'movein': if (S.turn === ME) { sel = S.arm[info.f] >= 2 ? info.f : (S.arm[info.t] >= 2 ? info.t : -1); tgt = -1; } else flashT[info.t] = now + 250; break;
    case 'fortify': flashT[info.t] = now + 300; lastBattle = (S.turn === ME ? FR + ' moved ' : 'You moved ') + info.n + ' armies from ' + tname(info.f) + ' to ' + tname(info.t) + '.'; $('battle').textContent = lastBattle; sel = tgt = -1; break;
    default: sel = tgt = -1;
  }
  netDrive();
}
Object.assign(sh, {
  cfg: { title: 'Conquest', optionDefs: [{ id: 'short', label: 'Game length', options: [[false, 'Full (100 rounds)'], [true, 'Short (15 rounds)']] }],
    status: () => (!S ? 'Dealing the map before the first move…' : S.turn === ME ? 'Your move (' + CNAME[ME] + '): ' + { setup: 'place starting armies', reinforce: 'place reinforcements', attack: 'attack or end the attack', fortify: 'move armies or end your turn' }[S.phase] : FR + '’s move'),
    winText: () => S ? 'Territories: you ' + terrOf(S, ME).length + ', your friend ' + terrOf(S, 1 - ME).length + '. ' + (S.alive.every(x => x) ? 'The round limit was reached: most territories (then armies) wins. ' : '') + S.round + ' rounds.' : '', drawText: '', endDelay: 900 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                          // (re)build the game from the server's list of actions
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; netNew();
    for (const m of list) { try { cqOnPlay(G, m); } catch (e) { break; } sh.moves.push(m); }
    S = G.S; rec(); netDrive(); sh.net.status();
  },
  doMove(m) { sh.moves.push(m); netEcho(m); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return { short: !!st.short }; }, set opts(o) { st.short = String(o.short) === 'true'; } } },
  state: { value: { get turn() { return G && G.S ? G.S.turn : 0; }, get over() { return netOver || !!(G && G.S && G.S.phase === 'over'); }, set over(v) { if (v) { netOver = true; token++; clearTimeout(timer); autoQ = []; pendingAmt = null; O.hide('ovMove'); busy = false; sel = tgt = -1; hud(); } }, winner: null } }
});

"""
rep("let S, sel = -1, tgt = -1, busy = false,", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nconst CNAME = ['blue', 'red', 'green', 'gold', 'violet', 'orange'];\nlet ME = 0;                                                          // which player is you: 0 offline, your side online\nconst NM = p => sh.net ? (p === ME ? 'You' : 'Your friend') : NAMES[p];\nlet S, sel = -1, tgt = -1, busy = false,")
rep("const human = () => S.turn === 0 && S.alive[0] && S.phase !== 'over';", "const human = () => !!S && S.turn === ME && S.alive[ME] && S.phase !== 'over' && !(sh.net && (netOver || sh.busy || !G || G.pa || autoQ.length));")
rep("const say = t => { $('msg').textContent = t; };", "const say = t => { KIT.setText($('msg'), t); };")
rep("function newGame() {\n  token++;", "function newGame() {\n  if (sh.net) return netNew();\n  ME = 0; token++;")
rep("function drive() {\n", "function drive() {\n  if (sh.net) return netDrive();\n")
rep("if (!S.alive[0] && !deadShown)", "if (!S.alive[ME] && !deadShown)")
rep("'Target: ' + tname(tgt) + ' (' + NAMES[S.owner[tgt]] + ', '", "'Target: ' + tname(tgt) + ' (' + NM(S.owner[tgt]) + ', '")
rep("mine = S.owner.filter((o, i) => CQ_T[i][1] === r && o === 0).length, tot", "mine = S.owner.filter((o, i) => CQ_T[i][1] === r && o === ME).length, tot")
rep("$('tinfo').textContent = tname(t) + ' · ' + NAMES[S.owner[t]] + ', '", "$('tinfo').textContent = tname(t) + ' · ' + NM(S.owner[t]) + ', '")
rep("  const who = S.turn === 0 ? 'You' : NAMES[S.turn];", "  const who = S.turn === ME ? 'You' : NM(S.turn);")
rep("lastBattle += ' ' + NAMES[r.eliminated] + (r.eliminated === 0 ? ' are' : ' is')", "lastBattle += ' ' + NM(r.eliminated) + (r.eliminated === ME ? ' are' : ' is')")
rep("  if (!human() || S.phase !== 'attack' || sel < 0 || tgt < 0 || S.moveIn || pendingAmt) return; const f = sel, t = tgt;\n  if (!cqCanAttack(S, f, t)) { sel = tgt = -1; return prompt(); }\n",
    "  if (!human() || S.phase !== 'attack' || sel < 0 || tgt < 0 || S.moveIn || pendingAmt) return; const f = sel, t = tgt;\n  if (!cqCanAttack(S, f, t)) { sel = tgt = -1; return prompt(); }\n  if (sh.net) { if (netSend(cqEnc(3, f * 64 + t, blitz ? 1 : 0))) say('Rolling the dice…'); return; }   // online: the server rolls\n")
rep("function endGame() {\n  if (S.phase !== 'over') return;", "function endGame() {\n  if (sh.net) { netOver = true; hud(); sh.net.finish(); return; }   // online: the server decides the end\n  if (S.phase !== 'over') return;")
rep("function hint() {\n  if (!human() || busy) return;", "function hint() {\n  if (sh.net || !human() || busy) return;")
rep("  if (!S) return; const p = S.turn, ph = S.phase;\n  $('s1').textContent = ph === 'over' ? 'Over' : p === 0 ? 'You' : NAMES[p] + ' 🤖';",
    "  if (!S) { $('s1').textContent = '–'; $('s2').textContent = 'Deal'; ['bAuto', 'bRoll', 'bBlitz', 'bEndAtk', 'bEndTurn'].forEach(id => { $(id).style.display = 'none'; }); $('placeBar').style.display = 'none'; return; }\n  const p = S.turn, ph = S.phase;\n  $('s1').textContent = ph === 'over' || netOver ? 'Over' : p === ME ? 'You' : sh.net ? 'Friend' : NAMES[p] + ' 🤖';")
rep("(q === 0 ? ' me' : '')", "(q === ME ? ' me' : '')")
rep("+ '\"></span>' + NAMES[q] + ' '", "+ '\"></span>' + NM(q) + ' '")
rep("mine = S.owner.filter((o, k) => CQ_T[k][1] === i && o === 0).length; return", "mine = S.owner.filter((o, k) => CQ_T[k][1] === i && o === ME).length; return")
rep("function rec() { $('recLine').textContent =", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent =")
rep("  mkb('npBar', [[2, '2'], [3, '3'], [4, '4'], [5, '5'], [6, '6']], st.np, 'np');",
    "  mkb('oppBar', [['cpu', '🤖 Against the computers'], ['net', '🌐 2 players, online']], onl() ? 'net' : 'cpu', 'opp');\n  $('npBar').parentNode.style.display = $('lvBar').parentNode.style.display = onl() ? 'none' : '';\n  mkb('npBar', [[2, '2'], [3, '3'], [4, '4'], [5, '5'], [6, '6']], st.np, 'np');")
rep("    if (S.owner[t] !== 0) return say('Place armies on your own territories (blue).');\n    cqPlace(S, t, nPlace());",
    "    if (S.owner[t] !== ME) return say('Place armies on your own territories (' + CNAME[ME] + ').');\n    if (sh.net) { netSend(cqEnc(1, t, nPlace())); tinfo(t); return; }   // online: placed when the server sends it back\n    cqPlace(S, t, nPlace());")
rep("    if (S.owner[t] === 0) { if (S.arm[t] < 2)", "    if (S.owner[t] === ME) { if (S.arm[t] < 2)")
rep("    return say(sel < 0 ? 'Tap one of your own territories (blue) first.'", "    return say(sel < 0 ? 'Tap one of your own territories (' + CNAME[ME] + ') first.'")
rep("return askAmount('Move how many armies to ' + tname(t) + '?', 1, mx, n => { cqFortify(", "return askAmount('Move how many armies to ' + tname(t) + '?', 1, mx, n => { if (sh.net) { netSend(cqEnc(6, f * 64 + t, n)); return; } cqFortify(")
rep("    if (S.owner[t] === 0 && S.arm[t] >= 2) { sel = t;", "    if (S.owner[t] === ME && S.arm[t] >= 2) { sel = t;")
rep("    return say(S.owner[t] === 0 ? 'Needs 2 or more armies", "    return say(S.owner[t] === ME ? 'Needs 2 or more armies")
rep("  restart: newGame, closeov: () => O.hide('ovEnd'), hint,\n  auto: () => { if (!human() || busy) return; while ((S.phase === 'setup' || S.phase === 'reinforce') && S.turn === 0 && S.pool > 0)",
    "  restart: () => (sh.net ? sh.net.again() : newGame()), closeov: () => O.hide('ovEnd'), hint,\n  opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); newGame(); },\n  auto: () => { if (sh.net) return netAuto(); if (!human() || busy) return; while ((S.phase === 'setup' || S.phase === 'reinforce') && S.turn === 0 && S.pool > 0)")
rep("  endatk: () => { if (!human() || busy || S.moveIn) return; cqEndAttack(S);", "  endatk: () => { if (!human() || busy || S.moveIn) return; if (sh.net) { sel = tgt = -1; netSend(cqEnc(5)); return; } cqEndAttack(S);")
rep("  endturn: () => { if (!human() || busy) return; cqEndTurn(S);", "  endturn: () => { if (!human() || busy) return; if (sh.net) { sel = tgt = -1; netSend(cqEnc(7)); return; } cqEndTurn(S);")
rep("  np: b => { st.np = +b.dataset.k; S0.save(); newGame(); }, lv: b => { st.level = b.dataset.k; S0.save(); bars(); }, len: b => { st.short = b.dataset.k === '1'; S0.save(); newGame(); }",
    "  np: b => { if (onl()) return; st.np = +b.dataset.k; S0.save(); newGame(); }, lv: b => { if (onl()) return; st.level = b.dataset.k; S0.save(); bars(); },\n  len: b => { if (sh.net) { ui.toast('Online, the host picked the game length.', 2200); return; } st.short = b.dataset.k === '1'; S0.save(); newGame(); if (typeof Online !== 'undefined') Online.refresh(); }")
rep("    if (S.phase === 'attack' && sel >= 0) tintDraw(g, adj[sel].filter(x => S.owner[x] !== 0),", "    if (S.phase === 'attack' && sel >= 0) tintDraw(g, adj[sel].filter(x => S.owner[x] !== ME),")
rep("/* ---------- screen bits ---------- */", ADAPT + "/* ---------- screen bits ---------- */")
rep("newGame();\nKIT.hook({\n", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, get G() { return G; }, get me() { return ME; }, get netOver() { return netOver; }, get autoQ() { return autoQ; }, enc: cqEnc, send: m => netSend(m), auto: () => (sh.net ? netAuto() : null),\n")
# html
rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>\n    <button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
rep('  <div class="tbar"><span class="kl">Players:</span><span id="npBar"></span></div>', '  <div class="tbar keep"><span class="kl">Play:</span><span id="oppBar"></span></div>\n  <div class="tbar"><span class="kl">Players:</span><span id="npBar"></span></div>')
rep('<div class="tbar"><span class="kl">Game length:</span>', '<div class="tbar keep"><span class="kl">Game length:</span>')
rep('    <h3>Setting up</h3>', '    <p><b>🌐 2 players, online:</b> you against one friend on another phone or computer (share the QR code or link). Blue goes first; the host picks the game length. The server deals the map and rolls every battle, so nobody can fake the dice. Colours swap every rematch.</p>\n    <h3>Setting up</h3>')
st0 = html.index("/* Conquest map projection"); st0 = html.rfind('<script>\n', 0, st0)
html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')
if not dry: open(p, 'w', encoding='utf-8').write(html)
print('patched:', p)
