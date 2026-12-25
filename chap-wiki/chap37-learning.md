[[_TOC_]]

# Chapter 37: Jungle Chess 斗獸棋, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** the classic animal board game on a 7 x 9 board: ranks, a river, jumps, traps and dens. Play the computer (three levels) or a friend. Rules, search, drawings and code are my own.
> **Files:** `projects/ch37/rules.js` (rules and computer player, no drawing), `game.js` (board, input, animation, game flow), `tools/rulecheck.js` (checks the special rules), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon37.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, a board is a flat list plus two fixed maps.** 63 numbers: `+rank` for Red, `-rank` for Blue (1 rat to 8 elephant), 0 empty. Two read-only tables describe the ground: `JG_T` (land, river, trap, den) and `JG_O` (whose trap or den it is). Square `i` is row `i / 7`, column `i % 7`.
- **Idea 2, one function decides every capture.** `jgCan(board, attacker, defender)`: a rat in the water and a piece on land can't capture each other; a piece standing on a trap next to the *attacker's* den has no rank; the rat beats the elephant and the elephant can't take the rat; otherwise higher or equal rank wins. All the odd rules live in these few lines.
- **Idea 3, move generation.** For each piece and each of four directions: steps onto land (empty, or capture if `jgCan`), never into your own den; into the river only for the rat; for lion and tiger a *jump* that keeps going while the squares are water, is blocked by anything in the water, and lands on the first land square.
- **Idea 4, make and unmake.** `jgMake` changes the board in place and returns what is needed to undo it, so the search never copies the board. Reaching the enemy den sets `S.win`.
- **Idea 5, the computer looks ahead.** `jgSearch` is *negamax with alpha-beta pruning* and *iterative deepening* (try depth 1, then 2, then 3 ... until the time is up and keep the last finished answer). At the end of its look-ahead it keeps following captures (*quiescence*) so it doesn't stop in the middle of an exchange. `jgEval` scores material (lion 80, tiger 70 ...) plus how close each piece is to the enemy den, and punishes a piece sitting in an enemy trap. Easy only looks two moves ahead and sometimes picks a slightly worse move.
- **Idea 6, rules checked one by one.** `tools/rulecheck.js` builds small positions and asserts each rule: rat takes elephant, rat in water can't capture on land, jumps are blocked by any rat, a lion can't land on its own piece, traps remove rank, entering the den wins, undo restores the board, and the search takes a free den.

## 2. The screen

- Fixed 560 x 700 canvas; if you play Blue the board is turned round so your pieces are at the bottom (`flip`).
- Tap a piece to see where it can go: green = move, red = capture, gold with an arc = a river jump. Each piece shows its rank in a corner badge (a trapped enemy shows 0). Labels can be an animal picture, a Chinese character or both.
- Hint asks the search for the best move; Undo takes back your move and the reply.

## 3. Things to check

- Tested by a bot: random moves against the computer on both sides and two levels, a click test, undo, a lion-jump position and a den win.  **Not tested on a real phone.** Check tapping on the squares first.
- A house draw rule: 50 moves each with no capture. The written rules at the bottom of the page match the code, and there is a short Chinese version.
- The computer is a reasonable opponent but not an expert; Hard thinks about 1.6 seconds per move.
