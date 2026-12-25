[[_TOC_]]

# Chapter 56: Solitaire, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** Klondike patience. Tap a card to send it to the best place, or drag a card or a run of cards. Draw 1 or draw 3, undo without limit, hints, auto-finish, a daily deal, saved game, and new deals that a solver has checked can be won.
> **Files:** `projects/ch56/kgcore.js` (rules, move list, solver), `game.js` (table, taps, drags, animations, win), `tools/rulecheck.js` (checks, about 10,000 including random play).

---

## 1. The five ideas

- **Idea 1, a card is a number and the game is a few arrays.** 0 to 51 (suit × 13 + rank); adding 64 means face down. The state is seven column arrays, a stock, a waste and four foundation counters (a foundation is just 'how many of this suit are on it'). Because it is all plain arrays, copying the whole state (for Undo and for the solver) is one line.
- **Idea 2, one function lists every legal move.** `moves(S)` returns small objects: draw, waste to foundation, waste to column, column to foundation, column (or a run) to column, foundation back to column. The tap, the drag, the Hint and the solver all use the same list, so they can never disagree about what is legal. `apply(S, move)` is the only function that changes the cards, and it also turns over the card that gets uncovered and updates the score.
- **Idea 3, the solver is a depth-first search that remembers.** It tries the most promising moves first (to a foundation, a move that turns a hidden card over, then waste to column, then drawing), and writes each position as a text key so it never looks at the same one twice. When it reaches 'all four foundations full' it returns the list of moves. The checks replay every answer move by move to prove it wins. `winnableSeed` tries deal after deal (numbered by a seed) until one is solved, usually within about two seconds.
- **Idea 4, the screen is computed from the state every frame.** `layout(S)` works out where every card is (and a list of areas you can tap). To animate a move, the game measures the card positions before and after `apply` and flies the cards between the two spots while hiding them in their real place. Columns that get too tall squeeze their spacing.
- **Idea 5, tap or drag is decided by distance.** Pressing on a card remembers it; if you move more than 7 pixels it becomes a drag, otherwise it is a tap. A tap tries the foundation first, then a column (a non-empty one before an empty one, and an empty one only for a king that is not already at the bottom of a column). A drag drops on the nearest column to the card's centre, or on the foundation row.

## 2. How a few parts work

- **Score.** Windows-style: waste to column +5, to foundation +10, column to foundation +10, turning a card +5, foundation back to column -15, turning the waste over again -100 (draw 1) or -20 (draw 3). It never goes below 0.
- **Draw 3.** Three cards go to the waste, but only the top one can be played; the waste is fanned so you can see the three. When the stock is empty the waste is turned over, in the same order.
- **Hint.** It scores the legal moves (foundation first, then moves that uncover a hidden card, then waste to column, then draw) and shows the best one by glowing the card and where it goes, with a sentence like 'Move 8♠ onto 9♦.'
- **Winning.** After the last card, the cards bounce out of the foundations, painting onto a separate layer that is never cleared, which makes the trails. Auto-finish appears when no card is face down; it sends cards to the foundations one by one. In draw 1, once no card is face down the game sends the cards home by itself (`maybeAuto`); it stops if nothing helps for a whole pass of the stock. During the win animation each foundation shows the next card down as its cards fly off, so the Kings leave first.
- **Daily deal.** The seed comes from a hash of today's date (and the draw mode), so everyone gets the same cards; it is not checked by the solver.
- **Saved game.** The state is saved after every move, so reloading the page continues the game (the Undo list is not kept).
- **Card pictures.** Each card is painted once into a hidden canvas (corner index, pips in the right places, J/Q/K with a frame) and then copied; four-colour suits is a setting that repaints them.

## 3. Things to check

- Tested by a bot: the deal, every kind of move and its scoring, drawing and turning the waste over, the solver (each answer replayed to a win), winnable-deal search for both draw modes, thirty random play-throughs that follow the hint (no card ever lost or duplicated), and auto-finish. Also by a scripted browser playthrough: tap on the stock, a real mouse drag, hint, undo, solving a whole game and the win screen.
- **Not tested on a real phone.** Check dragging with a finger, and that a quick tap sends the card where you expect.
- The solver gives up after a while on very hard deals, so a few winnable deals are never offered (that only makes the deals slightly easier). 'Can always be won' means a way exists, not that it is easy to see.
- Not included: Vegas scoring, a limit on turning the waste over, other solitaire games.
