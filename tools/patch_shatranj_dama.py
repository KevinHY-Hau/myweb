#!/usr/bin/env python3
"""Adds "2 players, online" to chap49 (Shatranj) and chap50 (Dama). usage: python3 tools/patch_shatranj_dama.py <games folder> [--dry]   (safe to run twice)
   A move on the wire is its position in the page's own list of legal moves; the server (worker/src/games/chNN.js) checks it with the same rules.
   White is the first player; Black sees the board turned round. Shatranj: the host's stalemate rule (Settings) is used for both players."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
CH = {
 'chap49': dict(title='Shatranj', legal='shLegal', apply='shApply', key='shKey', name='shName', result='shResult', lastto='m.t', clear='sel = -1;', anchor='const SH = { P: 1',
   status="(shInCheck(S) ? 'Check! ' : '') + (S.turn === me ? 'Your move' : 'Your friend’s move')",
   why="{ mate: 'Checkmate.', stalemate: 'Stalemate: in the classical rule the stalemated king loses.', 'stalemate-draw': 'Stalemate: a draw.', bare: 'Bare king: all the other pieces are gone.', 'bare-draw': 'Both sides are down to a bare king, so it is a draw.', moves: '120 plies without a capture or pawn move.', repetition: 'The same position came up three times.' }",
   opts="{ stale: st.stale === 'draw' ? 'draw' : 'loss' }", setopts="st.stale = o.stale === 'draw' ? 'draw' : 'loss'; shSetStaleLoss(st.stale === 'loss');",
   optdefs="[{ id: 'stale', label: 'Stalemate', options: [['loss', 'the stalemated player loses'], ['draw', 'a draw']] }]"),
 'chap50': dict(title='Dama', legal='dmLegal', apply='dmApply', key='dmKey', name='dmName', result='dmResult', lastto='m.path[m.path.length - 1]', clear='sel = -1; prefix = [];', anchor='const DR = [-1, 1, 0, 0]',
   status="(S.turn === me ? 'Your move' + (mustCap() ? ' — you must capture' + (L[0].caps.length > 1 ? ' (the most pieces: ' + L[0].caps.length + ')' : '') + '!' : '') : 'Your friend’s move')",
   why="{ wiped: 'Every piece was captured.', blocked: 'No legal move left.', moves: '100 plies without a capture or man move.', repetition: 'The same position came up three times.' }",
   opts='{}', setopts='', optdefs='[]'),
}
def adapter(c):
    return """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server keeps the moves and checks them) ---------- */
function pmH(m) {                                                    // a move chosen on this screen: online it is played when the server sends it back
  if (!sh.net) return doMove(m);
  const i = L.indexOf(m); if (i < 0 || sh.busy || over || S.turn !== me) return; %(clear)s sh.net.send(i);
}
Object.assign(sh, {
  cfg: { title: '%(title)s', optionDefs: %(optdefs)s, status: () => %(status)s,
    winText: () => (%(why)s)[res && res.why] || '', drawText: '', endDelay: 600 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, list) {                                                // (re)build the game from the server's move list
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; newGame();
    for (const i of list) { const m = %(legal)s(S)[i]; if (!m) break; log.push(%(name)s(S, m)); last = { f: m.f, t: %(lastto)s }; S = %(apply)s(S, m); const k = %(key)s(S); reps[k] = (reps[k] || 0) + 1; sh.moves.push(i); }
    L = %(legal)s(S); res = %(result)s(S); if (res.over) over = true; hud(); moveList(); setMsg(turnMsg()); sh.net.status();
  },
  doMove(i) { const m = L[i]; if (!m) return; sh.moves.push(i); doMove(m); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return 'two'; }, set mode(v) { }, get opts() { return %(opts)s; }, set opts(o) { %(setopts)s } } },
  state: { value: { get turn() { return S.turn === 1 ? 0 : 1; }, get over() { return over; }, set over(v) { if (v) { over = true; sel = -1; } }, winner: null } }
});

