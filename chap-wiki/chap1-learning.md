[[_TOC_]]

# Chapter 1: Minesweeper with a global leaderboard

> **Who this is for:** a developer who knows basic HTML, CSS and JavaScript, and wants to understand *why* this project is built the way it is, not just what the code does.
> **How to read it:** each section starts with the idea, then shows the real code from the project, then lists the mistakes I would expect you to make (and I made) so you can skip them.
> **Status:** built and delivered.

---

## 1. The big picture

### 1.1 What we built

A Minesweeper game that runs in one HTML file, and a small server-side piece that keeps a **global top-20 list** per level.

| Item | Detail |
|---|---|
| Page | `chapter1.html`: HTML, CSS and JavaScript in a single file, no libraries |
| Levels | Easy 9×9 with 10 mines, Medium 16×16 with 40 mines, Hard 30×16 with 99 mines, and Custom (not ranked) |
| Backend | One Cloudflare Worker (`src/index.js`) with a D1 database bound to it as `DB` |
| Hosting | Cloudflare builds the repository as a Workers project with static assets |
| Browser storage | `localStorage` for settings, stats, the player name and a local copy of the board |

### 1.2 Why these choices (the decisions behind the code)

| Decision | Why | What you give up |
|---|---|---|
| **Single HTML file** | Nothing to install or bundle. Open it by double-click and it works. Easy to copy between chapters | The file gets long. You must keep it organised with comment headers |
| **No framework** | The game is one board and a few panels. A framework would cost more than it saves | You write DOM updates by hand (see 3.7 for how to keep that cheap) |
| **Cloudflare Worker + D1** | Free tier is enough, no server to patch, and the database sits next to the code | D1 is SQLite, so there are no stored procedures and the write rate is limited |
| **One Worker for site and API** | Same origin means no CORS problems for the page, and one deploy | The Worker has to route paths itself (see 5.12) |
| **Anonymous identity (hash of the IP)** | No sign-up, no passwords, no personal data to protect | People behind one network look like one player |

> **Senior tip:** write down *why* next to every decision like this. Six months later you will not remember, and neither will anyone else.

---

## 2. How the pieces talk to each other

::: mermaid
graph LR
  A[Browser: chapter1.html] -->|GET /api/leaderboard?d=easy| W[Worker: src/index.js]
  A -->|POST /api/leaderboard| W
  W -->|SQL with bound parameters| D[(D1 database: scores, rl)]
  A -->|any other path| W
  W -->|env.ASSETS.fetch| S[Static site files]
:::

**What happens when a player finishes a game:**

::: mermaid
sequenceDiagram
  participant P as Player
  participant B as Browser
  participant W as Worker
  participant D as D1
  P->>B: opens the last safe square
  B->>B: stop timer, count the win
  B->>W: GET ?d=easy (current top 20)
  W->>D: SELECT top 20
  D-->>W: rows
  W-->>B: scores
  B->>B: is my time in the top 20?
  B->>P: ask for a name (only if it qualifies)
  P->>B: types a name, ticks or unticks location
  B->>W: POST {d, n, t, loc}
  W->>W: validate name, level, time, rate limit
  W->>D: upsert score, trim old rows (one batch)
  W-->>B: new top 20, rank, improved or not
:::

**Fallback rule (important):** if `LEADERBOARD_URL` is empty, or the network call fails, the page keeps times **on the device only** and tells the player. The game must never break because the server is down.

---

## 3. Part A: the game itself

### 3.1 Model the board with flat typed arrays

**Idea:** a 2D board is just a 1D list plus some arithmetic. Flat arrays are faster, smaller and simpler to copy than arrays of arrays.

```js
G = {
  w, h, m, n,                 // width, height, mines, total squares (n = w * h)
  mine: new Uint8Array(n),    // 1 = this square is a mine
  adj:  new Uint8Array(n),    // how many mines touch this square
  st:   new Uint8Array(n),    // state: 0 closed, 1 open, 2 flag, 3 question mark
  started: false, over: false, ...
}
```

Converting between `(x, y)` and the index:

