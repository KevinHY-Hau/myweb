[[_TOC_]]

# 2 players, online: how the play-with-a-friend system works

> **Idea:** one shared system that lets two people play any of 25 board games across the internet. One player taps "🌐 2 players, online", gets a link and a QR code, and the friend opens it on their phone. There are no accounts and no app store. It has chat, rematches with swapped colours, a series score, and it survives a phone going to sleep.
> **Files:**
> - **Server** (Cloudflare Worker): `worker/src/play_room.js` (one table), `play_logic.js` (the referee, pure functions), `chat.js`, `lobby.js` (the table limit), `games/registry.js` and one engine file per game (`games/chNN.js`). Banqi has its own room (`banqi_room.js`) because of its hidden pieces.
> - **Pages:** `games/online.js` (the card, QR code, connection, resign, rematch, chat), `games/qrcode.js`, `games/demo.js` (watch the computer play both sides). Each chapter page adds a small adapter.
> - **Tools:** `tools/make_engine_kit.py` copies a chapter's own rules into a server engine file.
> **Before this:** Chapters 22–24 (rules engine shared by page and Node), Chapter 59 (a move as one integer), Chapter 65 (lockstep for a physics game).

---

## 1. The big picture

```
 phone A ──WebSocket──┐                        ┌── registry.js → chNN.js (the chapter's OWN rules)
                      ├── PlayRoom (1 per table) ─┤
 phone B ──WebSocket──┘   move list, score,    └── chat.js
                          chat, seat secrets
```

- **The server is the referee.** Every move is checked with the **same rules code the page runs**, copied from the page. Nobody can send an illegal move, move twice, or fake a dice roll.
- **The page still does everything visual.** A move from your friend is played exactly like a computer move: same animation, same sound. The online code only decides *where* the move comes from.
- **One table = one Durable Object.** A Durable Object is a tiny server with its own storage, created on demand by Cloudflare and given an unguessable 64-character id. That id is the room in the link.
- **What is stored:** only the live game (options, move list, series score, the last 50 chat lines, and a random secret per seat). The table is deleted when both players leave, after 10 minutes with nobody connected mid-game, or after 30 minutes with nothing happening.

## 2. The game list: one registry, 25 engines

- `registry.js` lists each game:

```js
ch71: { name: 'Football Chess', emoji, blurb, ENGINE, OPTS, DEFAULTS }
```

- **`ENGINE()` returns an object with:**
  - `newGame(opts, seed)`, `play(state, move)`, `legal(state)`;
  - a state shaped `{ turn: 0|1, over, winner }`, where `winner -1` means a draw.
- **`OPTS` / `DEFAULTS`:** the options the host may pick (board size, rule set …). `cleanOpts` keeps only listed keys with listed values, so a hacked link cannot send `size: "DROP TABLE"`.
- **Where the engines come from:** `make_engine_kit.py` cuts the rules section out of a chapter page (everything between, say, `const MR = (() => {` and its `module.exports` line). It then adds a small wrapper that maps the chapter's own state to the shared shape. The server and the page run the same code, so they cannot disagree about a rule.
- **The play page** (`/games/play/`) reads the registry through `/api/play/stats`, so a new game appears there by itself.

## 3. A move's journey

1. You tap a square. The page's adapter does **not** play the move; it calls `net.send(m)`. The page locks input (`sh.busy`).
2. The server's `onMove` checks, in order:
   - Is the game started and not over?
   - Is it your turn? Your seat is turned into your **side** (colour), which swaps every rematch: `side = (seat + games) % 2`.
   - Is `m` a safe integer, and legal by the engine?
3. The server stores the move, then sends `{ t: 'mv', m, n }` to **both** phones. `n` is the move's number in the list.
4. Each phone checks `n`. If it is not exactly "my count + 1", a message was missed, so the phone asks for the whole state again (`sync`). Otherwise it plays the move with animation.
5. If the move ended the game, the server also sends `{ t: 'end', w, why, score }`.

**Why the echo:** even your own move is only played when it comes back. Both screens apply the same moves in the same order, so they cannot drift apart.

## 4. Moves are numbers, and the state is the move list

- **Every game encodes a move as one integer.** Examples:

| Game | Encoding |
|---|---|
| Flock | `from × 64 + to` |
| Tafl and older KIT games | the move's position in the legal-move list |
| Football Chess | `(player + 1) × 10⁶ + to × 1000 + ball target` |
| Pirate Cannons | shell, angle and power packed into one number |

- **The server never stores the board.** It stores the **move list** and rebuilds the board by replaying it (`engineState`). It keeps a cache keyed by (game number, move count), so a busy table doesn't replay every time.
- **A reload is free:** the page asks for the state, gets the move list, and replays it quickly without animation (`sh.reset`).

## 5. Optional engine hooks (for the harder games)

The basic engine is three functions. Harder games add hooks; a game without them works exactly as before.

