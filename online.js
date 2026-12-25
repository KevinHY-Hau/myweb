/* online.js: "2 players, online" for the board games built on the shared Shell (chapters 22, 23, 24 ...).
   One shared file, loaded by each chapter page after its own script:   <script src="../qrcode.js"></script><script src="../online.js"></script>
   The server (worker/src/play_room.js) is the referee. It keeps the move list and checks every move with the chapter's own rules.
   Here: the "Create game" card with the QR code, the connection (reconnects after a phone sleeps), resign, rematch and the series score.
   The game itself is still drawn and animated by the chapter page: a move from the friend is played exactly like a computer move. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const gm = location.pathname.match(/chap(\d+)/), GID = gm ? 'ch' + gm[1] : '';
  const KEY = 'kevinhyhau.play.rooms.v1';
  let sh = null, net = null, pane = 'none', paneMsg = '', saved = null;

  /* my seat secret for a table, kept on this device only, so a reload or a phone that slept gets the same seat back */
  function roomTok(room, tok) {
    try {
      const all = JSON.parse(localStorage.getItem(KEY) || '{}'); if (tok === undefined) return (all[room] || {}).tok || '';
      all[room] = { tok, at: Date.now() }; const keep = Object.keys(all).filter(k => Date.now() - all[k].at < 864e5).sort((x, y) => all[y].at - all[x].at).slice(0, 5), out = {};
      keep.forEach(k => out[k] = all[k]); localStorage.setItem(KEY, JSON.stringify(out)); return tok;
    } catch (e) { return ''; }
  }
  const link = room => location.origin + location.pathname + '?room=' + room;
  const toast = (t, ms) => { try { KIT.ui.toast(t, ms); } catch (e) {} };
  const say = t => KIT.setText($('msg'), t);
  const send = o => { const n = net; if (!n || !n.ws || n.ws.readyState !== 1) return false; n.ws.send(JSON.stringify(o)); return true; };

  /* ---------- the card above the board ---------- */
  function css() {
    if ($('onlineCss')) return; const s = document.createElement('style'); s.id = 'onlineCss';
    s.textContent = '.netpanel{border:1px solid var(--line,#444);background:var(--panel2,#222);border-radius:12px;padding:12px;text-align:center;font-size:14px;margin:6px 0}' +
      '.netpanel h3{margin:0 0 6px;font-size:17px;color:var(--accent-light,#fbbf24)}.netpanel p{margin:6px 0}' +
      '.netpanel canvas{display:block;margin:8px auto;background:#fff;border-radius:8px;width:min(62vw,240px);height:auto;image-rendering:pixelated}' +
      '.netpanel input{width:100%;max-width:420px;padding:.4rem .5rem;border-radius:8px;border:1px solid var(--line,#444);background:var(--panel,#1c2128);color:var(--fg,#eee);font:inherit;font-size:12.5px}' +
      '.netpanel .row{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:8px}';
    document.head.appendChild(s);
  }
  function panel() {
    let p = $('netPanel'); if (p) return p; p = document.createElement('div'); p.id = 'netPanel'; p.className = 'netpanel'; p.style.display = 'none';
    const anchor = document.querySelector('.thead') || $('msg'); anchor.parentNode.insertBefore(p, anchor); return p;
  }
  function rulesText() {
    const defs = (sh.cfg.optionDefs || []); if (!defs.length) return '';
    return ' Rules: ' + defs.map(d => { const o = d.options.find(x => String(x[0]) === String(sh.st.opts[d.id])); return d.label + ' ' + (o ? o[1] : ''); }).join(', ') + '.';
  }
  function drawQR(cv, text) {
    if (!cv || typeof qrcode !== 'function') return;
    try {
      const q = qrcode(0, 'M'); q.addData(text); q.make(); const c = q.getModuleCount(), quiet = 4, px = 6, size = (c + 2 * quiet) * px;
      cv.width = cv.height = size; const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, size, size); g.fillStyle = '#000';
      for (let r = 0; r < c; r++) for (let k = 0; k < c; k++) if (q.isDark(r, k)) g.fillRect((k + quiet) * px, (r + quiet) * px, px, px);
    } catch (e) {}
  }
  function render() {
    if (!sh) return; css(); const P = panel(), show = pane !== 'none';
    document.querySelectorAll('.thead,.tboardwrap,#msg,.tbar:not(.keep)').forEach(e => { e.style.display = show ? 'none' : ''; }); P.style.display = show ? '' : 'none';
    const hb = $('bHint'); if (hb) hb.disabled = !!net;
    if (!net) { const nb = $('bNew'); if (nb) nb.textContent = '🔄 New game'; } else btns();
    if (!show) return;
    const cancel = '<button class="btn" data-onl="cancel" type="button">Cancel</button>';
    if (pane === 'setup') P.innerHTML = '<h3>🌐 Play a friend online</h3><p>Tap <b>Create game</b>. A QR code appears: your friend scans it (or opens the link) and you each play on your own device.' + rulesText() + (rulesText() ? ' Change the rules below first if you like.' : '') + ' The game is deleted when you both finish.</p><div class="row"><button class="btn primary" data-onl="create" type="button">Create game</button>' + cancel + '</div>';
    else if (pane === 'dead') P.innerHTML = '<h3>😕 Cannot play online</h3><p>' + paneMsg + '</p><div class="row"><button class="btn primary" data-onl="back" type="button">Back to the game here</button></div>';
    else if (net && (net.host || net.seat === 0)) {
      const l = link(net.room);
      P.innerHTML = '<h3>⏳ Waiting for your friend…</h3><p>Your friend scans this with their phone camera, or opens the link. Keep this page open.</p><canvas id="qrCv" aria-label="QR code for the game link"></canvas><input id="netLink" readonly value="' + l + '" aria-label="Game link"><div class="row"><button class="btn sm" data-onl="copy" type="button">📋 Copy link</button>' + (navigator.share ? '<button class="btn sm" data-onl="share" type="button">📤 Share</button>' : '') + cancel + '</div><p class="rec">The link works for two players only. ' + (net.live ? '🟢 Connected' : '🟠 Connecting…') + '</p>';
      drawQR($('qrCv'), l);
    } else P.innerHTML = '<h3>' + (paneMsg || 'Joining the game…') + '</h3><div class="row">' + cancel + '</div>';
  }
  document.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-onl]'); if (!b) return; const a = b.dataset.onl;
    if (a === 'create') create();
    else if (a === 'cancel' || a === 'back') { leave(); sh.renderSetup(); sh.newGame(); }
    else if (a === 'copy') { const i = $('netLink'); if (!i) return; i.select(); try { navigator.clipboard.writeText(i.value).catch(() => document.execCommand('copy')); } catch (x) { try { document.execCommand('copy'); } catch (y) {} } toast('Link copied'); }
    else if (a === 'share') { if (navigator.share && net) navigator.share({ title: sh.cfg.title || document.title, text: 'Play with me:', url: link(net.room) }).catch(() => {}); }
  });

  /* ---------- start, connect, leave ---------- */
  function open() { if (net) return; pane = 'setup'; sh.renderSetup(); render(); }
  async function create() {
    pane = 'wait'; paneMsg = 'Making your game…'; render();
    try {
      const r = await fetch('/api/play/new?game=' + GID, { method: 'POST' }), j = await r.json().catch(() => ({}));
      if (r.status === 503) { pane = 'dead'; paneMsg = j.why === 'game-full' ? 'All the tables for this game are busy. Please try again in a few minutes.' : 'All tables are busy right now. Please try again in a few minutes.'; render(); return; }
      if (!j.room) throw 0; start(j.room, true);
    } catch (e) { pane = 'dead'; paneMsg = 'Could not reach the game server. Check your connection and try again.'; render(); }
  }
  function start(room, host) {
    stop(); const st = sh.st;
    saved = { mode: st.mode, opts: Object.assign({}, st.opts) }; st.mode = 'ai';        // "you against one opponent" wording; the opponent just happens to be a person
    sh.token++; sh.busy = false; sh.moves = [];
    net = { room, host, first: host, ws: null, seat: -1, side: 0, live: false, peer: false, score: [0, 0, 0], wait: false, rq: false, mine: false, done: false, over: false, tries: 0, seen: Date.now() };
    net.send = m => { if (!send({ t: 'move', m })) { toast('Not connected yet, trying again…'); return; } sh.busy = true; clearTimeout(net.wt); net.wt = setTimeout(() => { if (net && sh.busy) { sh.busy = false; send({ t: 'sync' }); } }, 4000); };
    net.finish = () => { sh.busy = false; };                                           // the end comes from the server ('end'), see endUI
    net.status = status; net.line = line; net.again = again; sh.net = net;
    pane = 'wait'; paneMsg = host ? '' : 'Joining the game…'; try { history.replaceState(null, '', link(room)); } catch (e) {}
    sh.renderSetup(); render(); connect();
  }
  const wsUrl = () => (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/api/play/ws?game=' + GID + '&room=' + net.room + '&k=' + roomTok(net.room) + (net.first ? '&c=1&o=' + encodeURIComponent(JSON.stringify(sh.st.opts)) : '');
  function connect() {
    const n = net; if (!n || n.done) return; clearTimeout(n.rt); let ws;
    try { ws = new WebSocket(wsUrl()); } catch (e) { retry(); return; }
    n.ws = ws; n.seen = Date.now();
    ws.onopen = () => { clearInterval(n.pi); n.pi = setInterval(() => { if (net !== n) return; if (Date.now() - n.seen > 70000) reset(); else send({ t: 'ping' }); }, 25000); };
    ws.onmessage = e => { if (net !== n || n.ws !== ws) return; n.seen = Date.now(); let m; try { m = JSON.parse(e.data); } catch (x) { return; } onNet(m); };
    ws.onclose = () => { if (net !== n || n.ws !== ws || n.done) return; retry(); };
    ws.onerror = () => {};
  }
  function retry() {
    const n = net; if (!n || n.done) return; n.tries++; n.live = false; clearInterval(n.pi); hud();
    if (n.tries > 40) { dead('Lost the connection to the game. Tap “2 players, online” to start again.'); return; }
    n.rt = setTimeout(connect, Math.min(4000, 400 * n.tries));
  }
  function reset() { const n = net; if (!n || n.done) return; try { n.ws.onclose = null; n.ws.close(); } catch (e) {} n.live = false; clearInterval(n.pi); hud(); connect(); }
  function stop(bye) { const n = net; if (!n) return; if (bye) send({ t: 'bye' }); n.done = true; clearTimeout(n.rt); clearTimeout(n.wt); clearTimeout(n.armT); clearInterval(n.pi); try { n.ws && (n.ws.onclose = null, n.ws.close()); } catch (e) {} }
  function restore() { if (saved) { sh.st.mode = saved.mode; sh.st.opts = saved.opts; saved = null; sh.S.save(); } }
  function leave() { if (!net && pane === 'none') return; stop(true); net = null; sh.net = null; sh.busy = false; pane = 'none'; restore(); try { history.replaceState(null, '', location.pathname); } catch (e) {} render(); }
  function dead(msg) { stop(); net = null; sh.net = null; sh.busy = false; pane = 'dead'; paneMsg = msg; restore(); sh.renderSetup(); render(); }

  /* ---------- what the server tells us ---------- */
  function onNet(m) {
    const n = net;
    if (m.t === 'welcome') {
      if (m.game && GID && m.game !== GID) { dead('This link is for a different game.'); return; }
      n.seat = m.seat; n.first = false; n.tries = 0; n.live = true; n.peer = !!m.peer; n.score = m.score || n.score; roomTok(n.room, m.tok); hud();
    } else if (m.t === 'state') {
      n.wait = false; clearTimeout(n.wt); sh.busy = false; n.rq = false; n.mine = false; n.over = false; n.score = m.score || n.score; n.side = m.side; sh.st.opts = Object.assign({}, m.opts);
      if (!m.started) { pane = 'wait'; sh.renderSetup(); render(); return; }
      pane = 'none'; render(); sh.reset(m.side, m.moves, m); if (m.res) { if (m.endx) m.res.x = m.endx; endUI(m.res, true); } else status();
    } else if (m.t === 'mv') {
      clearTimeout(n.wt); sh.busy = false;
      if (m.n !== sh.moves.length + 1) { send({ t: 'sync' }); return; }                // we missed something: ask for the board again
      sh.doMove(m.m, sh.state.turn === sh.human, m.x);
    } else if (m.t === 'end') { n.score = m.score || n.score; endUI(m); }
    else if (m.t === 'peer') { n.peer = !!m.on; hud(); }
    else if (m.t === 'rq') { n.rq = true; btns(); hud(); toast('Your friend would like a rematch'); }
    else if (m.t === 'err') { clearTimeout(n.wt); sh.busy = false; toast('That move was not accepted'); }
    else if (m.t === 'full') dead('This game already has two players.');
    else if (m.t === 'gone') dead('This game has finished, or the link is old. Ask your friend to make a new game.');
    else if (m.t === 'replaced') dead('This game was opened in another tab or window. Please use that one.');
  }
  function status() {
    const n = net; if (!n || !sh.state) return; const s = sh.state; let t;
    try { t = sh.cfg.status(sh, s); } catch (e) { t = ''; }
    t = String(t).replace(/Computer/g, 'Your friend');
    if (!n.over && !s.over) { if (s.turn !== sh.human) t = t.replace(/Your move/, 'Your friend’s move'); if (!/move/i.test(t)) t += s.turn === sh.human ? ' Your move.' : ' Waiting for your friend…'; }
    if (!n.live) t = 'Reconnecting… ' + t; else if (!n.peer) t += ' (your friend is not connected right now)';
    say(t);
  }
  function line() { const n = net, sc = n.score || [0, 0, 0], k = n.seat < 0 ? 0 : n.seat; return 'Series: you ' + sc[k] + ' – ' + sc[1 - k] + ' friend · draws ' + sc[2] + ' · ' + (!n.live ? '🟠 connecting…' : n.peer ? '🟢 friend connected' : '🔴 friend not here'); }
  function hud() { const n = net; if (!n) return; const r = $('recLine'); if (r) KIT.setText(r, line()); if (pane === 'wait') render(); else if (sh.state && !n.over) status(); }
  function btns() {
    const n = net; if (!n) return; const nb = $('bNew'), ag = document.querySelector('#ovEnd [data-act="again"], #ovEnd [data-act="restart"]');
    if (nb) nb.textContent = n.over ? (n.mine ? '⏳ Waiting for friend…' : n.rq ? '✅ Accept rematch' : '🔁 Rematch') : '🏳️ Resign';
    if (ag) { ag.textContent = n.mine ? 'Waiting for your friend…' : n.rq ? 'Accept rematch' : 'Rematch'; ag.disabled = n.mine; }
    const u = $('bUndo'); if (u) u.disabled = true; const hb = $('bHint'); if (hb) hb.disabled = true;
  }
  function endUI(r, quiet) {
    const n = net; if (!n || !sh.state) return; n.over = true; sh.busy = false; sh.endx = r.x || null; const s = sh.state, you = r.w === n.seat;
    if (!s.over) { s.over = true; s.winner = r.w < 0 ? -1 : (you ? sh.human : 1 - sh.human); }       // a resignation ends the game without the board saying so
    const h = r.w < 0 ? 'Draw' : you ? 'You win! 🎉' : 'Your friend wins';
    let p = r.why === 'resign' ? (you ? 'Your friend resigned.' : 'You resigned.') : (r.w < 0 && sh.cfg.drawText ? sh.cfg.drawText : (sh.cfg.winText ? sh.cfg.winText(sh, s) : ''));
    if (sh.cfg.endExtra) p += sh.cfg.endExtra(sh);
    sh.after(); say(h); KIT.setText($('endH'), h); KIT.setText($('endP'), p); hud(); btns();
    if (!quiet) { const A = sh.A; if (you) { A.beep(660, .12, 'triangle', .1); A.beep(880, .15, 'triangle', .1, .12); A.beep(1100, .2, 'triangle', .1, .26); } else if (r.w >= 0) A.slide(400, 90, .5, 'sawtooth', .1); }
    setTimeout(() => { if (net === n && n.over) sh.O.show('ovEnd'); }, quiet ? 0 : (sh.cfg.endDelay || 700));
  }
  /* the New game button / Play again while online: rematch after the end; during a game it is Resign (two taps, so no accident) */
  function again() {
    const n = net; if (!n || !sh.state || n.seat < 0) return;
    if (n.over) { if (!n.mine) { n.mine = send({ t: 'rematch' }); btns(); } return; }
    if (n.armed) { clearTimeout(n.armT); n.armed = false; send({ t: 'resign' }); return; }
    n.armed = true; toast('Tap Resign again to give up this game', 3000); n.armT = setTimeout(() => { n.armed = false; }, 3000);
  }
  document.addEventListener('visibilitychange', () => { const n = net; if (!n || n.done || document.hidden) return; if (!n.ws || n.ws.readyState > 1 || Date.now() - n.seen > 30000) { n.tries = 0; reset(); } else send({ t: 'ping' }); });
  window.addEventListener('online', () => { if (net && !net.done) { net.tries = 0; reset(); } });

  window.Online = {
    install(shell) {                                                                    // called by the chapter once its Shell exists
      sh = shell; css(); panel();
      const q = new URLSearchParams(location.search), room = q.get('room');
      if (room && /^[0-9a-f]{64}$/.test(room)) start(room, false);
      else if (q.get('online') === 'new') { try { history.replaceState(null, '', location.pathname); } catch (e) {} pane = 'setup'; sh.renderSetup(); render(); create(); }
    },
    open, leave, active: () => !!net || pane !== 'none', refresh: () => { if (sh && pane === 'setup') render(); }
  };
})();
