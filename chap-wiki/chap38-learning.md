[[_TOC_]]

# Chapter 38: Shogi 将棋, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** Japanese chess on a 9 x 9 board, with promotion and **drops** (a captured piece changes sides and can be placed back on any empty square). Play the computer (three levels) or a friend. Rules, search, drawings and code are my own.
> **Files:** `projects/ch38/rules.js` (rules and computer player, no drawing), `game.js` (board, hands, input, animation, game flow, the little move diagrams), `tools/perft.js` (move-count check), `tools/rulecheck.js` (special-rule checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon38.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, one number per piece, and one number per move.** The board is 81 numbers: `+type` for Sente, `-type` for Gote (1 pawn ... 8 king). A promoted piece is its type + 8 (so 9 is a tokin, 14 a horse, 15 a dragon). A move is one integer: `from | to << 7 | promote << 14 | droppedType << 15`. No objects are created, which keeps the search fast.
- **Idea 2, movement is data.** Each piece type has a list of single *steps* and a list of *slides*, written for the bottom side. The top side uses the same lists turned round (multiply by -1). The knight is the one special case (two forward, one sideways). The little diagrams in the rules are drawn from the same tables, so they can't disagree with the game.
- **Idea 3, hands and drops.** Captured pieces go into the capturer's hand as their *base* type (a captured dragon becomes a rook). A drop is a move whose "from" is the hand. `sgGen` lists a drop on every empty square except the forbidden ones: pawn or lance on the last row, knight on the last two rows, and a second pawn in a file (*nifu*).
- **Idea 4, legal moves.** `sgGen` makes *pseudo-legal* moves; `sgLegal` plays each one and throws it away if your own king is attacked (`sgAttacked` looks outward from the king along 8 lines and two knight squares). One more rule needs a look-ahead: a pawn drop that gives checkmate is illegal (*uchifuzume*), so for pawn drops that give check we ask whether the other side has any legal reply.
- **Idea 5, proving the rules.** `tools/perft.js` counts every possible move sequence from the start. The published numbers are 30, 900, 25,470, 719,731 and 19,861,490, and ours match at all five depths, drops included. `tools/rulecheck.js` adds small made-up positions for each special rule: promotion zones and forced promotion, nifu, dead-end drops, pins, check, checkmate and uchifuzume.
- **Idea 6, the computer looks ahead.** `sgSearch` is *negamax with alpha-beta pruning* and *iterative deepening* (depth 1, then 2, 3 ... until the clock runs out, keeping the last finished answer). It tries captures and promotions first (so pruning works better), searches one extra move when a king is in check, and keeps following captures at the end (*quiescence*). `sgEval` scores material (rook 950, bishop 800 ... dragon 1250), pawn advancement, gold and silver pieces near the king, and pieces in hand. In one second it looks about 5 moves ahead.

## 2. The screen

- Fixed 560 x 660 canvas: the board, and a hand strip above and below (7 slots, always shown: rook, bishop, gold, silver, knight, lance, pawn; empty ones are faded). If you play Gote the picture turns half way round so your pieces are at the bottom.
- Tiles are drawn as a pentagon pointing at the enemy, with the kanji. Labels can be kanji, English letters or both. Promoted pieces are red.
- Tap a piece, then a green square (red = capture). To drop, tap a piece in your hand and then a square. When a move could promote, a small question appears; if promotion is forced, it just happens.
- The last move is written in Japanese style, like ☗７六歩 (file 7, rank 6, pawn), with 成 for promoted and 打 for dropped.
- Four-fold repetition is a draw. Undo takes back your move and the computer's reply.

## 3. Things to check

- Tested by a bot: random moves against the computer from both sides, clicks, a promotion prompt, a drop, a checkmate, and a phone-width page. **Not tested on a real phone.** Check tapping on the squares and on the hand tiles first.
- The computer is a friendly club-level opponent, not a strong engine. Hard thinks for about 2 seconds.
- Not included: the "impasse" (入玉) point rule, and the rule that perpetual check loses (here repetition is simply a draw).
