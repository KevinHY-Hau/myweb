#!/usr/bin/env python3
"""Server rules for the older "KIT" chapters (36 Draughts, 37 Jungle Chess, 38 Shogi ...), whose rules code is plain functions in the page.
   usage: python3 tools/make_engine_kit.py <chapter index.html> chNN <draughts|jungle|shogi|go|chess|aeroplane|cc|backgammon|mancala|ur|shatranj|dama|tafl|senet|conquest|tycoon> worker/src/games/chNN.js
   It copies the page's own rules (everything before "the computer player") and wraps them in the ENGINE interface the server uses.
   A move on the wire is its position (0, 1, 2 ...) in the list of legal moves, which both sides build with the same code."""
import re, sys
src, gid, kind, out = sys.argv[1:5]
html = open(src, encoding='utf-8').read()
if kind == 'go':
    st = html.index('const GO_E = 0'); st = html.rfind('<script>\n', 0, st) + len('<script>\n'); mk = html.index('/* Go. go.js has the rules', st)      # rules and computer player come first; the board and game flow start at this comment
elif kind == 'chess':
    mk = html.index('/* ---------- the computer ---------- */'); st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
elif kind in ('shatranj', 'dama'):
    mk = html.index('/* ---------- evaluation ---------- */' if kind == 'shatranj' else '/* ---------- evaluation and search ---------- */'); st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
elif kind == 'conquest':
    mk = st = 0
elif kind == 'tycoon':
    mk = html.index('/* ---------- computer players ---------- */'); st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
elif kind == 'senet':
    mk = html.index('/* ---------- computer ---------- */'); st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
elif kind in ('aeroplane', 'mancala', 'cc', 'backgammon', 'ur', 'tafl'):
    mk = html.index('/* ---------- the computer ---------- */'); st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
else:
    mk = html.index('/* ---------- the computer player ---------- */')
    st = html.rfind('<script>\n', 0, mk) + len('<script>\n')
rules = html[st:mk].rstrip() + '\n'
if kind == 'conquest':     # the map data (names, blocs, the fixed neighbour table) + the rules + the online moves; no pixels, no painting
    d0 = html.index('const CQ_REGIONS = ['); d1 = html.index('\n', html.index('const CQ_ADJ = ')) + 1
    r0 = html.index('/* Conquest: rules and computer players'); r1 = html.index('/* ---------- computer players ---------- */')
    rules = "'use strict';\n" + html[d0:d1] + 'const cqAdj = () => CQ_ADJ;\n' + html[r0:r1].rstrip() + '\n'
    rules = rules.replace("(typeof module !== 'undefined') ? require('./cqmap.js') : ", '')     # no require() on the server: the bundler would look for the file
    assert 'require(' not in rules