```js
const idx = (x, y) => y * G.w + x;      // (3, 2) on a 9-wide board  ->  2*9 + 3 = 21
const x = i % G.w, y = (i / G.w) | 0;   // 21 -> x = 21 % 9 = 3, y = 21 / 9 = 2
```

Finding the neighbours (up to 8). **The edge check is the whole point of this helper:**

```js
function nbrs(i){
  const x = i % G.w, y = (i / G.w) | 0, out = [];
  for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++){
    if (!dx && !dy) continue;                       // skip the square itself
    const nx = x + dx, ny = y + dy;
    if (nx >= 0 && ny >= 0 && nx < G.w && ny < G.h) out.push(ny * G.w + nx);
  }
  return out;
}
```

> **Common mistake:** using `i - 1`, `i + 1`, `i - w`, `i + w` directly. On the left edge, `i - 1` is the *last square of the row above*, so you get phantom neighbours. Always go through `x` and `y`.

### 3.2 The first click must be safe

**The problem:** if you place mines when the game loads, the first click can hit one. That feels unfair and ruins the speed record.

**The idea:** place the mines **after** the first click, and keep the clicked square and its 8 neighbours free. Then the first click always opens an empty area ("flowing start").

```js
function place(first){
  const safe = new Set([first, ...nbrs(first)]);       // 9 protected squares
  const pool = [];
  for (let i = 0; i < G.n; i++) if (!safe.has(i)) pool.push(i);
  for (let k = 0; k < G.m; k++){                       // partial shuffle
    const j = k + rnd(pool.length - k);                // pick from what is left
    [pool[k], pool[j]] = [pool[j], pool[k]];           // swap into position k
    G.mine[pool[k]] = 1;                               // the first m entries are the mines
  }
  for (let i = 0; i < G.n; i++) if (!G.mine[i]){       // fill the numbers
    let c = 0; for (const j of nbrs(i)) c += G.mine[j];
    G.adj[i] = c;
  }
}
```

**Why a partial shuffle?** We only need `m` random squares, not a fully shuffled board. Shuffling just the first `m` positions (Fisher-Yates, stopped early) is faster and has no bias. The tempting alternative, "pick a random square, retry if it is already a mine", gets slow when the board is nearly full of mines.

**Why the custom size limit is `w × h − 9`:** the 9 protected squares can never hold mines, so a board with more mines than that cannot be built.

> **Common mistake:** starting the timer on page load. Start it on the first click, inside the same function that calls `place()`.

### 3.3 Opening empty areas: use a queue, not recursion

**The idea:** when you open a square whose number is 0, all its neighbours open too, and so on. The classic way is a recursive function. On a 30×16 board that can nest hundreds of calls deep. A queue (breadth-first search) does the same job with no stack risk.

```js
const q = [i], depth = new Map([[i, 0]]);
G.st[i] = 1; let head = 0;
while (head < q.length){
  const c = q[head++];                                   // take the next square
  if (G.adj[c] === 0)                                    // only empty squares spread
    for (const j of nbrs(c))
      if (G.st[j] !== 1 && G.st[j] !== 2 && !G.mine[j] && !depth.has(j)){
        depth.set(j, depth.get(c) + 1);                  // one step further from the click
        G.st[j] = 1; q.push(j);
      }
}
q.forEach(c => paint(c, true, Math.min(depth.get(c) * 22, 600)));   // delay grows with distance
```

**Nice side effect:** because the queue visits squares in rings around the click, `depth` is the distance from the click. Using it as the animation delay (`22 ms` per step, capped at `600 ms`) gives the ripple effect for free.

Rules inside that loop worth noticing:
- Flags (`st === 2`) are **not** opened, so a wrong flag blocks the spread. That matches the real game.
- A square is marked open (`st = 1`) **when it is queued**, not when it is processed. That stops the same square being queued twice.

### 3.4 Chording (clicking a number to open its neighbours)

