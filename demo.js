/* demo.js: "🎬 Watch a demo" for the 2-player games. The computer plays BOTH sides while a caption card explains the moves.
   One shared file. Each game page tells it how to run a demo through window.__g.demo (see a page's KIT.hook):
     store      the page's settings store ({ st, save }). While the demo runs nothing is saved, and the player's settings, records and game come back after.
     begin()    start a computer-vs-computer game          end()      start the player's own game again
     over       true when the demo game has ended         count      grows by one with every move
     last()     one sentence about the latest move         result()   who won, as a sentence
     board      (optional) a CSS selector for the board; taps on it are ignored during the demo
   The Shell games (Othello, Connect 4, Connect 5) need nothing in the page: the adapter is below.
   Load it after the page's own scripts:  <script src="../demo.js"></script>  */
(() => {
  if (window.Demo) return;
  const chap = +((location.pathname.match(/chap(\d+)/) || [])[1] || 0);

  /* ---------- rules tips, shown one at a time during the demo ---------- */
  const TIPS = {
    22: ['Place a disc so it traps a straight line of the other colour between your new disc and one of yours. The trapped discs flip.',
      'Every move must flip at least one disc. With no such move, you pass.',
      'Corners can never be flipped back, so both sides fight for them.',
      'The squares next to a corner are risky: they can give the corner away.',
      'Having more moves to choose from matters more than having more discs early on.',
      'The game ends when neither side can move. Most discs wins.'],
    23: ['Drop a disc into a column. It falls to the lowest empty space.',
      'Four in a row wins: across, up and down, or diagonally.',
      'The middle column takes part in the most lines, so it is the strongest.',
      'Watch for a threat: three in a line with the fourth space free.',
      'Two threats at once usually wins, because only one can be blocked.',
      'Be careful not to fill a space just under your opponent’s winning spot.'],
    24: ['Take turns placing a stone on any empty point.',
      'Five in a row wins: across, up and down, or diagonally.',
      'An open four (four with both ends free) cannot be stopped.',
      'An open three must be blocked at once, or it becomes an open four.',
      'Strong players build two threats at the same time: a “double three” or “four-three”.',
      'Stones near the middle keep the most lines open.'],
    36: ['Pieces move diagonally forward, one square at a time, on the dark squares.',
      'Capture by jumping over an enemy piece to the empty square behind it.',
      'Capturing is compulsory. A piece can jump several times in one turn.',
      'A piece that reaches the far row is crowned a king and can move backwards too.',
      'You win when the other side has no piece left, or no move.',
      'Keeping the back row filled stops the other side crowning kings.'],
    37: ['Each animal has a rank: Elephant 8, Lion 7, Tiger 6, Leopard 5, Wolf 4, Dog 3, Cat 2, Rat 1.',
      'An animal captures one of equal or lower rank. The rat is the exception: it can capture the elephant.',
      'Only the rat may swim in the river. Lions and tigers jump across it, unless a rat is in the way.',
      'An animal in an enemy trap loses all its rank, so anything can capture it.',
      'Walk any animal into the other side’s den to win.',
      'Each move is one square up, down, left or right.'],
    38: ['Shogi is Japanese chess. Checkmate the other king to win.',
      'Captured pieces change sides. On a later turn you may drop one back onto the board as your own.',
      'Most pieces promote in the last three rows, and become stronger.',
      'Pawns capture straight ahead, not diagonally.',
      'You may not drop a pawn into a file that already has one of your unpromoted pawns.',
      'Dropping a captured piece is often stronger than moving one.'],
    41: ['Place a stone on an empty point. Stones do not move once placed.',
      'A group with no empty points next to it (no “liberties”) is captured.',
      'You may not repeat the position the board had just before (the ko rule).',
      'Two separate eyes keep a group alive for ever.',
      'Corners are the easiest place to make territory, then the sides, then the middle.',
      'At the end, territory and captured stones are counted. White gets komi for going second.'],
    43: ['Chess variants: the same pieces, different starting rules.',
      'Checkmate the king to win: it is attacked and cannot escape.',
      'Knights jump in an L shape and are the only pieces that hop over others.',
      'Castling moves the king two squares towards a rook, and the rook jumps over it.',
      'A pawn reaching the last row promotes, usually to a queen.',
      'A stalemate (no legal move, not in check) is a draw.'],
    44: ['Roll a 6 to bring a plane out of the hangar.',
      'Land on a square of your own colour to jump ahead to the next one.',
      'Landing on an opponent’s plane sends it back to its hangar.',
      'A 6 gives you another roll.',
      'The dashed shortcut on your colour flies you across the board.',
      'Get all your planes home to win.'],
    45: ['波子棋: move your marbles into the point opposite your start.',
      'A marble moves one step to an empty neighbouring hole…',
      '…or hops over any marble (yours or theirs) to the empty hole behind it.',
      'Hops can be chained in one turn: that is how marbles race across the board.',
      'Nobody is captured. The game is a race.',
      'Leaving a “ladder” of marbles helps your own hops, but your opponent can use it too.'],
    46: ['Move your 15 checkers round the board and bear them all off first.',
      'Each die is a separate move. Doubles are played four times.',
      'A single checker alone on a point is a “blot”. Landing on it sends it to the bar.',
      'A checker on the bar must come back in before anything else moves.',
      'Two or more checkers on a point make it safe. Nobody can land there.',
      'Once all your checkers are in your home board, you may bear off.'],
    47: ['Pick up all the seeds from one of your pits and sow them one by one round the board.',
      'Mancala is a family of games. Kalah, Oware and Mangala have different capture rules.',
      'In Kalah, a last seed in your own store gives you another turn.',
      'Captures happen when the last seed lands in the right place: it depends on the rules chosen.',
      'Plan ahead: count the seeds to see where your last one will land.',
      'At the end, the player with more seeds wins.'],
    48: ['The Royal Game of Ur is about 4,500 years old.',
      'Four pyramid dice give a throw from 0 to 4.',
      'Each side races its pieces along its own path and off the end.',
      'In the shared middle lane you can knock an opponent’s piece back to the start.',
      'The rosettes give another throw, and the middle rosette is safe.',
      'First to bring all pieces home wins.'],
    49: ['Shatranj is the old Persian game that became chess.',
      'The ferz (counsellor) moves only one square diagonally: much weaker than a queen.',
      'The alfil (elephant) jumps exactly two squares diagonally.',
      'Pawns promote only to a ferz.',
      'You can also win by capturing every piece except the king (a “bare king”).',
      'There is no castling and no double pawn step.'],
    50: ['Dama is Turkish draughts. Pieces move straight forward or sideways, never diagonally.',
      'Capture by jumping straight over an enemy piece.',
      'You must take the move that captures the most pieces.',
      'A piece on the far row becomes a dama (king). It flies any distance in a straight line.',
      'Pieces captured in a chain are removed one at a time, as they are jumped.',
      'Win by taking all of the other side’s pieces, or leaving them with no move.'],
    51: ['Senet is one of the oldest board games, from ancient Egypt.',
      'Four throwing sticks give a move of 1 to 5.',
      'A throw of 1, 4 or 5 gives another throw.',
      'Land on a lone enemy piece to swap places with it.',
      'Two pieces side by side protect each other; three in a row block the way.',
      'The last squares are special houses. Get all your pieces off the board to win.'],
    52: ['Place armies, attack neighbours, then fortify: that is one turn.',
      'Attacks are dice battles. The attacker rolls up to 3 dice, the defender up to 2.',
      'Highest dice are compared. Ties go to the defender.',
      'Holding a whole region gives bonus armies every turn.',
      'Conquer a territory in a turn to earn a card. Sets of cards trade in for armies.',
      'Defeat every opponent to win.'],
    53: ['Roll two dice and move round the food court.',
      'Buy the stall you land on, or let it go.',
      'Own a whole colour group to add shops and charge much higher rent.',
      'Chance cards can help or hurt.',
      'Run out of money and you can mortgage or sell to stay in.',
      'The richest player at the end, or the last one standing, wins.'],
    55: ['Mahjong: make four sets and a pair (a pung is three the same, a chow is three in a row).',
      'Draw a tile, then discard one. Another player can claim your discard for a pung, a kong or to win.',
      'A chow can only be claimed from the player on your left.',
      'Faan (points) come from the hand: one suit, all pungs, dragons and more.',
      'In this demo every seat is played by the computer.',
      'The player with the most points after the rounds wins.'],
    70: ['Tafl is the Viking board game. The two sides are not equal.',
      'Every piece moves like a rook: any distance in a straight line.',
      'Capture an enemy by sandwiching it between two of your pieces.',
      'The defenders win if the king reaches a corner (or the edge, in some versions).',
      'The attackers win by surrounding the king.',
      'Only the king may stand on the throne and the corners.'],
    71: ['Football Chess 足球棋: nobody is ever captured. Move players and kick the one ball.',
      'Each turn, move up to 4 different players.',
      'Step a player onto the ball to kick it in a straight line, as far as the line is clear.',
      'A teammate who can reach the ball can kick it again: that is a pass.',
      'Inside the other side’s small box, a header flies over players.',
      'If nobody scores, a penalty shoot-out decides it.']
  };

  /* ---------- the Shell games: Othello (22), Connect 4 (23), Connect 5 (24) ---------- */
  const SHELL = {
    22: { names: ['Black', 'White'], last(sh) { const s = sh.state, i = s.last, w = sh.lastInfo && sh.lastInfo.who; if (i < 0 || w == null) return ''; const n = s.flips ? s.flips.length : 0;
      return this.names[w] + ' plays ' + 'abcdefgh'[i % 8] + (((i / 8) | 0) + 1) + ' and flips ' + n + ' disc' + (n === 1 ? '' : 's') + '.' + (s.passed >= 0 && !s.over ? ' ' + this.names[s.passed] + ' has no move and must pass.' : ''); } },
    23: { names: ['Red', 'Yellow'], last(sh) { const w = sh.lastInfo && sh.lastInfo.who, m = sh.lastInfo && sh.lastInfo.move; if (w == null || m == null) return '';
      return this.names[w] + ' drops a disc into column ' + (m + 1) + '.' + (sh.state.over && sh.state.winner === w ? ' Four in a row!' : ''); } },
    24: { names: ['Black', 'White'], last(sh) { const s = sh.state, w = sh.lastInfo && sh.lastInfo.who, i = sh.lastInfo && sh.lastInfo.move; if (w == null || i == null) return ''; const N = s.N;
      return this.names[w] + ' places a stone at ' + 'ABCDEFGHJKLMNOPQRST'[i % N] + (N - ((i / N) | 0)) + '.' + (s.over && s.winner === w ? ' Five in a row!' : ''); } }
  };
  function shellAdapter(sh) {
    const C = SHELL[chap] || { names: ['First player', 'Second player'], last: () => '' };
    return {
      store: sh.S,
      begin() { const st = sh.st; st.mode = 'ai'; st.level = 'medium'; if (sh.renderSetup) sh.renderSetup(); sh.newGame(); sh.human = -1;      // -1: neither side is the player, so the computer plays both
        if (sh.after) sh.after(); else { st.game = { moves: [], opts: Object.assign({}, st.opts), human: -1, mode: 'ai', level: st.level, hints: 0 }; sh.resume(); } },
      end() { if (sh.renderSetup) sh.renderSetup(); if (!sh.resume()) sh.newGame(); },
      get over() { return !!(sh.state && sh.state.over); }, get count() { return sh.moves.length; },
      get playing() { return !!(sh.state && !sh.state.over && sh.moves.length); },
      last: () => C.last(sh), result() { const s = sh.state; return s.winner === -1 ? 'It’s a draw.' : C.names[s.winner] + ' wins!'; }
    };
  }

  /* ---------- timers: slow the game down, or pause it ---------- */
  const RT = { set: window.setTimeout.bind(window), clear: window.clearTimeout.bind(window) };
  const SPEEDS = [['🐢 Slow', 3.2], ['▶ Normal', 1.8], ['🐇 Fast', .6]];
  let speed = 1, factor = 1, paused = false, wrapped = false, nextId = 1e9;
  const live = new Map(), queue = [];
  function wrapTimers() {
    if (wrapped) return; wrapped = true;
    window.setTimeout = function (fn, ms, ...a) {
      if (typeof fn !== 'function') return RT.set(fn, ms);
      const id = nextId++;
      const run = () => { live.delete(id); if (paused) { queue.push({ id, fn, a }); return; } fn(...a); };
      live.set(id, RT.set(run, (+ms || 0) * factor)); return id;
    };
    window.clearTimeout = function (id) {
      if (live.has(id)) { RT.clear(live.get(id)); live.delete(id); return; }
      const k = queue.findIndex(q => q.id === id); if (k >= 0) { queue.splice(k, 1); return; }
      RT.clear(id);
    };
  }
  function flush() { for (const q of queue.splice(0)) RT.set(() => q.fn(...q.a), 0); }
  try { const x = localStorage.getItem('kevinhyhau.demo.speed'), v = +x; if (x !== null && x !== '' && v >= 0 && v < SPEEDS.length) speed = v; } catch (e) { }

  /* ---------- the button and the caption card ---------- */
  const css = document.createElement('style');
  css.textContent = `
.demo-row{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;justify-content:center;margin:.35rem 0}
.demo-row small{color:var(--muted,#8b98a9);font-size:12.5px}
#demoBtn.on{background:var(--accent,#f59e0b);color:#000;border-color:transparent}
#demoCard{position:fixed;left:50%;bottom:calc(10px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);z-index:60;width:min(560px,calc(100vw - 20px));
  background:var(--bg,#0d1117);color:var(--fg,#e6edf3);border:1px solid var(--accent,#f59e0b);border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.35);
  padding:8px 12px 9px;font-size:14px;line-height:1.4;text-align:left}
#demoCard[hidden]{display:none}
#demoCard .dm-top{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
#demoCard .dm-top b{color:var(--accent,#f59e0b);font-size:15px}
#demoCard .dm-n{color:var(--muted,#8b98a9);font-size:12.5px;font-weight:700}
#demoCard .dm-sp{flex:1}
#demoCard .btn{padding:.2rem .55rem;font-size:13px}
#demoCard .dm-move{margin-top:4px;font-weight:700;min-height:1.4em}
#demoCard .dm-tip{margin-top:3px;color:var(--muted,#8b98a9);font-size:13px}
#demoCard.min .dm-move,#demoCard.min .dm-tip{display:none}
@media (max-width:460px){#demoCard{font-size:13px}#demoCard .dm-tip{font-size:12px}#demoCard .dm-l{display:none}#demoCard .dm-top{gap:4px}}`;
  document.head.appendChild(css);

  let A = null, card = null, btn = null, running = false, endedShown = false, lastCount = -1, tipI = 0, moveN = 0, lastChange = 0, armed = 0, boardEl = null, startedAt = 0, seen = 0;
  const $ = id => document.getElementById(id);
  const toast = t => { try { if (window.KIT && KIT.ui && KIT.ui.toast) return KIT.ui.toast(t, 2600); } catch (e) { } const m = $('msg'); if (m) m.textContent = t; };
  const online = () => !!(window.Online && Online.active && Online.active());

  function adapter() {
    const g = window.__g; if (!g) return null;
    if (g.demo) return g.demo;
    if (g.sh && g.sh.E && g.sh.newGame && g.sh.humanMove) return (g.__demoShell || (g.__demoShell = shellAdapter(g.sh)));
    return null;
  }
  function placeButton() {
    if ($('demoRow')) return;
    const row = document.createElement('div'); row.className = 'demo-row'; row.id = 'demoRow';
    row.innerHTML = '<button class="btn sm" id="demoBtn" type="button">🎬 Watch a demo</button><small>The computer plays both sides and explains the rules as it goes.</small>';
    const net = document.querySelector('[data-k="net"],[data-v="net"]'), at = net && (net.closest('#setup') || net.closest('.tbar') || net.parentElement);
    if (at && at.parentNode) at.parentNode.insertBefore(row, at.nextSibling);
    else { const mv = $('moves') || $('recLine'); if (mv && mv.parentNode) mv.parentNode.insertBefore(row, mv); else (document.querySelector('main') || document.body).appendChild(row); }
    btn = $('demoBtn'); btn.addEventListener('click', e => { e.stopPropagation(); running ? stop() : start(); });
  }
  function makeCard() {
    if (card) return;
    card = document.createElement('div'); card.id = 'demoCard'; card.hidden = true; card.setAttribute('role', 'status'); card.setAttribute('aria-live', 'polite');
    card.innerHTML = '<div class="dm-top"><b>🎬 Demo</b><span class="dm-n" id="dmN"></span><span class="dm-sp"></span>' +
      '<button class="btn sm" id="dmPause" type="button"></button><button class="btn sm" id="dmSpeed" type="button" title="Speed"></button>' +
      '<button class="btn sm" id="dmMin" type="button" title="Make the card small">▾</button><button class="btn sm" id="dmStop" type="button">✕<span class="dm-l"> Stop</span></button></div>' +
      '<div class="dm-move" id="dmMove"></div><div class="dm-tip" id="dmTip"></div>';
    document.body.appendChild(card);
    $('dmPause').onclick = () => { if (endedShown) { stop(true); start(true); return; } setPause(!paused); };
    $('dmSpeed').onclick = () => { speed = (speed + 1) % SPEEDS.length; factor = SPEEDS[speed][1]; try { localStorage.setItem('kevinhyhau.demo.speed', speed); } catch (e) { } paintSpeed(); };
    $('dmMin').onclick = () => { card.classList.toggle('min'); $('dmMin').textContent = card.classList.contains('min') ? '▴' : '▾'; };
    $('dmStop').onclick = () => stop();
  }
  const paintSpeed = () => { const [i, t] = SPEEDS[speed][0].split(' '); $('dmSpeed').innerHTML = i + '<span class="dm-l"> ' + t + '</span>'; };
  function setPause(p) { paused = p; $('dmPause').innerHTML = p ? '▶<span class="dm-l"> Play</span>' : '⏸<span class="dm-l"> Pause</span>'; if (!p) flush(); $('dmN').textContent = label(); }
  const label = () => (paused ? 'paused' : '') + (moveN ? (paused ? ' · ' : '') + 'move ' + moveN : '');
  function tip() { const t = TIPS[chap] || []; if (!t.length) return; $('dmTip').textContent = '💡 ' + t[tipI % t.length]; tipI++; }

  /* taps on the board are ignored; any other game button ends the demo first (and then does its job) */
  function guard(e) {
    if (!running) return; const t = e.target; if (!(t instanceof Element)) return;
    if (t.closest('#demoCard') || t.closest('#demoRow') || t.closest('#themeBtn') || t.closest('#panel') || t.closest('.tpanel') || t.closest('.set-row')) return;
    if (boardEl && boardEl.contains(t) && !t.closest('button,.btn,a[href]')) { e.stopImmediatePropagation(); e.preventDefault(); if (e.type === 'pointerdown') toast('This is a demo: the computer is playing. Tap ✕ Stop to play yourself.'); return; }
    if (e.type === 'click' && t.closest('button,.btn,[data-act],a[href]')) stop();
  }
  ['pointerdown', 'mousedown', 'touchstart', 'click'].forEach(k => document.addEventListener(k, guard, { capture: true, passive: false }));

  function start(again) {
    A = adapter(); if (!A) { toast('The demo is not available here.'); return; }
    if (online()) { toast('Leave online play first, then watch the demo.'); return; }
    if (A.playing && !armed && again !== true) { armed = RT.set(() => { armed = 0; if (btn) btn.textContent = '🎬 Watch a demo'; }, 4000); btn.textContent = '🎬 Tap again: this ends your game'; return; }
    if (armed) { RT.clear(armed); armed = 0; }
    makeCard(); wrapTimers(); factor = SPEEDS[speed][1]; paused = false; endedShown = false; moveN = 0; seen = 0; tipI = 0; startedAt = Date.now();
    const store = A.store; let snap = null, save = null;
    if (store && store.st) { snap = JSON.parse(JSON.stringify(store.st)); save = store.save; store.save = () => { }; }
    A.__undo = () => { if (!store || !snap) return; const keep = { dark: store.st.dark, sound: store.st.sound, theme: store.st.theme };
      for (const k of Object.keys(store.st)) delete store.st[k]; Object.assign(store.st, snap); for (const k in keep) if (keep[k] !== undefined) store.st[k] = keep[k]; store.save = save; };
    running = true;
    try { A.begin(); } catch (e) { console.error(e); stop(); toast('Sorry, the demo could not start.'); return; }
    boardEl = (A.board && document.querySelector(A.board)) || document.querySelector('.tboardwrap,#wrap,#boardWrap,.board') || document.querySelector('main canvas');
    msgN = 0; if (msgObs) msgObs.disconnect(); msgObs = null;
    if (A.count === undefined) { const m = $('msg'); if (m) { msgObs = new MutationObserver(() => { if (running && !endedShown && m.textContent && m.textContent !== msgLast) { msgLast = m.textContent; msgN++; } }); msgObs.observe(m, { childList: true, characterData: true, subtree: true }); } }
    lastCount = cnt(); lastChange = Date.now();
    btn.textContent = '✕ Stop the demo'; btn.classList.add('on');
    card.hidden = false; card.classList.remove('min'); $('dmMin').textContent = '▾'; paintSpeed(); setPause(false);
    $('dmMove').textContent = 'The computer is playing both sides. Watch, or pause any time.'; tip();
    const top = boardEl || document.querySelector('main'); if (top) top.scrollIntoView({ behavior: 'smooth', block: 'start' });
    tick();
  }
  let endObs = null, msgObs = null, msgN = 0, msgLast = '';
  const cnt = () => (A.count === undefined ? msgN : A.count);   // no count from the page: every new message is a step
  function fixEnd(r) {                                  // the page's own end card says "Computer wins": in a demo, say which side won
    const set = () => { for (const id of ['endH', 'msg']) { const el = $(id); if (el && el.textContent !== r) el.textContent = r; } };
    set(); if (endObs) endObs.disconnect();
    endObs = new MutationObserver(() => { if (running && endedShown) set(); });
    for (const id of ['endH', 'msg']) { const el = $(id); if (el) endObs.observe(el, { childList: true, characterData: true, subtree: true }); }
  }
  function stop(quiet) {
    if (endObs) { endObs.disconnect(); endObs = null; } if (msgObs) { msgObs.disconnect(); msgObs = null; }
    if (!running) return; running = false; paused = false; flush(); factor = 1;
    try { A.__undo && A.__undo(); } catch (e) { console.error(e); }
    try { A.end(); } catch (e) { console.error(e); }
    if (card) card.hidden = true; if (btn) { btn.textContent = '🎬 Watch a demo'; btn.classList.remove('on'); }
    if (!quiet) toast('Demo over. Your game is ready.');
  }
  function tick() {
    if (!running) return;
    let c; try { c = cnt(); } catch (e) { c = lastCount; }
    if (c !== lastCount) {
      lastCount = c; lastChange = Date.now(); moveN = A.count === undefined ? moveN : Math.max(moveN + 1, +c || 0); seen++;
      let t = ''; try { t = A.last ? A.last() : ''; } catch (e) { t = ''; }
      if (!t) { const m = $('msg'); t = m ? m.textContent : ''; }
      if (t && !(/…\s*$/.test(t) && seen > 1)) $('dmMove').textContent = t;     // “thinking…” lines don't replace the last real move
      if (seen % 3 === 0) tip();
      $('dmN').textContent = label();
    }
    if (A.over && !endedShown) {
      endedShown = true; let r = ''; try { r = A.result ? A.result() : ''; } catch (e) { }
      if (r) fixEnd(r);
      $('dmMove').textContent = '🏁 ' + (r || 'Game over.') + ' That’s the demo!';
      $('dmTip').textContent = 'Tap ✕ Stop to play yourself, or ▶ Again to watch another game.';
      $('dmPause').innerHTML = '▶ Again'; $('dmN').textContent = moveN ? moveN + ' moves' : '';
    }
    if (!A.over && !paused && Date.now() - lastChange > 90000) { stop(true); toast('The demo stopped (it waited too long for a move).'); return; }
    if (paused) lastChange = Date.now();
    RT.set(tick, 200);
  }
  window.addEventListener('pagehide', () => { if (running) { running = false; } });

  window.Demo = { start, stop, get running() { return running; }, get steps() { return A ? cnt() : 0; }, get paused() { return paused; }, pause: setPause, get speed() { return speed; }, tips: TIPS[chap] || [], _factor: x => (x === undefined ? factor : (factor = x)) };
  function init() { if (!adapter()) { RT.set(init, 300); return; } placeButton(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