""" % c

def patch(name, c, html):
    def rep(old, new, count=1, regex=False):
        nonlocal html
        found = len(re.findall(old, html, re.M)) if regex else html.count(old)
        if found != count: raise SystemExit('%s: expected %d of %r, found %d' % (name, count, old[:70], found))
        html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
    rep("let TS = 1, S, hist = [],", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nconst onl = () => !!sh.net || (typeof Online !== 'undefined' && Online.active());   // online, or setting an online game up\nlet TS = 1, S, hist = [],")
    rep("const cpu = () => st.opp === 'cpu';", "const bot = () => st.opp === 'cpu' && !sh.net;            // playing the computer\nconst cpu = () => st.opp === 'cpu' || !!sh.net;           // \"you against one opponent\": the computer, or a friend online")
    rep("const human = () => !over && (!cpu() || S.turn === me);", "const human = () => !over && !sh.busy && (!cpu() || S.turn === me);")
    rep("me = st.colour === 'random' ?", "me = sh.net ? (sh.human === 0 ? 1 : -1) : st.colour === 'random' ?")
    rep("'The computer is thinking…'", "(sh.net ? 'Your friend is thinking…' : 'The computer is thinking…')")
    rep("if (cpu() && S.turn !== me) {", "if (bot() && S.turn !== me) {")
    rep("function endGame() {\n", "function endGame() {\n  if (sh.net) { sh.net.finish(); return; }                           // online: the server decides the end\n")
    rep("function undo() {\n  if (!hist.length) return;", "function undo() {\n  if (sh.net || !hist.length) return;")
    rep("function showHint() { if (!human()) return;", "function showHint() { if (sh.net || !human()) return;")
    rep("const setMsg = t => { $('msg').textContent = t; };", "const setMsg = t => { KIT.setText($('msg'), t); };")
    rep("(S.turn === me ? 'You' : 'Computer')", "(S.turn === me ? 'You' : sh.net ? 'Friend' : 'Computer')")
    rep("function rec() { $('recLine').textContent = cpu() ?", "function rec() { if (sh.net) { KIT.setText($('recLine'), sh.net.line()); return; } $('recLine')._t = null; $('recLine').textContent = cpu() ?")
    rep("mk('oppBar', [['cpu', '🤖 Computer'], ['two', '👥 Pass and play']], st.opp, 'opp');", "mk('oppBar', [['cpu', '🤖 Computer'], ['two', '👥 Pass and play'], ['net', '🌐 2 players, online']], onl() ? 'net' : st.opp, 'opp');")
    rep("$('colRow').style.display = cpu() ? '' : 'none'; $('lvBar').parentNode.style.display = cpu() ? '' : 'none';", "$('colRow').style.display = bot() && !onl() ? '' : 'none'; $('lvBar').parentNode.style.display = bot() && !onl() ? '' : 'none';")
    rep("hint: showHint, undo, restart: newGame,", "hint: showHint, undo, restart: () => (sh.net ? sh.net.again() : newGame()),")
    rep("opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); },", "opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) { Online.open(); bars(); } return; } if (onl()) Online.leave(); st.opp = k; S0.save(); newGame(); },")
    rep("col: b => { st.colour = b.dataset.k; S0.save(); newGame(); }", "col: b => { if (onl()) return; st.colour = b.dataset.k; S0.save(); newGame(); }")
    if name == 'chap49':
        rep("'The computer’s'", "(sh.net ? 'Your friend’s' : 'The computer’s')")
        rep("A.beep(160, .12, 'square', .1); return; } doMove(m);\n}", "A.beep(160, .12, 'square', .1); return; } pmH(m);\n}")
        rep("() => { shSetStaleLoss(st.stale === 'loss'); S0.save(); hud(); });", "() => { if (!sh.net) shSetStaleLoss(st.stale === 'loss'); S0.save(); hud(); if (typeof Online !== 'undefined') Online.refresh(); });   // online the host's rule stays until the game is left")
    else:
        rep("if (fin.length === 1) return doMove(fin[0]);", "if (fin.length === 1) return pmH(fin[0]);")
        rep("if (done) return doMove(done);", "if (done) return pmH(done);")
    rep('<button class="btn sm" data-act="undo" type="button">↩ Undo</button>', '<button class="btn sm" id="bUndo" data-act="undo" type="button">↩ Undo</button>')
    rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>')
    rep('<button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
    rep('<div class="tbar"><span class="kl">Play:</span>', '<div class="tbar keep"><span class="kl">Play:</span>')
    rep("/* ---------- input ---------- */", adapter(c) + "/* ---------- input ---------- */")
    rep(r"^newGame\(\);\nKIT\.hook\(\{", "newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, pick: i => { const m = L[i]; if (m) pmH(m); return !!m; }, get nL() { return L.length; },", regex=True)
    st0 = html.index(c['anchor']); st0 = html.rfind('<script>\n', 0, st0)
    html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
    return html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>')

for name, c in CH.items():
    p = os.path.join(folder, name, 'index.html')
    if not os.path.exists(p): continue
    h = open(p, encoding='utf-8').read()
    if 'online.js' in h: print('already patched:', p); continue
    new = patch(name, c, h)
    if not dry: open(p, 'w', encoding='utf-8').write(new)
    print('patched:', p)
