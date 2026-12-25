[[_TOC_]]

# Chapter 60: Runes, a dice-and-magic board game

> **How to read this:** part 1 is the game, part 2 is what dice change for a computer player, part 3 is how self-play changed the rules, part 4 says what to check.
> **Idea:** my second invented game (after Flock), this time with **dice**. Roll two dice, pick one, and its number casts a spell borrowed from a different old game. (My first try, a mana-based game called Arcana, felt unsure, so I replaced it with this one.)
> **Files:** `projects/ch60/runesim.js` (every rule and the computer player; nothing draws), `game.js` (board, wizards, dice, taps, animation, sounds, 4-step lesson), `tools/rulecheck.js` (about 22,000 checks), `body.html`, `game.css`, `meta.json`, `tools/icon60.py`.

---

## 1. The game in one minute

- **Roll two dice, pick one** and spend it on one action. **Doubles** give you both dice (two actions).
- **Step (any die):** one piece moves 1 square in any of 8 directions, onto an empty square or onto an enemy to capture. No stepping straight back.
- **Or cast the spell for that number:**

| Die | Spell | Borrowed from |
|---|---|---|
| 1 | 🛡 Ward: a piece cannot be captured or charmed until you act again | Royal Game of Ur (safe squares) |
| 2 | 🔀 Swap two of your pieces | Senet |
| 3 | 🐴 Leap like a chess knight | Chess |
| 4 | ✨ Summon a lost Apprentice next to your Mage | Shogi drops |
| 5 | 💜 Charm an enemy Apprentice next to your Mage | Othello flips |
| 6 | ⚡ Bolt the first enemy Apprentice in a line from your Mage, up to 3 squares | Xiangqi cannon |

- **Win:** capture the enemy Mage (**only a Mage can capture a Mage**), or end your turn with your Mage on the enemy Throne and still be there when your next turn starts. After 60 turns each, more Apprentices wins.
- Boards: 5 by 5 with 3 Apprentices, or 7 by 7 with 5.
- **What makes it different:** the dice decide *which* magic is available, you decide *which of two* to use. A 6 is not always the best die.

## 2. What dice change for the computer

- **A new kind of node.** Chess search has only "my move" and "your move". With dice there is a third kind, a **chance node**: before each turn the dice are rolled. The search averages the value over some random rolls (2 or 3 per chance node here; all 36 would be too slow). That is the idea behind **expectimax**, used in my backgammon chapter, here in a cheaper sampled form.
- **A turn can hold two actions** (doubles), so the search must know whether the next action is still mine. If it is, the score keeps its sign; if the turn passed, the score flips and a chance node follows.
- **Undo still works** with one more rule: `roll` and `make` both return undo records (dice, doubles flag, board, lost pieces, ward), and a round-trip test runs on 300 random games.
- **Levels:** Easy depth 1 with big noise, Normal 2, Hard 3, Master up to 5 within 3 s (depth counts actions).

## 3. How self-play changed the rules

I did not guess; I played the computer against itself and changed what hurt.

1. **Version 1: two actions per turn (one per die), a third on doubles.** Games lasted **about 3 turns**. A Mage could be walked to the Throne or hit by a Leap almost at once, and luck decided everything. Too sharp.
2. **Fix 1: pick one die only** (doubles give two). Games lasted about 5 turns and skill started to show.
3. **Fix 2: the Throne must be held for one enemy turn.** Before, stepping on it won instantly. Now the other side gets a chance to chase the Mage off.
4. **Fix 3: only a Mage can capture a Mage.** Apprentices now block and attack other Apprentices, but a lone Apprentice cannot end the game. Games grew to about 8 turns.
5. **Result (7 by 7):** a depth-3 computer beat a depth-1 computer **31 to 9** as Light and **31 to 9** as Dark (40 games each way), so about 78% of games. Depth does matter, but dice still give upsets. Equal depth-2 computers split 24 to 16 for Light in 40 games, so the first player may have a small edge; 40 games cannot show that for sure.
6. **What the computer likes:** per game it mostly steps and Leaps. Charm is almost never used and Summon rarely, because they need a 5 or 4 *and* a matching board. A person who plans around them may use them better.
- **Honest limit:** the games are short (about 8 turns each). If you want longer games, the knobs are the board size (bigger is slower), and how many Apprentices you start with.

## 4. Things to check

- Tested by bot: about 22,000 checks. They cover the start position, one action per turn, doubles giving two actions, capture, Mage-only capture, every spell (and that it needs the right die, a legal target and the right range), ward, the Throne hold rule (including being captured while holding), the no-back rule, the 60-turn limit, undo on 300 random games over five rule sets, and the search (takes a free Mage capture, never changes the position it searches).
- A scripted browser run played whole games on both boards as Light and as Dark, against several levels and in two-player mode, with real taps on dice and squares, plus hint, undo (the dice stay the same, so no re-rolls) and the roll animation.
- **Not tested on a real phone.** Check that the two dice buttons and the 7 by 7 squares are easy to tap.
- Runes is new, so the levels come from self-play, not from human players. Luck is part of the game: the better player wins most games, not all.
- Not included: online play, saved games, a rule for a dice-roll animation you can skip.