```js
function chord(i){
  if (!G || G.over || G.st[i] !== 1 || !G.adj[i]) return;      // must be an open number
  const ns = nbrs(i); let f = 0;
  ns.forEach(j => { if (G.st[j] === 2) f++; });                // count flags around it
  if (f !== G.adj[i]) return;                                  // flags must match the number exactly
  const todo = ns.filter(j => G.st[j] === 0 || G.st[j] === 3); // closed or "?" squares
  const hit = todo.find(j => G.mine[j]);
  if (hit !== undefined){ lose(hit); return; }                 // a wrong flag means a mine is opened
  todo.forEach(j => revealCell(j));
}
```

The rule is exact: if you flagged the wrong square, chording opens a real mine and you lose. That is correct behaviour, so do not "fix" it.

### 3.5 Win, lose and the timer

- **Win test:** `opened >= n - mines`. Count as you open, so there is no scan of the board.
- **Lose:** reveal all mines, sorted by distance from the clicked one so they pop outward like an explosion. Mark wrong flags.
- **Timer:** store `performance.now()` at the first click. Show `performance.now() - t0` using `requestAnimationFrame`. Save the result rounded to the millisecond.

**Why `performance.now()` and not `Date.now()`?** `Date.now()` follows the system clock, which can jump (time sync, daylight saving). `performance.now()` is monotonic: it only moves forward at a steady pace, which is what you want for timing.

**Why `requestAnimationFrame` and not `setInterval`?** It runs once per screen refresh and pauses in hidden tabs, so it is cheap. The displayed time looks smooth, while the *saved* time comes from the exact start and stop stamps, so it does not depend on how often the screen updated.

### 3.6 Input: use pointer events

Mouse, touch and pen all fire pointer events, so one set of handlers covers every device.

| Device | Action | Result |
|---|---|---|
| Mouse | left click | open, or chord if the square is an open number |
| Mouse | right click | flag, then `?` if question marks are on, then clear |
| Mouse | middle click, or left and right together (`e.buttons === 3`) | chord |
| Touch | tap | open |
| Touch | long-press (about 380 ms) | flag, with a short vibration |
| Any | the Flag button or the `F` key | switches taps into flag mode |

How the long-press works: on `pointerdown` start a timer. If `pointerup` arrives first it is a tap. If the timer fires first it was a long-press, so flag and remember that it happened (`down.long = true`) so the following `pointerup` does not also open the square.

```js
grid.addEventListener('pointerdown', e => {
  const i = cellOf(e); if (i < 0) return;
  if (e.pointerType === 'mouse' && e.buttons === 3){ chord(i); down = null; return; }
  down = { i, btn: e.button, long: false, timer: 0 };
  if (e.pointerType !== 'mouse' && S.longPress && !flagMode)
    down.timer = setTimeout(() => { if (down){ down.long = true; toggleFlag(down.i); navigator.vibrate?.(25); } }, 380);
});
```

> **Common mistake:** using `click`. It cannot tell you which button was used on touch, cannot do long-press, and fires late on some phones. Also remember to cancel the timer on `pointerup`, `pointercancel` and `pointerleave`, otherwise a finger that slides away still flags a square.

The browser's right-click menu is blocked on the board (`contextmenu` + `preventDefault`), and `contextmenu` events coming from touch are ignored so a long-press never flags twice.

### 3.7 Painting: only touch the DOM when something changed

A Hard board has 480 squares. Rewriting all of them on every click would be slow, so `paint(i)` builds the class string for a square and compares it with the last one it applied:

```js
if (c._cls !== cls){ c.className = cls; c._cls = cls; }          // only write if different
if (c.textContent !== String(txt)) c.textContent = txt;
```

Reading a cached JS property is far cheaper than touching the DOM. This is the same idea frameworks use (a "virtual DOM"), done by hand in two lines.

The checkerboard pattern comes from the index: `((x + y) & 1) ? 'b' : 'a'`.

### 3.8 Fitting the board to the screen

Square size is held in a CSS variable (`--cs`). `fit()` works out the biggest size that still fits the container width, never below 22 px and never above the player's chosen size, then resizes the effects canvas to match. It runs on start, on settings change and on window `resize`.

### 3.9 Effects on a canvas layer

Explosions and confetti are hundreds of tiny moving dots. Doing that with DOM elements would be slow, so they are drawn on a `<canvas>` placed over the board:

