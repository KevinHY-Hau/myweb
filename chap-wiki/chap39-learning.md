[[_TOC_]]

# Chapter 39: Banqi 暗棋, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** "dark chess" on a 4 x 8 board. All 32 Xiangqi pieces start **face down and shuffled**. You flip one to reveal it; the first flip decides which colour each player owns. Play the computer (three levels) or a friend. Two rule sets: Hong Kong (the default) and Taiwanese (cannon jumps).
> **Files:** `projects/ch39/rules.js` (rules and computer player, no drawing), `game.js` (board, input, animation, game flow), `tools/rulecheck.js` (rule checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon39.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, hidden information is just a second array.** `b[32]` holds the piece on each square and `fd[32]` says whether it is face down. A piece code is `1 + colour*7 + type`. A move is one integer: `kind | from << 2 | to << 7` (0 flip, 1 step, 2 capture).
- **Idea 2, rank is data.** A table gives each type its rank (General 7 ... Soldier 1). The Soldier is the one exception: it can capture the General. Hong Kong rules use a different table, with the cannon as an ordinary piece. `bqCan(v, attacker, defender)` is the only place that decides who can take whom.
- **Idea 3, the cannon.** In Taiwanese rules the cannon moves one step, but captures by jumping over exactly one piece (any colour) in a straight line onto a face-up enemy of any rank. It can't capture an adjacent piece or a face-down one.
- **Idea 4, colours are decided late.** `pc[player]` is -1 until the first flip. Until then the only legal moves are flips. After that, flips are still allowed for either player.
- **Idea 5, the computer plays with a blindfold on.** The search only knows what a human would know. A flip is scored as an **average** over the pieces still unseen (`bqUnseen` = all 32 minus face-up minus captured). Inside the search tree a flip is treated as a pass, so the computer never "cheats" by peeking. `bqSearch` is negamax with alpha-beta and iterative deepening; Easy adds randomness.

## 2. The screen

- Fixed 624 x 412 canvas: the 4 x 8 board with a tray above (what was taken from you) and below (what you have taken).
- Tap a face-down piece to flip it. Tap your own piece to select it: green dots are steps, red dots are captures, and a dashed arc shows a cannon jump. Tapping anywhere else only deselects, so you can't flip by accident.
- Draw rule: 40 moves each with no capture and no flip. Having no legal move loses.
- Undo takes back your move and the computer's reply.

## 3. Looks and languages (added later)

- **Styles are data.** `PS` (piece styles: wood, ivory, jade, flat, mahjong tile) and `BS` (board styles: wood, green felt, paper, night) are small tables of colours and one shape flag. `disc()` and `draw()` read from them, so a new style is one new row. Tiles are rounded squares, the others are discs.
- **Rules in five languages** (English, 繁體中文, 简体中文, 日本語, 한국어) sit in the page as `<div class="lg">` blocks and tabs show one at a time. The first view follows your last choice, otherwise the browser language (zh-HK/TW gives Traditional), otherwise English.
- **Hong Kong is the default** until you choose a rule set yourself (`vset` remembers that you did).

## 4. Things to check

- The Japanese, Korean and Chinese texts are my own wording, please have a native reader check them.
- Tested by a bot: random games against the computer in both rule sets and from both seats, clicks for flip, select, move and capture, undo, and phone-width pages. **Not tested on a real phone.**
- The computer is a casual opponent. Because the board starts random, luck matters a lot.
- Not included: the Mainland rules and chain captures. The 40-moves-each draw is a house rule.
