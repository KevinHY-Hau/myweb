[[_TOC_]]

# Chapter 33: Colour Match, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Files:** `projects/ch33/game.js`, `body.html`, `game.css`, `meta.json`, `tools/icon33.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, a colour "family".** Each round picks one base colour in HSL (hue, saturation, lightness). Every square is the base plus a small random wobble (`samp()`), so all squares look related.
- **Idea 2, exactly one match.** One shade is the **target** (shown in the box). Every other square is re-rolled until its RGB distance from the target is at least `minD` (`dist()`, up to 40 tries). So no other square can be "the same" by accident. The target goes in a random square.
- **Idea 3, difficulty is two numbers.** `sc = max(.35, 1 - found*.03)` shrinks the wobble (all shades closer to each other) and `minD = max(9, 38 - found*1.5)` shrinks the smallest allowed gap to the target. Both depend on how many you have found, so it gets harder as you do well.
- **Idea 4, the clock.** Start 60s. A find adds 5s, capped at 100 (`Math.min(MAXT, t + ADD)`). A wrong tap costs 0 / 2 / 3 / 5s (setting). Time ends the game; the missed square is ringed.
- **Idea 5, odd-one-out mode.** No target: all squares are the base colour and one is lighter or darker by `d = max(2.2, 13 - found*.5)` lightness points. Same clock, same scoring.

## 2. The board

- The grid is a CSS grid of `<button class="cell">` (12x12 = 144, also 10, 8, 6). `--n` sets the column count. A round only re-colours the buttons; the buttons are rebuilt only when the grid size changes.
- Taps use `pointerdown` (not click) so there is no delay on phones.
- Best score is saved per grid size and mode (`st.hi["12-match"]`).

## 3. Things to check

- Tested by a bot (it finds the answer through the hook): 40 finds in a row, uniqueness (nearest other square always at least `minD` away), the 100s cap, wrong-tap penalty, timeout ring, all four sizes, both modes, no script errors. **Not tested on a real phone**, and colours look different on different screens, so very small differences may be hard on some displays.
- The difficulty curve (start easy, tighter each find) is my guess; tell me if it ramps too fast or slow.