- Each particle is an object with position, velocity, gravity and a life counter.
- One `requestAnimationFrame` loop moves and draws them all, and **stops by itself when the list is empty**. A loop that never stops wastes battery.
- Effects are separate toggles (ripple, explosion, shake, confetti) so players can turn off what they dislike.

### 3.10 Sound with the Web Audio API

No sound files. Short beeps are generated with an oscillator and a gain envelope:

```js
const tone = (f, t0, d, type = 'triangle', v = .05) => {
  const o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime + t0;
  o.type = type; o.frequency.value = f;
  g.gain.setValueAtTime(v, t);
  g.gain.exponentialRampToValueAtTime(.0001, t + d);     // fade out to avoid a click at the end
  o.connect(g); g.connect(AC.destination); o.start(t); o.stop(t + d);
};
```

Two rules: create the `AudioContext` **lazily on the first sound** (browsers only allow audio after a user gesture), and wrap it all in `try/catch` so a browser without audio never breaks the game. Sound is off by default.

---

## 4. Part B: settings, storage and look

### 4.1 One list describes the whole settings panel

Instead of writing HTML for each option, every setting is an object in a `SCHEMA` list:

```js
{ k:'cellSize', t:'range', l:'Square size', min:22, max:52, fmt:v => v + ' px' }
{ k:'chord',    t:'toggle', l:'Click a number to open its neighbours', h:'When the flags around it match the number' }
{ k:'cw', t:'range', l:'Custom width', min:5, max:40, dep:s => s.level === 'custom', restart:true }
```

One small function (`buildControl`) turns each item into a toggle, slider or dropdown. The same list also gives you the defaults, the validation and the "restart the game when this changes" rule.

**Why this is worth it:** adding a new option is one line, and it is impossible for the panel and the saved settings to drift apart.

Flow when a control changes: `commit(item, value)` sets the setting, saves it, re-applies the look, restarts the game if the item says `restart: true`, then re-syncs every control (`syncAll`) and greys out controls whose `dep` rule is false (`syncDeps`), for example the custom-size sliders when the level is not Custom.

### 4.2 Loading saved settings safely

```js
function loadSettings(){
  let saved = {}; try { saved = JSON.parse(lsGet(KEY) || '{}') || {}; } catch (e) {}
  const out = {};
  for (const k in DEFAULTS)
    out[k] = (typeof saved[k] === typeof DEFAULTS[k]) ? saved[k] : DEFAULTS[k];   // type must match
  // ...then clamp every slider to its min/max and check every dropdown value still exists
  return out;
}
```

Two protections in one place:
1. **New setting added later?** It is not in old saves, so it falls back to the default.
2. **Old or corrupted value?** If the type no longer matches, it is replaced by the default.

All `localStorage` calls go through small wrappers with `try/catch`, because storage can be blocked (private windows, strict browser settings) and a thrown error would otherwise stop the whole page.

Storage keys are prefixed (`kevinhyhau.ch1.*`) so chapters never overwrite each other's data, and each has a version (`.v1`) so you can change the format later.

### 4.3 Theme and accessibility

- **Colours are CSS variables** (`--bg`, `--fg`, `--accent`, ...). Dark and light mode just swap the variables. The page also carries a fallback copy of the site's variables, so it still looks right if `../style.css` fails to load.
- **Respect `prefers-reduced-motion`:** the defaults for ripple, explosion, shake and confetti are *off* when the user's system asks for less motion.
- **Real controls:** switches are `<button role="switch" aria-checked>` with an `aria-label`, so screen readers announce them correctly.
- **Never rely on colour alone:** flags and mines also use symbols (🚩 and 💣), not just colours.

---

## 5. Part C: the leaderboard backend

### 5.1 Why the server must do the checking

Anything running in the browser can be changed by the player (open the console, call the same URL with any number). So the **server** has to decide what is acceptable. The page does the same checks too, but only to be friendly (show an error before sending), never to be safe.

### 5.2 The tables

