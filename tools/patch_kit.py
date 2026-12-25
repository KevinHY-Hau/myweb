#!/usr/bin/env python3
"""Adds "2 players, online" to the older KIT chapters (36 Draughts, 37 Jungle Chess, 38 Shogi).
   usage: python3 tools/patch_kit.py <games folder> [--dry]      (patches chap36, chap37, chap38 inside it; safe to run twice)
   The page keeps its own drawing and rules. A small adapter ("sh") lets the shared ../online.js talk to it; a move on the wire is its
   position in the page's own list of legal moves, and the server (worker/src/games/chNN.js) checks it with the same rules."""
import re, sys, os
folder = sys.argv[1]; dry = '--dry' in sys.argv
CH = {
 'chap36': dict(title='Draughts', gen='dkMoves', make="dkMake(S, m); last = { f: m.f, to: m.p[m.p.length - 1] }; movesPlayed++;", clear='sel = -1; selPath = [];',
   status="(S.turn === me ? 'Your move' : 'Your friend’s move') + (S.turn === me && LM.length && LM[0].c.length ? ' — you must capture!' : '')",
   win='The other side has no pieces or no moves left.', draw='40 moves each without a capture or a man moving.',
   opts="{ get size() { return +st.size; }, set size(v) { st.size = +v; }, get rules() { return st.rules; }, set rules(v) { st.rules = v; } }",
   optdefs="[{ id: 'size', label: 'Board', options: [[6, '6×6'], [8, '8×8'], [10, '10×10'], [12, '12×12']] }, { id: 'rules', label: 'Rules', options: [['classic', 'Classic'], ['flying', 'Flying kings']] }]"),
 'chap37': dict(title='Jungle Chess', gen='jgMoves', make="jgMake(S, m); last = { f: m.f, to: m.t }; movesPlayed++;", clear='sel = -1;',
   status="(note ? note + ' ' : '') + (S.turn === me ? 'Your move' : 'Your friend’s move')",
   win='A piece reached the den, or the other side has no move.', draw='50 moves each without a capture.', opts='{}', optdefs='[]'),
 'chap38': dict(title='Shogi', gen='sgLegal', make="const d = sgDecode(m); sgMake(S, m); last = { f: d.drop ? -1 : d.f, to: d.t }; movesPlayed++; keys.push(sgKey(S));", clear='sel = null; pend = null; O.hide(\'ovPromo\');',
   status="(note ? note + '  ' : '') + (inChk ? 'Check! ' : '') + (S.turn === me ? 'Your move' : 'Your friend’s move')",
   win='Checkmate, or the other side has no legal move.', draw='The same position four times, or a very long game.', opts='{}', optdefs='[]'),
}
OPP_OLD = "[['cpu', '🤖 vs computer'], ['two', '👥 2 players']].map(([k, t]) => '<button class=\"btn sm' + (st.opp === k ? ' on' : '')"
OPP_NEW = "[['cpu', '🤖 vs computer'], ['two', '👥 2 players, same device'], ['net', '🌐 2 players, online']].map(([k, t]) => '<button class=\"btn sm' + ((sh.net ? 'net' : st.opp) === k ? ' on' : '')"

def adapter(c):
    return """/* ---------- 2 players, online (the shared ../online.js talks to this "sh"; the server keeps the moves and checks them) ---------- */
function sendMove(m) { const i = LM.indexOf(m); if (i < 0) return; %(clear)s sh.net.send(i); }          // the move itself is played when the server echoes it back
function pmH(m) { if (sh.net) sendMove(m); else playMove(m); }
Object.assign(sh, {
  cfg: { title: '%(title)s', optionDefs: %(optdefs)s, status: () => %(status)s, winText: () => '%(win)s', drawText: '%(draw)s', endDelay: 700 },
  S: { save: () => S0.save() }, A, O, newGame, renderSetup: bars, after: () => hud(),
  reset(side, moves) {                                                // (re)build the game from the server's move list
    sh.human = side; sh.busy = false; sh.token++; sh.moves = []; newGame();
    for (const i of moves) { LM = %(gen)s(S); const m = LM[i]; if (m === undefined) break; %(make)s sh.moves.push(i); }
    nextTurn();
  },
  doMove(i) { if (anim) finishAnim(); const m = LM[i]; if (m === undefined) return; sh.moves.push(i); playMove(m); }
});
Object.defineProperties(sh, {
  st: { value: { get mode() { return st.opp === 'two' ? 'two' : 'ai'; }, set mode(v) { st.opp = v === 'two' ? 'two' : 'cpu'; }, get opts() { return %(opts)s; }, set opts(o) { Object.assign(this.opts, o); } } },
  state: { value: { get turn() { return S.turn === 1 ? 0 : 1; }, get over() { return over; }, set over(v) { over = !!v; }, winner: null } }
});

""" % c

