[[_TOC_]]

# Chapter 36: Draughts, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** draughts (checkers) on a 6x6, 8x8, 10x10 or 12x12 board, against a computer that looks ahead or against a friend. Rules, search, drawings and code are my own.
> **Files:** `projects/ch36/rules.js` (rules and computer player, no drawing), `game.js` (board, input, animation, game flow), `tools/perft.js` (checks the rules), `body.html`, `game.css`, `meta.json`, `tools/icon36.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, the board is a flat list.** `n*n` numbers: 0 empty, 1 white man, 2 white king, -1 black man, -2 black king. Square `i` is row `i / n`, column `i % n`. Only squares where row + column is odd are used. The size is just `n`; the starting rows are `(n-2)/2` (2, 3, 4 or 5).
- **Idea 2, a move is a path.** `{f, p, c}`: where it starts, the list of squares it lands on (one for a step, several for a multi-jump) and the squares it captures. Because the whole jump sequence is one move, "you must keep jumping" is built in: a path is only stored when no further jump is possible.
- **Idea 3, capturing is compulsory.** `dkMoves` first looks for captures with a depth-first search (`dkCapDFS`). If there are any, only those are legal. Otherwise it lists plain steps.
- **Idea 4, two rule sets.** *Classic*: men move and capture forward, kings go one square either way. *Flying*: kings slide any distance and capture from afar (jump one enemy piece, land on any empty square beyond), and men can also capture backwards. Pieces already jumped stay on the board until the move ends, so they can't be jumped twice.
- **Idea 5, proving the rules.** `tools/perft.js` counts every possible move sequence to a given depth. For English draughts the counts (7, 49, 302, 1469, 7361, 36768) are published, and ours match at all six depths. The 10x10 flying counts match the published international numbers for the first four.
- **Idea 6, the computer looks ahead.** `dkSearch` is *negamax with alpha-beta pruning*: try each move, let the opponent try theirs, and so on, scoring the end positions (`dkEval`: men 100 plus a bonus for advancing, kings worth more, a little for the centre). Alpha-beta skips lines that can't matter. It deepens one move at a time until its time runs out (*iterative deepening*), and keeps going through forced captures so it never stops half way through an exchange. Easy only looks two moves ahead and sometimes picks a slightly worse move on purpose.

## 2. Making and undoing a move

- `dkMake` changes the board in place and returns what it needs to put things back (`dkUnmake`). The search does this millions of times, so it never copies the board.
- A man that stops on the far row becomes a king (even after a jump). Draw rule: 80 half-moves without a capture or a man moving.

## 3. The screen

- The board is drawn on a fixed 640 x 640 canvas. If you play black, the board is turned round (`flip`) so your pieces are at the bottom.
- Tapping: first tap a piece (only pieces with a legal move can be chosen), then tap the green squares in turn. For a multi-jump you tap each landing square. This keeps long jumps and flying-king choices unambiguous. Red dots mean a capture.
- Pieces that can move glow green; if a capture is compulsory they glow red. A setting turns that off.
- Undo steps back to your own last turn (both moves against the computer). Hint asks the search for the best move.

## 4. Things to check

- Tested by a bot: random moves against the computer to the end of the game on all four sizes and both rule sets, plus a click test and undo. **Not tested on a real phone.** Check tapping on the 12x12 board first.
- Not included: the international "you must take the most pieces" rule (here any complete jump is allowed), and repetition draws.
- The computer is a decent club-level opponent on small boards; on 12x12 on Hard it thinks about 1.7 seconds and sees fewer moves ahead.