```sql
CREATE TABLE IF NOT EXISTS scores (
  id   INTEGER PRIMARY KEY AUTOINCREMENT,
  d    TEXT    NOT NULL,            -- level: easy / medium / hard
  n    TEXT    NOT NULL,            -- player name
  t    INTEGER NOT NULL,            -- time in milliseconds
  at   INTEGER NOT NULL,            -- when it was set (unix ms)
  ph   TEXT    NOT NULL,            -- salted hash of the player's IP (the IP is never stored)
  cc   TEXT    NOT NULL DEFAULT '', -- country code, only if the player agreed
  city TEXT    NOT NULL DEFAULT ''  -- city, only if the player agreed
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_player ON scores (d, ph);   -- one row per player per level
CREATE INDEX        IF NOT EXISTS idx_rank  ON scores (d, t, at);
CREATE TABLE IF NOT EXISTS rl (ph TEXT PRIMARY KEY, ts INTEGER NOT NULL);   -- rate-limit marks
```

Why each piece exists:

| Piece | Reason |
|---|---|
| `t` as an integer in **milliseconds** | No floating point rounding problems, easy to compare and sort |
| `ph` (hash) instead of the IP | We can tell "the same player" without keeping personal data |
| **unique index** `(d, ph)` | The database itself guarantees one row per player per level, even if two requests arrive together |
| index `(d, t, at)` | The top-20 query sorts by exactly these columns, so it reads the index instead of the whole table |
| `cc` and `city` default to `''` | Location is optional. Empty text means "not shared" |
| table `rl` | Remembers the last submission time per player, for the rate limit |

> **Senior tip:** put the rule in the database (unique index) *and* in the code. Code has bugs and race conditions, constraints do not.

### 5.3 Two endpoints, one URL

| Method | Request | Returns |
|---|---|---|
| `GET` | `/api/leaderboard?d=easy` | `{ scores: [top 20] }` |
| `GET` | `/api/leaderboard?d=easy&t=12345` | the same, plus `rank`, `total`, `keep` ("where would 12.345 s place?") |
| `POST` | `/api/leaderboard` with `{ d, n, t, loc }` | `{ scores, rank, improved, best, total, keep }` |

### 5.4 Validation on POST (in this order)

```js
const NAME_OK = /^[\p{L}\p{N}][\p{L}\p{M}\p{N} ._-]{1,15}$/u;
const n = String(b.n || '').normalize('NFC').replace(/\s+/g, ' ').trim();
if (!NAME_OK.test(n)) return json({ error: NAME_MSG }, 400);
if (!LEVELS.includes(d)) return json({ error: 'bad level' }, 400);
if (!(t >= MIN_MS[d] && t <= MAX_MS)) return json({ error: 'time not accepted' }, 400);
```

- **Name:** 2 to 16 characters, letters from any language, numbers, spaces, `.`, `_`, `-`. It must start with a letter or number. Nothing else is accepted, so no quotes, brackets, slashes or `<script>`. `normalize('NFC')` makes visually identical text identical (for example "é" typed two different ways), and collapsing spaces stops "A&nbsp;&nbsp;B" tricks.
- **Level:** whitelist, never "anything that looks right".
- **Time:** must be between a minimum and one hour. The minimum per level (`700 / 3000 / 15000` ms) is "faster than a human can clear it", which blocks the laziest cheats.

> **Common mistake:** validating only on the page. Anyone can send a request without the page.

### 5.5 Who is "a player"? A salted hash of the IP

```js
async function hashIp(ip, salt){
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(salt + '|' + ip));
  return [...new Uint8Array(buf)].slice(0, 16).map(b => b.toString(16).padStart(2, '0')).join('');
}
```

- **Hash:** a one-way fingerprint. You can compare two of them, but you cannot get the IP back from one.
- **Salt:** a secret string mixed in first. Without it, someone could hash every possible IPv4 address (only about 4 billion) and look yours up. With a secret salt they cannot. The salt is set as the `SALT` variable in Cloudflare, never in the code.
- **Trade-off to explain to others:** a shared office or school network looks like one player. That is acceptable for a hobby leaderboard. For a serious one you would add accounts.

### 5.6 Rate limiting