W = {
'tycoon': ("""
  // Food Court Empire online: 2 players, Blue (side 0, first) against Red (side 1). One number per action (see tcEnc in the rules above).
  // 99 = "roll": the SERVER answers with 1e9 + a random number, which shuffles the card decks at the start and throws the two dice after that.
  const CHANCE = TC_OM.CHANCE;
  function newGame(opts) { return { g: tcOnNew(opts), turn: 0, over: false, winner: null }; }
  function play(s, m) { tcOnPlay(s.g, m); const S = s.g.S; s.turn = S ? S.cur : 0; if (S && S.phase === 'over') { s.over = true; s.winner = S.winner; } return s; }
  const chance = rnd => TC_OM.RAND + Math.floor((rnd ? rnd() : Math.random()) * 4294967296);
  const clone = s => ({ g: { S: s.g.S ? JSON.parse(JSON.stringify(s.g.S)) : null, short: s.g.short, names: null }, turn: s.turn, over: s.over, winner: s.winner });
  function isLegal(s, m) { if (s.over || !Number.isSafeInteger(m)) return false; if (m === CHANCE) return tcOnRoll(s.g); if (m >= TC_OM.RAND) return false; try { play(clone(s), m); return true; } catch (e) { return false; } }
  function legal(s) {                     // a sample of the allowed actions (enough for tests); the server checks a move with isLegal
    if (s.over) return []; const S = s.g.S; if (!S) return [CHANCE]; const out = [], p = S.cur;
    if (S.phase === 'roll') out.push(CHANCE); for (const k of [1, 2, 3, 4, 5, 6]) out.push(tcEnc(k));
    for (const i of tcOwned(S, p)) out.push(tcEnc(10, i), tcEnc(11, i), tcEnc(12, i), tcEnc(13, i));
    return out.filter(m => isLegal(s, m));
  }
""", '{"short": [true, false]}', '{"short": true}'),
'conquest': ("""
  // Conquest online: 2 players, Blue (side 0, goes first) against Red (side 1). One number per action (see cqEnc in the rules above).
  // 99 = "deal / roll now": the SERVER answers with 8e9 + a random number, which deals the map at the start and rolls the dice of the attack just aimed.
  const CHANCE = CQ_OM.CHANCE;
  function newGame(opts) { return { g: cqOnNew(opts), turn: 0, over: false, winner: null }; }
  function play(s, m) { cqOnPlay(s.g, m); const S = s.g.S; s.turn = S ? S.turn : 0; if (S && S.phase === 'over') { s.over = true; s.winner = S.winner; } return s; }
  const chance = rnd => CQ_OM.RAND + Math.floor((rnd ? rnd() : Math.random()) * 4294967296);
  const clone = s => ({ g: { S: s.g.S ? cqClone(s.g.S) : null, short: s.g.short, pa: s.g.pa ? Object.assign({}, s.g.pa) : null }, turn: s.turn, over: s.over, winner: s.winner });
  function isLegal(s, m) { if (s.over || !Number.isSafeInteger(m)) return false; if (m === CHANCE) return cqOnChance(s.g); if (m >= CQ_OM.RAND) return false; try { play(clone(s), m); return true; } catch (e) { return false; } }
  function legal(s) {                     // a sample of the allowed actions (enough for tests); the server checks a move with isLegal
    if (s.over) return []; const g = s.g; if (cqOnChance(g)) return [CHANCE]; const S = g.S, out = [], p = S.turn;
    if (S.moveIn) { for (let n = S.moveIn.min; n <= S.moveIn.max; n++) out.push(cqEnc(4, 0, n)); return out; }
    if (S.phase === 'setup' || S.phase === 'reinforce') { for (let t = 0; t < CQ_N; t++) if (S.owner[t] === p) { out.push(cqEnc(1, t, 1)); if (S.pool > 1) out.push(cqEnc(1, t, S.pool)); } return out; }
    if (S.phase === 'attack') { for (const [f, t] of cqAttackList(S)) out.push(cqEnc(3, f * 64 + t, 0), cqEnc(3, f * 64 + t, 1)); out.push(cqEnc(5)); return out; }
    if (S.phase === 'fortify') { for (let f = 0; f < CQ_N; f++) if (S.owner[f] === p && S.arm[f] >= 2) for (let t = 0; t < CQ_N; t++) if (cqCanFortify(S, f, t)) out.push(cqEnc(6, f * 64 + t, S.arm[f] - 1)); out.push(cqEnc(7)); return out; }
    return out;
  }
""", '{"short": [false, true]}', '{"short": false}'),
'senet': ("""
  // Senet online: Light (side 0, starts) against Dark (side 1). A move on the wire: 100 = "throw the sticks" (the SERVER throws them); 0, 1, 2 ... = which of the legal moves.
  // The server stores a throw as 200 + the number thrown (1..5; no marked side counts 5), so a replay of the move list gives the same game.
  const CHANCE = 100;
  function newGame(opts) { return { S: snNew({ prot: !opts || String(opts.prot) !== 'false' }), pend: null, turn: 0, over: false, winner: null }; }
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && (s.pend ? m >= 0 && m < s.pend.length : m === CHANCE);
  const legal = s => (s.over ? [] : s.pend ? s.pend.map((_, i) => i) : [CHANCE]);
  const chance = rnd => { let k = 0; for (let i = 0; i < 4; i++) if ((rnd ? rnd() : Math.random()) < .5) k++; return 200 + snRollOf(k); };
  function play(s, m) {
    const S = s.S;
    if (m >= 200) {
      const r = m - 200; if (s.pend || r < 1 || r > 5 || s.over) throw new Error('bad throw');
      S.roll = r; const L = snMoves(S, r); if (!L.length) snPass(S); else s.pend = L;
    } else {
      if (!s.pend || !s.pend[m]) throw new Error('bad move'); snPlay(S, s.pend[m]); s.pend = null;
      if (S.over) { s.over = true; s.winner = S.winner; }
    }
    s.turn = S.turn; return s;
  }
""", '{"prot": [true, false]}', '{"prot": true}'),
'tafl': ("""
  // Tafl online: the attackers are side 0 (they move first), the defenders side 1. A move on the wire is its position in the list of legal moves.
  // The host picks the game (Brandubh, Tablut, Fetlar or Copenhagen). Repetition: the third time a position comes up, as on the page.
  function newGame(opts) { const v = TF_IDS.includes(opts && opts.v) ? opts.v : 'copenhagen'; const S = tfNew(v); return { S, reps: { [tfKey(S)]: 1 }, turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : tfLegal(s.S).map((_, i) => i));
  function play(s, i) {
    const m = tfLegal(s.S)[i]; if (m === undefined) throw new Error('bad move'); s.S = tfApply(s.S, m); const k = tfKey(s.S); s.reps[k] = (s.reps[k] || 0) + 1; s.turn = s.S.turn === 1 ? 0 : 1;
    let r = s.S.res; if (!r && s.reps[k] >= 3) { r = tfRepeat(s.S); s.S.res = r; }
    if (r) { s.over = true; s.winner = r.winner === 0 ? -1 : r.winner === 1 ? 0 : 1; }
    return s;
  }
""", '{"v": ["brandubh", "tablut", "fetlar", "copenhagen"]}', '{"v": "copenhagen"}'),
'ur': ("""
  // Royal Game of Ur online: Blue (side 0) against Orange (side 1). A move on the wire: 100 = "throw the dice" (the SERVER throws them); 0, 1, 2 ... = which of the legal moves.
  // The server stores a throw as 200 + the number thrown (0..4), so a replay of the move list gives the same game.
  const CHANCE = 100;
  function newGame(opts) { const o = { pieces: +(opts && opts.pieces) === 5 ? 5 : 7, exact: !opts || String(opts.exact) !== 'false' }; return { S: urNew(o), pend: null, turn: 0, over: false, winner: null }; }
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && (s.pend ? m >= 0 && m < s.pend.length : m === CHANCE);
  const legal = s => (s.over ? [] : s.pend ? s.pend.map((_, i) => i) : [CHANCE]);
  const chance = rnd => 200 + urThrow(rnd);
  function play(s, m) {
    const S = s.S;
    if (m >= 200) {
      const r = m - 200; if (s.pend || r < 0 || r > 4 || s.over) throw new Error('bad throw');
      S.roll = r; const L = urMoves(S, r); if (!L.length) urPass(S); else s.pend = L;
    } else {
      if (!s.pend || !s.pend[m]) throw new Error('bad move'); urPlay(S, s.pend[m]); s.pend = null;
      if (S.over) { s.over = true; s.winner = S.winner; }
    }
    s.turn = S.turn; return s;
  }
""", '{"pieces": [7, 5], "exact": [true, false]}', '{"pieces": 7, "exact": true}'),
'shatranj': ("""
  // Shatranj online: White is side 0. A move on the wire is its position in the list of legal moves. The host picks the stalemate rule.
  function newGame(opts) { shSetStaleLoss(!(opts && opts.stale === 'draw')); const S = shStart(); return { S, reps: { [shKey(S)]: 1 }, turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : shLegal(s.S).map((_, i) => i));
  function play(s, i) {
    const m = shLegal(s.S)[i]; if (!m) throw new Error('bad move'); s.S = shApply(s.S, m); const k = shKey(s.S); s.reps[k] = (s.reps[k] || 0) + 1; s.turn = s.S.turn === 1 ? 0 : 1;
    let r = shResult(s.S); if (!r.over && s.reps[k] >= 3) r = { over: true, winner: 0 };
    if (r.over) { s.over = true; s.winner = r.winner === 0 ? -1 : r.winner === 1 ? 0 : 1; }
    return s;
  }
""", '{"stale": ["loss", "draw"]}', '{"stale": "loss"}'),
'dama': ("""
  // Dama online: White is side 0. A move on the wire is its position in the list of legal moves (the biggest capture is compulsory, so the list is short).
  function newGame() { const S = dmStart(); return { S, reps: { [dmKey(S)]: 1 }, turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : dmLegal(s.S).map((_, i) => i));
  function play(s, i) {
    const m = dmLegal(s.S)[i]; if (!m) throw new Error('bad move'); s.S = dmApply(s.S, m); const k = dmKey(s.S); s.reps[k] = (s.reps[k] || 0) + 1; s.turn = s.S.turn === 1 ? 0 : 1;
    let r = dmResult(s.S); if (!r.over && s.reps[k] >= 3) r = { over: true, winner: 0 };
    if (r.over) { s.over = true; s.winner = r.winner === 0 ? -1 : r.winner === 1 ? 0 : 1; }
    return s;
  }
""", '{}', '{}'),
'mancala': ("""
  // Mancala online. A move on the wire is the pit number: 0..5 for the first player (side 0), 7..12 for the second. An extra turn simply leaves the turn where it is.
  const VS = ['kalah', 'oware', 'mangala'];
  function newGame(opts) { const v = VS.includes(opts && opts.v) ? opts.v : 'kalah', n = [3, 4, 5, 6].includes(+(opts && opts.seeds)) ? +opts.seeds : 4; return { S: mcNew(v, n), turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : mcMoves(s.S));
  function play(s, i) {
    if (!mcMoves(s.S).includes(i)) throw new Error('bad move'); mcPlay(s.S, i); s.turn = s.S.turn;
    if (s.S.over) { s.over = true; s.winner = s.S.draw ? -1 : s.S.winner; }
    return s;
  }
""", '{"v": ["kalah", "oware", "mangala"], "seeds": [3, 4, 5, 6]}', '{"v": "kalah", "seeds": 4}'),
'cc': ("""
  // Chinese checkers online: two players in opposite corners. A move on the wire is  from * 121 + to ; the hops in between are worked out by ccReach.
  // A game that is still going after CAP moves is stopped: most marbles home wins. A player who is completely boxed in misses the turn.
  const CAP = 600;
  function newGame(opts) { const n = +(opts && opts.pcs) === 15 ? 15 : 10, rule = opts && opts.rule === 'short' ? 'short' : 'long'; return { S: ccNew(2, n, rule), turn: 0, over: false, winner: null }; }
  const path = (s, m) => { const f = Math.floor(m / CC_N), t = m % CC_N; return s.S.owner[f] === s.S.turn ? ccReach(s.S, f).get(t) : undefined; };
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && m >= 0 && m < CC_N * CC_N && !!path(s, m);
  const legal = s => (s.over ? [] : ccMoves(s.S, s.S.turn).map(m => m.from * CC_N + m.to));
  function play(s, m) {
    const S = s.S, p = path(s, m); if (s.over || !p) throw new Error('bad move');
    ccPlay(S, { from: Math.floor(m / CC_N), to: m % CC_N, path: p });
    if (S.winner >= 0) { s.over = true; s.winner = S.winner; }
    else if (S.moves >= CAP) { const a = ccInTarget(S, 0), b = ccInTarget(S, 1); s.over = true; s.winner = a === b ? -1 : a > b ? 0 : 1; }
    else if (!ccMoves(S, S.turn).length) S.turn = (S.turn + 1) % 2;
    s.turn = S.turn; return s;
  }
""", '{"pcs": [10, 15], "rule": ["long", "short"]}', '{"pcs": 10, "rule": "long"}'),
'backgammon': ("""
  // Backgammon, Plakoto and Fevga online: White (side 0) against Black (side 1). No doubling cube.
  // Wire: 100 = "throw the dice" (the SERVER throws them and stores 200 + first * 10 + second); 1000 + (from * 25 + to) * 6 + (die - 1) = one checker step.
  // Twelve throws in a row without a move for either side end the game as a tie.
  // The opening throw is asked for by White: equal dice are thrown again, the higher die starts and plays both dice. A turn ends by itself when no step is left.
  const CHANCE = 100, VS = ['std', 'pla', 'fev'];
  const enc = m => 1000 + (m.f * 25 + m.t) * 6 + (m.d - 1);
  function newGame(opts) { const v = VS.includes(opts && opts.v) ? opts.v : 'std'; return { S: bgNew(v, { cube: false }), ph: 'open', idle: 0, turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : s.ph !== 'move' ? [CHANCE] : bgLegal(s.S).map(enc));
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && legal(s).includes(m);
  const chance = rnd => 200 + (1 + Math.floor(rnd() * 6)) * 10 + (1 + Math.floor(rnd() * 6));
  function settle(s) {
    const S = s.S;
    if (S.over) { s.over = true; s.winner = S.draw ? -1 : S.winner; return; }
    if (!S.dice.length || !bgLegal(S).length) { bgEndTurn(S); s.ph = 'roll'; }
    s.turn = S.turn;
  }
  function play(s, m) {
    const S = s.S; if (s.over) throw new Error('over');
    if (m >= 200 && m < 300) {
      const a = Math.floor((m - 200) / 10), b = (m - 200) % 10; if (s.ph === 'move' || a < 1 || a > 6 || b < 1 || b > 6) throw new Error('bad throw');
      if (s.ph === 'open') { if (a === b) { S.roll = [a, b]; return s; } S.turn = a > b ? 0 : 1; }
      bgSetRoll(S, a, b); s.ph = 'move'; settle(s);
      if (s.ph === 'roll' && ++s.idle >= 12) { s.over = true; s.winner = -1; }     // twelve throws in a row with no move for either side (both stuck, e.g. both Plakoto mothers pinned): a tie
    } else {
      const mv = s.ph === 'move' ? bgLegal(S).find(x => enc(x) === m) : null; if (!mv) throw new Error('bad move');
      bgApply(S, { f: mv.f, t: mv.t, d: mv.d }); s.idle = 0; settle(s);
    }
    return s;
  }
""", '{"v": ["std", "pla", "fev"]}', '{"v": "std"}'),
'chess': ("""
  // Chess Variants online. Wire: a move is  m * 2 + (1 if the secret piece moves as what it really is), where m is the chess engine's own move number.
  // White is side 0 (moves first). The server holds the secret pieces; each player is only ever told their own (see view / extra / endInfo).
  const mulberry = a => () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const STARTS = ['standard', '960'], SECRETS = ['off', 'q', 'r', 'b', 'n', 'random'];
  const enc = mv => mv.m * 2 + (mv.reveal ? 1 : 0);
  function newGame(opts, seed) {
    const rnd = mulberry(seed | 0), start = STARTS.includes(opts && opts.start) ? opts.start : 'standard', secret = SECRETS.includes(opts && opts.secret) ? opts.secret : 'off';
    const fen = vStartFen(start, rnd), sec = vAssignSecret(fen, secret, rnd), S = { fen, sec };
    return { S, fen0: fen, sec0: vCopySec(sec), keys: [vPosKey(S)], xs: [], turn: 0, over: false, winner: null, why: '' };
  }
  const legal = s => (s.over ? [] : vLegal(s.S).map(enc));
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && legal(s).includes(m);
  function play(s, m) {
    const mv = vLegal(s.S).find(x => enc(x) === m); if (!mv) throw new Error('bad move');
    const r = vPlay(s.S, mv); s.S = { fen: r.fen, sec: r.sec };
    const x = {}; if (mv.reveal) x.rv = mv.type; if (r.info.revealType === 'promo') x.pr = 1; if (r.info.capturedSecret) x.cs = r.info.capturedSecret;
    s.xs.push(Object.keys(x).length ? x : 0);
    s.turn = vSide(s.S.fen) === 'w' ? 0 : 1;
    const st = vStatus(s.S), key = vPosKey(s.S); s.keys.push(key);
    if (st.over) { s.over = true; s.why = st.kind; s.winner = st.winner === 'w' ? 0 : st.winner === 'b' ? 1 : -1; }
    else if (s.keys.filter(k => k === key).length >= 3) { s.over = true; s.why = 'repetition'; s.winner = -1; }
    return s;
  }
  const view = (s, side) => ({ fen: s.fen0, sec: s.sec0[side === 0 ? 'w' : 'b'] || null, xs: s.xs });     // everything that player may know about the game so far
  const extra = s => s.xs[s.xs.length - 1] || 0;                                                       // public notes on the last move
  const endInfo = s => (s.over ? { why: s.why, sec: s.S.sec } : { why: 'resign', sec: s.S.sec });      // when a game ends, the secrets still on the board are shown to both
""", '{"start": ["standard", "960"], "secret": ["off", "q", "r", "b", "n", "random"]}', '{"start": "standard", "secret": "off"}'),
'aeroplane': ("""
  // two players online: Red (side 0) against Blue (side 1). A move on the wire: 100 = "throw the die" (the SERVER throws it); 0, 1, 2 ... = which plane move.
  // The server stores a throw as 200 + the number thrown, so a replay of the move list gives the same game.
  const CHANCE = 100, sideOfSeat = p => (p === 0 ? 0 : 1);
  function newGame(opts) {
    const o = { takeoff: opts && opts.takeoff === 'even' ? 'even' : 'six', penalty: !opts || opts.penalty !== false, flyJump: !!(opts && opts.flyJump) };
    return { S: aeNew([0, 2], o), pend: null, turn: 0, over: false, winner: null };
  }
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && (s.pend ? m >= 0 && m < s.pend.length : m === CHANCE);
  const legal = s => (s.over ? [] : s.pend ? s.pend.map((_, i) => i) : [CHANCE]);
  const chance = rnd => 201 + Math.floor(rnd() * 6);          // 201..206 = a throw of 1..6
  function play(s, m) {
    const S = s.S;
    if (m >= 200) {
      const r = m - 200; if (s.pend || r < 1 || r > 6 || s.over) throw new Error('bad throw');
      const res = aeThrow(S, r);
      if (res.penalty) s.pend = null; else if (!res.moves.length) { aePass(S); s.pend = null; } else s.pend = res.moves;
    } else {
      if (!s.pend || !s.pend[m]) throw new Error('bad move'); aePlay(S, s.pend[m]); s.pend = null;
      if (S.winner >= 0) { s.over = true; s.winner = sideOfSeat(S.winner); }
    }
    s.turn = sideOfSeat(S.turn); return s;
  }
""", '{"takeoff": ["six", "even"], "penalty": [true, false], "flyJump": [false, true]}', '{"takeoff": "six", "penalty": true, "flyJump": false}'),
'go': ("""
  const SIZES = [5, 7, 9, 13, 19];
  const komiOf = (n, h) => ((h >= 2 && n >= 9) ? 0.5 : ({ 5: 0.5, 7: 5.5, 9: 7, 13: 7.5, 19: 7.5 }[n] || 7));
  function newGame(opts) {
    const n = SIZES.includes(+(opts && opts.size)) ? +opts.size : 9, h0 = +(opts && opts.handicap), hc = (n >= 9 && h0 >= 2 && h0 <= 9) ? h0 : 0, H = goHandicap(n, hc);
    const S = goNew(n); for (const [x, y] of H) goPlay(S, goPt(S, x, y), 1);
    S.ko = -1; S.pass = 0; S.moves = 0; S.caps = [0, 0, 0]; S.last = -1; S.turn = H.length ? 2 : 1;
    return { S, n, first: S.turn, komi: komiOf(n, hc), seen: new Set([goKey(S)]), turn: 0, over: false, winner: null };
  }
  // a move on the wire: 0 = pass, else 1 + y * n + x  (x, y counted from 0)
  const ptOf = (s, m) => (m === 0 ? -1 : goPt(s.S, (m - 1) % s.n, Math.floor((m - 1) / s.n)));
  const tryMove = (s, m) => { const p = ptOf(s, m); if (p < 0) { const T = goClone(s.S); goPlay(T, -1, T.turn); return T; } return goTry(s.S, p, s.S.turn, s.seen); };
  const isLegal = (s, m) => !s.over && Number.isSafeInteger(m) && m >= 0 && m <= s.n * s.n && !!tryMove(s, m);
  const legal = s => { const L = []; if (!s.over) for (let m = 0; m <= s.n * s.n; m++) if (isLegal(s, m)) L.push(m); return L; };
  function play(s, m) {
    const T = tryMove(s, m); if (!T) throw new Error('bad move'); s.S = T; s.seen.add(goKey(T)); s.turn = T.turn === s.first ? 0 : 1;
    if (T.pass >= 2) {                                       // two passes in a row: area scoring, every stone left on the board counts as alive
      const a = goArea(T, new Uint8Array(T.W * T.W)), d = a.diff - s.komi, side = c => (c === s.first ? 0 : 1);
      s.over = true; s.winner = d > 0 ? side(1) : d < 0 ? side(2) : -1;
    }
    return s;
  }
""", '{"size": [5, 7, 9, 13, 19], "handicap": [0, 2, 3, 4, 5, 6, 7, 8, 9]}', '{"size": 9, "handicap": 0}'),
'draughts': ("""
  const SIZES = [6, 8, 10, 12];
  function newGame(opts) { const n = SIZES.includes(+(opts && opts.size)) ? +opts.size : 8; return { S: dkNew(n, !!opts && opts.rules === 'flying'), turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : dkMoves(s.S).map((_, i) => i));
  function play(s, i) {
    const m = dkMoves(s.S)[i]; if (!m) throw new Error('bad move'); dkMake(s.S, m); s.turn = s.S.turn === 1 ? 0 : 1;
    if (!dkMoves(s.S).length) { s.over = true; s.winner = 1 - s.turn; } else if (s.S.half >= 80) { s.over = true; s.winner = -1; }
    return s;
  }
""", '{"size": [6, 8, 10, 12], "rules": ["classic", "flying"]}', '{"size": 8, "rules": "classic"}'),
'jungle': ("""
  function newGame() { return { S: jgNew(), turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : jgMoves(s.S).map((_, i) => i));
  function play(s, i) {
    const m = jgMoves(s.S)[i]; if (!m) throw new Error('bad move'); jgMake(s.S, m); s.turn = s.S.turn === 1 ? 0 : 1;
    if (s.S.win) { s.over = true; s.winner = s.S.win === 1 ? 0 : 1; } else if (!jgMoves(s.S).length) { s.over = true; s.winner = 1 - s.turn; } else if (s.S.half >= 100) { s.over = true; s.winner = -1; }
    return s;
  }
""", '{}', '{}'),
'shogi': ("""
  function newGame() { const S = sgNew(); return { S, keys: [sgKey(S)], turn: 0, over: false, winner: null }; }
  const legal = s => (s.over ? [] : sgLegal(s.S).map((_, i) => i));
  function play(s, i) {
    const m = sgLegal(s.S)[i]; if (m === undefined) throw new Error('bad move'); sgMake(s.S, m); s.keys.push(sgKey(s.S)); s.turn = s.S.turn === 1 ? 0 : 1;
    const k = s.keys[s.keys.length - 1];
    if (!sgLegal(s.S).length) { s.over = true; s.winner = 1 - s.turn; } else if (s.keys.filter(x => x === k).length >= 4) { s.over = true; s.winner = -1; } else if (s.S.ply >= 500) { s.over = true; s.winner = -1; }
    return s;
  }
""", '{}', '{}'),
}
wrap, opts, defs = W[kind]
body = ''.join('  ' + l + '\n' if l.strip() else '\n' for l in rules.split('\n')[:-1])
js = ('/* GENERATED by tools/make_engine_kit.py from %s (chapter %s). Do not edit by hand. */\n' % (src.split('/')[-2], gid) +
      'export default function ENGINE(isWorker) {\n' + body + wrap + '  return { newGame, play, legal' + (', isLegal' if kind in ('go', 'aeroplane', 'chess', 'cc', 'backgammon', 'ur', 'senet', 'conquest', 'tycoon') else '') + (', CHANCE, chance' if kind in ('aeroplane', 'backgammon', 'ur', 'senet', 'conquest', 'tycoon') else '') + (', view, extra, endInfo' if kind == 'chess' else '') + ' };\n}\n' +
      'export const OPTS = %s;\nexport const DEFAULTS = %s;\n' % (opts, defs))
open(out, 'w', encoding='utf-8').write(js); print('wrote', out, len(js), 'bytes')