def patch(name, c, html):
    n = [0]
    def rep(old, new, count=1, regex=False, opt=False):
        nonlocal html
        found = len(re.findall(old, html, re.M)) if regex else html.count(old)
        if found != count:
            if opt and found == 0: return
            raise SystemExit('%s: expected %d of %r, found %d' % (name, count, old[:70], found))
        html = re.sub(old, new, html, flags=re.M) if regex else html.replace(old, new)
    rep(r"^let S = null,", "const sh = { net: null, busy: false, moves: [], human: 0, token: 0 };\nlet S = null,", regex=True)
    rep("me = st.opp === 'cpu' ?", "me = sh.net ? (sh.human === 0 ? 1 : -1) : st.opp === 'cpu' ?")
    html = re.sub(r"'COMPUTER([^']*)'", lambda m: "(sh.net ? 'FRIEND' : 'COMPUTER') + '%s'" % m.group(1), html)
    rep(": 'Computer')", ": sh.net ? 'Friend' : 'Computer')")
    rep("$('recLine').textContent =", "if (!sh.net) $('recLine').textContent =")
    rep(OPP_OLD, OPP_NEW)
    rep("if (st.opp === 'cpu' && S.turn !== me) {", "if (sh.net) sh.net.status(); else if (st.opp === 'cpu' && S.turn !== me) {")
    rep("function finish(w, why) {\n", "function finish(w, why) {\n  if (sh.net) { sh.net.finish(); return; }                                // online: the server decides the end\n")
    rep("function undo() {\n", "function undo() {\n  if (sh.net) return;\n")
    rep("function hint() {\n", "function hint() {\n  if (sh.net) return;\n")
    rep("const canAct = () => !over && !anim && !thinking && ", "const canAct = () => !over && !anim && !thinking && !sh.busy && ")
    rep("restart: newGame,", "restart: () => (sh.net ? sh.net.again() : newGame()),")
    rep("opp: b => { st.opp = b.dataset.k; S0.save(); newGame(); }",
        "opp: b => { const k = b.dataset.k; if (k === 'net') { if (!sh.net) Online.open(); return; } if (sh.net || Online.active()) Online.leave(); st.opp = k; S0.save(); newGame(); }")
    rep("if (sideChanged) newGame();", "if (sideChanged && !sh.net) newGame();", opt=True)
    # the human's tap that completes a move
    if name == 'chap36':
        rep("if (done) playMove(done);", "if (done) pmH(done);")
        rep("size: b => { st.size", "size: b => { if (sh.net) return; st.size"); rep("rules: b => { st.rules", "rules: b => { if (sh.net) return; st.rules")
        rep("$('sizes').innerHTML = SIZES.map", "$('sizes').parentNode.style.display = $('rulesBar').parentNode.style.display = sh.net ? 'none' : ''; $('sizes').innerHTML = SIZES.map")
    elif name == 'chap37':
        rep("if (m) { playMove(m); return; }", "if (m) { pmH(m); return; }")
    else:
        rep("if (c.length === 1) return playMove(c[0]);", "if (c.length === 1) return pmH(c[0]);")
        rep("if (m != null) playMove(m); }", "if (m != null) pmH(m); }")
    # page markup
    rep('<button class="btn sm" data-act="restart" type="button">🔄 New game</button>', '<button class="btn sm" id="bNew" data-act="restart" type="button">🔄 New game</button>')
    rep('<button class="btn sm" data-act="undo" type="button">↩ Undo</button>', '<button class="btn sm" id="bUndo" data-act="undo" type="button">↩ Undo</button>')
    rep('<button class="btn sm" data-act="hint" type="button">💡 Hint</button>', '<button class="btn sm" id="bHint" data-act="hint" type="button">💡 Hint</button>')
    for k in ('Board', 'Rules', 'Play'): rep('<div class="tbar"><span class="kl">%s:</span>' % k, '<div class="tbar keep"><span class="kl">%s:</span>' % k, opt=(k != 'Play'))
    rep("/* ---------- start ---------- */", adapter(c) + "/* ---------- start ---------- */")
    rep(r"(^|; )newGame\(\);\nKIT\.hook\(\{", r"\1newGame();\nif (typeof Online !== 'undefined') Online.install(sh);\nKIT.hook({\n  sh, pick: m => pmH(m),", regex=True)
    mk = html.index('/* ---------- the computer player ---------- */'); st0 = html.rfind('<script>\n', 0, mk)    # the script that holds the rules and the game
    html = html[:st0] + '<script src="../qrcode.js"></script>\n<script src="../online.js"></script>\n' + html[st0:]
    html = html.replace('<a href="../index.html">Home</a>', '<a href="../../index.html">Home</a>') if '<a href="../index.html">Home</a>' in html else html
    return html

for name, c in CH.items():
    p = os.path.join(folder, name, 'index.html')
    if not os.path.exists(p): continue
    h = open(p, encoding='utf-8').read()
    if 'online.js' in h: print('already patched:', p); continue
    new = patch(name, c, h)
    if not dry: open(p, 'w', encoding='utf-8').write(new)
    print('patched:', p)