Players should not be able to hammer the endpoint. The `rl` table stores the time of the last submission per `player + level`, and the Worker rejects anything sooner than the cooldown:

| Level | Minimum wait between submissions |
|---|---|
| Easy | 10 s |
| Medium | 20 s |
| Hard | 80 s |

The reply is HTTP **429** with a message such as "Too many submissions - wait 7 seconds". Old rows (older than a day) are deleted on every submit so the table never grows.

### 5.7 The key query: keep a score only if it is better

```sql
INSERT INTO scores (d, n, t, at, ph, cc, city) VALUES (?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(d, ph) DO UPDATE SET
  n = excluded.n, t = excluded.t, at = excluded.at, cc = excluded.cc, city = excluded.city
WHERE excluded.t < scores.t;
```

Read it like this:
1. Try to insert the new row.
2. If this player already has a row for this level (the unique index says conflict), **update the existing row instead**...
3. ...**but only if the new time is faster** (`WHERE excluded.t < scores.t`). `excluded` means "the row I just tried to insert".

Example: a player has 45.2 s saved. They submit 50.0 s: nothing changes. They submit 40.1 s: the row becomes 40.1 s.

The Worker then checks `meta.changes > 0` to know whether the time **improved**, and tells the page, so it can say "you already have a faster time, kept that one".

> **Why not "SELECT first, then INSERT or UPDATE"?** Two requests can arrive between your SELECT and your write, and both think the row is missing. One statement is atomic, so this cannot happen.

### 5.8 Trimming and batches

After the upsert, a second statement deletes everything outside the best `KEEP` (520) rows for that level. The page only shows the top 20, but 520 are kept so a player ranked 300th can still be told their real rank.

Both statements go in one `env.DB.batch([...])` call, so they are applied together or not at all.

### 5.9 Rank and ties

- Sort order everywhere is `t ASC, at ASC, id ASC`: fastest first, and on a tie the player who set it **earlier** ranks higher.
- Rank = "how many stored times are better than mine" + 1.
- For the "where would this time place?" question the Worker counts rows with `t < ?`, plus 1.

### 5.10 Location is opt-in

Cloudflare tells the Worker the visitor's country and city (`req.cf`). The Worker stores them **only if the player ticked the box** (`loc: true`). The code also cleans them: country letters only (2 characters), and control characters, quotes and angle brackets stripped from the city, length capped at 40.

Privacy checklist for this feature: opt-in, one-way hashed identity, no IP stored, no cookies, location can be left out.

### 5.11 Responses, CORS and caching

```js
const cors = {
  'Access-Control-Allow-Origin': env.ALLOW_ORIGIN || '*',
  'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
  'Cache-Control': 'no-store'
};
```

