[[_TOC_]]

# Chapter 43: Chess Variants, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** normal chess (the engine from chapter 5, without the puzzles) plus ways to play it blind or with a twist: **hide the pawns, show only the pawns, hide everything** (a piece shows for about 3 seconds when it moves), **a secret queen (or rook, bishop, knight) disguised as a pawn**, **Chess960 back rows**, and a **board editor**.
> **Files:** `projects/ch43/chess.js` (the chapter-5 engine, no drawing), `variants.js` (secret pieces, scrambles, editor checks, no drawing), `game.js` (board, blind display, input, editor, game flow), `tools/rulecheck.js` (checks for both layers), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon43.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, reuse a proven engine, put the twists in a layer on top.** `chess.js` is copied unchanged from chapter 5. It already matches the published move counts (20, 400, 8,902, 197,281 from the start, and 97,862 at depth 3 for the "Kiwipete" position), and `rulecheck.js` repeats those two checks so a bad copy would be caught. Everything new lives in `variants.js`, which only *calls* the engine.
- **Idea 2, a secret piece is a pawn plus a note.** A game state is `{ fen, sec }`. The `fen` always shows the secret piece as a pawn, so check, pins and the draw rules treat it as a pawn. `sec` says *which* pawn is really a queen, rook, bishop or knight, as `{ sq, type }` for each colour.
- **Idea 3, two kinds of move for one piece.** `vLegal` lists the normal engine moves (the secret piece moves like a pawn), then builds a second position with the piece turned into what it really is, and adds those moves as **reveal** moves. A move that has the same from and to squares as a pawn move counts as a pawn move, so a queen stepping one square forward does not give the secret away. A pinned secret bishop correctly has no reveal moves, because the second position knows about the pin.
- **Idea 4, playing a move and keeping the note up to date.** `vPlay` makes the move on the right position, then fixes `sec`: the note follows the pawn when it moves, disappears on a reveal or on promotion, and is reported when the piece is captured while disguised. It also builds the move text; a reveal gets a `*` (for example `Qa5*`).
- **Idea 5, what the computer knows.** The computer searches a *belief position*: its own secret piece turned into the real thing, the human's secret piece left as a pawn (it can't know). The best move it finds is then looked up in `vLegal`, so it can never play an illegal move. Because the belief position only differs in the computer's own piece, the move is always found there; a plain-position search is kept as a safety net.
- **Idea 6, blindness is only about drawing.** The game never hides anything from itself. `visAlpha(square, piece, time)` answers "may the player see this piece right now?" from the blind mode, a flash timer (set when a piece moves), the peek timer, an "own pieces visible" option and the game-over flag. Hiding things in the move list, the captured pieces, the legal-move dots and the check highlight follows the same rule, so nothing leaks through a side door.

## 2. Chess960 and the editor

- `vStartFen` shuffles the eight back-row pieces. The screen offers Chess960 only (the code can also do a free shuffle, mirrored or per side). It keeps shuffling until the bishops stand on opposite colours and the king is between the rooks. Castling is switched off in all of them (the chapter-5 engine only knows the normal castling squares).
- `vValidate` checks any position typed in the editor: 8 rows of 8, only real pieces, exactly one king each, at most 8 pawns and 16 pieces, no pawns on the end rows, kings not touching, and the side *not* to move not in check. It also removes castling rights that the pieces on the board don't allow.
- The editor uses the same board drawing. Tap a piece in the palette, then squares; tapping the same piece again removes it; the FEN text updates live and can be copied or pasted.

## 3. The screen

- Fixed 640 x 640 canvas, 72 px squares. Move by dragging or by tapping the piece and then the square. Promotion asks with four buttons.
- Your own secret pawn has a gold frame and a letter against the computer. In 2-player mode the *My secret* button shows the side to move's secret for a few seconds (the dots for a secret piece only show its pawn moves, so they never give it away).
- A reveal shows a gold ring and the message "The pawn on d2 was secretly a Queen!". When the game ends every hidden piece is shown, and any secret still hiding is listed.
- In blind games the move list and captured pieces are hidden (a setting turns them back on) and check is announced in words rather than shown on the king.

## 4. Things to check

- Tested by a bot: engine move counts, 300 shuffles of each kind, all the secret-piece rules (reveal, pinned piece, capture, promotion, 60 random games), the computer using its own secret queen to win a queen, hide-all flash timing, peek, editor round trip, 2-player, draw and resign, and a phone-width page. **Not tested on a real phone.** Check dragging a piece and tapping the editor squares first.
- The computer sees the whole board even when you play blind, and it plays its secret piece like a normal piece (it doesn't bluff).
- Castling is off in the Chess960 start. Repetition counts the position and the secret piece squares together.

- **Piece centring (fix):** pieces are drawn as text symbols, and phones, Windows and Android use different fonts whose symbols have different side space, so on one phone the pieces sat off-centre in their squares. The page now measures each symbol's visible shape and centres that in the square (`inkCenter` in `game.js`). Checked on desktop Chromium only (pieces within 2 px of centre); I could not reproduce the phone font, so check it on your phone.