| Hook | Problem it solves | First used by |
|---|---|---|
| `isLegal(s, m, side)` | Go has hundreds of moves: check one instead of listing all | Go |
| `CHANCE` + `chance(rnd)` | **Dice:** the player only *asks* for a throw; the server throws with a secure random number and stores the result | Aeroplane Chess, Backgammon, Runes |
| `view(s, side)` | **Secrets:** each player gets only what they may know | Chess Variants (secret piece), Pirate Cannons (the seed) |
| `extra` / `extraFor(s, side)` | a note with each move: public, or **private per seat** | Chess Variants, Mahjong (each player's own tiles) |
| `mayMove(s, side)` | both players may act at once | Mahjong claims, the Football Chess shoot-out, Pirate Cannons' "game over" report |
| `auto(s)` | computer seats move at once, inside the server | Mahjong's two animal players |
| `seal(s, m, side)` | a **simultaneous secret choice** is stored scrambled, so the other phone cannot peek | Football Chess penalties |
| `endInfo(s)` | reveal everything at the end (both secrets, the whole wall) | Chess Variants, Mahjong |

- **The seed stays on the server.** Random starts (Chess960, the Mahjong wall) come from a seed only the server knows. The server can replay the game; a player cannot work out the hidden parts.

## 6. The page side: `online.js` and the adapter

- **`online.js` is shared by every game.** It draws:
  - the "Create game" card with a link, Copy and Share buttons, and a QR code;
  - the connection status, the series line ("you 2 – 1 friend"), Resign and Rematch, the end screen, and the 💬 chat.
- **Each chapter gives it an adapter object `sh`:**
  - `cfg`: title, the host's options, status text, win and draw text;
  - `reset(side, moves, msg)`: rebuild from the server;
  - `doMove(m)`: play one move with animation;
  - `state`: whose turn it is, and whether the game is over;
  - small hooks: `newGame`, `renderSetup`, `after`.
  - Typical size: about 30 lines per chapter.
- **Small rules that matter:**
  - online, the computer player is switched off (`isAI` checks `!sh.net`);
  - undo and hint are disabled;
  - New game becomes **Resign**, which needs two taps so nobody gives up by accident;
  - the host's rules can't be changed mid-game.
- **Your seat secret** is kept in `localStorage` for that room (the last 5 rooms, for 24 hours). A reload, or a phone that slept, gets the **same seat** back. Open the link in another tab and the older tab is told "replaced".
- **Reconnecting:**
  - a ping every 25 s, and "dead" after 70 s of silence;
  - retries with a growing delay (up to 4 s, 40 tries);
  - an immediate retry when the tab becomes visible or the network comes back.

## 7. Safety and limits

- **Who can connect:** only pages from the same site (the `Origin` header is checked), and only two seats per table.
- **Size and speed:**
  - a message is at most 1,200 characters;
  - more than 30 messages in 5 seconds closes the connection.
- **Table limit:** the lobby allows 200 open tables for the whole site (optionally fewer per game). When full, a new table is refused with "All tables are busy", but people can still join existing ones.
- **Chat (`chat.js`):**
  - cleaned to plain text: no control characters, no hidden right-to-left tricks, one line, at most 200 characters (an emoji or a Chinese character counts as one);
  - at most 6 lines in 10 seconds;
  - shown with `textContent`, never as HTML;
  - Chinese and Japanese typing: the Enter that picks a character never sends the message.

## 8. Physics games: lockstep instead of a referee

Pirate Cannons cannot have its physics checked by the server (Cloudflare Workers are not built for heavy simulation). So it uses **lockstep**:

- the server keeps only the turn order, the move list and a seed;
- both phones run identical physics from that seed, with a fixed time step and their own maths functions, so every browser gets bit-identical results;
- each move starts from a snapshot taken when the world began waiting.

Chapter 65's page explains it in full. The trade-off is honest: the result comes from the players' phones.

## 9. How it was tested

- **`test_play_logic_all.mjs`:** random full games for every engine, every option set, through the real `onMove`, plus a rematch each time. In one run: **767 random games across 23 engines, all ended correctly**, and junk options were dropped.
- **Two-browser tests** (Playwright against `wrangler dev`):
  - two phones play whole games, with a reload mid-game and a rematch with swapped sides;
  - chat in Chinese, Japanese and emoji;
  - Mahjong (private hands), Football Chess (sealed penalties), Pirate Cannons (36 move-by-move world comparisons, identical).
- **Hook tests:** the sealed penalty value is evenly spread whatever was chosen, and a reload mid-shoot-out replays the same result.

## 10. Common mistakes

- **Trusting the client.** If the page decides whether a move is legal, a modified page can cheat. The server must check.
- **Two copies of the rules.** Hand-writing the server rules again means they will disagree one day. Copy the page's code with a tool.
- **Storing the board instead of the moves.** Boards are big and get out of step; a move list is small, and replays to the same board.
- **Playing your own move at once.** Then a refused or lost move leaves your screen wrong. Wait for the echo.
- **Forgetting secrets.** Sending the whole state to both phones leaks hidden pieces. Send each player a view.

## 11. Exercises

1. Add a "draw offer" message: one player offers, the other accepts, and `G.res` becomes a draw.
2. Add spectators: a third kind of connection that gets the moves but has no seat.
3. Add a chess clock: the server stores time left per side and ends the game when one reaches zero (use the room's alarm).

## 12. Honest limits

- Two players per table only (Mahjong fills the other two seats with computer players).
- No accounts, no rankings, no saved history. A finished table is deleted.
- In Pirate Cannons the result is reported by the phones, so it is for friends, not ranked play.
- Tested with two browsers on one computer, not on real phones on different networks.
