[[_TOC_]]

# Chapter 50: Dama, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** Dama is Turkish and Arab draughts. Sixteen men a side on the second and third rows, no diagonals: men step and jump forward or sideways, kings fly like rooks, captures are compulsory and you must take the **most pieces**. The computer uses **alpha-beta search**, and because captures are forced it searches *through* them so it never stops in the middle of an exchange.
> **Files:** `projects/ch50/dama.js` (board, capture search, rules, computer player, no drawing), `game.js` (drawing, tap and drag, hop-by-hop input, animation, game flow), `tools/rulecheck.js` (rule checks, computer-only games, strength checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon50.py`.

---

## 1. The five ideas

- **Idea 1, a move is a whole turn.** A move is `{ f, path, caps, promo }`: where the piece started, every square it lands on, every piece it takes, and whether it is crowned. A chain of five jumps is *one* move, so the search and the screen never deal with half a turn.
- **Idea 2, captures are a depth-first search.** `capsFrom` lifts the piece off the board, then tries each direction. A man looks one square away, a king slides to the first piece and may land on any empty square beyond. Each jump removes the captured piece **at once** and recurses, then puts it back. Because the mover was lifted off its start square, a king can loop round and land where it began. A king may not reverse (`d !== last ^ 1`).
- **Idea 3, the majority rule is one filter.** `gen` collects every capture sequence from every piece and keeps only the longest. If any capture exists, simple moves are never even generated, which is how "you must capture" is enforced.
- **Idea 4, make and unmake on one board.** The search plays a move on a single array, searches, then restores it from the saved victims, so no boards are copied. The same `make`/`unmake` pair is the whole search interface.
- **Idea 5, search through the forced captures.** At depth 0, if the side to move must capture, the search goes one deeper instead of scoring. Easy plays one ply with noise, Normal searches 5, Hard deepens for 1.5 seconds. The score is men (100 plus advance), kings (330 plus centre), and a bonus for a man about to crown.

## 2. The screen

- Tap a piece, then a square (or drag). Dots show the next square. If only one capture chain ends on the square you tap, the whole chain is played. If two routes end on the same square, you tap hop by hop (the chosen hops turn green).
- When a capture is forced the message says so, and says how many pieces the biggest chain takes. The piece walks along its path and the captured pieces vanish as it passes.
- Undo, Hint, Flip, a move list, play as White, Black or random, and pass and play.

## 3. Things to check

- Tested by a bot: 16 men each in the right rows, 8 opening moves and the counts 8, 64, 708 and 7538 for 1 to 4 plies, man steps and jumps (forward and sideways only), no capture of your own pieces or of two in a row, the majority rule and the equal-chains choice, flying king captures with a choice of landing, a king loop through its own start square, crowning (plain move, end of a capture, and the sideways carry-on on the last row), blocked and wiped-out losses, the quiet-move draw, computer-only games at every level, Normal beats Easy, and the whole screen at phone width.
- Sources agree on the main rules but differ on small points (a lone king against a lone man is a draw by custom; a man that reaches the last row in a chain). The choices here are written in the rules on the page.
- The computer is decent, not strong. It has no opening book and no memory of earlier positions.