- **CORS** only matters when the page and API are on different origins. Here they are the same origin, but the headers are harmless. Set `ALLOW_ORIGIN` to your site address to lock it down.
- **`no-store`** stops browsers and CDNs from showing an old leaderboard.
- Errors return a short fixed message. The real exception is **never** sent to the player, because it could leak table or code details.
- `OPTIONS` requests (the browser's pre-flight check) get an immediate `204`.

### 5.12 One Worker for the API and the website

```js
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === '/api/leaderboard') return api.fetch(req, env);   // API
    return env.ASSETS.fetch(req);                                          // everything else: the static site
  }
};
```

`env.ASSETS` and `env.DB` are **bindings**: names the platform gives your code for resources you configured in `wrangler.jsonc`. If the name in the config and the name in the code differ by one letter, you get `undefined` at runtime, not a helpful error.

---

## 6. Part D: the leaderboard on the page

### 6.1 Where do the scores come from? (fallback chain)

1. If `LEADERBOARD_URL` is set, fetch the global list from the Worker. On success, keep a copy in `localStorage`.
2. If the fetch fails (or the URL is empty), show the **local copy**.
3. The panel shows which mode it is in ("Global", "Global unreachable, showing this device", or "This device only"), so nobody is confused.

### 6.2 Does this time qualify?

```js
const list = await fetchBoard(S.level);
const qual = list.length < 20 || ms < list[list.length - 1].t;     // room in the top 20, or faster than 20th place
```

- **Qualifies:** show the banner and open the name box with the rank.
- **Does not qualify:** ask the server for the rank (`?t=`). If it is within the 520 stored places, still offer to save it, so players always see progress.
- **Custom boards** are never ranked.

### 6.3 Name box

The same name rule runs on the page first (instant, friendly error text) and then again on the server (the real check). The name and the location choice are remembered in `localStorage` for next time. After a save the page shows a toast such as "Saved! You are #12 of 340" and highlights your row in the table.

---

## 7. Deployment

### 7.1 Steps

1. **Create the D1 database** in the Cloudflare dashboard (this project uses one named `player_score`). Open its **Console** tab and run the SQL from section 5.2 once.
2. **Configure the project** with `wrangler.jsonc`:

   ```jsonc
   {
     "name": "main",
     "main": "src/index.js",
     "compatibility_date": "2025-09-27",
     "assets": { "directory": "./public", "binding": "ASSETS" },
     "d1_databases": [
       { "binding": "DB", "database_name": "player_score", "database_id": "<your database id>" }
     ]
   }
   ```
3. **Folder layout** the config expects:

   ```
   repo/
   ├─ wrangler.jsonc
   ├─ src/index.js          <- the Worker
   └─ public/               <- the website (chapter1.html, style.css, ...)
   ```
4. **Point the page at the API:** `const LEADERBOARD_URL = '/api/leaderboard';`. Leave it `''` while testing offline.
5. **Set variables** in the Worker settings: `SALT` (a long random text; keep it secret) and, optionally, `ALLOW_ORIGIN`.
6. **Push to the repository.** Cloudflare builds and deploys automatically.

### 7.2 Variables and test switches

| Name | Purpose |
|---|---|
| `SALT` | Secret mixed into the IP hash. Change it and every player becomes "new" |
| `ALLOW_ORIGIN` | Restricts which website may call the API (default: any) |
| `MIN_SCALE` | Multiplies the minimum-time rule. Set small while testing so you can submit quick fake times |
| `NO_RATE_LIMIT` | Turns the rate limit off while testing. **Remove it again for production** |

### 7.3 How to test the API without the page

```bash
# 1. read the Easy board
curl "https://YOUR-SITE/api/leaderboard?d=easy"

# 2. ask where 12.345 s would rank
curl "https://YOUR-SITE/api/leaderboard?d=easy&t=12345"

# 3. submit a (test) score
curl -X POST "https://YOUR-SITE/api/leaderboard" \
  -H "Content-Type: application/json" \
  -d '{"d":"easy","n":"Test Player","t":15000,"loc":false}'
```

Expected failures to try on purpose (each should be rejected, which proves the checks work):

| Try this | You should get |
|---|---|
| level `"expert"` | `400 bad level` |
| name `"<b>x</b>"` | `400` with the name rule message |
| time `100` on easy | `400 time not accepted` |
| the same POST twice in a row | `429 Too many submissions` |

Clean up test rows in the D1 Console: `DELETE FROM scores WHERE n = 'Test Player';`

### 7.4 Two versions of the page

There is the local test copy (`LEADERBOARD_URL = ''`, scores stay on the device) and the deployed copy (`'/api/leaderboard'`). If a change works locally but not live, compare that one line first.

---

## 8. Mistakes to avoid (quick reference)

| Mistake | What goes wrong | What this project does |
|---|---|---|
| Placing mines at page load | First click can lose | Place after the first click, keep a 3×3 safe zone |
| `i - 1` / `i + 1` for neighbours | Phantom neighbours across row edges | `x`, `y` maths with bounds checks |
| Recursive flood fill | Stack overflow on big boards | Queue |
| Timing with `Date.now()` | Clock jumps change the result | `performance.now()` |
| Trusting the browser | Fake times and names in the database | Server validates everything |
| Building SQL with string concatenation | SQL injection | Bound parameters (`.bind(...)`) only |
| "SELECT then INSERT" for one-per-player | Duplicates under concurrent requests | Unique index + upsert with `WHERE` |
| Storing the IP | Personal data you must now protect | Salted hash, IP never stored |
| Showing raw error text | Leaks internals | Fixed short messages, `500` for anything unexpected |
| Assuming `localStorage` works | Page crashes in private mode | `try/catch` wrappers and defaults |
| Hard-coding every setting in HTML | Panel and saved data drift apart | One `SCHEMA` list drives everything |
| Animation with no off switch | Motion sickness, battery drain | Separate toggles, reduced-motion default |

---

## 9. Try it yourself (exercises)

1. **Easy:** add a fourth level, "Expert", 30×20 with 140 mines. Where do you need to change the code, and what must change on the server? (Hint: the `LEVELS` list exists in both places.)
2. **Easy:** make Medium's cooldown 30 seconds. Which file, which line?
3. **Medium:** add a "no flags" challenge toggle. Which functions would need to check it?
4. **Medium:** show each player's *own* best time on every board tab, not only the current level.
5. **Hard:** add a daily seeded board so everyone plays the same mines. You will need a seeded random number generator instead of `Math.random()`, and a separate leaderboard key per date.
6. **Hard:** write a small script that submits 600 random scores to a test database and confirms the trim keeps exactly 520 rows.

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **Cloudflare Worker** | A small JavaScript program that runs on Cloudflare's servers close to the user, with no server for you to manage |
| **D1** | Cloudflare's SQLite database, used from a Worker |
| **Binding** | A named connection (like `DB` or `ASSETS`) that the platform gives your code, defined in `wrangler.jsonc` |
| **Upsert** | "Insert, or update if it already exists" in one statement |
| **Index** | A sorted shortcut the database keeps so it can find or sort rows without reading the whole table |
| **Unique index** | An index that also refuses duplicates |
| **Bound parameter** | A `?` placeholder in SQL filled in separately, so user text can never be treated as SQL |
| **Hash / salt** | A one-way fingerprint of some data, and a secret added first so it cannot be guessed by brute force |
| **CORS** | The browser rule about which websites may call which APIs |
| **Rate limit** | A cap on how often one user can do something |
| **BFS (queue flood fill)** | Visiting items ring by ring from a start point, using a queue |
| **Chording** | Clicking an open number to open all its neighbours once the right number of flags is placed |
| **Pointer events** | One set of browser events that covers mouse, touch and pen |
| **Monotonic clock** | A timer that only moves forward at a steady rate (`performance.now()`) |
| **Idempotent** | Doing it twice has the same effect as doing it once (the upsert is, for equal or slower times) |

---

## 11. Ideas for later

- Show "personal best" and "global rank" on the finish banner for every level.
- Add the daily seeded board (exercise 5).
- Move the cooldown values into variables so they can change without a code edit.
- Add a simple replay check (store the click sequence, verify on the server) if cheating ever becomes a real problem. It is a big job, so only do it if you need it.

## Update: easier number clicks

- On an opened number, **left-click, right-click, middle-click, double-click, or both buttons together** all open the squares around it (when the flags match the number). Before, only a left-click or both-buttons worked, and both-buttons often failed because browsers send the second button as a plain mouse event, not a new press.
- A press can **drift up to about 14 pixels** before release and still counts, so a slightly shaky click no longer cancels.
- While you hold a number, its unopened neighbours get a **yellow outline** so you can see what will open. Numbers now show a pointer cursor.
- If the flags don't match, the number **shakes** and the status line says how many flags are missing or too many.
- Caveat: tested with scripted mouse clicks, not a real mouse or phone. The two-button press depends on your mouse and trackpad.

## Update: installable app (PWA)

- Chapter 1 now ships as a folder like the later chapters: `index.html`, `manifest.json`, `sw.js` and `icons/`. On a phone you can use Share, then Add to Home Screen (iPhone), or the browser's Install option (Android/Chrome), and it opens full screen like an app.
- The service worker saves the page so it opens offline. It does **not** save the leaderboard (`/api/` calls always go to the network), so scores are never stale.
- Caveat: tested in a desktop browser (manifest, icons and service worker load), not on a real phone. Chapters 2 to 14 (except 12) are still the older single-file version.
