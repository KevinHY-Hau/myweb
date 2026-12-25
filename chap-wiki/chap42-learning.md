[[_TOC_]]

# Chapter 42: Word Swirl, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a word-trail puzzle. The board is full of letters, **every letter belongs to a hidden word**, and each word winds across touching squares (sideways, up, down or diagonally). Trace the words by dragging or tapping. Hidden words are "good vibes" words: my own 3, 4 and 5 letter lists plus the long positive words from chapters 28 and 29.
> **Files:** `projects/ch42/swirl.js` (the puzzle maker, no drawing), `good.js` (the short word lists), `words.js` (the long list, same as chapter 29), `game.js` (board drawing, drag and tap, hints, timer), `tools/rulecheck.js` (proof checks), `body.html` (includes the how-to-play), `game.css`, `meta.json`, `tools/icon42.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, cut the board first, words second.** A puzzle where every letter is used is really a puzzle of *cutting the board into snakes*. `swPartition` always starts from the first uncovered square (so no square is ever stranded), tries random self-avoiding walks of a random length, and after each cut checks that every empty region left is big enough to hold a word. If it gets stuck, it backs up and tries another walk (backtracking, with a work limit).
- **Idea 2, then lay one word along each snake.** For each snake of length *n* the maker picks a random word with exactly *n* letters from the pool (3 to 5 letters from `good.js`, 6 and up from the long list) and writes it along the snake, forwards or backwards at random. No word may contain, or be inside, another chosen word (so "joy" and "joyful" never meet).
- **Idea 3, every word has exactly one home.** `swOccurs` counts every way a word can be traced anywhere on the board. If a hidden word could be traced in a second place, the game could not tell which one you meant, so the maker *repairs* the puzzle: it swaps that word for another of the same length and counts again, repeating until all words are traceable exactly once. (Before I added the repair step, 8-direction boards with many short words failed most of the time.)
- **Idea 4, mixes and shapes are data.** `SW_MIX` lists the word lengths each style may use, in a weighted bag (more 4s and 5s, fewer 9s). The neighbour table `swNbrs` is built once per board and either includes the diagonals or not, so 4-direction and 8-direction play are the same code.
- **Idea 5, one input path for finger and mouse.** Press on a letter, then either *drag* through touching letters and let go, or *tap* letters one at a time and tap the last one again to check. Dragging back onto the previous letter removes the last letter. A check is accepted only if the traced word is a hidden word and covers exactly its squares.

## 2. The screen

- Fixed 480×640 canvas; the board is centred and scaled to fit (5×5 up to 7 wide × 9 high). Letters sit in circles; found words get a coloured snake behind them; your current selection is gold.
- Under the board: one slot per hidden word showing only its length (like `_ _ _ _`). A found word fills in, in its own colour. A setting hides the lengths for a harder game.
- **Hint** draws a dotted pulsing outline of one unfound word's path; hints are counted. **Show answers** reveals everything (no best time then). **Daily** seeds the puzzle with the date so everyone gets the same one; **Random** is new each time.

## 3. Things to check

- Tested by a bot: 12 board kinds (4 sizes × 8 or 4 directions × 3 word mixes), 40 puzzles each, every one checked for: all squares covered once, each word's squares touch in a chain, the letters match, each word traceable exactly once, no word inside another. In a browser: solving a whole puzzle by dragging, tap-to-submit, a wrong word, hint, show answers, daily being the same after a reload, all sizes, and phone width. **Not tested on a real phone.** Check that dragging across the letters does not scroll the page.
- Only the hidden words count; another real word you find is told "that is a good word, but not one of the hidden words" if it is in my lists, otherwise just "not one of the hidden words". There is no full dictionary, so there is no "extra words" hint meter.
- The 3 and 4 letter lists are my own picks (42 three-letter and about 120 four-letter words), so please look through `good.js` and edit anything you do not like.
